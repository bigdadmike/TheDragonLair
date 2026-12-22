# Children of the Rift 0.7.4: what was mended

On top of 0.7.3 (cards GEM-532 and GEM-531). Repairs only: no new side stories, no new jobs. Your saves from 0.7.3 open. December 22, 2026.

**Your game is kept (GEM-532)**
- The Prelude and the city keep your place after every move. The first screen has Go on, with the part or the day it will open.
- Each icon opens its own half. A new Prelude never writes over your city, and a new city never writes over your Prelude's end.
- Esc asks before it leaves, also in a fight. F5 keeps a moment of your own. F9 asks before it goes back.
- A save that is cut off, or not this game's, is named on the first screen, never deleted, and the one before it opens.
- A city from an older version gets the parts it lacks, with everything it had.
- The city can carry on after a dive: the dive itself starts over, and the game says so first.

**You can read all of it (GEM-531)**
- Every choice is on the screen, up to twelve, with a key each: 1 to 9, 0, - and =.
- Every new line is on the screen. When a page turns before you could read it, a page called "Before you go on" shows it. Longer ones scroll.
- Second copy (r2): Page Up never skips a line, however short the box is. Webz found it.
- The Intermission shows its rolls.
- "The act ends tonight." comes first, in red, on the choice that ends the act.
- In the city, Up and Down show a choice whole above the list, and Enter takes it. A click still takes it at once.
- Tab gives the city map the whole lower screen.

**The installer**
- It checks that Python really runs and is 3.10 or later, and says so when pygame could not be installed.

---

# Children of the Rift — v0.7.3 Changelog (`P1_GEM-102` / `P1_RIFT-18`)

**Date:** 2026-12-18
**Seat:** Anvil (Antigravity)
**Authority:** Gandor's `Drops/RIFT_act-1_side-quests_table_v1.md` (`RULINGS-R17`), Shakespeare's `Drops/RIFT_act-1_side-quests_words_v1.json` & `Drops/RIFT_side-quests_the-givers-thing_v1.md`, `Board/Open/P1_RIFT-18_NET_side-quests-check-round-result-lines-and-the-givers-thing.md`, and Doc2's `P1_GEM-102` (plus NetScraper `P1_GEM-94` UI polish).
**Baseline:** `Drops/RIFT/build_v0.7.2/Rift_v0.7.2.zip` (NetScraper `P1_GEM-94` PASS).

---

## Summary of Changes

1. **Six Elysium Drift Side Quests — Check-Round Odds, One Help, Result Lines & Lore-Shard Text (`phoenix/city.py`):**
   - Added `city.quest_bonuses(c, q)`, `city.quest_help_pair(c, q)`, and exact `Fraction`-based `city.quest_odds(c, q, help_=False)` so every `hear q41`..`hear q46` button shows `(check round, DC 14)` and exact `[Full%, Half%, Fewer%]` odds up front.
   - Wired Gandor's **one Help** rule (`hear <qid> help`, indented sub-option `  ...with Help: <weakest> backs <sharpest>`): the weakest roller backs the sharpest roller (who rolls `2d20` with advantage and shares their pass/fail with the helper's slot, printing Shakespeare's `15:46` Help after-lines). Hearing + rolling remains `0` Parts; picking the way (`quest <qid> <n>`) spends `1` Part.
   - Updated `city.shard_found(c, sid)` so finding any of the 60 lore shards prints Shakespeare's shard `Text` right between `A lore shard: <Set>, <Title>.` and `(Journal: <Set>, n of 5.)`.

2. **All Six Giver's-Thing Mechanics (`phoenix/city.py`, `phoenix/rules.py`, `phoenix/metasphere.py`, `phoenix/needs.py`, `phoenix/missions.py`):**
   - **SQ1 `q41` (*Whose Lights*, Ruvim) — The stabilizer coil:** Assigned to a crew holder (highest-Strain hero by default; transferable via `city.give_coil(c, who)` / `thing q41 <who>`). In `rules.add_strain()`, one use lowers the holder's effective Strain threshold by one band (`2` Strain) on that mutation-die roll, logs `rules.coil_note()`, and marks `q41` spent.
   - **SQ2 `q42` (*The Quiet Crate*, Marisol Vasquez) — The side gate on the latch:** Offers `job quiet gate` (and `job loud gate`) on one street job in `the-blacklight-shipping-yards`, lowering the check round by `DC 2` (`job_odds(..., gate=True)`) and spending `q42`.
   - **SQ3 `q43` (*The Names*, Eszter Fennimore) — The name on the wall:** Opens the `VOICE` need gate (`needs.gate(c, 'VOICE')`) even below Resistance Trusted, and offers `thing q43` once at the Melted Circuit so Zen pins a fourth job (`d<day>-4`) to her far wall for that day.
   - **SQ4 `q44` (*The Stair Where She Answers*, Leocadia / the old man) — The thimble:** Passive keepsake (never spent); prints `"In a pocket, the old man's brass thimble is warm."` whenever the crew stands in a thin place (`Flux >= 7` districts, `REASON-1`, `REASON-2`, `GUARD-1`, or a Metasphere `gate` node).
   - **SQ5 `q45` (*Shoes at the Door*, Yusra) — Her best chair:** Respects same-day Integrity wear (`ch['integrity']`, cleared on `city.rest(c)`) in `metasphere.avatar()`, and offers `job dive chair` (or `thing q45` arming / automatic wounded-Integrity activation on `ZION-1` & board dives) so one dive starts with every diver's Integrity whole (`integrity_max`).
   - **SQ6 `q46` (*The Runner's Book*, the runner's estate) — The loose page:** Passed into `metasphere.start(..., loose_page=...)` (across `city.py`, `missions.py`, and `view/city.py`) and wired in `city.street_chase(c, ...)`: the first dive or street chase begins one step further ahead (`3` steps apart instead of `2`, needing 1 step to escape at `4`) and spends `q46`.

3. **City Window Polish (`view/city.py`) — NetScraper `P1_GEM-94` Note #1 & Dexter `RIFT-23` Side-Quest Plates:**
   - Preserved `(check round, DC XX)` / `(DC XX)` inside the 1-line ellipsis tail (`... (check round, DC 17)   [Full%, Half%, Fewer%]`) whenever `view/city.py` clips overflowing option lists so `DC 16`/`DC 17` is never chopped off.
   - Wired Dexter's six shipped side-quest plates (`art/look_q41_block9.png` .. `art/look_q46_auction.png`) when a side quest is heard and awaiting the crew's choice, plus an unused `Things: N` indicator beside `Shards: N` in the right sidebar.

4. **Version & Unit Tests (`phoenix/__init__.py`, `tests/test_gem102_rift18_sidequests.py`) — Prior `v0.7.2` Fixes Preserved:**
   - Bumped `phoenix.VERSION` from `'0.7.2'` to `'0.7.3'`.
   - Added `tests/test_gem102_rift18_sidequests.py` (9 unit test methods covering `0.7.3` version, all 6 side quests' check-round odds/Help/results/shards/things, all 6 giver's-thing hooks, `view/city.py` `DC XX` ellipsis-tail preservation, and `SQ_LOOK` plate rendering).
   - Preserved all `v0.7.2` (`P1_GEM-82`) `GM_Ruling_GEM-49` master fixes (`scale_hazard_damage`, difficulty carryover, `need_dc` `DC 17` ceiling, and Prelude L4/L5 Iconic re-sheeting).
