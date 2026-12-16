"""Gera os layouts music-* (modo musica) nas 8 paletas dos layouts de jogo. Nao sobrescreve layout existente
(use --force pra regerar)."""
import json, os, sys
import layout as L

# nome: fundo, card, destaque, texto secundario, trilho, titulo, cor do app
PAL = {
    "dark":     ("#08090c", "#13151b", "#8a93a8", "#7e8494", "#323339", "#ffffff", "#7e8494"),
    "blue":     ("#05080d", "#0f1724", "#4fc3f7", "#6f84a3", "#2e3540", "#ffffff", "#4fc3f7"),
    "green":    ("#060a07", "#101a13", "#6fdc8c", "#7a9a83", "#2d3830", "#f2fff5", "#6fdc8c"),
    "red":      ("#0a0607", "#1a1012", "#ff4f6d", "#a08288", "#382f31", "#ffffff", "#ff4f6d"),
    "amber":    ("#0c0b09", "#1c1915", "#ffb000", "#9c7a3c", "#3a2f1b", "#ffc340", "#ffb000"),
    "graphite": ("#0a0a0b", "#161618", "#c9c9d1", "#8a8a92", "#343436", "#ffffff", "#9a9aa4"),
    "classic":  ("#07090f", "#111624", "#7cff6b", "#7c86a3", "#303440", "#ffffff", "#b48cff"),
    "light":    ("#e9ebf0", "#ffffff", "#3b6fe0", "#6b7080", "#e1e2e3", "#1b1d24", "#3b6fe0"),
}


def mv(x, y, w, h, field, fs, col, bold=False, align="center"):
    return {"type": "media_value", "x": x, "y": y, "w": w, "h": h, "field": field, "font": fs, "bold": bold,
            "color": col, "align": align, "scroll": True}


def music_layout(name, bg, card, acc, sub, track, title, app):
    W = [
        dict(mv(16, 8, 190, 30, "app", 20, app, True, "left"), name="App"),
        {"type": "clock", "x": 200, "y": 6, "w": 104, "h": 32, "format": "%H:%M", "font": 22, "bold": True, "color": sub, "align": "right"},
        {"type": "box", "x": 12, "y": 44, "w": 296, "h": 228, "fill": card, "radius": 12, "margin": 0, "name": "Cover card"},
        {"type": "media_cover", "x": 20, "y": 52, "w": 280, "h": 212, "radius": 10, "fit": "smart"},
        {"type": "box", "x": 12, "y": 280, "w": 296, "h": 52, "fill": card, "radius": 12, "margin": 0, "name": "Equalizer card"},
        {"type": "spectrum", "x": 26, "y": 292, "w": 268, "h": 28, "bars": 24, "color": acc, "peaks": True,
         "peak_color": title, "track": "", "style": "bars"},
        {"type": "box", "x": 12, "y": 340, "w": 296, "h": 128, "fill": card, "radius": 12, "margin": 0, "name": "Track card"},
        dict(mv(24, 350, 272, 34, "title", 25, title, True), name="Title"),
        dict(mv(24, 384, 272, 26, "artist", 17, sub), name="Artist"),
        {"type": "media_progress", "x": 28, "y": 420, "w": 264, "h": 7, "color": acc, "track": track},
        dict(mv(28, 434, 120, 20, "elapsed", 14, sub, align="left"), name="Elapsed"),
        dict(mv(172, 434, 120, 20, "remaining", 14, sub, align="right"), name="Remaining"),
    ]
    return L.normalize({"name": name, "orientation": "portrait", "brightness": 100, "background": bg, "interval": 1.0,
                        "category": "music", "panel": "320x480", "widgets": W})


if __name__ == "__main__":
    force = "--force" in sys.argv
    for k, p in PAL.items():
        n = "music-" + k
        if os.path.exists(L._path(n)) and not force:
            print("ja existe, pulei:", n)
            continue
        L.save(n, music_layout(n, *p))
        print("criado:", n)
