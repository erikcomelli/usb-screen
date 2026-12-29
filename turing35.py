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
                          # 4 ms na tela real (teste-letreiro, variante C) sem defeito: 20 -> 8 ms por comando.
                          # Os travamentos de 28/12/2026 com 2 e 3 ms nao eram da pausa: ver safe_packets.
# USE_INLINE: manda [197 janela][194 zeros + pixels] num unico write, sem pausa. Testado em 15/11/2026:
# funciona em tiles isolados mas corrompe a imagem sob carga continua (o firmware precisa de tempo
# entre o cabecalho e os pixels e depois deles). Deixar False; o modo seguro e o 197 com pausas.
USE_INLINE = False
# Pixels em blocos de N bytes (0 = um write so). Medido 28/12/2026: blocos de 64 B ajudam so em porta lenta
# do chipset (133 vs 122 KB/s), mas pioram no hub (218 vs 236 KB/s). Por isso fica 0.
# Se mudar, usar multiplo de 64: safe_packets conta com pacotes comecando a cada 64 B.
CHUNK = 0

# PORTA LENTA (medido 29/12/2026 no USB do chipset AMD B650): quando a tela ainda esta desenhando o pacote anterior, o
# controlador do PC so tenta de novo no proximo passo de 0,5 ms, e a tela fica em 125 KB/s (no hub sao 250). Mas um
# pacote pedido logo depois do anterior e aceito na hora se a tela ja estiver livre: com pacotes de 24 B e ~23 us de
# espera ela chega a ~160 KB/s. Maior que isso a tela nao fica pronta a tempo; menor carrega pouco.
FINE_SIZE = 24
FINE_WAIT = 23e-6
FINE_MIN = 1024         # area menor que isso vai do jeito normal
SLOW_PORT = 150_000     # abaixo disso (bytes/s) no jeito normal a porta e lenta: experimenta os pacotes de 24 B
FINE_RECHECK = 60.0     # de tempos em tempos mede o jeito normal de novo (a lentidao podia ser so o PC ocupado)
_FINE_TAIL = {30: 20, 36: 18, 40: 20}  # fim com 6, 12 ou 16 B: junta com o pacote anterior e reparte aqui


PORTRAIT = 0
LANDSCAPE = 2
REVERSE_PORTRAIT = 1
REVERSE_LANDSCAPE = 3


# Byte 11 de cada pacote: nada sai entre 0x88 e 0x97 (troca o bit 3 = 1 nivel de vermelho em 31, num pixel so).
_SAFE_CMD = bytes(b ^ 8 if 0x88 <= b <= 0x97 else b for b in range(256))


def safe_packets(data: bytes) -> bytes:
    """Contorna um defeito do firmware da tela (achado em 29/12/2026): em cada pacote USB de 64 B dos pixels ele le os
    bytes 6 a 11 como se fossem um comando (janela + codigo). Com janela valida e grande e codigo 0x89 ou 0x90, a tela
    para de aceitar dados e so volta tirando da energia. Sao cores comuns: qualquer GIF pode cair nisso, em qualquer
    porta ou cabo. Aqui nenhum pacote sai com o codigo nessa faixa. Conta com cada write comecando um pacote novo."""
    out = bytearray(data)
    out[11::64] = data[11::64].translate(_SAFE_CMD)
    return bytes(out)


_CMD_SIZES = (6, 12, 16)  # pacotes destes tamanhos a tela trata como comando, nao como pixels
_TAIL_CUT = {80: 40, 76: 38, 70: 36, 16: 8, 12: 8, 6: 4}  # fim do envio -> onde repartir (sempre par: nao parte um pixel)


def pixel_writes(data: bytes) -> list:
    """Pixels prontos pra enviar, um item por write. Se o ultimo pacote ficaria com 6, 12 ou 16 B, a tela jogaria ele
    fora (visto na tela real em 29/12/2026: sumiam os ultimos 3 a 8 pixels da area): o fim sai em dois pacotes."""
    n = len(data)
    rest = n % 64
    if rest not in _CMD_SIZES:
        return [safe_packets(data)]
    tail = rest + (64 if n > 64 else 0)
    cut = n - tail + _TAIL_CUT[tail]
    return [safe_packets(p) for p in (data[:n - tail], data[n - tail:cut], data[cut:]) if p]


