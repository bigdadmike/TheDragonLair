"""Made by web/table/pick_words.py from the PC game's own files. Do not edit."""

import re

import grindline_play as gp

LATEST_STATE = {'week': 1}

CARD_TYPE_PALETTE = {'perk': {'tag': ''}}

def _g(k, d=None): return {'gp': gp}.get(k, d)

# from grindline3d.py

def _describe_card_for_ui(p, card, act, payload, ch, cc, shift_pay, playable=True, reason=""):
    """Compute human-readable effect summary, full rules text, and tags without touching any RNG."""
    ctype = str(card.get("type") or act or "shift").lower()
    rar = str(card.get("rarity", "starter" if ctype != "clutter" else "clutter")).title()
    act_num = card.get("act")
    tag_bits = [CARD_TYPE_PALETTE.get(act if act in CARD_TYPE_PALETTE else ctype, CARD_TYPE_PALETTE["perk"])["tag"], rar]
    if act_num:
        tag_bits.append(f"Act {act_num}")

    if act == "shift" or (not playable and ctype == "shift"):
        pay_v = gp.DECK.shift_pay(p, card, shift_pay) if gp.DECK else shift_pay
        eff = f"+${pay_v}"
        rules = card.get("text") or f"Work a {ch}h shift on your {p.path['name']} ladder for +${pay_v} (+1 Clout)."
    elif act == "study" or (not playable and ctype == "study"):
        cr_gain = payload.get("cred", 6) if isinstance(payload, dict) and "cred" in payload else card.get("cred", 6)
        try:                                 # r2 (Dexter; traced in hand play): the Credentials the game really adds
            if playable and isinstance(payload, dict) and "cred" in payload and hasattr(gp, "study_gain_shown"):
                cr_gain = int(gp.study_gain_shown(p, payload))
        except Exception:
            pass
        tr_nm = f" ({payload.get('track')} track)" if isinstance(payload, dict) and payload.get("track") else ""
        eff = f"+{cr_gain} Cred" + (f" -${cc}" if cc > 0 else "")
        rules = (card.get("text") or "Complete a night class step.") + f" Gains +{cr_gain} Credentials{tr_nm}" + (f", tuition ${cc}." if cc else ".")
    elif act == "promise":
        who_nm = gp.HEART.nm(payload["who"]).split(" (")[0] if gp.HEART else "Friend"
        due_wk = payload.get("due", LATEST_STATE["week"])
        eff = f"{who_nm} +Close"
        rules = gp.HEART.label("promise", payload, LATEST_STATE["week"]) if gp.HEART else f"Keep promise '{card.get('name')}' (due Wk {due_wk})."
    elif act == "milestone":
        ms = payload.get("ms", card)
        eff = f"Dream {payload.get('part', 1)}/{payload.get('of', 1)}" if int(payload.get("of", 1) or 1) > 1 else "Dream step"
        rules = gp.HEART.label("milestone", payload, LATEST_STATE["week"]) if gp.HEART else f"Advance your secret Ambition: {ms.get('name', 'Milestone')}."
    elif act == "item" or ctype == "item":
        eff = "USE ITEM"
        rules = gp.SHOP.label(card) if gp.SHOP else (card.get("text") or "Play purchased shop item from your Life Deck.")
    elif act == "clutter" or ctype == "clutter":
        cid = card.get("id", "burnout")
        cp = (gp.DECK.cp.get(cid, {}) if gp.DECK else {})
        eff = f"-${cc} Shred" if cc > 0 else "Shred Self"
        rules = cp.get("play") or ("Sell watch: 1h, shred it, +$20." if cid == "knockoff" else "Spend time or cash to shred this clutter card from your deck.")
    elif ctype == "reckless":
        bc = int(card.get("burnout_cost", 0 if card.get("text") else 1) or 0)
        ca = int(card.get("cash") or (0 if card.get("text") else 240))     # 0.7.17: "+6 hours" said "+$240" on its face
        ebits = ([f"+${ca}" if ca > 0 else f"-${-ca}"] if ca else []) + ([f"+{card['bonus_hours']}h"] if card.get("bonus_hours") else []) \
            + ([f"+{card['clout']} Clout"] if card.get("clout") else [])
        eff = " ".join(ebits[:2] + ([f"+{bc}Burn"] if bc else []))
        rules = card.get("text") or f"Fast cash (+${ca}), but adds {bc} Burnout (-{5*bc} Joy until shredded)."
    else:
        ebits = []
        if card.get("cash", 0) > 0:
            ebits.append(f"+${card['cash']}")
        elif cc > 0 or card.get("cash", 0) < 0:                # 0.8.1, hand play: A Good Hour took $80 and its face didn't say so
            ebits.append(f"-${cc if cc > 0 else -int(card['cash'])}")
        if card.get("clout"):
            ebits.append(f"+{card['clout']} Clout")
        if card.get("joy"):
            ebits.append(f"{card['joy']:+d} Joy")
        if card.get("cred"):
            ebits.append(f"+{card['cred']} Cred")
        if card.get("bonus_hours"):
            ebits.append(f"+{card['bonus_hours']}h")
        if card.get("shred"):
            ebits.append(f"Shred {card['shred']}")
        eff = " ".join(ebits[:2]) or act.upper()
        rules = card.get("text") or f"{card.get('name', act.title())}: {eff}."

    if playable and act in ("study", "rest", "network"):      # 0.7.17, hand play week 13: "+6 Clout" with Clout full paid $60
        try:
            _rl17 = gp.RL.on()
            line17 = gp._full_meter_line(p, act, card, payload) if _rl17 is not None and _rl17.pays_when_full() else None
            if line17:
                pay17 = re.search(r"\$[\d,]+", line17)
                eff = f"+{pay17.group(0)} Full" if pay17 else eff
                st17 = re.search(r"step (\d) of 2 on the (.+?) study", line17)
                if st17 and pay17:
                    eff = f"+{pay17.group(0)} Track {st17.group(1)}/2"
                rules = line17.rstrip(".") + "."
        except Exception as exc:
            print(f"[full meter words] {exc}")
    return eff, rules, "  ·  ".join(tag_bits)

