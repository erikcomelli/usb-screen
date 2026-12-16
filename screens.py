"""
Telas suportadas: detecta qual aparelho esta ligado e entrega um driver com a mesma interface pra todos.

Interface comum (a mesma do turing35.Turing35):
    width, height        tamanho logico na orientacao atual
    orientation          PORTRAIT / REVERSE_PORTRAIT / LANDSCAPE / REVERSE_LANDSCAPE (codigos de turing35)
    panel                chave de layout.PANELS (tamanho em retrato, ex. "480x800")
    label, family        nome pra mostrar / familia do protocolo
    experimental         True = nunca testado em aparelho de verdade
    bytes_per_s          vazao aproximada (o renderer usa pra dividir o envio entre GIF e o resto)
    want_full            o aparelho pediu um quadro inteiro (o renderer manda tudo no proximo envio)
    draw_rgb(arr, x, y)  desenha um bloco numpy HxWx3 (uint8, RGB) na posicao logica (x, y)
    set_orientation(o), set_brightness_pct(p), clear(), screen_on(), screen_off(), close()

Protocolos descritos em docs/protocols.md (especificacao "sala limpa": nenhum codigo de terceiros copiado).
So a Turing 3.5" rev. A foi testada em aparelho de verdade; as outras familias sao EXPERIMENTAIS.
"""
import threading
import time

import numpy as np
import serial
import serial.tools.list_ports

from turing35 import PORTRAIT, REVERSE_PORTRAIT, LANDSCAPE, REVERSE_LANDSCAPE, Turing35

LANDSCAPES = (LANDSCAPE, REVERSE_LANDSCAPE)


# ---------------------------------------------------------------------------
# conversoes de pixel
# ---------------------------------------------------------------------------
def rgb565(arr, big_endian=False) -> bytes:
    a = arr.astype(np.uint16)
    v = ((a[..., 0] & 0xF8) << 8) | ((a[..., 1] & 0xFC) << 3) | (a[..., 2] >> 3)
    return v.astype(">u2" if big_endian else "<u2").tobytes()


def rotate_block(arr, x, y, lw, lh, angle):
    """Leva um bloco da tela logica (lw x lh) pro buffer nativo, girando `angle` graus no sentido horario.
    Devolve (bloco girado, x nativo, y nativo)."""
    h, w = arr.shape[:2]
    if angle == 0:
        return arr, x, y
    if angle == 180:
        return arr[::-1, ::-1], lw - x - w, lh - y - h
    if angle == 90:   # (px, py) -> (lh-1-py, px)
        return np.rot90(arr, k=-1), lh - y - h, x
    return np.rot90(arr, k=1), y, lw - x - w   # 270: (px, py) -> (py, lw-1-px)


class HostRotated:
    """Base das telas que nao giram sozinhas: o PC gira cada bloco pro buffer nativo."""
    native_w, native_h = 320, 480     # buffer nativo do aparelho
    native_landscape = False          # o buffer nativo e deitado (ex. 5" rev C: 800x480)
    experimental = True
    want_full = False
    bytes_per_s = 250_000
    cmd_overhead = 0.002

    def _init_orientation(self, orientation):
        self.orientation = orientation
        pw, ph = min(self.native_w, self.native_h), max(self.native_w, self.native_h)
        self.width, self.height = (ph, pw) if orientation in LANDSCAPES else (pw, ph)
        self.panel = f"{pw}x{ph}"

    def angle(self):
        o = self.orientation
        if self.native_landscape:
            return {LANDSCAPE: 0, REVERSE_LANDSCAPE: 180, PORTRAIT: 270, REVERSE_PORTRAIT: 90}[o]
        return {PORTRAIT: 0, REVERSE_PORTRAIT: 180, LANDSCAPE: 90, REVERSE_LANDSCAPE: 270}[o]

    def set_orientation(self, orientation):
        self._init_orientation(orientation)
        self.want_full = True  # tudo muda de lugar: o renderer redesenha a tela inteira

    def to_native(self, arr, x, y):
        return rotate_block(arr, x, y, self.width, self.height, self.angle())

    def display_image(self, img, x=0, y=0):
        """PIL Image na posicao (x, y), recortada na borda (usado pelos comandos de teste do usbmon)."""
        arr = np.asarray(img.convert("RGB"))[: max(0, self.height - y), : max(0, self.width - x)]
        if arr.size:
            self.draw_rgb(arr, x, y)

    def fill(self, color=(0, 0, 0)):
        arr = np.empty((self.height, self.width, 3), np.uint8)
        arr[...] = color[:3]
        self.draw_rgb(arr, 0, 0)

    def fill_black(self):
        self.fill((0, 0, 0))

    def clear(self):
        self.fill_black()

    def close(self):
        try:
            self.ser.close()
        except Exception:
            pass


