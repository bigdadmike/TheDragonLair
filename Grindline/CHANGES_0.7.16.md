# GRINDLINE 0.7.16 r2 (Duet, 2026-12-21/22)

A complete build. It replaces 0.7.16. Same rules, so a season saved in 0.7.16 continues here (it replays press for
press; checked on a hand-played save). One exception: a season begun with the Holiday Event on in a copy that lacked
the Santa file (see "Files" below) will not match once the file is there. PC-Ops had already copied it on the PC.

Checked here: all 22 test files; the real game window on Linux at 1920x1080 and 1280x720; 14 weeks of a Classic
season played by hand in that window as a 12-year-old might play it (QA/JOURNAL_12-year-old_season.md).
That season was at week 14 of 24 when this was packed, not finished. NOT checked: Windows, sound, the PC's full art
set, load time on the PC (boot.log will show it).

## Michael's list of 21:28, one by one
| He said | What it was | Now | In r4 too? |
|---|---|---|---|
| End turn button constantly flickers | Two pieces of code put two different pictures on it, six times a second | One owner, and the picture changes only when the pointer enters or leaves | Yes, since 0.7.7 |
| Top is cramped | Title, meters and round buttons shared a bar too low for them | Taller bar, meters on their own row, tape under it | Yes |
| Texts are not in the frames | Labels were measured with a guess, not with the font they are drawn in | Labels, notes, tables and buttons measured with the real font | Yes, most |
| Text not a good size, and font | A thin system font at mixed sizes | Nunito (free licence, in fonts/), everything 10% larger, button words and window titles larger again (Dexter's patch) | Yes |
| Market not on its frame | The Market button sat across the map; its window's desks were off centre | A pill clear of the map; desks in one centred row | Partly |
| Stock market not updated | The tape kept Monday's old prices; no screen showed a change; a news boost was applied once for every player (+25% became +144%) | Live prices and "up $21 this week" on the tape, the exchange and Week Closed; boost applied once | Yes |

Stocks were followed for 14 weeks: tape, exchange, Week Closed and the game's own numbers agreed each week.
A season begun before r2 keeps the old boost rule so that its save still replays.

## NetRunner's two must-fix
- "x x x x" on Week Closed: the line breaker measured in the wrong unit. Fixed; test_0716_r2.py holds it.
- Pause > Save Now wrote no file. It writes saves/slot1.json and says so. Seen in the window; test holds it.
Of the should-fix list and Dexter's hand play: wrong hours on reckless and shift cards, Jackpot's own dice, the
installer sweep's guard, Permit Office, Gridlock and Family notes, study gain shown true, role cards show their hours.

## What the hand-played weeks found (69 fixed, the ones that matter most)
- Nothing in the game said you could apply for a better job. The hint line does now, and a note once a week.
- Interviews, extra shifts, night study, viral weeks, kept promises, dream steps, role-card dice, court, HR and
  the windfall roll all ended in silence: only the console knew. Each now says what was rolled and what it gave.
- Lucky socks: the interview note counted their +3 into the die ("you rolled 6"). It now shows the die and what
  was added.
- Small Claims Court promised a "$350 dispute" and usually nothing happened, or a $300 bill came a week later
  with no word. The window now says the rule, and each outcome is told. Windfall said "your commute roll"; the
  rule rolls its own d12.
- In a dream week an 8-hour shift said "needs 8h" with 12 left. It now says you are away.
- "Rent due in week 8" at the end of week 8; "Cash -45$"; "Wk = 23" for "by week 23"; TF, TP, DC and Shred talk.
- $25 vanished on some commutes: a rival owned the business on that square. A window now says whose and how much.
- A full Clout bar says "full", so a +10 that changes nothing is explained.
- Net worth says "after $500 of debt".

- Refreshed 00:15 PT, 12-22: the windfall roll and "your insurance paid" showed before the event's own window. Now after it.

## Files
- 16 text and data files that the code reads and 0.7.16's zip left out are in: Council, Seasons, Co-Op, Express,
  Santa, Living Crosstown, Weekend Projects, two What's New notes. A script checked every data file the code names.
- A test run could write over the player's saved season (it did so to mine). Tests now save to their own folder.
- A stray press on the hand can no longer end a loaded season with an error.

## Left for 0.7.17
- Stocks: every share moves alike (the swings on the cards are not used). The written design for 8 stocks, 4
  funds and a 401k in Drops/GRINDLINE/design replaces this.
- A study card's gain is counted twice by two layers. Shown truly now; whether it is meant is Gandor's call.
- The Offer Letter changes your career on one press, with no "are you sure".
- Dexter's painted board (board_mat_v04) was not tried here. Item 5 of Dexter's note (The Genuine Article's rare sale
  shows no effect line). A word when Joy is full. Rivals start with a job Tier before anyone has rolled.
- Hot-seat; expansions 2 to 5; Weekend Projects, Rival Favors, Living Crosstown (code and now data are in, not
  switched on). Slow start on the PC. Seven of Gandor's rulings.
- Shop-card windows cover the meters.


---

# GRINDLINE 0.7.16: the stable build (GEM-385 / GEM-613, Duet, 2026-12-21)

A complete build, not a patch. Install-Game.cmd copies it to C:\Scripts\Grindline over 0.7.15 r4 or into an empty
folder and keeps saves and settings. No new features and no new art. Built on 0.7.15 r4.

Checked here: every test file in tools/ (21, all pass; test_0716.py and test_0716_windows.py are new); the real
game window on Linux at 1920x1080 with Prism's frame art; every pair of windows opened for real (QA/window_pairs_0716.md);
a Standard 36-week season driven through the real window (QA/journal_driven.md) and the opening week played by
hand with a real mouse (QA/HANDPLAY_0716_journal.md).
NOT checked: Windows (nothing here ran on Windows: the installer change, the start-up log and the three Windows
reports below need PC-Ops); sound (no sound device here); the PC's real art set (this copy has Prism's frames and
one shop picture; item pictures, squares, standees and holiday art are drawn stand-ins in SCREENS/).

