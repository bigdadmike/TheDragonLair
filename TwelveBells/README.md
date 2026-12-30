# Twelve Bells

**The Drake of the Forgotten Undercroft.** A board game for one to four players and two to six heroes, from
Simulacrum Studios. Walk the Road, go down into the Undercroft, reach the Heart and
beat the drake Sten Quarry before the twelfth bell rings.

This is build **0.2.1**.

**Two adventures are in the box.** The Drake of the Forgotten Undercroft, and The Bargain
of the Ashen Warrens: under Mardale the marsh hag Maud Whitlow keeps every bargain to the
letter. Pick with **Another adventure** on the first welcome page. The rules are the same.

## Install and play (Windows 10 or 11)

1. Unzip the whole `TwelveBells` folder somewhere you keep games.
2. Double-click **Install-Game.cmd** once. It installs in place, puts a **Twelve Bells**
   icon on your Desktop and in Start under Simulacrum Studios, and adds pygame for you
   only if it is missing. It needs Python 3.10 or later and says how to get it if it is not there.
3. Play from the Desktop icon, or double-click **Play-TwelveBells.cmd**.

On Linux or a Mac: `python3 view/table_rings.py` (Python 3.10 or later with pygame).

## How a game goes

- **Welcome.** The table asks three things, one at a time: **how hard** you like it
  (Story-heavy, In the thick of it, or Master), **whose dice** you roll (your own d20,
  or the table's), and **who is sitting down** (one to four players, heroes the game
  plays, Co-op or Competitive). Each choice is written out in full. "Carry on" on the
  first page opens your last save.
- **Make your heroes.** Five choices each, with the hero's sheet filling in as you go:
  lineage, class, path, gear and a name you can type. Every gift and cost is written
  on the card you click. The game deals the other seats from a shuffle; you can look
  at them, change them or roll them again. "Start now" skips this with the heroes shown.
- **Your turn.** Spin the brass dial, click one of the gold places, meet what is there.
  Clear its symbols in order with cards from your hand, or risk a d20. Then buy from
  the Market and end your turn. The line at the top right of a meeting says what a win
  gives and what a miss costs. A miss ends the attempt, and the track starts over.
- **Stand your ground.** If you begin your turn on a gate or on the guardian's place, you
  may stay and face it again without spinning: the button is beside Spin Brass Dial.
- **Your hand.** At the end of your turn you draw back up to your hand limit. Cards won
  during a turn can take you over it, and none are thrown away.
- **Pitching a card.** Click "Pitch Any Card (+3)" or "Pitch Advantage", then click
  the card you give up. The line under the buttons says what your d20 gets and from
  where, and what you need on the die.
- **A closer look at a card.** Rest the mouse on any card in your hand or in the
  Market to see it large, with all its words.
- **The folio.** The Folio button on a hero's plate opens their sheet: skills and
  where each number comes from, abilities, gear, feats, every card in the deck, and
  the twelve feats of the Chronicle with their cost.
- **Your own dice.** If you chose to roll your own, the roll button opens a pad. Roll
  your d20 on the table and click the number, or type it and press Enter. With
  Advantage the game asks for two dice.
- **The bells.** There are always twelve. A bell rings at the end of each round once
  someone has gone down into the Undercroft, or after round four at the latest. One
  bell opens the Heart by itself (the top line says which). The twelfth ends the game.
  In Co-op the setting changes the bell: on Story-heavy it waits and falls quiet for a
  while; on Master two bells have rung before you sit down.

## Looking closer

Three buttons at the board's bottom left: **Whole Board**, **One Place**, **Close Up**.
The mouse wheel over the board does the same. A click lands on the same place at
every step. When you have places to choose, the board steps back so you see them all.

## Saving

**The game keeps your place by itself** at the end of every turn and when you leave the
table; **Carry on** on the welcome brings you back. **Save Game** and **Load Game** are at the top right (F5 and F9 do the same). A save
is written whole or not at all. If a save cannot be read the game says so and keeps
your table as it is. Saves live in the `saves` folder next to the game and an update
never touches them.

**Coming from The Three Rings of Braniaby 0.1.x?** This is the same game under its
new name. Unzip this folder next to your old `SsgmsBoardgame` folder: the first time
it runs, Twelve Bells copies your save and chronicle in. Nothing is moved or deleted.

Other keys: F11 full screen, Esc closes a folio or the dice pad.

## What is in the folder

| | |
|---|---|
| `Install-Game.cmd`, `Play-TwelveBells.cmd`, `twelvebells.ico` | installer, launcher, icon |
| `view/table_rings.py` | the window |
| `ssgms_bg/` | the rules (`engine.py`) and the board helpers |
| `data/` | classes, market, and the two adventures |
| `art/` | 44 standees, the round board, the dial, the card back, the folio frame, two card frames, the icon |
| `CREDITS.txt` | who made it |

File and folder names inside still say `ssgms` so that old saves keep opening.
Only the words you see changed.
