"""
Previsao do tempo pela Open-Meteo (gratuita, sem chave).

- A cidade e escolhida pelo usuario no editor (botao Clima); fica em config/settings.json -> "weather".
  Nada e buscado enquanto nao houver cidade configurada.
- Busca a cada 15 min numa thread, com cache em config/weather_cache.json (sobrevive a reinicios e
  a quedas de internet; varios processos - USB Screen e editor - compartilham o mesmo cache).
"""
import datetime
import json
import os
import threading
import time
import urllib.parse
import urllib.request

import layout as L

CACHE = os.path.join(L.CONFIG_DIR, "weather_cache.json")
REFRESH_S = 15 * 60
UA = {"User-Agent": "USBScreen/1.0"}

# codigo WMO -> (grupo de icone, chave do texto)
WMO = {0: ("clear", "clear"), 1: ("partly", "mostly_clear"), 2: ("partly", "partly_cloudy"), 3: ("cloudy", "overcast"),
       45: ("fog", "fog"), 48: ("fog", "fog"),
       51: ("drizzle", "drizzle"), 53: ("drizzle", "drizzle"), 55: ("drizzle", "drizzle"), 56: ("drizzle", "drizzle"), 57: ("drizzle", "drizzle"),
       61: ("rain", "rain"), 63: ("rain", "rain"), 65: ("rain", "rain"), 66: ("rain", "rain"), 67: ("rain", "rain"),
       71: ("snow", "snow"), 73: ("snow", "snow"), 75: ("snow", "snow"), 77: ("snow", "snow"),
       80: ("rain", "showers"), 81: ("rain", "showers"), 82: ("rain", "showers"),
       85: ("snow", "snow_showers"), 86: ("snow", "snow_showers"),
       95: ("storm", "storm"), 96: ("storm", "storm"), 99: ("storm", "storm")}
TEXT = {
    "clear":        {"pt": "Céu limpo", "en": "Clear", "es": "Despejado", "zh": "晴"},
    "mostly_clear": {"pt": "Poucas nuvens", "en": "Mostly clear", "es": "Mayormente despejado", "zh": "大致晴朗"},
    "partly_cloudy": {"pt": "Parcialmente nublado", "en": "Partly cloudy", "es": "Parcialmente nublado", "zh": "局部多云"},
    "overcast":     {"pt": "Nublado", "en": "Overcast", "es": "Nublado", "zh": "阴"},
    "fog":          {"pt": "Neblina", "en": "Fog", "es": "Niebla", "zh": "雾"},
    "drizzle":      {"pt": "Garoa", "en": "Drizzle", "es": "Llovizna", "zh": "毛毛雨"},
    "rain":         {"pt": "Chuva", "en": "Rain", "es": "Lluvia", "zh": "雨"},
    "snow":         {"pt": "Neve", "en": "Snow", "es": "Nieve", "zh": "雪"},
    "showers":      {"pt": "Pancadas de chuva", "en": "Showers", "es": "Chubascos", "zh": "阵雨"},
    "snow_showers": {"pt": "Pancadas de neve", "en": "Snow showers", "es": "Chubascos de nieve", "zh": "阵雪"},
    "storm":        {"pt": "Tempestade", "en": "Thunderstorm", "es": "Tormenta", "zh": "雷暴"},
}


def icon_and_text(code, lang=None):
    grp, key = WMO.get(int(code) if code is not None else -1, ("cloudy", "overcast"))
    return grp, TEXT[key].get(lang or L.language(), TEXT[key]["pt"])


def config():
    return L.load_settings().get("weather", {})


def search(name: str, lang: str = "pt"):
    """Busca cidades pelo nome (geocoding da Open-Meteo). So roda quando o usuario pesquisa no editor."""
    q = urllib.parse.urlencode({"name": name, "count": 8, "language": lang, "format": "json"})
    with urllib.request.urlopen(urllib.request.Request("https://geocoding-api.open-meteo.com/v1/search?" + q, headers=UA), timeout=8) as r:
        res = json.load(r).get("results") or []
    return [{"name": c.get("name"), "admin": c.get("admin1") or "", "country": c.get("country") or "",
             "lat": c.get("latitude"), "lon": c.get("longitude")} for c in res]


