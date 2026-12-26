#!/usr/bin/env python3
"""GRINDLINE 0.8.0 spec tests: Everyday Skills, Feats, and Career Abilities (GEM-675).

Sources:
  - Drops/GRINDLINE/design/GRL_skills-feats-abilities_numbers_GAN_v1.md (Gandor, wins where they differ)
  - Drops/GRINDLINE/design/GRL_skills-feats-abilities_GAMERZ_v1.md (Gamerz, GEM-666)

Runs headless without a window (no Ursina required). Prints plain-word PASS: / FAIL: lines
and exits 0 when all checks pass or 1 if any fail.

Usage (from unpacked GRINDLINE 0.8.0 game folder):
  python3 tools/test_080_skills_feats_abilities.py
  python3 test_080_skills_feats_abilities.py
"""
from __future__ import annotations

import copy
import json
import os
import random
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
CANDIDATE_ROOTS = [HERE, os.path.dirname(HERE)]
ROOT = HERE
for cand in CANDIDATE_ROOTS:
    if os.path.isfile(os.path.join(cand, "grindline_play.py")):
        ROOT = cand
        break
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

FAILS = []


def check(name, ok, detail=""):
    tag = "PASS" if ok else "FAIL"
    msg = f"{tag}: {name}" + (f" ({detail})" if detail and not ok else "")
    print(msg)
    if not ok:
        FAILS.append((name, detail))
    return bool(ok)


def _find_data_file():
    """Locate the 0.8.0 skills/feats/abilities data JSON without hard-coding one filename."""
    candidates = [
        "grindline_skills_feats.json",
        "grindline_skills080.json",
        "grindline_080_skills_feats.json",
        "grindline_skills.json",
    ]
    for fn in candidates:
        p = os.path.join(ROOT, fn)
        if os.path.isfile(p):
            return p
    return None


def _import_module():
    """Import the 0.8.0 skills/feats/abilities module if present."""
    for mod_name in (
        "grindline_skills080",
        "grindline_skills_feats",
        "grindline_skills",
        "grindline080",
    ):
        try:
            return __import__(mod_name)
        except ImportError:
            continue
    return None


def _load_spec_data():
    p = _find_data_file()
    if not p:
        return None, None
    with open(p, "r", encoding="utf-8") as fh:
        return json.load(fh), p


def _by_key_or_name(container, key_candidates, name_needle):
    """Find a skill/feat/ability entry in either a dict or a list by id or display name."""
    if isinstance(container, dict):
        for k in key_candidates:
            if k in container:
                return container[k]
        for k, v in container.items():
            nm = str((v.get("name") or v.get("title") or k) if isinstance(v, dict) else k).lower()
            if name_needle.lower() in nm or k.lower() in [c.lower() for c in key_candidates]:
                return v
    elif isinstance(container, list):
        for item in container:
            if not isinstance(item, dict):
                continue
            iid = str(item.get("id", "")).lower()
            nm = str(item.get("name") or item.get("title") or "").lower()
            if iid in [c.lower() for c in key_candidates] or name_needle.lower() in nm:
                return item
    return None


def _get_num(entry, keys, default=None):
    if not isinstance(entry, dict):
        return default
    for k in keys:
        if k in entry and entry[k] is not None:
            return entry[k]
    for sub in ("effect", "effects", "numbers", "values", "params", "rules"):
        if isinstance(entry.get(sub), dict):
            for k in keys:
                if k in entry[sub] and entry[sub][k] is not None:
                    return entry[sub][k]
    return default


