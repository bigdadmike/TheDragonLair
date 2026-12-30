# CLEARANCE v0.4.21 (Duet, 2026-12-28): Officer Pim comes

On top of 0.4.20. Your saves open. No new pictures.
Two whole campaigns by hand: Bram Tully, a Caterer, Story-heavy with my own dice, and Hester Vane, a Safety Steward, Master.

1. **The Wellness visit comes.** At five Frowns the game says "A Wellness visit is scheduled", and Gandor's book says that it is brought into the next mission. It never was. Now it is: Officer Pim, at the foot of your bunk, with a cushion, before the mission begins. One page, three ways to answer it: the truth (nothing given, nothing taken), "never felt better" (Deception or Performance, DC 12: a Frown less, or one more), or asking about Officer Pim (Insight or Medicine, DC 12: a Smile, or a follow-up is booked, and the visit comes again before the next mission, whatever your Frowns are then). Being found out in a Club calls one too, under five Frowns. One visit a mission at most. There are three visits, and each remembers the last. After that Officer Pim only looks in. When it was a teammate who had the five, there is a line about it. Officer Pim is one of the four in mission 6, and has a line on the last pages. (`data/visits.json`. Gandor's yes: 12-28 15:46. The words are stand-ins for Shakespeare.)
2. **The tray says how many cards are in hand, and on which page** (Oracle): "2 in Hand, Page 1 and 2".
3. **Shakespeare's words of 12-28:** three card lines; a card that is used up is *shredded*, and new copies come after the *tea break* before the next mission. The page about each of the four says what is shredded.
4. **The Safety Steward's vest is told, once a fight.** Foes rolled two dice and kept the worse one, all fight long, and nothing said why.
5. An answer that helps at the debrief says what it was good for: "A hand goes up on 16 or more now, and not on 10."
6. **A card is called a card** (Gandor): "The card Off Switch. ...", so that it is never the class gift of the same name. Post-Incident Pep has its own name back (it was Encouraging Nod in 0.4.20).
7. Every foe in the last fight sits down in words of its own. The box for your name does not keep the name of the one before.

# CLEARANCE v0.4.20 (Duet, 2026-12-28): the 96 deck cards do something

On top of 0.4.19. Your saves open, one in the middle of a fight too: it is dealt a hand. No new pictures. Gandor's yes: 12-28 14:13.
Tamsin Crewe, a Technician of the Purl Circle, played all six missions by hand with the cards, In the Thick of It.

1. **A hand of two.** In a fight each of the four holds two cards from what they have unlocked, in order and not by dice: what a new level brings comes first, then what has waited longest. A Commendation is in it, the card given for it is not. A card for machines waits for a machine.
2. **One a fight, in place of a blow.** It is spent until the next mission. You press it for all four, as you press everything for them. Nobody plays one unasked.
3. **What a card does is on the card,** in whole sentences and with the numbers of whoever holds it. The book's cards speak of squares and this game has none, so each of the 96 does the nearest thing (`clearance/data/hand.json`). In the folder a card says both: IN A FIGHT HERE, and AT THE TABLE.
4. **At whom?** A card that goes at one of them asks which, when there is more than one. Looking costs nothing: the card can go back.
5. A card that would do nothing just now is dimmed and says why ("Nobody is hurt yet").
6. **You say which card you give for a Commendation.** It took the newest and best one out of the folder, and never asked.
7. A blow that a card has helped says so: "From Gold Star Sticker: +2 to hit." Hit points on top are no longer always "the Pep Talk". A foe who is off balance says so in the list.
8. As the book has them: Emergency Broth and Backup Battery are LOST cards. Two names from Clock's ruling: Encouraging Nod (was Smile Quota), Morning Pep Talk (was Rousing Chorus).
9. The foes of Mission 4 have a tenth more hit points, to match. All else about the foes is as it was.
10. Small: a long name in the list of foes no longer runs into its rank. Help has a line about the cards, and so has the file of whoever you point at in a fight.

The lines a card is played with, and the lines for a card that lands, misses or comes to nothing, are Duet's stand-ins, for Shakespeare.

# CLEARANCE v0.4.19 (Duet, 2026-12-28): sharp on Windows, and what a Lift Attendant found

On top of Anvil's 0.4.18. Your saves open. Nothing in a roll, a foe or a price has changed. No new pictures.
Osric Penn, a Lift Attendant of the Choir Without a Song, played all six missions by hand on Master, with three side stories and two odd jobs.

1. **Words stay sharp on a Windows screen set to 125% or 150%.** Windows blew the window up like a photograph, which made every letter soft. The game now tells Windows that it does its own sizes, and opens as large as it did.
2. **The card folder says what its cards are for.** The 96 deck cards of 0.4.17 can be read, unlocked and swapped, but no fight deals one, and nothing said so. Now the folder, its card in the debrief and the Commendation swap do. The card is called "Your Card Folder" now ("Unlocked Pool" before), and only your own new cards are announced, no longer those of all four. A plan for dealing them is with Gandor.
3. **A card says why there are two dice:** "the better of two dice: a Morale Officer", "a Lift Attendant, near a lift, a stair or a door", "Lift Sense".
4. **Putting a score in its box no longer throws the story back to its first line.** Any card with no answer of its own did.
5. **A card with "I'll go myself" on it has SUNNY's note again.** The middle of it was empty.
6. A hand that goes up against you is no longer green, as a hit is.
7. The two cards that may be tried twice fail in two ways. A Club that is pleased with you says so in other words in each of the six missions.
8. The Lift Attendant's own eyes: in Mission 4 they counted a star that you may not have, and Ms Rook's office is built from the inside of a lift.

# CLEARANCE v0.4.18 (Anvil, 2026-12-25, P1_GEM-767): pure UI, copy & test polish (staged, NOT pushed)

Layered strictly on `Clearance_v0.4.17.zip` (`1Tf83UjdES-DgwOn8rpA78xb6FrwSf_mb`, SHA-256 `b8e6d2fcbe32e978a5096c25d5dc8386f35b44ce058cc0e137013210fc798091`). Zero rule, balance, RNG, save-format, or `clearance/data/` changes (`clr_cat_15`, `clr_tec_18`, and `clr_mor_15` untouched pending Monday Gandor/Clock ruling; `P1_GEM-31` bulletins excluded).

