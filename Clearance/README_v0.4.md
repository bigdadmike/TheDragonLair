# CLEARANCE v0.4.13

Double-click `Install-Game.cmd` once for a desktop icon, or `Play-Clearance.cmd` to play.
The title has Continue, New game, Help and Quit. Click a card to read it, then PLAY CARD, or press its number and Enter. Space turns the page of the story. F1 is help, F11 is full screen, + and - change the size of the words, Esc opens a small menu.
The game saves itself after every card. F5 keeps a save of your own, F9 goes back to it. When you roll your own dice, the game asks for each one, 1 to 20; S lets SUNNY roll it.
`clearance/saves.py` is what the window and the browser copy can both use to keep a campaign. See `CHANGES.md`.

# CLEARANCE v0.4.2 Complete Build (`P2 GEM-32`)

Consolidated complete runnable build layered on triple-PASSed `Clearance_v0.4.1` (`P1 CLR-15`, Lift `P1 GEM-46` PASS, Tally `P1 GEM-50` PASS):
- **1080p Framed Tabletop Card View (`view/play.py`):** Native `1920x1080` five-panel framed Gladhaven tabletop UI with strict `>= 18px` typography (`18px–32px`), bottom miniature card tray (`5` cards/page + pagination), full-size highlighted Form/Action Card Reader with intentional `PLAY CARD [Enter]` CTA button, dimmed unplayable cards showing explicit reasons, and framed Volunteer Dossiers + Foe HP meters (with procedural vector/avatar fallbacks when external `art/` is absent).
- **Single Shared Rules & Card Engine (`clearance/world.py`, `play_text.py`):** `World.card_options()` provides 1-for-1 playable parity with `World.options()` (`0` RNG consumed) plus dimmed unplayable cards and human-readable reasons shared by both `view/play.py` and `play_text.py --cards`.
- **Tally `P1_GEM-50` Polish Fixes (`clearance/world.py`):** Gated `SayIf` on check success in `_pick()` (`M5 s2` failed `pick move`), preserved lowercase mid-sentence `{foe}` in `F['Down']` (`M5 s3`), and smoothed self-targeted `Pep Talk` / `Spare Parts` phrasing (`"themselves"`).

See `CHANGES.md` for full verification metrics and `Checked:` / `NOT checked:`.
