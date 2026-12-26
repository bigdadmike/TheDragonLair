# The Marigold Compact 0.15.9 (GEM-724, Duet, 2026-12-22)
A Space Trading Game. Until 0.15.7 it was called Starfall. The folders inside (`starfall/`, `data/`) keep their names so that old captains open.

Play: double-click `Install-Game.cmd` once (it finds a Python 3.10 or later that has a window library, and puts the icon on the Desktop), then the icon.
Or `Play-The-Marigold-Compact.cmd`, or `python -m starfall`. Tests: `Run-Tests.cmd`, or `python -m unittest discover -s tests`.
Bots: `python -m tools.soak 30 700`; their logs: `python -m tools.botjournal OUT 1 400`; the window soaked: `xvfb-run python -m tools.uisoak 2 220`;
the odds on every button against the dice: `python -m tools.oddscheck thick 40`. What changed: CHANGES.md. How a front end talks to the rules: INTERFACE.md.
If the window ever fails to open, the reason is in crash-log.txt beside the game. A window that stops answering writes hang-log.txt.

**Coming from Starfall 0.15.7:** unzip this over the old folder, or put the new folder beside the old `Starfall` folder, and run `Install-Game.cmd` once. Your captains come along either way, and the old Starfall launcher, icon and shortcuts are moved to `Downloads\_Delete`. Nothing is deleted.

---- the older notes, newest first ----

## Starfall - engine 0.6.5, build SF-10 (Doc, 2026-12-02)

Run: `python -m starfall` (Python 3.10+, Tkinter). Tests: `python -m unittest tests.test_core`.
Bots: `python -m tools.soak 30 700`; the balance table: `python -m tools.bands 30`; window soak: `xvfb-run python -m tools.uisoak 6 250`.

Data, read as delivered: sector.json 6da75ce3, ships.json dca67160 (v2, the soak model), trade.json 4df170a8, rivals.json b2a11ac5 (Dexter);
events.json is built from scribe/creation-*.md by tools/events2json.py; rivals-text.json and bridge-lines.json are Shakespeare's;
modules/tut.json is Shakespeare's S3 Act I and scene 16, wired by Doc; core.json is Doc's coding of CANON and RULINGS-G3 v1.3.

New in 0.6.5 (SF-10): the fall drawn on the chart (her mark runs the lane, ui._trip_start); the specialty goods' cards say
they are not traded yet (the guide said they were: corrected); the Rating card and the guide say how a rating moves (a letter
for every three commissions done; a broken one costs a letter); the README's "not wired" line corrected (Acts II-III and
boarding have been in since SF-3).

New in 0.6.4 (SF-9, off the backlog): the Long drawn (Ashfall's camp for Starfall: the galley at night, the captain and
crew at the table, the stars stretched past the porthole; scenes.galley); every hull its own outline from its numbers
(look.hull_rows: length by tons, guns, bay doors), in fights and on the Sheet; hover cards for the rules words (the paper,
the Long, span, courier/escort/picket/raid, Rating, Defence, soaks).

New in 0.6.3 (SF-8, off the backlog, from Doc's hand play): "Wait a day in port" (wait:1; a day's berthing; the cycle's
end is checked as after a week); the chart lists neighbours by name (the; ignored), the same order at every port; "Fuel what
you can afford" when the tank cannot be filled; the haggle reply names the 3-day risk; a pair of Wasps is drawn as two.
The bots: trader unchanged to the mark; merc a little different (the option lists changed; 7 ships taken in 50, was 8).

New in 0.6.2 (SF-7): the title is animated (scenes.title: three star layers, a lane buoy, a packet crossing); the crew
roster shows faces; a commission's sealed lot shows in the hold grid; a flag's short name is not linked inside a career's
name ("the Charter Navy"). The Player's Guide (23 pages, every picture from this build) ships beside the game.

New in 0.6.1 (SF-6, from Doc's hand play, journal in review\DOC-JOURNAL_Starfall_SF-4-to-6.txt): a haggle is for one deal
(the buy-1/sell-1 money pump at markets is closed; trade.edge, HaggleWay); "Marigold" in two tutorial replies follows the
ship's name; Anchorhold's line no longer says "The tutorial starts here."; the promotion's extra skill is headed PROMOTED,
not the next term; the dice tray colours by whose side a roll helped and fits the names; the port picture redraws after
a fight.

New in 0.6.0 (SF-5, owner 00:48 "They both need the full treatment"): hover cards (starfall/glossary.py: 131 names from the
data, underlined in the text, a card on hover, pinned on click; replies show the card of the first name in them); the port as
a picture (starfall/scenes.py: painted per port pattern and flag, your ship on the pad, the jump as stretching stars) with your
hold as a grid of cargo icons, fuel and hull beside it; goods' icons in the exchange; the captain's look made at creation
(career sets the kit, the rest is yours; Random look); a Sheet window (face, abilities with modifiers, skills with cards,
the ship and its hold, the crew with faces); VICTORY and LEVEL cards. tools/botjournal.py: each bot writes a captain's log.

New in 0.5.0 (SF-4, owner 2026-12-02 00:30: "Split Horizon 2 and Starfall need this too", meaning the look Ashfall got that night):
the ship fight as a screen (starfield, your ship and theirs at the range you are fighting at, hull bars, shield rings, turret
bolts, damage floating off you); a dice tray above the replies (the last five d20s tumble in, the captain's in their own colour,
a natural 20 gold and ringed, a natural 1 cracked; the Dice button changes the colour); the captain's face on the ribbon,
kitted by career (starfall/form.py, from Ashfall); a starfield and night sides on the chart; retro sound (16 effects and four
chiptune loops in data/sound, built by tools/make_chiptune.py; Sound on/off and Music 0-100% on the top bar, Windows only like
Ashfall). Pictures on/off turns the drawing off. Nothing in the rules changed: the soak and the 51 old tests are as they were.

New in 0.3.0: fights on the soak model (2d6 turrets, shields soak per hit, the engineer braces, helm rolls without the untrained
penalty, three hitless rounds at long range ends it); price move by port size (4 / 3 / 2 percent); the twelve rival crews on their
haunts; the 48 career events with their consequence codes; the first berth as written (Averill, Prew, Halloran, the mail for Kettle)
and "Good evening, Captain" on the first payment; Charter mail; odds shown on every helm, break-off and clause roll.

Not wired yet (corrected 2026-12-02: S3 Acts II and III and boarding ARE in since SF-3): the story after day 56, specialty lots,
customs scans, quirks, gear and kits as items, achievements, rival attitudes beyond the hail line, the ten adds of G3 10b, the ticker.