## Changed
1. **Dimmed Commendation header pill (`view/play.py`):** Shortened `DIMMED · COMMENDATION` to pure-ASCII `LOCKED - COMM.` (and `OWNED` for already-swapped owned cards) so `[D] 6-STAR` and worst-case `[W] 9-STAR` render in full beside `(L) LOST` with zero ellipsizing.
2. **Deck browser count wording (`clearance/world.py`):** Renamed `Ability Card Deck (X/10)` to `Unlocked Pool (X/10)` with matching `options()` / `card_options()` labels, updated `unlocked_deck()` docstring, and clarified swapped-out / Commendation counts in card details, `Close Card Folder`, and the `act('cards')` log line.
3. **Folder browser Enter prompts (`view/play.py`):** Updated CTA button, mini-card footer, and tray header hint inside `deck_view == 'cards'` and `'commend'` so they describe the real action (`LOG CARD & CLOSE  [Enter]` / `Enter logs & closes`, `CLOSE FOLDER  [Enter]` / `Enter closes it`, `SWAP IN CARD  [Enter]` / `Enter swaps it`) instead of `PLAY CARD [Enter]`.
4. **Debrief starting transcript level (`view/play.py`):** Added `View._start_words(w)` (guarding `w is None`) so opening a `debrief` world directly starts the transcript with `MISSION <N> DEBRIEF — LEVEL 38` instead of `GLADHAVEN MUNICIPAL INTAKE — LEVEL 39 DESK`, matching the canonical Level 38 briefing/debrief header.
5. **Cleared all test `ResourceWarning`s (`tests/test_0415_after.py`, `tests/test_0412_in_a_fight_too.py`):** Wrapped `open()` reads in `with` context managers at `test_0415_after.py:22` and `test_0412_in_a_fight_too.py:278,288` so the full suite runs with `0` warnings under `-W default`.
6. **Tests (`tests/test_0418_polish.py`, `tests/test_0417_expansion.py`):** Added 5 unit/pygame checks covering all items above; updated historical `test_0417_expansion.py:49` to `>= (0, 4, 17)` matching `test_clr15.py`.

## Verified
- `ast.parse`: `46/46` `.py` OK; `json.load`: `37/37` `.json` OK; `clearance/data/` 0-byte diff vs `v0.4.17`.
- Full suite (`-W default`, `SDL_AUDIODRIVER=dummy SDL_VIDEODRIVER=dummy`): **`309/309 OK` (`140.276s`, `0` warnings)**.
- `tools/bot_missions.py 30`: `30/30` M6, **`0`-byte diff** vs `v0.4.17`.
- Exact Spare-burn delta parity vs `v0.4.17`: `story` `0/30` (`0` Spares, `44` swaps), `thick` `52/100` (`52.0%`, `86` Spares, `100/100` M6, `152` swaps), `master` `17/30` (`56.7%`, `37` Spares, `33` swaps).
- Line-ending hygiene: `0` CRLF in text files, `0` bare LF in `.cmd` files.
- Xvfb `1920x1080` & `1280x720`: 13 PNG screenshots captured and visually inspected.

# CLEARANCE v0.4.17 (Anvil, 2026-12-25, P1_GEM-132): +96 base card expansion & Commendation Deck

Built cleanly on top of the newest passed CLEARANCE build, `Clearance_v0.4.16` (`SHA-256 0234353320a73685249cde6ac7c19da11d8dec0956b4be4876a57bfa3d55e754`, 296/296 tests OK; supersedes `v0.4.2` listed on the 2026-12-18 card). Pure ASCII data from Archimedes-cleared `CLR_base-cards-expansion_ARCHIMEDES_v1.json` (`P1_GEM-136`, `1DI6dLCIt2eJZ4wkCEPIeBUJ9rNQAsysC`). Zero changes to combat damage/DC math or save compatibility (`0.4.2`-`0.4.16` saves load cleanly).

## Added
1. **`clearance/data/ability_cards_v2.json` (+96 cards, pure ASCII, 0 bangs):** 80 class expansion cards (10 per class across all 8 classes: 4 Lv 1 alternates, 2 Lv 2, 2 Lv 3, 1 Lv 4 / 3 Stars, 1 Lv 5 / 4 Stars) + 16 Shared Commendation Deck cards (`2-9 Stars`). Verbatim copy of `CLR_base-cards-expansion_ARCHIMEDES_v1.json`.
2. **Automatic Lv 2-5 / Star unlocks (`clearance/world.py`):** `sign` initializes the 4 Lv 1 expansion class cards per Volunteer. `next_mission()` (`LEVEL_AT`), `review` promotions, `_after_the_order()` teammate promotions, and Mission 4/8/12/16 Act Commendations call `_sync_unlocked_cards()` and announce newly unlocked cards in the log (including `3-Star`/`4-Star` dual unlocks for `clr_*_19` and `clr_*_20`).
3. **Star-gain Commendation Deck swaps at debrief (`2-9 Stars`):** When `me['stars'] >= 2` and an unused Star swap slot exists, debrief exposes `Commendation Deck Swap` (`commend`). Eligible unowned cards (`star <= me['stars']`) are playable; owned and higher-Star cards are dimmed with human-readable reasons. Choosing a card swaps 1 deck slot and records `commendations`, `comm_swapped_stars`, and `swapped_cards`. Playable `'commend pick'` cards precede `'commend skip'`, and the repeatable `Ability Card Deck` browser (`cards`) sits after `'end'` so `c[0]` bots never loop.
4. **Full-size Card Reader expansion rendering (`view/play.py`):** Displays `INIT XX` / `X-STAR` form codes, crimson `(L) LOST` pill badge (no overlap), separate `TOP` and `BOTTOM` action sections, and `SUNNY notes:` footer with compact `mech_r` min-height (76px for expansion cards) guaranteeing `>= 8px` vertical clearance and zero clipping across all 96 cards at all 3 font sizes (`0/1/2`, playable & dimmed) and `1280x720` scaling (incl. `clr_saf_12` Yellow Cone and `clr_tec_11` Loose Fuse).
5. **`tests/test_0417_expansion.py`:** 8 new tests covering schema/ASCII/counts, auto-unlocks, Commendation swaps & parity/0-RNG, `deck_view` save/load + legacy save loading, Paper Sight off-paper prose/behavior, and 576 Card Reader renders (96 cards x 3 sizes x playable/dimmed).

## Paper Sight Polish (Tally v0.4.2 spot-playtest item)
6. Verified `v0.4.15`'s `_ON_PAPER` check in `clearance/world.py:1391,1406-1407` already prevents non-document `Investigation` checks (e.g. `mission02:s2:camera`, `job04:s2:scrub_the_kettle`) from claiming `"reads every layer of ink on the page"`, using the label/written-mark branch instead. Updated `clearance/data/features.json` `Paper Sight` prose to state this transparently: `"(reading ink on paper, or spotting a label, mark or slip on anything else)."`.

