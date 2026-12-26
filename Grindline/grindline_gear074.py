#!/usr/bin/env python3
"""GRINDLINE 0.7.4: every starter gear item does what its card says.

0.7.2 shipped eight starter gear items but the engine only applied part of five of them; three were greyed out
"coming in a later build". This module wires all eight for the human seat that picked one, through small wrappers
on the engine's own hooks (no new RNG calls, so seeded games and saves replay the same):

  Insulated Travel Flask     +1 hour every week                       (grindline_welcome072, unchanged)
  Pressed Thrift Blazer      +1 interviews, +1 starting Standing       (grindline_welcome072, unchanged)
  Refurbished Study Tablet   -15% tuition; +1 Credential on the first Study each week
  Reloadable Crosstown Pass  -$15 a week; once per Act, nudge your commute 1 square forward or back
  Noise-Canceling Earbuds    +1 Joy every Sunday; your first overtime Burnout card of the season never arrives
  Pocket Ledger & Pen        one free Exchange visit per Act; +10% CTSE dividends (0.7.7, Clock GEM-199)
  Compact Folding Umbrella   cancels the first bad Weather or Transit headline each Act (like a shop counter)
  Tiffin Lunchbox            -$15 a week on food; no Hangry cards in Act 1
"""
from __future__ import annotations

UMBRELLA_ID = "cnt_sg_folding_umbrella"


