#!/usr/bin/env python3
"""0.7.2: title screen, welcome + difficulty, and character creation (pure Python, no Ursina needed)."""
import copy, json, os, sys
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import grindline_welcome072 as wf
import grindline_play as gp

data = gp.load_data(os.path.join(HERE, "grindline_data.json"))
deck = json.load(open(os.path.join(HERE, "grindline_deck.json"), encoding="utf-8"))
fails = []
def check(cond, msg):
    print(("PASS: " if cond else "FAIL: ") + msg)
    if not cond: fails.append(msg)

# 1. title screen loops through the field guide and can quit
f = wf.WelcomeFlow(data, deck, seed=7)
seq = iter(["guide", "back", "new"])
check(f.run_title(lambda m: next(seq)) == "new", "title -> field guide -> back -> Start New Game")
check(wf.WelcomeFlow(data, deck, seed=7).run_title(lambda m: "quit") == "quit", "title Quit")
t = wf.title_menu()
check([o["key"] for o in t["options"]] == ["new", "continue", "guide", "library", "help", "quit"] and t["options"][1]["disabled"],
      "title options, Continue dimmed until saving exists")

# 2. friendly welcome offers the three difficulties first
m = wf.welcome_difficulty_menu()
check([o["key"] for o in m["options"]] == ["story", "thick", "master"], "welcome offers story / thick / master")
check(f.run_difficulty(lambda m: "master") == "master", "difficulty pick sticks")

# 3. character creation with Back, rolls and dimmed gear
seen = []
answers = iter(["__ROLL__", "Avery Test", "4", "", "4", "1", "3", "", "3", "6", "3", "1", "5", "8", "1", "go"])
def ask(menu):
    seen.append(menu["id"]); return next(answers)
st = f.run_character(ask)
check(st["player_name"] == "Avery Test", "typed name kept after a roll")
check(st["path"] == "healthcare", "path pick (after Back from the offer step)")
check(len(st["rare_ids"]) == 2 and len(set(st["rare_ids"])) == 2, "exactly 2 distinct starting rares (Back undoes one)")
check(st["starter_gear_id"] in wf.LIVE_GEAR, "starter gear pick is a live item (0.7.4: all eight are live)")
check(st["token_id"] == "tok_plant" or st["token_id"].startswith("tok_"), "token chosen")
check(seen[-1] == "cc_receipt" and "cc_season" not in seen, "receipt last; season length is picked on the title screen in 0.7.4")
gm = f.step_menu(4)
dim = {o["gear_id"] for o in gm["options"] if o.get("gear_id") and o.get("disabled")}
check(dim == set(), "0.7.4: no starter gear is dimmed")

# 4. applying the choices to the human seat: own path copy, no shared-data mutation
class Seat: pass
def mk(path):
    me = Seat(); me.cash = 350.0; me.credentials = 0; me.standing = 4; me.bonus_joy = 0; me.tier = 1
    me.path = data["paths"][path]; me.deck = []; me.discard = []; me.hand = []; me.gear = {}
    return me
base_pay = list(data["paths"]["healthcare"]["shift_pay"]); base_h = list(data["paths"]["healthcare"]["shift_hours"])
f.wiz.state["job_offer_id"] = [o["id"] for o in f.wiz.offers_for_path("healthcare") if o.get("tier1_shift_hours_delta")][0]
me = mk("healthcare")
applied = wf.apply_to_human(me, f.wiz)
check(data["paths"]["healthcare"]["shift_pay"] == base_pay and data["paths"]["healthcare"]["shift_hours"] == base_h,
      "shared path data untouched (rivals on the same path keep their pay)")
check(me.path["shift_pay"][0] == base_pay[0] - 15 and me.path["shift_hours"][0] == base_h[0] - 1 and me.path["shift_pay"][1] == base_pay[1],
      "study-friendly offer: Tier-1 shifts -$15 and -1h on the seat's own copy only")
check(me.credentials == 5, "study-friendly offer: +5 Credentials")
cash_rares = [c for c in me.deck if (c.get("cc_rare_base_cash") or 0) > 0]   # Clock GEM-191: only positive cash scales
check(len([c for c in me.deck if c.get("cc_rare")]) == 2, "2 starting rares in the Week-1 deck")
for c in cash_rares:
    wf.rescale_starting_rares(me, 1); a1 = c["cash"]; wf.rescale_starting_rares(me, 8); a2 = c["cash"]; wf.rescale_starting_rares(me, 14); a3 = c["cash"]
    check((a1, a2, a3) == (round(c["cc_rare_base_cash"] * .5), round(c["cc_rare_base_cash"] * .75), c["cc_rare_base_cash"]),
          f"{c['name']}: cash scales 50% / 75% / 100% by act")

class Shop:
    def interview_bonus(self, p): return 0
class Deck:
    def hours_mod(self, p): return 0
    def norm(self, c): return c
f2 = wf.WelcomeFlow(data, deck, seed=3)
f2.wiz.state.update({"path": "corporate", "starter_gear_id": "sg_thrift_blazer"})
f2.wiz.state["job_offer_id"] = "jo_corp_b"
me2 = mk("corporate"); rival = mk("corporate"); sh = Shop(); dk = Deck()
wf.apply_to_human(me2, f2.wiz, deck_obj=dk); wf.wrap_interview_bonus(sh, me2)
check(me2.standing == 4 + 6 + 1, "visibility offer +6 and blazer +1 Standing")
check(sh.interview_bonus(me2) == 2 and sh.interview_bonus(rival) == 0, "blazer +1 and Tier-1 visibility +1 interview, human only")
me2.tier = 2
check(sh.interview_bonus(me2) == 1, "visibility interview bonus ends after Tier 1")
f3 = wf.WelcomeFlow(data, deck, seed=4); f3.wiz.state["starter_gear_id"] = "sg_travel_mug"
me3 = mk("corporate"); dk3 = Deck(); wf.apply_to_human(me3, f3.wiz, deck_obj=dk3)
check(dk3.hours_mod(me3) == 1 and dk3.hours_mod(rival) == 0, "travel flask +1 hour a week, human only")
f4 = wf.WelcomeFlow(data, deck, seed=4); f4.wiz.state["starter_gear_id"] = "sg_earbuds"
me4 = mk("corporate"); wf.apply_to_human(me4, f4.wiz)
check(me4.gear == {} and (me4.starter_gear_item or {}).get("id") == "sg_earbuds", "earbuds kept as starter gear (Joy each Sunday via grindline_gear074), never a sellable shop item")

print("ALL 0.7.2 WELCOME TESTS PASSED!" if not fails else f"{len(fails)} FAILED")
sys.exit(1 if fails else 0)
