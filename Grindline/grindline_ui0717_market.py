"""GRINDLINE 0.7.17 windows for the exchange (8 companies, 4 funds), the 401k, Auto-Invest and the Market itself.

The rules and every number live in grindline_market0717.py; this file only draws the menus it is handed:
  desk_stocks (marked "v17")   a list: name, why it moved, price, change, what you own, Buy and Sell. Two tabs: Companies, Funds
  desk_qty (from that list)    how many shares, with the price and your cash
  desk_auto                    Auto-Invest: a weekly amount
  desk_k401, k401_out          the 401k: what is in it, three levels, taking it out early with the fee shown first
  the Market window            up to ten tiles in two rows, each with one plain line
Changing a tab is only a look: it answers nothing, so saves are not touched.
"""
import os
import sys

from ursina import Button, Entity, Func, Text, camera, color

import grindline_ui0717_projects as U

HERE = os.path.dirname(os.path.abspath(__file__))
_G = {}
_ST = {"tab": "stocks", "checks": {}, "from_exchange": None}
INK, SOFT, GREEN, AMBER = U.INK, U.SOFT, U.GREEN, U.AMBER
RED = color.rgb32(164, 40, 32)
LINE = (196, 160, 112)
TINT = {"TRAM": (206, 224, 244), "BECO": (240, 220, 196), "MDLP": (210, 238, 226), "HBWS": (214, 240, 206), "NBLF": (246, 214, 200),
        "CLBX": (222, 218, 246), "SCRN": (250, 214, 232), "CRSC": (252, 232, 176), "CTSB": (224, 230, 234), "BCMX": (226, 236, 214),
        "XTWN": (250, 236, 200), "CTGR": (238, 218, 244)}


def _g(k, d=None):
    return _G.get(k, d)


def _mk():
    r = getattr(_g("gp"), "R17", None)
    return r.get("market") if r is not None else None


def _badge(tk, x, y, w=0.092, h=0.046):
    """The ticker on its own colour: easy to find again next week."""
    U._sheet(w, h, x, y, TINT.get(tk, (246, 236, 214)), z=0.002, r=0.22, line=(120, 92, 66))
    U._txt(tk, x, y, scale=0.62, origin=(0, 0), bold=True)


def _change_words(ch, long=False):
    if ch > 0:
        return f"up ${ch:,}", GREEN
    if ch < 0:
        return f"down ${-ch:,}", RED
    return "same as last week" if long else "same", SOFT


def _small_btn(o, words, x, y, w, h=0.046, primary=False):
    """A button whose reason, when it is closed, is said by its row and not inside the pill."""
    return U._button(dict(o, button_label=words, disabled_reason=""), x, y, w, h, primary=primary)


def _fit(s, width, scale, bold=False, low=0.54):
    """The largest type down to `low` at which the line fits; below that it goes onto two lines."""
    wd = _g("text_width_0716")
    while scale > low and wd(s, scale, bold) > width:
        scale -= 0.02
    return scale


# --------------------------------------------------------------------------------------------------- the exchange
W, H = 1.68, 0.95
X_BADGE, X_NAME, X_PRICE, X_OWN, X_BUY, X_SELL = -0.715, -0.655, 0.195, 0.365, 0.560, 0.700


def _tab(kind, words, x, y, on):
    k = ("tab", on)
    if k not in U._ST["tex"]:
        U._ST["tex"][k] = U._tex(U._round_pil(0.30, 0.052, (255, 226, 150) if on else (246, 236, 214), 0.30, (120, 92, 66), 6))
    b = Button(text="", parent=_g("modal_root"), model="quad", texture=U._ST["tex"][k], scale=(0.30, 0.052), position=(x, y, -0.004),
               color=color.white, highlight_color=color.rgb32(255, 246, 224))
    b._bubble_skip = True
    b.texture = U._ST["tex"][k]
    b.on_click = Func(_show_tab, kind)
    _g("modal_btns").append(b)
    U._txt(words, x, y, scale=0.66, origin=(0, 0), bold=on)


def _show_tab(kind):
    _ST["tab"] = kind
    if _ST.get("menu") is not None:
        _w_exchange(_ST["menu"])


