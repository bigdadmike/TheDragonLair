"""GRINDLINE screens tour and driven season (Duet, 0.7.16; grown from the 0.7.13 screenshot driver).

It starts the real game in its real window, answers every window the way a player's click would (through the same
functions the buttons call), plays a season and saves a picture of every screen the first time it is seen, then
a picture of the board and the week's close each week. It also writes a shorthand journal of the season.

  Windows:  py -3.13 tools/screens_tour_launch.py grindline3d.py
  Linux:    xvfb-run -a -s "-screen 0 1920x1080x24" python3 tools/screens_tour_launch.py grindline3d.py

Settings are environment variables:
  RR_OUT=folder for the pictures and journal (default: SCREENS beside the game)   RR_W, RR_H=window size (1920x1080)
  RR_WEEKS=weeks to play (default 2; 24 plays the whole Standard season)          RR_SECS=time cap in seconds (420)
  RR_NO_SHOPS=1 skips the desk and shop tour     RR_PLAYS=cards to play each week (default 5)
  RR_OVERRIDE="menu_id=answer1,answer2;menu_id=answer" answers for a menu, in order
The pictures are numbered in the order the screens appeared. journal_driven.md is the shorthand journal.
This is driven play, not hand play: it shows that every screen draws and a season finishes. It does not judge
whether the game is fun, and it cannot see Windows fonts or hear sound unless it is run on Windows.
"""
import os as _os16, tempfile as _tf16
_os16.environ.setdefault("GRINDLINE_SAVE_DIR", _tf16.mkdtemp(prefix="grindline_test_saves_"))   # never the player's saves
import os, sys, time, json, traceback
OUT = os.environ.get("RR_OUT") or os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "SCREENS")
WEEKS = int(os.environ.get("RR_WEEKS", "2"))
SCRIPT = {
    "title_screen": ["new"], "welcome_difficulty": ["thick"], "welcome_players": ["1"],
    "cc_name": ["__ROLL__", "Mike"], "cc_step_path": ["2"], "cc_step_offer": ["3"],
    "cc_step_rares": ["2", "5"], "cc_step_gear": ["1"], "cc_step_token": ["6"], "cc_step_character": ["4"],
    "cc_season": ["1"], "title_mode": ["standard_36"], "title_expansions": ["go"], "cc_receipt": ["go"],
    "desk_insurance": ["s1", ""], "desk_stocks": ["b1", ""], "desk_qty": ["1"], "desk_shop": ["g"], "desk_gear": ["cans", ""],
}
for kv in os.environ.get("RR_OVERRIDE", "").split(";"):
    if "=" in kv:
        k, v = kv.split("=", 1); SCRIPT[k] = v.split(",")
LOG = []
JOURNAL = []
def J(*a):
    s = " ".join(str(x) for x in a); LOG.append(s); print("[rr]", s, flush=True)
def JN(s):
    JOURNAL.append(str(s)); J("JOURNAL", s)
def write_journal():
    try:
        os.makedirs(OUT, exist_ok=True)
        with open(os.path.join(OUT, "journal_driven.md"), "w", encoding="utf-8") as f:
            f.write("# GRINDLINE driven season: shorthand journal\n\n"
                    "Written by tools/screens_tour.py while it played. m = a window answered (id -> answer), "
                    "p = card played, eow = week closed (cash, tier, Clout, Credentials, Joy).\n\n")
            f.write("\n".join(JOURNAL) + "\n")
    except Exception:
        traceback.print_exc()
def me_line(g):
    try:
        gp = g["gp"]; me = gp.PLAY.get("me"); LS = g["LATEST_STATE"]
        m = me.meters(LS.get("data"), LS.get("prices") or {}, LS.get("deeds_by_id") or {})
        return f"cash ${me.cash:,.0f} T{me.tier} clout {m.get('clout')} cred {m.get('credentials')} joy {m.get('joy')} bank {m.get('bankroll')}"
    except Exception as e:
        return f"(no figures: {e})"
