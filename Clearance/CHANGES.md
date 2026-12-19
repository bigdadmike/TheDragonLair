# CLEARANCE v0.4.2 Changelog (`P2 GEM-32`)

**Seat:** Anvil (Antigravity) · **Date:** 2026-12-18 PT · **Card:** `P2_GEM-32_ANVIL_clearance-readable-cards.md`
**Base:** `#SS/Drops/CLEARANCE/build_v0.4.1/` (`Clearance_v0.4.1.zip` + `Clearance_v0.4.1_SOURCE.txt` — `P1 CLR-15` DONE, Lift `P1 GEM-46` PASS, Tally `P1 GEM-50` PASS)

## What Was Built & Fixed (v0.4.1 -> v0.4.2)

1. **1920x1080 Five-Panel Framed Tabletop Card View (`view/play.py`, `P2 GEM-32`):**
   - **Native `1920x1080` Layout & `>= 18px` Typography Floor:** Upgraded the display canvas from `1280x720` (`14px` text) to `1920x1080` with a strict `>= 18px` font floor across all 9 font styles (`18px`, `20px`, `22px`, `26px`, `32px`), plus automatic aspect-preserving window scaling when opened on monitors smaller than `1920x1080`.
   - **Frames on Every Panel:** Double-lined Gladhaven municipal frames (`draw_framed_panel`) on all five non-overlapping regions:
     1. Top Scene & Zone Banner (`1428x114`) with external `art/plates/` loader and procedural Gladhaven sunburst/grid backdrop fallback.
     2. Dispatch & Transcript Panel (`876x594`) with color-coded speaker lines, `[ROLL]` highlight strips, player action bars, and `Up/Down`/mouse-wheel transcript scrolling.
     3. Full-Size Highlighted Card Reader (`540x594`) rendering the selected miniature card as a full Gladhaven Form (`FORM M1-01`, `ACT-HIT-1`, `FEAT MO-L1`, `QUIRK-ACT`, `REV-05`, etc.) with shortcut badge, kind stamp, full title, Actor & exact d20 odds/damage/cost box, perforation divider, untruncated body text, italic SUNNY note, and primary **`PLAY CARD [Enter]`** CTA button (plus inline Box 1 Name and Own-Dice `1-20` prompts).
     4. Bottom Miniature Card Tray (`1428x320`) displaying 5 framed miniature cards per page (`< Prev [PgUp]` / `Next [PgDn] >` pagination when `> 5` cards), golden selection highlight + lift, hover/click/arrow selection without accidental execution, and dimmed unplayable cards showing explicit reasons right on the mini card and in the Full-Size Card Reader.
     5. Right Volunteer Team & Encounter Sidebar (`448x1052`) with framed per-Volunteer dossiers, external `art/figures/` loader + procedural class-band crests (`CLR-12` palette), labeled **HP + Temp-HP Meter Bars**, Stars/Spares/Smiles/Frowns counters, Quirk status chips, and either framed `ENCOUNTER · ROUND N` Foe HP meters (in combat) or `MISSION DOSSIER` (Secret Order + Club outside combat).
2. **Single Shared Rules & Card Metadata Module (`clearance/world.py`, `play_text.py`):**
   - Added `World.card_options()` in `clearance/world.py` shared by both `view/play.py` and `play_text.py` (`--cards`).
   - Playable cards in `World.card_options()` match `World.options()` 1-for-1 in order while consuming **zero** RNG (`Dice.state()` invariant), keeping `play_text.py`, `tools/bot_missions.py`, `tests/test_world.py`, and `tests/test_clr15.py` 100% parity-preserved.
   - Surfaces dimmed unplayable cards (`playable: False`) with human-readable `reason` text across Intake (`Box 3` assigned scores, `Box 4` selected skill), Scenes (`Completed in this scene` `Once` choices, gated follow-up actions like `Stamp Form 1-A In Transit first` / `Move the motion first` / `Needs a seconder first`, and Lv-locked or spent `Short Cut` / `Lost in the Files` / `Express Lift`), Combat (`Target already down`, spent `Pep Talk`, spent/no-machine `Have You Tried`, Lv-locked/spent `Off Switch` / `Hot Plate` / `Doors Closing`, spent Quirk), and Debrief (`Needs 5 Smiles (you have N)`, `Review already filed at this debrief`, or `Already at maximum grade`).
