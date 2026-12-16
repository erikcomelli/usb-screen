"""
Layouts da USB Screen: um JSON por tema em layouts/<nome>.json (na pasta do programa).

Cada layout tem orientacao, brilho, cor de fundo e uma lista de widgets.
Widget = {"type": ..., "x", "y", "w", "h", ...campos do tipo}.
"""
import copy
import json
import os
import re
import time

from appdirs import APP_DIR as BASE_DIR  # no exe: a pasta do USBScreen.exe
LAYOUT_DIR = os.path.join(BASE_DIR, "layouts")
ACTIVE_FILE = os.path.join(LAYOUT_DIR, "active.txt")

SCREEN = {"portrait": (320, 480), "landscape": (480, 320),
          "portrait_rev": (320, 480), "landscape_rev": (480, 320)}  # tela padrao (3.5"); ver PANELS

# Tamanhos de tela (em retrato: largura x altura). O layout guarda qual usa ("panel"); se a tela ligada for de
# outro tamanho, a imagem e ajustada (escala, centralizada), entao todo layout funciona em qualquer tela.
PANELS = {
    "320x480": {"label": '3.5" (320x480)', "size": (320, 480)},
    "480x800": {"label": '5" (480x800)', "size": (480, 800)},
    "600x1024": {"label": '7" (600x1024)', "size": (600, 1024)},
    "480x480": {"label": '2.1" / 2.8" redonda (480x480)', "size": (480, 480)},
    "480x1920": {"label": '8.8" (480x1920)', "size": (480, 1920)},
    "80x160": {"label": '0.96" (80x160)', "size": (80, 160)},
}
DEFAULT_PANEL = "320x480"


def screen_size(lay: dict):
    """(largura, altura) do layout, conforme a tela escolhida e a orientacao."""
    w, h = PANELS.get(lay.get("panel"), PANELS[DEFAULT_PANEL])["size"]
    return (h, w) if str(lay.get("orientation", "portrait")).startswith("landscape") else (w, h)

# ---------------------------------------------------------------------------
# Limite do GIF. O display aceita ~250 KB/s. Um GIF de 160x120 tem 38 KB por frame
# cheio: no pior caso (muda tudo) 6,5 fps, com fundo parado ~10 fps (teto do GIF),
# e ainda sobra banda pro relogio e barras atualizarem a cada segundo sem engasgar.
# ---------------------------------------------------------------------------
GIF_MAX_W = 200
GIF_MAX_H = 160
GIF_MAX_AREA = 160 * 120
GIF_MAX_FPS = 10
BYTES_PER_SEC = 250_000

