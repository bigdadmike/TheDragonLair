"""GRINDLINE 0.7.10 interface layer (GEM-213; Michael, Dec 20), installed by grindline3d.py after grindline_ui076.

- Who you are: character creation's step 5 is a window of Prism's kawaii standees (grindline_characters.json); the
  pick becomes your piece on the board.
- Standees on the board: every seat's piece is its 2D standee on a base, facing the camera (Prism's art in
  art/standees; a drawn stand-in in the character's colour when a picture isn't there yet). The old token badge over
  your piece is gone.
- Portraits: the player roster on the left shows each seat's head, cut from the same standee, so the side matches
  the board.
- Travellers: the Postman, the Clown, the Tax Collector, the Bandit, the Ice Cream Man and the Newspaper Boy stand on
  the road where grindline_travellers.py walks them each week, and a meeting opens a window with their picture.
- Market: one button opens a hub of picture tiles; each opens its shop with item cards that say what they do.
- The Herald: a real newspaper page (masthead, date line, lead story with a picture, IN BRIEF column, notices) with a
  kawaii reporter beside it.
"""
import json
import os

from ursina import Button, Entity, Func, Text, Texture, Vec3, camera, color, destroy

HERE = os.path.dirname(os.path.abspath(__file__))
_G = {}
_ST = {"applied_for": None, "portrait": {}, "pil": {}, "tv_ents": {}, "checks": {}, "chars": None}
FIG_H = 1.12                       # Standee3D figure height (grindline3d)


def _g(k, d=None):
    return _G.get(k, d)


def _chars():
    if _ST["chars"] is None:
        try:
            with open(os.path.join(HERE, "grindline_characters.json"), encoding="utf-8") as fh:
                _ST["chars"] = json.load(fh)
        except Exception:
            _ST["chars"] = {}
    return _ST["chars"]


# --------------------------------------------------------------------------------------------------
# Pictures: Prism's standee, or a drawn stand-in
# --------------------------------------------------------------------------------------------------
def _standee_path(fname):
    if not fname:
        return None
    for rel in (os.path.join("art", "standees", fname), os.path.join("Grindline", "art", "standees", fname)):
        p = os.path.join(HERE, rel) if not os.path.isabs(rel) else rel
        if os.path.isfile(p):
            return p
    return None


def _placeholder_pil(rgb, label=""):
    """A simple kawaii cut-out on a base, in the character's colour, until Prism's picture is on this PC."""
    from PIL import Image, ImageDraw
    W, H = 340, 460
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    r, gg, b = [int(x) for x in (rgb or (200, 180, 160))]
    dark = (max(0, r - 90), max(0, gg - 90), max(0, b - 90), 255)
    d.ellipse((40, 400, 300, 452), fill=(r, gg, b, 200), outline=dark, width=3)                 # acrylic base
    d.rounded_rectangle((60, 40, 280, 420), radius=60, fill=(255, 255, 255, 120), outline=(255, 255, 255, 220), width=4)
    d.rounded_rectangle((105, 210, 235, 380), radius=34, fill=(r, gg, b, 255), outline=dark, width=4)   # body
    d.ellipse((92, 70, 248, 226), fill=(255, 226, 205, 255), outline=dark, width=4)              # head
    d.ellipse((92, 62, 248, 160), fill=dark)                                                       # hair
    d.ellipse((128, 150, 146, 172), fill=(60, 40, 40, 255))
    d.ellipse((194, 150, 212, 172), fill=(60, 40, 40, 255))
    d.arc((150, 170, 190, 200), 10, 170, fill=(160, 70, 70, 255), width=4)
    return im


def _standee_pil(fname, rgb=None, label=""):
    key = (fname, tuple(rgb or ()))
    if key in _ST["pil"]:
        return _ST["pil"][key]
    im, real = None, False
    p = _standee_path(fname)
    if p:
        try:
            from PIL import Image
            im = Image.open(p).convert("RGBA")
            bb = im.getbbox()
            if bb:
                im = im.crop(bb)
            if im.height > 640:
                im = im.resize((max(1, int(im.width * 640 / im.height)), 640), Image.LANCZOS)
            real = True
        except Exception:
            im = None
    if im is None:
        im = _placeholder_pil(rgb, label)
    _ST["pil"][key] = (im, real)
    return im, real


def _tex(im):
    tx = Texture(im)
    try:
        tx.filtering = "mipmap"
    except Exception:
        pass
    return tx


