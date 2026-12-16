"""
Gera o USBScreen.exe (PyInstaller, modo pasta) e instala na pasta do projeto, ao lado de layouts/ e config/.

    python build_exe.py

Resultado na pasta do projeto (onde este script esta):
    USBScreen.exe      o programa (duplo clique = painel de instalacao/controle)
    _internal\\         Python + bibliotecas embutidas (nao mexer)

O exe roda nos modos:  (nada)=painel  dashboard  app  editor  test  brightness N  on  off ...
Se a USB Screen estiver rodando pelo exe, ela e parada durante a troca e religada no fim.
"""
import os
import shutil
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
WORK = os.path.join(HERE, "build")          # temporarios do PyInstaller
DIST = os.path.join(HERE, "build", "dist")
NAME = "USBScreen"
MODULES = ["setup_gui", "appctl", "appdirs", "editor", "renderer", "datasources", "sensors", "gpupdh", "weather",
           "rtss", "winshutdown", "layout", "turing35", "layoutpack", "media", "tray", "screens", "audio", "themes", "support", "version"]
HIDDEN = ["pystray._win32", "pyaudiowpatch", "qrcode", "qrcode.image.svg", "winrt.windows.media.control", "winrt.windows.storage.streams", "winrt.windows.foundation",
          "winrt.windows.foundation.collections", "win32com.propsys", "win32com.shell", "win32com.client", "pythoncom", "pywintypes", "win32timezone"]


def exe_procs():
    import psutil
    target = os.path.normcase(os.path.join(HERE, NAME + ".exe"))
    out = []
    for p in psutil.process_iter(["pid", "exe", "cmdline"]):
        try:
            if p.info["exe"] and os.path.normcase(p.info["exe"]) == target:
                out.append(p)
        except Exception:
            pass
    return out


def main():
    cmd = [sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean", "--onedir", "--windowed",
           "--name", NAME, "--icon", os.path.join(HERE, "usbscreen.ico"),
           "--workpath", WORK, "--distpath", DIST, "--specpath", WORK,
           "--add-data", os.path.join(HERE, "editor.html") + os.pathsep + ".",
           "--add-data", os.path.join(HERE, "usbscreen.ico") + os.pathsep + ".",
           "--add-data", os.path.join(HERE, "i18n.js") + os.pathsep + ".",
        "--add-data", os.path.join(HERE, "LICENSE") + os.pathsep + ".",
        "--add-data", os.path.join(HERE, "THIRD_PARTY_NOTICES.md") + os.pathsep + ".",
           "--add-data", os.path.join(HERE, "weather_icons") + os.pathsep + "weather_icons",
           "--collect-all", "winrt"]  # leitura de midia do Windows (media.py): runtime + modulos .pyd
    for m in MODULES + HIDDEN:
        cmd += ["--hidden-import", m]
    cmd.append(os.path.join(HERE, "usbmon.py"))
    print("gerando o exe...")
    subprocess.run(cmd, check=True, cwd=HERE)

    # para o que estiver rodando a partir do exe atual (senao o Windows nao deixa substituir)
    running = exe_procs()
    had_dashboard = any("dashboard" in " ".join(p.info["cmdline"] or []) for p in running)
    had_editor = any(" editor" in " ".join(p.info["cmdline"] or []) for p in running)  # janela do editor aberta
    for p in running:
        p.terminate()
    if running:
        time.sleep(2)

    built = os.path.join(DIST, NAME)
    shutil.copy2(os.path.join(built, NAME + ".exe"), os.path.join(HERE, NAME + ".exe"))
    dst = os.path.join(HERE, "_internal")
    if os.path.isdir(dst):
        shutil.rmtree(dst)
    shutil.copytree(os.path.join(built, "_internal"), dst)
    print("instalado em", os.path.join(HERE, NAME + ".exe"))

    if had_dashboard:
        subprocess.Popen([os.path.join(HERE, NAME + ".exe"), "dashboard"], cwd=HERE,
                         creationflags=0x08000000 | 0x00000008, close_fds=True)
        print("USB Screen religada")
    if had_editor:  # sem isso a janela aberta do editor fica sem servidor ("refused to connect")
        subprocess.Popen([os.path.join(HERE, NAME + ".exe"), "editor", "--no-browser", "--auto-exit"], cwd=HERE,
                         creationflags=0x08000000 | 0x00000008, close_fds=True)
        print("servidor do editor religado")


if __name__ == "__main__":
    main()