WIDGET_TYPES = {
    # hour: "system" = 12 ou 24 h conforme o Windows da pessoa; "24"; "12" (troca o %H do formato e poe AM/PM)
    "clock":  {"w": 320, "h": 50, "format": "%H:%M:%S", "hour": "system", "font": 44, "bold": True, "color": "#ebebeb", "align": "center"},
    "date":   {"w": 320, "h": 20, "format": "%a %d/%m/%Y", "font": 14, "bold": False, "color": "#8c8c96", "align": "center"},
    "text":   {"w": 150, "h": 24, "source": "cpu.pct", "label": "", "format": "", "font": 17, "bold": False, "color": "#ebebeb", "align": "left", "hide_empty": False, "alert_colors": True, "scroll": False},
    "bar":   {"w": 296, "h": 40, "source": "cpu.pct", "label": "CPU", "color": "#ff7828", "font": 20, "show_value": True, "sub": "", "hide_empty": False, "alert_colors": True, "text_color": "#ebebeb", "track": "#282832"},
    "arc":    {"w": 100, "h": 100, "source": "cpu.pct", "label": "CPU", "color": "#ff7828", "font": 22, "thickness": 10, "hide_empty": False, "alert_colors": True, "text_color": "#ebebeb", "track": "#282832"},
    "ring":   {"w": 100, "h": 100, "source": "cpu.pct", "label": "CPU", "color": "#ff7828", "font": 22, "thickness": 10, "hide_empty": False, "alert_colors": True, "text_color": "#ebebeb", "track": "#282832"},
    "graph":  {"w": 296, "h": 60, "source": "cpu.pct", "label": "", "color": "#50a0ff", "bg": "#181820", "fill": True, "seconds": 60, "hide_empty": False, "alert_colors": True, "text_color": "#ebebeb"},
    "cores":  {"w": 296, "h": 16, "color": "#ff7828"},
    "box":    {"w": 100, "h": 50, "fill": "#1e1e28", "outline": "", "radius": 6, "margin": 8, "hide_empty": False},
    "image":  {"w": 160, "h": 120, "file": "", "fit": True, "align": "center", "valign": "middle"},
    "weather": {"w": 296, "h": 100, "font": 44, "color": "#ffffff", "sub_color": "#8c8c96", "icon_style": "lucide",
                "show_cond": True, "show_minmax": True, "orient": "auto"},
    "forecast": {"w": 296, "h": 96, "days": 5, "skip_today": False, "font": 14, "color": "#ffffff",
                 "sub_color": "#8c8c96", "icon_style": "lucide", "orient": "auto"},
    "weather_icon": {"w": 80, "h": 80, "day": 0, "color": "#ffffff", "icon_style": "lucide"},
    # "tocando agora" (media.py): completo, ou em pecas soltas (capa, texto, barra de progresso)
    "media": {"w": 296, "h": 90, "bg": "", "font": 18, "color": "#ffffff", "sub_color": "#8c8c96", "accent": "#1db954",
              "track": "#2a2a34", "show_cover": True, "show_artist": True, "show_app": False, "show_progress": True,
              "hide_empty": False, "orient": "auto", "scroll": True},
    "media_cover": {"w": 90, "h": 90, "radius": 8, "fit": "smart"},
    "media_value": {"w": 200, "h": 30, "field": "title", "font": 22, "bold": True, "color": "#ffffff", "align": "left",
                    "hide_empty": False, "scroll": True},
    "media_progress": {"w": 200, "h": 6, "color": "#1db954", "track": "#2a2a34", "hide_empty": False},
    # equalizador de verdade (audio.py): barras pelo som que sai no PC. style "bars" ou "mirror" (espelhado no meio)
    "spectrum": {"w": 272, "h": 40, "bars": 32, "color": "#4fc3f7", "peaks": True, "peak_color": "#ffffff",
                 "track": "", "style": "bars"},
    # um dado de clima solto (temperatura, max/min, condicao, chuva...): a fonte se ajusta pra caber na caixa
    "weather_value": {"w": 120, "h": 44, "field": "temp", "day": 0, "font": 36, "bold": True, "color": "#ffffff",
                      "align": "center"},
    "gif":    {"w": 160, "h": 120, "file": "", "fit": True, "align": "center", "valign": "middle"},
}

DEFAULT_LAYOUT = {
    "name": "default",
    "panel": "320x480",  # tamanho de tela do layout (PANELS)
    "orientation": "portrait",
    "brightness": 80,
    "background": "#0c0c12",
    "theme": "",  # "" = segue o tema global; nome de tema = usa sempre esse (themes.py)
    "interval": 1.0,
    "category": "",  # "" = normal, "game" = modo jogo, "music" = modo musica (secoes no editor; ver CATEGORIES)
    "widgets": [
        {"type": "clock", "x": 0, "y": 4, "w": 320, "h": 50},
        {"type": "date", "x": 0, "y": 56, "w": 320, "h": 20},
        {"type": "bar", "x": 12, "y": 82, "w": 296, "h": 40, "source": "cpu.pct", "label": "CPU", "color": "#ff7828", "sub": "cpu.temp"},
        {"type": "cores", "x": 12, "y": 124, "w": 296, "h": 14, "color": "#ff7828"},
        {"type": "bar", "x": 12, "y": 148, "w": 296, "h": 40, "source": "gpu.pct", "label": "GPU", "color": "#dc3232", "sub": "gpu.temp"},
        {"type": "bar", "x": 12, "y": 194, "w": 296, "h": 40, "source": "ram.pct", "label": "RAM", "color": "#50a0ff", "sub": "ram.used"},
        {"type": "bar", "x": 12, "y": 240, "w": 296, "h": 40, "source": "disk.pct", "label": "DISCO", "color": "#78dc78", "sub": "disk.io"},
        {"type": "text", "x": 12, "y": 288, "w": 60, "h": 24, "source": "", "label": "REDE", "font": 20, "bold": True, "color": "#c878ff"},
        {"type": "text", "x": 72, "y": 292, "w": 236, "h": 20, "source": "net.io", "font": 14, "align": "right"},
        {"type": "text", "x": 12, "y": 318, "w": 150, "h": 20, "source": "uptime", "label": "uptime ", "font": 14, "color": "#8c8c96"},
        {"type": "text", "x": 160, "y": 318, "w": 148, "h": 20, "source": "fps", "label": "FPS ", "font": 14, "color": "#8c8c96", "align": "right"},
        {"type": "gif", "x": 80, "y": 350, "w": 160, "h": 120, "file": "samples/gifs/fan.gif"},
    ],
}

