"""GRINDLINE 0.7.17: the top bar and the cards in the hand, after Dexter's design of 21 December (hud_DEX, grindline_hand_card.py).

Michael: "the top is cramped, the text is not a good size, and font". The old bar had eleven small icons, a line of
short codes and five thin meters. The new one has the week and the job on the left, five big numbers (Cash, Clout,
Credentials, Joy, Hours left) and four named buttons (Goals, Stats, Sound, Menu). Nothing on it is under 22 px at
1920 x 1080. What the lost icons did is in the Menu window. The old pieces stay in the game under a parent that is
switched off, because other files still write to them.

A card in the hand is a picture, a big round hours badge, its name and what it gives, in words.
Only looks: no rule, no dice, nothing in a save."""
import math
import os
import re
import sys

from ursina import Button, Entity, Func, Texture, camera, color, window

import grindline_hand_card as HC

_G = {}
_ST = {"seg": {}, "open": {}, "cards": {}, "pic": {}, "painted": set(), "off": None, "prev": (0, True), "checks": {"card_words_too_long": []}}
K = 2                                                    # pictures are painted at twice their size on a 1080 screen
INK, PAPER, GOOD, BAD, MUTED = HC.INK, HC.PAPER, HC.GOOD, HC.BAD, (86, 74, 84)
RIM, GOLD = (72, 48, 34), (214, 164, 76)
H_BAR, Y_BAR = 122, 6
BAND_Y, ROSTER_Y = 0.5 - 154 / 1080.0, 0.5 - 196 / 1080.0
COL = {"cash": (214, 130, 20), "clout": (2, 132, 199), "cred": (139, 92, 246), "joy": (226, 70, 120), "hours": (14, 148, 116)}
NAME = {"cash": "Cash", "clout": "Clout", "cred": "Credentials", "joy": "Joy", "hours": "Hours left"}
SEG = {"who": (26, 392), "cash": (428, 222), "clout": (660, 226), "cred": (896, 232), "joy": (1138, 200), "hours": (1344, 276)}
BTN = (("Goals", 1636), ("Stats", 1702), ("Sound", 1768), ("Menu", 1834))


def _g(k, d=None):
    return _G.get(k, d)


def _font(sz, bold=True):
    return _g("_load_ui_font")(int(round(sz)), bold=bold)


def _fpath():
    if "fp" not in _ST:
        _ST["fp"] = getattr(_font(20), "path", "")
    return _ST["fp"]


def _tex(im):
    t = Texture(im)
    try:
        t.filtering = "mipmap"
    except Exception:
        pass
    return t


def _aspect():
    try:
        return max(1.0, float(window.aspect_ratio))
    except Exception:
        return max(1.0, float(_g("UI_RIGHT", 0.8889)) - float(_g("UI_LEFT", -0.8889)))


def _x(px):
    """A place on a 1920 wide design, on this screen."""
    return (px / 1920.0 - 0.5) * _aspect()


def _squeeze():
    return min(1.0, _aspect() / (1920 / 1080.0))


# ------------------------------------------------------------------------------------------------ painting the bar
def _panel_pil(w):
    from PIL import Image, ImageDraw
    im = Image.new("RGBA", (w * K, (H_BAR + 8) * K), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 6 * K, w * K - 1, (H_BAR + 8) * K - 1], 24 * K, fill=(40, 26, 18, 90))
    d.rounded_rectangle([0, 0, w * K - 1, H_BAR * K], 24 * K, fill=RIM)
    d.rounded_rectangle([4 * K, 4 * K, (w - 4) * K - 1, (H_BAR - 4) * K], 20 * K, fill=GOLD)
    d.rounded_rectangle([7 * K, 7 * K, (w - 7) * K - 1, (H_BAR - 7) * K], 18 * K, fill=PAPER)
    return im


def _fit(d, words, size, width, bold=True, low=16):
    f = _font(size * K, bold)
    while size > low and d.textlength(words, font=f) > width * K:
        size -= 1
        f = _font(size * K, bold)
    return f


def _who_pil(w, week, job, place):
    from PIL import Image, ImageDraw
    im = Image.new("RGBA", (w * K, 106 * K), PAPER + (0,))
    d = ImageDraw.Draw(im)
    d.text((0, 2 * K), week, font=_fit(d, week, 32, w), fill=INK)
    d.text((0, 42 * K), job, font=_fit(d, job, 24, w), fill=(140, 82, 16))
    d.text((0, 72 * K), place, font=_fit(d, place, 22, w, False), fill=MUTED)
    return im


