"""
Editor visual de layouts: servidor HTTP local + pagina editor.html.

  python editor.py            abre em http://127.0.0.1:8765
A previa e renderizada pelo mesmo codigo que manda pro display (renderer.py), entao o que
aparece no editor e exatamente o que vai pra USB Screen. Salvar grava layouts/<nome>.json;
o dashboard (usbmon.py dashboard) percebe a mudanca e recarrega sozinho.
"""
import io
import json
import os
import sys
import threading
import time
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, unquote, urlparse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import layout as L  # noqa: E402
import themes  # noqa: E402
from datasources import SOURCES, Data  # noqa: E402
from renderer import Renderer  # noqa: E402

HOST, PORT = "127.0.0.1", 8765
from appdirs import APP_DIR as BASE, resource  # noqa: E402
GIF_DIRS = [os.path.join(BASE, "samples", "gifs"), os.path.join(BASE, "gifs")]  # exemplos que vem junto + pasta gifs/

_data = None
_data_lock = threading.Lock()
_srv = None
_last_seen = 0.0      # ultimo request vindo da pagina
_page_opened = False  # a pagina ja foi carregada pelo menos uma vez
_bye_at = 0.0         # a pagina avisou que fechou (beforeunload)
IDLE_EXIT_S = 1800    # sem nenhum request por esse tempo => encerra (se --auto-exit). Folgado de proposito:
                      # o Edge congela janela minimizada (abas em suspensao) e com 3 min o servidor caia com o
                      # editor ainda aberto. Fechar a janela continua encerrando na hora (via /api/bye).
_open_page = ""      # parte que a bandeja pediu pra janela aberta mostrar (Apoiar, Sobre)
BYE_GRACE_S = 3      # apos o "bye", espera isso: um F5 recarrega a pagina antes e cancela
def _build_id():
    """Muda quando o programa e atualizado (exe/editor.html novos): a pagina aberta avisa pra recarregar."""
    import sys
    try:
        return f"{os.path.getmtime(resource('editor.html')):.0f}-{os.path.getmtime(sys.executable if getattr(sys, 'frozen', False) else __file__):.0f}"
    except OSError:
        return "?"


BUILD_ID = _build_id()
_renderers = {}  # chave do layout -> Renderer (mantem os GIFs carregados entre previews)


def get_data():
    global _data
    with _data_lock:
        if _data is None:
            _data = Data()
        elif time.time() - getattr(_data, "_last", 0) > 1.0:
            _data.refresh()
        _data._last = time.time()
        return _data


def render_png(lay: dict, nogif: bool = False, colors: dict = None) -> bytes:
    """colors: cores de tema ainda nao salvas (janela Temas mostra a previa enquanto edita)."""
    lay = L.normalize(lay)
    lay = themes.resolve(lay, colors)
    if nogif:  # o editor desenha o GIF animado por cima (navegador anima sozinho)
        for w in lay["widgets"]:
            if w["type"] == "gif":
                w["visible"] = False
    key = json.dumps(lay, sort_keys=True)  # ja com as cores do tema resolvidas
    rend = _renderers.get(key)
    if rend is None:
        _renderers.clear()
        rend = Renderer(lay)
        rend.show_alerts = False  # temperatura critica, chuva... so na tela de verdade
        _renderers[key] = rend
    img = rend.render(get_data(), time.perf_counter())
    buf = io.BytesIO()
    img.save(buf, "PNG")
    return buf.getvalue()


PALETTES_FILE = os.path.join(L.CONFIG_DIR, "palettes.json")


def load_palettes():
    """{"recent": [cores], "saved": {nome: [cores]}} guardado em config/palettes.json."""
    try:
        with open(PALETTES_FILE, encoding="utf-8") as f:
            d = json.load(f)
        return {"recent": d.get("recent", []), "saved": d.get("saved", {})}
    except (OSError, ValueError):
        return {"recent": [], "saved": {}}