# ===========================================================================
# 1. Every skill, feat, and career ability matches Gandor's signed numbers
# ===========================================================================
def test_01_data_counts_and_gandor_numbers():
    doc, path = _load_spec_data()
    if not check(
        "0.8.0 skills/feats/abilities data file exists",
        doc is not None,
        "Expected grindline_skills_feats.json (or grindline_skills080.json) in game root",
    ):
        return

    skills = doc.get("skills") or {}
    feats = doc.get("feats") or {}
    abilities = doc.get("abilities") or doc.get("career_abilities") or {}
    rules = doc.get("rules") or doc.get("caps") or doc.get("meta") or doc

    check("14 Everyday Skills in data file", len(skills) == 14, f"got {len(skills)}")
    check("32 Feats in data file", len(feats) == 32, f"got {len(feats)}")
    check("8 Career Abilities in data file", len(abilities) == 8, f"got {len(abilities)}")

    # Budget & caps from Gandor's page
    pts = _get_num(rules, ("skill_points", "starting_skill_points", "points"))
    max_rank = _get_num(rules, ("max_skill_rank", "max_rank", "rank_cap"))
    start_feats = _get_num(rules, ("starting_feats", "start_feats"))
    promo_feats = _get_num(rules, ("feats_per_promotion", "promo_feats"), 1)
    cap_h = _get_num(rules, ("weekly_hours_cap", "max_weekly_hours", "hours_cap", "cap_hours"))
    cap_cash = _get_num(rules, ("weekly_cash_cap", "max_weekly_cash", "cash_cap", "cap_cash"))
    food_floor = _get_num(rules, ("food_floor", "min_weekly_food", "weekly_food_floor"))

    check("Skill creation budget is 6 points, ranks 0 to 3", pts == 6 and max_rank == 3, f"pts={pts}, max_rank={max_rank}")
    check("Feats: 2 at start, 1 each promotion", start_feats == 2 and promo_feats == 1, f"start={start_feats}, promo={promo_feats}")
    check("Weekly caps in data: +1 hour and +$25", cap_h == 1 and cap_cash == 25, f"cap_h={cap_h}, cap_cash={cap_cash}")
    check("Weekly food floor is $15 from any mix", food_floor == 15, f"food_floor={food_floor}")

    # --- Skills: Gandor overrides + Gamerz approved defaults ---
    sk_expectations = [
        (("haggling",), "Haggling", ("haggle_bonus_per_rank", "bonus_per_rank", "haggle_bonus"), 2),
        (("small_talk",), "Small Talk", ("interview_bonus_per_rank", "interview_per_rank", "interview_bonus"), 1),
        (("handy",), "Handy", ("flaw_reduction_pct_per_rank", "flaw_cut_pct", "flaw_pct_per_rank"), 25),
        (("night_owl",), "Night Owl", ("free_ot_hours_per_rank", "ot_free_hours_per_rank", "ot_hours_per_rank"), 1),
        (("street_smarts",), "Street Smarts", ("trap_bonus_per_rank", "bonus_per_rank", "escape_bonus"), 2),
        (("book_smarts",), "Book Smarts", ("cred_bonus_per_rank", "extra_cred_per_rank", "cred_per_rank"), 1),
        (("budgeting",), "Budgeting", ("food_discount_per_rank", "food_cut_per_rank", "food_off_per_rank"), 5),
        (("market_sense",), "Market Sense", ("look_ahead_odds", "accuracy_out_of_10", "company_accuracy"), 7),
        (("people_reading",), "People Reading", ("dispute_bonus_per_rank", "rival_bonus_per_rank", "bonus_per_rank"), 2),
        (("self_care",), "Self-Care", ("joy_bonus_per_rank", "extra_joy_per_rank", "joy_per_rank"), 1),
        (("side_hustle",), "Side Hustle", ("cash_bonus_per_rank", "hustle_payday_cash", "cash_per_rank"), 10),
        (("fine_print",), "Fine Print", ("insurance_bonus_per_rank", "loophole_bonus_per_rank", "bonus_per_rank"), 1),
        (("commuter",), "Commuter", ("max_nudge", "nudge_rank_2", "max_nudge_squares"), 2),
        (("neighborly",), "Neighborly", ("joy_bonus_per_rank", "extra_joy_per_rank", "joy_per_rank"), 1),
    ]
    for keys, label, num_keys, want in sk_expectations:
        ent = _by_key_or_name(skills, keys, label)
        val = _get_num(ent, num_keys)
        if want == 25 and isinstance(val, float) and abs(val - 0.25) < 1e-6:
            val = 25
        if want == 7 and isinstance(val, float) and abs(val - 0.7) < 1e-6:
            val = 7
        check(f"Skill '{label}' matches Gandor/spec number ({want})", ent is not None and val == want, f"got {val!r} from {ent!r}")

    # Specific Gandor skill nuances
    night_owl = _by_key_or_name(skills, ("night_owl",), "Night Owl")
    no_cred_rank = _get_num(night_owl, ("night_study_cred_min_rank", "cred_at_rank", "night_study_rank_required"))
    check("Night Owl +1 Credential on Night Study is rank 3 only", no_cred_rank == 3, f"got {no_cred_rank!r}")

    handy = _by_key_or_name(skills, ("handy",), "Handy")
    handy_once = _get_num(handy, ("maint_discount_once", "maintenance_once_at_rank_1", "maint_hours_max_cut"))
    check("Handy maintenance -1h applies once at rank 1", handy_once in (True, 1), f"got {handy_once!r}")

    commuter = _by_key_or_name(skills, ("commuter",), "Commuter")
    after_roll_rank = _get_num(commuter, ("decide_after_roll_rank", "after_roll_at_rank", "rank_3_after_roll"))
    check("Commuter rank 3 lets player decide after seeing the roll", after_roll_rank in (3, True), f"got {after_roll_rank!r}")

    # --- Feats: Gandor's changed numbers + key approved numbers ---
    feat_expectations = [
        (("firm_handshake", "feat_01"), "Firm Handshake", ("interview_bonus", "bonus"), 3),
        (("quick_learner", "feat_02"), "Quick Learner", ("study_hours_discount", "hours_saved", "hours"), 1),
        (("early_bird", "feat_03"), "Early Bird", ("regular_hours_add", "bonus_hours", "hours"), 1),
        (("clean_inbox", "feat_04"), "Clean Inbox", ("every_n_weeks", "cooldown_weeks"), 2),
        (("second_wind", "feat_05"), "Second Wind", ("ot_hours_saved", "hours_saved", "hours"), 1),
        (("good_references", "feat_06"), "Good References", ("fail_pity_bonus", "next_try_bonus", "bonus"), 3),
        (("transferable_skills", "feat_07"), "Transferable Skills", ("pivot_exp_keep_pct", "exp_keep_pct"), 75),
        (("corner_office_eye", "feat_08"), "Corner Office Eye", ("clout_bonus", "extra_clout", "clout"), 2),
        (("coupon_clipper", "feat_09"), "Coupon Clipper", ("food_discount", "weekly_food_discount", "cash"), 10),
        (("regular_customer", "feat_11"), "Regular Customer", ("joy", "joy_bonus"), 1),
        (("dividend_watcher", "feat_12"), "Dividend Watcher", ("dividend_mult_add", "dividend_bonus_pct", "dividend_mult"), 0.25),
        (("lucky_ticket", "feat_13"), "Lucky Ticket", ("first_ticket_cost", "ticket_cost"), 5),
        (("rainy_day_jar", "feat_14"), "Rainy Day Jar", ("protected_cash", "cash_floor", "cash"), 200),
        (("landlords_touch", "feat_16"), "Landlord's Touch", ("rent_bonus_per_lot", "cash_per_lot", "per_lot"), 5),
        (("shortcut_runner", "feat_17"), "Shortcut Runner", ("hours_back", "bonus_hours", "hours"), 1),
        (("traffic_dodger", "feat_18"), "Traffic Dodger", ("gridlock_hours_saved", "hours_saved", "hours"), 2),
        (("bodega_regular", "feat_20"), "Bodega Regular", ("cooldown_weeks", "every_n_weeks"), 4),
        (("friendly_face", "feat_23"), "Friendly Face", ("cash", "bonus_cash"), 20),
        (("detour_proof", "feat_24"), "Detour Proof", ("detour_hours_saved", "hours_saved", "hours"), 2),
        (("meal_prepper", "feat_25"), "Meal Prepper", ("d6_min", "need", "threshold"), 4),
        (("deep_sleeper", "feat_26"), "Deep Sleeper", ("every_n_weeks", "cooldown_weeks"), 2),
        (("gym_buddy", "feat_27"), "Gym Buddy", ("joy", "extra_joy"), 2),
        (("promise_keeper", "feat_29"), "Promise Keeper", ("joy", "extra_joy"), 3),
        (("homebody", "feat_30"), "Homebody", ("joy", "extra_joy"), 2),
        (("fast_recovery", "feat_31"), "Fast Recovery", ("clinic_weeks", "reduced_weeks"), 1),
        (("silver_lining", "feat_32"), "Silver Lining", ("joy", "extra_joy"), 2),
    ]
    for keys, label, num_keys, want in feat_expectations:
        ent = _by_key_or_name(feats, keys, label)
        val = _get_num(ent, num_keys)
        if want == 75 and isinstance(val, float) and abs(val - 0.75) < 1e-6:
            val = 75
        if want == 0.25 and val in (25, 1.25):
            val = 0.25
        check(f"Feat '{label}' matches Gandor/spec number ({want})", ent is not None and val == want, f"got {val!r} from {ent!r}")

    # Verify Landlord's Touch weekly cap is $50 and counts toward cash cap
    lt = _by_key_or_name(feats, ("landlords_touch", "feat_16"), "Landlord's Touch")
    lt_cap = _get_num(lt, ("weekly_cap", "max_weekly_cash", "cap"), 50)
    check("Landlord's Touch capped at $25/wk", lt is not None and lt_cap == 25, f"got {lt_cap!r}")

    # Verify Dividend Watcher is NOT +$1 per share
    dw = _by_key_or_name(feats, ("dividend_watcher", "feat_12"), "Dividend Watcher")
    dw_flat = _get_num(dw, ("per_share_flat", "cash_per_share"))
    check("Dividend Watcher uses +25% (not +$1/share)", dw is not None and dw_flat is None, f"flat={dw_flat!r}")

    # --- Career Abilities (8) ---
    ab_expectations = [
        (("corporate", "pull_strings"), "Pull Strings", ("interview_bonus", "bonus"), 4),
        (("tech", "quick_script"), "Quick Script", ("hours_saved", "hours_discount", "hours"), 1),
        (("healthcare", "catch_your_breath"), "Catch Your Breath", ("joy", "joy_bonus"), 2),
        (("creator", "go_live"), "Go Live", ("low_cash", "cash_1_3"), 40),
        (("creator", "go_live"), "Go Live", ("high_cash", "cash_4_6"), 100),
        (("creator", "go_live"), "Go Live", ("high_clout", "clout_4_6"), 4),
        (("finance", "market_call"), "Market Call", ("companies_count", "tickers_count", "count"), 2),
        (("finance", "market_call"), "Market Call", ("look_ahead_odds", "accuracy_out_of_10"), 8),
        (("hospitality", "house_special"), "House Special", ("food_off", "food_mult", "food_discount_pct"), 25),
        (("entrepreneur", "flash_hustle"), "Flash Hustle", ("cash", "cash_gain"), 70),
    ]
    for keys, label, num_keys, want in ab_expectations:
        ent = _by_key_or_name(abilities, keys, label)
        val = _get_num(ent, num_keys)
        if want == 0.5 and val == 50:
            val = 0.5
        if want == 8 and isinstance(val, float) and abs(val - 0.8) < 1e-6:
            val = 8
        check(f"Ability '{label}' matches Gandor/spec number ({want})", ent is not None and val == want, f"got {val!r} from {ent!r}")

    # Finance Market Call must NOT promise a free trade (Finance already trades free)
    mc = _by_key_or_name(abilities, ("finance", "market_call"), "Market Call")
    free_trade = _get_num(mc, ("free_trade", "grants_free_trade"), False)
    check("Finance Market Call removes redundant free trade", mc is not None and not free_trade, f"free_trade={free_trade!r}")


