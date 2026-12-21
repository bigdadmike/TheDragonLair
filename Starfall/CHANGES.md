# Starfall - v0.15.6 (`SF-96` / `SF-00`) Changelog (`P1_GEM-112`)

**Date:** 2026-12-18
**Seat:** Anvil (Antigravity)
**Cards:** `P1_GEM-112_ANVIL_starfall-sf00-levels-1-to-20-milestones-and-talents` / `P1_SF-00_NET_starfall-levels-1-to-20-milestones-and-talents-in-the-game` (Board ID `SF-96`)
**Source Rulings:** Gandor `REV-01_rulings.md` Sections 1 (`SF-91`) & 4 (`CHANGE 6`) and Note's `starfall-v1-part1-core-rules_rev2-from-Note_20261214.md` Chapter 2
**Baseline:** `Drops/STARFALL/build_v0.15.5/Starfall_v0.15.5.zip` (`264` files; `708/708` tests).

---

## Summary of Changes

1. **Levels 1-20 Milestones, Caps & Reference Table (`data/talents.json`, `starfall/talents.py`, `starfall/core.py`, `starfall/game.py`):**
   - Wired Note's complete Level 1-20 table with the game's ruled XP curve (`need_xp(level) = level * 100`, Level 20 at `19,000` total XP).
   - **Skill rank cap by tier:** `6` at Levels 1-10, rising to `8` at Levels 11-20 (`talents.skill_cap(pc)`).
   - **Ability increases & cap:** `+1` Ability Score at Levels `4, 8, 12, 16, 19` (capped at `16`), plus Level 20's `Legend of the Tail` capstone (`+1` to any two distinct abilities, uncapped past `16`, and one permanent sector-wide Charter: `Free-Port Charter`, `Merchant Compact`, or `Letters of Marque`).
   - **All Level Milestones wired:**
     - **L3 `+1 Starting Favor`:** Choose a port faction (`+1` standing, `+1` contact, `+1` Favor) or rival captain (`+1` attitude, `+1` Favor); banked Favors can be called in at port (`favor:port`) for a true trade tip and stamped papers (`+1` next haggle).
     - **L5 `Signature Edge`:** Once per 28-day cycle, turns a failed ship-station range shift, sensor lock/jam, or span plot into a partial success at a cost.
     - **L7 `Hardened Crew`:** Advantage (`2d20` keep higher, shown on `[ROLL]` lines and button `%` odds) on checks to resist press gangs, bar brawls, Sarai patrol questioning, and customs intimidation.
     - **L9 `Brokered Name`:** `+1` on commission term negotiations, pirate/raider ship hails, rival bar diplomacy, and `Persuade` / `Leadership` scene checks.
     - **L10 `Second-Tier Mastery`:** Upgrades one chosen trained skill's station tool bonus by `+1` permanently (`core.skill_parts`).
     - **L13 `Fleet Voice`:** `+1` to your fighter wing and `+1` to ship turrets while your wing is flying, plus `+1` to Captain's `Tactics` early-call.
     - **L15 `Veteran's Ledger`:** Once per span on landing, logs one rival captain's true current port, rating, and trade pair, and refreshes that port's price board in your Captain's Ledger.
     - **L17 `Sector Standing`:** Your ship's word counts as `25,000 mk` of collateral at friendly hubs (`trustdesk.py` refinancing and `_down` hull trade-ins).
   - Added the `sub:levels` reference screen (`Read the Level 1 to 20 table and talents` from `sheet` and `train`), listing all 20 levels, all 17 playable video-game talents, and the explicit **Tabletop-Only** list (`Coalition Broker` plus tabletop-only multi-ship/uncharted clauses) so book and game agree explicitly.

2. **All 17 Video-Game-Meaningful Talents Across Tiers 1-4 (`starfall/talents.py`, `trade.py`, `specialty.py`, `negotiate.py`, `shipfight.py`, `boarding.py`, `travel.py`, `ship.py`, `portdeck.py`):**
   - **Tier 1 (L2, L4):** `Trim the Margin` (once per port visit, first 2 bulk lots bought or sold do not move price against you), `Jury-Rig` (once per span, free `+1` hull patch or clear `DAMAGED` drive), `Clean Manifest` (Advantage on `Admin` customs without contraband), `Quick Burn` (`+2` Defence on range-shift or break-off Pilot rolls even on failure), `Ear to the Dock` (automatic no-roll bar intel & market tips on port waits), `First Through the Hatch` (`+2` damage on opening boarding hit).
   - **Tier 2 (L6, L8):** `Shadow Bulkhead` (Advantage vs customs on Contraband/Arms/Dreamleaf and up to 2 lots stay hidden even on a failed search), `Cold Calculation` (once per cycle, no-roll `+10%` commission pay or `+1` Favor), `Overpressure Drive` (push a 1-span drive across a 2-reach jump; `Mechanic DC 14` on exit or `2` hull damage), `Target the Turret` (called shots take `-2` instead of `-4` and drop shield soak by at least `2`), `Field Surgeon` (free-action boarding patch for `1d6 + Medic` HP while the medic still fires).
   - **Tier 3 (L11, L12, L14):** `Wing Commander` (`+2` wing attack and intercepts 1 incoming shot per round), `Deep-Range Plot` (Advantage on 2- and 3-reach `Astrogation`; miss arrives on time for `10%` extra fuel trim), `Unshakeable Paper` (once per campaign, `Admin DC 15` legal counter-filing negates a missed-payment penalty or repossession notice); `Coalition Broker` listed as `[TABLETOP ONLY]`.
   - **Tier 4 (L16, L18, L19):** `Chart the Dark` (cuts 3-reach travel in the Long from 7 days to 5), `Fleet Tactician` (Captain's Order rerolls up to 2 failed ship-station rolls per round), `Name on the Hull` (once per cycle, free berthing + half-price wholesale fuel at port, or free safe passage past a picket/raider hail).

3. **Boarding Hit Points Matched to Book Ruling (`starfall/boarding.py`, `tests/test_boarding.py`):**
   - Updated `boarding.captain_hp(pc)` and `boarding.RULES` from NetRunner's pre-ruling placeholder (`10 + Level + 2 * END_mod`) to Gandor's ruled book formula (`REV-01` Section 1 `SF-91` & Section 4 `CHANGE 6`):
     - **Level 1:** `10 + END_mod + 2 * terms` (Juno Vale `18`, Bram Okafor `17`, Lyra Quince `20`).
     - **Each Level Past 1:** `+2 HP` per level (`+3 HP` per level when `END` modifier is `+1` or higher).

4. **Zero-RNG Legacy Save Migration, UI Cards & Bot Campaign Levels-by-Day (`starfall/game.py`, `ui.py`, `glossary.py`, `rulecards.py`, `tools/soak.py`):**
   - `talents.ensure(state)` runs on `game.load(path)` with `0` RNG draws, preserving exact RNG stream parity while catching legacy higher-level saves up on missing talent/milestone picks (`ProgressedTo`).
   - Updated `ui.py` (`sheet()` and `_levelup()`), `glossary.py`, and `rulecards.py` to display Personal HP, Talents, Milestones, and hover rulecards.
   - Updated `tools/soak.py` so `trader`, `merc`, and `random` bots spend talent and milestone picks and report **`levels by day`** (`L2@d..., L3@d..., ...`) across every bot campaign.
