# Children of the Rift — v0.7.2 Changelog (`P1_GEM-82`)

**Date:** 2026-12-18
**Seat:** Anvil (Antigravity)
**Authority:** Clock's locked GM ruling (`#SS/Drops/Ops/GM_Ruling_GEM-49_Rift-Master_CLOCK.md`, resolving Tally's two HIGH `GEM-42` Track B `master`-mode findings)
**Baseline:** `CurrentVersion/Phoenix_v0.7.1_20261215-1500.zip` + 2-line `12-17` `RIFT-26` `KEY-1 A1 HALF` update from `Phoenix_v0.7.1_20261217-1625_SOURCE.txt` (preserved intact).

---

## Summary of Changes

1. **True `1.5x` Hazard Damage Scaling (`phoenix/rules.py`, `phoenix/game.py`) — Fixes `1d6`/`1d8` Tripling Bug:**
   - Added `rules.scale_hazard_damage(raw_roll, difficulty="thick")`, scaling **rolled hazard damage** by `k = DIFFICULTY[difficulty]["hazard"]` (`max(1, int(round(raw_roll * k)))` when `k != 1.0`, exact `int(raw_roll)` on `thick`).
   - Updated `rules.scale_hazard(h, difficulty="thick")` to accept both rolled integer damage and `(every, dc, dice_n, die)` 4-tuples without inflating 1-die hazards (`1d6`/`1d8`) to `3d6`/`3d8`, and added optional `difficulty="thick"` scaling to `rules.Fight`.
   - Updated `phoenix/game.py` (`roll_hazard_damage()`, `maybe_resolve()` Tremor, and `hazard()`) to roll the intact base dice expression (`1d6`, `1d8`, `2d6`) and apply `scale_hazard_damage()` with a `(1.5x master)` combat-log tag on `master`:
     - `1d6` hazards (`Part 1` Tremor, `Part 12` Abyss): `master` mean `~5.33` (`[2, 3, 4, 6, 8, 9]`) instead of `3d6` (`10.50`); `story` mean `~1.83` (`[1, 1, 2, 2, 2, 3]`) instead of unhalved `3.50`; `thick` `3.50` untouched.
     - `1d8` hazards (`Part 17` Channel): `master` mean **exact `6.75`** (`[2, 3, 4, 6, 8, 9, 10, 12]`) instead of `3d8` (`13.50`).

2. **Difficulty Carryover into Act 1 (`phoenix/city.py`, `phoenix/missions.py`):**
   - Updated `city.new_city(..., difficulty="thick")` and `city.from_prelude(st)` to set both `c["style"]` and `c["difficulty"]` from `st.get("Style", "thick")` (persisted across `save_city` / `load_city`), activating `master` foe scaling and `KEY2_FIGHT_MASTER_B_FEWER = (6, 4, 4, 4)` in Act 1 campaigns started from Prelude.
   - Updated `phoenix/missions.py` (`first_mark`, `_SYN_1`) to fall back cleanly across `c.get("difficulty") or c.get("style", "thick")`.

3. **Act 1 Three Needs & Descent DC Scaling with Hard `DC 17` Ceiling (`phoenix/needs.py`):**
   - Added `ACT1_DC_CAP = 17` and `needs.need_dc(c, base_dc)`, applying `DIFFICULTY[diff]["dc"]` (`-2` on `story`, `+0` on `thick`, `+2` on `master`) capped at **`DC 17`** across Act 1 (`DC 12 -> 14`, `DC 14 -> 16`, `DC 16 -> 17` — never `18`).
   - Wired `need_dc()` across button labels (`_label()`), `_round()`, and `descent()`, passing `base_dc` inside `needs.act()` so zero double-scaling occurs.

4. **Prelude Level 4 & Level 5 Iconic Re-Sheeting (`phoenix/game.py`):**
   - Updated `game.level_up(st, to)` (and `part9()` / `hit_die()`) to re-sheet Iconic Crew skills, proficiency, AC, attacks, and max HP from `rules.sheet(key, to)` (`data/iconics_levels.json`) at Levels 4, 5, and 6 (Clock `GM_Ruling_GEM-49` Section 1.2.4), so `master` Parts 10–15 (`DC 16`–`18`) roll against real Level 4/5 modifiers instead of frozen Level 3 stats.

5. **Version & Unit Tests (`phoenix/__init__.py`, `tests/test_gem82_master_fixes.py`):**
   - Bumped `phoenix.VERSION` from `'0.7.1'` to `'0.7.2'`.
   - Added `tests/test_gem82_master_fixes.py` (6 unit test methods covering `0.7.2` version, exact `1.5x`/`0.5x` hazard distributions, `(1.5x master)` combat log, `from_prelude` + save/load difficulty carryover + `KEY2_FIGHT_MASTER_B_FEWER`, `needs.py` `story`/`thick`/`master` DC scaling & `DC 17` cap with zero double-scaling, and Prelude `level_up` re-sheeting + full `master` bot runs).
