"""GRINDLINE 0.7.6 interface layer (GEM-184), installed by grindline3d.py after grindline_ui075.

- Race to the finish strip under the Standings table: each seat's nearest of the five wins (Clock's GEM-185
  formulas in grindline076.race_rows), with the gate badge, a grudge marker on rivals, and a toggle to show
  all five paths.
- A slim race line on the HUD (your nearest win and its percent), refreshed each week.
- The role line on the stat sheet: job, tier, Experience and the next role-card unlock.
- Card windows (the Talisman-clean ones from 0.7.4) for Move House, the Role Draft and retiring a role card.

Prism's GEM-187 icons haven't landed, so the strip uses text badges; her PNGs drop into art/ui_076/ by name
(race_<win id>.png, grudge.png) and are picked up with no code change.
"""
import os

from ursina import Button, Entity, Text, camera, color, destroy

HERE = os.path.dirname(os.path.abspath(__file__))
_G = {}
_ST = {"strip": None, "show_all": False, "hud": None, "hud_week": None, "role_txt": None, "checks": {}}
WIN_SHORT = {"four_meter": "Four-Meter", "early_retirement": "Early Retirement", "corner_office": "Corner Office",
             "polymath": "Polymath", "market_singularity": "Market Singularity"}
NEW_CARD_MENUS = {"desk_home", "role_draft", "role_retire"}
LINE_H = 0.028
GROW = 0.05                                # the Standings window grows this much downward to fit the strip


def _g(k, d=None):
    return _G.get(k, d)


def _m076():
    try:
        import grindline076
        return grindline076
    except Exception:
        return None


def _game():
    gp = _g("gp")
    return getattr(gp, "G076", None) if gp is not None else None


def _rows():
    """Race rows for the seats in play, or [] before Week 1 (or with the legacy rules)."""
    m, g = _m076(), _game()
    ls = _g("LATEST_STATE") or {}
    players = ls.get("players") or []
    if m is None or g is None or not players or not ls.get("prices"):
        return []
    gp = _g("gp")
    try:
        swing = int((getattr(gp, "PLAY", {}) or {}).get("market_swing", 6) or 6)
    except Exception:
        swing = 6
    try:
        rows = m.race_rows(players, ls.get("data") or _g("DATA") or {}, ls.get("prices"), ls.get("deeds_by_id") or {},
                           int(ls.get("week", 1) or 1), swing, text=(g.text.get("race_strip") if hasattr(g, "text") else None))
    except Exception as exc:
        _ST["checks"]["race_error"] = str(exc)
        return []
    brink = dict((getattr(gp, "PLAY", {}) or {}).get("brink") or {})       # 0.7.11: On the Brink
    for r in rows:
        p = next((q for q in players if m._short(q) == r["seat"]), None)
        r["brink"] = brink.get(getattr(p, "name", None)) if p is not None else None
    grudges = getattr(g, "grudges", None)
    if grudges is not None:
        byname = {m._short(p): p for p in players}
        for r in rows:
            p = byname.get(r["seat"])
            try:
                r["grudge"] = grudges.badge(p) if p is not None and not r["is_you"] else None
            except Exception:
                r["grudge"] = None
    return rows


def _icon(name):
    p = os.path.join(HERE, "art", "ui_076", name)
    if not os.path.isfile(p):
        return None
    try:
        from PIL import Image
        from ursina import Texture
        return Texture(Image.open(p).convert("RGBA"))
    except Exception:
        return None


