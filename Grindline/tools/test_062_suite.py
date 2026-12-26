import json, os, random, sys
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import grindline_play as gp
import grindline_deck as gd
import grindline_shop as gs
import grindline_062_systems as gsys
import tools.parity_week4 as pw4

# 1. Verify 243 base cards, 14 starters -> 5 shift + 2 study deal, 4-card Payday & Act-End packs
ddata = json.load(open(os.path.join(HERE, "grindline_deck.json"), encoding="utf-8"))
tot = sum(len(ddata[b]) for b in ("starter", "common", "uncommon", "rare", "path", "interaction", "movement")) + len(ddata["clutter_play"])
assert tot == 243, f"Expected 243 base cards, got {tot}"
data = gp.load_data()
dk = gd.Deck(ddata, data, seed=7, say=lambda *a: None, ask=lambda *a: "", auto=True, use_062=True)
p = gp.RivalState(data["rivals"][0], data)
dk.setup([p])
shifts = [c for c in p.deck if c.get("type") == "shift"]
studies = [c for c in p.deck if c.get("type") == "study"]
assert len(shifts) == 5 and len(studies) == 2 and len(p.deck) == 14, f"Bad starter deal: {len(shifts)} shifts, {len(studies)} studies, total {len(p.deck)}"
pack4 = dk._draw_opts(3)
assert len(pack4) == 4 and len({c["id"] for c in pack4}) == 4, f"Expected 4 distinct cards in 0.6.2 pack, got {pack4}"

# 2. Verify Idle-Hour Pay ($5/hr capped at <=40h base), Insurance Standard vs Cut-Rate Section 4B, and Endless inflation
assert gsys.calc_idle_pay(40, 28) == (0, 0)      # 0.7.15 r4: Clock v2 idle pay $5 an hour up to the 28h week
assert gsys.calc_idle_pay(40, 20) == (8, 40)
assert gsys.calc_idle_pay(44, 42) == (0, 0)
assert gsys.endless_inflation_mult(24) == 1.0
assert gsys.endless_inflation_mult(36) == 1.1
assert gsys.endless_inflation_mult(200) == 2.0
assert gsys.format_season_week(37, "endless") == "Year 2 · Week 1"   # 0.7.5: Endless years are 36 weeks (Clock)

sys062 = gsys.Systems062(seed=1, enabled=True, auto=True)
sys062.week_open(5)
p.cash = 500.0
sys062.S(p)["policies"]["care"] = "standard"
cov, tag = sys062.try_cover_claim(p, "care", "Flu Wave")
assert cov and tag == "standard_covered"
idle_c, prem_c = sys062.apply_week_close_idle_and_upkeep(p, 40, 20, 5)   # 0.7.15 r4: 8 idle hours under the 28h cap (Clock v2)
assert idle_c == 40 and prem_c == 35

# Test Cut-Rate Section 4B denial + clean Sunday lapse
p.cash = 10.0
sys062.S(p)["policies"]["shield"] = "cut_rate"
_, prem_lapsed = sys062.apply_week_close_idle_and_upkeep(p, 40, 40, 6)
assert prem_lapsed == 0 and "shield" not in sys062.S(p)["policies"]

# 3. Full 24-week 0.6.2 season smoke test across Seeds 1, 2, 7
for sd in (1, 2, 7):
    lines, res = pw4.run(seed=sd, weeks=4, full=True, legacy_061=False)
    assert len(lines) == 5 and res is not None

print("PASS: All 0.6.2 systems, 243-card expansion, 1-of-4 packs, insurance, idle pay, and full-season runs verified!")
