"""RADFALL: the Card Game - card data, factions and decks, all read from files (GEM-343, NetRunner).

Nothing here knows how many factions there are. Drop a cards file into data/cards/ and its factions exist:
their resource word comes from their cards' costs and their basic Site from a Site that adds only that word.
data/overlays/*.json may rename cards, fix rules text and add flavour. data/decks/*.json are deck lists;
a faction with no deck list gets one built for it.
"""
import glob
import json
import os
import re

from . import own_words

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data")
SURV_TYPES = ("Survivor", "Legend", "Icon")
PLAIN_COSTS = [False]       # the card file writes costs in its rules text without braces ("Pay 2:"); the table then prints them that way too
_COST_WORDS = [(re.compile(r"\b(Equip) (\d+|X)\b"), r"\1 {\2}"),
               (re.compile(r"\b([Pp]ay(?:s|ing)?) (\d+|X)\b(?! (?:Life|Rads?|Keys?|Debt|Shards?|Scrap|cards?))"), r"\1 {\2}"),
               (re.compile(r"\b(costs?) (\d+|X) (more|less|each)\b"), r"\1 {\2} \3")]


_PAIR_WORDS = [(re.compile(r"([+-])(\d+|X) strike and ([+-])(\d+|X) guard\b"), r"\1\2/\3\4"),       # "+2 strike and +1 guard" is "+2/+1"
               (re.compile(r"([+-])(\d+|X) strike\b"), r"\1\2/\g<1>0"),                                # "-3 strike" is "-3/-0"
               (re.compile(r"([+-])(\d+|X) guard\b"), r"\g<1>0/\1\2")]                                 # "+1 guard" is "+0/+1"


def braced(text):
    """Rules text as the model reads it. A cost in words is in braces: "Pay 2:" and "Pay {2}:" both come out "Pay {2}:"
    (Gandor, Paralegal's fix 1). A change to Strike and Guard in words is the slash pair: "+2 strike and +1 guard" is "+2/+1" (fix 2)."""
    for rx, to in _COST_WORDS + _PAIR_WORDS:
        text = rx.sub(to, text)
    return text


def plain(text):
    """What a player reads when the card file prints no braces: {2} is 2. A cost line with a pip in it ({2}{Glint}) is left alone."""
    return re.sub(r"(?<!\})\{(\d+|X)\}(?!\{)", r"\1", text)


KEYWORD_NAMES = {}          # a rules word as the engine knows it -> the word the card file prints ("Echo": "Refrain"). From the card file.
FACTION_ALIAS = {}          # any word a faction has gone by (its id, its old name, its name), lower case -> its name today
FILE_FACTIONS = []          # the "factions" lists found in the card files, in file order
PUSH_WORDS = {              # Shakespeare's, RADFALL_the-last-push_words_SHK_v1.json ("your" and "their" by whose side it is)
    "before": "The light is going. From next round everybody hits harder on their own turn. That is The Last Push.",
    "starts": "THE LAST PUSH. Nobody can sit behind a wall for ever. On your turn, your survivors and Rigs strike for 1 more. So do theirs, on their turn.",
    "grows": "The Last Push grows. On your turn, your survivors and Rigs strike for {n} more.",
    "numbers": "The Last Push: +{n} on {your} own turn",
    "card": "+{n} strike from The Last Push. It lasts until {your} turn ends.",
    "blocking": "The Last Push helps the side whose turn it is. Blockers strike as usual.",
    "log": "Round {round}. The Last Push is +{n}."}
RULES = {}                  # the numbers the card file sets (its "rules" block), over these defaults
DEFAULT_RULES = {"max_blockers_per_attacker": 1, "free_relics_per_bearer": 0, "stockpile_opens_on_turn": 1,
                 "seized_relic_counts_for_stands": True, "purge_per_rust_counter": 1,
                 "bounced_officer_returns_to_citadel": False, "both_lose_at_once": "second player wins", "seize_at": {"Gear": 3, "Rig": 3, "Outpost": 3}, "attack_icon": {"on": True, "most": 0},      # rules section 10; most: how many may go for one Icon in a turn, 0 for no limit (Gandor, 12-23 0229)
                 "shard_cap": 6, "scrub_cost": 1, "relic_free_cast_needs_bearer": False,
                 "relic_destroyed_by_rust_effects": True,
                 "last_push": {"from_round": 15, "strike": 1, "every": 2},    # Gandor and Oracle, for 0.4.17; from_round 0 turns it off
                 "citadel_stands": {"chief_in_play": True, "lieutenant_in_play": False, "warden_in_play": False, "icon_in_play": False, "both_own_relics": True,
                                    "gate_and_well": True, "life_at_least": 20, "rads_below": 5, "held_since_your_last_upkeep": False}}


def _load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def _reword(text, pairs):
    """Swap whole words, keeping a plural: Refrain -> Echo, Refrains -> Echoes."""
    for old, new in pairs:
        plural = new + ("es" if new.endswith(("o", "s", "x")) else "s")
        text = re.sub(r"\b%s(e?s)?\b" % re.escape(old), lambda m: plural if m.group(1) else new, text)
        text = re.sub(r"\b%s(e?s)?\b" % re.escape(old.lower()), lambda m: plural.lower() if m.group(1) else new.lower(), text)
    return text


PAIR = re.compile(r"(?<![\w/+-])([+-]\d+)/([+-]\d+)(?![\w/])")


def _pair_words(m):
    a, b = m.group(1), m.group(2)
    bits = (["%s strike" % a] if int(a) else []) + (["%s guard" % b] if int(b) else [])
    return " and ".join(bits) or "nothing"


# "Raiders goes first" read wrong on the table (PC-Ops, on Windows): six of the eight are many people, The Lens and The Choir are one body.
MANY = ("Weirborn", "Raiders", "Collectors", "The Sealed", "The Changed", "The Rusted")
_DOES = {"is": "are", "has": "have", "goes": "go", "does": "do", "owes": "owe", "scrounges": "scrounge", "searches": "search", "loses": "lose", "buries": "bury", "carries": "carry"}
_VERBS = ("casts takes plays gains attacks uses puts opens draws holds gets looks gives clears pays finds wins scrubs adds discards makes skips keeps blocks sends shows "
          "names reveals returns starts ends rolls works needs chooses digs steals cleans doubles collects").split()
_DOES.update({v: v[:-1] for v in _VERBS})
_VERB = "|".join(_DOES)
_MANY = re.compile(r"(?<!against )\b(%s) (%s|would|went|rolled)\b(?!')([^.:?]*)" % ("|".join(MANY), _VERB))
_AND = re.compile(r"\b(and|then) (%s)\b" % _VERB)


def listed(names):
    """A, B and C."""
    names = list(names)
    return " and ".join([", ".join(names[:-1])] * (len(names) > 1) + names[-1:])


def many(text):
    """A faction of many people takes the plain verb: "Raiders go first and skip the first draw"."""
    return _MANY.sub(lambda m: "%s %s%s" % (m[1], _DOES.get(m[2], m[2]), _AND.sub(lambda q: "%s %s" % (q[1], _DOES[q[2]]), m[3])), text)