_COLOR_RE = re.compile(r"^#[0-9a-fA-F]{6}$")
_ROLE_RE = re.compile(r"^@(bg|card|accent|text|sub|track|accent2)$")  # cor do tema (themes.py)


def file_path(p: str) -> str:
    """Caminho de imagem/GIF de um widget. Relativo (ex.: samples/gifs/radar.gif) = a partir da pasta do
    programa, pra os exemplos que vem junto funcionarem em qualquer PC; absoluto fica como esta."""
    if not p or os.path.isabs(p):
        return p
    return os.path.join(BASE_DIR, p)

def clamp_gif(w: int, h: int):
    """Reduz (w, h) proporcionalmente ate caber nos limites do GIF."""
    w, h = max(16, int(w)), max(16, int(h))
    if w > GIF_MAX_W:
        h = max(16, int(h * GIF_MAX_W / w)); w = GIF_MAX_W
    if h > GIF_MAX_H:
        w = max(16, int(w * GIF_MAX_H / h)); h = GIF_MAX_H
    if w * h > GIF_MAX_AREA:
        k = (GIF_MAX_AREA / (w * h)) ** 0.5
        w, h = max(16, int(w * k)), max(16, int(h * k))
    return w, h


def gif_fps_estimate(w: int, h: int) -> float:
    """fps no pior caso (todo frame muda), deixando 25% da banda pros outros widgets."""
    return min(GIF_MAX_FPS, BYTES_PER_SEC * 0.75 / max(1, w * h * 2))


# "Mostrar quando": qualquer widget pode ter uma condicao (fonte de dado + operador + valor). Caixa escondida
# pela condicao esconde junto os filhos. Operadores: has (tem valor), empty, gt, lt, eq, ne.
WHEN_KEYS = ("when_source", "when_op", "when_value")
WHEN_OPS = ("has", "empty", "gt", "lt", "eq", "ne")


def when_ok(w: dict, data) -> bool:
    src = w.get("when_source")
    if not src:
        return True
    v = data.get(src)
    has = v is not None and str(v).strip() not in ("", "--")
    op = w.get("when_op") or "has"
    if op == "has":
        return has
    if op == "empty":
        return not has
    if not has:
        return False
    ref = str(w.get("when_value", "")).strip()
    try:
        a, b = float(v), float(ref.replace(",", "."))
        num = True
    except (TypeError, ValueError):
        a, b, num = str(v).strip().lower(), ref.lower(), False
    if op in ("gt", "lt"):
        return num and (a > b if op == "gt" else a < b)
    if op == "eq":
        return a == b
    if op == "ne":
        return a != b
    return True


CATEGORIES = ("", "game", "music")
MODES = CATEGORIES[1:]  # secoes de settings.json com {"layout": ...} que trocam a tela sozinhas


