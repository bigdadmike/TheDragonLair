# The Ninth Lamp - 0.4.0, THE LAMP HOUSE (Doc, 2026-12-07 17:00; Gandor K10, Dexter's rooms, Shakespeare's scenes)

NEW IN 0.4.0:
- **The lamp house.** After the great lamp (Scene 9), Mother Bellamy says its door is standing open. It is the door at
  the north-east corner of Aldersford's green. Going in is offered, never forced: skip it and the chapter plays as written.
- **Four painted rooms (Dexter).** The watch room, the wick room, the loft and the oil cellar are each ONE PICTURE you
  walk on, with a walk mask under it - the first of the "painted map" places. The hand-lamp is the only light inside.
- **What is in them (Gandor's ruling, Shakespeare's words):**
  - Watch room: the day-book. Three hundred years of "Burning", and tonight "Collected". Look closely (Investigation) to read the knot.
  - Wick room: lamp-oil (the hand-lamp throws twice its light for one fight), and a trapdoor tied down with grey cord:
    pull the knot if you can read it, break the bolt (Athletics), or cut it.
  - Loft: a boy under the bed who will not say his name. Bring him out, or tell him to stay till it is light.
  - Oil cellar: the man who slept on his watch. Sit the watch with him, tell him the lamp will be lit (Persuasion or
    Religion), fight him on the cellar's five-by-five, or leave him. If his watch is kept or he is fought, no fourth
    comes out of the dark on the green.
- Walking up to a thing opens its scene; replies you cannot use yet are not shown; doors and stairs join the rooms.
- Dexter's painted starter portraits (12) replace the pixel ones; his bar behind the reply under the mouse.
CHECKED (Linux): 59 tests; the house played three times through the window's own keys (sit, tell, fight), each on to
the end of the chapter; rooms looked at. NOT CHECKED: Windows; a real mouse in the rooms; Master in the cellar; a made party.
OPEN: one failed-search line in the loft is mine, for Shakespeare. The rooms are dim by design: say if too dim.

---

# The Ninth Lamp - 0.3.1, the push's second build (Doc, 2026-12-07 16:05; Dexter, NetRunner, Gandor, Shakespeare)

NEW IN 0.3.1:
- **Dexter's figures.** Every figure redrawn: a head on a neck, shoulders to a waist, lit from the upper left, a dark
  rim so it stands off the map; the walk swings arms and what is in hand. The four now walk the road in a file, full size.
- **Click to move (NetRunner).** Click a tile and the company walks there; anything that happens stops the walk. Click a
  person to walk up and talk; click a reply to pick it. The fight, the price and the start screens are still keys.