SEEN = set()
AUDIT = []
TL_SEEN = set()
def shot(g, name):
    from panda3d.core import Filename
    os.makedirs(OUT, exist_ok=True)
    n = len(SEEN) + 1; SEEN.add(name)
    p = os.path.join(OUT, f"{n:02d}_{name}.png")
    __import__("builtins").base.win.saveScreenshot(Filename.fromOsSpecific(p)); J("SHOT", p)
    try:                                   # 0.7.16 r2: measure every screen as it is photographed (tools/ui_audit.py)
        import ui_audit
        found = ui_audit.audit(min_px=float(os.environ.get("RR_MIN_PX", "15")) * __import__("builtins").base.win.getYSize() / 1080.0)
        found = [f for f in found if f.get("px", 99) >= 3]
        AUDIT.append((f"{n:02d}_{name}", found))
        with open(os.path.join(OUT, "ui_audit.txt"), "w", encoding="utf-8") as f:
            tot = {"small": 0, "out": 0, "over": 0}
            for nm, items in AUDIT:
                for it in items: tot[it["kind"]] += 1
            f.write(f"GRINDLINE interface ruler: {len(AUDIT)} screens; small text {tot['small']}, text past its box {tot['out']}, texts over each other {tot['over']}\n"
                    "(small = letters under the size floor; out = text runs past the edge of the box or button it sits on; over = two texts in one window cover each other)\n\n")
            for nm, items in AUDIT:
                f.write(f"== {nm}: {len(items)}\n")
                for ln in ui_audit.report(items): f.write("   " + ln + "\n")
    except Exception:
        traceback.print_exc()

def ptr(x, y):
    try:
        __import__("builtins").base.win.movePointer(0, int(x), int(y))
    except Exception:
        traceback.print_exc()