def normalize(layout: dict) -> dict:
    """Preenche defaults, valida tipos, limita GIF e posicoes."""
    lay = copy.deepcopy(DEFAULT_LAYOUT)
    lay["widgets"] = []
    for k in ("name", "orientation", "brightness", "background", "interval", "category", "panel", "theme"):
        if k in layout:
            lay[k] = layout[k]
    if not isinstance(lay.get("theme"), str):
        lay["theme"] = ""
    if lay.get("category") not in CATEGORIES:
        lay["category"] = ""
    if lay["orientation"] not in SCREEN:
        lay["orientation"] = "portrait"
    if lay.get("panel") not in PANELS:
        lay["panel"] = DEFAULT_PANEL
    W, H = screen_size(lay)
    lay["brightness"] = max(0, min(100, int(lay.get("brightness", 80))))
    lay["interval"] = max(0.2, float(lay.get("interval", 1.0)))
    if not (_COLOR_RE.match(str(lay["background"])) or _ROLE_RE.match(str(lay["background"]))):
        lay["background"] = "#0c0c12"
    for i, wd in enumerate(layout.get("widgets", [])):
        t = wd.get("type")
        if t not in WIDGET_TYPES:
            continue
        n = dict(WIDGET_TYPES[t])
        n.update({k: v for k, v in wd.items() if k in n or k in ("x", "y", "w", "h", "id", "visible", "name") + WHEN_KEYS})
        if isinstance(n.get("name"), str) and n["name"].strip():  # nome dado pelo usuario (lista do editor)
            n["name"] = n["name"].strip()[:40]
        else:
            n.pop("name", None)
        if not n.get("when_source"):  # sem condicao: nao guarda os campos vazios
            for k in WHEN_KEYS:
                n.pop(k, None)
        n["type"] = t
        n["id"] = str(n.get("id") or f"{t}{i}")
        n["visible"] = bool(n.get("visible", True))
        n["w"] = max(4, int(n.get("w", 50)))
        n["h"] = max(4, int(n.get("h", 20)))
        if t == "gif":
            n["w"], n["h"] = clamp_gif(n["w"], n["h"])
        n["w"] = min(n["w"], W)
        n["h"] = min(n["h"], H)
        n["x"] = max(0, min(W - n["w"], int(n.get("x", 0))))
        n["y"] = max(0, min(H - n["h"], int(n.get("y", 0))))
        lay["widgets"].append(n)
    return lay


CONFIG_DIR = os.path.join(BASE_DIR, "config")  # paletas, alertas, simulacao: nao sao layouts


def _path(name: str) -> str:
    name = re.sub(r"[^\w\- ]", "", name).strip() or "default"
    return os.path.join(LAYOUT_DIR, name + ".json")


def list_layouts():
    os.makedirs(LAYOUT_DIR, exist_ok=True)
    return sorted(f[:-5] for f in os.listdir(LAYOUT_DIR) if f.endswith(".json"))


def ensure_one():
    """Garante que existe pelo menos um layout (cria o padrao so se a pasta estiver vazia)."""
    names = list_layouts()
    if names:
        if active_name() not in names:
            set_active(names[0])
        return
    save("default", DEFAULT_LAYOUT)
    set_active("default")


def load(name: str) -> dict:
    p = _path(name)
    if not os.path.exists(p):
        names = list_layouts()
        if not names:
            ensure_one()
            names = list_layouts()
        if name == "default" or name == active_name():
            p = _path(names[0])  # ativo/padrao sumiu: usa o primeiro que existir
            name = names[0]
        else:
            raise FileNotFoundError(p)
    with open(p, encoding="utf-8") as f:
        lay = normalize(json.load(f))
    lay["name"] = name
    return lay


def save(name: str, layout: dict) -> str:
    os.makedirs(LAYOUT_DIR, exist_ok=True)
    lay = normalize(layout)
    lay["name"] = name
    p = _path(name)
    tmp = p + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(lay, f, indent=2, ensure_ascii=False)
    os.replace(tmp, p)
    return p


def mtime(name: str) -> float:
    try:
        return os.path.getmtime(_path(name))
    except OSError:
        return 0.0


_cat_cache = {}


def category_of(name: str) -> str:
    """Categoria do layout ("" normal ou um dos MODES) lendo so o JSON, com cache por mtime."""
    p = _path(name)
    try:
        mt = os.path.getmtime(p)
    except OSError:
        return ""
    c = _cat_cache.get(p)
    if c and c[0] == mt:
        return c[1]
    try:
        with open(p, encoding="utf-8") as f:
            cat = json.load(f).get("category", "") or ""
    except (OSError, ValueError, AttributeError):
        cat = ""
    _cat_cache[p] = (mt, cat)
    return cat


