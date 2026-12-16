"""
Gera os GIFs de exemplo que vao junto com o USB Screen (samples/gifs/).

Todos sao desenhados aqui por codigo (pixel art), entao sao do proprio projeto: podem ser distribuidos
sob a mesma licenca do app, sem pendencia de direitos de terceiros.

Tamanho 136x110 (o cartao dos temas cards-*), fundo transparente (o cartao aparece por tras), desenho em
grade de 2x2 px (68x55 "pixels grandes") pra ficar nitido e com bordas limpas na transparencia.

    python tools_make_sample_gifs.py
"""
import math
import os
import random

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "samples", "gifs")
W, H = 136, 110
PX = 2                      # tamanho do "pixel grande"
GW, GH = W // PX, H // PX   # grade logica 68x55
TRANSPARENT = (255, 0, 255)  # cor-chave (nao usada nos desenhos)


def hexc(s):
    s = s.lstrip("#")
    return tuple(int(s[i:i + 2], 16) for i in (0, 2, 4))


def lerp(a, b, t):
    return tuple(int(round(a[i] + (b[i] - a[i]) * t)) for i in range(3))


def canvas():
    return Image.new("RGB", (GW, GH), TRANSPARENT)


def save(name, frames, ms=100):
    """frames: imagens GWxGH em RGB com TRANSPARENT no fundo. Amplia 2x (nearest) e grava com transparencia."""
    big = [f.resize((W, H), Image.NEAREST) for f in frames]
    colors = []
    for f in big:
        for _, c in f.getcolors(W * H):
            if c != TRANSPARENT and c not in colors:
                colors.append(c)
    if len(colors) > 255:
        raise SystemExit(f"{name}: {len(colors)} cores (max 255)")
    pal = [TRANSPARENT] + colors
    idx = {c: i for i, c in enumerate(pal)}
    flat = [v for c in pal for v in c] + [0] * (768 - 3 * len(pal))
    out = []
    for f in big:
        p = Image.new("P", (W, H))
        p.putpalette(flat)
        data = f.get_flattened_data() if hasattr(f, "get_flattened_data") else f.getdata()
        p.putdata([idx[c] for c in data])
        out.append(p)
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, name + ".gif")
    out[0].save(path, save_all=True, append_images=out[1:], duration=ms, loop=0, transparency=0, disposal=2,
                optimize=False)
    print(f"{path}  {len(out)} quadros, {os.path.getsize(path) // 1024} KB")


# ---------------------------------------------------------------------------
def equalizer():
    """Barras de audio subindo e descendo, com o "pico" caindo devagar. Loop perfeito (somas de senos)."""
    n, frames, bars = 24, [], 9
    bw, gap = 5, 2
    x0 = (GW - (bars * bw + (bars - 1) * gap)) // 2
    levels = 13
    seg_h = 3
    base = GH - 6
    grad = [lerp(hexc("#22d36b"), hexc("#f5d33b"), t / 7) for t in range(8)] + \
           [lerp(hexc("#f5d33b"), hexc("#ff4d4d"), t / 4) for t in range(1, 6)]
    rnd = random.Random(7)
    ph = [(rnd.random() * 6.28, rnd.random() * 6.28, rnd.choice([1, 2]), rnd.choice([2, 3])) for _ in range(bars)]
    hist = []
    for k in range(n):
        t = k / n * 2 * math.pi
        hist.append([max(1, min(levels, int(round(levels * (0.5 + 0.28 * math.sin(a * t + p) + 0.2 * math.sin(b * t + q))))))
                     for (p, q, a, b) in ph])
    peaks = [0] * bars
    for _ in range(2):  # 2 voltas: a segunda ja comeca com os picos no estado certo (loop sem salto)
        frames = []
        for k in range(n):
            im = canvas()
            d = ImageDraw.Draw(im)
            for i, lv in enumerate(hist[k]):
                peaks[i] = max(lv, peaks[i] - 1 if k % 2 == 0 else peaks[i])
                x = x0 + i * (bw + gap)
                for s in range(lv):
                    y = base - s * seg_h
                    d.rectangle([x, y - seg_h + 2, x + bw - 1, y], fill=grad[s])
                py = base - peaks[i] * seg_h - 1
                d.rectangle([x, py, x + bw - 1, py], fill=(235, 240, 255))
            frames.append(im)
    save("equalizer", frames, 90)