def _w_exchange(menu):
    _ST["menu"] = menu
    if (_ST.get("season"), _ST.get("tab")) != (id(_mk()), _ST["tab"]):
        _ST["season"] = id(_mk())
    top = U._frame(menu, W, H)
    mood = {1: "Red week: most prices fell", 2: "A weak week: most prices slipped", 3: "A weak week: most prices slipped", 10: "A good week: most prices rose",
            11: "A good week: most prices rose", 12: "Boom week: prices jumped"}.get(menu["swing"], "A quiet week")
    U._txt(f"{mood}. Prices change every Monday. You have ${menu['cash']:,} in cash and ${menu['worth']:,} in shares.", 0.0, top - 0.010, scale=0.64, origin=(0, 0))
    fund = _ST["tab"] == "funds"
    ty = top - 0.058
    _tab("stocks", "8 companies", -0.590, ty, not fund)
    _tab("funds", "4 funds", -0.280, ty, fund)
    hy = ty - 0.006
    for words, x in (("Price", X_PRICE), ("You own", X_OWN)):
        U._txt(words, x, hy, scale=0.62, origin=(0, 0), col=SOFT, bold=True)
    rows = {}
    for o in menu["options"]:
        if o.get("ticker") and bool(o.get("fund")) == fund:
            rows.setdefault(o["ticker"], {})[o["category"]] = o
    rh = 0.128 if fund else 0.0735
    y = ty - 0.034 - rh * 0.5
    for i, (tk, r) in enumerate(rows.items()):
        b, s = r["buy"], r["sell"]
        U._sheet(1.565, rh - 0.005, 0.0, y, (255, 252, 243) if i % 2 == 0 else (250, 242, 226), z=0.008, line=LINE if b["own"] else (226, 208, 180), r=0.16)
        _badge(tk, X_BADGE, y)
        wide = X_PRICE - 0.085 - X_NAME
        dy = 0.028 if fund else 0.0145
        nm = b["name"] + ("" if fund else (f"  ·  pays ${b['pays']}" if b["pays"] else ""))
        U._txt(nm, X_NAME, y + dy, scale=0.66, bold=True)
        if fund:
            lines = _g("wrap_to_width_0716")(f"{b['what']} {'' if b['made_of'] in b['what'] else 'Inside: ' + b['made_of']}".strip(), wide, 0.60, False)
            U._txt("\n".join(lines[:3]), X_NAME, y + 0.006, scale=0.60, origin=(-0.5, 0.5), col=SOFT)
        else:
            why = str(b["news_line"])
            why = U._paper_words(why) if why.isupper() or sum(c.isupper() for c in why) > len(why) * 0.5 else why
            U._txt(why, X_NAME, y - 0.0145, scale=_fit(why, wide, 0.60), col=SOFT)
        ch, col = _change_words(b["change"])
        U._txt(f"${b['price']:,}", X_PRICE, y + 0.0145, scale=0.76, origin=(0, 0), bold=True)
        U._txt(ch, X_PRICE, y - 0.0150, scale=0.62, origin=(0, 0), col=col, bold=True)
        if b["own"]:
            U._txt(f"{b['own']}", X_OWN, y + 0.0145, scale=0.72, origin=(0, 0), bold=True)
            U._txt(f"worth ${b['worth']:,}", X_OWN, y - 0.0150, scale=0.60, origin=(0, 0))
        else:
            U._txt("none", X_OWN, y, scale=0.62, origin=(0, 0), col=SOFT)
        _small_btn(b, "Buy", X_BUY, y, 0.130, primary=True)
        _small_btn(s, "Sell", X_SELL, y, 0.130)
        y -= rh
    foot = y + rh * 0.5 - 0.022
    if fund:
        U._txt("A fund holds many things at once, so one bad week at one company hurts less.", 0.0, foot - 0.002, scale=0.66, origin=(0, 0), col=AMBER, bold=True)
        foot -= 0.036
    U._txt(f"\"Pays\" means cash for each share every 4th Sunday. {menu['fee_words']}", 0.0, max(foot, -H * 0.5 + 0.138), scale=0.60, origin=(0, 0), col=SOFT)
    by = -H * 0.5 + 0.086
    a = next(o for o in menu["options"] if o["key"] == "a")
    U._button(a, -0.420, by, 0.44, 0.058)
    leave = next(o for o in menu["options"] if o["key"] == "")
    U._button(dict(leave, button_label="Leave the exchange"), 0.420, by, 0.44, 0.058, primary=False)
    U._close_x(W, H)
    U._finish(menu)
    _ST["checks"]["exchange_rows"] = len(rows)


