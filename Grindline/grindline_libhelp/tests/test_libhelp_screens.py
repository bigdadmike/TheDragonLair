#!/usr/bin/env python3
"""Card Library and Help screens inside the real game, headless (stand-in Ursina from tools/headless_ui).

    py -3 grindline_libhelp/tests/test_libhelp_screens.py   (from the Grindline folder)
    set RENDER_DIR=renders\\libhelp first to keep the pictures

Installs the screens the way WIRING.md says, then at the title screen and again in week 2: C opens the Library,
search, the Cards tab, a deck group, a painted card and an art card, zoom, Esc; F1 opens Help, search, A to Z, a
Related link, a Card Library link and Esc back to Help; the game's own Help button opens the new Help; typed
letters never reach the game while a screen is up.
"""
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
env = dict(os.environ,
           PYTHONPATH=os.pathsep.join([os.path.join(HERE, "tools", "headless_ui"),
                                       os.path.join(HERE, "grindline_libhelp", "tests")]),
           URSINA_STUB_RUN_HOOK="lh_play|run", PLAY_WEEKS="1", PLAY_SECS="400")
out = subprocess.run([sys.executable, "grindline3d.py", "--turn-speed", "instant", "--seed", "3"], cwd=HERE, env=env,
                     capture_output=True, text=True, timeout=900).stdout
line = next((ln for ln in out.splitlines() if ln.startswith("CHECKS_LIBHELP ")), None)
c = json.loads(line[len("CHECKS_LIBHELP "):]) if line else {}
need = {"installed": c.get("installed") is True, "no errors": not c.get("error_title") and not c.get("error_week")
        and c.get("play_error") is False, "played into week 2": (c.get("play_week") or 0) >= 2}
for w in ("title", "week"):
    need.update({
        f"{w}: C opens the Library": c.get(f"{w}_lib_opens_on_c") is True,
        f"{w}: search finds the Bike Pass": "Crosstown Bike Pass" in (c.get(f"{w}_search_bike") or []),
        f"{w}: Cards tab and Payday Pack group filter": (c.get(f"{w}_cards_tab") or 0) > 300 and (c.get(f"{w}_payday_group") or 0) > 100,
        f"{w}: picking a row shows its words": "What it does" in (c.get(f"{w}_detail_text") or ""),
        f"{w}: Prism's art shows on the front": c.get(f"{w}_double_back_art") is True,
        f"{w}: zoom opens, Esc closes only the zoom": c.get(f"{w}_zoom_open") is True and c.get(f"{w}_zoom_closed_lib_still_open") is True,
        f"{w}: items search and a Rules link": bool(c.get(f"{w}_umbrella")) and str(c.get(f"{w}_help_link_label", "")).startswith("Rules:"),
        f"{w}: Tab moves to the next kind": c.get(f"{w}_tab_key_kind") == "Upgrade",
        f"{w}: the game ignores letters typed into search": c.get(f"{w}_game_ignored_keys") is True,
        f"{w}: Esc closes the Library": c.get(f"{w}_lib_closed_on_esc") is True,
        f"{w}: F1 opens Help": c.get(f"{w}_help_opens_on_f1") is True,
        f"{w}: help search for rent": "Sunday: bills, rent and food" in (c.get(f"{w}_help_search_rent") or []),
        f"{w}: A to Z index": (c.get(f"{w}_az_rows") or 0) > 200,
        f"{w}: shipped features carry no badge": c.get(f"{w}_travellers_badge") == ""
        and c.get(f"{w}_lottery_badge") == "",
        f"{w}: a Related link jumps": c.get(f"{w}_related_jump") == "improvements",
        f"{w}: a Card Library link opens the Library on that group": c.get(f"{w}_card_link_opens_library") is True and c.get(f"{w}_card_link_group") == "Clutter",
        f"{w}: Esc from the Library goes back to Help": c.get(f"{w}_esc_returns_to_help") is True,
        f"{w}: Esc closes Help": c.get(f"{w}_help_closed") is True,
        f"{w}: the game's Help button opens the new Help": c.get(f"{w}_game_help_button_opens_new_help") is True,
    })
bad = [k for k, v in need.items() if not v]
for k, v in need.items():
    print(("PASS: " if v else "FAIL: ") + k)
if bad and not line:
    print(out[-3000:])
print(f"{len(need) - len(bad)}/{len(need)} passed")
sys.exit(1 if bad else 0)
