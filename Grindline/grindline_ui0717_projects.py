"""GRINDLINE 0.7.17 windows for Weekend Projects and Rival Favors, and the signposts (Road Watch, Promotion ready...).

The rules live in grindline_projects0717.py; the sentences of the signposts in grindline_ux0713.py. This file only draws:
  windows   project_pick, desk_projects, project_done, favor_offer, favor_result (open_structured_menu_ui is wrapped)
  button    "Projects" in the Market, and the O key
  signs     a small stack of lines over the hand on the left: project pips, Road Watch, the tie-break
Pictures: art/ui_0715 (Prism). A missing picture becomes a plain tile with its name's first letters.
Nothing here sets a texture or a text every frame: signs are rebuilt only when their words change.
"""
import os
import sys

from ursina import Button, Entity, Func, Text, Texture, camera, color

HERE = os.path.dirname(os.path.abspath(__file__))
_G = {}
_ST = {"tex": {}, "signs": None, "sign_key": None, "checks": {}, "tick": 0}
WINDOWS = ("project_pick", "desk_projects", "project_done", "favor_offer", "favor_result")
INK = color.rgb32(48, 32, 20)
SOFT = color.rgb32(92, 66, 46)
GREEN = color.rgb32(24, 104, 62)
AMBER = color.rgb32(122, 72, 8)
CREAM = color.rgb32(255, 251, 240)
TILE = {"Southside": (252, 224, 204), "Northgate": (214, 236, 218), "Midtown": (222, 226, 244), "Harborline": (252, 236, 196)}
KIND = ("projects", "Projects [O]", "Side projects that end in a card to keep", (150, 206, 176))


def _g(k, d=None):
    return _G.get(k, d)


def _part():
    r = getattr(_g("gp"), "R17", None)
    return r.get("projects") if r is not None else None


def _me():
    return _g("gp").PLAY.get("me")


# --------------------------------------------------------------------------------------------------- pictures
def _tex(im):
    t = Texture(im)
    try:
        t.filtering = "mipmap"
    except Exception:
        pass
    return t


def _round_pil(w, h, rgb, r=0.10, line=(120, 86, 56), edge=5):
    """A rounded sheet, painted once for each size and colour."""
    from PIL import Image, ImageDraw
    k = 700.0 / max(w, h)
    W, H = max(8, int(w * k)), max(8, int(h * k))
    im = Image.new("RGBA", (W * 2, H * 2), (0, 0, 0, 0))
    ImageDraw.Draw(im).rounded_rectangle((2, 2, W * 2 - 3, H * 2 - 3), radius=int(min(W, H) * 2 * r), fill=tuple(rgb) + (255,),
                                         outline=tuple(line) + (255,) if line else None, width=edge)
    return im.resize((W, H), Image.LANCZOS)


def _sheet(w, h, x, y, rgb, z=0.008, r=0.08, line=(150, 112, 74)):
    k = ("sheet", round(w, 3), round(h, 3), tuple(rgb), r, line)
    if k not in _ST["tex"]:
        _ST["tex"][k] = _tex(_round_pil(w, h, rgb, r, line))
    return _g("_add_modal_box")(w, h, x, y, z=z, fill=color.white, tex=_ST["tex"][k])