def shown(text):
    """A line of the engine's own words as the card file names things (the log, the questions, the buttons)."""
    text = PAIR.sub(_pair_words, own_words.to_print(text))                       # "+1/+0" is "+1 strike", as the cards say it (Duet, 0.4.13 check)
    text = re.sub(r"(\b[A-Z][A-Za-z-]*s)'s\b", r"\1'", text)   # "Collectors's" is "Collectors'" (Duet, 0.4.7 check)
    text = many(text)
    if PLAIN_COSTS[0]:
        text = plain(text)
    if not KEYWORD_NAMES:
        return text
    text = _reword(text, list(KEYWORD_NAMES.items()))
    for old, new in KEYWORD_NAMES.items():                   # "An Echo of ..." must not become "An Refrain of ..."
        if old[:1].lower() in "aeiou" and new[:1].lower() not in "aeiou":
            text = re.sub(r"\b([Aa])n (%s)" % re.escape(new), r"\1 \2", text, flags=re.I)
    return text


def load_cards(before=False):
    """Every card, by id. before: with the cards in radfall/data/before as they were in older card files, for a game that was left on one."""
    cards = {}
    PLAIN_COSTS[0] = False
    KEYWORD_NAMES.clear()
    FILE_FACTIONS.clear()
    RULES.clear()
    RULES.update(json.loads(json.dumps(DEFAULT_RULES)))
    for path in sorted(glob.glob(os.path.join(DATA, "cards", "*.json"))) + (sorted(glob.glob(os.path.join(DATA, "before", "*.json"))) if before else []):
        d = _load(path)
        if isinstance(d.get("factions"), list):
            FILE_FACTIONS.extend(d["factions"])
        KEYWORD_NAMES.update({k: v for k, v in (d.get("keyword_names") or {}).items() if k != v})
        for k, v in (d.get("rules") or {}).items():
            if isinstance(v, dict) and isinstance(RULES.get(k), dict):
                RULES[k].update(v)
            else:
                RULES[k] = v
        for c in d.get("cards", []):
            c = dict(c)
            c["vault"] = "keys" in c["cost"] or c["type"].startswith(("Vault", "Stockpile"))     # a Stockpile card: opened with Keys
            c["kind"] = c["type"].split("-")[-1]
            c["print"] = c.get("text", "")              # as the file prints it; c["text"] is what the model reads
            c["text"] = braced(own_words.to_reader(c["print"]))      # Gandor v0.4.4: the card says Muscle and "until the turn ends", the model reads its own words
            if c["text"] != c["print"]:
                PLAIN_COSTS[0] = True
            c["effects"] = [dict(e, args=braced(" ".join(map(str, e["args"]))).split(" ")) if e.get("args") else e for e in c.get("effects", [])]
            if KEYWORD_NAMES:                            # the file prints its own words; the engine reads its own, and c["text"] stays as printed
                back = [(v, k) for k, v in KEYWORD_NAMES.items()]
                c["keywords"] = [_reword(k, back) for k in c.get("keywords", [])]
                c["effects"] = [dict(e, args=_reword(" ".join(map(str, e["args"])), back).split(" ") if e.get("args") else e.get("args", [])) for e in c.get("effects", [])]
            cards[c["id"]] = c
    for path in sorted(glob.glob(os.path.join(DATA, "overlays", "*.json"))):
        d = _load(path)
        for cid, fl in d.get("flavor_overlay", {}).items():
            if cid in cards and not cards[cid].get("flavor"):
                cards[cid]["flavor"] = fl
        for cid, fix in d.get("rules_text_fixes", {}).items():
            if cid in cards and fix.get("field") in ("text", "name") and "new" in fix:
                cards[cid][fix["field"]] = fix["new"]
        for cid, name in d.get("renames", {}).items():
            if cid in cards:
                cards[cid]["name"] = name
        for cid, patch in d.get("patches", {}).items():
            if cid in cards:
                cards[cid].update(patch)
    for c in cards.values():
        c["show"] = table_words(c.get("print") or c["text"])       # what the file prints is what the player reads
        c["grants"] = grants(c)
        c["uses"] = uses(c)
        c["blank"] = c["kind"] in ("Tactic", "Plan") and bool(c["effects"]) and all(e["do"] == "text" and not text_ok(c, " ".join(e["args"])) for e in c["effects"])
        c["cbuffs"] = []
        for e in c["effects"]:
            if e["do"] == "text":
                t = " ".join(e["args"])
                for key in ("kw_buff", "gate_buff", "lead_buff", "name_buff", "kw_buff_other", "rad_buff"):
                    m = TEXT[key].match(t)
                    if m:
                        c["cbuffs"].append((key, m.group(1) if key in ("kw_buff", "name_buff", "kw_buff_other") else int(m.group(2)) if key == "rad_buff" else None,
                                            m.group(1) if key == "rad_buff" else m.group(m.lastindex)))
                        break
        c["buffs"] = [e for e in c["effects"] if e["do"] == "buff" and e["on"] in ("static", "laststand")]
    return cards


WORDS = [(r"\{T\}: ", "Use: "), (r"\benters tapped\b", "enters spent"), (r"\bdoesn't untap\b", "doesn't ready"), (r"\bUntap\b", "Ready"), (r"\buntap\b", "ready"),
         (r"\bTap\b", "Spend"), (r"\btap\b", "spend"), (r"\btapped\b", "spent"), (r"\buntapped\b", "ready")]


def table_words(text):
    """The card's rules text in the table's own words (Spend and Ready), for anything a player reads."""
    for a, b in WORDS:
        text = re.sub(a, b, text)
    return text


def derive_factions(cards):
    """{faction: {"resource", "basic" (a Site id), "group", "colour"}}.

    A card file may carry a "factions" list (Gandor's v0.3 does); that is used as written. Any faction that
    only shows up on cards is worked out from them: its resource word from their costs, its basic Site from
    the Site whose whole text adds only that word."""
    fac = {}
    FACTION_ALIAS.clear()
    for f in FILE_FACTIONS:
        for word in (f.get("id"), f.get("was"), f["name"]):
            if word:
                FACTION_ALIAS[str(word).lower()] = f["name"]
        fac[f["name"]] = {"resource": f["resource"], "basic": None, "group": f.get("id", f["name"].lower()), "colour": f.get("colour"),
                          "basic_name": f.get("basic_site"), "plays": f.get("plays", "")}
    for c in cards.values():
        if len(c["factions"]) == 1 and len(c["cost"].get("pips", {})) == 1 and c["factions"][0] not in fac:
            words = set(re.findall(r"\{([A-Za-z][A-Za-z ]*)\}", c.get("cost_text", ""))) - {"X"}
            if len(words) == 1:
                f = c["factions"][0]
                fac[f] = {"resource": words.pop(), "basic": None, "group": c["group"], "colour": None, "basic_name": None, "plays": ""}
    by_word = {v["resource"]: f for f, v in fac.items()}
    by_name = {c["name"]: c["id"] for c in cards.values() if c["kind"] == "Site"}
    for c in cards.values():
        c["makes"], c["enters_tapped"], c["any"], c["rad_on"] = site_makes(c, by_word)
    for f, v in fac.items():
        if v.get("basic_name") in by_name:
            v["basic"] = by_name[v["basic_name"]]
    for c in cards.values():
        if c["kind"] == "Site" and len(c["makes"]) == 1 and not c["any"] and len(c["effects"]) == 1 and fac[c["makes"][0]]["basic"] is None \
                and re.fullmatch(r"(\{T\}|Use): Add one [A-Za-z ]+\.", c["text"].strip()):
            fac[c["makes"][0]]["basic"] = c["id"]
    for f, v in fac.items():
        FACTION_ALIAS.setdefault(f.lower(), f)
        FACTION_ALIAS.setdefault(str(v["group"]).lower(), f)
    return fac


