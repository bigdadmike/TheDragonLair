# GRINDLINE 0.8.1: two to four people at one computer (Duet, 2026-12-22)

On top of 0.8.0 step 3 (6f1e0707). It holds the small mends that were waiting too (see the top of CHANGES_0.8.0.md, "step 3 r2").
For NetRunner to review. A solo season begun in 0.8.0 plays on with 0.8.0's rules, move for move.

## Playing together (item 1 of what was missing from the designs)
- **"How many players at this computer?"** 1 to 4. With 2 or 3, rivals can take the empty chairs, or nobody does.
- Everybody makes their own character on the welcome pages. A face that is taken says so.
- A whole week each. **Pass the mouse** shows whose turn it is, in their color, and nobody's cards. The name of the one who plays stands at the top left.
- **Sunday is for everybody:** one page of bills each. A window that is about one person has their name in the title.
- Each person has their own deck, home, people, story, feats, stocks, 401k and promises. City events, prices, lots and the Herald are shared. The game rolls the dice.
- The last page: one for each person, turned with the name buttons. **Same People Again** keeps names, faces, careers and skills.
- Save at any time. Continue shows "Casey and Sam · Week 8 of 24" and opens with a page that says whose turn it is.
- Finish My Season is off for a table: when somebody wins, the season is over for everybody.

## Rulings of the evening
- **Every page before your first turn works with the keyboard** (Oracle, 19:53). Enter takes the lit choice, numbers pick, arrows move, Esc goes back. "How many players" and "Who takes the empty chairs?" had no way back; they have a Back button now.
- **A copied shift pays half,** rounded down (Gandor, 19:31), and the button shows the halved sum. Everything else copies whole.
- **Joy at your home's limit** (Gandor, 20:15; Oracle, 19:56). The bar says "63 full", Stats says where the limit is, and each time a gain doesn't fit a line says "Joy is at your home's limit".
  A card or an event still pays $10 a point. **A shop, a stall or a square pays nothing past the limit now; it did pay in 0.8.0.** Skills, feats and abilities already paid nothing.
- **Mom moves house once a season** (Oracle, Gandor).
- **An old season** (Oracle, 20:25): Continue is grey and says "This season was begun in 0.7.15 and stays there. Start a new one here." Before a new season saves, the old file gets a name of its own (`saves/kept_0.7.15_autosave.json`).
- All four rules have a switch in `grindline_rulings0717.json`. `before_0810` turns them off for seasons begun earlier.

## The installer (PC-Ops, 20:11)
GRINDLINE never had the OLD1 line. Three other places could call a finished install a failure: an old Play-Grindline launcher or an old save that Windows holds on to ("Could not copy the game"),
and an old shortcut that can't be changed (a red error, then "Done"). Each now says what it left, and goes on. If the Desktop icon itself can't be made, it says the game is installed and how to start it.

## Found by hand and mended
- After Continue both people wore one face on the board and in the list.
- The "Closest finish" line was an empty dark bar at a table.
- "Everyone at the table" called the second person a rival, in the first person's color.
- Keys pressed in the Card Library also answered the page under it.
- The Night Market said "Hours left: 40" beside a bar that said 33. It says "overtime included".
- The Postman's note opens a window. The Clown says who was swapped with whom. Help: "U mute" was wrong; U is You.
- **Continue on a season for several people could close the game.** For a moment nobody sat at the board while it asked for "You". Mended, with a test.
- With four people the Herald still wrote about Tanner, Sloane and Devon, and gave them Clout. It writes only about rivals who play. In the story scenes they stay: they are people in town.
- The name tag at the top left lay across the frame of Goals and Everyone.
- A rest card that costs money shows its price in the hand. A cash change over $1,000 is no longer cut off.
- Bumping another player and paying them rent are told by name. A pack says which one it is and which week. A full deck says why your job's card didn't come.
- Friendly Face says when the Joy has no room (Oracle, 21:28).
- Season Length says "the usual game" only on Standard; the one you played last says so.

## The installer again (Doc, 20:50: move, never delete)
GRINDLINE's installer deleted one thing: old `Play-Grindline*.cmd` launchers in its own folder. It moves them to `Downloads\_Delete\GRINDLINE_<date>` now and says so. Old code files were already moved, inside the game's `_Delete` folder. Saves are never moved.

## Not in it, and not checked
- Four people: I made the four characters and began the first turn by hand, and a script played to week 3. Bots played 70 whole seasons. Two people: a whole 24-week season, see the journal.
- Nobody has WON at a table in the real window. Bots have, about 300 times.
- Windows, sound and the installer have not been run. There is no PowerShell here.
- The text edition is for one person or several, without the new pages. The web copy is Webz's.
