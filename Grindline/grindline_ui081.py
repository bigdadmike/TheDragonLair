"""GRINDLINE 0.8.1 in the window: two to four people at one computer.

The table was drawn for four fixed chairs called "You", "Tanner Vance", "Sloane Mercer" and "Devon Cho". With more than one person the chairs take the
players' own names, and "You" is a second name for the chair of the one who holds the mouse. So every part of the window that asks for "You" keeps
finding the right piece, picture and row, and nothing else had to change. A season for one keeps the old names (Chairs.sitter stays None)."""
import sys

_G = {}
_ST = {"table": None, "sitter": "", "win": None, "old": {}, "back": False}
CHAIRS = ("You", "Tanner Vance", "Sloane Mercer", "Devon Cho")
RGB = {"You": (37, 150, 230), "Tanner Vance": (220, 62, 78), "Sloane Mercer": (132, 68, 224), "Devon Cho": (16, 168, 112)}


def _g(k, d=None):
    return _G.get(k, d)


def _table():
    gp = _g("gp")
    return gp.PLAY.get("table") if gp is not None else None


def _now():
    """The name of the one who holds the mouse, or None (a season for one, or a rival's turn)."""
    if _ST.get("still"):
        return None
    t = _table()
    return t.now.name if t is not None and t.now is not None else None


def _last():
    t = _table()
    me = _g("gp").PLAY.get("me") if t is not None else None
    return getattr(me, "name", None) if t is not None else None


RIVALS = ("Tanner Vance", "Sloane Mercer", "Devon Cho")


class Chairs(dict):
    """A dict by player's name in which "You" also finds the one who holds the mouse."""

    def _k(self, k):
        if k != "You" or dict.__contains__(self, "You"):
            return k
        n = _last()
        if n is not None and dict.__contains__(self, n):
            return n
        # Between two seasons (Continue on a table) nobody sits for a moment, and the board still asks for "You" every frame: any person will do
        return next((x for x in list(dict.keys(self)) if x not in RIVALS), k)

    def __getitem__(self, k):
        return dict.__getitem__(self, self._k(k))

    def get(self, k, d=None):
        return dict.get(self, self._k(k), d)

    def __contains__(self, k):
        return dict.__contains__(self, self._k(k))

    def pop(self, k, *d):
        return dict.pop(self, self._k(k), *d)

    def __setitem__(self, k, v):
        dict.__setitem__(self, self._k(k), v)

    def __iter__(self):
        n = _now()
        return iter(["You" if k == n else k for k in dict.keys(self)])

    def keys(self):
        return list(iter(self))

    def items(self):
        n = _now()
        return [("You" if k == n else k, v) for k, v in dict.items(self)]


# ------------------------------------------------------------------------------------------------ who sits where
def _free(taken=()):
    """The chairs the people take, in order. The rows of the list stay without a gap: with rivals the last ones, without them the next ones down."""
    return [c for c in (("You", "Devon Cho", "Sloane Mercer", "Tanner Vance") if "Tanner Vance" in taken else CHAIRS) if c not in taken]


def plan(table, names):
    """{player's name: chair}. The first person takes your chair, the rivals keep theirs, the others take what is free."""
    out = {n: n for n in names if n in CHAIRS}
    free = _free([c for c in out.values()])
    for s in table.seats:
        out[s.name] = free.pop(0)
    return out


def _stores():
    """Every dict of the window that is kept by chair."""
    u10 = sys.modules.get("grindline_ui0710")
    out = [(_G, "standees"), (_G, "RIVAL_COL"), (_G, "STANDEE_TEX"), (_G, "mm_dots")]
    if u10 is not None:
        out.append((u10._ST, "portrait"))
    return out


def arrange():
    """Called when a season starts or ends: gives the chairs their names, or their old names back."""
    t = _table()
    names = [p.name for p in (_g("SEASON_PLAYERS") or _g("gp").PLAY.get("players") or [])]
    if t is not None and len(names) < len(t.seats):
        return False
    where = plan(t, names) if t is not None else {c: c for c in CHAIRS}
    for box, key in _stores():
        old = _ST["old"].setdefault(key, dict(dict.items(box[key])))
        new = Chairs()
        for n, c in where.items():
            if c in old:
                dict.__setitem__(new, n, old[c])
        box[key] = new
    used = set(where.values())
    for c, st in _ST["old"]["standees"].items():
        st.enabled = c in used
        st.who = next((n for n, w in where.items() if w == c), c)
    for c, dot in _ST["old"]["mm_dots"].items():
        dot.enabled = c in used
    _ST["table"], _ST["where"], _ST["sitter"] = t, where, ""
    u10 = sys.modules.get("grindline_ui0710")
    if u10 is not None:
        _ST["still"] = True                     # while a saved season runs up to its week the mouse goes round many times a second: names only, no "You"
        try:
            u10.apply_standees(force=True)
        finally:
            _ST["still"] = False
    rows = _rows()
    for r in rows:
        r.setdefault("chair081", r["who"])
        if "bg" in r:                                                    # the players' list: a row opens the page of whoever sits there now
            r["bg"].on_click = lambda row=r: _g("open_stat_sheet")(row["who"])
    return True