def fac_name(word):
    """The faction's name today, from its id ("hollow"), an old name ("Hollow") or its name. Unknown words come back as given."""
    return FACTION_ALIAS.get(str(word).lower(), word)


def fac_id(factions, name):
    """The faction's id (its group word): the same through every rename, so deck keys and saved decks use it."""
    return str((factions.get(fac_name(name)) or {}).get("group") or name).lower()


def site_makes(c, by_word):
    makes, tapped, anyt, rad_on = [], False, False, None
    for line in c["text"].split("\n"):
        m = re.match(r"(?:\{T\}|Use): Add one (.+?)\.(.*)$", line.strip())
        if not m:
            continue
        what, rest = m.group(1), m.group(2)
        if "any type" in what:
            anyt = True
            rest = what.split(".", 1)[1] + " " + rest if "." in what else rest
        else:
            for w in re.split(r" or |, ", what):
                if w.strip() in by_word and by_word[w.strip()] not in makes:
                    makes.append(by_word[w.strip()])
        if "enters tapped" in rest or "enters spent" in rest:
            tapped = True
        m3 = re.search(r"You lose (\d+) Life", rest)
        if m3:
            c["life_cost"] = int(m3.group(1))
        m4 = re.search(r"Spend it only on (Legends|Rigs)", rest)
        if m4:
            c["only"] = m4.group(1)
        m2 = re.search(r"You get 1 Rad when you add ([A-Za-z]+)", rest)
        if m2 and m2.group(1) in by_word:
            rad_on = by_word[m2.group(1)]
    return makes, tapped, anyt, rad_on


KW = r"(?:Hardened \d+|Irradiate \d+|Rooted|Aloft|Spotter|Outrider|Salvage|Haul)"
GRANT = re.compile(r"^(?:Equipped survivor has )?(%s(?:(?:, | and |\. )%s)*)\.$" % (KW, KW))
GRANT_LEAD = re.compile(r"^((?:%s\. )+)" % KW)             # "Hardened 1. Equipped survivor can't ...": the keywords at the front still count

WANTS_BODY = re.compile(r"number of survivors you control|copy of target survivor you control|extra Fight step|ready all survivors you control"
                        r"|enters play, target survivor you control gets \+\d+/\+\d+\.", re.I)      # what a Rig put to work after the fight could still be good for
CREW_LESS = re.compile(r"^Rigs you control have Crew (\d+) less(?: \(minimum 1\))?\.$")


def grants(c):
    """Keywords a Gear hands to the survivor wearing it."""
    out = []
    if c["kind"] == "Gear":
        for e in c["effects"]:
            if e["do"] == "text":
                m = GRANT.match(" ".join(e["args"])) or GRANT_LEAD.match(" ".join(e["args"]))
                if m:
                    out += re.findall(KW, m.group(1))
    return out


RETURN = re.compile(r"^Return (a|target|up to two|up to three) (survivor|Gear) cards? from your discard pile to your hand\.$")

SWEEP = re.compile(r"^Destroy all survivors, Gear and Rigs\.(?: Each player gets (\d+) Rads\.)?$")