## From Michael, 12-21 evening
- **Help drew over the Card Library** (he opened Help first, then the Library). Cause: both screens stayed
  drawn, at depths that interleaved. Now only the top one of the two is drawn. Before and after pictures in QA/.
- **"We should look to limit collisions" (screens overlapping).** One object now owns the depth of every window
  (grindline_ui0716.py). Each open window gets its own slab of depth, wider than any window is deep, so no window
  can draw through another. Windows the game opens stack in the order they open. Windows the player opens (Stat
  Sheet, Deck and Discard, Market, Standings, Sound & Music, Help, Card Library, Pause) sit in front of those, one
  at a time: opening one closes the other, hides the hand's hover card and dims what is behind. A key that opens
  one while Help is up no longer opens it hidden underneath: the new window shows and Help steps aside.
  All 72 ordered pairs of those windows were opened in the real game: one window showing each time.
  Also fixed on the way: the Market button overlapped the Board Map by 20 px; the Sound & Music panel's two corner
  buttons stayed up beside it.
  What is left: the Play Card window and the hover card are not part of the one-window rule (they belong to the
  hand and close by themselves); a window the game opens can still open over another game window (they now stack
  cleanly, newest in front).
- **"The writing needs to be larger so folks don't struggle to read the cards and such."**
  Sizes are for a 1920x1080 screen.
  - Card faces: rules text 20 px on the 480-wide face, cut at three lines -> the largest of 28 to 16 px that shows
    the whole rule. Of the 407 cards, 382 are at 28 px, 18 at 26, 5 at 24, 2 at 22; none is cut. Flavor 17 -> up
    to 22 px. Title 23 or 19 px -> up to 27 px, fitted by width. Bottom line 21 -> 24 px. The mascot window is
    shorter to make the room.
  - The card you see when you hover a hand card: 324 x 454 px -> 389 x 543 px. Together with the larger face the
    rules text goes from about 13 px to about 23 px on screen.
  - Shop cards: 25% larger; description about 10 px -> 16 to 17 px; the "half price" line 9 -> 15 px. Four
    cards across sit closer so they are about 9% larger than before.
  - Card Library: list name 15 -> 16.5 px, second line 11.5 -> 14 px, facts 13.5 -> 16 px, the text under the
    pictures 15 -> up to 18 px, the two card pictures 22% larger. Help: topic list 14 -> 16 px, body 15 -> up to 18 px.
  - Board: roster lines 13.5 and 12 px -> 15 and 14 px (the roster is a little wider), "R folds" and "Save F5"
    12.5 -> 14.5 px, the Market button's second line 11 -> 13.5 px, End Week 18.5 -> 20.5 px.
  - Not changed: the small cards in the hand rack (their text cannot be made readable at that size; the hover
    card is the reading size), the top bar, and setup choice buttons, which shrink long labels to fit.