def _act(gp, week):
    dk = getattr(gp, "DECK", None)
    try:
        return int(dk.act(int(week))) if dk is not None else min(4, 1 + (int(week) - 1) // 6)
    except Exception:
        return 1


def _week(gp):
    return int((gp.PLAY or {}).get("week") or 1)


def install(gp, me, live=True):
    """Wrap the engine hooks for me's starter gear. Safe to call more than once."""
    gear = getattr(me, "starter_gear_item", None) or {}
    gid = gear.get("id")
    if not gid or getattr(me, "_gear074", None) == gid:
        return False
    me._gear074 = gid
    st = me.__dict__.setdefault("gear074", {"tablet_week": None, "nudge_act": None, "ledger_act": None,
                                            "umbrella": {}, "earbud_block_used": False})
    dk = getattr(gp, "DECK", None)

    if gid == "sg_used_tablet" and dk is not None:
        orig_sm, orig_ap = dk.study_mod, dk.after_play
        pct = float(gear.get("study_tuition_discount_pct", 15)) / 100.0

        def study_mod(card, c_h, tuition, _o=orig_sm):
            c_h, tuition = _o(card, c_h, tuition)
            if (gp.PLAY or {}).get("_gear_seat") is me:
                tuition = int(round(tuition * (1.0 - pct)))
            return c_h, tuition

        def after_play(p, act, card, ctx, _o=orig_ap):
            res = _o(p, act, card, ctx)
            if p is me and act == "study" and st["tablet_week"] != _week(gp):
                st["tablet_week"] = _week(gp)
                p.credentials = min(100, int(p.credentials) + int(gear.get("first_weekly_study_cred_bonus", 1)))
                try:
                    gp.say(" Your study tablet pays off: +1 Credential.")
                except Exception:
                    pass
            return res
        dk.study_mod, dk.after_play = study_mod, after_play
        _wrap_seat_marker(gp, me)          # study_mod has no seat argument: mark whose turn it is

    if gid == "sg_transit_card":
        orig_mv = gp.commute_move

        def commute_move(p, spin, rng, data, layers, nx=None, _o=orig_mv):
            if p is me and live and st["nudge_act"] != _act(gp, _week(gp)):
                spin = _ask_nudge(gp, p, spin, data, st)
            return _o(p, spin, rng, data, layers, nx=nx)
        gp.commute_move = commute_move

    if gid == "sg_earbuds":
        orig_add = me.add_clutter

        def add_clutter(kind, _o=orig_add):
            if kind == "burnout" and not st["earbud_block_used"] and (gp.PLAY or {}).get("_ot_phase"):
                st["earbud_block_used"] = True
                try:
                    gp.say(" Your earbuds block out the overtime noise: no Burnout card this time.")
                except Exception:
                    pass
                return None
            return _o(kind)
        me.add_clutter = add_clutter

    if gid == "sg_tiffin_lunchbox" and dk is not None:
        orig_nh = dk.no_hangry

        def no_hangry(p, _o=orig_nh):
            if p is me and _act(gp, _week(gp)) == 1:
                return True
            return _o(p)
        dk.no_hangry = no_hangry

    if gid == "sg_pocket_ledger":
        me.dividend_boost = float(getattr(me, "dividend_boost", 1.0)) * (1.0 + float(gear.get("ctse_dividend_bonus_pct", 5)) / 100.0)
        sysm = getattr(gp, "SYS062", None)
        if sysm is not None:
            orig_ec = sysm.exchange_cost_hours

            def exchange_cost_hours(p, nx=None, _o=orig_ec):
                h = _o(p, nx)
                if p is me and h and st["ledger_act"] != _act(gp, _week(gp)):
                    return 0
                return h
            sysm.exchange_cost_hours = exchange_cost_hours
        desk = getattr(gp, "DESK", None)
        if desk is not None and sysm is not None:
            orig_rs = desk.run_stocks

            def run_stocks(p, ctx, _o=orig_rs):
                free_by_ledger = (p is me and st["ledger_act"] != _act(gp, _week(gp)) and orig_ec(p, (ctx or {}).get("nx")))
                if free_by_ledger and (ctx or {}).get("prices"):
                    sysm.S(p)["exchange_unlocked_week"] = sysm.week     # the ledger opens the Exchange for the week
                    st["ledger_act"] = _act(gp, _week(gp))
                else:
                    free_by_ledger = False
                used = _o(p, ctx)
                if free_by_ledger:
                    try:
                        gp.say(" Your pocket ledger covers this Exchange visit (once per Act).")
                    except Exception:
                        pass
                return used
            desk.run_stocks = run_stocks

    if gid == "sg_folding_umbrella":
        nw = getattr(gp, "NEWS", None)
        if nw is not None and getattr(nw, "enabled", False):
            nw.counters[UMBRELLA_ID] = {"id": UMBRELLA_ID, "name": gear.get("name", "Folding Umbrella"),
                                        "kind": "starter_gear", "counters_headlines": [],
                                        "saved_paper_line": "Local {role} pops a folding umbrella and walks on, dry."}
            nw.grant_counter(me, UMBRELLA_ID)
            orig_eff = nw.eff

            def eff(player, entries=None, _o=orig_eff):
                if player is me:
                    a = _act(gp, _week(gp))
                    used = st["umbrella"].get(a)
                    for entry in (nw.active if entries is None else entries) or []:
                        item = entry.get("item") or {}
                        if item.get("category") != "weather_city" or not _is_bad(item.get("effect") or {}):
                            continue
                        if used is None:
                            used = st["umbrella"][a] = item.get("id")
                        if used == item.get("id"):
                            nw.counters[UMBRELLA_ID]["counters_headlines"] = [used]
                            break
                    else:
                        nw.counters[UMBRELLA_ID]["counters_headlines"] = []
                return _o(player, entries)
            nw.eff = eff
    return True


def _is_bad(e):
    return (e.get("joy", 0) < 0 or e.get("hours_delta", 0) < 0 or e.get("cash", 0) < 0
            or e.get("move_hours_delta", 0) > 0 or any(v > 0 for v in (e.get("district_extra_move_hours") or {}).values()))


def _wrap_seat_marker(gp, me):
    """Mark which seat the engine is building candidates for (study_mod has no seat argument)."""
    if getattr(gp, "_gear074_marker", False):
        return
    gp._gear074_marker = True
    orig_hm = gp.DECK.hours_mod          # called once per seat as its turn opens, before its cards are priced

    def hours_mod(p, _o=orig_hm):
        gp.PLAY["_gear_seat"] = p
        return _o(p)
    gp.DECK.hours_mod = hours_mod


def _ask_nudge(gp, p, spin, data, st):
    import grindline_board as _GB
    names = [s.get("name", "") for s in data.get("board_spaces") or []]
    opts = []
    for key, d in (("b", -1), ("k", 0), ("f", +1)):
        n = max(1, spin + d)
        if d and n == spin:
            continue
        to = _GB.BOARD.step(p.pos, n)      # road order: the 40-square road does not run 0, 1, 2 ... 39
        lab = {"b": "One square less", "k": "Keep the roll", "f": "One square more"}[key]
        opts.append({"key": key, "label": lab, "cost": "free" if d else "",
                     "effect": f"Move {n} to {names[to] if to < len(names) else to}",
                     "button_label": f"{lab} · move {n} to {names[to] if to < len(names) else to}",
                     "disabled": False, "disabled_reason": None})
    menu = {"id": "gear_transit_nudge", "title": "Reloadable Crosstown Pass",
            "subtitle": f"You rolled {spin}. Once per Act your pass lets you hop one stop more or less.",
            "input_mode": "buttons", "options": opts}
    try:
        if hasattr(gp, "set_menu"):
            gp.set_menu(menu)
        a = str(gp.ask(" Use your Crosstown Pass? ") or "").strip().lower()
    finally:
        if hasattr(gp, "set_menu"):
            gp.set_menu(None)
    if a in ("b", "f"):
        st["nudge_act"] = _act(gp, _week(gp))
        return max(1, spin + (1 if a == "f" else -1))
    return spin