# ------------------------------------------------------------------------------------------------ standings strip
def _draw_strip(root, rows, n_table_rows):
    ink = _g("INK_DARK", color.black)
    muted = _g("MUTED_INK", color.gray)
    top = 0.205 - 0.059 - (n_table_rows - 0.5) * 0.064 - 0.012
    W = 1.08
    lines = rows[:4]                       # the four closest seats (a 5 or 6 seat table shows its top four)
    h = 0.036 + LINE_H * len(lines)
    Entity(parent=root, model="quad", color=color.rgb32(255, 248, 228), scale=(W, h), position=(0, top - h * 0.5, 0.0))
    Text("CLOSEST TO THE FINISH", parent=root, origin=(-0.5, 0), scale=0.60, position=(-W * 0.5 + 0.015, top - 0.016, -0.02),
         color=muted)
    tb = Button(text="", parent=root, model="quad", color=color.rgb32(236, 226, 200), highlight_color=color.rgb32(250, 238, 205),
                scale=(0.16, 0.026), position=(W * 0.5 - 0.09, top - 0.016, -0.01))
    Text("Show all five" if not _ST["show_all"] else "Nearest only", parent=root, origin=(0, 0), scale=0.54,
         position=(W * 0.5 - 0.09, top - 0.016, -0.03), color=ink)

    def _flip():
        _ST["show_all"] = not _ST["show_all"]
        _G["open_standings"]()
    tb.on_click = _flip
    bar_x0, bar_w = -0.10, 0.34
    for i, r in enumerate(lines):
        y = top - 0.040 - i * LINE_H
        seat = r["seat"]
        if r["is_you"]:
            dn = str((_g("LATEST_STATE") or {}).get("player_display_name") or "You")
            seat = (dn.split()[0][:15] if len(dn) > 15 else dn) + ("  (you)" if dn != "You" else "")
        _seat_t = Text(seat, parent=root, origin=(-0.5, 0), scale=0.60,
             position=(-W * 0.5 + 0.015, y, -0.02), color=ink)
        if _ST["show_all"]:
            txt = "  ".join(f"{WIN_SHORT[k].split()[0]} {v}%" + (" x" if r["closed"].get(k) else "")
                            for k, v in r["all"].items())
            Text(txt, parent=root, origin=(-0.5, 0), scale=0.52, position=(-0.30, y, -0.02), color=ink)
        else:
            Text(r["label"], parent=root, origin=(-0.5, 0), scale=0.58, position=(-0.30, y, -0.02), color=ink)
            Entity(parent=root, model="quad", color=color.rgb32(222, 214, 196), scale=(bar_w, 0.012),
                   position=(bar_x0 + bar_w * 0.5, y, -0.01))
            pct = max(0, min(100, int(r["pct"])))
            if pct:
                Entity(parent=root, model="quad", color=color.rgb32(201, 162, 77), origin=(-0.5, 0),
                       scale=(bar_w * pct / 100.0, 0.012), position=(bar_x0, y, -0.015))
            Text(f"{pct}%", parent=root, origin=(-0.5, 0), scale=0.58, position=(bar_x0 + bar_w + 0.012, y, -0.02), color=ink)
            badge = "ON THE BRINK" if r.get("brink") else _badge_words(r.get("badge"))    # 0.7.11
            if badge:
                Text(str(badge), parent=root, origin=(-0.5, 0), scale=0.50, position=(bar_x0 + bar_w + 0.075, y, -0.02),
                     color=color.rgb32(176, 40, 40) if r.get("brink") else color.rgb32(122, 72, 8))
                if r.get("brink"):
                    _ST["checks"]["strip_brink"] = True
        if r.get("grudge"):
            # beside the name: at the right edge it ran into "1 of 3 study tracks" (seen in week 14 by hand)
            Text(f"grudge: {r['grudge']}", parent=root, origin=(-0.5, 0), scale=0.50,
                 position=(-W * 0.5 + 0.015 + float(getattr(_seat_t, "width", 0.06) or 0.06) + 0.012, y, -0.02),
                 color=color.rgb32(176, 64, 56))
    _ST["checks"]["strip_rows"] = len(lines)


def _wrap_standings():
    import grindline_ui072 as ui072
    orig = ui072.open_standings

    def _open():
        orig()
        root = ui072._STATE.get("standings")
        if root is None:
            return
        try:
            rows = _rows()
            if rows:
                ls = _g("LATEST_STATE") or {}
                n = min(6, len(ls.get("players") or []))
                grow = GROW + max(0, n - 4) * 0.064
                # make room: the frame grows downward and the Stats buttons move to its new bottom edge
                for c in list(root.children):
                    if abs(float(c.y) + 0.235) < 1e-4:
                        c.y = float(c.y) - grow
                    elif type(c).__name__ == "Entity" and abs(float(c.scale_y) - 0.66) < 1e-4:
                        c.scale_y = 0.66 + grow
                        c.y = float(c.y) - grow * 0.5
                _draw_strip(root, rows, n)
        except Exception as exc:
            _ST["checks"]["strip_error"] = str(exc)
            print(f"[grindline_ui076] race strip: {exc}")
    ui072.open_standings = _open
    _G["open_standings"] = _open
    _ST["open_standings"] = _open


# ------------------------------------------------------------------------------------------------ HUD race line
def _build_hud():
    t = Text("", parent=camera.ui, origin=(-0.5, 0), scale=0.62, position=(float(_g("UI_LEFT", -0.88)) + 0.03, -0.236, -0.02),
             color=_g("CREAM_HI", color.white))
    _ST["hud"] = t


def _badge_words(b):
    """r2: the finish-line badges in plain words ("Wk <= 23" even printed as "Wk = 23": the font drops the <)."""
    import re
    b = str(b or "")
    b = re.sub(r"^Wk <= (\d+)$", r"by week \1", b)
    b = re.sub(r"^TRACKS (\d+)/(\d+)$", r"\1 of \2 study tracks", b)
    return {"LOFT + $0 DEBT": "needs the Loft, no debt", "BOOM LIVE": "boom week now", "WAIT: BOOM": "waits for a good week on the Exchange",
            "CLOSED": "too late now"}.get(b, b)


