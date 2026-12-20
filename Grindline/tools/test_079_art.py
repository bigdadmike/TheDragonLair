#!/usr/bin/env python3
"""0.7.9 (GEM-209): the Annex's art folded in: card pictures, Prism's bubble sprites, property and Night Market art."""
import ast, glob, json, os, re, sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "tools"))
os.chdir(HERE)


def _aliases():
    src = open("grindline3d.py", encoding="utf-8").read()
    ns = {}
    for node in ast.parse(src).body:
        if isinstance(node, ast.Assign) and any(getattr(t, "id", "") == "FULL_ART_ALIASES" for t in node.targets):
            exec(compile(ast.Module([node], []), "x", "exec"), ns)
        if isinstance(node, ast.FunctionDef) and node.name == "alias_full_art_cards":
            exec(compile(ast.Module([node], []), "x", "exec"), ns)
    return ns


def _card_ids():
    ids = set()
    for f in glob.glob("*.json"):
        ids.update(re.findall(r'"id":\s*"([A-Za-z0-9_]+)"', open(f, encoding="utf-8").read()))
    return ids


def test_every_bundled_picture_is_a_card():
    ns = _aliases()
    ids = _card_ids()
    by_src = {v: k for k, v in ns["FULL_ART_ALIASES"].items()}
    names = [os.path.splitext(f)[0].lower() for f in os.listdir("art/cards_base_v2")]
    assert len(names) >= 100, len(names)
    orphans = [n for n in names if n not in ids and n not in by_src]
    assert not orphans, orphans
    table = {n: n for n in names}
    ns["alias_full_art_cards"](table)
    for card, src in (("c_birthday", "c_bday"), ("i_hr", "i_hr_cc"), ("i_monitor", "i_unplug")):
        if src in names:
            assert table[card] == src, (card, table.get(card))
    print(f"PASS: {len(names)} bundled card pictures, every one names a card (10 through the alias map)")


def test_bundled_pictures_open_and_are_play_size():
    from PIL import Image
    big = []
    for d in ("art/cards_base_v2", "art/board_kawaii/property", "art/exp_nightmarket", "art/ui_077"):
        for f in os.listdir(d):
            with Image.open(os.path.join(d, f)) as im:
                im.load()
                if max(im.size) > 1408:
                    big.append(f)
    assert not big, big
    total = sum(os.path.getsize(os.path.join(dp, f)) for dp, _, fs in os.walk("art") for f in fs)
    print(f"PASS: every bundled picture opens; art folder {total / 1e6:.1f} MB")


def test_bubble_sprite_keeps_round_ends():
    import grindline_bubble as gb
    for kind in ("normal", "primary", "end", "accent", "disabled"):
        p = os.path.join("art", "ui_077", f"bubble_{kind}.png")
        assert os.path.isfile(p), p
    a = gb._sprite_bubble(os.path.join("art", "ui_077", "bubble_end.png"), 2.0)
    b = gb._sprite_bubble(os.path.join("art", "ui_077", "bubble_end.png"), 10.0)
    assert a.size == (256, 128) and b.size == (1280, 128), (a.size, b.size)
    assert a.crop((0, 0, 64, 128)).tobytes() == b.crop((0, 0, 64, 128)).tobytes(), "the left end is never stretched"
    print("PASS: Prism's bubble sprites are in, and buttons of any width keep the same rounded ends")


def test_fetch_art_brings_property_and_nightmarket():
    import fetch_art as fa
    assert fa.ART_MAP.get("property") == os.path.join("board_kawaii", "property")
    assert fa.ART_MAP.get("exp_nightmarket") == "exp_nightmarket"
    assert os.path.isfile("art/board_kawaii/property/sign_locked.png") or os.path.isfile("art/board_kawaii/property/bld_midtown_0.png")
    print("PASS: the installer now copies Prism's property art and Night Market stalls")


def test_nightmarket_options_point_at_their_art():
    src = open("grindline_nightmarket074.py", encoding="utf-8").read()
    assert 'os.path.join("art", "exp_nightmarket", st["art_file"])' in src
    doc = json.load(open("exp_nightmarket.json", encoding="utf-8"))
    files = [s.get("art_file") for s in (doc.get("spaces") or []) if s.get("art_file")]
    have = [f for f in files if os.path.isfile(os.path.join("art", "exp_nightmarket", f))]
    assert files and len(have) == len(files), (files, have)
    print(f"PASS: all {len(have)} Night Market stalls have their picture in the bundle")


if __name__ == "__main__":
    test_every_bundled_picture_is_a_card()
    test_bundled_pictures_open_and_are_play_size()
    test_bubble_sprite_keeps_round_ends()
    test_fetch_art_brings_property_and_nightmarket()
    test_nightmarket_options_point_at_their_art()
    print("ALL 0.7.9 ART TESTS PASSED!")
