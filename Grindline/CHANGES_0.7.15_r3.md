# GRINDLINE 0.7.15_r3 Changelog (P0_GEM-360)

**Updated:** 2026-12-21 15:05 PT (Codez)
**Card:** `P0_GEM-360` (`Drops/GRINDLINE/build_0.7.15_r3/`)

## Blockers Fixed
1. **Install Anchor Indent (`apply_0713_patch.py`):** Fixed `card_loop_anchor` and its inserted `maybe_pump(0.34, ...)` line to exact 20 spaces (matching 0.7.12 `grindline3d.py` line 2400), and fixed `old_buy` in `patch_grindline_desk` to exact 16 spaces (restoring 50% transport trade-in with no-downgrade guard).
2. **Real ASCII CRLF `.cmd` Files (`Install-Game.cmd`, `GRINDLINE.cmd`):** Copied Duet's verified `text/x-msdos-batch` ASCII CRLF no-BOM copies directly into `build_0.7.15_r3/` (zero Google Doc conversion).
3. **White Text on Cream Fixed (`grindline_bubble.py`):** Restored 0.7.12 `_known()` texture-scoped restyling + `_patch_button()` so `restyle_all()` never turns Welcome / Step 1 / Choose Expansions text white, and explicitly sets dark espresso ink (`rgb32(48, 32, 20)`) on pastel/cream button `text_entity` labels.

## Leftovers Fixed
4. **Career Desk & Forced-Sale Notice (`apply_0713_patch.py`):** Kept `run_career` (upgraded to respect `tier_open` week gates and gear `interview_bonus` / `experience >= 50`) and restored `notify_living0714_forced_sale` in `patch_grindline_property`.
5. **Button Label Overflow (`grindline_ui0713_shopcards.py`):** Passed `reason=""` on narrow Buy/Bargain buttons (the card already renders `disabled_reason` in its dedicated red slot above the buttons) and added `_fit_btn_label()` shrink-to-fit for long footer action buttons (`"Pet the Cat · 1 Rest card · +2 Joy"`).
6. **Bargain Upgrade vs. Consumable Copy (`grindline_ui0713_shopcards.py`, `apply_0713_patch.py`):** Upgrades now show `"Half price. 1 in 6 chance it acts up weekly."`; `"Half price. 1 in 6 chance it fizzles."` is shown only on consumables with a Bargain option.
7. **`test_079_art` & `test_073_ui_headless` + F1/Help Crash (`grindline_bubble.py`, `apply_0713_patch.py`):** Restored `grindline_bubble._sprite_bubble(path, aspect, h=128)` and `_pil_bubble`, restored `BUBBLE_STATE` + `_patch_button()`, and patched `grindline_libhelp/screens.py` `self.btn.on_click = on_click if callable(on_click) else (lambda: None)`.
8. **Quill's 0.7.15 What's New (`WHATS_NEW_GRINDLINE_0.7.15_QUILL_v1.md`):** Copied directly into `build_0.7.15_r3/` and wired into `ROOT_FILES`.
