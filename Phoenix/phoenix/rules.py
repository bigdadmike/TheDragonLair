"""Children of the Rift: the rules library for the game (P-1, Chapter 15 "Secrets of the Underveil").

Every number here is from the book (story/*.md), Gandor's RULINGS-P1, or a sim in research/ (named at each place).
No pygame, no screen: the game calls these and shows what they return. Every roll comes back WITH its dice, so the
screen can show every roll (lesson 9), and every risk has an odds function, so a button can say its odds first.

  dice        Dice(seed): d(n, s), d20(adv/dis); every call is logged in dice.log
  checks      check(), check_round(), round_odds()                 Chapter 10, "The check round"
  difficulty  DIFFICULTY: story / thick / master                    Chapter 10, "Difficulty"
  breach      bp_pool(), spend_bp(), add_strain(), next_rise_odds(), long_rest(), short_rest()   RULINGS-P1 s1
  foes        foe(rank, name, difficulty)                           our encounter table (SSGMS 5.1)
  crew        ICONICS (Appendix A), new_crew()
  fight       Fight(crew, foes, hazard, dice): round() / run()      the iconics' fight, as research/sim_phx_adventure_iconics.py
"""
import math, random
from fractions import Fraction

from . import flaws, gifts, grow, moves, paths

# ---------------------------------------------------------------------------- dice
class YourRoll(Exception):
    """The player rolls their own, and this one is not typed yet (GEM-703). who, skill, bonus; dc or against; which and of: 1 of 2 with advantage."""
    def __init__(self, **ask):
        Exception.__init__(self, "%(who)s, %(skill)s" % ask)
        self.ask = ask

class Hand:
    """What the player has typed for one choice, in order. The choice is played on a copy of the game; when a die is missing it stops there
    (YourRoll), the player rolls, and it is played again from its start with one die more. said: the rolls so far, for the screen."""
    def __init__(self, typed=()):
        self.typed, self.i, self.said = list(typed), 0, []
        self.round = None                                           # (how many of this check round's dice have fallen, how many it has)
    def take(self, **ask):
        n = self.round
        if n and n[0] < n[1]: ask["die"], ask["dice"] = n[0] + 1, n[1]; self.round = (n[0] + 1, n[1])
        if self.i >= len(self.typed): raise YourRoll(**ask)
        self.i += 1
        return self.typed[self.i - 1]

class Dice:
    """Seeded dice. Same seed, same game. Each roll is kept in .log as (what, rolls, total) for the screen."""
    def __init__(self, seed=None, rng=None):
        self.r = rng if rng is not None else random.Random(seed)
        self.log = []
        self.hand = None                                            # a Hand while the player rolls their own
    def randint(self, a, b): return self.r.randint(a, b)
    def random(self): return self.r.random()
    def choice(self, seq): return self.r.choice(seq)
    def uniform(self, a, b): return self.r.uniform(a, b)
    def d(self, n, s, what=""):
        rolls = [self.r.randint(1, s) for _ in range(n)]
        self.log.append((what or "%dd%d" % (n, s), rolls, sum(rolls)))
        return sum(rolls)
    def d20(self, adv=False, dis=False, what="d20"):
        """Returns (kept, rolls). Advantage and disadvantage together cancel (SRD)."""
        if adv and dis: adv = dis = False
        rolls = [self.r.randint(1, 20)]
        if adv or dis: rolls.append(self.r.randint(1, 20))
        kept = max(rolls) if adv else min(rolls) if dis else rolls[0]
        self.log.append((what, rolls, kept))
        return kept, rolls

    def mine(self, adv=False, dis=False, what="d20", **ask):
        """A d20 of the crew's: the player's own when they roll, or d20()."""
        if self.hand is None: return self.d20(adv, dis, what=what)
        if adv and dis: adv = dis = False
        n = 2 if adv or dis else 1
        rolls = [self.hand.take(which=k + 1, of=n, keep="better" if adv else "worse" if dis else "", **ask) for k in range(n)]
        kept = max(rolls) if adv else min(rolls)
        self.log.append((what, rolls, kept))
        return kept, rolls
    def round_of(self, n):
        """A check round of n dice begins: the screen can say which of them this is."""
        if self.hand is not None: self.hand.round = (0, n) if n > 1 else None
    def say(self, line):
        """A roll the player should see before the next one is asked for."""
        if self.hand is not None: self.hand.said.append(line)

def mod(score): return (score - 10) // 2
def prof(level): return 2 + (level - 1) // 4

# ---------------------------------------------------------------------------- difficulty (Chapter 10)
DIFFICULTY = {
    "story":  {"label": "Story-heavy",         "dc": -2, "rank": -1, "to_hit": 0, "hp": 1.0, "hazard": 0.5, "zero_hp": "down until the fight ends, then up at 1"},
    "thick":  {"label": "In the thick of it",  "dc":  0, "rank":  0, "to_hit": 0, "hp": 1.0, "hazard": 1.0, "zero_hp": "death saves (SRD)"},
    "master": {"label": "Master",              "dc":  2, "rank":  0, "to_hit": 1, "hp": 1.1, "hazard": 1.5, "zero_hp": "death saves; a failed death save also adds 1 Strain"},
}
DC_BY_SCENE = {"routine": 10, "obstacle": 13, "hard": 15, "very hard": 17, "legendary": 20}   # levels 1-4

def round_dc(base, level=3, difficulty="thick"):
    """The DC a check round is rolled at: the scene's DC, +1 at levels 5-8, +2 at 9-10, then the difficulty's shift."""
    return base + (0 if level <= 4 else 1 if level <= 8 else 2) + DIFFICULTY[difficulty]["dc"]

# ---------------------------------------------------------------------------- checks
class Bonus(int):
    """0.9.6: a skill's bonus that also knows whether a gift or a mark of the breach has it rolled twice (lean 1 or -1, and why)."""
    lean, why, prog = 0, "", None

def net(adv, dis, bonus=0):
    """1 with advantage, -1 at disadvantage, 0 with neither or with both: what the scene says and what the breach has left on them, together."""
    n = getattr(bonus, "lean", 0)
    return int(bool(adv or n > 0)) - int(bool(dis or n < 0))

def two(r):
    """' (disadvantage, the look of them: 4 and 12)', where a check was rolled twice for a gift or a mark; else nothing."""
    b = r["bonus"]
    if len(r["rolls"]) < 2 or not getattr(b, "lean", 0): return ""
    return " (%s, %s: %d and %d)" % ("advantage" if b.lean > 0 else "disadvantage", b.why, r["rolls"][0], r["rolls"][1])

def check(dice, bonus, dc, adv=False, dis=False, who="", skill="", secret=False, why=""):
    """One check. why: what hangs on it, for the player who rolls it. secret: the game rolls it even when the player rolls their own. A natural 1 is a complication even on a success (it is NOT an automatic miss: Chapter 10)."""
    way = net(adv, dis, bonus)
    adv, dis = way > 0, way < 0
    if getattr(bonus, "lean", 0) == way and way and not why.endswith(bonus.why): why = (why + ". " if why else "") + "%s: %s" % ("Advantage" if way > 0 else "Disadvantage", bonus.why)
    own = getattr(dice, "hand", None) is not None and not secret
    kept, rolls = dice.mine(adv, dis, what="%s %s" % (who, skill), who=who, skill=skill, bonus=bonus, dc=dc, why=why) if own else dice.d20(adv, dis, what="%s %s" % (who, skill))
    total = kept + bonus
    ok = total >= dc
    if own: dice.say("%s, %s: %s %+d = %d vs DC %d. %s" % (who, skill, " and ".join(str(x) for x in rolls), bonus, total, dc, "SUCCESS" if ok else "FAILED"))
    return {"who": who, "skill": skill, "rolls": rolls, "d20": kept, "bonus": bonus, "total": total, "dc": dc, "ok": ok,
            "nat20": kept == 20, "nat1": kept == 1, "successes": (2 if kept == 20 else 1) if ok else 0,
            "complication": kept == 1}

