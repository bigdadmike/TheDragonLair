#!/usr/bin/env python3
"""GRINDLINE 0.8.4 Re-Wire Patcher r3 (Codez — closes Bosun's 14:21 PT DO-NOT-PACK blocker + all 5 r2 items).

Applies directly to an unpacked GRINDLINE 0.8.3 / 0.8.4 folder (preserving LF line endings):
  1. grindline_rulings0717.py:
     - Adds `_villa_winter_bonus(self, base_clear)` on `Rulings`.
     - Updates `party_options()` so the Villa choice says "Clears up to 3 Burnout" in winter.
     - Updates `villa_weekend()` to clear `base_clear + winter_bonus` Burnout.
  2. grindline_skills080.py:
     - Updates `SkillsFeatsManager.friendly_face()` so when `fit <= 0`, option "2" is greyed out
       with `disabled=True` and `reason=RL.full_words(p, "joy")` without duplicating the reason in the label.
  3. grindline_rules0717.py (Bosun 14:21 PT MUST-FIX):
     - Adds "0.8.4" to `can_continue()` so seasons saved in 0.8.4 can be continued!
  4. tools/test_080_step1.py, tools/test_0820.py, tools/test_081_notes.py (Bosun 14:21 PT):
     - Adds "0.8.4" to the VERSION.txt prefix checks in test_080_step1.py and test_0820.py.
     - Updates test_081_notes.py Friendly Face check to read `disabled_reason` (and `disabled`).
  5. VERSION.txt: bumps `0.8.3` -> `0.8.4` (LF).

Usage:
    python apply_grindline_084_rewire_patch.py /path/to/GRINDLINE_0.8.3 --check
    python apply_grindline_084_rewire_patch.py /path/to/GRINDLINE_0.8.3
"""
from __future__ import annotations

import argparse
import ast
import os
import sys

VILLA_OPT_ANCHOR = '            words = f"Clears up to {w[\'burnout_clear\']} Burnout, +{w[\'joy\']} Joy. The Villa earns no rent money this Sunday."'
VILLA_OPT_REPL = (
    '            v_clear = int(w["burnout_clear"]) + self._villa_winter_bonus(int(w["burnout_clear"]))\n'
    '            words = f"Clears up to {v_clear} Burnout, +{w[\'joy\']} Joy. The Villa earns no rent money this Sunday."'
)

VILLA_DO_ANCHOR = '        gone = ext._clear_burnout(p, int(w["burnout_clear"]))'
VILLA_DO_REPL = (
    '        base_clear = int(w["burnout_clear"])\n'
    '        gone = ext._clear_burnout(p, base_clear + self._villa_winter_bonus(base_clear))'
)

VILLA_METHOD_ANCHOR = '    def villa_weekend(self, p, lot):'
VILLA_HELPER_DEF = (
    '    def _villa_winter_bonus(self, base_clear):\n'
    '        if int(base_clear) <= 0:\n'
    '            return 0\n'
    '        seasons = (self.r.get("seasons") if hasattr(self.r, "get") else None) or getattr(self.gp, "SEASONS", None)\n'
    '        if seasons is None:\n'
    '            return 0\n'
    '        rc_fn = getattr(seasons, "rest_clear", None)\n'
    '        if callable(rc_fn):\n'
    '            try:\n'
    '                return max(0, int(rc_fn(self.week)))\n'
    '            except TypeError:\n'
    '                return max(0, int(rc_fn()))\n'
    '            except Exception:\n'
    '                return 0\n'
    '        if isinstance(rc_fn, (int, float)):\n'
    '            return max(0, int(rc_fn))\n'
    '        return 0\n\n'
    '    def villa_weekend(self, p, lot):'
)

FF_ANCHOR = '                              "options": [self._opt("1", f"+{money(c)}"), self._opt("2", f"+{j} Joy{why}")]}, " Which? ")'
FF_REPL = (
    '                              "options": [self._opt("1", f"+{money(c)}"),\n'
    '                                          self._opt("2", f"+{j} Joy" if fit <= 0 else f"+{j} Joy{why}", disabled=(fit <= 0), reason=RL.full_words(p, "joy") if fit <= 0 else None)]}, " Which? ")'
)

RULES_CAN_CONT_ANCHOR = '    return ed == EDITION and gv.startswith(("0.8.1", "0.8.2", "0.8.3")) or ed in OLD_SAVES_WE_CAN_PLAY'
RULES_CAN_CONT_REPL = '    return ed == EDITION and gv.startswith(("0.8.1", "0.8.2", "0.8.3", "0.8.4")) or ed in OLD_SAVES_WE_CAN_PLAY'

T080_ANCHOR = 'ok("VERSION.txt tells the steps apart", read("VERSION.txt").strip().startswith(("0.8.0-step", "0.8.1", "0.8.2", "0.8.3")))'
T080_REPL = 'ok("VERSION.txt tells the steps apart", read("VERSION.txt").strip().startswith(("0.8.0-step", "0.8.1", "0.8.2", "0.8.3", "0.8.4")))'

T0820_ANCHOR = 'ok("the version", read("VERSION.txt").strip().startswith(("0.8.2", "0.8.3")))'
T0820_REPL = 'ok("the version", read("VERSION.txt").strip().startswith(("0.8.2", "0.8.3", "0.8.4")))'

