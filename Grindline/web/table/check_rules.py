#!/usr/bin/env python3
"""Does the browser copy play the same season as the PC game's own folder?   python3 check_rules.py <game folder> <built folder>
The build leaves out files the browser cannot use. If one of them was needed, the rules can go on without it and say nothing,
so this plays the same random answers through both and stops the build at the first difference."""
import json, os, random, sys, tempfile, shutil
game, out = map(os.path.abspath, sys.argv[1:3])
src = open(os.path.join(out, "bridge.py"), encoding="utf-8").read()
words = tempfile.mkdtemp(); shutil.copy(os.path.join(out, "game", "grindline_webwords.py"), words)


def season(folder, seed, answers):
    for m in [m for m in sys.modules if m.startswith("grindline")]:
        del sys.modules[m]
    keep = list(sys.path)
    sys.path[:] = [folder] + keep + [words]
    ns = {"__name__": "bridge"}
    exec(compile(src.replace('GAME_DIR = "/game"', "GAME_DIR = %r" % folder), "bridge", "exec"), ns)
    R, snaps, said = random.Random(seed), [], []

    def live(text):
        snaps.append(text)
        if answers is not None:
            return answers[len(snaps) - 1] if len(snaps) <= len(answers) else None
        s = json.loads(text); m = s["menu"] or {}
        if m.get("id") == "human_pick":
            p = [c["key"] for c in s["faces"] or [] if c["key"]]; a = R.choice(p) if p and R.random() < .75 else "e"
        else:
            o = [x["key"] for x in m.get("options") or [] if not x.get("disabled") and x.get("key") is not None] or [c["key"] for c in s["choices"]][:3] or [""]
            a = str(R.choice(o)) if len(said) > 5 else ""
        said.append(str(a)); return said[-1] if len(said) < 700 else None

    try:
        ns["play"](json.dumps(["--seed", str(seed), "--mode", "standard_36"]), "[]", live)
    finally:
        sys.path[:] = keep
    return snaps, said


for seed in (3, 11):
    a, said = season(game, seed, None)
    b, _ = season(os.path.join(out, "game"), seed, said)
    bad = next((i for i, (x, y) in enumerate(zip(a, b)) if x != y), None)
    if bad is not None or len(a) != len(b):
        x, y = json.loads(a[bad or 0]), json.loads(b[bad or 0])
        raise SystemExit("check_rules: season %d differs from the PC game at question %s: PC asks %r, browser asks %r" % (seed, bad, x["prompt"], y["prompt"]))
    print("check_rules: season %d, %d questions, the same as the PC game" % (seed, len(a)))