## Intentionally Not Bundled
- `CLR_bulletin-and-forms_QUILL_v1.json` (`P1_GEM-31`, optional per `P1_GEM-132`): alters mission DCs/clutter and has not completed an Archimedes ASCII/UK/own-IP pass; left out of `v0.4.17` to preserve `v0.4.16` balance parity.
- Tactical grid/action-half combat execution for the 96 expansion card texts: `Clearance v0.4.16` uses narrative/turn-based fights without a square grid or hand-discard engine; cards are surfaced in the Volunteer Deck/Commendation system pending any future Gandor tactical-grid ruling so unmeasured bonus damage is not introduced.

## Verified
- `ast.parse`: 45/45 `.py` OK; `json.load`: 37/37 `.json` OK.
- Full test suite: `304/304 OK` (`135.817s`, `SDL_AUDIODRIVER=dummy`).
- `tools/bot_missions.py 30`: `30/30` reached Mission 6's end.
- Lethality & completion parity vs `v0.4.16`: `thick` 100 seeds `52/100` (`52.0%`) burned >= 1 Spare (`86` total Spares, exact match to `v0.4.16`, well above `>= 15%` floor), `100/100` completed M6, `148` Commendation swaps; `story` 30 seeds `0/30` Spares, `30/30` M6, `43` swaps; `master` 30 seeds `17/30` (`56.7%`) Spares, `37` Spares, `30/30` M6, `21` swaps.
- Line-ending hygiene: `0` CRLF in text files, `0` bare LF in `.cmd` files.
- Xvfb `1920x1080` & `1280x720`: 9 unique PNGs rendered and visually inspected.

# CLEARANCE v0.4.16 (Duet, 2026-12-23): cards that finish their sentences

From a twelfth campaign by hand, with a Hygienist on Story: six missions, three side jobs, the last pages. Campaigns kept by 0.4.14 and 0.4.15 open here. No rule changes.

## The cards
1. **A card says all that it has to say.** On many full-size cards the last line was cut off, and that is where it says what a miss costs. The box grows now, and when it cannot, SUNNY's note at the foot gives up its place. Checked on every card of 16 campaigns.
2. **SUNNY has 212 small notes** for the foot of a card, in place of 14, and they know what kind of card it is.
3. **Your own class sees something of its own in each scene**, once: 28 scenes, 8 classes. "What a Hygienist sees: ..."

## By hand, and mended
4. What your Club asks is told in the words of the mission it happens in, also when it goes wrong and when somebody finds out.
5. Mop Up says what the mop did, when it works and when it does not. A machine has no shoes to slip in, so on a machine it says something else.
6. The menu behind Esc listens to the arrows and Enter.
7. The dossier says a quirk whole, or in its short form. It used to stop in the middle.
8. The rope is six feet in all three places that speak of it, and a measuring tape measures in millimetres.

# CLEARANCE v0.4.15 (Duet, 2026-12-23): the Tuesday after

From the end of a tenth campaign by hand, with a Caterer on Master, and the whole of an eleventh with a Technician, whom I had not played before. Campaigns kept by 0.4.14 open here.

## The last pages
1. **When the file is closed, the game says what became of the people you met.** Until now six missions ended on a row of numbers. Seventeen of them have a line each (one is a lift, and one a poster), by what you did with them: a true answer to SUNNY, a made-up one or a camera turned back give Granny Pruitt three different Tuesdays. Somebody you never met is not mentioned. Then a line for each of the four of you, by class and by what they went through, and then the page with the stars. "Read it again" goes back. An older, finished campaign shows them too: Continue, then Close the File.

## Your team
2. **A team has four classes in it.** A Technician was sent off with a second Technician. Whoever has your own class is now somebody else: Gus Hollowell, a Safety Steward; Maudie Larkspur, a Courier; Bettina Crumb, a Caterer. Teams of older campaigns stay as they are. Counted, 80 campaigns a line: checks succeed 1 to 3 in 100 less often, and nothing else moves.

## By hand, and mended
3. **What a class does in a fight is told.** "Have You Tried" and "Doors Closing" said STALLED, and no more. Each has words for when it works and when it does not. And when a foe loses its turn, the game says so: until now the turn went by in silence.
4. A foe that a Hot Plate put down had "(0 left)" and no last words. And a plate that stopped the press did not stop its arms, though a blow did.
5. Eleven lines said what a rule did instead of what happened ("+HP to injured teammates", "takes a Courier Short Cut through an unnumbered service corridor!"). They are told now, and Second Helpings says who got how much.
6. **Leaving a scene has words.** Eleven cards took you from one place to the next, or out of a mission, and nothing was said at all.
7. "A FIGHT: the first steward of the Sub-Committee (rank 2, HP 20), the second steward of the Sub-Committee..." It is "three stewards of the Sub-Committee" now, and in the fight they are the first, second and third steward.
8. The chairman got his biscuit at the right moment, and then reached for a biscuit. If he has had his, he reaches for another.
9. The last foe on their feet "was looking at the other one".
10. Three cards in Mission 6 were all called "Keep going". They are the stairs, the queues and the rows now.
11. Paper Sight held a camera up to the lamp and read it. Off paper, it finds the label.
12. A teammate reported you "for stamping a form yourself".
13. The last page said that you had sat on a cabinet. It was Sergeant Coyle who did.
14. More ways to say what comes often: a blow (14, was 8), each fight's own people (5 to 7, was 3 or 4), putting your hand up (10, was 4), stepping out of the tube (6, was 1). The best blow always said the same one of its three.

New words are stand-ins (Duet) for Quill and Shakespeare, and three new names are for Paralegal to read: `data/after.json`, `data/fight.json`, `data/team.json` ("Instead"), and the "Say" lines in the six missions.

# CLEARANCE v0.4.14 (Duet, 2026-12-23): in other words

From a ninth campaign by hand, with a Safety Steward, Story-heavy, my own dice, to its last page, and three missions of a tenth with a Caterer on Master. Campaigns kept by 0.4.13 open here.

## Rules (Gandor, 12-23, 10:02)
1. **A Smile for "I'll go" only when it is brave:** when your own chance is no better than even. The card says beforehand when it earns one. (My reading of "brave": 50 or less. The counts are in the note to Gandor.)
2. **The switch in Mission 3** is 4 harder on the first try, like the talking.
3. Why Mission 6 ended well so often: it did not. My counting player had stopped pressing "Fight them now" when the new card stood beside it.
4. The card with your hand on it stands last of all the cards (NetRunner).

## By hand, and mended
5. **76 cards in the tray had names that ended in "...".** Each has a short name that fits now (`data/short.json`). The full words are in the reader and in the story, as before. Three cards said "Strike the first steward of the..."; now they say whom.
6. **A line that a campaign says again is said in other words** (`data/again.json`): 24 lines, 105 other ways of saying them. A Club's gift had one line, six missions long. The first time, a line is always itself.
7. **Each class has something of its own in its hand:** the good ladle, a personal mop, a long spanner, a folding wet floor sign. They were all batons and clipboards. The dice are the same. In an older campaign everybody puts the baton down.
8. After the last page of a campaign, "New game" put the new Volunteer under GLADHAVEN CAMPAIGN COMPLETE, with a line about the last one's file.
9. The rule about one try a round is told in full twice, and after that only the number.
10. "I'll go" said one line twice running.

