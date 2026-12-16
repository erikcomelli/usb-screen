"""
Fontes de dado pros widgets. Data.values e um dict chave -> valor; SOURCES descreve
cada chave (rotulo, unidade, maximo pra barras/graficos e formatacao padrao).
"""
import time
from collections import deque

import rtss
from sensors import Collector


def _rate(v):
    if v is None:
        return "--"
    return f"{v/1024:.1f} MB/s" if v >= 1024 else f"{v:.0f} KB/s"


def _pct(v):
    return "--" if v is None else f"{v:.0f}%"


def _temp(v):
    return "--" if v is None else f"{v:.0f}°C"


def _gb(v):
    return "--" if v is None else f"{v:.1f} GB"


def _ghz(v):
    return "--" if v is None else f"{v/1000:.2f} GHz"


def _uptime(v):
    if v is None:
        return "--"
    v = int(v)
    return f"{v//3600}h{(v%3600)//60:02d}m"


def _fps(v):
    return "--" if v is None else f"{v:.0f}"


def _str(v):
    return "--" if v is None else str(v)


# chave: (rotulo, unidade, maximo, formatador)
SOURCES = {
    "cpu.pct":     ("CPU uso", "%", 100, _pct),
    "cpu.freq":    ("CPU clock", "MHz", None, _ghz),
    "cpu.temp":    ("CPU temperatura", "C", 100, _temp),
    "gpu.pct":     ("GPU uso", "%", 100, _pct),
    "gpu.temp":    ("GPU temperatura", "C", 100, _temp),
    "gpu.hotspot": ("GPU hot spot", "C", 110, _temp),
    "gpu.memtemp": ("GPU memoria temp", "C", 105, _temp),
    "gpu.mem":     ("GPU VRAM usada", "GB", None, _gb),
    "gpu.mem_pct": ("GPU VRAM %", "%", 100, _pct),
    "ram.pct":     ("RAM %", "%", 100, _pct),
    "ram.used":    ("RAM usada/total", "GB", None, _str),
    "disk.pct":    ("Disco C: %", "%", 100, _pct),
    "disk.read":   ("Disco leitura", "KB/s", None, _rate),
    "disk.write":  ("Disco escrita", "KB/s", None, _rate),
    "disk.io":     ("Disco R/W", "", None, _str),
    "net.down":    ("Rede download", "KB/s", None, _rate),
    "net.up":      ("Rede upload", "KB/s", None, _rate),
    "net.io":      ("Rede down/up", "", None, _str),
    "uptime":      ("Uptime", "s", None, _uptime),
    "fps":         ("FPS (RTSS)", "fps", 240, _fps),
    "fps.app":     ("Jogo (RTSS)", "", None, _str),
    "weather.temp":     ("Clima temperatura", "C", 50, _temp),
    "weather.feels":    ("Clima sensação", "C", 50, _temp),
    "weather.humidity": ("Clima umidade", "%", 100, _pct),
    "weather.wind":     ("Clima vento", "km/h", 100, lambda v: "--" if v is None else f"{v:.0f} km/h"),
    "weather.rain":     ("Clima chance de chuva hoje", "%", 100, _pct),
    "weather.max":      ("Clima máxima hoje", "C", 50, _temp),
    "weather.min":      ("Clima mínima hoje", "C", 50, _temp),
    "weather.cond":     ("Clima condição", "", None, _str),
    "weather.city":     ("Clima cidade", "", None, _str),
    "weather.rain_eta": ("Clima chuva chega em (min)", "min", None, _str),
    "media.title":      ("Mídia título", "", None, _str),
    "media.artist":     ("Mídia artista", "", None, _str),
    "media.app":        ("Mídia app", "", None, _str),
    "media.playing":    ("Mídia tocando (vazio se parado)", "", None, _str),
    **{k: v for n in range(1, 7) for k, v in (
        (f"weather.d{n}.day", (f"Clima +{n} dia: nome", "", None, _str)),
        (f"weather.d{n}.max", (f"Clima +{n} dia: máxima", "C", 50, _temp)),
        (f"weather.d{n}.min", (f"Clima +{n} dia: mínima", "C", 50, _temp)),
        (f"weather.d{n}.rain", (f"Clima +{n} dia: chuva", "%", 100, _pct)),
        (f"weather.d{n}.cond", (f"Clima +{n} dia: condição", "", None, _str)))},
}

ARROW_DOWN = "↓"
ARROW_UP = "↑"


def format_value(key: str, v, fmt: str = "") -> str:
    """fmt vazio = formatador padrao da fonte; senao str.format com {v}."""
    if fmt:
        if v is None:
            return "--"
        try:
            return fmt.format(v=v)
        except (ValueError, KeyError, TypeError):
            return str(v)
    src = SOURCES.get(key)
    return src[3](v) if src else _str(v)


def L_city():
    import layout as L
    return L.load_settings().get("weather", {}).get("name")


