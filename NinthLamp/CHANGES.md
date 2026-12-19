# The Ninth Lamp — v0.15.2 Changelog (`P1_GEM-83`)

**Date:** 2026-12-18
**Seat:** Anvil (Antigravity)
**Authority:** Clock's locked GM ruling (`#SS/Drops/Ops/GM_Ruling_GEM-41_NinthLamp_CLOCK.md`, resolving `GEM-30` playthrough findings)
**Baseline:** Complete `CurrentVersion/NinthLamp_v0.15.1_20261215-1500.zip` (`227` files; verified complete and non-truncated).

---

## Summary of Changes

1. **`ch02:s05` Reply 2 — `Check: Luck, DC 11` & Drop Untracked Oil Inventory (`data/story/ch02-the-ninth-lamp.md`, `data/story/life-lines-ch02.json`, `ninthlamp/world.py`):**
   - Replaced the unparsed inline `DARK-TAKE 1 only if the d20 is 10 or less [CHECK] ... Do: TAKE hand-lamp oil (one night left)` on `ch02:s05` Reply 2 (*"Keep the hand-lamp lit all night and sit close."*) with standard Scribe syntax:
     - `Check: Luck, DC 11`:
       - **Success:** *"The hand-lamp holds until morning. The oil is spent."* -> `Do: CAMP` (`0` Dark Take).
       - **Failure:** *"Before dawn the wick gutters, and the dark reaches in while everyone is still. The oil is spent."* -> `Do: DARK-TAKE 1; CAMP` (`1` unchosen memory lost to the dark and noticed at camp).
   - Removed the unparsed `TAKE item amount (oil)` note from `ch02-the-ninth-lamp.md` (keeping *"The oil is spent."* as atmospheric prose per Clock Section 1.2).
   - Updated `World.best()` in `ninthlamp/world.py` so party `Luck` checks include `rules.style_parts()` (`+2` on `story` = `60%` safe; `+0` on `thick` and `master` = `50%` safe, exact parity with `10 or less`), while interlude teller `Luck` rolls remain plain `+0`.
   - Added `"ch02:s05"` (`"Life": null`) to `data/story/life-lines-ch02.json` so the routine camp roll does not emit synthetic fallback Life prose.

2. **`ch02:s09` `FIGHT drowned-weir` — Dedicated `WeirFight` Escape Branch & Ch 1 Flag Decoupling (`ninthlamp/fight.py`, `ninthlamp/world.py`):**
   - Added `fight.WeirFight(Fight)` and wired `elif o['Fight'] == 'drowned-weir':` in `World._start_fight()`:
     - **`fourth = False`:** Decoupled from Chapter 1's Lamp House flags (`watch-kept` / `watch-relieved` / `cellar-fought`) so Round 3 never spawns a fourth owed dead out of the dark.
     - **Stilt-House Weir Walk Start & `P`-Square Bank Escape (`over = 'fled'`):** Places the party on the stilt-house end of the weir walk (`((4, 2), (5, 2), (5, 4), (5, 3))`, all lit by the hand-lamp bearer at `(5, 3)`, preserving `WEIR_ROWS` intact for Dexter's `weir-board.png`) with the 3 drowned dead rising between them and the bank (`P`). When every standing hero reaches the bank end (on or beside `P`) at the end of a round, the fight ends immediately with `over = 'fled'`.
     - **Stand-and-Fight Secondary Win (`over = 'won'`):** Defeating all 3 drowned dead remains a valid win (`over = 'won'`), and `World._fight_over()` recognizes `'fled'` alongside `'won'` and `'driven-off'` (`'THE BANK.'` -> `ch02:s10`), plus `World.auto('bank')` bot support.

3. **`data/story/path.json` Chapter 13 Level Label & Version Bump (`ninthlamp/__init__.py`):**
   - Updated `data/story/path.json` Chapter 13 (`"Id": "ch13"`, *"The Reckoning"*) `"Level"` from `13` to **`12`** to match the engine (Chapter 13 has no combat or `LEVEL-UP 13`).
   - Kept relic `BURN-THREAD` default hero selection unchanged for `v0.15.x` per Clock Section 3.2 (player hero-picker logged as a P2 QoL item for Monday HQ review).
   - Bumped `ninthlamp.VERSION` from `'0.15.1'` to `'0.15.2'`.

4. **Unit Tests (`tests/test_gem83_rulings.py`):**
   - Added `5` targeted unit test methods verifying `VERSION == '0.15.2'`, `path.json` Ch 13 `Level == 12`, analytical 20-face `ch02:s05` `Luck DC 11` behavior across `story`/`thick`/`master` + interlude `+0` preservation, `drowned-weir` Ch 1 flag decoupling (`0` Round-3 spawns), and both `drowned-weir` win routes (`'fled'` bank escape and `'won'` kill-all-3).