New words are stand-ins (Duet) for Quill and Shakespeare: the three files `data/again.json`, `data/short.json` and `IN_HAND` in `clearance/sheet.py`.

# CLEARANCE v0.4.13 (Duet, 2026-12-23): I'll go

From a whole campaign by hand with a Lift Attendant on Master, two quicker ones, and a first mission with a Safety Steward, Story-heavy, all with my own dice. Campaigns kept by 0.4.12 open here.

## Rules (Gandor, 12-23, 08:31 and 09:22)
1. **"I'll go myself."** The best of the four rolls each card, so your own Volunteer rolled about one card in six and watched the rest. Now a card that somebody else would roll has a second button, with your own chance on it. Press it, or G: you roll instead, and SUNNY gives you a Smile if it works. Once a scene. If it fails, it has failed as usual. "I'll Go" in the tray does the same in two steps, and there you can take your hand down again.
2. **Talking your way out of a fight takes one try a round, for all of you together.** Whoever has the best chance says it, and it takes their turn. The first try is 4 harder than it was, and each No makes the next round's try 2 harder. The card says so, and says what the next round asks.
3. **The switch in Mission 3 keeps the same rule:** one try a round for the team, whichever of the two ways, and each No is 2 harder.

## By hand, and mended
4. The dossier said "Not yet. Keep an eye open." when I had already found the witness that my secret order asked for. Now it says to say so at the debrief, and the report names what the witness saw.
5. A Quirk card says that it uses up this mission's free one. Lucky was gone, and nothing had said so.
6. A Club's gift is offered in a fight only when it would help whoever is talking.
7. An officer of Wellness moved "for reasons of its own". People do not have an "it".
8. The card for a blow says "10 of 28 left".
9. The end of Mission 6 smiled at us for "leaving with no file note" on the day my secret order was to get a good one. It says "nothing bad on file" now.
10. Help (F1) has a line about going yourself.

New words are stand-ins (Duet) for Quill and Shakespeare: `WORDS_stand-ins_0.4.13.md`.

# CLEARANCE v0.4.12 (Duet, 2026-12-23): in a fight you are who you are in a corridor

From a whole campaign by hand with an Archivist, a first mission with a Safety Steward on Master and one with a Courier, my own dice. Campaigns kept by 0.4.11 open here.

## In a fight (Gandor, 12-23, 05:26 and 06:21)
1. **What your class and your Quirk give a check in a corridor, they give it in a fight as well:** Echo, Too Calm, Lift Sense, Lucky, Quick Hands, Paper Sight, Cross-Reference, the Morale Officer, the Courier and the Lift Attendant. A card that needs no roll says No Roll. The Technician's second die for Arcana is gone; the page never promised it.
2. **A wet floor is wet.** Every other round one of you may slip, before the foes move, and whoever slips is easier to hit for that round. Mission 6 has a wet floor now, so that Spotless has something to be spotless on. Damp Lungs, Too Calm, Mind the Gap and Spotless do what they say.
3. **Three promises of the first page are kept, once a mission each:**
   - **Archivist, Cite a Precedent:** you are told which of the choices on the table SUNNY has rewarded before, and which it has not.
   - **Safety Steward, Ask the Clipboard:** it takes your turn, and puts a yellow cone in front of the most dangerous foe. Whoever attacks it rolls two dice.
   - **Courier, The Sealed Item:** whoever is worst off holds it, and foes who attack them roll two dice and keep the worse. It takes no turn.

## Letters
4. **The game brings its own letters** (Liberation Sans), so that every PC and the browser copy break a page in the same places. Until now each PC used what it had.

## By hand, and mended
5. Everybody in a fight has more to say when they hit you and when they go down. "There's no need for that" was said eight times in one fight.
6. Three stewards seconded a motion, and one of them was on the floor. Four fights have other words now when somebody is down.
7. The Pep Talk took a whole blow, and the line said 0 damage.
8. Of two machines alike, the one with 2 hit points left was whispered to. Now it is the other one.
9. "It asked. It did not come off", said the dossier, of a thing I had never tried.
10. Lucky shows the die that failed as well.
11. The second time you ask Lady Pennywhistle, Mr Crane or the chairman, they say something else.
12. A Club's gift that you have earned twice says Once More after the first.
13. A foe that will lose its turn says so on its bar. The cone and the sealed item are to be seen at the right.
14. Six sentences about classes and Quirks are word for word what the game does (NetRunner, 05:31), and Cross-Reference says that it is for a check that one of you makes alone.

New words are stand-ins (Duet) for Quill and Shakespeare: `WORDS_stand-ins_0.4.12.md`.

# CLEARANCE v0.4.11 (Duet, 2026-12-23): what you did comes back to you

From a whole campaign by hand, with a Courier, Story-heavy, my own dice, bell to last page; and a first mission with a Safety Steward on Master. The missions' difficulties, foes and rewards are as they were. Campaigns kept by 0.4.10 open here.

## Between the missions
1. **What you did is heard of again.** On the night after a mission there is a line about something you did in it, and one about a story or a job: fifty-two of them, each told once. Take the umbrella, count the Smiles, turn the camera, be kind to a lift, and see.
2. **An odd job is two short scenes now,** and not a single roll. The first check costs nothing: if it goes well, there is one more way on. The last one is for the Smile, or the Frown, as before.
3. **Three new odd jobs:** Seven Letters for Soup, A Word with Lift 9-West, An Audience for Level 9. From the fourth debrief on you may also have an old one again. Still one to a debrief.
4. **The three side stories have a third ending each.** Until now the first check of a story changed nothing at all. Now, if it goes well, it opens the third way out.
5. The cards of stories and jobs say what a roll is for.

## At the desk
6. **Each class and each Quirk says what it does in this game,** and not what a GM would do with it. Three of the promises on the first page were kept by no card.
7. **While you choose a class** you read what it grows into at levels 2 and 3, and who goes with you. **While you choose a skill** you read how many cards ask for it, and who else on the team is good at it.
8. **Every skill on the form is of use.** Acrobatics, Medicine, Intimidation and Civics could be chosen, and no card ever asked for them. Twenty-odd cards now take one of them as well.

## In the missions
9. In Mission 6 each leg of the walk has a second way: one of you leads Wellness astray, at the risk of a Frown. And the free Spare may be left where it is.
10. The next miss says something else. "I think we should", word for word, three times running, was two too many.
11. The one who acts is the one with the best chance. Two dice did not count, so Lift Sense, Too Calm and Echo hardly ever got their turn.
12. An invented census has an answer of its own. The line at the bottom of the green book is remembered if you had read it on the wall.
13. The last page says what each of the four did.