def _meter_pil(w, key, v):
    """v: name, big, change, bar, need, ghost (from, to), ghost_bad, note, big_bad, warn (a bar in red)."""
    from PIL import Image, ImageDraw
    im = Image.new("RGBA", (w * K, 106 * K), PAPER + (0,))
    d = ImageDraw.Draw(im)
    HC.shape(d, key, 20 * K, 30 * K, 36 * K, COL[key])
    d.text((46 * K, 1 * K), v.get("name") or NAME[key], font=_fit(d, v.get("name") or NAME[key], 22, w - 48), fill=BAD if v.get("big_bad") else INK)
    big = v["big"]
    fb = _fit(d, big, 32, w - 50 - (44 if v.get("change") else 0), low=20)
    d.text((46 * K, 27 * K), big, font=fb, fill=BAD if v.get("big_bad") else INK)
    if v.get("change"):
        bw = d.textlength(big, font=fb)
        room = w - 46 - bw / K - 10
        d.text((46 * K + bw + 8 * K, 36 * K), v["change"], font=_fit(d, v["change"], 22, room), fill=GOOD if v["change"][0] == "+" else BAD)
    if "bar" in v:
        x0, x1, y0, y1 = 2 * K, (w - 12) * K, 72 * K, 93 * K
        d.rounded_rectangle([x0, y0, x1, y1], 10 * K, fill=(226, 218, 206), outline=INK, width=2 * K)

        def fill(a, b, col):
            a, b = max(0.0, min(1.0, a)), max(0.0, min(1.0, b))
            xa, xb = x0 + (x1 - x0) * a, x0 + (x1 - x0) * b
            if xb - xa < 3 * K:
                return
            m = Image.new("L", im.size, 0)
            ImageDraw.Draw(m).rounded_rectangle([x0 + 2 * K, y0 + 2 * K, x1 - 2 * K, y1 - 2 * K], 8 * K, fill=255)
            c = Image.new("L", im.size, 0)
            ImageDraw.Draw(c).rectangle([xa, y0, xb, y1], fill=255)
            from PIL import ImageChops
            im.paste(Image.new("RGBA", im.size, tuple(col) + (255,)), (0, 0), ImageChops.multiply(m, c))
        top = v.get("top")                                   # Dexter, 0.8.0 step 1 (Oracle, week 3): "full" at 63 of 100 needs a picture.
        if top is not None and top < 0.985:                  # Past today's top the track is dark, and a post stands where the top is.
            fill(top, 1.0, (150, 142, 132))
        fill(0, v["bar"], (190, 24, 60) if v.get("warn") else COL[key])
        if v.get("ghost"):
            fill(v["ghost"][0], v["ghost"][1], (226, 84, 84) if v.get("ghost_bad") else (255, 204, 70))
        d.rounded_rectangle([x0, y0, x1, y1], 10 * K, outline=INK, width=2 * K)
        if top is not None and 0.03 < top < 0.985:
            tx = x0 + (x1 - x0) * top
            d.line([tx, y0, tx, y1], fill=INK, width=3 * K)
        if v.get("need") is not None:
            nx = x0 + (x1 - x0) * max(0.03, min(0.97, v["need"]))
            d.line([nx, 66 * K, nx, 99 * K], fill=INK, width=4 * K)
            d.polygon([(nx, 64 * K), (nx + 16 * K, 70 * K), (nx, 77 * K)], fill=(255, 196, 40), outline=INK)
    elif v.get("note"):
        d.text((46 * K, 70 * K), v["note"], font=_fit(d, v["note"], 22, w - 48, False), fill=MUTED)
    return im


