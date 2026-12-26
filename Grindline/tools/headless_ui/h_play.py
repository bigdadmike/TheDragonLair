"""Headless play-through driver for GRINDLINE 3D under the Ursina stub."""
import os as _os16, tempfile as _tf16
_os16.environ.setdefault("GRINDLINE_SAVE_DIR", _tf16.mkdtemp(prefix="grindline_test_saves_"))   # never the player's saves
import os, sys, time, json, traceback
import ursina
import ui_render
RDIR = os.environ.get("RENDER_DIR")
RSEEN = set()
def R(name):
    if RDIR and name not in RSEEN:
        RSEEN.add(name); os.makedirs(RDIR, exist_ok=True); ui_render.render(os.path.join(RDIR, f"{len(RSEEN):02d}_{name}.png"))

SCRIPT = {
    "title_screen": ["guide", "new"],
    "field_guide": ["back"],
    "welcome_difficulty": ["thick"],
    "welcome_players": ["1"],
    "cc_name": ["__ROLL__", "Mike"],
    "cc_step_path": ["2"],
    "cc_step_offer": ["3"],
    "cc_step_rares": ["2", "5"],
    "cc_step_gear": ["1"],
    "cc_step_token": ["6"],
    "cc_step_character": ["4"],
    "cc_season": ["1"],
    "title_mode": ["standard_36"],
    "title_expansions": ["go"],
    "cc_receipt": ["go"],
    # 0.7.3 City Desk windows (opened from the desk buttons in weeks 1-3)
    "desk_insurance": ["s1", ""],
    "desk_stocks": ["b1", ""],
    "desk_qty": ["1"],
    "desk_shop": ["g"],
    "desk_gear": ["cans", ""],
}
DESK_PLAN = {1: "insurance", 2: "stocks", 3: "shop"}
JOURNAL = []
def J(*a):
    s = " ".join(str(x) for x in a); JOURNAL.append(s); print(s, flush=True)

def welcome_walk(pg):
    """The nine pages, answered: the table, the dice, a face and a name, a job, six points, two feats, the bag, a dream, Monday."""
    w = pg.wiz
    return ["next", "next", "pick:" + w.characters()[3]["id"], "name:Mike", "next", "pick:tech", "next", "suggest", "next", "feat:early_bird", "feat:firm_handshake", "next",
            "card:" + w.dealt_rares[1]["id"], "card:" + w.dealt_rares[4]["id"], "gear:sg_travel_mug", "next", "pick:" + pg.dreams[0]["id"], "next", "next"]


