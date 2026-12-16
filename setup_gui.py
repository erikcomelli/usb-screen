"""
Painel "USB Screen": instalacao e controle (abre quando o USBScreen.exe e executado sem argumentos).

- Atalhos: iniciar com o Windows (dashboard), Area de Trabalho e Menu Iniciar (editor).
- Dependencias: LibreHardwareMonitor (temperaturas/GPU) e RTSS (FPS). Instala pelo winget ou
  abre a pagina de download; grava a config do LibreHardwareMonitor (servidor web na 8085).
- USB Screen: iniciar / parar o dashboard e abrir o editor.
"""
import glob
import os
import shutil
import subprocess
import threading
import tkinter as tk
import urllib.request
import webbrowser
from tkinter import messagebox, ttk

from appdirs import APP_DIR, icon_path, resource, self_cmd, shortcut_target

LHM_URL = "https://github.com/LibreHardwareMonitor/LibreHardwareMonitor/releases/latest"
RTSS_URL = "https://www.guru3d.com/download/rtss-rivatuner-statistics-server-download/"
LHM_WINGET = "LibreHardwareMonitor.LibreHardwareMonitor"
RTSS_WINGET = "Guru3D.RTSS"
RTSS_EXE = [r"C:\Program Files (x86)\RivaTuner Statistics Server\RTSS.exe",
            r"C:\Program Files\RivaTuner Statistics Server\RTSS.exe"]
LHM_CONFIG = """<?xml version="1.0" encoding="utf-8"?>
<configuration>
  <appSettings>
    <add key="runWebServerMenuItem" value="true" />
    <add key="listenerPort" value="8085" />
    <add key="startMinMenuItem" value="true" />
    <add key="minTrayMenuItem" value="true" />
    <add key="minCloseMenuItem" value="true" />
    <add key="gpuMenuItem" value="true" />
    <add key="cpuMenuItem" value="true" />
    <add key="mainboardMenuItem" value="true" />
    <add key="memoryMenuItem" value="true" />
    <add key="hddMenuItem" value="true" />
  </appSettings>
</configuration>
"""

