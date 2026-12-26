"""GRINDLINE 0.7.16 r2: a ruler for the interface (Michael, 12-21: "the texts are not in the frames ... the text is
not a good size"). Run inside the live game (the picture tour calls it on every screen). For every line of text on
screen it reports:
  small  the letters are under min_px tall on this screen
  out    the text runs past the edge of the box or button it sits on
  over   two texts in the same window cover each other
Nothing is changed; it only measures. audit() returns a list of dicts; report() makes one text line per finding.
"""


def _alive_visible(e):
    n = e
    try:
        if e.is_empty() or e.isHidden():
            return False
    except Exception:
        return False
    while n is not None:
        if not getattr(n, "enabled", True):
            return False
        if getattr(n, "visible_self", True) is False:
            return False
        n = getattr(n, "parent", None)
        if n is None or type(n).__name__ in ("Scene", "NodePath", "PandaNode"):
            break
    return True


def _under_ui(e, ui):
    n = e
    while n is not None and hasattr(n, "parent"):
        if n is ui:
            return True
        n = n.parent
    return False


def _root_under_ui(e, ui):
    n = e
    last = e
    while n is not None and hasattr(n, "parent"):
        if n.parent is ui:
            return n
        last = n
        n = n.parent
    return last


def _box(e, ui):
    try:
        b = e.getTightBounds(ui)
    except Exception:
        return None
    if not b:
        return None
    lo, hi = b
    x0, x1 = float(lo[0]), float(hi[0])
    y0, y1 = float(lo[1]), float(hi[1])
    if x1 - x0 <= 0 or y1 - y0 <= 0:
        return None
    return (x0, y0, x1, y1)


def audit(min_px=15.0, edge_px=4.0, skip_scrolling=True):
    from ursina import scene, camera, Text
    import builtins
    base = builtins.base
    ui = camera.ui
    W, H = base.win.getXSize(), base.win.getYSize()
    aspect = W / float(H)
    texts, quads = [], []
    for e in list(scene.entities):
        try:
            if not _alive_visible(e) or not _under_ui(e, ui):
                continue
        except Exception:
            continue
        if isinstance(e, Text):
            s = " ".join(str(getattr(e, "text", "") or "").split())
            if not s:
                continue
            bx = _box(e, ui)
            if bx is None:
                continue
            try:
                pxh = float(e.text_nodes[0].getScale(ui)[1]) * H if e.text_nodes else 0.0
            except Exception:
                pxh = 0.0
            texts.append((e, s, bx, pxh))
        else:
            if getattr(e, "model", None) is None:
                continue
            bx = _box(e, ui)
            if bx is None:
                continue
            w, h = bx[2] - bx[0], bx[3] - bx[1]
            if w * h > 0.80 * aspect:              # a full-screen shade is not a frame
                continue
            try:
                a = float(e.color[3]) if getattr(e, "color", None) is not None else 1.0
            except Exception:
                a = 1.0
            if a < 0.08 and getattr(e, "texture", None) is None:
                continue
            quads.append((e, bx, w * h))
    out = []

    def to_px(bx):
        return (int(W / 2 + bx[0] * H), int(H / 2 - bx[3] * H), int(W / 2 + bx[2] * H), int(H / 2 - bx[1] * H))

    for e, s, bx, pxh in texts:
        px = to_px(bx)
        on_screen = px[2] > 0 and px[0] < W and px[3] > 0 and px[1] < H
        if not on_screen:
            continue
        if 0 < pxh < min_px:
            out.append({"kind": "small", "text": s[:70], "px": round(pxh, 1), "at": px})
        if getattr(e, "_scrolling_0716", False):
            continue
        cx, cy = (bx[0] + bx[2]) * 0.5, (bx[1] + bx[3]) * 0.5
        t_area = (bx[2] - bx[0]) * (bx[3] - bx[1])
        best = None
        for q, qb, area in quads:                  # the smallest box that holds most of the text is its frame
            ix = min(bx[2], qb[2]) - max(bx[0], qb[0])
            iy = min(bx[3], qb[3]) - max(bx[1], qb[1])
            if ix > 0 and iy > 0 and (ix * iy) >= 0.60 * t_area:
                if best is None or area < best[2]:
                    best = (q, qb, area)
        if best is None:
            for q, qb, area in quads:
                if qb[0] <= cx <= qb[2] and qb[1] <= cy <= qb[3]:
                    if best is None or area < best[2]:
                        best = (q, qb, area)
        if best is not None:
            qb = best[1]
            over = (max(0.0, qb[0] - bx[0]) * H, max(0.0, bx[2] - qb[2]) * H, max(0.0, qb[1] - bx[1]) * H, max(0.0, bx[3] - qb[3]) * H)
            wide = (qb[2] - qb[0]) > 1.6 * aspect * 0.5 and skip_scrolling and (bx[2] - bx[0]) > (qb[2] - qb[0])
            if max(over) > edge_px and not wide:
                out.append({"kind": "out", "text": s[:70], "px": round(pxh, 1), "at": px,
                            "past": {"left": round(over[0]), "right": round(over[1]), "bottom": round(over[2]), "top": round(over[3])},
                            "box": to_px(qb), "on": str(getattr(best[0], "name", "") or type(best[0]).__name__)[:40]})
        if px[0] < -edge_px or px[2] > W + edge_px or px[1] < -edge_px or px[3] > H + edge_px:
            if not (skip_scrolling and (px[2] - px[0]) > W * 0.6):
                out.append({"kind": "out", "text": s[:70], "px": round(pxh, 1), "at": px, "past": {"screen": True}, "box": (0, 0, W, H), "on": "screen"})
    by_root = {}
    for item in texts:
        by_root.setdefault(id(_root_under_ui(item[0], ui)), []).append(item)
    for grp in by_root.values():
        for i in range(len(grp)):
            for j in range(i + 1, len(grp)):
                a, b = grp[i][2], grp[j][2]
                ix = min(a[2], b[2]) - max(a[0], b[0])
                iy = min(a[3], b[3]) - max(a[1], b[1])
                if ix <= 0 or iy <= 0:
                    continue
                small_area = min((a[2] - a[0]) * (a[3] - a[1]), (b[2] - b[0]) * (b[3] - b[1]))
                if small_area > 0 and (ix * iy) / small_area > 0.30 and grp[i][1] != grp[j][1]:
                    out.append({"kind": "over", "text": grp[i][1][:50], "other": grp[j][1][:50], "px": round(grp[i][3], 1), "at": to_px(a)})
    return out


def report(items):
    lines = []
    for it in items:
        if it["kind"] == "small":
            lines.append(f"small {it['px']}px at {it['at'][0]},{it['at'][1]} | {it['text']}")
        elif it["kind"] == "out":
            past = ", ".join(f"{k} {v}" for k, v in it["past"].items() if v)
            lines.append(f"out   ({past}) of {it.get('on')} at {it['at'][0]},{it['at'][1]} | {it['text']}")
        else:
            lines.append(f"over  at {it['at'][0]},{it['at'][1]} | {it['text']}  <->  {it.get('other')}")
    return lines