OUTCOMES = {
    "clean": "Clean. The approach works and buys something extra.",
    "works": "It works. The one who missed makes a complication that pays off later.",
    "cost":  "It works at a cost: Strain, a lost item, a faction notices, the clock ticks.",
    "turn":  "It does not work the way you meant. A turn: a fight, a chase, a worse way in. Never a dead end.",
}

def outcome_of(successes, n):
    """Chapter 10's count: All / all but one / half / fewer than half. One character alone is an ordinary check,
    not a round (Chapter 10): it succeeds or it does not."""
    if successes >= n: return "clean"
    if n == 1: return "turn"
    if successes >= n - 1: return "works"
    if successes * 2 >= n: return "cost"
    return "turn"

def for_what(why):
    """' (get past the chair without the chair knowing)', after the skill, where the round has a word for it (0.9.6: only who rolled their own dice ever read it)."""
    return " (%s)" % why if why else ""

def check_round(dice, checks, dc):
    """checks: list of (who, skill, bonus) or (who, skill, bonus, adv). One check each; a natural 20 counts two."""
    dice.round_of(sum(2 if len(c) > 3 and c[3] else 1 for c in checks))
    res = [check(dice, c[2], dc, adv=(len(c) > 3 and c[3]), who=c[0], skill=c[1]) for c in checks]
    s = sum(x["successes"] for x in res)
    o = outcome_of(s, len(res))
    return {"dc": dc, "checks": res, "successes": s, "of": len(res), "outcome": o, "text": OUTCOMES[o],
            "complications": [x["who"] for x in res if x["complication"] or (o == "works" and not x["ok"])]}

def face_odds(r, way=0):
    """The chance that a d20 shows r, rolled once, with advantage (1) or at disadvantage (-1)."""
    return Fraction(1, 20) if not way else Fraction(2 * r - 1, 400) if way > 0 else Fraction(41 - 2 * r, 400)

def chance(bonus, dc, adv=False, dis=False):
    """The chance of one check, with what the breach has left on whoever rolls it."""
    p, way = max(0, min(20, 21 - (dc - bonus))) / 20.0, net(adv, dis, bonus)
    return 1 - (1 - p) ** 2 if way > 0 else p * p if way < 0 else p

def round_odds(bonuses, dc, nat20_counts_two=True):
    """Exact chance of each outcome (no dice rolled): for the button that says the odds first.
    Returns {"clean": p, "works": p, "cost": p, "turn": p} (each a float, summing to 1)."""
    dist = {0: Fraction(1)}
    for b in bonuses:
        nd, way = {}, net(0, 0, b)
        for r in range(1, 21):
            ok = r + b >= dc
            s = (2 if (r == 20 and nat20_counts_two) else 1) if ok else 0
            q = face_odds(r, way)
            for k, p in dist.items(): nd[k + s] = nd.get(k + s, 0) + p * q
        dist = nd
    n = len(bonuses); out = {k: Fraction(0) for k in OUTCOMES}
    for k, p in dist.items(): out[outcome_of(k, n)] += p
    return {k: float(v) for k, v in out.items()}

# ---------------------------------------------------------------------------- the breach (RULINGS-P1 s1)
AFFINITY = {"Low": 0, "Moderate": 1, "High": 2}

KNOWN = 6            # Gandor 12-23 04:05, what High affinity costs: the breach knows you. When it breaks into a fight they take one die more than the others
                     # (3d6 where the others take 2d6), at the same DC 13. This is the size of that die; 0 is off. (0.9.6 had DC 15 in its place: 30.0 against 29.8 in 100, nothing.)
                     # 4,000 fights a line, one High hero against none, the breach every other round: somebody down 1.8 to 2.6 in 100 more often; every third round .6 to .9.

def bp_pool(level, affinity, riftborn=False):
    """Breach Points: proficiency + affinity (Low 0, Moderate 1, High 2); a Riftborn has 1 more (Appendix A, Darius)."""
    return prof(level) + AFFINITY[affinity] + (1 if riftborn else 0)

def next_rise_odds(strain):
    """The sheet's line 'next rise: N in 20': the chance the NEXT point of Strain brings a mutation (d20 <= Strain after it)."""
    n = min(20, strain + 1)
    return n, "next rise: %d in 20" % n

NEAR = []                                                               # 0.10.0: whoever is beside them: the crew. city.act and game say who


def add_strain(ch, dice, n=1, why=""):
    """Strain rises n times; each rise rolls a d20 in sight: on Strain or less, a mutation and Strain goes to 0.
    RIFT-18 (SQ1 Whose Lights, Ruvim's stabilizer coil): one use, the holder's mutation die counts one band lower (2 Strain).
    Returns a list of {strain, roll, mutated} for the screen."""
    out = []
    for _ in range(n):
        if paths.seven(ch, "Null-Tech") and paths.ready(ch, "hardened"):   # 0.10.0: once a day it does not take
            paths.spend(ch, "hardened"); out.append({"strain": ch["strain"], "roll": 0, "mutated": False, "hardened": True}); continue
        ch["strain"] += 1
        roll = dice.d(1, 20, what="mutation die (%s)" % (why or "strain"))
        by = next((h for h in NEAR if paths.on(h, "Purifier", 6) and h.get("hp", 1) > 0), None) if roll <= ch["strain"] - (2 if ch.get("coil") else 0) else None
        first, roll = roll, dice.d(1, 20, what="mutation die, again (%s)" % by["name"]) if by else roll
        used_coil = bool(ch.pop("coil", None))
        eff = max(0, ch["strain"] - 2) if used_coil else ch["strain"]
        hit = roll <= eff
        row = {"strain": ch["strain"], "roll": roll, "mutated": hit}
        if by: row["first"], row["by"] = first, by["name"]
        if used_coil:
            row["coil_used"] = True
            row["coil_eff"] = eff
        out.append(row)
        if hit:
            ch["mutations"] = ch.get("mutations", 0) + 1
            ch["strain"] = 0
            out[-1].update(_mutation(ch, dice))                     # RIFT-28 (Shakespeare 12:20, 11): name what she has now
    return out


def mut_said(name, x):
    """The line of the mutation die. 0.10.0 (by hand): a Null-Tech's Hardened rolls none, and it read "d20 0 vs Strain 0"."""
    if x.get("hardened"):
        return "%s does not take it. (Hardened, once a day: Strain %d, still)" % (name, x["strain"])
    return "[ROLL] %s, the mutation die: d20 %d vs Strain %d. %s%s" % (name, x["roll"], x["strain"], mut_text(x) if x["mutated"] else "Nothing yet.", coil_note(x))


def coil_note(x):
    """RIFT-18: extra note on a mutation-die line when Ruvim's stabilizer coil held once."""
    if x.get("by"):
        return " (It was a %d. %s asks it again, and the second one counts.)" % (x["first"], x["by"])
    if not x.get("coil_used"):
        return ""
    return " (Ruvim's stabilizer coil holds, once: Strain %d counts as %d, and the coil burns through.)" % (x["strain"], x["coil_eff"])


_MUT = None


def _mutation(ch, dice):
    """RIFT-28: one gift and one mark from data/mutations.json, rolled as the prelude rolls them (game.mutate: d6 each, a held
    mark rolled again, a held gift rolled again unless Enhanced). Kept on ch['mutation_list'] by Name."""
    global _MUT
    if _MUT is None:
        import json, os
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "mutations.json"), encoding="utf-8") as f:
            _MUT = json.load(f)
    held = ch.setdefault("mutation_list", [])
    names = {x if isinstance(x, str) else x.get("Gift") for x in held} | {x.get("Mark") for x in held if isinstance(x, dict)}
    for _ in range(20):
        g = _MUT["Gifts"][dice.d(1, 6, what="mutation, the gift") - 1]
        if g["Id"] == "enhanced" or g["Name"] not in names:
            break
    for _ in range(20):
        k = _MUT["Marks"][dice.d(1, 6, what="mutation, the mark") - 1]
        if k["Name"] not in names:
            break
    held.append({"Gift": g["Name"], "GiftRule": g["Rule"], "Mark": k["Name"], "MarkRule": k.get("Rule", ""), "New": True})      # 0.9.6: city.act puts it on the sheet (gifts.py)
    return {"gift": g["Name"], "gift_rule": g["Rule"], "mark": k["Name"], "mark_rule": k.get("Rule", "")}


