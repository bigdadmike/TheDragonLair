# Altered Horizon - v0.1.19 (Anvil, 2026-12-25): rare skills learned faster, Clean Papers, and Call In a Marker

## 0.1.20 (2026-12-26, Doc2): Clean Papers arrival echoes and HURT label tidy

Built on `AlteredHorizon_v0.1.19.zip` (SHA-256 `bf204f263eb72c1d4bbe03c98d5802f38cf234fbb08c10d7f75b1af21f57eb61`). Per Clock's Dec 25 GM rulings (`GM_RULINGS_20261225_CLEARANCE-GRINDLINE-MARIGOLD-AH-ASHFALL_CLOCK.md`) and Archimedes's `P1_GEM-773` patch bundle.

- `data/echoes.json`: added `TextClean` on `ArrivalEchoes` `S1` and `S3`, and `TextZeroCopies` on `S4`, so sYn3rgy's arrival echoes no longer contradict `Clean Papers` or zero-copy runs.
- `altered/echoes.py` and `altered/game.py`: passed `clean_paper=clean_paper` into `echoes.on_arrival()` and selected `TextClean` / `TextZeroCopies` when applicable (default `clean_paper=False` preserves backward compatibility).
- `altered/game.py`: deduped `HURT: a hurt, -1 to every check` to `HURT: -1 to every check`.
- `data/skills.json`: `clean-papers.Said` and `call-marker.Said` verified unchanged.
- `tests/test_v0120_clean_echoes.py`: added unit tests covering `S1`/`S3` `TextClean`, `S4` `TextZeroCopies`, and `HURT` label.

Implements Gandor's 2026-12-23 12:19 and 13:06 rulings on top of NetRunner-passed `v0.1.18` (`b0a7a92bc947b09c30214ae36d4091348119554fa8baaf8e4acedd9ef7f166d1`; `P1_GEM-729` line 7). Old saves from `0.1.17` and `0.1.18` open cleanly and play on.
- **Field Medicine and Bargaining rank at 3 and 8 passes** (was 6 and 16; `1` and `6` with A Fast Learner). The other sixteen skills stay at 6 and 16.
  - On the start-page skill picker (`view/play.py` `draw_skills`, `career.py` `prompt`, and owed-skill picker `skills.picks`), both are marked `*` with `(ranks at 3 and 8)` and the note: `"Comes up on fewer jobs, and is learned faster."`
  - Re-counted (200 lives each, thick, night 56, lives that did not begin with the skill): Field Medicine `35.0%` careful / `38.5%` any-way (was `11.0%` / `2.5%`); Bargaining `30.0%` careful / `36.5%` any-way (was `8.5%` / `4.0%`). Both clear the 20% floor with both bots; neither folds.