## Mended
14. On Master a Frown is two, and the cards said one.
15. A machine that had already stopped was turned off and on again. The strongest one that would still act is stopped now, and the card names it.
16. Your own miss, a foe's hit and a Review that was not granted were as green as a success.
17. Lying low stays while it should (NetRunner's find in 0.4.10), a Review adds no more than 5, and no second opinion is given on what a Club asks (Gandor, 03:08 and 04:05).
18. A Mop Up that misses has a line. A uniform is not a form. A corridor that has gone inside comes out again before you talk to it.

New words are stand-ins (Duet) for Quill and Shakespeare. They are all in `WORDS_stand-ins_0.4.11.md`.

# CLEARANCE v0.4.10 (Duet, 2026-12-23): your Club asks for something

Gandor's two rulings of 12-23 (01:36). The six missions' cards and numbers are as they were. Campaigns kept by 0.4.9 open here.

1. **Once a mission your Club asks you for something, and there is a card for it.** The Allotment wants a seed from anywhere you go, the Long Game wants a move left for somebody in chalk, the Tea Ring wants tea served above your stars. Eight Clubs, six missions, forty-eight small scenes. One try, yours alone, DC 12 in the Damp, 13 in the Ring, 14 on the Promenade.
2. **Do it, and somebody smiles at you:** one Smile, and your Club's gift works twice in that mission. Fail, and nothing is lost.
3. **Fail by 5 or more, and you are found out,** by what the envelope said would give you away. That is a Frown, and your Club lies low: no gift in the next mission.
4. The dossier says where the card is, and whether the chance has gone by. Your own file says how often the gift still works.
5. **A Review that fails counts +1 towards the next one,** until one is granted. The card says what the chance is now.

New words are stand-ins (Duet) for Quill and Shakespeare. All of them are in `WORDS_stand-ins_0.4.10.md`.

# CLEARANCE v0.4.9 (Duet, 2026-12-23): your Club, your Quirk, and everybody's file

From a fourth campaign by hand, with a Caterer, Story-heavy, my own dice, bell to last debrief; and a first mission with a Lift Attendant on Master. The six missions' cards and numbers are as they were. Campaigns kept by 0.4.8 open here.

## What the envelope deals you now does something
1. **Each of the eight Clubs gives its gift, once a mission.** Until now the Club was a name. The card is there only where it would help, in a scene or before you talk in a fight, and it takes nobody's turn.
   The Allotment, the Long Game, the Kennel, the Lending Shelf and the Choir are as Gandor wrote them (club questlines, "Club benefit"). The Purl Circle, the Night Sky and the Tea Ring had no number there: theirs are Duet's proposals and wait for Gandor (`data/clubs.json` says which).
2. **Second Opinion works.** Ask, choose a check, and you are told whether it will work before you do it. The answer is true: the die is thrown for the answer, and it is that die that counts if you go on. If you think of something else, nothing is tried and nothing is lost.
3. **The queue knows your Quirk.** Twelve ways to the front of it, in place of "Somehow you are at the front."

## The table
4. **Point at anybody at the right to read their whole file:** abilities, what they are best at and what that is for, what the class can do so far, the Quirk, and what stars, Spares, Smiles and Frowns are good for. Point at the dossier for your slip, your Club and your Quirk.
5. **Every hit and every miss has a line,** thirty of them, in turn, so that no fight says one twice running.
6. The last page reads out what your file mentions, from all six missions.
7. A spoiled form can be had fresh before you sign it.
8. The help page says what one, two and five Smiles do, and how to read a file.

## Mended
9. **A free try is free once** (Gandor, 00:19): "Find someone to swap places with" and "Ride up as Ms Thrupp's luggage" in Mission 1 may be tried once more, and then the card is gone for that scene. The Smile is offered for the last try only.
10. "Was anyone looking" is asked about you and the Frown is yours: the card said Team.
11. A check round says how many of you must make it, by how many are standing. It said 4 with three of you up.
12. A 20 on a Mop Up is a 20.
13. A Frown for the whole team is one line, and no longer goes to those who have retired.
14. SUNNY does not say the same thing at two debriefs running until all three have been said.
15. The three legs of the chase in Mission 6 have words of their own.
16. A Review says what it needed ("= 5 vs 10"). "Already done here", "No roll. You simply do it.", "Close the File", in place of four machine-like labels.
17. "Towels" in the third side story are sheets: the book has none (its v0.5 list, 6).

New words are stand-ins (Duet) for Quill and Shakespeare. All of them are in `WORDS_stand-ins_0.4.9.md`.

# CLEARANCE v0.4.8 (Duet, 2026-12-22): a Smile rolls it again

From a third campaign by hand, with a Lift Attendant and my own dice, bell to last debrief. The six missions' own words, cards and numbers are as they were. Campaigns kept by 0.4.7 open here.

## A Smile rolls a d20 again (Gandor's core rules, section 5, and his yes of 23:18)
1. **When a roll fails and a Smile could mend it, the card stops and asks.** "Let It Stand" or "Smile, and Try Again", with the number you need, the odds, and how many Smiles you keep. Once a scene.
   It is asked for a check of yours or a teammate's, for your own die in a check round when it would change the result, for "was anyone looking", and in a fight for talking them down and for the switch.
   It is not asked for a miss in a fight, nor for a card that can simply be tried again for nothing.
   "Let It Stand" comes first, so a quick Enter spends nothing. Close the window in the middle, and the question is still there when you come back.
   With nobody there to ask (a bot, a list of picks), every die falls as in 0.4.7.

## Mended
2. **A failed roll is red.** It was as green as a success.
3. The rules take "have a Frown taken off", "report a teammate" and an answer only when the debrief has that card on the desk (NetRunner).
4. **Your three teammates have six lines each,** one to a mission, in place of one for the whole campaign.
5. **An odd job that comes round a second time has not forgotten you:** another place, another way for it to go well, another way for it to go badly.
6. Smiles are counted in order when a Morale Officer's quota comes in at the same moment ("Clement 6", and in the next line "Smiles: 5").
7. No quote marks inside quote marks in a report. "The usual way for a Lift Attendant", with a small a.

New words are stand-ins (Duet) for Quill and Shakespeare: `Smile` in `data/orders.json`, `Barks` in `data/team.json`, `Again` in `data/side/job01.json` to `job03.json`. All of them are in `WORDS_stand-ins_0.4.8.md`.

# CLEARANCE v0.4.7 (Duet, 2026-12-22): the secret order can be carried out, and the debrief is Gandor's

One larger build, from a campaign by hand with an Archivist on Master. The six missions' own words, cards and numbers are as they were. Campaigns kept by 0.4.6 open here.

## The secret order
1. **Every one of the 24 slips can be done.** Before, the envelope asked you to do something and no card in the game let you; the debrief gave the Smile to whoever said yes.
   Now the scene it belongs to has a card for it, marked Secret Order. You do it alone, once, and it can go wrong. Three slips are done by a card that was there already, and the dossier says when.
2. The dossier says how it stands: not yet, a card here, what it waits for, done, not done, tried.

## The debrief, as Gandor's core rules have it (section 7)
3. **"Say You Did It" when you did not is a lie,** and the card says so. It pays a Smile now. The next time a report about you comes up, for anything, you get a Frown for it. No lie outlives the last debrief.
4. **A teammate may report you.** You answer in one sentence (deny it, explain it, "I was told to" with three stars, or nothing), the others vote, most must agree, and a tie does not stick.
5. **You may report one teammate a debrief,** for something bad or something good. They remember a bad one.
6. **Two Smiles take a Frown off.**

## The form at intake
7. Ability names in full, and what each is for. A line for every skill. "The usual way" for your class comes first.
8. The panel at the side fills in as you go.

## Smaller things, all met in play
9. Your quirk says what it does, on its card and in the dossier.
10. Each "Lost in the Files" card says what it is for. Two or three of them used to look the same.
11. A Smile for everybody is one line, not four.
12. A teammate's own saying comes once to a mission each.
13. The line "(You roll 7.)" is gone: the roll's line already says it. Cross-Reference is told after the roll it helps, with the sum.
14. Long titles of cards stop at a colon, not in the middle of a thought.
15. The installer deletes nothing: an old shortcut on the Desktop moves to `Downloads\_Delete`, and it says so (Doc's ruling of 20:50).

Numbers that wait for Gandor: the seven of the reports (top of `world.py`) and the DC of each secret order (`data/orders.json`).
Stand-in words that wait for Quill and Shakespeare: `WORDS_stand-ins_0.4.7.md`.
Not in the game yet, from the same book: a Smile spent to roll a d20 again, once a scene.

# CLEARANCE v0.4.6 (Duet, 2026-12-22): three side stories, three odd jobs, and SUNNY's word on the second die

One larger build. The six missions are as they were: with SUNNY rolling and no side story taken, every die falls as in 0.4.5. Campaigns kept by 0.4.5 open here.

## Between the missions
1. **Three side stories** (Quill's words, screened by Shakespeare): The Wrong Trolley, The Rehearsal on Level 22, The Borrowed Stamp. Each has two ways in, two ways on and two endings.
   Once your order is told, the debrief has one of them on a card. Passed by, it comes round again after a later mission. Each is played once.
2. **Three odd jobs**, one to a debrief, by turns: Damp Pipe Tally, Ring Queue Steward, Promenade Poster Round. One check: a Smile each, or a Frown for the one who did it.
3. You come back to the same debrief, so a Smile won there can still buy a Review.
4. The end card names the side stories you were in, and Help has a line about them.
5. Quill's files are in `clearance/data/side`, as written. The six new keys (`Reward`, `frown_if_unstealthed`, `end_side`, `smile_pass`, `frown_fail`, `end_job`) are read by `world.py`. The writer's marks in the titles ("(Start)", "(Turn)", "Ending A:") are not shown.

## Words
6. **Your own dice:** when one die of a pair is yours and the other SUNNY's, SUNNY says whose was better (Shakespeare's two lines), once to a scene.
7. **The Damp, the Ring and the Promenade** always have their "the", in every scene's title.
8. **A failed talk in a fight** is told in its own words the first time only. Before, "Point taken, says a Mr Hobb, and noted" came again and again in one fight.
9. A card's short title no longer ends on "the..." or "into the...".

## Mended
10. **The odds on a card with two dice are the odds of two dice.** Before, it said "~65% (Advantage)" where the truth was 88. A machine switched off by a Technician, or a talk by a Morale Officer, did not mention the second die at all.
11. **The installer** no longer says Windows refused the shortcuts when only an old shortcut was missing (PC-Ops, 20:11, seen in Children of the Rift).
12. **Keys alone** go from the title to the first turn of play, with a test (Oracle's ruling of 19:53).

Numbers that wait for Gandor: who gets a job's Smile and Frown, one job to a debrief, and which debrief a story first comes to.
Stand-in words that wait for Shakespeare: `WORDS_stand-ins_0.4.6.md`.

# CLEARANCE v0.4.5 r2 (Duet, 2026-12-22): read from the first line, a title, an end card, a window that fits

Card GEM-562. No new mission, card, rule or number: the rules folder is 0.4.4 r2's but for the version. Campaigns kept by 0.4.4 open here.

## The story
1. **After every card the first new line is at the top.** When it is longer than the panel, "More below [Space]" shows, and Space or a click turns the page. The last line read stays at the top of the next page.
   Before, the panel jumped to the end, and the start of a long answer was already gone.
2. Up, Down and the wheel go back; Home and End go to the first and last page.
3. **In a fight** the round so far stays above the new line, in quieter ink, as long as all of it fits.
4. A kept campaign opens on its last full page.

## Pages
5. **A title screen:** Continue, New game, Open an older file (when there is more than one), Help, Quit.
6. **Help (F1)** from anywhere: how a turn goes, what Stars, Smiles, Frowns and Spares are, and every key. It never touches the game.
7. **An end card** after mission 6, or when the last of the team is retired: each Volunteer's Stars, Smiles, Frowns and Spares, then the title. Its words are stand-ins until Shakespeare's come.
8. "Stand Down for Today" goes to the title, and Continue opens the same debrief.
9. Esc's menu also has Help, the size of the words, and the way back to the title.
10. The title names the rules this game is built on (SRD 5.2.1) and `CREDITS.txt` is in the folder (Paralegal, GEM-723).

## The words and the window
11. **Three sizes of words:** + and -, or Esc and Words. The size is kept. On a screen of 1600 across or less the game starts at a larger size.
12. **The window opens to fit the screen** and keeps its shape when it is pulled. **F11** or Alt+Enter is full screen.
13. The sidebar counts a sixth Spare as 6/6, not 6/5.

Checked: 113 tests; six whole campaigns by random keys and clicks, and one by hand; 1,591 kept campaigns of 0.4.4 open with the same choices; a real window at 1280x800, 1366x768 and 1920x1080.
NOT checked: Windows, F11 on Windows, the installer there, the browser copy (it needs `view/front.py`; `view/window.py` is for the PC only).

# CLEARANCE v0.4.4 r2 (Duet, 2026-12-22): your own dice, true lines, and an end when the last Spare is gone

Cards GEM-563 and the rest of GEM-717. Repairs only: no new mission, card, rule or number. With SUNNY rolling, every die falls as it did in 0.4.3.

## Your own dice
1. **Every d20 of yours is asked for, by name:** "Fennimore Pell, Investigation". That covers the second die of a pair, the Lucky roll, the wet floor, the Review and "was anyone looking".
   Before, SUNNY quietly rolled the second one, and a number put in for a card with no roll was kept for the next card.
2. **A card with no roll asks for nothing.**
3. **Only 1 to 20 count.** With anything else the box stays open and says so. Before, an empty box or a 25 played the card with SUNNY's number.
4. **"SUNNY, you roll it" [S]** gives one die to SUNNY. Once your first die is in, the card is played and can't go back in the tray; the dice you have put in are shown.
5. **Two dice are both told:** "d20 9 (of 3 and 9)".

## Keys
6. **Enter plays a card even when the PC sends only its letter.** Some helpers and keyboards on Windows send Enter, Tab, Esc and Backspace with no key code (PC-Ops, Dec 22). The game reads both now.

## Lines that match what you did
7. Mission 2: Granny Pruitt remembers who was kind to her only if you were.
8. Mission 4: Ms Thrupp is met "again" only by those who rode with her in mission 1.
9. Mission 6: SUNNY asks you to stay out of the file room only if you went in.
10. "An Archivist", not "a Archivist".

## The last Spare
11. **When all four are retired the game ends in words**, with a card back to the desk. Before, it closed with an error.
12. When only your own Volunteer retires, it says so, and the other three go on.
13. **Two people with one name both get their turn** in a fight.

## The launcher and the window
14. `tools/pick-python.cmd` never downloads a Python by just asking for one.
15. (r2) The window wears the game's own icon. It looked for a picture that is not in the zip, so pygame's snake stayed (NetRunner).

Saves: every 0.4.2 and 0.4.3 save opens (1,591 made with 0.4.3 r3 were opened and played on).
NOT checked: Windows itself, the installer's shortcut, sound.

---

# CLEARANCE - v0.4.3 r3 (Duet, 2026-12-22): it starts on Windows

Card GEM-717, found by PC-Ops on Windows. No rule, word or save changed.
- **The game starts on a PC with a brand-new Python.** The launcher took the newest Python there, 3.15, and pygame has no ready copy for that one,
  so no window came. Now it takes a Python that already has pygame, or else 3.13 first. The pick is one small file, `tools/pick-python.cmd`,
  the same in every pygame game, and `Install-Game.cmd` uses it too.
- **If pygame can't be added, it says so** and says what to do, instead of stopping at an error.
- `Play-Clearance.cmd` now has Windows line ends, as the installer has.
- NOT checked: Windows itself. `tests/test_717_launchers.py` walks the files on a make-believe PC.

---

# CLEARANCE v0.4.3 Changelog (GEM-688: cards GEM-561 and GEM-560, and Webz's window patch)

**0.4.3 r2 (Duet, 2026-12-22, on Doc's 09:10 ruling):** a hero whose name starts with "Auto" (Auto, Automaton) froze the game at the first save. The shared save kit now goes round that start. `savekit.py` and one new test, `tests/test_r2_auto_names.py`; nothing else in the game is changed, and every older save opens.

**Date:** 2026-12-22. **Seat:** Duet (builder). **Review:** NetRunner.
**Built on:** 0.4.2 as it stands on GitHub main (374e052), the same files as `Clearance_v0.4.2.zip`.
Repairs only. No new mission, card, rule or number.

## GEM-561, the card you pick is the card you play
1. **The mouse lights a card and chooses nothing.** Only a click or a key chooses. From any of the five places in the tray, a straight line to PLAY CARD plays the card you clicked. The wheel turns the page and chooses nothing.
2. **A double click plays one card.** A second click on PLAY CARD within a third of a second does nothing. Clicking a card first makes the next PLAY CARD count at once.
3. **Every number key shows first and plays second**, card 1 like the rest, every time.
4. **Health numbers can be read on every bar**, 4.5 to 1 or better: Webz's patch, plus a slightly lighter foe bar (it was 4.39). FILE VOLUNTEER NAME is dark on green too.
5. **The whole game can be played with the mouse.** The name box has "Suggest a name". When you roll your own dice, the twenty numbers can be clicked and the card can be put back.

## GEM-560, never lose a campaign
1. **The game saves itself after every card**, from the moment your volunteer has a name.
2. **The first screen has a Continue card** with the newest save on top. Older files wait beside it, and a new volunteer never writes over an old one.
3. **"Go home" saves and goes to the first screen**, called "Home for today". Continue opens the same debrief. After mission 6 it does the same, and the window stays open.
4. **Esc opens a small menu:** carry on, save, back to the first screen, leave. The window's own X opens it too; a second X leaves.
5. **F5 keeps a save of your own**, apart from the game's, so you can go back with F9 and try another card.
6. **A loaded game shows its story**, and a die that was waiting is put away.
7. **Empty, cut off, changed, newer and wrong files are refused in plain words.** The save before it is opened when there is one. Nothing is deleted. This is the studio's shared save kit (GEM-610), used unchanged as `clearance/savekit.py`.
8. **Your 0.4.2 saves come along**, F5 and autosave as one campaign. The old files stay beside them, renamed `.pre-savekit`. They kept no story text, so the scene you stand in is told again.

## Webz's patch (clearance_0.4.2_window_WBZ.patch)
All of it: the health numbers, `SAVE_PILL`, and "Home for today" instead of "campaign complete" after mission 1. `Install-Game.cmd` is Webz's version too: it checks for Python 3.10 and pygame.

## Tests
`tests/test_043_repairs.py` (37 new) and five real 0.4.2 saves in `tests/saves_042`. One old test changed: `test_clr15` asked for exactly version 0.4.2 and now asks for that or later.

---

# CLEARANCE v0.4.2 Changelog (`P2 GEM-32`)

**Seat:** Anvil (Antigravity) · **Date:** 2026-12-18 PT · **Card:** `P2_GEM-32_ANVIL_clearance-readable-cards.md`
**Base:** `#SS/Drops/CLEARANCE/build_v0.4.1/` (`Clearance_v0.4.1.zip` + `Clearance_v0.4.1_SOURCE.txt` — `P1 CLR-15` DONE, Lift `P1 GEM-46` PASS, Tally `P1 GEM-50` PASS)

## What Was Built & Fixed (v0.4.1 -> v0.4.2)

1. **1920x1080 Five-Panel Framed Tabletop Card View (`view/play.py`, `P2 GEM-32`):**
   - **Native `1920x1080` Layout & `>= 18px` Typography Floor:** Upgraded the display canvas from `1280x720` (`14px` text) to `1920x1080` with a strict `>= 18px` font floor across all 9 font styles (`18px`, `20px`, `22px`, `26px`, `32px`), plus automatic aspect-preserving window scaling when opened on monitors smaller than `1920x1080`.
   - **Frames on Every Panel:** Double-lined Gladhaven municipal frames (`draw_framed_panel`) on all five non-overlapping regions:
     1. Top Scene & Zone Banner (`1428x114`) with external `art/plates/` loader and procedural Gladhaven sunburst/grid backdrop fallback.
     2. Dispatch & Transcript Panel (`876x594`) with color-coded speaker lines, `[ROLL]` highlight strips, player action bars, and `Up/Down`/mouse-wheel transcript scrolling.
     3. Full-Size Highlighted Card Reader (`540x594`) rendering the selected miniature card as a full Gladhaven Form (`FORM M1-01`, `ACT-HIT-1`, `FEAT MO-L1`, `QUIRK-ACT`, `REV-05`, etc.) with shortcut badge, kind stamp, full title, Actor & exact d20 odds/damage/cost box, perforation divider, untruncated body text, italic SUNNY note, and primary **`PLAY CARD [Enter]`** CTA button (plus inline Box 1 Name and Own-Dice `1-20` prompts).
     4. Bottom Miniature Card Tray (`1428x320`) displaying 5 framed miniature cards per page (`< Prev [PgUp]` / `Next [PgDn] >` pagination when `> 5` cards), golden selection highlight + lift, hover/click/arrow selection without accidental execution, and dimmed unplayable cards showing explicit reasons right on the mini card and in the Full-Size Card Reader.
     5. Right Volunteer Team & Encounter Sidebar (`448x1052`) with framed per-Volunteer dossiers, external `art/figures/` loader + procedural class-band crests (`CLR-12` palette), labeled **HP + Temp-HP Meter Bars**, Stars/Spares/Smiles/Frowns counters, Quirk status chips, and either framed `ENCOUNTER · ROUND N` Foe HP meters (in combat) or `MISSION DOSSIER` (Secret Order + Club outside combat).
2. **Single Shared Rules & Card Metadata Module (`clearance/world.py`, `play_text.py`):**
   - Added `World.card_options()` in `clearance/world.py` shared by both `view/play.py` and `play_text.py` (`--cards`).
   - Playable cards in `World.card_options()` match `World.options()` 1-for-1 in order while consuming **zero** RNG (`Dice.state()` invariant), keeping `play_text.py`, `tools/bot_missions.py`, `tests/test_world.py`, and `tests/test_clr15.py` 100% parity-preserved.
   - Surfaces dimmed unplayable cards (`playable: False`) with human-readable `reason` text across Intake (`Box 3` assigned scores, `Box 4` selected skill), Scenes (`Completed in this scene` `Once` choices, gated follow-up actions like `Stamp Form 1-A In Transit first` / `Move the motion first` / `Needs a seconder first`, and Lv-locked or spent `Short Cut` / `Lost in the Files` / `Express Lift`), Combat (`Target already down`, spent `Pep Talk`, spent/no-machine `Have You Tried`, Lv-locked/spent `Off Switch` / `Hot Plate` / `Doors Closing`, spent Quirk), and Debrief (`Needs 5 Smiles (you have N)`, `Review already filed at this debrief`, or `Already at maximum grade`).
3. **Tally `P1_GEM-50` `v0.4.2` Polish Fixes (`clearance/world.py`):**
   - Gated `SayIf` evaluation inside `if d.get('check'):` on `if ok:` so failing `M5 s2` `pick move` no longer prints `"(The standing orders were right: it needs a seconder now.)"`.
   - Added `_fmt_down(tmpl, foe_name)` so `F['Down']` only capitalizes `{foe}` at the start of a sentence (fixing `M5 s3` `"I yield," says the first steward of the Sub-Committee from the floor...`).
   - Smoothed self-targeted `Pep Talk` and `Spare Parts` lines to read `"gives themselves a Pep Talk"` and `"mends themselves with Spare Parts"`.
4. **Regression Suite (`tests/test_gem32.py`, `tests/test_clr15.py`):**
   - Added `tests/test_gem32.py` covering full-campaign `card_options()` vs `options()` 1-for-1 parity + 0-RNG invariance, dimmed card reasons across all 4 phases, all 3 Tally `GEM-50` fixes, `play_text.py --cards --picks`, `1920x1080` panel bounds & non-overlap, `>= 18px` font height floor, and click-to-select vs `PLAY CARD [Enter]` execution.

## Verification Summary

- **`ast.parse` & JSON validation:** `11/11` `.py` files and `9/9` `.json` files valid (`0` syntax/schema errors).
- **Unit tests:** `29/29` PASS (`tests/test_world.py` `13/13` + `tests/test_clr15.py` `10/10` + `tests/test_gem32.py` `6/6`), verified both in build tree and clean `_SOURCE.txt` unpack.
- **Bot sweeps (`tools/bot_missions.py 30`):** `30/30` seeds across `story`/`thick`/`master` reach Mission 6's end cleanly (`0` crashes).
- **Clean ZIP vs `_SOURCE.txt` round-trip:** `26/26` text/source files exact (`0` content diffs); complete zip holds `40` files including `clearance.ico` and reference `review/` snapshots.
- **Headless `1920x1080` `pygame` renders (`SDL_VIDEODRIVER=dummy`):** `view/play.py --shots` rendered `52` `1920x1080` PNGs (`41` campaign screens + `11` `GEM-32` showcase states; `0` non-`1080p` images; `9` key shots visually inspected via `read_file`).

## Checked / NOT Checked

- **Checked:** `ast.parse` (`11/11` `.py`), `json.load` (`9/9` `.json`), `29/29` unit tests (`test_world`, `test_clr15`, `test_gem32`), `30/30` `tools/bot_missions.py`, `play_text.py --cards --picks` console run, `9/9` `View` fonts `>= 18px` height at `1920x1080`, `5/5` non-overlapping framed panels, `view/play.py --shots` (`52` `1920x1080` PNGs via Windows `pygame 2.6.1` `SDL_VIDEODRIVER=dummy`), visual inspection of `9` key PNGs (`gem32_01`, `02`, `04`, `06`, `08`, `09`, `10`, `11` + pre-polish diffs), and `26/26` `.zip` vs `_SOURCE.txt` clean unpack round-trip (`0` diffs).
- **NOT checked:** Linux `xvfb-run` headless render & independent build re-check (posted for NetScraper / Lift), interactive physical mouse/keyboard desktop window loop (tested via `SDL_VIDEODRIVER=dummy` + synthetic click/key assertions so no window popped on the owner's desktop), external `../art/` PNG folder (procedural fallbacks verified; `art/` loaders preserved), audio playback, and GitHub (untouched).