# ===========================================================================
# 2. The two weekly caps (+2h and +$50), food floor ($15), and sheet display
# ===========================================================================
def test_02_weekly_caps_and_sheet_display():
    mod = _import_module()
    if not check(
        "0.8.0 skills/feats module is importable for cap checks",
        mod is not None,
        "Expected grindline_skills080 (or grindline_skills_feats) module in game root",
    ):
        return

    # Construct a fully stacked player build to test both caps
    import grindline_play as gp
    data = gp.load_data(os.path.join(ROOT, "grindline_data.json"))
    p = gp.RivalState(data["rivals"][0], data)
    p.human = True
    p.path_id = "tech"

    mgr_cls = (
        getattr(mod, "SkillsFeatsManager", None)
        or getattr(mod, "SkillsFeats080", None)
        or getattr(mod, "CharacterBuild", None)
    )
    if not check("Module exposes manager class", mgr_cls is not None, f"attrs={dir(mod)[:20]}"):
        return

    mgr = mgr_cls(enabled=True, legacy=False)

    # Assign stacked hours build: Early Bird (+1h), Quick Learner (+1h), Second Wind (+1h),
    # Shortcut Runner (+1h), Tech Quick Script (+2h) -> raw +6h, MUST cap at +2h/wk!
    setup_fn = getattr(mgr, "set_build", None) or getattr(mgr, "assign_build", None)
    if not check("Manager exposes set_build/assign_build", callable(setup_fn), "Missing build assignment helper"):
        return

    setup_fn(
        p,
        skills={"budgeting": 3, "side_hustle": 3},
        feats=[
            "early_bird",
            "quick_learner",
            "second_wind",
            "shortcut_runner",
            "traffic_dodger",
            "detour_proof",
            "coupon_clipper",
            "dividend_watcher",
            "landlords_touch",
        ],
    )

    # Hours cap check (+2h max)
    h_fn = getattr(mgr, "weekly_bonus_hours", None) or getattr(mgr, "claim_bonus_hours", None)
    if check("Manager exposes weekly_bonus_hours/claim_bonus_hours", callable(h_fn), "Missing hours-cap hook"):
        gained = 0
        for src, amt in (
            ("early_bird", 1),
            ("quick_learner", 1),
            ("second_wind", 1),
            ("shortcut_runner", 1),
            ("quick_script", 2),
        ):
            gained += int(h_fn(p, amt, source=src))
        check("Stacked hours from skills/feats/abilities cap at +1h/week", gained == 1, f"got +{gained}h")

        # Escaping Gridlock and Detours do NOT count toward the +2h cap
        gridlock_saved = int(h_fn(p, 2, source="traffic_dodger"))
        detour_saved = int(h_fn(p, 2, source="detour_proof"))
        check(
            "Traffic Dodger & Detour Proof bypass +2h cap (loss recovery only)",
            gridlock_saved == 2 and detour_saved == 2,
            f"gridlock={gridlock_saved}, detour={detour_saved}",
        )

    # Cash cap check (+$50 max across $ lines)
    c_fn = getattr(mgr, "weekly_bonus_cash", None) or getattr(mgr, "claim_bonus_cash", None)
    if check("Manager exposes weekly_bonus_cash/claim_bonus_cash", callable(c_fn), "Missing cash-cap hook"):
        cash_gained = 0
        for src, amt in (
            ("budgeting", 30),
            ("coupon_clipper", 15),
            ("side_hustle", 45),
            ("landlords_touch", 30),
            ("dividend_watcher", 20),
        ):
            cash_gained += int(c_fn(p, amt, source=src))
        check("Stacked $ lines cap at +$25/week", cash_gained == 25, f"got +${cash_gained}")

    # Food floor check: base $60 - Budgeting rank 3 ($30) - Coupon Clipper ($15) - House Special (half) >= $15
    food_fn = getattr(mgr, "weekly_food_cost", None)
    if check("Manager exposes weekly_food_cost", callable(food_fn), "Missing food-floor hook"):
        net_food = int(food_fn(p, base_food=60, house_special_active=True))
        check("Weekly food never drops below $15 from any mix", net_food >= 15, f"got ${net_food}")

    # Character sheet display & wasted feat grey-out
    sheet_fn = getattr(mgr, "character_sheet", None) or getattr(mgr, "sheet_view", None)
    if check("Manager exposes character_sheet/sheet_view", callable(sheet_fn), "Missing sheet view"):
        sheet = sheet_fn(p)
        blob = json.dumps(sheet)
        check("Character sheet displays +1 hour and +$25 weekly caps", ("+1 hour" in blob and "$25" in blob), blob[:200])
        check(
            "Cap line warns player when hours cap is full",
            "you have the extra hour already" in blob.lower(),
            "Expected Gandor's exact cap warning on sheet",
        )

    picker_fn = getattr(mgr, "feat_picker_options", None)
    if check("Manager exposes feat_picker_options", callable(picker_fn), "Missing feat picker options"):
        opts = picker_fn(p)
        wasted = [o for o in opts if o.get("id") in ("early_bird", "quick_learner", "second_wind", "shortcut_runner") and o.get("disabled")]
        check("Feat picker greys out hour-granting feats when at +2h cap", len(wasted) > 0, "No hour feat disabled at cap")