def run(mod):
    g = mod.__dict__
    LS = g["LATEST_STATE"]
    weeks_target = int(os.environ.get("PLAY_WEEKS", "3"))
    script = {k: list(v) for k, v in SCRIPT.items()}
    for kv in os.environ.get("PLAY_OVERRIDE", "").split(";"):
        if "=" in kv:
            k, v = kv.split("=", 1); script[k] = v.split(",")
    seen_menus = []
    checks = {}
    desk_done = set()
    plays_this_week = 0
    last_week = None
    t0 = time.time()
    frames = 0
    stall = 0
    while time.time() - t0 < float(os.environ.get("PLAY_SECS", "240")):
        frames += 1
        try:
            g["update"]()
            for e in list(ursina.ALL):
                if getattr(e, "enabled", False) and "update" in type(e).__dict__:
                    type(e).__dict__["update"](e)
        except Exception:
            J("UPDATE ERROR"); traceback.print_exc(); return finish(g, checks, error=True)
        wk = LS.get("week")
        if wk != last_week:
            J(f"== WEEK {wk}"); last_week = wk; plays_this_week = 0
            if wk and wk > weeks_target:
                break
        acted = False
        try:
            page = getattr(sys.modules.get("grindline_ui080"), "_ST", {}).get("win")
            if page is not None:                                                # 0.8.0: the welcome, a new feat, the page called You
                pg, kind = page.page, type(page.page).__name__
                seen_menus.append(kind)
                if kind == "Welcome":
                    walk = welcome_walk(pg)
                    for t in walk:
                        if t.startswith("name:"):
                            for _ in range(30):
                                pg.type("backspace")
                            for ch in t[5:]:
                                pg.type(ch)
                        else:
                            pg.paint(t)
                            page.press(t)
                    J("  the nine pages -> " + " ".join(walk))
                elif kind == "FeatPage":
                    f = next(f["id"] for f in pg.sk.doc["feats"] if f["id"] not in pg.menu["owned"])
                    page.press("feat:" + f); page.press("next"); J("  new feat -> " + f)
                else:
                    page.press(""); J("  You -> close")
                acted = True
            elif LS.get("waiting_modal") and g["modal_root"].enabled:
                meta = LS.get("modal_meta") or {}
                mid = meta.get("id")
                if mid in script and script[mid]:
                    ans = script[mid].pop(0)
                else:
                    tm = meta.get("tok_map") or {}
                    ans = meta.get("enter_val")
                    if ans is None:
                        ans = next(iter(tm.values()), "")
                texts = [getattr(b, "text", "") for b in g["modal_btns"] if hasattr(b, "text") and getattr(b, "text", "")]
                seen_menus.append(mid)
                R(str(mid))
                J(f"  menu[{mid}] -> {ans!r} | " + " / ".join(t.replace(chr(10), ' ')[:60] for t in texts[:8]))
                if any(t.strip() in ("DETAILS", "CHOICES") for t in texts):
                    checks["debug_headers_seen"] = True
                if mid == "deck_pack":
                    checks["pack_cards"] = sum(1 for b in g["modal_btns"] if type(b).__name__ == "Button" and 0.21 <= b.scale_x <= 0.28 and b.scale_y > 0.29)
                g["answer_modal"](ans); acted = True
            elif LS.get("waiting_setup"):
                R("setup_dice")
                J("  setup dice -> system"); g["close_setup_modal"]("system"); acted = True
            elif g["herald_paper_root"].enabled:
                J("  herald paper -> dismiss"); g["dismiss_herald_paper"](True) if "dismiss_herald_paper" in g else None; acted = True
            elif g["cutin_root"].enabled:
                J("  cutin -> answer"); g["answer_cutin"](""); acted = True
            elif g["eow_modal_root"].enabled:
                R("end_of_week")
                J("  end of week -> close"); g["close_eow_modal"](True); acted = True
            elif LS.get("waiting_pick"):
                entries = g.get("tray_entries") or []
                playable = [e for e in entries if e["playable"] and e["act"] != "clutter" and not e["ot"]]
                if "hover_checked" not in checks and entries:
                    e0 = entries[0]
                    R("hud_week1")
                    e0["btn"].on_mouse_enter()
                    R("hand_hover")
                    hv = (g.get("UI073_STATE") or {}).get("hover") or {"card": g["UI072_STATE"]["hover"]["card"]}
                    hv_card = hv.get("front") or hv.get("card")
                    checks["hover_shows_card_only"] = bool(hv_card.enabled) and not g["big_card_root"].enabled
                    e0["btn"].on_mouse_exit()
                    checks["hover_off_hides"] = not hv_card.enabled
                    # 0.7.3: hover on a full-art card shows the art and its text side; a single click opens the
                    # Play window only after the double-click window; a double click plays straight away.
                    u3 = g["UI073_STATE"]
                    cid = str((e0.get("card") or {}).get("id", "")).lower()
                    if cid:
                        g["KAWAII_FULL_CARD_TEX"][cid] = e0["tex"]
                    e0["btn"].on_mouse_enter()
                    R("hand_hover_073")
                    checks["hover073_big"] = bool(u3["hover"]["front"].enabled) and abs(u3["hover"]["front"].scale_x - 0.36) < 1e-6   # 0.7.16: the hover card is 0.36 wide (was 0.30)
                    # 0.7.9 (Michael): hover shows the normal side only, never the art, and no second card
                    checks["hover073_text_side"] = (u3["checks"].get("hover_side") == "text"
                                                    and u3["hover"]["front"].texture is not e0["tex"]
                                                    and not u3["hover"]["back"].enabled)
                    checks["hover073_no_play_box"] = not g["big_card_root"].enabled
                    e0["btn"].on_mouse_exit()
                    e0["btn"].on_click()
                    checks["click_waits_for_double"] = not bool(g["big_card_root"].enabled)   # 0.7.9
                    u3["click"]["t"] -= 1.0
                    g["UI073_DRIVER"].update()
                    R("hand_selected_play_window")
                    checks["click_opens_play_window"] = bool(g["big_card_root"].enabled)
                    checks["play_window_opens_on_text_side"] = g["big_card_art"].texture is not e0["tex"]
                    checks["hover_hidden_when_box_open"] = not u3["hover"]["front"].enabled
                    tex_before = g["big_card_art"].texture
                    pass
                    R("play_window_full_card")
                    checks["full_card_beside"] = any(t[0] is g["big_card_art"].texture for t in __import__("grindline_fullart080")._MADE.values())      # GEM-716
                    g["set_highlighted_card"](None)
                    checks["hover_checked"] = True
                    g["open_standings"]()
                    R("standings")
                    st = g["UI072_STATE"]["standings"]
                    txts = [c.text for c in st.children if type(c).__name__ == "Text"]
                    J("  standings window:", " | ".join(txts[:40]))
                    checks["standings_rows"] = sum(1 for t in txts if t.startswith("Stats: "))
                    if "grindline_ui0717_pages" in sys.modules:          # 0.7.17: one painted page; ask it what it drew
                        pg17 = sys.modules["grindline_ui0717_pages"]
                        pg17.open_goals("all")
                        R("goals_everyone")
                        checks["standings_rows"] = pg17._ST["checks"].get("table_rows", 0)
                        pg17.open_goals("me")
                        R("goals_mine")
                        checks["goals_error"] = pg17._ST["checks"].get("goals_error", "")
                    checks["race_strip_title"] = "CLOSEST TO THE FINISH" in txts           # 0.7.6
                    tog = next((c for c in st.children if type(c).__name__ == "Button" and abs(float(c.scale_x) - 0.16) < 1e-6), None)
                    if tog is not None:
                        tog.on_click()
                        R("standings_all_five")
                        st = g["UI072_STATE"]["standings"]
                        txts2 = [c.text for c in st.children if type(c).__name__ == "Text"]
                        checks["race_strip_all_five"] = any("Polymath" in t and "Four-Meter" in t for t in txts2)
                        g["UI076_STATE"]["show_all"] = False
                    g["close_standings"]()
                    if "UI076_STATE" in g:
                        # 0.7.7: a window with nothing to press gets a Close, and Esc leaves it (Michael's haggle bug)
                        g["open_structured_menu_ui"]({"id": "shop_haggle_pick", "title": "Haggle Success",
                                                      "input_mode": "buttons", "options": []})
                        R("empty_window_guard")
                        checks["empty_window_has_close"] = ((g.get("UI074_STATE") or {}).get("checks") or {}).get("trap_guard", 0) >= 1 \
                            and len(g["modal_btns"]) >= 1
                        g["input"]("escape")
                        checks["esc_leaves_empty_window"] = (g["ANS_Q"].get_nowait() == "") if not g["ANS_Q"].empty() else False
                        g["open_stat_sheet"]("You")
                        R("stat_sheet_role_line")
                        checks["stat_sheet_role_line"] = (g["UI076_STATE"].get("role_txt").text if g["UI076_STATE"].get("role_txt") else "")
                        g["close_stat_sheet"]() if "close_stat_sheet" in g else None
                    band = g["UI072_STATE"]["band"]["txt"].text
                    J("  ticker band:", band[:200])
                    checks["ticker_has_ctse"] = ("STOCKS" in band and "XTWN" in band)
                if playable and "double_checked" not in checks and LS.get("week") == 1:
                    e = playable[0]
                    e["btn"].on_click(); e["btn"].on_click()
                    # 0.7.9 (Michael): a double click plays the card straight from the rack
                    checks["double_click_plays"] = (g["UI073_STATE"]["checks"].get("double_click_played") == e["name"]
                                                    and not bool(g["big_card_root"].enabled))
                    checks["double_checked"] = True
                    J(f"  double-click played {e['name']} from the rack")
                    plays_this_week += 1
                    acted = True
                    continue
                wk_now = LS.get("week")
                if wk_now in DESK_PLAN and wk_now not in desk_done:
                    desk_done.add(wk_now)
                    kind = DESK_PLAN[wk_now]
                    R(f"desk_bar_week{wk_now}")
                    ok = g["open_desk"](kind)
                    J(f"  desk -> {kind} ({ok})")
                    checks.setdefault("desk_opened", []).append(kind if ok else f"{kind}:refused")
                    acted = True
                    continue
                if playable and plays_this_week < 3:
                    e = playable[0]
                    J(f"  play {e['name']} ({e['ch']}h)")
                    e["btn"].on_click(); g["UI073_STATE"]["click"]["t"] -= 1.0; g["UI073_DRIVER"].update()
                    g["big_play_btn"].on_click(); plays_this_week += 1
                else:
                    J("  end week"); g["request_end_week"](True)
                acted = True
            elif g.get("rival_replay_root") is not None and g["rival_replay_root"].enabled:
                g["skip_rival_replay"](); acted = True
        except Exception:
            J("DRIVER ERROR"); traceback.print_exc(); return finish(g, checks, error=True)
        if not acted:
            stall += 1
            time.sleep(0.002)
        else:
            stall = 0
    return finish(g, checks)

