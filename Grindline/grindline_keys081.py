"""GRINDLINE 0.8.1: every screen up to the first turn can be worked from the keyboard (Oracle, 12-22 19:53).

Arrow keys move the lit choice, Enter takes it, the number keys pick, Esc goes back. The mouse stays as it is: as soon as it
moves, the choice under it is the lit one again. The arrows and Enter work in every window with buttons; the number keys pick
by place only on the first screens, because later windows have letters and numbers of their own.
`step` and `order` are plain functions: (x0, y0, x1, y1) boxes, y downwards."""
ARROWS = {"left arrow": (-1, 0), "right arrow": (1, 0), "up arrow": (0, -1), "down arrow": (0, 1)}
FIRST = ("title_screen", "title_mode", "title_expansions", "field_guide", "table_rivals", "welcome_difficulty", "welcome_players")
ASIDE = ("", "next", "redo", "skills_switch", "suggest", "clear", "roll")           # buttons of a painted page that are not choices
_G, _ST = {}, {"lit": None, "frame": None}


def _mid(b):
    return (b[0] + b[2]) / 2.0, (b[1] + b[3]) / 2.0


def order(boxes):
    """Reading order: rows from the top, each from the left. Boxes whose middles are close in height are one row."""
    left, out = sorted(range(len(boxes)), key=lambda i: _mid(boxes[i])[1]), []
    while left:
        top = _mid(boxes[left[0]])[1]
        h = (boxes[left[0]][3] - boxes[left[0]][1]) * 0.5
        row = [i for i in left if _mid(boxes[i])[1] - top <= h]
        out += sorted(row, key=lambda i: _mid(boxes[i])[0])
        left = [i for i in left if i not in row]
    return out


def step(boxes, cur, way):
    """The box an arrow goes to from box `cur` (None: the first one). Nothing further that way: it stays."""
    if not boxes:
        return None
    if cur is None or not 0 <= cur < len(boxes):
        return order(boxes)[0]
    (cx, cy), (dx, dy), best = _mid(boxes[cur]), way, None
    for i, b in enumerate(boxes):
        x, y = _mid(b)
        along, across = (x - cx) * dx + (y - cy) * dy, abs((x - cx) * dy) + abs((y - cy) * dx)
        lo, hi, a0, a1 = (b[1], b[3], boxes[cur][1], boxes[cur][3]) if dx else (b[0], b[2], boxes[cur][0], boxes[cur][2])
        if i == cur or along <= 1:
            continue
        cost = along + across * (0.3 if min(hi, a1) > max(lo, a0) else 3.0)          # straight on first, then sideways
        if best is None or cost < best[0]:
            best = (cost, i)
    return cur if best is None else best[1]


# ------------------------------------------------------------------------------------------------ painted pages
def page_key(win, key):
    """A key on a painted page. True when it was used."""
    hits = win.hits
    if key in ARROWS:
        cur = next((i for i, h in enumerate(hits) if h[4] == win.hover), None)
        n = step([h[:4] for h in hits], cur, ARROWS[key])
        if n is not None:
            win.hold(hits[n][4])
        return True
    if key == "enter" and win.held and win.hover not in (None, "next"):
        t = win.hover
        win.press(t)
        if win.enabled and win.hits:
            toks = [h[4] for h in win.hits]
            win.hold("next" if "next" in toks and t not in ("more", "less") and not t.startswith(("more:", "less:")) else t if t in toks else None)
        return True
    if key == "enter" and not any(h[4] == "next" for h in hits):                       # the page isn't answered yet: show where to go on
        toks = [h[4] for h in hits]
        if len([t for t in toks if t]) > 1:
            win.hold("suggest" if "suggest" in toks else next(t for t in toks if t not in ASIDE))
            return True
    if len(key) == 1 and key in "123456789":
        picks = [i for i, h in enumerate(hits) if h[4] not in ASIDE and not str(h[4]).startswith(("less:", "more:", "tab:", "page:"))]
        ls = [picks[j] for j in order([hits[i][:4] for i in picks])]
        if int(key) <= len(ls):
            win.press(hits[ls[int(key) - 1]][4])
        return True
    return False


