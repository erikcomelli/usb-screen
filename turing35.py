"""
Driver para o Turing Smart Screen 3.5" (USB35INCH / USB35INCHIPSV2, VID 1A86 PID 5722).

Protocolo levantado pra interoperabilidade, analisando o comportamento do software original do fabricante
e testando no aparelho (nenhum codigo do fabricante foi copiado):
  - Serial 115200 8N1, DTR/RTS ligados. O dispositivo nao responde nada (fire-and-forget).
  - Todo comando tem 6 bytes: x0, y0, x1, y1 empacotados em 10 bits + 1 byte de comando.
  - Pixels em RGB565 little-endian, enviados logo apos o comando DISPLAY_BITMAP (197).
"""
import struct
import threading
import time
from typing import Iterable, Optional

import serial
import serial.tools.list_ports
from PIL import Image

WIDTH, HEIGHT = 320, 480  # resolucao nativa (retrato)

CMD_RESET = 101
CMD_CLEAR = 102
CMD_SCREEN_OFF = 108
CMD_SCREEN_ON = 109
CMD_SET_ORIENTATION = 121
CMD_SET_BRIGHTNESS = 110  # nivel vai no campo x0 (0 = mais claro, 255 = apagado)
CMD_DISPLAY_BITMAP = 197  # abre a janela (x0,y0,x1,y1) e espera os pixels
CMD_BITMAP_DATA = 194     # "pixels da janela atual": cabecalho com campos ZERADOS + dados RGB565
CMD_DELAY = 0.004         # pausa entre cabecalho e pixels (e depois deles). Era 0.01; 10/12/2026 o Erik testou
                          # 4 ms na tela real (teste-letreiro, variante C) sem defeito: 20 -> 8 ms por comando
# USE_INLINE: manda [197 janela][194 zeros + pixels] num unico write, sem pausa. Testado em 15/11/2026:
# funciona em tiles isolados mas corrompe a imagem sob carga continua (o firmware precisa de tempo
# entre o cabecalho e os pixels e depois deles). Deixar False; o modo seguro e o 197 com pausas.
USE_INLINE = False

PORTRAIT = 0
LANDSCAPE = 2
REVERSE_PORTRAIT = 1
REVERSE_LANDSCAPE = 3


def find_port() -> Optional[str]:
    """Procura a COM do display pelo serial number / VID:PID."""
    for p in serial.tools.list_ports.comports():
        sn = (p.serial_number or "").upper()
        hw = (p.hwid or "").upper()
        if "USB35INCH" in sn or "USB35INCH" in hw or ("VID:PID=1A86:5722" in hw):
            return p.device
    return None


