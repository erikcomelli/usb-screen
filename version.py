"""
Versao do USB Screen, dados da tela Sobre e o aviso de versao nova (Releases do GitHub).

O aviso so consulta o GitHub quando REPO estiver preenchido (repositorio publico criado) e no maximo
uma vez a cada CHECK_EVERY_S; nada e baixado nem instalado sozinho: so mostra o aviso com o link.
"""
import json
import re
import threading
import time
import urllib.request

VERSION = "1.0.2"
COPYRIGHT = "Copyright (C) 2026 Erik Comelli"
REPO = "erikcomelli/usb-screen"  # "dono/repositorio" no GitHub; vazio = sem aviso de versao nova

UPDATE_CHECK = True

CHECK_EVERY_S = 6 * 3600
_cache = {"t": 0.0, "data": None}
_lock = threading.Lock()


def repo_url() -> str:
    return f"https://github.com/{REPO}" if REPO else ""


def _parse(v: str):
    nums = [int(x) for x in re.findall(r"\d+", v or "")[:3]]
    return tuple(nums + [0] * (3 - len(nums)))


def newer(latest: str, current: str = None) -> bool:
    return _parse(latest) > _parse(VERSION if current is None else current)


def check(force: bool = False) -> dict:
    """{"enabled", "current", "latest", "newer", "url", "error"}; usa cache pra nao consultar toda hora."""
    base = {"enabled": bool(UPDATE_CHECK and REPO), "current": VERSION, "latest": None, "newer": False,
            "url": repo_url() + "/releases/latest" if REPO else "", "error": None}
    if not base["enabled"]:
        return base
    with _lock:
        if not force and _cache["data"] and time.time() - _cache["t"] < CHECK_EVERY_S:
            return _cache["data"]
        req = urllib.request.Request(f"https://api.github.com/repos/{REPO}/releases/latest",
                                     headers={"User-Agent": f"USBScreen/{VERSION}", "Accept": "application/vnd.github+json"})
        try:
            with urllib.request.urlopen(req, timeout=8) as r:
                rel = json.load(r)
            tag = rel.get("tag_name") or ""
            base.update(latest=tag.lstrip("vV"), newer=newer(tag), url=rel.get("html_url") or base["url"])
        except Exception as e:  # sem internet, sem release publicada ainda...: so nao avisa
            base["error"] = str(e)[:200]
        _cache.update(t=time.time(), data=base)
        return base


def about() -> dict:
    import support
    return {"name": "USB Screen", "version": VERSION, "copyright": COPYRIGHT, "license": "GPL-3.0-or-later",
            "repo": repo_url(), "support": support.ENABLED, "update_check": bool(UPDATE_CHECK and REPO)}


if __name__ == "__main__":
    assert newer("v1.0.1", "1.0.0") and not newer("1.0.0", "1.0.0") and newer("2", "1.9.9")
    print(about(), check())
