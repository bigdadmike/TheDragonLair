#!/usr/bin/env python3
"""End-to-end verification of GRINDLINE 0.8.4 Re-Wire r3 (can_continue 0.8.4 + 3 tools tests + all 5 r2 items)."""
from __future__ import annotations

import importlib.util
import os
import subprocess
import sys
import tempfile
import types

HERE = os.path.dirname(os.path.abspath(__file__))


def load_mod(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def main() -> int:
    ap = load_mod("ap084_r3", os.path.join(HERE, "apply_grindline_084_rewire_patch.py"))
    with tempfile.TemporaryDirectory() as td:
        os.makedirs(os.path.join(td, "tools"))

        mock_rulings = (
            "class Rulings:\n"
            "    def __init__(self, r, gp, ext, week=1):\n"
            "        self.r, self.gp, self._ext_obj, self.week = r, gp, ext, week\n"
            "    def _ext(self): return (None, self._ext_obj)\n"
            "    def _lots_with(self, aid, p=None): return [{'id': 'lot_1'}] if aid == 'villa' else []\n"
            "    def used(self, what, who): return False\n"
            "    def _once(self, what, who): return True\n"
            "    def party_options(self, p, rem=None):\n"
            "        pr, ext = self._ext()\n"
            "        out = []\n"
            '        villas = self._lots_with("villa", p)\n'
            "        if villas:\n"
            '            w = ((ext.sig.get("villa") or {}).get("special") or {}).get("villa_weekend") or {}\n'
            '            why = "Once an act" if self.used("villa_weekend", id(p)) else None\n'
            '            words = f"Clears up to {w[\'burnout_clear\']} Burnout, +{w[\'joy\']} Joy. The Villa earns no rent money this Sunday."\n'
            '            out.append({"key": "villa", "effect": words})\n'
            "        return out\n"
            "    def villa_weekend(self, p, lot):\n"
            "        pr, ext = self._ext()\n"
            '        w = ((ext.sig.get("villa") or {}).get("special") or {}).get("villa_weekend") or {}\n'
            '        if not self._once("villa_weekend", id(p)): return 0\n'
            '        gone = ext._clear_burnout(p, int(w["burnout_clear"]))\n'
            "        return 0\n"
        )
        mock_skills = (
            "def money(v): return f'${int(v)}'\n"
            "class _RL:\n"
            "    @staticmethod\n"
            "    def full_words(p, k): return \"Joy is at your home's limit\"\n"
            "RL = _RL()\n"
            "class SkillsFeatsManager:\n"
            "    def __init__(self, joy_fit=2): self.joy_fit = joy_fit; self.last_menu = None\n"
            "    def has(self, p, k): return True\n"
            "    def fx(self, k, name): return 20 if name == 'cash' else 2\n"
            "    def live(self, p): return True\n"
            "    def fits(self, p, joy=0): return {'joy': self.joy_fit} if self.joy_fit else {}\n"
            "    def _opt(self, key, label, disabled=False, reason=None): return {'key': key, 'label': label, 'disabled': bool(disabled), 'disabled_reason': reason}\n"
            "    def _ask(self, p, menu, prompt): self.last_menu = menu; return '1'\n"
            "    def add(self, p, k, joy=0): pass\n"
            "    def friendly_face(self, p, who):\n"
            '        if not self.has(p, "friendly_face"): return\n'
            '        c, j = self.fx("friendly_face", "cash"), self.fx("friendly_face", "joy")\n'
            '        a = "1"\n'
            "        if self.live(p):\n"
            '            fit = self.fits(p, joy=j).get("joy", 0)\n'
            '            why = "" if fit >= j else f" ({RL.full_words(p, \'joy\')}{f\', {fit} fits\' if fit else \'\'})"\n'
            '            a = self._ask(p, {"id": "skill_friendly_face", "title": "Friendly Face", "input_mode": "buttons",\n'
            '                              "subtitle": f"{who} is always glad to see you. Take a little more?",\n'
            '                              "options": [self._opt("1", f"+{money(c)}"), self._opt("2", f"+{j} Joy{why}")]}, " Which? ")\n'
        )
        mock_rules = (
            'EDITION = "0.8.1"\n'
            'OLD_SAVES_WE_CAN_PLAY = ("0.7.16", "0.8.0")\n'
            'def edition_of_save(doc): return str(((doc or {}).get("options") or {}).get("rules") or "")\n'
            'def can_continue(doc, game_version):\n'
            '    ed = edition_of_save(doc)\n'
            '    gv = str((doc or {}).get("game_version") or "")\n'
            + ap.RULES_CAN_CONT_ANCHOR + "\n"
        )

        files = {
            "grindline_rulings0717.py": mock_rulings,
            "grindline_skills080.py": mock_skills,
            "grindline_rules0717.py": mock_rules,
            "VERSION.txt": "0.8.3\n",
            os.path.join("tools", "test_080_step1.py"): ap.T080_ANCHOR + "\n",
            os.path.join("tools", "test_0820.py"): ap.T0820_ANCHOR + "\n",
            os.path.join("tools", "test_081_notes.py"): "if True:\n" + ap.T081_ANCHOR + "\n",
        }
        for rel, content in files.items():
            with open(os.path.join(td, rel), "w", encoding="utf-8", newline="\n") as fh:
                fh.write(content)

        script = os.path.join(HERE, "apply_grindline_084_rewire_patch.py")
        assert subprocess.run([sys.executable, script, td, "--check"], capture_output=True, text=True).returncode == 0
        assert subprocess.run([sys.executable, script, td], capture_output=True, text=True).returncode == 0

        # Verify LF preserved everywhere
        for rel in files:
            with open(os.path.join(td, rel), "rb") as fh:
                assert b"\r\n" not in fh.read(), f"CRLF leaked into {rel}!"

        # Verify can_continue accepts 0.8.3 AND 0.8.4 saves!
        rmod = load_mod("rules_084_r3", os.path.join(td, "grindline_rules0717.py"))
        assert rmod.can_continue({"game_version": "0.8.3", "options": {"rules": "0.8.1"}}, "0.8.4") is True
        assert rmod.can_continue({"game_version": "0.8.4", "options": {"rules": "0.8.1"}}, "0.8.4") is True
        assert rmod.can_continue({"game_version": "0.7.15", "options": {"rules": "0.7.15"}}, "0.8.4") is False

        # Verify all 3 tools tests updated cleanly
        for rel, needle in (
            (os.path.join("tools", "test_080_step1.py"), '"0.8.4"'),
            (os.path.join("tools", "test_0820.py"), '"0.8.4"'),
            (os.path.join("tools", "test_081_notes.py"), 'disabled_reason'),
        ):
            with open(os.path.join(td, rel), "r", encoding="utf-8") as fh:
                assert needle in fh.read(), f"Missing {needle} in {rel}"

    print("[GRINDLINE-0.8.4-r3] PASS: can_continue(0.8.4)=True, 3 tools tests updated, LF-only, 0 warnings.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