# ===========================================================================
# 3. Off means off: legacy parity & rivals get nothing in first build
# ===========================================================================
def test_03_off_means_off_and_rivals_unchanged():
    import grindline_play as gp
    mod = _import_module()
    if not check("Module importable for off-means-off check", mod is not None, "0.8.0 module not found"):
        return

    def _run_seed(seed, skills_on=False, legacy=False):
        data = gp.load_data(os.path.join(ROOT, "grindline_data.json"))
        layers = gp.parse_layers("all")
        gp.PLAY.update({"on": False, "auto": True, "week_events": {}, "week_events_by_week": {}})
        gp.apply_060_rules(data, on=not legacy)
        if hasattr(gp, "SKILLS"):
            gp.SKILLS = None if (not skills_on or legacy) else getattr(mod, "SkillsFeatsManager")(enabled=True, legacy=False)
        res = gp.run_season(data, layers, random.Random(seed))
        return res

    base_r = _run_seed(seed=42, skills_on=False, legacy=False)
    off_r = _run_seed(seed=42, skills_on=False, legacy=False)
    leg_r = _run_seed(seed=42, skills_on=True, legacy=True)
    leg_base = _run_seed(seed=42, skills_on=False, legacy=True)

    check("Off means off: identical seed produces identical season", base_r == off_r, "Season diverged when module OFF")
    check("Legacy flags (--legacy-053/--legacy-061) force module OFF identically", leg_r == leg_base, "Legacy parity drifted")

    # Rivals get nothing in the first build
    mgr_cls = getattr(mod, "SkillsFeatsManager", None) or getattr(mod, "SkillsFeats080", None)
    if mgr_cls is not None:
        mgr = mgr_cls(enabled=True, legacy=False)
        data = gp.load_data(os.path.join(ROOT, "grindline_data.json"))
        rival = gp.RivalState(data["rivals"][0], data)
        rival.human = False
        r_skills = getattr(mgr, "skills_of", lambda _p: {})(rival)
        r_feats = getattr(mgr, "feats_of", lambda _p: [])(rival)
        check("Rivals get no skills or feats in first build", not r_skills and not r_feats, f"skills={r_skills}, feats={r_feats}")


