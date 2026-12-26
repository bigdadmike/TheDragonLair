"""GRINDLINE Help: topics, a search, an A to Z index and links into the Card Library.

The words live in help_topics.json (beside this file). Every number in them is a token that is read from the game's
own data files when the help opens, so a rule change in the data shows up in Help without anyone editing the text:

    {@data.meta.max_overtime_hours}          -> 8
    {@prop.rules.rent.cap_per_landing|$}     -> $90
    {@prop.rules.rent.cap_pct_of_payer_cash|%} -> 25%
    {@modes.modes[id=standard_36].singularity_nw|$}
    {@trav.travellers.postman.cash?120|$}    -> value from the file, or 120 when the file or key isn't there yet

Topics carry a status: "in_build" (in the current build), "next_build" (being built for the next build) or
"designed" (designed and agreed, not built yet). A topic with "live_if" turns into "in_build" by itself once the
named file or key exists in the game folder, so Help never claims a feature that isn't there, and never hides one
that is.

Pure standard library.
"""
import json
import os
import re

FILES = {
    "data": "grindline_data.json", "deck": "grindline_deck.json", "prop": "grindline_property.json",
    "modes": "grindline_modes.json", "bal": "grindline_077_balance.json", "r076": "grindline_076_rules.json",
    "sq": "grindline_squares.json", "trav": "grindline_travellers.json", "nm": "exp_nightmarket.json",
    "shop": "grindline_shop.json", "herald": "grindline_herald.json", "heart": "grindline_heart.json",
    "roles": "grindline_role_decks.json", "exp": "grindline_expansions.json",
    "mk": "grindline_market0717.json", "pd": "grindline_payday0718.json", "ru": "grindline_rulings0717.json", "b78": "grindline_078_balance.json", "pf": "grindline_projects_favors_0715_CLOCK_v1.json",
}
STATUS_LABEL = {"in_build": "", "next_build": "Coming in the next build", "designed": "Designed, not built yet"}
_TOK = re.compile(r"\{@([a-z0-9_]+)\.([^}|?]+)(?:\?([^}|]*))?(?:\|([$%a-z]+))?\}")
_WORD = re.compile(r"[a-z0-9]+")


def _words(s):
    return _WORD.findall(str(s or "").lower().replace("'", ""))