# textos do painel: portugues -> [en, es, zh] (idioma em config/settings.json, o mesmo do editor)
_T = {
 "USB Screen - instalação e controle": [
  "USB Screen - setup and control",
  "USB Screen - instalación y control",
  "USB Screen - 安装与控制"
 ],
 "Pasta do programa e dos layouts:": [
  "Program and layouts folder:",
  "Carpeta del programa y de los diseños:",
  "程序与布局文件夹："
 ],
 "Iniciar": [
  "Start",
  "Iniciar",
  "启动"
 ],
 "Parar": [
  "Stop",
  "Detener",
  "停止"
 ],
 "Abrir editor": [
  "Open editor",
  "Abrir editor",
  "打开编辑器"
 ],
 " Atalhos ": [
  " Shortcuts ",
  " Accesos directos ",
  " 快捷方式 "
 ],
 "Aplicar atalhos": [
  "Apply shortcuts",
  "Aplicar accesos",
  "应用快捷方式"
 ],
 " Dependências (opcionais) ": [
  " Dependencies (optional) ",
  " Dependencias (opcionales) ",
  " 依赖项（可选） "
 ],
 "Instalar (winget)": [
  "Install (winget)",
  "Instalar (winget)",
  "安装 (winget)"
 ],
 "Página de download": [
  "Download page",
  "Página de descarga",
  "下载页面"
 ],
 "Abrir": [
  "Open",
  "Abrir",
  "打开"
 ],
 "Depois de instalar: abra pelo botão Abrir (pede administrador) e marque Options > Run On Windows Startup. O servidor web na porta 8085 já vem configurado.": [
  "After installing: open it with the Open button (asks for administrator) and check Options > Run On Windows Startup. The web server on port 8085 is configured automatically.",
  "Después de instalar: ábrelo con el botón Abrir (pide administrador) y marca Options > Run On Windows Startup. El servidor web en el puerto 8085 ya viene configurado.",
  "安装后：点击“打开”（需要管理员权限），并勾选 Options > Run On Windows Startup。8085 端口的网页服务器已自动配置。"
 ],
 "Depois de instalar: na janela do RTSS, ligue \"Start with Windows\".": [
  "After installing: in the RTSS window, turn on \"Start with Windows\".",
  "Después de instalar: en la ventana de RTSS, activa \"Start with Windows\".",
  "安装后：在 RTSS 窗口中开启“Start with Windows”。"
 ],
 "Sem as dependências a USB Screen funciona, mas sem temperaturas e sem FPS.": [
  "Without the dependencies the USB Screen works, but without temperatures and FPS.",
  "Sin las dependencias la USB Screen funciona, pero sin temperaturas ni FPS.",
  "没有这些依赖项 USB Screen 也能运行，但不显示温度和帧率。"
 ],
 "Atalhos atualizados.": [
  "Shortcuts updated.",
  "Accesos directos actualizados.",
  "快捷方式已更新。"
 ],
 "Não consegui criar os atalhos:": [
  "Could not create the shortcuts:",
  "No se pudieron crear los accesos directos:",
  "无法创建快捷方式："
 ],
 "O winget não está disponível neste Windows. Use o botão Página de download.": [
  "winget is not available on this Windows. Use the Download page button.",
  "winget no está disponible en este Windows. Usa el botón Página de descarga.",
  "此 Windows 上没有 winget。请使用“下载页面”按钮。"
 ],
 "Ainda não está instalado. Use Instalar ou Página de download.": [
  "Not installed yet. Use Install or Download page.",
  "Aún no está instalado. Usa Instalar o Página de descarga.",
  "尚未安装。请使用“安装”或“下载页面”。"
 ],
 "Rodando": [
  "Running",
  "En ejecución",
  "运行中"
 ],
 "Parada": [
  "Stopped",
  "Detenida",
  "已停止"
 ],
 "Atenção: o UsbMonitor.exe original está aberto e disputa a porta da tela. Feche-o.": [
  "Warning: the original UsbMonitor.exe is open and competing for the screen port. Close it.",
  "Atención: el UsbMonitor.exe original está abierto y compite por el puerto de la pantalla. Ciérralo.",
  "注意：原版 UsbMonitor.exe 正在运行并占用屏幕端口，请将其关闭。"
 ],
 "não instalado": [
  "not installed",
  "no instalado",
  "未安装"
 ],
 "instalado, rodando": [
  "installed, running",
  "instalado, en ejecución",
  "已安装，运行中"
 ],
 "instalado, mas fechado (abra como administrador)": [
  "installed, but closed (open as administrator)",
  "instalado, pero cerrado (ábrelo como administrador)",
  "已安装，但未运行（请以管理员身份打开）"
 ],
 "instalado, mas fechado": [
  "installed, but closed",
  "instalado, pero cerrado",
  "已安装，但未运行"
 ],
 "Iniciar a USB Screen junto com o Windows": [
  "Start the USB Screen with Windows",
  "Iniciar la USB Screen con Windows",
  "开机时启动 USB Screen"
 ],
 "Atalho do editor na Área de Trabalho (USBScreen)": [
  "Editor shortcut on the Desktop (USBScreen)",
  "Acceso directo del editor en el Escritorio (USBScreen)",
  "桌面编辑器快捷方式 (USBScreen)"
 ],
 "Atalho do editor no Menu Iniciar (USB Screen)": [
  "Editor shortcut in the Start Menu (USB Screen)",
  "Acceso directo del editor en el Menú Inicio (USB Screen)",
  "开始菜单编辑器快捷方式 (USB Screen)"
 ],
 "temperaturas de CPU/GPU, uso e VRAM da GPU": [
  "CPU/GPU temperatures, GPU usage and VRAM",
  "temperaturas de CPU/GPU, uso y VRAM de la GPU",
  "CPU/GPU 温度、GPU 使用率和显存"
 ],
 "FPS dos jogos e emuladores": [
  "FPS of games and emulators",
  "FPS de juegos y emuladores",
  "游戏和模拟器的帧率"
 ],
 "Idioma": [
  "Language",
  "Idioma",
  "语言"
 ]
}
_IDX = {"en": 0, "es": 1, "zh": 2}


def T(pt: str) -> str:
    try:
        import layout as L
        g = L.language()
    except Exception:
        g = "pt"
    return _T[pt][_IDX[g]] if g in _IDX and pt in _T else pt

NO_WINDOW = 0x08000000
NEW_CONSOLE = 0x00000010
DETACHED = 0x00000008


# ---------------------------------------------------------------------------
# atalhos
# ---------------------------------------------------------------------------
def _folders():
    from win32com.shell import shell, shellcon
    return {
        "startup": shell.SHGetFolderPath(0, shellcon.CSIDL_STARTUP, None, 0),
        "desktop": shell.SHGetFolderPath(0, shellcon.CSIDL_DESKTOPDIRECTORY, None, 0),
        "menu": shell.SHGetFolderPath(0, shellcon.CSIDL_PROGRAMS, None, 0),
    }