def finish(g, checks, error=False):
    LS = g["LATEST_STATE"]
    me = g["gp"].PLAY.get("me")
    if me is not None:
        checks["me_cash"] = round(float(me.cash), 2); checks["me_path"] = me.path_id
        checks["me_standing"] = me.standing; checks["me_cred"] = me.credentials
        checks["me_gear"] = list(getattr(me, "gear", {}).keys())
        checks["cc_rares_in_deck"] = [c.get("name") for pile in (me.deck, me.discard, me.hand) for c in pile if c.get("cc_rare")]
    checks["cc_applied"] = LS.get("cc_applied"); checks["display_name"] = LS.get("player_display_name")
    gp = g["gp"]
    if me is not None and getattr(gp, "SYS062", None) is not None:
        checks["me_policies"] = dict(gp.SYS062.S(me).get("policies", {}))
        checks["me_portfolio"] = {k: v for k, v in me.portfolio.items() if v}
    u3 = g.get("UI073_STATE") or {}
    checks["u3"] = u3.get("checks")
    checks["u6"] = dict((g.get("UI076_STATE") or {}).get("checks") or {})
    checks["u0710"] = {k: v for k, v in ((g.get("UI0710_STATE") or {}).get("checks") or {}).items()}   # 0.7.10
    try:
        _tv = getattr(g["gp"], "TRAVELLERS", None)
        checks["travellers"] = _tv.state() if _tv is not None else None
        checks["traveller_log"] = [t for _, t in (_tv.log if _tv is not None else [])][-8:]
    except Exception:
        pass
    try:                                   # 0.7.5 property layer
        import grindline_ui075 as _u5
        checks["u5"] = dict(_u5._ST.get("checks") or {})
    except Exception:
        checks["u5"] = {}
    if getattr(gp, "PROPERTY", None) is not None:
        try:
            checks["property_owned"] = sum(1 for o in gp.PROPERTY.owner.values() if o is not None)
            checks["property_log"] = [t for _, t in gp.PROPERTY.log][-12:]
            checks["property_unlocked"] = sorted(getattr(q, "name", "?") for q in (LS.get("players") or []) if gp.PROPERTY.is_unlocked(q)) if LS.get("players") else None
        except Exception:
            pass
    if getattr(gp, "SQUARES", None) is not None:
        checks["square_log"] = [t for _, _, t in gp.SQUARES.log][:12]
        checks["square_landings"] = len(gp.SQUARES.log)
    if callable(g.get("UI0714_CHECKS")):    # 0.7.14 music and Holiday Event
        checks["u0714"] = g["UI0714_CHECKS"]()
    checks["week"] = LS.get("week"); checks["error"] = error
    print("CHECKS", json.dumps(checks, default=str, indent=1))
    os._exit(1 if error else 0)