def _open_serial(port, rtscts=False):
    ser = serial.Serial(port, 115200, bytesize=8, parity="N", stopbits=1, timeout=1, write_timeout=5, rtscts=rtscts)
    ser.dtr = True
    ser.rts = True
    return ser


# ---------------------------------------------------------------------------
# XuanFang 3.5" rev B / flagship
# ---------------------------------------------------------------------------
class XuanFangB(HostRotated):
    family = "xuanfang_b"

    def __init__(self, port, orientation=PORTRAIT):
        self.ser = _open_serial(port)
        self.port = port
        self.lock = threading.RLock()
        self.native_w, self.native_h = 320, 480
        self._init_orientation(orientation)
        self.sub = self._hello()
        self.flagship = bool(self.sub & 0x02)
        self.ranged = bool(self.sub & 0x10)
        self.label = 'XuanFang 3.5"' + (" flagship" if self.flagship else "")
        self._level = 255
        self._send(0xCB, bytes([0]))  # aparelho sempre em retrato; o PC gira

    def _send(self, cmd, payload=b""):
        pkt = bytes([cmd]) + payload[:8].ljust(8, b"\0") + bytes([cmd])
        with self.lock:
            self.ser.write(pkt)

    def _hello(self):
        self.ser.reset_input_buffer()
        self._send(0xCA, b"HELLO")
        r = self.ser.read(10)
        if len(r) >= 8 and r[0] == 0xCA and r[1:6] == b"HELLO" and r[6] == 0x0A:
            return r[7]
        return 0x11  # sem resposta reconhecivel: assume brilho ajustavel

    def set_brightness_pct(self, pct):
        pct = max(0, min(100, int(pct)))
        self._level = int(round(pct * 255 / 100))
        self._send(0xCE, bytes([self._level if self.ranged else (1 if pct > 0 else 0)]))

    def screen_off(self):
        self._send(0xCE, bytes([0]))

    def screen_on(self):
        self._send(0xCE, bytes([self._level if self.ranged else 1]))

    def set_leds(self, r, g, b):
        if self.flagship:
            self._send(0xCD, bytes([r, g, b]))

    def draw_rgb(self, arr, x, y):
        arr, nx, ny = self.to_native(arr, x, y)
        h, w = arr.shape[:2]
        hdr = b"".join(v.to_bytes(2, "big") for v in (nx, ny, nx + w - 1, ny + h - 1))
        data = rgb565(np.ascontiguousarray(arr), big_endian=True)
        with self.lock:
            self._send(0xCC, hdr)
            self.ser.write(data)
            self.ser.flush()


# ---------------------------------------------------------------------------
# WeAct Studio Display FS V1 (3.5" e 0.96") - protocolo oficial do fabricante
# ---------------------------------------------------------------------------
class WeAct(HostRotated):
    family = "weact"
    bytes_per_s = 600_000

    def __init__(self, port, orientation=PORTRAIT, small=False):
        self.ser = _open_serial(port)
        self.port = port
        self.lock = threading.RLock()
        self.native_w, self.native_h = (80, 160) if small else (320, 480)
        self.label = 'WeAct Display FS ' + ('0.96"' if small else '3.5"')
        self._level = 255
        self._init_orientation(orientation)
        self.ser.reset_input_buffer()
        self._w(bytes([0xC2, 0x0A]))  # versao do firmware (so pra acordar a conversa)
        self.ser.read(19)
        self.set_orientation(orientation)

    def _w(self, data):
        with self.lock:
            self.ser.write(data)

    @staticmethod
    def _le(*vals):
        return b"".join(int(v).to_bytes(2, "little") for v in vals)

    def set_orientation(self, orientation):
        self._init_orientation(orientation)  # este aparelho gira sozinho (0..3 = mesmos codigos)
        self._w(bytes([0x02, {PORTRAIT: 0, REVERSE_PORTRAIT: 1, LANDSCAPE: 2, REVERSE_LANDSCAPE: 3}[orientation], 0x0A]))
        self.want_full = True

    def to_native(self, arr, x, y):
        return arr, x, y

    def set_brightness_pct(self, pct):
        self._level = int(round(max(0, min(100, int(pct))) * 255 / 100))
        self._w(bytes([0x03, self._level]) + self._le(200) + b"\x0A")

    def screen_off(self):
        self._w(bytes([0x03, 0]) + self._le(0) + b"\x0A")

    def screen_on(self):
        self._w(bytes([0x03, self._level]) + self._le(0) + b"\x0A")

    def clear(self):
        self._w(bytes([0x04]) + self._le(0, 0, self.width - 1, self.height - 1, 0) + b"\x0A")

    def draw_rgb(self, arr, x, y):
        h, w = arr.shape[:2]
        data = rgb565(arr)
        with self.lock:  # os pixels precisam chegar em ate 500 ms depois do cabecalho
            self.ser.write(bytes([0x05]) + self._le(x, y, x + w - 1, y + h - 1) + b"\x0A")
            self.ser.write(data)
            self.ser.flush()


