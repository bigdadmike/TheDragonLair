"""GRINDLINE 0.7.16 checks (GEM-385 / GEM-613, Duet).   python tools/test_0716.py

What this checks without a window:
  item 12  a played card reads "Already played this week" even after the hand was copied (the mark rides on the card)
  item 13  the dream step in the pick menu has its own name and card_id
  item 14  Gandor's ruling: a Clout card can always be played; at maximum it adds nothing and says so
  items 3  haggle, Prize Wheel and bump dice go through own_roll(): system dice draw exactly as before
  item 5   no window text is cut with "..." where 0.7.16 replaced the cut (the helpers wrap or shrink)
  larger card type: every card in the catalogue is painted with its whole rules text, and at what size
  the art fetch finds a folder Drive renamed "<name> (1)"; the installer sets stale code aside, never deletes
  full bot seasons still finish
What needs a window is in QA/ of the build: the pair walk, the screenshots and the hand-played season.
"""
import contextlib
import io
import json
import os
import random
import re
import sys
import tempfile

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import grindline_play as gp

FAILS = []


def check(name, ok, info=""):
    print(("PASS: " if ok else "FAIL: ") + name + (f"  ({info})" if info and not ok else ""))
    if not ok:
        FAILS.append(name)


def seat():
    data = gp.load_data()
    p = gp.RivalState(data["rivals"][0], data)
    return data, p


def src(name):
    return open(os.path.join(HERE, name), encoding="utf-8").read()


def test_played_card_reason():
    data, p = seat()
    card = {"id": "x_shift", "type": "shift", "name": "Weekend Shift", "hours": 8}
    old_week = gp.PLAY.get("week")
    gp.PLAY["week"] = 7
    try:
        card["_played_week"] = 7
        copy_of_card = json.loads(json.dumps(card))             # what a save and resume, or the browser copy, does
        r = gp._disabled_card_reason(p, copy_of_card, 40, 8, 48, set(), False, data, {}, {})
        check("item 12: a played card says 'Already played this week' after the hand was copied", r == "Already played this week", r)
        copy_of_card["_played_week"] = 6
        r2 = gp._disabled_card_reason(p, copy_of_card, 40, 46, 48, set(), False, data, {}, {})
        check("item 12: last week's mark does not stick to the card", r2 != "Already played this week", r2)
    finally:
        gp.PLAY["week"] = old_week
    s = src("grindline_play.py")
    check("item 12: the engine marks the card when it is played", 'p.hand[c_idx]["_played_week"] = week' in s)
    check("item 12: the rack keeps the played card and names the reason",
          'ureason = "Already played this week"' in src("grindline3d.py"))


def test_clout_at_maximum():
    data, p = seat()
    card = {"id": "x_net", "type": "network", "name": "Coffee Chat", "hours": 4, "clout": 6}
    p.standing = 30
    cost, eff, _h, full = gp._cand_cost_and_effect(p, "network", card, card, 4, 0, 100)
    check("item 14: at full Clout the card says it still counts", "counts as played" in eff and "full" in full.lower(), eff)
    p.standing = 12
    cost, eff, _h, full = gp._cand_cost_and_effect(p, "network", card, card, 4, 0, 100)
    check("item 14: below the maximum the card reads as before", eff == "+6 Clout", eff)
    p.standing = 30
    r = gp._disabled_card_reason(p, card, 40, 38, 40, set(), False, data, {}, {})
    check("item 14: the refusal 'Clout already at maximum' is gone", "maximum" not in r, r)
    s = src("grindline_play.py")
    check("item 14: a Clout card is offered at maximum and marks the week's Clout card as played",
          'elif ctype == "network" and (p.standing >= 30 or c_gap <= 0):' in s and "It still counts." in s)


def test_dream_step_label():
    s = src("grindline_play.py")
    check("item 13: the dream step takes its name and id from the milestone",
          'name = payload["ms"].get("name") or "Ambition Step"' in s and '"card_id": ms_id or' in s)


def test_own_roll_keeps_system_dice():
    data, p = seat()
    p.human = False
    for sides in (6, 12, 20):
        a, b = random.Random(11), random.Random(11)
        got = [gp.own_roll(p, a, sides, "t", "s") for _ in range(50)]
        want = [b.randint(1, sides) for _ in range(50)]
        check(f"item 3: own_roll draws the same d{sides} numbers as before for system dice and rivals", got == want)
    sh = src("grindline_shop.py")
    check("item 3: Haggle and the Prize Wheel ask the player's own dice", sh.count("own_roll(") >= 2)
    check("item 2 and 3: a bump tells both seats", "tell_bumped" in src("grindline_squares.py") and "SQUARES.tell_bumped(p)" in src("grindline_play.py"))


