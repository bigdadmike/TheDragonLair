# The Marigold Compact - v0.15.10 Changelog (P1_GEM-735: first ten minutes)

**Date:** 2026-12-25
**Seat:** Anvil
**Baseline:** 0.15.9. No rule and no number has changed. Every captain opens.

- **Career creation (`Quick Captain`):** Added `Quick Captain (skip to the will)` right beside the 4-year term career list so players who want to board their ship in one click can jump straight to the will while keeping their chosen name, abilities, and homeworld.
- **First port dockside cue:** On your first port call before your first span, a 1-line cue points out the opening loop: taking a nearby freight job, buying 2 spans of fuel, and opening the Chart to plot your span.
- **Top ribbon debt cue:** The `PAPER DUE` ribbon indicator now displays the payment amount alongside the due day (e.g. `8,000 mk due Day 56`) with a hover tip explaining the 28-day cadence on the Greyline Trust note.
- **Windows launcher fix:** Restored `Play-The-Marigold-Compact.cmd` as a clean UTF-8/CRLF batch launcher (`%PY% -m starfall`) replacing the binary shortcut that had been staged in `0.15.9`.

# The Marigold Compact - v0.15.9 Changelog (the installer moves, the book has the new name)

**Date:** 2026-12-22
**Seat:** Duet
**Baseline:** 0.15.8. No rule and no number has changed. Every captain opens.

