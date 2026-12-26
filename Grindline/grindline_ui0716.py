"""GRINDLINE 0.7.16 stability layer (GEM-385 / GEM-613, Duet).

No new rules and no new art. Two things live here because they cut across every interface layer:

1. WINDOW ORDER (Michael, 12-21: "we should look to limit collisions", after Help drew through the Card Library).
   Every window in the game hangs off its own root, and each root had a fixed depth chosen when its layer was
   written (-0.088 to -0.125, Help and the Library at -0.30). A window's own parts span about 0.08 of depth, so two
   windows open at once interleaved: the text of the one behind came through the panel of the one in front.
   Now one object owns the depth of every window:
     - each open window gets its own slab of depth, 0.16 apart, wider than any window is deep, so a window is
       wholly in front of, or wholly behind, any other;
     - windows the game opens (choices, shops, end of week, the Herald, the finale) stack in the order they open;
     - windows the player opens (Stat Sheet, the piles, Market, Standings, Sound & Music, Help, Card Library) always
       sit in front of those, and only one of them is open at a time: opening one closes the other.
       Help and the Card Library keep their own back-and-forth (grindline_libhelp draws only the top one).
   tools/test_0716_windows.py checks the rule without a screen; tools/window_pairs_0716.py walks every pair in the
   real window and fails if any text of a window behind shows inside the window in front.

2. PAUSE (GEM-613 stretch): Esc on the board, with no window open, opens a small Pause window: Resume, Save,
   Help, Quit to Desktop. Before, Esc did nothing and there was no way out of a full-screen game from the board.
"""
import os
import time
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
_G = {}
_ST = {"order": [], "ids": {}, "checks": {"closed_overlays": 0, "frames": 0}, "pause": None, "driver": None}

SLAB = 0.16                 # depth between two stacked windows; the deepest window spans about 0.09
ENGINE_Z0 = -0.20           # the first game-opened window; each later one is SLAB nearer the camera
OVERLAY_Z = -1.70           # the one player-opened window, in front of every game-opened window
LIBHELP_Z = -1.95           # Help and the Card Library, in front of everything
PAUSE_Z = -2.20

# name, kind, how to find the root, how to close it (overlays only)
ENGINE_ROOTS = ("modal_root", "setup_modal_root", "herald_paper_root", "cutin_root", "rival_replay_root",
                "eow_modal_root", "endweek_confirm_root", "finale_root")


def _g(name, default=None):
    return _G.get(name, default)


def _mod(name):
    return sys.modules.get(name)


def _alive(ent):
    if ent is None:
        return False
    try:
        if callable(getattr(ent, "is_empty", None)) and ent.is_empty():
            return False
        return bool(ent.enabled)
    except Exception:
        return False


def _overlay_table():
    """(name, root, close function) for every window the player can open, found fresh each frame because some of
    them are built on first use and some are destroyed and rebuilt each time they open."""
    out = []
    out.append(("stat_sheet", _g("stat_sheet_root"), _g("close_stat_sheet")))
    out.append(("piles", _g("pile_modal_root"), _g("close_pile_modal")))
    out.append(("help_061", _g("help_modal_root"), _g("close_help_modal")))
    u10 = _mod("grindline_ui0710")
    if u10 is not None:
        out.append(("market", (getattr(u10, "_ST", {}) or {}).get("hub"), getattr(u10, "close_market", None)))
    u2 = _mod("grindline_ui072")
    if u2 is not None:
        out.append(("standings", (getattr(u2, "_STATE", {}) or {}).get("standings"), getattr(u2, "close_standings", None)))
    u14 = _mod("grindline_ui0714")
    if u14 is not None:
        pn = (getattr(u14, "_ST", {}) or {}).get("panel")
        out.append(("sound", pn.get("root") if isinstance(pn, dict) else None, getattr(u14, "close_panel", None)))
    return out


def _libhelp_roots():
    lh = _g("LIBHELP") or {}
    roots = []
    for key in ("lib", "help"):
        scr = lh.get(key)
        fr = getattr(scr, "f", None)
        if fr is not None and getattr(fr, "root", None) is not None:
            roots.append(fr.root)
    return roots


def open_windows():
    """Names of the windows that are up, back to front. For tests and the pair walk."""
    return list(_ST["order"])


