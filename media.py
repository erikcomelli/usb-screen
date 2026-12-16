"""
"Tocando agora": le a midia que o Windows esta controlando (Spotify, YouTube no navegador, players...)
pelos controles de midia do sistema (GlobalSystemMediaTransportControls). Nao precisa de login em nada.

Media.get() devolve o ultimo estado (dict) ou None se nada estiver tocando. A leitura roda numa thread
propria (1x por segundo) e so comeca quando alguem pede; para sozinha se ninguem pedir por 30 s.
"""
import asyncio
import io
import threading
import time

POLL_S = 1.0
IDLE_STOP_S = 30.0
COVER_RETRY_S = 2.0  # midia sem capa: busca de novo (a miniatura do navegador chega depois do titulo)

_APP_NAMES = (("vivaldi", "Vivaldi"), ("spotify", "Spotify"), ("msedge", "Edge"), ("chrome", "Chrome"), ("firefox", "Firefox"),
              ("opera", "Opera"), ("brave", "Brave"), ("vlc", "VLC"), ("zunemusic", "Media Player"),
              ("microsoft.media", "Media Player"), ("deezer", "Deezer"), ("tidal", "TIDAL"), ("youtube", "YouTube"),
              ("applemusic", "Apple Music"), ("itunes", "iTunes"), ("foobar", "foobar2000"), ("aimp", "AIMP"))


def app_name(aumid: str) -> str:
    a = (aumid or "").lower()
    for key, name in _APP_NAMES:
        if key in a:
            return name
    a = (aumid or "").split("!")[0].split("\\")[-1]
    return a[:-4] if a.lower().endswith(".exe") else a


_BROWSERS = {"Edge", "Chrome", "Firefox", "Opera", "Brave", "Vivaldi"}
# sites conhecidos, achados no titulo da aba (mais especificos primeiro)
_SITES = ("YouTube Music", "YouTube", "Deezer", "Spotify", "SoundCloud", "Apple Music", "Amazon Music", "TIDAL",
          "Twitch", "Instagram", "TikTok", "Facebook", "Netflix", "Prime Video", "Disney+", "Globoplay", "Vimeo",
          "Kick", "Bandcamp", "Mixcloud", "Audiomack", "Napster", "Pandora", "Crunchyroll", "Rumble")


def _norm(t: str) -> str:
    return " ".join((t or "").casefold().split())


def site_of(title: str, browser: str):
    """Navegador nao conta de qual site vem o som; o titulo da janela (aba ativa) conta: "Video - YouTube - Brave".
    Procura uma janela do navegador cujo titulo contenha o titulo da midia e um site conhecido. None se nao achar
    (aba do som em segundo plano, ou site fora da lista): ai fica o nome do navegador."""
    if not title or browser not in _BROWSERS:
        return None
    try:
        import win32gui
    except ImportError:
        return None
    want = _norm(title)[:40]
    wins = []
    win32gui.EnumWindows(lambda h, _: wins.append(win32gui.GetWindowText(h)) if win32gui.IsWindowVisible(h) else None, None)
    for wt in wins:
        n = _norm(wt)
        if not wt or want not in n or browser.casefold() not in n:
            continue
        rest = n[n.find(want) + len(want):]  # o site vem depois do titulo do video/musica
        for site in _SITES:
            if site.casefold() in rest:
                return site
    return None