def script_gen(g):
    LS = g["LATEST_STATE"]
    if not os.environ.get("RR_PTR_CENTER"):
        ptr(3, 1077)
    for _ in range(90): yield            # loading screen / title paint
    # 0.7.16 r2 (NetRunner): with real loading art on the PC the tour photographed the loading picture 46 times
    # unless somebody pressed a key. The tour now closes the loading picture itself once it says it is ready.
    try:
        import grindline_loading0713 as _ld
        for _ in range(1800):
            ov = getattr(_ld, "_ACTIVE_OVERLAY", None)
            if ov is None or getattr(ov, "dismissed", True):
                break
            if getattr(ov, "ready", False) and not getattr(ov, "_prompt_pending", False):
                ov.try_dismiss(); J("loading picture closed by the tour")
                break
            yield
    except Exception:
        traceback.print_exc()
    for _ in range(20): yield
    if os.environ.get("RR_F1"):
        import ursina
        def _wait(sec):
            _t = time.time()
            while time.time() - _t < sec: yield
        def _btns():
            return [e for e in list(ursina.scene.entities) if isinstance(e, ursina.Button) and e.enabled]
        for key, nm in (("f1", "help_f1"), ("c", "library_c")):
            before = set(id(b) for b in _btns())
            J("press", key); __import__("builtins").base.messenger.send("buttonDown", [key]); __import__("builtins").base.messenger.send("buttonUp", [key])
            yield from _wait(4); shot(g, nm)
            new_b = [b for b in _btns() if id(b) not in before]
            J("new buttons", len(new_b), [str(getattr(b, "text", ""))[:24] for b in new_b[:12]])
            clicked = 0
            for b in new_b:
                t = str(getattr(b, "text", "") or "")
                if getattr(b, "world_x", 0) > -0.3: continue
                try:
                    J("click", repr(t[:30])); b.on_click() if callable(b.on_click) else J("on_click not callable", type(b.on_click))
                except TypeError as e:
                    J("CLICK CRASH", repr(t), e)
                clicked += 1
                yield from _wait(1.5)
                if clicked >= 4: break
            shot(g, nm + "_after_clicks")
            __import__("builtins").base.messenger.send("buttonDown", ["escape"]); __import__("builtins").base.messenger.send("buttonUp", ["escape"]); yield from _wait(2); shot(g, nm + "_after_esc")
        J("F1 check done"); sys.stdout.flush(); os._exit(0)
    stall = 0; plays = 0; last_week = None; did_ui = False; desk_done = set()
    t0 = time.time()
    while time.time() - t0 < float(os.environ.get("RR_SECS", "420")):
        wk = LS.get("week")
        if wk != last_week:
            J("== WEEK", wk); last_week = wk; plays = 0
            JN(f"\n## Week {wk}  start: {me_line(g)}")
            write_journal()
            if wk and wk > WEEKS: break
        if LS.get("waiting_modal") and g["modal_root"].enabled:
            stall = 0
            _t = time.time()
            while time.time() - _t < float(os.environ.get("RR_SETTLE_S", "0.3")): yield
            meta = LS.get("modal_meta") or {}; mid = meta.get("id")
            if os.environ.get("RR_TIMELINE") and str(mid) not in TL_SEEN:
                TL_SEEN.add(str(mid)); _t0 = time.time()
                for dl in (0.15, 1.5, 4.0):
                    while time.time() - _t0 < dl: yield
                    shot(g, f"{mid}_t{dl}"); yield
            if mid not in SEEN: shot(g, str(mid)); yield
            if mid in SCRIPT and SCRIPT[mid]:
                ans = SCRIPT[mid].pop(0)
            else:
                ans = meta.get("enter_val")
                if ans is None: ans = next(iter((meta.get("tok_map") or {}).values()), "")
            J(f"menu[{mid}] -> {ans!r}"); JN(f"- m {mid} -> {ans!r}  [{str((g.get('modal_title') and g['modal_title'].text) or '')[:40]}]")
            g["answer_modal"](ans)
            for _ in range(4): yield
            continue
        if LS.get("waiting_setup"):
            for _ in range(8): yield
            if "setup_dice" not in SEEN: shot(g, "setup_dice")
            g["close_setup_modal"]("system"); continue
        if g["herald_paper_root"].enabled:
            for _ in range(12): yield
            nm = f"herald_week{wk}"
            if nm not in SEEN: shot(g, nm)
            g["dismiss_herald_paper"](True); continue
        if g["cutin_root"].enabled:
            for _ in range(10): yield
            nm = f"cutin_week{wk}"
            if nm not in SEEN: shot(g, nm)
            g["answer_cutin"](""); continue
        if g["eow_modal_root"].enabled:
            for _ in range(10): yield
            nm = f"end_of_week{wk}"
            if nm not in SEEN: shot(g, nm)
            JN(f"- eow week {wk}: {me_line(g)}")
            g["close_eow_modal"](True); continue
        if g.get("finale_root") is not None and g["finale_root"].enabled:
            for _ in range(30): yield
            shot(g, "finale"); JN(f"\n## Finale reached after week {wk}: {me_line(g)}"); write_journal()
            J("finale reached"); break
        if g.get("rival_replay_root") is not None and g["rival_replay_root"].enabled:
            g["skip_rival_replay"](); continue
        if LS.get("waiting_pick"):
            for _ in range(10): yield
            entries = g.get("tray_entries") or []
            playable = [e for e in entries if e["playable"] and e["act"] != "clutter" and not e["ot"]]
            if f"hud_week{wk}" not in SEEN: shot(g, f"hud_week{wk}")
            if not did_ui and entries:
                did_ui = True
                try:
                    yield from ui_tour(g, entries)
                except Exception:
                    J("UI TOUR ERROR"); traceback.print_exc()
                continue
            if wk in (1, 2) and wk not in desk_done and "open_desk" in g and not os.environ.get("RR_NO_SHOPS"):
                desk_done.add(wk)
                try:
                    J("desk", g["open_desk"]({1: "insurance", 2: "shop"}[wk]))
                except Exception:
                    traceback.print_exc()
                continue
            if playable and plays < int(os.environ.get("RR_PLAYS", "5")):
                e = playable[0]; J("play", e["name"]); JN(f"- p {e['name']} ({e.get('ch')}h)")
                e["btn"].on_click(); g["UI073_STATE"]["click"]["t"] -= 1.0; g["UI073_DRIVER"].update()
                for _ in range(6): yield
                g["big_play_btn"].on_click(); plays += 1
            else:
                J("end week"); JN("- end week"); g["request_end_week"](True)
            for _ in range(6): yield
            continue
        stall += 1
        if stall in (300, 1200):
            shot(g, f"stall_{stall}"); J("stall state", {k: LS.get(k) for k in ("week", "waiting_modal", "waiting_pick", "waiting_setup")},
                                        "modal_root", g["modal_root"].enabled)
        yield
    J("done", "week", LS.get("week"))