TEXT = {   # lines the engine carries out though the card file leaves them as plain text
    "lose_life": re.compile(r"^Each opponent loses (\d+) Life(?: and you gain (\d+) Life)?\.$"),
    "counter_self": re.compile(r"^Put a \+1/\+1 counter on this\.$"),
    "jam_all": re.compile(r"^Jam (\d+) on each Gear, Rig and Outpost (?:your opponents control|target opponent controls)\.$"),
    "unrust": re.compile(r"^Remove (a|all) Rust counters? from target Gear, Rig or Outpost(?: you control)?\.$"),
    "break_kit": re.compile(r"^Destroy target (Seized )?Gear(?:, Rig or Outpost| or Rig)( with a Rust counter on it)?\.(?: Make (\d+) Shards?\.)?$"),
    "alone": re.compile(r"^it gets ([+-]\d+/[+-]\d+) until end of turn\.$"),
    "shard_less": re.compile(r"^Cards you cast with Shardcast cost (\d+) fewer Shards? \(minimum 1\)\.$"),
    "two_echoes": re.compile(r"^You may have two Echoes waiting instead of one\.$"),
    "no_scrub": re.compile(r"^Rust counters can't be scrubbed off by paying\.$"),
    "scrub_more": re.compile(r"^Your opponents pay \{1\} more to scrub off a Rust counter\.$"),
    "all_purge": re.compile(r"^Each player Purges (\d+|all Rads)\.(?: You gain 1 Life per Rad removed this way\.| Destroy each survivor with Irradiate or Glow\.)?$"),
    "terraform": re.compile(r"^Put three basic Sites from your deck into play (?:untapped|ready)\.$"),
    "long_walk": re.compile(r"^Return all survivors to their owners' hands\. Take an extra turn after this one\.$"),
    "archive": re.compile(r"^Search your deck for any three cards and put them in your hand\. Shuffle\. You get (\d+) Rads\.$"),
    "crew_more": re.compile(r"^Your opponents' Rigs have Crew (\d+) more\.$"),
    "no_rig_block": re.compile(r"^Can't be blocked by Rigs\.$"),
    "break_dig": re.compile(r"^Whenever you break a Shard, Dig (\d+) more\.$"),
    "tactic_tax": re.compile(r"^The first Tactic each opponent casts each turn costs \{(\d+)\} more\.$"),
    "double_rust": re.compile(r"^Double the Rust counters on each Gear, Rig and Outpost target opponent controls\.$"),
    "echo_next": re.compile(r"^(?:Pay \{(\d+)\}: t|T)he next (survivor|Tactic or Plan|card) you cast this turn gains Echo\.$"),
    "anthem": re.compile(r"^Until end of turn, every card you cast gains Echo, and up to (\w+) of your Echoes may wait at once\.$"),
    "pay_use": re.compile(r"^Pay \{(\d+)\}: (draw a card|Purge (\d+)|make (\d+) Shards?|you get (\d+) Keys?\. Once per game|Jam (\d+) on target Gear or Rig an opponent controls\. Use this only in your Main step)\.$"),
    "kw_buff": re.compile(r"^Survivors (?:you control )?with (Hardened|Outrider|Spotter|Irradiate|Aloft|Rooted|Glow)(?: you control)? get ([+-]\d+/[+-]\d+)\.$"),
    "name_buff": re.compile(r"^([A-Z][A-Za-z' -]+?)s you control get ([+-]\d+/[+-]\d+)\.$"),
    "gate_buff": re.compile(r"^Survivors you control get ([+-]\d+/[+-]\d+) while you control this and it is your Gate\.$"),
    "lead_buff": re.compile(r"^Other survivors you control get ([+-]\d+/[+-]\d+) while equipped survivor attacks\.$"),
    "gear_less": re.compile(r"^(?:Your Gear costs|Gear you cast costs) \{(\d+)\} less\.(?: Whenever a Gear you control is destroyed, put a Scrap token into play\.| Whenever you cast Gear, gain (\d+) Life\.)?$"),
    "spell_tax": re.compile(r"^Toll (\d+): the first spell each opponent casts each turn costs \{\d+\} more\.$"),
    "sac_use": re.compile(r"^Sacrifice a Gear: draw (?:a|(\d+)) cards?\.$"),
    "debt_off": re.compile(r"^Remove a Debt counter from yourself\.$"),
    "debt_draw": re.compile(r"^Draw a card, then put a Debt counter on yourself\.$"),
    "unblocked_if_equipped": re.compile(r"^If it's equipped, it can't be blocked this turn\.$"),
    "debt_bleed": re.compile(r"^Target opponent loses 1 Life for each Debt counter on them\.$"),
    "scraps": re.compile(r"^Put (two|three) Scrap tokens into play\.$"),
    "rig_token": re.compile(r"^Put a (\d+)/(\d+) Rig token ([A-Z][A-Za-z' -]+) with Crew (\d+) into play\.$"),
    "gain_outrider": re.compile(r"^It gains Outrider until end of turn\.$"),
    "shrink_others": re.compile(r"^Each other survivor gets ([+-]\d+/[+-]\d+) until end of turn\.$"),
    "look_hand": re.compile(r"^Look at (?:target opponent's|an opponent's|target player's) hand\.$"),
    "look_top": re.compile(r"^Look at the top card of target player's deck\. You may put it on the bottom\.$"),
    "toll_spell": re.compile(r"^Toll (\d+) on target spell\.$"),
    "unless_pays": re.compile(r"^Unless its controller pays \{(\d+)\}\.$"),
    "seized_pump": re.compile(r"^This gets \+(\d+)/\+(\d+) for each Seized Gear, Rig and Outpost your opponents control\.$"),
    "rust_sap": re.compile(r"^Survivors your opponents control get -(\d+)/-(\d+) for each Rust counter on Gear attached to them\.$"),
    "kill_seized": re.compile(r"^Destroy target Seized Gear or Rig that isn't a Relic\.$"),
    "free_crew": re.compile(r"^Crew a Rig you control without (?:tapping|spending) another survivor\.$"),
    "strikes_first": re.compile(r"^(?:Equipped survivor|This) deals damage first in fights\.$"),
    "attack_tax": re.compile(r"^Survivors your opponents control can't attack you unless their controller pays \{(\d+)\} for each\.$"),
    "enter_tax": re.compile(r"^Toll (\d+): spells your opponents cast cost \{\d+\} more the turn this enters\.$"),
    "temp_control": re.compile(r"^Gain control of target (Gear|survivor with Power (\d+) or less) until end of turn\.( Untap it\.)?( It gains Outrider\.)?$"),
    "debt_drain": re.compile(r"^Each opponent with a Debt counter loses (\d+) Life and you gain (\d+) Life\.$"),
    "ledger": re.compile(r"^Each opponent with (\d+) or more Debt counters loses the game\. Each other opponent gets (\d+) Debt counters\.$"),
    "debt_scrap": re.compile(r"^Each opponent with Debt counters gives you one Scrap token\.$"),
    "debt_rads": re.compile(r"^Target opponent gets 1 Rad for each Debt counter on them\.$"),
    "rad_bleed": re.compile(r"^Each opponent with (\d+) or more Rads loses (\d+) Life\.$"),
    "no_attacks": re.compile(r"^Survivors can't attack this turn\.$"),
    "tithe": re.compile(r"^Each opponent sacrifices a Gear or Outpost\.$"),
    "open_anyway": re.compile(r"^You may open Stockpile cards even while your Chief is not in play\.$"),
    "keys_less": re.compile(r"^Your Stockpile cards cost (\d+) fewer Keys? \(minimum 1\)\.$"),
    "seized_draw": re.compile(r"^Draw a card if an opponent controls a Seized Gear, Rig or Outpost\.$"),
    "seized_bleed": re.compile(r"^Each opponent who controls a Seized Gear, Rig or Outpost loses (\d+) Life\.$"),
}

