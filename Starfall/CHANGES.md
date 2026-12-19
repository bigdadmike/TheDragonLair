# Starfall — v0.15.5 (`SF-97`) Changelog (`P1_GEM-84`)

**Date:** 2026-12-18
**Seat:** Anvil (Antigravity)
**Cards:** `P1_GEM-84_ANVIL_starfall-sf97-axial-sector-fix` / `P1_SF-97_DEX_sector-json-is-axial-but-sector-py-reads-offset-rows`
**Source Finding:** Dexter `REV-03_sheets-maps-review.md` Section 3 (`2026-12-14`)
**Baseline:** `CurrentVersion/Starfall_SF-71_v0.15.4_20261209-1753.zip` (`263` files).

---

## Root Cause (`SF-97`)

`data/sector.json` stores all 40 Tailings systems in pointy-top **axial coordinates** `"Hex": [q, r]` (`distance = max(|dq|, |dr|, |dq + dr|)`), and every stored `Reaches` list in `sector.json` agrees `100%` (`780/780` system pairs) with axial distance. However, `starfall/sector.py` treated `[q, r]` as odd-r offset rows:
1. `_hd()` converted `[c, r]` as odd-r offset rows, making true axial 1-reach neighbors like `Anchorhold [5, 4]` and `Orrery [6, 3]` compute distance `2` (requiring the `KEEP_LINKS = (('S01', 'S37'),)` band-aid) and altering fixed-world neighbor relationships on seeded Tails (`random_tail()`).
2. `generate()` projected screen coordinates as `'X': col + (0.5 if row % 2 else 0.0)` instead of pointy-top axial `X = q + 0.5 * r`, placing `Vantage [4, 3]` (`2` reaches from Anchorhold) visually in Anchorhold's NW neighbor slot while stretching `Orrery [6, 3]` (`1` reach from Anchorhold) two hexes away.

---

## Summary of Changes

1. **Axial Distance, Projection & Seeded-Tail Grid (`starfall/sector.py`):**
   - Updated `_hd(q1, r1, q2, r2)` to exact axial distance `max(abs(dq), abs(dr), abs(dq + dr))` and cleared `KEEP_LINKS = ()` (`Anchorhold [5, 4]` and `Orrery [6, 3]` are naturally axial distance `1`).
   - Added `hex_xy(hx)` (`(q + 0.5 * r, r)`) and `hex_grid()` (the `13 x 9` rectangular pointy-top axial chart frame `col in 2..14, r in 0..8`, spanning `X in [2.0 .. 14.5]`, which contains all `40` charted systems and keeps seeded Tails rectangular).
   - Updated `generate()` to store `'Hex': [q, r]`, `'X': sx`, `'Y': sy` on each system and `'Axial': True` on `state['Sector']`.

2. **Chart Viewport Framing (`starfall/game.py`, `starfall/ui.py`):**
   - Updated `game.chart(state)` to include `'X0': min(X)` and dynamic `'W': max(12.5, (max(X) - min(X)) + 1.0)` and updated `ui.App._draw_chart()` to offset `(s['X'] - m.get('X0', 0.0)) * sx` so all 40 worlds fill `[pad .. w - pad]` cleanly with zero edge clipping and exact 60-degree pointy-top hex geometry matching `REV-03_starfall-sector-chart.pdf`.

3. **Zero-RNG Legacy Save Migration (`starfall/sector.py`, `starfall/game.py`):**
   - Added `sector.migrate_hexes(state)` and wired it into `game.load(path)`:
     - **Legacy Charted-Tail saves (`Tail` unset, e.g. `sf_saltmere_day16.json`):** Restores canonical axial `'Hex'` and `(X, Y) = hex_xy(Hex)` from `sector.json` while leaving `state['At']`, port stocks, rivals, jobs, and RNG stream `100%` untouched.
     - **Legacy Seeded-Tail saves (`Tail` set, `Axial` unset):** Converts each system's saved odd-r `(X, Y)` to its equivalent axial `[q, r] = [col - (row - (row & 1)) // 2, row]` so `'Hex'`, `(X, Y)`, and existing `Reach`/`Links` agree `100%` without stranding the ship or breaking open routes.

4. **Tests & Version Bump (`starfall/__init__.py`, `tests/test_sf34.py`, `tests/test_gem84_sf97_axial.py`):**
   - Bumped `VERSION = '0.15.5'`, `BUILD = 'SF-97'`.
   - Updated `tests/test_sf34.py` line 47 to compare against `sector.hex_xy(...)`.
   - Added `tests/test_gem84_sf97_axial.py` (`5` regression tests locking all `780` axial pair distances, screen 1-hex lane geometry & canvas bounds across charted and seeded Tails, `50`-seed static-world neighbor preservation, and charted + seeded legacy save migration).