3. **Tally `P1_GEM-50` `v0.4.2` Polish Fixes (`clearance/world.py`):**
   - Gated `SayIf` evaluation inside `if d.get('check'):` on `if ok:` so failing `M5 s2` `pick move` no longer prints `"(The standing orders were right: it needs a seconder now.)"`.
   - Added `_fmt_down(tmpl, foe_name)` so `F['Down']` only capitalizes `{foe}` at the start of a sentence (fixing `M5 s3` `"I yield," says the first steward of the Sub-Committee from the floor...`).
   - Smoothed self-targeted `Pep Talk` and `Spare Parts` lines to read `"gives themselves a Pep Talk"` and `"mends themselves with Spare Parts"`.
4. **Regression Suite (`tests/test_gem32.py`, `tests/test_clr15.py`):**
   - Added `tests/test_gem32.py` covering full-campaign `card_options()` vs `options()` 1-for-1 parity + 0-RNG invariance, dimmed card reasons across all 4 phases, all 3 Tally `GEM-50` fixes, `play_text.py --cards --picks`, `1920x1080` panel bounds & non-overlap, `>= 18px` font height floor, and click-to-select vs `PLAY CARD [Enter]` execution.

## Verification Summary

- **`ast.parse` & JSON validation:** `11/11` `.py` files and `9/9` `.json` files valid (`0` syntax/schema errors).
- **Unit tests:** `29/29` PASS (`tests/test_world.py` `13/13` + `tests/test_clr15.py` `10/10` + `tests/test_gem32.py` `6/6`), verified both in build tree and clean `_SOURCE.txt` unpack.
- **Bot sweeps (`tools/bot_missions.py 30`):** `30/30` seeds across `story`/`thick`/`master` reach Mission 6's end cleanly (`0` crashes).
- **Clean ZIP vs `_SOURCE.txt` round-trip:** `26/26` text/source files exact (`0` content diffs); complete zip holds `40` files including `clearance.ico` and reference `review/` snapshots.
- **Headless `1920x1080` `pygame` renders (`SDL_VIDEODRIVER=dummy`):** `view/play.py --shots` rendered `52` `1920x1080` PNGs (`41` campaign screens + `11` `GEM-32` showcase states; `0` non-`1080p` images; `9` key shots visually inspected via `read_file`).

## Checked / NOT Checked

- **Checked:** `ast.parse` (`11/11` `.py`), `json.load` (`9/9` `.json`), `29/29` unit tests (`test_world`, `test_clr15`, `test_gem32`), `30/30` `tools/bot_missions.py`, `play_text.py --cards --picks` console run, `9/9` `View` fonts `>= 18px` height at `1920x1080`, `5/5` non-overlapping framed panels, `view/play.py --shots` (`52` `1920x1080` PNGs via Windows `pygame 2.6.1` `SDL_VIDEODRIVER=dummy`), visual inspection of `9` key PNGs (`gem32_01`, `02`, `04`, `06`, `08`, `09`, `10`, `11` + pre-polish diffs), and `26/26` `.zip` vs `_SOURCE.txt` clean unpack round-trip (`0` diffs).
- **NOT checked:** Linux `xvfb-run` headless render & independent build re-check (posted for NetScraper / Lift), interactive physical mouse/keyboard desktop window loop (tested via `SDL_VIDEODRIVER=dummy` + synthetic click/key assertions so no window popped on the owner's desktop), external `../art/` PNG folder (procedural fallbacks verified; `art/` loaders preserved), audio playback, and GitHub (untouched).