def ui_tour(g, entries):
    e0 = entries[0]
    e0["btn"].on_mouse_enter()
    for _ in range(8): yield
    shot(g, "hand_hover_text_side"); e0["btn"].on_mouse_exit()
    e0["btn"].on_click(); g["UI073_STATE"]["click"]["t"] -= 1.0; g["UI073_DRIVER"].update()
    for _ in range(8): yield
    shot(g, "play_window")
    g["set_highlighted_card"](None)
    for _ in range(4): yield
    g["open_standings"]()
    for _ in range(8): yield
    shot(g, "standings"); g["close_standings"]()
    for _ in range(4): yield
    def _w(n=10):
        for _ in range(n): yield
    extra = [
        ("market", lambda: g["open_market"](), lambda: g["_UI0710"].close_market()),
        ("stat_sheet", lambda: g["open_stat_sheet"]("You"), lambda: g["close_stat_sheet"]()),
        ("piles_deck", lambda: g["open_pile_modal"](), lambda: g["close_pile_modal"]()),
        ("sound_and_music", lambda: g["_UI0714"].open_panel(), lambda: g["_UI0714"].close_panel()),
        ("help", lambda: g["_LIBHELP"].open_help(), lambda: g["_LIBHELP"].close_help()),
        ("card_library", lambda: g["_LIBHELP"].open_library(), lambda: g["_LIBHELP"].close_library()),
        ("pause", lambda: g["open_pause_0716"](), lambda: g["close_pause_0716"]()),
    ]
    for nm, op, cl in extra:
        try:
            op()
            yield from _w(12)
            shot(g, nm)
            cl()
            yield from _w(5)
        except Exception:
            J("UI TOUR: could not show", nm); traceback.print_exc()
    try:                                             # Help opened first, then the Card Library (Michael's 12-21 overlap)
        g["_LIBHELP"].open_help(); yield from _w(8); g["_LIBHELP"].open_library(); yield from _w(12)
        shot(g, "help_then_card_library"); g["_LIBHELP"].close_library(); g["_LIBHELP"].close_help(); yield from _w(5)
    except Exception:
        traceback.print_exc()
    # landing shops (GEM-234), opened the way h_shop0713 does
    gp = g["gp"]; shop = getattr(gp, "SHOP", None); me = gp.PLAY.get("me")
    if os.environ.get("RR_NO_SHOPS"):
        shop = None
    if shop is not None and me is not None:
        me.cash = max(float(me.cash), 650)
        class _Stop(Exception): pass
        real_ask = shop.ask
        for i, name in enumerate(list(shop.shops)[:4]):
            if not shop.specials.get(name):
                shop.specials[name] = list(shop.shops[name]["offers"])[:3]
            cap = {}
            def _ask(prompt=""):
                cap["menu"] = gp.current_menu(); raise _Stop()
            shop.ask = _ask
            try:
                shop._visit(me, name)
            except _Stop:
                pass
            except Exception:
                traceback.print_exc()
            shop.ask = real_ask
            menu = cap.get("menu")
            if not menu: continue
            g["clear_modal_ui"](); g["open_structured_menu_ui"](menu)
            for _ in range(10): yield
            slug = name.lower().replace(" & ", "_").replace(" ", "_")
            shot(g, f"shop_{slug}")
            if os.environ.get("RR_REPRO") and name == "Pawn & Refurb":
                J("REPRO: pointer onto the greyed-out Refurbished Laptop card")
                ptr(780, 560)
                for _ in range(30): yield
                J("REPRO: no crash after 30 frames"); ptr(3, 1077)
            if i == 1:
                hov = [b for b in g["modal_btns"] if getattr(b, "on_mouse_enter", None)]
                if hov:
                    hov[0].on_mouse_enter()
                    for _ in range(8): yield
                    shot(g, f"shop_{slug}_hover")
                    try: hov[0].on_mouse_exit()
                    except Exception: pass
            g["clear_modal_ui"]()
            for _ in range(4): yield

def install(g):
    from ursina import window
    window.size = (int(os.environ.get("RR_W", "1920")), int(os.environ.get("RR_H", "1080")))
    window.position = (0, 0)
    gen = script_gen(g)
    def task(t):
        try:
            next(gen)
        except StopIteration:
            write_journal()
            os.makedirs(OUT, exist_ok=True); json.dump(LOG, open(os.path.join(OUT, "tour_log.json"), "w"), indent=0)
            sys.stdout.flush(); os._exit(0)
        except Exception:
            traceback.print_exc(); sys.stdout.flush(); os._exit(1)
        return t.cont
    __import__("builtins").base.taskMgr.add(task, "screens_tour")
