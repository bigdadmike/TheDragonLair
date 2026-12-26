"""0.8.2: rest the pointer on any button and a small note says what it does (Michael, 12-22 22:11).

describe(...) finds the words in grindline_tips082.json; step() is called once a frame and shows the note a third of a second after
the pointer comes to rest on a button. Words only: a note never takes a click and never changes what a button does.
"""
import json
import os
import re
import textwrap
import time

HERE = os.path.dirname(os.path.abspath(__file__))
WAIT = 0.32
_ST = {"doc": None, "over": None, "since": 0.0, "root": None, "tex": {}, "shown": None, "off": False}
_G = {}


def doc():
    if _ST["doc"] is None:
        with open(os.path.join(HERE, "grindline_tips082.json"), encoding="utf-8") as f:
            _ST["doc"] = json.load(f)
    return _ST["doc"]


def _norm(s):
    return re.sub(r"\s+", " ", re.sub(r"\[[^\]]*\]|[!?.]+$", "", str(s or "").replace("\n", " "))).strip().lower()


def _words_for(text):
    """One line that explains a game word on the button, so nobody has to know it already."""
    for w, say in doc()["words"]:
        if re.search(r"\b" + w + r"\b", str(text or ""), re.I):
            return say
    return ""


ENTER_IS_YES = ("commute_roll", "city_event", "heart_rename_confirm", "heart_rename_input", "favor_result", "project_done", "cc_name")


def for_menu(mid, key, option=None, disabled=False, why=""):
    """(title, words) for a button of a window: what it does, then the numbers of this choice, then a game word explained."""
    d, key, o = doc()["menu"], str(key), option or {}
    got = d.get("%s:%s" % (mid, key))
    if got is None and (key not in ("", "close", "back") or mid in ENTER_IS_YES):
        stars = sorted((k for k in d if k.startswith(mid + ":") and k.endswith("*") and key.startswith(k[len(mid) + 1:-1])), key=len)
        got = d[stars[-1]] if stars else None
    if got is None:
        got = doc()["key"].get(key)
    if key == "" and str(o.get("label") or o.get("button_label") or "").strip().lower() == "back":
        got = doc()["key"]["back"]
    label = re.split(r"  ?\u00b7  ?|: | \(", str(o.get("button_label") or o.get("label") or o.get("name") or ""))[0].strip()
    label = re.sub(r"\s*\[[^\]]*\]", "", label)
    if got is None:
        got = [label or "Choose this", "Picks this answer."]
    title, words = got
    if key in ("", "close", "n", "b") and label:
        title = label
    parts = [words]
    eff = o.get("effect") or o.get("what") or ""
    eff = "" if isinstance(eff, dict) else str(eff).replace("\n", ", ")
    if disabled:
        parts.append("Not now: " + (str(why or o.get("disabled_reason") or "").strip().rstrip(".") or "you can't do this yet") + ".")
    more = _words_for(eff + " " + str(o.get("button_label") or ""))
    if more and key not in ("", "close"):
        parts.append(more)
    return title, "\n".join(p for p in parts if p)


def for_page(token):
    t = str(token)
    d = doc()["page"]
    return tuple(d.get(t) or d.get(t.partition(":")[0]) or d["pick"])


def for_label(text):
    t = _norm(text)
    if not t:
        return None
    d = doc()
    if t in d["label"]:
        return tuple(d["label"][t])
    for a, say in d["starts"]:
        if t.startswith(a):
            return tuple(say)
    return None


def for_call(fn):
    """By the function a button runs, with its first argument where that matters."""
    args = tuple(getattr(fn, "args", ()) or ())
    f = getattr(fn, "func", fn)
    n = getattr(f, "__name__", "")
    d = doc()["call"]
    if args and "%s:%s" % (n, args[0]) in d:
        return tuple(d["%s:%s" % (n, args[0])])
    return tuple(d[n]) if n in d else None


def for_tag(tag, **kw):
    a, b = doc()["tag"][tag]
    return a.format(**kw), b.format(**kw)


