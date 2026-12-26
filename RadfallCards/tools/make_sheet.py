"""Write print/RADFALL_new-cards_print-sheet.html: the cards of the newest factions, nine to a page, poker size, ready to print and cut.
    python tools/make_sheet.py                 the factions that are not in the first five (Glass, Rust, Choir today)
    python tools/make_sheet.py Hollow Road     any factions you name
Factions and colours come from the card file, so a new faction prints with no change here."""
import html
import json
import os
import sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from radfall import cards as C


def main():
    cards = C.load_cards()
    fac = C.derive_factions(cards)
    table = json.load(open(os.path.join(C.DATA, "table.json"), encoding="utf-8"))
    want = sys.argv[1:] or list(fac)[5:]
    rarity = {"C": "tin", "U": "copper", "R": "silver", "M": "glow-green", "B": "basic"}
    picked = [c for c in cards.values() if c["factions"] and c["factions"][0] in want and len(c["factions"]) == 1 and not c["vault"]]
    picked.sort(key=lambda c: (want.index(c["factions"][0]), c["id"]))
    out = ["<!DOCTYPE html><html lang='en'><head><meta charset='utf-8'><title>RADFALL: the Card Game. Print sheet: %s</title><style>" % html.escape(", ".join(want)),
           "@page{size:letter;margin:0.4in}body{font-family:Georgia,serif;margin:0;color:#1b1814}",
           ".page{display:grid;grid-template-columns:repeat(3,2.5in);grid-auto-rows:3.5in;gap:0;page-break-after:always;width:7.5in;margin:0 auto}",
           ".card{box-sizing:border-box;border:1px dashed #999;padding:0.09in;display:flex;flex-direction:column;overflow:hidden}",
           ".in{border:3px solid var(--c);border-radius:8px;flex:1;display:flex;flex-direction:column;padding:6px;background:#fbf8f0}",
           ".nm{font-weight:bold;font-size:11.5pt;line-height:1.1}.cost{font-size:8.5pt;color:#444;margin-top:2px}",
           ".art{height:0.9in;margin:5px 0;border:1px solid var(--c);background:repeating-linear-gradient(135deg,#eee8d8,#eee8d8 6px,#e4dcc8 6px,#e4dcc8 12px)}",
           ".ty{font-size:8pt;text-transform:uppercase;letter-spacing:.06em;border-bottom:1px solid var(--c);padding-bottom:2px}",
           ".tx{font-size:8.5pt;line-height:1.25;margin-top:4px;white-space:pre-line;flex:1}.fl{font-size:7.5pt;font-style:italic;color:#555}",
           ".ft{display:flex;justify-content:space-between;align-items:flex-end;font-size:7pt;color:#555}.pt{font-size:14pt;font-weight:bold;color:#1b1814}",
           "h1{font-size:14pt;margin:8px auto;width:7.5in}@media screen{body{background:#ddd}.page{background:#fff;margin:12px auto}}",
           "</style></head><body>",
           "<h1>RADFALL: the Card Game. Playtest print sheet: %s. %d cards, nine to a page. Print at 100%%, cut on the dashed lines.</h1>" % (html.escape(", ".join(want)), len(picked))]
    for i in range(0, len(picked), 9):
        out.append("<div class='page'>")
        for c in picked[i:i + 9]:
            f = c["factions"][0]
            col = table.get("colours", {}).get(f) or table.get("colour_names", {}).get(fac[f].get("colour") or "", [120, 120, 120])
            extra = []
            if c.get("equip") is not None and "Equip" not in c["show"]:
                extra.append("Equip {%s}" % c["equip"])
            out.append("<div class='card'><div class='in' style='--c:rgb(%d,%d,%d)'><div class='nm'>%s</div><div class='cost'>%s</div><div class='art'></div>"
                       "<div class='ty'>%s</div><div class='tx'>%s</div><div class='fl'>%s</div><div class='ft'><span>%s · %s · %s</span><span class='pt'>%s</span></div></div></div>" % (
                           col[0], col[1], col[2], html.escape(c["name"]), html.escape(c.get("cost_text", "") or ("basic Site" if c["kind"] == "Site" else "")),
                           html.escape(c["type"]), html.escape(c["show"]), html.escape(c.get("flavor", "")), html.escape(f), rarity.get(c["rarity"], c["rarity"]),
                           html.escape(c["id"]), ("%s/%s" % (c["power"], c["toughness"])) if c.get("power") not in (None, "") else ""))
        out.append("</div>")
    out.append("</body></html>")
    path = os.path.join(ROOT, "print", "RADFALL_new-cards_print-sheet.html" if not sys.argv[1:] else "RADFALL_%s_print-sheet.html" % "-".join(want))
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(out))
    print("%d cards on %d pages: %s" % (len(picked), (len(picked) + 8) // 9, path))
    return 0


if __name__ == "__main__":
    sys.exit(main())