MORE = {   # 0.4.17 (GEM-691): the lines the table used to skip. The engine runs each in radfall/lines.py, or reads it where it matters.
    # Rads
    "no_rads_self": r"(?:Hardened \d+\. )?(?:Equipped survivor c|C)an't get Rads\.",
    "not_opened": r"A card you open from the Stockpile does not count\.",
    "rads_less": r"(?:Hardened \d+\. )?While this is worn, each time you would get Rads, you get (\d+) less\.",
    "no_rads_attacks": r"Equipped survivor's controller can't get Rads from its attacks\.",
    "no_rads_all": r"Its controller can't get Rads\.",
    "rad_ward": r"Prevent the next Rads you would get this turn\.",
    "rad_life": r"Whenever an opponent gets Rads, you gain that much Life\.",
    "rad_hurt": r"Whenever an opponent gets 1 or more Rads, they lose that much Life\.",
    "cellar": r"You can't lose the game for having 10 or more Rads while you control this\. At the start of your turn, if you have 10 or more Rads, sacrifice a survivor\.",
    "rad_buff": r"Survivors you control get ([+-]\d+/[+-]\d+) for every (\d+) Rads you have\.",
    "rad_shot": r"Remove (\d+) Rads? from yourself: deal (\d+) damage to any target\.",
    "rad_draw": r"Remove (\d+) Rads? from yourself: draw a card\.",
    "rad_grow": r"Remove up to (\d+) Rads from yourself\. Put that many \+1/\+1 counters on this\.",
    "rad_seer": r"Look at the top card of your deck\. You may get 1 Rad to put it in your hand\.",
    "rad_kill": r"Destroy target survivor\. Its controller gets Rads equal to its Power\.",
    "overload": r"Deal X damage to each survivor and each player\. You get X Rads\.",
    "green_sky": r"Each opponent gets Rads equal to the number of survivors you control\.",
    "debt_rad": r"Opponents may remove a Debt counter by getting 1 Rad\.",
    # who can be aimed at, and who can block
    "no_tactics": r"Equipped survivor can't be targeted by opponents' Tactics\.",
    "shield": r"The first Tactic that targets equipped survivor each turn is cancelled\.",
    "no_spotters": r"It can't be blocked by survivors with Spotter this turn\.",
    "no_big_block": r"Can't be blocked by survivors with Power (\d+) or more\.",
    "unblock_mine": r"Target survivor you control can't be blocked and can't be targeted this turn\.",
    "unblock_attacker": r"Target attacking survivor can't be blocked this turn\.",
    "wind_wall": r"Survivors with Aloft deal (\d+) less damage to you and your survivors\.",
    # strike, guard and Outrider
    "kw_buff_other": r"Other survivors you control with (Hardened|Outrider|Spotter|Irradiate|Aloft|Rooted|Glow) get ([+-]\d+/[+-]\d+)\.",
    "all_outrider": r"Survivors you control gain Outrider until end of turn\.",
    "one_outrider": r"Target survivor gains Outrider until end of turn and gets ([+-]\d+/[+-]\d+)\.",
    "extra_fight": r"Take an extra Fight step after this one this turn\. (?:Untap|Ready) all survivors you control\.",
    "sac_pump": r"Sacrifice this: target survivor gets ([+-]\d+/[+-]\d+) until end of turn\. You get (\d+) Rads?\.",
    "rig_wakes": r"Target Rig becomes a survivor until end of turn without being crewed\.",
    "ready_rig": r"(?:Untap|Ready) target Rig\.",
    # resources that wait for you until the turn ends
    "sac_self_add": r"Sacrifice this: add (one|two|three) ([A-Z][a-z]+)\.",
    "sac_gear_add": r"Sacrifice a Gear: add (one|two|three) ([A-Z][a-z]+|of any one resource)\.",
    "rad_add": r"You get (\d+) Rad: add (one|two|three) ([A-Z][a-z]+)\.",
    "add_any": r"Add (three|six) (?:of any one resource|resources of any one type)\.(?: You get (\d+) Rad\.)?",
    "scrap_two": r"Scrap tokens you control (?:tap|spend) for two resources\.",
    # locked away, brought back, copied, given up
    "lock_small": r"Exile each survivor with Power (\d+) or less your opponents control until this leaves play\.",
    "lock_kit": r"Exile target Gear or Outpost until this leaves play\.",
    "lock_attacker": r"Exile target attacking survivor\. Its controller may return it to play at the end of the turn, (?:tapped|spent)\.",
    "lock_glowing": r"Exile target survivor with Irradiate or Glow\. Its controller Purges (\d+)\.",
    "bring_back": r"Return up to (one|two|three) survivor cards from your discard pile to play\.",
    "coffin": r"Return equipped survivor to play under your control (?:at end of turn|at the end of the turn|when the turn ends)\.",
    "to_hand": r"Return this to your hand\.",
    "top_deck": r"Return target survivor card from your discard pile to the top of your deck\.",
    "copy_gear": r"Put a token copy of target Gear you control into play\.",
    "copy_surv": r"Put a token copy of target survivor you control into play\.",
    "copy_again": r"Put another one in at the start of your next turn\.",
    "sac_surv": r"Sacrifice a survivor: Scrounge (\d+)\.",
    "salvage_grow": r"Whenever a survivor you control with Salvage dies, put a \+1/\+1 counter on \w+\.",
    "seed": r"Lock this card away with a Seed counter on it\. At the start of your turn, if it has (\d+) Seed counters and you have (\d+) or more Life, you win\. Otherwise add a Seed counter\.",
    "mile": r"If survivors you control dealt combat damage to every opponent this turn, put a Mile counter on this\. Otherwise remove all Mile counters from it\.",
    "mile_win": r"If this has (\d+) or more Mile counters, you win the game\.",
    # Rust
    "move_rust": r"Move a Rust counter from one Gear, Rig or Outpost to another\.",
    "break_rusty": r"Destroy target Gear, Rig or Outpost with a Rust counter on it\. It can't be a Relic\.",
    "works_stop": r"Jam (\d+) on each Gear, Rig and Outpost your opponents control\. Each of them with a Rust counter is Seized until your next turn\.",
    "wreck_scrap": r"Whenever a Gear or Rig an opponent controls is destroyed, put a Scrap token into play\.",
    # decks, hands, deals
    "rearrange": r"Look at the top (\d+) cards of target player's deck and rearrange them\.",
    "look_each": r"Look at the top card of each opponent's deck\. You may put any of them on the bottom\.",
    "peek_own": r"You may look at the top card of your deck any time\.",
    "peek_theirs": r"Your opponents play with the top card of their decks face up\.",
    "auction": r"(?:At the start of your first Main step, r|R)eveal the top card of each player's deck\. You may cast one of them this turn, paying \{(\d+)\} more\.( The other player's card may be paid for with any resource\.)?",
    "trade": r"Each player may trade one card from hand with you\.",
    "gifts": r"Each player may give you a card from hand\. For each who does, they draw (\d+)\. For each who doesn't, you draw (\d+)\.",
    "life_back": r"Its controller gains (\d+) Life\.",
    "free_open": r"You may open one card in your Stockpile this turn without paying Keys\.",
    "hand_size": r"Each player's maximum hand size is (\d+)\.",
    "vending": r"Pay \{(\d+)\}: draw a card\. Then roll a d6\. On 1, sacrifice this\.",
    # what the other side must pay
    "gate_tax2": r"Opponents' survivors attacking you cost \{(\d+)\} each\.",
    "gate_ready": r"While this is ready, opponents' survivors attacking you cost \{(\d+)\} each\.",
    "debt_toll": r"Each opponent with Debt counters pays Toll (\d+) on every spell this turn\.",
    "unless_gear": r"Unless its controller gives you a Gear\.",
    "rad_bar": r"Each opponent with (\d+) or more Rads can't cast spells with mana value (\d+) or more\.",
    "spell_cut": r"Whenever an opponent casts a spell, they pay \{(\d+)\} or you draw a card\.",
    "weather": r"At the start of each turn, its active player chooses a Weather: Still Air .*",
}
MORE = {k: re.compile("^" + v + "$") for k, v in MORE.items()}
TEXT["unblocked_if_equipped"] = re.compile(r"^(?:If it's equipped, it can't be blocked this turn|It can't be blocked if it's equipped)\.$")
TEXT["strikes_first"] = re.compile(r"^(?:(?:Equipped survivor|This) deals damage|Deals its damage) first in fights\.$")
TEXT.update(MORE)
NUMBER = {"one": 1, "two": 2, "three": 3, "six": 6}


def more_line(t):
    """(key, match) for one of the 0.4.17 lines, or (None, None)."""
    for k, rx in MORE.items():
        m = rx.match(t)
        if m:
            return k, m
    return None, None


SUPPORTED_TEXT = tuple(r.pattern for r in TEXT.values()) + (GRANT.pattern + "#gear", CREW_LESS.pattern, RETURN.pattern, SWEEP.pattern,r"^Add one .+\.( This enters (?:tapped|spent)\.)?( You get 1 Rad when you add [A-Za-z]+\.)?$", r"^Put a Scrap token into play\.$")


def text_ok(c, t):
    for p in SUPPORTED_TEXT:
        if p.endswith("#gear"):
            if c["kind"] == "Gear" and re.match(p[:-5], t):
                return True
        elif re.match(p, t):
            return True
    return False