- **`Install-Game.cmd` deletes nothing (Doc's ruling, 20:50).** The old Starfall launchers, icon and shortcuts are moved to `Downloads\_Delete\The Marigold Compact_<date>`, and one line says what was moved. If a file of that name is there already, the new one gets a number. Saves are not touched. A shortcut named Starfall that does not start our old launcher is left alone. The moving is in `tools/move-old-name.ps1`.
- **The tabletop book has the new name**, on Shakespeare's list: six places and the file, now `book/The-Marigold-Compact_the-tabletop-book_v0.3.html`. "Act III. Starfall" is the event and stays.
- **The five stories' page** names the game The Marigold Compact.
- Captains coming over from the old folder no longer bring its settings over the ones you have set.

# The Marigold Compact - v0.15.8 Changelog (GEM-724: the new name)

**Date:** 2026-12-22
**Seat:** Duet
**Baseline:** Starfall 0.15.7 (GEM-373). No rule and no number has changed. Every 0.15.7 captain opens.

## What the player will notice
- The game is **The Marigold Compact**, with **A Space Trading Game** under it: the window, the title (Dexter's lettering), the opening cut scene, every pop-up, the icon, the shortcut and the launchers.
- `Install-Game.cmd` puts the new icon on the Desktop and in Start, and takes the old Starfall shortcuts off both. It also clears the three old files, `Play-Starfall.cmd`, `Play-Starfall-Pygame.cmd` and `starfall.ico`, from the game's own folder.
- If the new folder stands beside the old `Starfall` folder and has no captain yet, your captains and settings are copied over at the first start. The old folder is left as it was.
- **Keys alone will do.** The lit reply has a gold edge: Up and Down move it, Enter takes it. The first one is lit from the title to the end of making a captain (Oracle's ruling, 19:53). The number keys work as before.
- "Span" where three lines still said "jump" (Shakespeare).
- On the title, a star no longer punches a hole in a letter.

## Under it
- `Run-Tests.cmd` finds its Python the way the game does. It used `py -3`, which on a PC with Python 3.15 finds one with no window library.
- Looking for a Python can never make Windows download one.
- A failed shortcut now says so. Before, only the last step was checked.
- Five window tests failed in `Run-Tests.cmd` on a PC with a screen, in 0.15.7 too: the test files each opened a window of their own. They share one now.
- `starfall/`, `data/` and the names of the chapters stay. "Starfall" in the story is an event, and it keeps its word.
- `tests/test_name_0158.py`: seven tests hold the name, the launchers, the keys and the captains coming over.

## Not in this build
- The opening's words (the Compact, the uncle, Captain Kerr) wait for Michael.
- The tabletop book and the five stories still carry the old title. They are Shakespeare's and Gandor's (Oracle's where-list).

# Starfall - v0.15.7 Changelog (GEM-373: cards GEM-500 to GEM-505 and the review's quick wins)

**Date:** 2026-12-21
**Seat:** Duet, as Anvil
**One 0.15.7:** NetRunner filed a 0.15.7 with GEM-500, 501 and 502 at 16:53 PT today, while this build of all six cards was being finished, and has said this one ships and theirs is material for it. Everything in it is folded in here. Where the two fixes differed, the better rule was kept; NetRunner's are: saves named by a list, the swap when the captain before is opened, one autosave rule that also covers the arrival screen, new paper always a full cycle out, a ship with too few berths refused, and the drive warning on the systems line. All 17 of NetRunner's tests are in the suite and pass (one had its turret loads rewritten as the list the game keeps).
**Baseline:** Starfall 0.15.6, the repository at 05df9e0.
**Tests:** 753 pass (717 before, 19 new, 17 of NetRunner's).

## What the player will notice

**Your captain is safe (GEM-500)**
- "Carry on" opens a captain, never the settings file.
- "New" keeps the captain you had. The last three are kept, and Saved captains (F9) lists them. Opening the one before swaps the two.
- The game saves itself at every landing.
- The browser copy keeps each save's own date, so "Carry on" opens the newest after the page is reloaded.

**You can always get away (GEM-501)**
- At a world with no port, with the drive down, or with dry tanks and no gas giant, there is "Send a distress call": a tug to the nearest yard, five days, the present tow price. Jury-Rig works there too.
- A damaged drive says that one more hit will ground her.

**Money that adds up (GEM-502)**
- Selling on a haggle and buying back makes nothing.
- A ship trade carries everything aboard, or is refused with the reason and changes nothing.
- A paid-off ship is not billed for the months she owed nothing. Refinancing one starts its own payment.
- The workshop on an outpost stops at the depot's limit. A fever port buys medicine. A dock restocks when you land again. A robbed courier no longer earns the bonus for whole cargo.

**The screen (GEM-503)**
- The story always has room, and a ship fight's last round reads without scrolling at 1280x800, 1366x768 and 1920x1080. In a short window the two ships stand beside the story, and the 17 orders go on tabs: The move, Guns, Engineer, Sensors, Captain.
- Changing a tab no longer wipes the story, and a cut scene plays once. Cut scenes keep time on a slow computer.
- Holds of 14 to 60 lots fit in their frame. The crew window scrolls and lists the hands looking for a berth once.
- One window of each kind, readable greys, clear dice names, your world's name on the small chart.

**The browser copy (GEM-504)**
- It no longer slows down with every click, and the long story text is trimmed.
- The canvas has its size before the page first measures it, so it should open full size. This needs one look in a real browser.

**Honest odds, and a story that ends (GEM-505)**
- The chance on a button is the chance of the roll. `tools/oddscheck.py` holds the d20 at each face in turn and compares: 0 of about 400 replies differ, 14 kinds, all three difficulties.
- "Go Long" shows the chance of a clean plot, and with your own dice it waits for your die.
- After an ending no story letter, patron or lifeboat starts the story again.
- The log always has the patrons' next step. 46 creation answers that had no result now have one (Duet's stand-in words, for Quill and Shakespeare).
- Every skill says what it is used for.

**Found by hand play today**
- Hiring a hand into the last cabin threw a booked passenger off without a word and cost the fare. The cabin is now kept, and the hall says why.
- "Two Wasps goes dark" and "1 lots of hold free" read right.

**Getting it running**
- `Install-Game.cmd` and the play files share `tools/pick-python.cmd`, which tries each Python for real (3.10 or later, with its window library).
- If the window cannot open, the reason goes to crash-log.txt and a message says so.

## For Gandor to rule (nothing here was changed by guess, except the first)
1. "For the story" gives +2 to checks. It now reaches creation, haggles, ship stations, the helm, skimming and palming as the welcome promises; it does not touch attack rolls. Say if it should.
2. A long-range fight against a lone Wasp ran eleven rounds in hand play: 20% to hit, and the Pilot check to close is 45%. Is that the feel you want on a first commission?
3. Two identical benefits when paying off give the same bag twice.
4. Still open from the review: spare equity lost on a trade down, the 400,000 mk patrol reward, commissions with no real due date, the tow price (Clock), eight achievements nobody can earn.

## For Webs
- `web/pgtk.py` here has the clean-up fix. `web-common/pgtk.py` and SplitHorizon's copy need the same three lines in `Misc.destroy`; `web-common/webfiles.py` needs the file times. Both files are the shared copies.
- The page template still says 1280 x 720 (`fb_ar`), and the game is 1280 x 800.

---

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
