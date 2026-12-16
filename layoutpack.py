"""
Exportar / importar layouts num arquivo unico (.usbscreen = zip).

Conteudo do zip:
  manifest.json   {"format": "usbscreen-layout", "version": 1, "name": ..., "files": {nome_no_zip: caminho_original}}
  layout.json     o layout, com os arquivos (GIF/imagem) apontando pra "files/<nome>"
  files/...       os GIFs e imagens usados pelo layout

Ao importar, os arquivos vao pra <pasta do app>/assets/<layout>/ e os caminhos sao reescritos.
"""
import io
import json
import os
import re
import zipfile

import layout as L

FORMAT = "usbscreen-layout"
EXT = ".usbscreen"
EXPORT_DIR = os.path.join(L.BASE_DIR, "exports")
ASSETS_DIR = os.path.join(L.BASE_DIR, "assets")
MAX_IMPORT = 64 * 1024 * 1024  # 64 MB: bem mais que qualquer layout + GIFs da tela de 320x480


def _safe_name(s: str) -> str:
    s = re.sub(r"[^A-Za-z0-9._-]+", "-", s or "").strip("-.")
    return s or "layout"


def export(name: str) -> str:
    """Gera exports/<name>.usbscreen e devolve o caminho."""
    lay = L.load(name)
    files, used = {}, set()
    for w in lay.get("widgets", []):
        f = w.get("file")
        if not f:
            continue
        f = L.file_path(f)
        if not os.path.isfile(f):
            continue  # arquivo sumiu: o widget vai sem ele (o editor mostra o aviso de arquivo faltando)
        base = _safe_name(os.path.basename(f))
        stem, ext = os.path.splitext(base)
        arc, k = base, 2
        while arc in used and files.get("files/" + arc) != f:
            arc, k = f"{stem}-{k}{ext}", k + 1
        used.add(arc)
        files["files/" + arc] = f
        w["file"] = "files/" + arc
    os.makedirs(EXPORT_DIR, exist_ok=True)
    out = os.path.join(EXPORT_DIR, _safe_name(name) + EXT)
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("manifest.json", json.dumps({"format": FORMAT, "version": 1, "name": name,
                                                "files": {k: os.path.basename(v) for k, v in files.items()}},
                                               ensure_ascii=False, indent=2))
        z.writestr("layout.json", json.dumps(lay, ensure_ascii=False, indent=2))
        for arc, src in files.items():
            z.write(src, arc)
    return out


def import_bytes(data: bytes, filename: str = "") -> str:
    """Importa um .usbscreen; devolve o nome do layout criado (com sufixo -2, -3... se o nome ja existir)."""
    if len(data) > MAX_IMPORT:
        raise ValueError("arquivo grande demais")
    try:
        z = zipfile.ZipFile(io.BytesIO(data))
    except zipfile.BadZipFile:
        raise ValueError("nao e um arquivo .usbscreen valido")
    with z:
        names = set(z.namelist())
        if "layout.json" not in names:
            raise ValueError("nao e um arquivo .usbscreen valido (falta layout.json)")
        man = json.loads(z.read("manifest.json")) if "manifest.json" in names else {}
        if man and man.get("format") != FORMAT:
            raise ValueError("formato desconhecido")
        lay = json.loads(z.read("layout.json"))
        if not isinstance(lay, dict) or not isinstance(lay.get("widgets"), list):
            raise ValueError("layout invalido")
        base = _safe_name(man.get("name") or os.path.splitext(os.path.basename(filename))[0])
        name, k = base, 2
        while os.path.exists(L._path(name)):
            name, k = f"{base}-{k}", k + 1
        dest = os.path.join(ASSETS_DIR, name)
        for w in lay["widgets"]:
            f = w.get("file")
            if not isinstance(f, str) or not f.startswith("files/"):
                continue
            arc = f
            if arc not in names:
                w["file"] = ""
                continue
            fname = _safe_name(os.path.basename(arc))  # nunca usa caminho vindo do zip (sem ../)
            os.makedirs(dest, exist_ok=True)
            target = os.path.join(dest, fname)
            with open(target, "wb") as fh:
                fh.write(z.read(arc))
            w["file"] = target.replace("\\", "/")
    L.save(name, lay)
    return name