IMG_EXT = (".gif", ".png", ".jpg", ".jpeg", ".webp", ".bmp")


def _rel(full: str) -> str:
    """Arquivo dentro da pasta do programa vira caminho relativo (o layout continua valendo se a pasta mudar
    de lugar ou for pra outro PC); fora dela fica absoluto."""
    base = os.path.abspath(L.BASE_DIR).replace("\\", "/").rstrip("/") + "/"
    return full[len(base):] if full.lower().startswith(base.lower()) else full


def browse(path: str):
    """Lista pastas e imagens de um diretorio (ou as unidades, se vazio)."""
    if not path:
        import string
        drives = [f"{c}:/" for c in string.ascii_uppercase if os.path.exists(f"{c}:/")]
        return {"dir": "", "parent": None, "dirs": drives, "files": []}
    path = os.path.abspath(L.file_path(path)).replace("\\", "/")  # relativo = a partir da pasta do programa
    if not os.path.isdir(path):
        raise FileNotFoundError(path)
    dirs, files = [], []
    try:
        for name in sorted(os.listdir(path), key=str.lower):
            full = os.path.join(path, name).replace("\\", "/")
            if name.startswith("$") or name.lower() in ("system volume information",):
                continue
            if os.path.isdir(full):
                dirs.append(full)
            elif name.lower().endswith(IMG_EXT):
                files.append(_rel(full))
    except PermissionError:
        pass
    parent = os.path.dirname(path.rstrip("/")) if len(path.rstrip("/")) > 2 else ""
    if parent and not parent.endswith("/") and len(parent) == 2:
        parent += "/"
    return {"dir": path if path.endswith("/") else path + ("/" if len(path) == 2 else ""), "parent": parent, "dirs": dirs, "files": files}


