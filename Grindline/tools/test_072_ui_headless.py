#!/usr/bin/env python3
"""0.7.2: drive grindline3d.py headless (stub Ursina) through the welcome flow and 3 weeks; check GEM-156 items."""
import json, os, subprocess, sys
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
env = dict(os.environ, PYTHONPATH=os.path.join(HERE, "tools", "headless_ui"), URSINA_STUB_RUN_HOOK="h_play|run",
           PLAY_WEEKS="3", PLAY_SECS="400")


def run(old):
    """r2: once with the large print windows, once with the old ones behind the switch (their pieces can be counted)."""
    out = subprocess.run([sys.executable, "grindline3d.py", "--turn-speed", "instant", "--seed", "3"], cwd=HERE, env=dict(env, GRINDLINE_OLD_WINDOWS=old),
                         capture_output=True, text=True, timeout=900).stdout
    blob = out[out.rindex("CHECKS ") + 7:] if "CHECKS " in out else "{}"
    c = json.loads(blob)
    need = {
        "no crash": not c.get("error"),
        "reached week 4": (c.get("week") or 0) >= 4,
        "hover shows only a bigger card": c.get("hover_shows_card_only") is True,
        "hover off hides it": c.get("hover_off_hides") is True,
        "click opens the Play Card window": c.get("click_opens_play_window") is True,
        "standings table has 4 seats": c.get("standings_rows") == 4,
        "the goals window draws": not c.get("goals_error"),
        "ticker band carries CTSE prices": c.get("ticker_has_ctse") is True,
        "pack shows 4 card faces": not old or c.get("pack_cards") == 4,
        "no DETAILS/CHOICES headers": not c.get("debug_headers_seen"),
        "character creation applied": bool(c.get("cc_applied")) and c.get("display_name") == "Mike",
    }
    bad = [k for k, v in need.items() if not v]
    for k, v in need.items():
        print(("PASS: " if v else "FAIL: ") + k)
    print("ALL 0.7.2 HEADLESS UI CHECKS PASSED!" if not bad else f"{len(bad)} FAILED")
    return len(bad)


fails = 0
for old in ("", "1"):
    print("the old windows" if old else "large print")
    fails += run(old)
sys.exit(1 if fails else 0)