def _new_use(c, t):
    """A 0.4.17 ability as its price and its effect. "price": what is given up besides resources: {"rads_off": n}, {"rads": n}, {"self": 1}, {"gear": 1}, {"surv": 1}."""
    k, m = more_line(t)
    do = lambda what, *a: {"on": "tap", "do": what, "args": [str(x) for x in a]}
    if k == "rad_shot":
        return {"price": {"rads_off": int(m.group(1))}, "effect": do("damage", m.group(2), "any")}
    if k == "rad_draw":
        return {"price": {"rads_off": int(m.group(1))}, "effect": do("draw", 1)}
    if k == "rad_add":
        return {"price": {"rads": int(m.group(1))}, "effect": do("loose", NUMBER[m.group(2)], m.group(3))}
    if k == "sac_self_add":
        return {"price": {"self": 1}, "effect": do("loose", NUMBER[m.group(1)], m.group(2))}
    if k == "sac_gear_add":
        return {"price": {"gear": 1}, "effect": do("loose", NUMBER[m.group(1)], "any" if m.group(2).startswith("of any") else m.group(2))}
    if k == "add_any":
        return {"effect": do("loose", NUMBER[m.group(1)], "any"), "then": [do("rads", m.group(2), "self")] if m.group(2) else []}
    if k == "sac_pump":
        return {"price": {"self": 1}, "effect": do("pump", m.group(1), "surv", "eot"), "then": [do("rads", m.group(2), "self")], "keep_ready": True}
    if k == "sac_surv":
        return {"price": {"surv": 1}, "effect": do("scrounge", m.group(1))}
    if k == "vending":
        return {"cost": int(m.group(1)), "effect": do("text", *t.split(" ")), "words": "draw a card, then roll a d6; on a 1 it breaks"}
    if k in ("rig_wakes", "move_rust", "top_deck", "rearrange"):
        return {"effect": do("text", *t.split(" "))}
    return None


def uses(c):
    """The "Use:" abilities of a card the engine can run: [{"cost", "effect", "main_only", "once", "words"}]."""
    out = []
    for e in c["effects"]:
        t = " ".join(map(str, e["args"]))
        if e["do"] == "text" and (e["on"] == "tap" or TEXT["sac_pump"].match(t)):
            u = _new_use(c, t)
            if u:
                out.append(dict({"cost": 0, "main_only": False, "once": False, "words": t.rstrip(".")[0].lower() + t.rstrip(".")[1:]}, **u))
                continue
        if e["on"] != "tap":
            continue
        if e["do"] != "text":
            out.append({"cost": 0, "effect": e, "main_only": False, "once": False, "words": None})
            continue
        t = " ".join(e["args"])
        m = TEXT["pay_use"].match(t)
        if m:
            what = m.group(2)
            eff = ({"do": "draw", "args": ["1"]} if what.startswith("draw") else {"do": "purge", "args": [m.group(3)]} if m.group(3) else
                   {"do": "shard", "args": [m.group(4)]} if m.group(4) else {"do": "keys", "args": [m.group(5)]} if m.group(5) else {"do": "jam", "args": [m.group(6), "their_gear_rig"]})
            out.append({"cost": int(m.group(1)), "effect": dict(eff, on="tap"), "main_only": bool(m.group(6)), "once": bool(m.group(5)), "words": t.rstrip(".")})
            continue
        m = TEXT["toll_spell"].match(t)
        if m:
            out.append({"cost": 0, "effect": {"on": "tap", "do": "toll", "args": [m.group(1)]}, "main_only": False, "once": False, "toll": int(m.group(1)),
                        "words": "Toll %s on it" % m.group(1)})
            continue
        if TEXT["temp_control"].match(t):
            out.append({"cost": 0, "effect": e, "main_only": True, "once": False, "words": t.rstrip(".")[0].lower() + t.rstrip(".")[1:]})
            continue
        m = TEXT["sac_use"].match(t)
        if m:
            out.append({"cost": 0, "effect": {"on": "tap", "do": "draw", "args": [m.group(1) or "1"]}, "main_only": False, "once": False, "sac": True,
                        "words": "give up a Gear, draw %s" % (m.group(1) or "1")})
            continue
        if any(TEXT[k].match(t) for k in ("debt_off", "look_hand", "look_top", "unrust", "seized_draw")):
            out.append({"cost": 0, "effect": e, "main_only": False, "once": False, "words": t.rstrip(".")[0].lower() + t.rstrip(".")[1:]})
            continue
        m = TEXT["echo_next"].match(t)
        if m:
            out.append({"cost": int(m.group(1) or 0), "effect": {"on": "tap", "do": "echo_next", "args": [m.group(2)]}, "main_only": True, "once": False,
                        "words": "the next %s you cast this turn gains Echo" % m.group(2)})
    return out


def unsupported_bits(c):
    """The lines of a card's text the engine does not carry out yet (it still plays as the rest of the card)."""
    out = []
    for e in c["effects"]:
        if e["do"] == "text":
            t = " ".join(e["args"])
            if not text_ok(c, t):
                out.append(t)
    for k in c["keywords"]:
        if k.split(" ")[0] in ("Toll",):
            out.append("keyword " + k)
    return out


def self_rads(c):
    """Rads this card gives its own player: when it arrives, and each turn after."""
    once = sum(int(k.split(" ")[-1]) for k in c["keywords"] if k.startswith("Glow "))
    each = 0
    for e in c["effects"]:
        if e["do"] == "rads" and len(e["args"]) > 1 and e["args"][1] == "self":
            if e["on"] == "upkeep":
                each += int(e["args"][0])
            else:
                once += int(e["args"][0])
    return once, each


def mv(c):
    return c["cost"].get("mv", 0) if not c["vault"] else 0