def plan(open_now, order):
    """Pure rule, no engine objects (so it can be tested without a screen).
    open_now: [(name, kind)] of the windows that are up this frame, kind 'engine' or 'overlay'.
    order: the names from the frame before, back to front.
    Returns (new_order, to_close): the new back-to-front order and the overlays to close."""
    kinds = dict(open_now)
    kept = [n for n in order if n in kinds]
    fresh = [n for n, _k in open_now if n not in kept]
    to_close = []
    new_overlays = [n for n in fresh if kinds[n] == "overlay"]
    if new_overlays:
        keep_ov = new_overlays[-1]
        for n in kept + fresh:
            if kinds[n] == "overlay" and n != keep_ov:
                to_close.append(n)
    engines = [n for n in kept if kinds[n] == "engine"] + [n for n in fresh if kinds[n] == "engine"]
    overlays = [n for n in kept + fresh if kinds[n] == "overlay" and n not in to_close]
    return engines + overlays, to_close


def step():
    """Once a frame: find what is open, close the player's other window when a new one opens, give each its slab."""
    _ST["checks"]["frames"] += 1
    open_now, roots, closers = [], {}, {}
    for nm in ENGINE_ROOTS:
        r = _g(nm)
        if _alive(r):
            open_now.append((nm, "engine"))
            roots[nm] = r
    for nm, r, fn in _overlay_table():
        if _alive(r):
            key = nm
            open_now.append((key, "overlay"))
            roots[key] = r
            closers[key] = fn
    # a window that was destroyed and rebuilt under the same name counts as newly opened
    order = [n for n in _ST["order"] if n in roots and _ST["ids"].get(n) == id(roots[n])]
    new_order, to_close = plan(open_now, order)
    lh0 = _g("LIBHELP") or {}
    fresh_overlay = [n for n in new_order if n in closers and n not in order and n not in to_close]
    if fresh_overlay and lh0.get("open") and _ST.get("lh_was_open"):
        # a key opened a player window while Help or the Card Library was up (it used to open hidden beneath):
        # the newest window wins and Help steps aside
        lhm = _mod("grindline_libhelp.screens")
        for nm in ("close_help", "close_library"):
            try:
                getattr(lhm, nm)()
            except Exception:
                pass
        _ST["checks"]["help_closed_for_overlay"] = _ST["checks"].get("help_closed_for_overlay", 0) + 1
    if fresh_overlay and pause_is_open():
        close_pause()
    for n in to_close:
        fn = closers.get(n)
        try:
            if callable(fn):
                fn()
            else:
                roots[n].enabled = False
            _ST["checks"]["closed_overlays"] += 1
        except Exception as exc:
            _ST["checks"]["close_error"] = f"{n}: {exc}"
    ei = 0
    for n in new_order:
        r = roots.get(n)
        if r is None or not _alive(r):
            continue
        try:
            if dict(open_now).get(n) == "engine":
                r.z = ENGINE_Z0 - SLAB * ei
                ei += 1
            else:
                r.z = OVERLAY_Z
        except Exception:
            pass
    prev_overlay = _ST.get("overlay")
    _ST["order"] = [n for n in new_order if n not in to_close]
    _ST["ids"] = {n: id(roots[n]) for n in _ST["order"] if n in roots}
    cur = [n for n in _ST["order"] if n in closers]
    _ST["overlay"] = cur[-1] if cur else None
    _ST["overlay_close"] = closers.get(_ST["overlay"]) if cur else None
    _scrim(bool(cur))
    if _ST["overlay"] and _ST["overlay"] != prev_overlay:
        _hover_off()                                  # the hand's preview card does not show through the new window
    _hours_before_deal()
    _topbar_before_deal()
    _promo_nudge()
    for r in _libhelp_roots():
        try:
            if r.z != LIBHELP_Z:
                r.z = LIBHELP_Z
        except Exception:
            pass
    # Help or the Library opened: the player's other window goes away too (one player window at a time)
    lh = _g("LIBHELP") or {}
    if lh.get("open") and not _ST.get("lh_was_open"):
        for n in list(_ST["order"]):
            if n in closers:
                try:
                    if callable(closers[n]):
                        closers[n]()
                        _ST["checks"]["closed_overlays"] += 1
                except Exception:
                    pass
        close_pause()
        _hover_off()
    _ST["lh_was_open"] = bool(lh.get("open"))


def _hover_off():
    try:
        u3 = _mod("grindline_ui073")
        if u3 is not None:
            u3._hover_off(None)
    except Exception:
        pass


def _scrim_click():
    fn = _ST.get("overlay_close")
    try:
        if callable(fn):
            fn()
    except Exception as exc:
        _ST["checks"]["scrim_error"] = str(exc)