SHORTCUTS = {  # chave: (pasta, nome do arquivo, modo, nomes antigos a substituir)
    "startup": ("startup", "USB Screen.lnk", "dashboard", ["USB Screen (telinha).lnk", "Telinha USB (dashboard).lnk"]),
    "desktop": ("desktop", "USBScreen.lnk", "app", []),
    "menu": ("menu", "USB Screen.lnk", "app", ["Telinha USB.lnk"]),
}


def shortcut_exists(key) -> bool:
    folder, name, _, old = SHORTCUTS[key]
    d = _folders()[folder]
    return any(os.path.exists(os.path.join(d, n)) for n in [name, *old])


def set_shortcut(key, on: bool):
    import win32com.client
    folder, name, mode, old = SHORTCUTS[key]
    d = _folders()[folder]
    for n in [name, *old]:
        p = os.path.join(d, n)
        if os.path.exists(p):
            os.remove(p)
    if not on:
        return
    target, args = shortcut_target(mode)
    sc = win32com.client.Dispatch("WScript.Shell").CreateShortcut(os.path.join(d, name))
    sc.TargetPath = target
    sc.Arguments = args
    sc.WorkingDirectory = APP_DIR
    sc.IconLocation = icon_path() + ",0"
    sc.Description = "USB Screen - tela Turing 3.5" if mode == "dashboard" else "USB Screen - editor de layouts"
    if mode == "dashboard":
        sc.WindowStyle = 7
    sc.Save()


# ---------------------------------------------------------------------------
# dependencias
# ---------------------------------------------------------------------------
def lhm_exe():
    pats = [os.path.expandvars(r"%LOCALAPPDATA%\Microsoft\WinGet\Packages\LibreHardwareMonitor.LibreHardwareMonitor_*\LibreHardwareMonitor.exe"),
            r"C:\Program Files\LibreHardwareMonitor\LibreHardwareMonitor.exe",
            r"C:\Program Files (x86)\LibreHardwareMonitor\LibreHardwareMonitor.exe",
            os.path.expandvars(r"%LOCALAPPDATA%\Programs\LibreHardwareMonitor\LibreHardwareMonitor.exe")]
    for pat in pats:
        hits = glob.glob(pat)
        if hits:
            return hits[0]
    return None


def rtss_exe():
    return next((p for p in RTSS_EXE if os.path.exists(p)), None)


def running(name: str) -> bool:
    import psutil
    name = name.lower()
    for p in psutil.process_iter(["name"]):
        if (p.info["name"] or "").lower() == name:
            return True
    return False


def lhm_server_ok() -> bool:
    try:
        with urllib.request.urlopen("http://localhost:8085/data.json", timeout=0.6) as r:
            return r.status == 200
    except Exception:
        return False


def write_lhm_config(exe: str) -> bool:
    cfg = os.path.join(os.path.dirname(exe), "LibreHardwareMonitor.config")
    if os.path.exists(cfg):
        return False
    with open(cfg, "w", encoding="utf-8") as f:
        f.write(LHM_CONFIG)
    return True


def winget_install(pkg_id: str):
    """Abre um console mostrando a instalacao pelo winget (o usuario ve o progresso e o UAC)."""
    if not shutil.which("winget"):
        return False
    subprocess.Popen(["cmd", "/c", f"winget install --id {pkg_id} -e --accept-package-agreements --accept-source-agreements"
                      " & echo. & echo Pode fechar esta janela. & pause"], creationflags=NEW_CONSOLE)
    return True


def run_as_admin(exe: str):
    import win32api
    win32api.ShellExecute(0, "runas", exe, None, os.path.dirname(exe), 1)


# ---------------------------------------------------------------------------
# USB Screen
# ---------------------------------------------------------------------------
def dashboard_procs():
    import psutil
    out = []
    for p in psutil.process_iter(["pid", "cmdline"]):
        cmd = " ".join(p.info["cmdline"] or []).lower()
        if "dashboard" in cmd and ("usbscreen" in cmd or "usbmon.py" in cmd) and p.pid != os.getpid():
            out.append(p)
    return out


def start_dashboard():
    if not dashboard_procs():
        subprocess.Popen(self_cmd("dashboard"), cwd=APP_DIR, creationflags=NO_WINDOW | DETACHED, close_fds=True)


def stop_dashboard():
    for p in dashboard_procs():
        try:
            p.terminate()
        except Exception:
            pass


def open_editor():
    subprocess.Popen(self_cmd("app"), cwd=APP_DIR, creationflags=NO_WINDOW | DETACHED, close_fds=True)


