#!/usr/bin/env python3
"""GRINDLINE signposts: one plain sentence for each thing a player should not have to work out.

Written for 0.7.13 (P1_GEM-245, P1_GEM-296) and called by nobody until 0.7.17. Every line here is built from the numbers the
rules use, so a sign can never say something else than the rule does. The windows that show them:
  overtime_note           the card inspector, the hours bar
  promotion_ready         the Career button, the Market button
  spare_hours_line        End Week with hours left
  transport_note          Gear & Big Buys
  weekly_draw_lines       the Weekly Draw window
  road_watch              the line over the hand, the commute roll
  brink_tiebreak_line     when two seats are On the Brink
"""
from __future__ import annotations

import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
_CACHE = {"text": None}


def load_quill_v2(here=None):
    if _CACHE["text"] is not None:
        return _CACHE["text"]
    base = here or HERE
    for fn in ("grindline_text_polish_0713_QUILL_v3.json", "grindline_text_polish_0713_QUILL_v2.json", "grindline_text_polish_0713.json"):
        p = os.path.join(base, fn)
        if os.path.isfile(p):
            try:
                with open(p, "r", encoding="utf-8") as fh:
                    _CACHE["text"] = json.load(fh) or {}
                    return _CACHE["text"]
            except Exception:
                pass
    _CACHE["text"] = {}
    return _CACHE["text"]


def money(v):
    return f"${int(round(float(v))):,}"


def hours_words(n):
    return f"{int(n)} hour" + ("" if int(n) == 1 else "s")


# ------------------------------------------------------------------------------------------------------- overtime
def overtime_burnout(new_total, reg_hours, burnout_cards=0, free_hours=0, family_table=False):
    """(is overtime, Burnout this card will add) by the 0.7.13 rule: one Burnout for each card that runs into overtime,
    at most 2 a week, 1 at the Family Table. free_hours: the Espresso Machine's two hours."""
    import grindline_overhaul0713 as ov
    cap = ov.OT_BURNOUT_CAP_FAMILY if family_table else ov.OT_BURNOUT_CAP_NORMAL
    if int(new_total) <= int(reg_hours):
        return False, 0
    if int(new_total) <= int(reg_hours) + int(free_hours) or int(burnout_cards) >= cap:
        return True, 0
    return True, 1


def overtime_note(new_total, reg_hours, burnout_cards=0, free_hours=0, blocked="", family_table=False):
    """What playing this card into overtime does, in one sentence; "" when it is no overtime."""
    import grindline_overhaul0713 as ov
    cap = ov.OT_BURNOUT_CAP_FAMILY if family_table else ov.OT_BURNOUT_CAP_NORMAL
    is_ot, b = overtime_burnout(new_total, reg_hours, burnout_cards, free_hours, family_table)
    if not is_ot:
        return ""
    if b:
        if blocked:
            return f"Overtime, but your {blocked} stop this Burnout, once a season."
        return f"Overtime: adds 1 Burnout on Sunday (at most {cap} a week)."
    if int(burnout_cards) >= cap:
        return f"Overtime, but no more Burnout: you already have this week's {cap}."
    return f"Overtime, but no Burnout: your espresso covers {hours_words(free_hours)}."


# ------------------------------------------------------------------------------------------------------- career
def promotion_ready(player, data, week, rem_hours, tier_open=None):
    """True when Apply for Promotion can be pressed at the Career Desk right now (the same test as the desk's)."""
    tier = int(getattr(player, "tier", 1))
    if tier >= 6:
        return False
    if callable(tier_open) and not tier_open(data, tier + 1, int(week)):
        return False
    need = int(((data.get("tiers") or [{}] * 7)[tier] or {}).get("cred_floor", 999))
    return (int(getattr(player, "credentials", 0)) >= need and int(getattr(player, "promo_attempt_week", 0) or 0) != int(week)
            and int(rem_hours) >= 4)