class Help:
    def __init__(self, here=None, topics_path=None, extra_dirs=()):
        self.here = here or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        self.dirs = [self.here] + [d for d in extra_dirs if d]
        tp = topics_path or os.path.join(os.path.dirname(os.path.abspath(__file__)), "help_topics.json")
        with open(tp, encoding="utf-8") as f:
            raw = json.load(f)
        self.meta = raw.get("meta") or {}
        self.groups = raw.get("groups") or []
        self._files = {}
        self.unresolved = []
        self.topics = []
        self.by_id = {}
        for t in raw.get("topics") or []:
            t = dict(t)
            t["status"] = self._status(t)
            t["status_label"] = STATUS_LABEL.get(t["status"], "")
            t["title"] = self.fill(t.get("title", ""), t["id"])
            t["paras"] = [self.fill(p, t["id"]) for p in t.get("body") or []]
            t["keywords"] = list(t.get("keywords") or [])
            t["_hay"] = " ".join(_words(" ".join([t["title"], " ".join(t["keywords"]), " ".join(t["paras"])])))
            t["_title"] = " ".join(_words(t["title"] + " " + " ".join(t["keywords"])))
            self.topics.append(t)
            self.by_id[t["id"]] = t

    # ------------------------------------------------------------------------------------------------ data
    def _file(self, alias):
        if alias in self._files:
            return self._files[alias]
        fn = FILES.get(alias, alias)
        d = None
        for base in self.dirs:
            p = os.path.join(base, fn)
            if os.path.exists(p):
                try:
                    with open(p, encoding="utf-8") as f:
                        d = json.load(f)
                except (OSError, ValueError):
                    d = None
                break
        self._files[alias] = d
        return d

    def lookup(self, alias, path):
        cur = self._file(alias)
        for part in re.findall(r"[^.\[\]]+|\[[^\]]+\]", path):
            if cur is None:
                return None
            if part.startswith("["):
                sel = part[1:-1]
                if "=" in sel and isinstance(cur, list):
                    k, v = sel.split("=", 1)
                    cur = next((x for x in cur if isinstance(x, dict) and str(x.get(k)) == v), None)
                elif sel.isdigit() and isinstance(cur, list):
                    i = int(sel)
                    cur = cur[i] if i < len(cur) else None
                else:
                    cur = None
            elif isinstance(cur, dict) and (part in cur or part != "length"):
                cur = cur.get(part)
            elif isinstance(cur, (list, dict)) and part == "length":
                cur = len(cur)
            elif isinstance(cur, list) and part.isdigit():
                i = int(part)
                cur = cur[i] if i < len(cur) else None
            else:
                cur = None
        return cur

    @staticmethod
    def fmt(v, how):
        if isinstance(v, bool):
            return "yes" if v else "no"
        if isinstance(v, list):
            return ", ".join(Help.fmt(x, how) for x in v)
        if how == "$":
            try:
                return f"${float(v):,.0f}"
            except (TypeError, ValueError):
                return str(v)
        if how == "a$":
            try:
                return f"${abs(float(v)):,.0f}"
            except (TypeError, ValueError):
                return str(v)
        if how == "%":
            try:
                return f"{float(v) * 100:g}%"
            except (TypeError, ValueError):
                return str(v)
        if isinstance(v, float) and v == int(v):
            v = int(v)
        return str(v)

    def fill(self, text, where=""):
        def rep(m):
            alias, path, fallback, how = m.group(1), m.group(2), m.group(3), m.group(4)
            v = self.lookup(alias, path)
            if v is None:
                if fallback is not None and fallback != "":
                    try:
                        v = float(fallback) if re.fullmatch(r"-?[0-9.]+", fallback) else fallback
                    except ValueError:
                        v = fallback
                else:
                    self.unresolved.append((where, m.group(0)))
                    return "?"
            return self.fmt(v, how)
        return _TOK.sub(rep, str(text or ""))

    def _status(self, t):
        st = t.get("status") or "in_build"
        live = t.get("live_if")
        if live and st != "in_build":
            kind, _, what = live.partition(":")
            if kind == "file":
                if any(os.path.exists(os.path.join(b, what)) for b in self.dirs):
                    return "in_build"
            elif kind == "key":
                alias, _, path = what.partition(".")
                if self.lookup(alias, path) not in (None, [], {}):
                    return "in_build"
        return st

    # ------------------------------------------------------------------------------------------------ queries
    def group_topics(self, group):
        return [t for t in self.topics if t.get("group") == group]

    def get(self, tid):
        return self.by_id.get(tid)

    def search(self, query, limit=None):
        q = _words(query)
        if not q:
            return list(self.topics[:limit] if limit else self.topics)
        res = []
        for t in self.topics:
            score = 0
            ok = True
            for w in q:
                if w in t["_title"].split():
                    score += 6
                elif w in t["_title"]:
                    score += 4
                elif w in t["_hay"].split():
                    score += 2
                elif w in t["_hay"]:
                    score += 1
                else:
                    ok = False
                    break
            if ok:
                res.append((score, t))
        res.sort(key=lambda x: -x[0])
        out = [t for _, t in res]
        return out[:limit] if limit else out

    def index(self):
        """A to Z: [(letter, [(term, topic_id), ...]), ...] built from every topic's title and keywords."""
        terms = {}
        for t in self.topics:
            for term in [t["title"]] + t["keywords"]:
                term = term.strip()
                if not term:
                    continue
                key = term[0].upper() if term[0].isalpha() else "#"
                terms.setdefault(key, {})
                terms[key].setdefault(term[0].upper() + term[1:], t["id"])
        out = []
        for letter in sorted(terms):
            out.append((letter, sorted(terms[letter].items(), key=lambda kv: kv[0].lower())))
        return out

    def related_cards(self, tid, catalog, limit=24):
        """Library entries a topic links to: 'uid:...' entries, 'group:...' deck groups, 'kind:...' or a search."""
        t = self.by_id.get(tid) or {}
        out, seen = [], set()
        for ref in t.get("cards") or []:
            if ref.startswith("uid:"):
                found = [catalog.get(ref[4:])]
            elif ref.startswith("group:"):
                found = catalog.search("", deck_group=ref[6:])
            elif ref.startswith("kind:"):
                found = catalog.search("", kind=ref[5:])
            else:
                found = catalog.search(ref, limit=6)
            for e in found:
                if e and e["uid"] not in seen:
                    seen.add(e["uid"])
                    out.append(e)
                if len(out) >= limit:
                    return out
        return out

    def link_label(self, ref):
        if ref.startswith("group:"):
            return ref[6:]
        if ref.startswith("kind:"):
            return ref[5:]
        if ref.startswith("uid:"):
            return ref[4:]
        return ref

    def not_in_build(self):
        return [t for t in self.topics if t["status"] != "in_build"]


_CACHE = {}


def help_index(here=None, fresh=False):
    if fresh or here not in _CACHE:
        _CACHE[here] = Help(here)
    return _CACHE[here]


if __name__ == "__main__":
    import sys
    h = Help(sys.argv[1] if len(sys.argv) > 1 else None)
    print(f"{len(h.topics)} topics; unresolved tokens: {h.unresolved}")
    for t in h.not_in_build():
        print(f"  not in build: {t['title']} ({t['status']})")
    if len(sys.argv) > 2:
        for t in h.search(" ".join(sys.argv[2:]), limit=6):
            print(f"- {t['title']}: {t['paras'][0][:100] if t['paras'] else ''}")
