"""
usbmon.py - substituto do UsbMonitor.exe pro Turing Smart Screen 3.5".

Uso:
  python usbmon.py dashboard [--layout nome]   painel configuravel (layouts/*.json); segue o
                                               layout "ativo" escolhido no editor se --layout for omitido
  python usbmon.py editor                      abre o editor visual no navegador (nao usa a COM)
  python usbmon.py app                         abre o editor como aplicativo (janela do Edge)
  python usbmon.py [setup]                     painel de instalacao e controle (USBScreen.exe sem argumentos)
  python usbmon.py test                        padrao de cores
  python usbmon.py image foto.png              mostra imagem (redimensiona pra caber)
  python usbmon.py gif anim.gif [--size LxA]   toca GIF em loop
  python usbmon.py brightness 70               0..100
  python usbmon.py on | off | clear
Opcoes globais: --port COM4  --landscape  --reverse  --brightness N
"""
import argparse
import os
import sys
import threading
import time

from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import turing35  # noqa: E402
from turing35 import Turing35  # noqa: E402
import screens  # noqa: E402


def show_image(dev: Turing35, path: str, fit: bool = True):
    im = Image.open(path).convert("RGB")
    W, H = dev.width, dev.height
    if fit:
        im.thumbnail((W, H), Image.LANCZOS)
        canvas = Image.new("RGB", (W, H), (0, 0, 0))
        canvas.paste(im, ((W - im.width) // 2, (H - im.height) // 2))
        im = canvas
    else:
        im = im.resize((W, H), Image.LANCZOS)
    dev.display_image(im)


def test_pattern(dev: Turing35):
    from renderer import font
    W, H = dev.width, dev.height
    img = Image.new("RGB", (W, H), (0, 0, 0))
    dr = ImageDraw.Draw(img)
    cols = [(255, 0, 0), (0, 255, 0), (0, 0, 255), (255, 255, 0), (0, 255, 255), (255, 0, 255), (255, 255, 255)]
    bw = W // len(cols)
    for i, c in enumerate(cols):
        dr.rectangle([i * bw, 0, (i + 1) * bw, H // 4], fill=c)
    dr.text((W // 2, H // 2), f"{dev.port}  {W}x{H}", font=font(28, True), fill=(255, 255, 255), anchor="mm")
    dr.rectangle([0, 0, W - 1, H - 1], outline=(255, 255, 255), width=2)
    dev.display_image(img)


def play_gif(dev: Turing35, path: str, fit: bool, loops: int = 0, size=None, realtime: bool = True):
    from renderer import FrameBuffer, GifPlayer, load_gif
    W, H = dev.width, dev.height
    box = size or (W, H)
    frames = load_gif(path, box, fit)
    if size:
        dev.fill((0, 0, 0))
    ox, oy = (W - box[0]) // 2, (H - box[1]) // 2
    fb = FrameBuffer(dev, offset=(ox, oy))
    player = GifPlayer(frames, realtime)
    nominal = sum(d for _, d in frames)
    print(f"{os.path.basename(path)}: {len(frames)} frames em {box[0]}x{box[1]}, loop nominal {nominal:.1f} s, "
          f"{'tempo real (pula frames)' if realtime else 'todos os frames (camera lenta)'}")
    n = 0
    t_start = time.perf_counter()
    sent_total = 0
    last_loop = 0
    try:
        while True:
            img, dur = player.next()
            if img is None:
                time.sleep(dur)
                continue
            t = time.perf_counter()
            sent_total += fb.push(img)
            n += 1
            if player.loop != last_loop:
                last_loop = player.loop
                el = time.perf_counter() - t_start
                print(f"\r{n/el:5.1f} fps enviados  {sent_total/el/1024:5.0f} KB/s  "
                      f"({sent_total/n/1024:.0f} KB/frame)  loop {player.loop}   ", end="", flush=True)
                if loops and player.loop >= loops:
                    break
            if not realtime:
                rest = dur - (time.perf_counter() - t)
                if rest > 0:
                    time.sleep(rest)
    except KeyboardInterrupt:
        pass
    print()


def run_dashboard_forever(port, orient, layout_name):
    """Dashboard robusto: espera a COM aparecer (boot), reconecta se cair, apaga a tela ao desligar."""
    import serial
    from renderer import run_layout
    from datasources import Data
    import winshutdown

    stop = threading.Event()
    state = {"dev": None}

    def on_shutdown():
        stop.set()
        dev = state["dev"]
        if dev is not None:
            try:
                dev.clear()
                dev.screen_off()
            except Exception:
                pass

    winshutdown.start(on_shutdown)
    try:  # icone na bandeja (trocar layout, apagar a tela, abrir o editor...)
        import tray
        from renderer import CONTROL
        tray.Tray(CONTROL, stop.set).start()
    except Exception as e:
        print("bandeja indisponivel:", e)
    data = None
    wait = 3
    while not stop.is_set():
        try:
            dev = screens.open_screen(port, orient)  # detecta qual tela esta ligada
            print(f"tela: {dev.label}" + (" (EXPERIMENTAL: ainda nao testada em aparelho de verdade)" if dev.experimental else ""))
        except (RuntimeError, serial.SerialException, OSError) as e:
            print(f"display nao disponivel ({e}); tentando de novo em {wait} s")
            if stop.wait(wait):
                break
            wait = min(wait * 2, 30)
            continue
        wait = 3
        state["dev"] = dev
        try:
            dev.screen_on()
            if data is None:
                data = Data()
            run_layout(dev, layout_name, stop_event=stop, data=data)
        except (serial.SerialException, OSError) as e:
            print(f"erro na serial ({e}); reconectando")
            state["dev"] = None
            dev.close()
            if stop.wait(wait):
                break
            continue
        break
    dev = state["dev"]
    if dev is not None:
        if stop.is_set():
            try:
                dev.clear()
                dev.screen_off()
            except Exception:
                pass
        dev.close()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--port", help="COM do display (auto-detecta se omitido)")
    ap.add_argument("--landscape", action="store_true", help="480x320 em vez de 320x480")
    ap.add_argument("--reverse", action="store_true", help="gira 180 graus")
    ap.add_argument("--brightness", type=int, help="brilho 0..100 ao iniciar")
    sub = ap.add_subparsers(dest="cmd")
    sub.add_parser("setup", help="painel de instalacao e controle (padrao sem argumentos)")
    p_app = sub.add_parser("app", help="abre o editor como aplicativo (janela do Edge)")
    p_app.add_argument("--page", default="", help="parte do editor pra abrir direto (ex.: support)")
    sub.add_parser("test")
    p = sub.add_parser("image")
    p.add_argument("file")
    p.add_argument("--stretch", action="store_true")
    p = sub.add_parser("gif")
    p.add_argument("file")
    p.add_argument("--stretch", action="store_true")
    p.add_argument("--loops", type=int, default=0, help="0 = infinito")
    p.add_argument("--size", help="LxA do GIF na tela, ex. 200x120 (menor = mais fps)")
    p.add_argument("--all-frames", action="store_true", help="manda todos os frames (camera lenta) em vez de tempo real")
    p = sub.add_parser("dashboard")
    p.add_argument("--layout", help="nome do layout em layouts/ (padrao: o ativo escolhido no editor)")
    p = sub.add_parser("editor")
    p.add_argument("--no-browser", action="store_true")
    p.add_argument("--auto-exit", action="store_true", help="encerra sozinho quando a pagina do editor e fechada")
    p = sub.add_parser("brightness")
    p.add_argument("level", type=int)
    sub.add_parser("on")
    sub.add_parser("off")
    sub.add_parser("clear")
    a = ap.parse_args()
    if a.cmd in (None, "setup"):
        import setup_gui
        setup_gui.main()
        return
    if a.cmd == "app":
        import appctl
        appctl.main(a.page)
        return

    if a.cmd == "editor":
        import editor
        editor.serve(open_browser=not a.no_browser, auto_exit=a.auto_exit)
        return

    if a.landscape:
        orient = turing35.REVERSE_LANDSCAPE if a.reverse else turing35.LANDSCAPE
    else:
        orient = turing35.REVERSE_PORTRAIT if a.reverse else turing35.PORTRAIT
    if a.cmd == "dashboard":
        run_dashboard_forever(a.port, orient, a.layout)
        return
    dev = screens.open_screen(a.port, orient)
    try:
        if a.brightness is not None:
            dev.set_brightness_pct(a.brightness)
        if a.cmd == "test":
            dev.screen_on()
            test_pattern(dev)
        elif a.cmd == "image":
            dev.screen_on()
            show_image(dev, a.file, fit=not a.stretch)
        elif a.cmd == "gif":
            dev.screen_on()
            size = tuple(int(v) for v in a.size.lower().split("x")) if a.size else None
            play_gif(dev, a.file, fit=not a.stretch, loops=a.loops, size=size, realtime=not a.all_frames)
        elif a.cmd == "brightness":
            dev.set_brightness_pct(a.level)
        elif a.cmd == "on":
            dev.screen_on()
        elif a.cmd == "off":
            dev.screen_off()
        elif a.cmd == "clear":
            dev.clear()
    finally:
        dev.close()


if __name__ == "__main__":
    main()