# ---------------------------------------------------------------------------
# Kipye / Qiye 3.5" rev D (fonte unica: ainda mais experimental)
# ---------------------------------------------------------------------------
class KipyeD(HostRotated):
    family = "kipye_d"

    def __init__(self, port, orientation=PORTRAIT):
        self.ser = _open_serial(port)
        self.port = port
        self.lock = threading.RLock()
        self.native_w, self.native_h = 320, 480
        self.label = 'Kipye / Qiye 3.5"'
        self._level = 500
        self._init_orientation(orientation)
        self._cmd(bytes([0x43, 0x48, 0, 0]))  # retrato; o PC gira o resto

    def _cmd(self, data):
        with self.lock:
            self.ser.write(data)
            self.ser.flush()
            self.ser.reset_input_buffer()  # o aparelho responde num formato nao documentado: descarta

    def _bl(self, level):
        pkt = bytes([0x43, 0x43]) + int(level).to_bytes(2, "big")
        self._cmd(pkt)
        self._cmd(pkt)  # um envio so as vezes nao pega

    def set_brightness_pct(self, pct):
        self._level = int(round(max(0, min(100, int(pct))) * 5))
        self._bl(self._level)

    def screen_off(self):
        self._bl(0)

    def screen_on(self):
        self._bl(self._level)

    def clear(self):
        self._cmd(bytes([0x43, 0x42, 0, 0]))

    def draw_rgb(self, arr, x, y):
        arr, nx, ny = self.to_native(arr, x, y)
        h, w = arr.shape[:2]
        data = rgb565(np.ascontiguousarray(arr), big_endian=True)
        win = bytes([0x43, 0x41]) + b"".join(v.to_bytes(2, "big") for v in (nx, nx + w - 1, ny, ny + h - 1))
        with self.lock:
            self.ser.write(win)
            self.ser.write(bytes([0x44, 0, 0, 0]))
            for i in range(0, len(data), 63):
                self.ser.write(b"\x50" + data[i:i + 63])
            self.ser.write(bytes([0x41, 0, 0, 0]))
            self.ser.flush()
            self.ser.reset_input_buffer()


# ---------------------------------------------------------------------------
# Turing rev C (2.1"/2.8" redonda, 5", 8.8"): blocos de 250 bytes com assinatura EF 69
# ---------------------------------------------------------------------------
REVC_MODELS = {  # (vid, pid) do SoC acordado -> (rotulo, buffer nativo, buffer nativo deitado?)
    (0x1D6B, 0x0106): ('Turing 5"', (800, 480), True),
    (0x1D6B, 0x0121): ('Turing 2.1" / 2.8"', (480, 480), False),
    (0x0525, 0xA4A7): ('Turing 8.8"', (480, 1920), False),
}
REVC_SLEEPING = {(0x1A86, 0xCA21), (0x1A86, 0xCA88), (0x1A86, 0xCA50)}  # MCU que acorda a tela
BLOCK = 250