def _label_near(e):
    """The words that stand on the button: its own text, a Text child, or a Text of the same window whose place is on it."""
    try:
        if getattr(e, "text", ""):
            return e.text
        T = _G["Text"]
        for c in e.children:
            if isinstance(c, T) and c.text:
                return c.text
        wx, wy = e.world_position.x, e.world_position.y
        hw, hh = abs(e.world_scale_x) * .5, abs(e.world_scale_y) * .5
        best = None
        for c in e.parent.children:
            if isinstance(c, T) and c.enabled and c.text:
                dx, dy = c.world_position.x - wx, c.world_position.y - wy
                if abs(dx) <= hw and abs(dy) <= hh and (best is None or abs(dx) + abs(dy) < best[0]):
                    best = (abs(dx) + abs(dy), c.text)
        return best[1] if best else ""
    except Exception:
        return ""


def describe(e):
    """(title, words) for a button, or None where there is nothing to say (the dim cloth behind a window)."""
    t = getattr(e, "tip082", None)
    if callable(t):
        t = t()
    if t == "":
        return None
    if t:
        return tuple(t) if not isinstance(t, str) else for_label(t) or (t, "")
    if min(abs(e.scale_x), abs(e.scale_y)) > 0.95:                       # the dim cloth: a click on it closes the window
        return None
    lab = _label_near(e)
    got = for_label(lab) or for_call(getattr(e, "on_click", None))
    if got:
        return got
    lab = re.sub(r"\s*\[[^\]]*\]", "", re.sub(r"<[^>]*>", "", str(lab or ""))).replace("\n", " ").strip()
    if not lab:
        return None
    a, _, b = lab.partition(" \u00b7 ")
    more = _words_for(b)
    return a[:44], (b + ("\n" + more if more else "")) if b else "Click to choose this."


