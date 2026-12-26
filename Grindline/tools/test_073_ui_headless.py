#!/usr/bin/env python3
"""0.7.3: drive grindline3d.py headless (stub Ursina) for 4 weeks; check the City Desk, landing windows, bump,
card hover / click / double click / whole card, and the town backdrop. The stub is not Ursina: it proves the flows run and
the right windows open, not how they look."""
import json, os, subprocess, sys
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
env = dict(os.environ, PYTHONPATH=os.path.join(HERE, "tools", "headless_ui"), URSINA_STUB_RUN_HOOK="h_play|run",
           PLAY_WEEKS="4", PLAY_SECS="600")
out = subprocess.run([sys.executable, "grindline3d.py", "--turn-speed", "instant", "--seed", "3"], cwd=HERE, env=env,
                     capture_output=True, text=True, timeout=1200).stdout
blob = out[out.rindex("CHECKS ") + 7:] if "CHECKS " in out else "{}"
c = json.loads(blob)
u3 = c.get("u3") or {}
need = {
    "no crash": not c.get("error"),
    "reached week 5": (c.get("week") or 0) >= 5,
    "hover shows a big card (0.36 wide since 0.7.16) and no Play box": c.get("hover073_big") is True and c.get("hover073_no_play_box") is True,
    "hover on a full-art card shows its normal text side, not the art (0.7.9)": c.get("hover073_text_side") is True,
    "one click waits out the double-click time (0.7.9)": c.get("click_waits_for_double") is True,
    "the Play window opens on the normal side (0.7.9)": c.get("play_window_opens_on_text_side") is True,
    "single click then opens the Play window": c.get("click_opens_play_window") is True,
    "hover preview hides while the Play window is open": c.get("hover_hidden_when_box_open") is True,
    "the whole card stands beside the Play window (GEM-716)": c.get("full_card_beside") is True,
    "a double click plays the card from the rack (0.7.9)": c.get("double_click_plays") is True,
    "Insurance, Stocks and Shop buttons each opened their window": u3.get("desk_opened") == ["insurance", "stocks", "shop"],
    "insurance bought through the window": (c.get("me_policies") or {}).get("care") == "standard",
    "a share bought through the window": sum((c.get("me_portfolio") or {}).values()) >= 1,
    "gear bought through Gear & Big Buys": "cans" in (c.get("me_gear") or []),
    "landing window shown every week": len(u3.get("square_windows") or [])
        + sum(1 for w in ((c.get("u5") or {}).get("windows") or []) if w == "property_lot") >= 4,   # 0.7.5: property squares open the lot window
    "squares resolved for every seat": (c.get("square_landings") or 0) >= 12,   # 0.7.5 board: property squares log in grindline_property
    "a window with nothing to press gets a Close (0.7.7)": c.get("empty_window_has_close") is True,
    "Esc leaves that window (0.7.7, Michael's haggle bug)": c.get("esc_leaves_empty_window") is True,
    "buttons restyled as pastel bubbles (0.7.7)": ((c.get("u6") or {}).get("bubble_at_install") or 0) >= 10,
}
bad = [k for k, v in need.items() if not v]
for k, v in need.items():
    print(("PASS: " if v else "FAIL: ") + k)
print("Landing log:", json.dumps(c.get("square_log"), indent=0)[:900])
print("Bump window seen:", u3.get("bump_window"), "| bumps animated:", u3.get("bumps_seen"))
print("ALL 0.7.3 HEADLESS UI CHECKS PASSED!" if not bad else f"{len(bad)} FAILED")
sys.exit(1 if bad else 0)