def _step_hud():
    ls = _g("LATEST_STATE") or {}
    wk = ls.get("week")
    seat = getattr((_g("gp").PLAY or {}).get("me"), "name", None)        # 0.8.1: with two or more at the table, the line is about whoever sits here
    if (wk, seat) == _ST["hud_week"] or _ST["hud"] is None:
        return
    rows = _rows()
    _ST["hud"].enabled = bool(rows)
    if not rows:
        return                              # seats or prices not in yet: try again next frame
    me = next((r for r in rows if r["is_you"]), None)
    if me is None:                          # between two people nobody sits here
        _ST["hud"].enabled = False
        return
    _ST["hud_week"] = (wk, seat)
    bdg16 = _badge_words(me.get("badge")) if me else ""
    txt = f"Closest finish: {me['label']} {me['pct']}%" + (f" ({bdg16})" if bdg16 else "") \
        if me else ""
    on = [r for r in rows if r.get("brink")]
    if on:                                  # 0.7.11: everyone sees who is On the Brink and until when
        gp = _g("gp")
        until = int((getattr(gp, "PLAY", {}) or {}).get("brink_until") or 0)
        who = ", ".join(("You" if r["is_you"] else r["seat"]) for r in on)
        txt += f"   ·   On the Brink: {who}" + (f" (hold it until week {until})" if until else "")
    _fin18 = _g("gp").R17.get("finish") if getattr(_g("gp"), "R17", None) is not None else None
    if _fin18 is not None and _fin18.on:
        txt = _fin18.ribbon()                # 0.7.18: the season is won; no more race
    _ST["hud"].text = txt
    if txt:
        _ST["hud"].background = True        # resize the pill to the words
    _ST["hud"].enabled = bool(txt)          # no words, no pill (taking a background off fails in this Ursina)


class _Driver(Entity):
    frame = 0

    def update(self):
        _Driver.frame += 1
        if _Driver.frame % 10 == 0:
            try:
                import grindline_bubble
                grindline_bubble.step()
            except Exception:
                pass
        try:
            _step_hud()
        except Exception as exc:
            if not _ST["checks"].get("hud_error"):
                _ST["checks"]["hud_error"] = str(exc)
                print(f"[grindline_ui076] hud: {exc}")


# ------------------------------------------------------------------------------------------------ stat sheet role line
def _wrap_stat_sheet():
    orig = _G.get("open_stat_sheet")
    if orig is None:
        return
    root = _G.get("stat_sheet_root")
    if root is not None:
        _ST["role_txt"] = Text("", parent=root, position=(-0.44, -0.072, -0.01), scale=0.56, color=_g("INK_DARK", color.black))

    def _open(seat_name="You"):
        out = orig(seat_name)
        try:
            g, m = _game(), _m076()
            line = ""
            if g is not None and m is not None and getattr(g, "roles", None) is not None:
                players = (_g("LATEST_STATE") or {}).get("players") or []
                p = next((q for q in players if (seat_name == "You" and m._human(q)) or getattr(q, "name", None) == seat_name
                          or m._short(q) == seat_name), None)
                if p is not None:
                    line = g.role_line(p)
            if _ST["role_txt"] is not None:
                _ST["role_txt"].text = line[:150]
            _ST["checks"]["role_line"] = line
        except Exception as exc:
            _ST["checks"]["role_error"] = str(exc)
        return out
    _G["open_stat_sheet"] = _open


# ------------------------------------------------------------------------------------------------ install
def install(g):
    """Called once by grindline3d.py with its globals() after grindline_ui075.install()."""
    global _G
    _G = g
    try:
        import grindline_ui074 as ui074
        ui074.CARD_MENUS.update(NEW_CARD_MENUS)
        _ST["checks"]["card_menus"] = sorted(NEW_CARD_MENUS & ui074.CARD_MENUS)
    except Exception as exc:
        print(f"[grindline_ui076] card windows: {exc}")
    _wrap_standings()
    _wrap_stat_sheet()
    try:                                       # 0.7.7: one bubble-button style for every window (Michael, Dec 19)
        import grindline_bubble
        _ST["checks"]["bubble_at_install"] = grindline_bubble.install(g)
    except Exception as exc:
        print(f"[grindline_ui076] bubble buttons: {exc}")
    _build_hud()
    g["UI076_STATE"] = _ST
    g["UI076_DRIVER"] = _Driver()
    return True