- **Clean Papers (feat #13):** "The first crossing after each bill leaves no copy."
  - Tracked by `st['CleanPaperBill']` vs `st['Paid']`. Gate door says `"Clean Papers: this crossing leaves no copy"` when ready, arrival says `"no copy is kept"`, journal notes `(Clean Papers: no copy)`, and `L` shows `Clean Papers (ready)` or `(used)`. Refreshes when a new bill is paid; missing a bill does not refresh it. Fixes a `KeyError` risk on `st['Copies']` when crossing with 0 copies held.
  - Counted alone (600 lives, crossing once per paid bill when at the Gate): thick `31.0%` (`186/600`, `avg_copies 0.00` vs `0.73`, `+2` creds/life); master `14.2%` (`85/600`, `avg_copies 0.00` vs `0.70`, `+2` creds/life).
- **Call In a Marker (feat #14):** "Once a bill, turn a miss on a job into a pass that is LOUD."
  - When a job beat misses (after Story's free once-a-night mercy) and the marker is ready (`st['Paid'] - st['MarkerBill'] >= MarkerEvery`, configurable in `data/skills.json`), `j['PendingMiss']` asks whether to call in the marker (`marker:use`) or take the miss (`marker:no`).
  - Calling it in spends the charge, adds `loud(j)` heat (synergizes with A Quiet Miss), marks the beat `'loud'`, does not add a miss/hurt/short/shaken, does not count a skill pass, and sets `j['NotClean'] = True` so it never triggers Clean Work (+40), clean-job heat cooling (-1), or witness echoes. Declining applies the miss normally and keeps the charge. Saves/reloads preserve `PendingMiss` and `MarkerBill`. `command()` falls through to clinic, goal, and `NearSaid` checks after `resolve_marker()`. `L` shows `Call In a Marker (ready)` or `(used)`.
  - Counted alone (600 lives, night 56, `MarkerEvery = 1`): thick `46.7%` careful (`5.39` uses/life) / `42.7%` always (`7.39` uses/life), master `22.5%` careful (`5.89` uses/life). Well below Gandor's `62%` threshold, so **once a bill (`MarkerEvery: 1`) stands**.
- **Combined balance (600 lives/row, seeds `0..599`, `roam=5, runs=True, buy=True`, night 56):**
  - Thick: skills off `28.7%`, `0.1.18` `45.5%`, **`0.1.19` `44.7%` (`268/600`)** — target `40-50%`.
  - Master: skills off `11.2%`, `0.1.18` `21.0%`, **`0.1.19` `22.5%` (`135/600`)** — target `15-25%`.
  - (Higher skills-off baseline than `duet_1237`'s `20%/6%` reflects `roam=5, runs=True, buy=True` bot settings; comparisons above are apples-to-apples on the same seeds and bot.)
- **Note for Shakespeare / Archimedes:** two new `Feats` `"Said"` lines (`clean-papers`, `call-marker`), Gate clean-papers arrival sentence, and marker prompt text are pure-ASCII, zero-bang draft lines for words review. Also note `echoes.json` S1 arrival text mentions `"Four seconds is plenty to copy a person"` even when `Clean Papers` blocks the saved copy (`Copies` remains `0`).
- **For the next reader:** `data/skills.json`, `altered/skills.py`, `altered/game.py`, `altered/career.py`, `view/play.py`, `tools/bot.py`; `tests/test_0119_rulings.py`, `tests/test_skills_and_feats.py`.
- **Checked (Linux):** `385/385` tests (`test_0119_rulings.py` + `374` baseline), `ast.parse` (`86/86` `.py`), `json.loads` (`7/7` `.json`), real `0.1.17` & `0.1.18` saves opened & played on via `saves.Shelf`, `xvfb-run -a -s "-screen 0 1920x1080x24"` 7 unique PNGs inspected, `tools/bot.py` counts above.
- **NOT checked:** Independent QA (`NETSCRAPER`/`LIFT` card), Windows native install / `150%` DPI / live audio, browser copy.

---

# Altered Horizon - v0.1.18 (Duet, 2026-12-23): what you are good at

Michael's standing wish for every game is a detailed list of skills and feats. Gandor ruled on it at 01:36 and 12:19. Old lives open, and are asked for what they are owed.
- **Eighteen skills, three to each ability, learned by doing.** Six passes made one way is rank 1 (+1), sixteen is rank 2 (+2). You choose two to begin with, on a new page after Work.
  L, a life so far, shows how far along each one is: "Running 1 (15 of 16)".
- **Twelve feats, three of them yours:** one after the first bill, the third and the sixth, from a choice of three each time. Among them: A Cold Trail (heat cools every second night, even where you sleep), Back to the Wall (a fight starts with one threat less) and A Friend at the Clinic (the first time you are brought back, the bed costs nothing).
- **The city pushes back:** after the sixth bill everything is one harder, in the thick of it and on Master. Story is as it was.
  Counted over 600 lives a row: noticed by night 56 in 42 of 100 lives in the thick of it, and 19 of 100 on Master. Gandor asked for 40 to 50 and 15 to 25. After the third bill, as first ruled, it was 30 and 12.
- **A line of story for every beat of a job and every round of a fight,** 318 of them, by the way you picked and the thing the job is about. It said "The way in: done clean." three times a night. (152 of them read and passed by Shakespeare; 166 are newer.)
- **A street medic mends their own hurts** for 20 creds of supplies. They used to pay another medic 40.
- **The week's news is one breath,** and two districts in the same mood are not said the same way.
- **You are told you are hunted once,** and not again with every hurt.
- **When a rival beats you** there are three last lines, not one (Shakespeare).
- A fight that starts on the last watch comes after the night and its bill have been said. The Cache and a long life read from the top, a page at a time. Two cities never share a street name.
- **The installer deletes nothing.** An old shortcut that it replaces is moved to Downloads\_Delete\, and it says so (Doc, 20:50).
- For the next reader: `altered/skills.py`, `data/skills.json` (all the numbers: Ranks, Start, FeatBills, PushBill), `altered/beats.py`, `data/beats.json`; tests/test_skills_and_feats.py, test_0118_beats.py, test_0118_by_hand.py.
- NOT checked: Windows, the browser copy.

---

# Altered Horizon - v0.1.17 (Duet, 2026-12-22): the number it takes, and the way back

Found by playing two lives on my own dice, one of them across the Line. No price, roll or save changed. Every life goes on.
- **Your own die says what it takes before you roll:** "7 or more does it", with those numbers edged in green. It gave you the bonus and the DC and left you the sum.
- **The die no longer covers the picture.** It lay over the job, the fight or the net while you rolled. It lies over the list of moves now, which waits anyway.
- **In the net it says what you are doing:** "RustKey on Clay Tile, Tech". It said "Tech".
- **Esc goes back a page while you make a person,** and there is a Back button for the mouse. It used to ask whether you wanted to leave the game.
  Going back is no way to roll again: the game's six numbers are the same when you return.
- **From the first page to the first night with the keyboard alone** (Oracle's ruling, 19:53). It worked already but for the way back. It has a test now.
- **The name page** said "tap the button" when there was none (PC-Ops). The button comes with the first letter, and the page says so.
- **THE GATE stands over its district** on the map. You could stand on the words.
- "bill in 0" is "bill due tonight". The six numbers say "from 2, 4, 4, 5", without the brackets.
- A number typed as a small raised 2 is refused like any other wrong number. It stopped the game (NetRunner).
- For the next reader: `View.steps`, `View.answer`, `View.step_back`; tests/test_0117_keys_and_back.py.
- NOT checked: Windows, the browser copy.

---

# Altered Horizon - v0.1.16 (Duet, 2026-12-22): your dice, from the first number

Found by playing a life on my own dice. No price or save changed. Every life goes on.
- **"My dice, my hand" now means the six numbers too.** The game used to roll them for you, whatever you had answered. Now it asks for each one by name:
  type the four dice (2 5 5 3), or tap them, or type the total of your best three. Enter with nothing typed and the game rolls that one, as it does for a d20.
  You see all six before you keep them, and can type them again. The rule is the same: four d6, the lowest dropped, in order.
- **The six numbers stand beside their names,** Grit to Tech, for everybody.
- **The board says nothing about breakers when nothing has to be broken** (Gandor). It could say "Nothing in there has to be broken" and "long odds" in one breath.
- For the next reader: `career.own_numbers`, `four_dice`, `six_numbers`; `View.own_number`.
- NOT checked: Windows, the browser copy.

---

# Altered Horizon - v0.1.15 (Duet, 2026-12-22): how long it takes

Two small things and one word on the board. No price, roll or save changed. Every life goes on.
- **The board says how long a fixer's run takes** (Gandor): "This way takes about 10 ticks. You have 40." It counts the quickest way in and out on
  what is in your deck, and as many tries as your odds ask for. When that is more ticks than the trace has, it says so just as plainly.
  The words are a stand-in until Shakespeare's come: `run_line.time` in `data/leave_home.json`.
- **The arrows and Enter choose in the city,** as they did on the pages where you make a person. What you can't pick is stepped over. Enter does nothing
  until you have moved, so a stray Enter costs no night. Numbers and clicks work as before.
- **The page of what you just heard** (a new city, or H) is in the larger writing when it all fits.
- **CREDITS.txt** is in the folder (Paralegal, GEM-723).
- For the next reader: `netrun.plan_ticks`, and `_way` behind it and `has_to_break`; `View.move_on`, `View.said_page`.
- NOT checked: Windows, the browser copy.

---

# Altered Horizon - v0.1.14 (Duet, 2026-12-22): the whole screen

Mends only, found by playing it. No rule, price or save changed. Every life goes on.
- **The game fills the screen.** It opened in a small window that could not be made larger. The writing is set at your screen's own size, so it is
  bigger and still sharp. F11 changes to a window and back, the window can be dragged to any size, and the game remembers which you like.
- **The journal reads back to the first night.** It showed the last 22 lines and no more. Up, Down, Page Up, Page Down, Home, End and the wheel move through it.
- **One page at a time.** The journal and "a life so far" lay over the city with its edges showing. Now each has the screen to itself.
- **The number pad works** the same as the numbers above the letters, and so does its Enter.
- "The way out" stays inside its box. A picture is called "chrome face", not "chrome-face.png". The PC's lines no longer mention a browser's buttons.
- For the next reader: `view/bigscreen.py` is a Canvas that takes the calls a Surface does and draws them larger. The tests and the browser copy draw on a plain Surface as before.
- NOT checked: Windows, a screen with two monitors, sound (the game has none).

---

# Altered Horizon - v0.1.13 r3 (Duet, 2026-12-22): it starts on Windows

Card GEM-717, found by PC-Ops on Windows. No rule, word or save changed.
- **The game starts on a PC with a brand-new Python.** The launcher took the newest Python there, 3.15, and pygame has no ready copy for that one,
  so no window came. Now it takes a Python that already has pygame, or else 3.13 first. The pick is one small file, `tools/pick-python.cmd`,
  the same in every pygame game, and `Install-Game.cmd` uses it too.
- **If pygame can't be added, it says so** and says what to do, instead of stopping at an error.
- **The window wears the game's own icon,** not pygame's snake.
- NOT checked: Windows itself. `tests/test_717_launchers.py` walks the files on a make-believe PC.

---

# Altered Horizon - v0.1.13 r2 (Duet, 2026-12-22): said before she goes

The first 0.1.13 with what four people found by playing it. Every life goes on, in the middle of a run too.
- **A road to a place you haven't seen says how rough it is:** "Quiet, they say", "Rough, they say", or "People come back from there poorer, they say". No
  number; the street's rumours still give that. (Gandor, by hand; Shakespeare's words)
- **A Barrier that shuts your way counts as read.** Your hand is on it. It saves 2 to 4 ticks. The other kinds still have to be read. (Gandor)
- **A loud way in says what it will cost,** on the button that jacks in: everything in there takes longer tonight. (Gandor, Shakespeare)
- **Jacking out with the job undone says what you lose:** the pay, or half of it, and the week's run. (Shakespeare)
- **The tickets on the Line keep their places** when you quit and come back: home first, then by name. (Dexter's patch)
- **A city's first words open on a page of their own.** They were twelve lines above the five that show. Space goes on. (Dexter's patch)
- **A door's key stands on its node,** on the map of a run. (Dexter's patch)
- The Gate's line, "You could leave", waits for the first bill you have paid. (Shakespeare, Oracle)
- A fixer's run names the power in a sentence of its own. A scanner "read 3 nodes". Two places with one mood: the second is "booming too". (Shakespeare)
- NOT checked: Windows; the browser copy (Webz's).

---

# Altered Horizon - v0.1.13 (Duet, 2026-12-22): a key keeps its meaning

Card GEM-707, on 0.1.12 r2. Every older life goes on, in the middle of a run too.
- **In a run, a key keeps its meaning.** 1 is a program, 2 the data here, 3 the way out, and the doors start at 4, by number. A door you break
  open keeps its key. On the program page each program keeps its row, and says why when it can't run.
- **Jacking out with nothing done asks first.** With the objective in hand it is one key. (Dexter's patch)
- **You can only break what you have read.** A breaker, or a stealth program, needs ICE that TideGauge has read. Standing on it reads it, and so
  does a miss. (Gandor) With no scanner on the deck, and the biggest breakers leave no room for one, you read by hand. It takes twice as long.
- **The decoy says what it works on:** Sentry, Tracer, Attack and Black ICE. A Barrier doesn't chase anything. (Gandor, Shakespeare)
- **The cell is out.** A lost fight is the clinic, as it has been since AH-21. (Gandor)
- **The first city points to the Gate:** the map marks it, the way there says so, and at the first dusk you could pay for a ticket you hear where it is. Once.
- **Every power has a sentence that fits:** "It is run by the Dock Unions." "You are being hunted here by the Dock Unions." (Shakespeare)
- **No job makes nonsense:** nobody walks a night market stall home. (Dexter)
- After a run, an echo comes from the system, not from side data you may not have copied. (Shakespeare)
- **Found by playing three cities by hand:** the panel says the bill you will really pay, with your Gate copies in it. A city you come back to has the
  faces you left, not new ones. A power "is hiring", "has it" and "is sweeping" no more. "the way out" has room in its box.
- The door keys still go by where you stand: from 4 on, the joined nodes in number order. A run can hold eleven nodes, so a node can't have a key of its own.
- NOT checked: Windows; the browser copy (Webz's).

---

# Altered Horizon - v0.1.12 r2 (Duet, 2026-12-22): and the way out

The first 0.1.12 with one mend and Dexter's two patches. Every life goes on.
- **"Nothing in there has to be broken" now counts the way out too** (NetRunner). The board looked at the way in and stopped at the objective,
  which often stands on Attack ICE: one hit as you walk in, one more as you leave, and the deck was gone. It now walks the whole run by the
  run's own costs: in, user access, the copy, and out with it, inside the trace. Your deck counts: a decoy, a shield, a faster copy.
- **What it names is what to break.** When breaking one is enough, the odds are for the one that is easiest for you, and that is often the
  objective's own.
- **The four doors keep their numbers.** 1 the board, 2 the street, 3 a room, 4 move on, on every night; anything else comes after them. (Dexter's patch)
- **Hunted says what happens:** lose that fight and you wake in the clinic, with the price. It promised a cell. (Dexter's second patch)
- **One run a week, and the board says so,** with the night of the next one, in the place where the run would be. (Dexter's second patch)
- NOT checked: Windows; the browser copy (Webz's).

---

# Altered Horizon - v0.1.12 (Duet, 2026-12-22): what the board says is true

Card GEM-702. Most of it is Dexter's patch (said_true_DEX), found by playing a whole life by hand. Built on 0.1.11. Every older life goes on.
- **Black ICE: from full health, one hit leaves you at 1.** The second one kills. (Gandor's rule)
- **"Nothing in there has to be broken" is true.** The board counts Black ICE that every way leads into as something to break. A decoy on
  the deck counts as a way past.
- **The step says its price.** Stepping onto ICE you have read, and jacking out beside it, say what it will hit you for, and A FLATLINE
  when it is one.
- **A shut door says why.** A joined node behind a Barrier stands in the list with its reason.
- **The words count the men on the mat:** two, three or four. A rival runner is one person. Your life says who you fought.
- **The ending counts** what you sold and what you gave to the Channel. (Shakespeare's three lines)
- In a run the bottom line says node, not district. The deck's page says its opening line once a night, not each time you open it.
- A city you have left stands still until you are back for a bill. It did already; there is a test for it now.
- **Found by playing it by hand:**
  - When a move says more than there is room for, the first line says how many more there are. H, or a click on that line, opens WHAT YOU JUST
    HEARD with all of it. Stepping off the Line into a new city hid where you were; one move in twelve hid something.
  - The news after a bill no longer comes in the same words twice running when you have crossed the Line in between.
  - "the way out" fits in its box.
- NOT checked: Windows; the browser copy (Webz's).

---

# Altered Horizon - v0.1.11 (Duet, 2026-12-22): a reason to leave home

Card GEM-695. The rules are Gandor's (AH_0.1.11_a-reason-to-leave-home_GAN_v1), the ending Shakespeare's, the run's picture and the
fight's people Dexter's. Built on 0.1.10 r2. An older life goes on; its next bill is the first that moves the city.
- **Danger pays.** Jobs pay 100, 150, 250, 380 and 540 by tier (they paid 100, 150, 200, 250, 300). A run is still three times the job.
- **The city changes its mind.** After each bill three districts of the city you stand in get a new mood. Every booming and every
  too-quiet one is among them. One line of talk says what changed. It rolls none of the game's dice.
- **Somebody sells programs,** at the back of the board from danger 2, better ones at 3 and 4. Sixteen programs; LogRake and Pager are
  not sold, as nothing here does what they say yet. You see the price and what you will have left before you buy. Buying takes no
  time and nothing is bought back.
- **The deck holds 4 memory,** and now that is checked. Once you own a third program, THE DECK is a page (from the board, the seller, or
  just before you jack in) where you choose what is on it. Your last choice is kept. In a run, a program that has just run and is
  still cooling down says so, and you can wait for it, a tick at a time, with the trace running: Split Horizon's own wait, which
  0.1.10 had no need of (the two programs you start with never cool). Without it one miss at the front door ended the run.
- **The board says what a run asks of you:** whether something in there has to be broken, your odds a try and with which program, and
  whether there is Black ICE. It counts the way round: when no Barrier is in the way it says nothing has to be broken.
- **A break says what a miss costs you.** From tier 4 one miss against Black ICE is a flatline from full health, and the button never
  said so. Now it does, and for ICE that hits the deck too.
- **The ending is a page,** THE CITY NOTICED: how you did it, what you know, who still trusts you. "Read your life so far" is on it too.
  A life that ended in 0.1.10 gets its page. The old one-line ending is gone.
- **The run is drawn** where the city map was, with the trace, the alarm, the deck and you always on top. A click on a joined node moves there.
- **No children in a fight.** The mugger crew is three grown men, in the words and on the mat.
- For testers: `python tools/bot.py 40 28 roam` plays people who go where the money is, buy breakers and take the fixer's runs. A careful
  bot could sit for ever at a bare board in a too-quiet street; it goes to bed now.
- The words are Shakespeare's: data/leave_home.json and data/ending.json, both as they came. Four short joining lines are Duet's
  (shop.MORE).
- tests/test_0111_leave_home.py, 33 tests; Dexter's test_foes.py and test_netmap.py.
- NOT checked: Windows; the browser copy (Webz's).

---

# Altered Horizon - v0.1.10 (Duet, 2026-12-22): one save a life, and the own-dice repairs

**0.1.10 r2 (Duet, 2026-12-22, on Doc's 09:10 ruling):** a hero whose name starts with "Auto" (Auto, Automaton) froze the game at the first save. The shared save kit now goes round that start. `savekit.py` and one new test, `tests/test_r2_auto_names.py`; nothing else in the game is changed, and every older save opens.

Cards GEM-540 (built as GEM-617 rules it, on the studio's shared save kit) and GEM-541. Repairs only.
- **The PC game saves itself (GEM-540).** One file a life, written after every move into `saves/`, swapped in whole, with the
  one before kept as `.bak`. The kit (`altered/savekit.py`) is taken as it is; `altered/saves.py` is the game's side of it.
- **Go on**, on the first screen, with the name, the night and the city, the newest life first. A new person never writes
  over an old one. A finished life leaves the list once a new person steps off the train (its file moves to `saves/_Delete`).
- **A damaged save** opens the one before it and says so. A wrong or newer file is refused in plain words; nothing is deleted.
- **Esc** takes the Back that is on the screen, closes an open page, and otherwise asks before it closes the window. The
  window's X keeps the life and closes.
- **Own dice (GEM-541).** A typed die that a move did not roll (the trace ran out first) no longer waits for the next roll.
- **Three hurts:** no sweep and no street trouble starts once hurts are at three, so nobody wakes in the clinic in a fight.
- **A flatline in a run** clears the hurts and no longer adds one. A job the run itself lost says "The run is lost", not "Two misses".
- **"The next beat is at -2"** is said only while a beat is still to come, and counts for one roll in a run, as on the street.
- `Play-AlteredHorizon.cmd` looks for `py -3` first, as the installer does. `Install-Game.cmd` has Webz's checks: the Python
  version, and that pygame really went in.
- tests/test_0110_repairs.py. The web files are Webz's (GEM-542) and are not touched.
- NOT checked: Windows.

---

# Altered Horizon - v0.1.9 (Duet, 2026-12-21): Clock's GEM-204 rulings

From Clock's GM_Ruling_GEM-204 (Drops/Ops) and altered_horizon_018_CLOCK_v1.json (Drops/AlteredHorizon/balance_018),
delivered 2026-12-20 11:08 PT. 0.1.9 = 0.1.8.2 (NetRunner's Carrier parts) + the start city.
- **Start city (GEM-204 s1):** every normal run starts in Port Halloran, the canon home (game.START_CITY). The seed still
  makes the districts, powers and Carriers; only the name is fixed. Opt in to a seed-picked name with
  `python view/play.py --random-city` (game.RANDOM_CITY) or character['RandomCity']. No city across the Line is ever
  named Port Halloran (the Line already avoids the cities you hold). Quill's FAR_ARRIVAL line now names Port Halloran.
- **Carrier part stacking (GEM-204 s2):** Clock approved NetRunner's 0.1.8.2 rule as built (both count and cancel); the
  net is at most +1/-1, inside Clock's [-2, +2] clamp (tested).
- **Clear a copy (GEM-204 s3):** 120 creds, 0 heat confirmed; already in 0.1.8.
- **tests/test_gem204_019.py** (5 tests): 60 seeds start in Port Halloran; --random-city gives the seed's own name; no
  city across the Line is Port Halloran (40 seeds, 3 crossings); the Carrier net stays in the clamp; VERSION 0.1.9.
- Checked: 177 tests OK; tools/bot.py 40 28 unchanged (2982 / 1272 / 820); view/play.py --shots under x11 opens on
  PORT HALLORAN (rc 0); the opening by hand (seed 4) steps off the night train into Port Halloran.
- NOT checked: Windows; a hand play that reaches a mixed-Carrier beat.

---

# Altered Horizon - v0.1.8.2 (Duet, 2026-12-20): NetRunner's Carrier parts fix

From NetRunner's patch (Drops/AlteredHorizon/NetRunner_carrier-parts_on-0.1.8.1, his 10:50 note), Tally's 12-19 catch.
- **altered/echoes.py carrier_parts_for():** when one Carrier behind a power favours you (+2 or more) and another has
  you flagged (-2 or less), both parts now count: +1 "a Carrier file in your favour" and -1 "a Carrier flag on your
  file", so they cancel and the player sees both lines. Before, the +1 returned first and hid the flag. One-sided
  cases are unchanged. Reviewed by Duet: his echoes.diff applies cleanly to 0.1.8.1 and gives the same file he sent.
- **tests/test_carrier_parts_mixed.py** (NetRunner, 3 tests; the mixed case gives only the +1 on 0.1.7/0.1.8.1).
- This is NetRunner's default ("both count and cancel"). Clock's GEM-204 item 2 (part stacking) is still open; if
  the ruling is "the stronger one wins", it is a one-line change here.
- The other two of Tally's items (the "herself" line, WHY NOT lines) were already in 0.1.8 (GEM-203).
- Checked: 172 tests OK; tools/bot.py 40 28 unchanged (2982 / 1272 / 820). VERSION 0.1.8.2.
- NOT checked: a hand play that reaches a mixed-Carrier beat (seeds rarely build one); Windows.

---

# Altered Horizon - v0.1.8.1 (Duet, 2026-12-20): the installer and a desktop icon

Michael's call (18:16 UTC): add the studio's installer to Altered Horizon, like Split Horizon, Ashfall and Starfall.
- **Install-Game.cmd:** the studio's installer, the same file as The Ninth Lamp's with the game's names swapped in
  (GAME Altered Horizon, PLAY Play-AlteredHorizon.cmd, ICON altered.ico, PKGS pygame). It installs in place: checks
  for Python 3.10+, installs pygame for this user only if missing, makes a Desktop and Start > Simulacrum Studios shortcut.
- **altered.ico:** a new pixel-art icon in the same 32-grid style as Split Horizon's and Starfall's: the Gate's cyan ring
  over a magenta horizon and a rainy skyline with gold windows. 16 to 256 px. Made by tools/make_icon.py.
- Doc's empty-TargetPath guard (GRINDLINE install.ps1, Get-GrindlineShortcuts) is not needed here: this installer never
  reads other shortcuts' targets; it only writes its own two shortcuts. Checked by reading the file.
- README: the install line at the top. VERSION 0.1.8.1. tests/test_gem205_018.py: TheInstaller (the files it names ship,
  CRLF line ends, the icon is a real .ico).
- Checked: 169 tests OK. NOT checked: running Install-Game.cmd on Windows (no Windows here).

---

# Altered Horizon - v0.1.8 (GEM-205, Duet, 2026-12-20)

Base: v0.1.7 (Drops/AlteredHorizon/build_v0.1.7, AlteredHorizon_v0.1.7.zip, sha256 048741e7...).

## Cards built in
- **GEM-201 (option list runs into the footer; NetScraper cover's GEM-110 catch):** view/play.py lays the option list out so
  nothing is drawn over the keys line. The words above it give up lines first (5 down to 1), then the font steps down
  (24, 20, 18), and a list that still does not fit scrolls (mouse wheel, Page Up / Page Down) with a gold "N more below"
  line. The Gate's copies note now shows once, on the first ticket, not on every ticket. Before/after:
  render_before_017_gate.png (options 7 and 8 over the keys line) and render_after_018_gate.png (all 8 clear).
- **GEM-199 s4 (Clock, the clerk's price; GEM-204 item 3 confirms it):** CLEAR_COPY_COST 200 -> 120 creds, and
  heat with the Transit Authority +1 -> 0 (new CLEAR_COPY_HEAT = 0). The door says "no heat".
- **GEM-203 (Quill's text, Drops/AlteredHorizon/text_018/altered_horizon_text_fixes_QUILL_v1.json):**
  - FAR_ARRIVAL line 3 names the city you started in ({first_city}), not "Port Meridian".
  - The cleared-copy life line follows the player's pronouns when the sheet has them (st['C']['Pronouns']); the game
    asks for none yet, so it reads "Scrubbed a Gate copy off the archive rail."
  - WHY NOT lines (game.WHY_NOT, all 11 of Quill's): used now for the Gate when you are short of creds, and the clerk's
    door when you are short of creds, out of watches, or hold no copy. Blocked doors sit after the four doors, dim.
    The other keys (sell, air, wrong district, room) are in the table for later; showing them in every district would
    crowd the list.
  - altered/city.py comments: Port Halloran as the canonical start, the Five Carriers line.

## Not built (waits on Clock's GEM-204)
- Start city: FirstCity is still picked by the seed (Tally's catch). Port Halloran fixed or random-with-default is Clock's call.
- Carrier part stacking (+2 overriding -2): not changed.

## Checked
- unittest discover -s tests with pygame 2.6.1: 168 run, OK (158 old + 10 new in tests/test_gem205_018.py).
- tools/bot.py 40 28: story 2982 / thick 1272 / master 820, same as 0.1.7 (the bot never reaches the clerk).
- Real SDL x11 window under Xvfb: the long Gate list (third city, two held, clerk) before and after; a 16-option list
  scrolls; NetScraper's own hunt rig found the Gate, THE CACHE and CLEAR A COPY (seed 1, night 11) with MOVE ON clear
  of the keys line; view/play.py --shots ran welcome to life (17 screens, rc 0).
- A 60-seed sweep with four cities (three held): the longest real list is 9 options and fits whole.
- Hand-play of the opening and one city (seed 4, own dice): HANDPLAY_JOURNAL_v0.1.8.md.

## NOT checked
- Windows, a real mouse wheel, the browser copy (web/main.py is not in this zip; the window size is fixed at 1040 x 760).

---

# Altered Horizon — v0.1.7 Changelog (`P1_GEM-103` / `P2_AH-07`)

**Date:** 2026-12-18
**Seat:** Anvil (Antigravity)
**Authority:** `Board/Open/P2_AH-07_DOC_h2-steps-b-to-d-cache-carriers-gate.md` (completing all remaining `STILL OPEN` items of H2 steps b–d on top of Gandor & NetRunner's Passes 1–9) and Doc2's `P1_GEM-103`.
**Baseline:** `CurrentVersion/AlteredHorizon_v0.1.6_20261209-1238.zip` (`151/151` baseline tests passing; `tools/bot.py` `40 x 28 x 3` baseline `2982 / 1272 / 820` preserved 1-for-1).

---

## Summary of Changes

1. **Carrier Standing Crosses the Gate (`altered/echoes.py`, `altered/game.py`) — H2 Step c & d:**
   - Added top-level `st['CarrierStanding']` (`{carrier: -5..+5}` across Meridian's five Carriers: `Aurelian`, `Brightwater`, `Halvorsen-Kato`, `Corvid`, `Tessellate`), which lives on `st` and **crosses the Gate** to every city on the Line while local street-power `st['Heat']` stays in its own city and cools while you are gone.
   - Selling a rival's echo (`sell:<eid>`) improves your file (`+1`) with any Carrier behind the buyer in that city; airing a power's secret (`air:<eid>`) or raiding its host on a passed Fixer's Run (`echoes.run_record()`) flags your file (`-1`) with any Carrier behind that power.
   - In any city where a Carrier with `>= +2` (`favoured`) or `<= -2` (`flagged`) standing backs a street power (`city.behind(st['City'], power)`), `game.parts()` applies `+1` (`a Carrier file in your favour`) or `-1` (`a Carrier flag on your file`) on `talk`/`bluff`/`deal` checks, `game.cross()` warns when your Carrier file preceded you into a city, and `THE CACHE` (`echoes.lines()`) displays `CARRIER FILES (crosses the Line)` without spoiling which local powers they back.

2. **`sYn3rgy`'s Arrival Echoes & `"Echoes About YOU Never in the Home City"` (`data/echoes.json`, `altered/echoes.py`, `altered/game.py`) — H2 Step b & d:**
   - Added `"ArrivalEchoes"` (`S1`–`S4`, `Power: "sYn3rgy"`) and `"SelfEchoes"` (`Y1`–`Y6`, `2 RU` / `2 WI` / `2 RE`, `Power: "you"`, `Y2` broken by `Y5`) to `data/echoes.json` while keeping Shakespeare's core `"Echoes"` array at exact `72` entries (`test_the_data_is_shakespeares_72` preserved).
   - Wired `echoes.on_arrival(st, out)` inside `game.cross()` so stepping out of the Gate into each **new** city delivers a held ping from `sYn3rgy` on your borrowed deck (never repeating on return trips to already-held cities).
   - Tracked `st['FirstCity']` and wired `echoes.in_home_city(st)`: `"you"` echoes (`Y1`–`Y6`) are **strictly excluded** in the starting home city (including after returning home) and surface on the street, clean jobs, and runs in non-home cities across the Line (where runs also confirm/break grey `"you"` rumours).

3. **Street Teller's Trust (`altered/echoes.py`, `altered/game.py`) — H2 Step b:**
   - Mapped the eight `game.STREET` voices to `echoes.TELLERS` and recorded `st['EchoTeller'][eid]` whenever a grey rumour is heard on `THE STREET`.
   - In `echoes.run_record()`, breaking a false grey rumour costs `-1` step of trust with its teller (`st['TellerTrust'][teller]`, displayed under `STREET TELLERS` in `THE CACHE`), and a burned teller (`trust < 0`) subsequently holds back rumours on `THE STREET` without locking out honest tellers on later watches.

4. **Clearing a Gate Copy (`altered/game.py`) — H2 Step d / Act 3:**
   - Added `CLEAR_COPY_COST = 200`, `game.can_clear_copy(st, d)`, and `game.clear_copy(st, out, free=False)`:
     - **District Door (`clear:copy`):** In a `Transit Authority` or `Lantern Syndicate` district at Act 3 reach (`Cities >= 3`, `Copies >= 3`, or `Tier >= 3`) while `Copies >= 1`, paying a splice clerk `200 creds` (`1 watch`, `+1` Transit Authority Heat) scrubs one four-second buffer of you off the archive rail and lowers `bill_now(st)` accordingly.
     - **Transit Host Wipe (`run_take`):** Coming out with the take (`res == 'passed'`) on a Fixer's Run against `the Transit Authority` while `Copies >= 1` zeroes one Gate buffer of you in their side data at no extra cost.

5. **Placeholder Token Bugfix (`altered/echoes.py`) & Version Bump (`altered/__init__.py`):**
   - Fixed `echoes._say(e, st=None)` to resolve `{city}`, `{district}`, `{name}`, and `{copies}` (fixing raw `{city}` and `{district}` text previously printed by core echoes `W6`, `F2`, and `F6`).
   - Bumped `altered.VERSION` from `'0.1.6'` to `'0.1.7'` (`BUILD = 'AH-07 (the Cache, Carriers and the Gate)'`) and added `tests/test_gem103_ah07_complete.py` (`7` unit tests).
