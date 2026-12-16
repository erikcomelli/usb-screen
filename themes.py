"""
Temas de cor da USB Screen: um tema ativo vale pra todos os layouts e modos (padrao, jogo, musica...).

Um widget pode usar cor fixa ("#rrggbb", como sempre) OU uma cor do tema ("@accent", "@card"...). Na hora de
desenhar, resolve() troca "@papel" pela cor do tema. Layout sem nenhum "@" nao muda nada com o tema.
Layout pode fixar um tema proprio ("theme": "red") em vez de seguir o global ("theme": "").

config/themes.json = {"active": "blue", "custom": {"meu tema": {papel: "#rrggbb", ...}}}
Os temas que vem com o programa (BUILTIN) nao sao editaveis; da pra duplicar e editar a copia.
"""
import copy
import json
import os
import re

import layout as L

# papel -> rotulo (o editor mostra nessa ordem)
ROLES = [("bg", "Fundo"), ("card", "Card"), ("accent", "Destaque"), ("text", "Texto"),
         ("sub", "Texto secundário"), ("track", "Trilho"), ("accent2", "Destaque 2")]
ROLE_KEYS = [k for k, _ in ROLES]
_HEX = re.compile(r"^#[0-9a-fA-F]{6}$")


def _t(bg, card, accent, text, sub, track, accent2, al=None):
    """Tema + cores "parecidas" usadas nos layouts antigos (so pra converter layout pra cores do tema)."""
    return {"colors": dict(bg=bg, card=card, accent=accent, text=text, sub=sub, track=track, accent2=accent2),
            "aliases": al or {}}


# 8 paletas dos layouts de jogo/musica + as dos cartoes (ocean, forest, neon, sunset, mono)
BUILTIN = {
    "blue":     _t("#05080d", "#0f1724", "#4fc3f7", "#ffffff", "#6f84a3", "#2e3540", "#4fc3f7"),
    "dark":     _t("#08090c", "#13151b", "#8a93a8", "#ffffff", "#7e8494", "#323339", "#7e8494"),
    "graphite": _t("#0a0a0b", "#161618", "#c9c9d1", "#ffffff", "#8a8a92", "#343436", "#9a9aa4"),
    "green":    _t("#060a07", "#101a13", "#6fdc8c", "#f2fff5", "#7a9a83", "#2d3830", "#6fdc8c"),
    "red":      _t("#0a0607", "#1a1012", "#ff4f6d", "#ffffff", "#a08288", "#382f31", "#ff4f6d"),
    "amber":    _t("#0c0b09", "#1c1915", "#ffb000", "#ffc340", "#9c7a3c", "#3a2f1b", "#ffb000"),
    "classic":  _t("#07090f", "#111624", "#7cff6b", "#ffffff", "#7c86a3", "#303440", "#b48cff"),
    "light":    _t("#e9ebf0", "#ffffff", "#3b6fe0", "#1b1d24", "#6b7080", "#e1e2e3", "#3b6fe0"),
    "ocean":    _t("#04111c", "#081a28", "#4fc3f7", "#ffffff", "#7aa6c2", "#0b2233", "#e6f4ff",
                   al={"text": ["#e6f4ff", "#ebebeb"], "sub": ["#6f93ad"]}),
    "forest":   _t("#07120b", "#0c1b12", "#6fdc8c", "#f2fff5", "#86a892", "#102318", "#eaf7ee",
                   al={"text": ["#eaf7ee", "#ebebeb", "#ffffff"], "track": ["#1d3a28"]}),
    "neon":     _t("#000000", "#08080f", "#00f0ff", "#ffffff", "#8a8aa8", "#0b0b14", "#ff2bd6",
                   al={"text": ["#ebebeb"], "sub": ["#7c7ca0"]}),
    "sunset":   _t("#140a12", "#1d0f18", "#ff8a4c", "#fff4ea", "#b59aa0", "#26131f", "#ff5c8a",
                   al={"text": ["#ffe9d6", "#ebebeb"], "sub": ["#b08a92"]}),
    "mono":     _t("#030303", "#171616", "#a0a0b0", "#ffffff", "#8a8a92", "#2a2a2c", "#c9c9d1",
                   al={"text": ["#ebebeb"]}),
}
DEFAULT_THEME = "blue"


def _file():
    return os.path.join(L.CONFIG_DIR, "themes.json")


_cache = {"mtime": None, "data": None}


def _load():
    try:
        mt = os.path.getmtime(_file())
    except OSError:
        mt = None
    if _cache["data"] is not None and _cache["mtime"] == mt:
        return _cache["data"]
    data = {"active": DEFAULT_THEME, "custom": {}}
    if mt is not None:
        try:
            with open(_file(), encoding="utf-8") as f:
                raw = json.load(f)
            for n, cols in (raw.get("custom") or {}).items():
                if isinstance(n, str) and n.strip() and n not in BUILTIN and isinstance(cols, dict):
                    data["custom"][n] = _clean(cols)
            if isinstance(raw.get("active"), str):
                data["active"] = raw["active"]
        except (OSError, ValueError, AttributeError):
            pass
    if data["active"] not in BUILTIN and data["active"] not in data["custom"]:
        data["active"] = DEFAULT_THEME
    _cache.update(mtime=mt, data=data)
    return data


def _save(data):
    os.makedirs(L.CONFIG_DIR, exist_ok=True)
    tmp = _file() + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump({"active": data["active"], "custom": data["custom"]}, f, indent=2, ensure_ascii=False)
    os.replace(tmp, _file())
    _cache["data"] = None