def another_mark(ch, m, dice):
    """0.9.6, the table's Story rule: a second mark beside the one just rolled; the player keeps one. None when there is no other left to roll."""
    names = {x.get("Mark") for x in gifts.held(ch)}
    left = [k for k in _MUT["Marks"] if k["Name"] not in names]
    if not left: return None
    k = left[dice.d(1, len(left), what="mutation, the other mark") - 1]
    other = {"Mark": k["Name"], "MarkRule": k.get("Rule", "")}
    m["Marks2"] = [{"Mark": m["Mark"], "MarkRule": m["MarkRule"]}, other]
    return other


def mut_text(x):
    """RIFT-28: the screen's words for a mutation die that hit. 0.9.6: what each does, in the words of the plate, and not the table's."""
    low = lambda s: s[:1].lower() + s[1:]
    if not x.get("gift"):
        return "A MUTATION."
    return "A MUTATION. The gift, %s. %s The mark, %s. %s" % (low(x["gift"]), gifts.says(x["gift"], x["gift_rule"]), low(x["mark"]), gifts.says(x["mark"], x["mark_rule"]))

def can_overdraw(ch):
    """How many BP past the pool may still be spent before the next long rest (at most your proficiency)."""
    return max(0, prof(ch["level"]) - ch.get("overdrawn", 0))

def spend_bp(ch, dice, n=1, why=""):
    """Spend n Breach Points. Past the pool is overdraw: 1 Strain a point, at most proficiency between long rests.
    Returns {"spent", "from_pool", "overdrawn", "strain": [...], "refused"}; nothing is spent if it cannot all be."""
    from_pool = min(n, ch["bp"]); over = n - from_pool
    if over > can_overdraw(ch):
        return {"spent": 0, "from_pool": 0, "overdrawn": 0, "strain": [], "refused": "only %d more past your pool before a long rest" % can_overdraw(ch)}
    ch["bp"] -= from_pool
    ch["overdrawn"] = ch.get("overdrawn", 0) + over
    kept = 0
    if over and ch["overdrawn"] == over and grow.has(ch, "Breach Affinity"): kept = 1      # 0.10.0: the first of a day
    if over > kept and paths.on(ch, "Corruption Embodied"):               # 0.10.0: a d20 before the Strain, and on 11 or more there is none. 0.10.2: for the rest of them too
        kept += sum(dice.d(1, 20, what="Corruption Embodied") >= 11 for _ in range(over - kept))
    rises = add_strain(ch, dice, over - kept, why=why or "overdraw") if over > kept else []
    return {"spent": n, "from_pool": from_pool, "overdrawn": over, "strain": rises, "refused": None, "kept": kept}

