**To install (once, and after each update):** double-click `Install-Game.cmd`. It checks for Python, adds pygame for you if it is missing, and puts Altered Horizon on your Desktop and in Start > Simulacrum Studios with its own icon. Your saves stay in this folder. (0.1.8.1)

**New in 0.1.19:** Field Medicine and Bargaining rank faster (at 3 and 8 passes, marked on the skills page). Two new feats join the list (fourteen total): Clean Papers (first Gate crossing after each bill leaves no copy) and Call In a Marker (once a bill, turn a miss on a job into a pass that is LOUD).

**New in 0.1.18:** you choose two things you are good at, learn sixteen more by doing them, and earn a feat after the first, third and sixth bill. After the sixth, the city pushes back. Every step of a job and every round of a fight has a line of story.

**New in 0.1.17:** your own die says what number it takes before you roll. Esc goes back a page while you make a person. The whole game can be played without the mouse.

**New in 0.1.15:** the board says how long a run takes beside the odds, and the arrows and Enter choose in the city too.

**New in 0.1.13:** in a run 1, 2 and 3 always mean the same thing, leaving with nothing done asks first, a breaker needs ICE you have read, and the first city
shows you where the Gate is. The second copy (r2) says how rough a new district is before you walk in, and gives a new city's first words a page of their own.

**New in 0.1.12:** what the board says about a run is true, the way out included, Black ICE says its price before you step, and H shows everything the last move said.

**New in 0.1.11:** dangerous districts pay much more, the city's moods move after every bill, somebody at the back of the board sells
better programs for your deck (it holds 4 memory), a run is drawn as you play it, and the ending is a page of its own.
The game saves itself after every move; Go on, on the first screen, brings you back.

# Altered Horizon - AH-3, the core loop (Doc, 2026-12-07 push; Gandor's ruling H1; Dexter's district pictures)

**To play:** double-click `Play-AlteredHorizon.cmd`.

NEW IN AH-3 (Gandor's RULINGS-H1, sections 1-8 and 12):
- **A night is three watches** (dusk, deep, grey). Every button says how many watches it takes. A job takes two.
- **Four doors in every district:** THE BOARD, THE STREET (a rumour, one watch), A ROOM (lie low, mend, sleep), MOVE ON.
- **A job is three beats:** the way in (slip, talk, break or force), the take, the way out (run, bluff, hold or vanish).
  For each beat you pick the way and the price of a miss - LOUD (heat), HURT, or SHORT (half pay, the take only) - and
  both are on the button with the odds. Two misses and the job is blown. A clean job cools you a point.
- **Heat is per power:** nobody, NOTICED, WATCHED (their boards shrink, their rooms cost double), HUNTED (sweeps, and the
  clinic if you lose to one). It cools each night you spend outside their districts. That is why you move.
- **The bill:** 250 creds every seventh night for the deck's loan and your capsule. Miss it and it rolls over with fifty on top.
- **Moods change a rule each:** booming pays more, starving less, a festival helps talk and bluff, watched makes LOUD
  louder, flooded makes moving slow, too quiet has one hard job at double pay, curfew hardens the way in after dusk.
- **Dexter's district pictures:** each district's skyline by its kind (Harbor, Spire, Market, Yards...), and a deck, a med
  kit and a long gun in hand on your token.
- "Port Halloran" replaces "Haldane Reach" (Gandor H1 13).
A careful bot (tools/bot.py), 40 people, 28 nights:
  story  40 people x 28 nights: avg creds 4161; bills met 3.2 of 4; blown 0.6; all bills met 100%; journal 88 lines
  thick  40 people x 28 nights: avg creds 1080; bills met 2.6 of 4; blown 6.8; all bills met 55%; journal 79 lines
  master 40 people x 28 nights: avg creds 568; bills met 2.2 of 4; blown 8.4; all bills met 40%; journal 76 lines
  Gandor's own sim has a careful player meeting all bills 95% of the time at tier 1 in the thick of it; this build's bot
  works at home whatever its danger. Gandor and Dexter: compare.
NOT BUILT from H1: feuding's two boards; complications and the fixer's message (9); the party, the fight, the run (10);
standing and levels (11); the street's people; saves.
CHECKED (Linux): 19 tests; the window played by its own keys (a careful script) for 40 nights with typed dice; screens
looked at. NOT CHECKED: Windows; a real mouse; hand play past the first job.

---

# Altered Horizon - AH-2, the city (Doc, 2026-12-07 push)

**To play:** double-click `Play-AlteredHorizon.cmd` (it installs pygame the first time if it is missing).

What is in AH-2:
- **The house rule opens it:** Shakespeare's welcome, how you want to play (Story / In the thick of it / Master), who
  rolls the dice, then your person: street name, where you were raised, six abilities (4d6 drop the lowest, the dice
  shown), your line of work.
- **Your picture and your token** (the owner's rule from the Ninth Lamp): drop any image into `portraits` and pick it;
  a dozen starter faces ship. The token has the same layers as the Ninth Lamp's and is drawn by the same figure (Dexter's).
- **The city:** a map of eight districts and their routes, made from the seed. Each district has a mood, a power that
  runs it and a danger. Shakespeare's arrival line plays when you walk in. Districts you have not seen show as "?".
- **Work:** three small jobs a day on each district's board. A job is one shown d20 check on the ability it needs; your
  line of work adds +2 where it fits; the odds are on the button. Danger pays more and is harder.
- **Heat and hurt:** a miss raises one of them. Lie low or see a street medic. Go too far and a clinic takes a
  cut and puts you back on the street. Nobody dies.
- **Your own dice:** the game shows the roll it needs and you type your d20.
- **The journal** (J): numbered entries, Gold Box style.
- **What you just heard** (H): all of the last move's words, when there are more than the window has room for.
- The frame ends when you hold 5,000 creds: "the city has noticed you".
Every number in altered/game.py is a first draft for Gandor to rule. Mouse: click an option, or a district to go there.
CHECKED (Linux): 11 tests (12 seeds played to the end by a bot; own dice; Story's one mercy); the window played by its
own keys from the welcome to the end with typed dice; screens looked at. NOT CHECKED: Windows; a real mouse; a jpg.
NOT YET: the Split Horizon run (the hacking loop) and story; a party; fights; travel between cities; saves; sound.

---

# Altered Horizon - frame (AH-1)

Owner 16:09 / 18:22: all new except the core game and story, on our d20, random cyberpunk cities, a TTRPG book beside the
video game (both ways play). This is the FRAME only, built on the sister games' shared code:

- altered/dice.py, rng.py, tuning.py, speech.py: copied unchanged from Starfall SF-51 (the shared sister modules).
- altered/career.py: the house rule (welcome -> difficulty -> who rolls -> engaged d20 creation: name, raising, 4d6-drop-lowest shown, line of work).
- altered/city.py: a seeded random city (districts, powers, moods, danger, routes; always connected).
- altered/play.py: text frame: create, arrive, one shown Nerve check (your own die if you chose it).
- tests/test_frame.py.

Run: `python -m altered.play`   Tests: `python -m unittest discover -s tests`

NOT yet: the window (Tkinter UI from the sisters: area picker, WHY NOT, captain's-log style journal, saves manager, cut scenes),
the SH2 core and story port, Gandor's GM-NOTES_altered-horizon screens, the TTRPG book. Not checked on Windows.