def active_name() -> str:
    """Layout padrao (o que fica na tela quando nenhum modo esta ativo). Nunca e um layout de modo:
    se active.txt apontar pra um (ex.: aplicado na tela antes da correcao), volta pro primeiro layout normal."""
    try:
        with open(ACTIVE_FILE, encoding="utf-8") as f:
            n = f.read().strip()
    except OSError:
        n = ""
    ok = bool(n) and os.path.exists(_path(n))
    if ok and not category_of(n):
        return n
    names = list_layouts()
    normals = [x for x in names if not category_of(x)]
    if ok and normals:  # era layout de modo (jogo, musica...): conserta o arquivo
        set_active(normals[0])
    return (normals or names or ["default"])[0]


# "Aplicar na tela" num layout de modo (jogo, musica...) so mostra ele por PREVIEW_S segundos pra conferir;
# o padrao nao muda e a tela volta sozinha. O dashboard le este arquivo (renderer.run_layout).
PREVIEW_S = 20


def _preview_file() -> str:
    return os.path.join(CONFIG_DIR, "preview.json")


def set_preview(name: str, seconds: float = PREVIEW_S):
    os.makedirs(CONFIG_DIR, exist_ok=True)
    with open(_preview_file(), "w", encoding="utf-8") as f:
        json.dump({"layout": name, "until": time.time() + seconds}, f)


def preview_name():
    """Layout em pre-visualizacao temporaria na tela, ou None."""
    try:
        with open(_preview_file(), encoding="utf-8") as f:
            d = json.load(f)
    except (OSError, ValueError):
        return None
    if not isinstance(d, dict) or time.time() > float(d.get("until", 0)) or not os.path.exists(_path(str(d.get("layout", "")))):
        return None
    return d["layout"]


def rename(old: str, new: str) -> str:
    """Renomeia o arquivo do layout; se era o ativo, o ativo passa a ser o novo nome."""
    src, dst = _path(old), _path(new)
    new = os.path.basename(dst)[:-5]
    if not os.path.exists(src):
        raise FileNotFoundError(src)
    if os.path.exists(dst) and os.path.normcase(src) != os.path.normcase(dst):
        raise FileExistsError(f"ja existe um layout chamado '{new}'")
    was_active = active_name() == old
    with open(src, encoding="utf-8") as f:
        data = json.load(f)
    data["name"] = new
    tmp = dst + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    if os.path.normcase(src) != os.path.normcase(dst):
        os.remove(src)
    os.replace(tmp, dst)
    if was_active:
        set_active(new)
    for mode in MODES:
        if load_settings()[mode]["layout"] == old:
            save_settings({mode: {"layout": new}})
    return new


def set_active(name: str):
    os.makedirs(LAYOUT_DIR, exist_ok=True)
    with open(ACTIVE_FILE, "w", encoding="utf-8") as f:
        f.write(name)


# ---------------------------------------------------------------------------
# Alertas de temperatura: configuracao GLOBAL (vale pra qualquer layout)
# ---------------------------------------------------------------------------
SETTINGS_FILE = os.path.join(CONFIG_DIR, "settings.json")
DEFAULT_ALERTS = {
    "enabled": True,   # liga/desliga tudo
    "banner": True,    # tarja piscando no topo quando algo passa do critico
    "rotate": True,    # varios sensores criticos: alterna um por vez (1/X); False = todos juntos
    "thresholds": {    # fonte: [atencao, critico] em graus C
        "cpu.temp": [85, 90],
        "gpu.temp": [80, 85],
        "gpu.hotspot": [100, 105],
        "gpu.memtemp": [95, 100],
    },
    "warn_color": "#ffb020",
    "crit_color": "#ff3b3b",
}
_settings_cache = {"mtime": None, "data": None}
LANGUAGES = ("pt", "en", "es", "zh")  # idioma do editor, do painel e dos textos da propria USB Screen


def language() -> str:
    return load_settings()["language"]