def test_no_dotted_cuts():
    g3 = src("grindline3d.py")
    a = g3.index("def _format_rival_event_caption(")
    b = g3.index("\ndef ", a + 10)
    check("item 5: rival captions are wrapped, not cut", 'placeholder="..."' not in g3[a:b])
    check("item 5: Week Closed's Herald row is wrapped, not cut", "wrap_lines_0716(hl_row, 98, 2)" in g3)
    check("item 5: buttons measure their label and never use textwrap.shorten",
          "fit_label_0716(" in g3 and "def fit_label_0716" in g3)
    ns = {}
    blk = g3[g3.index("def wrap_lines_0716("):g3.index("def set_fitted_0716(")]
    exec("import textwrap\n" + blk, ns)
    long_line = "Tanner Vance was promoted to Senior Apprentice and bought the corner lot on Southside with it"
    out = ns["wrap_lines_0716"](long_line, 62, 2)
    check("item 5: a long line keeps every word on two lines", out.replace("\n", " ") == long_line and out.count("\n") == 1, out)


def test_card_faces():
    """Paint every catalogue card with the real painter and font files, without a window."""
    try:
        from PIL import Image, ImageDraw, ImageFont
    except Exception:
        check("larger card type: Pillow is here to paint with", False, "Pillow missing")
        return
    g3 = src("grindline3d.py")
    a = g3.index("CARD_FIT_0716 = {}")
    b = g3.index("\ndef ", g3.index("def paint_procedural_kawaii_card_pil(") + 10)
    fa = g3.index("def _load_ui_font(")
    import grindline_fonts
    fns = {"os": os, "_FONTS16": grindline_fonts}                 # r2: the loader starts from the bundled fonts
    exec(g3[fa:g3.index("\ndef ", fa + 10)], fns)                 # the game's own font loader (system fonts)
    _load_ui_font = fns["_load_ui_font"]

    def _draw_colored_pil_line(d, x, y, text, font):
        d.text((x, y), text, fill=(36, 26, 24, 255), font=font)

    ns = {"Image": Image, "ImageDraw": ImageDraw, "_load_ui_font": _load_ui_font, "_no_bang": lambda s: str(s).replace("!", "."),
          "_draw_colored_pil_line": _draw_colored_pil_line, "_draw_kawaii_face": lambda *a, **k: None,
          "textwrap": __import__("textwrap"),
          "CARD_TYPE_PALETTE": {}, "INK_RGB": (36, 26, 24)}
    pal = {"frame": (200, 220, 250), "band": (60, 90, 160), "chip": (235, 240, 255), "tag": "CARD", "bg": (250, 248, 240),
           "ink": (36, 26, 24), "accent": (60, 90, 160)}

    class _Pal(dict):
        def get(self, k, d=None):
            return pal
        def __getitem__(self, k):
            return pal
    ns["CARD_TYPE_PALETTE"] = _Pal()
    try:
        exec(g3[a:b], ns)
    except Exception as exc:
        check("larger card type: the painter loads on its own", False, repr(exc))
        return
    paint = ns["paint_procedural_kawaii_card_pil"]
    data = gp.load_data()
    cards = {}
    for key in ("starter_deck",):
        for c in data.get(key) or []:
            cards[c.get("name")] = c
    try:
        import grindline_libhelp.catalog as cat
        for e in cat.catalog(HERE, fresh=True).entries:
            if e.get("kind") == "Card" and e.get("effect"):
                cards.setdefault(e["name"], {"name": e["name"], "type": e.get("paint") or "perk", "text": e["effect"],
                                             "_flavor": e.get("flavor") or ""})
    except Exception as exc:
        print(f"NOTE: catalogue not read ({exc}); painting the starter deck only")
    sizes, cut, err = {}, [], None
    for nm, c in cards.items():
        try:
            paint(c, act="shift", ch=int(c.get("hours", 4) or 4), eff_str="", rules_txt=str(c.get("text") or ""), cc=0,
                  flavor_txt=str(c.get("_flavor") or ""))
            sz, _n, whole, _f = ns["CARD_FIT_0716"].get(str(nm).replace("!", "."), (0, 0, False, 0))
            sizes[sz] = sizes.get(sz, 0) + 1
            if not whole:
                cut.append(nm)
        except Exception as exc:
            err = f"{nm}: {exc!r}"
            break
    check("larger card type: every card paints", err is None and len(cards) > 0, err or "no cards")
    check(f"larger card type: all {len(cards)} cards show their whole rules text",
          err is None and sum(sizes.values()) == len(cards) and not cut, ", ".join(cut[:6]) or "not all painted")
    small = sum(n for s, n in sizes.items() if s and s < 20)
    print("      rules type on the 480-wide face, px -> cards: " + ", ".join(f"{s}: {n}" for s, n in sorted(sizes.items(), reverse=True)))
    check("larger card type: nine cards in ten are set at 22 px or more (was 20 px for all, cut at 3 lines)",
          sum(n for s, n in sizes.items() if s >= 22) >= 0.9 * max(1, sum(sizes.values())), str(sizes))