def build_deck(faction, cards, factions):
    """A legal Citadel (weight 32 or less) and a 50-card main deck for one faction, favouring cards the engine fully runs."""
    mine = [c for c in cards.values() if c["factions"] == [faction] and not c["vault"]]
    neutral = [c for c in cards.values() if not c["factions"] and not c["vault"] and c["kind"] != "Site"]
    full = lambda c: (0 if not unsupported_bits(c) else 1) + 3 * self_rads(c)[1] + (1 if self_rads(c)[0] >= 2 else 0)
    legends = [c for c in mine if c["type"] == "Legend"]
    pick = lambda pool, key: sorted(pool, key=key)[0] if pool else None
    rank = {"M": 0, "R": 1, "U": 2, "C": 3, "B": 4}
    chief = pick([c for c in legends if c["rarity"] in ("M", "R")] or legends, lambda c: (full(c), rank[c["rarity"]], mv(c)))
    lieut = pick([c for c in legends if c is not chief and c["rarity"] == "R"] or [c for c in legends if c is not chief], lambda c: (full(c), mv(c)))
    warden = pick([c for c in legends if c not in (chief, lieut) and c["rarity"] == "U"] or [c for c in legends if c not in (chief, lieut)],
                  lambda c: (full(c), mv(c)))
    gear = sorted([c for c in mine if c["type"] == "Gear"], key=lambda c: (full(c), mv(c)))
    outposts = sorted([c for c in mine + neutral if c["type"] == "Outpost"], key=lambda c: (full(c), mv(c)))
    rigs = sorted([c for c in mine + neutral if c["type"] == "Rig"], key=lambda c: (full(c), mv(c)))
    icon = pick([c for c in mine if c["type"] == "Icon"], lambda c: mv(c))
    sites = [c for c in cards.values() if c["kind"] == "Site" and faction in c.get("makes", []) and c["id"] != factions[faction]["basic"]]
    sites.sort(key=lambda c: (c["enters_tapped"], c.get("rad_on") is not None, len(unsupported_bits(c)), c["id"]))
    cit = {"chief": chief, "lieutenant": lieut, "warden": warden, "relic1": gear[0] if gear else None, "relic2": gear[1] if len(gear) > 1 else None,
           "kit": gear[2] if len(gear) > 2 else None, "rig": rigs[0] if rigs else None, "banner1": outposts[0] if outposts else None,
           "banner2": outposts[1] if len(outposts) > 1 else None, "icon": icon}
    weight = lambda: sum(mv(c) for c in cit.values() if c)
    # trim to the weight cap: swap the dearest swappable card for a cheaper one of its kind, else drop a banner
    guard = 0
    while weight() > 32 and guard < 20:
        guard += 1
        if cit["chief"] and guard == 1:
            alt = sorted([c for c in legends if c not in (lieut, warden) and c["rarity"] in ("M", "R")], key=mv)
            if alt and mv(alt[0]) < mv(cit["chief"]):
                cit["chief"] = alt[0]
                continue
        for slot in ("banner2", "banner1", "kit"):
            if cit[slot]:
                cit[slot] = None
                break
    used = {c["id"] for c in cit.values() if c}
    pool = [c for c in mine + neutral if c["id"] not in used and c["type"] not in ("Legend", "Icon") and c["kind"] != "Site"]
    pool.sort(key=lambda c: (full(c), rank.get(c["rarity"], 3) if c["rarity"] != "C" else 1.5, c["id"]))
    want = [("Survivor", 1, 2, 4), ("Survivor", 3, 3, 3), ("Survivor", 4, 4, 2), ("Survivor", 5, 9, 1), ("Tactic", 0, 9, 3), ("Plan", 0, 9, 1),
            ("Gear", 0, 9, 1), ("Outpost", 0, 9, 1)]
    main = []
    for typ, lo, hi, n in want:
        got = [c for c in pool if c["type"] == typ and lo <= mv(c) <= hi and c["id"] not in main][:n]
        main += [c["id"] for c in got]
    for c in pool:                                 # fill to 16 different cards if a faction is thin
        if len(main) >= 16:
            break
        if c["id"] not in main:
            main.append(c["id"])
    basic = factions[faction]["basic"]
    deck = [i for i in main[:16] for _ in (0, 1)] + [basic] * (50 - 2 * len(main[:16]))
    vault = sorted([c for c in cards.values() if c["vault"] and (not c["factions"] or faction in c["factions"])], key=lambda c: (full(c), c["cost"].get("keys", 1)))
    return {"name": "%s starter" % faction, "faction": faction, "built_by": "the game (no deck list on file)",
            "citadel": {k: (v["id"] if v else None) for k, v in cit.items()},
            "gate": sites[0]["id"] if sites else basic, "well": sites[1]["id"] if len(sites) > 1 else basic,
            "vault_chosen": [c["id"] for c in vault[:2]], "main": deck}


def default_vault(faction, cards):
    vault = sorted([c for c in cards.values() if c["vault"] and (not c["factions"] or faction in c["factions"])],
                   key=lambda c: (1 if unsupported_bits(c) else 0, c["cost"].get("keys", 1), c["id"]))
    return [c["id"] for c in vault[:2]]


def from_list(d, cards):
    """One of Gandor's deck entries (card names, relics and banners as lists) as the engine's deck."""
    by_name = {c["name"]: c["id"] for c in cards.values()}
    cit = d["citadel"]
    relics, banners = list(cit.get("relics", [])) + [None, None], list(cit.get("banners", [])) + [None, None]
    slots = {"chief": cit.get("chief"), "lieutenant": cit.get("lieutenant"), "warden": cit.get("warden"), "relic1": relics[0], "relic2": relics[1],
             "kit": cit.get("kit"), "rig": cit.get("rig"), "banner1": banners[0], "banner2": banners[1], "icon": cit.get("icon")}
    missing = [n for n in list(slots.values()) + list(d.get("ground", [])) + [m["name"] for m in d["main"]] if n and n not in by_name]
    ground = [by_name.get(n) for n in d.get("ground", [])] + [None, None]
    two = {"factions": [fac_name(f) for f in d["factions"]]} if d.get("factions") else {}
    return {**two, "name": "%s starter" % d["faction"], "faction": d["faction"], "key": (d.get("faction_id") or d["faction"]).lower(), "built_by": "Gandor (decks_eight_GAN_v1)",
            "citadel": {s: by_name.get(n) for s, n in slots.items()}, "gate": ground[0], "well": ground[1],
            "vault_chosen": [by_name[n] for n in d.get("vault", []) if n in by_name] or default_vault(d["faction"], cards),
            "main": [by_name[m["name"]] for m in d["main"] if m["name"] in by_name for _ in range(m["count"])], "missing": missing}


def deck_name(d):
    """Whose Citadel it is, in words: "Raiders", or "Raiders & Weirborn" for a pair."""
    return " & ".join(d.get("factions") or [d["faction"]])


def my_key(factions, d):
    """What a deck of your own is kept under: one for each faction, and one for each pair."""
    return "my-" + "+".join(fac_id(factions, f) for f in (d.get("factions") or [d["faction"]]))


def partners(cards, faction):
    """The factions this one can work with: those it has pair cards with (rules, section 4)."""
    return sorted({f for c in cards.values() if len(c["factions"]) == 2 and faction in c["factions"] for f in c["factions"]} - {faction})


def load_pairs(cards, trouble=None):
    """The ready-made pair decks, by the key "pair-hollow+road". One that names a card that is gone is left out."""
    got = {}
    for path in sorted(glob.glob(os.path.join(DATA, "pairs", "*.json"))):
        try:
            decks = list(_load(path)["decks"])
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            decks = None
        bad = 0
        for one in decks or []:                              # one that won't do is left out by itself (NetRunner, 0.4.25: it took every deck after it along)
            try:
                d = from_list(one, cards)
                if d["missing"] or check_deck(d, cards):
                    raise ValueError(deck_name(d))
                d["key"], d["name"], d["built_by"] = "pair-" + d["key"], "%s, together" % deck_name(d), "the pair list in radfall/data/pairs"
                got[d["key"]] = d
            except (OSError, ValueError, KeyError, TypeError, AttributeError):
                bad += 1
        if trouble is not None and (decks is None or bad):
            trouble.append("The pair decks in %s did not read, and were left out." % os.path.basename(path) if decks is None or bad == len(decks)
                           else "%d of the %d pair decks in %s did not read, and %s left out." % (bad, len(decks), os.path.basename(path), "was" if bad == 1 else "were"))
    return got