## GEM-613 work order
1. Bump prompt text sits inside its frame.
2. A rival bumping your piece tells you in a window ("Your piece was moved") before your next move.
3. Haggle, Prize Wheel and the bump roll show their result in the window; with "I roll my own dice" the player
   rolls them (own_roll in grindline_play.py). System dice and rivals draw exactly the numbers they drew before.
4. The hand shows up to 14 cards (was 8).
5. No choice text is cut with "...": button labels are measured with the real font, wrapped and shrunk to fit;
   Week Closed's Herald row, rival captions, the standings rows, the finale lines and the Play button's reason
   are wrapped or shrunk instead of cut. Still cut when too long: the old in-game help panel's lines, the pile
   list's rows, and a Help topic too long for its smallest type.
6. No pale or gold text on cream or gold: window text lighter than a set brightness is turned to dark ink or dark
   amber; season and expansion cards, Market notes, shop reasons, the map title and the dice buttons are dark on
   light. The loading bar's status line is dark on its cream bar (item 16).
7. Market: up to seven desks sit in one centred row inside the frame.
8. End Week: larger label on the full button. Checked here without Prism's button art; needs a look on the PC.
9. Your People lists all five.
10. The Hours bar says "set after your move" until the week's cards are dealt (it said 0/40h, then 0/28h).
11. The square window's picture frame is filled: with no picture it shows the square's number.
12. A played card stays in the hand and says "Already played this week" (it said "Not enough hours"). The mark
    now rides on the card, so it survives a copied hand.
13. The dream step carries its own name and id.
14. Gandor's ruling, 12-21 18:47: a Clout card can always be played. At maximum it adds nothing, counts as the
    week's Clout card, and says "You're already the name on everyone's lips. It still counts." A rival at maximum
    plays one only while it still owes the week one. Not measured for balance.
15. Holiday pictures: Drive named Prism's folder "holiday_v1 (1)", so the PC never got art/holiday. The art fetch
    now also looks for a folder under its " (1)" name. No holiday picture was looked at here.
16. Loading bar: white on cream fixed (see 6); the bar's fill is now drawn inside Prism's frame, where it was hidden.
17. The loading screen on Windows. PC-Ops withdrew its "froze, then closed" report at 20:10 (its own screenshot
    loop took the focus and the window was closed by hand). What it stands by, and what this build does:
    - "Press any key or click to continue" showed while the start-up code was still installing its last layers,
      so a key did nothing. The line now appears on the main loop's first turn ("Opening the doors..." until then),
      and the title music starts from the main loop, not from the start-up code.
    - Loading takes 2 to 7 minutes on the PC (22 seconds here, with almost no pictures). NOT fixed in this build.
      Every start now writes boot.log beside the game with the seconds at each loading stage, and while the title
      is not reached it writes where the program is standing every 60 seconds. One start on the PC will show
      which stage takes the minutes; that is the first thing to fix in 0.7.17.
