#!/usr/bin/env python3
"""Copies the PC game's own card wording into a module the browser can import (the PC files also need the 3D window).
    python3 pick_words.py <game folder> <out folder>      writes grindline_webwords.py and changes nothing else.
If a later build moves or renames one of these functions, this step stops with its name."""
import ast, os, sys
WANT = {"grindline3d.py": ["_describe_card_for_ui"],
        "grindline_ui0717_table.py": ["special_words", "aim_words", "effect_words", "_plain_words", "_why_words"],
        "grindline_hand_card.py": ["ALIAS", "TYPE"], "grindline_char_creation.py": []}
out = ['"""Made by web/table/pick_words.py from the PC game\'s own files. Do not edit."""', "import re", "import grindline_play as gp",
       "LATEST_STATE = {'week': 1}", "CARD_TYPE_PALETTE = {'perk': {'tag': ''}}", "def _g(k, d=None): return {'gp': gp}.get(k, d)"]
for f, names in WANT.items():
    if not names:
        continue
    text = open(os.path.join(sys.argv[1], f), encoding="utf-8").read()
    found = {}
    for n in ast.parse(text).body:
        name = n.name if isinstance(n, ast.FunctionDef) else n.targets[0].id if isinstance(n, ast.Assign) and isinstance(n.targets[0], ast.Name) else None
        if name in names:
            found[name] = ast.get_source_segment(text, n)
    missing = [n for n in names if n not in found]
    if missing:
        raise SystemExit("pick_words: %s no longer has %s" % (f, ", ".join(missing)))
    out += ["# from " + f] + [found[n] for n in names]
open(os.path.join(sys.argv[2], "grindline_webwords.py"), "w", encoding="utf-8").write("\n\n".join(out) + "\n")