class TuringC(HostRotated):
    family = "turing_c"
    bytes_per_s = 1_500_000
    cmd_overhead = 0.01

    def __init__(self, port, vidpid, orientation=PORTRAIT):
        label, (nw, nh), nland = REVC_MODELS[vidpid]
        self.label, self.native_w, self.native_h, self.native_landscape = label, nw, nh, nland
        self.small = vidpid == (0x1D6B, 0x0121)
        self.big = vidpid == (0x0525, 0xA4A7)
        self.ser = _open_serial(port)
        self.port = port
        self.lock = threading.RLock()
        self._init_orientation(orientation)
        self.canvas = np.zeros((self.height, self.width, 3), np.uint8)  # o que esta na tela (logico)
        self.seq = 0
        self.rom = self._hello()
        self.bgra_partial = self.big or (not self.small and self.rom >= 189)
        self._cmd(0x79)  # para o video/relogio que o aparelho mostra sozinho
        self._cmd(0x96)
        self._reply(0.5)
        self._level = 255
        self._pre_done = False
        self.want_full = True

    # ---- blocos --------------------------------------------------------------
    @staticmethod
    def _block(op, length=1, args=b"", tail=b""):
        b = bytes([op, 0xEF, 0x69]) + int(length).to_bytes(4, "big") + b"\0\0\0" + args + tail
        return b.ljust(BLOCK, b"\0")

    def _cmd(self, op, args=b""):
        with self.lock:
            self.ser.write(self._block(op, len(args) or 1, args))

    @staticmethod
    def _data_phase(data: bytes) -> bytes:
        out = bytearray()
        for i in range(0, len(data), BLOCK - 1):
            out += data[i:i + BLOCK - 1] + b"\0"
        if len(out) % BLOCK:
            out += b"\0" * (BLOCK - len(out) % BLOCK)
        return bytes(out)

    def _reply(self, max_wait=1.0) -> bytes:
        """Le a resposta (ASCII, sem terminador): junta o que chegar ate ficar 40 ms sem dados."""
        out, t0, last = b"", time.time(), None
        while time.time() - t0 < max_wait:
            n = self.ser.in_waiting
            if n:
                out += self.ser.read(n)
                last = time.time()
            elif last and time.time() - last > 0.04:
                break
            else:
                time.sleep(0.005)
        return out

    def _hello(self) -> int:
        for _ in range(5):
            with self.lock:
                self.ser.reset_input_buffer()
                self.ser.write(self._block(0x01, 1, b"\xC5\xD3"))
            r = self._reply(1.0).replace(b"\0", b"")
            if r.startswith(b"chs_"):
                txt = r.decode("ascii", "replace")
                try:
                    return int(txt.split("rom")[1].replace(".", "")[:3])
                except (IndexError, ValueError):
                    return 188
            with self.lock:
                self.ser.write(bytes([0x2C]) * BLOCK)
            time.sleep(1.0)
        raise serial.SerialException("tela rev C nao respondeu ao HELLO")

    # ---- comandos --------------------------------------------------------------
    def set_brightness_pct(self, pct):
        self._level = int(round(max(0, min(100, int(pct))) * 255 / 100))
        self._cmd(0x7B, bytes([self._level]))

    def screen_off(self):
        self._cmd(0x7B, b"\0")  # brilho 0: a porta continua viva (TURN OFF faz o aparelho sumir da USB)

    def screen_on(self):
        self._cmd(0x7B, bytes([self._level]))

    def set_orientation(self, orientation):
        super().set_orientation(orientation)
        self.canvas = np.zeros((self.height, self.width, 3), np.uint8)

    # ---- imagem ------------------------------------------------------------
    def _full(self):
        nat, _, _ = rotate_block(self.canvas, 0, 0, self.width, self.height, self.angle())
        h, w = nat.shape[:2]
        bgra = np.empty((h, w, 4), np.uint8)
        bgra[..., 0], bgra[..., 1], bgra[..., 2], bgra[..., 3] = nat[..., 2], nat[..., 1], nat[..., 0], 255
        raw = bgra.tobytes()
        with self.lock:
            if not self._pre_done:
                self.ser.write(self._block(0x86))
                self._pre_done = True
            self.ser.write(bytes([0x2C]) * BLOCK)
            self.ser.write(self._block(0xC8, len(raw)))
            self.ser.write(self._data_phase(raw))  # nunca interromper no meio (o aparelho trava)
            self.ser.flush()
            self._reply(1.5)
            self.ser.write(self._block(0xCF))
            self._reply(0.5)
        self.seq = 0
        self.want_full = False

    def _partial(self, nat, nx, ny):
        h, w = nat.shape[:2]
        if self.bgra_partial:
            px = np.empty((h, w, 4), np.uint8)
            px[..., 0], px[..., 1], px[..., 2], px[..., 3] = nat[..., 2], nat[..., 1], nat[..., 0], 255
        else:  # 3 bytes: B e G com os 2 bits de baixo ligados = opaco
            px = np.empty((h, w, 3), np.uint8)
            px[..., 0], px[..., 1], px[..., 2] = nat[..., 2] | 3, nat[..., 1] | 3, nat[..., 0]
        rows_per = max(1, 60_000 // (w * px.shape[2] + 5))  # cada envio parcial < ~64 KB
        for r0 in range(0, h, rows_per):
            recs = bytearray()
            for r in range(r0, min(h, r0 + rows_per)):
                idx = (ny + r) * self.native_w + nx
                recs += idx.to_bytes(3, "big") + w.to_bytes(2, "big") + px[r].tobytes()
            recs += b"\xEF\x69"
            with self.lock:
                self.ser.write(self._block(0xCC, len(recs), tail=self.seq.to_bytes(4, "big")))
                self.ser.write(self._data_phase(bytes(recs)))
                self.ser.write(self._block(0xCF))
                self.ser.flush()
                st = self._reply(0.5)
            self.seq += 1
            if b"needReSend:1" in st:
                self.want_full = True

    def draw_rgb(self, arr, x, y):
        h, w = arr.shape[:2]
        self.canvas[y:y + h, x:x + w] = arr
        if self.want_full or w * h >= 0.5 * self.width * self.height:
            self._full()
            return
        nat, nx, ny = self.to_native(arr, x, y)
        self._partial(np.ascontiguousarray(nat), nx, ny)

    def clear(self):
        self.canvas[:] = 0
        self._full()


# ---------------------------------------------------------------------------
# deteccao
# ---------------------------------------------------------------------------
def _kind(p):
    """Qual aparelho e esta porta serial (ou None)."""
    vid, pid, sn = p.vid, p.pid, (p.serial_number or "").upper()
    if vid is None:
        return None
    if (vid, pid) in REVC_MODELS:
        return ("turing_c", REVC_MODELS[(vid, pid)][0])
    if (vid, pid) == (0x1A86, 0x5722):
        if "USB7INCH" in sn:
            return ("turing_c_sleeping", 'Turing 5" (dormindo)')
        if sn.startswith("2017-2-25"):
            return ("xuanfang_b", 'XuanFang 3.5"')
        return ("turing_a", 'Turing 3.5"')
    if (vid, pid) in REVC_SLEEPING:
        return ("turing_c_sleeping", "Turing (dormindo)")
    if (vid, pid) == (0x1A86, 0xFE0C):
        return ("weact_small" if sn.startswith("AD") else "weact", "WeAct " + ('0.96"' if sn.startswith("AD") else '3.5"'))
    if (vid, pid) == (0x454D, 0x4E41):
        return ("kipye_d", 'Kipye / Qiye 3.5"')
    return None


def detect():
    """Lista as telas ligadas: [{"port", "family", "label", "vidpid", "experimental"}]."""
    out = []
    for p in serial.tools.list_ports.comports():
        k = _kind(p)
        if k:
            out.append({"port": p.device, "family": k[0], "label": k[1], "vidpid": (p.vid, p.pid),
                        "experimental": k[0] != "turing_a"})
    order = {"turing_a": 0, "turing_c": 1, "xuanfang_b": 2, "weact": 3, "weact_small": 4, "kipye_d": 5,
             "turing_c_sleeping": 9}
    return sorted(out, key=lambda d: order.get(d["family"], 8))


def _wake_revc(timeout_s=15):
    """Abre e fecha a porta do MCU (sem escrever nada) ate o SoC aparecer na USB."""
    for _ in range(timeout_s):
        awake = [d for d in detect() if d["family"] == "turing_c"]
        if awake:
            time.sleep(1.0)
            return awake[0]
        for d in detect():
            if d["family"] == "turing_c_sleeping":
                try:
                    serial.Serial(d["port"], 115200, timeout=0.2).close()
                except (serial.SerialException, OSError):
                    pass
        time.sleep(1.0)
    return None


def open_screen(port=None, orientation=PORTRAIT):
    """Abre a tela ligada (ou a da porta pedida). Levanta RuntimeError se nao houver nenhuma."""
    found = detect()
    if port:
        found = [d for d in found if d["port"].upper() == port.upper()] or \
                [{"port": port, "family": "turing_a", "label": 'Turing 3.5"', "vidpid": None, "experimental": False}]
    if not found:
        raise RuntimeError("nenhuma tela USB encontrada")
    d = found[0]
    fam = d["family"]
    if fam == "turing_c_sleeping":
        d = _wake_revc()
        if not d:
            raise RuntimeError("a tela Turing nao acordou")
        fam = "turing_c"
    if fam == "turing_a":
        dev = Turing35(d["port"], orientation)
    elif fam == "turing_c":
        dev = TuringC(d["port"], d["vidpid"], orientation)
    elif fam == "xuanfang_b":
        dev = XuanFangB(d["port"], orientation)
    elif fam in ("weact", "weact_small"):
        dev = WeAct(d["port"], orientation, small=fam == "weact_small")
    elif fam == "kipye_d":
        dev = KipyeD(d["port"], orientation)
    else:
        raise RuntimeError("tela nao suportada: " + fam)
    dev.family = fam
    dev.experimental = fam != "turing_a"
    return dev


if __name__ == "__main__":
    for d in detect() or [{"label": "nenhuma tela encontrada"}]:
        print(d)
