"""
Avisa quando o Windows vai desligar / reiniciar / fazer logoff.

Um processo pythonw nao tem console nem janela, entao nao recebe nada do Windows na hora
de desligar. Aqui criamos uma janela invisivel numa thread so pra receber WM_QUERYENDSESSION
e WM_ENDSESSION e chamar o callback (que apaga a USB Screen).
"""
import ctypes
import ctypes.wintypes as wt
import threading

WM_DESTROY = 0x0002
WM_CLOSE = 0x0010
WM_QUERYENDSESSION = 0x0011
WM_ENDSESSION = 0x0016
CLASS_NAME = "UsbMonShutdownListener"

user32 = ctypes.windll.user32
kernel32 = ctypes.windll.kernel32

WNDPROC = ctypes.WINFUNCTYPE(ctypes.c_ssize_t, wt.HWND, ctypes.c_uint, wt.WPARAM, wt.LPARAM)


class WNDCLASSW(ctypes.Structure):
    _fields_ = [
        ("style", ctypes.c_uint), ("lpfnWndProc", WNDPROC), ("cbClsExtra", ctypes.c_int),
        ("cbWndExtra", ctypes.c_int), ("hInstance", wt.HINSTANCE), ("hIcon", wt.HICON),
        ("hCursor", wt.HANDLE), ("hbrBackground", wt.HBRUSH), ("lpszMenuName", wt.LPCWSTR),
        ("lpszClassName", wt.LPCWSTR),
    ]


user32.DefWindowProcW.argtypes = [wt.HWND, ctypes.c_uint, wt.WPARAM, wt.LPARAM]
user32.DefWindowProcW.restype = ctypes.c_ssize_t
user32.CreateWindowExW.argtypes = [wt.DWORD, wt.LPCWSTR, wt.LPCWSTR, wt.DWORD, ctypes.c_int, ctypes.c_int,
                                   ctypes.c_int, ctypes.c_int, wt.HWND, wt.HMENU, wt.HINSTANCE, wt.LPVOID]
user32.CreateWindowExW.restype = wt.HWND
user32.RegisterClassW.argtypes = [ctypes.POINTER(WNDCLASSW)]
user32.GetMessageW.argtypes = [ctypes.POINTER(wt.MSG), wt.HWND, ctypes.c_uint, ctypes.c_uint]
kernel32.GetModuleHandleW.restype = wt.HMODULE

_keep = []  # mantem o wndproc vivo (senao o GC coleta e o Windows chama ponteiro invalido)


def start(callback, name: str = CLASS_NAME):
    """Inicia a thread com a janela invisivel. callback() roda na thread da janela."""
    ready = threading.Event()

    def run():
        def wndproc(hwnd, msg, wp, lp):
            if msg in (WM_QUERYENDSESSION, WM_ENDSESSION, WM_CLOSE):
                try:
                    callback()
                except Exception:
                    pass
                return 1 if msg == WM_QUERYENDSESSION else 0
            if msg == WM_DESTROY:
                user32.PostQuitMessage(0)
                return 0
            return user32.DefWindowProcW(hwnd, msg, wp, lp)

        proc = WNDPROC(wndproc)
        _keep.append(proc)
        wc = WNDCLASSW()
        wc.lpfnWndProc = proc
        wc.lpszClassName = name
        wc.hInstance = kernel32.GetModuleHandleW(None)
        user32.RegisterClassW(ctypes.byref(wc))
        hwnd = user32.CreateWindowExW(0, name, "usbmon", 0, 0, 0, 0, 0, None, None, wc.hInstance, None)
        ready.set()
        if not hwnd:
            return
        msg = wt.MSG()
        while user32.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
            user32.TranslateMessage(ctypes.byref(msg))
            user32.DispatchMessageW(ctypes.byref(msg))

    threading.Thread(target=run, daemon=True, name="win-shutdown-listener").start()
    ready.wait(2)


def simulate(name: str = CLASS_NAME) -> bool:
    """Pra teste: manda WM_QUERYENDSESSION + WM_ENDSESSION pra janela do dashboard."""
    hwnd = user32.FindWindowW(name, None)
    if not hwnd:
        return False
    user32.SendMessageW(hwnd, WM_QUERYENDSESSION, 0, 0)
    user32.SendMessageW(hwnd, WM_ENDSESSION, 1, 0)
    return True


if __name__ == "__main__":
    import sys
    if "--simulate" in sys.argv:
        print("simulado" if simulate() else "dashboard nao encontrado")
