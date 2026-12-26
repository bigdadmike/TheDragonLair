"""GRINDLINE Card Library: one searchable list of everything in Crosstown.

Reads the game's own data files every time (no second copy of any card text), so the Library can never drift from
the game. Every adapter below is tolerant: a file that is missing (an expansion that isn't installed, or a 0.7.10
file that hasn't shipped yet) just adds nothing.

Pure standard library, so the tests and the text edition can use it without Ursina.

    import grindline_libhelp.catalog as cat
    lib = cat.Catalog("C:/Scripts/Grindline")
    lib.search("bike lock")                     # -> list of entries, best match first
    lib.search("", kind="Card", deck_group="Role decks")
    lib.get("c_doubleback")

Each entry is a plain dict:
    uid       unique key ("deck:c_doubleback")
    id        the game's id (the art file name for cards)
    name      the name players see
    kind      Card, Item, Upgrade, Event, Headline, Traveller, Place, Market, Life, Setup
    deck      where it comes from, in player words ("Payday Pack · common", "Role deck · Tech", "Corner Bodega")
    deck_group  a short filter label ("Payday Pack", "Role decks", "Shops"...)
    type      card type (Shift, Study, Rest...), shop kind (one use, several uses, upgrade) and so on
    rarity, act, path
    cost      "4h · $30" or ""
    effect    what it does, plain words (the card's own text first)
    flavor    the light line, when the game has one
    how       how you get it or meet it
    paint     which colour family the painted card uses (shift, study, item, promise ...)
    art_ids   ids to look up in the game's loaded full-art table, first match wins
    art_files picture files (relative to the game folder) to try when the art table has none
    source    which data file and block it was read from
    status    "in_build", or "preview" for a 0.7.10 file picked up early
"""
import json
import os
import re

KINDS = ("Card", "Item", "Upgrade", "Event", "Headline", "Traveller", "Place", "Market", "Life", "Setup")
KIND_BLURB = {
    "Card": "Cards that go into your deck: the starting hand, Payday Packs, career and role cards, rival and movement cards, clutter and promises.",
    "Item": "Things you buy and hold: shop items, Herald counters, Night Market deals and starter gear.",
    "Upgrade": "Things that make your life bigger for good: big buys, shop upgrades, credentials, homes and property levels.",
    "Event": "Things that happen to you: city events, property events, life dilemmas and visits.",
    "Headline": "The Crosstown Herald's Monday headlines and what each one changes.",
    "Traveller": "People who walk the board: Barnaby the purveyor and the travelers.",
    "Place": "Board squares, lots you can buy, shops and Night Market stalls.",
    "Market": "Insurance, stocks, deeds and subscriptions.",
    "Life": "The Heart: your dream and the people in your life.",
    "Setup": "New-game choices: first job offers and board tokens.",
}

TITLE_CASE_TYPES = {"one_shot": "One use", "multi_use": "Several uses", "upgrade": "Upgrade",
                    "counter_gear": "Counter (keeps)", "counter_consumable": "Counter (one use)"}
PATH_NAMES = {"corporate": "Corporate", "tech": "Tech", "trades": "Trades", "healthcare": "Healthcare",
              "creator": "Creator & Media", "finance": "Finance", "hospitality": "Hospitality",
              "entrepreneur": "Entrepreneur"}

_TOKEN_RE = re.compile(r"[a-z0-9$]+")


def _words(s):
    return _TOKEN_RE.findall(str(s or "").lower().replace("'", ""))


def _money(v):
    try:
        v = float(v)
    except (TypeError, ValueError):
        return str(v)
    return f"-${-v:,.0f}" if v < 0 else f"${v:,.0f}"


def _signed(v, unit=""):
    try:
        v = float(v)
    except (TypeError, ValueError):
        return f"{v}{unit}"
    iv = int(v) if v == int(v) else v
    return (f"+{iv}" if v > 0 else f"{iv}") + unit


def _no_bang(s):
    s = re.sub(r"!+", ".", str(s or ""))
    return re.sub(r"\.{2}(?!\.)", ".", s)


def fill_tokens(text, vals, lot="your lot"):
    """Put a data block's own numbers into its text ({cash} -> $30, {joy} -> 2); unknown tokens get plain words."""
    vals = dict(vals or {})

    def rep(m):
        k = m.group(1)
        v = vals.get(k)
        if k == "cash" and v is None:
            for alt in ("cost", "repair_worst_lot"):
                if vals.get(alt) is not None:
                    v = vals[alt]
                    break
            if v is None and vals.get("cash_per_tier") is not None:
                return f"${abs(vals['cash_per_tier'])} per tier"
        if v is None:
            return {"lot": lot, "roll": "the die", "name": "you", "owner": "the owner", "payer": "the visitor",
                    "mover": "you", "target": "a rival", "square": "this square"}.get(k, "")
        if k == "cash":
            return f"${abs(v):,.0f}" if isinstance(v, (int, float)) else str(v)
        if isinstance(v, (int, float)):
            return str(int(abs(v)) if v == int(v) else abs(v))
        return str(v)
    return _no_bang(re.sub(r"\{([a-z_]+)\}", rep, str(text or "")))


def describe_effects(eff, skip=()):
    """Plain words for a numbers-only effect block. Used only when the game has no text of its own."""
    if not isinstance(eff, dict):
        return ""
    out = []
    say = {
        "hours": lambda v: f"{abs(int(v))} hours" if v and v > 0 else (f"{_signed(v)} hours" if v else ""),
        "bonus_hours": lambda v: f"{_signed(v)} hours this week",
        "cash": lambda v: f"{_signed(v)}".replace("+", "+$").replace("-", "-$") if v else "",
        "joy": lambda v: f"{_signed(v)} Joy",
        "clout": lambda v: f"{_signed(v)} Clout",
        "cred": lambda v: f"{_signed(v)} Credentials",
        "shred": lambda v: (f"shred {v} clutter" if v > 0 else f"adds {abs(v)} Burnout clutter"),
        "draw": lambda v: f"draw {v}",
        "interview_bonus": lambda v: f"+{v} on promotion interviews",
        "study_bonus": lambda v: f"+{v} on studies",
        "cash_weekly": lambda v: f"{_money(v)} every week",
        "passive_weekly": lambda v: f"{_money(v)} every week",
        "hand_cap_plus": lambda v: f"hand size +{v}",
        "max_uses_per_week": lambda v: f"once a week" if v == 1 else f"{v} times a week",
        "cash_d6": lambda v: "roll a d6 for cash",
        "peek_market": lambda v: "peek at next week's prices",
        "peek_herald": lambda v: "peek at Monday's headline",
        "no_ot_burnout": lambda v: "no Burnout from overtime",
        "skip_trap": lambda v: "skip one trap square",
        "rival_reset": lambda v: "clears a rival's aim",
        "ignore_flaws": lambda v: "ignores bargain flaws",
        "clear_hangry": lambda v: "clears a Hangry card",
        "strip_bargain_flaw": lambda v: "removes the flaw from one bargain item",
        "retire_choice": lambda v: "retire a card you choose",
        "gain_uncommon": lambda v: "gain a random uncommon card",
        "legacy": lambda v: f"+{v} Legacy",
        "spin_mult": lambda v: f"cash = your commute roll x {v}",
        "per_legacy": lambda v: f"+{_money(v)} per Legacy",
        "stake": lambda v: f"{_money(v)} at stake against a rival",
        "clout_hit": lambda v: f"-{v} Clout",
        "target_space": lambda v: f"sends you to square {v}",
        "buy_in_cash": lambda v: f"costs {_money(v)} to open",
        "haggle_bonus": lambda v: f"+{v} when you haggle",
        "bargain_reroll_once": lambda v: "reroll one bargain flaw",
        "crash_profit": lambda v: "pays out when the market crashes",
        "open_barnaby_nightmarket_deals": lambda v: "opens Barnaby's two one-of-a-kind deals",
    }
    for k, v in eff.items():
        if k in skip or k.startswith("_") or v in (None, False, "", 0):
            continue
        fn = say.get(k)
        try:
            s = fn(v) if fn else ""
        except Exception:
            s = ""
        if s:
            out.append(s)
    return _no_bang("; ".join(out[:7]).strip())