# ===========================================================================
# 4. Save and load mid-season + pre-0.8.0 save compatibility
# ===========================================================================
def test_04_save_and_load_midseason_and_old_save():
    mod = _import_module()
    if not check("Module importable for save/load checks", mod is not None, "0.8.0 module not found"):
        return

    mgr_cls = getattr(mod, "SkillsFeatsManager", None) or getattr(mod, "SkillsFeats080", None)
    if not check("Manager class available for save/load", mgr_cls is not None, "Missing manager class"):
        return

    import grindline_play as gp
    data = gp.load_data(os.path.join(ROOT, "grindline_data.json"))
    p = gp.RivalState(data["rivals"][0], data)
    p.human = True
    p.name = "You"

    mgr = mgr_cls(enabled=True, legacy=False)
    setup_fn = getattr(mgr, "set_build", None) or getattr(mgr, "assign_build", None)
    if callable(setup_fn):
        setup_fn(p, skills={"haggling": 2, "market_sense": 3, "night_owl": 1}, feats=["firm_handshake", "fast_recovery"])

    # Mark weekly ability used and mid-season state
    save_fn = getattr(mgr, "to_save_dict", None) or getattr(mgr, "save", None)
    load_fn = getattr(mgr, "from_save_dict", None) or getattr(mgr, "load", None)
    if not check("Manager exposes save/load serialization", callable(save_fn) and callable(load_fn), "Missing save/load hooks"):
        return

    blob = json.loads(json.dumps(save_fn()))
    mgr2 = mgr_cls(enabled=True, legacy=False)
    load_fn(mgr2, blob) if load_fn.__code__.co_argcount >= 2 and getattr(load_fn, "__self__", None) is None else mgr2.load(blob)
    blob2 = json.loads(json.dumps((getattr(mgr2, "to_save_dict", None) or getattr(mgr2, "save"))()))
    check("Mid-season save and load round-trip preserves exact state", blob == blob2, f"{blob} != {blob2}")

    # Pre-0.8.0 save (no skills/feats key at all)
    old_save = {
        "format": "grindline-save",
        "format_version": 2,
        "game_version": "0.7.16",
        "week": 12,
        "options": {"seed": 7, "mode": "standard_36", "dice": "system"},
        "answers": [],
        "extra": {},
    }
    mgr_old = mgr_cls(enabled=True, legacy=False)
    try:
        (getattr(mgr_old, "load", None) or getattr(mgr_old, "from_save_dict"))(old_save.get("extra", {}).get("skills_080"))
        old_ok = True
    except Exception as exc:
        old_ok = False
        check("Pre-0.8.0 save loads cleanly without crashing", False, str(exc))
    if old_ok:
        check("Pre-0.8.0 save loads cleanly with empty skills/feats", True)