def radar():
    """Radar com varredura girando, rastro esmaecendo e pontos que acendem quando o feixe passa."""
    n, frames = 30, []
    cx, cy, r = GW // 2, GH // 2, 25
    green = hexc("#39ff8a")
    dim = hexc("#127a3e")
    rnd = random.Random(3)
    blips = [(rnd.uniform(0, 2 * math.pi), rnd.uniform(6, r - 3)) for _ in range(5)]
    for k in range(n):
        ang = k / n * 2 * math.pi
        im = canvas()
        d = ImageDraw.Draw(im)
        for rr in (r, r * 2 // 3, r // 3):
            d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], outline=dim)
        d.line([cx - r, cy, cx + r, cy], fill=dim)
        d.line([cx, cy - r, cx, cy + r], fill=dim)
        for j in range(12, -1, -1):  # rastro: linhas atras do feixe, cada vez mais escuras
            a = ang - j * 0.07
            col = lerp(green, dim, j / 12) if j else (220, 255, 230)
            d.line([cx, cy, cx + round(math.cos(a) * r), cy + round(math.sin(a) * r)], fill=col)
        for ba, br in blips:
            since = (ang - ba) % (2 * math.pi)
            if since < 2.2:
                c = lerp((255, 255, 255), green, min(1, since / 1.2)) if since < 1.2 else lerp(green, dim, (since - 1.2) / 1.0)
                bx, by = cx + round(math.cos(ba) * br), cy + round(math.sin(ba) * br)
                d.rectangle([bx - 1, by - 1, bx + 1, by + 1] if since < 0.6 else [bx, by, bx, by], fill=c)
        frames.append(im)
    save("radar", frames, 80)


def fire():
    """Fogo em pixel art (propagacao de calor de baixo pra cima). Loop: os ultimos quadros fundem com os primeiros."""
    n_warm, n = 60, 36
    pal = [None] + [lerp(a, b, t / 6) for a, b in ((hexc("#3a0a05"), hexc("#a3140a")), (hexc("#a3140a"), hexc("#ff5a10")),
                                                    (hexc("#ff5a10"), hexc("#ffb22e")), (hexc("#ffb22e"), hexc("#fff1a8")))
                    for t in range(6)]
    top = len(pal) - 1
    fw, fh = GW, GH
    rnd = random.Random(11)
    heat = [[0] * fw for _ in range(fh)]

    def step():
        for x in range(fw):
            edge = min(x, fw - 1 - x)
            heat[fh - 1][x] = top if edge > 14 else max(0, top - (15 - edge) * 2)
        for y in range(0, fh - 1):
            for x in range(fw):
                src = heat[y + 1][x]
                dec = 1 if rnd.random() < 0.75 else 0  # quanto o calor cai por linha: define a altura da chama
                dx = min(fw - 1, max(0, x - rnd.randint(-1, 1)))
                heat[y][dx] = max(0, src - dec)

    for _ in range(n_warm):
        step()
    seq = []
    for _ in range(n):
        step()
        seq.append([row[:] for row in heat])
    frames = []
    for k in range(n):
        im = canvas()
        px = im.load()
        for y in range(fh):
            for x in range(fw):
                v = seq[k][y][x]
                if v > 1:
                    px[x, y] = pal[v]
        frames.append(im)
    save("fire", frames, 80)


