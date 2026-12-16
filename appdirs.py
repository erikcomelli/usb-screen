"""
Pastas e auto-chamada do USB Screen, rodando como script (python usbmon.py) ou como exe (PyInstaller).

APP_DIR  - pasta dos dados do usuario (layouts/, config/). No exe: a pasta do USBScreen.exe.
RES_DIR  - recursos embutidos (editor.html, usbscreen.ico). No exe: a pasta interna do PyInstaller.
self_cmd - linha de comando pra o programa iniciar a si mesmo num modo (dashboard, editor, app...).
"""
import os
import sys

FROZEN = bool(getattr(sys, "frozen", False))
SRC_DIR = os.path.dirname(os.path.abspath(__file__))
APP_DIR = os.path.dirname(os.path.abspath(sys.executable)) if FROZEN else SRC_DIR
RES_DIR = getattr(sys, "_MEIPASS", SRC_DIR) if FROZEN else SRC_DIR
EXE = os.path.abspath(sys.executable) if FROZEN else None


def resource(name: str) -> str:
    """Arquivo embutido (editor.html, usbscreen.ico). Prefere uma copia ao lado do exe, se existir."""
    side = os.path.join(APP_DIR, name)
    return side if os.path.exists(side) else os.path.join(RES_DIR, name)


def pythonw() -> str:
    pw = os.path.join(os.path.dirname(sys.executable), "pythonw.exe")
    return pw if os.path.exists(pw) else sys.executable


def self_cmd(*args) -> list:
    """Comando pra iniciar o USB Screen num modo: no exe, USBScreen.exe <args>; em script, pythonw usbmon.py <args>."""
    if FROZEN:
        return [EXE, *args]
    return [pythonw(), os.path.join(SRC_DIR, "usbmon.py"), *args]


def shortcut_target(*args):
    """(alvo, argumentos) pra um atalho do Windows que inicia o USB Screen num modo."""
    cmd = self_cmd(*args)
    quoted = " ".join(f'"{a}"' if (" " in a or "\\" in a) else a for a in cmd[1:])
    return cmd[0], quoted


def icon_path() -> str:
    return EXE if FROZEN else resource("usbscreen.ico")