18. Sound on the title screen opening more than one window: here it opens one panel, in front, over a dimmed
    screen, and its two corner buttons step aside. Not reproduced as two windows on Linux.
Stretch: Esc on the board, with no window open, opens Pause: Resume, Save Now, Help, Quit to Desktop.

## Items 19 to 22 of the frozen list (Oracle, 19:47)
19 to 21 are Dexter's four design points of 19:32:
- Rack card shows only name, cost and picture, large: NOT in. It needs a new rack face; moved to 0.7.17. The
  hover card and the Play window carry the full text at the larger size.
- Shop description the size of the item name, three lines at most, the rest in the click window: the description
  is now as large as the name (16 to 17 px); it is not held to three lines. A long one is set smaller, never cut.
- One floor for text a player must read: not reached everywhere. Known below 14 px at 1920x1080: the Hours line
  in the top bar (13.5 px), "Bargain" button labels in a four-card shop (12.5 px), long setup button labels.
- One window at a time: in, see above.
22, Gandor's eight rules rulings of 19:35: only the Clout ruling (item 14) is in. The other seven are moved to
0.7.17 by the builder, as the freeze allows: a rules change needs its balance table, and none was run tonight.
No balance table comes with this build. Item 14 can only make a week at maximum Clout kinder.

## The season that was played
Standard Season (36 weeks), In the Thick of It, system dice, driven through the real window by
tools/screens_tour.py: 31 weeks, 160 pictures, no error. It ended in week 31 when the rival Devon Cho won by
"Market Singularity", the early ending that is already on the 0.7.17 list. The finale drew and its buttons were
there. The player's seat was at Tier 5 with $17,656.

## Which file the game loads where two exist
- Card art: cards_banner_v3 is looked for before cards_base_v2 (unchanged; Dexter asked that it be written down).
- The ten " (1)" duplicate pictures are not copied by the art fetch (unchanged). A whole folder named "<name> (1)"
  is used only when "<name>" is missing.

## Installer
- The build no longer carries a saves folder. r4's tree had an autosave from a test game in it, so a first
  install showed "Continue (Your save is from an older build)". An install over an older copy keeps that copy's saves.
- Install-Game.cmd installs 0.7.16 the same way as r4. New: any .py file in the game folder or grindline_libhelp
  that this build does not ship is moved to _Delete\stale_code_<time> inside the game folder. Nothing is deleted.
  This is so a stray file from an older copy (the afternoon's grindline_bubble.py) cannot load into the new build.
  Not run on Windows here.

## New and changed files
New: grindline_ui0716.py, grindline_bootlog.py, tools/test_0716.py, tools/test_0716_windows.py,
tools/screens_tour.py, tools/screens_tour_launch.py, CHANGES_0.7.16.md.
Changed: grindline3d.py, grindline_play.py, grindline_squares.py, grindline_shop.py, grindline_heart.py,
grindline_welcome072.py, grindline_expansions.json, grindline_text_polish_0713_QUILL_v2.json, grindline_music.py,
grindline_loading0713.py, grindline_libhelp/screens.py, grindline_ui072.py, grindline_ui073.py, grindline_ui074.py,
grindline_ui0710.py, grindline_ui0713_chrome.py, grindline_ui0713_shopcards.py, grindline_ui0714.py,
tools/fetch_art.py, tools/install.ps1, tools/headless_ui/h_play.py, tools/test_073_ui_headless.py,
Install-Game.cmd, VERSION.txt.

## For PC-Ops and NetRunner: pictures with the PC's real art
py -3.13 tools/screens_tour_launch.py grindline3d.py   (settings at the top of tools/screens_tour.py)
plays two weeks in the real window and saves a picture of every screen into SCREENS/.
