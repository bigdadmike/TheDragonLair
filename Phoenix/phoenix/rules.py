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
def check(dice, bonus, dc, adv=False, dis=False, who="", skill="", secret=False, why=""):
    """One check. why: what hangs on it, for the player who rolls it. secret: the game rolls it even when the player rolls their own. A natural 1 is a complication even on a success (it is NOT an automatic miss: Chapter 10)."""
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

def check_round(dice, checks, dc):
    """checks: list of (who, skill, bonus) or (who, skill, bonus, adv). One check each; a natural 20 counts two."""
    dice.round_of(sum(2 if len(c) > 3 and c[3] else 1 for c in checks))
    res = [check(dice, c[2], dc, adv=(len(c) > 3 and c[3]), who=c[0], skill=c[1]) for c in checks]
    s = sum(x["successes"] for x in res)
    o = outcome_of(s, len(res))
    return {"dc": dc, "checks": res, "successes": s, "of": len(res), "outcome": o, "text": OUTCOMES[o],
            "complications": [x["who"] for x in res if x["complication"] or (o == "works" and not x["ok"])]}

def round_odds(bonuses, dc, nat20_counts_two=True):
    """Exact chance of each outcome (no dice rolled): for the button that says the odds first.
    Returns {"clean": p, "works": p, "cost": p, "turn": p} (each a float, summing to 1)."""
    dist = {0: Fraction(1)}
    for b in bonuses:
        nd = {}
        for r in range(1, 21):
            ok = r + b >= dc
            s = (2 if (r == 20 and nat20_counts_two) else 1) if ok else 0
            for k, p in dist.items(): nd[k + s] = nd.get(k + s, 0) + p / 20
        dist = nd
    n = len(bonuses); out = {k: Fraction(0) for k in OUTCOMES}
    for k, p in dist.items(): out[outcome_of(k, n)] += p
    return {k: float(v) for k, v in out.items()}

# ---------------------------------------------------------------------------- the breach (RULINGS-P1 s1)
AFFINITY = {"Low": 0, "Moderate": 1, "High": 2}

def bp_pool(level, affinity, riftborn=False):
    """Breach Points: proficiency + affinity (Low 0, Moderate 1, High 2); a Riftborn has 1 more (Appendix A, Darius)."""
    return prof(level) + AFFINITY[affinity] + (1 if riftborn else 0)

def next_rise_odds(strain):
    """The sheet's line 'next rise: N in 20': the chance the NEXT point of Strain brings a mutation (d20 <= Strain after it)."""
    n = min(20, strain + 1)
    return n, "next rise: %d in 20" % n

def add_strain(ch, dice, n=1, why=""):
    """Strain rises n times; each rise rolls a d20 in sight: on Strain or less, a mutation and Strain goes to 0.
    RIFT-18 (SQ1 Whose Lights, Ruvim's stabilizer coil): one use, the holder's mutation die counts one band lower (2 Strain).
    Returns a list of {strain, roll, mutated} for the screen."""
    out = []
    for _ in range(n):
        ch["strain"] += 1
        roll = dice.d(1, 20, what="mutation die (%s)" % (why or "strain"))
        used_coil = bool(ch.pop("coil", None))
        eff = max(0, ch["strain"] - 2) if used_coil else ch["strain"]
        hit = roll <= eff
        row = {"strain": ch["strain"], "roll": roll, "mutated": hit}
        if used_coil:
            row["coil_used"] = True
            row["coil_eff"] = eff
        out.append(row)
        if hit:
            ch["mutations"] = ch.get("mutations", 0) + 1
            ch["strain"] = 0
            out[-1].update(_mutation(ch, dice))                     # RIFT-28 (Shakespeare 12:20, 11): name what she has now
    return out


def coil_note(x):
    """RIFT-18: extra note on a mutation-die line when Ruvim's stabilizer coil held once."""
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
    held.append({"Gift": g["Name"], "GiftRule": g["Rule"], "Mark": k["Name"], "MarkRule": k.get("Rule", "")})
    return {"gift": g["Name"], "gift_rule": g["Rule"], "mark": k["Name"], "mark_rule": k.get("Rule", "")}