def fan():
    """Cooler de PC girando com anel RGB passando as cores."""
    n, frames = 16, []
    cx, cy, r = GW // 2, GH // 2, 24
    frame_c, blade = hexc("#3b3f4a"), hexc("#c9ced8")
    hub = hexc("#22252c")
    for k in range(n):
        im = canvas()
        d = ImageDraw.Draw(im)
        d.rounded_rectangle([cx - r - 2, cy - r - 2, cx + r + 2, cy + r + 2], radius=6, fill=frame_c)
        for h in ((cx - r + 1, cy - r + 1), (cx + r - 1, cy - r + 1), (cx - r + 1, cy + r - 1), (cx + r - 1, cy + r - 1)):
            d.rectangle([h[0] - 1, h[1] - 1, h[0] + 1, h[1] + 1], fill=hub)
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=hexc("#15171c"))
        for i in range(48):  # anel RGB
            a = i / 48 * 2 * math.pi
            hue = (i / 48 + k / n) % 1.0
            col = tuple(int(255 * v) for v in __import__("colorsys").hsv_to_rgb(hue, 0.85, 1.0))
            for rr in (r - 1, r - 2):
                d.point((cx + round(math.cos(a) * rr), cy + round(math.sin(a) * rr)), fill=col)
        base = k / n * (2 * math.pi / 7)  # 7 pas: girar 1/7 de volta fecha o loop
        for b in range(7):
            a = base + b * 2 * math.pi / 7
            pts = []
            for t in range(0, 11):
                rr = 5 + t * 1.6
                aa = a + t * 0.07
                pts.append((cx + math.cos(aa) * rr, cy + math.sin(aa) * rr))
            for t in range(10, -1, -1):
                rr = 5 + t * 1.6
                aa = a + 0.42 + t * 0.1
                pts.append((cx + math.cos(aa) * rr, cy + math.sin(aa) * rr))
            d.polygon([(round(x), round(y)) for x, y in pts], fill=blade if b % 2 else hexc("#aeb4c0"))
        d.ellipse([cx - 5, cy - 5, cx + 5, cy + 5], fill=hub)
        d.ellipse([cx - 2, cy - 2, cx + 2, cy + 2], fill=hexc("#ff4fd8"))
        frames.append(im)
    save("fan", frames, 70)


def heartbeat():
    """Monitor cardiaco: linha correndo com o batimento e um coracao pulsando no canto."""
    beat = [0] * 14 + [1, 2, 1, 0, -1, 0, 0, 3, 9, 16, 4, -6, -3, 0, 0, 0, 2, 3, 3, 2, 0] + [0] * 7
    period = len(beat)
    n, frames = period, []
    line, glow = hexc("#ff3b5c"), hexc("#7a1426")
    base = GH // 2 + 6
    heart = ["01100110", "11111111", "11111111", "11111111", "01111110", "00111100", "00011000"]
    for k in range(n):
        im = canvas()
        d = ImageDraw.Draw(im)
        for y in range(4, GH - 2, 6):  # grade fraca
            for x in range(1, GW, 6):
                d.point((x, y), fill=hexc("#3a2430"))
        pts = []
        for x in range(GW):
            v = beat[(x + k) % period]
            pts.append((x, base - v))
        head = GW - 1
        for i in range(1, len(pts)):
            fade = i / len(pts)
            d.line([pts[i - 1], pts[i]], fill=lerp(glow, line, fade))
        d.rectangle([head - 1, pts[-1][1] - 1, head, pts[-1][1]], fill=(255, 230, 235))
        pulse = (k % period) in range(period - 20, period - 13)
        s = 2 if pulse else 1
        hx, hy = 4, 4
        for ry, row in enumerate(heart):
            for rx, ch in enumerate(row):
                if ch == "1":
                    d.rectangle([hx + rx * s, hy + ry * s, hx + rx * s + s - 1, hy + ry * s + s - 1], fill=line)
        frames.append(im)
    save("heartbeat", frames, 70)


def starfield():
    """Estrelas vindo na direcao da tela (hiperespaco). Loop: cada estrela completa ciclos inteiros."""
    n, frames = 32, []
    cx, cy = GW / 2, GH / 2
    rnd = random.Random(5)
    stars = [(rnd.uniform(0, 2 * math.pi), rnd.random(), rnd.choice([1, 1, 2])) for _ in range(70)]
    for k in range(n):
        im = canvas()
        d = ImageDraw.Draw(im)
        for ang, ph, spd in stars:
            z = ((ph + spd * k / n) % 1.0)
            if z < 0.3:
                continue  # muito no fundo: so embolaria no centro
            dist = 2 + (z ** 2.2) * 48
            x, y = cx + math.cos(ang) * dist, cy + math.sin(ang) * dist * 0.85
            if not (0 <= x < GW and 0 <= y < GH):
                continue
            c = lerp(hexc("#2a3a7a"), (235, 245, 255), round(min(1.0, z * 1.4) * 12) / 12)  # 13 tons (limite do GIF)
            tail = 1 + int(z * 5)
            x2, y2 = cx + math.cos(ang) * (dist - tail), cy + math.sin(ang) * (dist - tail) * 0.85
            d.line([(round(x2), round(y2)), (round(x), round(y))], fill=c)
        frames.append(im)
    save("starfield", frames, 70)


if __name__ == "__main__":
    for fn in (equalizer, radar, fire, fan, heartbeat, starfield):
        fn()