def _portrait_pil(im):
    """The head and shoulders: the top of the figure, square."""
    w, h = im.size
    side = min(w, int(h * 0.46))
    x0 = max(0, (w - side) // 2)
    y0 = int(h * 0.04)
    return im.crop((x0, y0, x0 + side, y0 + side))


# --------------------------------------------------------------------------------------------------
# Who plays whom
# --------------------------------------------------------------------------------------------------
def _player_chars():
    return list(_chars().get("players") or [])


def seat_picture(who):
    """(file, rgb, label) for a seat: your pick, a rival's own standee, or the next free player character."""
    doc = _chars()
    riv = (doc.get("rivals") or {}).get(who)
    if riv:
        return riv.get("file"), riv.get("base_rgb"), who
    players = _player_chars()
    if not players:
        return None, None, who
    ls = _g("LATEST_STATE") or {}
    pick = ls.get("cc_character")
    if who == "You":
        c = next((c for c in players if c["id"] == pick), players[0])
        return c.get("file"), c.get("base_rgb"), c.get("label")
    # other human seats at the same table: the player characters not already taken, in order
    taken = {pick or players[0]["id"]}
    others = sorted(k for k in (_g("standees") or {}) if k != "You" and k not in (doc.get("rivals") or {}))
    free = [c for c in players if c["id"] not in taken]
    if who in others and free:
        c = free[others.index(who) % len(free)]
        return c.get("file"), c.get("base_rgb"), c.get("label")
    return None, None, who


def apply_standees(force=False):
    ls = _g("LATEST_STATE") or {}
    stand = _g("standees") or {}
    sig = (ls.get("cc_character"), tuple(sorted(stand)))
    if not force and _ST["applied_for"] == sig:
        return
    stex = _g("STANDEE_TEX")
    applied = {}
    for who, st in stand.items():
        fname, rgb, label = seat_picture(who)
        if fname is None and rgb is None:
            continue
        im, real = _standee_pil(fname, rgb, label)
        if not real and who != "You" and who in (stex or {}) and stex.get(who) and stex[who][0] is not None and \
                who in ((_chars().get("rivals") or {})):
            # a rival whose new picture hasn't reached this PC keeps the older art, not a stand-in
            pass_old = True
        else:
            pass_old = False
        if not pass_old:
            tx = _tex(im)
            if stex is not None:
                stex[who] = [tx, tx, tx, tx]
            try:
                st.figure.texture = tx
                st.figure.scale_x = FIG_H * (im.width / float(max(1, im.height)))
                st.figure.scale_y = FIG_H
            except Exception:
                pass
        if not pass_old:
            _ST["portrait"][who] = _tex(_portrait_pil(im))
        else:
            _ST["portrait"].pop(who, None)          # keeps the older picture the roster already shows
        applied[who] = {"file": fname, "real": bool(real), "kept_old": pass_old}
    _ST["applied_for"] = sig
    _ST["checks"]["standees"] = applied
    _hide_token_badge()


def _hide_token_badge():
    """Michael: the tokens are not what the end piece should be. The standee is the piece now."""
    try:
        import grindline_ui072 as u2
        ent = u2._STATE.get("token_ent")
        if ent is not None:
            destroy(ent)
        u2._STATE["token_ent"] = None
        u2._STATE["token_for"] = (_g("LATEST_STATE") or {}).get("cc_token")
        _ST["checks"]["token_badge_hidden"] = True
    except Exception:
        pass


def _wrap_roster():
    try:
        import grindline_ui074 as u4
    except Exception:
        return
    orig = u4._refresh_roster

    def _rr(*a, **k):
        res = orig(*a, **k)
        try:
            for row in u4._ST["roster"].get("rows") or []:
                tx = _ST["portrait"].get(row.get("who"))
                if tx is not None and row["pic"].enabled:
                    row["pic"].texture = tx
                    row["pic"].scale = (0.048, 0.048)
                    _ST["checks"]["portraits"] = _ST["checks"].get("portraits", 0) + 1
        except Exception:
            pass
        return res
    u4._refresh_roster = _rr


# --------------------------------------------------------------------------------------------------
# Windows: who you are, and meeting a traveller
# --------------------------------------------------------------------------------------------------
def _modal_frame(title, sub, w=1.36, h=0.80):
    g = _G
    g["clear_modal_ui"]()
    ls = g["LATEST_STATE"]
    ls["waiting_modal"] = True
    ls["heart_text_active"] = False
    ls["num_input_buf"] = ""
    kit = g.get("UI_KIT_TEX") or {}
    g["modal_title"].text = ""
    g["modal_body"].text = ""
    g["_add_modal_box"](w, h, 0.0, 0.0, z=0.018, fill=color.white, tex=kit.get("panel_large"))
    g["_add_modal_box"](w - 0.08, 0.062, 0.0, h * 0.44, z=0.008, fill=color.rgb32(36, 26, 24))
    g["_add_modal_txt"](g["_no_bang"](title), -(w - 0.12) / 2, h * 0.44, scale=0.80, origin=(-0.5, 0),
                        col=g["CREAM_HI"], bold=True, colorize=False)
    if sub:
        import textwrap
        g["_add_modal_txt"]("\n".join(textwrap.wrap(g["_no_bang"](sub), width=96)[:3]), 0.0, h * 0.44 - 0.07,
                            scale=0.64, origin=(0, 0.5), col=g["INK_DARK"])


def open_character_window(menu):
    g = _G
    allopts = list(menu.get("options") or [])
    opts = [o for o in allopts if o.get("character_id")]
    back = next((o for o in allopts if not o.get("character_id") and str(o.get("key", "")) == ""), None)
    _modal_frame(menu.get("title") or "Who you are", menu.get("subtitle") or "")
    n = max(1, len(opts))
    cw, chh = 0.20, 0.34
    gap = min(0.06, (1.24 - n * cw) / max(1, n - 1)) if n > 1 else 0.0
    toks = {}
    for i, o in enumerate(opts):
        x = -((n - 1) * (cw + gap)) * 0.5 + i * (cw + gap)
        im, real = _standee_pil(o.get("standee"), o.get("base_rgb"), o.get("label", ""))
        tok = str(o.get("key", ""))
        g["_add_modal_box"](cw, chh + 0.02, x, 0.06, z=0.012, fill=color.rgb32(*[int(v) for v in (o.get("base_rgb") or (240, 232, 220))]))
        h_img = chh
        w_img = min(cw - 0.01, h_img * im.width / float(max(1, im.height)))
        b = Button(text="", parent=g["modal_root"], model="quad", texture=_tex(im), color=color.white,
                   highlight_color=color.rgb32(255, 252, 236), scale=(w_img, h_img), position=(x, 0.06, -0.012))
        b.on_click = Func(g["answer_modal"], tok)
        g["modal_btns"].append(b)
        g["_add_modal_txt"](o.get("label", ""), x, -0.135, scale=0.62, origin=(0, 0), col=g["INK_DARK"], bold=True,
                            colorize=False)
        g["_add_modal_btn"]("Pick", tok, x, -0.19, 0.15, 0.052, primary=(i == 0))
        toks[tok.lower()] = tok
    g["_add_modal_txt"]("Click a character, or press Pick under the one you want.", 0.0, -0.27, scale=0.60,
                        origin=(0, 0), col=g["MUTED_INK"], colorize=False)
    if back is not None:
        g["_add_modal_btn"]("Back", "", -0.52, -0.33, 0.16, 0.050)
        toks[""] = ""
    ls = g["LATEST_STATE"]
    ls["modal_tokens"] = list(toks)
    ls["modal_meta"] = {"id": menu.get("id"), "tok_map": toks, "enter_val": "1", "input_mode": "buttons"}
    g["modal_root"].enabled = True
    _ST["checks"]["character_window"] = n


def _traveller(tid):
    gp = _g("gp")
    tv = getattr(gp, "TRAVELLERS", None) if gp is not None else None
    return (tv.by_id.get(tid) if tv is not None else None) or {}


def open_traveller_window(menu):
    g = _G
    t = _traveller(menu.get("traveller"))
    opts = list(menu.get("options") or [])
    _modal_frame(menu.get("title") or t.get("name", "A traveler"), "", w=1.20, h=0.70)
    im, real = _standee_pil(menu.get("art") or t.get("art"), (230, 200, 160), t.get("name", ""))
    h_img = 0.46
    w_img = h_img * im.width / float(max(1, im.height))
    pic = Entity(parent=g["modal_root"], model="quad", texture=_tex(im), color=color.white, scale=(w_img, h_img),
                 position=(-0.42, -0.01, -0.012), unlit=True)
    g["modal_btns"].append(pic)
    import textwrap
    body = g["_no_bang"](menu.get("subtitle") or "")
    g["_add_modal_txt"]("\n".join(textwrap.wrap(body, width=50)[:7]), -0.20, 0.22, scale=0.90, origin=(-0.5, 0.5),
                        col=g["INK_DARK"])
    toks = {}
    live = [o for o in opts]
    # hand play, week 15: six cards to choose from ran off the bottom of the frame and two labels sat on each other
    n_lines = len(textwrap.wrap(body, width=50)[:7])
    cols = 1 if len(live) <= 4 else 2
    rows = max(1, (len(live) + cols - 1) // cols)
    top = min(0.02, 0.22 - n_lines * 0.034 - 0.012)
    pitch = min(0.075, (top + 0.305) / rows)
    for i, o in enumerate(live):
        tok = str(o.get("key", ""))
        bw = 0.70 if cols == 1 else 0.372
        bx = 0.17 if cols == 1 else (-0.018 if i % 2 == 0 else 0.362)
        g["_add_modal_btn"](o.get("button_label") or o.get("label", ""), tok, bx, top - pitch * (i // cols + 0.5), bw, pitch - 0.014,
                            disabled=bool(o.get("disabled")), reason=o.get("disabled_reason") or "",
                            primary=(i == 0 and cols == 1 and not o.get("disabled")))
        toks[tok.lower()] = tok
    ls = g["LATEST_STATE"]
    ls["modal_tokens"] = list(toks)
    first = next((str(o.get("key", "")) for o in live if not o.get("disabled")), "")
    ls["modal_meta"] = {"id": menu.get("id"), "tok_map": toks, "enter_val": first, "input_mode": "buttons"}
    g["modal_root"].enabled = True
    _ST["checks"]["traveller_window"] = menu.get("traveller")


def _wrap_menus():
    orig = _G["open_structured_menu_ui"]

    def _menu(menu, say_lines=None, prompt=""):
        mid = str((menu or {}).get("id") or "")
        try:
            enrich_market_menu(menu)
            if mid == "cc_step_character":
                return open_character_window(menu)
            if mid in ("traveller_meet", "traveller_crowd"):
                return open_traveller_window(menu)
        except Exception as exc:
            print(f"[grindline_ui0710] window fell back: {exc}")
        return orig(menu, say_lines, prompt)
    _G["open_structured_menu_ui"] = _menu


# --------------------------------------------------------------------------------------------------
# Travellers on the road
# --------------------------------------------------------------------------------------------------
def _square_xyz(sq):
    sp = (_g("SPACE_BY_IDX") or {}).get(int(sq))
    if not sp:
        return None
    lp, lt = _g("lazy8_point"), _g("lazy8_tangent")
    try:
        rx, ry, rz = lp(sp["u_rad"])
        tx, tz = lt(sp["u_rad"])
        nx, nz = -tz, tx
        return Vec3(rx - nx * 0.95, sp.get("y", ry) + 0.09, rz - nz * 0.95)    # the far side of the road
    except Exception:
        return None


def _build_traveller(t):
    parent = _g("town_root") or _g("scene")
    root = Entity(parent=parent)
    im, real = _standee_pil(t.get("art"), (230, 200, 160), t.get("name", ""))
    h = 0.95
    fig = Entity(parent=root, model="quad", texture=_tex(im), position=(0, 0.52, 0), billboard=True, double_sided=True,
                 scale=(h * im.width / float(max(1, im.height)), h), color=color.white, unlit=True)
    pill = Entity(parent=root, model="quad", position=(0, 1.10, 0), scale=(0.84, 0.16), billboard=True,
                  color=color.rgba32(14, 18, 24, 230))
    Text(str(t.get("name", "")).replace("The ", ""), parent=pill, position=(0, 0.02, -0.03), scale=(4.8, 22.0),
         origin=(0, 0), color=_g("BRASS_HI", color.yellow))
    return {"root": root, "fig": fig, "pill": pill, "real": real, "sq": None}


def step_travellers():
    gp = _g("gp")
    tv = getattr(gp, "TRAVELLERS", None) if gp is not None else None
    ents = _ST["tv_ents"]
    if tv is None:
        for e in ents.values():
            e["root"].enabled = False
        return
    if int(getattr(tv, "week", 0)) < int(tv.rules.get("start_week", 2)):
        for e in ents.values():
            e["root"].enabled = False
        return
    for t in tv.list:
        e = ents.get(t["id"])
        if e is None:
            e = ents[t["id"]] = _build_traveller(t)
        sq = int(tv.pos.get(t["id"], 0))
        if e["sq"] != sq:
            pos = _square_xyz(sq)
            if pos is not None:
                e["root"].position = pos
            e["sq"] = sq
        e["root"].enabled = True
    _ST["checks"]["travellers_drawn"] = sum(1 for e in ents.values() if e["root"].enabled)




# --------------------------------------------------------------------------------------------------
# The Market: one button, a hub of picture buttons, and cards that say what each thing does
# (Michael, Dec 20: "should all be one button that opens a new screen ... people won't buy what they
# cannot see a description for")
# --------------------------------------------------------------------------------------------------
MARKET_KINDS = [
    ("shop", "Shop", "Corner shops, gear and big buys", (120, 200, 170)),
    ("insurance", "Insurance", "Policies that pay when a bad week hits", (125, 175, 230)),
    ("stocks", "Stocks", "Buy and sell shares on the CTSE", (240, 200, 100)),
    ("property", "Property", "Lots to buy, build on and rent out", (230, 150, 120)),
    ("night", "Night Market", "Lantern Alley, after dark", (170, 130, 210)),
    ("lottery", "Weekly Draw", "Tickets for Monday's draw; a 6 pays double", (240, 160, 190)),
]
_MT = {"text": None}


def _market_text():
    if _MT["text"] is None:
        try:
            with open(os.path.join(HERE, "grindline_market_text.json"), encoding="utf-8") as fh:
                _MT["text"] = dict((json.load(fh) or {}).get("items") or {})
        except Exception:
            _MT["text"] = {}
    return _MT["text"]


def _item_art(item_id, kind=""):
    """The card picture for a Market item, when Prism's file is on this PC (GEM-221 / GEM-210 names)."""
    if not item_id:
        return None
    names = {"policy": [f"ins_{item_id}"], "ticker": [f"stk_{str(item_id).lower()}"],
             "gear": [f"gear_{item_id}"]}.get(kind, []) + [str(item_id)]
    for n in names:
        rel = os.path.join("art", "cards_base_v2", n + ".png")
        if os.path.isfile(os.path.join(HERE, rel)):
            return rel
    return None


def enrich_market_menu(menu):
    """Give every item in a shopping window its plain description and, when it exists, its picture."""
    mid = str((menu or {}).get("id") or "")
    if mid not in ("desk_insurance", "desk_stocks", "desk_gear", "shop_visit", "news_counter_shop"):
        return menu
    text = _market_text()
    filled = 0
    for o in menu.get("options") or []:
        if o.get("policy"):
            iid, kind = o["policy"], "policy"
        elif o.get("ticker"):
            iid, kind = o["ticker"], "ticker"
        elif o.get("item_id"):
            iid, kind = o["item_id"], ("gear" if mid == "desk_gear" else "item")
        else:
            continue
        d = (text.get(iid) or {}).get("desc")
        if d:
            if kind == "policy" or kind == "ticker":
                if o.get("category") in ("buy", "cancel"):
                    o["effect"] = d
            else:
                o["detail"] = d
            filled += 1
        if o.get("category") in ("buy", "upgrade") and not o.get("art"):
            a = _item_art(iid, kind)
            if a:
                o["art"] = a
    _ST["checks"].setdefault("market_desc", {})[mid] = filled
    return menu


def _icon_pil(kind, rgb):
    """A drawn picture button until Prism's GEM-220 icons land (art/ui_0710/market_<kind>.png)."""
    from PIL import Image, ImageDraw
    p = os.path.join(HERE, "art", "ui_0710", f"market_{'bigbuys' if kind == 'gear' else kind}.png")
    if kind == "button" and not os.path.isfile(p):
        kind = "shop"                                # 0.7.12: Prism's Market button, else the drawn shop bag
    if os.path.isfile(p):
        try:
            return Image.open(p).convert("RGBA")
        except Exception:
            pass
    S = 256
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    r, g2, b = rgb
    d.rounded_rectangle((8, 8, S - 8, S - 8), radius=56, fill=(r, g2, b, 255), outline=(255, 255, 255, 255), width=8)
    d.rounded_rectangle((20, 14, S - 20, 70), radius=30, fill=tuple(int(c + (255 - c) * .27) for c in (r, g2, b)) + (255,))
    ink = (60, 46, 40, 255)
    W = (255, 252, 244, 255)
    if kind == "shop":
        d.polygon([(60, 110), (196, 110), (180, 200), (76, 200)], fill=W, outline=ink)
        d.arc((92, 70, 164, 140), 180, 360, fill=ink, width=8)
    elif kind == "insurance":
        d.pieslice((52, 70, 204, 190), 180, 360, fill=W, outline=ink)
        d.line((128, 130, 128, 200), fill=ink, width=8)
        d.arc((112, 186, 144, 214), 0, 180, fill=ink, width=8)
    elif kind == "stocks":
        for i, h in enumerate((50, 80, 65, 110)):
            d.rectangle((62 + i * 34, 196 - h, 86 + i * 34, 196), fill=W, outline=ink)
        d.line((60, 150, 110, 120, 140, 136, 196, 80), fill=(40, 150, 90, 255), width=8)
    elif kind == "property":
        d.polygon([(128, 60), (204, 128), (52, 128)], fill=W, outline=ink)
        d.rectangle((70, 128, 186, 200), fill=W, outline=ink)
        d.rectangle((114, 150, 142, 200), fill=(r, g2, b, 255), outline=ink)
    elif kind == "lottery":
        # a ticket with a big 6 on the Draw Die beside it
        d.rounded_rectangle((44, 80, 170, 160), radius=12, fill=W, outline=ink, width=4)
        for yy in (104, 124, 144):
            d.line((60, yy, 150, yy), fill=ink, width=3)
        d.rounded_rectangle((150, 120, 214, 184), radius=12, fill=(255, 240, 200, 255), outline=ink, width=4)
        for cx, cy in ((166, 136), (166, 152), (166, 168), (198, 136), (198, 152), (198, 168)):
            d.ellipse((cx - 5, cy - 5, cx + 5, cy + 5), fill=ink)
    else:
        for i in range(4):
            x = 64 + i * 40
            d.ellipse((x - 14, 96, x + 14, 132), fill=(255, 220, 120, 255), outline=ink)
            d.line((x, 80, x, 96), fill=ink, width=4)
        d.line((44, 82, 212, 82), fill=ink, width=4)
        d.rectangle((70, 150, 186, 200), fill=W, outline=ink)
    return im


def _market_sub(kind):
    """The small line under a hub button: hours, free, or why it is closed."""
    try:
        import grindline_ui073 as u3
        if kind == "lottery":
            lt = getattr(_g("gp"), "LOTTERY", None)
            if lt is None:
                return "off in this game", True
            return f"pot ${lt.pot_now():,} · free", False
        if kind == "property":
            import grindline_ui075 as u5
            pr = u5._pr()
            me = u5._me()
            if pr is None or me is None:
                return "off in this game", True
            o = pr.options(me)
            if not o.get("unlocked"):
                return "opens after your first lap", True
            return f"{o.get('owned', 0)} owned · free", False
        u3._refresh_desk(force=True)
        o = (u3._ST["desk"]["opts"] or {}).get(kind)
        if o is None:
            return ("not in this game" if kind == "night" else "closed"), True
        if o.get("disabled"):
            return str(o.get("reason") or "closed"), True
        h = int(o.get("hours", 0) or 0)
        return (f"{h}h" if h else "free"), False
    except Exception:
        return "", False


def open_market():
    ls = _g("LATEST_STATE") or {}
    if not ls.get("waiting_pick"):
        toast = _g("show_action_toast")
        if callable(toast):
            toast("The Market opens on your turn, while your hand is out.", 2.2)
        return False
    close_market()
    root = Entity(parent=camera.ui, z=-0.20)
    _ST["hub"] = root
    Entity(parent=root, model="quad", scale=(4, 4), color=color.rgba32(10, 12, 18, 150), z=0.05, unlit=True)
    kit = _g("UI_KIT_TEX") or {}
    Entity(parent=root, model="quad", texture=kit.get("panel_large"), scale=(1.30, 0.66), color=color.white, z=0.04)
    Entity(parent=root, model="quad", scale=(1.22, 0.060), position=(0, 0.282, 0.03), color=color.rgb32(36, 26, 24))
    Text("The Market", parent=root, position=(-0.58, 0.282, 0.02), origin=(-0.5, 0), scale=0.80,
         color=_g("CREAM_HI", color.white))
    Text("Pick what you're shopping for.", parent=root, position=(0, 0.215, 0.02), origin=(0, 0), scale=0.66,
         color=_g("INK_DARK", color.black))
    kinds = [k for k in MARKET_KINDS if k[0] not in ("night", "lottery") or not _market_sub(k[0])[1]]
    n = len(kinds)
    tw, gap = 0.20, 0.035
    shown = []
    for i, (kind, label, blurb, rgb) in enumerate(kinds):
        x = -((n - 1) * (tw + gap)) * 0.5 + i * (tw + gap)
        sub, closed = _market_sub(kind)
        b = Button(text="", parent=root, model="quad", texture=_tex(_icon_pil(kind, rgb)), scale=(tw, tw),
                   position=(x, 0.04, 0.0), color=color.white if not closed else color.rgb32(200, 204, 214),
                   highlight_color=color.rgb32(255, 250, 230))
        b.on_click = Func(_market_pick, kind)
        Text(label, parent=root, position=(x, -0.085, -0.01), origin=(0, 0), scale=0.70, color=_g("INK_DARK", color.black))
        Text(blurb, parent=root, position=(x, -0.118, -0.01), origin=(0, 0), scale=0.44, color=_g("MUTED_INK", color.gray))
        Text(sub, parent=root, position=(x, -0.148, -0.01), origin=(0, 0), scale=0.50,
             color=color.rgb32(170, 110, 40) if not closed else _g("MUTED_INK", color.gray))
        shown.append(kind)
    cb = Button(text="", parent=root, model="quad", texture=kit.get("v3_btn_cream") or kit.get("panel_small"),
                scale=(0.26, 0.052), position=(0, -0.255, 0), color=color.white, highlight_color=_g("BRASS_HI", color.yellow))
    cb.on_click = Func(close_market)
    Text("Close", parent=root, position=(0, -0.255, -0.01), origin=(0, 0), scale=0.62, color=_g("INK_DARK", color.black))
    try:
        import grindline_bubble
        grindline_bubble.restyle_tree(root) if hasattr(grindline_bubble, "restyle_tree") else None
    except Exception:
        pass
    _ST["checks"]["market_hub"] = shown
    return True


def close_market():
    h = _ST.get("hub")
    if h is not None:
        import grindline_ui072 as u2
        u2.destroy_tree(h)
    _ST["hub"] = None


def _market_pick(kind):
    close_market()
    if kind == "property":
        import grindline_ui075 as u5
        ok = u5.open_property()
    elif kind == "lottery":
        # 0.7.11: hand the engine the Weekly Draw desk pick, like the other desk windows
        LS = _g("LATEST_STATE") or {}
        ok = False
        if LS.get("waiting_pick") and getattr(_g("gp"), "LOTTERY", None) is not None:
            LS["waiting_pick"] = False
            try:
                _g("clear_hand_ui")()
            except Exception:
                pass
            _g("ANS_Q").put((0.0, -1, "desk", {"desk": "lottery", "name": "Weekly Draw", "type": "desk"}, 0, 0))
            ok = True
    else:
        import grindline_ui073 as u3
        ok = u3.open_desk(kind)
    _ST["checks"].setdefault("market_opened", []).append(kind)
    return ok


def _build_market_button():
    import grindline_ui073 as u3
    kit = _g("UI_KIT_TEX") or {}
    xs, y, w = u3._desk_layout(3)
    x = xs[-1]
    w = max(w, 0.250)            # 0.7.16 r2: a wider, taller pill so both lines sit inside its frame
    y = y + 0.006
    try:                                           # 0.7.16: the button stops short of the Board Map (they overlapped by 20 px)
        _mm_left = float(_g("UI_RIGHT", 0.88)) - float(_g("MM_W", 0.25)) - 0.012
        x = min(x, _mm_left - w * 0.5 - 0.012)
    except Exception:
        pass
    root = Entity(parent=camera.ui, z=-0.03)
    # 0.7.16 r2 (Michael: "market is not on its frame very well"): the pill is Prism's rounded button, and the old
    # square dark rim behind it showed as a black box around it. The rim is gone and the pill is tall enough for
    # its two lines.
    rim = Entity(parent=root, model="quad", scale=(w + 0.008, 0.080), position=(x, y, 0.01),
                 color=_g("INK_DARK", color.black), unlit=True, enabled=False)
    b = Button(text="", parent=root, model="quad", texture=kit.get("v3_btn_cream") or kit.get("panel_small"),
               scale=(w, 0.078), position=(x, y, 0), color=color.white, highlight_color=_g("BRASS_HI", color.yellow))
    b._bubble_skip = True
    b.texture = kit.get("v3_btn_cream") or kit.get("panel_small")
    icon = Entity(parent=root, model="quad", texture=_tex(_icon_pil("button", (120, 200, 170))), scale=(0.038, 0.038),
                  position=(x - w * 0.5 + 0.040, y + 0.001, -0.01))
    t = Text("Market [K]", parent=root, position=(x + 0.020, y + 0.012, -0.01), origin=(0, 0), scale=0.70,
             color=_g("INK_DARK", color.black))
    sub = Text("shops · stocks · homes", parent=root, position=(x + 0.020, y - 0.013, -0.01),
               origin=(0, 0), scale=0.57, color=_g("INK_DARK", color.black))
    b.on_click = Func(open_market)
    _ST["market_btn"] = {"root": root, "btn": b}


def _wrap_desk_buttons():
    """The four old buttons hide; their hotkeys (B, I, X, P) still open each window directly."""
    try:
        import grindline_ui073 as u3
        o3 = u3._refresh_desk

        def _rd(*a, **k):
            res = o3(*a, **k)
            r = u3._ST["desk"].get("root")
            if r is not None:
                r.enabled = False
            return res
        u3._refresh_desk = _rd
    except Exception as exc:
        print(f"[grindline_ui0710] desk buttons: {exc}")
    try:
        import grindline_ui075 as u5
        o5 = u5._refresh_button

        def _rb(*a, **k):
            res = o5(*a, **k)
            w = u5._ST.get("btn")
            if w:
                w["root"].enabled = False
            return res
        u5._refresh_button = _rb
    except Exception as exc:
        print(f"[grindline_ui0710] property button: {exc}")


def _hide_old_desk():
    """The old Shop / Insurance / Stocks / Property buttons stay hidden every frame (they could show before week 1)."""
    try:
        import grindline_ui073 as u3
        r = u3._ST["desk"].get("root")
        if r is not None and r.enabled:
            r.enabled = False
    except Exception:
        pass
    try:
        import grindline_ui075 as u5
        w = u5._ST.get("btn")
        if w and w["root"].enabled:
            w["root"].enabled = False
    except Exception:
        pass


def _refresh_market_button():
    mb = _ST.get("market_btn")
    if not mb:
        return
    ls = _g("LATEST_STATE") or {}
    mr = _g("modal_root")
    gp = _g("gp")
    on = gp is not None and (getattr(gp, "DESK", None) is not None or getattr(gp, "PROPERTY", None) is not None)
    mb["root"].enabled = bool(on) and not bool(mr is not None and mr.enabled)
    mb["btn"].color = color.white if ls.get("waiting_pick") else color.rgb32(214, 218, 228)


class _Driver(Entity):
    def update(self):
        try:
            if _g("standees"):
                apply_standees()
            step_travellers()
            _refresh_market_button()
            _hide_old_desk()
            import grindline_labels080 as _lb          # a name label is whole, or it is put away
            _lb.step(_G, _ST)
            if _ST.get("hub") is not None and not (_g("LATEST_STATE") or {}).get("waiting_pick"):
                close_market()
        except Exception as exc:
            if not _ST.get("err"):
                print(f"[grindline_ui0710] {exc}")
            _ST["err"] = str(exc)

    def input(self, key):
        ls = _g("LATEST_STATE") or {}
        if _ST.get("hub") is not None and key in ("escape", "k"):
            close_market()
            return
        if ls.get("heart_text_active") or (_g("modal_root") is not None and _g("modal_root").enabled):
            return
        if key == "k" and _g("_UI0716") is not None and _g("_UI0716").pause_is_open():
            return
        if key == "k" and ls.get("waiting_pick"):
            open_market()


# --------------------------------------------------------------------------------------------------
# The Herald as a real newspaper (Michael, Dec 20): masthead, date line, columns, a lead story with a picture,
# an IN BRIEF column (the Newspaper Boy's stories, later the lottery) and a notices strip, with a kawaii reporter
# beside the page. Prism's GEM-226 art (art/herald/herald_page.png, herald_reporter.png) replaces the drawn page.
# --------------------------------------------------------------------------------------------------
HERALD_DX = -0.085                  # the page moves left to make room for the reporter


def _herald_art(name):
    for rel in (os.path.join("art", "herald", name), os.path.join("Grindline", "art", "herald", name)):
        p = os.path.join(HERE, rel)
        if os.path.isfile(p):
            return p
    return None


def _newspaper_pil():
    """1120x630 newsprint page drawn in code: no words, the game prints those."""
    if "news_page" in _ST["pil"]:
        return _ST["pil"]["news_page"]
    from PIL import Image, ImageDraw
    import random as _r
    p = _herald_art("herald_page.png")
    if p:
        try:
            im = Image.open(p).convert("RGBA").resize((1120, 630), Image.LANCZOS)
            _ST["pil"]["news_page"] = im
            return im
        except Exception:
            pass
    W, H = 1120, 630
    ink = (40, 34, 30, 255)
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rectangle([6, 6, W - 7, H - 7], fill=(246, 240, 226, 255), outline=(120, 110, 96, 255), width=3)
    rng = _r.Random(7)
    for _ in range(5200):                                   # newsprint grain
        x, y = rng.randint(8, W - 9), rng.randint(8, H - 9)
        v = rng.randint(205, 232)
        d.point((x, y), fill=(v, v - 6, v - 18, 255))
    d.line([(24, 22), (W - 25, 22)], fill=ink, width=2)      # masthead rules
    d.line([(24, 98), (W - 25, 98)], fill=ink, width=4)
    d.line([(24, 104), (W - 25, 104)], fill=ink, width=1)
    d.line([(24, 128), (W - 25, 128)], fill=ink, width=1)    # date strip
    d.line([(748, 140), (748, 520)], fill=ink, width=2)      # column rule: lead | in brief
    d.rectangle([34, 262, 290, 420], fill=(226, 220, 206, 255), outline=ink, width=2)   # lead photo box
    for yy in range(436, 512, 16):                           # faint body-copy lines under the lead
        d.line([(34, yy), (736, yy)], fill=(210, 202, 188, 255), width=2)
    d.rectangle([760, 140, W - 34, 170], fill=(40, 34, 30, 255))                        # IN BRIEF heading bar
    d.line([(24, 524), (W - 25, 524)], fill=ink, width=2)    # notices strip
    d.rectangle([34, 532, W - 34, 576], outline=(150, 140, 124, 255), width=1)
    _ST["pil"]["news_page"] = im
    return im


def _reporter_pil():
    p = _herald_art("herald_reporter.png")
    if p:
        try:
            from PIL import Image
            im = Image.open(p).convert("RGBA")
            bb = im.getbbox()
            im = im.crop(bb) if bb else im
            return im, True
        except Exception:
            pass
    return _placeholder_pil((236, 150, 170), "reporter"), False


def _herald_briefs(week):
    gp = _g("gp")
    news = getattr(gp, "NEWS", None) if gp is not None else None
    out = []
    try:
        out = [b["text"] for b in news.briefs_for(int(week))]
    except Exception:
        out = []
    return out


def _build_herald_extras():
    root = _g("herald_paper_root")
    if root is None or _ST.get("herald_built"):
        return
    _ST["herald_built"] = True
    sheet = _g("herald_sheet_ent")
    sheet.texture = _tex(_newspaper_pil())
    sheet.x = HERALD_DX
    ink = _g("INK_DARK", color.black)
    muted = _g("MUTED_INK", color.gray)
    m = _g("herald_mast_txt")
    m.origin, m.position, m.scale, m.color = (0, 0), (HERALD_DX, 0.287, -0.02), 1.5, ink
    e = _g("herald_edition_txt")
    e.origin, e.position, e.scale, e.color = (0, 0), (HERALD_DX, 0.215, -0.02), 0.62, ink
    c = _g("herald_cat_txt")
    c.position, c.scale = (HERALD_DX - 0.532, 0.180, -0.02), 0.62
    h = _g("herald_head_txt")
    h.position, h.scale, h.color = (HERALD_DX - 0.532, 0.152, -0.02), 0.92, ink
    dk = _g("herald_dek_txt")
    dk.position, dk.scale = (HERALD_DX - 0.262, 0.066, -0.02), 0.66
    ef = _g("herald_eff_txt")
    ef.position, ef.scale = (HERALD_DX - 0.526, -0.207, -0.02), 0.66       # 0.8.0: what changed has the wide box to itself
    sh = _g("herald_shield_txt")
    sh.position, sh.scale = (HERALD_DX - 0.262, -0.052, -0.02), 0.58
    # lead photo: the story's category picture in the photo box
    _ST["herald_photo"] = Entity(parent=root, model="quad", texture=None, scale=(0.20, 0.135),
                                 position=(HERALD_DX - 0.432, 0.000, -0.01), color=color.white, unlit=True)
    _ST["herald_brief_head"] = Text("IN BRIEF", parent=root, origin=(0, 0), position=(HERALD_DX + 0.373, 0.181, -0.02),
                                    scale=0.66, color=_g("CREAM_HI", color.white))
    _ST["herald_brief_txt"] = Text("", parent=root, position=(HERALD_DX + 0.196, 0.130, -0.02), scale=0.62, color=ink)
    # the reporter beside the page, with a speech bubble
    im, real = _reporter_pil()
    asp = im.width / max(1, im.height)
    _ST["herald_reporter"] = Entity(parent=root, model="quad", texture=_tex(im), scale=(0.34 * asp, 0.34),
                                    position=(0.645, -0.06, -0.01), color=color.white, unlit=True)
    _ST["herald_reporter_real"] = real
    _ST["herald_bubble"] = Entity(parent=root, model="quad", color=color.rgba32(255, 252, 244, 240),
                                  scale=(0.27, 0.11), position=(0.645, 0.20, -0.01))
    _ST["herald_bubble_txt"] = Text("", parent=root, origin=(0, 0), position=(0.645, 0.20, -0.02), scale=0.66, color=ink)
    fb, ft = _g("herald_fold_btn"), _g("herald_fold_txt")
    fb.position = (HERALD_DX, -0.335, fb.z)
    ft.position = (HERALD_DX, -0.335, ft.z)
    # the old brass frame behind the page goes: the paper is the frame now
    for ch in list(root.children):
        if ch is not sheet and getattr(ch, "texture", None) is not None and ch is not _ST.get("herald_photo") \
                and tuple(round(v, 2) for v in (ch.scale_x, ch.scale_y)) == (1.22, 0.72):
            ch.enabled = False


def _wrap(text, n):
    import textwrap
    return chr(10).join(textwrap.wrap(str(text or ""), width=n))


def _wrap_herald():
    orig = _g("open_herald_paper_ui")
    if orig is None or getattr(orig, "_ui0710", False):
        return

    def open_herald_paper_ui(week, entries, eff=None, owned_counters=None, blocking=True):
        orig(week, entries, eff, owned_counters, blocking)
        root = _g("herald_paper_root")
        if root is None or not root.enabled:
            return
        try:
            _build_herald_extras()
            _g("herald_sheet_ent").texture = _tex(_newspaper_pil())
            entries2 = entries or _g("LATEST_STATE", {}).get("herald_entries") or []
            lead = entries2[0] if entries2 else {}
            import grindline_modes as _gm
            act_n = _gm.act_of(_gm.ACTIVE.get("mode"), max(1, int(week)))
            _g("herald_mast_txt").text = "The Crosstown Herald"
            _g("herald_edition_txt").text = f"MONDAY · WEEK {week} · ACT {act_n} · ONE DOLLAR · ALL THE NEWS THAT FITS"
            _g("herald_head_txt").text = _wrap(lead.get("headline", ""), 44)
            _g("herald_dek_txt").text = _wrap(lead.get("dek", ""), 44)
            et = _g("herald_eff_txt")
            _ent_eff = eff if eff is not None else (_g("LATEST_STATE") or {}).get("herald_eff")
            net = str(_g("_format_herald_net_mods")(_ent_eff) or "") if _ent_eff else ""      # 0.8.0: nothing for you, nothing said
            et.text = _wrap(f"WHAT CHANGED: {lead.get('tooltip', '')}" + (f" For you: {net}" if net and "citywide" not in net else ""), 86)   # Roz speaks in her bubble
            st = _g("herald_shield_txt")
            keep = [ln for ln in st.text.split(chr(10)) if not ln.startswith("STILL RUNNING")]       # 0.8.0: In Brief says it whole
            st.text = _wrap(" ".join(keep), 48)
            mk = _g("make_herald_icon_tex")
            if mk is not None:
                _ST["herald_photo"].texture = mk(lead.get("category", "market"), False, 1)
            briefs = _herald_briefs(week)
            if len(entries2) > 1:
                briefs = [f"Still running: {entries2[1].get('headline', '')}"] + briefs
            if not briefs:
                briefs = ["A quiet week on the wire. The Newspaper Boy is out there somewhere."]
            body = []
            for b in briefs[:4]:
                body.append(_wrap("· " + b, 28))
            _ST["herald_brief_txt"].text = (chr(10) * 2).join(body)
            roz = lead.get("roz_ticker_line") or "Read all about it."
            _ST["herald_bubble_txt"].text = _wrap(roz, 27)
            n_lines = _ST["herald_bubble_txt"].text.count(chr(10)) + 1
            _ST["herald_bubble"].scale_y = 0.04 + 0.031 * n_lines
        except Exception as exc:
            print(f"[grindline_ui0710] herald page: {exc}")

    open_herald_paper_ui._ui0710 = True
    _G["open_herald_paper_ui"] = open_herald_paper_ui


def _wrap_title_library():
    """0.7.10.1: Card Library and Help on the title screen open over it and keep the title menu behind."""
    orig = _g("answer_modal")
    if orig is None or getattr(orig, "_ui0710", False):
        return

    def answer_modal(val):
        meta = _g("LATEST_STATE", {}).get("modal_meta") or {}
        if meta.get("id") == "title_screen" and str(val) in ("library", "help"):
            fn = _g("open_card_library" if str(val) == "library" else "open_help_index")
            if callable(fn):
                try:
                    _g("play_sfx")("ui_click")
                except Exception:
                    pass
                fn()
                return
        return orig(val)

    answer_modal._ui0710 = True
    _G["answer_modal"] = answer_modal


def _wrap_input():
    """With the Market or Standings up, Enter, Space, digits and arrows must not reach the hand behind them."""
    orig = _G.get("input")

    def _input(key, *a, **k):
        up = _ST.get("hub") is not None or (_g("UI072_STATE") or {}).get("standings") is not None
        if up and (key in ("enter", "space", "left arrow", "right arrow", "a", "d") or (len(str(key)) == 1 and str(key).isdigit())):
            return None
        return orig(key, *a, **k)
    if callable(orig):
        _G["input"] = _input


def install(g):
    """Called once by grindline3d.py with its globals() after grindline_ui076.install()."""
    global _G
    _G = g
    _wrap_menus()
    _wrap_roster()
    _wrap_desk_buttons()
    _wrap_herald()
    _wrap_title_extras_safe = _wrap_title_library
    _wrap_title_extras_safe()
    _wrap_input()
    try:
        _build_market_button()
    except Exception as exc:
        print(f"[grindline_ui0710] market button: {exc}")
    g["open_market"] = open_market
    g["UI0710_STATE"] = _ST
    g["UI0710_DRIVER"] = _Driver()
    g["apply_standees_0710"] = apply_standees
    return True