def _clean(cols: dict) -> dict:
    base = BUILTIN[DEFAULT_THEME]["colors"]
    return {k: (cols[k].lower() if isinstance(cols.get(k), str) and _HEX.match(cols[k]) else base[k]) for k in ROLE_KEYS}


def stamp():
    """Muda quando o tema ativo ou um tema personalizado muda (o dashboard recarrega o layout)."""
    try:
        return os.path.getmtime(_file())
    except OSError:
        return None


def active() -> str:
    return _load()["active"]


def names():
    return list(BUILTIN) + sorted(_load()["custom"])


def colors(name: str = None) -> dict:
    d = _load()
    name = name or d["active"]
    if name in d["custom"]:
        return dict(d["custom"][name])
    return dict((BUILTIN.get(name) or BUILTIN[DEFAULT_THEME])["colors"])


def listing():
    d = _load()
    return {"active": d["active"], "roles": ROLES,
            "themes": [{"name": n, "builtin": True, "colors": dict(t["colors"])} for n, t in BUILTIN.items()]
                      + [{"name": n, "builtin": False, "colors": dict(c)} for n, c in sorted(d["custom"].items())]}


def set_active(name: str):
    d = _load()
    if name not in BUILTIN and name not in d["custom"]:
        raise KeyError(name)
    d = copy.deepcopy(d)
    d["active"] = name
    _save(d)


def save_custom(name: str, cols: dict, old: str = None):
    """Cria/edita um tema personalizado (old = nome anterior, pra renomear)."""
    name = (name or "").strip()[:40]
    if not name or name in BUILTIN:
        raise ValueError("nome vazio ou de um tema que vem com o programa")
    d = copy.deepcopy(_load())
    if not old and name in d["custom"]:
        raise ValueError("ja existe um tema com esse nome")
    if old and old != name:
        if name in d["custom"]:
            raise ValueError("ja existe um tema com esse nome")
        d["custom"].pop(old, None)
        if d["active"] == old:
            d["active"] = name
        _rename_in_layouts(old, name)
    d["custom"][name] = _clean(cols)
    _save(d)
    return name


def delete_custom(name: str):
    d = copy.deepcopy(_load())
    if name not in d["custom"]:
        raise KeyError(name)
    del d["custom"][name]
    if d["active"] == name:
        d["active"] = DEFAULT_THEME
    _save(d)
    _rename_in_layouts(name, "")  # layouts que fixavam esse tema voltam a seguir o global


def _rename_in_layouts(old, new):
    for n in L.list_layouts():
        try:
            with open(L._path(n), encoding="utf-8") as f:
                raw = json.load(f)
        except (OSError, ValueError):
            continue
        if raw.get("theme") == old:
            raw["theme"] = new
            L.save(n, raw)


def uses_theme(lay: dict) -> bool:
    """True se o layout tem alguma cor do tema ("@papel"): muda junto quando troca o tema."""
    def is_role(v):
        return isinstance(v, str) and v.startswith("@") and v[1:] in ROLE_KEYS
    return is_role(lay.get("background")) or any(is_role(v) for w in lay.get("widgets", []) for v in w.values())


def resolve(lay: dict, cols: dict = None) -> dict:
    """Copia do layout com "@papel" trocado pelas cores do tema (o do layout, se fixado, senao o global).
    cols: forca essas cores (previa do editor de temas, antes de salvar)."""
    cols = _clean(cols) if cols else colors(lay.get("theme") or None)
    out = copy.deepcopy(lay)

    def fix(v):
        if isinstance(v, str) and v.startswith("@") and v[1:] in cols:
            return cols[v[1:]]
        return v

    out["background"] = fix(out.get("background"))
    for w in out.get("widgets", []):
        for k, v in list(w.items()):
            w[k] = fix(v)
    return out


def convert(lay: dict, theme: str = None):
    """Troca as cores fixas que batem com um tema pelos papeis ("@accent"...). Sem theme: usa o tema que mais
    combina com as cores do layout. Cores que nao batem continuam fixas. Devolve (layout, tema, trocadas, fixas)."""
    def table(name):
        t = BUILTIN.get(name)
        cols = colors(name)
        m = {}
        for k in ("bg", "card", "track", "sub", "accent2", "text", "accent"):  # ultimo ganha em cor repetida
            m[cols[k].lower()] = k
        m.setdefault("#ebebeb", "text")  # texto padrao dos widgets (renderer)
        for k, extra in ((t or {}).get("aliases") or {}).items():
            for c in extra:
                m.setdefault(c.lower(), k)
        return m

    used = [v.lower() for w in lay.get("widgets", []) for v in w.values() if isinstance(v, str) and _HEX.match(v)]
    if isinstance(lay.get("background"), str) and _HEX.match(lay["background"]):
        used.append(lay["background"].lower())
    if not theme:
        theme = max(names(), key=lambda n: sum(1 for c in used if c in table(n)))
    m = table(theme)
    out = copy.deepcopy(lay)
    done = kept = 0

    def conv(v):
        nonlocal done, kept
        if isinstance(v, str) and _HEX.match(v):
            r = m.get(v.lower())
            if r:
                done += 1
                return "@" + r
            kept += 1
        return v

    out["background"] = conv(out.get("background"))
    for w in out.get("widgets", []):
        for k, v in list(w.items()):
            if k in ("when_value", "label", "source", "file", "format", "name", "id", "type"):
                continue
            w[k] = conv(v)
    return out, theme, done, kept