class Data:
    def __init__(self, history_s: int = 300):
        self.col = Collector()
        self.values = {}
        self.history = {}  # key -> deque[(t, v)]
        self.history_s = history_s
        self.cores = []
        self.weather = None  # ultimo dado da Open-Meteo (weather.py)
        self.media = None    # o que esta tocando no Windows (media.py)
        import threading
        self._lock = threading.Lock()
        self.refresh()

    def ensure_background(self, interval_fn, stop_event=None):
        """Le os sensores numa thread propria (a leitura do LibreHardwareMonitor pode levar
        centenas de ms e nao pode travar a animacao). Idempotente."""
        if getattr(self, "_bg", None) and self._bg.is_alive():
            return
        import threading

        def loop():
            while not (stop_event and stop_event.is_set()):
                t = time.time()
                try:
                    self.refresh()
                except Exception:
                    pass
                wait = max(0.2, float(interval_fn() or 1.0)) - (time.time() - t)
                if stop_event:
                    if stop_event.wait(max(0.05, wait)):
                        break
                else:
                    time.sleep(max(0.05, wait))

        self._bg = threading.Thread(target=loop, daemon=True, name="sensores")
        self._bg.start()

    def refresh(self):
        s = self.col.read()
        v = dict(self.values)  # monta num dict novo e troca no fim: quem le nunca ve meio-atualizado
        v["cpu.pct"] = s.cpu_pct
        v["cpu.freq"] = s.cpu_freq_mhz
        v["cpu.temp"] = s.cpu_temp
        v["gpu.pct"] = s.gpu_pct
        v["gpu.temp"] = s.gpu_temp
        v["gpu.hotspot"] = s.gpu_hotspot
        v["gpu.memtemp"] = s.gpu_memtemp
        v["gpu.mem"] = (s.gpu_mem_used_mb / 1024) if s.gpu_mem_used_mb is not None else None
        v["gpu.mem_pct"] = (100 * s.gpu_mem_used_mb / s.gpu_mem_total_mb) if (s.gpu_mem_used_mb is not None and s.gpu_mem_total_mb) else None
        v["ram.pct"] = s.ram_pct
        v["ram.used"] = f"{s.ram_used_gb:.1f} / {s.ram_total_gb:.0f} GB"
        v["disk.pct"] = s.disk_pct
        v["disk.read"] = s.disk_read_kbs
        v["disk.write"] = s.disk_write_kbs
        v["disk.io"] = f"R {_rate(s.disk_read_kbs)}  W {_rate(s.disk_write_kbs)}"
        v["net.down"] = s.net_down_kbs
        v["net.up"] = s.net_up_kbs
        v["net.io"] = f"{ARROW_DOWN} {_rate(s.net_down_kbs)}   {ARROW_UP} {_rate(s.net_up_kbs)}"
        v["uptime"] = s.uptime_s
        fps, app = rtss.read_fps()
        v["fps"] = fps
        v["fps.app"] = app
        v["lhm_ok"] = s.lhm_ok
        self._apply_weather(v)
        self._apply_media(v)
        self._apply_simulation(v)
        t = time.time()
        with self._lock:
            self.values = v
            self.cores = s.cpu_per_core
            for k, val in v.items():
                if isinstance(val, (int, float)) and not isinstance(val, bool):
                    h = self.history.setdefault(k, deque())
                    h.append((t, float(val)))
                    while h and t - h[0][0] > self.history_s:
                        h.popleft()

    def _apply_media(self, v):
        """O que esta tocando no Windows (media.py). Desligado na aba Midia do editor = nao le nada."""
        import layout as _L
        m = None
        if _L.load_settings()["features"].get("media", True):
            import media
            m = media.get()
        self.media = m
        v["media.title"] = m["title"] if m else None
        v["media.artist"] = (m["artist"] or None) if m else None
        v["media.app"] = m["app"] if m else None
        v["media.playing"] = "1" if m and m["playing"] else None


    def _apply_weather(self, v):
        """Clima da Open-Meteo (thread propria em weather.py; aqui so le o ultimo dado)."""
        if not hasattr(self, "_weather"):
            import weather
            self._weather = weather.Weather()
        d = self._weather.get()
        self.weather = d
        keys = ("weather.temp", "weather.feels", "weather.humidity", "weather.wind", "weather.rain",
                "weather.max", "weather.min", "weather.cond", "weather.city", "weather.rain_eta")             + tuple(f"weather.d{n}.{f}" for n in range(1, 7) for f in ("day", "max", "min", "rain", "cond"))
        for k in keys:
            v[k] = None
        if not d:
            return
        import weather
        c, today = d["current"], (d["days"][0] if d["days"] else {})
        v["weather.temp"], v["weather.feels"] = c.get("temp"), c.get("feels")
        v["weather.humidity"], v["weather.wind"] = c.get("humidity"), c.get("wind")
        v["weather.max"], v["weather.min"], v["weather.rain"] = today.get("max"), today.get("min"), today.get("rain")
        v["weather.cond"] = weather.icon_and_text(c.get("code"))[1]
        v["weather.city"] = L_city()
        v["weather.rain_eta"] = weather.rain_eta(d)
        import datetime as _dt
        import layout as _L
        from renderer import NAMES
        dias = NAMES.get(_L.language(), NAMES["pt"])[0]
        for n, day in enumerate(d["days"][1:7], start=1):
            yy, mm, dd = (int(p) for p in day["date"].split("-"))
            v[f"weather.d{n}.day"] = dias[_dt.date(yy, mm, dd).weekday()]
            v[f"weather.d{n}.max"], v[f"weather.d{n}.min"], v[f"weather.d{n}.rain"] = day.get("max"), day.get("min"), day.get("rain")
            v[f"weather.d{n}.cond"] = weather.icon_and_text(day.get("code"))[1]

    def _apply_simulation(self, v):
        """config/simulate.json = {"until": epoch, "values": {fonte: valor}} sobrescreve sensores
        ate o horario indicado (pra testar alertas e layouts sem esquentar nada). Expira sozinho."""
        import json, os
        from appdirs import APP_DIR
        p = os.path.join(APP_DIR, "config", "simulate.json")
        try:
            with open(p, encoding="utf-8") as f:
                sim = json.load(f)
        except (OSError, ValueError):
            return
        if time.time() > float(sim.get("until", 0)):
            return
        for k, val in sim.get("values", {}).items():
            v[k] = val

    def get(self, key):
        return self.values.get(key)

    def series(self, key, seconds):
        t = time.time()
        with self._lock:
            return [(tt, vv) for tt, vv in self.history.get(key, ()) if t - tt <= seconds]