def _scrim(on):
    """One dim sheet behind the player's window, so it reads as the only window; a click on the sheet closes it
    and never reaches the window underneath."""
    sc = _ST.get("scrim")
    if sc is None or not _alive_node(sc):
        if not on:
            return
        try:
            from ursina import Entity, camera, color
            # a plain Entity with a collider, not a Button: nothing restyles it or changes its colour on hover.
            # The click is taken in _input() below.
            sc = Entity(parent=camera.ui, model="quad", scale=(4.0, 2.4), position=(0, 0, OVERLAY_Z + 0.12),
                        color=color.rgba32(20, 16, 24, 110), unlit=True, collider="box")
            _ST["scrim"] = sc
        except Exception as exc:
            _ST["checks"]["scrim_error"] = str(exc)
            return
    try:
        if sc.enabled != bool(on):
            sc.enabled = bool(on)
    except Exception:
        pass


def _alive_node(ent):
    chk = getattr(ent, "is_empty", None)
    try:
        return not (callable(chk) and chk())
    except Exception:
        return False


def _hours_before_deal():
    """The Hours bar says "set after your move" from the week's first moment until its cards are dealt (item 10)."""
    ls = _g("LATEST_STATE") or {}
    if ls.get("hours_week") == ls.get("week"):
        return
    ht = _g("hrs_txt")
    try:
        if ht is not None and str(ht.text) != "Hours: set after your move":
            fn = _g("update_hours_bar_and_ghost")
            if callable(fn):
                fn(0, True)
    except Exception:
        pass


def _topbar_before_deal():
    """0.7.16 r2 (Dexter; Michael: "the top"): from Clock In until the first hand was dealt the top bar kept its
    placeholder ("Cash $350", every meter at 0) while the roster beside it already showed the real cash and Joy.
    Until the week's cards are dealt, the bar is refreshed from the live player whenever a figure on it changes."""
    gp = _g("gp")
    ls = _g("LATEST_STATE")
    if gp is None or ls is None:
        return
    try:
        me = gp.PLAY.get("me")
        if me is None or not gp.PLAY.get("on", True):
            return
        wk_live = int(gp.PLAY.get("week") or 1)
        if ls.get("hours_week") == wk_live and ls.get("week") == wk_live:
            return                                   # the hand is dealt: the usual path owns the bar
        for nm in ("ANIM_WALK_STATE", "ROLL_ANIM_STATE", "RIVAL_REPLAY_STATE"):
            if (_g(nm) or {}).get("active"):
                return
        sig = (wk_live, int(round(float(me.cash))), int(me.pos), int(me.tier), int(me.standing),
               int(me.credentials), int(getattr(me, "bonus_joy", 0)))
        if sig == _ST.get("topbar_sig"):
            return
        if not ls.get("deeds_by_id") and gp.PLAY.get("deeds_by_id"):
            ls["deeds_by_id"] = gp.PLAY.get("deeds_by_id")
        if not ls.get("prices") and gp.PLAY.get("prices"):
            ls["prices"] = dict(gp.PLAY.get("prices"))
        if not ls.get("prices") or not ls.get("deeds_by_id"):
            return
        ls["week"] = wk_live
        fn = _g("refresh_board_and_hud")
        if callable(fn):
            fn(jump=False)
            _ST["topbar_sig"] = sig
    except Exception:
        pass


PROMO_HINT = "You can try for a better job this week  ·  Open the Market, pick Career, then Apply for Promotion (4 hours)"


def _promo_nudge():
    """0.7.16 r2 (hand play as a 12-year-old): rivals interview by themselves, the player has to find the Career
    desk, and nothing said so. I met the bar in week 2 and was still Tier 1 in week 4 while a rival reached Tier 4.
    While your cards are out and you could apply, the hint line says where to go, and a note pops up once a week."""
    _ST["promo_tick"] = _ST.get("promo_tick", 0) + 1
    if _ST["promo_tick"] % 20:
        return
    gp = _g("gp")
    ls = _g("LATEST_STATE") or {}
    dh = _g("dock_hint")
    if gp is None or dh is None:
        return
    try:
        me = gp.PLAY.get("me")
        ready = bool(me is not None and ls.get("waiting_pick") and hasattr(gp, "promo_ready") and gp.promo_ready(me))
        mode = getattr(dh, "_mode0716", "")
        if ready and mode == "open":
            dh._mode0716 = "promo"
            dh.text = PROMO_HINT
            wk = int(gp.PLAY.get("week") or 0)
            if _ST.get("promo_toast_week") != wk:
                _ST["promo_toast_week"] = wk
                _ST["checks"]["promo_nudges"] = _ST["checks"].get("promo_nudges", 0) + 1
                tf = _g("show_action_toast")
                if callable(tf) and not _g("toast_root").enabled:         # 0.8.0: a hint about your points stays; the bar below says this too
                    tf("You can try for a better job this week. Open the Market and pick Career.", 5.0)
        elif not ready and mode == "promo":
            dh._mode0716 = "open"
            dh.text = _g("DOCK_HINT_OPEN_0716") or dh.text
    except Exception:
        pass


