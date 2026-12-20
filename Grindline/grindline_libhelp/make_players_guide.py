#!/usr/bin/env python3
"""Build the Player's Guide (.docx) from the same Help topics and data the game's Help screen uses, so the
printed guide and the in-game Help never disagree.

    py -3 grindline_libhelp/make_players_guide.py OUT.docx [PICTURES_DIR]

PICTURES_DIR holds stand-in renders (tests/test_libhelp_screens.py with RENDER_DIR set, and the game's
tools/test_072_ui_headless.py renders); any that are missing are skipped. Needs python-docx.
"""
import os
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
from docx import Document                         # noqa: E402
from docx.enum.text import WD_ALIGN_PARAGRAPH     # noqa: E402
from docx.shared import Inches, Pt, RGBColor      # noqa: E402

from grindline_libhelp import catalog as cat      # noqa: E402
from grindline_libhelp import helpdex as hx       # noqa: E402

BUILD = "0.7.10"
PICS = {   # topic id -> [(file, caption)]
    "start_title": [("01_title_screen.png", "The title screen (0.7.9; the Card Library and Help buttons join Field Guide in 0.7.10).")],
    "cards_basics": [("25_hand_hover_073.png", "Hover a card in the rack: its normal side, with cost, effect and flavour."),
                     ("26_hand_selected_play_window.png", "Click a card: its window, with Play Card and Put Back. Double-click in the rack plays it at once.")],
    "landing": [("21_square_land.png", "A landing window: the square, a line of flavour and what it offers.")],
    "roles": [("34_role_draft.png", "The Role Draft at the end of a week.")],
    "insurance": [("33_desk_insurance.png", "The Insurance window: three policies, Standard or Cut-Rate.")],
    "winning": [("29_standings_all_five.png", "Standings with the race strip showing all five ways to win.")],
    "library_screen": [("lh_04_title_library_payday_card.png", "The Card Library: kinds along the top, decks and groups on the left, the list in the middle, the card's front, back and description on the right."),
                       ("lh_05_title_library_art_card.png", "A card with Prism's art: the front is the art, the back is the normal card."),
                       ("lh_07_title_library_item_umbrella.png", "Searching \"umbrella\" under Items: a Herald counter, what it answers, and a link to its rules.")],
    "help_screen": [("lh_08_title_help_topics.png", "Help: topics grouped on the left, the topic on the right with Related links and Card Library links."),
                    ("lh_10_title_help_a_to_z.png", "The A to Z index."),
                    ("lh_11_title_help_travellers_soon.png", "A topic that isn't in a build yet carries a badge.")],
}
BADGE = {"next_build": "Coming in the next build (0.7.10)", "designed": "Designed and agreed, not built yet"}


def para(doc, text, style=None, italic=False, bold=False, size=None, color=None):
    p = doc.add_paragraph(style=style) if style else doc.add_paragraph()
    r = p.add_run(text)
    r.italic, r.bold = italic, bold
    if size:
        r.font.size = Pt(size)
    if color:
        r.font.color.rgb = RGBColor(*color)
    return p


def table(doc, head, rows):
    t = doc.add_table(rows=1, cols=len(head))
    t.style = "Light Grid Accent 1" if "Light Grid Accent 1" in [s.name for s in doc.styles] else t.style
    for i, h in enumerate(head):
        t.rows[0].cells[i].text = h
    for r in rows:
        cells = t.add_row().cells
        for i, v in enumerate(r):
            cells[i].text = str(v)
    doc.add_paragraph()


def pic(doc, pics_dir, fn, cap):
    p = os.path.join(pics_dir or "", fn)
    jp = os.path.splitext(p)[0] + ".jpg"
    if pics_dir and os.path.exists(jp):
        p = jp
    if not pics_dir or not os.path.exists(p):
        return False
    doc.add_picture(p, width=Inches(6.3))
    doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
    para(doc, cap, italic=True, size=9, color=(110, 96, 90)).alignment = WD_ALIGN_PARAGRAPH.CENTER
    return True


def extra_tables(doc, tid, lib, h):
    if tid == "seasons":
        modes = h._file("modes") or {}
        table(doc, ["Season", "Length", "What it means"],
              [(m.get("label"), m.get("short"), m.get("blurb")) for m in modes.get("modes") or []])
    elif tid == "character_creation":
        table(doc, ["Starter gear", "What it does"], [(e["name"], e["effect"]) for e in lib.search("", deck_group="Starter gear")])
    elif tid == "nightmarket":
        table(doc, ["Stall or deal", "Cost", "What you get"],
              [(e["name"], e["cost"] or "-", e["effect"]) for e in lib.search("", deck_group="Night Market")])
    elif tid == "insurance":
        table(doc, ["Policy", "Cost", "Covers"], [(e["name"], e["cost"], e["effect"]) for e in lib.search("", deck_group="Insurance")])
    elif tid == "stocks":
        table(doc, ["Stock", "Price", "How it moves"], [(e["name"], e["cost"], e["effect"]) for e in lib.search("", deck_group="Stocks")])
    elif tid == "move_house":
        table(doc, ["Home", "What it costs and gives"], [(e["name"], e["effect"]) for e in lib.search("", deck_group="Homes")])
    elif tid == "keys":
        table(doc, ["Key", "Does"], [
            ("B / I / X / L / P", "Shop, Insurance, Stocks, Night Market, Property (on your turn)"),
            ("C or F2", "Card Library"), ("F1 or ?", "Help"), ("F5 or Ctrl+S", "Save"),
            ("A / D or arrows", "Step through your hand"), ("Double-click", "Play a card from the rack"),
            ("Enter / Space", "Confirm"), ("Esc", "Close or step back"), ("N", "The Herald"), ("T", "Standings"),
            ("R", "Fold the roster"), ("Tab", "My Stats"), ("[  ]", "Deck / Discard piles"), ("M", "Board view"),
            ("Home", "Center on your piece"), ("+ / - or wheel", "Zoom"), ("V", "Turn speed"), ("U", "Sound on/off"),
            ("F or F11", "Full screen"),
        ])