# ---------------------------------------------------------------------------
# janela
# ---------------------------------------------------------------------------
class Panel(tk.Tk):
    BG, FG, DIM, OK, BAD, ACC = "#15151c", "#e8e8ee", "#9a9aa6", "#5fd08a", "#ff6b6b", "#ff8c1a"

    def __init__(self):
        super().__init__()
        self.title(T("USB Screen - instalação e controle"))
        self.configure(bg=self.BG)
        self.resizable(False, False)
        try:
            self.iconbitmap(resource("usbscreen.ico"))
        except Exception:
            pass
        st = ttk.Style(self)
        st.theme_use("clam")
        st.configure("TFrame", background=self.BG)
        st.configure("TLabel", background=self.BG, foreground=self.FG, font=("Segoe UI", 10))
        st.configure("Dim.TLabel", foreground=self.DIM, font=("Segoe UI", 9))
        st.configure("H.TLabel", font=("Segoe UI Semibold", 12), foreground=self.ACC)
        st.configure("TCheckbutton", background=self.BG, foreground=self.FG, font=("Segoe UI", 10))
        st.map("TCheckbutton", background=[("active", self.BG)])
        st.configure("TButton", font=("Segoe UI", 9), padding=(8, 3))
        st.configure("TLabelframe", background=self.BG, bordercolor="#2e2e3a")
        st.configure("TLabelframe.Label", background=self.BG, foreground=self.ACC, font=("Segoe UI Semibold", 11))

        root = ttk.Frame(self, padding=16)
        root.pack(fill="both")
        top = ttk.Frame(root)
        top.pack(fill="x", pady=(0, 10))
        ttk.Label(top, text=T("Pasta do programa e dos layouts:") + "  " + APP_DIR, style="Dim.TLabel").pack(side="left")
        import layout as L
        names = {"pt": "Português", "en": "English", "es": "Español", "zh": "中文"}
        self.lang = tk.StringVar(value=names[L.language()])
        cb = ttk.Combobox(top, textvariable=self.lang, values=list(names.values()), state="readonly", width=11)
        cb.pack(side="right")
        ttk.Label(top, text=T("Idioma")).pack(side="right", padx=(16, 6))

        def change_lang(_e=None):
            code = next(k for k, v in names.items() if v == self.lang.get())
            L.save_settings({"language": code})
            self.destroy()
            main()  # reabre o painel ja no idioma novo
        cb.bind("<<ComboboxSelected>>", change_lang)

        # --- USB Screen
        f = ttk.LabelFrame(root, text=" USB Screen ", padding=10)
        f.pack(fill="x", pady=(0, 10))
        self.lbl_dash = ttk.Label(f, text="...")
        self.lbl_dash.grid(row=0, column=0, sticky="w", padx=(0, 12))
        ttk.Button(f, text=T("Iniciar"), command=lambda: self.act(start_dashboard)).grid(row=0, column=1, padx=2)
        ttk.Button(f, text=T("Parar"), command=lambda: self.act(stop_dashboard)).grid(row=0, column=2, padx=2)
        ttk.Button(f, text=T("Abrir editor"), command=open_editor).grid(row=0, column=3, padx=(10, 2))
        self.lbl_old = ttk.Label(f, text="", style="Dim.TLabel")
        self.lbl_old.grid(row=1, column=0, columnspan=4, sticky="w", pady=(6, 0))

        # --- atalhos
        f = ttk.LabelFrame(root, text=T(" Atalhos "), padding=10)
        f.pack(fill="x", pady=(0, 10))
        self.sc_vars = {}
        labels = {"startup": T("Iniciar a USB Screen junto com o Windows"),
                  "desktop": T("Atalho do editor na Área de Trabalho (USBScreen)"),
                  "menu": T("Atalho do editor no Menu Iniciar (USB Screen)")}
        for i, k in enumerate(SHORTCUTS):
            v = tk.BooleanVar(value=True)
            self.sc_vars[k] = v
            ttk.Checkbutton(f, text=labels[k], variable=v).grid(row=i, column=0, sticky="w")
        ttk.Button(f, text=T("Aplicar atalhos"), command=self.apply_shortcuts).grid(row=0, column=1, rowspan=3, padx=(16, 0))

        # --- dependencias
        f = ttk.LabelFrame(root, text=T(" Dependências (opcionais) "), padding=10)
        f.pack(fill="x")
        self.dep_rows = {}
        deps = [("lhm", "LibreHardwareMonitor", T("temperaturas de CPU/GPU, uso e VRAM da GPU"), LHM_WINGET, LHM_URL),
                ("rtss", "RTSS (RivaTuner)", T("FPS dos jogos e emuladores"), RTSS_WINGET, RTSS_URL)]
        for i, (key, name, why, pkg, url) in enumerate(deps):
            r = i * 3
            ttk.Label(f, text=name, font=("Segoe UI Semibold", 10)).grid(row=r, column=0, sticky="w")
            st_lbl = ttk.Label(f, text="...")
            st_lbl.grid(row=r, column=1, sticky="w", padx=8)
            b = ttk.Frame(f)
            b.grid(row=r, column=2, sticky="e")
            ttk.Button(b, text=T("Instalar (winget)"), command=lambda p=pkg: self.install(p)).pack(side="left", padx=2)
            ttk.Button(b, text=T("Página de download"), command=lambda u=url: webbrowser.open(u)).pack(side="left", padx=2)
            ttk.Button(b, text=T("Abrir"), command=lambda k=key: self.open_dep(k)).pack(side="left", padx=2)
            ttk.Label(f, text=why, style="Dim.TLabel").grid(row=r + 1, column=0, columnspan=3, sticky="w")
            hint = (T("Depois de instalar: abra pelo botão Abrir (pede administrador) e marque Options > Run On Windows Startup. O servidor web na porta 8085 já vem configurado.")
                    if key == "lhm" else T('Depois de instalar: na janela do RTSS, ligue "Start with Windows".'))
            ttk.Label(f, text=hint, style="Dim.TLabel", wraplength=560).grid(row=r + 2, column=0, columnspan=3, sticky="w", pady=(0, 10))
            self.dep_rows[key] = st_lbl

        ttk.Label(root, text=T("Sem as dependências a USB Screen funciona, mas sem temperaturas e sem FPS."),
                  style="Dim.TLabel").pack(anchor="w", pady=(4, 0))

        # estado atual dos atalhos (se nenhum existe, e a primeira instalacao: deixa tudo marcado)
        existing = {k: shortcut_exists(k) for k in SHORTCUTS}
        if any(existing.values()):
            for k, v in existing.items():
                self.sc_vars[k].set(v)
        self.refresh()

    # ----- acoes
    def act(self, fn):
        threading.Thread(target=fn, daemon=True).start()
        self.after(1500, self.refresh_once)

    def apply_shortcuts(self):
        try:
            for k, v in self.sc_vars.items():
                set_shortcut(k, v.get())
            messagebox.showinfo("USB Screen", T("Atalhos atualizados."))
        except Exception as e:
            messagebox.showerror("USB Screen", f"{T('Não consegui criar os atalhos:')}\n{e}")

    def install(self, pkg):
        if not winget_install(pkg):
            messagebox.showwarning("USB Screen", T("O winget não está disponível neste Windows. Use o botão Página de download."))

    def open_dep(self, key):
        exe = lhm_exe() if key == "lhm" else rtss_exe()
        if not exe:
            messagebox.showinfo("USB Screen", T("Ainda não está instalado. Use Instalar ou Página de download."))
            return
        if key == "lhm":
            write_lhm_config(exe)
            try:
                run_as_admin(exe)
            except Exception:
                pass
        else:
            subprocess.Popen([exe], cwd=os.path.dirname(exe))
        self.after(4000, self.refresh_once)

    # ----- estado
    def _set(self, lbl, ok, text):
        lbl.configure(text=text, foreground=self.OK if ok else self.BAD)

    def refresh_once(self):
        n = len(dashboard_procs())
        self._set(self.lbl_dash, n > 0, T("Rodando") if n else T("Parada"))
        self.lbl_old.configure(text=T("Atenção: o UsbMonitor.exe original está aberto e disputa a porta da tela. Feche-o.")
                               if running("UsbMonitor.exe") else "")
        exe = lhm_exe()
        if not exe:
            self._set(self.dep_rows["lhm"], False, T("não instalado"))
        elif lhm_server_ok():
            self._set(self.dep_rows["lhm"], True, T("instalado, rodando"))
        else:
            write_lhm_config(exe)
            self._set(self.dep_rows["lhm"], False, T("instalado, mas fechado (abra como administrador)"))
        exe = rtss_exe()
        if not exe:
            self._set(self.dep_rows["rtss"], False, T("não instalado"))
        else:
            self._set(self.dep_rows["rtss"], running("RTSS.exe"), T("instalado, rodando") if running("RTSS.exe") else T("instalado, mas fechado"))

    def refresh(self):
        try:
            self.refresh_once()
        except Exception:
            pass
        self.after(3000, self.refresh)


def main():
    Panel().mainloop()


if __name__ == "__main__":
    main()
