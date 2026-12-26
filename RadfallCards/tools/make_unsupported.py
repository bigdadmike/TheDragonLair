"""Write UNSUPPORTED.md: every card with a line the table does not carry out yet. python tools/make_unsupported.py"""
import collections
import os
import sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from radfall import cards as C


def main():
    cards = C.load_cards()
    C.derive_factions(cards)
    rows = [(c, C.unsupported_bits(c)) for c in cards.values()]
    part = [(c, u) for c, u in rows if u]
    by = collections.defaultdict(list)
    for c, u in part:
        by["/".join(c["factions"]) or ("Vault" if c["vault"] else "Sites" if c["kind"] == "Site" else "No faction")].append((c, u))
    out = ["# RADFALL: the Card Game %s: what the table does not carry out yet" % open(os.path.join(ROOT, "VERSION.txt")).read().strip(), "",
           "Every one of the %d cards loads and can be played. %d run in full. The %d below play as the rest of the card" % (len(rows), len(rows) - len(part), len(part)),
           "(body, cost, keywords and their other lines); the line listed is shown on the card in red and skipped.",
           "This file is written by tools/make_unsupported.py from the card data, so it is never out of step with the build.", "",
           "Also simplified, for every card: a Tactic can be cast in your own Main step, when you are attacked, and after blocks; a cast Tactic or Plan",
           "can be answered only by a counter or a Toll; one blocker for each attacker unless the card file's rules say two.", ""]
    if not part:
        out = out[:2] + ["Every one of the %d cards loads, can be played, and runs in full." % len(rows), "This file is written by tools/make_unsupported.py from the card data, so it is never out of step with the build.", ""] + out[6:]
    blank = sorted([c for c in cards.values() if c.get("blank")], key=lambda c: c["id"])
    out += [] if not blank else ["## Not offered yet (%d)" % len(blank), "",
            "These Tactics and Plans have no line that runs, so the table does not let anyone cast them (you or the rival), and the Stockpile roll leaves them out.", ""]
    out += ["- `%s` **%s** (%s)" % (c["id"], c["name"], c["type"]) for c in blank] + [""]
    for k in sorted(by):
        out += ["## %s (%d)" % (k, len(by[k])), ""]
        for c, u in sorted(by[k], key=lambda t: t[0]["id"]):
            out.append("- `%s` **%s** (%s): %s" % (c["id"], c["name"], c["type"], " | ".join(C.shown(C.table_words(x)) for x in u)))
        out.append("")
    with open(os.path.join(ROOT, "UNSUPPORTED.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(out))
    print("%d cards, %d in full, %d in part" % (len(rows), len(rows) - len(part), len(part)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