def to_rgb565(img: Image.Image) -> bytes:
    """Converte uma PIL Image em bytes RGB565 little-endian (mesma formula do app original)."""
    if img.mode != "RGB":
        img = img.convert("RGB")
    # Pillow nao exporta BGR;16 em todas as versoes, entao faz na mao com bytes()
    raw = img.tobytes()
    out = bytearray(len(raw) // 3 * 2)
    j = 0
    for i in range(0, len(raw), 3):
        r, g, b = raw[i], raw[i + 1], raw[i + 2]
        v = ((r << 8) & 0xF800) | ((g << 3) & 0x07E0) | (b >> 3)
        out[j] = v & 0xFF
        out[j + 1] = v >> 8
        j += 2
    return bytes(out)


try:  # caminho rapido com numpy, se disponivel (10x mais rapido)
    import numpy as np

    def to_rgb565(img: Image.Image) -> bytes:  # noqa: F811
        if img.mode != "RGB":
            img = img.convert("RGB")
        a = np.asarray(img, dtype=np.uint16)
        v = ((a[..., 0] & 0xF8) << 8) | ((a[..., 1] & 0xFC) << 3) | (a[..., 2] >> 3)
        return v.astype("<u2").tobytes()
except ImportError:
    pass


class Turing35:
    # interface comum das telas (ver screens.py)
    family = "turing_a"
    label = 'Turing 3.5"'
    panel = "320x480"
    experimental = False          # testada em aparelho de verdade
    want_full = False
    bytes_per_s = 250_000         # o display engole ~250 KB/s, independente do baud

    def __init__(self, port: Optional[str] = None, orientation: int = PORTRAIT):
        self.port = port or find_port()
        if not self.port:
            raise RuntimeError("Display Turing 3.5 nao encontrado (nenhuma COM com USB35INCH)")
        self.ser = serial.Serial(
            self.port, 115200, bytesize=8, parity="N", stopbits=1,
            timeout=1, write_timeout=5, dsrdtr=False, rtscts=False,
        )
        self.ser.dtr = True
        self.ser.rts = True
        self.lock = threading.RLock()
        self.orientation = orientation
        self.width, self.height = WIDTH, HEIGHT
        self.set_orientation(orientation)

    # ---- camada de comando -------------------------------------------------
    @staticmethod
    def _pack(cmd: int, x0: int = 0, y0: int = 0, x1: int = 0, y1: int = 0, payload: bytes = b"") -> bytes:
        hdr = bytes([
            (x0 >> 2) & 0xFF,
            (((x0 & 3) << 6) + (y0 >> 4)) & 0xFF,
            (((y0 & 0xF) << 4) + (x1 >> 6)) & 0xFF,
            (((x1 & 0x3F) << 2) + (y1 >> 8)) & 0xFF,
            y1 & 0xFF,
            cmd & 0xFF,
        ])
        return hdr + payload

    def _send(self, data: bytes):
        with self.lock:
            self.ser.write(data)

    def close(self):
        try:
            self.ser.close()
        except Exception:
            pass

    # ---- comandos simples --------------------------------------------------
    def reset(self):
        self._send(self._pack(CMD_RESET))
        time.sleep(0.5)

    def clear(self):
        self._send(self._pack(CMD_CLEAR))
        time.sleep(0.01)

    def screen_on(self):
        self._send(self._pack(CMD_SCREEN_ON))

    def screen_off(self):
        self._send(self._pack(CMD_SCREEN_OFF))

    def set_brightness(self, level: int):
        """0 = mais claro, 255 = apagado (escala invertida do firmware)."""
        level = max(0, min(255, int(level)))
        self._send(self._pack(CMD_SET_BRIGHTNESS, level, 0, 0, 0))
        time.sleep(0.01)

    def set_brightness_pct(self, pct: int):
        """0..100% (100 = mais claro)."""
        pct = max(0, min(100, int(pct)))
        self.set_brightness(int(round((100 - pct) * 255 / 100)))

    def set_orientation(self, orientation: int):
        self.orientation = orientation
        if orientation in (LANDSCAPE, REVERSE_LANDSCAPE):
            self.width, self.height = HEIGHT, WIDTH
        else:
            self.width, self.height = WIDTH, HEIGHT
        w, h = self.width, self.height
        payload = bytes([0, 0, 0, 0, 0, 0, 100 + orientation, w >> 8, w & 0xFF, h >> 8, h & 0xFF, 0, 0, 0, 0, 0])
        self._send(self._pack(CMD_SET_ORIENTATION, payload=payload))
        time.sleep(0.01)

    # ---- imagem ------------------------------------------------------------
    def display_image(self, img: Image.Image, x: int = 0, y: int = 0):
        """Desenha img na posicao (x, y). Recorta se passar da borda."""
        w, h = img.size
        if x + w > self.width or y + h > self.height:
            img = img.crop((0, 0, min(w, self.width - x), min(h, self.height - y)))
            w, h = img.size
        if w <= 0 or h <= 0:
            return
        self.display_rgb565(to_rgb565(img), x, y, w, h)

    def display_rgb565(self, data: bytes, x: int, y: int, w: int, h: int):
        """Mesma coisa, mas com os pixels ja convertidos (util pra GIF pre-processado)."""
        with self.lock:
            if USE_INLINE:
                self._send(self._pack(CMD_DISPLAY_BITMAP, x, y, x + w - 1, y + h - 1)
                           + self._pack(CMD_BITMAP_DATA) + data)
                self.ser.flush()
                return
            self._send(self._pack(CMD_DISPLAY_BITMAP, x, y, x + w - 1, y + h - 1))
            self.ser.flush()
            time.sleep(CMD_DELAY)
            self._send(data)
            self.ser.flush()
            time.sleep(CMD_DELAY)

    @property
    def cmd_overhead(self) -> float:
        return 0.002 if USE_INLINE else 2 * CMD_DELAY

    def draw_rgb(self, arr, x: int, y: int):
        """Bloco numpy HxWx3 (RGB) na posicao (x, y): converte pra RGB565 little-endian."""
        a = arr.astype("uint16")
        v = ((a[..., 0] & 0xF8) << 8) | ((a[..., 1] & 0xFC) << 3) | (a[..., 2] >> 3)
        h, w = arr.shape[:2]
        self.display_rgb565(v.astype("<u2").tobytes(), x, y, w, h)

    def fill(self, color=(0, 0, 0)):
        self.display_image(Image.new("RGB", (self.width, self.height), color))