def _w_qty(menu):
    """How many shares: three or four big buttons."""
    w, h = 1.10, 0.50
    ws, mk = str(menu.get("title") or "").split(), _mk()
    if len(ws) == 2 and mk is not None and ws[1] in mk.data["market"]["tickers"]:
        menu = dict(menu, title=f"{ws[0]} {mk.data['market']['tickers'][ws[1]]['name']} ({ws[1]})")      # the name, not only its four letters
    top = U._frame(menu, w, h)
    U._txt(menu.get("subtitle"), 0.0, top - 0.020, scale=0.72, origin=(0, 0))
    opts = [o for o in menu["options"] if o.get("key")]
    y = top - 0.100
    for i, o in enumerate(opts):
        U._button(o, -0.235 if i % 2 == 0 and not (i == len(opts) - 1 and len(opts) % 2) else (0.235 if i % 2 else 0.0), y - (i // 2) * 0.080, 0.45, 0.066, primary=o["key"] == "1")
    leave = next(o for o in menu["options"] if not o.get("key"))
    U._button(leave, 0.0, -h * 0.5 + 0.082, 0.28, 0.056)
    U._close_x(w, h)
    U._finish(menu)


def _w_auto(menu):
    w, h = 1.20, 0.62
    top = U._frame(menu, w, h)
    _t, th = U._txt(menu["subtitle"], 0.0, top - 0.020, scale=0.78, origin=(0, 0.5), width=1.00)
    y = top - 0.020 - th - 0.024
    if menu.get("line"):
        _t, th = U._txt(menu["line"], 0.0, y, scale=0.66, origin=(0, 0.5), col=AMBER, bold=True, width=1.00)
        y -= th + 0.018
    picks = [o for o in menu["options"] if o.get("weekly")]
    y = min(y - 0.034, -0.030)
    for i, o in enumerate(picks):
        words = o["label"] + ("  (on)" if o.get("here") else "")
        U._button(dict(o, button_label=words, disabled_reason=""), (i - 1) * 0.345, y, 0.33, 0.068, primary=(o["weekly"] == menu["start"]))
    off = next((o for o in menu["options"] if o.get("weekly") == 0 and o.get("key") == "0"), None)
    leave = next(o for o in menu["options"] if not o.get("key"))
    by = -h * 0.5 + 0.086
    if off:
        U._button(off, -0.220, by, 0.46, 0.058)
        U._button(leave, 0.260, by, 0.28, 0.058)
    else:
        U._button(leave, 0.0, by, 0.28, 0.058)
    U._close_x(w, h)
    U._finish(menu)


# --------------------------------------------------------------------------------------------------- the 401k
def _w_k401(menu):
    w, h = 1.56, 0.90
    top = U._frame(menu, w, h)
    U._txt(menu["subtitle"], 0.0, top - 0.012, scale=0.68, origin=(0, 0.5), width=1.34)
    ph, py = 0.176, top - 0.066 - 0.088
    U._sheet(1.36, ph, 0.0, py, (255, 252, 243), z=0.006, line=LINE, r=0.12)
    U._txt("In your 401k", -0.500, py + 0.054, scale=0.66, origin=(0, 0), col=SOFT, bold=True)
    U._txt(f"${menu['value']:,}", -0.500, py - 0.010, scale=1.30, origin=(0, 0), col=GREEN, bold=True)
    x = -0.290
    if menu["value"]:
        grew = menu["grew"]
        rows = [(f"You put in ${menu['you_total']:,}.", INK), (f"Your boss added ${menu['boss_total']:,}.", INK),
                (f"The market {'added' if grew >= 0 else 'took'} ${abs(grew):,}.", GREEN if grew >= 0 else RED)]
        for i, (t, col) in enumerate(rows):
            U._txt(t, x, py + 0.050 - i * 0.034, scale=0.68, col=col, bold=(i == 2))
        if menu.get("line"):
            U._txt("Last Sunday: " + str(menu["line"]), x, py - 0.050, scale=_fit("Last Sunday: " + str(menu["line"]), 0.94, 0.60), col=SOFT)
    else:
        U._txt("It starts with your next shift. You don't have to do anything.", x, py + 0.010, scale=0.72, width=0.90)
    y = py - ph * 0.5 - 0.036
    U._txt("Where should it grow? Change it any week, for no hours and no money.", 0.0, y, scale=0.70, origin=(0, 0), bold=True)
    cw, ch, cy = 0.440, 0.262, y - 0.030 - 0.131
    lv = [o for o in menu["options"] if o.get("category") == "level"]
    for i, o in enumerate(lv):
        cx = (i - 1) * (cw + 0.020)
        U._sheet(cw, ch, cx, cy, (255, 236, 178) if o["here"] else (250, 242, 226), z=0.006, line=(120, 92, 66) if o["here"] else LINE, r=0.10)
        U._txt(o["label"], cx, cy + 0.098, scale=0.80, origin=(0, 0), bold=True)
        _t, th = U._txt(o["what"], cx, cy + 0.072, scale=0.70, origin=(0, 0.5), width=cw - 0.04)
        U._txt(o["goes_into"], cx, cy - 0.022, scale=0.64, origin=(0, 0.5), col=SOFT, width=cw - 0.04)
        _small_btn(o, "You are here" if o["here"] else f"Pick {o['label']}", cx, cy - 0.096, 0.28, 0.050, primary=not o["here"])
    by = -h * 0.5 + 0.080
    out = next(o for o in menu["options"] if o.get("category") == "out")
    U._button(dict(out, button_label=out["button_label"] if not out["disabled"] else "Nothing to take out yet", disabled_reason=""), -0.300, by, 0.76, 0.056)
    U._button(next(o for o in menu["options"] if not o.get("key")), 0.420, by, 0.28, 0.056, primary=True)
    U._close_x(w, h)
    U._finish(menu)


def _w_k401_out(menu):
    w, h = 1.06, 0.50
    top = U._frame(menu, w, h)
    _t, th = U._txt(menu["subtitle"], 0.0, top - 0.030, scale=0.76, origin=(0, 0.5), width=0.88)
    if menu["fee"]:
        U._txt(f"${menu['all']:,} in it  -  ${menu['fee']:,} fee  =  ${menu['get']:,} for you", 0.0, top - 0.030 - th - 0.040, scale=0.74, origin=(0, 0), col=AMBER, bold=True)
    U._button(menu["options"][1], -0.220, -h * 0.5 + 0.092, 0.40, 0.064, primary=True)
    U._button(menu["options"][0], 0.230, -h * 0.5 + 0.092, 0.40, 0.064)
    U._close_x(w, h)
    U._finish(menu)


DRAW = {"desk_auto": _w_auto, "desk_k401": _w_k401, "k401_out": _w_k401_out}


# --------------------------------------------------------------------------------------------------- the Market window
TILES = [
    ("career", "Career", "A better job, extra work", (150, 190, 240), "J"),
    ("shop", "Shop", "Items, gear, a new home", (120, 200, 170), "B"),
    ("stocks", "Stocks", "8 companies, 4 funds", (240, 200, 100), "X"),
    ("k401", "401k", "Money for later", (150, 214, 160), ""),
    ("insurance", "Insurance", "Pays on bad weeks", (125, 175, 230), "I"),
    ("property", "Property", "Own it, rent it out", (230, 150, 120), ""),
    ("projects", "Projects", "Make a card to keep", (150, 206, 176), "O"),
    ("home_life", "Home Life", "Pets, memberships", (246, 190, 170), ""),
    ("deeds", "Deeds", "Places that pay you", (214, 190, 140), ""),
    ("night", "Night Market", "Lantern Alley", (170, 130, 210), "L"),
    ("lottery", "Weekly Draw", "Tickets for Monday", (240, 160, 190), ""),
    ("festival", "The Fair", "One each season", (246, 206, 120), ""),       # 0.8.3: only with Seasons & Festivals ticked
]


def _r17_opt(kind):
    gp = _g("gp")
    r = getattr(gp, "R17", None)
    me = gp.PLAY.get("me")
    if r is None or me is None:
        return None
    return next((o for o in r.desk_options(me, {"week": gp.PLAY.get("week"), "prices": gp.PLAY.get("prices") or {}, "rem": 0}) if o["key"] == kind), None)


def open_r17_desk(kind):
    ls, gp = _g("LATEST_STATE") or {}, _g("gp")
    toast = _g("show_action_toast")
    if not ls.get("waiting_pick"):
        toast("The Market opens on your turn, while your hand is out.", 2.2)
        return False
    o = _r17_opt(kind)
    if o is None or o["disabled"]:
        toast(f"{(o or {}).get('label', 'That')}: {str((o or {}).get('reason') or 'not in this game').lower()}.", 2.2)
        return False
    import grindline_desk as gdk
    u3 = sys.modules.get("grindline_ui073")
    if u3 is not None:
        u3._hover_off()
    if _g("big_card_root") is not None and _g("big_card_root").enabled:
        _g("set_highlighted_card")(None)
    ls["pending_play_snap"] = None
    ls["waiting_pick"] = False
    _g("clear_hand_ui")()
    _g("ANS_Q").put(gdk.desk_pick(kind))
    return True


def _icon_pil(orig):
    def _icon(kind, rgb=(160, 190, 230)):
        if kind not in ("k401", "home_life", "deeds"):
            return orig(kind, rgb)
        from PIL import Image, ImageDraw
        im = Image.new("RGBA", (256, 256), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.rounded_rectangle((8, 8, 248, 248), radius=56, fill=tuple(rgb) + (255,), outline=(255, 255, 255, 255), width=8)
        d.rounded_rectangle((20, 14, 236, 70), radius=30, fill=tuple(int(c + (255 - c) * .27) for c in tuple(rgb)[:3]) + (255,))
        ink, white, gold = (72, 52, 38, 255), (255, 252, 243, 255), (250, 206, 96, 255)
        if kind == "k401":                                 # a savings jar with coins and a sprout
            d.rounded_rectangle((70, 96, 186, 220), radius=26, fill=white, outline=ink, width=7)
            d.rounded_rectangle((62, 82, 194, 106), radius=10, fill=(214, 226, 214, 255), outline=ink, width=7)
            for x, y in ((92, 180), (128, 184), (110, 156), (146, 158)):
                d.ellipse((x - 4, y - 4, x + 28, y + 28), fill=gold, outline=ink, width=5)
            d.line((128, 82, 128, 48), fill=ink, width=7)
            d.ellipse((94, 34, 130, 60), fill=(110, 190, 110, 255), outline=ink, width=5)
            d.ellipse((126, 26, 166, 54), fill=(110, 190, 110, 255), outline=ink, width=5)
        elif kind == "home_life":                          # a house with a paw
            d.polygon([(128, 46), (40, 128), (216, 128)], fill=(220, 110, 92, 255), outline=ink)
            d.line([(128, 46), (40, 128), (216, 128), (128, 46)], fill=ink, width=7)
            d.rounded_rectangle((62, 124, 194, 214), radius=10, fill=white, outline=ink, width=7)
            d.ellipse((104, 164, 152, 202), fill=ink)
            for x, y in ((92, 146), (114, 134), (136, 134), (156, 146)):
                d.ellipse((x - 2, y, x + 14, y + 20), fill=ink)
        else:                                              # a rolled deed with a seal
            d.rounded_rectangle((60, 60, 196, 200), radius=14, fill=white, outline=ink, width=7)
            for y in (92, 116, 140):
                d.line((84, y, 172, y), fill=ink, width=6)
            d.ellipse((136, 156, 188, 208), fill=(214, 80, 70, 255), outline=ink, width=6)
        return im
    return _icon


def _tile_line(kind, u10):
    """(the small line, closed?)"""
    gp = _g("gp")
    try:
        if kind in ("k401", "home_life", "deeds", "projects", "festival"):
            if kind == "projects":
                return u10._market_sub("projects")
            o = _r17_opt(kind)
            return ("not in this game", True) if o is None else ((o["reason"] or "closed"), True) if o["disabled"] else (o["note"], False)
        if kind == "stocks":
            s, closed = u10._market_sub("stocks")
            if closed:
                return s, closed
            me, pr = gp.PLAY.get("me"), gp.PLAY.get("prices") or {}
            v = sum(int(q) * int(pr.get(t, 0)) for t, q in me.portfolio.items())
            return (f"you own ${v:,}" if v else "you own none yet") + ("" if s in ("free", "") else ", " + s.replace("1h", "1 hour")), False
        s, closed = u10._market_sub(kind)
        if kind == "lottery" and not closed:
            return s.replace("pot ", "the pot is ").replace(" · free", ""), False
        return {"free": "free to look", "1h": "takes 1 hour", "2h": "takes 2 hours"}.get(s, s), closed
    except Exception:
        return "", False


def _wire_market():
    u10, u3 = sys.modules.get("grindline_ui0710"), sys.modules.get("grindline_ui073")
    if u10 is None or u3 is None:
        return
    old_open, old_desk, old_pick = u10.open_market, u3.open_desk, u10._market_pick
    u10._icon_pil = _icon_pil(u10._icon_pil)

    def _desk(kind):
        if u10._ST.get("hub") is not None:                 # S, X, I, L and O work from inside the Market too
            u10.close_market()
        return open_r17_desk(kind) if kind in ("k401", "home_life", "deeds", "festival") else old_desk(kind)

    def _pick(kind):
        if kind in ("k401", "home_life", "deeds", "festival"):
            u10.close_market()
            return open_r17_desk(kind)
        return old_pick(kind)

    def _open():
        if _mk() is None:                                  # a season with the old rules keeps the old window
            return old_open()
        ls = _g("LATEST_STATE") or {}
        if not ls.get("waiting_pick"):
            _g("show_action_toast")("The Market opens on your turn, while your hand is out.", 2.2)
            return False
        u10.close_market()
        shown = []
        for t in TILES:
            line, closed = _tile_line(t[0], u10)
            if closed and (t[0] in ("night", "lottery", "deeds") or line == "not in this game" or line == "off in this game"):
                continue
            shown.append(t + (line, closed))
        n = len(shown)
        per = 5 if n > 8 else 4 if n > 4 else n
        rows = [shown[i:i + per] for i in range(0, n, per)]
        w, h = max(1.10, per * 0.290 + 0.20), 0.24 + 0.315 * len(rows) + 0.05
        root = Entity(parent=camera.ui, z=-0.20)
        u10._ST["hub"] = root
        Entity(parent=root, model="quad", scale=(4, 4), color=color.rgba32(10, 12, 18, 150), z=0.05, unlit=True, collider="box")
        tex = None
        u2 = sys.modules.get("grindline_ui072")
        try:
            tex = u2.frame_tex(w, h, 0.0)
        except Exception:
            tex = (_g("UI_KIT_TEX") or {}).get("panel_large")
        Entity(parent=root, model="quad", texture=tex, scale=(w, h), color=color.white, z=0.04)
        Text("The Market", parent=root, position=(0, h * 0.5 - 0.078, 0.02), origin=(0, 0), scale=0.94, color=INK)
        Text("Nothing here ends your turn. Look as long as you like.", parent=root, position=(0, h * 0.5 - 0.116, 0.02), origin=(0, 0), scale=0.66, color=SOFT)
        y0 = h * 0.5 - 0.225
        for r, row in enumerate(rows):
            for i, (kind, label, blurb, rgb, key, line, closed) in enumerate(row):
                x, y = (i - (len(row) - 1) * 0.5) * 0.290, y0 - r * 0.315
                hit = Button(text="", parent=root, model="quad", scale=(0.280, 0.290), position=(x, y - 0.050, 0.02), color=color.rgba32(255, 255, 255, 0),
                             highlight_color=color.rgba32(255, 226, 150, 90))          # the words are as good as the picture
                hit._bubble_skip = True
                hit.on_click = Func(u10._market_pick, kind)
                b = Button(text="", parent=root, model="quad", texture=u10._tex(u10._icon_pil(kind, rgb)), scale=(0.150, 0.150), position=(x, y, 0.0),
                           color=color.rgb32(206, 206, 212) if closed else color.white, highlight_color=color.rgb32(255, 250, 230))
                b._bubble_skip = True
                b.on_click = Func(u10._market_pick, kind)
                Text(f"{label} [{key}]" if key else label, parent=root, position=(x, y - 0.096, -0.01), origin=(0, 0), scale=0.74, color=INK)
                Text(blurb, parent=root, position=(x, y - 0.126, -0.01), origin=(0, 0), scale=0.62, color=SOFT)
                sc = _fit(line, 0.275, 0.62)
                Text(line, parent=root, position=(x, y - 0.153, -0.01), origin=(0, 0), scale=sc, color=RED if closed else GREEN)
        cx = _g("add_modal_close_x")
        kit = _g("UI_KIT_TEX") or {}
        cb = Button(text="", parent=root, model="quad", texture=kit.get("v3_btn_cream") or kit.get("panel_small"), scale=(0.28, 0.058),
                    position=(0, -h * 0.5 + 0.074, 0), color=color.white, highlight_color=_g("BRASS_HI", color.yellow))
        cb.on_click = Func(u10.close_market)
        Text("Close", parent=root, position=(0, -h * 0.5 + 0.074, -0.01), origin=(0, 0), scale=0.70, color=INK)
        u10._ST["checks"]["market_hub"] = [t[0] for t in shown]
        return True

    u10._market_pick, u10.open_market, u3.open_desk = _pick, _open, _desk
    _G["open_market"], _G["open_desk"] = _open, _desk
    if isinstance(getattr(u3, "DESK_ICON", None), dict):
        u3.DESK_ICON.update({"k401": "401k", "home_life": "Home Life", "deeds": "Deeds"})
    mb = (getattr(u10, "_ST", {}) or {}).get("market_btn") or {}
    if mb.get("btn") is not None:
        mb["btn"].on_click = Func(_open)


def note_window(title, words, button="All right"):
    """A window of its own over everything, with one button. It answers nothing to the game, so it can stand over any screen."""
    old = _ST.get("note")
    import grindline_ui072 as u2
    if old is not None:
        u2.destroy_tree(old)
    w, h = 1.04, 0.44
    root = Entity(parent=camera.ui, z=-0.62)
    _ST["note"] = root
    Entity(parent=root, model="quad", scale=(4, 4), color=color.rgba32(10, 12, 18, 170), z=0.05, unlit=True, collider="box")
    try:
        tex = u2.frame_tex(w, h, 0.0)
    except Exception:
        tex = (_g("UI_KIT_TEX") or {}).get("panel_large")
    Entity(parent=root, model="quad", texture=tex, scale=(w, h), color=color.white, z=0.04)
    Text(_g("_no_bang")(title), parent=root, position=(0, h * 0.5 - 0.082, 0.02), origin=(0, 0), scale=0.90, color=INK)
    lines = _g("wrap_to_width_0716")(_g("_no_bang")(words), 0.86, 0.72, False)
    Text("\n".join(lines), parent=root, position=(0, h * 0.5 - 0.122, 0.02), origin=(0, 0.5), scale=0.72, color=INK)
    kit = _g("UI_KIT_TEX") or {}

    def _close():
        u2.destroy_tree(root)
        _ST["note"] = None
    b = Button(text="", parent=root, model="quad", texture=kit.get("play_normal") or kit.get("v3_btn_cream"), scale=(0.34, 0.066), position=(0, -h * 0.5 + 0.084, 0),
               color=color.white, highlight_color=color.rgb32(235, 255, 240))
    b.on_click = Func(_close)
    Text(button, parent=root, position=(0, -h * 0.5 + 0.084, -0.01), origin=(0, 0), scale=0.76, color=INK)
    return root


# --------------------------------------------------------------------------------------------------- install
def install(g):
    """Last of the window wrappers but one: grindline_art0717 may still dress what is drawn here."""
    global _G
    _G = g
    orig = g.get("open_structured_menu_ui")
    if orig is None or getattr(orig, "_ui0717m", False):
        return False

    def _wrapped(menu, say_lines=None, prompt=""):
        mid = str((menu or {}).get("id") or "")
        fn = DRAW.get(mid)
        if mid == "desk_stocks" and menu.get("v17"):
            fn = _w_exchange
        elif mid == "desk_qty" and _mk() is not None:
            fn = _w_qty
        if fn is not None:
            try:
                return fn(menu)
            except Exception as exc:
                import traceback
                traceback.print_exc()
                print(f"[grindline_ui0717_market] {mid} fell back: {exc}")
        return orig(menu, say_lines, prompt)

    _wrapped._ui0717m = True
    g["open_structured_menu_ui"] = _wrapped
    _wire_market()
    g["UI0717_MARKET"] = _ST
    g["note_window_0717"] = note_window
    return True