# ------------------------------------------------------------------------------------------------ windows with buttons
def _live():
    return [b for b in _G.get("modal_btns") or [] if type(b).__name__ == "Button" and b.enabled and callable(getattr(b, "on_click", None))]


def _light(b):
    """The lit choice gets a dark frame: on a green button a green tint shows nothing."""
    from PIL import Image, ImageDraw
    from ursina import Entity, Texture, color
    f = _ST.get("frame")
    if f is not None:
        _G["_destroy_quiet"](f)
        _ST["frame"] = None
    _ST["lit"] = b
    if b is None:
        return
    w, h = int(abs(b.scale_x) * 1080) + 16, int(abs(b.scale_y) * 1080) + 16
    im = Image.new("RGBA", (w * 2, h * 2), (0, 0, 0, 0))
    ImageDraw.Draw(im).rounded_rectangle((5, 5, w * 2 - 6, h * 2 - 6), 40, fill=(120, 214, 170, 46), outline=(20, 92, 68, 255), width=12)
    f = _ST["frame"] = Entity(parent=b.parent, model="quad", texture=Texture(im), scale=(w / 1080, h / 1080), position=(b.x, b.y, b.z - 0.004), color=color.white, unlit=True)
    _G["modal_btns"].append(f)                      # goes away with the window


def _box(b):
    return (b.x - abs(b.scale_x) / 2, -b.y - abs(b.scale_y) / 2, b.x + abs(b.scale_x) / 2, -b.y + abs(b.scale_y) / 2)


def window_key(key):
    LS = _G["LATEST_STATE"]
    if not (LS.get("waiting_modal") and _G["modal_root"].enabled) or (LS.get("modal_meta") or {}).get("input_mode", "buttons") != "buttons":
        return False
    mid, bs = str((LS.get("modal_meta") or {}).get("id") or ""), _live()
    lit = _ST["lit"] if _ST["lit"] in bs else None
    if key in ARROWS and bs:
        bx = [tuple(v * 1000 for v in _box(b)) for b in bs]
        _light(bs[step(bx, bs.index(lit) if lit is not None else None, ARROWS[key])])
        return True
    if key == "enter" and lit is not None:
        _ST["lit"] = None
        lit.on_click()
        return True
    if mid in FIRST and len(key) == 1 and key in "123456789" and bs:
        od = order([tuple(v * 1000 for v in _box(b)) for b in bs])
        if int(key) <= len(od):
            bs[od[int(key) - 1]].on_click()
        return True
    if mid in FIRST and mid != "title_screen" and key == "escape":            # Esc is Back
        toks = [str(v) for v in ((LS.get("modal_meta") or {}).get("tok_map") or {}).values()]
        if "back" in toks or "" in toks:
            _G["answer_modal"]("back" if "back" in toks else "")
            return True
    if mid == "title_screen" and key == "enter":
        _G["answer_modal"]("continue" if "continue" in [str(v) for v in (LS.get("modal_meta") or {}).get("tok_map", {}).values()] and _continue_ok() else "new")
        return True
    return False


def _continue_ok():
    m = _G["gp"].PLAY.get("menu") or _ST.get("menu") or {}
    return any(o.get("key") == "continue" and not o.get("disabled") for o in m.get("options") or [])


def install(g):
    global _G
    _G = g
    old, menu_ = g["input"], g["open_structured_menu_ui"]

    def _input(key):
        try:
            if not (g.get("LIBHELP") or {}).get("open") and not any(g[k].enabled for k in ("help_modal_root", "stat_sheet_root", "herald_paper_root", "eow_modal_root", "finale_root", "cutin_root")) and window_key(key):
                return
        except Exception as exc:
            print(f"[keys] {exc!r}")
        return old(key)
    for k in vars(old):
        setattr(_input, k, getattr(old, k))

    def _menu(menu, say_lines=None, prompt=""):
        _ST["lit"], _ST["frame"], _ST["menu"] = None, None, menu
        return menu_(menu, say_lines, prompt)
    for k in vars(menu_):
        setattr(_menu, k, getattr(menu_, k))
    g["input"], g["open_structured_menu_ui"] = _input, _menu