def fetch(lat: float, lon: float) -> dict:
    q = urllib.parse.urlencode({
        "latitude": f"{lat:.4f}", "longitude": f"{lon:.4f}", "timezone": "auto", "forecast_days": 7,
        "current": "temperature_2m,apparent_temperature,relative_humidity_2m,weather_code,wind_speed_10m,is_day,precipitation",
        "daily": "weather_code,temperature_2m_max,temperature_2m_min,precipitation_probability_max",
        "minutely_15": "precipitation", "forecast_minutely_15": 12})  # proximas 3 h, de 15 em 15 min (aviso de chuva)
    with urllib.request.urlopen(urllib.request.Request("https://api.open-meteo.com/v1/forecast?" + q, headers=UA), timeout=10) as r:
        d = json.load(r)
    cur, day = d.get("current", {}), d.get("daily", {})
    off = d.get("utc_offset_seconds", 0)
    m15 = d.get("minutely_15", {})
    rain15 = []
    for t, mm in zip(m15.get("time", []), m15.get("precipitation", [])):
        try:
            ts = datetime.datetime.fromisoformat(t).replace(tzinfo=datetime.timezone(datetime.timedelta(seconds=off))).timestamp()
        except ValueError:
            continue
        rain15.append([ts, mm])
    days = [{"date": day["time"][i], "code": day["weather_code"][i], "max": day["temperature_2m_max"][i],
             "min": day["temperature_2m_min"][i], "rain": (day.get("precipitation_probability_max") or [None] * 7)[i]}
            for i in range(len(day.get("time", [])))]
    return {"time": time.time(), "lat": lat, "lon": lon,
            "current": {"temp": cur.get("temperature_2m"), "feels": cur.get("apparent_temperature"),
                        "humidity": cur.get("relative_humidity_2m"), "wind": cur.get("wind_speed_10m"),
                        "code": cur.get("weather_code"), "is_day": cur.get("is_day", 1), "precip": cur.get("precipitation")},
            "days": days, "rain15": rain15}


RAIN_MM = 0.3      # mm em 15 min que contam como "chuva" (garoa fraca nao dispara o aviso)
RAIN_AHEAD_S = 60 * 60  # avisa com ate 1 h de antecedencia


def rain_eta(d, now=None):
    """Minutos ate a chuva comecar (0 = comecando agora), ou None se nao vem chuva na proxima 1 h
    ou se ja esta chovendo (ai nao e "chegando").
    Na Open-Meteo o horario de cada valor de 15 min e o FIM do intervalo ("17:15" = chuva entre 17:00 e 17:15)."""
    if not d or not d.get("rain15"):
        return None
    now = now or time.time()
    if (d.get("current", {}).get("precip") or 0) >= RAIN_MM and now - d.get("time", 0) < 20 * 60:
        return None  # ja chovendo (dado recente)
    for ts, mm in d["rain15"]:
        start = ts - 15 * 60
        if ts <= now:
            continue  # intervalo que ja acabou
        if mm is not None and mm >= RAIN_MM:
            if start <= now:
                return 0  # o intervalo de agora ja tem chuva prevista: esta comecando
            return int((start - now) // 60) if start - now <= RAIN_AHEAD_S else None
    return None


def read_cache():
    try:
        with open(CACHE, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


class Weather:
    """Mantem o clima atualizado numa thread; .get() devolve o ultimo dado (ou None)."""

    def __init__(self):
        self.data = read_cache()
        self.error = None
        self._lock = threading.Lock()
        threading.Thread(target=self._loop, daemon=True, name="clima").start()

    def _wanted(self):
        c = config()
        return (c.get("lat"), c.get("lon")) if c.get("lat") is not None else None

    def _fresh(self, d, want):
        return d and want and abs(d.get("lat", 0) - want[0]) < 1e-3 and abs(d.get("lon", 0) - want[1]) < 1e-3 \
            and time.time() - d.get("time", 0) < REFRESH_S

    def _loop(self):
        while True:
            want = self._wanted()
            if want:
                cached = read_cache()  # outro processo pode ter buscado agora ha pouco
                if self._fresh(cached, want):
                    self.data = cached
                else:
                    try:
                        d = fetch(*want)
                        tmp = CACHE + ".tmp"
                        os.makedirs(L.CONFIG_DIR, exist_ok=True)
                        with open(tmp, "w", encoding="utf-8") as f:
                            json.dump(d, f)
                        os.replace(tmp, CACHE)
                        self.data, self.error = d, None
                    except Exception as e:  # sem internet: segue com o cache e tenta de novo em 2 min
                        self.error = str(e)
                        time.sleep(120)
                        continue
            time.sleep(20)  # confere a cada 20 s se a cidade mudou ou o cache venceu

    def get(self):
        d, want = self.data, self._wanted()
        if not d or not want or abs(d.get("lat", 0) - want[0]) > 1e-3 or abs(d.get("lon", 0) - want[1]) > 1e-3:
            return None  # sem cidade ou dado de outra cidade
        return d
