# RADFALL: the Card Game, playable model

Simulacrum Studios. Rules: Gandor v0.4.6. Cards: Gandor's 520-card v0.4.11 file, eight factions. Decks: Gandor's eight starter decks, v1.8.
Engine, tables and tests: NetRunner (GEM-343) to 0.4.14, Duet from 0.4.15.

## Play
1. Unzip the folder anywhere.
2. Double-click **Install-Game.cmd** once. It finds a Python that can draw the window, and puts **RADFALL the Card Game** on your Desktop and in Start.
3. Double-click the shortcut. The welcome asks how hard, who rolls the dice, and which Citadels.

- **Two tables, one game.** The shortcut opens the old table: click a glowing card or a line on the right, hover any card to read it, F1 is the three-minute how-to.
- **The Arena table:** press **The Arena table** on the welcome, or double-click **Play-RadfallCards-Arena.cmd**. Play a card, a person or the one big button. **Change the way you play** has the way back. Your kept game, your story, your decks and your wall are the same on both.
- **Two players, one screen:** tick it on the welcome. The screen hides between seats.
- **The story:** seven Chiefs on one road, with side stories, jobs and three endings. Pick it on the welcome (on the text table, `s` at the rival question, or `--story`).
- **No mouse?** Arrows, Enter, Space and 1 to 9 work every screen.
- **Go on:** the game is kept after every choice, in `saves/`. Leave or close the window when you like; the welcome has a **Go on** button for it.
- **If it ever stops on an error** it says so, keeps the game up to your last choice, and writes `crash.txt` in this folder.
- **Text table:** `Play-RadfallCards-Text.cmd`. Needs nothing but Python 3.8 or later. Numbers pick; `e` ends the turn or says no; `f` starts the Fight; `h` reads your hand; `c 3` reads the card on line 3; `auto` hands your seat to the bot.

- **Build your own deck:** the button on the welcome. Pick a faction, fill the Citadel and the fifty, save; it shows up on the welcome as yours.
- **HOW-TO-PLAY.md** is the three-minute rules. **print/** holds a print-and-cut sheet of the three new factions (`tools/make_sheet.py` makes one for any faction).

## What is in the box
- `radfall/engine.py` the rules, with no window in it. `radfall/bots.py` the rival. `radfall/cards.py` loads everything from data.
- `radfall/lines.py` the 76 card lines that came in with 0.4.17, and what reads them: who can block, who can be targeted, what comes back.
- `radfall/data/cards/` card files. `overlays/` text fixes, flavour and renames. `decks/` deck lists. `table.json` window colours.
- `radfall/story.py` turns the pages of the story. `radfall/data/story.json` holds every word and every number of it.
- `radfall/coach.py` the tips of "Your first game". `tools/first_game.py` looks for good deals for it.
- `radfall/explain.py` the reasons the reader and the fight lines give. `radfall/saves.py` the kept game. `radfall/own_words.py` Gandor's: the card's words on one side, the engine's on the other.
- `view/play.py` the window. `view/dress.py` its paint: frames, card backs, ground and places, from `art/table`. `play_text.py` the text table.
- `tools/soak.py` bots play each other and journal in shorthand (`--brains thick,story` seats two kinds of rival). `tools/contrast.py` checks every text colour against what is under it. `tools/make_unsupported.py`, `tools/make_decks.py`, `tools/make_icon.py`.
- `tests/` the checks: `python -m unittest discover -s tests`.
- `UNSUPPORTED.md` every card with a line the table does not carry out (none, since 0.4.17).

## Adding a faction (no code change)
Drop a cards file in `radfall/data/cards/`. A card file may carry a "factions" list (name, resource, colour, basic Site), as Gandor's does; that is used as written. Without one, a faction exists as soon as cards name it: its resource word is read from their costs
(`{Shards}` in `cost_text` with a `Glass` pip), and its basic Site is the Site whose whole text is "Add one Embers."
With no deck list in `data/decks/`, the game builds a legal starter deck for it and offers it on the welcome.
Add a colour in `data/table.json` if you want one; without it the window makes one from the name.
`tests/fixtures/kiln_faction_cards.json` is a made-up ninth faction the tests drop in to prove it.