# ---------------------------------------------------------------------------------------------------- the note
def paint(title, words):
    from PIL import Image, ImageDraw, ImageFont
    f1 = ImageFont.truetype(os.path.join(HERE, "fonts", "Nunito-ExtraBold.ttf"), 27)
    f2 = ImageFont.truetype(os.path.join(HERE, "fonts", "Nunito-SemiBold.ttf"), 24)
    d = ImageDraw.Draw(Image.new("RGB", (8, 8)))
    room, lines = 430, []
    for para in str(words).split("\n"):
        cur = ""
        for w in para.split():
            t = (cur + " " + w).strip()
            if cur and d.textlength(t, font=f2) > room:
                lines.append(cur)
                cur = w
            else:
                cur = t
        lines.append(cur)
        lines.append(None)
    lines = lines[:-1] if words else []
    tl = textwrap.wrap(str(title), 30)[:2]
    wide = max([d.textlength(t, font=f1) for t in tl] + [d.textlength(x, font=f2) for x in lines if x] + [120])
    w = int(wide) + 44
    h = 26 + 33 * len(tl) + sum(29 if x is not None else 9 for x in lines) + (6 if lines else 0)
    im = Image.new("RGBA", (w + 8, h + 10), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((4, 8, w + 5, h + 8), 18, fill=(40, 26, 20, 90))
    d.rounded_rectangle((1, 1, w, h), 18, fill=(92, 62, 42, 255))
    d.rounded_rectangle((4, 4, w - 3, h - 3), 15, fill=(255, 251, 240, 255), outline=(224, 184, 108, 255), width=2)
    y = 11
    for t in tl:
        d.text((22, y), t, font=f1, fill=(128, 78, 14))
        y += 33
    y += 3
    for x in lines:
        if x is None:
            y += 9
            continue
        d.text((22, y), x, font=f2, fill=(52, 36, 32))
        y += 29
    return im


def _rect(what):
    """(bottom, top) of the button on the screen, so that its note stands beside it and never on its words."""
    e = _G["mouse"].hovered_entity
    ui = _G["camera"].ui
    y, h = (e.world_position.y - ui.world_position.y) / ui.world_scale_y, abs(e.world_scale_y / ui.world_scale_y)
    if isinstance(what, tuple):                                      # a place on a painted page
        win = e.parent
        q = next((q for q in reversed(win.hits) if q[4] == win._tok()), None)
        if q is not None:
            return y + (0.5 - q[3] / 1110.0) * h, y + (0.5 - q[1] / 1110.0) * h
    return y - h / 2, y + h / 2


def _hide():
    if _ST["root"] is not None and _ST["root"].enabled:
        _ST["root"].enabled = False
    _ST["shown"] = None


def _what():
    """(a name for the thing under the pointer, its words) or (None, None)."""
    mouse = _G["mouse"]
    e = mouse.hovered_entity
    if e is None or e.isEmpty() or not getattr(e, "enabled", False) or e not in _G["scene"].entities or e.isHidden():
        return None, None
    if (_G.get("LATEST_STATE") or {}).get("waiting_modal"):          # 0.8.3: a window is open: the dim top bar behind it does nothing, so it says nothing
        T = __import__("sys").modules.get("grindline_ui0717_table")
        if T is not None and any(v.get("ent") is e for v in (T._ST.get("seg") or {}).values()):
            return None, None
    p = e.parent                                                    # a window that closed under the pointer takes its note along
    while p is not None and hasattr(p, "enabled"):
        if not p.enabled:
            return None, None
        p = getattr(p, "parent", None)
    win = e.parent
    if type(win).__name__ == "PageWindow" and e is getattr(win, "sheet", None):          # a painted page: the button is a place on it
        tok = win._tok()
        if tok is None:
            return None, None
        say = getattr(win.page, "tip", None)
        return (id(win), tok), (say(tok) if callable(say) else None) or for_page(tok)
    if not isinstance(e, _G["Button"]) or not callable(getattr(e, "on_click", None)):
        return None, None
    return id(e), e


def step():
    if _ST["off"]:
        return
    try:
        key, what = _what()
        mouse = _G["mouse"]
        now = time.time()
        if key != _ST["over"]:
            _ST["over"], _ST["since"] = key, now
            try:
                lo, hi = _rect(what) if key is not None else (0, 0)
                _ST["rect"], _ST["wait"] = (lo, hi), WAIT * (2.2 if hi - lo > 0.12 else 1.0)       # a big card explains itself first
            except Exception:
                _ST["rect"], _ST["wait"] = None, WAIT
            _hide()
            return
        if key is None or mouse.left or _ST["shown"] == key or now - _ST["since"] < _ST.get("wait", WAIT):
            if mouse.left:
                _hide()
                _ST["since"] = now + 0.6                                   # a click: stay out of the way for a moment
            return
        got = what if isinstance(what, tuple) else describe(what)
        if not got:
            _ST["shown"] = key
            return
        show(got[0], got[1], float(mouse.x), float(mouse.y), _ST.get("rect"))
        _ST["shown"] = key
    except Exception as exc:
        _ST["off"] = True
        print("[tips082] off:", repr(exc))


def show(title, words, x, y, rect=None):
    from ursina import Entity, Texture, camera, color
    if _ST["root"] is None or not _ST["root"]:
        _ST["root"] = Entity(parent=camera.ui, model="quad", color=color.white, unlit=True, z=-3.6)
        _ST["root"].setBin("gui-popup", 90)
        _ST["root"].setDepthTest(False)
    k = (title, words)
    if k not in _ST["tex"]:
        if len(_ST["tex"]) > 80:
            _ST["tex"].clear()
        im = paint(title, words)
        _ST["tex"][k] = (Texture(im), im.width / 1080.0, im.height / 1080.0)
    tx, w, h = _ST["tex"][k]
    e = _ST["root"]
    half = float(camera.aspect_ratio) * .5
    px = x + 0.020 + w / 2
    if px + w / 2 > half - 0.008:
        px = x - 0.014 - w / 2
    lo, hi = rect if rect and rect[1] - rect[0] < 0.60 else (y - 0.022, y + 0.016)
    py = lo - 0.008 - h / 2
    if py - h / 2 < -0.492:
        py = hi + 0.008 + h / 2
    px = max(-half + 0.008 + w / 2, min(half - 0.008 - w / 2, px))
    py = max(-0.492 + h / 2, min(0.492 - h / 2, py))
    e.texture, e.scale, e.position, e.enabled = tx, (w, h), (px, py, -3.6), True


def install(g):
    global _G
    _G = g
    doc()
    from ursina import Button, Text, camera, mouse, scene
    g.setdefault("Button", Button)
    g.setdefault("Text", Text)
    g.setdefault("mouse", mouse)
    g.setdefault("scene", scene)
    g.setdefault("camera", camera)