def list_gifs():
    out = []
    for d in GIF_DIRS:
        if os.path.isdir(d):
            for f in sorted(os.listdir(d)):
                if f.lower().endswith((".gif", ".png", ".jpg", ".jpeg", ".webp")):
                    out.append(os.path.join(d, f).replace("\\", "/"))
    return out


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):  # silencia o log por request
        pass

    def _send(self, code=200, body=b"", ctype="application/json"):
        if isinstance(body, (dict, list)):
            body = json.dumps(body, ensure_ascii=False).encode("utf-8")
        elif isinstance(body, str):
            body = body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ctype + ("; charset=utf-8" if ctype.startswith("text") or ctype in ("application/json", "application/javascript") else ""))
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _body(self):
        n = int(self.headers.get("Content-Length") or 0)
        return json.loads(self.rfile.read(n) or b"{}")

    def _seen(self):
        global _last_seen, _bye_at
        _last_seen = time.time()
        _bye_at = 0.0

    def do_GET(self):
        global _page_opened, _open_page
        u = urlparse(self.path)
        parts = [unquote(p) for p in u.path.strip("/").split("/") if p]
        self._seen()
        try:
            if parts == ["api", "openpage"]:  # a janela confere ao ganhar o foco; le uma vez e limpa
                page, _open_page = _open_page, ""
                return self._send(200, {"page": page})
            if not parts or parts == ["editor"]:  # "/editor" = endereco usado pelo atalho de aplicativo
                _page_opened = True
                with open(resource("editor.html"), "rb") as f:
                    return self._send(200, f.read(), "text/html")
            if parts == ["i18n.js"]:
                with open(resource("i18n.js"), "rb") as f:
                    return self._send(200, f.read(), "application/javascript")
            if parts[0] in ("favicon.ico", "icon-256.png"):  # icone da janela / barra de tarefas
                if parts[0] == "favicon.ico":
                    with open(resource("usbscreen.ico"), "rb") as f:
                        return self._send(200, f.read(), "image/x-icon")
                from PIL import Image
                buf = io.BytesIO()
                Image.open(resource("usbscreen.ico")).convert("RGBA").resize((256, 256)).save(buf, "PNG")
                return self._send(200, buf.getvalue(), "image/png")
            if parts[0] != "api":
                return self._send(404, {"error": "not found"})
            if parts[1] == "layouts":
                return self._send(200, {"layouts": L.list_layouts(), "active": L.active_name()})
            if parts[1] == "layout" and len(parts) > 2:
                return self._send(200, L.load(parts[2]))
            if parts[1] == "sources":
                d = get_data()
                return self._send(200, [{"key": k, "label": v[0], "unit": v[1], "value": d.values.get(k)} for k, v in SOURCES.items()])
            if parts[1] == "gifs":
                return self._send(200, list_gifs())
            if parts[1] == "browse":
                q = parse_qs(u.query)
                return self._send(200, browse((q.get("dir") or [""])[0]))
            if parts[1] == "imgfile":  # miniatura no "Procurar": entrega a imagem (so extensoes de imagem)
                q = parse_qs(u.query)
                fp = L.file_path((q.get("path") or [""])[0])
                ext = os.path.splitext(fp)[1].lower()
                if ext not in IMG_EXT or not os.path.isfile(fp):
                    return self._send(404, {"error": "nao e imagem"})
                ctype = {".gif": "image/gif", ".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg",
                         ".webp": "image/webp", ".bmp": "image/bmp"}[ext]
                with open(fp, "rb") as f:
                    return self._send(200, f.read(), ctype)
            if parts[1] == "themes":
                return self._send(200, themes.listing())
            if parts[1] == "palettes":
                return self._send(200, load_palettes())
            if parts[1] == "layoutinfo":  # gerenciador de layouts
                out = []
                for n in L.list_layouts():
                    p = L._path(n)
                    try:
                        with open(p, encoding="utf-8") as f:
                            d = json.load(f)
                        nw = len(d.get("widgets", []))
                    except Exception:
                        nw = None
                    out.append({"name": n, "file": p, "mtime": os.path.getmtime(p), "size": os.path.getsize(p), "widgets": nw,
                                "category": d.get("category", "") if nw is not None else "",
                                "themed": themes.uses_theme(d) if nw is not None else False})
                return self._send(200, {"folder": L.LAYOUT_DIR, "config": L.CONFIG_DIR, "active": L.active_name(), "layouts": out,
                                        "game_layout": L.load_settings()["game"]["layout"],
                                        "music_layout": L.load_settings()["music"]["layout"],
                                        "music_need_artist": L.load_settings()["music"]["need_artist"],
                                        })
            if parts[1] == "about":  # tela Sobre: versao, licencas, aviso de versao nova
                import version
                if len(parts) > 2 and parts[2] in ("license", "notices"):
                    fn = {"license": "LICENSE", "notices": "THIRD_PARTY_NOTICES.md"}[parts[2]]
                    try:
                        with open(resource(fn), encoding="utf-8") as fh:
                            return self._send(200, fh.read(), "text/plain")
                    except OSError:
                        return self._send(404, {"error": fn + " nao encontrado"})
                if len(parts) > 2 and parts[2] == "update":
                    force = (parse_qs(u.query).get("force") or ["0"])[0] == "1"
                    return self._send(200, version.check(force))
                return self._send(200, version.about())
            if parts[1] == "support":  # botao Apoiar (so na versao publica)
                import support
                if not support.ENABLED:
                    return self._send(404, {"error": "sem apoio nesta versao"})
                return self._send(200, support.info())
            if parts[1] == "weather":  # janela Clima: busca de cidade e dado atual
                import weather
                if len(parts) > 2 and parts[2] == "search":
                    q = (parse_qs(u.query).get("q") or [""])[0].strip()
                    if len(q) < 2:
                        return self._send(200, [])
                    try:
                        return self._send(200, weather.search(q, L.language()))
                    except Exception as e:
                        return self._send(502, {"error": "sem conexao com a Open-Meteo: " + str(e)})
                d = get_data()
                return self._send(200, {"config": L.load_settings()["weather"], "data": d.weather,
                                        "cond": d.values.get("weather.cond"), "error": getattr(getattr(d, "_weather", None), "error", None)})
            if parts[1] == "language":
                return self._send(200, {"language": L.language()})
            if parts[1] == "settings":
                return self._send(200, L.load_settings())
            if parts[1] == "limits":
                return self._send(200, {"gif_max_w": L.GIF_MAX_W, "gif_max_h": L.GIF_MAX_H, "gif_max_area": L.GIF_MAX_AREA,
                                        "gif_max_fps": L.GIF_MAX_FPS, "bytes_per_sec": L.BYTES_PER_SEC,
                                        "screen": L.SCREEN, "panels": L.PANELS, "types": L.WIDGET_TYPES})
            if parts[1] == "preview" and len(parts) > 2:
                return self._send(200, render_png(L.load(parts[2])), "image/png")
            return self._send(404, {"error": "not found"})
        except FileNotFoundError as e:
            return self._send(404, {"error": str(e)})
        except Exception as e:
            return self._send(500, {"error": repr(e)})

    def do_POST(self):
        global _bye_at, _open_page
        u = urlparse(self.path)
        parts = [unquote(p) for p in u.path.strip("/").split("/") if p]
        if parts[:2] == ["api", "bye"]:
            _bye_at = time.time()
            return self._send(200, {"bye": True})
        if parts[:2] == ["api", "shutdown"]:  # botao "Desligar editor" na pagina
            self._send(200, {"shutdown": True})
            threading.Thread(target=_srv.shutdown, daemon=True).start()
            return
        if parts[:2] == ["api", "ping"]:
            self._seen()
            return self._send(200, {"ok": True, "build": BUILD_ID})
        if parts[:2] == ["api", "openpage"]:  # bandeja pediu Apoiar/Sobre com a janela ja aberta
            n = int(self.headers.get("Content-Length") or 0)
            _open_page = (self.rfile.read(n).decode("utf-8", "ignore") if n else "").strip()[:20]
            return self._send(200, {"ok": True})
        self._seen()
        try:
            if parts[:2] == ["api", "preview"]:
                nogif = "nogif=1" in (u.query or "")
                body = self._body()
                if isinstance(body.get("layout"), dict):  # {"layout": ..., "colors": {...}}: previa de tema
                    return self._send(200, render_png(body["layout"], nogif, body.get("colors")), "image/png")
                return self._send(200, render_png(body, nogif), "image/png")
            if parts[:2] == ["api", "themes"]:  # janela Temas
                body = self._body()
                act = parts[2] if len(parts) > 2 else ""
                try:
                    if act == "active":
                        themes.set_active(body.get("name", ""))
                    elif act == "save":
                        themes.save_custom(body.get("name", ""), body.get("colors") or {}, body.get("old"))
                    elif act == "delete":
                        themes.delete_custom(body.get("name", ""))
                    else:
                        return self._send(404, {"error": "not found"})
                except (KeyError, ValueError) as e:
                    return self._send(400, {"error": str(e)})
                return self._send(200, themes.listing())
            if parts[:2] == ["api", "convert"] and len(parts) > 2:  # "Converter pra cores do tema" (com backup antes)
                raw_path = L._path(parts[2])
                if not os.path.exists(raw_path):
                    return self._send(404, {"error": "layout nao existe"})
                bdir = os.path.join(L.CONFIG_DIR, "backup-temas")
                os.makedirs(bdir, exist_ok=True)
                bfile = os.path.join(bdir, f"{os.path.basename(raw_path)[:-5]}-{time.strftime('%Y%m%d-%H%M%S')}.json")
                with open(raw_path, "rb") as f, open(bfile, "wb") as g:
                    g.write(f.read())
                lay, theme, done, kept = themes.convert(L.load(parts[2]), self._body().get("theme") or None)
                L.save(parts[2], lay)
                return self._send(200, {"name": parts[2], "theme": theme, "converted": done, "kept": kept,
                                        "backup": bfile})
            if parts[:2] == ["api", "layout"] and len(parts) > 2:
                p = L.save(parts[2], self._body())
                return self._send(200, {"saved": p})
            if parts[:2] == ["api", "apply"] and len(parts) > 2:
                body = self._body() if int(self.headers.get("Content-Length") or 0) > 0 else {}
                if isinstance(body, dict) and isinstance(body.get("widgets"), list):
                    L.save(parts[2], body)  # "Salvar e aplicar": veio o layout do editor
                elif not os.path.exists(L._path(parts[2])):
                    return self._send(404, {"error": "layout nao existe"})
                cat = L.category_of(parts[2])
                if cat:  # layout de modo: so mostra por uns segundos pra conferir, o padrao continua o mesmo
                    L.set_preview(parts[2])
                    return self._send(200, {"active": L.active_name(), "preview": parts[2], "mode": cat,
                                            "seconds": L.PREVIEW_S})
                L.set_active(parts[2])
                return self._send(200, {"active": parts[2]})
            if parts[:2] == ["api", "language"]:
                return self._send(200, {"language": L.save_settings({"language": self._body().get("language")})["language"]})
            if parts[:2] == ["api", "settings"]:
                return self._send(200, L.save_settings(self._body()))
            if parts[:2] == ["api", "palettes"]:
                body = self._body()
                data = {"recent": [c for c in body.get("recent", []) if isinstance(c, str)][:24],
                        "saved": {str(k): [c for c in v if isinstance(c, str)][:48]
                                  for k, v in body.get("saved", {}).items() if isinstance(v, list)}}
                os.makedirs(L.CONFIG_DIR, exist_ok=True)
                with open(PALETTES_FILE, "w", encoding="utf-8") as f:
                    json.dump(data, f, indent=2, ensure_ascii=False)
                return self._send(200, data)
            if parts[:2] == ["api", "delete"] and len(parts) > 2:
                names = L.list_layouts()
                if parts[2] not in names:
                    return self._send(404, {"error": "layout nao existe"})
                if len(names) == 1:
                    return self._send(400, {"error": "nao da pra excluir o unico layout"})
                was_active = L.active_name() == parts[2]
                os.remove(L._path(parts[2]))
                for mode in L.MODES:
                    if L.load_settings()[mode]["layout"] == parts[2]:
                        L.save_settings({mode: {"layout": ""}})  # um modo (jogo, musica...) apontava pro excluido: desliga
                if was_active:  # a USB Screen passa pro primeiro que sobrou
                    L.set_active(L.list_layouts()[0])
                return self._send(200, {"deleted": parts[2], "active": L.active_name()})
            if parts[:2] == ["api", "rename"] and len(parts) > 2:
                try:
                    new = L.rename(parts[2], (self._body().get("new") or "").strip())
                except FileExistsError as e:
                    return self._send(409, {"error": str(e)})
                return self._send(200, {"renamed": new, "active": L.active_name()})
            if parts[:2] == ["api", "category"] and len(parts) > 2:  # move entre layouts normais, de jogo e de musica
                cat = self._body().get("category", "")
                lay = L.load(parts[2])
                lay["category"] = cat if cat in L.CATEGORIES else ""
                L.save(parts[2], lay)
                for mode in L.MODES:  # saiu da secao: deixa de ser o layout daquele modo
                    if lay["category"] != mode and L.load_settings()[mode]["layout"] == parts[2]:
                        L.save_settings({mode: {"layout": ""}})
                return self._send(200, {"name": parts[2], "category": lay["category"]})
            if parts[:2] == ["api", "duplicate"] and len(parts) > 2:
                new = (self._body().get("new") or "").strip()
                if not new or os.path.exists(L._path(new)):
                    return self._send(409, {"error": "nome vazio ou ja existe"})
                p = L.save(new, L.load(parts[2]))
                return self._send(200, {"created": os.path.basename(p)[:-5]})
            if parts[:2] == ["api", "export"] and len(parts) > 2:  # gera exports/<nome>.usbscreen e mostra no Explorer
                import subprocess
                import layoutpack
                out = layoutpack.export(parts[2])
                subprocess.Popen(["explorer", "/select,", out])
                return self._send(200, {"file": out})
            if parts[:2] == ["api", "import"]:  # corpo = bytes do .usbscreen (nao e JSON)
                import layoutpack
                from urllib.parse import parse_qs
                n = int(self.headers.get("Content-Length") or 0)
                if n <= 0 or n > layoutpack.MAX_IMPORT:
                    return self._send(400, {"error": "arquivo vazio ou grande demais"})
                fname = (parse_qs(u.query or "").get("filename") or [""])[0]
                try:
                    new = layoutpack.import_bytes(self.rfile.read(n), fname)
                except ValueError as e:
                    return self._send(400, {"error": str(e)})
                return self._send(200, {"imported": new})
            if parts[:2] == ["api", "openrepo"]:  # tela Sobre: codigo-fonte / pagina da versao nova no GitHub
                import version
                import webbrowser
                url = (version.check()["url"] if self._body().get("release") else version.repo_url())
                if not url.startswith("https://github.com/"):
                    return self._send(404, {"error": "repositorio ainda nao publicado"})
                webbrowser.open(url)
                return self._send(200, {"ok": True})
            if parts[:2] == ["api", "openkofi"]:  # botao Apoiar: abre a pagina no navegador padrao da pessoa
                import support
                import webbrowser
                if not support.ENABLED:
                    return self._send(404, {"error": "sem apoio nesta versao"})
                webbrowser.open(support.KOFI_URL)
                return self._send(200, {"ok": True})
            if parts[:2] == ["api", "openfolder"]:  # abre o Explorer na pasta (selecionando o arquivo, se informado)
                import subprocess
                name = (self._body().get("name") or "").strip()
                target = L._path(name) if name and os.path.exists(L._path(name)) else None
                if target:
                    subprocess.Popen(["explorer", "/select,", target])
                else:
                    os.startfile(L.LAYOUT_DIR)
                return self._send(200, {"ok": True})
            return self._send(404, {"error": "not found"})
        except Exception as e:
            return self._send(500, {"error": repr(e)})