def fine_packets(data: bytes) -> list:
    """Os pixels em pacotes de FINE_SIZE bytes, ja protegidos (byte 11) e sem pacote de 6, 12 ou 16 B."""
    n = len(data)
    rest = n % FINE_SIZE
    tail = rest + FINE_SIZE if rest in _CMD_SIZES else rest
    out = bytearray(data)
    out[11:n - tail:FINE_SIZE] = data[11:n - tail:FINE_SIZE].translate(_SAFE_CMD)
    data = bytes(out)
    parts = [data[k:k + FINE_SIZE] for k in range(0, n - tail, FINE_SIZE)]
    if tail:
        cut = n - tail + _FINE_TAIL.get(tail, tail)
        parts += [safe_packets(p) for p in (data[n - tail:cut], data[cut:]) if p]
    return parts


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
        self._speeds = {False: 0.0, True: 0.0}  # velocidade medida (bytes/s) em cada jeito: normal, porta lenta
        self._fine = False  # True = porta lenta: pacotes pequenos (ver FINE_SIZE)
        self._mode_n = 0  # bytes medidos desde a ultima troca de jeito
        self._fine_next = 0.0  # no jeito normal: a partir de quando pode trocar; no de porta lenta: quando conferir
        self._ready_at = 0.0  # a tela so aceita o proximo comando a partir deste instante (pausa pos-pixels)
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

    def _wait_ready(self):
        """Cumpre o que falta da pausa depois dos ultimos pixels. A pausa nao e mais dormida na hora:
        o programa desenha o proximo quadro nesse tempo e so espera aqui o que sobrar (a tela recebe a
        mesma pausa de antes)."""
        left = self._ready_at - time.perf_counter()
        if left > 0:
            time.sleep(left)
        self._ready_at = 0.0

    def _send(self, data: bytes):
        with self.lock:
            self._wait_ready()
            self.ser.write(data)

    def close(self):
        try:
            with self.lock:
                self._wait_ready()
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
            t0 = time.perf_counter()
            fine = self._fine and len(data) >= FINE_MIN
            if fine:
                self._send_fine(data)
            for part in () if fine else pixel_writes(data):
                if CHUNK:
                    for k in range(0, len(part), CHUNK):
                        self.ser.write(part[k:k + CHUNK])
                else:
                    self._send(part)
            self.ser.flush()
            self._note_speed(len(data), time.perf_counter() - t0, fine)
            self._ready_at = time.perf_counter() + CMD_DELAY  # pausa cumprida no proximo _send

    def _note_speed(self, nbytes: int, secs: float, fine: bool = False):
        """Velocidade real que a tela esta aceitando (media movel). Muda com a porta: no hub ~225 KB/s,
        direto em algumas portas ~125 KB/s. O FrameBuffer usa isso pra decidir como dividir as regioes."""
        if nbytes < FINE_MIN or secs <= 0:
            return  # envio pequeno demais pra medir direito
        kbs, old = nbytes / secs, self._speeds[fine]
        weight = 0.2 * min(1.0, nbytes / 4096)  # area pequena mede pior: pesa menos
        self.bytes_per_s = self._speeds[fine] = kbs if not old or not self._mode_n else old + weight * (kbs - old)
        self._mode_n += nbytes
        self._pick_mode()

    def _send_fine(self, data: bytes):
        """Porta lenta: um pacote pequeno de cada vez, cada um pedido FINE_WAIT depois do anterior."""
        write, clock = self.ser.write, time.perf_counter
        parts = fine_packets(data)
        end = clock()
        for p in parts:
            go = end + FINE_WAIT
            while clock() < go:  # tao curto que nenhuma espera do Windows serve
                pass
            write(p)
            end = clock()

    def _pick_mode(self):
        """Escolhe sozinho entre o jeito normal e o de porta lenta, pela velocidade medida nesta conexao."""
        normal, fine = self._speeds[False], self._speeds[True]
        if self._mode_n < (24_000 if self._fine else 12_000):  # pouca coisa medida neste jeito ainda
            return
        now = time.monotonic()
        if not self._fine:
            if normal < SLOW_PORT and now >= self._fine_next:
                self._fine, self._mode_n, self._fine_next = True, 0, now + FINE_RECHECK
        elif fine < 1.08 * normal:  # nao compensou nesta porta: volta e so tenta de novo daqui a 10 min
            self._fine, self._mode_n, self._fine_next = False, 0, now + 600
            self.bytes_per_s = normal
        elif now >= self._fine_next:  # confere se a porta continua lenta
            self._fine, self._mode_n = False, 0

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