# from grindline_ui0717_table.py

def special_words(card):
    """What a card is really for, when that is not a plain "+$" or "+Joy": (first line, second line)."""
    c = card or {}
    n = lambda k: int(c.get(k) or 0)
    many = lambda k, one, more: one if n(k) == 1 else more.format(n(k))
    top = ""
    if n("passive_weekly"):
        top = f"+${n('passive_weekly')} every week"
    elif n("retire"):
        top = many("retire", "Retire 1 card", "Retire {} cards")
    elif c.get("cash_d20") or (c.get("cash_d6") and not c.get("clout")):
        v = c.get("cash_d20") or c.get("cash_d6")
        top = f"Roll to win ${max(v.values() if isinstance(v, dict) else v):,}"
    elif n("hand_size_perm"):
        top = "+1 card every week"
    elif c.get("replay"):
        top = "Copy a card"
    elif isinstance(c.get("check"), dict):
        w = c.get("on_win") or {}
        top = "Roll for lower rent" if w.get("rent_delta") else "Roll for a raise" if w.get("pay_mult_perm") else ""
    elif n("standard_shift_bonus"):
        top = f"Shifts pay +${n('standard_shift_bonus')}"
    elif c.get("interview_auto"):
        top = "A sure interview"
    elif c.get("tier_jump"):
        top = "Skip a tier"
        try:                                    # 0.8.0 step 3 (Oracle, week 11): it promised a tier when it could not give one
            gp = _g("gp")
            top = gp.DECK.jump_needs(gp.PLAY["me"], c) or top
        except Exception:
            pass
    elif c.get("change_path"):
        top = "Change your job"
    elif c.get("spend_remaining_hours"):
        top = f"${n('cash_per_hour')} an hour left"
    elif n("crash_profit"):
        top = f"+${n('crash_profit')} in a crash"
    elif c.get("skip_week"):
        top = "A week off"
    elif n("shred") >= 50:
        top = "Clear all clutter"
    low = ""
    if n("draw"):
        low = many("draw", "Draw 1 card", "Draw {} cards")
    elif c.get("peek_market"):
        low = "See next week"
    elif c.get("no_hangry"):
        low = "No Hangry"
    elif n("interview_bonus"):
        low = f"+{n('interview_bonus')} next interview"
    elif c.get("ignore_flaws"):
        low = "No gear flaws"
    return top, low

def aim_words(card):
    """Cards aimed at a rival, cards that answer one, and cards for the commute: what each does, in three words or so."""
    c = card or {}
    if c.get("counter"):
        return {"reverse": "Sends a card back", "immune": "Nobody can aim at you"}.get(c["counter"], "Blocks a card")
    st, sb, mv, tx = c.get("steal") or {}, c.get("sabotage") or {}, c.get("move") or {}, str(c.get("text") or "")
    if st:
        for k, f in (("cash", "Take ${}"), ("clout", "Take {} Clout"), ("joy", "Take {} Joy"), ("passive", "Take ${} a week")):
            if st.get(k):
                return f.format(st[k])
        return "Swap a card" if st.get("card_swap") else ""
    if sb:
        if sb.get("clutter"):
            return "Give 1 Burnout" if sb["clutter"] == "burnout" else "Give a rival a bill"
        if sb.get("hours_next_week"):
            return f"Rival: {sb['hours_next_week']} hour" + ("" if abs(int(sb["hours_next_week"])) == 1 else "s")
        if sb.get("all_clout"):
            return f"Rivals: {sb['all_clout']} Clout"
        return "Rival drops a card" if sb.get("discard") else "Harder interview" if sb.get("interview") else ""
    if mv:
        to = mv.get("to")
        if to:
            return {"any": "Go anywhere", "any_in_district": "Go in your district", "next_payday": "Go to Payday", "salesman": "Go to Barnaby"}.get(to, "")
        for k, w in (("choose", "Move 1, 2 or 3"), ("stay", "Stay put"), ("shortcut_reach", "A sure shortcut"), ("swap_with_rival", "Swap places"),
                     ("rival_back", "Rival goes back 3"), ("plant_trap", "Give 1 Chores card")):
            if mv.get(k):
                return w
        return ""
    m = re.search(r"[Ee]very rival (?:pays you|chips in) \$(\d+)", tx)
    if m:
        return f"${m.group(1)} from each rival"
    m = re.search(r"[Pp]ay a rival \$(\d+)", tx)
    if m:
        return f"Pay ${m.group(1)}, " + ("Draw 2 cards" if c.get("draw") else "blocks a card")
    if "double rent" in tx:
        return "Double rent for you"
    if c.get("both_gain"):
        return "+3 Clout each"
    return ""

