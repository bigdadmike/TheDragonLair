# GRINDLINE 0.7.14 hand-play journal: music and the Holiday Event (Duet, 2026-12-20)

An honest note first: I can't hear sound. I played with the music on in the headless rig (the real grindline3d.py, a stand-in window, no sound card), followed what the player chose to play and when, and "listened" to every track by measurement: pitch of every flute note against the score, loudness, how bright or boomy each mix is, and the join where a track loops. Someone has to give it real ears on Michael's PC (card GEM-238).

## The season
- Title screen: Good Morning, Crosstown starts at once. The two new corner buttons sit bottom right, clear of the menu. Sound & Music opens over the title and says "Good Morning, Crosstown".
- Week 1 to week 28 (Master-ish bot season, seed 11, game won in week 28): 58 minutes of play time worth of music. The first tune of the season was a GRINDLINE one (Lazy-8 Stroll), the carols came in later, Brink of Payday joined once Act 3 began, and no tune played twice in a row.
- First run had three carols back to back (Deck the Halls, We Wish You, Jingle Bells). Fixed: the carols now sit between the GRINDLINE tunes, never two in a row (tested over 90 minutes).
- Week 2: the speaker icon opened Sound & Music. Holiday Event Off: all 12 decorations gone at once and the carols left the playlist. On again: all back. Skip moved to the next tune with a crossfade. Music slider to full and back to 45%. U muted music and effects together, U again brought both back. The settings file kept both the effects and the music keys.
- The Herald opening pulled the music down to 40% and it came back up after.

## What I measured, track by track
| Track | Feel | Notes |
|---|---|---|
| Good Morning, Crosstown | bright, bouncy uke, 104 bpm | The hook (E-G-C, B-A-G) comes back three times; the second flute harmonises the second pass. Loops cleanly. Great. |
| Lazy-8 Stroll | walking pace, 96 bpm | The longest (2:05), so it tires least over a long season. Good. |
| Bodega Cat Nap | little waltz, 138 bpm | The one 3/4 tune, a nice change of step. The C-minor bar in the middle is the cutest moment. Great. |
| Payday Sunshine | brightest, 116 bpm | Flute sits highest here (up to A6). Good, a touch busy in its last pass. |
| Rainy Window Cafe | slow, swung, soft rain | Most laid back; the rain is very quiet (about 35 dB under the band). Good. |
| Lantern Alley | E minor, Night Market only | A little mysterious but still happy (D#-F# turn back to E). OK. |
| Brink of Payday | D minor, pulsing, ticking woodblock | Act 3 only. More push in the bass, still cute, lifts to F major in the middle. Good. |
| Jingle Bells | sleigh bells, 168 bpm | Verse and chorus, the tune is right note for note. Great. |
| Deck the Halls | bouncy, 120 bpm | Flute goes up to C7 in the last pass: the highest note in the whole set, check it isn't shrill. OK. |
| We Wish You a Merry Christmas | waltz with sleigh bells | Shortest (1:00). Good. |

All ten: flute within 2 cents of the written note on every note checked (1,300+ notes), levels matched within 1 dB, peaks under -1 dB, no clicks at the loop joins.

## For real ears (GEM-238)
1. Music volume next to the effects: default music 45%, effects 70%. Is the music too loud or too quiet?
2. Deck the Halls' top notes (C7) and Payday Sunshine's A6: sweet or shrill?
3. Does the 1 s crossfade sound smooth in Panda3D?
4. How the tree at the Clock and the stand-ins look in the real 3D window (they're billboards like the travellers).
