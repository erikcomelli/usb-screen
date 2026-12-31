"""
Desenha um layout (layout.py) numa PIL Image e manda pro display so o que mudou.
"""
import locale
import math
import os
import time
from datetime import datetime

# Nomes de dia/mes em portugues embutidos: o strftime do Windows com locale pt_BR devolve cp1252
# e o Python decodifica errado ("terca" com cedilha virava "ter?a").
NAMES = {  # dia, dia curto, mes, mes curto - por idioma (layout.language())
    "pt": (["segunda-feira", "terça-feira", "quarta-feira", "quinta-feira", "sexta-feira", "sábado", "domingo"],
           ["seg", "ter", "qua", "qui", "sex", "sáb", "dom"],
           ["janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto", "setembro", "outubro", "novembro", "dezembro"],
           ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"]),
    "en": (["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"],
           ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"],
           ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"],
           ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]),
    "es": (["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"],
           ["lun", "mar", "mié", "jue", "vie", "sáb", "dom"],
           ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"],
           ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"]),
    "zh": (["星期一", "星期二", "星期三", "星期四", "星期五", "星期六", "星期日"],
           ["周一", "周二", "周三", "周四", "周五", "周六", "周日"],
           [f"{m}月" for m in ("一", "二", "三", "四", "五", "六", "七", "八", "九", "十", "十一", "十二")],
           [f"{m}月" for m in range(1, 13)]),
}
# textos que a propria USB Screen desenha
SCREEN_TXT = {
    "hot": {"pt": "QUENTE:", "en": "HOT:", "es": "CALIENTE:", "zh": "过热："},
    "no_city": {"pt": "Escolha a cidade no editor (Clima)", "en": "Pick a city in the editor (Weather)", "es": "Elige la ciudad en el editor (Clima)", "zh": "请在编辑器中选择城市（天气）"},
    "today": {"pt": "Hoje", "en": "Today", "es": "Hoy", "zh": "\u4eca\u5929"},
    "no_lhm": {"pt": "sem LibreHardwareMonitor", "en": "no LibreHardwareMonitor", "es": "sin LibreHardwareMonitor", "zh": "未运行 LibreHardwareMonitor"},
    "nothing_playing": {"pt": "Nada tocando", "en": "Nothing playing", "es": "Nada sonando", "zh": "没有正在播放的内容"},
    "rain_in": {"pt": "CHUVA EM ~{n} MIN", "en": "RAIN IN ~{n} MIN", "es": "LLUVIA EN ~{n} MIN", "zh": "约 {n} 分钟后下雨"},
    "rain_now": {"pt": "CHUVA CHEGANDO", "en": "RAIN COMING", "es": "LLEGA LA LLUVIA", "zh": "即将下雨"},
}


def screen_txt(key: str) -> str:
    return SCREEN_TXT[key].get(L.language(), SCREEN_TXT[key]["pt"])


_h12_cache = {"t": 0.0, "v": False}


def windows_12h() -> bool:
    """O Windows da pessoa mostra a hora em 12 h? (Painel de Controle > Regiao; relido a cada 60 s)."""
    if time.time() - _h12_cache["t"] > 60:
        v = False
        try:
            import winreg
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Control Panel\International") as k:
                v = str(winreg.QueryValueEx(k, "iTime")[0]).strip() == "0"  # 0 = 12 h, 1 = 24 h
        except OSError:
            pass
        _h12_cache.update(t=time.time(), v=v)
    return _h12_cache["v"]


def uses_12h(hour: str) -> bool:
    return hour == "12" or (hour not in ("24", "12") and windows_12h())


def to_12h(fmt: str, dt) -> str:
    """Formato de relogio em 24 h -> 12 h: %H vira a hora sem zero (1-12) e entra AM/PM (no lugar do %p, ou no fim)."""
    if "%H" not in fmt:
        return fmt
    ampm = "AM" if dt.hour < 12 else "PM"
    fmt = fmt.replace("%H", str(dt.hour % 12 or 12))
    return fmt.replace("%p", ampm) if "%p" in fmt else fmt + " " + ampm


def fmt_date(dt, fmt: str, lang: str = None) -> str:
    """strftime com %A %a %B %b em portugues, independente do idioma do Windows."""
    dias, dias_c, meses, meses_c = NAMES.get(lang or L.language(), NAMES["pt"])
    rep = {"%A": dias[dt.weekday()], "%a": dias_c[dt.weekday()],
           "%B": meses[dt.month - 1], "%b": meses_c[dt.month - 1]}
    out, i = [], 0
    while i < len(fmt):
        tok = fmt[i:i + 2]
        if tok in rep:
            out.append(rep[tok]); i += 2
        elif tok == "%%":
            out.append("%"); i += 2
        elif fmt[i] == "%" and i + 1 < len(fmt):
            out.append(dt.strftime(tok)); i += 2
        else:
            out.append(fmt[i]); i += 1
    return "".join(out)

import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageSequence

import layout as L
import themes
from datasources import SOURCES, format_value
from turing35 import Turing35, CMD_DELAY as CMD_DELAY_S, USE_INLINE


# ===========================================================================
# Envio incremental
# ===========================================================================
class FrameBuffer:
    """Guarda o ultimo frame enviado e manda so as regioes que mudaram."""

    BYTES_PER_S = 250_000

    def __init__(self, dev: Turing35, band: int = 8, offset=(0, 0)):
        self.dev = dev
        self.band = band
        self.offset = offset
        self.prev = None
        self.pending = False  # ficou regiao suja adiada (nao coube no orcamento)
        self.deferred_since = None  # desde quando ha regiao esperando (anti-fome)
        # cada tela tem sua vazao e seu custo por comando (screens.py); a Turing 3.5" e o padrao
        self.cmd_overhead = getattr(dev, "cmd_overhead", 2 * CMD_DELAY_S if not USE_INLINE else 0.002)

    @property
    def bytes_per_s(self) -> float:
        """Velocidade da tela: a medida ao vivo pelo driver (muda com a porta USB), ou o padrao dela."""
        return max(20_000.0, float(getattr(self.dev, "bytes_per_s", self.BYTES_PER_S) or self.BYTES_PER_S))

    def cost(self, nbytes: int) -> float:
        return nbytes / self.bytes_per_s + self.cmd_overhead

    @staticmethod
    def to565(img: Image.Image) -> np.ndarray:
        a = np.asarray(img.convert("RGB"), dtype=np.uint16)
        return ((a[..., 0] & 0xF8) << 8) | ((a[..., 1] & 0xFC) << 3) | (a[..., 2] >> 3)

    SPLIT_BLOCK = 8  # granularidade (linhas) dos cortes da divisao em sub-faixas

    def _split_rows(self, diff, y0: int, y1: int, pause_bytes: int):
        """Divide as linhas [y0,y1) em sub-faixas que minimizam (bytes enviados + pause_bytes por comando),
        cortando so em multiplos de SPLIT_BLOCK linhas (programacao dinamica; ~0,1 ms num GIF 136x110).
        Cada sub-faixa ja sai encolhida pras linhas que mudaram de fato."""
        blk = self.SPLIT_BLOCK
        if y1 - y0 <= blk or USE_INLINE:
            return [(y0, y1)]
        sub = diff[y0:y1]
        rows_any = sub.any(axis=1)
        n = (y1 - y0 + blk - 1) // blk
        info = []  # por bloco: (primeira linha suja, ultima, coluna min, coluna max) ou None
        for k in range(n):
            a, b = k * blk, min((k + 1) * blk, y1 - y0)
            ys = np.flatnonzero(rows_any[a:b])
            if not len(ys):
                info.append(None)
                continue
            xs = np.flatnonzero(sub[a:b].any(axis=0))
            info.append((a + int(ys[0]), a + int(ys[-1]), int(xs[0]), int(xs[-1])))
        best = [0.0] + [0.0] * n
        cut = [0] * (n + 1)
        for j in range(1, n + 1):
            fy = ly = fx = lx = None
            bj = None
            for i in range(j - 1, -1, -1):  # sub-faixa = blocos i..j-1
                inf = info[i]
                if inf is not None:
                    fy = inf[0]
                    ly = inf[1] if ly is None else ly
                    fx = inf[2] if fx is None else min(fx, inf[2])
                    lx = inf[3] if lx is None else max(lx, inf[3])
                c = best[i] + ((ly - fy + 1) * (lx - fx + 1) * 2 + pause_bytes if fy is not None else 0)
                if bj is None or c < bj:
                    bj, cut[j] = c, i
            best[j] = bj
        out = []
        j = n
        while j > 0:
            i = cut[j]
            seg = [inf for inf in info[i:j] if inf is not None]
            if seg:  # encolhe pras linhas sujas
                out.append((y0 + seg[0][0], y0 + seg[-1][1] + 1))
            j = i
        return out[::-1] or [(y0, y1)]

    def push(self, img: Image.Image, force: bool = False, budget: float = None, priority=()) -> int:
        """Manda o que mudou. budget = segundos que este push pode gastar (as regioes que nao
        couberem ficam pra proxima chamada, self.pending=True). priority = caixas (x0,y0,x1,y1)
        cujas regioes vao primeiro (o GIF), e sempre sao enviadas."""
        rgb = np.asarray(img.convert("RGB"))
        cur = self.to565(img)
        h, w = cur.shape
        ox, oy = self.offset
        if getattr(self.dev, "want_full", False):
            force = True  # a tela pediu a imagem inteira (ex. rev C com needReSend, ou mudou a orientacao)
        if force or self.prev is None or self.prev.shape != cur.shape:
            self.dev.draw_rgb(rgb, ox, oy)
            self.prev = cur.copy()
            self.pending = False
            return w * h * 2
        diff = cur != self.prev
        diff_rows = np.any(diff, axis=1)
        if not diff_rows.any():
            self.pending = False
            return 0
        # bytes que dariam pra mandar no tempo das pausas de um comando, na velocidade REAL da tela agora:
        # juntar regioes so compensa se o lixo extra for menor que isso
        bps = self.bytes_per_s
        pause_bytes = int(2 * CMD_DELAY_S * bps) if not USE_INLINE else 600  # inline: so o custo do cabecalho
        # 1) faixas de linhas sujas, cada uma recortada nas colunas
        regs = []  # [x0, y0, x1, y1)
        y = 0
        while y < h:
            if not diff_rows[y]:
                y += 1
                continue
            y0 = y
            y1 = y
            while y1 < h:
                if diff_rows[y1]:
                    y1 += 1
                    continue
                gap_end = min(y1 + self.band, h)
                if diff_rows[y1:gap_end].any():
                    y1 = gap_end
                else:
                    break
            y1 = min(y1, h)
            # faixa alta (ex. GIF): divide em sub-faixas quando o recorte mais justo economiza mais
            # bytes do que custa o comando a mais
            for sy0, sy1 in self._split_rows(diff, y0, y1, pause_bytes):
                xs = np.flatnonzero(np.any(diff[sy0:sy1], axis=0))
                if not len(xs):
                    continue
                # quebra em grupos de colunas: so junta dois grupos se o vao custar menos que um comando a mais
                max_gap = max(1, pause_bytes // max(1, (sy1 - sy0) * 2)) if not USE_INLINE else 8
                start_x = prev_x = int(xs[0])
                for xv in xs[1:]:
                    xv = int(xv)
                    if xv - prev_x - 1 > max_gap:
                        regs.append([start_x, sy0, prev_x + 1, sy1])
                        start_x = xv
                    prev_x = xv
                regs.append([start_x, sy0, prev_x + 1, sy1])
            y = y1
        # 2) junta faixas vizinhas quando os bytes extras custam menos que as pausas de um
        #    comando a mais (pause_bytes, calculado acima pela velocidade medida). Menos comandos = menos stall.
        merged = [regs[0]]
        for r in regs[1:]:
            m = merged[-1]
            ux0, uy0, ux1, uy1 = min(m[0], r[0]), m[1], max(m[2], r[2]), r[3]
            extra = (ux1 - ux0) * (uy1 - uy0) - (m[2] - m[0]) * (m[3] - m[1]) - (r[2] - r[0]) * (r[3] - r[1])
            if extra * 2 <= pause_bytes:
                merged[-1] = [ux0, uy0, ux1, uy1]
            else:
                merged.append(r)
        def is_pri(r):
            return any(r[0] < b[2] and r[2] > b[0] and r[1] < b[3] and r[3] > b[1] for b in priority)
        merged.sort(key=lambda r: 0 if is_pri(r) else 1)
        sent = 0
        spent = 0.0
        deferred = False
        forced = False
        for r in merged:
            x0, y0, x1, y1 = r
            nbytes = (x1 - x0) * (y1 - y0) * 2
            c = self.cost(nbytes)
            starving = self.deferred_since is not None and time.perf_counter() - self.deferred_since > 1.0
            if budget is not None and not is_pri(r) and spent + c > budget and not (starving and not forced):
                deferred = True  # fica suja em self.prev e vai na proxima chamada
                continue
            if budget is not None and not is_pri(r) and spent + c > budget:
                forced = True  # passou por fome: so uma por vez
            self.dev.draw_rgb(rgb[y0:y1, x0:x1], x0 + ox, y0 + oy)
            self.prev[y0:y1, x0:x1] = cur[y0:y1, x0:x1]
            sent += nbytes
            spent += c
        self.pending = deferred
        if deferred:
            if self.deferred_since is None:
                self.deferred_since = time.perf_counter()
        else:
            self.deferred_since = None
        return sent


# ===========================================================================
# GIF
# ===========================================================================
def _place(bw, bh, fw, fh, align="center", valign="middle"):
    x = {"left": 0, "center": (bw - fw) // 2, "right": bw - fw}.get(align, (bw - fw) // 2)
    y = {"top": 0, "middle": (bh - fh) // 2, "bottom": bh - fh}.get(valign, (bh - fh) // 2)
    return x, y


def load_gif(path: str, box: tuple, fit: bool = True, bg=(0, 0, 0), align="center", valign="middle",
             transparent: bool = False):
    """Lista de (Image do tamanho box, duracao_s). transparent=True mantem o canal alfa (RGBA)
    pra compor por cima do que ja estiver desenhado; senao achata sobre bg (RGB)."""
    im = Image.open(path)
    bw, bh = box
    frames = []
    for fr in ImageSequence.Iterator(im):
        dur = fr.info.get("duration", im.info.get("duration", 100)) or 100
        f = fr.convert("RGBA")
        if fit:
            f.thumbnail((bw, bh), Image.LANCZOS)
        else:
            f = f.resize((bw, bh), Image.LANCZOS)
        canvas = Image.new("RGBA", (bw, bh), (0, 0, 0, 0)) if transparent else Image.new("RGB", (bw, bh), bg)
        canvas.paste(f, _place(bw, bh, f.width, f.height, align, valign), f)
        frames.append((canvas, max(dur, 20) / 1000.0))
    return frames


class GifPlayer:
    """Escolhe o frame pelo relogio (tempo real): pula os que nao deu tempo de mandar."""

    def __init__(self, frames, realtime: bool = True):
        self.frames = frames
        self.realtime = realtime
        self.t0 = time.perf_counter()
        self.idx = -1
        self.loop = 0
        self.total = sum(d for _, d in frames) or 1.0
        self.starts = []
        acc = 0.0
        for _, d in frames:
            self.starts.append(acc)
            acc += d

    def frame_at(self, now=None):
        """Retorna a imagem do frame que deve estar na tela agora."""
        if not self.frames:
            return None
        if not self.realtime:
            self.idx = (self.idx + 1) % len(self.frames)
            return self.frames[self.idx][0]
        el = (now or time.perf_counter()) - self.t0
        loop = int(el // self.total)
        t = el - loop * self.total
        i = 0
        for k, st in enumerate(self.starts):
            if st <= t:
                i = k
        self.idx, self.loop = i, loop
        return self.frames[i][0]

    def time_to_next(self, now=None) -> float:
        """Segundos ate o proximo frame trocar (tempo real)."""
        if not self.frames or not self.realtime:
            return 0.1
        el = (now or time.perf_counter()) - self.t0
        t = el - int(el // self.total) * self.total
        i = 0
        for k, st in enumerate(self.starts):
            if st <= t:
                i = k
        return max(0.005, self.starts[i] + self.frames[i][1] - t)

    def next(self):
        """Compatibilidade com o modo 'gif' do usbmon: (frame, dur) ou (None, espera)."""
        if not self.realtime:
            self.idx = (self.idx + 1) % len(self.frames)
            if self.idx == 0:
                self.loop += 1
            return self.frames[self.idx]
        el = time.perf_counter() - self.t0
        loop = int(el // self.total)
        t = el - loop * self.total
        i = 0
        for k, st in enumerate(self.starts):
            if st <= t:
                i = k
        if i == self.idx and loop == self.loop:
            return None, max(0.001, self.starts[i] + self.frames[i][1] - t)
        self.idx, self.loop = i, loop
        return self.frames[i]


# ===========================================================================
# Renderizador
# ===========================================================================
_FONT_CACHE = {}


# fontes por escrita: a Segoe UI nao tem japones/chines/coreano/tailandes... (viram quadradinhos)
_SCRIPT_FONTS = {
    "ja": (("YuGothB.ttc", "meiryob.ttc", "msgothic.ttc"), ("YuGothM.ttc", "meiryo.ttc", "msgothic.ttc")),
    "zh": (("msyhbd.ttc", "msyh.ttc", "simhei.ttf"), ("msyh.ttc", "simhei.ttf")),
    "ko": (("malgunbd.ttf", "malgun.ttf"), ("malgun.ttf",)),
    "th": (("LeelaUIb.ttf", "LeelawUI.ttf"), ("LeelawUI.ttf",)),
    "in": (("NirmalaB.ttc", "Nirmala.ttc"), ("Nirmala.ttc",)),
}


def script_of(txt: str):
    """Escrita que precisa de outra fonte: ja (kana), ko (hangul), zh (ideogramas/pontuacao CJK sem kana),
    th, in (indianas). None = latim/cirilico/grego, que a Segoe UI cobre."""
    han = False
    for ch in txt or "":
        o = ord(ch)
        if o < 0x0E00:
            continue
        if 0x3040 <= o <= 0x30FF or 0x31F0 <= o <= 0x31FF or 0xFF66 <= o <= 0xFF9F:
            return "ja"
        if 0xAC00 <= o <= 0xD7AF or 0x1100 <= o <= 0x11FF or 0x3130 <= o <= 0x318F:
            return "ko"
        if 0x0E00 <= o <= 0x0E7F:
            return "th"
        if 0x0900 <= o <= 0x0DFF:
            return "in"
        if 0x3000 <= o <= 0x303F or 0x3400 <= o <= 0x4DBF or 0x4E00 <= o <= 0x9FFF or 0xF900 <= o <= 0xFAFF or 0xFF00 <= o <= 0xFF65:
            han = True
    return "zh" if han else None


def for_text(fnt, txt):
    """A mesma fonte (tamanho/negrito), trocada pela que tem os caracteres do texto, se precisar."""
    k = getattr(fnt, "_usb", None)
    if not k or not txt:
        return fnt
    sc = script_of(txt)
    return font(k[0], k[1], sc) if sc else fnt


def font(size: int, bold: bool = False, script: str = None):
    if script is None and L.language() == "zh":
        script = "zh"  # interface em chines: Microsoft YaHei (tem latim e ideogramas)
    key = (size, bold, script)
    if key in _FONT_CACHE:
        return _FONT_CACHE[key]
    f = None
    names = [("segoeuib.ttf" if bold else "segoeui.ttf"), ("arialbd.ttf" if bold else "arial.ttf")]
    if script in _SCRIPT_FONTS:
        names = list(_SCRIPT_FONTS[script][0 if bold else 1]) + names
    for name in names:
        try:
            f = ImageFont.truetype(name, size)
            break
        except OSError:
            continue
    if f is None:
        f = ImageFont.load_default()
    try:
        f._usb = (size, bold)  # pra for_text achar a fonte equivalente de outra escrita
    except AttributeError:
        pass
    _FONT_CACHE[key] = f
    return f


def hexcolor(s, default=(255, 255, 255)):
    try:
        s = s.lstrip("#")
        return tuple(int(s[i:i + 2], 16) for i in (0, 2, 4))
    except (ValueError, AttributeError, IndexError):
        return default


ARROWS = {"↓": "down", "↑": "up"}


def _draw_arrow(dr, x, cy, w, size, kind, fill):
    """Seta vertical desenhada como forma (haste + triangulo), nitida em qualquer tamanho."""
    hh = size * 0.34
    cx = x + w / 2
    top, bot = cy - hh, cy + hh
    sw = max(2, int(size / 7))
    if kind == "down":
        dr.line([(cx, top), (cx, bot - hh * 0.8)], fill=fill, width=sw)
        dr.polygon([(cx - w / 2, bot - hh * 0.95), (cx + w / 2, bot - hh * 0.95), (cx, bot)], fill=fill)
    else:
        dr.line([(cx, bot), (cx, top + hh * 0.8)], fill=fill, width=sw)
        dr.polygon([(cx - w / 2, top + hh * 0.95), (cx + w / 2, top + hh * 0.95), (cx, top)], fill=fill)


# ---- emoji: trechos com emoji usam a Segoe UI Emoji (colorida); o resto do texto segue na fonte normal ----
_EMOJI_DROP = {0xFE0E, 0xFE0F, 0x200D, 0x20E3} | set(range(0x1F3FB, 0x1F400))  # variacao, ZWJ, tom de pele
_EMOJI_FONTS = {}
_GLYPH_CACHE = {}


def _emoji_font(size):
    size = max(8, int(size * 0.92))
    if size not in _EMOJI_FONTS:
        try:
            _EMOJI_FONTS[size] = ImageFont.truetype("seguiemj.ttf", size)
        except OSError:
            _EMOJI_FONTS[size] = None
    return _EMOJI_FONTS[size]


_SYM_FONTS = {}


def _sym_font(size):
    """Segoe UI Symbol: simbolos que nem a fonte normal nem a de emoji tem (★, ❚, ♪...). Monocromatica."""
    if size not in _SYM_FONTS:
        try:
            _SYM_FONTS[size] = ImageFont.truetype("seguisym.ttf", size)
        except OSError:
            _SYM_FONTS[size] = None
    return _SYM_FONTS[size]


def _has_glyph(f, ch):
    """A fonte tem o caractere? (compara com o desenho do 'glifo ausente')."""
    key = (id(f), ch)
    if key not in _GLYPH_CACHE:
        try:
            _GLYPH_CACHE[key] = bytes(f.getmask(ch)) != bytes(f.getmask("￿"))
        except Exception:
            _GLYPH_CACHE[key] = True
    return _GLYPH_CACHE[key]


def _char_kind(ch, fnt):
    """"e" = emoji colorido, "s" = Segoe UI Symbol, "t" = fonte normal."""
    o = ord(ch)
    if o >= 0x1F000 or o in _EMOJI_DROP:
        return "e"
    if 0x2190 <= o <= 0x2BFF and ch not in ARROWS and not _has_glyph(fnt, ch):  # simbolos/dingbats
        size = getattr(fnt, "size", 12)
        ef = _emoji_font(size)
        if ef is not None and _has_glyph(ef, ch):
            return "e"
        sf = _sym_font(size)
        if sf is not None and _has_glyph(sf, ch):
            return "s"
    return "t"


def _segments(dr, txt, fnt):
    """Quebra o texto em trechos: ("t", texto, fonte), ("e", emoji, fonte de emoji), ("a", seta, None).
    Devolve (fonte base, [(tipo, texto, fonte, largura)])."""
    fnt = for_text(fnt, txt)
    size = getattr(fnt, "size", 12)
    aw = max(5, int(size * 0.55)) + 3
    segs, buf, kind = [], "", "t"
    def flush():
        nonlocal buf
        if buf:
            if kind == "e":
                ef = _emoji_font(size)
                t = "".join(c for c in buf if ord(c) not in _EMOJI_DROP)
                if t and ef is not None:
                    segs.append(("e", t, ef, dr.textlength(t, font=ef)))
            elif kind == "s":
                sf = _sym_font(size)
                segs.append(("s", buf, sf, dr.textlength(buf, font=sf)))
            else:
                segs.append(("t", buf, fnt, dr.textlength(buf, font=fnt)))
            buf = ""
    for c in txt:
        if c in ARROWS:
            flush()
            segs.append(("a", ARROWS[c], None, aw))
            continue
        k = _char_kind(c, fnt)
        if k != kind:
            flush()
            kind = k
        buf += c
    flush()
    return fnt, segs


def _plain(txt):
    """Texto sem seta nem emoji: vai direto pro dr.text (caminho rapido)."""
    for c in txt:
        o = ord(c)
        if c in ARROWS or o >= 0x1F000 or 0x2190 <= o <= 0x2BFF or o in _EMOJI_DROP:
            return False
    return True


def text_width(dr, txt, fnt) -> float:
    """Largura que draw_text vai ocupar (setas e emoji tem largura propria)."""
    if _plain(txt):
        return dr.textlength(txt, font=for_text(fnt, txt))
    return sum(w for *_, w in _segments(dr, txt, fnt)[1])


def draw_text(dr, x, y, txt, fnt, fill, anchor="lm"):
    """dr.text, mas: setas (U+2193/U+2191) viram formas vetoriais; emoji saem coloridos (Segoe UI Emoji);
    texto em japones/chines/coreano... troca sozinho pra uma fonte que tem esses caracteres."""
    if _plain(txt):
        dr.text((x, y), txt, font=for_text(fnt, txt), fill=fill, anchor=anchor)
        return
    fnt, segs = _segments(dr, txt, fnt)
    size = getattr(fnt, "size", 12)
    aw = max(5, int(size * 0.55))
    total = sum(w for *_, w in segs)
    h = anchor[0] if anchor else "l"
    v = anchor[1] if len(anchor) > 1 else "m"
    x0 = x - (total / 2 if h == "m" else total if h == "r" else 0)
    bb = dr.textbbox((0, y), "0", font=fnt, anchor="l" + v)
    cy = (bb[1] + bb[3]) / 2
    cur = x0
    for k, t, f, w in segs:
        if k == "t":
            dr.text((cur, y), t, font=f, fill=fill, anchor="l" + v)
        elif k == "s":
            dr.text((cur, cy), t, font=f, fill=fill, anchor="lm")
        elif k == "e":
            dr.text((cur, cy), t, font=f, embedded_color=True, anchor="lm")  # centrado na altura do texto
        else:
            _draw_arrow(dr, cur + 1, cy, aw, size, t, fill)
        cur += w


# ---------------------------------------------------------------------------
# icones de clima desenhados em vetor com suavizacao (desenha 4x maior e reduz)
# ---------------------------------------------------------------------------
SUN, MOON, CLOUD, CLOUD_BACK, CLOUD_DARK, DROP, SNOW, BOLT, FOG = (
    (255, 193, 7), (236, 238, 245), (226, 232, 240), (172, 182, 198), (150, 160, 178),
    (64, 180, 245), (240, 248, 255), (255, 206, 46), (176, 184, 198))
_SS = 4  # fator de supersampling


def _cloud(d, cx, cy, s, fill):
    """Nuvem classica: base reta e arredondada + tres "bolhas" (a do meio maior), largura ~s."""
    base_t, base_b = cy - s * 0.02, cy + s * 0.26
    r_end = (base_b - base_t) / 2
    d.rounded_rectangle([cx - s * 0.46, base_t, cx + s * 0.46, base_b], radius=r_end, fill=fill)
    for bx, by, br in ((-0.24, 0.04, 0.2), (0.03, -0.08, 0.27), (0.27, 0.06, 0.17)):
        x, y, r = cx + s * bx, cy + s * by, s * br
        d.ellipse([x - r, y - r, x + r, y + r], fill=fill)


def _sun(d, cx, cy, s, fill):
    import math as _m
    r = s * 0.2
    w = max(2, int(s * 0.075))
    for k in range(8):
        a = _m.pi / 4 * k + _m.pi / 8
        x0, y0 = cx + _m.cos(a) * r * 1.5, cy + _m.sin(a) * r * 1.5
        x1, y1 = cx + _m.cos(a) * r * 2.15, cy + _m.sin(a) * r * 2.15
        d.line([(x0, y0), (x1, y1)], fill=fill, width=w)
        for (px, py) in ((x0, y0), (x1, y1)):  # pontas arredondadas
            d.ellipse([px - w / 2, py - w / 2, px + w / 2, py + w / 2], fill=fill)
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=fill)


def _moon(d, cx, cy, s, fill):
    """Lua crescente: circulo cheio menos outro circulo deslocado (feito com a mascara de transparencia)."""
    r = s * 0.3
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=fill)
    ox, oy = r * 0.6, -r * 0.3
    d.ellipse([cx - r + ox, cy - r + oy, cx + r + ox, cy + r + oy], fill=(0, 0, 0, 0))


def _drop(d, cx, cy, s, fill):
    r = s * 0.3
    d.ellipse([cx - r, cy - r * 0.15, cx + r, cy + r * 1.85], fill=fill)
    d.polygon([(cx, cy - s * 0.55), (cx - r * 0.93, cy + r * 0.62), (cx + r * 0.93, cy + r * 0.62)], fill=fill)


def _paint(group, s, is_day, style, mono):
    """Desenha o icone num quadro RGBA de lado ~1.3*s (coordenadas do quadro, ja ampliado)."""
    from PIL import Image as _I, ImageDraw as _D
    m = style == "mono"
    S = int(s * _SS)
    pad = int(S * 0.15)
    im = _I.new("RGBA", (S + 2 * pad, S + 2 * pad), (0, 0, 0, 0))
    d = _D.Draw(im)
    cx = cy = pad + S / 2
    sun = mono if m else SUN
    moon = mono if m else MOON
    cloud = mono if m else CLOUD
    back = tuple(int(c * 0.72) for c in mono) if m else CLOUD_BACK
    dark = tuple(int(c * 0.72) for c in mono) if m else CLOUD_DARK
    drop = mono if m else DROP
    lw = max(2, int(S * 0.075))
    if group == "clear":
        (_sun if is_day else _moon)(d, cx, cy, S, sun if is_day else moon)
    elif group == "partly":
        (_sun if is_day else _moon)(d, cx - S * 0.17, cy - S * 0.15, S * 0.72, sun if is_day else moon)
        _cloud(d, cx + S * 0.07, cy + S * 0.1, S * 0.82, cloud)
    elif group == "cloudy":
        _cloud(d, cx + S * 0.12, cy - S * 0.1, S * 0.62, back)  # nuvem de tras, menor e mais escura
        _cloud(d, cx - S * 0.04, cy + S * 0.06, S * 0.86, cloud)
    elif group == "fog":
        _cloud(d, cx, cy - S * 0.14, S * 0.78, back)
        for k, yy in enumerate((0.16, 0.3)):
            x0, x1 = cx - S * (0.4 - 0.08 * k), cx + S * (0.36 - 0.04 * k)
            d.rounded_rectangle([x0, cy + S * yy - lw / 2, x1, cy + S * yy + lw / 2], radius=lw / 2, fill=cloud if m else FOG)
    else:  # chuva, garoa, neve, tempestade: nuvem escura em cima
        _cloud(d, cx, cy - S * 0.14, S * 0.92, dark if group in ("rain", "storm", "drizzle") else cloud)
        if group in ("rain", "drizzle"):
            for k in range(3):
                x0 = cx - S * 0.2 + k * S * 0.2
                if group == "rain":
                    _drop(d, x0, cy + S * 0.26, S * 0.16, drop)
                else:
                    r = S * 0.035
                    for yy in (0.22, 0.34):
                        d.ellipse([x0 - r, cy + S * yy - r, x0 + r, cy + S * yy + r], fill=drop)
        elif group == "snow":
            for k in range(3):
                x0, y0, r = cx - S * 0.2 + k * S * 0.2, cy + S * (0.26 if k != 1 else 0.33), S * 0.05
                d.ellipse([x0 - r, y0 - r, x0 + r, y0 + r], fill=mono if m else SNOW)
        elif group == "storm":
            b = [(cx + S * 0.04, cy + S * 0.08), (cx - S * 0.12, cy + S * 0.3), (cx - S * 0.01, cy + S * 0.3),
                 (cx - S * 0.08, cy + S * 0.48), (cx + S * 0.14, cy + S * 0.22), (cx + S * 0.03, cy + S * 0.22)]
            d.polygon(b, fill=mono if m else BOLT)
    return im, pad


def _paint_line(group, s, is_day, style, mono):
    """Icones minimalistas: so traco fino (estilo "line"). "line_color" destaca sol/gotas/raio."""
    from PIL import Image as _I, ImageChops as _C, ImageDraw as _D, ImageFilter as _F
    S = int(s * _SS)
    pad = int(S * 0.15)
    size = S + 2 * pad
    im = _I.new("RGBA", (size, size), (0, 0, 0, 0))
    cx = cy = pad + S / 2
    acc = style == "line_color"
    col = tuple(mono[:3])
    c_sun, c_drop, c_bolt = (SUN if acc else col), (DROP if acc else col), (BOLT if acc else col)
    sw = max(3, int(S * 0.06))  # espessura do traco
    k = sw * 2 + 1

    def mask(fn):
        m = _I.new("L", (size, size), 0)
        fn(_D.Draw(m), 255)
        return m

    def outline(fn, color):
        m = mask(fn)
        small = m.resize((size // 2, size // 2), _I.BILINEAR)
        for _ in range(max(1, sw // 2)):  # erosao de sw px (na metade da resolucao)
            small = small.filter(_F.MinFilter(3))
        inner = small.resize((size, size), _I.BILINEAR)
        ring = _C.subtract(m, inner)
        im.paste(_I.new("RGBA", (size, size), color + (255,)), (0, 0), ring)

    def erase(fn):  # abre espaco (ex.: sol atras da nuvem)
        im.paste((0, 0, 0, 0), (0, 0), mask(fn))

    def stroke_line(p0, p1, color, w=sw):
        d = _D.Draw(im)
        d.line([p0, p1], fill=color, width=int(w))
        for (px, py) in (p0, p1):
            d.ellipse([px - w / 2, py - w / 2, px + w / 2, py + w / 2], fill=color)

    def sun(x, y, sz, color):
        import math as _m
        r = sz * 0.19
        outline(lambda d, f: d.ellipse([x - r, y - r, x + r, y + r], fill=f), color)
        for i in range(8):
            a = _m.pi / 4 * i
            stroke_line((x + _m.cos(a) * r * 1.6, y + _m.sin(a) * r * 1.6), (x + _m.cos(a) * r * 2.25, y + _m.sin(a) * r * 2.25), color)

    def moon(x, y, sz, color):
        r = sz * 0.3
        ox, oy = r * 0.6, -r * 0.3

        def crescent(d, f):
            d.ellipse([x - r, y - r, x + r, y + r], fill=f)
            d.ellipse([x - r + ox, y - r + oy, x + r + ox, y + r + oy], fill=0)
        outline(crescent, color)

    def cloud(x, y, sz, color, clear_behind=False):
        fn = lambda d, f: _cloud(d, x, y, sz, f)
        if clear_behind:
            erase(fn)
        outline(fn, color)

    if group == "clear":
        (sun(cx, cy, S, c_sun) if is_day else moon(cx, cy, S, c_sun if acc else col))
    elif group == "partly":
        (sun(cx - S * 0.17, cy - S * 0.15, S * 0.74, c_sun) if is_day else moon(cx - S * 0.17, cy - S * 0.15, S * 0.8, col))
        cloud(cx + S * 0.07, cy + S * 0.1, S * 0.82, col, clear_behind=True)
    elif group == "cloudy":
        cloud(cx + S * 0.12, cy - S * 0.12, S * 0.62, col)
        cloud(cx - S * 0.04, cy + S * 0.06, S * 0.86, col, clear_behind=True)
    elif group == "fog":
        cloud(cx, cy - S * 0.14, S * 0.8, col)
        for i, yy in enumerate((0.18, 0.32)):
            stroke_line((cx - S * (0.38 - 0.08 * i), cy + S * yy), (cx + S * (0.34 - 0.04 * i), cy + S * yy), col)
    else:
        cloud(cx, cy - S * 0.15, S * 0.9, col)
        if group == "rain":
            for i in range(3):
                x0 = cx - S * 0.2 + i * S * 0.2
                stroke_line((x0, cy + S * 0.2), (x0 - S * 0.07, cy + S * 0.38), c_drop)
        elif group == "drizzle":
            r = sw * 0.75
            d = _D.Draw(im)
            for i in range(3):
                x0 = cx - S * 0.2 + i * S * 0.2
                for yy in (0.24, 0.36):
                    d.ellipse([x0 - r, cy + S * yy - r, x0 + r, cy + S * yy + r], fill=c_drop)
        elif group == "snow":
            import math as _m
            for i in range(3):
                x0, y0, r = cx - S * 0.2 + i * S * 0.2, cy + S * (0.27 if i != 1 else 0.34), S * 0.05
                for a in (0, 60, 120):
                    ar = _m.radians(a)
                    stroke_line((x0 - _m.cos(ar) * r, y0 - _m.sin(ar) * r), (x0 + _m.cos(ar) * r, y0 + _m.sin(ar) * r), col, w=max(2, sw * 0.7))
        elif group == "storm":
            pts = [(cx + S * 0.05, cy + S * 0.1), (cx - S * 0.1, cy + S * 0.3), (cx + S * 0.04, cy + S * 0.3), (cx - S * 0.08, cy + S * 0.48)]
            for a, b in zip(pts, pts[1:]):
                stroke_line(a, b, c_bolt)
    return im, pad


_RING_CACHE = {}


def draw_capsule(img, x0, y0, x1, y1, color, x1_fill=None):
    """Barra com pontas arredondadas e suavizadas (desenha 4x maior e reduz). x1_fill = onde termina o
    preenchimento (float; a ponta fica suave mesmo andando de fracao em fracao de pixel)."""
    SS = 4
    bx0, by0 = int(x0), int(y0)
    bw, bh = int(math.ceil(x1)) - bx0 + 1, int(math.ceil(y1)) - by0 + 1
    if bw <= 0 or bh <= 0:
        return
    end = x1 if x1_fill is None else x1_fill
    mask = Image.new("L", (bw * SS, bh * SS), 0)
    md = ImageDraw.Draw(mask)
    hh = (y1 - y0) * SS
    rx0, ry0 = (x0 - bx0) * SS, (y0 - by0) * SS
    rx1 = max(rx0 + hh, (end - bx0) * SS)
    md.rounded_rectangle([rx0, ry0, rx1 - 1, ry0 + hh - 1], radius=hh / 2, fill=255)
    mask = mask.resize((bw, bh), Image.LANCZOS)
    img.paste(Image.new("RGB", (bw, bh), tuple(color[:3])), (bx0, by0), mask)


def draw_ring(img, cx, cy, d, th, track, color, start, sweep, pct):
    """Anel/arco suavizado (desenha 4x maior e reduz): trilho de `sweep` graus a partir de `start`
    e o valor por cima, com pontas arredondadas. Sem serrilhado nem pontinhos do trilho vazando."""
    import math as _m
    from PIL import Image as _I, ImageDraw as _D
    d, th = max(4, int(d)), max(1, int(th))
    q = round(max(0.0, min(1.0, pct)) * 400) / 400  # 0,25% de passo: cache pequeno, sem diferenca visivel
    key = (d, th, tuple(track[:3]), tuple(color[:3]), start, sweep, q)
    out = _RING_CACHE.get(key)
    if out is None:
        S, T = d * _SS, th * _SS
        im = _I.new("RGBA", (S, S), (0, 0, 0, 0))
        dr = _D.Draw(im)
        box = [T / 2, T / 2, S - T / 2, S - T / 2]
        r = (S - T) / 2
        c = S / 2

        def arc(a0, a1, fill, caps):
            # largura centrada na linha media do anel (o PIL desenha a largura pra dentro da caixa)
            dr.arc([box[0] - T / 2, box[1] - T / 2, box[2] + T / 2, box[3] + T / 2], a0, a1, fill=fill, width=T)
            if caps:
                for a in (a0, a1):
                    px, py = c + r * _m.cos(_m.radians(a)), c + r * _m.sin(_m.radians(a))
                    dr.ellipse([px - T / 2, py - T / 2, px + T / 2, py + T / 2], fill=fill)
        full = sweep >= 360
        arc(start, start + sweep if not full else start + 360, tuple(track[:3]), not full)
        if q > 0:
            arc(start, start + sweep * q, tuple(color[:3]), True)
        out = im.resize((d, d), _I.LANCZOS)
        if len(_RING_CACHE) > 64:
            _RING_CACHE.clear()
        _RING_CACHE[key] = out
    img.paste(out, (int(round(cx - d / 2)), int(round(cy - d / 2))), out)


_ICON_CACHE = {}


def draw_weather_icon(img, cx, cy, s, group, is_day=1, style="color", mono=(255, 255, 255)):
    """Desenha o icone (lado ~s, centrado em cx, cy) com bordas suaves.
    group: clear, partly, cloudy, fog, drizzle, rain, snow, storm.
    style: color (cheio colorido), mono (cheio numa cor), line (traco fino numa cor), line_color (traco com destaques)."""
    from PIL import Image as _I
    s = max(8, int(s))
    # contraste automatico: olha o fundo onde o icone vai ficar (caixa ou fundo da tela, ja desenhados)
    bg = _bg_color(img, int(cx - s / 2), int(cy - s / 2), s)
    light_bg = _lum(bg) > 0.55
    tinted = style in ("mono", "line", "lucide")
    if tinted:
        mono = _contrast_color(tuple(mono[:3]), bg)
    key = (group, s, bool(is_day), style, tuple(mono[:3]), light_bg and not tinted)
    hit = _ICON_CACHE.get(key)
    if hit is None:  # o icone quase nunca muda entre quadros
        pack = _pack_icon(group, s, is_day, style, mono)
        if pack is not None and light_bg and not tinted:
            pack = _for_light_bg(pack)
        if pack is not None:
            hit = (pack, 0)
        else:  # sem os PNGs: desenho vetorial antigo
            painter = _paint_line if style in ("line", "line_color") else _paint
            big, pad = painter(group, s, is_day, style, mono)
            hit = (big.resize((big.width // _SS, big.height // _SS), _I.LANCZOS), pad // _SS)
        if len(_ICON_CACHE) > 96:
            _ICON_CACHE.clear()
        _ICON_CACHE[key] = hit
    out, p = hit
    img.paste(out, (int(cx - s / 2 - p), int(cy - s / 2 - p)), out)


def _lum(c):
    """Luminancia relativa (WCAG), 0..1."""
    def ch(v):
        v /= 255.0
        return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    return 0.2126 * ch(c[0]) + 0.7152 * ch(c[1]) + 0.0722 * ch(c[2])


def _contrast(a, b):
    la, lb = _lum(a), _lum(b)
    return (max(la, lb) + 0.05) / (min(la, lb) + 0.05)


def _bg_color(img, x, y, s, h=None):
    """Cor media do fundo na area (s x s, ou s x h)."""
    W, H = img.size
    box = (max(0, int(x)), max(0, int(y)), min(W, int(x + s)), min(H, int(y + (h or s))))
    if box[2] <= box[0] or box[3] <= box[1]:
        return (0, 0, 0)
    a = np.asarray(img.crop(box).convert("RGB"), dtype=np.float32).reshape(-1, 3)
    return tuple(int(v) for v in a.mean(axis=0))


def _contrast_color(col, bg, need=4.5):
    """Se a cor do icone some no fundo (branco no branco, preto no preto), escurece ou clareia ate ler bem."""
    if _contrast(col, bg) >= need:
        return col
    need = max(need, 7.0)  # ja que vai ajustar, ajusta pra ficar bem nitido
    dark = _lum(bg) > 0.4
    for t in [i / 20 for i in range(1, 21)]:
        c = tuple(int(v * (1 - t)) for v in col) if dark else tuple(int(v + (255 - v) * t) for v in col)
        if _contrast(c, bg) >= need:
            return c
    return (30, 34, 42) if dark else (240, 240, 240)


def _for_light_bg(im):
    """Icone colorido em fundo claro: as partes brancas/cinza-claras (nuvens, lua) viram cinza-azulado;
    sol, gotas e raio (cores fortes) ficam como estao, so um pouco mais escuros."""
    a = np.asarray(im).astype(np.float32)
    rgb = a[..., :3]
    mx, mn = rgb.max(axis=2), rgb.min(axis=2)
    sat = (mx - mn) / np.maximum(mx, 1)
    neutral = (sat < 0.25)[..., None]
    slate = np.array([84, 98, 120], np.float32) / 255.0
    out = np.where(neutral, rgb * slate, rgb * 0.85)
    return Image.fromarray(np.dstack([out, a[..., 3:]]).clip(0, 255).astype(np.uint8), "RGBA")


# Pacotes de icones Meteocons (MIT, Bas Milius) e Lucide (ISC, estilo "lucide"), pre-renderizados em weather_icons/ por tools_make_weather_icons.py
_PACK_NAMES = {"clear": ("clear-day", "clear-night"), "partly": ("partly-cloudy-day", "partly-cloudy-night"),
               "cloudy": ("cloudy",) * 2, "fog": ("fog",) * 2, "drizzle": ("drizzle",) * 2, "rain": ("rain",) * 2,
               "snow": ("snow",) * 2, "storm": ("thunderstorms-rain",) * 2}
_PACK_FILES = {"color": "fill", "line_color": "line", "mono": "fill", "line": "monochrome", "lucide": "lucide"}


def _pack_icon(group, s, is_day, style, mono):
    """Icone do pacote, em s x s. mono = o colorido tingido na cor do widget (mantem o sombreado);
    line = o monocromatico (traco) na cor do widget."""
    from appdirs import RES_DIR
    names = _PACK_NAMES.get(group)
    if not names:
        return None
    f = os.path.join(RES_DIR, "weather_icons", _PACK_FILES.get(style, "fill"), names[0 if is_day else 1] + ".png")
    if not os.path.exists(f):
        return None
    im = Image.open(f).convert("RGBA").resize((s, s), Image.LANCZOS)
    if style in ("mono", "line", "lucide"):
        a = np.asarray(im).astype(np.float32)
        if style == "mono":  # sombreado pela luminancia, clareado pra nao ficar apagado
            lum = (a[..., 0] * 0.3 + a[..., 1] * 0.59 + a[..., 2] * 0.11) / 255.0
            k = np.clip(0.45 + 0.55 * lum / max(lum.max(), 1e-3), 0, 1)[..., None]
        else:
            k = np.ones(a.shape[:2] + (1,), np.float32)
        rgb = k * np.array(mono[:3], np.float32)
        im = Image.fromarray(np.dstack([rgb, a[..., 3:]]).clip(0, 255).astype(np.uint8), "RGBA")
    return im


def draw_drop(img, cx, cy, s, fill):
    """Gotinha pequena (chance de chuva), suavizada."""
    from PIL import Image as _I, ImageDraw as _D
    S = max(8, int(s * _SS))
    im = _I.new("RGBA", (S * 2, S * 2), (0, 0, 0, 0))
    _drop(_D.Draw(im), S, S, S, fill)
    out = im.resize((im.width // _SS, im.height // _SS), _I.LANCZOS)
    img.paste(out, (int(cx - out.width / 2), int(cy - out.height / 2)), out)


def alert_level(alerts, key, data) -> int:
    """0 = normal, 1 = atencao, 2 = critico (so pra fontes com limite configurado)."""
    th = alerts["thresholds"].get(key) if key else None
    v = data.get(key) if th else None
    if not isinstance(v, (int, float)):
        return 0
    return 2 if v >= th[1] else 1 if v >= th[0] else 0


def _anchor(align: str, v: str = "m"):
    return {"left": "l", "center": "m", "right": "r"}.get(align, "l") + v


def _ax(wd, align):
    return {"left": wd["x"], "center": wd["x"] + wd["w"] / 2, "right": wd["x"] + wd["w"]}.get(align, wd["x"])


def _trim_bars(im):
    """Tira faixas lisas em volta da imagem: miniatura 4:3 do YouTube com o video 16:9 dentro (faixas pretas),
    ou Short vertical dentro de um quadro 16:9 (faixas cinza). Faixa = linha/coluna de uma cor so."""
    try:
        a = np.asarray(im.convert("RGB"), dtype=np.int16)
        h, w = a.shape[:2]

        def flat(lines, ref):  # cada linha/coluna: quase sem variacao e da mesma cor da borda
            return (np.abs(lines - ref).max(axis=-1).max(axis=-1) < 14)

        rows = flat(a, a[0, 0]) | flat(a, a[-1, -1])
        cols = flat(a.transpose(1, 0, 2), a[0, 0]) | flat(a.transpose(1, 0, 2), a[-1, -1])
        if rows.all() or cols.all():
            return im
        top, bot = int(np.argmin(rows)), h - int(np.argmin(rows[::-1]))
        lef, rig = int(np.argmin(cols)), w - int(np.argmin(cols[::-1]))
        tb, lr = top + (h - bot), lef + (w - rig)
        # so faixas em dois lados opostos e quase simetricas (letterbox/pillarbox de video); capa de disco com
        # fundo liso em volta (borda nos 4 lados) fica intacta
        if tb and not lr and abs(top - (h - bot)) <= max(3, h * 0.08) and bot - top >= h * 0.3:
            return im.crop((0, top, w, bot))
        if lr and not tb and abs(lef - (w - rig)) <= max(3, w * 0.08) and rig - lef >= w * 0.3:
            return im.crop((lef, 0, rig, h))
    except Exception:
        pass
    return im


class Renderer:
    def __init__(self, lay: dict):
        self.lay = themes.resolve(L.normalize(lay))  # "@accent" etc. -> cor do tema
        self.W, self.H = L.screen_size(self.lay)
        self.bg = hexcolor(self.lay["background"], (0, 0, 0))
        self._gifs = {}    # id -> (key, GifPlayer)
        self._images = {}  # key -> Image
        self._mq_t0 = {}   # texto do letreiro -> estado da rolagem (posicao, ritmo de quadros, pausa)
        self._mq_on = False
        self._mq_turn = None  # texto que esta com a vez de rolar (um de cada vez)
        self._mq_boxes = []  # faixas com letreiro rolando neste quadro (vao junto com o GIF, sem esperar)
        self._mq_roll = self._mq_moved = False  # algum texto andando no quadro anterior / neste
        self._spec = {}      # equalizador: id do widget -> (niveis, picos, segura_pico_ate, ultimo_t, barras na tela)
        self._bars_on = self._bars_now = False  # equalizador desenhado no quadro anterior / neste
        self.show_alerts = True  # as previas do editor desligam: o aviso cobriria a parte de baixo do layout
        self._children = self._box_children()

    def _box_children(self):
        """Filhos de cada caixa: widgets com MAIS DA METADE da area dentro dela; caixa so e filha de caixa
        maior (mesma regra do editor, inBox em editor.html)."""
        ws = self.lay["widgets"]

        def inside(w, b):
            if w["type"] == "box" and w["w"] * w["h"] >= b["w"] * b["h"]:
                return False
            ix = max(0, min(w["x"] + w["w"], b["x"] + b["w"]) - max(w["x"], b["x"]))
            iy = max(0, min(w["y"] + w["h"], b["y"] + b["h"]) - max(w["y"], b["y"]))
            a = w["w"] * w["h"]
            return a > 0 and ix * iy / a > 0.5
        return {i: [j for j, w in enumerate(ws) if j != i and inside(w, b)]
                for i, b in enumerate(ws) if b["type"] == "box"}

    def _hidden(self, data):
        """Widgets que nao devem ser desenhados neste frame: os com "Mostrar quando" falso (caixa leva os
        filhos junto), os vazios com "ocultar sem valor" e,
        pra caixas com "ocultar sem valor", a caixa + todo o conteudo quando TODOS os filhos com
        fonte de dado estao sem valor."""
        ws = self.lay["widgets"]
        hide = set()
        no_media = getattr(data, "media", None) is None

        def has_src(w):  # widget que depende de um dado (fonte, ou a midia tocando)
            return bool(w.get("source")) or w["type"].startswith("media")

        def empty(w):
            return (w["type"].startswith("media") and no_media) or (bool(w.get("source")) and data.get(w["source"]) is None)
        for i, w in enumerate(ws):
            if w.get("hide_empty") and empty(w):
                hide.add(i)
            # "Mostrar quando" falso, ou caixa oculta (olho fechado): some com tudo que esta dentro
            if not L.when_ok(w, data) or (w["type"] == "box" and not w.get("visible", True)):
                hide.add(i)
                hide.update(self._children.get(i, []))
        for i, kids in self._children.items():
            if not ws[i].get("hide_empty"):
                continue
            src = [j for j in kids if has_src(ws[j])]
            if src and all(empty(ws[j]) for j in src):
                hide.add(i)
                hide.update(kids)
        return hide

    # ---- recursos -----------------------------------------------------------
    @staticmethod
    def _mtime(path):
        try:
            return os.path.getmtime(path)
        except OSError:
            return None

    def _gif(self, wd):
        mt = self._mtime(L.file_path(wd["file"])) if wd["file"] else None
        key = (wd["file"], wd["w"], wd["h"], wd["fit"], wd.get("align"), wd.get("valign"), mt)
        cur = self._gifs.get(wd["id"])
        if cur and cur[0] == key and (cur[1] is not None or time.time() < cur[2]):
            return cur[1]
        player = None
        if mt is not None:
            try:
                player = GifPlayer(load_gif(L.file_path(wd["file"]), (wd["w"], wd["h"]), wd["fit"], self.bg,
                                            wd.get("align", "center"), wd.get("valign", "middle"),
                                            transparent=True))
            except Exception:
                player = None
        # se falhou (arquivo ainda nao existe / invalido), tenta de novo em 3 s em vez de desistir
        self._gifs[wd["id"]] = (key, player, time.time() + 3)
        return player

    def _image(self, wd):
        mt = self._mtime(L.file_path(wd["file"])) if wd["file"] else None
        key = (wd["file"], wd["w"], wd["h"], wd["fit"], wd.get("align"), wd.get("valign"), mt)
        if key in self._images and self._images[key] is not None:
            return self._images[key]
        img = None
        if mt is not None:
            try:
                im = Image.open(L.file_path(wd["file"])).convert("RGBA")
                if wd["fit"]:
                    im.thumbnail((wd["w"], wd["h"]), Image.LANCZOS)
                else:
                    im = im.resize((wd["w"], wd["h"]), Image.LANCZOS)
                img = Image.new("RGBA", (wd["w"], wd["h"]), (0, 0, 0, 0))
                img.paste(im, _place(wd["w"], wd["h"], im.width, im.height, wd.get("align", "center"), wd.get("valign", "middle")), im)
            except Exception:
                img = None
        self._images[key] = img
        return img

    def gif_boxes(self):
        return [(w["x"], w["y"], w["x"] + w["w"], w["y"] + w["h"]) for w in self.lay["widgets"]
                if w["type"] == "gif" and w["visible"]]

    def marquee_boxes(self):
        return list(self._mq_boxes)

    def alert_boxes(self):
        """Area do aviso desenhado no ultimo quadro (vai junto com o GIF, senao o pisca-pisca nao aparece)."""
        return list(getattr(self, "_alert_boxes", []))

    def has_gif(self) -> bool:
        return any(entry[1] is not None for entry in self._gifs.values())

    def next_delay(self, now=None) -> float:
        """Quanto tempo da pra dormir sem perder nada: proximo frame de GIF ou virada do segundo."""
        d = 1.0 - (time.time() % 1.0)  # relogio/data mudam na virada do segundo
        if self._mq_on:  # tem texto rolando: acorda na proxima batida do letreiro
            p = 1.0 / (self.MARQUEE_BARS[0] if self._mq_moved and self._bars_now else self.MARQUEE_FPS)
            d = min(d, p - (time.time() % p))
        for entry in self._gifs.values():
            pl = entry[1]
            if pl is not None:
                d = min(d, pl.time_to_next(now))
        return max(0.005, d)

    # ---- desenho ------------------------------------------------------------
    def render(self, data, now=None) -> Image.Image:
        self._mq_on = False
        self._mq_boxes = []
        self._mq_roll, self._mq_moved = self._mq_moved, False
        self._bars_on, self._bars_now = self._bars_now, False
        img = Image.new("RGB", (self.W, self.H), self.bg)
        dr = ImageDraw.Draw(img)
        dt = datetime.now()
        hidden = self._hidden(data)
        alerts = L.load_settings()["alerts"]
        for idx, wd in enumerate(self.lay["widgets"]):
            if not wd["visible"] or idx in hidden:
                continue  # ex.: FPS sem jogo aberto (e o cartao dele, se a caixa pedir)
            fn = getattr(self, "_w_" + wd["type"], None)
            if fn:
                if alerts["enabled"] and wd["type"] == "box":
                    # caixa: contorno na cor do pior alerta entre os filhos (amarelo / vermelho)
                    ws = self.lay["widgets"]
                    lvl = max((alert_level(alerts, ws[j].get("source"), data) for j in self._children.get(idx, [])
                               if ws[j].get("alert_colors", True) and j not in hidden), default=0)
                    if lvl:
                        wd = dict(wd, outline=alerts["crit_color"] if lvl == 2 else alerts["warn_color"], outline_w=2)
                elif alerts["enabled"] and wd.get("alert_colors", True):
                    lvl = alert_level(alerts, wd.get("source"), data)
                    if lvl:
                        wd = dict(wd, color=alerts["crit_color"] if lvl == 2 else alerts["warn_color"])
                try:
                    fn(img, dr, wd, data, dt, now)
                except Exception as e:  # um widget quebrado nao derruba a tela
                    dr.rectangle([wd["x"], wd["y"], wd["x"] + wd["w"], wd["y"] + wd["h"]], outline=(255, 0, 0))
                    dr.text((wd["x"] + 2, wd["y"] + 2), f"{wd['type']}: {e}"[:40], font=font(10), fill=(255, 80, 80))
        self._alert_boxes = []  # preenchido por quem desenhar um aviso neste quadro
        if not self.show_alerts:
            return img
        hot = alerts["enabled"] and alerts["banner"] and self._banner(img, dr, alerts, data)
        if not hot and L.load_settings()["features"].get("rain_alert", True):
            self._rain_banner(img, dr, data)  # temperatura critica tem prioridade sobre o aviso de chuva
        return img

    def _rain_banner(self, img, dr, data):
        """Tarja azul "CHUVA EM ~N MIN". Com mais de 10 min: aparece 20 s a cada 2 min (pra nao cobrir o topo
        por uma hora); com 10 min ou menos: fica fixa."""
        eta = data.get("weather.rain_eta")
        if eta is None:
            return False
        if eta > 10 and time.time() % 120 >= 20:
            return False
        bx0, by0, bx1, by1, rad = self._alert_box()
        self._alert_bg(dr, (bx0, by0, bx1, by1, rad), (21, 101, 192))
        self._alert_boxes = [(bx0, by0, bx1, by1)]
        n = max(5, int(round(eta / 5.0)) * 5)
        txt = screen_txt("rain_now") if eta <= 2 else screen_txt("rain_in").format(n=n)
        size = self._alert_font(by1 - by0)
        while size > 12 and dr.textlength(txt, font=font(size, True)) > (bx1 - bx0) - 50:
            size -= 1
        tw = dr.textlength(txt, font=font(size, True))
        cy = (by0 + by1) / 2
        x0 = bx0 + ((bx1 - bx0) - tw - size) / 2
        draw_drop(img, x0 + size * 0.35, cy, size * 0.8, (255, 255, 255))
        dr.text((x0 + size, cy), txt, font=font(size, True), fill=(255, 255, 255), anchor="lm")
        return True

    def _alert_box(self, bar_h=36):
        """Onde todo aviso (temperatura critica, chuva...) aparece: em cima do grafico de uso da CPU, que e
        informacao que pode sumir uns segundos. Sem esse grafico no layout: faixa na base da tela (no topo
        so se o relogio estiver na base). Devolve (x0, y0, x1, y1, raio) com x1/y1 exclusivos."""
        graphs = [wd for wd in self.lay["widgets"]
                  if wd.get("visible", True) and wd.get("type") == "graph" and wd.get("source") == "cpu.pct"
                  and wd["y"] >= self.H / 2]  # so se estiver na metade de baixo (aviso sempre embaixo)
        if graphs:
            g = max(graphs, key=lambda wd: wd["y"])  # o mais baixo, se tiver mais de um
            x0, y0 = max(0, g["x"]), max(0, g["y"])
            return x0, y0, min(self.W, g["x"] + g["w"]), min(self.H, g["y"] + g["h"]), 6
        y0 = self._banner_y(bar_h)
        return 0, y0, self.W, y0 + bar_h, 0

    def _alert_bg(self, dr, box, fill):
        x0, y0, x1, y1, rad = box
        if rad:
            # limpa a area antes: senao o que estava embaixo (ex. a ponta da linha do grafico) aparece nos cantos
            dr.rectangle([x0, y0, x1 - 1, y1 - 1], fill=self.bg)
            dr.rounded_rectangle([x0, y0, x1 - 1, y1 - 1], radius=rad, fill=fill)
        else:
            dr.rectangle([x0, y0, x1 - 1, y1 - 1], fill=fill)

    @staticmethod
    def _alert_font(h):
        return max(20, min(26, int(h * 0.45)))  # faixa de 36 px = 20 (como antes); grafico de 55 px = 24

    def _banner_y(self, bar_h):
        """Base ou topo: o lado que cobre menos o relogio/data (tarja nao pode esconder a hora). Empate: base."""
        def cover(y0):
            tot = 0
            for wd in self.lay["widgets"]:
                if wd.get("visible", True) and wd["type"] in ("clock", "date"):
                    tot += max(0, min(wd["y"] + wd["h"], y0 + bar_h) - max(wd["y"], y0)) * wd["w"]
            return tot
        bottom = self.H - bar_h
        return bottom if cover(bottom) <= cover(0) else 0

    def _banner(self, img, dr, alerts, data):
        """Aviso em cima do grafico de CPU (ou faixa na base), alternando vermelho/vinho a cada segundo, enquanto algo esta no critico."""
        crit = []
        for key, (warn, cr) in alerts["thresholds"].items():
            v = data.get(key)
            if isinstance(v, (int, float)) and v >= cr:
                short = {"cpu.temp": "CPU", "gpu.temp": "GPU", "gpu.hotspot": "HOT SPOT", "gpu.memtemp": "VRAM"}
                crit.append(f"{short.get(key, key)} {v:.0f}°C")
        if not crit:
            return False
        box = self._alert_box()  # em cima do grafico de CPU (ou faixa na base)
        bx0, by0, bx1, by1, _ = box
        MAX_F, MIN_F = self._alert_font(by1 - by0), 12
        on = int(time.time()) % 2 == 0
        fill = hexcolor(alerts["crit_color"]) if on else (110, 20, 20)
        self._alert_bg(dr, box, fill)
        self._alert_boxes = [(bx0, by0, bx1, by1)]
        fits = lambda t, sz: dr.textlength(t, font=font(sz, True)) <= (bx1 - bx0) - 16
        txt = screen_txt("hot") + "  " + "   ".join(crit)
        size = MAX_F
        while size > MIN_F and not fits(txt, size):
            size -= 1  # encolhe ate 12 px
        if alerts.get("rotate", True) and len(crit) > 1 or not fits(txt, size):
            # alternar (padrao) ou nem em 12 px cabe tudo: mostra um sensor por vez, trocando a cada 2 s, em fonte grande
            item = crit[int(time.time() // 2) % len(crit)]
            txt = f"{screen_txt('hot')}  {item}" + (f"   ({int(time.time() // 2) % len(crit) + 1}/{len(crit)})" if len(crit) > 1 else "")
            size = MAX_F
            while size > MIN_F and not fits(txt, size):
                size -= 1
        draw_text(dr, (bx0 + bx1) / 2, (by0 + by1) / 2, txt, font(size, True), (255, 255, 255), "mm")
        return True

    def _w_clock(self, img, dr, wd, data, dt, now):
        fmt = wd["format"]
        if wd["type"] == "clock" and uses_12h(wd.get("hour", "system")):
            fmt = to_12h(fmt, dt)
        txt, size = fmt_date(dt, fmt), wd["font"]
        while size > 8 and dr.textlength(txt, font=font(size, wd["bold"])) > wd["w"]:
            size -= 1  # "3:45 PM" e mais largo que "15:45": encolhe pra caber na caixa
        dr.text((_ax(wd, wd["align"]), wd["y"] + wd["h"] / 2), txt,
                font=font(size, wd["bold"]), fill=hexcolor(wd["color"]), anchor=_anchor(wd["align"]))

    _w_date = _w_clock

    def _w_text(self, img, dr, wd, data, dt, now):
        txt = wd["label"]
        if wd["source"]:
            txt += format_value(wd["source"], data.get(wd["source"]), wd["format"])
        fnt, col = font(wd["font"], wd["bold"]), hexcolor(wd["color"])
        # "Rolar texto comprido" (ex.: nome de musica num layout de palco): nao cabe = letreiro
        if wd.get("scroll") and self._marquee(img, wd["x"], wd["y"] + wd["h"] / 2, wd["w"] - 2, txt, fnt, col):
            return
        draw_text(dr, _ax(wd, wd["align"]), wd["y"] + wd["h"] / 2, txt, fnt, col, _anchor(wd["align"]))

    def _w_box(self, img, dr, wd, data, dt, now):
        fill = hexcolor(wd["fill"]) if wd["fill"] else None
        outline = hexcolor(wd["outline"]) if wd["outline"] else None
        dr.rounded_rectangle([wd["x"], wd["y"], wd["x"] + wd["w"] - 1, wd["y"] + wd["h"] - 1],
                             radius=int(wd["radius"]), fill=fill, outline=outline, width=int(wd.get("outline_w", 1)))

    def _w_bar(self, img, dr, wd, data, dt, now):
        x, y, w, h = wd["x"], wd["y"], wd["w"], wd["h"]
        color = hexcolor(wd["color"])
        v = data.get(wd["source"])
        src = SOURCES.get(wd["source"])
        mx = (src[2] if src else None) or 100
        fs = wd["font"]
        bar_h = max(4, min(12, h // 4))
        text_h = h - bar_h - 4
        if wd["label"]:
            dr.text((x, y + text_h / 2), wd["label"], font=font(fs, True), fill=color, anchor="lm")
        if wd["show_value"]:
            dr.text((x + w, y + text_h / 2), format_value(wd["source"], v), font=font(fs, True),
                    fill=hexcolor(wd.get("text_color", "#ebebeb")), anchor="rm")
        if wd["sub"]:
            sub = format_value(wd["sub"], data.get(wd["sub"]))
            if wd["sub"] in ("cpu.temp", "gpu.temp", "gpu.pct", "gpu.mem", "gpu.mem_pct") and not data.get("lhm_ok"):
                sub = screen_txt("no_lhm")
            draw_text(dr, x + w / 2, y + text_h / 2, sub, font(max(10, fs - 6)), hexcolor("#8c8c96"), "mm")
        by = y + h - bar_h
        draw_capsule(img, x, by, x + w + 1, by + bar_h + 1, hexcolor(wd.get("track", "#282832")))
        pct = 0.0 if v is None or isinstance(v, str) else max(0.0, min(1.0, float(v) / mx))
        if w * pct >= 1:
            draw_capsule(img, x, by, x + w + 1, by + bar_h + 1, color, x + max(bar_h + 1, (w + 1) * pct))

    def _w_arc(self, img, dr, wd, data, dt, now):
        x, y, w, h = wd["x"], wd["y"], wd["w"], wd["h"]
        color = hexcolor(wd["color"])
        v = data.get(wd["source"])
        src = SOURCES.get(wd["source"])
        mx = (src[2] if src else None) or 100
        pct = 0.0 if v is None or isinstance(v, str) else max(0.0, min(1.0, float(v) / mx))
        d = min(w, h)
        cx, cy = x + w / 2, y + h / 2
        th = int(wd["thickness"])
        draw_ring(img, cx, cy, d - 2, th, hexcolor(wd.get("track", "#282832")), color, 135, 270, pct)
        dr.text((cx, cy - 2), format_value(wd["source"], v), font=font(wd["font"], True), fill=hexcolor(wd.get("text_color", "#ebebeb")), anchor="mm")
        if wd["label"]:
            dr.text((cx, cy + d / 2 - th - 2), wd["label"], font=font(max(9, wd["font"] // 2)), fill=color, anchor="mb")

    def _w_ring(self, img, dr, wd, data, dt, now):
        """Anel completo (360 graus) com o valor no centro e o rotulo embaixo do valor."""
        x, y, w, h = wd["x"], wd["y"], wd["w"], wd["h"]
        color = hexcolor(wd["color"])
        v = data.get(wd["source"])
        src = SOURCES.get(wd["source"])
        mx = (src[2] if src else None) or 100
        pct = 0.0 if v is None or isinstance(v, str) else max(0.0, min(1.0, float(v) / mx))
        d = min(w, h)
        cx, cy = x + w / 2, y + h / 2
        th = int(wd["thickness"])
        draw_ring(img, cx, cy, d - 2, th, hexcolor(wd.get("track", "#282832")), color, -90, 360, pct)
        fs = wd["font"]
        if wd["label"]:
            dr.text((cx, cy - fs * 0.15), format_value(wd["source"], v), font=font(fs, True), fill=hexcolor(wd.get("text_color", "#ebebeb")), anchor="ms")
            dr.text((cx, cy + fs * 0.25), wd["label"], font=font(max(9, fs // 2)), fill=color, anchor="ma")
        else:
            dr.text((cx, cy), format_value(wd["source"], v), font=font(fs, True), fill=hexcolor(wd.get("text_color", "#ebebeb")), anchor="mm")

    # ---- clima (weather.py / Open-Meteo) --------------------------------------
    @staticmethod
    def _orient(wd):
        o = wd.get("orient", "auto")
        if o in ("horizontal", "vertical"):
            return o
        return "horizontal" if wd["w"] >= wd["h"] * 1.25 else "vertical"

    @staticmethod
    def _weather_colors(img, wd):
        """Cor principal e secundaria, ajustadas pra ler bem no fundo real (ex.: branco em caixa branca vira escuro)."""
        bg = _bg_color(img, wd["x"], wd["y"], wd["w"], wd["h"])
        col, sub = tuple(hexcolor(wd["color"])[:3]), tuple(hexcolor(wd["sub_color"])[:3])
        return _contrast_color(col, bg), _contrast_color(sub, bg, 3.0)

    def _no_city(self, dr, wd, sub):
        draw_text(dr, wd["x"] + wd["w"] / 2, wd["y"] + wd["h"] / 2, screen_txt("no_city"),
                  font(max(10, min(14, wd["w"] // 22))), sub, "mm")

    def _w_weather_icon(self, img, dr, wd, data, dt, now):
        """So o icone: agora (dia 0) ou de um dos proximos dias (1 = amanha...)."""
        import weather
        d = getattr(data, "weather", None)
        if not d:
            return self._no_city(dr, wd, hexcolor(wd["color"]))
        day = int(wd.get("day", 0))
        if day <= 0:
            code, is_day = d["current"].get("code"), d["current"].get("is_day", 1)
        else:
            if day >= len(d["days"]):
                return
            code, is_day = d["days"][day]["code"], 1
        s = min(wd["w"], wd["h"])
        draw_weather_icon(img, wd["x"] + wd["w"] / 2, wd["y"] + wd["h"] / 2, s, weather.icon_and_text(code)[0],
                          is_day, wd["icon_style"], hexcolor(wd["color"]))

    # ---- tocando agora (media.py) ----------------------------------------------
    @staticmethod
    def _media_pos(m):
        """Posicao atual estimada (s) e fracao 0..1, ou (None, None)."""
        if not m or not m.get("duration") or m.get("position") is None:
            return None, None
        pos = m["position"] + (time.time() - m.get("t", time.time()) if m.get("playing") else 0)
        pos = max(0.0, min(pos, m["duration"]))
        return pos, pos / m["duration"]

    @staticmethod
    def _fmt_time(s):
        s = int(s or 0)
        return f"{s // 3600}:{s % 3600 // 60:02d}:{s % 60:02d}" if s >= 3600 else f"{s // 60}:{s % 60:02d}"

    def _paste_cover(self, img, m, x, y, w, h, radius=8, fit="smart"):
        """Capa (album ou miniatura do video) na caixa; sem capa, um quadro com uma nota musical."""
        from PIL import ImageOps
        w, h = int(w), int(h)
        if w < 4 or h < 4:
            return
        cov = m.get("cover") if m else None
        key = (id(cov), w, h, radius, fit)
        hit = self._images.get(("media_cover",) + key)
        if hit is None:
            if cov is not None:
                cov = _trim_bars(cov)
                if fit == "smart":  # capa quadrada: preenche; miniatura de video: inteira sobre ela mesma desfocada
                    ar = cov.width / max(1, cov.height)
                    fit = "fill" if abs(math.log(max(1e-3, ar) / (w / h))) < 0.15 else "blur"
                if fit == "blur":
                    from PIL import ImageFilter, ImageEnhance
                    back = ImageOps.fit(cov, (w, h), Image.LANCZOS).filter(ImageFilter.GaussianBlur(max(4, min(w, h) / 10)))
                    tile = ImageEnhance.Brightness(back).enhance(0.55).convert("RGBA")
                    # inteira, com um zoom leve (ate 8%, corta so uma lasca da borda) pra sobrar menos fundo
                    k = min(max(w / cov.width, h / cov.height), min(w / cov.width, h / cov.height) * 1.08)
                    c = cov.resize((max(1, round(cov.width * k)), max(1, round(cov.height * k))), Image.LANCZOS)
                    c = c.crop(((c.width - min(w, c.width)) // 2, (c.height - min(h, c.height)) // 2,
                                (c.width + min(w, c.width)) // 2, (c.height + min(h, c.height)) // 2))
                    tile.paste(c, ((w - c.width) // 2, (h - c.height) // 2))
                    mask = Image.new("L", (w, h), 0)
                    ImageDraw.Draw(mask).rounded_rectangle([0, 0, w - 1, h - 1], radius=radius, fill=255)
                elif fit == "contain":
                    c = ImageOps.contain(cov, (w, h), Image.LANCZOS)
                    tile = Image.new("RGBA", (w, h), (0, 0, 0, 0))
                    tile.paste(c, ((w - c.width) // 2, (h - c.height) // 2))
                    mask = Image.new("L", (w, h), 0)
                    ImageDraw.Draw(mask).rounded_rectangle([(w - c.width) // 2, (h - c.height) // 2,
                                                            (w + c.width) // 2 - 1, (h + c.height) // 2 - 1], radius=radius, fill=255)
                else:
                    tile = ImageOps.fit(cov, (w, h), Image.LANCZOS).convert("RGBA")
                    mask = Image.new("L", (w, h), 0)
                    ImageDraw.Draw(mask).rounded_rectangle([0, 0, w - 1, h - 1], radius=radius, fill=255)
            else:
                tile = Image.new("RGBA", (w, h), (42, 42, 54, 255))
                mask = Image.new("L", (w, h), 0)
                ImageDraw.Draw(mask).rounded_rectangle([0, 0, w - 1, h - 1], radius=radius, fill=255)
                try:
                    nf = ImageFont.truetype("seguisym.ttf", int(min(w, h) * 0.55))  # a Segoe UI nao tem o ♪
                except OSError:
                    nf = font(int(min(w, h) * 0.55), True)
                ImageDraw.Draw(tile).text((w / 2, h / 2), "♪", font=nf, fill=(140, 140, 160), anchor="mm")
            hit = (tile, mask)
            for k in [k for k in self._images if k and k[0] == "media_cover"]:
                del self._images[k]  # so guarda a capa atual
            self._images[("media_cover",) + key] = hit
        tile, mask = hit
        img.paste(tile, (int(x), int(y)), mask)

    @staticmethod
    def _ellipsize(dr, text, f, maxw):
        if text_width(dr, text, f) <= maxw:
            return text
        while text and text_width(dr, text + "…", f) > maxw:
            text = text[:-1]
        return text.rstrip() + "…" if text else ""

    MARQUEE_PAUSE = 2.0  # parado no comeco de cada volta (s)
    MARQUEE_FPS = 16     # so a faixa do texto muda (~13 KB por quadro): com 8 ms por comando cabe ~16 q/s
    MARQUEE_STEP = 1     # px por quadro: 1 px a 16 q/s (16 px/s) foi o mais liso no teste (variante C, 10/12)
    # com o equalizador na tela (quadros/s, px por quadro, px/s que ele tenta manter): as barras dividem o cabo com
    # o texto e cabem ~13 quadros/s. 1 px por quadro anda mais devagar que 2 px, mas nao parece tremido (variante A2,
    # escolhida na tela real em 31/12/2026). So numa porta lenta (menos de ~8 quadros/s) o passo cresce
    MARQUEE_BARS = (16, 1, 12)

    def _mq_advance(self, text, period):
        """Posicao do letreiro. Anda um passo FIXO por quadro desenhado, do tamanho que o ritmo real de quadros
        pede (media dos intervalos): se a banda da tela so deixa 5 quadros/s (ex.: GIF junto), cada quadro
        anda 3 px sempre iguais, em vez de alternar 2 e 4 px (o tranco que parecia "travado")."""
        t = time.time()
        fps, step, speed = self.MARQUEE_BARS if self._bars_on else (
            self.MARQUEE_FPS, self.MARQUEE_STEP, self.MARQUEE_STEP * self.MARQUEE_FPS)
        st = self._mq_t0.get(text)
        if st is None:  # cada titulo novo comeca parado no inicio
            if len(self._mq_t0) > 40:
                self._mq_t0 = {}
            st = self._mq_t0[text] = {"off": 0, "last": t, "ema": 1.0 / fps, "pause": t + self.MARQUEE_PAUSE,
                                      "seen": t, "done": 0.0}
        st["seen"] = t
        # um letreiro de cada vez: dois rolando juntos quase dobram os bytes por quadro e tudo anda mais devagar
        # (medido 29/12/2026 no modo musica com titulo e artista compridos: 6 quadros/s juntos, 9 um por vez)
        turn = self._mq_t0.get(self._mq_turn)
        if turn is None or t - turn["seen"] > 1.0:  # ninguem com a vez, ou o que tinha saiu da tela
            self._mq_turn = text
        if self._mq_turn != text:  # espera parado no inicio
            st["off"], st["last"] = 0, t
            return 0
        dt = t - st["last"]
        if dt < 0.5 * st["ema"] and dt < 0.5 / fps:
            return st["off"]  # desenho repetido no mesmo quadro (envio pendente): nao anda
        st["last"] = t
        if dt < 0.5:  # pausa longa (tela desligada, layout trocado) nao entra na media
            st["ema"] = 0.75 * st["ema"] + 0.25 * max(dt, 1.0 / fps)
        if t < st["pause"]:
            st["off"] = 0
            return 0
        st["off"] += max(step, min(6, round(speed * st["ema"])))
        if st["off"] >= period:  # deu a volta: para no inicio de novo
            st["off"] = 0
            st["pause"] = t + self.MARQUEE_PAUSE
            st["done"] = t
            others = [k for k, s in self._mq_t0.items() if k != text and t - s["seen"] < 1.0]
            if others:  # passa a vez pro que esta esperando ha mais tempo
                self._mq_turn = min(others, key=lambda k: self._mq_t0[k]["done"])
                self._mq_t0[self._mq_turn]["pause"] = t + self.MARQUEE_PAUSE / 2
        return st["off"]

    def _marquee(self, img, x, yc, w, text, f, col):
        """Texto que nao cabe em w rola da direita pra esquerda (letreiro), em loop com pausa no comeco.
        Devolve False se o texto cabe (quem chamou desenha normal)."""
        dr = ImageDraw.Draw(img)
        tw = text_width(dr, text, f)
        f = for_text(f, text)
        if tw <= w or w < 20:
            return False
        sz = getattr(f, "size", 16)
        gap = max(28, int(sz * 2))
        period = tw + gap
        off = self._mq_advance(text, period)
        self._mq_moved = self._mq_moved or off > 0
        lh = int(sz * 1.45)
        box = (int(x), int(yc - lh / 2), int(x + w), int(yc - lh / 2) + lh)
        box = (max(0, box[0]), max(0, box[1]), min(img.width, box[2]), min(img.height, box[3]))
        strip = img.crop(box)
        sd = ImageDraw.Draw(strip)
        cy = yc - box[1]
        draw_text(sd, -off, cy, text, f, col, "lm")
        draw_text(sd, -off + period, cy, text, f, col, "lm")
        sw = strip.width
        fade = min(10, sw // 6)  # bordas esmaecidas: o texto some suave em vez de cortado
        if fade:
            ramp = np.ones(sw, dtype=np.float32)
            ramp[:fade] = np.linspace(0.0, 1.0, fade, endpoint=False) if off else 1.0
            ramp[sw - fade:] = np.linspace(1.0, 0.0, fade)
            mask = Image.fromarray(np.tile((ramp * 255).astype(np.uint8), (strip.height, 1)), "L")
            strip = Image.composite(strip, img.crop(box), mask)
        img.paste(strip, box[:2])
        self._mq_on = True
        self._mq_boxes.append((box[0], box[1], box[2], box[3]))
        return True

    def _w_media(self, img, dr, wd, data, dt, now):
        """Tocando agora: capa + titulo + artista (+ app) + barra de progresso. "bg" = fundo proprio (opcional)."""
        x, y, w, h = wd["x"], wd["y"], wd["w"], wd["h"]
        if wd.get("bg"):
            dr.rounded_rectangle([x, y, x + w - 1, y + h - 1], radius=4, fill=hexcolor(wd["bg"]))
            pad = 6
            x, y, w, h = x + pad, y + pad // 2, w - 2 * pad, h - pad
        bg = _bg_color(img, x, y, w, h)
        col = _contrast_color(tuple(hexcolor(wd["color"])[:3]), bg)
        sub = _contrast_color(tuple(hexcolor(wd["sub_color"])[:3]), bg, 3.0)
        m = getattr(data, "media", None)
        if not m:
            if not wd.get("hide_empty"):
                draw_text(dr, x + w / 2, y + h / 2, screen_txt("nothing_playing"), font(max(10, min(16, int(wd["font"])))), sub, "mm")
            return
        vertical = self._orient(wd) == "vertical"
        fs = int(wd["font"])
        bar_h = max(3, int(fs * 0.22)) if wd["show_progress"] and m.get("duration") else 0
        if wd["show_cover"]:
            cs = int(min(w * 0.8, h * 0.55)) if vertical else int(min(h, w * 0.4))
            cs = max(0, cs)
        else:
            cs = 0
        if vertical:
            if cs:
                self._paste_cover(img, m, x + (w - cs) / 2, y, cs, cs)
            tx, tw, ty0, th = x, w, y + cs + (6 if cs else 0), h - cs - (6 if cs else 0)
        else:
            if cs:
                self._paste_cover(img, m, x, y + (h - cs) / 2, cs, cs)
            tx, tw, ty0, th = x + cs + (10 if cs else 0), w - cs - (10 if cs else 0), y, h
        lines = [(m["title"], fs, True, col)]
        if wd["show_artist"] and m.get("artist"):
            lines.append((m["artist"], max(10, int(fs * 0.8)), False, sub))
        if wd["show_app"] and m.get("app"):
            lines.append((m["app"] + ("" if m.get("playing") else "  ❚❚"), max(9, int(fs * 0.65)), False, sub))
        # cabe na altura: diminui a fonte junto (minimo ~60% do pedido); largura: corta com reticencias
        while True:
            need = sum(int(sz * 1.25) for _, sz, _, _ in lines) + (bar_h + 8 if bar_h else 0)
            if need <= th or lines[0][1] <= max(10, fs * 0.6):
                break
            lines = [(t, max(9, sz - 1), b, c) for t, sz, b, c in lines]
        cy = ty0 + max(0, (th - need) / 2)
        for t, sz, b, c in lines:
            f = font(sz, b)
            lh = int(sz * 1.25)
            if wd.get("scroll", True) and self._marquee(img, tx, cy + lh / 2, tw - 2, t, f, c):
                cy += lh
                continue
            t = self._ellipsize(dr, t, f, tw - 2)
            if vertical:
                draw_text(dr, tx + tw / 2, cy + lh / 2, t, f, c, "mm")
            else:
                draw_text(dr, tx, cy + lh / 2, t, f, c, "lm")
            cy += lh
        if bar_h:
            pos, frac = self._media_pos(m)
            by = cy + 6
            draw_capsule(img, tx, by, tx + tw, by + bar_h + 1, hexcolor(wd["track"]))
            if frac:
                draw_capsule(img, tx, by, tx + tw, by + bar_h + 1, hexcolor(wd["accent"]), tx + max(bar_h + 1, tw * frac))

    SPEC_DECAY = 2.6      # quanto a barra cai por segundo (0..1): sobe na hora, desce suave
    SPEC_PEAK_HOLD = 0.35  # o risquinho do pico fica parado esse tempo antes de cair
    SPEC_PEAK_FALL = 0.9
    SPEC_ATTACK = 0.07    # subida suavizada (s): sem isso a barra pulava de uma vez entre dois quadros
    SPEC_PART = 0.4       # com texto rolando: parte da area do equalizador que cabe por quadro

    @staticmethod
    def _spec_pick(shown, lev, pk, age, w, h, peaks, mirror, part):
        """Escolhe as barras [i, j) que mais mudaram (ou esperam ha mais tempo) e cabem no orcamento de pixels.
        Antes era metade fixa, esquerda e direita, mesmo com aquele lado parado: na tela real a barra ficava em
        media 1,6 px longe do som; assim fica 0,1 a 0,4 (31/12/2026)."""
        n = len(lev)
        full = (h / 2 - 1) if mirror else h - (4 if peaks else 0)
        a, b = np.maximum(1, (shown[0] * full).astype(int)), np.maximum(1, (lev * full).astype(int))
        moved = np.abs(a - b).astype(float)
        top = np.where(a != b, np.maximum(a, b), 0)
        low = np.where(a != b, np.minimum(a, b), h)
        if peaks and not mirror:
            p, q = (shown[1] * (h - 4)).astype(int) + 4, (pk * (h - 4)).astype(int) + 4
            moved += 0.3 * np.abs(p - q)
            top = np.where(p != q, np.maximum(top, np.maximum(p, q)), top)
            low = np.where(p != q, np.minimum(low, np.minimum(p, q) - 2), low)
        gain = np.where(moved > 0, moved + 1.5 * age, 0).tolist()
        top, low = top.tolist(), low.tolist()
        limit, bw = w * h * part, w / n
        best = (0.0, 0, 0)
        for i in range(n):
            if not gain[i]:
                continue
            hi, lo, s = 0, h, 0.0
            for j in range(i, n):
                hi, lo, s = max(hi, top[j]), min(lo, low[j]), s + gain[j]
                if (j - i + 1) * bw * (2 * hi if mirror else hi - lo) > limit:
                    break
                if s > best[0]:
                    best = (s, i, j + 1)
        return best[1], best[2]

    def _w_spectrum(self, img, dr, wd, data, dt, now):
        """Equalizador de verdade (audio.py): barras pelo som que sai no PC. Anda no ritmo do letreiro e vai
        junto com o GIF como regiao prioritaria. Com um texto rolando, cada quadro muda so o trecho que mais se
        mexeu (_spec_pick): a linha inteira nao cabe no cabo junto com o texto."""
        import audio
        x, y, w, h = int(wd["x"]), int(wd["y"]), int(wd["w"]), int(wd["h"])
        n = max(4, min(64, int(wd.get("bars", 32))))
        lv = audio.bands(n)
        col, pk_col = hexcolor(wd["color"]), hexcolor(wd.get("peak_color") or wd["color"])
        track = hexcolor(wd["track"]) if wd.get("track") else None
        mirror = wd.get("style") == "mirror"
        bw = w / n
        gap = max(1, int(round(bw * 0.25))) if bw >= 3 else 0
        if lv is None:  # sem captura (sem saida de audio): so a linha de base
            for i in range(n):
                x0 = int(x + i * bw)
                x1 = max(x0, int(x + (i + 1) * bw) - gap - 1)
                yy = y + h // 2 - 1 if mirror else y + h - 2
                dr.rectangle([x0, yy, x1, yy + 1], fill=track or col)
            return
        t = time.time()
        key = wd.get("id") or id(wd)
        st = self._spec.get(key)
        if st is None or len(st[0]) != n:
            st = (np.zeros(n, np.float32), np.zeros(n, np.float32), np.zeros(n), t, None, np.zeros(n))
        lev, pk, hold, t_last, shown, age = st
        el = min(0.5, max(0.0, t - t_last))
        lev = np.where(lv > lev, lev + (lv - lev) * (1 - np.exp(-el / self.SPEC_ATTACK)),
                       np.maximum(lv, lev - self.SPEC_DECAY * el))
        up = lev >= pk
        hold = np.where(up, t + self.SPEC_PEAK_HOLD, hold)
        pk = np.where(up, lev, np.where(t > hold, np.maximum(0.0, pk - self.SPEC_PEAK_FALL * el), pk))
        if self._mq_roll and shown is not None:
            i, j = self._spec_pick(shown, lev, pk, age, w, h, wd.get("peaks", True), mirror, self.SPEC_PART)
            age += 1
            age[i:j] = 0
            shown[0][i:j], shown[1][i:j] = lev[i:j], pk[i:j]
        else:
            shown = (lev.copy(), pk.copy())
        self._spec[key] = (lev, pk, hold, t, shown, age)
        lev, pk = shown
        peaks = wd.get("peaks", True)
        for i in range(n):
            x0 = int(x + i * bw)
            x1 = max(x0, int(x + (i + 1) * bw) - gap - 1)
            if track:
                dr.rectangle([x0, y, x1, y + h - 1], fill=track)
            if mirror:
                half = max(1, int(lev[i] * (h / 2 - 1)))
                dr.rectangle([x0, y + h // 2 - half, x1, y + h // 2 + half - 1], fill=col)
            else:
                bh = max(2, int(lev[i] * (h - (4 if peaks else 0))))
                dr.rectangle([x0, y + h - bh, x1, y + h - 1], fill=col)
                if peaks and pk[i] > 0.02:
                    py = y + h - 1 - int(pk[i] * (h - 4)) - 3
                    dr.rectangle([x0, max(y, py), x1, max(y, py) + 1], fill=pk_col)
        self._bars_now = True
        self._mq_on = True  # acorda no ritmo do letreiro enquanto o equalizador estiver na tela
        self._mq_boxes.append((x, y, x + w, y + h))

    def _w_media_cover(self, img, dr, wd, data, dt, now):
        m = getattr(data, "media", None)
        if not m and wd.get("hide_empty"):
            return
        self._paste_cover(img, m, wd["x"], wd["y"], wd["w"], wd["h"], int(wd.get("radius", 8)), wd.get("fit", "fill"))

    def _w_media_value(self, img, dr, wd, data, dt, now):
        """Um dado solto da midia: title, artist, album, app, time (1:23 / 3:45), elapsed, remaining."""
        x, y, w, h = wd["x"], wd["y"], wd["w"], wd["h"]
        col = _contrast_color(tuple(hexcolor(wd["color"])[:3]), _bg_color(img, x, y, w, h))
        m = getattr(data, "media", None)
        if not m:
            return
        f = wd.get("field", "title")
        pos, _ = self._media_pos(m)
        if f in ("time", "elapsed", "remaining"):
            if pos is None:
                return
            t = {"time": f"{self._fmt_time(pos)} / {self._fmt_time(m['duration'])}", "elapsed": self._fmt_time(pos),
                 "remaining": "-" + self._fmt_time(m["duration"] - pos)}[f]
        else:
            t = m.get(f) or ""
        bold, fs = bool(wd.get("bold", True)), int(wd["font"])
        while fs > 9 and fs * 1.2 > h:  # altura manda na fonte; texto comprido e cortado com reticencias
            fs -= 1
        fnt = font(fs, bold)
        if wd.get("scroll", True) and self._marquee(img, x, y + h / 2, w - 2, t, fnt, col):
            return
        t = self._ellipsize(dr, t, fnt, w - 2)
        al = wd.get("align", "left")
        ax = {"left": x, "center": x + w / 2, "right": x + w}[al] if al in ("left", "center", "right") else x
        draw_text(dr, ax, y + h / 2, t, fnt, col, {"left": "lm", "center": "mm", "right": "rm"}.get(al, "lm"))

    def _w_media_progress(self, img, dr, wd, data, dt, now):
        x, y, w, h = wd["x"], wd["y"], wd["w"], wd["h"]
        m = getattr(data, "media", None)
        if not m and wd.get("hide_empty"):
            return
        draw_capsule(img, x, y, x + w, y + h, hexcolor(wd["track"]))
        _, frac = self._media_pos(m)
        if frac:
            draw_capsule(img, x, y, x + w, y + h, hexcolor(wd["color"]), x + max(h, w * frac))

    def _w_weather_value(self, img, dr, wd, data, dt, now):
        """Um dado de clima solto. field: temp, feels, minmax, max, min, cond, rain, humidity, wind, city.
        day (0 = hoje/agora, 1 = amanha...) vale pra minmax, max, min, cond e rain. A fonte e o maximo:
        diminui sozinha ate o texto caber na caixa."""
        import weather
        x, y, w, h = wd["x"], wd["y"], wd["w"], wd["h"]
        col = _contrast_color(tuple(hexcolor(wd["color"])[:3]), _bg_color(img, x, y, w, h))
        d = getattr(data, "weather", None)
        if not d:
            return self._no_city(dr, wd, col)
        f, day = wd.get("field", "temp"), max(0, int(wd.get("day", 0)))
        c = d["current"]
        dd = d["days"][day] if day < len(d["days"]) else {}
        deg = lambda v: "--" if v is None else f"{v:.0f}°"
        drop = False
        if f == "temp":
            t = deg(c.get("temp"))
        elif f == "feels":
            t = deg(c.get("feels"))
        elif f == "minmax":
            t = f"↑{deg(dd.get('max'))} ↓{deg(dd.get('min'))}"
        elif f == "max":
            t = f"↑{deg(dd.get('max'))}"
        elif f == "min":
            t = f"↓{deg(dd.get('min'))}"
        elif f == "cond":
            t = weather.icon_and_text(c.get("code") if day == 0 else dd.get("code"))[1]
        elif f == "rain":
            t, drop = ("--" if dd.get("rain") is None else f"{dd['rain']:.0f}%"), True
        elif f == "humidity":
            t, drop = ("--" if c.get("humidity") is None else f"{c['humidity']:.0f}%"), True
        elif f == "wind":
            t = "--" if c.get("wind") is None else f"{c['wind']:.0f} km/h"
        elif f == "city":
            t = data.get("weather.city") or weather.config().get("name", "")
        else:
            t = ""
        bold = bool(wd.get("bold", True))
        fs = int(wd["font"])
        while fs > 8:
            tw = text_width(dr, t, font(fs, bold)) + (fs * 0.95 if drop else 0)
            if tw <= w - 2 and fs * 1.15 <= h:
                break
            fs -= 1
        tw = text_width(dr, t, font(fs, bold)) + (fs * 0.95 if drop else 0)
        al = wd.get("align", "center")
        x0 = x + (0 if al == "left" else (w - tw if al == "right" else (w - tw) / 2))
        cy = y + h / 2
        if drop:
            draw_drop(img, x0 + fs * 0.35, cy, fs * 0.7, DROP)
            x0 += fs * 0.95
        draw_text(dr, x0, cy, t, font(fs, bold), col, "lm")

    def _w_weather(self, img, dr, wd, data, dt, now):
        """Clima agora. Horizontal: icone a esquerda e textos a direita. Vertical: icone em cima e textos
        centralizados. Se nao couber na caixa, fonte e icone diminuem juntos ate caber (nada vaza)."""
        import weather
        x, y, w, h = wd["x"], wd["y"], wd["w"], wd["h"]
        col, sub = self._weather_colors(img, wd)
        d = getattr(data, "weather", None)
        if not d:
            return self._no_city(dr, wd, sub)
        c, today = d["current"], (d["days"][0] if d["days"] else {})
        grp, txt = weather.icon_and_text(c.get("code"))
        t = c.get("temp")
        temp = "--" if t is None else f"{t:.0f}°"
        mx, mn, rain = today.get("max"), today.get("min"), today.get("rain")
        mm = f"↑{mx:.0f}° ↓{mn:.0f}°" if mx is not None and mn is not None else ""
        rain_txt = f"{rain:.0f}%" if rain is not None else ""
        vertical = self._orient(wd) == "vertical"

        def plan(fs, level):
            """Tamanhos pra uma fonte base fs: (linhas, altura do texto, largura do texto).
            level 0 = tudo; 1 = sem a chuva; 2 = sem a condicao; 3 = so a temperatura.
            Max/min e a informacao secundaria mais util: e a ultima a sair e nunca fica abaixo de 16 px."""
            lines = [("temp", fs, temp, True)]
            if wd["show_cond"] and level < 2:
                lines.append(("cond", max(15, int(fs * 0.4)), txt, False))
            if wd["show_minmax"] and level < 3:
                lines.append(("mm", max(16, int(fs * 0.48)), mm, True))
            th = sum(int(sz * 1.2) for _, sz, _, _ in lines)
            tw = 0
            for kind, sz, s_, bold in lines:
                if kind == "mm":
                    lw = text_width(dr, mm, font(sz, True))
                    lw += (sz * 1.5 + dr.textlength(rain_txt, font=font(sz))) if (rain_txt and level == 0) else 0
                else:
                    lw = dr.textlength(s_, font=font(sz, bold))
                tw = max(tw, lw)
            return lines, th, tw

        def fit(fs, level):
            lines, th, tw = plan(fs, level)
            if vertical:
                s = int(min(w * 0.8, h - th - 6))
                return tw <= w - 4 and s >= max(14, fs * 0.9), lines, th, s, 0
            for ratio in (0.42, 0.36, 0.3):  # antes de encolher a fonte, cede um pouco de espaco do icone
                s = int(min(h * 0.92, w * ratio, fs * 1.9))
                gap = max(4, s * 0.1)
                if tw <= w - s - gap - 2 and th <= h:
                    return True, lines, th, s, gap
            return False, lines, th, s, gap
        # encolhe ate caber; se a temperatura ficar pequena demais (< 26 px), simplifica: tira a chuva,
        # depois a condicao, depois a linha de max/min
        for level in (0, 1, 2, 3):
            fs = int(wd["font"])
            while True:
                ok, lines, th, s, gap = fit(fs, level)
                if ok or fs <= 10:
                    break
                fs -= 1
            if ok and (fs >= 26 or level == 3):
                break
        if vertical:
            s = max(12, s)
            draw_weather_icon(img, x + w / 2, y + s / 2 + 2, s, grp, c.get("is_day", 1), wd["icon_style"], col)
            tx, anchor, cy = x + w / 2, "m", y + s + 4 + max(0, (h - s - 4 - th) / 2)
        else:
            draw_weather_icon(img, x + s / 2, y + h / 2, s, grp, c.get("is_day", 1), wd["icon_style"], col)
            tx, anchor, cy = x + s + gap, "l", y + (h - th) / 2
        for kind, sz, s_, bold in lines:
            lh = int(sz * 1.2)
            ym = cy + lh / 2
            if kind == "mm":
                mm_w = text_width(dr, mm, font(sz, True))
                show_rain = rain_txt and level == 0
                total = mm_w + (sz * 1.5 + dr.textlength(rain_txt, font=font(sz)) if show_rain else 0)
                x0 = tx - total / 2 if vertical else tx
                draw_text(dr, x0, ym, mm, font(sz, True), col, "lm")  # na cor principal: legivel na tela pequena
                if show_rain:
                    draw_drop(img, x0 + mm_w + sz * 0.75, ym, sz * 0.75, DROP if wd["icon_style"] in ("color", "line_color") else sub)
                    dr.text((x0 + mm_w + sz * 1.5, ym), rain_txt, font=font(sz), fill=sub, anchor="lm")
            else:
                dr.text((tx, ym), s_, font=font(sz, bold), fill=col if kind == "temp" else sub, anchor=anchor + "m")
            cy += lh

    def _w_forecast(self, img, dr, wd, data, dt, now):
        """Previsao. Horizontal: uma coluna por dia. Vertical: uma linha por dia (dia, icone, max/min).
        A fonte diminui sozinha se os textos nao couberem na coluna/linha."""
        import datetime as _dt
        import weather
        x, y, w, h = wd["x"], wd["y"], wd["w"], wd["h"]
        col, sub = self._weather_colors(img, wd)
        d = getattr(data, "weather", None)
        if not d or not d.get("days"):
            return self._no_city(dr, wd, sub)
        days = d["days"][1:] if wd["skip_today"] else d["days"]
        n = max(1, min(int(wd["days"]), len(days)))
        lang = L.language()
        dias_c = NAMES.get(lang, NAMES["pt"])[1]

        def label(i, day):
            if i == 0 and not wd["skip_today"]:
                return SCREEN_TXT["today"].get(lang, "Hoje")
            yy, mm, dd = (int(p) for p in day["date"].split("-"))
            return dias_c[_dt.date(yy, mm, dd).weekday()]
        labels = [label(i, day) for i, day in enumerate(days[:n])]
        fs = int(wd["font"])
        if self._orient(wd) == "horizontal":
            cw = w / n
            while fs > 7:  # dia e temperatura cabem na coluna, e sobra altura pro icone
                widest = max(dr.textlength(t, font=font(fs, True)) for t in labels + [f"{dd['max']:.0f}°" for dd in days[:n]])
                if widest <= cw - 4 and h - fs * 3.7 >= 12:
                    break
                fs -= 1
            icon = max(10, min(cw * 0.66, h - fs * 3.7))
            for i, day in enumerate(days[:n]):
                cx = x + cw * i + cw / 2
                dr.text((cx, y + fs * 0.65), labels[i], font=font(fs, True), fill=sub, anchor="mm")
                draw_weather_icon(img, cx, y + fs * 1.35 + icon / 2, icon, weather.icon_and_text(day["code"])[0], 1, wd["icon_style"], col)
                ty = y + fs * 1.55 + icon + fs * 0.7
                dr.text((cx, ty), f"{day['max']:.0f}°", font=font(fs, True), fill=col, anchor="mm")
                dr.text((cx, ty + fs * 1.15), f"{day['min']:.0f}°", font=font(fs), fill=sub, anchor="mm")
        else:
            rh = h / n
            while fs > 7:  # dia + icone + max + min cabem na largura e a linha comporta a fonte
                need = max(dr.textlength(t, font=font(fs, True)) for t in labels) + min(rh * 0.85, w * 0.22) + fs * 5.6
                if need <= w and fs * 1.2 <= rh:
                    break
                fs -= 1
            icon = max(10, min(rh * 0.85, w * 0.22))
            lab_w = max(dr.textlength(t, font=font(fs, True)) for t in labels)
            for i, day in enumerate(days[:n]):
                cy = y + rh * i + rh / 2
                dr.text((x + 2, cy), labels[i], font=font(fs, True), fill=sub, anchor="lm")
                ix = x + 2 + lab_w + (w - 2 - lab_w - fs * 5.2) / 2
                draw_weather_icon(img, ix, cy, icon, weather.icon_and_text(day["code"])[0], 1, wd["icon_style"], col)
                dr.text((x + w - 2, cy), f"{day['min']:.0f}°", font=font(fs), fill=sub, anchor="rm")
                dr.text((x + w - 2 - fs * 2.6, cy), f"{day['max']:.0f}°", font=font(fs, True), fill=col, anchor="rm")

    def _w_graph(self, img, dr, wd, data, dt, now):
        x, y, w, h = wd["x"], wd["y"], wd["w"], wd["h"]
        color = hexcolor(wd["color"])
        secs = max(5, int(wd["seconds"]))
        pts = data.series(wd["source"], secs)
        src = SOURCES.get(wd["source"])
        mx = (src[2] if src else None)
        if mx is None or (src and src[1] == "fps"):
            # sem teto natural (FPS, rede...): a escala acompanha o maior valor recente; FPS nao usa o teto de 240 senao um jogo a 60 fps fica com a linha colada no fundo
            mx = max([p[1] for p in pts] + [1.0]) * 1.1
        bg = hexcolor(wd["bg"]) if wd.get("bg") else None  # vazio = transparente (mostra o que esta embaixo)
        if bg:
            dr.rounded_rectangle([x, y, x + w - 1, y + h - 1], radius=4, fill=bg)
        base = bg or self.bg
        top = 14 if h >= 30 else 2  # faixa de cima fica pro numero do canto (a linha nao passa por cima dele)
        if len(pts) >= 2:
            t_now = time.time()
            poly = []
            for tt, vv in pts:
                px = x + w - 1 - (t_now - tt) / secs * (w - 2)
                py = y + h - 2 - max(0.0, min(1.0, vv / mx)) * (h - 2 - top)
                poly.append((px, py))
            if wd["fill"]:
                fill_col = tuple(int(c * 0.35 + b * 0.65) for c, b in zip(color, base))
                dr.polygon([(poly[0][0], y + h - 2)] + poly + [(poly[-1][0], y + h - 2)], fill=fill_col)
            dr.line(poly, fill=color, width=2)
        if wd["label"]:
            dr.text((x + 4, y + 2), wd["label"], font=font(11, True), fill=color)
        if pts:
            dr.text((x + w - 4, y + 2), format_value(wd["source"], pts[-1][1]), font=font(11), fill=hexcolor(wd.get("text_color", "#ebebeb")), anchor="ra")

    def _w_cores(self, img, dr, wd, data, dt, now):
        x, y, w, h = wd["x"], wd["y"], wd["w"], wd["h"]
        color = hexcolor(wd["color"])
        cores = data.cores
        n = len(cores)
        if not n:
            return
        cw = w / n
        for i, p in enumerate(cores):
            x0 = x + i * cw
            hh = int(h * p / 100)
            dr.rectangle([x0, y, x0 + cw - 2, y + h], outline=(45, 45, 55))
            if hh > 0:
                dr.rectangle([x0, y + h - hh, x0 + cw - 2, y + h], fill=color)

    def _w_image(self, img, dr, wd, data, dt, now):
        im = self._image(wd)
        if im is not None:
            img.paste(im, (wd["x"], wd["y"]), im)  # com mascara: transparencia real
        else:
            dr.rectangle([wd["x"], wd["y"], wd["x"] + wd["w"] - 1, wd["y"] + wd["h"] - 1], outline=(80, 80, 90))
            dr.text((wd["x"] + wd["w"] / 2, wd["y"] + wd["h"] / 2), "imagem?", font=font(12), fill=(120, 120, 130), anchor="mm")

    def _w_gif(self, img, dr, wd, data, dt, now):
        pl = self._gif(wd)
        fr = pl.frame_at(now) if pl else None
        if fr is not None:
            img.paste(fr, (wd["x"], wd["y"]), fr)  # com mascara: o fundo transparente mostra o que esta embaixo
        else:
            dr.rectangle([wd["x"], wd["y"], wd["x"] + wd["w"] - 1, wd["y"] + wd["h"] - 1], outline=(80, 80, 90))
            dr.text((wd["x"] + wd["w"] / 2, wd["y"] + wd["h"] / 2), "GIF?", font=font(12), fill=(120, 120, 130), anchor="mm")


ORIENT = {"portrait": 0, "portrait_rev": 1, "landscape": 2, "landscape_rev": 3}


class GameMode:
    """Troca pro layout de jogo enquanto o RTSS mostra FPS, e volta ao normal quando para.
    Configuracao em config/settings.json -> "game": layout vazio = desligado (comportamento de sempre)."""
    KEY = "game"

    def __init__(self):
        self.playing = False
        self.fps_since = None    # desde quando ha FPS (pra entrar)
        self.quiet_since = None  # desde quando nao ha FPS (pra sair)

    def active(self, data, cfg) -> bool:
        return data.get("fps") is not None

    def exit_s(self, data, cfg) -> float:
        return cfg["exit_s"]

    def choose(self, normal: str, data) -> str:
        cfg = L.load_settings()[self.KEY]
        target = cfg["layout"]
        if not target or not os.path.exists(L._path(target)):
            self.playing = False
            self.fps_since = self.quiet_since = None
            return normal
        now = time.time()
        if self.active(data, cfg):
            self.quiet_since = None
            self.fps_since = self.fps_since or now
            if not self.playing and now - self.fps_since >= cfg["enter_s"]:
                self.playing = True
        else:
            self.fps_since = None
            self.quiet_since = self.quiet_since or now
            if self.playing and now - self.quiet_since >= self.exit_s(data, cfg):
                self.playing = False
        return target if self.playing else normal


class MusicMode(GameMode):
    """Troca pro layout de musica enquanto algo toca no Windows (Spotify, YouTube...) e volta depois de pausar.
    need_artist: so entra se a midia tiver artista (no YouTube vem o nome do canal) - audio solto de site, sem
    artista, continua so no card do layout normal. Configuracao em settings.json -> "music"."""
    KEY = "music"

    def active(self, data, cfg) -> bool:
        m = getattr(data, "media", None)
        if not m or not m.get("playing"):
            return False
        return bool((m.get("artist") or "").strip()) or not cfg.get("need_artist", True)

    def exit_s(self, data, cfg) -> float:
        # pausado: espera exit_s (troca de faixa nao pisca); acabou/fechou (nada no Windows): volta logo,
        # senao ficava uns 15 s com o layout de musica vazio
        return cfg["exit_s"] if getattr(data, "media", None) else min(cfg["exit_s"], 2.0)




# controle vindo do icone da bandeja (tray.py), no mesmo processo do dashboard
CONTROL = {"screen_off": False}


def fit_to_screen(img, W, H, bg):
    """Layout de um tamanho numa tela de outro: escala mantendo a proporcao e centraliza (faixas na cor de
    fundo). Devolve (imagem, escala, dx, dy) pra converter as caixas de prioridade (GIF, letreiro)."""
    if img.size == (W, H):
        return img, 1.0, 0, 0
    k = min(W / img.width, H / img.height)
    nw, nh = max(1, round(img.width * k)), max(1, round(img.height * k))
    out = Image.new("RGB", (W, H), bg)
    dx, dy = (W - nw) // 2, (H - nh) // 2
    out.paste(img.resize((nw, nh), Image.LANCZOS if k < 1 else Image.BICUBIC), (dx, dy))
    return out, k, dx, dy


def run_layout(dev: Turing35, name: str = None, follow_active: bool = True, verbose: bool = True,
               stop_event=None, data=None):
    """Loop principal do dashboard: renderiza o layout e recarrega quando o JSON muda.
    Erros da serial (cabo, suspensao) sobem pra quem chamou reconectar."""
    from datasources import Data

    data = data or Data()
    cur_name = None
    cur_mtime = None
    rend = None
    fb = None
    next_stats = 0.0
    last_check = 0.0
    game, music = GameMode(), MusicMode()

    def load(n):
        nonlocal cur_name, cur_mtime, rend, fb
        lay = L.load(n)
        cur_name, cur_mtime = n, (L.mtime(n), themes.stamp())
        rend = Renderer(lay)
        orient = ORIENT[lay["orientation"]]
        if dev.orientation != orient or fb is None:
            dev.set_orientation(orient)
        dev.set_brightness_pct(lay["brightness"])
        fb = FrameBuffer(dev)
        if verbose:
            print(f"layout '{n}' carregado ({rend.W}x{rend.H}, {len(lay['widgets'])} widgets)")

    load(name or (L.active_name() if follow_active else "default"))
    try:  # resolucao do timer do Windows em 1 ms (padrao ~15 ms faz o sleep acordar atrasado)
        import ctypes
        ctypes.windll.winmm.timeBeginPeriod(1)
    except Exception:
        pass
    try:
        while not (stop_event and stop_event.is_set()):
            if CONTROL.get("screen_off"):  # "Apagar a tela" na bandeja: apaga e para de enviar ate acender de novo
                dev.clear()
                dev.screen_off()
                while CONTROL.get("screen_off") and not (stop_event and stop_event.is_set()):
                    (stop_event.wait(0.3) if stop_event else time.sleep(0.3))
                dev.screen_on()
                load(cur_name)  # FrameBuffer novo = redesenha a tela inteira
                continue
            t = time.perf_counter()
            if t - last_check > 1.0:
                last_check = t
                # jogo ganha da musica (musica de fundo enquanto joga = layout de jogo)
                want = cur_name if name else game.choose(music.choose(L.active_name(), data), data)
                if not name:  # "Aplicar na tela" num layout de modo: mostra uns segundos e volta sozinho
                    want = L.preview_name() or want
                if want != cur_name or (L.mtime(want), themes.stamp()) != cur_mtime:
                    try:
                        load(want)
                    except Exception as e:
                        if verbose:
                            print("erro ao recarregar layout:", e)
                        cur_mtime = (L.mtime(want), themes.stamp())
            data.ensure_background(lambda: rend.lay["interval"], stop_event)
            img = rend.render(data, t)
            img, k, dx, dy = fit_to_screen(img, dev.width, dev.height, rend.bg)  # layout de outra tela: ajusta
            deadline = t + rend.next_delay(t)  # ate quando o que foi desenhado continua valendo
            # com GIF: o frame do GIF vai sempre; as outras regioes so se couberem ate o proximo
            # frame (uma por vez), pra atualizacao dos dados nao travar a animacao
            if rend.has_gif():
                pri = [(int(a * k) + dx, int(b * k) + dy, int(c * k) + dx + 1, int(e * k) + dy + 1)
                       for a, b, c, e in rend.gif_boxes() + rend.marquee_boxes() + rend.alert_boxes()]
                fb.push(img, budget=max(0.03, rend.next_delay(t)), priority=pri)
            else:
                fb.push(img)
            # dorme ate o proximo evento (frame de GIF, virada do segundo ou leitura de sensores)
            now = time.perf_counter()
            delay = min(rend.next_delay(now), 1.0)
            if fb.pending:
                delay = 0.0  # ainda tem regiao adiada: volta logo e manda a proxima
            elif now >= deadline:
                continue  # o quadro mudou enquanto enviava: manda o atual ja (os 5 ms de espera pesavam no letreiro)
            if stop_event:
                stop_event.wait(max(0.005, delay))
            else:
                time.sleep(max(0.005, delay))
    except KeyboardInterrupt:
        pass
    finally:
        try:
            ctypes.windll.winmm.timeEndPeriod(1)
        except Exception:
            pass
