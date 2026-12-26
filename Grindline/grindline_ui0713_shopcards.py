"""GRINDLINE 0.7.15_r3 Framed Shop & Career Cards UI (P0_GEM-234 + P0_GEM-339 + P0_GEM-360).

Fixes in 0.7.15_r3:
  - Card Buy/Bargain buttons pass `reason=""` to `_add_modal_btn` so narrow buttons never overflow
    with appended "(Need Tier 2)" / "(Pet the cat first)" text (the card renders `disabled_reason`
    cleanly in its own dedicated slot above the buttons).
  - Auto-fits footer action buttons (such as "Pet the Cat · 1 Rest card · +2 Joy") so labels never
    run past their button borders.
  - Bargain flaw line distinguishes upgrades ("Half price. 1 in 6 chance it acts up weekly.") from
    consumables ("Half price. 1 in 6 chance it fizzles.") and only shows when a Bargain option exists.
"""
import os
import textwrap
from ursina import Button, Entity, Func, Texture, color

HERE = os.path.dirname(os.path.abspath(__file__))
_G = {}
_ST = {"hover_card": None, "missing_art": set(), "checks": {}, "page": 0}
SHOP_MENU_IDS = frozenset({
    "shop_visit",
    "desk_gear",
    "nightmarket_visit",
    "news_counter_shop",
})
PER_PAGE = 4
SZ = 1.25                 # 0.7.16: card size against the 0.7.15 layout
INK_ESPRESSO = color.rgb32(48, 32, 20)
MUTED_ESPRESSO = color.rgb32(92, 74, 62)
LOCK_RED = color.rgb32(176, 46, 38)

UPGRADE_ITEM_HINTS = (
    "upgrade", "gear", "laptop", "bike", "scooter", "car", "hatchback",
    "suv", "suit", "blazer", "monitor", "textbook", "planner", "lunchbox",
    "kit", "flask", "earbuds", "watch", "chair", "desk", "bag",
)


def _noop():
    return None


def _chrome_tex(key):
    try:
        import grindline_ui0713_chrome as _ch
        return _ch.load_chrome_textures().get(key)
    except Exception:
        return None


_STANDIN_TINTS = ((214, 232, 244), (244, 226, 208), (222, 238, 216), (238, 222, 240), (246, 236, 200), (216, 236, 232))


