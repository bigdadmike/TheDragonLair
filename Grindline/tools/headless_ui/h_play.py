"""Headless play-through driver for GRINDLINE 3D under the Ursina stub."""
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
            if LS.get("waiting_modal") and g["modal_root"].enabled:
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
                    checks["pack_cards"] = sum(1 for b in g["modal_btns"] if type(b).__name__ == "Button" and abs(b.scale_x - 0.215) < 1e-6)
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
                    checks["hover073_big"] = bool(u3["hover"]["front"].enabled) and abs(u3["hover"]["front"].scale_x - 0.30) < 1e-6
                    checks["hover073_text_side"] = bool(u3["hover"]["back"].enabled)
                    checks["hover073_no_play_box"] = not g["big_card_root"].enabled
                    e0["btn"].on_mouse_exit()
                    e0["btn"].on_click()
                    checks["click_waits_for_double"] = not g["big_card_root"].enabled
                    u3["click"]["t"] -= 1.0
                    g["UI073_DRIVER"].update()
                    R("hand_selected_play_window")
                    checks["click_opens_play_window"] = bool(g["big_card_root"].enabled)
                    checks["hover_hidden_when_box_open"] = not u3["hover"]["front"].enabled
                    tex_before = g["big_card_art"].texture
                    g["flip_big_card"]()
                    R("play_window_flipped")
                    checks["flip_shows_text_side"] = g["big_card_art"].texture is not tex_before and u3["flip"]["on"]
                    g["set_highlighted_card"](None)
                    checks["hover_checked"] = True
                    g["open_standings"]()
                    R("standings")
                    st = g["UI072_STATE"]["standings"]
                    txts = [c.text for c in st.children if type(c).__name__ == "Text"]
                    J("  standings window:", " | ".join(txts[:40]))
                    checks["standings_rows"] = sum(1 for t in txts if t.startswith("Stats: "))
                    g["close_standings"]()
                    band = g["UI072_STATE"]["band"]["txt"].text
                    J("  ticker band:", band[:200])
                    checks["ticker_has_ctse"] = "CTSE" in band
                if playable and "double_checked" not in checks and LS.get("week") == 1:
                    e = playable[0]
                    e["btn"].on_click(); e["btn"].on_click()
                    checks["double_click_plays"] = (not LS.get("waiting_pick")) and not g["big_card_root"].enabled
                    checks["double_checked"] = True
                    J(f"  double-click play {e['name']}")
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
    if getattr(gp, "SQUARES", None) is not None:
        checks["square_log"] = [t for _, _, t in gp.SQUARES.log][:12]
        checks["square_landings"] = len(gp.SQUARES.log)
    checks["week"] = LS.get("week"); checks["error"] = error
    print("CHECKS", json.dumps(checks, default=str, indent=1))
    os._exit(1 if error else 0)
