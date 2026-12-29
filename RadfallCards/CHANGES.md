# RADFALL: the Card Game: changes

## 0.4.44 (12-28, Duet): the Arena table is whole, and the old table opens first

Built on `0.4.42-arena-artwave4` (12-26, Anvil), with the battlefield mend from 0.4.43. The rules, Gandor's cards (v0.4.11), the eight decks, the ten pairs and every file in `radfall/` are the same, so a game or a story kept in 0.4.22 to 0.4.42 opens. The 520 paintings, with Crystal's seven repaints and CREDITS.txt if they are in, come from the full copy this goes on: 0.4.42, 0.4.42.1 or 0.4.42.2.
Files with text a player reads that changed: README.md, view/play.py, view/table2.py, view/table2_home.py, the three Play files.
Tests: `python -m unittest discover -s tests`. Last line: Ran 578 tests, OK.

**Which table opens (Doc, 12-28).** `Play-RadfallCards.cmd` and the desktop icon open the old table. The Arena table is one press away: "The Arena table" on the welcome, or `Play-RadfallCards-Arena.cmd`. "Play on the old table" in the Arena's "Change the way you play" goes back. Both tables keep the same games, story, wall and decks. `--arena` and `--table2` open the Arena, `--classic` the old one.

**Mended on the Arena table** (Bosun's Windows run, Codez' reading and a check by hand of 0.4.42):