# recursos que da pra ligar/desligar no editor (valem pra todos os layouts)
DEFAULT_FEATURES = {"media": True,       # ler o que esta tocando no Windows (aba Midia)
                    "rain_alert": True}  # tarja "chuva em ~N min" (aba Clima)


def load_settings() -> dict:
    """Le config/settings.json (com cache por mtime) e completa com os padroes."""
    try:
        mt = os.path.getmtime(SETTINGS_FILE)
    except OSError:
        mt = None
    if _settings_cache["data"] is not None and _settings_cache["mtime"] == mt:
        return _settings_cache["data"]
    alerts = copy.deepcopy(DEFAULT_ALERTS)
    language = "pt"
    game = {"layout": "", "enter_s": 3.0, "exit_s": 15.0}  # modo jogo: layout vazio = desligado
    # modo musica: layout vazio = desligado; need_artist = so entra se a midia tiver artista (ou canal, no YouTube)
    music = {"layout": "", "enter_s": 3.0, "exit_s": 15.0, "need_artist": True}
    weather = {}  # cidade escolhida no editor: {"name", "admin", "country", "lat", "lon"}
    features = dict(DEFAULT_FEATURES)
    if mt is not None:
        try:
            with open(SETTINGS_FILE, encoding="utf-8") as f:
                raw = json.load(f)
            if raw.get("language") in LANGUAGES:
                language = raw["language"]
            w = raw.get("weather", {})
            if isinstance(w, dict) and isinstance(w.get("lat"), (int, float)) and isinstance(w.get("lon"), (int, float)):
                weather = {k: w.get(k) for k in ("name", "admin", "country", "lat", "lon")}
            for k, v in (raw.get("features") or {}).items():
                if k in features and isinstance(v, bool):
                    features[k] = v
            g = raw.get("game", {})
            if isinstance(g.get("layout"), str):
                game["layout"] = g["layout"]
            for k in ("enter_s", "exit_s"):
                if isinstance(g.get(k), (int, float)) and g[k] >= 0:
                    game[k] = float(g[k])
            mu = raw.get("music", {})
            if isinstance(mu.get("layout"), str):
                music["layout"] = mu["layout"]
            for k in ("enter_s", "exit_s"):
                if isinstance(mu.get(k), (int, float)) and mu[k] >= 0:
                    music[k] = float(mu[k])
            if isinstance(mu.get("need_artist"), bool):
                music["need_artist"] = mu["need_artist"]
            a = raw.get("alerts", {})
            for k in ("enabled", "banner", "rotate", "warn_color", "crit_color"):
                if k in a:
                    alerts[k] = a[k]
            for k, v in a.get("thresholds", {}).items():
                if isinstance(v, list) and len(v) == 2:
                    alerts["thresholds"][k] = [float(v[0]), float(v[1])]
        except (OSError, ValueError, TypeError):
            pass
    data = {"alerts": alerts, "language": language, "game": game, "music": music,
            "weather": weather, "features": features}
    _settings_cache.update(mtime=mt, data=data)
    return data


def save_settings(data: dict) -> dict:
    """Grava so o que veio (alerts, language e/ou game), mantendo o resto."""
    os.makedirs(CONFIG_DIR, exist_ok=True)
    cur = load_settings()
    game, music = dict(cur["game"]), dict(cur["music"])
    if isinstance(data.get("game"), dict):
        game.update({k: v for k, v in data["game"].items() if k in game})
    if isinstance(data.get("music"), dict):
        music.update({k: v for k, v in data["music"].items() if k in music})
    out = {"alerts": data.get("alerts", cur["alerts"]),
           "language": data.get("language") if data.get("language") in LANGUAGES else cur["language"],
           "game": game,
           "music": music,
           "weather": data["weather"] if isinstance(data.get("weather"), dict) else cur["weather"],
           "features": {**cur["features"], **{k: v for k, v in (data.get("features") or {}).items()
                                              if k in DEFAULT_FEATURES and isinstance(v, bool)}}}
    tmp = SETTINGS_FILE + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2, ensure_ascii=False)
    os.replace(tmp, SETTINGS_FILE)
    _settings_cache["data"] = None
    return load_settings()