def _art_pil(rel, name=""):
    from PIL import Image, ImageDraw
    p = os.path.join(HERE, str(rel or ""))
    if rel and os.path.isfile(p):
        try:
            return Image.open(p).convert("RGBA")
        except Exception:
            pass
    im = Image.new("RGBA", (256, 256), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((20, 20, 236, 236), radius=48, fill=(255, 240, 214, 255), outline=(150, 112, 74, 255), width=6)
    ini = "".join(w[0] for w in str(name).split()[:2]).upper() or "?"
    try:
        d.text((128, 128), ini, fill=(72, 52, 38, 255), anchor="mm", font=_g("_load_ui_font")(92, bold=True))
    except Exception:
        d.text((112, 118), ini, fill=(72, 52, 38, 255))
    return im


def _art(rel, name=""):
    k = ("art", rel, name)
    if k not in _ST["tex"]:
        _ST["tex"][k] = _tex(_art_pil(rel, name))
    return _ST["tex"][k]


def _pic(rel, name, x, y, s, z=-0.004):
    e = Entity(parent=_g("modal_root"), model="quad", texture=_art(rel, name), scale=(s, s), position=(x, y, z), color=color.white, unlit=True)
    _g("modal_btns").append(e)
    return e


def _pip_tex(on):
    k = ("pip", on)
    if k not in _ST["tex"]:
        from PIL import Image, ImageDraw
        im = Image.new("RGBA", (256, 256), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.ellipse((12, 12, 244, 244), fill=(86, 186, 116, 255) if on else (255, 250, 236, 255), outline=(48, 32, 20, 255), width=14)
        if on:
            d.line((72, 132, 114, 174, 188, 88), fill=(255, 255, 255, 255), width=26, joint="curve")
        _ST["tex"][k] = _tex(im.resize((128, 128), Image.LANCZOS))
    return _ST["tex"][k]


NAMES = ("Midtown", "Southside", "Northgate", "Harborline", "Crosstown", "CrossCoin", "CloudBox", "BeanCo", "MediLoop",
         "Sloane", "Mercer", "Canal", "Bodega", "PM", "Monday")


def _paper_words(headline):
    """The paper prints in capitals; a window line reads better in small letters, with the names kept."""
    import re
    t = str(headline or "").capitalize()
    for n in NAMES:
        t = re.sub(r"\b" + n + r"\b", n, t, flags=re.I)
    return re.sub(r"([:;] |^')([a-z])", lambda m: m.group(1) + m.group(2).upper(), t)


# --------------------------------------------------------------------------------------------------- window helpers
def _txt(s, x, y, scale=0.62, origin=(-0.5, 0), col=None, bold=False, italic=False, width=None):
    """Text wrapped to `width`. Returns (entity, height it takes)."""
    s = _g("_no_bang")(str(s or ""))
    lines = _g("wrap_to_width_0716")(s, width, scale, bold) if width else [s]
    t = _g("_add_modal_txt")("\n".join(lines), x, y, scale=scale, origin=origin, col=col or INK, bold=bold, italic=italic, colorize=False)
    t.scale = scale                                    # the size asked for: a line high up on the left is not a title here
    return t, len(lines) * Text.size * scale * 1.12


def _frame(menu, W, H):
    """The clean frame of 0.7.16, a title at its top, the red X in its corner. Returns the y under the title."""
    g = _G
    g["clear_modal_ui"]()
    ls = g["LATEST_STATE"]
    ls["waiting_modal"], ls["heart_text_active"], ls["num_input_buf"] = True, False, ""
    g["modal_title"].text = g["modal_body"].text = ""
    tex = None
    u2 = sys.modules.get("grindline_ui072")
    try:
        tex = u2.frame_tex(W, H, 0.0)
    except Exception:
        tex = (g.get("UI_KIT_TEX") or {}).get("panel_large")
    if H > 0.84:                                       # a tall window stands in the middle, or its foot leaves the screen
        g["modal_root"].y = 0.0
    g["_add_modal_box"](W, H, 0.0, 0.0, z=0.018, fill=color.white if tex else color.rgb32(246, 239, 224), tex=tex)
    title = g["_no_bang"](menu.get("title") or "")
    g["_add_modal_txt"](title, 0.0, H * 0.5 - 0.072, scale=0.90, origin=(0, 0), col=INK, bold=True, colorize=False)
    return H * 0.5 - 0.110


def _close_x(W, H, token=""):
    if callable(_g("add_modal_close_x")):
        _g("add_modal_close_x")(W=W, H=H, token=token)


def _finish(menu, enter=""):
    toks = {str(o.get("key", "")).lower(): str(o.get("key", "")) for o in menu.get("options") or [] if not o.get("disabled")}
    ls = _g("LATEST_STATE")
    ls["modal_tokens"] = list(toks)
    ls["modal_meta"] = {"id": menu.get("id"), "tok_map": toks, "enter_val": enter, "input_mode": "buttons"}
    _g("modal_root").enabled = True
    _ST["checks"]["last"] = menu.get("id")


def _button(o, x, y, w, h=0.060, primary=False):
    dis = bool(o.get("disabled"))
    btn, lbl = _g("_add_modal_btn")(o.get("button_label") or o.get("label"), str(o.get("key", "")), x, y, w, h,
                                    disabled=dis, reason=o.get("disabled_reason") or "", primary=primary and not dis)
    try:                                                   # the same label a size larger, still fitted to the pill
        words, sc = _g("fit_label_0716")(getattr(btn, "_full_label_0716", o.get("label")), w, h, 0.70, bold=primary and not dis)
        if sc > float(lbl.scale_x):
            _g("_apply_rich_text")(lbl, words, base_color=INK, bold=primary and not dis, colorize=False)
            lbl.scale = sc
    except Exception:
        pass
    return btn, lbl


def _pips(n, of, x, y, s=0.062, gap=0.020, parent=None):
    out = []
    for i in range(int(of)):
        e = Entity(parent=parent or _g("modal_root"), model="quad", texture=_pip_tex(i < int(n)), scale=(s, s),
                   position=(x + i * (s + gap), y, -0.012), color=color.white, unlit=True)
        out.append(e)
        if parent is None:
            _g("modal_btns").append(e)
    return out


# --------------------------------------------------------------------------------------------------- the five windows
def _w_pick(menu):
    W, H = 1.62, 0.90
    top = _frame(menu, W, H)
    _txt(menu.get("subtitle"), 0.0, top - 0.024, scale=0.66, origin=(0, 0), width=1.36)
    opts = [o for o in menu["options"] if o.get("key")]
    cw, gap, ch, y0 = 0.352, 0.012, 0.530, 0.010
    x0 = -((len(opts) - 1) * (cw + gap)) * 0.5
    for i, o in enumerate(opts):
        x = x0 + i * (cw + gap)
        _sheet(cw, ch, x, y0, TILE.get(o.get("home"), (250, 240, 222)), r=0.06)
        _sheet(cw - 0.024, 0.250, x, y0 - 0.062, (255, 252, 243), z=0.004, line=None, r=0.06)
        _pic(o.get("art"), o["label"], x, y0 + 0.158, 0.205)
        _txt(o["label"], x, y0 + 0.040, scale=0.66, origin=(0, 0), bold=True, width=cw - 0.03)
        _txt("You have made this one" if o.get("disabled") else "You are here, so it is free" if o.get("here") else f"Home: {o.get('home')}", x, y0 + 0.012, scale=0.60, origin=(0, 0),
             col=GREEN if o.get("here") else AMBER, bold=bool(o.get("here")))
        _txt(f"{o.get('bonus')}, and this card:", x, y0 - 0.026, scale=0.60, origin=(0, 0), col=SOFT)
        _txt(o.get("reward"), x, y0 - 0.058, scale=0.66, origin=(0, 0), bold=True)
        _txt(o.get("reward_text"), x, y0 - 0.078, scale=0.60, origin=(0, 0.5), width=cw - 0.044)
        b = dict(o, button_label="Finished" if o.get("disabled") else "Pick this", disabled_reason="")
        _button(b, x, y0 - 0.224, cw - 0.05, 0.056, primary=True)
    leave = next((o for o in menu["options"] if not o.get("key")), None)
    if leave:
        _button(leave, 0.0, -H * 0.5 + 0.092, 0.30, 0.058)
        _close_x(W, H)
    _finish(menu)


def _w_work(menu):
    v = menu.get("project")
    W, H = (1.36, 0.72) if v else (1.10, 0.46)
    top = _frame(menu, W, H)
    bottom = -H * 0.5 + 0.088
    if not v:                                              # both projects are finished: just say so
        _t, h = _txt(menu.get("subtitle"), 0.0, top - 0.030, scale=0.72, origin=(0, 0), width=0.94)
        y = top - 0.030 - h - 0.020
        for l in menu.get("body_lines") or []:
            _t, h = _txt(l, 0.0, y, scale=0.66, origin=(0, 0), width=0.94)
            y -= h + 0.016
    else:
        done = menu.get("id") == "project_done"
        _sheet(0.400, 0.400, -0.410, 0.020, TILE.get(v["home"], (250, 240, 222)), r=0.06)
        _pic(v["art"], v["title"], -0.410, 0.022, 0.360)
        x, y, w = -0.180, top - 0.026, 0.78
        _t, h = _txt(menu.get("story") or menu.get("subtitle"), x, y, scale=0.68, origin=(-0.5, 0.5), col=SOFT, italic=True, width=w)
        y -= h + 0.056
        _pips(v["steps"], v["of"], x + 0.034, y, s=0.068)
        _txt("Finished" if done else f"{v['steps']} of {v['of']} steps done", x + 0.034 + v["of"] * 0.088 - 0.016, y, scale=0.76, bold=True,
             col=GREEN if done else INK)
        y -= 0.062
        for l in menu.get("body_lines") or []:
            _t, h = _txt(l, x, y, scale=0.66, origin=(-0.5, 0.5), width=w)
            y -= h + 0.012
        if not done and not menu.get("worked"):
            _t, h = _txt(f"{v['reward']}: {v['reward_text']}", x, y, scale=0.62, origin=(-0.5, 0.5), col=AMBER, width=w)
    act = next((o for o in menu["options"] if o.get("key")), None)
    leave = next((o for o in menu["options"] if not o.get("key")), None)
    if act:
        _button(act, 0.190, bottom, 0.70 if act.get("disabled") else 0.56, 0.066, primary=True)
    if leave:
        _button(leave, -0.410 if act else 0.0, bottom, 0.32, 0.062, primary=not act)
        _close_x(W, H)
    _finish(menu, enter=act["key"] if act and not act.get("disabled") else "")


def _portrait(who):
    """Head and shoulders of a rival, the same figure that walks the board."""
    k = ("face", who)
    if k not in _ST["tex"]:
        tex = None
        u10 = sys.modules.get("grindline_ui0710")
        try:
            st = _g("RIVAL_FACE_0717") or {}
            im, _real = u10._standee_pil(f"standee_{who.lower()}.png", st.get(who, (230, 214, 196)), who)
            tex = _tex(u10._portrait_pil(im)) if _real else None
        except Exception:
            tex = None
        _ST["tex"][k] = tex
    return _ST["tex"][k]


def _w_favor(menu):
    W, H = 1.36, 0.72
    top = _frame(menu, W, H)
    bottom = -H * 0.5 + 0.088
    who, res = menu.get("who", ""), menu.get("id") == "favor_result"
    _sheet(0.360, 0.360, -0.430, 0.036, (255, 240, 216), r=0.06)
    _pic(menu.get("art"), menu.get("title"), -0.430, 0.038, 0.330)
    x, y, w = -0.222, top - 0.022, 0.83
    face = _portrait(who)
    if face is not None:
        e = Entity(parent=_g("modal_root"), model="quad", texture=face, scale=(0.105, 0.105), position=(x + 0.052, y - 0.052, -0.006), color=color.white, unlit=True)
        _g("modal_btns").append(e)
        x, w = x + 0.122, w - 0.122
    if not res:
        _txt(f"{who} says", x, y - 0.008, scale=0.66, bold=True)
        _t, h = _txt(f"\"{menu.get('offer')}\"", x, y - 0.028, scale=0.68, origin=(-0.5, 0.5), italic=True, col=SOFT, width=w)
        y = min(y - h - 0.052, y - 0.124 if face is not None else y)
        x = -0.222
        rows = [("You give", menu.get("give"), AMBER), ("You get", ". ".join(menu.get("get") or []) + ("." if len(menu.get("get") or []) > 1 else ""), GREEN)]
        if menu.get("rival_gets"):
            rows.append((f"{who} gets", menu["rival_gets"], INK))
        measured = [len(_g("wrap_to_width_0716")(b, 0.61, 0.66, True)) for _a, b, _c in rows]
        ph = sum(n * Text.size * 0.66 * 1.12 + 0.016 for n in measured) + 0.024
        _sheet(0.840, ph, x + 0.415, y - ph * 0.5, (255, 252, 243), z=0.006, line=(196, 160, 112), r=0.10)
        yy = y - 0.018
        for a, b, col in rows:
            _txt(a, x + 0.022, yy, scale=0.66, bold=True, origin=(-0.5, 0.5))
            _t, h = _txt(b, x + 0.200, yy, scale=0.66, origin=(-0.5, 0.5), col=col, bold=True, width=0.61)
            yy -= h + 0.016
        yes, no = menu["options"][0], menu["options"][1]
        _button(yes, 0.200, bottom, 0.48, 0.066, primary=True)
        _button(no, -0.430, bottom, 0.34, 0.062)
        _close_x(W, H, str(no["key"]))
        _finish(menu, enter=None)
        _g("LATEST_STATE")["modal_meta"]["tok_map"][""] = str(no["key"])        # Esc is "No thanks"
        return
    _t, h = _txt(menu.get("subtitle"), x, y - 0.006, scale=0.68, origin=(-0.5, 0.5), italic=True, col=SOFT, width=w)
    y = min(y - h - 0.026, y - 0.124 if face is not None else y)
    x = -0.222
    tip = menu.get("tip")
    if tip:
        parts = [(f"Next Monday's paper: {_paper_words(tip.get('headline'))}", 0.66, INK, True), (tip.get("effect") or "", 0.62, INK, False),
                 (tip.get("market") or "", 0.66, AMBER, True)]
        parts = [p for p in parts if p[0]]
        ph = sum(len(_g("wrap_to_width_0716")(t, 0.79, sc, b)) * Text.size * sc * 1.12 + 0.010 for t, sc, _c, b in parts) + 0.030
        _sheet(0.840, ph, x + 0.415, y - ph * 0.5, (255, 252, 243), z=0.006, line=(196, 160, 112), r=0.10)
        yy = y - 0.018
        for t, sc, col, b in parts:
            _t, h = _txt(t, x + 0.022, yy, scale=sc, origin=(-0.5, 0.5), col=col, bold=b, width=0.79)
            yy -= h + 0.010
        y -= ph + 0.022
    for l in menu.get("lines") or []:
        _t, h = _txt(l, x, y, scale=0.68, origin=(-0.5, 0.5), width=0.83)
        y -= h + 0.010
    _button(menu["options"][0], 0.0, bottom, 0.34, 0.062, primary=True)
    _close_x(W, H)
    _finish(menu)


def _w_retire(menu):
    """Hand play, week 12: the old window showed 12 of 21 cards, so nine could never be taken out, and none said what
    it does. Every card is here now, each with the words it carries in the hand."""
    me = _me()
    cards = [c for c in me.deck + me.discard if c.get("type") != "clutter"]
    opts = [o for o in menu.get("options") or [] if str(o.get("key", ""))]
    if len(cards) != len(opts):
        raise ValueError("the list of cards moved on")
    words17 = sys.modules["grindline_ui0717_table"].card_words
    cols = 3 if len(opts) <= 24 else 4
    rows = (len(opts) + cols - 1) // cols
    W, H = 1.62, 0.93
    left = int(menu.get("left") or 1)
    menu = dict(menu, title="Take a card out of your deck for good")
    y = _frame(menu, W, H)
    _txt("With fewer cards, your best ones come round more often." + (f" You can take out {left}." if left > 1 else ""),
         0.0, y - 0.012, 0.60, origin=(0, 0))
    top, foot = y - 0.050, -H * 0.5 + 0.125
    pitch = min(0.088, (top - foot) / max(1, rows))
    cw = (W - 0.12) / cols
    order = sorted(range(len(opts)), key=lambda i: (str(cards[i].get("name") or ""), i))
    for n, i in enumerate(order):
        x = -W * 0.5 + 0.06 + cw * (n % cols + 0.5)
        yy = top - pitch * (n // cols + 0.5)
        name, does = str(cards[i].get("name") or opts[i].get("label")), card_line(words17, cards[i])
        _b, lbl = _button(dict(opts[i], button_label=name), x, yy, cw - 0.014, min(0.078, pitch - 0.006))
        if does:
            lbl.y += 0.012
            _txt(does, x, yy - 0.015, 0.54, origin=(0, 0), col=SOFT)
    _button({"key": "", "button_label": "Keep the rest"}, 0.0, -H * 0.5 + 0.072, 0.42, 0.066, primary=True)
    _finish(menu, "")
    _ST["checks"]["retire_shown"] = len(order)


def card_line(words17, c):
    try:
        return words17(c)
    except Exception:
        return ""


DRAW = {"deck_retire": _w_retire, "project_pick": _w_pick, "desk_projects": _w_work, "project_done": _w_work, "favor_offer": _w_favor, "favor_result": _w_favor}


# --------------------------------------------------------------------------------------------------- keepsake card faces
def _wrap_card_paint():
    orig = _G.get("paint_procedural_kawaii_card_pil")
    if not callable(orig) or getattr(orig, "_ui0717p", False):
        return

    def _paint(card, *a, **k):
        im = orig(card, *a, **k)
        try:
            if str(card.get("kind")) == "keepsake" and _part() is not None:
                from PIL import ImageDraw, Image
                pid = card.get("project")
                d = ImageDraw.Draw(im)
                home = _part()._proj(pid)["home_district"]
                d.rounded_rectangle([40, 112, im.width - 41, 270], radius=20, fill=TILE.get(home, (250, 240, 222)) + (255,), outline=(48, 32, 20, 255), width=4)
                p = _art_pil(_part().art(pid), card.get("name")).resize((176, 176), Image.LANCZOS)
                box = p.crop((8, 8, 168, 168)).resize((150, 150), Image.LANCZOS)
                im.alpha_composite(box, (im.width // 2 - 75, 116))
        except Exception as exc:
            _ST["checks"]["paint_error"] = str(exc)
        return im
    _paint._ui0717p = True
    _G["paint_procedural_kawaii_card_pil"] = _paint


# --------------------------------------------------------------------------------------------------- the Market button
def open_projects():
    gp, ls, part = _g("gp"), _g("LATEST_STATE") or {}, _part()
    if part is None:
        return False
    toast = _g("show_action_toast")
    if not ls.get("waiting_pick"):
        toast("Projects open on your turn, while your hand is out.", 2.2)
        return False
    o = part.desk_options(_me())[0]
    if o["disabled"]:
        toast(f"Weekend Projects: {o['reason'].lower()}.", 2.2)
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
    _g("ANS_Q").put(gdk.desk_pick("projects"))
    return True


def promotion_is_ready():
    gp, ls, me = _g("gp"), _g("LATEST_STATE") or {}, _me()
    if me is None or getattr(gp, "DESK", None) is None:
        return False
    import grindline_ux0713 as ux
    data = ls.get("data") or gp.PLAY.get("data")
    rem = int(ls.get("max_spendable", 0) or 0) - int(ls.get("hours_spent", 0) or 0)
    return bool(data) and ux.promotion_ready(me, data, ls.get("week") or 0, rem, tier_open=getattr(gp, "tier_open", None))


def _wire_market():
    u10, u3 = sys.modules.get("grindline_ui0710"), sys.modules.get("grindline_ui073")
    if u10 is None or u3 is None:
        return
    sub0, pick0, icon0, open0, desk0 = u10._market_sub, u10._market_pick, u10._icon_pil, u10.open_market, u3.open_desk

    def _sub(kind):
        if kind == "projects":
            p = _part()
            if p is None:
                return "not in this game", True
            o = p.desk_options(_me())[0]
            if o["disabled"]:
                return o["reason"].lower(), True
            h = p.hud(_me())
            if h and h["title"]:
                return f"{h['steps']} of {h['of']} done", False
            return ("pick one" if h else "all done"), False
        if kind == "career" and promotion_is_ready():
            return "Promotion ready", False
        return sub0(kind)

    def _pick(kind):
        if kind == "projects":
            u10.close_market()
            return open_projects()
        return pick0(kind)

    def _icon(kind, rgb=(160, 190, 230)):
        if kind != "projects" or os.path.isfile(os.path.join(HERE, "art", "ui_0710", "market_projects.png")):
            return icon0(kind, rgb)
        from PIL import Image, ImageDraw
        im = Image.new("RGBA", (256, 256), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.rounded_rectangle((8, 8, 248, 248), radius=56, fill=tuple(rgb) + (255,), outline=(255, 255, 255, 255), width=8)
        d.rounded_rectangle((20, 14, 236, 70), radius=30, fill=tuple(int(c + (255 - c) * .27) for c in tuple(rgb)[:3]) + (255,))
        a = _art_pil(os.path.join("art", "ui_0715", "proj_corner_truck.png"), "Projects").resize((214, 214), Image.LANCZOS)
        im.alpha_composite(a, (21, 24))
        return im

    def _open():
        kinds = [k for k in u10.MARKET_KINDS if (k[0] if isinstance(k, (tuple, list)) else k) != "projects"]
        if _part() is not None:
            kinds.insert(1, KIND)
        u10.MARKET_KINDS = kinds
        return open0()

    def _desk(kind):
        return open_projects() if kind == "projects" else desk0(kind)

    u10._market_sub, u10._market_pick, u10._icon_pil, u10.open_market, u3.open_desk = _sub, _pick, _icon, _open, _desk
    _G["open_market"], _G["open_desk"] = _open, _desk
    if isinstance(getattr(u3, "DESK_KEYS", None), dict):
        u3.DESK_KEYS["o"] = "projects"
        u3.DESK_ICON["projects"] = "Projects"
    mb = (getattr(u10, "_ST", {}) or {}).get("market_btn") or {}
    if mb.get("btn") is not None:
        mb["btn"].on_click = Func(_open)
        for c in mb["root"].children:                      # the small line under "Market [K]"
            if isinstance(c, Text) and "shops" in c.text:
                _ST["market_sub"] = c
                _ST["market_sub_words"] = c.text


# --------------------------------------------------------------------------------------------------- the signs over the hand
SIGN_H, SIGN_W, SIGN_GAP = 0.044, 0.44, 0.008


def _signs_now():
    """[(kind, text, extra)] from the bottom up."""
    gp, ls, me = _g("gp"), _g("LATEST_STATE") or {}, _me()
    if me is None or not ls.get("waiting_pick") or getattr(gp, "DESK", None) is None:
        return []
    import grindline_ux0713 as ux
    out, part = [], _part()
    if part is not None:
        h = part.hud(me)
        if h and h["title"]:
            out.append(("project", h["title"], (h["steps"], h["of"], h["worked"])))
        elif h:
            out.append(("project", "Projects [O]: pick one", None))
        tip = part.tip.get(part._sid(me))
        if tip and tip["week"] == part.week + 1:
            out.append(("tip", "Next Monday: " + tip["market"][0].lower() + tip["market"][1:], None))
    tv = getattr(gp, "TRAVELLERS", None)
    if tv is not None:
        fam = bool(getattr(getattr(gp, "G076", None), "family", False))
        safe = tv.guard_until.get(id(me), -1) >= tv.week or tv.owns(me, "cnt_bodyguard") or tv.owns(me, "cnt_bike_lock")
        halved = tv.owns(me, "cnt_accountant") or tv._insured(me)
        for _n, tid, s in ux.road_watch(me.pos, tv, gp._GB.BOARD, family_table=fam, protected=safe, has_accountant=halved)[:2]:
            out.append(("watch", "Road Watch: " + s, tid))
    if len((gp.PLAY.get("brink") or {})) >= 2:
        out.append(("brink", ux.brink_tiebreak_line(), None))
    return out


def _draw_signs(signs):
    old = _ST.get("signs")
    if old is not None:
        import grindline_ui072 as u2
        u2.destroy_tree(old)
        _ST["signs"] = None
    if not signs:
        return
    root = Entity(parent=camera.ui, z=-0.018)
    _ST["signs"] = root
    x0, y = float(_g("UI_LEFT", -0.88)) + 0.020, -0.236 + SIGN_H + SIGN_GAP + 0.003
    for kind, text, extra in signs:
        lines = _g("wrap_to_width_0716")(text, SIGN_W - 0.03, 0.60)
        pips = kind == "project" and extra
        w = max(_g("text_width_0716")(l, 0.60) for l in lines) + 0.040 + ((extra[1] * 0.032 + 0.012) if pips else 0)
        h = SIGN_H + (len(lines) - 1) * 0.018
        fill = {"project": (255, 251, 240), "tip": (226, 240, 250), "watch": (255, 226, 204), "brink": (255, 240, 200)}[kind]
        k = ("sign", round(w, 2), round(h, 3), fill)
        if k not in _ST["tex"]:
            _ST["tex"][k] = _tex(_round_pil(w, h, fill, r=0.36, line=(92, 66, 46), edge=6))
        cy = y + (h - SIGN_H) * 0.5
        b = Button(text="", parent=root, model="quad", texture=_ST["tex"][k], scale=(w, h), position=(x0 + w * 0.5, cy, 0.0),
                   color=color.white, highlight_color=color.rgb32(255, 246, 224) if kind == "project" else color.white)
        b._bubble_skip = True
        b.texture = _ST["tex"][k]
        if kind == "project":
            b.on_click = Func(open_projects)
        Text("\n".join(lines), parent=root, position=(x0 + 0.020, cy, -0.005), origin=(-0.5, 0), scale=0.60, color=INK)
        if pips:
            for e in _pips(extra[0], extra[1], x0 + w - 0.018 - extra[1] * 0.032 + 0.016, cy, s=0.026, gap=0.006, parent=root):
                e.z = -0.006
        y += h + SIGN_GAP


class _Driver(Entity):
    def update(self):
        _ST["tick"] += 1
        if _ST["tick"] % 6:
            return
        try:
            mr = _g("modal_root")
            hide = bool(mr is not None and mr.enabled)
            signs = [] if hide else _signs_now()
            if signs != _ST["sign_key"]:
                _ST["sign_key"] = signs
                _draw_signs(signs)
            sub = _ST.get("market_sub")
            if sub is not None and _ST["tick"] % 30 == 0:
                want = "Promotion ready" if (_g("LATEST_STATE") or {}).get("waiting_pick") and promotion_is_ready() else _ST["market_sub_words"]
                if sub.text != want:
                    sub.text = want
        except Exception as exc:
            if not _ST.get("err"):
                _ST["err"] = str(exc)
                import traceback
                traceback.print_exc()
                print(f"[grindline_ui0717_projects] signs: {exc}")


# --------------------------------------------------------------------------------------------------- install
def install(g):
    global _G
    _G = g
    orig = g.get("open_structured_menu_ui")
    if orig is None or getattr(orig, "_ui0717p", False):
        return False

    def _wrapped(menu, say_lines=None, prompt=""):
        mid = str((menu or {}).get("id") or "")
        if mid in DRAW:
            try:
                return DRAW[mid](menu)
            except Exception as exc:
                import traceback
                traceback.print_exc()
                print(f"[grindline_ui0717_projects] {mid} fell back: {exc}")
        elif mid == "commute_roll" and not menu.get("plain_roll"):
            menu = dict(menu)
            line = _roll_watch()
            if line:
                menu["subtitle"] = f"{menu.get('subtitle') or ''}\nRoad Watch: {line}".strip()
        return orig(menu, say_lines, prompt)

    _wrapped._ui0717p = True
    g["open_structured_menu_ui"] = _wrapped
    cx = g.get("add_modal_close_x")
    if not callable(cx):
        ch = sys.modules.get("grindline_ui0713_chrome")
        if ch is not None:
            g["add_modal_close_x"] = lambda W=1.54, H=0.86, token="", parent=None, on_close=None: ch.add_modal_close_x(g, W, H, token, parent, on_close)
    _wrap_card_paint()
    _wire_market()
    _ST["driver"] = _Driver()
    g["UI0717_PROJECTS"] = _ST
    return True


def _roll_watch():
    try:
        import grindline_ux0713 as ux
        gp, me = _g("gp"), _me()
        tv = getattr(gp, "TRAVELLERS", None)
        if tv is None or me is None:
            return ""
        fam = bool(getattr(getattr(gp, "G076", None), "family", False))
        return ux.road_watch_rolls(ux.road_watch(me.pos, tv, gp._GB.BOARD, family_table=fam))
    except Exception:
        return ""
