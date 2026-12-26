"""The rules library against the book's and the sims' numbers. Run: python -m unittest tests.test_rules  (from the folder above)."""
import os, random, re, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from phoenix import rules as R

SIMS = os.path.join(os.path.dirname(__file__), "sims")
def _read(p):
    with open(p, encoding="utf-8") as f: return f.read()

class CheckRound(unittest.TestCase):
    """Chapter 10: 'at DC 13 a round works at least at a cost 86% of the time and goes cleanly 54%; at DC 15, 74% and
    37%; at DC 17, 59% and 22%' for a crew at +6, +5, +4, +4. Exact, no dice."""
    CREW = [6, 5, 4, 4]
    def test_book_numbers_as_measured(self):
        # The book's figures come out ONLY if a natural 20 counts one success and 'cleanly' means 'all but one or better'.
        for dc, at_cost, clean in ((13, .862, .541), (15, .742, .370), (17, .589, .224)):
            o = R.round_odds(self.CREW, dc, nat20_counts_two=False)
            self.assertAlmostEqual(1 - o["turn"], at_cost, places=3)
            self.assertAlmostEqual(o["clean"] + o["works"], clean, places=3)
        self.assertAlmostEqual(R.round_odds(self.CREW, 19, nat20_counts_two=False)["turn"], .585, places=3)   # 'goes badly 59%'
    def test_as_written(self):
        # The rule as the book writes it (a natural 20 is two successes): these are what the game shows on the button.
        o = R.round_odds(self.CREW, 13)
        self.assertAlmostEqual(1 - o["turn"], .872, places=3); self.assertAlmostEqual(o["clean"], .248, places=3)
        self.assertAlmostEqual(sum(o.values()), 1.0, places=12)
    def test_outcome_counting(self):
        self.assertEqual([R.outcome_of(s, 4) for s in range(6)], ["turn", "turn", "cost", "works", "clean", "clean"])
        self.assertEqual(R.outcome_of(1, 2), "works"); self.assertEqual(R.outcome_of(0, 1), "turn")
    def test_round_roll(self):
        d = R.Dice(5); r = R.check_round(d, [("Nyx", "Stealth", 4), ("Marcus", "Investigation", 6), ("Jonah", "Persuasion", 3), ("Flavia", "Insight", 3)], 13)
        self.assertEqual(len(r["checks"]), 4); self.assertIn(r["outcome"], R.OUTCOMES)
        self.assertEqual(len(d.log), 4)                                    # every roll kept for the screen
        self.assertEqual(r["successes"], sum(c["successes"] for c in r["checks"]))
    def test_nat1_is_a_complication_not_a_miss(self):
        class One(R.Dice):
            def d20(self, adv=False, dis=False, what=""): self.log.append((what, [1], 1)); return 1, [1]
        c = R.check(One(), 15, 13)
        self.assertTrue(c["ok"]); self.assertTrue(c["complication"])
    def test_dc(self):
        self.assertEqual(R.round_dc(13, 3, "story"), 11); self.assertEqual(R.round_dc(15, 6, "master"), 18); self.assertEqual(R.round_dc(17, 10), 19)

class Breach(unittest.TestCase):
    def test_pool(self):
        self.assertEqual([R.new_character(k)["bp_max"] for k in R.ORDER], [2, 3, 2, 2])          # Appendix A
        self.assertEqual(R.bp_pool(3, "High", riftborn=True), 5)                                 # Darius
    def test_overdraw_cap_and_strain(self):
        c = R.new_character("flavia"); d = R.Dice(1)
        self.assertEqual(R.spend_bp(c, d, 3)["from_pool"], 3)
        r = R.spend_bp(c, d, 2); self.assertEqual(r["overdrawn"], 2)
        self.assertIsNotNone(R.spend_bp(c, d, 1)["refused"])                                      # cap = proficiency 2
        R.long_rest(c); self.assertEqual((c["bp"], c["overdrawn"]), (3, 0))
    def test_next_rise_line(self):
        self.assertEqual(R.next_rise_odds(0), (1, "next rise: 1 in 20")); self.assertEqual(R.next_rise_odds(4)[0], 5)
    def test_reproduces_strain_sim(self):
        """research/sim_phx_strain.py, row for row (same seeds, same draws): mutations in 10 adventures and 'none' %."""
        want = {}
        for line in _read(os.path.join(SIMS, "sim_phx_strain_out.txt")).splitlines():
            m = re.match(r"PB\+2 affinity (\w+)\s+plays (\w+)\s+mutations in 10 adventures\s+([\d.]+) \| none\s+(\d+)%", line)
            if m: want[(m.group(1), m.group(2))] = (float(m.group(3)), int(m.group(4)))
        for (aff, style) in (("Low", "careful"), ("High", "heavy"), ("Moderate", "normal")):
            N = 40000; tot = none = 0
            for s in range(N):
                m = career(s, 2, R.AFFINITY[aff], style)
                tot += m; none += (m == 0)
            self.assertEqual((round(tot / N, 2), round(100 * none / N)), want[(aff, style)], (aff, style))

