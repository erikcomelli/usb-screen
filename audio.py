"""Equalizador de verdade: escuta o som que sai no PC (WASAPI loopback) e devolve o nivel por faixa de frequencia.

So calcula a altura das barras; nada e gravado nem salvo. A captura so liga quando um widget "spectrum" pede
dados e desliga sozinha uns segundos depois que ninguem pede mais (layout sem equalizador = microfone/som intocados).
Segue a saida padrao do Windows: trocou de fone pra caixa, ele reabre no dispositivo novo.
"""
import threading
import time

import numpy as np

N_FFT = 2048          # ~43 ms a 48 kHz: resolucao boa nos graves sem atrasar as barras
F_LO, F_HI = 40.0, 16000.0
DB_FLOOR, DB_RANGE = -62.0, 50.0   # -62 dB = barra vazia, -12 dB = cheia (antes da compensacao de agudos)
IDLE_STOP_S = 8.0     # sem pedidos por esse tempo: fecha a captura
SILENCE_S = 0.25      # o loopback nao manda nada quando o PC esta mudo: sem dados = silencio
CHECK_DEV_S = 3.0     # de quanto em quanto tempo confere se a saida padrao mudou

_lock = threading.Lock()
_buf = np.zeros(N_FFT, dtype=np.float32)
_state = {"pa": None, "stream": None, "dev": None, "rate": 48000, "last_data": 0.0, "last_req": 0.0,
          "last_dev_check": 0.0, "watch": None, "error": None, "fails": 0, "retry_at": 0.0}


def _callback(in_data, frame_count, time_info, status):
    import pyaudiowpatch as pa
    a = np.frombuffer(in_data, dtype=np.float32)
    ch = _state.get("channels", 2)
    if ch > 1:
        a = a[: len(a) // ch * ch].reshape(-1, ch).mean(axis=1)
    with _lock:
        global _buf
        n = len(a)
        if n >= N_FFT:
            _buf = a[-N_FFT:].copy()
        else:
            _buf = np.concatenate([_buf[n:], a])
        _state["last_data"] = time.time()
    return (None, pa.paContinue)


def _close():
    s, p = _state["stream"], _state["pa"]
    _state.update(stream=None, pa=None, dev=None)
    try:
        if s:
            s.stop_stream()
            s.close()
    except Exception:
        pass
    try:
        if p:
            p.terminate()
    except Exception:
        pass


def _open():
    import pyaudiowpatch as pa
    p = pa.PyAudio()
    try:
        dev = p.get_default_wasapi_loopback()
        ch = max(1, min(2, int(dev["maxInputChannels"])))
        rate = int(dev["defaultSampleRate"])
        s = p.open(format=pa.paFloat32, channels=ch, rate=rate, input=True, input_device_index=dev["index"],
                   frames_per_buffer=512, stream_callback=_callback)
    except Exception:
        p.terminate()
        raise
    _state.update(pa=p, stream=s, dev=dev["name"], rate=rate, channels=ch, error=None, fails=0,
                  last_dev_check=time.time())


def _default_name():
    import pyaudiowpatch as pa
    p = pa.PyAudio()
    try:
        return p.get_default_wasapi_loopback()["name"]
    finally:
        p.terminate()


def _watch():
    """Fecha a captura quando ninguem pede mais e reabre se a saida padrao do Windows mudar."""
    while True:
        time.sleep(1.0)
        now = time.time()
        with _lock:
            if _state["stream"] is None:
                _state["watch"] = None
                return
            if now - _state["last_req"] > IDLE_STOP_S:
                _close()
                _state["watch"] = None
                return
            check = now - _state["last_dev_check"] > CHECK_DEV_S
        if check:
            try:
                name = _default_name()
            except Exception:
                name = None
            with _lock:
                _state["last_dev_check"] = time.time()
                if name and name != _state["dev"]:
                    _close()  # o proximo pedido reabre no dispositivo novo


def _ensure():
    now = time.time()
    _state["last_req"] = now
    if _state["stream"] is not None or now < _state["retry_at"]:
        return
    try:
        _open()
    except Exception as e:  # sem pyaudiowpatch, sem saida de audio...: tenta de novo daqui a pouco
        _state["error"] = str(e)
        _state["fails"] += 1
        _state["retry_at"] = now + min(30.0, 2.0 * _state["fails"])
        return
    if _state["watch"] is None:
        _state["watch"] = threading.Thread(target=_watch, daemon=True, name="audio-watch")
        _state["watch"].start()


_edges_cache = {}


def _edges(n, rate):
    """Limites das n faixas em bins do FFT, espacados em escala log (cada barra ~ mesma fracao de oitava)."""
    key = (n, rate)
    if key not in _edges_cache:
        f = np.geomspace(F_LO, min(F_HI, rate / 2 * 0.95), n + 1)
        b = np.round(f * N_FFT / rate).astype(int)
        b = np.maximum.accumulate(np.maximum(b, 1))
        for i in range(1, len(b)):  # cada faixa com pelo menos 1 bin
            if b[i] <= b[i - 1]:
                b[i] = b[i - 1] + 1
        centers = np.sqrt(f[:-1] * f[1:])
        tilt = 3.0 * np.log2(np.maximum(centers, 100.0) / 100.0)  # +3 dB/oitava: agudos aparecem como os graves
        _edges_cache[key] = (b, tilt)
    return _edges_cache[key]


_win = np.hanning(N_FFT).astype(np.float32)


def bands_from(samples: np.ndarray, n: int, rate: int) -> np.ndarray:
    """Nivel 0..1 de cada uma das n faixas (separado pra poder testar sem placa de som)."""
    spec = np.abs(np.fft.rfft(samples * _win)) / (N_FFT / 4)  # seno em escala cheia ~ 1.0
    b, tilt = _edges(n, rate)
    out = np.empty(n, dtype=np.float32)
    for i in range(n):
        seg = spec[b[i]: max(b[i] + 1, b[i + 1])]
        out[i] = np.sqrt(np.mean(seg * seg)) if len(seg) else 0.0
    db = 20 * np.log10(np.maximum(out, 1e-9)) + tilt
    return np.clip((db - DB_FLOOR) / DB_RANGE, 0.0, 1.0)


def bands(n: int):
    """Niveis atuais (array 0..1) ou None se nao der pra capturar. Silencio = zeros."""
    with _lock:
        _ensure()
        if _state["stream"] is None:
            return None
        if time.time() - _state["last_data"] > SILENCE_S:
            return np.zeros(n, dtype=np.float32)
        samples, rate = _buf.copy(), _state["rate"]
    return bands_from(samples, n, rate)


def status() -> dict:
    return {"device": _state["dev"], "running": _state["stream"] is not None, "error": _state["error"]}