class Media:
    def __init__(self):
        self._state = None
        self._lock = threading.Lock()
        self._thread = None
        self._last_req = 0.0
        self._cover_key = None
        self._cover = None
        self._cover_t = 0.0  # hora da ultima busca de capa
        self._site = {}  # (app, titulo) -> site achado (a aba pode sair de foco depois)
        self.error = ""

    def get(self):
        self._last_req = time.time()
        if not (self._thread and self._thread.is_alive()):
            self._thread = threading.Thread(target=self._run, name="media", daemon=True)
            self._thread.start()
        with self._lock:
            return self._state

    # ---- thread ----------------------------------------------------------------
    def _run(self):
        try:
            asyncio.run(self._loop())
        except Exception as e:  # winrt ausente ou erro do Windows: o widget mostra "nada tocando"
            self.error = repr(e)
            with self._lock:
                self._state = None

    async def _loop(self):
        from winrt.windows.media.control import GlobalSystemMediaTransportControlsSessionManager as M
        mgr = await M.request_async()
        while time.time() - self._last_req < IDLE_STOP_S:
            try:
                st = await self._read(mgr)
            except Exception as e:
                self.error = repr(e)
                st = None
            with self._lock:
                self._state = st
            await asyncio.sleep(POLL_S)
        with self._lock:
            self._state = None

    async def _read(self, mgr):
        """Escolhe a sessao: a que esta tocando (a "atual" do Windows primeiro); senao a atual pausada.
        Sessoes sem titulo (ex.: um programa que so registrou o controle de midia) sao ignoradas."""
        cur = mgr.get_current_session()
        cand = ([cur] if cur is not None else []) + [x for x in mgr.get_sessions()
                                                     if cur is None or x.source_app_user_model_id != cur.source_app_user_model_id]
        best = None
        for s in cand:
            p = await s.try_get_media_properties_async()
            if p is None or not (p.title or p.artist):
                continue
            info = s.get_playback_info()
            status = int(info.playback_status) if info is not None else 0  # 4 = tocando, 5 = pausado
            if status == 4:
                best = (s, p, status)
                break
            if best is None:
                best = (s, p, status)
        if best is None:
            return None
        s, p, status = best
        tl = s.get_timeline_properties()
        pos = dur = None
        if tl is not None:
            try:
                dur = tl.end_time.total_seconds() - tl.start_time.total_seconds()
                pos = tl.position.total_seconds()
                if status == 4:  # a posicao do Windows so atualiza de tempos em tempos: estima o andamento
                    pos += max(0.0, time.time() - tl.last_updated_time.timestamp())
                pos = max(0.0, min(pos, dur)) if dur and dur > 0 else None
            except Exception:
                pos = dur = None
        key = (s.source_app_user_model_id, p.title, p.artist, p.album_title)
        # o navegador publica o titulo antes da miniatura: sem capa, tenta de novo a cada COVER_RETRY_S
        now = time.time()
        if key != self._cover_key or (self._cover is None and now - self._cover_t >= COVER_RETRY_S):
            self._cover_key, self._cover, self._cover_t = key, await self._thumb(p), now
        app = app_name(s.source_app_user_model_id)
        skey = (app, p.title)
        if skey not in self._site or self._site[skey] is None:
            if len(self._site) > 50:
                self._site = {}
            try:
                self._site[skey] = site_of(p.title, app)
            except Exception:
                self._site[skey] = None
        return {"title": p.title or "", "artist": p.artist or p.album_artist or "", "album": p.album_title or "",
                "app": self._site[skey] or app, "browser": app if app in _BROWSERS else "", "playing": status == 4, "paused": status == 5,
                "position": pos, "duration": dur if dur and dur > 0 else None, "cover": self._cover,
                "t": time.time()}  # hora da leitura: o widget estima a posicao atual a partir dela

    @staticmethod
    async def _thumb(p):
        """Capa do album/video como PIL.Image (ou None)."""
        if p.thumbnail is None:
            return None
        try:
            from PIL import Image
            from winrt.windows.storage.streams import Buffer, InputStreamOptions
            stream = await p.thumbnail.open_read_async()
            size = int(stream.size)
            if size <= 0 or size > 8 * 1024 * 1024:
                return None
            buf = Buffer(size)
            await stream.read_async(buf, size, InputStreamOptions.READ_AHEAD)
            raw = bytes(memoryview(buf))[:buf.length]
            return Image.open(io.BytesIO(raw)).convert("RGB")
        except Exception:
            return None


_media = None


def get():
    global _media
    if _media is None:
        _media = Media()
    return _media.get()