def test_fetch_and_installer():
    import importlib.util
    spec = importlib.util.spec_from_file_location("fetch_art_0716", os.path.join(HERE, "tools", "fetch_art.py"))
    fa = importlib.util.module_from_spec(spec)
    try:
        spec.loader.exec_module(fa)
        from PIL import Image
        with tempfile.TemporaryDirectory() as td:
            drops = os.path.join(td, "Drops")
            hol = os.path.join(drops, "Art", "GRINDLINE", "holiday_v1 (1)")
            os.makedirs(hol)
            Image.new("RGBA", (8, 8), (200, 30, 30, 255)).save(os.path.join(hol, "standee_holiday_tree.png"))
            dest = os.path.join(td, "game")
            os.makedirs(dest)
            with contextlib.redirect_stdout(io.StringIO()):
                fa.fetch(drops, dest, force=True, verbose=False)
            check("item 15: holiday pictures in a folder named 'holiday_v1 (1)' land in art/holiday",
                  os.path.isfile(os.path.join(dest, "art", "holiday", "standee_holiday_tree.png")))
    except SystemExit:
        check("item 15: the art fetch ran", False, "fetch_art exited")
    except Exception as exc:
        check("item 15: the art fetch ran", False, repr(exc))
    ps = src(os.path.join("tools", "install.ps1"))
    check("installer: stale code is moved to _Delete, never deleted",
          "stale_code_" in ps and "Move-Item" in ps and "Remove-Item -LiteralPath $f.FullName" not in ps)
    check("installer: saves and settings are still kept", "$PlayerDirs = @('saves')" in ps and "grindline_settings.json" in ps)


def test_version_and_files():
    v = open(os.path.join(HERE, "VERSION.txt"), encoding="utf-8").read().strip()
    check("VERSION.txt says 0.7.16 or later", v.split("-")[0] >= "0.7.16", v)
    for fn in ("grindline_ui0716.py", "grindline_bootlog.py", "CHANGES_0.7.16.md", "Install-Game.cmd", "GRINDLINE.cmd"):
        check(f"{fn} is in the build", os.path.isfile(os.path.join(HERE, fn)))
    check("no afternoon bubble restyle rides along", "restyle_all()" not in src("grindline3d.py"))
    ld = src("grindline_loading0713.py")
    check("item 17: 'Press any key' waits for the main loop's first turn",
          "def loop_started(self):" in ld and "ov.loop_started()" in ld and "_prompt_pending" in ld)
    check("item 17: every start writes boot.log and arms the watchdog", "_BOOTLOG.arm()" in src("grindline3d.py"))
    import grindline_bootlog as bl
    check("item 17: the boot log module loads with no window", callable(bl.mark) and bl.WATCH_S == 60)


def test_bot_seasons():
    import subprocess
    ok, last = True, ""
    for seed in (3, 8):
        r = subprocess.run([sys.executable, os.path.join(HERE, "grindline_play.py"), "--auto", "--seed", str(seed)],
                           capture_output=True, text=True, timeout=600, cwd=HERE)
        last = (r.stdout or "")[-400:] + (r.stderr or "")[-400:]
        if r.returncode != 0 or "Traceback" in last:
            ok = False
            break
    check("two full text seasons on autopilot finish with no error", ok, last[-300:])


if __name__ == "__main__":
    for t in (test_played_card_reason, test_clout_at_maximum, test_dream_step_label, test_own_roll_keeps_system_dice,
              test_no_dotted_cuts, test_card_faces, test_fetch_and_installer, test_version_and_files, test_bot_seasons):
        try:
            t()
        except Exception as exc:
            import traceback
            traceback.print_exc()
            check(f"{t.__name__} ran", False, repr(exc))
    print()
    print("ALL 0.7.16 CHECKS PASSED!" if not FAILS else f"{len(FAILS)} FAILED: " + "; ".join(FAILS))
    sys.exit(1 if FAILS else 0)