# ----------------------------------------------------------------------------------------------------- pause
def _any_window_open():
    if _ST["order"]:
        return True
    lh = _g("LIBHELP") or {}
    if lh.get("open"):
        return True
    ls = _g("LATEST_STATE") or {}
    return bool(ls.get("waiting_modal"))


def pause_is_open():
    p = _ST.get("pause")
    return bool(p is not None and _alive(p.get("root")))


def close_pause():
    p = _ST.get("pause")
    if p is not None and p.get("root") is not None:
        try:
            p["root"].enabled = False
        except Exception:
            pass


def _pause_save():
    done = False
    close_pause()
    try:                                           # 0.7.16 r2 (NetRunner): the same save F5 makes, called directly
        u74 = _mod("grindline_ui074")
        fn = getattr(u74, "_do_save", None) if u74 is not None else None
        if callable(fn):
            before = dict(getattr(u74, "_ST", {}).get("checks") or {}).get("manual_saves", 0)
            fn()
            done = dict(getattr(u74, "_ST", {}).get("checks") or {}).get("manual_saves", 0) > before
        if not done:
            sg = _g("save_game")
            if callable(sg):
                ok, msg = sg("slot1")
                done = bool(ok)
                toast = _g("show_action_toast")
                if callable(toast) and msg:
                    toast(msg, 4.5)
                    (_g("TOAST_STATE") or {})["until"] = time.time() + 4.5
    except Exception:
        done = False
    if not done:
        toast = _g("show_action_toast")
        if callable(toast):
            toast("Press F5 on the board to save.", 2.6)


def _pause_help():
    close_pause()
    fn = _g("open_help_index") or _g("open_help_modal")
    if callable(fn):
        fn()


def _pause_quit():
    """0.8.0 fix (hand play, twice): one wrong click ended the game and the week with it. The first press asks."""
    import time
    if time.time() > _ST.get("quit_until", 0.0):
        _ST["quit_until"] = time.time() + 6.0
        try:
            _ST["quit_txt"].text = "Press again to quit"
            _ST["pause_sub"].text = "This week is not saved yet. Save Now keeps it. Every Sunday is saved by itself."
        except Exception:
            pass
        return
    try:
        from ursina import application
        application.quit()
    except Exception:
        os._exit(0)


def close_player_windows():
    """Close every window the player opened (Stat Sheet, piles, Market, Standings, Sound) and Help / the Library."""
    for _n, r, fn in _overlay_table():
        if _alive(r) and callable(fn):
            try:
                fn()
                _ST["checks"]["closed_overlays"] += 1
            except Exception:
                pass
    lhm = _mod("grindline_libhelp.screens")
    if lhm is not None and (_g("LIBHELP") or {}).get("open"):
        for nm in ("close_help", "close_library"):
            try:
                getattr(lhm, nm)()
            except Exception:
                pass


def _then(name, *args):
    """A Menu row that closes the Menu and opens another window."""
    def _f():
        close_pause()
        if name is None:
            u2 = _mod("grindline_ui072")
            if u2 is not None:
                u2._open_herald_or_note()
            return
        fn = _g(name)
        if callable(fn):
            fn(*args)
    return _f


def _speed_words():
    m = str(_g("TURN_SPEED_MODE") or "1x")
    return "Rivals move: " + {"1x": "normal speed", "2x": "fast"}.get(m, "at once")


def _pause_speed():
    fn = _g("cycle_turn_speed")
    if callable(fn):
        fn(None)
    if _ST.get("speed_txt") is not None:
        _ST["speed_txt"].text = _speed_words()