def _price(retail, bargain=None):
    if retail in (None, ""):
        return ""
    s = _money(retail)
    if bargain not in (None, "", 0):
        s += f" (bargain {_money(bargain)})"
    return s


def _cost(hours=None, cash=None):
    bits = []
    if hours not in (None, ""):
        try:
            bits.append(f"{int(hours)}h")
        except (TypeError, ValueError):
            pass
    if cash not in (None, "", 0):
        try:
            c = float(cash)
            if c > 0:
                bits.append(f"${c:,.0f}")
        except (TypeError, ValueError):
            bits.append(str(cash))
    return " · ".join(bits)


class Catalog:
    def __init__(self, here=None, extra_dirs=()):
        self.here = here or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        self.dirs = [self.here] + [d for d in extra_dirs if d]
        self.entries = []
        self.by_uid = {}
        self.by_id = {}
        self.files_read = []
        self.files_missing = []
        self._data = {}
        self._flavor = self._load("grindline_card_flavor.json") or {}
        self._market = (self._load("grindline_market_text.json") or {}).get("items") or {}
        self._voice = self._load("grindline_voice.json") or {}
        self.build()

    # ---------------------------------------------------------------------------------------------------- loading
    def path(self, fn):
        for d in self.dirs:
            p = os.path.join(d, fn)
            if os.path.exists(p):
                return p
        return None

    def _load(self, fn):
        if fn in self._data:
            return self._data[fn]
        p = self.path(fn)
        d = None
        if p:
            try:
                with open(p, encoding="utf-8") as f:
                    d = json.load(f)
                self.files_read.append(fn)
            except (OSError, ValueError):
                d = None
        else:
            self.files_missing.append(fn)
        self._data[fn] = d
        return d

    def _add(self, e):
        e.setdefault("status", "in_build")
        for k in ("type", "rarity", "path", "cost", "effect", "flavor", "how", "deck_group", "deck"):
            e.setdefault(k, "")
        e.setdefault("act", None)
        e.setdefault("art_ids", [e["id"]] if e.get("id") else [])
        e.setdefault("art_files", [])
        e["name"] = _no_bang(e.get("name") or e.get("id") or "?")
        e["effect"] = _no_bang(e.get("effect") or "")
        e["flavor"] = _no_bang(e.get("flavor") or "")
        uid = e["uid"]
        if uid in self.by_uid:
            return None
        self.by_uid[uid] = e
        self.by_id.setdefault(str(e.get("id", "")).lower(), e)
        self.entries.append(e)
        return e

    def _card_words(self, cid):
        f = self._flavor.get(cid) or {}
        return f.get("effect_line", ""), f.get("flavor", "")

    def _market_words(self, mid):
        m = self._market.get(mid) or {}
        return m.get("desc", ""), m.get("flavor", "")

    # ---------------------------------------------------------------------------------------------------- build
    def build(self):
        self._deck()
        self._signatures()
        self._roles()
        self._heart()
        self._keepsakes()
        self._shop()
        self._herald()
        self._gear_and_market()
        self._events()
        self._squares()
        self._property()
        self._nightmarket()
        self._setup()
        self._travellers()
        for e in self.entries:
            e["_hay"] = " ".join(_words(" ".join(str(e.get(k, "")) for k in
                                                ("name", "id", "kind", "deck", "type", "rarity", "path", "effect",
                                                 "flavor", "how", "cost"))))
            e["_name"] = " ".join(_words(e["name"]))
        order = {k: i for i, k in enumerate(KINDS)}
        self.entries.sort(key=lambda e: (order.get(e["kind"], 99), e["deck_group"], e["deck"], e["name"].lower()))

    def _deck(self):
        d = self._load("grindline_deck.json") or {}
        rules = d.get("rules") or {}
        how = {
            "starter": ("Starting hand", "Starting hand", "In every player's deck from week 1."),
            "common": ("Payday Pack", "Payday Pack · common", "Payday Packs (every third week): about 70% of picks."),
            "uncommon": ("Payday Pack", "Payday Pack · uncommon", "Payday Packs (about 25%) and act-end packs."),
            "rare": ("Payday Pack", "Payday Pack · rare", "Payday Packs (about 5%), act-end packs and Barnaby."),
            "path": ("Career path", "Career path", "Promotion packs: on every tier-up, pick 1 of 3 of your path's cards."),
            "interaction": ("Rival cards", "Rival cards", "Payday Pack slots (25% chance a slot is a rival card)."),
            "movement": ("Movement cards", "Movement cards", "Payday Packs; play one instead of your commute roll."),
        }
        for bucket, (grp, deck, h) in how.items():
            for c in d.get(bucket) or []:
                if not isinstance(c, dict) or not c.get("id"):
                    continue
                cid = c["id"]
                eff_line, flav = self._card_words(cid)
                ctype = str(c.get("type") or "")
                aim = c.get("aim")
                deck_s = deck
                if bucket == "path" and c.get("path"):
                    deck_s = f"Career path · {PATH_NAMES.get(c['path'], c['path'].title())}"
                if bucket == "interaction" and aim == "counter":
                    deck_s = "Rival cards · counters"
                t = ctype.title() if ctype != "move" else "Movement"
                if aim:
                    t = f"{t} · {aim}"
                hrs = c.get("hours")
                if hrs is None:
                    m = re.match(r"\s*(\d+)\s*h", eff_line or "") or re.match(r"\s*(\d+)\s*hours?", c.get("text") or "")
                    hrs = int(m.group(1)) if m else (8 if ctype == "shift" else None)
                self._add({"uid": f"deck:{cid}", "id": cid, "name": c.get("name"), "kind": "Card", "deck": deck_s,
                           "deck_group": grp, "type": t, "rarity": str(c.get("rarity") or bucket).title(),
                           "act": c.get("act"), "path": PATH_NAMES.get(c.get("path", ""), ""),
                           "cost": _cost(hrs, -c["cash"] if isinstance(c.get("cash"), (int, float)) and c["cash"] < 0 else None),
                           "effect": c.get("text") or eff_line, "flavor": flav, "how": h,
                           "paint": "rival" if ctype == "rival" else ctype or "perk",
                           "hours": hrs, "source": f"grindline_deck.json · {bucket}"})
        for cl_id, cl in (d.get("clutter_play") or {}).items():
            if not isinstance(cl, dict):
                continue
            eff_line, flav = self._card_words(cl_id)
            name = cl.get("name") or cl_id.replace("_", " ").title()
            text = cl.get("text") or ""
            play = cl.get("play") or ""
            eff = f"Play it: {play}" if play else text
            self._add({"uid": f"clutter:{cl_id}", "id": cl_id, "name": name, "kind": "Card", "deck": "Clutter",
                       "deck_group": "Clutter", "type": "Clutter", "rarity": "Clutter", "act": cl.get("act"),
                       "cost": _cost(cl.get("hours"), cl.get("cash")), "effect": eff or eff_line, "flavor": flav,
                       "how": "Lands in your deck from overtime, bills, packs, squares and rivals. Play it for its price to shred it.",
                       "paint": "clutter", "source": "grindline_deck.json · clutter_play"})
        sm = d.get("salesman") or {}
        for deal in sm.get("deals") or []:
            if not deal.get("id"):
                continue
            price = deal.get("price")
            self._add({"uid": f"barnaby:{deal['id']}", "id": deal["id"], "name": deal.get("name"), "kind": "Item",
                       "deck": "Barnaby's suitcase", "deck_group": "Barnaby", "type": "Deal",
                       "cost": _money(price) if isinstance(price, (int, float)) and price > 0 else "",
                       "effect": deal.get("text"), "flavor": "",
                       "how": "Barnaby Quill wanders the board; end your move on his square or next to it to deal, once a week.",
                       "paint": "item", "source": "grindline_deck.json · salesman"})
        ko = sm.get("knockoff_clutter") or {}
        if ko.get("id"):
            self._add({"uid": f"clutter:{ko['id']}", "id": ko["id"], "name": ko.get("name"), "kind": "Card",
                       "deck": "Clutter", "deck_group": "Clutter", "type": "Clutter", "rarity": "Clutter",
                       "effect": (f"Play it: {ko['play']}" if ko.get("play") else ""),
                       "how": "What Barnaby's sealed card turns out to be on a 1 to 3.", "paint": "clutter",
                       "source": "grindline_deck.json · salesman"})

    def _signatures(self):
        d = self._load("grindline_data.json") or {}
        for pid, p in (d.get("paths") or {}).items():
            titles = p.get("titles") or []
            for tier_k, sig in (p.get("signature_cards") or {}).items():
                if not sig.get("id"):
                    continue
                eff_line, flav = self._card_words(sig["id"])
                try:
                    ti = int(tier_k)
                    tname = titles[ti - 1] if 0 < ti <= len(titles) else ""
                except (TypeError, ValueError):
                    ti, tname = tier_k, ""
                nums = {k: v for k, v in sig.items() if k not in ("id", "type", "name", "hours")}
                self._add({"uid": f"sig:{sig['id']}", "id": sig["id"], "name": sig.get("name"), "kind": "Card",
                           "deck": f"Signature · {p.get('name') or PATH_NAMES.get(pid, pid)}", "deck_group": "Signature",
                           "type": "Signature", "rarity": "Signature", "path": PATH_NAMES.get(pid, pid),
                           "cost": _cost(sig.get("hours"), None),
                           "effect": eff_line or describe_effects(nums),
                           "flavor": flav,
                           "how": f"Yours when you reach tier {ti}{' (' + tname + ')' if tname else ''} on this path.",
                           "paint": "signature", "source": "grindline_data.json · paths.signature_cards"})

    def _roles(self):
        d = self._load("grindline_role_decks.json") or {}
        for c in d.get("cards") or []:
            if not c.get("id"):
                continue
            pid = c.get("role_path", "")
            un = (c.get("unlock") or {}).get("label") or ""
            t = str(c.get("type") or "")
            paint = {"work": "shift", "study": "study", "rest": "rest", "social": "network", "hustle": "hustle",
                     "market": "perk", "reaction": "rival", "utility": "perk", "capstone": "signature"}.get(t.lower(), "perk")
            self._add({"uid": f"role:{c['id']}", "id": c["id"], "name": c.get("name"), "kind": "Card",
                       "deck": f"Role deck · {PATH_NAMES.get(pid, pid.title())}", "deck_group": "Role decks",
                       "type": t, "rarity": ("Band " + str(c.get("band"))[1:]) if str(c.get("band") or "").startswith("B") else str(c.get("band") or ""),
                       "path": PATH_NAMES.get(pid, pid),
                       "cost": _cost(c.get("cost_h"), c.get("cost_cash")),
                       "effect": c.get("effect_line") or describe_effects(c.get("effect")),
                       "flavor": c.get("flavor", ""),
                       "how": f"Role Draft at the end of a week, once unlocked ({un})." if un else "Role Draft at the end of a week.",
                       "paint": paint, "hours": c.get("cost_h"), "source": "grindline_role_decks.json · cards"})

    def _keepsakes(self):
        """0.7.17: the four keepsake cards of the Weekend Projects (numbers from Clock's file, words from Quill's)."""
        nums = (self._load("grindline_projects_favors_0715_CLOCK_v1.json") or {}).get("projects") or {}
        text = (self._load("grindline_0715_projects_favors_text_QUILL_v1.json") or {}).get("projects") or {}
        for pid, pr in nums.items():
            ks = pr.get("keepsake") or {}
            if not ks.get("id"):
                continue
            e = ks.get("effect") or {}
            bits = []
            if e.get("hustle_cash"):
                bits.append(f"+{_money(e['hustle_cash'])}, or fix the flaw in a bargain you bought")
            if e.get("clear_burnout"):
                bits.append(f"Clear {e['clear_burnout']} Burnout")
            if e.get("clout"):
                bits.append(f"+{e['clout']} Clout")
            if e.get("joy"):
                bits.append(f"+{e['joy']} Joy")
            if e.get("sunday_food_discount"):
                bits.append(f"{_money(e['sunday_food_discount'])} off this Sunday's food")
            if e.get("next_interview_bonus"):
                bits.append(f"+{e['next_interview_bonus']} on your next interview roll")
            if e.get("draw"):
                bits.append("draw a card")
            if e.get("clear_grudge"):
                bits.append("one rival forgets a grudge")
            self._add({"uid": f"keepsake:{ks['id']}", "id": ks["id"], "name": ks.get("name"), "kind": "Card",
                       "deck": "Weekend Keepsakes", "deck_group": "Weekend Keepsakes", "type": "Keepsake",
                       "rarity": "Keepsake", "cost": _cost(ks.get("hours"), None), "effect": ", ".join(bits) + ".",
                       "flavor": ((text.get(pid) or {}).get("keepsake") or {}).get("flavor", ""),
                       "how": f"Finish the Weekend Project {pr.get('title')} (Projects, O). Safe from the Bandit and the Clown.",
                       "paint": "milestone", "art_ids": [ks["id"], pid], "source": "Weekend Projects"})

    def _heart(self):
        d = self._load("grindline_heart.json") or {}
        for a in d.get("ambitions") or []:
            if not a.get("id"):
                continue
            steps = "; ".join(f"{m.get('n')}. {m.get('name')} ({m.get('hours', 0)}h"
                              f"{', ' + _money(-m['cash']) if m.get('cash') else ''})"
                              for m in a.get("milestones") or [])
            self._add({"uid": f"dream:{a['id']}", "id": a["id"], "name": a.get("name"), "kind": "Life",
                       "deck": "Dreams", "deck_group": "Dreams", "type": "Dream",
                       "effect": f"Steps: {steps}." if steps else "", "flavor": a.get("pitch", ""),
                       "how": "At the Intake in week 1 you're dealt two dreams and keep one in secret. "
                              + (a.get("pull") or ""), "paint": "milestone",
                       "source": "grindline_heart.json · ambitions"})
        for c in d.get("cast") or []:
            if not c.get("id"):
                continue
            nm = str(c.get("default_name") or c["id"]).split(" (")[0]
            self._add({"uid": f"cast:{c['id']}", "id": c["id"], "name": nm, "kind": "Life", "deck": "Your people",
                       "deck_group": "Your people", "type": c.get("role", ""),
                       "effect": f"Wants: {c.get('wants', '')}", "flavor": c.get("life_without_you", ""),
                       "how": "In every game. Their asks arrive as Promise cards.", "paint": "promise",
                       "art_ids": [], "source": "grindline_heart.json · cast"})
            for ask in c.get("asks") or []:
                if not ask.get("id"):
                    continue
                keep = describe_effects({k: v for k, v in (ask.get("keep") or {}).items() if k != "closeness"})
                cl_k = (ask.get("keep") or {}).get("closeness")
                cl_b = (ask.get("break") or {}).get("closeness")
                bits = [f"Keep it: {keep}" + (f", Closeness {_signed(cl_k)}" if cl_k else "")]
                if cl_b:
                    bits.append(f"Break it: Closeness {_signed(cl_b)}")
                if ask.get("due_in"):
                    bits.append(f"due {ask['due_in']} week{'s' if ask['due_in'] != 1 else ''} after it's asked")
                self._add({"uid": f"promise:{ask['id']}", "id": ask["id"], "name": ask.get("name"), "kind": "Card",
                           "deck": f"Promises · {nm}", "deck_group": "Promises", "type": "Promise",
                           "rarity": "Heart", "act": ask.get("act"), "cost": _cost(ask.get("hours"), None),
                           "effect": ". ".join(b for b in bits if b) + ".",
                           "flavor": ((self._load("grindline_voice_hd.json") or {}).get("promise_ask") or {}).get(ask["id"], "")
                           if isinstance(((self._load("grindline_voice_hd.json") or {}).get("promise_ask") or {}).get(ask["id"], ""), str) else "",
                           "how": f"{nm} asks; it joins your deck with a due week. Play it to keep it.",
                           "paint": "promise", "source": "grindline_heart.json · cast.asks"})
        for dl in d.get("dilemmas") or []:
            if not dl.get("id"):
                continue
            people = {c.get("id"): str(c.get("default_name") or c.get("id")).split(" (")[0] for c in d.get("cast") or []}

            def _opt(o):
                ef = o.get("effects") or {}
                bits = [describe_effects({k: v for k, v in ef.items() if k not in ("flag", "closeness")})]
                cl = ef.get("closeness")
                if isinstance(cl, dict):
                    bits.append(", ".join(f"{people.get(k, k)} {_signed(v)}" for k, v in cl.items()))
                for k in ("tier_up", "hours_weekly"):
                    if ef.get(k):
                        bits.append({"tier_up": f"promoted {ef[k]} tier", "hours_weekly": f"{_signed(ef[k])} hours every week"}[k])
                said = "; ".join(b for b in bits if b)
                return f"{o.get('label')}: {said or 'the story moves on'}"
            opts = " / ".join(_opt(o) for o in dl.get("options") or [])
            self._add({"uid": f"dilemma:{dl['id']}", "id": dl["id"], "name": dl.get("name"), "kind": "Event",
                       "deck": "Life dilemmas", "deck_group": "Dilemmas", "type": "Dilemma", "act": dl.get("act"),
                       "effect": opts, "flavor": dl.get("text", ""),
                       "how": "A life choice that arrives during the season.", "paint": "promise",
                       "art_ids": [], "source": "grindline_heart.json · dilemmas"})

    def _shop(self):
        d = self._load("grindline_shop.json") or {}
        where = {}
        for shop, info in (d.get("shops") or {}).items():
            for iid in info.get("offers") or []:
                where.setdefault(iid, []).append(f"{shop} (square {info.get('space')})")
        for it in d.get("items") or []:
            if not it.get("id"):
                continue
            iid = it["id"]
            desc, flav = self._market_words(iid)
            eff_line, flav2 = self._card_words(iid)
            kind = "Upgrade" if it.get("kind") == "upgrade" else "Item"
            shops = where.get(iid) or ["the Shop window"]
            self._add({"uid": f"shop:{iid}", "id": iid, "name": it.get("name"), "kind": kind,
                       "deck": shops[0].split(" (")[0], "deck_group": "Shops",
                       "type": TITLE_CASE_TYPES.get(it.get("kind"), str(it.get("kind") or "").title()),
                       "cost": _price(it.get('retail'), it.get('bargain')),
                       "effect": desc or eff_line or describe_effects(it.get("effects")),
                       "flavor": flav or flav2,
                       "how": f"Sold at {', '.join(shops)}. From tier {it.get('buy_tier', 1)}. "
                              "Shop window (B) on your turn: free on a shop square, otherwise a 1-hour errand.",
                       "paint": "item", "source": "grindline_shop.json · items"})
        for st in d.get("sets") or []:
            if not st.get("id"):
                continue
            names = []
            for iid in st.get("items") or []:
                e = self.by_uid.get(f"shop:{iid}")
                names.append(e["name"] if e else iid)
            self._add({"uid": f"set:{st['id']}", "id": st["id"], "name": st.get("name"), "kind": "Item",
                       "deck": "Shop sets", "deck_group": "Shops", "type": "Set bonus",
                       "effect": f"Own {' and '.join(names)}: {describe_effects(st.get('bonus'))}.",
                       "how": "Buy every item in the set.", "paint": "item", "art_ids": [],
                       "source": "grindline_shop.json · sets"})

    def _herald(self):
        d = self._load("grindline_herald.json") or {}
        for h in d.get("headlines") or []:
            if not h.get("id"):
                continue
            ctr = []
            for cid in h.get("counter_ids") or []:
                ctr.append(cid)
            self._add({"uid": f"herald:{h['id']}", "id": h["id"], "name": str(h.get("headline") or h["id"]).title(),
                       "kind": "Headline", "deck": f"Herald · {str(h.get('category', '')).replace('_', ' & ')}",
                       "deck_group": "Herald", "type": str(h.get("category", "")).replace("_", " & ").title(),
                       "act": h.get("min_act"), "effect": h.get("tooltip") or "",
                       "flavor": h.get("dek", ""),
                       "how": f"Monday's front page. Lasts {h.get('duration', 1)} week{'s' if h.get('duration', 1) != 1 else ''}"
                              f"; from Act {h.get('min_act', 1)}.",
                       "counters": ctr, "paint": "reckless", "art_ids": [],
                       "source": "grindline_herald.json · headlines"})
        for c in d.get("counters") or []:
            if not c.get("id"):
                continue
            desc, flav = self._market_words(c["id"])
            blocks = []
            for hid in c.get("counters_headlines") or []:
                e = self.by_uid.get(f"herald:{hid}")
                blocks.append(e["name"] if e else hid)
            self._add({"uid": f"counter:{c['id']}", "id": c["id"], "name": c.get("name"), "kind": "Item",
                       "deck": f"Herald counters · {c.get('shop', '')}", "deck_group": "Herald counters",
                       "type": TITLE_CASE_TYPES.get(c.get("kind"), "Counter"),
                       "cost": _price(c.get('retail'), c.get('bargain')),
                       "effect": desc or c.get("blunt_or_flip", ""), "flavor": flav or c.get("joke", ""),
                       "how": f"Sold at {c.get('shop', 'the Shop')}, from tier {c.get('buy_tier', 1)}. "
                              + (f"Answers: {'; '.join(blocks)}." if blocks else ""),
                       "paint": "item", "source": "grindline_herald.json · counters"})

    def _gear_and_market(self):
        d = self._load("grindline_data.json") or {}
        for g in d.get("gear") or []:
            if not g.get("id"):
                continue
            desc, flav = self._market_words(g["id"])
            gb = []
            if g.get("bonus_hours"):
                gb.append(f"+{g['bonus_hours']} hours a week")
            if g.get("joy"):
                gb.append(f"{_signed(g['joy'])} Joy")
            eff = desc or ((", ".join(gb) + ". " if gb else "")
                           + (f"A bargain copy has a 1-in-6 flaw that costs {g['flaw_hours']} hours a week."
                              if g.get("flaw_hours") else "A bargain copy may come with a flaw (1 in 6)."))
            self._add({"uid": f"gear:{g['id']}", "id": g["id"], "name": g.get("name"), "kind": "Upgrade",
                       "deck": "Gear & Big Buys", "deck_group": "Big buys", "type": "Big buy",
                       "cost": _price(g.get('retail'), g.get('bargain')),
                       "effect": eff, "flavor": flav, "paint": "item",
                       "how": "Shop window (B), Gear & Big Buys card. Retail, or bargain at half price with a flaw risk.",
                       "source": "grindline_data.json · gear"})
        for c in d.get("credentials") or []:
            if not c.get("id"):
                continue
            self._add({"uid": f"cred:{c['id']}", "id": c["id"], "name": c.get("name"), "kind": "Upgrade",
                       "deck": "Credentials", "deck_group": "Credentials", "type": f"Study · {c.get('track', '')}",
                       "cost": _cost(c.get("hours"), c.get("tuition")),
                       "effect": f"Each step: {c.get('hours')} hours and {_money(c.get('tuition'))} tuition for "
                                 f"+{c.get('cred')} Credentials. Opens from tier {c.get('min_tier', 1)}.",
                       "how": "Play a Study card; the game asks which credential.", "paint": "study", "art_ids": [],
                       "source": "grindline_data.json · credentials"})
        for h in d.get("housing") or []:
            if not h.get("id"):
                continue
            eff = f"Rent {_money(h.get('rent'))} a week; {_signed(h.get('joy', 0))} Joy each week"
            if h.get("commute_save"):
                eff += f"; commute saves {h['commute_save']} hours"
            if h.get("buyout"):
                eff += f"; buy it outright for {_money(h['buyout'])}"
            self._add({"uid": f"home:{h['id']}", "id": h["id"], "name": h.get("name"), "kind": "Upgrade",
                       "deck": "Homes", "deck_group": "Homes", "type": f"Home · {h.get('district', '')}",
                       "effect": eff + ".", "how": "Move House from the Shop window.", "paint": "rest",
                       "art_ids": [], "art_files": [f"art/homes/{h['id']}.png"],
                       "source": "grindline_data.json · housing"})
        for s in d.get("subscriptions") or []:
            if not s.get("id"):
                continue
            self._add({"uid": f"sub:{s['id']}", "id": s["id"], "name": s.get("name"), "kind": "Market",
                       "deck": "Subscriptions", "deck_group": "Subscriptions", "type": "Subscription",
                       "cost": f"{_money(s.get('weekly'))} a week" if s.get("weekly") else f"{_money(s.get('monthly'))} a month",
                       "effect": "Billed with Sunday's bills.", "paint": "item", "art_ids": [],
                       "source": "grindline_data.json · subscriptions"})
        for dd in d.get("deeds") or []:
            if not dd.get("id"):
                continue
            self._add({"uid": f"deed:{dd['id']}", "id": dd["id"], "name": dd.get("name"), "kind": "Market",
                       "deck": f"Deeds · {dd.get('district', '')}", "deck_group": "Deeds", "type": "Deed",
                       "cost": _money(dd.get("cost")),
                       "effect": f"Pays {_money(dd.get('passive_mo'))} a month while you hold it.",
                       "how": "Bought on the deed's square.", "paint": "hustle", "art_ids": [],
                       "source": "grindline_data.json · deeds"})
        mk = self._load("grindline_market0717.json") or {}          # 0.7.17: 8 companies and 4 funds, in plain words
        pd = (self._load("grindline_payday0718.json") or {}).get("market") or {}
        temper = mk.get("temper") or {}
        few = {"Safe": "Never falls.", "Steady": "Usually moves only a little.", "Bumpy": "Goes up and down.",
               "Quick": "Rises fast and falls fast.", "Wild": "Big jumps. It can also halve."}
        for kind, rows in (("Stock", pd.get("companies") or {}), ("Fund", pd.get("funds") or {})):
            for tk, t in rows.items():
                tm = temper.get(tk, "")
                self._add({"uid": f"stock:{tk}", "id": tk, "name": f"{t.get('name', tk)} ({tk})", "kind": "Market",
                           "deck": f"{kind}s", "deck_group": "Stocks", "type": kind, "rarity": tm,
                           "cost": f"starts at {_money(t.get('base'))}",
                           "effect": f"{tm}. {few.get(tm, '')} "
                                     + (f"Pays {_money(t['dividend'])} a share every 4th Sunday." if t.get("dividend") else "Pays no dividend."),
                           "flavor": t.get("what", ""),
                           "how": "Stocks window (X)." + (" A fund is a basket of many things." if kind == "Fund" else ""),
                           "paint": "hustle", "art_ids": [], "source": "grindline_payday0718.json"})
        for tk, t in ({} if pd.get("companies") else ((d.get("market") or {}).get("tickers") or {})).items():
            desc, flav = self._market_words(tk)
            vol = t.get("vol", 0)
            jump = "very jumpy" if vol >= 0.4 else "jumpy" if vol >= 0.2 else "steady-ish" if vol >= 0.1 else "steady"
            self._add({"uid": f"stock:{tk}", "id": tk, "name": f"{t.get('name', tk)} ({tk})", "kind": "Market",
                       "deck": "Stocks · CTSE", "deck_group": "Stocks", "type": "Stock",
                       "cost": f"starts near {_money(t.get('base'))}",
                       "effect": desc or (f"Price moves about {int(vol * 100)}% a week ({jump}). " +
                                          (f"Dividend {_money(t['dividend'])} a share every 4th Sunday." if t.get("dividend") else "No dividend.")),
                       "flavor": flav, "how": "Stocks window (X).", "paint": "hustle", "art_ids": [],
                       "source": "grindline_data.json · market.tickers"})
        try:
            import importlib
            import sys
            if self.here not in sys.path:
                sys.path.insert(0, self.here)
            sysmod = importlib.import_module("grindline_062_systems")
            pols = getattr(sysmod, "POLICIES", {}) or {}
        except Exception:
            pols = {}
        for pid, p in pols.items():
            desc, flav = self._market_words(pid)
            self._add({"uid": f"policy:{pid}", "id": pid, "name": p.get("name", pid), "kind": "Market",
                       "deck": "Insurance", "deck_group": "Insurance", "type": f"Insurance · {p.get('domain', '')}",
                       "cost": f"{_money(p.get('standard'))} a week (Cut-Rate {_money(p.get('cut_rate'))})",
                       "effect": desc or f"Covers: {p.get('covers', '')}.", "flavor": flav,
                       "how": "Insurance window (I). No hours; premiums come out every Sunday after rent.",
                       "paint": "rest", "art_ids": [], "source": "grindline_062_systems.py · POLICIES"})

    def _events(self):
        d = self._load("grindline_data.json") or {}
        lines = self._voice.get("events") or {}
        for ev in d.get("events") or []:
            if not ev.get("id"):
                continue
            nums = {k: v for k, v in ev.items() if k not in ("id", "name", "kind", "insurable", "ticker_boost")}
            eff = describe_effects(nums)
            if ev.get("insurable"):
                eff += ". Insurance can cover it"
            ln = lines.get(ev.get("name", "")) or []
            self._add({"uid": f"event:{ev['id']}", "id": ev["id"], "name": ev.get("name"), "kind": "Event",
                       "deck": f"City events · {str(ev.get('kind', '')).title()}", "deck_group": "City events",
                       "type": str(ev.get("kind", "")).title(), "effect": eff.strip("; ") + ".",
                       "flavor": ln[0] if ln else "", "how": "Some weeks open with a city event.",
                       "paint": "reckless" if ev.get("kind") == "curveball" else "perk", "art_ids": [],
                       "source": "grindline_data.json · events"})

    def _squares(self):
        d = self._load("grindline_squares.json") or {}
        txt = {s.get("id"): s for s in (self._load("grindline_squares_text.json") or {}).get("squares") or []}
        lots = {l.get("id"): l for l in (self._load("grindline_property.json") or {}).get("lots") or []}
        lot_txt = {x.get("id"): x.get("text") or {} for x in (self._load("grindline_property_text.json") or {}).get("lots") or []}
        for s in d.get("squares") or []:
            if not s.get("id"):
                continue
            t = (txt.get(s["id"]) or {}).get("text") or s.get("text") or {}
            eff = s.get("effect") or {}
            flat = {k: v for k, v in eff.items() if isinstance(v, (int, float))} if isinstance(eff, dict) else {}
            parts = []
            if flat:
                res = str(t.get("result") or "")
                parts.append(fill_tokens(res, flat) if res and "{roll}" not in res else describe_effects(flat))
            if isinstance(eff, dict) and isinstance(eff.get("roll"), dict):
                faces = []
                for r in eff["roll"].get("results") or []:
                    on = r.get("on") or []
                    lab = f"{on[0]}-{on[-1]}" if len(on) > 1 else (str(on[0]) if on else "?")
                    faces.append(f"{lab}: {fill_tokens(r.get('text') or describe_effects(r.get('do')), r.get('do'))}")
                parts.append(f"Roll a d{eff['roll'].get('die', 6)}. " + " ".join(faces))
            if isinstance(eff, dict) and isinstance(eff.get("choice"), list):
                ch = []
                for c in eff["choice"]:
                    pay = c.get("pay") or {}
                    pay_s = _cost(pay.get("hours"), pay.get("cash"))
                    ch.append(f"{c.get('label')}{' (' + pay_s + ')' if pay_s else ''}: "
                              f"{fill_tokens(c.get('text') or describe_effects(c.get('do')), c.get('do'))}")
                parts.append("Choose one, or walk on. " + " / ".join(ch))
            if isinstance(eff, dict) and eff.get("opens"):
                o = str(eff["opens"])
                parts.append("Free visit: " + (o.split(":", 1)[1] if o.startswith("shop:") else o.title()) + ".")
            if isinstance(eff, dict) and eff.get("property_draw"):
                parts.append("Also draw a property event.")
            if isinstance(eff, dict) and eff.get("lot_id"):
                lot = lots.get(eff["lot_id"]) or {}
                lt = lot_txt.get(eff["lot_id"]) or lot.get("text") or {}
                parts.append(f"A lot for sale: {lt.get('title') or lot.get('name') or eff['lot_id']}, "
                             f"{_money(lot.get('price'))}. Buy it after your first lap; rivals who land pay rent.")
            if s.get("keeps_built_in") and s.get("type") in ("payday", "family", "trap", "home", "shop", "civic"):
                parts.append({"payday": "Payday still pays.", "family": "The family stop still happens.",
                              "trap": "The square's own snag still happens.", "home": "Back home: rent and rest as usual.",
                              "shop": "", "civic": ""}.get(s.get("type"), ""))
            fl = t.get("flavor") or []
            self._add({"uid": f"square:{s['id']}", "id": s["id"], "name": s.get("name"), "kind": "Place",
                       "deck": f"Board squares · {s.get('district', '')}", "deck_group": "Board squares",
                       "type": str(s.get("type", "")).title(), "effect": " ".join(p for p in parts if p),
                       "flavor": fl[0] if isinstance(fl, list) and fl else (fl if isinstance(fl, str) else ""),
                       "how": f"Square {s.get('idx')} on the road.", "paint": "move", "square": s.get("idx"),
                       "art_ids": [], "source": "grindline_squares.json · squares"})

    def _property(self):
        d = self._load("grindline_property.json") or {}
        txt = self._load("grindline_property_text.json") or {}
        lot_txt = {x.get("id"): x.get("text") or {} for x in txt.get("lots") or []}
        ev_txt = {x.get("id"): x.get("text") or {} for x in txt.get("events") or []}
        levels = [lv.get("name") for lv in d.get("levels") or []]
        for lot in d.get("lots") or []:
            if not lot.get("id"):
                continue
            t = lot_txt.get(lot["id"]) or lot.get("text") or {}
            lvl_names = t.get("level_names") or levels
            rent = lot.get("rent") or []
            up = lot.get("upgrade_cost") or []
            eff = (f"Price {_money(lot.get('price'))}. Rent when a rival lands: "
                   + ", ".join(f"{_money(r)} as {lvl_names[i] if i < len(lvl_names) else 'level ' + str(i)}"
                               for i, r in enumerate(rent))
                   + (f". Build up for {' then '.join(_money(u) for u in up)}" if up else "")
                   + (". Sunday tenant income: " + ", ".join(_money(x) for x in lot.get("income") or []) if lot.get("income") else "")
                   + ".")
            self._add({"uid": f"lot:{lot['id']}", "id": lot["id"], "name": t.get("title") or lot.get("name"),
                       "kind": "Place", "deck": f"Lots · {lot.get('district', '')}", "deck_group": "Lots",
                       "type": "Lot", "cost": _money(lot.get("price")), "effect": eff, "flavor": t.get("sale", ""),
                       "how": f"Buy it from the Property window (P) or by landing on square {lot.get('square')}, "
                              "after your first lap.", "paint": "hustle", "art_ids": [],
                       "source": "grindline_property.json · lots"})
        for i, lv in enumerate(d.get("levels") or []):
            self._add({"uid": f"level:{lv.get('id')}", "id": lv.get("id"), "name": lv.get("name"), "kind": "Upgrade",
                       "deck": "Property levels", "deck_group": "Property", "type": f"Level {lv.get('level', i)}",
                       "effect": "Each level raises the lot's rent and its Sunday tenant income.",
                       "how": "Property window (P): Upgrade, one property deal a week.", "paint": "hustle",
                       "art_ids": [], "source": "grindline_property.json · levels"})
        for ev in d.get("events") or []:
            if not ev.get("id"):
                continue
            t = ev_txt.get(ev["id"]) or ev.get("text") or {}
            self._add({"uid": f"propev:{ev['id']}", "id": ev["id"], "name": t.get("title") or ev["id"],
                       "kind": "Event", "deck": f"Property events · {str(ev.get('kind', '')).title()}",
                       "deck_group": "Property events", "type": str(ev.get("kind", "")).title(),
                       "effect": fill_tokens(t.get("body"), dict(ev.get("do") or {}, **{k: v for k, v in ev.items() if k in ("cost",)})),
                       "how": "Comes to lot owners on Sundays or on property squares.", "paint": "hustle",
                       "art_ids": [], "source": "grindline_property.json · events"})
        # 0.7.10+ (Gandor's design, Clock's numbers): signature builds and add-ons, once they are in the file
        for sb in d.get("signature_builds") or []:
            if not sb.get("id"):
                continue
            nm = sb.get("name") or {"nice_place": "Nice Place", "villa": "Villa", "bnb": "Bed & Breakfast"}.get(sb["id"], sb["id"])
            sp = sb.get("special") or {}
            bits = [f"Upkeep {_money(sb.get('upkeep'))} a week", f"{sb.get('slots', 0)} add-on slots"]
            if sb.get("income_mult") not in (None, 1, 1.0):
                bits.append(f"Sunday tenant income x{sb['income_mult']}")
            if sb.get("rent_add"):
                bits.append(f"landing rent +{_money(sb['rent_add'])}")
            if sp.get("clout_on_build"):
                bits.append(f"+{sp['clout_on_build']} Clout when built")
            if sp.get("guest_rate"):
                bits.append("guests pay the owner every Sunday")
            self._add({"uid": f"build:{sb['id']}", "id": sb["id"], "name": nm, "kind": "Upgrade",
                       "deck": "Signature builds", "deck_group": "Property", "type": "Signature build",
                       "effect": sb.get("desc") or "; ".join(bits) + ".",
                       "how": "Property window: at level 2 a lot becomes one of three signature builds.",
                       "paint": "hustle", "art_ids": [], "art_files": [f"art/standees/standee_prop_{sb['id']}.png"],
                       "source": "grindline_property.json · signature_builds"})
        names = {"cafe": "Corner Café", "corner_shop": "Corner Shop", "community_garden": "Community Garden",
                 "mural": "Mural", "solar_roof": "Solar Roof", "rooftop_deck": "Rooftop Deck",
                 "security_gate": "Security Gate"}
        for im in d.get("improvements") or []:
            if not im.get("id"):
                continue
            art = {"community_garden": "garden", "solar_roof": "solar", "rooftop_deck": "rooftop",
                   "security_gate": "gate", "corner_shop": "shop"}.get(im["id"], im["id"])
            self._add({"uid": f"addon:{im['id']}", "id": im["id"], "name": im.get("name") or names.get(im["id"], im["id"]),
                       "kind": "Upgrade", "deck": f"Add-ons · {str(im.get('family', '')).title()}",
                       "deck_group": "Property", "type": "Add-on", "cost": _money(im.get("cost")),
                       "effect": im.get("desc") or (f"Rent +{_money(im.get('rent_add'))}, Sunday income "
                                                    f"+{_money(im.get('income_add'))}, upkeep {_money(im.get('upkeep'))}."),
                       "how": "Property window: Build, one add-on a week" + (" (works on an empty lot)" if im.get("lot_ok") else "") + ".",
                       "paint": "hustle", "art_ids": [], "art_files": [f"art/standees/standee_prop_{art}.png"],
                       "source": "grindline_property.json · improvements"})

    def _nightmarket(self):
        d = self._load("exp_nightmarket.json") or {}
        for s in d.get("spaces") or []:
            if not s.get("exp_idx"):
                continue
            self._add({"uid": f"nm:{s['exp_idx']}", "id": s["exp_idx"], "name": s.get("name"), "kind": "Place",
                       "deck": "Night Market (expansion)", "deck_group": "Night Market",
                       "type": str(s.get("kind", "")).replace("_", " ").title(),
                       "effect": describe_effects(s.get("effect"), skip=("flip_d6_labels",)),
                       "flavor": s.get("flavor", ""),
                       "how": "Night Market window (L) when the expansion is on: free on Pawn & Refurb, "
                              "otherwise a 1-hour errand, once a week.", "paint": "hustle", "art_ids": [],
                       "art_files": [f"art/exp_nightmarket/{s.get('art_file')}"] if s.get("art_file") else [],
                       "source": "exp_nightmarket.json · spaces"})
        for deal in d.get("barnaby_exclusive_deals") or []:
            if not deal.get("id"):
                continue
            self._add({"uid": f"nmdeal:{deal['id']}", "id": deal["id"], "name": deal.get("name"), "kind": "Item",
                       "deck": "Night Market · Barnaby's Velvet Stall", "deck_group": "Night Market",
                       "type": TITLE_CASE_TYPES.get(deal.get("kind"), "Deal"), "cost": _money(deal.get("cost_cash")),
                       "effect": describe_effects(deal.get("effects")),
                       "how": "Barnaby's Velvet Stall in the Night Market; one of each per game.", "paint": "item",
                       "source": "exp_nightmarket.json · barnaby_exclusive_deals"})

    def _setup(self):
        d = self._load("grindline_char_creation.json") or {}
        for j in d.get("job_offers") or []:
            if not j.get("id"):
                continue
            self._add({"uid": f"job:{j['id']}", "id": j["id"], "name": f"{j.get('title')} · {j.get('employer')}",
                       "kind": "Setup", "deck": f"First job offers · {PATH_NAMES.get(j.get('path'), j.get('path', ''))}",
                       "deck_group": "Job offers", "type": str(j.get("archetype", "")).title(),
                       "path": PATH_NAMES.get(j.get("path"), ""), "effect": j.get("effect_line", ""),
                       "flavor": j.get("flavor_line", ""), "how": "Character creation, step 3.", "paint": "shift",
                       "art_ids": [], "source": "grindline_char_creation.json · job_offers"})
        for g in d.get("starter_gear") or []:
            if not g.get("id"):
                continue
            self._add({"uid": f"sgear:{g['id']}", "id": g["id"], "name": g.get("name"), "kind": "Item",
                       "deck": "Starter gear", "deck_group": "Starter gear", "type": g.get("stat_focus", ""),
                       "effect": g.get("effect_line", ""), "flavor": g.get("flavor_line", ""),
                       "how": "Character creation, step 5: pick one.", "paint": "item",
                       "art_files": [f"art/char_creation/{g.get('art')}"] if g.get("art") else [],
                       "source": "grindline_char_creation.json · starter_gear"})
        for t in d.get("tokens") or []:
            if not t.get("id"):
                continue
            self._add({"uid": f"token:{t['id']}", "id": t["id"], "name": t.get("name"), "kind": "Setup",
                       "deck": "Board tokens", "deck_group": "Tokens", "type": "Token",
                       "effect": "Looks only; it never changes the numbers.", "flavor": t.get("bio_line", ""),
                       "how": "Character creation, last step.", "paint": "perk",
                       "art_files": [f"art/char_creation/{t.get('art')}"] if t.get("art") else [],
                       "source": "grindline_char_creation.json · tokens"})

    def _travellers(self):
        d = self._load("grindline_deck.json") or {}
        sm = d.get("salesman") or {}
        if sm.get("name"):
            self._add({"uid": "traveller:barnaby", "id": "barnaby", "name": sm.get("name"), "kind": "Traveller",
                       "deck": "Travellers", "deck_group": "Travellers", "type": "Purveyor",
                       "effect": sm.get("token", ""), "flavor": sm.get("look", ""),
                       "how": "On the board every game.", "paint": "item", "art_ids": [],
                       "art_files": ["art/standees/barnaby.png"], "source": "grindline_deck.json · salesman"})
        # 0.7.10: travellers.json (Clock's numbers) and travellers_text.json (Quill's words), when present
        nums = self._load("grindline_travellers.json") or {}
        words = self._load("grindline_travellers_text.json") or {}
        tw = {({"tax_collector": "tax_man"}).get(k, k): v for k, v in (words.get("travellers") or {}).items()}
        tn = nums.get("travellers") if isinstance(nums.get("travellers"), dict) else {}
        if isinstance(nums.get("travellers"), list):
            tn = {t.get("id"): t for t in nums["travellers"] if isinstance(t, dict)}
        status = "in_build" if self.path("grindline_travellers.json") else "preview"
        art = {"tax_man": "tax_man"}
        for tid in list(dict.fromkeys(list(tw.keys()) + list((tn or {}).keys()))):
            w = tw.get(tid) or {}
            n = (tn or {}).get(tid) or {}
            title = w.get("title") or n.get("title") or n.get("name") or tid.replace("_", " ").title()
            name = w.get("name")
            eff = n.get("desc") or n.get("effect_line") or n.get("text") or ""
            if not eff:
                eff = (f"{title} walks the board a few squares every week. "
                       "What happens when you meet them is in Help, under Travelers.")
            mv = n.get("move") or n.get("movement")
            if not eff and isinstance(mv, dict):
                eff = f"Walks {mv.get('squares', mv.get('dice', ''))} a week."
            self._add({"uid": f"traveller:{tid}", "id": tid, "name": f"{title}: {name}" if name else title,
                       "kind": "Traveller", "deck": "Travellers", "deck_group": "Travellers", "type": "Traveller",
                       "effect": eff, "flavor": w.get("hello", ""),
                       "how": "Walks the board a few squares every week; meet them by landing on or next to them.",
                       "paint": "perk", "art_ids": [], "art_files": [f"art/standees/{art.get(tid, tid)}.png"],
                       "status": status, "source": "grindline_travellers*.json"})
        for sid, s in (words.get("shop_items") or {}).items():
            if f"shop:{sid}" in self.by_uid or f"counter:{sid}" in self.by_uid:
                continue
            desc, flav = self._market_words(sid)
            self._add({"uid": f"counter:{sid}", "id": sid, "name": s.get("name", sid), "kind": "Item",
                       "deck": "Traveler counters", "deck_group": "Herald counters", "type": "Counter",
                       "effect": desc or s.get("desc", ""), "flavor": flav or s.get("flavor", ""),
                       "how": "Shop window.", "paint": "item", "status": status,
                       "source": "grindline_travellers_text.json · shop_items"})

    # ---------------------------------------------------------------------------------------------------- search
    def facets(self, kind=None):
        """Deck groups for a kind (or all), in list order, with counts."""
        out = {}
        for e in self.entries:
            if kind and e["kind"] != kind:
                continue
            out[e["deck_group"]] = out.get(e["deck_group"], 0) + 1
        return out

    def kind_counts(self):
        out = {k: 0 for k in KINDS}
        for e in self.entries:
            out[e["kind"]] = out.get(e["kind"], 0) + 1
        return out

    def get(self, key):
        key = str(key or "")
        return self.by_uid.get(key) or self.by_id.get(key.lower())

    def search(self, query="", kind=None, deck_group=None, limit=None):
        q = _words(query)
        res = []
        for e in self.entries:
            if kind and e["kind"] != kind:
                continue
            if deck_group and e["deck_group"] != deck_group:
                continue
            if not q:
                res.append((0, e))
                continue
            score = 0
            ok = True
            nw = e["_name"].split()
            for w in q:
                if w in nw:
                    score += 8
                elif any(x.startswith(w) for x in nw):
                    score += 4
                elif w in e["_name"]:
                    score += 3
                elif w in e["_hay"].split():
                    score += 2
                elif w in e["_hay"]:
                    score += 1
                else:
                    ok = False
                    break
            if ok:
                if " ".join(q) == e["_name"]:
                    score += 10
                elif e["_name"].startswith(" ".join(q)):
                    score += 3
                res.append((score, e))
        if q:
            res.sort(key=lambda t: -t[0])
        out = [e for _, e in res]
        return out[:limit] if limit else out


_CACHE = {}


def catalog(here=None, extra_dirs=(), fresh=False):
    key = (here, tuple(extra_dirs))
    if fresh or key not in _CACHE:
        _CACHE[key] = Catalog(here, extra_dirs)
    return _CACHE[key]


if __name__ == "__main__":
    import sys
    lib = Catalog(sys.argv[1] if len(sys.argv) > 1 else None)
    print(f"{len(lib.entries)} entries from {len(lib.files_read)} files")
    for k, n in lib.kind_counts().items():
        print(f"  {k:10s} {n:4d}  " + ", ".join(f"{g} {c}" for g, c in lib.facets(k).items()))
    if len(sys.argv) > 2:
        for e in lib.search(" ".join(sys.argv[2:]), limit=8):
            print(f"- {e['name']} [{e['kind']} · {e['deck']}] {e['cost']} :: {e['effect'][:90]}")
