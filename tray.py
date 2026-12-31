"""
Icone do USB Screen na bandeja do Windows (roda junto com o dashboard).

Menu: trocar o layout da tela, escolher o layout ao jogar, ligar/desligar "Tocando agora" e o aviso de
chuva, apagar/acender a tela, abrir o editor, abrir o painel e sair.
Tudo grava nos mesmos lugares que o editor (layouts/active.txt e config/settings.json), entao os dois
ficam sempre de acordo.
"""
import subprocess
import threading

import layout as L
import support
import themes
from appdirs import resource, self_cmd

TXT = {
    "layout":     {"pt": "Layout na tela", "en": "Layout on screen", "es": "Diseño en pantalla", "zh": "屏幕布局"},
    "game":       {"pt": "Ao jogar", "en": "While gaming", "es": "Al jugar", "zh": "游戏时"},
    "no_game":    {"pt": "Sem layout de jogo", "en": "No game layout", "es": "Sin diseño de juego", "zh": "无游戏布局"},
    "music":      {"pt": "Ao ouvir música", "en": "While playing music", "es": "Al escuchar música", "zh": "播放音乐时"},
    "no_music":   {"pt": "Sem layout de música", "en": "No music layout", "es": "Sin diseño de música", "zh": "无音乐布局"},
    "theme":      {"pt": "Tema de cores", "en": "Color theme", "es": "Tema de colores", "zh": "配色主题"},
    "media":      {"pt": "Tocando agora", "en": "Now playing", "es": "Reproduciendo", "zh": "正在播放"},
    "rain":       {"pt": "Aviso de chuva chegando", "en": "Rain coming alert", "es": "Aviso de lluvia", "zh": "降雨提醒"},
    "off":        {"pt": "Apagar a tela", "en": "Turn screen off", "es": "Apagar la pantalla", "zh": "关闭屏幕"},
    "support":    {"pt": "☕ Apoiar o projeto", "en": "☕ Support the project", "es": "☕ Apoyar el proyecto", "zh": "☕ 支持本项目"},
    "about":      {"pt": "Sobre o USB Screen", "en": "About USB Screen", "es": "Acerca de USB Screen", "zh": "关于 USB Screen"},
    "editor":     {"pt": "Abrir o editor", "en": "Open the editor", "es": "Abrir el editor", "zh": "打开编辑器"},
    "panel":      {"pt": "Painel do USB Screen", "en": "USB Screen panel", "es": "Panel de USB Screen", "zh": "USB Screen 面板"},
    "hang":       {"pt": "A tela não respondeu. Desplugue o cabo do PC por 10 segundos e plugue de novo.",
                   "en": "The screen did not respond. Unplug the cable from the PC for 10 seconds and plug it back in.",
                   "es": "La pantalla no respondió. Desconecta el cable del PC 10 segundos y vuelve a conectarlo.",
                   "zh": "屏幕没有响应。请将数据线从电脑上拔下 10 秒后重新插入。"},
    "quit":       {"pt": "Sair (desliga a tela)", "en": "Quit (turns the screen off)", "es": "Salir (apaga la pantalla)", "zh": "退出（关闭屏幕）"},
}


def t(key):
    return TXT[key].get(L.language(), TXT[key]["pt"])