# ===========================================================================
# 5. Own dice: every roll added by a skill, feat, or ability asks the player
# ===========================================================================
def test_05_own_dice_prompts_every_added_roll():
    mod = _import_module()
    if not check("Module importable for own-dice checks", mod is not None, "0.8.0 module not found"):
        return

    import grindline_play as gp
    data = gp.load_data(os.path.join(ROOT, "grindline_data.json"))
    p = gp.RivalState(data["rivals"][0], data)
    p.human = True
    p.name = "You"

    asked = []
    def fake_own_roll(sides, label="", *args, **kwargs):
        asked.append((int(sides), str(label)))
        return min(int(sides), 5)

    mgr_cls = getattr(mod, "SkillsFeatsManager", None) or getattr(mod, "SkillsFeats080", None)
    if not check("Manager class available for own-dice check", mgr_cls is not None, "Missing manager class"):
        return

    mgr = mgr_cls(enabled=True, legacy=False, dice="own", own_roll=fake_own_roll)

    # 1) Creator Go Live (1d6)
    go_live = getattr(mgr, "use_ability", None)
    if check("Manager exposes use_ability for Go Live own-dice check", callable(go_live), "Missing use_ability"):
        asked.clear()
        p.path_id = "creator"
        go_live(p, week=3, own_roll=fake_own_roll)
        check("Creator 'Go Live' asks player for 1d6 in own-dice mode", any(s == 6 for s, _ in asked), f"asked={asked}")

    # 2) Meal Prepper (Feat 25: 1d6, 4+ avoids Hangry)
    mp_fn = getattr(mgr, "check_meal_prepper", None)
    if check("Manager exposes check_meal_prepper", callable(mp_fn), "Missing Meal Prepper hook"):
        asked.clear()
        mp_fn(p, own_roll=fake_own_roll)
        check("Feat 'Meal Prepper' asks player for 1d6 in own-dice mode", any(s == 6 for s, _ in asked), f"asked={asked}")

    # 3) Thrift Eye (Feat 10: 1d6 Bargain reroll)
    te_fn = getattr(mgr, "reroll_bargain_flaw", None)
    if check("Manager exposes reroll_bargain_flaw", callable(te_fn), "Missing Thrift Eye hook"):
        asked.clear()
        te_fn(p, week=3, own_roll=fake_own_roll)
        check("Feat 'Thrift Eye' asks player for 1d6 reroll in own-dice mode", any(s == 6 for s, _ in asked), f"asked={asked}")

    # 4) Paperwork Pro (Feat 19: roll 2d20 keep higher at DMV/Audit)
    pp_fn = getattr(mgr, "roll_paperwork_pro", None)
    if check("Manager exposes roll_paperwork_pro", callable(pp_fn), "Missing Paperwork Pro hook"):
        asked.clear()
        pp_fn(p, own_roll=fake_own_roll)
        d20s = [s for s, _ in asked if s == 20]
        check("Feat 'Paperwork Pro' asks player for two d20 rolls in own-dice mode", len(d20s) == 2, f"asked={asked}")

    # 5) Market look_ahead purity (EX.look_ahead(ticker, 7) or (ticker, 8))
    look_fn = getattr(mgr, "look_ahead_market", None)
    if check("Manager exposes look_ahead_market (Market Sense / Market Call)", callable(look_fn), "Missing look_ahead hook"):
        a = look_fn("BECO", odds=7)
        b = look_fn("BECO", odds=7)
        check("Asking look_ahead twice returns the same answer without moving prices", a == b, f"{a!r} != {b!r}")


if __name__ == "__main__":
    print("=== GRINDLINE 0.8.0, numbers v2: Skills, Feats & Abilities Tests (GEM-675) ===")
    test_01_data_counts_and_gandor_numbers()
    test_02_weekly_caps_and_sheet_display()
    test_03_off_means_off_and_rivals_unchanged()
    test_04_save_and_load_midseason_and_old_save()
    test_05_own_dice_prompts_every_added_roll()
    if FAILS:
        print(f"\nFAILED ({len(FAILS)} checks failed):")
        for nm, det in FAILS:
            print(f"  - {nm}: {det}")
        sys.exit(1)
    print("\nALL GEM-675 CHECKS PASSED.")
    sys.exit(0)