def _rows():
    u4 = sys.modules.get("grindline_ui074")
    return list((u4._ST["roster"].get("rows") or []) if u4 is not None else []) + list(_g("seat_chip_widgets") or []) + list(_g("ss_seat_tabs") or [])


def _name_rows():
    by = {c: n for n, c in _ST["where"].items()}
    now = _now()
    for r in _rows():
        n = by.get(r["chair081"])
        r["who"] = "(nobody)" if n is None else "You" if n == now or (n == "You") else n
        lab = "" if n is None else n.split()[0]
        for k in ("label", "lbl"):
            if k in r:
                r[k] = lab
        if _ST["table"] is not None and "txt" in r:
            r["txt"].text = ("Stats: " if "rim" in r else "") + lab
            if n is None:
                r["btn"].enabled = r["txt"].enabled = False
                if "rim" in r:
                    r["rim"].enabled = False


def character(name):
    """The figure a person picked, for the piece on the board and the row in the list."""
    t = _table()
    s = next((s for s in t.seats if s.name == name), None) if t is not None else None
    return (s.who.get("character") if s is not None else None)


def _ribbon(name):
    """Whose window this is: a name in the player's colour on the top bar, bright while a window darkens the rest."""
    from PIL import Image, ImageDraw
    from ursina import Entity, Texture, camera, color
    import grindline_skills_screens as K
    import grindline_welcome080_screens as S
    e = _ST.get("ribbon")
    if not name:
        if e is not None:
            e.enabled = False
        return
    if e is None:
        e = _ST["ribbon"] = Entity(parent=camera.ui, model="quad", scale=(0.144, 0.045), z=-2.6, unlit=True)
    rgb = RGB.get(_ST["where"].get(name), (96, 84, 72))
    im = Image.new("RGBA", (384, 120), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((3, 3, 380, 116), 34, fill=(255, 253, 244), outline=K.INK, width=6)
    d.rounded_rectangle((20, 24, 46, 96), 12, fill=rgb)
    S._one(d, 62, 60, name.split()[0], 300, 60, 34)
    e.texture = Texture(im)
    e.color = color.white
    e.position = (float(_g("UI_LEFT", -0.888)) + 0.286, 0.459, -2.6)
    e.enabled = True


def step():
    """Every frame: a new season, or a new person at the mouse."""
    gp = _g("gp")
    t = _table()
    if t is not _ST["table"]:
        if (t is None and _ST["old"]) or t is not None:
            if not arrange():
                return
        else:
            _ST["table"] = t
    if t is None:
        _ribbon(None)
        return
    e, u2 = _ST.get("ribbon"), sys.modules.get("grindline_ui072")
    if e is not None and e.texture is not None:      # Goals and Everyone reach up over the top bar, and the tag lay across their frame
        e.enabled = not (u2 is not None and u2._STATE.get("standings")) and bool(t.all or t.now is not None)
    n = _now() or ("*" if t.all else "-")
    if n != _ST["sitter"]:
        _ST["sitter"] = n
        _name_rows()
        _ribbon("Everybody" if t.all else _now())
    ls = _g("LATEST_STATE")
    if _ST["back"] and ls.get("restore_done") and not ls.get("restoring"):
        _ST["back"] = False
        if t.now is not None and (ls.get("modal_meta") or {}).get("id") != "pass_mouse":
            cover(t.seat(t.now))


# ------------------------------------------------------------------------------------------------ the page between two turns
class PassPage:
    """'Pass the mouse to Sam.' Large, in Sam's colour, with everybody at the table along the bottom. Nothing from a hand."""

    def __init__(self, info):
        self.i = info

    def paint(self, hover=None):
        import grindline_skills_screens as K
        import grindline_welcome080_screens as S
        i = self.i
        s = K._Sheet(i["title"], i["right"], hover)
        d = s.dr
        rgb = tuple(i["rgb"])
        d.rounded_rectangle((48, 150, 700, 940), 26, fill=tuple(int(v + (255 - v) * .72) for v in rgb), outline=K.INK, width=4)
        S.pic(s, i["pic"], (72, 174, 676, 916), fill=tuple(int(v + (255 - v) * .82) for v in rgb), line=None)
        if i["pic"] is None:
            d.text((374, 545), str(i.get("n", "")), font=K._f(360, "ExtraBold"), fill=rgb, anchor="mm")
        S._one(d, 760, 280, i["name"], 1100, 130, 60)
        d.rounded_rectangle((760, 366, 1300, 384), 9, fill=rgb)
        S._para(d, 760, 430, i["line"], 1090, 230, 44, 34, K.INK, "SemiBold")
        y, x = 730, 760
        d.text((x, y - 44), i["row_title"], font=K._f(28), fill=K.MUTE, anchor="lm")
        w = min(270, 1112 // max(1, len(i["all"])) - 12)
        for nm, col, on in i["all"]:
            d.rounded_rectangle((x, y, x + w, y + 110), 18, fill=S.PICK if on else S.WARM, outline=K.INK if on else K.LINE, width=6 if on else 3)
            d.rounded_rectangle((x + 16, y + 16, x + 34, y + 94), 9, fill=tuple(col))
            S._one(d, x + 50, y + 55, nm, w - 64, 36, 24)
            x += w + 12
        s.btn((1310, 990, K.W - 48, 1076), i["button"], "next", primary=True, px=40)
        return s.im, s.hits

    def click(self, tok):
        return "done" if tok == "next" else None

    def answer(self):
        return ""


def _picture(name):
    u10 = sys.modules.get("grindline_ui0710")
    if u10 is None:
        return None
    try:
        f, rgb, lab = u10.seat_picture(name)
        return u10._standee_pil(f, rgb, lab)[0]
    except Exception:
        return None


def _page(s, week, line=None):
    t, where = _table(), _ST.get("where") or {}
    ps = _g("gp").PLAY.get("players") or []
    n = int(((_g("gp").PLAY.get("data") or {}).get("meta") or {}).get("max_weeks") or 24)
    return PassPage({"title": "Pass the mouse", "right": f"Week {week}" + (f" of {n}" if n < 100 else ""), "name": s.name, "rgb": RGB.get(where.get(s.name), (120, 120, 120)), "pic": _picture(s.name),
                     "line": line or f"It's {s.name}'s turn. Everybody else looks away until the mouse comes back.", "button": f"I'm {s.name.split()[0]}",
                     "row_title": "At the table" , "all": [(p.name.split()[0], RGB.get(where.get(p.name), (120, 120, 120)), p.name == s.name) for p in ps]})


def _pass(menu):
    t, inf = _table(), menu["table"]
    if t is not _ST["table"]:
        arrange()
    _g("clear_hand_ui")()
    U = sys.modules["grindline_ui080"]
    U._open(_page(t.seats[inf["i"]], inf["week"]), "pass_mouse", lambda how, pg: _g("ANS_Q").put(""))
    _solid(U._ST["win"])


def _pass_new(menu):
    """Before a second or third character is made, when there is no table yet."""
    inf = menu["people"]
    U = sys.modules["grindline_ui080"]
    cols = [RGB[c] for c in _free(("Tanner Vance", "Sloane Mercer")[:4 - inf["of"]] if inf.get("rivals") else ())]
    pg = PassPage({"title": "Pass the mouse", "right": f"Player {inf['i'] + 1} of {inf['of']}", "name": f"Player {inf['i'] + 1}", "rgb": cols[inf["i"]], "pic": None, "n": inf["i"] + 1,
                   "line": "Now you make your own character: a face, a name, a career, and what you bring along.", "button": "I'm ready", "row_title": "At the table",
                   "all": [(inf["names"][k] if k < len(inf["names"]) else f"Player {k + 1}", cols[k], k == inf["i"]) for k in range(inf["of"])]})
    U._open(pg, "pass_new", lambda how, p: _g("ANS_Q").put(""))
    _solid(U._ST["win"])


def _solid(win):
    """Nobody reads a hand past the edge of the page."""
    from ursina import color
    if win is not None:
        win.scrim.color = color.rgb32(58, 44, 40)


def cover(s):
    """A season was opened in the middle of somebody's turn: their page comes first. Not a question of the engine's, so no save keeps it."""
    import grindline_skills_window as SW
    U = sys.modules["grindline_ui080"]
    if U._ST["win"] is not None:
        return

    def end(how, pg):
        U._ST["win"] = None
    U._ST["win"] = SW.PageWindow(_page(s, _g("LATEST_STATE").get("week"), f"Welcome back. {s.name} has the mouse. Everybody else looks away until it goes round."), end,
                                 sound=lambda: _g("play_sfx")("ui_click"))
    _solid(U._ST["win"])


def coming_back():
    _ST["back"] = True


# ------------------------------------------------------------------------------------------------ install
def install(g):
    global _G
    _G = g
    U10 = sys.modules.get("grindline_ui0710")
    if U10 is not None:
        seat_picture = U10.seat_picture

        def _seat_picture(who):
            t = _table()
            if t is None:
                return seat_picture(who)
            pick = character(_last() if who == "You" else who)
            ps = U10._player_chars()
            if pick is None or not ps:
                return seat_picture(who)
            c = next((c for c in ps if c["id"] == pick), ps[0])
            return c.get("file"), c.get("base_rgb"), c.get("label")
        U10.seat_picture = _seat_picture
        apply = U10.apply_standees

        def _apply(force=False):
            if _table() is not None and not force:                      # nobody changes faces when the mouse goes round
                return None
            return apply(force)
        U10.apply_standees = _apply
    old = g["open_structured_menu_ui"]

    def _menu(menu, say_lines=None, prompt=""):
        fn = {"pass_mouse": _pass, "pass_new": _pass_new}.get((menu or {}).get("id"))
        return fn(menu) if fn is not None else old(menu, say_lines, prompt)
    for k in vars(old):
        setattr(_menu, k, getattr(old, k))
    g["open_structured_menu_ui"] = _menu
    last = g["show_herald_finale"]

    def _page(res, preview_mode=False):
        """The last page, once for everybody at the table. The names at the foot turn it over."""
        t = _table()
        for e in _ST.pop("names", []):
            g["_destroy_quiet"](e)
        if t is None:
            return last(res, preview_mode)
        ps = t.people()
        first = next((q for q in ps if q.name == (res or {}).get("winner")), ps[0])
        who = _ST.pop("reader", None) or first
        t.sit(who)
        out = last(res, preview_mode)
        _last_row(res, preview_mode, ps, who)
        return out
    g["show_herald_finale"] = _page


def _last_row(res, preview_mode, ps, who):
    from ursina import Button, Func, Text, color
    g = _G
    new, same, quit_ = ((g["finale_%s_btn" % k], g["finale_%s_txt" % k]) for k in ("new", "same", "quit"))
    same[0].enabled = same[1].enabled = False
    for (b, tx), x, w, words in ((new, 0.20, 0.34, "Same People Again"), (quit_, 0.495, 0.22, "Quit to Desktop")):
        b.x = tx.x = x
        b.scale_x, tx.text = w, words

    def again():
        for e in _ST.pop("names", []):
            g["_destroy_quiet"](e)
        for (b, tx), x, w, words in ((new, -0.34, 0.34, "Play Again"), (quit_, 0.36, 0.24, "Quit to Desktop")):
            b.x = tx.x = x
            b.scale_x, tx.text = w, words
        same[0].enabled = same[1].enabled = True
        _ribbon(None)
        g["SAME_PEOPLE_081"]["go"] = True
        g["restart_season"](None)
    new[0].on_click = Func(again)

    def turn(q):
        _ST["reader"] = q
        g["play_sfx"]("ui_click")
        g["show_herald_finale"](res, preview_mode)
    made = _ST["names"] = []
    for i, q in enumerate(ps):
        x, on = -0.535 + i * 0.140, q is who
        rgb = RGB.get(_ST["where"].get(q.name), (96, 84, 72))
        b = Button(text="", parent=g["finale_root"], model="quad", scale=(0.130, 0.060), position=(x, -0.292, -0.01),
                   color=color.rgb32(255, 253, 244) if on else color.rgb32(232, 222, 196), highlight_color=color.white)
        b.on_click = Func(turn, q)
        from ursina import Entity
        bar = Entity(parent=g["finale_root"], model="quad", scale=(0.130 if on else 0.05, 0.007), position=(x, -0.3185, -0.02), color=color.rgb32(*rgb), unlit=True)
        made += [b, bar, Text(q.name.split()[0], parent=g["finale_root"], position=(x, -0.290, -0.02), origin=(0, 0), scale=0.78, color=g["INK_DARK"])]