def load_decks(cards, factions, trouble=None):
    """Every deck on file. One that won't read, or names a card that is gone, is left out and its file is left alone;
    trouble (a list) gets a sentence for each (GEM-580)."""
    decks = {}
    trouble = [] if trouble is None else trouble
    for path in sorted(glob.glob(os.path.join(DATA, "decks", "*.json"))):
        name = os.path.basename(path)
        try:
            d = _load(path)
            if isinstance(d.get("decks"), list):
                for one in d["decks"]:
                    deck = from_list(one, cards)
                    decks[deck["key"]] = deck
                continue
            d["faction"] = fac_name(d.get("faction", ""))          # a deck saved under a faction's old name still loads
            key = d.get("key") or name[:-5]
            if key.startswith("my-"):
                d["factions"] = [fac_name(f) for f in d.get("factions") or [d["faction"]]]
                key = d["key"] = my_key(factions, d)
            ids = list(d["main"]) + [i for i in d["citadel"].values() if i] + [i for i in (d.get("gate"), d.get("well")) if i] + list(d.get("vault_chosen") or [])
            gone = sorted({str(i) for i in ids if i not in cards})
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            trouble.append("The saved deck %s is damaged and was left out. The file is still in radfall/data/decks." % name)
            continue
        if gone or not d["citadel"].get("chief") or d["faction"] not in factions:
            trouble.append("The saved deck %s was left out: %s." % (name, "it names %d card%s this version doesn't have" % (len(gone), "" if len(gone) == 1 else "s") if gone else "it has no Chief or no faction"))
            continue
        decks[key] = d
    have = {d["faction"] for d in decks.values()}
    for f in factions:
        if f not in have and factions[f]["basic"] and sum(1 for c in cards.values() if c["factions"] == [f]) >= 20:
            decks[fac_id(factions, f)] = build_deck(f, cards, factions)
    return decks


def check_deck(deck, cards):
    """Problems with a deck list, as sentences. Empty means legal."""
    out = []
    cit = [cards[i] for i in deck["citadel"].values() if i]
    w = sum(mv(c) for c in cit)
    if w > 32:
        out.append("Citadel weight is %d; the cap is 32." % w)
    if len(deck["main"]) != 50:
        out.append("The main deck has %d cards; it needs 50." % len(deck["main"]))
    basics = {c["id"] for c in cards.values() if c["kind"] == "Site" and (c["rarity"] == "B" or (len(c.get("makes", [])) == 1 and not c["any"] and len(c["effects"]) == 1))}
    out += ["The deck list names a card the card file does not have: %s." % n for n in deck.get("missing", [])]
    for i in set(deck["main"]):
        if i not in cards:
            out.append("Unknown card %s." % i)
        elif cards[i]["type"] in ("Legend", "Icon") and deck["main"].count(i) > 1:
            out.append("%s is a Legend: one copy only." % cards[i]["name"])
        elif deck["main"].count(i) > 2 and i not in basics:
            out.append("%d copies of %s; the limit is 2." % (deck["main"].count(i), cards[i]["name"]))
        elif cards[i]["factions"] and not set(cards[i]["factions"]) <= {deck["faction"]} | set(deck.get("factions", [])):
            out.append("%s is not a %s card." % (cards[i]["name"], deck["faction"]))
    want = {"chief": ("Legend", "RM", "a rare or mythic Legend"), "lieutenant": ("Legend", "R", "a rare Legend"), "warden": ("Legend", "U", "an uncommon Legend"),
            "relic1": ("Gear", "", "a Gear"), "relic2": ("Gear", "", "a Gear"), "kit": ("Gear Outpost", "", "a Gear or an Outpost"), "rig": ("Rig", "", "a Rig"),
            "banner1": ("Outpost", "", "an Outpost"), "banner2": ("Outpost", "", "an Outpost"), "icon": ("Icon", "", "an Icon")}
    for slot, i in deck["citadel"].items():
        if i and i in cards and slot in want:
            c = cards[i]
            kinds, rar, words = want[slot]
            if c["type"] not in kinds.split() or (rar and c["rarity"] not in rar):
                out.append("The %s must be %s; %s is not." % (slot.rstrip("12").replace("kit", "Chief's Kit"), words, c["name"]))
    ground = [cards[i] for i in (deck.get("gate"), deck.get("well")) if i in cards]
    if sum(1 for c in ground if c["id"] in basics) > 1:
        out.append("The Gate and the Well can't both be basic Sites.")
    if any(c["kind"] != "Site" for c in ground):
        out.append("The Gate and the Well must be Sites.")
    for i in deck["citadel"].values():
        if i and i in deck["main"]:
            out.append("%s is in the Citadel and the main deck." % cards[i]["name"])
    return out


DO_WORDS = {"text", "buff", "gain_life", "draw", "dig", "damage", "token", "pump", "purge", "rads", "tapx", "scrounge", "jam", "shard", "keys", "steal", "counter",
            "untap", "bounce", "debt", "destroy", "discard", "heal", "sac", "echo_next"}
ON_WORDS = {"cast", "static", "enter", "tap", "upkeep", "main", "attack", "hit", "die", "echo", "block", "laststand", "ally_alone", "end"}
KEY_WORDS = {"Hardened", "Spotter", "Outrider", "Glow", "Salvage", "Aloft", "Irradiate", "Rooted", "Echo", "Haul", "Shardcast", "Debt", "Ambush", "Toll"}
AIM_WORDS = {"damage": (1, {"any", "surv", "attacker", "each_opp", "opp", "all_surv", "all_their", "their"}), "pump": (1, {"own", "surv", "all_own", "this", "eot"}),
             "buff": (1, {"own", "surv", "all_own", "this", "eot"}), "rads": (1, {"self", "opp", "each_opp"}), "heal": (1, {"own"}),
             "tapx": (0, {"surv", "their", "attacker", "all_their"}), "untap": (0, {"all_own", "rig", "own", "surv"}), "bounce": (0, {"surv", "their", "all_their"}),
             "destroy": (0, {"surv", "gear", "outpost", "rig"}), "steal": (0, {"gear", "outpost", "rig", "surv"}), "sac": (0, {"gear"}),
             "jam": (1, {"their_kit", "their_gear_rig"}), "discard": (1, {"self", "opp", "each_opp"}), "debt": (1, {"self", "opp", "each_opp"}), "counter": (0, {"spell"})}


def word_check(cards):
    """Every effect, trigger, target and keyword in the card file that the engine has no meaning for, as sentences (GEM-581).
    A misspelled one would otherwise be passed over in silence."""
    out = []
    for c in cards.values():
        for k in c.get("keywords", []):
            if k.split(" ")[0] not in KEY_WORDS:
                out.append("%s: keyword %r" % (c["name"], k))
        for e in c["effects"]:
            if e["do"] not in DO_WORDS:
                out.append("%s: effect %r" % (c["name"], e["do"]))
            if e["on"] not in ON_WORDS:
                out.append("%s: trigger %r" % (c["name"], e["on"]))
            at, known = AIM_WORDS.get(e["do"], (0, None))
            if known is not None and len(e["args"]) > at and e["args"][at] not in known:
                out.append("%s: %s has target %r" % (c["name"], e["do"], e["args"][at]))
        for f in list(c.get("factions", [])) + list(c["cost"].get("pips", {})):
            if FACTION_ALIAS and str(f).lower() not in FACTION_ALIAS:
                out.append("%s: faction %r" % (c["name"], f))
    return out