1. **Every legal move has something to press.** Several had no button at all: who a loose Gear goes to, using a Site, some choices from the deck, lists longer than the box. In 24 whole games, each question was checked against what a press can reach: none is missing. A long list has pages.
2. **The story works in it.** Its pages came up black. They fill the window now, and "Go on" takes you to the page or the fight you left.
3. **Play no longer throws away the game you left.** It waits on the home page, and a new deal asks first.
4. **No made-up numbers.** The jobs and caps on the home page were samples. What stands there now is your story, your wall, your last deck.
5. **Each people has its own ground.** The battlefields never showed (`"group"`, not `"id"`, in `_faction_id`: Codez' find in 0.4.43).
6. **The log and the help keep inside their frames**, and so do the long words on a card, a tile and the end page.
7. **A crowd fits.** Nineteen on one side ran off both edges. Up to nine stand in one row. Above that the fighters stand in front, with Gear and Outposts low behind them.

**New on its home page:** the difficulty, your own dice or the game's, the rival you want, two players at one screen, the ten pairs, the deck builder, the wall with what you're nearest to, and your first game.

**From two games by hand on it, and the story:**

- Wenna's tips for a first game spoke of a list and a green edge that only the old table has. They speak of this one now.
- With five attackers coming, nothing said which one the table was asking about. Now it does: "Block this one? It hits for 5".
- The big card's note lay over the sum of the fight just as you picked somebody. It stands beside the card.
- Gear that's Seized or rusting says so on its bearer, in red.
- The deck you've just built is the one Play deals.
- Esc closes an open list before it asks about leaving the game. On the old table too.
- Pale words on the home page have something dark behind them.

Known and left: a Windows run hasn't been done on this build. Sound was checked only for starting, not by ear.

## 0.4.42.2 (12-28): seven pictures painted again, and a credits file

- New pictures for `rf_vault_030` The Long Walk Out, `rf_vault_013` Combat Exosuit, `rf_neutral_006` Hatch Guardian, `rf_spire_001` Archivist Idony, `rf_road_010` Toll Breaker, `rf_road_025` Glass Road Racer and `rf_hollow_013` Well-Rope Twins, each 360 by 270 like the rest. Still 520 of 520.
- **CREDITS.txt** is new: what is ours, and what the installer fetches from others.
- No rules, cards or tables changed.

## 0.4.42.1 (12-28): the old table opens by default

- The shortcut and **Play-RadfallCards.cmd** open the table the game has always had, until the new Arena table is whole (on it, a click on Gear stopped the game and a kept game could not be picked up). The Arena table is one click away: **Play-RadfallCards-Arena.cmd**. Play-RadfallCards-Classic.cmd still works and opens the same table as the shortcut. One line in `view/play.py`, `main()`; no rules, cards or pictures changed.

## 0.4.42-arena-artwave4 (12-26, Anvil): final 520/520 card art wave (P0_GEM-779)

Built on `v0.4.41-arena-artwave3` (`1Igq_zRzOV9Y1VpcsLrRCVZSWpwcq2btJ`, SHA-256 `668305917df3fa687f5d56c2a062f5cb2a64208108d7c0da4644a7e9dce9bcf7`). All `19/19` `radfall/` engine files stay byte-identical to `0.4.40` and `0.4.41`. No rules, UI, or deck logic changed.

- **Final 19 Spire paintings wired (`520/520 = 100.0%`, `0` stand-ins remaining):** `rf_spire_035`..`042` (Gear: Lead Apron, Warden's Halberd, Seal Stamp, Gate Key Ring, Riot Shield, Idony's Lead Seal, Spire Signet, Decon Spray Rig), `rf_spire_046`..`051` (Tactic: Halt, Quarantine, Paperwork Delay, Lock the Stair, Recall Order, Seal of Refusal), and `rf_spire_052`..`056` (Plan: Census of the Gate, Fortify the Stair, Open the Records, Tithe of Seed, Seed the Green Vault).
- **Replaced `art/cards/rf_glow_031.jpg` (Hotspot Seer, Survivor):** Swapped Crystal's `16:20 PT` repaint (Drive ID `18EdlCnYr2vm5gum06I8ZxNb9TFskMryl`, hooded seer with green static on her fingertips) over the `0.4.41` moth-lamp image flagged by NetScraper QA.
- **Wiring & normalization:** Verified and downloaded all `20/20` Crystal `16:09-16:20 PT` files (exact byte sizes and SHA-256 prefixes matching Lift's `CHECK_DRAGONLAIR_8b3b412_AND_RADFALL_520OF520_LIFT.md`, `1gyzmsb3yNAb6YnpwyYtEaT2NFBVnurhq`), wired with `wire_radfall_art.py` r4 (`cd3c0336...`, `520/520 (0 missing)`), and normalized all `20` updated paintings from `1152x864` RGB to `360x270` RGB JPEG Q85 (`optimize=True`, LANCZOS). All `500` untouched card paintings stay byte-identical to `0.4.41`.
- **Housekeeping:** Bumped `VERSION.txt` to `0.4.42-arena-artwave4`, updated `art/PICTURES.md` (`520 painted, 0 still a stand-in`), updated `tests/test_v0422.py` (painted floor `501 -> 520`, fixed stale `433 of 520` comment, asserted `0` unpainted real cards while preserving `stand_in()` determinism/uniqueness checks), and refreshed `MANIFEST.txt`.
- **Note carried from 0.4.41 QA:** `12` older carry-over paintings from earlier waves remain `480x360` (`508` are `360x270`); all `520` are valid RGB JPEG with `0` SHA-256 duplicates. One pre-existing untouched `0.4.41` pair (`rf_choir_004.jpg`, `rf_neutral_010.jpg`) has `dHash=5`; all `20` new paintings have `0` pairs `<= 6`.

## 0.4.41-arena-artwave3 (12-26, Doc2): the Arena table is the table, and 161 more paintings (501/520)

Built on `v0.4.40-table2-artwave2-r2` (SHA-256 `5e9d1607caf864bb60695782c6bdcee8131ab28f0e200f8c4478d9bb588c9ba9`). All `radfall/` files stay byte-identical. Owner request 12-26 10:25 PT.

- **The Arena table opens by default.** `view/play.py` now starts `view/table2.py` (home page, deck shelf, card collection, the new table) with no flag. The old table is still in the box: `Play-RadfallCards-Classic.cmd`, or `view/play.py --classic`. `--table2` still works. `--shots` without `--table2` still draws the old table, so the old tests and tools are unchanged.
- **161 new card paintings** from Crystal and the Annex (Drops/Art/RADFALL/cardgame and Drops/RADFALL/cardgame), each made `360x270` RGB JPEG Q85 like the others: `rf_choir` 16, `rf_glass` 9, `rf_glow` 20, `rf_hollow` 19, `rf_pair` 14, `rf_ring` 18, `rf_road` 19, `rf_rust` 11, `rf_neutral` 5, Stockpile 30 (`rf_vault_001..030`). `501/520` painted, `19` stand-ins left (all Spire: `rf_spire_035..042`, `046..056`).
- **Stockpile 001 to 008 repainted.** The first pictures for `rf_vault_001..008` showed vault rooms, not the objects, so they were held and Crystal was told (11:00 PT). Crystal's repaints landed at 11:13 PT and each one shows its card: Old-World Medkit, Signal Jammer, Pre-Fall Ration Crate, Stun Baton, Mapping Drone, Emergency Flare, Geiger Scrubber, Spare Battery. Wired.
- Checked before wiring: every painting looked at against its card's name, batch by batch as it landed (10:25 to 11:17 PT); `0` SHA-256 duplicates; no near-duplicate against the 340 already in (closest pairs looked at by eye and are different pictures).
- `art/PICTURES.md` lists what is painted and what is not (it still said 41). `tests/test_v0422.py` painted floor `340 -> 501`, and its stand-in check now looks at every stand-in, not every 11th card (too few are left for the old sample). README says how to open the old table.
- Not used: three full cards (frame and banner) saved at 11:07 PT as `rf_glow_018.png`, `rf_hollow_012.png` and `rf_pair_001.png`. The game keeps its paintings for those three.

## 0.4.40-table2-artwave2-r2 (12-25, Anvil): fix duplicate rf_road_013 painting (P1_GEM-750)

Built on `v0.4.39-table2-artwave2` (SHA-256 `fe7bb60e304b7421fd2d0628f14c133d17a4d646aac5da2ab2df1f6ba264f208`). All `19/19` `radfall/` files stay byte-identical (`radfall/engine.py` SHA-256 `a9adcc15f0b762e8d80ab4a3b977f648c1cff464729b4373385c7cf064658abb`). No rule, UI, or test logic changed.

- **Replaced `art/cards/rf_road_013.jpg` (Malcolm Cousin):** Swapped the duplicate Kite Lookout image (`77df3348...`, from older Drive copy `1WSD80Xav68hHjEd1_sobGJRzhPr354GO`) for the canonical Malcolm Cousin painting (Drive ID `1vk5ey8GFqoQ5Mvvt6iMl5-RElGFh7t_W`, `983,060` B, source JPEG RGB `1152x864`), normalized to `(360, 270)` RGB JPEG Q85 (`optimize=True`, `33,640` B, SHA-256 `327051e1fad0affb12695e6bbd45959afff0e3bcc09a98c0d1b2536c9bd18277`).
- **Left untouched:** `rf_road_012.jpg`, `rf_road_014.jpg`, `rf_road_015.jpg`, `rf_road_018.jpg`, and all other `335` card paintings.
- **Duplicate check:** `0` SHA-256 duplicates and `0` dHash-0 pairs across all `340` `art/cards/*.jpg` files (`dHash dist(rf_road_013, rf_road_015) = 30`).
- **Housekeeping:** Bumped `VERSION.txt` to `0.4.40-table2-artwave2-r2`, refreshed `MANIFEST.txt` (previously `0.4.33`), and added `0.4.39`/`0.4.40` notes here.

## 0.4.39-table2-artwave2 (12-25, Anvil): Wave 2 card art (+62 paintings -> 340/520)

Built on `v0.4.38-table2-artwave1`. Added 62 canonical Wave 2 paintings to `art/cards/` (`340/520 = 65.4%` painted, `26/26` Sites), bumped `VERSION.txt`, and updated `tests/test_v0422.py` wired-art floor (`278 -> 340`) and unpainted stand-in floor (`> 15 -> >= 10`). `19/19` `radfall/` files stayed byte-identical. Independent QA (`P1_GEM-747`) passed rules and window checks and caught the duplicate `rf_road_013` painting fixed in `0.4.40-table2-artwave2-r2`.

## 0.4.33 (12-23, Duet): who sits beside you, and a wall for what you've won

Built on 0.4.32. The rules, Gandor's cards (v0.4.11), the eight decks (v1.8) and the ten pairs (v0.4) are the same. A game or a story kept in 0.4.22 to 0.4.32 opens.
Files with text a player reads that changed: HOW-TO-PLAY.md, radfall/data/story.json (the new block "beside"), radfall/data/wall.json (new), radfall/story.py, view/play.py, play_text.py. The rival's play changed: radfall/bots.py. How a card is paid for changed: radfall/engine.py.
Tests: `python -m unittest discover -s tests`. Last line: Ran 544 tests, OK.

**New in the story: "Who sits beside you?"** Before the last game there's one more chair on your side of the table. Any Chief who came along can take it, or you can put your coat on it.
- Each of the eight does one thing at that table, once, from round three on. Garrick's cousins turn up, Hobday makes an offer for one of their Gear, Bramwel finds the loose bolt, Wenna has a jar of water, Orrin answers one question, Nell hums, the Mother leans in, and Idony reads the small print.
- Whoever sat there turns up again on the last page. So does your coat.
- It's asked again if you lose and try again. Every friend is still worth 2 Life.
- The words are stand-ins for Shakespeare and the numbers for Gandor. All of it is in `radfall/data/story.json`, under "beside".

**New on the welcome: the wall.** Somebody at every waystation keeps a wall for this.
- A chalk mark for every game you win as each of the eight peoples, by how hard you played it. Five to a bundle.
- Eighteen things to try for: home before dark, by a whisker, not a brick out of place, round the whole map. The end page says which ones are new.
- One person against the rival counts, in the window and the text table, and in the story too. It's kept in `saves/wall.json`.
- The words are in `radfall/data/wall.json`, for Shakespeare.

**Mended, from three games by hand:**

1. **"Back to who attacks".** I pressed on with nobody picked, and a fight I'd have won was over. Until you do something else, you can go back and choose.
2. **At 1 Life, with my flyer about to finish it, the rival sent all twelve at my Icon** and not one at me. With no next turn an Icon is worth nothing, and now it goes for the player.
3. **A Site with a second use pays last.** I cast a card, and The Mirror Lock, which was to make me a Shard, had paid for it while five Glassworks stood idle. The same goes for The Relay Mast, Red-Ox Works, The Spire Stair, The Old Pumping Station and The Cooperage Gate. A game kept in an older copy pays as it did.
4. On the page before the last game, point at a Chief and there they are.
5. **Cloning Vat says why your Legends aren't on its list:** there's only ever one of a Legend.
6. New marks on the wall are named on the end page of a story game too.
7. **A story chapter you left in the middle, and that can't be picked up,** was dealt again without a word. The page says so now, in the window and the text table.

**Gandor's rulings of 12-23 11:34:**

- **"It fell off a cart" takes a Gear that costs 3 or less.** Hobday in the chair had the same offer, so Hobday keeps to the same limit. The Glass Crown I took by hand costs 3, so that game would have gone the same way.
- **"The clan turns up" stays as written.** The two may attack at once only if it's your third: a people's own three are always learned in order, so it always is.
- **120 games for each people with their own three first:** wins in 100 at chapters three to seven, first tries: Collectors 81, Raiders 73, The Sealed, The Lens and The Rusted 70, The Choir 66, The Changed 64, Weirborn 58. All eight together 69. The Lens and The Rusted aren't low any more, so no number moved, and Weirborn is Gandor's to rule on.

**Tried, counted and left out:** a rival that weighs an Icon less, or fears the Reckoning more, before it sends nearly everybody. Three strengths over 224 games each: 119 won against 119, 117 against 119, 116 against 119. It plays no better, so the rival is as it was there.

**By hand:** three whole games, all won. The last chapter as Weirborn with Nell in the chair (turn 8, 43 Life to 0), The Lens against Collectors on Master (round 16, 10 Life to -3), and the last chapter as The Sealed with Hobday in the chair (turn 7, 42 Life to 0). The journal is `review/DUET-HANDPLAY_0.4.33.md`.

**Bots, 560 games of the eight, both sides in the thick of it:** no crash, and nothing aimed at its own side. Wins in 100: The Lens 58, Collectors 54, The Choir 51, Raiders 51, The Sealed 49, The Changed 47, The Rusted 47, Weirborn 42. The Citadel Stands ended 100 of the 560 games. Whoever went first won 51.
**Both sides on Master, the same deals:** no crash. Wins in 100: The Choir 55, Raiders 54, The Changed 54, The Sealed 54, Weirborn 48, The Rusted 47, The Lens 46, Collectors 43. Last One Standing 452, The Citadel Stands 74, Glow Out 17, Starved 10, The Reckoning 7.
**The ten pairs on Master against the eight,** 64 games each, wins in 100: Raiders & The Changed 64, Collectors & The Sealed 60, Collectors & The Changed 54, The Changed & Weirborn 54, The Sealed & Weirborn 51, Collectors & Raiders 50, The Changed & The Sealed 43, Raiders & The Sealed 40, Collectors & Weirborn 37, Raiders & Weirborn 29. Those games were played before mends 2 and 3.
**Who sits in the chair,** bots, the last table with three or four friends, 48 to 64 games each, wins in 100: Hobday 76, Bramwel 71, Orrin 62, the coat 62, Garrick, Nell and Wenna 60, the Mother 56. With so few games that's mostly noise: a chair is worth a little, and none of them is a must.

**Kept games and stories:** 223 of 223 games kept in 0.4.22 to 0.4.32 open and stand where they stood. 2,493 stories kept in 0.4.32, on every kind of page, open and play to their end.

**Not checked:** Windows, the installer, the icon and sound.


## 0.4.32 (12-23, Duet): what your own people teach you

Built on 0.4.31, which NetRunner passed on Linux. **Gandor's card file is v0.4.11 now, and the ten pairs are v0.4.** The rules and the eight decks (v1.8) are the same. A game or a story kept in 0.4.22 to 0.4.31 opens.
Files with text a player reads that changed: HOW-TO-PLAY.md, radfall/data/story.json (the new block "own" under "learn"), radfall/story.py, radfall/engine.py, radfall/explain.py, view/play.py. The rival's play changed: radfall/bots.py.
Tests: `python -m unittest discover -s tests`. Last line: Ran 519 tests, OK.

**Gandor's rulings:**

1. **The Last Gate-Captain** locks away 1 strike or less. It was 2.
2. **The Auctioneer** turns his cards at the start of your first Main step, after the draw, and theirs can be paid for with anything.
3. **Collectors & The Sealed** have a new Citadel, with Warden Brigg and The Last Gate-Captain.
4. **A game begun with the older cards is played out with them.** Those two Icons keep the words they were dealt with. The older words are in `radfall/data/before/`.
5. **Good company has a use at the table.** With "A name for fairness", once a game one of your spent survivors gets back up in your Main step.

**New in the story: 24 abilities, three for each people.** When you've beaten a Chief you can learn from your own people as well as from the five trades.
- The first is something that's there when a game starts, or costs less: a Sapling by the gate, a cousin's truck, a Shard in your pocket.
- The other two work once a game, from round three on, with a button of their own: rake the roof, call the clan, spend one of their survivors, take a Gear of theirs.
- The page before the cards are dealt says which ones you have, and that the button is in your Main step. The buttons stand on top of the list.
- The words are stand-ins for Shakespeare and the numbers for Gandor. All of it is in `radfall/data/story.json`.

**Mended, all of it from games by hand:**

6. **The rival no longer sells its own Relics.** At the Pawn Shop and to Master Hobday, Collectors gave up a Relic of their own for a card, 29 times in 28 games. With that mended they win 36 of 84 where they won 31.
7. **"At least 10 gets through: that finishes The Lens"** wasn't so: a Flare took one of them, and 8 got through. If the other side could still play a card, the line says "unless they answer with a card".
8. **A free Relic left in the Citadel** is named before you attack. Garrick went in without his Cask Hook and died of it. Until now you only heard about it when you ended the turn.
9. The page where a card goes out of your deck no longer runs into the buttons at the bottom when there are more than eighteen to choose from.
10. The page where you learn says how far each trade goes: "The long look (Reading the road, 1 of 3)".

**By hand:** four whole games, all won: on turns 15, 11, 7 and 11 (review/DUET-HANDPLAY_0.4.32.md).

**Bots, 560 games of the eight, both sides in the thick of it:** no crash, and nothing aimed at its own side. Wins in 100: The Changed 54, The Lens 53, The Sealed 53, The Choir 52, Raiders 49, Weirborn 48, The Rusted 46, Collectors 45. That's the closest the eight have been. One game, seed 5388, went to the limit of sixty turns with over forty people on each side.
**Both sides on Master, the same deals:** The Changed 69, The Sealed 56, The Choir 51, The Rusted 49, Raiders 48, The Lens 45, Collectors 45, Weirborn 38. None is over Gandor's limit of 70.
**Collectors & The Sealed** with the new Citadel: 136 of 240.

**Whole stories, bots, in the thick of it.** First tries at chapters three to seven, 240 each:
| What the Chief learns first | Won |
|---|---|
| gates, then orders | 168 (70 in 100) |
| its own people, then orders | 169 (70) |
| its own people, then gates | 177 (73) |

So the 24 are worth about as much as the trades beside them. The form at the start changes nothing over a whole story: 53, 67 and 63 in 100 with it, 54, 68 and 60 without, for no abilities, gates and good company.
**On Story-heavy,** a careless player wins 59 in 100 later chapters with abilities and 56 without, and 72 of the first two. A careful one wins 82.

**Kept games and stories:** all 204 games kept in 0.4.22 to 0.4.31 open, and 2,469 pages of stories kept in 0.4.31 open and play to an end.

**Not checked:** Windows, the installer, the icon and sound.


## 0.4.31 (12-23, Duet): who's asking?

Built on 0.4.30, which NetRunner passed on Linux. The rules, Gandor's cards (v0.4.10) and the eight decks (v1.8) are the same; the ten pairs are v0.3. A game or a story kept in 0.4.22 to 0.4.30 opens.
Files with text a player reads that changed: HOW-TO-PLAY.md, radfall/data/story.json (the new block "form"), radfall/story.py, radfall/engine.py, radfall/explain.py, view/play.py. The rival's play changed: radfall/bots.py.
Tests: `python -m unittest discover -s tests`. Last line: Ran 491 tests, OK.

**New in the story: you say who you are.** Before the carts roll there's a form with three questions. You roll a d6 for each, or pick.
- **What did you do, before any of this?** Six answers. Each makes you 2 better at one kind of roll on the road and 1 better at another. Every d20 on the road is now about your hands, people or your wits, and the page says when that helped.
- **What's in your coat?** Six things that help once: a Key, 3 Life, a day, a second roll, a fourth card to pick from, or a free second try after a loss.
- **What do you still owe?** It does nothing at the table. It turns up once on the road and once on the last page.
- Until you sign it you can tear it up and start again. "The story so far" keeps it. A story from an older build goes on without one.
- The words are stand-ins for Shakespeare and the numbers for Gandor. All of it is in `radfall/data/story.json`, under "form".

**Mended and added:**

1. **A block can be chosen again.** While nobody else has been asked and nothing has been drawn or thrown, "Back to your last block" stands under the list, one block at a time, back to the first. One wrong press used to cost you a Warden.
2. **A Citadel that's broken says so.** The bar went on saying CITADEL STANDING after a Relic was burned. It says CITADEL BROKEN now.
3. **A Lieutenant or Warden who has died is lost for good**, and the line about The Citadel Stands no longer asks for one. The rival counts it so too. That line has room to be read to its end.
4. **A roll on the road says what helped you:** "You need 9 or more on a d20. For most people it's 11: the rest is "A name for fairness"."
5. **The Master rival guards its Relics.** A small body stands before an attacker who carries off Gear. It stays with the Master: with every rival doing it Collectors go from 38 wins in 100 to 32.
6. **The rival no longer spends a blocker to look at your hand.** It learned nothing from the look.
7. **A Purge with nothing of yours to clean asks nothing.** The only other answer helped the rival. Games kept in an older build still get the question.
8. **A Debt says that 1 comes off either way**, on the card.
9. **The list says whose Billboard** when both sides have a card of the same name.
10. **Pages of the story are in normal letters** wherever there is room. The last pages were small for no reason.
11. **A Refrain that can't take hold says so** when you play an Outpost, Gear or a Rig after the Copper Baton.
12. Malcolm Clan Banner no longer shows +1 strike on a Rig with nobody on it. It never changed a fight.
13. Gandor's lists for the ten pairs, v0.3: Collectors & The Sealed bring The Last Gate-Captain, and Raiders & Weirborn have five new cards in the main deck.

**By hand:** four whole games, all won: on turns 6, 12, 8 and 10 (review/DUET-HANDPLAY_0.4.31.md). Points 1 to 4, 6, 11 and 12 came out of them.

**Bots, 560 games of the eight:** no crash, and nothing aimed at its own side. Wins in 100: The Sealed 69, The Changed 54, The Lens 51, Raiders 49, The Choir 47, The Rusted 46, Weirborn 45, Collectors 39. In 1,120 other games of the same rules The Sealed had 63. Gandor has a weaker Icon for The Sealed in hand; it isn't in this build.
**With both sides on Master, the same deals:** The Changed 69, The Sealed 63, The Rusted 51, The Choir 50, The Lens 46, Raiders 46, Weirborn 40, Collectors 35. The Changed gain most from putting small bodies in front of big hits: without that habit they win 57 in 100 where they won 64 (196 games each).
**The pair Raiders & Weirborn** with the new list: 54 of 120.

**Kept games and stories:** all 187 games kept in 0.4.22 to 0.4.30 open, and all 10,706 stories kept in 0.4.23, 0.4.24 and 0.4.28 to 0.4.30 open and play to an end.
**Tests changed:** `test_no_standoff_reaches_the_guard` is `test_a_standoff_hardly_ever_reaches_the_guard` now, and lets one of its six games run to round 30: seed 905 does since the rival stopped spending a blocker to look. In 96 other games none did. Eight story tests go through the form to reach the first chapter.

**Not checked:** Windows, the installer, the icon and sound.


## 0.4.30 (12-23, Duet): what your Chief learns

Built on 0.4.29, which NetRunner passed on Linux. The rules, Gandor's cards (v0.4.10), the eight decks (v1.8) and the ten pairs are the same. A game or a story kept in 0.4.22 to 0.4.29 opens, and a story from 0.4.23 on gets the abilities it's owed for the chapters already won.
Files with text a player reads that changed: HOW-TO-PLAY.md, radfall/data/story.json (the new block "learn"), radfall/story.py, radfall/engine.py (two lines in the list), radfall/explain.py, view/play.py, play_text.py. The rival's play changed: radfall/bots.py.
Tests: `python -m unittest discover -s tests`. Last line: Ran 470 tests, OK.

1. **In the story you learn something from every Chief you beat.** Five trades with three abilities each, taken in order. You pick one after each chapter you win, so six by the last game.
   - **Keeping a gate:** 2 more Life, a Warden for 1 less, 3 more Life.
   - **Old-World locks:** 1 more Key, a Stockpile that opens a turn sooner, 1 more Key.
   - **Reading the road:** look at your top 2 cards before a game, a first mulligan that costs no card, 1 more card in hand.
   - **Good company:** 2 more on every d20 on the road, 2 more days, 1 more Life in the last game for every Chief who came with you.
   - **Giving orders:** a Lieutenant for 1 less, a Chief who comes back for 1 more each time and not 2, a Chief for 1 less the first time.
   - The road, the page before a game and "The story so far" say what you've learned. The words are stand-ins for Shakespeare, and the numbers are Gandor's to rule on. All of it is in story.json.
2. **The Master rival has two new habits.** It blocks a big hit with a small body when it can spare one, and somebody big stays home to block and isn't spent on a look at the deck. They stay with the Master: with every rival doing the first, The Changed go from 48 wins in 100 to 64, and with the second, Weirborn and The Sealed sit at their gates five rounds longer.
3. **The rival counts what its own sweep costs it**, before it calls an Icon or casts a card that hits everybody.
4. **It keeps a Stockpile answer for something worth it.** A Signal Jammer no longer goes on a small card.
5. **It spends somebody who is ready.** It used to spend people who were spent already.
6. **When your Citadel is Standing, everybody goes**, at the Icon if your Life is out of reach. It used to hold the line and lose.
7. **With two peoples in one deck it plays the Site it's short of.**
8. **The table says a Relic is free** when you could give it to somebody and haven't.
9. **The Citadel line says "to the other player"**: 3 damage from your Chief that gets through. A blocked blow doesn't count, and the old line read as if it did. The Help says so too.
10. **A card that searches your deck shows cost and size** beside each name, in the window and the text table.
11. The pictures of every screen (`view/play.py --shots`) take 30 seconds and not two minutes.
12. The card reader says "1 Rad", and the title on the welcome no longer touches the button beside it.

**By hand:** four whole games on Master, two won and two lost (review/DUET-HANDPLAY_0.4.30.md). Points 2 to 6, 8 to 10 and 12 came out of them.

**Bots, the eight decks:** 1,120 games, no crash. The Sealed win 63 in 100, The Lens 55, The Choir 52, The Changed 49, Weirborn 49, Raiders 46, Collectors 44, The Rusted 42, give or take 3. In 0.4.29 it was 43 to 58 over 560 games. The Citadel Stands wins 14 in 100, as before. review/SOAK_560_bots.txt is the first 560, on the seeds of 0.4.29.

**Bots, the story, 48 games of the later chapters each:** a careful player wins 56 in 100 with nothing learned, 77 with Giving orders first, 81 with Keeping a gate first and 79 with a mix. A careless one goes from 27 to between 31 and 47. Give or take 7.

**The changes to the rival, on and off over the same deals:** the small body in front of the big hit won it 120 of 224 games against 106, and 119 against 112 on other deals. The rest are even.

**Not checked:** Windows, the installer, the icon and sound.

## 0.4.29 (12-23, Duet): an Icon can be attacked

Built on 0.4.28. The cards (v0.4.10), the eight decks (v1.8) and the ten pairs are the same. One rule is new to the game, though not to the book (section 10): Gandor said yes to it on 12-23, 0229. A game or a story kept in 0.4.25 to 0.4.28 opens, and a game under way is played out without the new rule.
Files with text a player reads that changed: HOW-TO-PLAY.md, view/play.py (Help and buttons), play_text.py, radfall/engine.py, radfall/explain.py, radfall/coach.py (two tips). The rival's play changed: radfall/bots.py.
Tests: `python -m unittest discover -s tests`. Last line: Ran 446 tests, OK.

1. **You can attack an Icon.** When the other side has one in play and you Fight, the table asks who goes for it. The others go for the player, as always.
   - The defender blocks as for any attack, one blocker to an attacker.
   - An Icon has to fall in that one turn: what it takes wears off when the turn ends.
   - It strikes back at one attacker nobody blocked, and its owner says which.
   - An Icon that falls can't be called again, so its Citadel can't Stand any more. No Life, Reckoning or Rads come of a blow at an Icon.
2. **The switch** is `attack_icon` in the rules block: `{"on": true, "most": 0}`. `on` false is the game of 0.4.28. `most` is how many may go for one Icon in a turn, 0 for no limit. The card file can set both.
3. **The table counts it for you**: what it takes to bring the Icon down, whether it falls however they block, what strikes back, and what is left for the player. When they come for yours, the block lines say what it takes and how much is enough.
4. **Go back** works at that question, to your Main step. All (A) and Enter work there too, and so does the text table.
5. **The rival does it as well.** It goes for an Icon when it can bring it down however you block, and it wants it more the nearer your Citadel is to Standing. It puts people in the way of its own when that can save it. The easy-going rival doesn't go for Icons.
6. **The line that casts a Relic says who takes it**: "straight onto Quartermaster Pell", or "and you say who carries it".
7. The warning that the rival's Citadel is about to win names the Icon you can attack.
8. **The card you point at reads like a card** (Dexter, 0.4.28): few words are written larger on the parchment, with the card's own story under them.
9. When both first rolls are the same, the list says "The Choir rolled 15, and Raiders rolled 15 too. Roll again." (Dexter, 0.4.28).
10. **A card you've won stays in your deck when two peoples part** (NetRunner, 0.4.28). A card won before the join could be the one that made room for a card won since. Now no won card makes room for another.

**By hand:** one whole game, won on turn 10, and two Citadels taken over from bots at the turn that decides (review/DUET-HANDPLAY_0.4.29.md). Point 6 and one wrong line on the table came out of them.

**Bots:** 560 games of the eight, on the seeds of 0.4.28. The Citadel Stands won 80 of them, 14 in 100, and 98 with the switch off, 18 in 100. Every deck wins between 43 and 58 in 100: The Sealed 58, The Lens 57, Weirborn 53, The Choir 52, Collectors 46, The Changed 46, Raiders 45, The Rusted 43. With the switch off that is 43 to 60. The first count with it on gave 94 Stands: the rival had only gone for an Icon when it was cheap, and it counted an Icon as a blocker for itself. No crash, and nothing met that isn't built.

The story, 48 games each: a careful player wins 34 of the first two chapters and 27 of the later ones, a careless one 21 and 13. That's as it was.

**Not checked:** Windows, the installer, the icon and sound.

## 0.4.28 (12-23, Duet): one deck, two peoples

Built on 0.4.27, which NetRunner passed on Linux. The rules, Gandor's cards (v0.4.10), the eight decks (v1.8) and the ten pairs are the same. A game or a story kept in 0.4.25, 0.4.26 or 0.4.27 opens.
Files with text a player reads that changed: HOW-TO-PLAY.md, radfall/story.py (four new pieces of text, stand-ins for Shakespeare), radfall/data/story.json (one line), radfall/engine.py (one new line in the list), view/play.py. The rival's play changed: radfall/bots.py, for the easy-going rival alone.
Tests: `python -m unittest discover -s tests`. Last line: Ran 427 tests, OK.

1. **In the story, a Chief who comes along can put your two peoples in one deck.** On the road there's a new choice, "Choose whose deck you play". It takes no time, you can change it any evening, and the cards you've won come with you. It works where a pair of factions has cards: any two of Weirborn, Raiders, Collectors, The Changed and The Sealed.
2. **Each chapter stands in its own country.** Every Chief has a painted place behind the page, and a game ends in the winner's.
3. **A pair's Chief shows both people**, side by side, when both have a painting. Today that's Wenna & Garrick.
4. **The first two Chiefs stop taking it easy on turn ten**, except on Story-heavy, where they never do. The table says so: "Collectors take you seriously from now on." By hand, Collectors sat at home behind fourteen people for five turns.
5. **The easy-going rival leaves the Rooted alone**, as the planning one has since 0.4.26. It opened a Stun Baton on Wenna.
6. **"Pick one for your deck" says what the words on each card mean.** So does the card that goes in.
7. **The card you point at fills its reader.** With room under the notes there's its picture, and a card with no rules on it has its story on the parchment.
8. **Enter works before the first card**, at "roll them again?" and "keep them?". The first press lights an answer and the second takes it. The first question no longer reads your seven cards out beside the seven cards.
9. "Your first game" has one new deal of four, since the easy-going rival plays a little differently.

**By hand:** four chapters of the story, all won (review/DUET-HANDPLAY_0.4.28.md): turn 8 as The Rusted, turn 7 as Weirborn, and turns 11 and 9 with Weirborn and Raiders in one deck. Points 3 to 8 came out of them. Then two players at one screen, a card taken back, and a game picked up again, with the movement on: nothing hidden showed, and nothing moved that shouldn't.

**Bots:** 560 games of the eight, on the seeds of 0.4.27, the same line for line. The first two chapters, 96 games each way: a careful player wins 65 with point 4 and 73 without, a careless one 44 and 51. Later chapters, 90 games each: 45 won with your own people's deck and 42 with two peoples in one.

**Not checked:** Windows, the installer, the icon and sound.

## 0.4.27 (12-23, Duet): a painted table that moves

Built on 0.4.26. The eight decks (v1.8) and the ten pairs are the same. Cards: Gandor's v0.4.10 (3b6a6766), which has the toll of Ma Malcolm & Brigg on the card itself, so the overlay is out. No rule changed. A game or a story kept in 0.4.25 or 0.4.26 opens.
Files with text a player reads that changed: HOW-TO-PLAY.md, view/play.py (Help), play_text.py, radfall/engine.py and lines.py (one new line in the list). New: view/dress.py, art/table (17 pictures). The rival's play changed: radfall/bots.py.
Tests: `python -m unittest discover -s tests`. Last line: Ran 412 tests, OK.

1. **Every screen is painted.** Cards wear their faction's iron frame and lie on parchment with dark ink. Your people are cardboard standees on black glass, whose light turns as the acts go by. Buttons are steel. The welcome, the story, the end page and the handover have a place behind them. It's all the studio's own art: Crystal's and Dexter's frames, backs and paintings, and three pieces of RADFALL 3D. art/PICTURES.md says which is which. A missing picture leaves a plain box, and the game plays on.
2. **The table moves.** People slide on, Rigs roll in, attackers step forward and strike, the hurt shake, the fallen tip over, and Life and Rads float off as numbers. The game never waits for it. **M** stops it.
3. **The rival's hand is a row of card backs**, one for each card, and nothing else about them.
4. **The three rolled Stockpile cards are turned over in front of you** before you say if you'll roll again.
5. **A plain Site wears the colour of what it makes** and says so: "makes Water".
6. **All, or the A key, sends everybody.** Again is nobody. In the text table it's `a`.
7. **The list says why nobody could block:** "it is Aloft, so only a Spotter or somebody Aloft can."
8. **The rival counts its own toll before it attacks**, so whoever keeps the toll stays home when the toll is worth more than the blow. It wins as often as before: 58 of 96 with it, 57 without, on the same deals.
9. For whoever tests: tools/contrast.py now looks at 24 points behind every word, not one. The lowest is 4.6 to 1. The pictures of every screen lie beside the zip in two zips of their own, since the paint made them too big to travel inside it.

**By hand:** three games, none won: lost to Raiders on turn 7, lost on Master to The Choir on turn 11, whose Citadel stood with 1 guard left on its Icon, and given up to The Rusted on turn 7 (review/DUET-HANDPLAY_0.4.27.md). Points 6 and 7 came out of them.

**Bots:** 560 games of the eight, on the seeds of 0.4.26, and the wins are the same to the game: The Sealed 60 in 100, The Choir 56, The Lens 55, Weirborn 50, The Changed 46, Raiders 45, The Rusted 45, Collectors 43. Point 8 looks only at a toll that holds while its keeper is ready, and none of the eight decks has one. No crash, and nothing met that isn't built.

480 games of the pairs, 48 each, on new seeds: Raiders & The Changed 66 in 100, Raiders & The Sealed 62, The Sealed & Weirborn 62, Collectors & Raiders 52, The Changed & Weirborn 52, Collectors & The Changed 43, The Changed & The Sealed 43, Collectors & The Sealed 39, Raiders & Weirborn 37, Collectors & Weirborn 33. 48 games a pair can be 14 off either way. The lists are the ones of 0.4.25; they are Gandor's to count.

## 0.4.26 (12-23, Duet): your first game

Built on 0.4.25, which NetRunner passed on Linux. The eight decks (v1.8), the ten pairs and Gandor's card file v0.4.9 are the same, with one card's words changed by Gandor's ruling of 12-23 00:19 (point 6). A game or a story kept in 0.4.25 opens, and is played out by the ways it was begun with.
Files with text a player reads that changed: HOW-TO-PLAY.md, view/play.py (the welcome, the table, the end page), play_text.py, radfall/explain.py. New: radfall/coach.py (all the tips), radfall/data/overlays/toll-while-ready_GAN_1223-0019.json. The rival's play changed: radfall/bots.py.
Tests: `python -m unittest discover -s tests`. Last line: Ran 398 tests, OK.

1. **"New here? Your first game"** on the welcome, and 4 in the text table. One press deals Weirborn against an easy Raiders, and a short tip comes the first time each thing does: your first hand, a Site, your Chief, a fight, a block, the Stockpile, Rads. About 30 tips, each once, with the names and numbers on your table. "No more tips" stops them. They're kept with the game. Four deals, each won by a careful bot and by a careless one (tools/first_game.py).
2. **The table says what your Citadel still wants** to stand, from the time four things or fewer are missing.
3. **A card they stopped is said in red** where you look next, not only in the log.
4. **On Master the rival saves up to cancel your cards.** With a card in hand that cancels, it keeps the Sites for it. Tried at every table it took The Sealed from 60 wins in 100 to 65, so it's on Master alone. The welcome says so.
5. **The rival no longer spends cards on somebody Rooted**, who can't be moved: 167 times in 160 games against Weirborn before.
6. **Ma Malcolm & Brigg's toll holds only while she is ready** (Gandor): the road or the gate, each turn.
7. **A Site that gives a Rad never pays with it while another can pay** (Gandor), and **the warning counts the Rad of the Site that has to**. It keeps quiet when a card in play stops Rads from ending you (both found by NetRunner).
8. **A pair deck that won't load is left out alone**, not with every deck after it (NetRunner).
9. Small: Fight pressed and the game left there, "Go back" is still offered. Eleven Citadel cards fit on the end page. "Your Main step" stays on one line for a long name. "1 Rad", not "1 Rads".

**By hand:** two games, both won: the first game on turn 11 with The Citadel Stands, and Thatch & the Bloom against The Sealed on Master on turn 19, after standing at 1 Life (review/DUET-HANDPLAY_0.4.26.md). Points 2, 3, 5 and 9 came out of them. Points 6, 7 and 8 are tested and not played by hand.

**Bots:** 560 games of the eight: The Sealed 60 in 100, The Choir 56, The Lens 55, Weirborn 50, The Changed 46, Raiders 45, The Rusted 45, Collectors 43. No crash, and nothing met that isn't built.

480 games of the pairs, 48 each, on seeds of their own: Raiders & The Sealed 66 in 100, The Sealed & Weirborn 58, Collectors & The Changed 56, Raiders & The Changed 56, Collectors & Weirborn 52, The Changed & The Sealed 50, Raiders & Weirborn 41, The Changed & Weirborn 41, Collectors & Raiders 37, Collectors & The Sealed 29. 48 games a pair can be 14 off either way. The lists are the ones of 0.4.25; Gandor takes them from here.

## 0.4.25 (12-23, Duet): two factions together

Built on 0.4.24. The rules, the cards (Gandor's v0.4.9) and the eight decks (v1.8) are the same. A game or a story kept in 0.4.24 opens.
Files with text a player reads that changed: HOW-TO-PLAY.md, view/play.py (the welcome, the deck builder, Help and ten one-line blurbs), radfall/explain.py. New: radfall/data/pairs/pairs_ten_DUET_v0.1.json. The rival's play changed: radfall/bots.py.
Tests: `python -m unittest discover -s tests`. Last line: Ran 373 tests, OK.

1. **Two together.** The rules let two factions share a deck, thirty pair cards were made for it, and no screen offered it. On the welcome, "Two together" now shows the ten pairs that have cards: Wenna & Garrick, Thatch & the Bloom, Kettle & Harrow and the rest. You can play one, or against one. The story stays with one faction.
2. **The deck builder makes pairs.** Pick a faction, then who it's with. Both factions' cards and the pair's own are in the list, with a two-colour edge.
3. **You choose your two Stockpile cards** in the deck builder. They were always the starter's.
4. **Overload says what each X would do**: who falls, both Lives, your Rads, and whether it ends the game. You can take the card back until you've named X, and its price reads "X + 2 Heat".
5. **A card whose own Rads would lose you the game asks first**, and the line before the end of a turn no longer advises it.
6. **A shut Stockpile looks shut**, and the log says it when your Chief falls. **The list for an attack names what can hit an attacker before blocks**, and whether that and a block would drop one of yours.
7. **Seven places where the help page and the game said different things** (Tally) are mended in the help page, F1 and two card notes.
8. **The rival weighs what a card says**: drawing four is worth more than drawing one, and a Rad costs it more the closer it is to 10. It wins as often as before: 111 of 224 against the 0.4.24 rival, and 102 to 102 over 210 random decks.
9. The welcome holds any number of your own decks: three rows, then pages.
10. For the bench: tools/any_deck_soak.py plays random legal decks, half of them pairs, so that cards no ready-made deck holds are played too. tools/make_pairs.py makes the ten lists.

**By hand:** two games, both lost: a pair of my own against Raiders & The Changed on turn 12, and Raiders & Weirborn against The Lens on turn 9 (review/DUET-HANDPLAY_0.4.25.md). Points 4, 5, 6 and 9 came out of it.

**The ten pairs are for Gandor to rule on.** They are put together by a rule from Gandor's own eight decks and the pair cards. Each pair was first put together by rule, and won between 28 and 90 games in 100. Of twelve lists for each I took the one nearest to half. Counted again on new seeds, each pair against each of the eight, 48 games a pair:

| Pair | Wins in 48 | In 100 |
|---|---|---|
| Raiders & The Sealed | 39 | 81 |
| The Sealed & Weirborn | 34 | 70 |
| The Changed & Weirborn | 28 | 58 |
| Raiders & The Changed | 27 | 56 |
| Raiders & Weirborn | 25 | 52 |
| Collectors & The Changed | 23 | 47 |
| Collectors & Raiders | 20 | 41 |
| Collectors & The Sealed | 18 | 37 |
| The Changed & The Sealed | 18 | 37 |
| Collectors & Weirborn | 17 | 35 |

48 games can be 14 off either way. With the games from the choosing added, Raiders & The Sealed stands at 74 in 100 and The Sealed & Weirborn at 66. No list I tried brought Raiders & The Sealed under 68: a 4/4 Chief for 4 that goes to work the turn it comes, and charges whoever attacks. That's a card, so it's Gandor's.

560 bot games of the eight decks, every pairing in turn, on the frozen copy: no crash and nothing met that isn't built.

| Deck | Wins in 140 | In 100 |
|---|---|---|
| The Sealed | 84 | 60 |
| The Choir | 79 | 56 |
| The Lens | 76 | 54 |
| Weirborn | 71 | 51 |
| The Changed | 64 | 46 |
| Raiders | 64 | 46 |
| The Rusted | 62 | 44 |
| Collectors | 60 | 43 |

Ended by: Last One Standing 437, The Citadel Stands 95, Glow Out 22, The Reckoning 6. Shortest 5 rounds, middle 9, longest 22. Whoever went first won 52 in 100. 

200 more with random legal decks, half of them pairs: no fault, and 502 of the 520 cards were played at least once. The other 18 (Paperwork Delay, Green Rot and Water Run among them) are next on my list.

Not checked: Windows, the installer, the icon and sound; a pair by hand on the lists as they ended up; the ten one-line blurbs, which are mine and Shakespeare hasn't read.

## 0.4.24 (12-22, Duet): a rival that comes out, and a table that warns you

Built on 0.4.23, which NetRunner passed (21:11). The rules are the same. The cards are Gandor's v0.4.9 (c08b47db) and the decks v1.8 (02c32080): four names, no number. A game or a story kept in 0.4.23 opens.
Files with text a player reads that changed: the card file, the decks, radfall/data/story.json (Shakespeare's mended line), radfall/explain.py, view/play.py, HOW-TO-PLAY.md. The rival's play changed: radfall/bots.py, and one list in radfall/engine.py for it.
Tests: `python -m unittest discover -s tests`. Last line: Ran 358 tests, OK.

1. **No child is on a card that fights** (Oracle's rule; names by Gandor, 21:08). Lantern Kid is Lantern Carrier, Loan Shark Kid is Loan Shark's Clerk, Signal Kid is Roof Listener, Glow-Touched Kid is Glow-Touched Drifter.
2. **A rival that a slow drain is beating comes out and fights.** It used to stay behind its wall until it was dead.
3. **The end in sight is said where you choose.** When your rival's Citadel will win the game, the list says when, and what would stop it. The same for your own, and for one more hit from a Chief.
4. **What a card costs today is on the card in your hand** ("+2 now").
5. **Before the turn ends, once:** you can still play a Site, or you have cast nothing and could. A second press ends it.
6. The line for a block says when your Chief would fall and shut your Stockpile.
7. **At 8 Rads the rival plays on.** It held back every card, even those that give no Rads. It also counts the Rads its Sites charge, and wants its Lead Cellar when the Rads are high.
8. The rival keeps its Signal Jammer while your Stockpile holds something bigger that you can pay for.
9. **The keyboard's light stays on the answers** (NetRunner, 21:11: a flaky test). Under a question that shows a card to read, Down went on to Help. That was the game, not the test. The test's deal is fixed too.
10. **The installer deletes nothing** (Doc, 20:50). Its one `del` was of its own note, python.pick, which it now writes over.

**By hand:** chapters 3, 4, 5 and 6 of the story, and the other two endings (review/DUET-HANDPLAY_0.4.24.md). Points 3 to 8 came out of it.

1,680 bot games, every pairing in turn, on the frozen copy: no crash and nothing met that isn't built.

| Deck | Wins in 420 | In 100 |
|---|---|---|
| The Sealed | 253 | 60 |
| The Choir | 234 | 56 |
| The Lens | 222 | 53 |
| Raiders | 213 | 51 |
| Weirborn | 210 | 50 |
| The Rusted | 186 | 44 |
| The Changed | 185 | 44 |
| Collectors | 177 | 42 |

Ended by: Last One Standing 1,304, The Citadel Stands 291, Glow Out 67, The Reckoning 17, Starved 1. Shortest 5 rounds, middle 9, longest 25. Whoever went first won 49 in 100.

Not checked: Windows, the installer, the icon and sound; a story begun in 0.4.23 played to its end here.

## 0.4.23 (12-22, Duet): the story, and a table you can play without a mouse

Built on 0.4.22, which passed on Windows (PC-Ops, 20:05). The rules, the cards, the decks and the rival's play in a single game are the same, so the counts of 0.4.20 stand. A game kept in 0.4.22 opens.
Files with text a player reads that changed: radfall/data/story.json (new, all of it), radfall/story.py (new), radfall/engine.py (one line), view/play.py, play_text.py, HOW-TO-PLAY.md, README.md, Install-Game.cmd (no new words).
Tests: `python -m unittest discover -s tests`. Last line: Ran 342 tests, OK.

1. **The story: "The Count".** The rules have promised a wasteland campaign with a Chief for each chapter, and the game never had one. A voice on the radio counts days backwards, and seven Chiefs stand between you and it.
   - Your own Citadel, seven chapters in three acts, seven side stories, six jobs, three endings, and a last page that says what became of everybody.
   - How you walk in, whom you ask along and what you take change the next games. A deck grows by a card for each win.
   - Losing costs a day, going round costs two. It starts at 27 days.
   - Kept after every page, beside a single game. In the window, and on the text table (`s`, or `--story`).
   - **Every word and number is in radfall/data/story.json.** The words are mine for Shakespeare to pass, the numbers are mine for Gandor to rule.
2. **Every screen works from the keyboard** (Oracle's ruling, 19:53, after PC-Ops found that the welcome takes no keys). The arrows move a green light, Enter or Space takes it, 1 to 9 take a line by its number, Tab goes round every button, Esc goes back. It goes past the first turn: a whole game can be played so.
3. **Three paintings moved to the cards they show** (Dexter, 18:24), and the pictures held in memory have a limit (NetRunner, 19:18).
4. **Survivors without a painting differ from each other.**
5. Enter no longer lets your own card go at a Toll or a ransom.
6. A lent Refrain says so when the card you cast has nothing to repeat, and the button knows which cards it would work on.
7. The page between two players shows the Chief whose turn it is.
8. **The installer looks for its two shortcuts before it answers.** This game never had the line that made Rift's installer say it failed (PC-Ops, 20:11). It had the opposite fault: a shortcut that could not be saved would still have read as done.

**By hand:** chapters 1, 2 and 7 and one ending (review/DUET-HANDPLAY_0.4.23.md). Chapters 3 to 6 were played by bots.
Not checked: Windows, the installer, the icon and sound; chapters 3 to 6 by hand; the other two endings by hand.

## 0.4.22 (12-22, Duet): pictures on the cards

Built on 0.4.21. The rules, the decks and the rival are the same, so the counts of 0.4.20 stand. The cards are Gandor's v0.4.8 (7d962b6f): eight texts, no number. A game kept in 0.4.21 won't open, because the card file changed, and the welcome says so.
Files with text a player reads that changed: the card file, radfall/explain.py (one line), view/play.py. New: view/pictures.py, art/.
Tests: `python -m unittest discover -s tests`. Last line: Ran 311 tests, OK.

1. **Every card has a picture** (PC-Ops, on Windows: "cards show as text with no pictures"). 41 have their painting from Drops/Art/RADFALL/cardgame. The other 479 get a stand-in the game draws: the faction's sign after Dexter's brief (GEM-347), and the shape of what the card is.
   - In the hand it stands on the card. Pointing at a card shows it large, at the bottom right. On the table and in the Citadel it is a dark hint behind the words. The deck builder shows it on the card you point at.
   - The welcome shows each Citadel's Chief, and the end page shows the Chief who won.
   - A new painting goes in by its file name alone. The list for Crystal is art/PICTURES.md.
2. **The newest lines of the log stay in sight** above the picture, and the rival's turn has the whole log.
3. Twelve cards that spend a survivor say in their notes: "Spending an attacker takes it out of the fight."
4. **The Help wraps its lines** (Gandor, 17:25: one ran over on another PC's letters).
5. Card file v0.4.8; the no-spells overlay is out. What every card shows is the same as in 0.4.21.
6. The second line of each choice on the welcome is larger (NetRunner, 18:01).
7. The Sealed are back in the SCREENS pictures: "Green Vault" stays (Paralegal, 14:00).

**By hand:** one whole game, lost on turn 9 at exactly 0 Life (review/DUET-HANDPLAY_0.4.22.md). Points 2 and 3 came out of it.
Every word over a picture keeps at least 4.5 to 1 against the lightest spot behind it, on all 520 cards.
Not checked: Windows, the installer, the icon and sound; two people at one screen.

## 0.4.21 (12-22, Duet): a card taken back in a fight stays in the fight, and words you can read

Built on 0.4.20. Mends what NetRunner sent back (16:54) and what PC-Ops saw on Windows. The rules, the cards, the decks and the rival are those of 0.4.20, so its counts stand. A game kept in 0.4.20 opens.
Files with text a player reads that changed: radfall/cards.py, radfall/engine.py (one line), radfall/explain.py, view/play.py, play_text.py, HOW-TO-PLAY.md, README.md.
Tests: `python -m unittest discover -s tests`. Last line: Ran 299 tests, OK.

1. **A card taken back in a fight goes back to the question it was played from** (NetRunner's patch, tried by hand by Dexter and by me). In 0.4.20 it went back to the Main step, with every block seen.
2. **"Take the card back" is a button of its own under the list.** Among many targets it slid out of sight.
3. **The window opens as large as the screen has room for, and everything is drawn at that size.** On a 1920x1080 screen it is 1724x970, a third larger than before. A window made larger used to be the small picture blown up; now the words are drawn sharp at any size, and on Windows the game asks for the screen's real pixels. Nothing moved on the table.
4. **Raiders go first.** The six factions that are many people take the plain verb everywhere: "Raiders draw 1 and take a Debt counter". The Lens and The Choir are one body and keep theirs.
5. "Your game is kept. The welcome has a Go on button for it."
6. **Play-RadfallCards-Text.cmd asks for Python 3.13 first,** like the other two launchers (GEM-717). So does the window launcher when it falls back to the text table.
7. The Help says "Opening a Stockpile card is not casting it." (Gandor, 16:55)
8. "Dig 1: look at your top card and bury it if you don't want it."

Settled by Gandor (16:55), and already so in the game: a Plan names its target when it is played, and a Refrain's second run picks its own.
**By hand:** one whole game on Master, lost on turn 8, and five turns of a second (review/DUET-HANDPLAY_0.4.21.md).
Next, in 0.4.22: the painted pictures on the cards.
Not checked: Windows (the larger window and the real pixels above all), the installer, the icon and sound; two people at one screen.

## 0.4.20 (12-22, Duet): a slip can be taken back, you say who works a Rig, and seven new names

Built on 0.4.19 and on GEM-713's list, with Dexter's radfall-cards_take-it-back_DEX.patch (15:10) and Shakespeare's radfall_no-spells_SHK.patch (14:45). Cards: v0.4.7 (40f77445). Decks: decks_eight_GAN_v1.7.json (72fdf63c). Gandor's two overlay files of 0.4.19 are out, because the card file says it all itself now. One small new one, no-spells_SHK_1445.json, holds what eight cards print until the next card file does.
Files with text a player reads that changed: the card file, radfall/data/overlays/no-spells_SHK_1445.json (new), radfall/engine.py, radfall/lines.py, radfall/explain.py, view/play.py, HOW-TO-PLAY.md, README.md.
Tests: `python -m unittest discover -s tests`. Last line: Ran 293 tests, OK.

**Names and words**
1. **Seven new names** (Gandor, with Shakespeare's yes): Dial-Reader, Tin Dial Charm, Dredge Works, Crane-Strut Walker, Terrace Vines, New Name on the Awning, Green Vault Stair with its own new line.
2. **Nothing in the wasteland is a spell** (Shakespeare). Eight cards and two lines in the window say "card". The engine reads the same as before.

**At the table (Dexter's hand games, and mine)**
3. **A slip can be taken back,** as long as nothing has happened: no die, no card seen, nobody asked. "Take the card back" stands under a card's first target, and "Go back" beside "Send them".
4. **You say who works a Rig.** The list still offers its own pick with one click. Under it stands "choose who", whenever somebody else could do it. Whoever turns out not to be needed stays free.
5. A Rig's own pick, of two as strong, is the one with less guard.
6. "An answer can't be answered", and "From your Ground it comes in ready", stand where you would look for them.
7. **Scrounge that finds nothing shows you what you looked at,** and the log says so. Salvage Diver used to come in without a word.
8. "Grit in the Gears: who is spent?"

**The rival**
9. **It no longer bets the game on your losses.** Before it sends a crowd it also asks what comes back if you keep everybody. By hand, The Choir sent twelve at 15 Life, counted on three of mine to die, and lost. Against the rival without this mend it wins 288 of 560 games, so it is no weaker for it.
10. It leaves Rust on an Outpost whose work is done (Old Billboard).
- GEM-713's items 6 and 7 (a losing rival sends everybody, a Rig after the fight) have been in since 0.4.18.

**560 bot games on this build,** sharp rival in both seats (seeds 1000 up, 140 games a deck), and 1,120 more:

| Deck | 0.4.19 | 0.4.20 | 1,120 more (seeds 70000 up) |
|---|---|---|---|
| The Sealed | 60 | 60 | 60 |
| The Choir | 54 | 59 | 49 |
| The Lens | 54 | 53 | 52 |
| Weirborn | 51 | 49 | 54 |
| The Changed | 47 | 47 | 45 |
| The Rusted | 49 | 46 | 46 |
| Collectors | 44 | 44 | 48 |
| Raiders | 42 | 41 | 48 |

Whoever goes first wins 53 in 100. Longest game 30 rounds, where 0.4.19's was 25. The Sealed sit at the edge of 40 to 60, for Gandor to watch.

**By hand:** one whole game on Master, won on turn 11 with 3 Life left (review/DUET-HANDPLAY_0.4.20.md). Points 7, 8 and 9 came out of it, so they have been tested and not played.

A game kept in 0.4.19 won't open: names, decks and the questions changed, and the welcome says so.
Waiting for Gandor: whether the second run of Feedback and Delayed Dispatch picks a new target (NetRunner, 15:13; it does today), and whether Ilse, The Relay Mast and Anthem of the Mast should say that a Stockpile card doesn't count.
Not checked: Windows, the installer, the icon and sound; two people at one screen.

## 0.4.19 (12-22, Duet): a target is named first, Gear that takes a Rad off, and The Choir's right deck

Built on 0.4.18 and on GEM-708's list, which Oracle (13:24) and Gandor (13:54) closed. The card file is 0.4.18's (v0.4.6, 0cf00778); two small overlay files carry Gandor's new words until the next card file does. Decks: decks_eight_GAN_v1.6.json (faf327c0).
Files with text a player reads that changed: radfall/data/overlays/rads-gear_GAN_1246.json and copper-baton_GAN_1354.json (new), radfall/engine.py, radfall/lines.py, radfall/explain.py, HOW-TO-PLAY.md, README.md.
Tests: `python -m unittest discover -s tests`. Last line: Ran 277 tests, OK.

**Gandor's rulings**
1. **A target is named when the card is played, before the other side answers** (13:32). The question says it: "The Lens casts Halt on Bramwel. Answer it?" If the target has gone by the time the card works, it finds nothing and nobody else is chosen. A cancelled card has done nothing at all.
- It holds for Tactics, as ruled, and I built it for Plans too, because they can be answered the same way. One word in the engine (NAME_FIRST) turns Plans off again.
2. **Nell's Copper Baton doesn't lend its Refrain to a card opened from the Stockpile,** and the card says so. What was lent waits for the next card from your hand.
- Built as Gandor wrote it, so it holds for every lent Refrain: Ilse, The Relay Mast and Anthem of the Mast too. Their cards don't say it yet; HOW-TO-PLAY does.
3. **Filter Mask, Lead Apron, Fused Glass Plate and Rad-Suit** say and do the same thing: "While this is worn, each time you would get Rads, you get 1 less." Two worn at once take off 2 (12:46). Rads you choose to get as a price are paid whole (13:32).
4. **The Choir's starter:** two Copper-Bell Choirs in place of two Hand-Crank Radios (12:29).

**The rival**
- It counts your parked Rigs when it works out what can come back at it. By hand, The Sealed sent all eleven at 30 Life, left nobody home, and lost to them. Against the rival without this mend it wins 921 of 1,840 games, so it is no stronger, only less foolish.
- It clears your blockers only for a fight it means to go to. It could open Riot Foam after its own fight, for nothing. In 2,240 games it still opened it 7 times in 148 and then stayed home, because a Toll or a card changed its mind in between; it was 9 in 140.
- It counts your Rad Gear when it adds up what its hits would give you.

**At the table**
- "Anything first? A Rig can block only if it goes to work now." It says so whenever you have one that could.
- On your own turn a Rig is worked by whoever can't attack anyway. It could take a ready survivor and leave a Road-weary one idle.
- The reader counts your Rad Gear on a card with Glow in your hand: "You would get 1 Rad from it now: Fused Glass Plate."
- HOW-TO-PLAY says that each of your three officers can take one Relic for free.
- "Rads build up in you. At ten you are out." The word "poison" has left the Help and the window (Gandor, 14:13).

**560 bot games on this build,** sharp rival in both seats (seeds 1000 up, 140 games a deck), and 1,120 more:

| Deck | 0.4.18 | 0.4.19 | 1,120 more (seeds 70000 up) |
|---|---|---|---|
| The Sealed | 60 | 60 | 58 |
| The Choir | 53 | 54 | 47 |
| The Lens | 52 | 54 | 58 |
| Weirborn | 50 | 51 | 56 |
| The Rusted | 47 | 49 | 47 |
| The Changed | 47 | 47 | 42 |
| Collectors | 46 | 44 | 45 |
| Raiders | 44 | 42 | 48 |

Whoever goes first wins 51 in 100. Longest game 25 rounds. Gandor's own count of the build before the rulings: 44 to 58.

**By hand:** four whole games on Master, three won and one lost, one of them in The Last Push (review/DUET-HANDPLAY_0.4.19.md). Two of them on the finished code.

A game kept in 0.4.18 won't open: the decks and five cards changed, and the welcome says so.
For the next list: the rival scrubs Rust off an Outpost whose work is done (Old Billboard). Gandor's card file v0.4.7 with seven new names goes into 0.4.20 (GEM-713); Green Vault Hatch is held until then (Paralegal, 14:00).
Not checked: Windows, the installer, the icon and sound; two people at one screen; the other rulings' words on Ilse and Anthem of the Mast.

## 0.4.18 (12-22, Duet): a rival that knows when it has won, and when it has nothing left to lose

Built on 0.4.17 and on GEM-698's list, with NetRunner's review (10:11), Dexter's hand game and toll_notes_DEX.patch (10:22) and Gandor's card file v0.4.6 (0cf00778). Rules and decks are the files of 0.4.17.
Files with text a player reads that changed: the card file, radfall/engine.py, radfall/explain.py, radfall/own_words.py, view/play.py, HOW-TO-PLAY.md, README.md. The print sheet is made again from the new file; it still held 0.4.14's words.
Tests: `python -m unittest discover -s tests`. Last line: Ran 252 tests, OK.

1. **A rival that loses for sure by staying home sends everybody.** For sure means: however it blocks, counting a body it could still cast, a Rig it could work, each answer it can pay for, your gate tax and The Last Push. On every difficulty. It seldom saves the rival (of 154 such fights in 560 games it won 19, against 20 when it stayed home, counted on the old cards), but it no longer sits and waits for the end.
2. **A Rig is not offered after your last fight** when all it would do is spend a blocker. It still is when something you can pay for counts, copies, strengthens or gives up a survivor (Green Sky Night, Cloning Vat, Rootfolk Grafter, Salvage Yard) or brings another fight (The Long Haul). A click on the Rig says why not.
3. **Enter presses "Deal the cards"** on the welcome when it is lit. NetRunner's find: Enter also takes the quiet answer after blocks ("Nothing (Enter)"), and wherever else a question can be let go by. The button says so. It never answers on a block, where letting it by can end your game.
4. **Card file v0.4.6.** Fuel Depot and Lead-Lined Coffin's words, The Last Push written in the file's own rules, and **six cards moved** because the better rival made Raiders win 60 to 66 in 100 (Gandor, 11:28):

| Card | Was | Is |
|---|---|---|
| Garrick Salt, Old Drover | 2 + 2 Fuel | 3 + 2 Fuel |
| Ma Malcolm, Clan Mother | 3 + 1 Fuel | 4 + 1 Fuel |
| Copper-Bell Ringer | 1/3 | 2/3 |
| Signal Kid | 1/1 | 1/2 |
| Wire Splicer | 1/2 | 1/3 |
| Choir Novice | 2/3 | 2/4 |

The Raiders starter's Citadel weighs 31 now (the cap is 32).

5. **Dexter's toll notes:** the reader says who is ready to ask a Toll for the card you point at, and whether you could pay. Haul says where the Gear comes from: "from another survivor you control" (Gandor).

**The stretch: a rival that can win this turn does.** This was the big one.
- It planned its fights without the strike attackers add to one another: Garrick's +1 for everybody, the Sunset Wagon Train, Glass-Fever Riders, the clan banner, the lone-rider tower. In 560 games there were 427 turns on which the ready crew won whatever blocked, and it let 69 go by. Now it lets 15 of 378 go by (old cards too), and in nearly all of the ones I looked at everybody was sent and a card on the other side stopped it.
- It fights before it spends anything when the turn is won. It used to send a scout to Dig first, and lose the win by one strike.
- It counted a fight as won when only a careless defender would lose it. It works out the best blocks now. Against the rival without this mend: 581 of 1,120 games.
- Story-heavy still plans the simple way, on purpose.

Mended on the way:
- The same "Anything first?" twice in a row when you have nobody who can block (Dexter).
- A line of three rows in the list is shown whole ("You may put it on the bottom", NetRunner). A long name is not covered while its card blocks (Dexter).
- The rival doesn't spend a Stockpile shot on a 1/1 any more (Dexter). A 2/3 or better is worth the Key.
- "makes 0 Shards" says "already holds 6 Shards".
- Miri's Scale Knife said twice what it destroyed.

**560 bot games on this build,** sharp rival in both seats (seeds 1000 up, 140 games a deck), beside 0.4.17 and beside this rival on the cards as they were:

| Deck | 0.4.17 | 0.4.18's rival, old cards | 0.4.18 |
|---|---|---|---|
| The Sealed | 62 | 57 | 60 |
| The Choir | 55 | 51 | 53 |
| The Lens | 56 | 51 | 52 |
| Weirborn | 48 | 46 | 50 |
| The Changed | 47 | 44 | 47 |
| The Rusted | 44 | 44 | 47 |
| Collectors | 48 | 46 | 46 |
| Raiders | 39 | 60 | 44 |

Wins in 100. How they ended: Last One Standing 425 (0.4.17: 416), The Citadel Stands 98 (110), Glow Out 29 (30), The Reckoning 7 (4), Starved 1 (0). Rounds: shortest 5, middle 9, longest 23. Whoever went first won 291 of 560 (52 in 100). No shot, Jam or blow at its own side.
Two larger counts of 1,120 games: Raiders 49 and 48, The Sealed 61 and 53, The Choir 42 and 51. A deck's number moves a few either way by luck. Gandor looks at The Choir again for 0.4.19.

A game kept in 0.4.17 won't open: the card file changed, and the welcome says so.
Haul with a loose Gear is ruled: loose Gear stays where it lies, as the game has it. Not in, and waiting for a ruling: naming a Tactic's target before the other side answers it (Dexter). For the next list, after a count: Gear that says "can't get Rads" takes 1 off each time (Gandor). Not in, for the next list: the rival uses Hand-Crank Radio with nothing left to cast. SCREENS and review show no Sealed table, because their Chief's name waits for a ruling; the game itself is unchanged there.
Not checked: a whole game by hand on the six moved cards (my three were on the old numbers), Windows, the installer, the icon, sound, two people at one screen.

## 0.4.17 (12-22, Duet): every line on every card works, and no game can sit still for ever

Built on 0.4.16 and on GEM-691's list, with The Last Push (Gandor's ruling, Oracle's yes at 09:15) and Shakespeare's words for it. Rules, cards and decks are the files of 0.4.16, unchanged: RADFALL_card-game_rules_GAN_v0.4.5.md, RADFALL_cards_core_v0.4.4_GAN.json, decks_eight_GAN_v1.5.json.
Files with text a player reads that changed: radfall/lines.py (new), radfall/engine.py, radfall/cards.py, radfall/explain.py, view/play.py, play_text.py, HOW-TO-PLAY.md, README.md, UNSUPPORTED.md.
Tests: `python -m unittest discover -s tests`. Last line: Ran 221 tests, OK. Nothing is expected to fail any more.

1. **The 76 card lines. All of them are in, none is left.** The starters' thirteen came first, in Gandor's order. `UNSUPPORTED.md` is empty and writes itself from the card file.
- **The Last Gate-Captain** locks away every survivor of theirs with 2 strike or less. They come back to their owner when he goes, in play, with what they do on arrival. Tokens are gone for good; a Chief goes to its own Citadel at once. Point at him to read whom he holds.
- **Lead Cellar, Silica Duelist, Glass-Stalker, Miri, The Cooperage Gate, The Auctioneer, Glassfall Oracle, Sister Kel, Filter Mask, Lead Apron, Spire Signet, Fused Glass Plate** do what they say.
- New at the table: cards that look at or reorder a deck; X costs (Overload); copies; cards locked away and coming back; a second Fight (The Long Haul); the Weather; two new ways to win (The Road Goes On, and the Plan with five Seed counters), each with its own end page.
- Cards that add resources: they wait by your hand, are spent first, and are gone when the turn ends.
- Run the Toll and Clean Manifest are asked for before anybody blocks, because later is too late.
2. **The Last Push.** From round 15 each side's survivors and Rigs strike 1 harder on their own turn, 2 from round 17, and so on. It is announced in round 14, written by both rows, on every card it changes, and to whoever blocks. "Next turn they could swing" counts it. The numbers sit in the rules (`"last_push": {"from_round": 15, "strike": 1, "every": 2}`), so Gandor's next card file can move them; from_round 0 turns it off.
3. **The rival keeps its toll money.** With a gate tax between it and a fight it wants, it weighs the fight against what the same Sites would cast. In 70 games against The Sealed, on turns when it had two or more ready attackers and a tax to pay, it attacked in 25 of 100, was 14 in 0.4.16. The same build without the change: 19 of 100, and 26 wins in 70 where it now has 32.
4. **"Next turn they could swing"** counts what they add to one another as they go (Garrick's +1 for everybody).
5. **Words:** Shakespeare's line for the step after blocks in HOW-TO-PLAY and Help.
6. **Dexter's who_can_block_DEX.patch:** "has 1 of 11 ready who can block these".

Mended on the way:
- A Story-heavy rival could stop the game when it had to choose who carries a Gear. In 0.4.16 too.
- The log said a Rooted survivor "will not be moved" and then that it was spent. One line now, and the list of targets says it first.
- Who may block whom is worked out in one place now, for the rules, the rival and the lines on the screen.
- The list on the right goes dim for a moment after a new question. It dims whole.

How I read some lines, for Gandor to rule on:
- **"Can't get Rads" on a survivor** (Lead Apron, Fused Glass Plate, Sealed-Suit Patrol) and Filter Mask: a survivor never has Rads in today's rules. I read it as: Rads that would come to you from that survivor or its attacks are stopped. No card today does that in a fight, so these four lines have next to nothing to stop.
- The Auctioneer: the printed cost and 2 more, only while the card still lies on top. A card of another faction can seldom be paid for.
- Cloning Vat can't copy a Legend or an Icon. The Long Haul readies everybody as it is cast. Rooted people can't be locked away by the other side. A Lieutenant or Warden who comes back into play still holds the post. Two gate taxes add together.

**560 bot games on this build,** sharp rival in both seats, beside 0.4.16 (seeds 1000 up, 140 games a faction):
The Sealed 62% (48), The Lens 56 (56), The Choir 55 (48), Weirborn 48 (51), Collectors 48 (43), The Changed 47 (54), The Rusted 44 (54), Raiders 39 (46).
How games ended: Last One Standing 416 (402), The Citadel Stands 110 (92), Glow Out 30 (18), The Reckoning 4 (4), sixty turns 0 (27), Starved 0 (17). Rounds: shortest 5, middle 10, longest 23 (30). Whoever went first won 53% (48).
Shots, Jams and blows at its own side: 0.
**The Sealed are too strong and Raiders too weak in this count.** 140 games are good to about 4 either way, so Gandor's bigger count decides. The Sealed were the deck with the most to gain: their Icon does something now.

A game kept in 0.4.16 opens only if nothing in it plays differently now; otherwise the welcome says that the rules have changed.
Not in: Fuel Depot and Lead-Lined Coffin's word changes (they come with Gandor's next card file; none was there at 09:40 PT), the field names, and three things seen by hand (review/DUET-HANDPLAY_0.4.17.md). SCREENS and review show no Sealed table, because their Chief's name waits for a ruling; the game itself is unchanged there.
Not checked: Windows, the installer, the icon, two people at one screen, a game played by hand all the way into The Last Push.

## 0.4.16 (12-22, Duet): both sides act after blocks, and the table speaks Gandor's new words

Built on 0.4.15 and on GEM-686's five items: rules RADFALL_card-game_rules_GAN_v0.4.5.md, cards RADFALL_cards_core_v0.4.4_GAN.json with tools/v044/own_words.py, decks decks_eight_GAN_v1.5.json (v1.4's decks; two Citadel weights are 1 higher because two Chiefs cost 1 more).
Files with text a player reads that changed: radfall/engine.py, radfall/explain.py, radfall/own_words.py (new, Gandor's), view/play.py, play_text.py, HOW-TO-PLAY.md, README.md, UNSUPPORTED.md.
Tests: `python -m unittest discover -s tests`. Last line: Ran 140 tests, OK (expected failures=1). The one is Grease Monkey's line, which is not in this build.

1. **Cards v0.4.4.** Gandor's file and his two lines in cards.py. Heat is what The Changed pay with; Rads are only the poison. The same 76 cards have a line the table does not carry out, no more and no fewer.
2. **Rules v0.4.5.**
- **After blocks both sides may act:** the attacker first, then the defender, back and forth until both pass one after the other. Each is told what the other one used: "Blocks are set. Raiders used Delayed Dispatch. Anything back?" Whoever has nothing to use is not asked. Dexter's patch asked each side once; the book says back and forth, so that is what runs.
- The defender now reads the same lines as the attacker: what gets through and who falls. With nobody blocking, it used to show the lines for choosing a blocker.
- Read the Pane, a card that only answers, could be Shardcast into a fight at nothing. It isn't offered there any more.
- The second player's two Sites come on the third turn (from the card file).
3. **Dexter's two patches,** hand_play_DEX_v2 and two_clicks_DEX: the rival's Stockpile on the table, the d20 as a grid, a line on how each Citadel plays, "has nobody ready to block", "is out of the fight", a small body in front of a Chief close to 15, Ilse asks before she is spent for nothing, and a click on a card with nothing to do says why.
- Mended by hand: a click on Gear that could be given to somebody said "you can't pay that now" with a Site ready. It now glows, and the click asks who carries it.
4. **Shakespeare's page:** Muscle and work for Crew, "until the turn ends", "everybody", the Heat and Rads lines in HOW-TO-PLAY. "Muscle 1" is no longer explained on cards that say "need 1 less Muscle". The same words in the red lines, the window's Help and UNSUPPORTED.md. A step for the fight after blocks in HOW-TO-PLAY and Help: that wording is mine.
5. **The tests:** every deal in a window test has a fixed seed, not only in test_leave_and_go_on_in_the_window. It passed 6 of 6 in a row. The two-Sites test expects the third turn.

**Codez's 18 tests, run as written:** 8 pass, 9 fail, 1 error. Nine of the ten are the test's: it reads a Main step question made before it put its cards down (8), it needs a deep copy of a running game (1), and in the ones that get further the blockers' question is called "block" and its made-up Tactic has its numbers and target the wrong way round. One is the game's: Grease Monkey's line, one of the 76. The mended copy is in tests/ with every claim about the game as Codez wrote it, and all of them hold but that one. The run as written is in review/.

A game kept in 0.4.15 can't be picked up: the cards changed. The welcome says so.

560 bot games on this build, sharp rival in both seats, beside 0.4.15 (seeds 1000 up, 140 games a faction):
The Lens 56% (55), The Changed 54 (71), The Rusted 54 (66), Weirborn 51 (54), The Choir 48 (44), The Sealed 48 (46), Raiders 46 (38), Collectors 43 (26).
How games ended: Last One Standing 402 (378), The Citadel Stands 92 (102), sixty turns 27 (31), Glow Out 18 (28), Starved 17 (19), The Reckoning 4 (2). Rounds: shortest 5, middle 10, longest 30. Whoever went first won 48% (43).
Shots, Jams and blows at its own side: 0.
After blocks the rival uses little as the defender, because little it holds would change the fight (mostly Medkits and purges); when a Tactic would, it plays it.

Not in: the 76 cards in UNSUPPORTED.md; GEM-686's other exclusions (field names, Fuel Depot, Lead-Lined Coffin). Seen by hand and left for the next list, in review/DUET-HANDPLAY_0.4.16.md. Not checked: Windows, the installer, the icon, two people at one screen.

## 0.4.15 (12-22, Duet): a rival that plays its own side, games that are kept, and reasons on the cards

Built on: rules RADFALL_card-game_rules_GAN_v0.4.1.md, cards RADFALL_cards_core_v0.4.1_GAN.json, decks decks_eight_GAN_v1.4.json (all unchanged).
Files with text a player reads that changed: radfall/engine.py, radfall/cards.py, radfall/explain.py (new), radfall/saves.py (new), view/play.py, play_text.py, HOW-TO-PLAY.md, README.md, Play-RadfallCards.cmd, UNSUPPORTED.md (the version).
Tests: `python -m unittest discover -s tests`. Last line: Ran 105 tests, OK.

The rival (GEM-582):
- **It never harms its own side.** No shot, Jam, bounce or steal at its own people, on any setting. A shot with nobody across the table to hit is held.
- **In the thick of it and Master, it plans a fight before it sends anyone**: who you would block, what it loses, and what you could send back. It keeps a guard home against your Chief once the Reckoning is close, swings when its own blockers make that safe, and doesn't when going would lose it the game.
- It goes for a complete or Standing Citadel, blocks on what a block is worth, uses a trick after blocks when it changes who falls, and opens a Medkit for the Life alone.
- It answers a big Stockpile card. It sized cards by their Site cost, so every Stockpile card read as nothing. Found by hand.
- It crews a Rig only for a fight it will then pick. Found by hand.
- **Story-heavy keeps the old, easy-going rival**, without its shots at its own side. The welcome says which you get.
- Sharp against easy: 383 of 560 games (68%), both seats, every pairing.

Rules the table now runs or gets right:
- Gandor's last three keys from v0.4.1: a Rig may be crewed when you are attacked (crew_when_attacked), two Rust Flats add up (crew_more_adds_up), and Debt covers any part of a cost (debt_covers_faction_cost).
- The lent Refrain works on Tactics and Plans whose lines are plain words.
- A survivor with Outrider from its Gear may attack, use its ability and pay the turn it arrives. When a card has a keyword twice the bigger number counts. Each copy of a Rooted card has its own save. Two games in one sitting never mix.
- Wire Brush and Oxide Ledger are offered, and only when they would do something. A Gear that kills on arrival sets off "when this dies".
- Crewing spends only who is needed, and never somebody with 0 strike. Found by hand.
- No Dig question after the winning hit.
- Moving Gear off a hurt survivor says so first when that Gear is all that holds them up: "Master Hobday falls without it". (Both 0.4.13 must-fix that could not be repeated by hand were set up again in the real window, and hold.)
- Every loss of Life in the log names what did it: "takes 3 from the Debt".

Kept games (GEM-585):
- **The game is kept after every choice.** Leave, close the window or lose power, and Go on is on the welcome, in the window and in the text table, at the same question. One kept game; the welcome says that dealing a new one replaces it.
- A kept game that no longer fits the cards or rules says so and is not guessed at. Half a file falls back to the choice before.
- **An error no longer just shuts the window**: it says so, keeps the game, writes crash.txt, and Play-RadfallCards.cmd points to it and does not drop you into the text table.

On the table (GEM-584, 580, 581, 583):
- **The reader lies along the middle of the table**, clear of both rows, wherever you point. It says what each word means, why a card isn't lit, and what is changing its cost or its numbers, by name (The Red Rot's -1 too).
- **In a fight**: what could get through, what could come back, who one blocker could bring down, how far the Chief takes the Reckoning, and who falls beside each blocker. Checked against the blows themselves in 453 of 454 (the other was a dying card shooting a second one after the blows).
- **The rival's turn plays a step at a time.** Space skips to the end, P changes the pace, L lists what happened since your last turn.
- **An end page**: who won, how, both sides' numbers, the last turn, Deal again, and a look at the table.
- Plain costs everywhere, no braces. "+1 strike" and "+1 guard" in place of +1/+0. The Debt question says one comes off either way.
- A damaged deck file is left out and named on the welcome, and the game opens. The builder saves in one move and says "Not saved" in red.
- Text colours: 206 pairs checked by tools/contrast.py, the lowest 4.6 to 1.

Not in: the 76 cards in UNSUPPORTED.md (The Auctioneer's line and Miri's move a Rust counter among them); a second kept game; sound; Windows itself (built and played on Linux: the installer, the icon and Play-RadfallCards.cmd need a look there). The new lines in the reader, the end page and the Help page are mine and nobody has edited them.

560 bot games on this build, sharp rival in both seats, beside 0.4.14 (same cards and decks, seeds 1000 up, 140 games a faction):
The Changed 71% (60), The Rusted 66 (63), The Lens 55 (42), Weirborn 54 (62), The Sealed 46 (53), The Choir 44 (33), Raiders 38 (46), Collectors 26 (37).
How games ended: Last One Standing 378 (382), The Citadel Stands 102 (117), sixty turns 31 (25), Glow Out 28 (8), Starved 19 (18), The Reckoning 2 (10). Rounds: shortest 5 (4), middle 10 (10), longest 30 (30). Whoever went first won 43% (49).
Shots, Jams and blows at its own side: 0.
**For Gandor:** one habit moves this table more than your three new keys do. When the rival lets every Stockpile card through, as 0.4.14's did, The Changed win 46 of 100 and Weirborn 68; when it jams the big ones, 64 and 52 (the same 224 games each way). All 28 Glow Out wins are The Changed's. My reading, not proved: Mass Decon and The Second Sun were what held them, and every deck carries a Signal Jammer.

## 0.4.14 (12-21, NetRunner): Duet's three must-fix from the 0.4.13 window check, and six of the should-fix

Built on: rules RADFALL_card-game_rules_GAN_v0.4.1.md, cards RADFALL_cards_core_v0.4.1_GAN.json, decks decks_eight_GAN_v1.4.json (all unchanged).
Files with text a player reads that changed: radfall/engine.py (the Main step's question, "1 Key left"), view/play.py (F1, the big card's Gear lines, the end screen), play_text.py (the end line), HOW-TO-PLAY.md.
Tests: `python -m unittest discover -s tests`. Last line: Ran 65 tests, OK.

Must-fix (Duet, qa_v0.4.13_DUET):
- **A one-player game no longer opens behind the last game's "Pass the screen" page** (GEM-580). Starting a game clears it.
- **Moving Gear off a hurt survivor** (GEM-581): the survivor dies at once if the Gear's Guard was all that held it up, the Gear is never put on a card that has gone, and Haul no longer stops on a Gear with no bearer. This was the stop that closed the window.
- **The Sealed and The Choir read** (GEM-583): a card or Site tile body is never lighter than cream words can stand (7 to 1 or better on every faction, tested); a hurt number is a light red and the type line a lighter grey (4.5 to 1 or better, tested). A spent card and a spent Site stay plainly darker than ready ones.

Should-fix:
- Seized Gear says so first: "SEIZED Garrick's Cask Hook" on the small card; the big card says "Carries X: SEIZED, it gives nothing".
- On the second player's two-Site turn the question itself says "you may play two Sites this turn".
- HOW-TO-PLAY.md and F1: the highest d20 goes first; the two Sites; the Stockpile opens on turn 5; the Chief must have dealt 3 for The Citadel Stands; costs without braces.
- "Raiders win", "1 Key left".

Not in: the big card over the rival's blockers when you point at the list; the Dig question after the winning hit; braces in the deck builder and on the big card; "Not saved" in green; a damaged deck file stopping the game (GEM-580, second part); the big card naming The Red Rot's -1.

560 bot games: the same table as 0.4.13, game for game (the bots never moved Gear off a hurt survivor).

## 0.4.13 (12-21, NetRunner): Gandor's cards and rules v0.4.1, two of his new rulings, and card names on the small cards

Built on: rules RADFALL_card-game_rules_GAN_v0.4.1.md, cards RADFALL_cards_core_v0.4.1_GAN.json (both new), decks decks_eight_GAN_v1.4.json (unchanged).
Files with text a player reads that changed: the card file (92 cards say Strike and Guard in words; Sonic Disperser costs 3 Keys), radfall/engine.py (one log line: "went second, and may play two Sites this turn"), UNSUPPORTED.md.
Tests: `python -m unittest discover -s tests`. Last line: Ran 62 tests, OK.

- **The second player may play two Sites on their second turn** (rule key second_player_extra_site_on_turn = 2). The log says so when the turn starts. The bot rival uses it.
- **Rust stops at the Seized number** (rust_stops_at_seized): 2 on Gear, 3 on a Rig or Outpost, and Jam cannot choose something already Seized. A Jam card with nothing left to choose is not offered.
- Gandor's other four new keys are NOT run yet: crew_more_adds_up, crew_when_attacked, debt_covers_faction_cost, the lent Refrain ruling. He asked for the two above first.
- **Card names on the small cards** break after a hyphen and take a third line where there is room (Duet 7): "Corrode-Spanner", "Scale-Scraper Miri", "Lens-Warden Sola" read whole. A four-line name ("The Thousand-Pane Colossus") still loses its last word; the big card has it.
- The Strike and Guard test now reads a saved v0.4.0 file (tests/fixtures), as Gandor asked.
- 444 of 520 cards run in full, as in 0.4.12.

Not in: "takes 1" with no source, a word for Hardened when blows are traded, The Auctioneer's line, Miri's "move a Rust counter".

560 bot games, beside 0.4.12 (new: v0.4.1 cards, the two-Site rule, the Rust cap):
The Rusted 63% (60), Weirborn 62 (57), The Changed 60 (58), The Sealed 53 (44), Raiders 46 (52), The Lens 42 (41), Collectors 37 (44), The Choir 33 (40).
How games ended: Last One Standing 382 (409), The Citadel Stands 117 (103), sixty turns 25 (22), Starved 18 (11), The Reckoning 10 (11), Glow Out 8 (4). Rounds: shortest 4, middle 10, longest 30.
**For Gandor:** on this table the cap did not bring The Rusted down (63 of 100 with it; your patched run had 22 of 42). 140 games a faction here, seeds 1000 up, every ordered pairing. The Choir and Collectors fell furthest.

## 0.4.12 (12-21, NetRunner): three of The Rusted's Citadel cards now do all they say, and Duet's window notes 3, 6 and part of 7

Built on: rules RADFALL_card-game_rules_GAN_v0.4.0.md, cards RADFALL_cards_core_v0.4.0_GAN.json, decks decks_eight_GAN_v1.4.json (unchanged).
Files with text a player reads that changed: radfall/engine.py (a Rig's line; one log line for Miri's Scale Knife), view/play.py (one line on the big card), UNSUPPORTED.md.
Tests: `python -m unittest discover -s tests`. Last line: Ran 60 tests, OK.

- **Dredge Boss** gets +1/+0 for each Seized Gear, Rig and Outpost the other side controls (Duet 8). It was a plain 3/5.
- **The Red Rot**: the other side's survivors get -1/-0 for each Rust counter on Gear they carry (Duet 8). Only its Jam worked before.
- **Miri's Scale Knife**: when its bearer hurts a player it destroys a Seized Gear or Rig of theirs that is not a Relic; you choose when there are two (Duet 8). Only the +1/+1 worked before. I read "target" as the other side's things only: say so, Gandor, if it may hit your own.
- Scale-Scraper Miri's "move a Rust counter" is still not run (she Jams when she arrives, and that works). 444 of 520 cards now run in full (441).
- **A Rig that nobody crews shows the Crew it costs today** (Duet 6): Rust Flats and the cards that make Crew cheaper are counted, in the list, in the text table and on the big card ("Uncrewed: 2/3, Crew 2 today").
- **Pointing at a card in your own row** puts the big card top right, clear of the row (Duet 3). It sat over the sixth card on.
- The end screen no longer says "to play" beside anyone (Duet 7).

Not in: card names cut on the small cards, "takes 1" with no source (rest of Duet 7); The Auctioneer's line; Sonic Disperser at 3 Keys (Gandor's next data file).

560 bot games, beside 0.4.11 (same cards and decks; The Rusted's three cards are the only rules change):
The Rusted 60% (52), The Changed 58 (60), Weirborn 57 (58), Raiders 52 (55), Collectors 44 (45), The Sealed 44 (44), The Lens 41 (42), The Choir 40 (42).
How games ended: Last One Standing 409 (407), The Citadel Stands 103 (102), sixty turns 22 (25), The Reckoning 11 (11), Starved 11 (11), Glow Out 4 (4). Rounds: shortest 5, middle 10, longest 30.
**For Gandor:** The Rusted went from 52 to 60 by their cards doing what they print. That is the bot table, and it leans on the bot rival's habits (GEM-582).

## 0.4.11 (12-21, NetRunner): the high roll goes first, and Gandor's table notes from his own hand game

Built on: rules RADFALL_card-game_rules_GAN_v0.4.0.md, cards RADFALL_cards_core_v0.4.0_GAN.json, decks decks_eight_GAN_v1.4.json (unchanged).
Files with text a player reads that changed: radfall/engine.py (one button note), play_text.py (the board line says Refrain).
Tests: `python -m unittest discover -s tests`. Last line: Ran 56 tests, OK.

- **The high roll goes first.** Until now the LOW roll went first; Gandor rolled 8 to 19 and was sent first. A plain bug of mine since 0.1.0. Every earlier bot table was played that way round.
- The text table's board line says "Refrain waiting" (it said Echo).
- A moves file can give a blank answer: a line holding only "-" is Enter ("none", "keep them all").
- A "next card gains Refrain" ability says "(you hold nothing it would work on)" on its button when that is so.
- A bounced Lieutenant or Warden with no slot: already right since 0.4.6 (it goes back to the Citadel).

Not in: Sonic Disperser at 3 Keys (Gandor's next data file).

560 bot games, beside 0.4.9 and 0.4.10 (same cards; only who goes first changed):
The Changed 60% (64), Weirborn 58 (62), Raiders 55 (45), The Rusted 52 (47), Collectors 45 (42), The Sealed 44 (52), The Choir 42 (42), The Lens 42 (42).
How games ended: Last One Standing 407 (416), The Citadel Stands 102 (93), sixty turns 25 (20), The Reckoning 11 (9), Starved 11 (13), Glow Out 4 (9). Rounds: shortest 5, middle 10, longest 30.

## 0.4.10 (12-21, NetRunner): Duet's should-fix from the 0.4.7 window check

Built on: rules RADFALL_card-game_rules_GAN_v0.4.0.md, cards RADFALL_cards_core_v0.4.0_GAN.json, decks decks_eight_GAN_v1.4.json (all unchanged since 0.4.9).
Files with text a player reads that changed: radfall/cards.py (one rule for "Collectors'"), nothing else.
Tests: `python -m unittest discover -s tests`. Last line: Ran 54 tests, OK.

- **A resized window now scales** (Duet 1). The table is drawn at 1280 x 720 and fitted to the window at any size, keeping its shape; clicks land where they look. Seen in a real window at 1600 x 900 and 1000 x 600. F11 switches full screen the same way.
- **Fight, then "Nobody attacks" in the same spot** (Duet 2): after Fight and after Send them, the buttons stay deaf for 0.9 seconds, not 0.45.
- **The deaf moment shows** (Duet 4): the list of answers dims for as long as a click would be ignored.
- **"Collectors'"**, not "Collectors's" (Duet 7), in the log and the questions.

Not in, from Duet's eight: the big card over your own cards while picking attackers (3), Jam on a Seized target and Rust with no top (5, waiting on Gandor's answer), a rival Rig's Crew under Rust Flats (6), names cut on small cards and "to play" on the end screen (7), The Rusted's four part-working Citadel cards (8).

No rule or card changed, so the bot table is 0.4.9's.

## 0.4.9 (12-21, NetRunner): Gandor's brace-free cards v0.4.0, Purge may take Rads from the other player, Strike and Guard in words

Built on: rules RADFALL_card-game_rules_GAN_v0.4.0.md, cards RADFALL_cards_core_v0.4.0_GAN.json, decks decks_eight_GAN_v1.4.json.
Files with text a player reads that changed: view/play.py (the F1 page, the window title), radfall/engine.py (the Purge question), the card file (costs in rules text now without braces).
Tests: `python -m unittest discover -s tests` (plain Python, no window needed; four window tests skip themselves without pygame). Last line: Ran 54 tests, OK.

- **Card file v0.4.0** (Gandor): no braces in rules text. The card reader, the log and the buttons print "Equip 1", "Pay 2:".
- **Purge may take Rads from either player** (Gandor, rules section 11). When the other player has Rads, a Purge asks "Whose Rads?". Rust is still only cleaned off your own things. The rival takes Rads off The Changed when it holds few itself.
- **Strike and Guard in words are read** (Paralegal's fix 2, for Gandor's next file): "+2 strike and +1 guard" is "+2/+1", "-3 strike" is "-3/-0", "+1 guard" is "+0/+1". A test rewrites the whole card file that way and gets the same games. The reader shows the words the file prints.
- The F1 page says Refrain (it said Echo) and names F11. The window title carries the version.
- SCREENS/ holds a picture of every screen from this build, and MANIFEST.txt lists every file (the studio's definition of done).

560 bot games, beside 0.4.8: The Changed 64% (62), Weirborn 62 (65), The Sealed 52 (50), The Rusted 47 (47), Raiders 45 (45), The Choir 42 (42), The Lens 42 (42), Collectors 42 (42). The Citadel Stands 93 (98). Last One Standing 416, sixty turns 20, Starved 13, Glow Out 9, The Reckoning 9. Rounds: shortest 5, middle 10, longest 30. Only the Purge choice changed play.

## 0.4.8 (12-21, NetRunner): costs in card text read with or without braces, three of Tally's items

- **A card file may write costs in its rules text without braces** (Paralegal's fix 1, Gandor 18:15): "Pay 2:", "costs 1 more", "Equip 1", "pays 1 for each". The model reads both forms. When a file prints no braces the table prints none either: the card reader, the log and the buttons say "Equip 1". The cost line of a card ({2}{Glint}) is data and is untouched. Gandor's own brace-free test file: 439 cards in full both ways (16 fewer before), and the same games line for line. A test strips the braces from the shipped file and plays three games both ways.
- **Glass Shiv** deals damage first in fights: whoever strikes first may leave nobody to hit back. **Hitch Rider** crews a Rig when it attacks and nobody is spent for it. 441 of 520 cards now carried out in full (was 439).
- **Rust on carried Gear shows on the board line** (text table: "with Brass Knuckles [1 Rust]"; window: "+ Brass Knuckles (Rust 1)").
- Gear on a borrowed survivor has its own test now.

Not in: The Auctioneer's line (cast the top card of either deck), hot-seat passes, Purge on another player.

52 tests. 560 bot games: the same table as 0.4.7.

## 0.4.7 (12-21, NetRunner): the double click closed for good, and Duet's smaller items

- **Double click, second hole (found by me with a real mouse on 0.4.6).** 0.4.6 went deaf when the question changed, but one Main step to the next looked like the same question, so a double click on "Play Roadhouse" also cast the next card on the list. Now the buttons are deaf for 0.45 seconds after any answer of yours as well. Checked in the real window with a real double click 0.17 seconds apart: one card played, not two.
- **Blocks show on the table.** A blocker reads BLOCKS and the attacker's name; a blocked attacker reads ATTACKING and "by" its blockers. The fight words have their own lines, so "ATTACKING Li" is no longer cut.
- **Nobody is ATTACKING in the second Main step.** The marks come off when the fight ends.
- **A complete Citadel is said at once**, in the log and on the bar (CITADEL COMPLETE), with what happens next. It is also said when it stops being complete.
- **A cast that would push a waiting Refrain out says so on the button** before you cast: "(the Refrain of Hymn Carrier will fade)".
- **An uncrewed Rig shows the numbers it would fight with** (Ewart's +1/+1 included).
- **Pointing at the list no longer covers your hand:** the big card opens top right, over the rival's side.
- "Toll +-1" is gone: a card that costs less from the Citadel says "costs 1 less".
- **The window can be resized and F11 is full screen.** The picture scales; the layout is the same.

Not in: Purge on another player (no card in v0.3.9 asks for it; Gandor to say if the rules do), hot-seat passes, the frame kit (back to Codez for four fixes).

49 tests. 560 bot games: the same table as 0.4.6 (the changes are to what you see, not to play).

## 0.4.6 (12-21, NetRunner): Duet's third check (GEM-349), Gandor's v0.3.9 cards, his five rulings

Duet's must-fix:
1. **A double click never answers the next question.** Every answer button is deaf for 0.45 seconds after the question on screen changes. So Fight then the same spot ("Nobody attacks") no longer throws the attack away, and "Send them" then End the turn no longer skips the second Main step. The 0.9 second guard on End at the start of a turn stays. A test clicks Fight and then clicks twice more at once.
2. **The waiting Refrains stay on the bar** when CITADEL STANDING shows. When the line is too long it shortens its labels (Reck, no Debt at 0), then the banner word, then long card names to the part before the comma.

Gandor's rulings (v0.3.7, all read from the card file's rules block, with the old behaviour as the default for older files):
- **The Citadel Stands needs the Chief to have drawn blood:** `citadel_stands.chief_reckoning_at_least` (3 in v0.3.9). The win line names it.
- **A Lieutenant or Warden sent to hand goes back to the Citadel** and can be cast from there again (`bounced_officer_returns_to_citadel`).
- **Both players falling at the same moment is a draw** (`both_lose_at_once = "draw"`).
- **Gear on a borrowed survivor works for whoever holds the survivor**, and goes home with it.
- **Gate tax you can't pay in full: you choose who stays home**, one at a time. The bot sends its weakest home.

Card file **v0.3.9** (The Sealed and Weirborn stat lines; Refrain for Echo and Lock away for Exile through `keyword_names`). Decks v1.4 unchanged. "An Echo of ..." is printed "A Refrain of ...".

560 bot games: Weirborn 65%, The Changed 62, The Sealed 50, The Rusted 47, Raiders 45, The Choir 42, The Lens 42, Collectors 42. The Citadel Stands 98 of 560 (was 138). 46 tests.

## 0.4.5 (12-21, NetRunner): Gandor's v0.3.6 cards, and keyword names from the card file

- **Card file v0.3.6 and decks v1.4** (Gandor: Collectors, The Lens and The Rusted rebuilt and re-statted). Data only.
- **Keyword names come from the card file.** A file may carry `"keyword_names": {"Echo": "Refrain", "Exile": "<its word>"}`: the engine's word on the left, the printed word on the right. Cards in that file use the printed word in their text, keywords and effects; the log, the questions and the buttons use it too. A test renames Echo and Exile through a whole copy of the card file and gets the same game, move for move. No card name holds either word today; one that did would be reworded in the log as well.
- 560 bot games on v0.3.6 with the four v0.3.4 rules enforced: Weirborn 67%, The Changed 60, The Rusted 50, The Lens 48, The Choir 46, Raiders 46, Collectors 45, The Sealed 35. The Citadel Stands 138 of 560 (25%).

## 0.4.4 (12-21, NetRunner): Duet's second check (GEM-349), Gandor's v0.3.4 cards and four rules, the new faction names

Duet's four must-fix:
1. **A double click on End the turn no longer plays your next turn away.** End (the button and E) is deaf for the first 0.9 seconds of a new turn.
2. **A long row of cards no longer runs under the panel.** Cards never go thinner than 62 wide; past that the row scrolls, by the mouse wheel over it or the arrows at its ends, which say how many are hidden and glow green when one of them can be chosen. The row jumps once to the attacker you are asked about. The Sites strip squeezes to fit and its count is always shown.
3. **The six lines that did nothing now run:** Back-Alley Trader (pay {2} on arrival, draw), Hobday Cooperage (your Gear destroyed is a Scrap token), Hobday's Honest Barrel (cast Gear, gain 1 Life), Water Tower (your survivors +0/+1), Ewart the Wheelwright (your Rigs +1/+1), Thatch & the Bloom (Saplings and Bloomvine Tendrils +1/+1).
4. **A borrowed attacker leaves the fight.** Double-Cross on an attacker takes it out of the attack; it no longer hits its new side.

From Duet's should-fix list:
- The window's X asks before leaving a game, like Esc.
- Barrel Smuggler can't be blocked when it carries Gear. Garrick's Cask Hook gives Haul and Outrider (0.4.2 said so and was wrong). Fused Glass Plate gives Hardened 1.
- The attack question tells you the gate tax before you choose. Call in the Debt is not offered at 0 Debt. The log says when an arrival payment is made or can't be.
- README and UNSUPPORTED.md carry the right version.

Gandor's v0.3.4:
- **Card file v0.3.4 and decks v1.2**: the eight faction names (Weirborn, Raiders, The Sealed, Collectors, The Changed, The Lens, The Rusted, The Choir), flavor on all 520 cards. Decks are keyed by the faction's id, which never changes, so `--you hollow` still works and a deck saved under an old name still loads.
- **One free Relic for each bearer** (free_relics_per_bearer). **The Stockpile opens on turn 5** (stockpile_opens_on_turn), and both tables say why it is shut. **A Seized Relic does not count for The Citadel Stands.** **Purge costs 2 for each Rust counter.** All four are read from the card file's rules block.
- A Stockpile card cancelled by a Toll still costs its Keys (ruled; no change).

Numbers: 439 of 520 cards run in full. 560 bot games: Weirborn 72%, The Changed 65, Raiders 57, The Choir 53, The Sealed 47, The Rusted 45, The Lens 32, Collectors 24. The Citadel Stands 143 of 560.

Not done: keyword names from data (Echo to Refrain, Exile out) for Paralegal's two words; targets chosen before the other player answers; the window is still a fixed 1280x720; Purge on another player.

## 0.4.3 (12-21, NetRunner): Gandor's v0.3.3 cards, Toll, Debt, borrowed control, two blockers behind a rule

- **Card file v0.3.3** (Gandor's four Hollow trims: Wenna, Water Cart, Terrace Titan, Rain Barrel). Data only.
- **Toll is enforced.** "Toll N on target spell" (Gate Ledger Clerk, Seal Stamp, Idony's Lead Seal) is offered when the other player casts a Tactic or a Plan: they pay N more or it is cancelled. Paperwork Delay cancels unless they pay {2}. Stamp-and-Seal Man taxes every card the turn he arrives. Warden Brigg's gate tax: {1} for each attacker, and those you can't pay for stay home.
- **Debt lines run:** Kettle Marrow's drain, The Ledger Closes (5 Debt loses the game), Counting House, Glow Interest.
- **Borrowed control:** Sticky Fingers, Double-Cross and the Psion Whisperer take a card until end of turn, then it goes home. Rooted survivors can't be taken.
- Also: Lock the Stair (nobody attacks this turn), Tithe of Seed, Decon Chamber, The Green Vault Archive (open the Stockpile without your Chief), Green Vault Custodian (Stockpile cards cost 1 Key less).
- **Two blockers on one attacker, behind a rule.** `max_blockers_per_attacker` in the card file's rules block; 1 if it is not there. With 2, the attacker's damage goes to the first blocker until it would die, then the rest to the second. Try it without editing anything: `python tools/soak.py 560 --rule max_blockers_per_attacker=2`.
- **437 of 520 cards run in full** (was 419).
- Soak, 560 bot games, one blocker: Hollow 67%, Glow 70, Road 65, Choir 52, Spire 50, Rust 44, Glass 26, Ring 23. The Citadel Stands 158 of 560. Two blockers: Hollow 76, Glow 72, Road 62, Choir 54, Spire 45, Rust 39, Glass 27, Ring 22; The Citadel Stands 98.
- Not done: targets chosen before the other player answers; the second Relic waiting for the Warden (Dexter's finding 1, Gandor's call).

## 0.4.2 (12-21, NetRunner): Tally's and Duet's reports, second pass

- **39 more cards run in full: 419 of 520.** Tally found the lines that don't run sit mostly in the Spire, Ring and Road starter decks, so those went first:
  conditional bonuses (Roadhouse Stable, Watch Post, Limewash Gate, Glassfall Crater, The Limewash Gate as your Gate, Malcolm Clan Banner, the Bloomvine Mother's Tendrils); Ma Malcolm's Crew; Gear that costs less (Master Hobday, Hobday Cooperage); the Toll House tax on the first card each turn; "Sacrifice a Gear: draw" (Master Hobday, Pawn Shop); Debt lines (Ledger Moss, Golden Contract, Call in the Debt); Cask Hauler's two Scrap; the Sunset Wagon Train's Handcart; Floor It's Outrider; the Glow Leviathan's -2/-2; looking at a hand (Vesper, Rad-Counter, Scale Rigger, Salt the Goat) and at the top of a deck (Quartermaster Pell).
- **Haul works:** when a Haul survivor attacks you may move a Gear onto it. Garrick's Cask Hook gives Haul and Outrider.
- **Dig shows every card at once.** You pick the ones to bottom; the rest stay on top in order. Scrounge names all the cards it saw.
- **The three rolled Stockpile cards can be read before the re-roll question,** on both tables.
- **The rival's Citadel is face up:** its cards are listed by name in the window and can be read by hovering.
- Not done: targets chosen before the other player answers.

## 0.4.1 (12-21, NetRunner): Duet's real-window check (GEM-349), fixed

Must-fix list, in Duet's numbers:
1. **Fight and End the turn never leave the screen.** They are pinned under the list, with keys F and E. The list scrolls (wheel). Equip is one line for each Gear, then a click on who wears it. tools/click_soak.py plays whole games through the click areas and a test runs it.
2. **A click does what is drawn on top.** The Citadel row is narrower and no longer runs under the panel, and the panel is tested first.
3. **Rooted holds.** Opponents' effects can't send a Rooted survivor home. A destroy effect is shrugged off once a game, and the once does not come back when the card is cast again.
4. **Destroyed is dead.** Destroy effects now give Salvage and "when this dies" lines, the Gear's too.
5. **Cards with no working line are not offered.** 22 Tactics and Plans can't be cast by you or the rival and are left out of the Stockpile roll. UNSUPPORTED.md lists them first.
6. **A crewed Rig is a survivor until end of turn,** not through the other player's turn.
7. **Melt It Down asks which Gear,** and says when one is a Relic.
8. **Glare and its kind can be aimed at any survivor.**
9. **Esc asks before leaving a game.**

Smaller, also from Duet:
- Second mulligan puts two back. The tenth Rad taken while paying ends the game at once. A Legend can't be cast beside itself, and the deck checker allows one copy.
- A survivor that cancels on arrival (Censor of the Gate) is cast in your own Main step.
- Broken Bridge Crossing takes its Life and is paid with last. Green Vault Hatch pays only for Legends, Fuel Depot only for Rigs.
- A Tactic or Plan with nothing to aim at is not offered.
- A tied d20 for first turn is rolled again. Blocks are asked about biggest attacker first, the Chief before all.
- Window: long lines wrap to two; ATTACKING shows before the slot name; the attacker you are asked about is ringed red; hovering a card on the table shows its numbers now and the Gear it carries; costs read "2 + 2 Water"; Relics at home say "free (Relic)" and the Chief shows its Toll; a card with two choices opens both on the right; the log scrolls (wheel or PageUp); "CITADEL STANDING" on the bar; F1 explains the keywords.
- Deck builder: Chief, Lieutenant and Warden are checked for rarity, the Ground for one basic at most, the Kit takes Gear or an Outpost, "Start from the starter" no longer touches your saved deck.
- Installer: when it falls back to the text table the shortcut opens a normal window; the Play file looks again if the Python it was given has gone.

Not done from Duet's list: targets chosen before the other player answers; Dig and Scrounge showing every card at once; Purge on another player; the rival's Citadel face up; reading the three rolled Stockpile cards before the re-roll question; asking before unsaved deck-builder work is dropped; picking the two chosen Stockpile cards in the builder.

## 0.4.0 (12-21, NetRunner, GEM-343): Gandor's v0.3.2 rules and data, and 21 more cards run in full

Built on RADFALL_cards_core_v0.3.2_GAN.json and decks_eight_GAN_v1.1.json. The card file now carries a "rules" block; the game reads its numbers from there, so the next ruling on them is a data change.

- **The Citadel Stands is harder.** Chief, Lieutenant, Warden and Icon in play, both Relics, Gate and Well, 20 Life, under 5 Rads, and it must stand for a full round. The table says "X's Citadel is Standing" the turn before it would win.
- **Relics need a bearer.** No free Relic until your Chief, Lieutenant or Warden is in play. It goes onto them (first Relic to the Lieutenant, second to the Warden, or you are asked).
- **Relics can't be destroyed for being rusty** (Dredge Warrant, Miri's Scale Knife). **Gear is Seized at 2 Rust**; Rigs and Outposts at 3.
- **The Stockpile** is the new name of the Vault, everywhere a player reads. **Road-weary** is the word for a survivor that has just arrived. Glass's resource is **Glint**.
- Paralegal's renames and the three home Sites came in with the file.
- **Now running in full (380 of 520, was 359 on this file):** paid uses on Sites and Outposts ("Use: Pay {2}: make 1 Shard", Purge, a Key once a game, Jam from Red-Ox Works); "the next card you cast gains Echo" (Wire-Harpist Ilse, Nell's Copper Baton, The Relay Mast) and Anthem of the Mast with its cap of three; the first-Tactic tax (The Thousand-Pane Colossus, Dead-Air Monk); Rust Flats; Shelf Walker; Prism-Etched Relay; Red Rot Spreads; Geiger Scrubber, Mass Decon and Purge the Cisterns; Terraformer; Doomsday Archive; The Long Walk Out with its extra turn.
- The deck builder, print sheet and how-to page follow the new names and rules.

Still simplified: rulings 3, 4, 5, 8, 10, 12 to 17 below stand. Ruling 6 and 9 are now Gandor's rules.

## 0.3.0 (12-21, NetRunner, GEM-343 stretch goals)

- **Deck builder screen** ("Build your own deck" on the welcome). Pick a faction; the list shows its cards and the no-faction ones, by type. Click a Citadel slot, then a card, to fill it. Click a card to add it to the fifty, click a line in the deck to take one out. The Citadel weight, the two-copy limit and the deck size are checked as you go, in red. Save writes radfall/data/decks/my_<faction>.json and the deck appears on the welcome as "(yours)".
- **Print sheet:** print/RADFALL_new-cards_print-sheet.html, the 120 Glass, Rust and Choir cards, nine to a letter page at poker size with cut lines. tools/make_sheet.py prints any faction.
- **HOW-TO-PLAY.md:** the game in three minutes, with the eight factions in a line each.
- No rules changes from 0.2.0. The hand-play file from 0.2.0 still replays.

## 0.2.0 (12-21, NetRunner, GEM-343): eight factions

Built on Gandor's v0.3 data: RADFALL_cards_core_v0.3_GAN.json (520 cards) and decks_eight_GAN_v1.json. No faction is named in the code; the game reads the file's factions list.

- **All eight Citadels are on the welcome and play:** Hollow, Road, Spire, Ring, Glow, Glass, Rust, Choir, each with Gandor's starter deck.
- **Shards (Glass).** Cards make Shards, six at most. Break one for Dig 1 whenever you could cast a Tactic. **Shardcast N:** cast the card by breaking N Shards instead of paying, in your Main step, when attacked, or after blocks.
- **Jam (Rust).** Rust counters go on Gear, Rigs and Outposts, never Sites. Each one adds 1 to Equip, Crew and Use. Three or more and it is Seized: no bonus, no use, no crew. **Scrub** one off for {1} in your Main step. What is left of a Purge after your Rads scrubs Rust off your own things.
- **Echo (Choir).** A card with Echo leaves its effect waiting; it happens again at the start of your next turn with new targets, then "whenever an Echo of yours repeats" lines fire. One waits; a new one replaces it (two with Cantor Nell).
- Gear now passes its bearer's attacks, hits and deaths to its own lines (Orrin's Mirror Key, Bramwel's Ox-Goad).
- Survivors and Outposts that add a resource (Sap-Tapper, Seam Welder, Fuel Depot) pay costs like Sites.
- Signal Mirror Tower's "attacks alone" line runs. So do about twenty plain-text lines for the new factions (lose Life, Jam everything, clean Rust, destroy rusted kit, and so on).
- 520 cards load. 364 run in full; 156 play as everything but one line. UNSUPPORTED.md lists them.
- Card text is Gandor's own words as written: "Use:", spend, spent, ready.
- Welcome shows eight Citadels in two rows. The table shows Shards, a waiting Echo, Rust counters and SEIZED.
- The rival Jams Relics first, scrubs what matters, and uses Shardcast.

Rulings this version had to make, on top of the twelve below:
13. **Shardcast at Tactic speed** means the three windows the table has: your Main steps, when you are attacked, after blocks.
14. **Purge and Rust:** Rads come off first, then Rust, most-rusted thing first. The player is not asked to split.
15. **Echo and "this":** an Echo that says "this gets..." does nothing if the card has left play; everything else repeats.
16. **The chosen two Vault cards** are not in the deck file, so every deck takes Old-World Medkit and Signal Jammer.
17. **Seized mid-fight:** a Rig Seized while crewed stops being a survivor at once.

## 0.1.0 (12-21, NetRunner, GEM-343): the first playable model

**You can play a whole game**, against the rival or two on one screen, in a window or on a text table.

What is in:
- The full turn: Ready, Upkeep, Draw, Main, Fight, second Main, End. One Site a turn. Hand size seven.
- The Citadel: Chief (Toll of 2 more each recast, returns to the Citadel), Lieutenant, Warden, two Relics (free once, lost for good if they leave play),
  Chief's Kit, Rig, Banners, Icon (once a game). Gate and Well are played from the Ground as your Site and never arrive spent.
- The Vault: Keys are 3 + d6, three rolled cards (one re-roll if they cost more than your Keys) and two chosen, open only while your Chief is in play.
- Rads, Debt, Rigs and Crew, Gear and Equip, tokens, Scrap, and the keywords Hardened, Outrider, Spotter, Aloft, Glow, Irradiate, Salvage, Rooted, Debt.
- Every way to lose: 0 Life, 10 Rads, 15 combat damage from one Chief, drawing from an empty deck. And The Citadel Stands.
- Answers: a Tactic or Plan can be cancelled by a counter (Signal Jammer and its kin); you get a window when attacked and after blocks.
- All 400 cards load and can be played. 264 run in full. 136 play as everything except one line, which the card shows in red; see UNSUPPORTED.md.
- Factions, resources, basic Sites, decks and colours are data. A new faction is a file. Proved by a test that drops in a sixth.
- The studio welcome: Story-heavy (35 Life, one free mulligan), In the thick of it (30), Master (25); then your own dice or the game's.
- A rival that only ever picks from the legal plays the rules offer. It plays a Site a turn, builds its Citadel, holds blockers back when it is in danger, and swings when it is ahead.
- Install-Game.cmd looks through every Python on the PC for one that has pygame, tries to add pygame if none has, and falls back to the text table if that fails.

Rulings this model had to make (for Gandor and Clock to keep or change):
1. **Words on the table.** "Spend" and "Ready" replace the card file's tap symbol and tap wording everywhere a player reads.
2. **Seats are named for their faction** ("Hollow plays Terrace"), so the log reads right in hot-seat and against the rival.
3. **One blocker for each attacker.** No ganging up yet.
4. **Attacks go at the player.** Attacking an opponent's Icon is not in yet.
5. **When Tactics can be cast:** in your own Main steps, when you are attacked, and after blocks. A cast can be answered only by a counter.
6. **A Relic cast while its bearer is in play goes straight onto them** (first Relic to the Lieutenant, second to the Warden). Otherwise it waits and you Equip it.
7. **Gear abilities need a bearer.** A rifle on the ground shoots nothing.
8. **Vault pools:** each player rolls from the whole 30-card Vault Deck, less cards of other factions. Two players can roll the same card.
9. **A stolen Relic** still counts as its owner's for "lost for good", and blocks its owner's Citadel from Standing while someone else holds it.
10. **Sixty turns** (thirty rounds) and nobody down: the higher Life wins. A guard against endless games, not a rule.
11. **Starter decks** are the game's own: Gandor's two sample Citadels for Hollow and Road, the deck builder for the rest. They go when GEM-345's lists land.
12. Haul and Toll are printed but not enforced.

Known and not fixed:
- The window has no card art or frames yet (Codez's frame kit is ready to wire in). No sound. No save in the middle of a game.
- Balance is as the cards and these starter decks fall: see review/SOAK_400_bots.txt.