def open_pause():
    from ursina import Entity, Text, Button, camera, color, Func
    close_player_windows()                           # Pause is the only window while it is up
    _hover_off()
    p = _ST.get("pause")
    if p is None:
        root = Entity(parent=camera.ui, z=PAUSE_Z, enabled=False)
        Entity(parent=root, model="quad", scale=(4, 4), color=color.rgba32(10, 12, 18, 170), z=0.05, unlit=True,
               collider="box")
        box = _g("_add_modal_box")
        kit = _g("UI_KIT_TEX") or {}
        ftex = None
        PW, PH = 1.00, 0.68                              # 0.7.17: the Menu holds what the small icons of the old top bar did
        try:
            u2 = _mod("grindline_ui072")
            ftex = u2.frame_tex(PW, PH, 0.0) if u2 is not None else None
        except Exception:
            ftex = None
        Entity(parent=root, model="quad", scale=(PW, PH), z=0.04, unlit=True,
               texture=ftex or kit.get("panel_large"), color=color.white if (ftex or kit.get("panel_large")) else color.rgb32(246, 239, 224))
        ink = _g("INK_DARK") or color.rgb32(36, 26, 24)
        Text("Menu", parent=root, position=(0, 0.262, -0.01), origin=(0, 0), scale=1.3, color=ink)
        _ST["quit_until"] = 0.0
        _ST["pause_sub"] = Text("The game is paused, and saves itself every Sunday. Save now to keep this week.", parent=root, position=(0, 0.208, -0.01),
             origin=(0, 0), scale=0.82, color=ink)
        L, R = -0.225, 0.225
        rows = (("Resume", close_pause, True, 0.0, 0.140, 0.44), ("Save Now", _pause_save, False, L, 0.050, 0.42), ("My Stats", _then("open_stat_sheet", "You"), False, R, 0.050, 0.42),
                ("Card Library", _then("open_card_library"), False, L, -0.030, 0.42), ("Today's Paper", _then(None), False, R, -0.030, 0.42),
                ("Help", _pause_help, False, L, -0.110, 0.42), ("See the Whole Board", _then("toggle_miniature", None), False, R, -0.110, 0.42),
                ("speed", _pause_speed, False, L, -0.190, 0.42), ("Quit to Desktop", _pause_quit, False, R, -0.190, 0.42))
        btns = []
        bub = _mod("grindline_bubble")
        for label, fn, primary, bx, y, bw in rows:
            b = Button(text="", parent=root, model="quad", scale=(bw, 0.066), position=(bx, y, -0.01),
                       color=color.rgb32(244, 244, 244), highlight_color=color.white)
            try:
                if bub is not None:
                    bub.style(b, "primary" if primary else "normal")
            except Exception:
                pass
            b.on_click = Func(fn)
            tx = Text(_speed_words() if label == "speed" else label, parent=root, position=(bx, y, -0.02), origin=(0, 0), scale=0.98, color=ink)
            if label == "speed":
                _ST["speed_txt"] = tx
            elif label == "Quit to Desktop":
                _ST["quit_txt"] = tx
            btns.append(b)
        p = _ST["pause"] = {"root": root, "btns": btns}
    p["root"].enabled = True
    if _ST.get("speed_txt") is not None:
        _ST["speed_txt"].text = _speed_words()
    _ST["checks"]["pause_opened"] = _ST["checks"].get("pause_opened", 0) + 1
    try:
        _g("play_sfx")("ui_click")
    except Exception:
        pass


def _wrap_input():
    orig = _G.get("input")
    if not callable(orig) or getattr(orig, "_ui0716", False):
        return

    def _input(key):
        if key == "left mouse down":
            sc = _ST.get("scrim")
            try:
                from ursina import mouse
                if sc is not None and _alive(sc) and mouse.hovered_entity is sc:
                    _scrim_click()                     # a click on the dim sheet closes the player's window
                    return
            except Exception:
                pass
        if pause_is_open():
            if key in ("escape", "enter", "space"):
                close_pause()
            return                                   # the Pause window owns the keyboard while it is up
        if key == "escape" and not _any_window_open():
            ls = _g("LATEST_STATE") or {}
            cam = _g("CAM") or {}
            # Esc keeps its two older jobs first: put a lifted card back, leave a square's close-up
            if ls.get("waiting_pick") and _g("HIGHLIGHT_IDX") is None and cam.get("focus_tile_idx") is None:
                open_pause()
                return
        return orig(key)
    _input._ui0716 = True
    _G["input"] = _input


def install(g):
    global _G
    _G = g
    lh = sys.modules.get("grindline_libhelp.screens")
    if lh is not None:
        try:
            lh.Z = LIBHELP_Z
        except Exception:
            pass
    from ursina import Entity

    class _Driver(Entity):
        def update(self):
            try:
                step()
            except Exception as exc:
                if not _ST.get("err_printed"):
                    _ST["err_printed"] = True
                    print(f"[grindline_ui0716] window order: {exc}")
    _ST["driver"] = _Driver()
    _wrap_input()
    g["UI0716"] = _ST
    g["open_pause_0716"] = open_pause
    g["close_pause_0716"] = close_pause
    return True
