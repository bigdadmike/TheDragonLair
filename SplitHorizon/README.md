# Split Horizon - the Python version

The port of the PowerShell game in `Fun\SplitHorizon` (frozen at 2.2.0-c2a; it is the reference and is not deleted).
Plan: `Fun\SplitHorizon-Modules\PORT-PLAN.md` (Doc). Engine and this folder: the team's engine seat (Sr. Coder), the only writer.
Python 3.10 or later, standard library only.

## Status 2026-11-23: steps 1 to 7 of 8 are in. The console plays the whole game, a bot plays it to each ending, and the window opens. Step 8 (the zip) is Doc's.

## SH2-38 (Duet, 2026-12-22): three small ones, card GEM-709

`BurnWords.ask_alone` in `data/crew.json` (`crew.burn_question` picks), the burnout line in `crew.cast`, and `window.valid_handle`
refuses a dash at the end. Tests: `tests/test_sh2_38.py`.

## SH2-37 (Duet, 2026-12-22): the trade net, the studio and the crossing, card GEM-703

What changed for a player is in `CHANGES.md`. For the next reader:
- The numbers are data: `Limits` and `Warehouses[].Daily` in `data/trade.json` (`Keeps` is the market's 23%), `Sequels` in
  `data/studio.json`, `BurnWords` in `data/crew.json`. The words are Shakespeare's.
- State: `Trade.Dealt` (what each market has dealt in today), `Updates` and `UpdatePct` on a release. Older saves lack them
  and open; an older program's updates are counted from its version.
- `burn n3` asks, `burn n3 yes` does it. The window asks on its own card and sends the second.
- `state.file_name` gives a save its file: the names Windows keeps get a dash.
- Tests: `tests/test_sh2_37.py`. One of them is a trader who trades all day and may not have 10,000 on day 14.

## SH2-36 (Duet, 2026-12-22): repairs, cards GEM-552 and GEM-551

What changed for a player is in `CHANGES.md`. For the next reader:
- State: `PaidNow` and `PaidBefore` (what a module has paid, so a second telling does not), `Trade.Stop.Sold` (a stop over
  a sale), `JobLevel` on the game (the difficulty a job was taken on). Older saves lack them and open; `state.load` gives a
  lost starter program back. `console._take` hands a run copies of the program records, never the catalog's own.
- Not in, waiting for Gandor (all three are in SH2-37): a daily limit or spread for goods, a limit on strength from updates (GEM-551, 3 and 4), and
  whether a Mage you play may burn a crossing.
- Tests: `tests/test_sh2_36.py`, `tests/test_no_children_in_a_fight.py` (the studio's rule for every game).

## SH2-24 (Doc, 2026-12-02): the floor's own music; the flaky test

A fight on the floor, the stairs or the way out plays its own loop: `fight` (a driving minor chiptune with drums) with
Settings > Music on, `floor` (the building's hum) with it off; `tools/make_floor_music.py` makes both (the same sound
chip as Ashfall's). `sound.snapshot` carries `Floor`; `sound.cues` returns `floor`; `window.MUSIC['floor'] = 'fight'`.
`tests/test_party.py`'s autopilot test waits by the clock (15 s), not 300 x 10 ms. Tests: `tests/test_sh2_21.py` FloorMusic.

## SH2-23 (Doc, 2026-12-02): three items off the backlog

`gear` says what counts in words (`gear.plain`; Gandor's two lines as he gave them, the rest read the key as words),
not the engine's key names. The run window is titled THE LATTICE (RULINGS 3.1). A shot or move that uses the last AP
says "Out of AP: the turn is over, and the guards shoot back." Tests: `tests/test_sh2_21.py` FromTheBacklog.
`tests/test_n11.py` line 312 now expects the words.

## SH2-22 (Doc, 2026-12-02): from my own two games (a Decker and a Gun)

`console.command` no longer prints a zero debrief when the stairwell (or a desk, or a ritual) pauses a run; only the real
end of a run has one. Test: `tests/test_sh2_21.py` StairsDebrief (replays my game as a Gun, `tests/fixtures/sh2_kade_gun_stairs.json`).
Journal: `DOC-JOURNAL_SH2-20-to-22.txt` beside the package.

## SH2-21 (Doc, 2026-12-02): hover cards in the log, the crash pad, the bots' journals

`splithorizon/glossary.py` gives a card to 146 names read from the data (programs, ICE, factions, districts, people,
deck parts, chrome, skills, crew, rivals, goods, systems); the log underlines them, hover shows the card, a click pins
it (Settings key `links`). `splithorizon/crashpad.py` paints your room at night on the While-you-slept card, rain on
the window and the deck's lights blinking. `tools/botjournal.py` has the story bot and the life bot each write a
day-by-day journal (`journals/`). Tests: `tests/test_sh2_21.py`.

## SH2-20 (Doc, 2026-12-02): the dice tray and your own face

`splithorizon/dicetray.py` throws every d20 the game prints into a tray in the corner (yours in your colour, theirs
gunmetal, a natural 20 in your crit colour and ringed, a natural 1 cracked; Settings picks both colours and turns it off).
It reads the `[ROLL]` lines only and rolls nothing. `portrait.py` can change a picked face part by part (skin, hair,
cut, coat, backdrop, glow, cyber-eye, chrome jaw); the change travels in the face's seed (`Vex#L:...`), so every place
that draws your face draws the changed one, and every face nobody changed is pixel for pixel what it was.
`tools/make_dice_sound.py` makes the tray's `dice` and `crit` sounds. Tests: `tests/test_dicetray.py`, `tests/test_portrait_look.py`.

## Play it

    cd C:\Scripts\Claude\Fun\SplitHorizonPy
    python -m splithorizon YourName --save my.json

That is the plain console. The deck's window:

    python -m splithorizon --window

It shows a splash (any key), asks for a runner's name or offers the saved ones, and then is the same game: type in
the line at the bottom or click the words above it. Saves and the window's settings go in `saves\` beside this file.
The window needs tkinter, which Python from python.org has; without it the command says so and the console still plays.

`YourName`: letters, digits, `-` and `_`, 20 at most. `--save FILE` is loaded when it exists and written by `save` and
after every run. `--seed N` gives the same game every time. A scene asks for a number; `board` shows the jobs; a job
number jacks in; inside a system type `help`. `quit` leaves.

What exists:

| File | What it is | Tests |
|---|---|---|
| `splithorizon\rng.py` | all randomness: a seeded stream, one draw per call, a side stream that never moves the main one, the day seed | `tests\test_rng.py`, 17 |
| `splithorizon\journal.py` | THE DOORS: the one place credits, heat, humanity, xp and level, standing, skill ranks and the deck's base change. Every change writes a journal entry: what really moved, the new value, why. | `tests\test_journal.py`, 18 |
| `splithorizon\factions.py` | the eight ranks on standing and the rival pairs (the rival COST is in journal.py) | in test_journal |
| `splithorizon\state.py` | the saved game: new runner, check, save, load, upgrade | `tests\test_state.py`, 19 |
| `splithorizon\content.py` | loads and checks `data\*.json` | `tests\test_content.py`, 11 |
| `splithorizon\modules.py` | the MODULE.md reader and checker: effects, scenes, encounters, `[if ...]` lines, the `Entry:` gate, side-quest files | `tests\test_modules.py`, 26 |
| `tools\convert_module.py` | `python tools\convert_module.py <file.md> [--install]`: check a module or quest file; write `data\modules\<prefix>.json` | in test_modules |
| `splithorizon\system.py` | systems: the template check and the live copy a run happens in | `tests\test_system.py`, 14 |
| `splithorizon\run.py` | THE HACK: moves, programs against ICE, the protocol triangle, trace and alarm, deck and runner damage, the six perks, and the handshake (a code-breaking puzzle). A run is one dict, no hidden state. Behaviour is the reference's, unchanged. | `tests\test_run.py`, 51 |
| `splithorizon\shell.py` | the run's command line: words, quotes, verbs, aliases | `tests\test_shell.py`, 5 |
| `splithorizon\worldlog.py` | the world log: what each rival, the market and the city did each day, on the day's own random stream; the news feed told from it | `tests\test_worldlog.py`, 20 |
| `splithorizon\world.py` | the runner's days: billing, debt, rent, insurance, the clinic, random events, achievements, skills rising by use | `tests\test_world.py`, 26 |
| `splithorizon\synergy.py` | the companion's lines, from the line bank only | `tests\test_synergy.py`, 8 |
| `splithorizon\shop.py` | the program shop and the loadout | `tests\test_shop.py`, 8 |
| `splithorizon\deck.py` | where the deck's numbers come from: base plus parts plus a jack; parts, implants, unfit; paying the clinic | `tests\test_deck.py`, 11 |
| `splithorizon\story.py` | triggers, effects, scenes, events, module play (start, leave, done), encounters as board jobs, the social roll | `tests\test_story.py`, 30 |
| `splithorizon\jobs.py` | the job board, generated contracts, what a finished run pays, the acts, the sheet | `tests\test_jobs.py`, 12 |
| `splithorizon\console.py`, `__main__.py` | the game as typed lines: `command(game, line)` returns the lines to print and never prints, so the window and the tests drive the same game | `tests\test_console.py`, 19 |
| `splithorizon\window.py` | the deck's window (tkinter): splash, boot screen, the log, the clickable words, the side panel (biomonitor, deck, ledger, the run). It holds no game rules: it calls `console.command` and draws the state. Colours, fonts, words and splashes are data | `tests\test_window.py`, 16 (3 of them open the window and are skipped where there is no tkinter or no display) |
| `data\window\`, `data\splash\` | Shakespeare's `neon.json` (7886607d), `window_strings.json` (35c850ad), `splash.json` and the five splash pictures, as delivered | |
| `tests\bot.py` | a player made of code: it types lines like a person and plays a campaign; in a handshake it reads the code, so it proves the path through the story, not that the game is fair to a person | used by test_console |
| `data\` | the reference's 15 content files. Changed since: `skills.json` (two keys, below); `story.json` and `events.json` (Shakespeare's first ten minutes and the SYSOP> to sYn3rgy> pass, Gandor's yes 17:40 and 17:50; uptime 21,477 days); `feed.json` (the four kinds from feed_v2: 82 lines, were 13) | |
| `data\modules\` | 42 installed: The Wonder Floor (2b62112c), The House Edge (b9dabcaa) and 40 side quests, among them Deep Racks (6729b06b) and Neon Row v2 (c2c614d2), converted by THIS reader from the authors' files | |

311 tests, each holding several checks. Run them from this folder:

    python -m unittest discover -s tests

Run on: Python 3.13 (the build sandbox, no tkinter: 3 window tests skipped), Python 3.12 with tkinter on a virtual
screen (all 311, none skipped) and Python 3.10.12 (the owner's machine, through its Linux shell, no tkinter: 3
skipped), warnings as errors. NOT yet run on Windows Python. The window has been looked at only as screenshots from
the virtual screen, with the DejaVu Sans Mono face; nobody has seen it on Windows with Cascadia Mono or Consolas.

The gate of step 2: on all 15 author files (7 MODULE.md, 8 side-quest files; 834 report lines) this checker prints
exactly what the PowerShell reference prints, line for line and in the same order. Four of those files and the
reference's output are kept in `tests\fixtures` and compared by a test. One place differs on purpose: an `Entry:`
line written under a quest heading is now read as that quest's gate (the reference took the act from the heading
first); 21 quests carry such a line since the freeze.

Step 3's gate: the reference's 75 Run checks, 40 System checks and 27 Shell checks, ported by meaning; plus checks the
reference never had for Tracer and Black ICE, the runner's health, and each of the six perks. 23 deliberate breaks
of run.py, system.py and shell.py were each caught by a test (5 of them only after a test was added for it).

## Decisions that differ from the reference (all ruled or agreed in PORT-PLAN.md)

- A seed does not give the same game as the PowerShell version. Within this version: same seed, same game.
- PowerShell saves are not read. SaveVersion is 3.
- The doors come first. In the reference they were added one at a time; here no other module may assign those
  numbers, and `test_journal.py` reads the source and fails if one does.
- The deck has its base (BaseMemory, BaseIntegrity ...) from the first day, and a change to the base is journaled too.
- A level's skill point is part of the level line.
- `data\skills.json`: `_use` (rank-by-use odds 34 / 12 / 4) and `_start` (intrusion 1, streetwise 1, endurance 1)
  added as data, per Gandor's ruling of 2026-11-23 15:44. His 14 skills and his text are unchanged.

## Differs from the reference, on purpose

- A quest's own `Entry:` line is its gate (above).
- Masking: the cooldown counts from the clock as it stands AFTER the push (Gandor's ruling 2026-11-23 16:11). The
  reference counted from before it, so the wait was longer by what was pushed and nothing said so. Test: Masking 3,
  cooldown 5, at tick 10 -> ticks 7, ready at 12.
- Debt has a door too: every change of the clinic debt is a journal entry (the reference changed it unrecorded).
- Rank by use rolls only on a day the skill is used, with odds from `data\skills.json` (34 / 12 / 4), Gandor's ruling.
- The save carries the place in the random stream and a load puts it back (Oracle's review, P1); no save while a side
  stream is in front. Level and skill points have journal entries of their own (P4).
- The day's three contracts are made on the day's own random stream: the same board before and after a save and a
  load, and looking at the board never moves the player's dice. (In the reference a loaded game got a new board.)
- The deck's worked-out numbers change through the journal too: fitting or taking out a part is a journal entry.
- No companion words in code: `quit` says "The deck keeps the lights on." and the legacy-day line has no speaker tag.
- Day 1 has one city line in the feed (Gandor 17:40), a world-log record like any other.
- The plain console wraps what is wider than 118 characters; the data is not changed for it.
- `pay` with nothing owed says "Debt 0. Type pay <amount>." (the reference said "Paid 0").

## Known gaps carried over from the reference (not fixed; no new features before the release candidate)

- The effect words `implant` and the later-words (`passenger`, `rival-kill`, `rival-recruit`, `market`, `deck`, `item`)
  are read and checked but do nothing in play.
- Skills other than Negotiation change nothing yet (the `skills` screen says so).

## Not ported yet (everything else)

Step 8 the package (Doc builds the zip; leave `saves\` out of it).

What the window does NOT have yet (the D1 screen map has 20 programs; this is the first cut): the drawn net map, tabs
for body / skills / perks / people / money / history, a config screen (scanlines, text size, skip splash is read from
`saves\settings.json` but has no switch), voice, the clinic's own white screen, damage taking programs away. At
1280 wide the log holds about 74 columns, so wide rows (the board, the journal) wrap with a hanging indent; a wider
window shows them whole.
