"""
Abre o editor da USB Screen como aplicativo (janela do Edge sem barra de endereco/abas).

1. Sobe o servidor do editor sem janela (se ainda nao estiver rodando), com --auto-exit:
   ele se desliga sozinho quando a janela do editor fecha.
2. Espera o servidor responder.
3. Abre o Edge em modo aplicativo apontando pro editor.
4. Acha a janela nova e:
   - poe o icone da USB Screen (barra de titulo, Alt+Tab) e uma identidade propria na barra de
     tarefas (AppUserModelID + icone), senao o Windows mostra o globo do Edge;
   - posiciona e dimensiona (o Edge ignora --window-size quando ja esta aberto).

Usado pelos atalhos "USB Screen" (Menu Iniciar) e "USBScreen" (Area de Trabalho).
"""
import os
import subprocess
import sys
import time
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from appdirs import APP_DIR as BASE, icon_path, resource, shortcut_target, self_cmd  # noqa: E402

URL = "http://127.0.0.1:8765/"
APP_URL = URL + "editor"
TITLE = "USB Screen"
ICON = resource("usbscreen.ico")
APP_ID = "Erik.USBScreen.Editor"
X, Y, W, H = 10, 10, 1241, 1012   # posicao e tamanho padrao da janela
EDGE = [r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"]
NO_WINDOW = 0x08000000  # CREATE_NO_WINDOW
DETACHED = 0x00000008   # DETACHED_PROCESS


def server_up() -> bool:
    try:
        with urllib.request.urlopen(URL + "api/layouts", timeout=0.5) as r:
            return r.status == 200
    except Exception:
        return False


def editor_windows():
    import win32gui
    out = []
    win32gui.EnumWindows(lambda h, _: out.append(h) if win32gui.IsWindowVisible(h)
                         and win32gui.GetWindowText(h).startswith(TITLE) else None, None)
    return out


def style_window(hwnd):
    """Icone, identidade na barra de tarefas, posicao e tamanho."""
    import win32con
    import win32gui
    try:
        import pythoncom
        from win32com.propsys import propsys, pscon
        store = propsys.SHGetPropertyStoreForWindow(hwnd, propsys.IID_IPropertyStore)
        exe, args = shortcut_target("app")
        cmd = f'"{exe}" {args}'
        for key, val in ((pscon.PKEY_AppUserModel_ID, APP_ID),
                         (pscon.PKEY_AppUserModel_RelaunchIconResource, icon_path() + ",0"),
                         (pscon.PKEY_AppUserModel_RelaunchCommand, cmd),
                         (pscon.PKEY_AppUserModel_RelaunchDisplayNameResource, "USB Screen")):
            store.SetValue(key, propsys.PROPVARIANTType(val, pythoncom.VT_LPWSTR))
        store.Commit()
    except Exception:
        pass
    try:
        flags = win32con.LR_LOADFROMFILE
        big = win32gui.LoadImage(0, ICON, win32con.IMAGE_ICON, 32, 32, flags)
        small = win32gui.LoadImage(0, ICON, win32con.IMAGE_ICON, 16, 16, flags)
        win32gui.SendMessage(hwnd, win32con.WM_SETICON, win32con.ICON_BIG, big)
        win32gui.SendMessage(hwnd, win32con.WM_SETICON, win32con.ICON_SMALL, small)
    except Exception:
        pass
    try:
        win32gui.ShowWindow(hwnd, win32con.SW_RESTORE)
        win32gui.SetWindowPos(hwnd, 0, X, Y, W, H, win32con.SWP_NOZORDER)
    except Exception:
        pass


def main(page: str = ""):
    """page: abre direto numa parte do editor (ex.: "support" = janela Apoiar)."""
    app_url = APP_URL + ("#" + page if page else "")
    if not server_up():
        subprocess.Popen(self_cmd("editor", "--no-browser", "--auto-exit"),
                         cwd=BASE, creationflags=NO_WINDOW | DETACHED, close_fds=True)
        for _ in range(50):  # ate 10 s
            if server_up():
                break
            time.sleep(0.2)
    edge = next((p for p in EDGE if os.path.exists(p)), None)
    if not edge:  # sem Edge: abre no navegador padrao
        import webbrowser
        webbrowser.open(URL + ("#" + page if page else ""))
        return
    try:
        before = set(editor_windows())
    except Exception:
        before = set()
    # perfil proprio do Edge: roda num processo separado, que respeita --window-size/--window-position ja na
    # criacao da janela (no perfil normal o Edge reusa o processo aberto e ignora isso -> janela nascia errada)
    profile = os.path.join(os.environ.get("LOCALAPPDATA", BASE), "USBScreen", "edge")
    subprocess.Popen([edge, f"--user-data-dir={profile}", f"--app={app_url}",
                      f"--window-size={W},{H}", f"--window-position={X},{Y}",
                      "--no-first-run", "--no-default-browser-check", "--disable-sync",
                      "--disable-features=msEdgeSidebarV2,msUndersideButton,msHubAppsWithContentAction"], close_fds=True)
    try:
        import win32con
        import win32gui
        h = None
        for _ in range(500):  # ate 15 s pela janela nova (checa a cada 30 ms pra pegar antes de desenhar)
            new = [x for x in editor_windows() if x not in before]
            if new:
                h = new[0]
                break
            time.sleep(0.03)
        if h:
            style_window(h)  # icone + identidade; a posicao normalmente ja esta certa (nao pisca)
            stable, t0 = 0.0, time.time()
            while time.time() - t0 < 4 and stable < 0.6:
                time.sleep(0.05)
                r = win32gui.GetWindowRect(h)
                if (r[0], r[1], r[2] - r[0], r[3] - r[1]) != (X, Y, W, H):
                    style_window(h)
                    stable = 0.0
                else:
                    stable += 0.05
            style_window(h)
    except Exception:
        pass


if __name__ == "__main__":
    main()