def spare_hours_line(spare, idle_rate=5, idle_cap=None, extra_shift=False, project=False, lead=True, spent=None):
    """One short line for End Week with hours left. lead=False where the window's title already says how many."""
    if int(spare) <= 0:
        return ""
    paid = min(int(spare), int(idle_cap)) if idle_cap else int(spare)
    if spent is not None and idle_cap:                         # only the hours under the cap are paid (hand play: it said $20 and Sunday paid $5)
        paid = max(0, min(int(idle_cap), int(spent) + int(spare)) - int(spent))
    out = (f"{hours_words(spare)} left. " if lead else "") + (f"Spare time pays {money(paid * idle_rate)} on Sunday." if paid > 0 else "Spare time pays nothing this week.")
    if project and spare >= 2:
        return out + " Your project needs 2 hours."
    if extra_shift and spare >= 4:
        return out + " An extra shift at the Career Desk pays more."
    return out


# ------------------------------------------------------------------------------------------------------- transport
def transport_note(player, gid, gear_catalog):
    """For a scooter, car or SUV on sale: what happens to the ride you own. "" for anything else."""
    import grindline_overhaul0713 as ov
    if gid not in ov.TRANSPORT_BONUS or gid in (getattr(player, "gear", {}) or {}):
        return ""
    have = ov.transport_bonus_hours(player)
    if have == 0:
        return ""                                  # the window's subtitle says it: one ride at a time
    if have >= ov.TRANSPORT_BONUS[gid]:
        return "You already own better."
    old, credit = ov.transport_tradein_credit(player, gid, gear_catalog)
    if not old:
        return ""
    return f"Replaces your {(gear_catalog.get(old) or {}).get('name', old)}. You get {money(credit)} back, already taken off."


# ------------------------------------------------------------------------------------------------------- Weekly Draw
def chance_words(mine, total):
    """3 of 21 -> "1 in 7"."""
    if int(mine) <= 0:
        return "no chance yet"
    return f"1 in {max(1, int(round(float(total) / float(mine))))}"


def weekly_draw_lines(my_tickets, seat_tickets, town_tickets=18, rollover_add=25, most=3):
    """[what you hold, what one more would do, where the money goes when the town wins]"""
    total = int(seat_tickets) + int(town_tickets)
    out = []
    if int(my_tickets) > 0:
        out.append(f"You hold {int(my_tickets)}: your chance is about {chance_words(my_tickets, total)}.")
    else:
        out.append(f"You hold none. There are {total} tickets in the drum.")
    if int(rollover_add) > 0:
        out.append(f"If somebody in town wins, {money(rollover_add)} more goes into next week's pot.")
    return out


# ------------------------------------------------------------------------------------------------------- Road Watch
WATCH = {"bandit": "Bandit", "tax_man": "Tax Collector"}


def road_watch(player_pos, travellers, board, reach=6, family_table=False, protected=False, has_accountant=False):
    """[(squares ahead, who, one sentence)] for the Bandit and the Tax Collector 1 to 6 squares ahead, nearest first.
    The road order comes from the board: square numbers do not run around the ring in order."""
    out = []
    pos = getattr(travellers, "pos", {}) or {}
    for tid, name in WATCH.items():
        sq = pos.get(tid)
        if sq is None or (tid == "bandit" and family_table):       # the Bandit walks past you at the Family Table
            continue
        n = int(board.ahead(int(player_pos), int(sq)))
        if not 1 <= n <= int(reach):
            continue
        how = f"{name} {n} square" + ("" if n == 1 else "s") + " ahead"
        if tid == "bandit" and protected:
            how += ", but you are protected"
        if tid == "tax_man" and has_accountant:
            how += ". Your accountant halves the bill"
        out.append((n, tid, how))
    return sorted(out)


def road_watch_rolls(watch):
    """For the roll window: "A 3 lands you on the Bandit." """
    return " ".join(f"A {n} lands you on the {WATCH[tid]}." for n, tid, _s in watch if n <= 6)


# ------------------------------------------------------------------------------------------------------- On the Brink
def brink_tiebreak_line():
    """The order of grindline_overhaul0713.simultaneous_win_tie_break."""
    import grindline_rulings0717 as RL
    if RL.on() is not None and RL.on().is_on("first_on_the_brink_wins_ties"):
        return "If two win at once: whoever was On the Brink first wins. If you got there together, the richer one does."
    return "If two win at once: the richest wins, then the best four meters together, then who was there first."