def short_rest(ch, hit_dice=2, dice=None):
    """Half the BP pool back (rounded up), up to the pool; hit dice spent at their average (as the sims do) or rolled."""
    pool = ch["bp_max"]
    ch["bp"] = min(pool, ch["bp"] + (pool + 1) // 2)
    n = min(hit_dice, ch.get("hd", 0)); ch["hd"] = ch.get("hd", 0) - n
    heal = n * ch["hdie"] if dice is None else sum(dice.d(1, ch["hdie_sides"], what="hit die") + mod(ch["con"]) for _ in range(n))
    ch["hp"] = min(ch["hp_max"], max(ch["hp"], 0) + heal)
    return {"bp": ch["bp"], "hp": ch["hp"], "hit_dice_spent": n}

def long_rest(ch, medic_purge=False):
    """All BP back, overdraw count cleared; 2 Strain off (a Breach Medic's Purge takes 1 more); hit points and hit dice full."""
    ch["bp"] = ch["bp_max"]; ch["overdrawn"] = 0
    ch["strain"] = max(0, ch["strain"] - 2 - (1 if medic_purge else 0))
    ch["hp"] = ch["hp_max"]; ch["hd"] = ch["level"]
    for k, v in ch.get("per_long_rest", {}).items(): ch[k] = v
    for k in ("fields_left", "purges_left", "runs", "bled"): ch.pop(k, None)
    paths.rested(ch, True)
    if "charges" in ch: ch["charges"] += paths.extra_rites(ch)
    return {"bp": ch["bp"], "strain": ch["strain"]}

# ---------------------------------------------------------------------------- the dive (Gandor's ruling 12-08 15:41)
def integrity_max(hp_max, prof_bonus=2, net_native=False):
    """Integrity is its own pool, FULL at the start of every dive: your hit point maximum (a Net-Native adds their
    proficiency bonus). Body hit points do not carry in; Integrity damage does not hurt the body.
    (Chapter 8's 'half HP + INT' is withdrawn.)"""
    return hp_max + (prof_bonus if net_native else 0)

def dumped_feedback(d6):
    """At 0 Integrity: dumped from the dive; psychic feedback of 1d6 to the body, and 1 Strain (Chapter 8)."""
    return d6()

def side_initiative(d20, crew_bonus=2, foe_bonus=2):
    """Who acts first, as Gandor measured it (sim_phx_p1_part3.py 'init': each side d20+2, an even chance).
    A tie is rolled again. Returns (crew_first, [(crew_roll, foe_roll), ...]) so the screen can show every roll.
    A round of ALL means the crew acts first AND has a surprise round: the caller does not roll this at all."""
    rolls = []
    while True:
        c, f = d20() + crew_bonus, d20() + foe_bonus
        rolls.append((c, f))
        if c != f: return c > f, rolls

# ---------------------------------------------------------------------------- foes (our encounter table, SSGMS review 5.1)
CONSTRUCTS = ("Riftveil construct", "Breach guardian", "Construct", "Echo",
              "a warden of Deep 43", "the stair's warden", "the stair's last guard", "the lesser one on its left", "the lesser one on its right")      # 0.10.0 (by
                                    # hand): "Shock Code has advantage on them", said the page, and it had not. No fight in the three cities was with anything built

def foe(rank, name, difficulty="thick"):
    """A foe by rank: HP 6+11r (r0: 5), AC 12+r//3, attack 3+r//2 (+1 from r4), damage round(3+2.5r) (r0: 3), save +r//2+1.
    Difficulty: story is one rank lower; master is +1 to hit and +10% hit points (Chapter 10)."""
    D = DIFFICULTY[difficulty]; r = max(0, rank + D["rank"])
    f = {"n": name, "rank": r, "hp": 5 if r == 0 else 6 + 11 * r, "ac": 12 + r // 3,
         "atk": 3 + r // 2 + (1 if r >= 4 else 0) + D["to_hit"], "dmg": 3 if r == 0 else _half_up(3 + 2.5 * r),
         "sv": r // 2 + 1, "construct": name in CONSTRUCTS}
    if D["hp"] != 1.0: f["hp"] = round(f["hp"] * D["hp"])
    f["hp_max"] = f["hp"]
    return f

def _half_up(x):
    """The book's rank table is canon (Gandor 15:41): Python's round(), halves to EVEN, so rank 3 deals 10 and rank 7
    deals 20. The DM Shield's Math.round gives 11 and 21; that is the Shield's, not this game's."""
    return round(x)

def breach_hazard_mercy(p, dm, difficulty="thick"):
    """0.10.5 (Gandor 12-23 13:06 PT): below Master, a single breach hazard cannot drop a full-HP hero straight to 0."""
    if str(difficulty or "thick").strip().lower() == "master":
        return dm
    cur = int(p.get("hp", p.get("Hp", 0)))
    cap = int(p.get("hp_max", p.get("MaxHp", cur)))
    tmp = max(0, int(p.get("temp", 0)))
    if cur >= cap and cur > 1 and int(dm) >= cur + tmp:
        return cur + tmp - 1
    return dm


def scale_hazard_damage(raw_roll, difficulty="thick"):
    """GM_Ruling_GEM-49 s1.1: scale rolled hazard damage by DIFFICULTY[difficulty]['hazard'] (0.5x story, 1.0x thick, 1.5x master)
    so 1d6 (avg 3.5 -> 5.33) and 1d8 (avg 4.5 -> 6.75 exact) hit true 1.5x on master instead of tripling to 3d6/3d8."""
    k = DIFFICULTY.get(difficulty, DIFFICULTY["thick"])["hazard"]
    if k == 1.0:
        return int(raw_roll)
    return max(1, int(round(raw_roll * k)))


def scale_hazard(h, difficulty="thick"):
    """Scale either a rolled damage total (int/float) or a hazard tuple (every n rounds, save DC, dice, sides) by difficulty.
    GM_Ruling_GEM-49 s1.1: never hardcodes 3 dice on 1d6/1d8."""
    if h is None or h == () or h == []:
        return None
    if isinstance(h, (int, float)):
        return scale_hazard_damage(h, difficulty)
    k = DIFFICULTY.get(difficulty, DIFFICULTY["thick"])["hazard"]
    if k == 1.0:
        return h
    n, s = int(h[2]), int(h[3])
    if k == 0.5:
        if n >= 2:
            return (h[0], h[1], max(1, n // 2), s)
        return (h[0], h[1], 1, max(2, s // 2))
    if k == 1.5:
        if n >= 2:
            return (h[0], h[1], max(1, int(round(n * 1.5))), s)
        return (h[0], h[1], 1, max(2, int(round(s * 1.5))))
    return h

# ---------------------------------------------------------------------------- the crew (Appendix A, level 3)
ICONICS = {
    "marcus": {"name": "Marcus Antonius", "cls": "Vaultbreaker", "level": 3, "hp_max": 24, "ac": 14, "affinity": "Low",
               "str": 8, "dex": 17, "con": 14, "int": 14, "wis": 12, "cha": 10, "dex_save": 5, "hdie": 7, "hdie_sides": 8,
               "skills": {"Investigation": 6, "Perception": 3, "Stealth": 5, "Vaultlore": 4, "Tech": 4, "thieves' tools": 7},
               "attack": {"name": "Rapier", "bonus": 5, "dice": (1, 8), "plus": 3, "exploit": (2, 6), "exploit_chance": .7}},
    "flavia": {"name": "Flavia Orsini", "cls": "Riftblade", "level": 3, "hp_max": 28, "ac": 14, "affinity": "Moderate",
               "str": 17, "dex": 14, "con": 14, "int": 8, "wis": 13, "cha": 10, "dex_save": 4, "hdie": 8, "hdie_sides": 10,
               "skills": {"Acrobatics": 4, "Insight": 3, "Stealth": 4},
               "attack": {"name": "Breach blade", "bonus": 5, "dice": (1, 10), "plus": 3, "edge": (1, 8)}},
    "jonah":  {"name": "Jonah Cross", "cls": "Breacher", "level": 3, "hp_max": 28, "ac": 16, "affinity": "Low",
               "str": 17, "dex": 14, "con": 14, "int": 10, "wis": 8, "cha": 13, "dex_save": 2, "hdie": 8, "hdie_sides": 10,
               "skills": {"Athletics": 5, "Sleight of Hand": 4, "Persuasion": 3},
               "attack": {"name": "Shotgun", "bonus": 4, "dice": (2, 4), "plus": 2, "charges": 3, "charge_dc": 13, "charge_dice": (2, 6), "charge_chance": .4},
               "per_long_rest": {"charges": 3}},
    "nyx":    {"name": "Nyx", "cls": "Technomancer", "level": 3, "hp_max": 21, "ac": 13, "affinity": "Low",
               "str": 8, "dex": 15, "con": 13, "int": 17, "wis": 12, "cha": 10, "dex_save": 4, "hdie": 6, "hdie_sides": 8,
               "skills": {"Metasphere": 7, "Tech": 5, "Stealth": 4, "Sleight of Hand": 4},
               "attack": {"name": "Shock Code", "bonus": 5, "dice": (1, 8), "plus": 0, "adv_vs_construct": True,
                          "drone": {"bonus": 5, "dice": (1, 6), "plus": 2}, "fix": (1, 8, 3)}},
}
ORDER = ["marcus", "flavia", "jonah", "nyx"]

_LEVELS = None

def sheet(key, level=3, grow=None):
    if not grow: return _sheet(key, level)
    from . import own as made                                          # 0.10.0: one of the four, with what the player chose for them at 4 and 8
    return made.shift(_sheet(key, level), *made.four(key, level, grow))

def _sheet(key, level=3):
    """An iconic's sheet at a level. Level 3 is ICONICS above; 4 to 10 are Gandor's, from the book's class tables
    (data/iconics_levels.json, made by research/gandor_iconics_by_level.py; his level 3 equals ICONICS field for field).
    Fight below plays levels 3 to 5 with the level-3 numbers draw for draw (the prelude's measured fights stand on that);
    from level 6 it reads the sheet row (RIFT-07)."""
    global _LEVELS
    if level == 3: return ICONICS[key]
    if _LEVELS is None:
        import json, os
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "iconics_levels.json"), encoding="utf-8") as h:
            _LEVELS = json.load(h)
    s = dict(_LEVELS[key][str(level)])
    a = dict(s["attack"])
    for k, v in list(a.items()):
        if isinstance(v, list): a[k] = tuple(v)
        elif isinstance(v, dict): a[k] = {kk: (tuple(vv) if isinstance(vv, list) else vv) for kk, vv in v.items()}
    s["attack"] = a
    return s

def new_character(key, level=3, own=None, grow=None):
    """own: the recipe of somebody the player made (own.py, 0.8.2); their row is made from it."""
    if own:
        from . import own as made
        row = made.sheet(own, level)
    else: row = sheet(key, level, grow)
    c = {k: (dict(v) if isinstance(v, dict) and k != "own" else v) for k, v in row.items()}
    if grow and not own: c["grow"] = grow
    c["key"] = key; c["hp"] = c["hp_max"]; c["hd"] = c["level"]
    c["bp_max"] = bp_pool(c["level"], c["affinity"]) + c.get("bp_extra", 0); c["bp"] = c["bp_max"]
    c["strain"] = 0; c["overdrawn"] = 0; c["mutations"] = 0
    if "charges" in c["attack"]: c["charges"] = c["attack"]["charges"]
    if "medkit" in c["attack"]: c["medkit"] = c["attack"]["medkit"]
    return c

def new_crew(keys=ORDER, level=3): return [new_character(k, level) for k in keys]

def resheet(crew, level):
    """Gandor 15:34: the crew is re-sheeted to its row for this level (day 1 of act 1: level 6). Keeps what a character has
    LIVED: Strain, mutations, what is overdrawn; pools and hit points are full on the new sheet. Returns the new crew."""
    out = []
    for c in crew:
        n = new_character(c["key"], level, own=c.get("own"), grow=c.get("grow"))
        owed = list(c.get("owed") or []) + [x for x in (4, 8) if c.get("level", level) < x <= level]      # 0.10.0: a choice they have still to make
        if owed: n["owed"] = owed
        for k in ("strain", "mutations", "overdrawn"): n[k] = c.get(k, 0)
        if "debt" in c: n["debt"] = c["debt"]                          # 0.10.0 (by hand): 100 paid, and at level 8 the debt was whole again
        if c.get("mutation_list"): gifts.again(n, c["mutation_list"])   # 0.9.6: a new level forgot what the breach had made of them
        if c.get("gear"):                                              # 0.9.5: what they have bought is still in them
            from . import market
            market.again(n, c["gear"])
        out.append(n)
    return out

def gains(old, new):
    """0.9.2 (by hand): LEVEL 10, and nobody could say what it was good for. One line a hero: what the new sheet has that the old one had not."""
    a, b, x = old["attack"], new["attack"], []
    dice = lambda d: "%dd%d" % tuple(d)
    if new["hp_max"] != old["hp_max"]: x.append("%d hit points (%+d)" % (new["hp_max"], new["hp_max"] - old["hp_max"]))
    if new["ac"] != old["ac"]: x.append("armor %d" % new["ac"])
    if b.get("attacks", 1) > a.get("attacks", 1): x.append("two attacks a turn")
    if b["bonus"] != a["bonus"]: x.append("%+d to hit" % b["bonus"])
    if tuple(b["dice"]) != tuple(a["dice"]): x.append("hits for %s" % dice(b["dice"]))
    for k, name in (("exploit", b.get("exploit_name", "Exploit")), ("edge", "Breach Edge"), ("charge_dice", "a %s does" % b.get("charge_word", "charge"))):
        if k in b and tuple(b[k]) != tuple(a.get(k, ())): x.append("%s %s" % (name, dice(b[k])))
    for k, name in (("charges", b.get("charge_word", "charge") + "s"), ("medkit", "medkit dice")):
        if b.get(k, 0) != a.get(k, 0): x.append("%d %s" % (b[k], name))
    if b.get("drone") and tuple(b["drone"]["dice"]) != tuple((a.get("drone") or b["drone"])["dice"]): x.append("the drone hits for %s" % dice(b["drone"]["dice"]))
    if b.get("second") and not a.get("second"): x.append("a second blade")
    more = [p for p in moves.programs(new) if p not in moves.programs(old)]
    if more: x.append("one more program, and it is theirs to choose" if moves.CITY_RUNS and moves.learns(new) else "one more program: %s" % ", ".join(more))      # 0.9.6
    x += paths.brought(old, new)                                      # 0.10.0
    x += ["%s %+d" % (k, v) for k, v in new["skills"].items() if v != old["skills"].get(k) and k != "thieves' tools"]
    return "%s: %s." % (new["name"], ", ".join(x)) if x else "%s: steady." % new["name"]

def skill_bonus(ch, skill):
    """A skill the sheet lists; otherwise the ability modifier (no proficiency). A Bonus, where a gift or a mark has them roll it twice."""
    ab = SKILL_ABILITY.get(skill)
    n = ch["skills"][skill] if skill in ch["skills"] else mod(ch[ab]) if ab else 0
    lean, why = gifts.lean(ch, skill) if ch.get("mutation_list") else (0, "")
    more, how = paths.lean(ch, skill, ch.get("below"))                  # 0.10.0
    if more:
        lean, why = max(-1, min(1, lean + more)), how if lean >= 0 else ""
    less, how = flaws.lean(ch, skill, ch.get("under"))                  # 0.10.0
    if less:
        lean, why = max(-1, lean - 1), how if lean <= 0 else ""
    if lean:
        n = Bonus(n); n.lean, n.why = lean, why
    return n

def worth(ch, skill):
    """What a skill is worth when somebody picks which to roll: advantage is as good as 4 more, disadvantage as bad as 4 less (0.9.6)."""
    n = skill_bonus(ch, skill)
    return n + 4 * getattr(n, "lean", 0)

SKILL_ABILITY = {"Acrobatics": "dex", "Athletics": "str", "Deception": "cha", "Insight": "wis", "Intimidation": "cha",
                 "Investigation": "int", "Perception": "wis", "Persuasion": "cha", "Sleight of Hand": "dex", "Stealth": "dex",
                 "Tech": "int", "Metasphere": "int", "Vaultlore": "int", "Breachlore": "int", "Survival": "wis", "Medicine": "wis",
                 "History": "int", "Nature": "int", "Religion": "int", "Animal Handling": "wis", "Performance": "cha"}      # 0.9.4, the book, chapter 3: five were
# missing, so whoever had not learned them rolled +0 whatever their scores were, and Breachlore went by Wisdom

# ---------------------------------------------------------------------------- the fight
def _atk(dice, bonus, ac, adv=False):
    """An attack roll as the iconics' sim makes it: a natural 20 always hits and crits, a natural 1 always misses."""
    return _atk_by(dice, bonus, ac, adv)[:2]

def _atk_by(dice, bonus, ac, adv=False):
    """The same, and by how much it made it (0.9.5: what a Firewall has to beat)."""
    r = dice.randint(1, 20)
    if adv: r = max(r, dice.randint(1, 20))
    return (r == 20 or (r != 1 and r + bonus >= ac)), r == 20, r + bonus - ac

def _dd(dice, n, s): return sum(dice.randint(1, s) for _ in range(n))

class Fight:
    """One fight of the crew against foes, played by the iconics' sim's rules (research/sim_phx_adventure_iconics.py),
    draw for draw, so its measured numbers stand. Each crew member acts with their own sheet (lesson 5).
    hazard = (every n rounds, Dex save DC, dice, sides) or None. .log holds one line a thing that happened."""
    def __init__(self, crew, foes, hazard=None, dice=None, difficulty="thick", bag=None, day=0):
        self.bag, self.day = bag if bag is not None else {}, day       # 0.9.5: grenades and a dampener off the market
        self.crew, self.foes, self.hazard = crew, [dict(f) for f in foes], hazard
        self.difficulty = difficulty
        self.dice = dice or Dice(); self.rnd = 0; self.downs = 0; self.log = []; self.over = None
        self.fielded, self.dodged, self.steady, self.cost, self.breaches, self.burned, self.wary = None, set(), set(), 0, 0, 0, []                        # 0.9.5: whose dampening field stands; who has had their Uncanny Dodge this round
        self.stand, self.covered = None, None                          # 0.8.1 (Gandor 12-22 12:56): what the crew chose in the middle of a great fight
    def edge(self):
        """Press them: everybody hits at +2, and so do they."""
        return 2 if self.stand == "press" else 0
    def _behind(self):
        """The hero who is covered: does not strike and cannot be hit, while somebody else is up to do it."""
        if self.stand != "cover": return None
        p = next((x for x in self.crew if x["name"] == self.covered), None)
        return p if p and p["hp"] > 0 and any(x["hp"] > 0 for x in self.crew if x is not p) else None
    def _moves(self, p):
        """0.9.5: whether this one's class moves are in this fight. The prelude's measured fights (levels 3 to 5 of the four) have none here."""
        return bool(p.get("own")) or p.get("level", 3) >= 6
    def warden(self):
        """0.10.0: the Warden whose field stands, and is up to keep it."""
        return next((q for q in self.crew if q["name"] == self.fielded and q["hp"] > 0 and paths.on(q, "Warden")), None)
    def _whole(self, p, dm):
        """0.10.4 (Gandor 12-23 12:10): short of Master, no one blow of theirs takes somebody of yours from full health to nothing. It leaves them at 1."""
        return self.difficulty != "master" and p["hp"] >= p["hp_max"] > 1 and dm - p.get("temp", 0) >= p["hp"]
    def _take(self, p, dm):
        """What somebody of yours loses. The Field Surgeon's hand first; then whoever would keep them up."""
        if p.get("temp"):
            n = min(p["temp"], dm); p["temp"] -= n; dm -= n
        p["hp"] -= dm
    def _falls(self, p):
        """They have nothing left. 0.10.0: an orderly's hand, a Warden's field; else they are down."""
        w = self.warden()
        if w and paths.on(w, "Warden", 6) and paths.ready(w, "nobody falls"):
            paths.spend(w, "nobody falls"); p["hp"], self.fielded = 1, None
            self.log.append("%s's field takes it, and goes out: %s stays up" % (w["name"], p["name"])); return
        p["hp"] = 0
        m = next((q for q in self.crew if q is not p and q["hp"] > 0 and q.get("medkit", 0) > 0 and paths.seven(q, "Breach Medic") and q["name"] not in self.steady), None)
        self.downs += 1; self.log.append("%s is down" % p["name"])
        if m:
            self.steady.add(m["name"]); self._kit(m, p)
    def _kit(self, p, low):
        """A Breach Medic's dice, on somebody."""
        D, a = self.dice, p["attack"]
        n = min(a["medkit_dice"][0], p["medkit"]); p["medkit"] -= n
        if paths.on(p, "Field Surgeon"):
            got = 0
            for _ in range(n):
                x = D.randint(1, a["medkit_dice"][1]); got += x if x > 1 else D.randint(1, a["medkit_dice"][1])
        else: got = _dd(D, n, a["medkit_dice"][1])
        got = min(low["hp_max"] - low["hp"], got + a["medkit_plus"]); low["hp"] += got
        if paths.on(p, "Field Surgeon", 6): low["temp"] = max(low.get("temp", 0), p["level"])
        self.log.append("%s's medkit: %s%d back" % (p["name"], "" if low is p else low["name"] + " gets ", got))
    def _throw(self, p, word=None):
        """A charge or a rite, at the weakest of them (own row or the four's)."""
        D, a = self.dice, p["attack"]
        p["charges"] -= 1
        more = 0
        if a.get("channel") and p["bp"] > 0: p["bp"] -= 1; more = a["channel"]
        if p.pop("burn", None) and p["strain"] >= 3:                    # Corruption Embodied, level 10: they said so before the fight
            more += 5 * p["strain"]; p["strain"] = 0; p["mutations"] = p.get("mutations", 0) + 1; _mutation(p, D)
            self.log.append("%s lets go of all of it" % p["name"])
        for f in paths.live(self)[:paths.catches(p)]:
            dm = _dd(D, a["charge_dice"][0], a["charge_dice"][1]) + more; more = 0
            dc = a["charge_dc"] + (1 if paths.on(p, "Glyph Weaver", 6) else 0)
            face = D.randint(1, 20)
            if face + f["sv"] >= dc and paths.seven(p, "Technowarlock") and paths.ready(p, "steady"):
                paths.spend(p, "steady", "rest"); face = D.randint(1, 20); self.log.append("%s has to stand it twice" % f["n"])
            dm = dm if face + f["sv"] < dc else dm // 2
            if f["construct"] and paths.on(p, "Demolitionist"): dm *= 2
            f["hp"] -= dm; self.log.append("%s's %s: %s takes %d" % (p["name"], word or a.get("charge_word", "charge"), f["n"], dm))
    def _grenade(self, p):
        """0.9.5: a grenade out of the bag, first thing: whoever hits least throws it on the way in, and strikes as well
        (in place of their blow it made a fight worse from level 6 on: 24.1 % of kill squads put somebody down without, 26.3 % with). 2d6, DC 13, the two weakest."""
        if self.rnd != 1: return False
        if not self.bag.get("grenade"):                                    # 0.10.0: a Smuggler, once a day, had one all along
            s = next((q for q in self.crew if q["hp"] > 0 and paths.on(q, "Smuggler", 6) and paths.ready(q, "pocket")), None)
            if not s or len(paths.live(self)) < 2: return False
            paths.spend(s, "pocket"); self.bag["grenade"] = 1; self.log.append("%s had a grenade all along" % s["name"])
        live = sorted([f for f in self.foes if f["hp"] > 0], key=lambda f: f["hp"])
        up = [q for q in self.crew if q["hp"] > 0]
        a = lambda q: q["attack"].get("attacks", 1) * (q["attack"]["dice"][0] * (q["attack"]["dice"][1] + 1) / 2.0 + q["attack"]["plus"])
        if len(live) < 2 or p is not min(up, key=a): return False
        self.bag["grenade"] -= 1
        dm = _dd(self.dice, 2, 6)
        for f in live[:2]:
            got = dm if self.dice.randint(1, 20) + f["sv"] < 13 else dm // 2
            f["hp"] -= got; self.log.append("%s's grenade: %s takes %d" % (p["name"], f["n"], got))
        for q in self.crew:
            if q["hp"] > 0 and paths.on(q, "Artificer", 10) and paths.ready(q, "again"):
                paths.spend(q, "again"); self.bag["grenade"] += 1; self.log.append("%s builds another out of what is lying there" % q["name"]); break
        return True
    def _patch(self, p):
        """The Technomancer's Patch (from level 7): a synthetic under half gets 2d8 and Intelligence back, in place of the code."""
        if not self._moves(p) or not moves.can(p, "Patch"): return False
        low = [q for q in self.crew if moves.synthetic(q) and q["hp"] < q["hp_max"] / 2.0]
        if not low or not any(f["hp"] > 0 for f in self.foes): return False
        q = min(low, key=lambda q: q["hp"] / float(q["hp_max"])); moves.run(p)
        got = min(q["hp_max"] - q["hp"], _dd(self.dice, 2, 8) + mod(p["int"])); q["hp"] += got
        self.log.append("%s runs Patch: %s%d back" % (p["name"], "" if q is p else q["name"] + " gets ", got))
        if paths.seven(p, "Technomancer") and p["bp"] > 0: p["bp"] -= 1; return False     # 0.10.0: Overclock
        return True
    def _hit(self, f, p, hit, crit, by, dm):
        """0.9.5: what a blow does to somebody who has an answer to it. Returns the damage, or None when it goes wide after all."""
        if self._moves(p):
            if not crit and by < prof(p["level"]) and moves.can(p, "Firewall") and moves.gun(f["n"]):
                moves.run(p); self.log.append("%s runs Firewall, and %s goes wide" % (p["name"], f["n"])); return None
            if moves.dodges(p) and p["name"] not in self.dodged and dm > 1:
                self.dodged.add(p["name"]); return dm // 2
            if paths.seven(p, "Riftblade") and p["bp"] > 0 and p["name"] not in self.dodged and (dm >= p["hp"] or p["bp"] > 1 and dm >= .2 * p["hp_max"]):
                self.dodged.add(p["name"]); p["bp"] -= 1; self.log.append("%s goes with the blow (1 BP)" % p["name"]); return dm // 2      # 0.10.0: Flow of the Rift
            if paths.on(p, "Breachwalker") and paths.ready(p, "ten feet"):
                paths.spend(p, "ten feet", "rest"); self.log.append("%s hits %s, who is ten feet from there" % (f["n"], p["name"])); return None
        return dm
    def _crew_turn(self, p):
        self._grenade(p)
        self.cost = paths.before(self, p) if self._moves(p) else 0       # 0.10.0
        if p.get("own"): return self._crew_turn_own(p)
        if p.get("level", 3) >= 6: return self._crew_turn_sheet(p)     # Gandor 15:34: from level 6 the fight reads the sheet row
        D, foes = self.dice, self.foes                                 # levels 3 to 5: exactly as shipped, draw for draw
        live = [f for f in foes if f["hp"] > 0]
        if not live: return
        t = min(live, key=lambda f: f["hp"]); a = p["attack"]
        if p["key"] == "marcus":
            h, c = _atk(D, a["bonus"], t["ac"])
            if h:
                dm = _dd(D, 2 if c else 1, 8) + 3 + (_dd(D, 4 if c else 2, 6) if D.random() < a["exploit_chance"] else 0)
                t["hp"] -= dm; self.log.append("%s hits %s for %d" % (p["name"], t["n"], dm))
        elif p["key"] == "flavia":
            h, c = _atk(D, a["bonus"], t["ac"])
            if h:
                dm = _dd(D, 2 if c else 1, 10) + 3
                if p["bp"] > 0 and t["hp"] > dm:
                    p["bp"] -= 1; dm += _dd(D, 2 if c else 1, 8); self.log.append("%s spends 1 BP: Breach Edge" % p["name"])
                t["hp"] -= dm; self.log.append("%s hits %s for %d" % (p["name"], t["n"], dm))
        elif p["key"] == "jonah":
            if p["charges"] > 0 and len(live) >= 2 and D.random() < a["charge_chance"]:
                p["charges"] -= 1
                for f in sorted(live, key=lambda f: f["hp"])[:2]:
                    dm = _dd(D, 2, 6); dm = dm if D.randint(1, 20) + f["sv"] < a["charge_dc"] else dm // 2
                    f["hp"] -= dm; self.log.append("%s's charge: %s takes %d" % (p["name"], f["n"], dm))
            else:
                h, c = _atk(D, a["bonus"], t["ac"])
                if h:
                    dm = _dd(D, 4 if c else 2, 4) + 2; t["hp"] -= dm; self.log.append("%s hits %s for %d" % (p["name"], t["n"], dm))
        else:
            h, c = _atk(D, a["bonus"], t["ac"], adv=t["construct"])
            if h:
                dm = _dd(D, 2 if c else 1, 8); t["hp"] -= dm; self.log.append("%s's code hits %s for %d" % (p["name"], t["n"], dm))
            live = [f for f in foes if f["hp"] > 0]
            if live:
                t = min(live, key=lambda f: f["hp"]); h, c = _atk(D, a["drone"]["bonus"], t["ac"])
                if h:
                    dm = _dd(D, 2 if c else 1, 6) + 2; t["hp"] -= dm; self.log.append("%s's drone hits %s for %d" % (p["name"], t["n"], dm))
    def _crew_turn_own(self, p):
        """Somebody the player made (0.8.2), at any level: what their row has, in the four's own habits. A Breach Medic's kit is a bonus
        action: it goes to whoever is worst hurt, once they are under half. A charge or a rite catches the two weakest. Each blow goes
        at the weakest still standing, and what comes once a turn comes with the first that lands."""
        D, a = self.dice, p["attack"]
        def live(): return sorted([f for f in self.foes if f["hp"] > 0], key=lambda f: f["hp"])
        def strike(x, word="hits", adv=False, extra=None):
            if not live(): return
            t = live()[0]
            h, c = flaws.blow(self, p, x["bonus"] + self.edge(), t["ac"], adv=t.pop("lit", False) or adv and t["construct"])
            if h:
                dm = _dd(D, x["dice"][0] * (2 if c else 1), x["dice"][1]) + x["plus"]
                if extra: dm += extra(t, c, dm)
                t["hp"] -= dm; self.log.append("%s%s %s for %d" % (p["name"], word if word.startswith("'") else " " + word, t["n"], dm))
        if a.get("medkit") and p.get("medkit", 0) > 0:
            low = min(self.crew, key=lambda q: q["hp"] / float(q["hp_max"]))
            if low["hp"] < low["hp_max"] / 2.0: self._kit(p, low)
        if not live() or paths.floor(self, p): return
        if p.get("charges", 0) > 0 and len(live()) >= 2 and D.random() < a["charge_chance"]:
            self._throw(p)
            if not (paths.on(p, "Demolitionist", 6) and paths.ready(p, "both hands")): return
            paths.spend(p, "both hands", "rest")
        used = []
        def extra(t, c, dm):
            n = 0
            if a.get("exploit") and not used and D.random() < paths.chance(self, p, a["exploit_chance"]):
                used.append(1); n += _dd(D, a["exploit"][0] * (2 if c else 1), a["exploit"][1])
            if a.get("edge") and not used and p["bp"] > 0 and t["hp"] > dm:
                used.append(1); p["bp"] -= 1; self.log.append("%s spends 1 BP: Breach Edge" % p["name"])
                if flaws.astray(p, lambda: D.randint(1, 6)): self.log.append("%s's Breach Point goes off ten feet away, in a wall" % p["name"])
                else: e = _dd(D, a["edge"][0] * (2 if c else 1), a["edge"][1]); n += e; paths.burned(self, p, t, e)
            if a.get("vs_construct") and t["construct"]: n += _dd(D, a["vs_construct"][0] * (2 if c else 1), a["vs_construct"][1])
            return n
        for _ in range(0 if self._patch(p) else a.get("attacks", 1) - self.cost): strike(a, word="'s code hits" if a.get("adv_vs_construct") else "hits", adv=bool(a.get("adv_vs_construct")), extra=extra)
        if a.get("second"): strike(a["second"], word="'s second blade hits")
        if a.get("drone"): strike(a["drone"], word="'s drone hits")
        if a.get("drone") and paths.on(p, "Artificer", 6): strike(a["drone"], word="'s second drone hits")
        for _ in range(a.get("attacks", 1) if p.get("mirror") else 0): strike(a, word="'s reflection hits")
    def _crew_turn_sheet(self, p):
        """A crew member's turn from level 6 (RIFT-07; Gandor 15:05 and 15:34): the sheet's own attack bonus, dice and plus, a second
        attack where the sheet says "attacks": 2, Exploit and charge dice as the sheet has them, Shock Code and the drone at their
        level. Each attack goes at the weakest foe still standing. The same habits as the level-3 turn (when to spend, when to
        throw a charge), so only the numbers change."""
        D, a = self.dice, p["attack"]
        def weakest():
            live = [f for f in self.foes if f["hp"] > 0]
            return min(live, key=lambda f: f["hp"]) if live else None
        def strike(bonus, dice, plus, adv=False, word="hits", extra=None):
            t = weakest()
            if not t: return
            h, c = _atk(D, bonus + self.edge(), t["ac"], adv=t.pop("lit", False) or adv and t["construct"])
            if h:
                dm = _dd(D, dice[0] * (2 if c else 1), dice[1]) + plus
                if extra: dm += extra(t, c, dm)
                t["hp"] -= dm; self.log.append("%s%s %s for %d" % (p["name"], word if word.startswith("'") else " " + word, t["n"], dm))
        if not weakest(): return
        key, n = p["key"], a.get("attacks", 1)
        if key == "marcus":
            used = []
            def exploit(t, c, dm):                                     # once a turn
                if used or D.random() >= a["exploit_chance"]: return 0
                used.append(1); return _dd(D, a["exploit"][0] * (2 if c else 1), a["exploit"][1])
            for _ in range(n): strike(a["bonus"], a["dice"], a["plus"], extra=exploit)
        elif key == "flavia":
            used = []
            def edge(t, c, dm):                                        # 1 BP, once a turn, when the blow alone would not finish it
                if used or p["bp"] <= 0 or t["hp"] <= dm: return 0
                used.append(1); p["bp"] -= 1; self.log.append("%s spends 1 BP: Breach Edge" % p["name"])
                e = _dd(D, a["edge"][0] * (2 if c else 1), a["edge"][1]); paths.burned(self, p, t, e)
                return e
            for _ in range(n): strike(a["bonus"], a["dice"], a["plus"], extra=edge)
        elif key == "jonah":
            live = [f for f in self.foes if f["hp"] > 0]
            if p["charges"] > 0 and len(live) >= 2 and D.random() < a["charge_chance"]:
                self._throw(p)
            else:
                for _ in range(n): strike(a["bonus"], a["dice"], a["plus"])
        else:
            for _ in range(0 if self._patch(p) else n): strike(a["bonus"], a["dice"], a["plus"], adv=bool(a.get("adv_vs_construct")), word="'s code hits")
            dr = a.get("drone")
            if dr: strike(dr["bonus"], dr["dice"], dr["plus"], word="'s drone hits")
            if dr and paths.on(p, "Artificer", 6): strike(dr["bonus"], dr["dice"], dr["plus"], word="'s second drone hits")
    def round(self):
        """One round. Returns None while the fight goes on, else 'won' or 'lost' (all four down)."""
        if self.over: return self.over
        D = self.dice; self.rnd += 1
        behind = self._behind()
        for p in self.crew:
            if p["hp"] > 0 and gifts.mends(p) and p["hp"] < p["hp_max"]: p["hp"] += 1         # 0.9.6: Regeneration, at the start of their turn
            if self.hazard and p["hp"] > 0 and p["bp"] < p["bp_max"] and grow.has(p, "Ley Line Attunement"): p["bp"] += 1      # 0.10.0
            if p["hp"] > 0 and p is not behind: self._crew_turn(p)
        if all(f["hp"] <= 0 for f in self.foes): self.over = "won"; return self.over
        reach = [f for f in self.foes if f["hp"] > 0]
        if self.stand == "hold": reach = reach[:1]                     # one door, and one of them in it: the first that still stands
        self.dodged, self.steady = set(), set()
        for f in reach:
            behind = self._behind()
            up = [p for p in self.crew if p["hp"] > 0 and p is not behind]
            if not up: self.over = "lost"; return self.over
            if f["hp"] <= 0: continue                                    # 0.10.0: what somebody's reflection did
            if f.pop("stopped", False): self.log.append("%s stands there" % f["n"]); continue
            seen = [p for p in up if p.get("mirror")]
            p = D.choice(up + [(q,) for q in seen]) if seen else D.choice(up)
            if isinstance(p, tuple):
                if _atk(D, f["atk"] + self.edge(), p[0]["ac"])[0]: p[0].pop("mirror"); self.log.append("%s hits %s's reflection, and it goes to pieces" % (f["n"], p[0]["name"]))
                continue
            ac = p["ac"] + (1 if self.warden() else 0)
            h, c, by = _atk_by(D, f["atk"] + self.edge(), ac)
            if p["name"] not in self.wary and (grow.has(p, "Combat Reflexes") or f["construct"] and grow.has(p, "Annunaki Blood")):
                self.wary.append(p["name"])                              # 0.10.0: the first blow at them in a fight, the worse of two
                h, c, by = min((h, c, by), _atk_by(D, f["atk"] + self.edge(), ac))
            if f.pop("singed", False):                                    # the worse of two, while it burns
                h2, c2, by2 = _atk_by(D, f["atk"] + self.edge(), ac)
                if (h2, c2, by2) < (h, c, by): h, c, by = h2, c2, by2
            if not h and paths.on(p, "Mirror Edge"):
                n = D.randint(1, 6); f["hp"] -= n; self.log.append("%s's reflection: %s takes %d" % (p["name"], f["n"], n))
            if h:
                dm = round(D.uniform(.5, 1.5) * f["dmg"]) * (2 if c else 1)
                was, dm = dm, self._hit(f, p, h, c, by, dm)
                if dm is None: continue
                half, near = " (Uncanny Dodge: half of %d)" % was if dm != was else "", self._whole(p, dm)
                if near: dm = p["hp"] + p.get("temp", 0) - 1
                self._take(p, dm); self.log.append("%s hits %s for %d%s" % (f["n"], p["name"], dm, half))
                if near: self.log.append("%s was whole a moment ago, and is still up, with 1 hit point" % p["name"])
                if gifts.resists(p) and not p.get("bled") and not moves.gun(f["n"]):         # 0.9.6: Breachfire blood
                    p["bled"] = True; n = _dd(D, 2, 6); f["hp"] -= n
                    self.log.append("%s's blood burns %s for %d" % (p["name"], f["n"], n))
                if p["hp"] <= 0: self._falls(p)
            if all(x["hp"] <= 0 for x in self.foes): self.over = "won"; return self.over
        hz = self.hazard
        quiet = hz and self.rnd % hz[0] == 0 and self._quiet()
        if hz and self.rnd % hz[0] == 0 and not quiet:
            up = self._field(); self.breaches += 1
            for p in self.crew:
                if p["hp"] <= 0: continue
                dm = scale_hazard_damage(_dd(D, hz[2], hz[3]) + (_dd(D, 1, KNOWN) if KNOWN and p.get("affinity") == "High" else 0), self.difficulty)
                face = D.randint(1, 20)
                sore = flaws.lean(p, "breach save")[0]                  # 0.10.0
                if up and not sore: face = max(face, D.randint(1, 20))              # 0.9.5: the field steadies them too
                elif sore and not up: face = min(face, D.randint(1, 20))
                made, sly = face + p["dex_save"] >= hz[1], paths.seven(p, "Vaultbreaker")      # 0.10.0: Evasion
                dm = (0 if sly else dm // 2) if made else dm // 2 if sly else dm
                if p.get("forged") or p.get("plated") or up or gifts.resists(p) or grow.has(p, "Breachfire Affinity"): dm = dm // 2
                dm = breach_hazard_mercy(p, dm, self.difficulty)
                self._take(p, dm); self.burned += dm; self.log.append("the hazard: %s takes %d" % (p["name"], dm))
                if p["hp"] <= 0: self._falls(p)
                elif grow.has(p, "Breachfire Affinity") and paths.ready(p, "caught") and paths.live(self):      # 0.10.0
                    paths.spend(p, "caught", "rest"); t = paths.live(self)[0]; n = D.randint(1, 10) + max(mod(p[x]) for x in ("str", "dex", "con", "int", "wis", "cha")); t["hp"] -= n
                    self.log.append("%s catches the breachfire and throws it: %s takes %d" % (p["name"], t["n"], n))
        if not any(p["hp"] > 0 for p in self.crew): self.over = "lost"; return self.over
        behind = self._behind()
        if behind:                                                     # a hit die a round comes back, until they stand at 60 % again
            if behind["hd"] > 0:
                behind["hd"] -= 1; n = min(behind["hdie"], behind["hp_max"] - behind["hp"]); behind["hp"] += n
                self.log.append("%s gets %d back (a hit die)" % (behind["name"], n))
            if behind["hp"] >= .6 * behind["hp_max"] or behind["hd"] <= 0: self.stand = None; self.log.append("COVER DONE")
        if self.rnd >= 30: self.over = "won"     # the sims stop at 30 rounds and count it as not lost
        return self.over
    def _quiet(self):
        """0.10.0: whoever can say no to the breach altogether: a Warden's field (10), or a Glyph Weaver, once a day (10)."""
        w = next((q for q in self.crew if q["hp"] > 0 and paths.on(q, "Warden", 10) and (q["name"] == self.fielded or not self.fielded and q.get("fields_left", prof(q["level"])) > 0)), None)
        if w:
            if self.fielded != w["name"]: self._field(w)
            self.log.append("the breach comes as far as %s's field, and stops" % w["name"]); return True
        g = next((q for q in self.crew if q["hp"] > 0 and paths.on(q, "Glyph Weaver", 10) and paths.ready(q, "obey")), None)
        if g:
            paths.spend(g, "obey"); self.log.append("%s says a word to it, and the breach does not come" % g["name"]); return True
        return False
    def _field(self, who=None):
        """0.9.5: a Null-Tech raises the dampening field when the breach comes, as often a day as their proficiency; it stands for the fight."""
        if who:
            who["fields_left"] = who.get("fields_left", prof(who["level"])) - 1; self.fielded = who["name"]
            self.log.append("%s raises the dampening field" % who["name"]); return who
        up = next((q for q in self.crew if q["name"] == self.fielded and q["hp"] > 0), None)
        if not up:
            up = next((q for q in self.crew if q.get("field") and q["hp"] > 0 and q.get("fields_left", prof(q["level"])) > 0), None)
            if up:
                up["fields_left"] = up.get("fields_left", prof(up["level"])) - 1; self.fielded = up["name"]
                self.log.append("%s raises the dampening field" % up["name"])
        box = self.bag.get("dampener")
        if not up and box and (self.fielded == "the dampener" or box.get("day") != self.day):
            if self.fielded != "the dampener": self.log.append("somebody throws the switch on the dampener")
            box["day"], self.fielded, up = self.day, "the dampener", box
        return up
    def run(self):
        while not self.over: self.round()
        return {"result": self.over, "rounds": self.rnd, "downs": self.downs}

def after_fight(crew, stand_up=True):
    """After a fight a downed crew member is stabilised and stands at 1 (the sims; story-heavy's rule for everyone)."""
    for p in crew:
        paths.rested(p)
        for k in ("temp", "mirror", "burn"): p.pop(k, None)            # 0.10.0
    for p in crew: p.pop("runs", None)                                 # 0.9.5: programs come back with a short rest, and there is always one after a fight
    if stand_up:
        for p in crew:
            if p["hp"] <= 0: p["hp"] = 1
        for p in crew:
            if gifts.mends(p): p["hp"] = p["hp_max"]                       # 0.9.6: Regeneration, half their level a minute

def crew_short_rest(crew, dice, bp_back=True):
    """The sims' short rest: two hit dice at the sheet's average; Nyx's Fix (1d8+3) on herself; and half the BP back
    (RULINGS-P1). NOTE: research/sim_phx_adventure_iconics.py gives NO BP back on a short rest (only Flavia spends BP
    there); bp_back=False plays it exactly as the sim did, which the tests use to reproduce the sim's numbers."""
    for p in crew:
        n = min(2, p["hd"]); p["hd"] -= n; p["hp"] = min(p["hp_max"], max(p["hp"], 0) + n * p["hdie"])
        fx = p["attack"].get("fix")
        if fx: p["hp"] = min(p["hp_max"], p["hp"] + _dd(dice, fx[0], fx[1]) + fx[2])
        if bp_back: p["bp"] = min(p["bp_max"], p["bp"] + (p["bp_max"] + 1) // 2)

def crew_long_rest(crew):
    for p in crew: long_rest(p)