def _watchdog():
    """Encerra o servidor quando a pagina fechou (bye) ou ficou sem requests por IDLE_EXIT_S."""
    while True:
        time.sleep(1)
        now = time.time()
        if _bye_at and now - _bye_at > BYE_GRACE_S:
            print("pagina fechada, encerrando editor")
            break
        if _page_opened and now - _last_seen > IDLE_EXIT_S:
            print("sem atividade, encerrando editor")
            break
        if not _page_opened and now - _last_seen > 120:
            print("ninguem abriu a pagina, encerrando editor")
            break
    threading.Thread(target=_srv.shutdown, daemon=True).start()


def serve(open_browser=True, auto_exit=False):
    global _srv, _last_seen
    L.ensure_one()  # garante que existe pelo menos um layout
    url = f"http://{HOST}:{PORT}/"
    try:
        _srv = ThreadingHTTPServer((HOST, PORT), Handler)
    except OSError:
        print("editor ja esta rodando em", url)
        if open_browser:
            webbrowser.open(url)
        return
    print("editor em", url, "(Ctrl+C pra sair)" + (" - encerra sozinho ao fechar a pagina" if auto_exit else ""))
    _last_seen = time.time()
    if auto_exit:
        threading.Thread(target=_watchdog, daemon=True).start()
    if open_browser:
        threading.Timer(0.5, lambda: webbrowser.open(url)).start()
    try:
        _srv.serve_forever()
    except KeyboardInterrupt:
        pass
    _srv.server_close()


if __name__ == "__main__":
    serve(open_browser="--no-browser" not in sys.argv, auto_exit="--auto-exit" in sys.argv)