def _button_pil(name, off=False):
    from PIL import Image, ImageDraw
    s = 58
    im = Image.new("RGBA", (64 * K, 98 * K), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    x0 = 3
    d.rounded_rectangle([x0 * K, 6 * K, (x0 + s) * K, (s + 6) * K], 16 * K, fill=(196, 150, 90))
    d.rounded_rectangle([x0 * K, 2 * K, (x0 + s) * K, (s + 1) * K], 16 * K, fill=(255, 236, 194), outline=INK, width=3 * K)
    c, m = (x0 + s / 2) * K, (2 + s / 2) * K

    def P(*pts):
        return [(c + a * K, m + b * K) for a, b in pts]
    if name == "Goals":
        d.arc([c - 24 * K, m - 16 * K, c - 4 * K, m + 4 * K], 80, 280, fill=INK, width=4 * K)
        d.arc([c + 4 * K, m - 16 * K, c + 24 * K, m + 4 * K], 260, 100, fill=INK, width=4 * K)
        d.polygon(P((-14, -18), (14, -18), (9, 5), (-9, 5)), fill=(255, 190, 40), outline=INK)
        d.line(P((0, 5), (0, 13)), fill=INK, width=5 * K)
        d.rounded_rectangle([c - 11 * K, m + 12 * K, c + 11 * K, m + 18 * K], 2 * K, fill=INK)
    elif name == "Stats":
        for a, h, col in ((-17, 14, (2, 132, 199)), (-5, 24, (226, 70, 120)), (7, 34, (14, 148, 116))):
            d.rounded_rectangle([c + a * K, m + (17 - h) * K, c + (a + 10) * K, m + 17 * K], 2 * K, fill=col, outline=INK, width=2 * K)
    elif name == "Sound":
        d.polygon(P((-19, -7), (-10, -7), (0, -17), (0, 17), (-10, 7), (-19, 7)), fill=INK)
        if off:
            d.line(P((6, -9), (20, 9)), fill=BAD, width=5 * K)
            d.line(P((20, -9), (6, 9)), fill=BAD, width=5 * K)
        else:
            d.arc([c - 8 * K, m - 10 * K, c + 11 * K, m + 10 * K], -55, 55, fill=INK, width=4 * K)
            d.arc([c - 10 * K, m - 17 * K, c + 21 * K, m + 17 * K], -55, 55, fill=INK, width=4 * K)
    else:
        for dy in (-12, 0, 12):
            d.line(P((-16, dy), (16, dy)), fill=INK, width=6 * K)
    d.text((32 * K, 79 * K), name, font=_font(20 * K), fill=INK, anchor="mm")
    return im


# ------------------------------------------------------------------------------------------------ the bar on the screen
def _set(key, val, paint):
    """Paint a piece only when what it says has changed."""
    seg = _ST["seg"][key]
    if seg["val"] == val:
        return
    seg["val"] = val
    c = seg["cache"]
    if val not in c:
        if len(c) > 60:
            c.clear()
        c[val] = _tex(paint())
    seg["ent"].texture = c[val]


def _tip(tag, **kw):
    import grindline_tips082
    return grindline_tips082.for_tag(tag, **kw)


def _build():
    off = _ST["off"] = Entity(parent=camera.ui, enabled=False)
    _ST["panel"] = Entity(parent=camera.ui, model="quad", color=color.white, z=0.030, unlit=True)
    for k in SEG:
        b = Button(text="", parent=camera.ui, model="quad", color=color.white, highlight_color=color.rgb32(255, 246, 224), z=0.010)
        b._bubble_skip = True
        b.on_click = lambda: _g("open_stat_sheet")("You")
        b.tip082 = _tip("hud:" + k)
        _ST["seg"][k] = {"ent": b, "val": None, "cache": {}}
    for name, _px in BTN:
        b = Button(text="", parent=camera.ui, model="quad", color=color.white, highlight_color=color.rgb32(255, 240, 200), z=0.008)
        b._bubble_skip = True
        b.on_click = Func(_press, name)
        b.tip082 = _tip("hud:b:" + name)
        _ST["seg"]["b:" + name] = {"ent": b, "val": None, "cache": {}}
    _hide_old()


def _press(name):
    try:
        _g("play_sfx")("ui_click")
    except Exception:
        pass
    if name == "Goals":
        _g("open_standings")()
    elif name == "Stats":
        _g("open_stat_sheet")("You")
    elif name == "Sound":
        u2 = _g("_UI072")
        ic = next((i for i in (u2._STATE.get("icons") if u2 else []) if i["kind"] == "sound"), None)
        if ic is not None and callable(ic["btn"].on_click):
            ic["btn"].on_click()
    else:
        u16 = sys.modules.get("grindline_ui0716")
        if u16 is not None:
            u16.open_pause()


def _hide_old():
    """The old bar's pieces go under a parent that is off: other files may write to them, and nobody sees them."""
    off = _ST["off"]
    ents = [_g(n) for n in ("top_bar", "hud_title", "_hud_title_pill16", "hrs_rim_pill", "hrs_pill_bg", "hrs_icon", "hrs_rim", "hrs_bg", "hrs_std",
                            "hrs_ot", "hrs_ghost", "hrs_divider", "hrs_txt", "vol_btn_rim", "vol_btn", "vol_txt", "vol_track_bg", "vol_track_fill",
                            "vol_knob_rim", "vol_knob", "mute_btn_rim")]
    for m in (_g("meter_widgets") or {}).values():
        ents += [m.get(k) for k in ("btn", "rim", "icon", "txt", "arrow", "delta_txt", "track", "bar", "tick")]
    u2 = _g("_UI072")
    if u2 is not None:
        ents += [gr["bg"] for gr in u2._STATE.get("groups") or []]
        for ic in u2._STATE.get("icons") or []:
            ents += [ic["btn"], ic["dot"]]
    for e in ents:
        try:
            if e is not None and e.parent is not off:
                e.parent = off
        except Exception:
            pass
    _ST["checks"]["old_pieces_off"] = len([e for e in ents if e is not None])


def _place():
    s = _squeeze()
    a = _aspect()
    y0 = 0.5 - Y_BAR / 1080.0
    pw = int(round(a * 1080)) - 16
    if _ST.get("pw") != pw:
        _ST["pw"] = pw
        _ST["panel"].texture = _tex(_panel_pil(pw))
        _ST["panel"].scale = (pw / 1080.0, (H_BAR + 8) / 1080.0)
        _ST["panel"].position = (0, y0 - (H_BAR + 8) / 2160.0, 0.030)
        for k, (px, w) in SEG.items():
            e = _ST["seg"][k]["ent"]
            e.scale = (w / 1080.0 * s, 106 / 1080.0 * s)
            e.position = (_x(px + w / 2.0), y0 - (H_BAR / 2.0) / 1080.0, 0.010)
        for n, px in BTN:
            e = _ST["seg"]["b:" + n]["ent"]
            e.scale = (64 / 1080.0 * s, 98 / 1080.0 * s)
            e.position = (_x(px + 32), y0 - (H_BAR / 2.0) / 1080.0, 0.008)
    # the paper's running line and the players' list move up into the room that the old bar took
    u2 = _g("_UI072")
    b = (u2._STATE.get("band") if u2 is not None else None)
    if isinstance(b, dict):
        u2.BAND_Y = BAND_Y
        for k in ("edge", "band", "txt", "chip", "chip_shadow", "chip_txt"):
            if b.get(k) is not None:
                b[k].y = BAND_Y
    u4 = _g("_UI074")
    if u4 is not None and hasattr(u4, "_layout_roster"):
        u4._roster_top = lambda: ROSTER_Y
        r = u4._ST.get("roster") or {}
        for k, dy in (("hdr_bg", 0.0), ("hdr", 0.001), ("hint", 0.001), ("save_btn", 0.0), ("save_txt", 0.001)):
            if r.get(k) is not None:
                r[k].y = ROSTER_Y + dy
        try:
            u4._layout_roster()
        except Exception:
            pass


def _signed(n, money=False):
    n = int(round(n))
    if n == 0:
        return ""
    return ("+" if n > 0 else "-") + ("$" if money else "") + f"{abs(n):,}"


def _values():
    ls, gp = _g("LATEST_STATE"), _g("gp")
    me = gp.PLAY.get("me")
    data, prices, deeds = ls.get("data"), ls.get("prices"), ls.get("deeds_by_id")
    if me is None or not prices or not deeds:
        blank = {"big": "0", "change": "", "bar": 0.0}
        return {"who": ("GRINDLINE", "Crosstown", "A year in the city"), "cash": {"big": "$0", "note": ""}, "clout": dict(blank), "cred": dict(blank),
                "joy": dict(blank), "hours": {"big": "", "note": "after your move"}}
    wk = int(ls.get("week") or 1)
    m = me.meters(data, prices, deeds)
    if _ST["open"].get("wk") != (id(me), wk):
        _ST["open"] = {"wk": (id(me), wk), "cash": float(me.cash), "m": dict(m)}
    op = _ST["open"]
    _mon = gp.PLAY.get("monday_cash")                       # PC-Ops: "+$550" in the window and +$300 up here, because Auto-Invest and food were in it too
    if _mon and _mon[0] == wk:
        op["cash"] = _mon[1]
    weeks, total = f"Week {wk} of 24", 24
    mode = ls.get("mode")
    if mode:
        import grindline_modes as gm
        weeks = f"Week {wk}" if gm.is_endless(mode) else f"Week {wk} of {int(mode.get('weeks') or 24)}"
        if gm.is_endless(mode):
            weeks += f", score {gm.score(me, data, prices, deeds)}"
    sp = (_g("SPACE_BY_IDX") or {}).get(int(me.pos) % int(_g("BOARD_N", 40)), {})
    title = str(me.path["titles"][me.tier - 1])
    pt = {}
    try:
        pt = (gp.stat_sheet("You") or {}).get("promo_targets") or {}
    except Exception:
        pt = {}
    worth = m["bankroll"] * 130
    try:
        worth = me.net_worth(prices, deeds)
    except Exception:
        pass
    out = {"who": (weeks, f"{title}, tier {me.tier}", f"At {sp.get('name') or sp.get('short') or 'home'}"),
           "cash": {"big": f"${me.cash:,.0f}" if me.cash >= 0 else f"-${-me.cash:,.0f}", "change": _signed(me.cash - op["cash"], True) if abs(me.cash - op["cash"]) < 10000 else "",
                    "note": f"worth ${worth:,.0f}", "big_bad": me.cash < 0}}
    ch81 = out["cash"]["change"]
    if len(out["cash"]["big"]) + len(ch81) > 13 and abs(me.cash - op["cash"]) >= 1000:          # hand play, week 24: "$21,237 +$1,1" ran out of its box
        out["cash"]["change"] = ch81[0] + f"${abs(me.cash - op['cash']) / 1000:.1f}k"
    for key, mk in (("clout", "clout"), ("cred", "credentials"), ("joy", "joy")):
        val = max(0, min(100, int(m[mk])))
        t = pt.get(mk) if key != "joy" else None
        v = {"big": f"{val}", "change": _signed(val - int(op["m"].get(mk, val))), "bar": val / 100.0}
        if t and 0 < int(t) <= 100:
            v["need"] = int(t) / 100.0
        full = val >= 100 or (key == "clout" and int(getattr(me, "standing", 0) or 0) >= 30)
        if key in ("clout", "joy"):                          # today's top: what the meter shows plus the room it has left
            try:
                rl = gp.RL.on()
                if rl is not None:
                    left = int(rl.room(me, key))
                    v["top"] = min(100, val + left) / 100.0
                    full = full or left <= 0
            except Exception:
                pass
        if full and (not v["change"] or key == "joy"):       # Oracle, week 5: Joy stopped at 63, and the week's change hid the word for it
            v["big"], v["change"] = f"{val} full", ""
        if key == "joy" and val < 25:
            v["warn"] = True
        out[key] = v
    out["hours"] = _hours()
    return out


def _hours():
    ls = _g("LATEST_STATE")
    if ls.get("hours_week") != ls.get("week"):
        return {"big": "", "note": "after your move"}
    hs, hb = int(ls.get("hours_spent", 0)), max(1, int(ls.get("hours", 40)))
    hm = max(hb, int(ls.get("max_spendable", 48)))
    left, extra = hb - hs, hm - hb
    ch, ok = _ST["prev"]
    if ch and ch > 0:
        after = left - ch
        if not ok or hs + ch > hm:
            return {"name": f"Needs {ch} hour{'' if ch == 1 else 's'}", "big": f"{max(0, left)}h left", "big_bad": True, "bar": max(0, left) / hb}
        if after < 0:
            try:
                b = int(_g("overtime_burnout_0717")(ch))
            except Exception:
                b = 1
            return {"name": "Overtime" + (f": {b} Burnout" if b else ""), "big": f"{max(0, left)}h - {ch}h", "big_bad": True, "bar": 0.0,
                    "ghost": (0.0, max(0.12, max(0, left) / hb)), "ghost_bad": True}
        return {"name": "Hours after it", "big": f"{after}h", "change": f"-{ch}h", "bar": after / hb, "ghost": (after / hb, left / hb)}
    if left <= 0:
        return {"name": "Hours left", "big": "0h", "bar": 0.0, "change": f"+{max(0, hm - hs)}h extra" if hm > hs else ""}
    return {"big": f"{left}h", "bar": left / hb}


def refresh():
    if not _ST["seg"]:
        return
    try:
        vals = _values()
    except Exception as exc:
        if not _ST.get("said"):
            _ST["said"] = True
            print(f"[grindline_ui0717_table] top bar: {exc}")
        return
    _set("who", vals["who"], lambda: _who_pil(SEG["who"][1], *vals["who"]))
    for k in ("cash", "clout", "cred", "joy", "hours"):
        v = vals[k]
        _set(k, tuple(sorted((a, b) for a, b in v.items())), lambda k=k, v=v: _meter_pil(SEG[k][1], k, v))
    u2 = _g("_UI072")
    off = bool(u2._muted()) if u2 is not None else False
    for n, _px in BTN:
        o = off and n == "Sound"
        _set("b:" + n, (n, o), lambda n=n, o=o: _button_pil(n, o))
    _ST["vals"] = vals


# ------------------------------------------------------------------------------------------------ the cards in the hand
ART_DIRS = (("cards_banner_v3", "banner"), ("cards_base_v2", "banner"), ("cards_role", "banner"), ("cards_kawaii", "kawaii"))   # 0.8.2: the old drawn cards last
CROP = {"kawaii": (134 / 744.0, 216 / 1039.0, 610 / 744.0, 510 / 1039.0), "banner": (0.10, 0.235, 0.90, 0.76)}


# GEM-716: paintings whose people sit low in the picture; the window looks a little further down for these
LOW = {"c_inbox", "c_library", "c_movie", "c_yes", "c_survey", "c_volunteer", "i_ooo", "p_finance_3", "p_creator_3",
       "p_entrepreneur_4", "sig_ent_4", "sig_cre_4", "u_automate", "r_poach", "r_restructure"}


# 0.8.2: and the ones whose heads are close under the ribbon; the window starts right below it for these
HIGH = {"c_dogwalk", "c_reply", "c_boundaries", "p_corporate_3", "p_entrepreneur_1", "p_entrepreneur_3", "p_healthcare_2", "p_healthcare_3",
        "p_hospitality_4", "sig_health_6", "sig_trades_4", "sig_trades_6", "sig_cre_2", "sig_ent_2", "sig_hosp_6", "u_streamline", "u_mentor"}


def painting(card):
    """(the whole painting, its file name, its kind) for a card, or None where only the drawn cat is here."""
    from PIL import Image
    cid = str((card or {}).get("id", "")).lower()
    if cid in _ST.setdefault("whole", {}):
        return _ST["whole"][cid]
    here = os.path.dirname(os.path.abspath(__file__))
    got = None
    for base in (_g("SEARCH_DIRS") or [here]):
        for d, style in ART_DIRS:
            for n in [cid] + [n for n in ((_g("FULL_ART_ALIASES") or {}).get(cid), HC.ALIAS.get(cid)) if n]:
                for fn in (n + ".png", "card_" + n + ".png"):
                    p = os.path.join(base, "art", d, fn)
                    if got is None and n and os.path.isfile(p):
                        try:
                            got = (Image.open(p).convert("RGB"), n, style)
                        except Exception:
                            got = None
        if got:
            break
    _ST["whole"][cid] = got
    return got


def big_picture(card, act=""):
    """What fills the picture window of the large card: a function of the window's size, or None (the drawn cat stays)."""
    from PIL import Image
    got = painting(card)
    if got is None:
        return None
    src, name, style = got

    def _fit(w, h):
        if style == "kawaii":
            c = CROP["kawaii"]
            x0, x1, y0, y1 = src.width * c[0], src.width * c[2], src.height * c[1], src.height * c[3]
            mid = 0.5
        else:                       # below the painted banner, inside the painted frame
            tall = src.height / src.width > 1.42
            x0, x1, y1 = src.width * 0.10, src.width * 0.90, src.height * 0.94
            y0 = src.height * (0.335 if tall else 0.29)
            key = name[5:] if name.startswith("card_") else name
            mid = 0.42 if key in LOW else 0.0 if key in HIGH else 0.24      # 0.8.2: the person in the middle, not at the foot
        k = min((x1 - x0) / w, (y1 - y0) / h)
        cw, ch_ = w * k, h * k
        cx = (x0 + x1) / 2
        top = y0 + ((y1 - y0) - ch_) * mid
        return src.crop((int(cx - cw / 2), int(top), int(cx + cw / 2), int(top + ch_))).resize((w, h), Image.LANCZOS)
    return _fit


def _pic(card, act):
    """The card's painting, cut to its picture; the type's cat where no painting is here."""
    from PIL import Image
    cid = str(card.get("id", "")).lower()
    if (cid, act) in _ST["pic"]:
        return _ST["pic"][(cid, act)]
    here = os.path.dirname(os.path.abspath(__file__))
    names = [cid] + [n for n in ((_g("FULL_ART_ALIASES") or {}).get(cid), HC.ALIAS.get(cid)) if n]
    im = None
    for base in (_g("SEARCH_DIRS") or [here]):
        for d, style in ART_DIRS:
            for n in names:
                for fn in (n + ".png", "card_" + n + ".png"):
                    p = os.path.join(base, "art", d, fn)
                    if im is None and n and os.path.isfile(p):
                        try:
                            src = Image.open(p).convert("RGB")
                            c = CROP[style]
                            im = src.crop((int(src.width * c[0]), int(src.height * c[1]), int(src.width * c[2]), int(src.height * c[3])))
                        except Exception:
                            im = None
        if im is not None:
            _ST["painted"].add((cid, act))
            break
    if im is None:
        try:
            face = _g("paint_rack_face_0716")(card, act=act).convert("RGBA")
            face = face.crop((64, 276, 416, 474))
            face = _clear_cream(face)
            band = HC.TYPE.get(str(card.get("type") or act or "perk").lower(), HC.TYPE["perk"])
            im = Image.new("RGB", face.size, tuple(int(c * 0.16 + 214) for c in band))
            im.paste(face, (0, 0), face)
        except Exception:
            im = None
    _ST["pic"][(cid, act)] = im
    return im


def _clear_cream(im):
    """The rack face's cream ground, taken out so that the cat stands on its type's colour."""
    from PIL import ImageDraw
    for xy in ((2, 2), (im.width - 3, 2), (2, im.height - 3), (im.width - 3, im.height - 3)):
        if im.getpixel(xy)[3]:
            ImageDraw.floodfill(im, xy, (0, 0, 0, 0), thresh=40)
    return im


def special_words(card):
    """What a card is really for, when that is not a plain "+$" or "+Joy": (first line, second line)."""
    c = card or {}
    n = lambda k: int(c.get(k) or 0)
    many = lambda k, one, more: one if n(k) == 1 else more.format(n(k))
    top = ""
    if n("passive_weekly"):
        top = f"+${n('passive_weekly')} every week"
    elif n("retire"):
        top = many("retire", "Retire 1 card", "Retire {} cards")
    elif c.get("cash_d20") or (c.get("cash_d6") and not c.get("clout")):
        v = c.get("cash_d20") or c.get("cash_d6")
        top = f"Roll to win ${max(v.values() if isinstance(v, dict) else v):,}"
    elif n("hand_size_perm"):
        top = "+1 card every week"
    elif c.get("replay"):
        top = "Copy a card"
    elif isinstance(c.get("check"), dict):
        w = c.get("on_win") or {}
        top = "Roll for lower rent" if w.get("rent_delta") else "Roll for a raise" if w.get("pay_mult_perm") else ""
    elif n("standard_shift_bonus"):
        top = f"Shifts pay +${n('standard_shift_bonus')}"
    elif c.get("interview_auto"):
        top = "A sure interview"
    elif c.get("tier_jump"):
        top = "Skip a tier"
        try:                                    # 0.8.0 step 3 (Oracle, week 11): it promised a tier when it could not give one
            gp = _g("gp")
            top = gp.DECK.jump_needs(gp.PLAY["me"], c) or top
        except Exception:
            pass
    elif c.get("change_path"):
        top = "Change your job"
    elif c.get("spend_remaining_hours"):
        top = f"${n('cash_per_hour')} an hour left"
    elif n("crash_profit"):
        top = f"+${n('crash_profit')} in a crash"
    elif c.get("skip_week"):
        top = "A week off"
    elif n("shred") >= 50:
        top = "Clear all clutter"
    low = ""
    if n("draw"):
        low = many("draw", "Draw 1 card", "Draw {} cards")
    elif c.get("peek_market"):
        low = "See next week"
    elif c.get("no_hangry"):
        low = "No Hangry"
    elif n("interview_bonus"):
        low = f"+{n('interview_bonus')} next interview"
    elif c.get("ignore_flaws"):
        low = "No gear flaws"
    return top, low


def aim_words(card):
    """Cards aimed at a rival, cards that answer one, and cards for the commute: what each does, in three words or so."""
    c = card or {}
    if c.get("counter"):
        return {"reverse": "Sends a card back", "immune": "Nobody can aim at you"}.get(c["counter"], "Blocks a card")
    st, sb, mv, tx = c.get("steal") or {}, c.get("sabotage") or {}, c.get("move") or {}, str(c.get("text") or "")
    if st:
        for k, f in (("cash", "Take ${}"), ("clout", "Take {} Clout"), ("joy", "Take {} Joy"), ("passive", "Take ${} a week")):
            if st.get(k):
                return f.format(st[k])
        return "Swap a card" if st.get("card_swap") else ""
    if sb:
        if sb.get("clutter"):
            return "Give 1 Burnout" if sb["clutter"] == "burnout" else "Give a rival a bill"
        if sb.get("hours_next_week"):
            return f"Rival: {sb['hours_next_week']} hour" + ("" if abs(int(sb["hours_next_week"])) == 1 else "s")
        if sb.get("all_clout"):
            return f"Rivals: {sb['all_clout']} Clout"
        return "Rival drops a card" if sb.get("discard") else "Harder interview" if sb.get("interview") else ""
    if mv:
        to = mv.get("to")
        if to:
            return {"any": "Go anywhere", "any_in_district": "Go in your district", "next_payday": "Go to Payday", "salesman": "Go to Barnaby"}.get(to, "")
        for k, w in (("choose", "Move 1, 2 or 3"), ("stay", "Stay put"), ("shortcut_reach", "A sure shortcut"), ("swap_with_rival", "Swap places"),
                     ("rival_back", "Rival goes back 3"), ("plant_trap", "Give 1 Chores card")):
            if mv.get(k):
                return w
        return ""
    m = re.search(r"[Ee]very rival (?:pays you|chips in) \$(\d+)", tx)
    if m:
        return f"${m.group(1)} from each rival"
    m = re.search(r"[Pp]ay a rival \$(\d+)", tx)
    if m:
        return f"Pay ${m.group(1)}, " + ("Draw 2 cards" if c.get("draw") else "blocks a card")
    if "double rent" in tx:
        return "Double rent for you"
    if c.get("both_gain"):
        return "+3 Clout each"
    return ""


def effect_words(eff, act="", card=None, ch=0):
    if act in ("aim", "move", "rival") or str((card or {}).get("type")) in ("rival", "move"):
        aw = aim_words(card)
        if aw:
            return aw
    words = _plain_words(eff, act, card, ch)
    if act in ("shift", "study", "item", "promise", "milestone", "clutter", "aim"):
        return words
    top, low = special_words(card)
    parts = [x for x in words.split(", ") if x and x not in ("Read me", "read it") and not (x.startswith("-") and (top or low))]
    if top:
        parts = [top] + [x for x in parts if x.startswith("+") and x not in top][:1]
    if low and len(parts) < 2:
        parts.append(low)
    return ", ".join(parts[:2]) or words


def card_words(card):
    """The same words for a card that is not in the hand, from its own numbers."""
    c = card or {}
    ty = str(c.get("type") or "")
    if ty == "shift":
        return "A shift" + (f", {round(float(c.get('pay_mult') or 1) * 100)}% pay" if c.get("pay_mult") else "")
    if ty == "study":
        return "One study step"
    b = []
    if c.get("cash"):
        b.append(("+$" if int(c["cash"]) > 0 else "-$") + str(abs(int(c["cash"]))))
    b += [f"{int(c[k]):+d} {n}" for k, n in (("clout", "Clout"), ("joy", "Joy"), ("cred", "Cred")) if c.get(k)]
    if c.get("shred") and int(c["shred"]) < 50:
        b.append(f"Shred {c['shred']}")
    if c.get("bonus_hours"):
        b.append(f"+{c['bonus_hours']}h")
    if c.get("burnout_cost"):
        b.append(f"+{c['burnout_cost']} Burn")
    w = effect_words(" ".join(b) or "READ ME", ty, c)
    return "" if w == "Read me" else w


def _plain_words(eff, act="", card=None, ch=0):
    """"+$240 +1Burn" is not a sentence to a twelve-year-old. The same facts in words, at most two parts."""
    card = card or {}
    e = str(eff or "").replace("!", "").strip()
    if e == "USE ITEM":
        return "Use it"
    m = re.match(r"^\+(\$[\d,]+) Full$", e)
    if m:
        return f"+{m.group(1)}, meter is full"
    m = re.match(r"^\+(\$[\d,]+) Track (\d)/2$", e)
    if m:
        return f"+{m.group(1)}, study step {m.group(2)} of 2"
    m = re.match(r"^(.*) \+Close$", e)
    if m:
        return f"Closer to {m.group(1)}"
    m = re.match(r"^Dream (\d+)/(\d+)$", e)
    if m:
        return f"Dream, step {m.group(1)} of {m.group(2)}"
    if e == "Shred Self":
        return "Clear it away"
    m = re.match(r"^-(\$[\d,]+) Shred$", e)
    if m:
        return f"Pay {m.group(1)}, it's gone"
    out = []
    for t in re.findall(r"[+-]\$[\d,]+|[+-]\d+ ?Burn|[+-]\d+ (?:Clout|Joy|Cred)\b|[+-]\d+h|Shred \d+", e):
        n = re.sub(r"[^\d]", "", t)
        if "Burn" in t:
            out.append(f"{n} Burnout")
        elif t.endswith("Cred"):
            out.append(t)
        elif re.match(r"^[+-]\d+h$", t):
            out.append(f"{t[0]}{n} hour" + ("" if n == "1" else "s"))
        elif t.startswith("Shred"):
            out.append(f"Clear {n} clutter")
        else:
            out.append(t)
    if out and all(t.startswith("-") for t in out):
        return ", ".join(out[:1] + ["read it"])          # only a price is known: the rest is on the big card
    if out:
        return ", ".join(out[:2])
    if e and e == e.upper() and not any(c.isdigit() for c in e):
        return "Read me"
    return e


def _why_words(reason, ch):
    r = str(reason or "")
    low = r.lower()
    if "already played" in low:
        return "done", "Played"
    if "before spending" in low:
        return "no", "Play it first in a week"
    if "studied" in low:
        return "no", "One class a week"
    m = re.search(r"\$[\d,]+", r)
    if low.startswith("opens in week") or re.match(r"needs \d+ (credentials|clout)", low):       # The Poach
        return "no", r.rstrip(".")
    if low.startswith("needs cash in hand"):
        return "no", "Needs cash"
    if "hour" in low:
        return "no", f"Needs {ch} hour{'' if ch == 1 else 's'}"
    if m:
        return "no", f"Needs {m.group(0)}"
    if "cash" in low or "money" in low:
        return "no", "Not enough cash"
    return "no", "Not now"


def _card_pil(card, act, name, ch, words, state):
    ctype = str(card.get("type") or act or "shift").lower()
    if act in ("promise", "milestone", "item", "clutter"):
        ctype = act
    miss = []
    im = HC.hand_card(_pic(card, act), _fpath(), card.get("id"), ctype, name, int(ch), words, state=state, scale=3, misses=miss)
    if miss:
        _ST["checks"]["card_words_too_long"] += [x for x in miss if x not in _ST["checks"]["card_words_too_long"]]
    return im


def _wrap_big_face():
    """The large card shows the painting the hand shows, where there is one (it kept the drawn cat)."""
    orig = _g("paint_procedural_kawaii_card_pil")
    if not callable(orig) or getattr(orig, "_ui0717t", False):
        return

    def _paint(card, *a, **k):
        act = str(k.get("act") or (a[0] if a and isinstance(a[0], str) else "") or (card or {}).get("type") or "")
        try:
            k["painted"] = big_picture(card, act)
        except Exception as exc:
            _ST["checks"]["big_face_error"] = str(exc)
        return orig(card, *a, **k)
    _paint._ui0717t = True
    for f in ("_ui0717p",):
        if getattr(orig, f, False):
            setattr(_paint, f, True)
    _G["paint_procedural_kawaii_card_pil"] = _paint


def _round_rim():
    if "rim" not in _ST:
        from PIL import Image, ImageDraw
        im = Image.new("RGBA", (438, 603), (0, 0, 0, 0))
        ImageDraw.Draw(im).rounded_rectangle([0, 0, 437, 602], 42, fill=(255, 255, 255, 255))
        _ST["rim"] = _tex(im)
    return _ST["rim"]


def redraw_hand():
    ents = _g("tray_entries") or []
    for ent in ents:
        try:
            card, act = ent.get("card") or {}, ent.get("act") or ""
            if ent["playable"]:
                state, words = ("over" if ent.get("ot") else "play"), effect_words(ent.get("eff"), act, card, ent["ch"])
                if act == "milestone" and int(ent.get("cc") or 0) > 0:
                    words = f"Costs ${int(ent['cc']):,}, dream step"
            else:
                state, words = _why_words(ent.get("reason"), ent["ch"])
                if state == "no" and re.match(r"(?i)reaction|plays during", str(ent.get("reason") or "")):
                    words = aim_words(card) or words          # it waits in the hand; what it will do matters more than "Not now"
            seen = _ST.setdefault("hours_seen", {})
            hrs = seen.get(ent["name"], ent["ch"]) if state == "done" else ent["ch"]      # a played card keeps the hours it took
            if ent["playable"]:
                seen[ent["name"]] = ent["ch"]
            key = (str(card.get("id")), act, ent["name"], int(hrs), words, state)
            if key not in _ST["cards"]:
                if len(_ST["cards"]) > 160:
                    _ST["cards"].clear()
                _ST["cards"][key] = _tex(_card_pil(card, act, _g("_no_bang")(ent["name"]), hrs, words, state))
            b = ent["btn"]
            b.texture = _ST["cards"][key]
            b.color = color.white
            b.highlight_color = color.white
            w = float(b.scale_x)
            b.scale = (w, w * 193.0 / 138.0)
            ent["rim"].texture = _round_rim()
            ent["rim"].scale = (w + 0.010, w * 193.0 / 138.0 + 0.010)
            ent["badge_bg"].enabled = ent["badge_txt"].enabled = False
            ent["words"] = words
        except Exception as exc:
            print(f"[grindline_ui0717_table] card {ent.get('name')}: {exc}")
    _ST["checks"]["cards_drawn"] = len(ents)


def _wrap(name, after, before=None):
    f = _g(name)
    if not callable(f):
        print(f"[grindline_ui0717_table] {name} is not there")
        return

    def _w(*a, **k):
        if before is not None:
            before(*a, **k)
        r = f(*a, **k)
        after()
        return r
    _w.__name__ = name
    _G[name] = _w


def install(g):
    global _G
    _G = g
    _wrap_big_face()
    _build()
    _place()
    refresh()

    def _prev(ch=0, playable=True, *_a, **_k):
        _ST["prev"] = (int(ch or 0), bool(playable))
    _wrap("relayout_hud", _place)
    _wrap("refresh_board_and_hud", lambda: (_place(), refresh()))
    _wrap("update_hours_bar_and_ghost", refresh, before=lambda preview_ch=0, playable=True: _prev(preview_ch, playable))
    _wrap("build_hand_ui", lambda: (redraw_hand(), _place(), refresh()))
    _wrap("toggle_audio_mute", refresh)