def build(out, pics_dir=None):
    lib = cat.Catalog(HERE)
    h = hx.Help(HERE)
    doc = Document()
    st = doc.styles["Normal"]
    st.font.name = "Calibri"
    st.font.size = Pt(11)
    doc.add_heading(f"GRINDLINE {BUILD} · Player's Guide", 0)
    para(doc, "Simulacrum Studios · Crosstown Tabletop Edition · December 2026", italic=True, color=(110, 96, 90))
    para(doc, "This guide covers build 0.7.9 and what the next build (0.7.10) adds. It is printed from the same "
              "words as the game's own Help screen (F1), and every number in it is read from the game's data files, "
              "so the guide and the game agree. Anything not in a build yet is marked, in colour, as coming in the "
              "next build or as designed and not built yet. Pictures are stand-in renders of the interface (the 3D "
              "board itself isn't drawn in them).")
    kinds = lib.kind_counts()
    para(doc, f"The Card Library in this build lists {len(lib.entries)} things: "
              + ", ".join(f"{n} {k.lower()}{'s' if k not in ('Market', 'Life', 'Setup') else ''}" for k, n in kinds.items() if n) + ".")

    doc.add_heading("1. Install and start", 1)
    for t in ("Install: unzip the build and double-click Install-Game.cmd. It copies the game to C:\\Scripts\\Grindline, "
              "installs the Python packages, copies the team's art from the Drive mirror if it is on the PC, and points the "
              "Desktop and Start menu shortcuts at it. Your saves and settings are kept.",
              "Play: double-click GRINDLINE on the Desktop (or GRINDLINE.cmd in the install folder). It always opens the "
              "title screen. The classic text edition is still there: GRINDLINE.cmd --text."):
        para(doc, t, style="List Bullet")

    n = 2
    for g in h.groups:
        topics = h.group_topics(g)
        if not topics:
            continue
        doc.add_heading(f"{n}. {g}", 1)
        n += 1
        for t in topics:
            doc.add_heading(t["title"], 2)
            if t["status"] != "in_build":
                para(doc, BADGE.get(t["status"], t["status_label"]), bold=True, color=(200, 90, 40))
            for ptxt in t["paras"]:
                para(doc, ptxt)
            extra_tables(doc, t["id"], lib, h)
            for fn, cap in PICS.get(t["id"], []):
                pic(doc, pics_dir, fn, cap)
            refs = [h.get(r)["title"] for r in t.get("related") or [] if h.get(r)]
            if refs:
                para(doc, "See also: " + "; ".join(refs), italic=True, size=9, color=(110, 96, 90))

    doc.add_heading(f"{n}. What's new since the 0.7.4 guide", 1)
    n += 1
    new = [
        ("0.7.5", "The board grows to 40 squares and every square does something. Property: eight lots on the crossover roads, bought after your first lap, two upgrades each, rent, Sunday tenants, upkeep, tax and property events."),
        ("0.7.6", "Role decks and the Role Draft; you buy your own insurance, gear and homes (Move House); rivals hold grudges; the race strip under Standings; Family Table."),
        ("0.7.7", "Pastel bubble buttons; Clock's balance pass (pay, wins, Loft price, Clinic thresholds, difficulty, Endless costs); Haggle never traps you; every window can be left."),
        ("0.7.8", "Tally's bugs fixed; Prism's full-art starter cards; Roz's tier lines name the right weeks in every season length; a stray Enter no longer ends the week."),
        ("0.7.9", "Prism's card art ships inside the download (122 cards). Hover a card to read its normal side, click to open its window, double-click to play. Property postcards and Night Market stall pictures show."),
        ("0.7.10 (next build)", "The Card Library and searchable Help; choose your character as a 2D standee with a matching roster portrait; the five travellers; one Market button with a picture for each kind of shopping, and a plain description on everything for sale."),
    ]
    for v, s in new:
        p = doc.add_paragraph(style="List Bullet")
        p.add_run(v + ": ").bold = True
        p.add_run(s)

    doc.add_heading(f"{n}. Not in a build yet", 1)
    para(doc, "These are in this guide and in Help so players know what's coming. Each one drops its mark by itself in "
              "Help once its files are in the game.")
    rows = [(t["title"], BADGE.get(t["status"], t["status"])) for t in h.not_in_build()]
    table(doc, ["Feature", "Where it stands"], rows)
    doc.save(out)
    return out, len(h.topics), len(lib.entries), rows


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else "GRINDLINE_Players_Guide.docx"
    res = build(out, sys.argv[2] if len(sys.argv) > 2 else None)
    print(f"wrote {res[0]}: {res[1]} topics, {res[2]} Library entries; not in a build: {[r[0] for r in res[3]]}")
