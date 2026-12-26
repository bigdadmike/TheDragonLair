#!/usr/bin/env python3
"""GRINDLINE 0.7.17 painted art, without a screen (grindline_art0717.py): every art path the code names is listed and
exists here or falls back; the board scenes stay off lots, names and road and never share a lawn in one week; words
wrap by width; the furnishings follow what you own; the PC art list, when given, holds every file.

  python tools/test_0717_art.py [--pc-list PCLIST.txt]     (needs ursina and pillow; no window is opened)
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
os.chdir(HERE)
import grindline_art0717 as A                                   # noqa: E402

BAD = []


def check(name, ok, info=""):
    print(("PASS  " if ok else "FAIL  ") + name + ("" if ok else f"   {info}"))
    if not ok:
        BAD.append(name)


src = open(os.path.join(HERE, "grindline_art0717.py"), encoding="utf-8").read()
lots = json.load(open(os.path.join(HERE, "grindline_lots.json"), encoding="utf-8"))["lots"]


def test_paths():
    here = [n for n in A.ART if A.art_path(n)]
    gone = [A.ART[n][0] for n in A.ART if not A.art_path(n)]
    print(f"      {len(here)} of {len(A.ART)} pictures are here; falling back: {', '.join(gone) or 'none'}")
    named = {m for m in re.findall(r'"([\w/]+\.png)"', src) if "/" in m}
    check("every art path in the code is in the ART list", named == {v[0] for v in A.ART.values()}, named)
    used = set(re.findall(r'(?:tex|pil)\("(\w+)"\)', src))
    check("every picture asked for by name is in the list", used <= set(A.ART), used - set(A.ART))
    check("no key names a missing list entry", {b[0] for b in A.SCENE_SPOT.values()} <= set(A.ART)
          and set(A.CLERK.values()) <= set(A.ART) and set(A.STORE_ART.values()) <= set(A.ART)
          and set(A.HOME_ROOM.values()) <= set(A.ART) and set(A.TOAST_ICON.values()) <= set(A.ART)
          and all("prop_" + k in A.ART for r in A.ROOM_SPOTS.values() for k in r))
    if "--pc-list" in sys.argv:
        txt = open(sys.argv[sys.argv.index("--pc-list") + 1], encoding="utf-8").read().replace("\\_", "_")
        miss = [v[0] for v in A.ART.values() if "art/" + v[0] not in txt]
        check("the PC has every picture", not miss, miss)
    for n in here:
        im = A.pil(n)
        if im is None or max(im.size) > A.ART[n][1] + 6:
            check(f"{n} opens and is shrunk", False, im and im.size)
    check("pictures open and are shrunk to size", True)


def test_missing():
    old, A.HERE = A.HERE, os.path.join(HERE, "no_such_folder")
    keep = A._ST["pil"], A._ST["tex"]
    A._ST["pil"], A._ST["tex"] = {}, {}
    try:
        check("with no art at all every picture is None, nothing raises", all(A.tex(n) is None for n in A.ART))
        check("no page, no furnished home, no landing frame, no snow",
              A.herald_page_pil() is None and A.home_tex("loft", ["couch"]) is None and A._landing_pil() is None and A._snow_pil() is None)
        check("an option with no picture says so", A.option_picture({"id": "desk_shop"}, {"key": "g"}) is None)
    finally:
        A.HERE, (A._ST["pil"], A._ST["tex"]) = old, keep


def _hit(a, b):
    return a[0] < b[2] and a[2] > b[0] and a[1] < b[3] and a[3] > b[1]


def test_board():
    A._G["LOTS074"] = {"lots": lots}
    boxes = []
    for k, v in lots.items():
        x, _y, z = v["xyz"]
        s = 0.95 * float(v.get("scale", 1))
        boxes.append((k, (x - s, z - s, x + s, z + s)))
        lx, lz = v["label_xz"]
        hx, hz = v["label_half"]
        boxes.append((k + " name", (lx - hx, lz - hz, lx + hx, lz + hz)))
    for fn, spec in A.SCENE_SPOT.items():
        for x, z, w, d in spec[1:]:
            r = (x - w * 0.46, z - d * 0.46, x + w * 0.46, z + d * 0.46)
            bad = [k for k, b in boxes if _hit(r, b)]
            check(f"{fn} at {x}, {z} covers no lot and no name", not bad, bad)
    for i, b in enumerate(A.BOATS):
        x, z, w = b[4:]
        r = (x - w * 0.4, z - w * 0.3, x + w * 0.4, z + w * 0.3)
        bad = [k for k, q in boxes if _hit(r, q)]
        check(f"boat {i} is clear of lots and names", not bad, bad)
    if A.pil("scene_snow") is not None:
        im = A._snow_pil().getchannel("A")
        dirty = []
        for k, b in boxes:
            if not k.endswith("name"):
                continue
            px = [im.getpixel((min(im.width - 1, max(0, int((x / A.MAT_W + 0.5) * im.width))),
                               min(im.height - 1, max(0, int((0.5 - z / A.MAT_D) * im.height)))))
                  for x in (b[0], (b[0] + b[2]) / 2, b[2]) for z in (b[1], (b[1] + b[3]) / 2, b[3])]
            if max(px) > 60:
                dirty.append((k, max(px)))
        check("snow leaves every painted name clear", not dirty, dirty)
    import grindline_ui073 as u3
    sc = json.load(open(os.path.join(HERE, "art", "board_kawaii", "town", "town_scenes.json"), encoding="utf-8"))["scenes"]
    clash, seen = [], set()
    for wk in range(1, 73):
        on = [s["file"] for s in sc if u3._scene_on(s, wk)]
        seen |= set(on)
        spots = [p for f in on for p in A.SCENE_SPOT[f][1:]]
        if len(spots) != len(set(spots)):
            clash.append((wk, on))
    check("two scenes never lie on one lawn in the same week", not clash, clash)
    check("every scene has a week in the first 24 or a year", seen == set(A.SCENE_SPOT), seen)


def test_words():
    long = "Permanent gear: +6 bonus hours every week, +15 Joy, and full immunity to Transit Strike hour losses. Retail only."
    ls, sc = A._fill_block([long, "A line of flavor."], 0.40, 0.12, 0.70)
    check("words fill the space and none is lost", " ".join(ls).startswith(long) and sc >= 0.6, (ls, sc))
    check("no line is wider than its space", all(A._tw(x, sc) <= 0.401 for x in ls))
    check("no cut mark in the layer", "…" not in src and '"..."' not in src)
    check("no pale words: windows use dark ink", "CREAM_HI" not in src and "BRASS_HI" not in src)


class P:
    gear, tier, housing_idx, completed_tracks, hand, deck, discard = {}, 1, 0, set(), [], [], []


def test_home():
    p = P()
    check("an empty start", A.furniture_for(p) == [])
    p.gear, p.tier, p.housing_idx, p.completed_tracks = {"espresso": 1, "smarthome": 1, "monitors": 1}, 4, 1, {"x"}
    p.discard = [{"id": "smart_planner"}, {"id": "side_quest_kit"}]
    check("all eight furnishings show when you own them", set(A.furniture_for(p)) == set(A.FURNITURE_NAME), A.furniture_for(p))
    for room in A.ROOM_SPOTS:
        check(f"{room} has a place for all eight", set(A.ROOM_SPOTS[room]) == set(A.FURNITURE_NAME))
        if A.pil(room) is not None:
            check(f"{room} draws furnished", A.home_pil(room, list(A.FURNITURE_NAME)).size[0] > 300)


def test_places():
    shell = (-0.6, -0.4, 0.6, 0.4)
    spots = [(-0.5, -0.3), (0.5, -0.3)]
    check("a clerk goes to the clear corner", A.free_spot([(-0.6, -0.4, -0.3, -0.2)], shell, 0.15, 0.15, spots) == (0.5, -0.3))
    check("no clear corner, no clerk", A.free_spot([(-0.6, -0.4, 0.6, 0.4)], shell, 0.15, 0.15, spots) is None)
    ev = [{"type": "property", "kind": "repair", "caption": "The boiler broke. $40."}, {"type": "property", "kind": "town", "caption": "Up it goes.", "market": 1.1}]
    check("a repair message gets the wrench", A.toast_icon("The boiler broke. $40.", ev) == "icon_repair")
    check("a rising market gets the green arrow", A.toast_icon("Up it goes.", ev) == "icon_market_up")
    check("other messages get no icon", A.toast_icon("Hello.", ev) is None)


def test_board_of_the_week():
    have = [n for n in A.MAT_ORDER if A.mat_file(n)]
    check("six painted boards for the town scenes", len(have) == 6, str(have))
    picks = [A.pick_mat(w) for w in range(1, 49)]
    check("every one of them comes up in a season", set(have) <= set(picks), str(sorted(set(picks))))
    keep = A.mat_file
    A.mat_file = lambda n: None
    check("without the pictures the plain board stays", {A.pick_mat(w) for w in range(1, 49)} == {""})
    A.mat_file = keep


if __name__ == "__main__":
    for t in (test_paths, test_missing, test_board, test_words, test_home, test_places, test_board_of_the_week):
        t()
    print(f"\n{'ALL PASS' if not BAD else str(len(BAD)) + ' FAILED: ' + '; '.join(BAD)}")
    sys.exit(1 if BAD else 0)