- **Your own person, place, promise and memory (Gandor K9 6, Shakespeare's lines).** Four new rows when you make a hero:
  keep the seat's, or pick one of six offered for each.
- **Abilities, one swap (K9 2).** The Abilities row shows the standard array in the class's order; Left and Right try each
  single swap.
- **What a lost fight costs (K9 3-4).** Story: nothing. In the thick of it: the hero with the most memories loses one.
  Master: every hero loses one, and the dark sends sooner. Nobody dies in chapter 1.
- **Hero voice lines (Shakespeare).** A hero with a chosen voice answers when their turn begins, when they attack or
  step forward, and when badly hurt. Many-speaker Piper files list each speaker (NetRunner).
- Bard gains Insight, Ranger gains Stealth (K9 1). "The look never changes the numbers" is on the sheet (K9 7).
VOICES, FOR THE OWNER: the "Alan" Piper voice in the Card Shop is marked not for commercial use. Nothing in this game
ships a voice yet; before one does, pick from the voices we may ship (NetRunner's note: Southern English Female with
credit, and the 109-speaker VCTK file with credit).
CHECKED (Linux): 52 tests; the start screens and chapter 1 by keys with typed dice; screens looked at. NetRunner played
chapter 1 by mouse in his sandbox. NOT CHECKED: Windows; any voice heard; a real mouse in a real window.

---

# The Ninth Lamp - 0.3.0, YOUR COMPANY (Doc, 2026-12-07; owner 15:29-15:37: the old painted-map party RPG feel, on no big budget)

**To play:** double-click `Play-NinthLamp.cmd`. The game now opens with the house rule: a welcome, how you want to
play (Story / In the thick of it / Master), who rolls the dice, and then your four heroes.

NEW IN 0.3.0 (the owner's four):
- **Pick a picture of your character - bring your own.** Drop any image into the `portraits` folder and it is offered
  on the Picture row when you make a hero (see `portraits/README.txt`). A dozen starter busts in our own pixels ship
  with the game. The four pictures sit on the panel beside the text all game, with hit points.
- **Customize your token.** Build, skin, hair colour, hair, armour, colour, cloak, and what is in hand. The token on
  the road, in town and on the fight board is the one you made.
- **Slimmer figures.** Every figure (heroes, townsfolk, the owed dead) is now 16 x 24, a head taller and leaner, with
  two walk frames. The short folk stand a head lower.
- **A voice each.** The Voice row lists the Piper and Windows voices on the PC; changing it says the hero's first
  line in that voice. (Chosen and saved; wiring each hero's lines in play waits on Shakespeare's select lines.)
- **Make the hero:** name (type it), species (9), class (all 12; each has a kit and can fight, [CHECK] Gandor). A
  seat keeps its ready hero's threads, promise and memory, because chapter 1 is written to them.
- **How you play:** Story gives your checks and attacks +2. Master gives the owed dead +1 to hit and the dark sends
  more often. [CHECK] Gandor.
- **Your own dice:** the game rolls, or you roll a real d20 for the story's checks, or for those and for your four in a
  fight. The game shows what the roll needs and you type or click what your d20 shows (G: the game rolls that one). F3, or a
  click on the words beside the level, changes it at any time. The game always rolls for the dead, for damage and for initiative.
CHECKED (Linux): 30 tests; setup played by keys start to finish (rename, Paladin, picture, colours), then chapter 1
to the end with typed dice; screens looked at. NOT CHECKED: Windows; voices (none on the build machine); a dropped-in
jpg from an image tool (png tested).

---

# The Ninth Lamp - 0.2.0, chapter 1 WALKS AND FIGHTS (Doc, 2026-12-02; owner 09:24 "Ultima Old Skool style", 09:29 "Python for now")

**To play:** double-click `Play-NinthLamp.cmd` (it installs pygame for you the first time if it is missing).
Arrows or WASD walk; walk into someone (or press T beside them) to talk, then type a word and Enter (NAME, JOB, any
word in CAPITALS they said; BYE leaves); 1-3 pick a reply in a scene, Space goes on; J the journal; F5 save, F9 load.

What is in it:
- **The walk, Ultima style:** a top-down tile map that scrolls with the party; Wickmere Cross and Aldersford as towns you
  walk into and out of; the King's Road between, 84 x 32 at a quarter mile a step (Dexter's `data/story/ch01-map.json`).
- **The light and the dark (Gandor K6):** the Eighth lights 8 miles of road and stops at the line; past it the map goes
  dark and only the hand-lamp's square and the eight round it are lit. The dark sends one 1 in 8 on an unlit step,
  never within a mile of the last (Dexter's limit, Gandor to rule).
- **Shakespeare's chapter 1, all fourteen scenes,** read straight from `ch01-the-ninth-lamp.md` (`ninthlamp/script.py`):
  the scenes on the road fire where they are (the line at mile 8, the man at the fence, the mile-stone), the town ones
  on arrival and on the green; checks roll the party's best at the skill (5.2); flags, journal lines, the hand-lamp, the
  dog, the dark's take, the price at the lamp, camp and level 2.
- **Keyword talk** with Oswin, Mother Bellamy, Gwilym, Ninth and the man at the fence (`ch01-talk.json`).
- Art: every tile and figure drawn in code (`view/play.py`), our own pixels.

NEW IN 0.2.0:
- **The ring on the green, the grid fight** (`ninthlamp/fight.py`; K5, Gandor's 09:54 lamp ruling, the chapter's own
  7x7 board): initiative, move with the arrows (the flooded turf costs two), A attacks, Space ends the turn; the owed dead
  come at you out of the dark with advantage; the hand-lamp lights its bearer's square and the eight round it; the dark
  counts turns begun in the dark and heroes going down in it, and takes its lines at the end, unseen; a fourth comes out
  of the dark on round 3 if the lamp is still out; zero is DOWN, never dead. Or get one hero next to the lamp and press
  L to begin the words: it takes that hero's whole turn, and the glass catches at the start of their NEXT turn if nobody
  struck them in between (Gandor 10:29) - so the fight is holding the owed dead off while one of you speaks. When it
  catches, the owed dead in the light remember something and walk away (driven off), and the dark's count is forgiven.
- **The price, chosen** (bible 4.3): in scene 11 you pick the journal line the lamp takes; it is shown once, then gone.
  The one who lit it in the fight is the one the scene names.
- Shakespeare's three Touches lines on the road (the shrine, the cart, the mile-stone).
NOT IN 0.2.0: burning a memory to reroll (K5 3); stances; building your own heroes (the ready party plays: Galen,
Elspet, Celyn, Idwal); the dark's shapes as tokens on the map; sound; the reader. Every fight number is [CHECK].
CHECKED (Linux): 19 tests (the chapter played to the end by the lamp and by swords, 6-8 seeds each); the whole chapter
played through the window's own keys (a script pressing them); `python view/play.py --shots DIR` saves 14 screens, looked at. NOT CHECKED: on Windows.

---

# The Ninth Lamp - frame 0.0.1 (Doc, 2026-12-01, owner 22:33)

The owner asked for a mockup of the look and a frame for the game: Ashfall's engine with Ashfall's story taken out, and
The Ninth Lamp's own pieces set up. This is that frame. It is not a game yet. No scene has been written into it. The
words track (Shakespeare's bible and Gandor's CANON) stays the source of every word.

## What came across from Ashfall (engine only, no Ashfall story, places, people or lamp words)
| File | What it does |
|---|---|
| ninthlamp/rng.py | one seeded random stream (saves replay the same) |
| ninthlamp/dice.py | the d20 judged and shown: `[ROLL] who: d20 + parts = total vs DC. SUCCESS.` |
| ninthlamp/speech.py | the reader (Piper voice, Windows voices, speed, volume) |
| ninthlamp/settings.py | every player setting in one place (reader off by default, sound, pictures, ...) |
| ninthlamp/art.py | pictures by file name with fallbacks; missing art shows nothing |

## What is new, and which rule it holds
| File | Holds |
|---|---|
| ninthlamp/rules.py | the 5.2 core: six abilities, proficiency by level, hit points, skills, checks with advantage. The 12 classes and 9 species of the 5.2 document. Numbers [CHECK] until LegalEagle's K3 list rules them. |
| ninthlamp/journal.py | the one idea. Memories paid by choice are shown first, then gone (bible 4.3). The dark takes memories unchosen and unshown, noticed at camp (4.4). A burned line is never printed again; the recap prints the gap (4.5). Threads (person, place, promise) are never spent in a fight (K5 ruling 3). |
| ninthlamp/lamps.py | the lamp words; sixteen miles between lamps, eight of reach; the dark's tally (K5 ruling 2: +1 a turn begun in the dark, +3 a hero down in the dark, one journal line per three points); advantage from the dark only for the owed dead. |
| ninthlamp/board.py | the fight grid: at most seven wide; 5.2 distance; no flanking; zero hit points is down, never dead by dice, no death saves (K5 ruling 1, bible 4.8); the six stances; every tap is also a sentence. |
| ninthlamp/party.py | four heroes, each with three threads; a ready party. **Its four names (Galen, Elspet, Celyn, Brannoc) are samples, not yet through names_check.py.** |
| data/story/path.json | the thirteen chapters (one a level), the interludes, the seven relics and their prices, the four endings, Oswin. |
| view/mock.py | the look mockup (pygame): Wickmere Cross at dusk, and a fight on the grid. `python view/mock.py`; Space switches screen, arrows walk the party. |
| tests/test_frame.py | 9 tests: the rules above, plus a guard that fails if any BLOCKED name from CANON section 4 appears in code or data. It caught one on its first run: a class called `Tally`, now `DarkCount`. |

## Still to decide (owner)
1. **The front end:** Python with pygame (the mockup) for Windows, or HTML and JavaScript so it also runs in a browser and on a phone. The rules, journal, lamps and board are plain Python either way, and would be ported once if the answer is HTML.
2. pygame on the owner's PC: `python -m pip install pygame` (reminder set for after work 12-02). The game's installer will add it for players.

## Next, when the owner says go
- The words track writes chapter 1's scenes (Wickmere Cross to Aldersford) as data.
- A scene player (Ashfall's scene engine, rebuilt without its Ashfall parts) and the tile map for walking.
- The first fight on the grid, played by hand and by bots, with the journal costs on screen.
- The pixel art set: tiles, the four heroes, Oswin, the owed dead, the great lamp.

## Credit

This work includes material from the System Reference Document 5.2.1 ("SRD 5.2.1") by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2.1 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