T081_ANCHOR = (
    '    sk.friendly_face(me, "The Postman"); full_btn = asked[-1]["options"][1]["button_label"]\n'
    '    sk.fits = lambda p, **k: dict(k)\n'
    '    sk.friendly_face(me, "The Postman"); free_btn = asked[-1]["options"][1]["button_label"]\n'
    '    sk._ask, sk.has, sk.live, sk.fits = keep_ask, keep_has, keep_live, keep_fits\n'
    '    ok("Friendly Face says so when the Joy has no room, and only then", ("limit" in full_btn or "full" in full_btn) and free_btn.endswith("Joy"))'
)
T081_REPL = (
    '    sk.friendly_face(me, "The Postman"); full_opt = asked[-1]["options"][1]\n'
    '    full_why = str(full_opt.get("disabled_reason") or full_opt.get("button_label") or "")\n'
    '    sk.fits = lambda p, **k: dict(k)\n'
    '    sk.friendly_face(me, "The Postman"); free_btn = asked[-1]["options"][1]["button_label"]\n'
    '    sk._ask, sk.has, sk.live, sk.fits = keep_ask, keep_has, keep_live, keep_fits\n'
    '    ok("Friendly Face says so when the Joy has no room, and only then", bool(full_opt.get("disabled")) and ("limit" in full_why or "full" in full_why) and free_btn.endswith("Joy"))'
)


def _patch_one(txt: str, anchor: str, repl: str, done_marker: str, filename: str):
    if done_marker in txt:
        return txt, False
    out = txt.replace("\r\n", "\n")
    if out.count(anchor) != 1:
        raise ValueError(f"Expected 1 occurrence of anchor in {filename}, found {out.count(anchor)}")
    out = out.replace(anchor, repl, 1)
    ast.parse(out, filename=filename)
    return out, True


def patch_rulings_text(txt: str):
    if "def _villa_winter_bonus(" in txt and 'v_clear = int(w["burnout_clear"])' in txt:
        return txt, False
    out = txt.replace("\r\n", "\n")
    for name, anc in (("VILLA_OPT_ANCHOR", VILLA_OPT_ANCHOR), ("VILLA_METHOD_ANCHOR", VILLA_METHOD_ANCHOR), ("VILLA_DO_ANCHOR", VILLA_DO_ANCHOR)):
        if out.count(anc) != 1:
            raise ValueError(f"Expected 1 occurrence of {name} in grindline_rulings0717.py, found {out.count(anc)}")
    out = out.replace(VILLA_OPT_ANCHOR, VILLA_OPT_REPL, 1)
    out = out.replace(VILLA_METHOD_ANCHOR, VILLA_HELPER_DEF, 1)
    out = out.replace(VILLA_DO_ANCHOR, VILLA_DO_REPL, 1)
    ast.parse(out, filename="grindline_rulings0717.py")
    return out, True


def patch_skills_text(txt: str):
    return _patch_one(txt, FF_ANCHOR, FF_REPL, 'f"+{j} Joy" if fit <= 0 else f"+{j} Joy{why}"', "grindline_skills080.py")


def patch_rules_text(txt: str):
    return _patch_one(txt, RULES_CAN_CONT_ANCHOR, RULES_CAN_CONT_REPL, '"0.8.3", "0.8.4"', "grindline_rules0717.py")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Apply GRINDLINE 0.8.4 Re-Wire r3 (can_continue + 3 tests + all 5 r2 items, LF-only).")
    ap.add_argument("target", help="Path to unpacked GRINDLINE folder")
    ap.add_argument("--check", action="store_true", help="Verify anchors without writing")
    args = ap.parse_args(argv)

    root = os.path.abspath(args.target)
    rulings_p = os.path.join(root, "grindline_rulings0717.py")
    skills_p = os.path.join(root, "grindline_skills080.py")
    rules_p = os.path.join(root, "grindline_rules0717.py")

    for req in (rulings_p, skills_p, rules_p):
        if not os.path.isfile(req):
            print(f"[GRINDLINE-0.8.4] ERROR: not found: {req}", file=sys.stderr)
            return 2

    def _read(p):
        with open(p, "r", encoding="utf-8", newline="") as fh:
            return fh.read()

    plan = []
    try:
        plan.append((rulings_p, *patch_rulings_text(_read(rulings_p))))
        plan.append((skills_p, *patch_skills_text(_read(skills_p))))
        plan.append((rules_p, *patch_rules_text(_read(rules_p))))

        # Optional test files in tools/
        for rel, anc, rep, mark in (
            (os.path.join("tools", "test_080_step1.py"), T080_ANCHOR, T080_REPL, '"0.8.3", "0.8.4"'),
            (os.path.join("tools", "test_0820.py"), T0820_ANCHOR, T0820_REPL, '"0.8.3", "0.8.4"'),
            (os.path.join("tools", "test_081_notes.py"), T081_ANCHOR, T081_REPL, 'full_why = str(full_opt.get("disabled_reason")'),
        ):
            tp = os.path.join(root, rel)
            if os.path.isfile(tp):
                plan.append((tp, *_patch_one(_read(tp), anc, rep, mark, rel)))
    except Exception as exc:
        print(f"[GRINDLINE-0.8.4] ERROR: {exc}", file=sys.stderr)
        return 1

    if args.check:
        print(f"[GRINDLINE-0.8.4] CHECK PASS (r3): verified {len(plan)} file(s) (rulings, skills, rules can_continue, and tools tests).")
        return 0

    for fp, patched, chg in plan:
        if chg:
            with open(fp, "w", encoding="utf-8", newline="\n") as fh:
                fh.write(patched)

    ver_p = os.path.join(root, "VERSION.txt")
    if os.path.isfile(ver_p):
        if _read(ver_p).strip() == "0.8.3":
            with open(ver_p, "w", encoding="utf-8", newline="\n") as fh:
                fh.write("0.8.4\n")

    print(f"[GRINDLINE-0.8.4] APPLIED r3: patched {len(plan)} file(s) + VERSION.txt -> 0.8.4 (all LF).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