def mut_text(x):
    """RIFT-28: the screen's words for a mutation die that hit."""
    if not x.get("gift"):
        return "A MUTATION."
    return "A MUTATION. The gift: %s (%s) The mark: %s (%s)" % (x["gift"], x["gift_rule"], x["mark"], x["mark_rule"])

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
    rises = add_strain(ch, dice, over, why=why or "overdraw") if over else []
    return {"spent": n, "from_pool": from_pool, "overdrawn": over, "strain": rises, "refused": None}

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
CONSTRUCTS = ("Riftveil construct", "Breach guardian", "Construct", "Echo")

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

def sheet(key, level=3):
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

def new_character(key, level=3):
    c = {k: (dict(v) if isinstance(v, dict) else v) for k, v in sheet(key, level).items()}
    c["key"] = key; c["hp"] = c["hp_max"]; c["hd"] = c["level"]
    c["bp_max"] = bp_pool(c["level"], c["affinity"]); c["bp"] = c["bp_max"]
    c["strain"] = 0; c["overdrawn"] = 0; c["mutations"] = 0
    if "charges" in c["attack"]: c["charges"] = c["attack"]["charges"]
    return c

def new_crew(keys=ORDER, level=3): return [new_character(k, level) for k in keys]

def resheet(crew, level):
    """Gandor 15:34: the crew is re-sheeted to its row for this level (day 1 of act 1: level 6). Keeps what a character has
    LIVED: Strain, mutations, what is overdrawn; pools and hit points are full on the new sheet. Returns the new crew."""
    out = []
    for c in crew:
        n = new_character(c["key"], level)
        for k in ("strain", "mutations", "overdrawn"): n[k] = c.get(k, 0)
        out.append(n)
    return out

def skill_bonus(ch, skill):
    """A skill the sheet lists; otherwise the ability modifier (no proficiency)."""
    if skill in ch["skills"]: return ch["skills"][skill]
    ab = SKILL_ABILITY.get(skill)
    return mod(ch[ab]) if ab else 0

SKILL_ABILITY = {"Acrobatics": "dex", "Athletics": "str", "Deception": "cha", "Insight": "wis", "Intimidation": "cha",
                 "Investigation": "int", "Perception": "wis", "Persuasion": "cha", "Sleight of Hand": "dex", "Stealth": "dex",
                 "Tech": "int", "Metasphere": "int", "Vaultlore": "int", "Breachlore": "wis", "Survival": "wis", "Medicine": "wis"}

# ---------------------------------------------------------------------------- the fight
def _atk(dice, bonus, ac, adv=False):
    """An attack roll as the iconics' sim makes it: a natural 20 always hits and crits, a natural 1 always misses."""
    r = dice.randint(1, 20)
    if adv: r = max(r, dice.randint(1, 20))
    return (r == 20 or (r != 1 and r + bonus >= ac)), r == 20

def _dd(dice, n, s): return sum(dice.randint(1, s) for _ in range(n))