class Tray:
    def __init__(self, control: dict, on_quit):
        """control: dict compartilhado com o loop da tela ({"screen_off": bool}); on_quit: encerra o dashboard."""
        self.control = control
        self.on_quit = on_quit
        self.icon = None

    # ---- acoes ----------------------------------------------------------------
    @staticmethod
    def _layouts():
        out = []
        for n in L.list_layouts():
            try:
                cat = L.load(n).get("category", "")
            except Exception:
                cat = ""
            out.append((n, cat))
        return out

    def _set_active(self, name):
        L.set_active(name)

    def _set_game(self, name):
        L.save_settings({"game": {"layout": name}})

    def _set_music(self, name):
        L.save_settings({"music": {"layout": name}})


    def _toggle_feature(self, key):
        cur = L.load_settings()["features"].get(key, True)
        L.save_settings({"features": {key: not cur}})

    def _toggle_off(self):
        self.control["screen_off"] = not self.control.get("screen_off")

    @staticmethod
    def _launch(*args):
        # quem recebeu o clique na bandeja pode trazer janela pra frente; repassa essa permissao pro
        # processo que abre/foca o editor (senao o Windows so pisca o icone na barra de tarefas)
        try:
            import ctypes
            ctypes.windll.user32.AllowSetForegroundWindow(-1)  # ASFW_ANY
        except Exception:
            pass
        subprocess.Popen(self_cmd(*args), creationflags=0x08000000)  # CREATE_NO_WINDOW

    def _app(self, page=""):
        """Editor: se a janela ja estiver aberta, a PROPRIA bandeja a traz pra frente (foi ela que recebeu o
        clique, entao o Windows deixa trocar o foco; um processo novo pra isso era barrado). Senao, abre."""
        # roda fora da thread do icone: se algo travar, o menu da bandeja continua respondendo
        threading.Thread(target=self._app_worker, args=(page,), daemon=True).start()

    def _app_worker(self, page):
        try:
            import appctl
            wins = appctl.editor_windows()
            if wins and appctl.server_up():
                appctl.ask_page(page)
                appctl.bring_to_front(wins[0])
                return
        except Exception:
            pass
        self._launch("app", *(("--page", page) if page else ()))

    def notify(self, key):
        """Notificacao do Windows com um dos textos daqui."""
        try:
            if self.icon:
                self.icon.notify(t(key), "USB Screen")
        except Exception as e:
            print("notificacao indisponivel:", e)

    def _quit(self):
        self.on_quit()
        if self.icon:
            self.icon.stop()

    # ---- menu -----------------------------------------------------------------
    def _menu(self):
        import pystray
        from pystray import MenuItem as Item, Menu

        def layout_items():
            act = L.active_name()
            return [Item(n, (lambda n: lambda: self._set_active(n))(n), checked=(lambda n: lambda _: L.active_name() == n)(n),
                         radio=True) for n, cat in self._layouts() if not cat] or [Item("—", None, enabled=False)]

        def game_items():
            g = lambda: L.load_settings()["game"]["layout"]
            items = [Item(t("no_game"), lambda: self._set_game(""), checked=lambda _: not g(), radio=True), Menu.SEPARATOR]
            items += [Item(n, (lambda n: lambda: self._set_game(n))(n), checked=(lambda n: lambda _: g() == n)(n), radio=True)
                      for n, cat in self._layouts() if cat == "game"]
            return items

        def music_items():
            g = lambda: L.load_settings()["music"]["layout"]
            items = [Item(t("no_music"), lambda: self._set_music(""), checked=lambda _: not g(), radio=True), Menu.SEPARATOR]
            items += [Item(n, (lambda n: lambda: self._set_music(n))(n), checked=(lambda n: lambda _: g() == n)(n), radio=True)
                      for n, cat in self._layouts() if cat == "music"]
            return items


        def theme_items():
            return [Item(n, (lambda n: lambda: themes.set_active(n))(n), checked=(lambda n: lambda _: themes.active() == n)(n),
                         radio=True) for n in themes.names()]

        feat = lambda k: (lambda _: L.load_settings()["features"].get(k, True))
        return Menu(
            Item(lambda _: t("layout"), Menu(layout_items)),
            Item(lambda _: t("game"), Menu(game_items)),
            Item(lambda _: t("music"), Menu(music_items)),
            Item(lambda _: t("theme"), Menu(theme_items)),
            Menu.SEPARATOR,
            Item(lambda _: t("media"), lambda: self._toggle_feature("media"), checked=feat("media")),
            Item(lambda _: t("rain"), lambda: self._toggle_feature("rain_alert"), checked=feat("rain_alert")),
            Item(lambda _: t("off"), self._toggle_off, checked=lambda _: bool(self.control.get("screen_off"))),
            Menu.SEPARATOR,
            Item(lambda _: t("editor"), lambda: self._app(), default=True),  # duplo clique no icone abre o editor
            Item(lambda _: t("panel"), lambda: self._launch()),
            Item(lambda _: t("support"), lambda: self._app("support"), visible=support.ENABLED),
            Item(lambda _: t("about"), lambda: self._app("about")),
            Menu.SEPARATOR,
            Item(lambda _: t("quit"), self._quit),
        )

    def start(self):
        try:
            import pystray
            from PIL import Image
        except ImportError:
            return None
        img = Image.open(resource("usbscreen.ico"))
        self.icon = pystray.Icon("USBScreen", img, "USB Screen", self._menu())
        threading.Thread(target=self.icon.run, name="tray", daemon=True).start()
        return self.icon
