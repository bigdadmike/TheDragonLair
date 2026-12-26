"""0.8.0 step 3: the name labels over the pieces on the board. PC-Ops (Windows, 16:15) found one half behind the Market button and one
half behind a rival's card; hand play found two on top of each other. A label that would be half covered is put away until there is room.
You first, then the rivals, then Barnaby and the travellers."""
import time

GAP = 0.004
TOP, LIST = 0.336, (-0.535, 0.010)          # the lower edge of the ticker; the right and lower edge of the players' list
_ST = {"next": 0.0, "hidden": 0}


def keep(labels, blocks):
    """labels: [(key, (x0, y0, x1, y1))] in order of importance. blocks: boxes of the screen's own furniture. Gives back the keys to show."""
    show, taken = [], list(blocks)
    for k, b in labels:
        if b is None or any(b[0] < t[2] - GAP and b[2] > t[0] + GAP and b[1] < t[3] - GAP and b[3] > t[1] + GAP for t in taken):
            continue
        show.append(k)
        taken.append(b)
    return show


def _box(e):
    """The box, in interface units, of a label that faces the camera; None when it is behind the camera."""
    from panda3d.core import Point2, Point3
    from ursina import camera, scene
    p = camera.getRelativePoint(scene, Point3(*e.world_position))
    c, r = Point2(), Point2()
    ws = e.world_scale
    if p.z <= 0.3:                                      # Ursina: x right, y up, z ahead
        return None
    on = base.camLens.project(p, c)                     # noqa: F821
    base.camLens.project(Point3(p.x + ws[0] / 2.0, p.y + ws[1] / 2.0, p.z), r)      # noqa: F821
    if not on:
        return None
    from ursina import window
    a = window.aspect_ratio / 2.0
    w, h = abs(r.x - c.x) * a, abs(r.y - c.y) * 0.5
    return (c.x * a - w, c.y * 0.5 - h, c.x * a + w, c.y * 0.5 + h)


def _flat(e):
    from ursina import camera
    p, s = camera.ui.getRelativePoint(e.parent, e.getPos()), e.world_scale
    u = camera.ui.world_scale
    w, h = s[0] / u[0] / 2.0, s[1] / u[1] / 2.0
    return (p[0] - w, p[1] - h, p[0] + w, p[1] + h)


def step(g, u10):
    now = time.time()
    if now < _ST["next"]:
        return
    _ST["next"] = now + 0.12
    ls = []
    seats = g.get("standees") or {}
    for who in sorted(seats, key=lambda k: (k != "You", k != (g.get("CAM") or {}).get("active_who"), k)):
        ls.append(seats[who].name_pill)
    if g.get("purveyor_pill") is not None:
        ls.append(g["purveyor_pill"])
    ls += [e["pill"] for e in (u10.get("tv_ents") or {}).values() if e.get("pill") is not None and e["root"].enabled]
    ls = [e for e in ls if e.enabled]
    blocks = [(-9.0, TOP, 9.0, 9.0), (-9.0, LIST[1], LIST[0], TOP)]      # the top bar with the ticker, and the players' list
    mk = u10.get("market_btn")
    if mk and mk["root"].enabled and mk["btn"].enabled:
        blocks.append(_flat(mk["btn"]))
    if g.get("rival_replay_root") is not None and g["rival_replay_root"].enabled:
        blocks.append((-0.030, 0.180, 0.730, TOP))          # the card that tells a rival's turn
    if g.get("rival_card_inset") is not None and g["rival_card_inset"].enabled and g["rival_replay_root"].enabled:
        blocks.append(_flat(g["rival_inset_art"]))
    show = set(keep([(i, _box(e)) for i, e in enumerate(ls)], blocks))
    _ST["hidden"] = len(ls) - len(show)
    for i, e in enumerate(ls):
        if getattr(e, "_put_away", False) == (i in show):
            e._put_away = i not in show
            e.hide() if e._put_away else e.show()