def _standin_pil(label):
    """An item with no picture on this PC gets a plain pastel tile with its initials, sized to sit inside the
    arch (0.7.16: the old stand-in was a tiny name card on a white box wider than the arch)."""
    from PIL import Image, ImageDraw
    W, H = 320, 200
    words = [w for w in str(label or "Item").replace("-", " ").split() if w[:1].isalnum()]
    ini = "".join(w[0] for w in words[:2]).upper() or "?"
    tint = _STANDIN_TINTS[sum(ord(c) for c in str(label or "")) % len(_STANDIN_TINTS)]
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((4, 4, W - 5, H - 5), radius=26, fill=tint + (255,), outline=(150, 124, 92, 255), width=4)
    try:
        fnt = _G["_load_ui_font"](96, bold=True)
        d.text((W // 2, H // 2), ini, fill=(72, 52, 38, 255), anchor="mm", font=fnt)
    except Exception:
        d.text((W // 2, H // 2), ini, fill=(72, 52, 38, 255), anchor="mm")
    return im


def _card_tex(opt):
    from PIL import Image
    iid = opt.get("item_id") or opt.get("card_id") or ""
    clean_title = str(opt.get("label", "")).replace("Buy ", "").strip()
    pil_im, is_banner = None, False
    try:
        import grindline_libhelp0713 as _lh
        bp, is_banner = _lh.resolve_library_art(iid, HERE)
        if bp and os.path.isfile(bp):
            pil_im = Image.open(bp).convert("RGBA")
    except Exception:
        pass
    if pil_im is None:
        art = opt.get("art")
        if art:
            p = art if os.path.isabs(art) else os.path.join(HERE, art)
            if os.path.isfile(p):
                try:
                    pil_im = Image.open(p).convert("RGBA")
                    is_banner = ("cards_banner_v3" in p.replace("\\", "/"))
                except Exception:
                    pil_im = None
    standin = pil_im is None
    if standin:
        _ST["missing_art"].add(str(iid or clean_title or "unknown"))
        pil_im = _standin_pil(clean_title)
        is_banner = False
    try:
        import grindline_libhelp0713 as _lh
        if not standin:                    # the card names the item on its band; a stand-in needs no second label
            pil_im = _lh.ensure_banner_card_pil(pil_im, title_text=clean_title, is_native_banner=is_banner)
    except Exception:
        pass
    tx = Texture(pil_im)
    try:
        tx.filtering = "mipmap"
    except Exception:
        pass
    return tx, is_banner


def _group_shop_cards(options):
    cards, by_id, actions, leave = [], {}, [], None
    for o in options or []:
        cat = o.get("category")
        if cat == "leave" or str(o.get("key", "")) == "":
            leave = o
        elif cat == "action":
            actions.append(o)
        elif cat == "bargain":
            iid = o.get("item_id")
            if iid and iid in by_id:
                by_id[iid]["bargain"] = o
            else:
                cards.append({"buy": o, "bargain": None})
        else:                       # anything for sale or to pick is a card, with or without a category
            entry = {"buy": o, "bargain": None}
            cards.append(entry)
            if o.get("item_id"):
                by_id[o["item_id"]] = entry
    return cards, actions, leave


def _wrap_full(text, width=26, max_lines=5):
    s = str(text or "").strip()
    if not s:
        return ""
    lines = textwrap.wrap(s, width=width)
    if len(lines) <= max_lines:
        return "\n".join(lines)
    wider = textwrap.wrap(s, width=width + 6)
    return "\n".join(wider[:max_lines])


def _fit_block(text, width, max_lines, scale, min_scale=0.27):
    """0.7.16 (GEM-385): the whole text, never cut. Wrap at `width` characters; if that needs more than
    `max_lines`, make the type a little smaller (so more characters and more lines fit) until it all shows.
    Returns (text, scale)."""
    s = " ".join(str(text or "").split())
    if not s:
        return "", scale
    sc = float(scale)
    while True:
        k = float(scale) / sc                       # smaller type: more characters a line, more lines in the same room
        lines = textwrap.wrap(s, width=max(8, int(width * k)))
        if len(lines) <= int(max_lines * k + 0.001) or sc <= min_scale:
            return "\n".join(lines), sc
        sc = max(min_scale, sc - 0.02)


_SHOP_KINDS = {}


def _shop_kind(item_id):
    """0.7.15 r4: the item's kind from grindline_shop.json (one_shot, multi_use or upgrade), or None."""
    if not _SHOP_KINDS:
        try:
            import json as _json
            with open(os.path.join(HERE, "grindline_shop.json"), encoding="utf-8") as fh:
                for it in _json.load(fh).get("items") or []:
                    _SHOP_KINDS[str(it.get("id"))] = str(it.get("kind") or "")
        except Exception:
            _SHOP_KINDS["_"] = ""
    return _SHOP_KINDS.get(str(item_id or "")) or None


def _is_upgrade_item(buy_o, menu_id=""):
    if str(menu_id) == "desk_gear":
        return True
    if str(buy_o.get("category", "")).lower() == "upgrade":
        return True
    if str(buy_o.get("kind", "")).lower() in ("upgrade", "gear", "permanent"):
        return True
    kind = _shop_kind(buy_o.get("item_id"))
    if kind:                                   # 0.7.15 r4: the shop's own kind decides (Coffee Punch Card is multi_use)
        return kind == "upgrade"
    import re as _re
    blob = f"{buy_o.get('item_id', '')} {buy_o.get('label', '')} {buy_o.get('effect', '')}".lower()
    words = set(_re.findall(r"[a-z]+", blob))  # whole words only: "car" must not match "card"
    return any(h in words for h in UPGRADE_ITEM_HINTS)


def bargain_flaw_copy(buy_o, bar_o, menu_id=""):
    """P0_GEM-360 #6: Show 'fizzles' ONLY for consumables; upgrades say 'acts up weekly'."""
    if bar_o is None:
        return ""
    if _is_upgrade_item(buy_o, menu_id=menu_id):
        return "Half price, but 1 in 6 break down."
    return "Half price, but 1 in 6 do nothing."


def _clean_action_label(ao):
    raw = str(ao.get("button_label") or ao.get("label") or "").strip()
    if "haggle" in raw.lower():
        return "Haggle · 25% off one item on 14+"
    return raw


def _fit_btn_label(lbl_ent, text_str, btn_w, room=0.66):
    """Shrink a button's label so it stays inside the pill.
    0.7.15 r4: measures the real text (Text.width x scale) and keeps it inside `room` of the button,
    because Prism's v4 pills have a gold rim and soft edges, so only about two-thirds of the quad is pill face."""
    if lbl_ent is None:
        return
    try:
        cur_sc = float(getattr(lbl_ent, "scale_x", 0.50) or 0.50)
        try:
            w_now = float(lbl_ent.width) * cur_sc
        except Exception:
            w_now = 0.0145 * max(1, len(str(text_str or ""))) * cur_sc
        target = float(btn_w) * float(room)
        if w_now > target > 0:
            lbl_ent.scale = max(0.26, cur_sc * target / w_now)
    except Exception:
        pass


def open_shop_cards_window(menu, page=0, say_lines=None):
    g = _G
    if say_lines is None:
        say_lines = _ST.get("say_lines")           # Prev / Next redraw the same visit
    _ST["say_lines"] = say_lines
    g["clear_modal_ui"]()
    ls = g["LATEST_STATE"]
    ls["waiting_modal"] = True
    ls["heart_text_active"] = False
    ls["num_input_buf"] = ""
    kit = g.get("UI_KIT_TEX") or {}
    g["modal_title"].text = ""
    g["modal_body"].text = ""
    mid = str(menu.get("id") or "")

    cards, actions, leave = _group_shop_cards(menu.get("options") or [])
    total_pages = max(1, (len(cards) + PER_PAGE - 1) // PER_PAGE)
    page = max(0, min(int(page), total_pages - 1))
    _ST["page"] = page
    page_cards = cards[page * PER_PAGE:(page + 1) * PER_PAGE]

    W, H = 1.56, 0.88
    modal_tex = _chrome_tex("panel_large") or kit.get("panel_large")
    panel_fill = color.white if modal_tex else color.rgb32(246, 239, 224)
    g["_add_modal_box"](W, H, 0.0, 0.0, z=0.018, fill=panel_fill, tex=modal_tex)

    title_txt = g["_no_bang"](menu.get("title") or "Shop")
    if total_pages > 1:
        title_txt += f" ({page + 1}/{total_pages})"
    g["_add_modal_txt"](title_txt, 0.0, H * 0.405, scale=0.72, origin=(0, 0),
                        col=INK_ESPRESSO, bold=True, colorize=False)

    close_fn = g.get("add_modal_close_x")
    if callable(close_fn) and leave is not None:      # a forced choice (career_offer) has no way out
        close_fn(W=W, H=H, token="")

    # 0.7.16 (GEM-385): what just happened in the shop is printed in the window, in bold, above the cards:
    # "Rolled 12 +2 = 14. The owner sighs. 25% off the socks.", "The wheel says 7. Joy +2."  Before, a haggle,
    # a Prize Wheel spin and a purchase changed the numbers and said nothing.
    news = []
    try:
        news = g["news_lines_0716"](say_lines, menu.get("subtitle") or "", menu.get("options") or [], keep=2)
    except Exception:
        news = []
    sub_s = g["_no_bang"](menu.get("subtitle") or "")
    if news and len(sub_s) > 44:
        news = []                                    # a long subtitle keeps its own line; it does not fit the title row
    if news:
        news_s = "\n".join(textwrap.wrap(" ".join(news), width=86)[:2])
        g["_add_modal_txt"](news_s, 0.0, H * 0.362, scale=0.58, origin=(0, 0), col=INK_ESPRESSO, bold=True, colorize=False)
        if sub_s:
            g["_add_modal_txt"](sub_s[:60], W * 0.5 - 0.115, H * 0.405, scale=0.56, origin=(0.5, 0), col=INK_ESPRESSO)
    elif sub_s:
        sub_lines = _wrap_full(sub_s, width=80, max_lines=2)
        g["_add_modal_txt"](sub_lines, 0.0, H * 0.362, scale=0.58, origin=(0, 0), col=INK_ESPRESSO)

    n = max(1, len(page_cards))
    # 0.7.16: four cards across sit closer (the frame art has clear margins, so the quads may overlap a little);
    # each card and its text come out about 9% larger than with the old gap
    gap = 0.024 if n <= 3 else -0.012
    inner_w = W - 0.22
    # 0.7.16 (GEM-385): the cards fill the window's height (they left a third of it empty), so the item text is
    # 25% larger. Every offset and type size below is multiplied by SZ.
    cw = min(0.315 * SZ, (inner_w - (n - 1) * gap) / n)
    SZc = cw / 0.315 if cw < 0.315 * SZ else SZ
    ch = 0.51 * SZc
    y = -0.021
    toks = {}
    card_frame_tex = _chrome_tex("shop_card")

    for col, entry in enumerate(page_cards):
        x = -((n - 1) * (cw + gap)) * 0.5 + col * (cw + gap)
        buy_o = entry["buy"]
        bar_o = entry["bargain"]
        dis = bool(buy_o.get("disabled"))

        if card_frame_tex is not None:
            bg_col = color.white if not dis else color.rgb32(214, 212, 218)
            hi_col = color.rgb32(255, 253, 246) if not dis else bg_col
        else:
            bg_col = color.rgb32(252, 248, 236) if not dis else color.rgb32(232, 230, 236)
            hi_col = color.rgb32(255, 252, 240) if not dis else bg_col

        card_btn = Button(text="", parent=g["modal_root"], model="quad", texture=card_frame_tex,
                          color=bg_col, highlight_color=hi_col, scale=(cw, ch), position=(x, y, 0.005))

        if not dis:
            def _on_enter(b=card_btn, base=(cw, ch)):
                if not b or (callable(getattr(b, "is_empty", None)) and b.is_empty()):
                    return
                b.scale = (base[0] * 1.025, base[1] * 1.025)

            def _on_exit(b=card_btn, base=(cw, ch)):
                if not b or (callable(getattr(b, "is_empty", None)) and b.is_empty()):
                    return
                b.scale = base

            card_btn.on_mouse_enter = _on_enter
            card_btn.on_mouse_exit = _on_exit
        else:
            card_btn.on_mouse_enter = _noop
            card_btn.on_mouse_exit = _noop
        g["modal_btns"].append(card_btn)

        framed = card_frame_tex is not None
        # 0.7.15 r4: with Prism's shop-card frame the picture sits in the arch window, the name on the wood
        # band, and the rest in the lower panel; the frame's visible width is about 3/4 of the quad.
        L = ({"pic": (cw * 0.38, cw * 0.38 / 1.6, 0.092), "head": -0.041, "desc": -0.066, "desc_w": 27, "desc_n": 4,
              "reason": -0.130, "flaw": -0.146, "flaw_w": 34, "btn_y": -0.193, "btn_h": 0.040,
              "pair_dx": 0.160, "pair_w": 0.30, "single_w": 0.60, "head_w": 0.66}
             if framed else
             {"pic": (cw * 0.72, 0.128, 0.150), "head": 0.064, "desc": 0.036, "desc_w": 26, "desc_n": 4,
              "reason": -0.092, "flaw": -0.134, "flaw_w": 28, "btn_y": -0.200, "btn_h": 0.043,
              "pair_dx": 0.215, "pair_w": 0.40, "single_w": 0.78, "head_w": 0.92})
        SZ_ = SZc
        for _k in ("head", "desc", "reason", "flaw", "btn_y", "btn_h"):
            L[_k] = L[_k] * SZ_
        L["pic"] = (L["pic"][0], L["pic"][1] * (SZ_ if not framed else 1.0), L["pic"][2] * SZ_)
        ctex, _is_banner = _card_tex(buy_o)
        pic = Entity(parent=g["modal_root"], model="quad", texture=ctex,
                     scale=(L["pic"][0], L["pic"][1]), position=(x, y + L["pic"][2], -0.005), color=color.white, unlit=True)
        g["modal_btns"].append(pic)
        if callable(g.get("ART0717_STAMP")):          # 0.7.17: the painted lock and bargain stamps
            g["ART0717_STAMP"](buy_o, bar_o, x, y + L["pic"][2], cw, SZ_)

        clean_nm = str(buy_o.get("label", "")).replace("Buy ", "").strip()
        price = str(buy_o.get("cost", "")).strip()
        head_s = f"{clean_nm} · {price}" if (clean_nm and price) else (price or clean_nm)
        if head_s:
            h_scale = (0.50 if len(head_s) <= 24 else 0.45) * SZc
            h_ent = g["_add_modal_txt"](head_s, x, y + L["head"], scale=h_scale, origin=(0, 0),
                                        col=INK_ESPRESSO, bold=True, colorize=False)
            _fit_btn_label(h_ent, head_s, cw, room=L["head_w"])

        eff = str(buy_o.get("detail") or buy_o.get("effect") or "")
        if buy_o.get("ride_note"):                # 0.7.17: "Replaces your E-Scooter. You get $120 back..."
            import re as _re                      # the short line first; the bargain warning only on a bargain
            eff = _re.sub(r"^Permanent gear: ", "", eff)
            if "bargain" not in str(buy_o.get("button_label", "")):
                eff = _re.sub(r"\s*(Bargain copy catch: |Retail only).*$", "", eff)
            eff = f"{buy_o['ride_note']} {eff}"
        # 0.7.16: with no reason and no bargain line under it, the description may use their room too
        has_reason = bool(dis and buy_o.get("disabled_reason"))
        # 0.7.16: with a reason and no bargain line the reason sits lower (where the bargain line would be) and the
        # description gets one line more, not two; before, a six-line description ran into the red reason.
        desc_room = L["desc_n"] + (0 if has_reason else 1) + (0 if bar_o is not None else (1 if has_reason else 2))
        # 0.7.16 (Michael, 12-21: "the writing needs to be larger"): item text 0.37 -> 0.50 (x1.17 card size), which
        # is 10 px -> 16 px on a 1080p screen; it only goes smaller when a long text would not fit the panel
        wrapped, d_sc = _fit_block(g["_no_bang"](eff), L["desc_w"], desc_room, (0.50 if framed else 0.46) * SZc, min_scale=0.36)
        g["_add_modal_txt"](wrapped, x, y + L["desc"], scale=d_sc, origin=(0, 0.5), col=INK_ESPRESSO)

        if dis and buy_o.get("disabled_reason"):
            dr_s = _wrap_full(str(buy_o["disabled_reason"]), width=28, max_lines=2)
            g["_add_modal_txt"](dr_s, x, y + (L["reason"] if bar_o is not None else L["flaw"]), scale=(0.44 if framed else 0.42) * SZc, origin=(0, 0),
                                col=LOCK_RED, bold=True, colorize=False)
        if bar_o is not None:
            flaw_s = bargain_flaw_copy(buy_o, bar_o, menu_id=mid)
            if flaw_s:
                fw = _wrap_full(flaw_s, width=L["flaw_w"], max_lines=2)
                g["_add_modal_txt"](fw, x, y + L["flaw"], scale=(0.45 if framed else 0.44) * SZc, origin=(0, 0.5), col=MUTED_ESPRESSO)

        btok = str(buy_o.get("key", ""))
        if bar_o is not None:
            # Pass reason="" so _add_modal_btn does NOT append "(Need Tier 2)" onto the narrow pill!
            b_lbl = f"Buy {price}".strip()
            res_b = g["_add_modal_btn"](b_lbl, btok, x - cw * L["pair_dx"], y + L["btn_y"], cw * L["pair_w"], L["btn_h"],
                                        disabled=dis, reason="", primary=(not dis))
            if isinstance(res_b, tuple) and len(res_b) >= 2:
                _fit_btn_label(res_b[1], b_lbl, cw * L["pair_w"])
            rtok = str(bar_o.get("key", ""))
            r_lbl = f"Bargain {bar_o.get('cost', '')}".strip()
            res_r = g["_add_modal_btn"](r_lbl, rtok, x + cw * L["pair_dx"], y + L["btn_y"], cw * L["pair_w"], L["btn_h"],
                                        disabled=bool(bar_o.get("disabled")), reason="")
            if isinstance(res_r, tuple) and len(res_r) >= 2:
                _fit_btn_label(res_r[1], r_lbl, cw * L["pair_w"])
            if not dis and btok:
                toks[btok.lower()] = btok
            if not bar_o.get("disabled") and rtok:
                toks[rtok.lower()] = rtok
        else:
            blbl = buy_o.get("button_label") or f"Buy {price}".strip() or buy_o.get("label", "Select")
            if len(str(blbl)) > 30:
                blbl = (f"Buy {price}" if price else "Pick")
            res_s = g["_add_modal_btn"](str(blbl), btok, x, y + L["btn_y"], cw * L["single_w"], L["btn_h"],
                                        disabled=dis, reason="", primary=(not dis))
            if isinstance(res_s, tuple) and len(res_s) >= 2:
                _fit_btn_label(res_s[1], str(blbl), cw * L["single_w"])
            if not dis and btok:
                toks[btok.lower()] = btok

    foot_y = -H * 0.412
    ax = -0.62
    if total_pages > 1:
        pb, _pl = g["_add_modal_btn"]("Prev", "", ax + 0.075, foot_y, 0.15, 0.044)
        pb.on_click = Func(open_shop_cards_window, menu, (page - 1) % total_pages)
        nb, _nl = g["_add_modal_btn"]("Next", "", ax + 0.235, foot_y, 0.15, 0.044)
        nb.on_click = Func(open_shop_cards_window, menu, (page + 1) % total_pages)
        ax += 0.33

    shown_actions = actions[:2]
    avail_w = max(0.36, 0.38 - ax)
    act_w = min(0.46, (avail_w - 0.02 * max(0, len(shown_actions) - 1)) / max(1, len(shown_actions)))
    for ao in shown_actions:
        atok = str(ao.get("key", ""))
        lbl = _clean_action_label(ao)
        res_a = g["_add_modal_btn"](lbl, atok, ax + act_w * 0.5, foot_y, act_w, 0.044,
                                    disabled=bool(ao.get("disabled")), reason="")
        if isinstance(res_a, tuple) and len(res_a) >= 2:
            _fit_btn_label(res_a[1], lbl, act_w)
        if not ao.get("disabled") and atok:
            toks[atok.lower()] = atok
        ax += act_w + 0.02

    if leave is not None:
        g["_add_modal_btn"](str(leave.get("label", "Close")), "", 0.52, foot_y, 0.20, 0.044)
        toks[""] = ""

    ls["modal_tokens"] = list(toks)
    ls["modal_meta"] = {"id": menu.get("id"), "shop": menu.get("shop"), "tok_map": toks,
                        "enter_val": "" if leave is not None else None,
                        "input_mode": "shop" if menu.get("id") == "shop_visit" else "buttons"}
    g["modal_root"].enabled = True
    _ST["checks"]["last_shop_cards"] = len(page_cards)
    _ST["checks"]["total_pages"] = total_pages
    _ST["checks"]["chrome_v4_active"] = bool(card_frame_tex)


def install(g):
    global _G
    _G = g
    orig = g.get("open_structured_menu_ui")
    if orig is None or getattr(orig, "_ui0713_cards", False):
        return False

    def _wrapped(menu, say_lines=None, prompt=""):
        mid = str((menu or {}).get("id") or "")
        if mid in SHOP_MENU_IDS:
            try:
                ui10 = g.get("_UI0710")
                if ui10 is not None:            # this wrap sits outside ui0710's, so add Quill's descriptions here
                    ui10.enrich_market_menu(menu)
                return open_shop_cards_window(menu, page=0, say_lines=list(say_lines or []))
            except Exception as exc:
                print(f"[grindline_ui0713_shopcards] fell back: {exc}")
        return orig(menu, say_lines, prompt)

    _wrapped._ui0713_cards = True
    g["open_structured_menu_ui"] = _wrapped
    g["UI0713_SHOPCARDS_STATE"] = _ST
    return True