class Fight:
    """One fight of the crew against foes, played by the iconics' sim's rules (research/sim_phx_adventure_iconics.py),
    draw for draw, so its measured numbers stand. Each crew member acts with their own sheet (lesson 5).
    hazard = (every n rounds, Dex save DC, dice, sides) or None. .log holds one line a thing that happened."""
    def __init__(self, crew, foes, hazard=None, dice=None, difficulty="thick"):
        self.crew, self.foes, self.hazard = crew, [dict(f) for f in foes], hazard
        self.difficulty = difficulty
        self.dice = dice or Dice(); self.rnd = 0; self.downs = 0; self.log = []; self.over = None
        self.stand, self.covered = None, None                          # 0.8.1 (Gandor 12-22 12:56): what the crew chose in the middle of a great fight
    def edge(self):
        """Press them: everybody hits at +2, and so do they."""
        return 2 if self.stand == "press" else 0
    def _behind(self):
        """The hero who is covered: does not strike and cannot be hit, while somebody else is up to do it."""
        if self.stand != "cover": return None
        p = next((x for x in self.crew if x["name"] == self.covered), None)
        return p if p and p["hp"] > 0 and any(x["hp"] > 0 for x in self.crew if x is not p) else None
    def _crew_turn(self, p):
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
            h, c = _atk(D, bonus + self.edge(), t["ac"], adv=adv and t["construct"])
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
                return _dd(D, a["edge"][0] * (2 if c else 1), a["edge"][1])
            for _ in range(n): strike(a["bonus"], a["dice"], a["plus"], extra=edge)
        elif key == "jonah":
            live = [f for f in self.foes if f["hp"] > 0]
            if p["charges"] > 0 and len(live) >= 2 and D.random() < a["charge_chance"]:
                p["charges"] -= 1
                for f in sorted(live, key=lambda f: f["hp"])[:2]:
                    dm = _dd(D, a["charge_dice"][0], a["charge_dice"][1]); dm = dm if D.randint(1, 20) + f["sv"] < a["charge_dc"] else dm // 2
                    f["hp"] -= dm; self.log.append("%s's charge: %s takes %d" % (p["name"], f["n"], dm))
            else:
                for _ in range(n): strike(a["bonus"], a["dice"], a["plus"])
        else:
            for _ in range(n): strike(a["bonus"], a["dice"], a["plus"], adv=bool(a.get("adv_vs_construct")), word="'s code hits")
            dr = a.get("drone")
            if dr: strike(dr["bonus"], dr["dice"], dr["plus"], word="'s drone hits")
    def round(self):
        """One round. Returns None while the fight goes on, else 'won' or 'lost' (all four down)."""
        if self.over: return self.over
        D = self.dice; self.rnd += 1
        behind = self._behind()
        for p in self.crew:
            if p["hp"] > 0 and p is not behind: self._crew_turn(p)
        if all(f["hp"] <= 0 for f in self.foes): self.over = "won"; return self.over
        reach = [f for f in self.foes if f["hp"] > 0]
        if self.stand == "hold": reach = reach[:1]                     # one door, and one of them in it: the first that still stands
        for f in reach:
            behind = self._behind()
            up = [p for p in self.crew if p["hp"] > 0 and p is not behind]
            if not up: self.over = "lost"; return self.over
            p = D.choice(up); h, c = _atk(D, f["atk"] + self.edge(), p["ac"])
            if h:
                dm = round(D.uniform(.5, 1.5) * f["dmg"]) * (2 if c else 1)
                p["hp"] -= dm; self.log.append("%s hits %s for %d" % (f["n"], p["name"], dm))
                if p["hp"] <= 0: p["hp"] = 0; self.downs += 1; self.log.append("%s is down" % p["name"])
        hz = self.hazard
        if hz and self.rnd % hz[0] == 0:
            for p in self.crew:
                if p["hp"] <= 0: continue
                dm = scale_hazard_damage(_dd(D, hz[2], hz[3]), self.difficulty)
                dm = dm // 2 if D.randint(1, 20) + p["dex_save"] >= hz[1] else dm
                p["hp"] -= dm; self.log.append("the hazard: %s takes %d" % (p["name"], dm))
                if p["hp"] <= 0: p["hp"] = 0; self.downs += 1; self.log.append("%s is down" % p["name"])
        if not any(p["hp"] > 0 for p in self.crew): self.over = "lost"; return self.over
        behind = self._behind()
        if behind:                                                     # a hit die a round comes back, until they stand at 60 % again
            if behind["hd"] > 0:
                behind["hd"] -= 1; n = min(behind["hdie"], behind["hp_max"] - behind["hp"]); behind["hp"] += n
                self.log.append("%s gets %d back (a hit die)" % (behind["name"], n))
            if behind["hp"] >= .6 * behind["hp_max"] or behind["hd"] <= 0: self.stand = None; self.log.append("COVER DONE")
        if self.rnd >= 30: self.over = "won"     # the sims stop at 30 rounds and count it as not lost
        return self.over
    def run(self):
        while not self.over: self.round()
        return {"result": self.over, "rounds": self.rnd, "downs": self.downs}

def after_fight(crew, stand_up=True):
    """After a fight a downed crew member is stabilised and stands at 1 (the sims; story-heavy's rule for everyone)."""
    if stand_up:
        for p in crew:
            if p["hp"] <= 0: p["hp"] = 1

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