def effect_words(eff, act="", card=None, ch=0):
    if act in ("aim", "move", "rival") or str((card or {}).get("type")) in ("rival", "move"):
        aw = aim_words(card)
        if aw:
            return aw
    words = _plain_words(eff, act, card, ch)
    if act in ("shift", "study", "item", "promise", "milestone", "clutter", "aim"):
        return words
    top, low = special_words(card)
    parts = [x for x in words.split(", ") if x and x not in ("Read me", "read it") and not (x.startswith("-") and (top or low))]
    if top:
        parts = [top] + [x for x in parts if x.startswith("+") and x not in top][:1]
    if low and len(parts) < 2:
        parts.append(low)
    return ", ".join(parts[:2]) or words

def _plain_words(eff, act="", card=None, ch=0):
    """"+$240 +1Burn" is not a sentence to a twelve-year-old. The same facts in words, at most two parts."""
    card = card or {}
    e = str(eff or "").replace("!", "").strip()
    if e == "USE ITEM":
        return "Use it"
    m = re.match(r"^\+(\$[\d,]+) Full$", e)
    if m:
        return f"+{m.group(1)}, meter is full"
    m = re.match(r"^\+(\$[\d,]+) Track (\d)/2$", e)
    if m:
        return f"+{m.group(1)}, study step {m.group(2)} of 2"
    m = re.match(r"^(.*) \+Close$", e)
    if m:
        return f"Closer to {m.group(1)}"
    m = re.match(r"^Dream (\d+)/(\d+)$", e)
    if m:
        return f"Dream, step {m.group(1)} of {m.group(2)}"
    if e == "Shred Self":
        return "Clear it away"
    m = re.match(r"^-(\$[\d,]+) Shred$", e)
    if m:
        return f"Pay {m.group(1)}, it's gone"
    out = []
    for t in re.findall(r"[+-]\$[\d,]+|[+-]\d+ ?Burn|[+-]\d+ (?:Clout|Joy|Cred)\b|[+-]\d+h|Shred \d+", e):
        n = re.sub(r"[^\d]", "", t)
        if "Burn" in t:
            out.append(f"{n} Burnout")
        elif t.endswith("Cred"):
            out.append(t)
        elif re.match(r"^[+-]\d+h$", t):
            out.append(f"{t[0]}{n} hour" + ("" if n == "1" else "s"))
        elif t.startswith("Shred"):
            out.append(f"Clear {n} clutter")
        else:
            out.append(t)
    if out and all(t.startswith("-") for t in out):
        return ", ".join(out[:1] + ["read it"])          # only a price is known: the rest is on the big card
    if out:
        return ", ".join(out[:2])
    if e and e == e.upper() and not any(c.isdigit() for c in e):
        return "Read me"
    return e

def _why_words(reason, ch):
    r = str(reason or "")
    low = r.lower()
    if "already played" in low:
        return "done", "Played"
    if "before spending" in low:
        return "no", "Play it first in a week"
    if "studied" in low:
        return "no", "One class a week"
    m = re.search(r"\$[\d,]+", r)
    if low.startswith("opens in week") or re.match(r"needs \d+ (credentials|clout)", low):       # The Poach
        return "no", r.rstrip(".")
    if low.startswith("needs cash in hand"):
        return "no", "Needs cash"
    if "hour" in low:
        return "no", f"Needs {ch} hour{'' if ch == 1 else 's'}"
    if m:
        return "no", f"Needs {m.group(0)}"
    if "cash" in low or "money" in low:
        return "no", "Not enough cash"
    return "no", "Not now"

# from grindline_hand_card.py

ALIAS = {"shift_1": "st_standard", "shift_2": "st_standard", "shift_3": "st_standard", "shift_4": "st_standard", "shift_5": "st_standard",
         "study_1": "st_class", "study_2": "st_class", "hustle_1": "c_flip", "network_1": "c_coffee", "network_2": "c_alumni_mix",
         "rest_1": "c_bath", "rest_2": "c_park", "reckless_1": "c_secondjob", "reckless_2": "c_penny_tip"}

TYPE = {"shift": (234, 108, 48), "study": (120, 80, 220), "rest": (14, 140, 100), "hustle": (176, 98, 6), "network": (2, 112, 170),
        "reckless": (205, 26, 66), "perk": (12, 120, 110), "clutter": (110, 90, 116), "promise": (200, 34, 108), "rival": (200, 54, 40),
        "move": (79, 70, 229), "item": (5, 120, 88), "signature": (150, 98, 20), "milestone": (160, 108, 4)}