def career(seed, pb, aff, style, adventures=10):
    """sim_phx_strain.py's career, played with the library's own rules (spend_bp, add_strain, long_rest)."""
    r = random.Random(seed); d = R.Dice(rng=r)
    ch = {"level": 3 if pb == 2 else 9, "bp_max": pb + aff, "bp": pb + aff, "strain": 0, "overdrawn": 0, "mutations": 0, "hp": 1, "hp_max": 1}
    for adv in range(adventures):
        for day in range(3):
            for scene in range(3):
                want = {"careful": 1, "normal": 2, "heavy": 4}[style] if scene < 2 else 0
                for _ in range(want):
                    if ch["bp"] > 0: R.spend_bp(ch, d, 1)
                    elif (style == "heavy" or (style == "normal" and r.random() < 0.3)) and R.can_overdraw(ch) > 0: R.spend_bp(ch, d, 1)
                if scene == 2 or r.random() < 0.25:
                    if r.randint(1, 20) + 2 + aff < 13: R.add_strain(ch, d, 1, "anomaly")
                if scene < 2: ch["bp"] = min(ch["bp_max"], ch["bp"] + (ch["bp_max"] + 1) // 2)
            R.long_rest(ch)
    return ch["mutations"]

class Fights(unittest.TestCase):
    def test_reproduces_iconics_sim(self):
        whole = R.Fight._whole                                      # 0.10.4: the printed counts are from before Gandor's rule of 12-23 12:10
        self.addCleanup(setattr, R.Fight, '_whole', whole)
        R.Fight._whole = lambda self, p, dm: False
        self._iconics_sim()

    def _iconics_sim(self):
        """research/sim_phx_adventure_iconics.py's first four runs, with the same seed (2125) and one shared RNG:
        every printed line the same, including the third build's 1.48% all four down."""
        out = _read(os.path.join(SIMS, "sim_phx_adventure_iconics_out.txt")).strip().split("\n\n")
        rng = random.Random(2125); d = R.Dice(rng=rng)
        f = R.foe
        P1 = [("P3 Riftnet Echoes", [f(2, "Echo")] * 3, (3, 13, 2, 6), None),
              ("P5 Breach-locked container", [f(4, "Warped operative")] + [f(0, "Enforcer")] * 2, (2, 13, 2, 6), "short"),
              ("P6 Riftstalker ambush", [f(2, "Riftstalker")] * 2 + [f(1, "Enforcer")], None, None),
              ("P7 Vault 42 gate", [f(3, "Riftveil construct")] * 2 + [f(1, "Guard")] * 2, None, "long"),
              ("P8a Relic guardians", [f(3, "Breach guardian")] * 2 + [f(2, "Breach guardian")], None, "short"),
              ("P8b Defense constructs", [f(0, "Construct")] * 4, None, None)]
        P3 = [("P3 Riftnet Echoes", [f(2, "Echo")] * 3, (3, 13, 2, 6), None),
              ("P5 Breach-locked container", [f(4, "Warped operative")] + [f(0, "Enforcer")] * 2, (2, 13, 2, 6), "short"),
              ("P6 Riftstalker ambush", [f(2, "Riftstalker")] * 2, None, None),
              ("P7 Vault 42 gate", [f(3, "Riftveil construct")] * 2 + [f(1, "Guard")], None, "long"),
              ("P8a Relic guardians", [f(3, "Breach guardian")] * 2 + [f(1, "Breach guardian")], None, "short"),
              ("P8b Defense constructs", [f(0, "Construct")] * 4, None, None)]
        runs = [("Iconic sheets, the printed adventure", P1),
                ("Iconic sheets, Part 6 escape failed (+1 enforcer)", [p if not p[0].startswith("P6") else (p[0], p[1] + [f(1, "Enforcer")], p[2], p[3]) for p in P1]),
                ("Iconic sheets, no rest on the spiral", [p if not p[0].startswith("P8a") else (p[0], p[1], p[2], None) for p in P1]),
                ("Third build (printed)", P3)]
        for i, (label, plan) in enumerate(runs):
            got = adventure_block(label, plan, d)
            self.assertEqual(got, out[i].strip(), label)
        self.assertIn("all four down somewhere: 1.48%", out[3])

def adventure_block(label, plan, d, N=20000):
    st = {}; tpk = 0
    for _ in range(N):
        crew = R.new_crew()
        for name, foes, haz, b in plan:
            if b == "short": R.crew_short_rest(crew, d, bp_back=False)
            if b == "long": R.crew_long_rest(crew)
            res = R.Fight(crew, foes, haz, d).run()
            s = st.setdefault(name, [0, 0, 0, 0, 0]); s[0] += 1; s[1] += res["rounds"]; s[2] += res["downs"]; s[3] += (res["downs"] > 0)
            s[4] += sum(p["hp"] for p in crew) / sum(p["hp_max"] for p in crew)
            if res["result"] == "lost": tpk += 1; break
            if not name.startswith("P8a"): R.after_fight(crew)
    lines = [f"== {label} (N={N}) == all four down somewhere: {100*tpk/N:.2f}%"]
    for n, s in st.items(): lines.append(f"{n:30s} rounds {s[1]/s[0]:4.1f}  someone down {100*s[3]/s[0]:5.1f}%  crew hp after {100*s[4]/s[0]:3.0f}%")
    return "\n".join(lines)

if __name__ == "__main__": unittest.main(verbosity=2)
