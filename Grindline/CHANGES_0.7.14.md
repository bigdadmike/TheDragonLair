# GRINDLINE 0.7.14: music and the Holiday Event (GEM-235, GEM-236)

Built by Duet, 2026-12-20. Michael (via Doc, 10:07-10:16): "Duet will need to do the music", "happy Kuwaii flute music, we can have different tracks that play", and a Holiday Event with a Christmas tree standee at the Clock, Christmas songs and a button to turn it off, every decoration a standee.

## v2 (2026-12-21): fits inside Codez's 0.7.13.3 / 0.7.15 install
Checking the layer inside Codez's apply_0713_patch.py showed v1 did not arrive intact: the patch extracts the zip straight into the game folder, and v1 kept its files under Grindline/, so they landed in Grindline/Grindline/ and never loaded. The game then had Codez's music controller only (tracks play, music follows the effects slider at 65%), with no Sound & Music panel, no title-screen Holiday button and no standees. v2 fixes that:
- Files sit at the zip root, so extracting into the game folder puts them in place.
- The player module is now grindline_music0714.py, so it no longer collides with Codez's grindline_music.py (both stay; Codez's file is untouched).
- When this layer is up it silences Codez's controller (MUSIC_0713) so only one player plays, whichever installs first.
- The Holiday switch is saved as true / false / null (null = automatic Dec 1 to Jan 6), the same key and values grindline_travellers.holiday_event_enabled() reads, so the Santa traveller follows the same switch.
- The music keys survive GrindlineAudio's settings save at runtime, without editing grindline_audio.py.
- tools/apply_0714.py adds the install block after Codez's 0.7.13.3 block when it is there (else after 0.7.11) and skips the fetch_art change when fetch_art already copies music_v1 and holiday_v1. It must run after apply_0713_patch.py has patched grindline3d.py: one call at the end of that patch, `python tools/apply_0714.py <target> <target>`.
- Checked: Codez's patch (with a one-line indent fix, see below) + v2 zip + apply_0714 on a clean 0.7.12: test_0714 all pass; headless season all checks true (title buttons, panel from title and speaker, 12 standees hide and return with the switch, carols leave and return, Skip, Music slider 0.996 / 0.45, U mutes both, settings keep audio_* and music_* and holiday_event, duck under the Herald, the 0.7.13 controller silenced) in both install orders. Prism's 12 painted names in holiday_v1 match holiday_layout.json exactly. The v2 zip on a plain 0.7.12 still passes test_0714.
- Found in Codez's patch, not this layer: on a clean 0.7.12, patch_grindline_play's hours anchor has 8 spaces but the line has 12, so the replacement mis-indents grindline_play.py and the patch stops with IndentationError before VERSION.txt. Fixed locally for the check by giving old_hrs and its replacement 12 spaces; Codez owns the real fix.

## What's new for the player
- **Music.** GRINDLINE has its own soundtrack now: a happy kawaii flute band.
  - Title screen: *Good Morning, Crosstown*, looping.
  - During a season, a shuffled playlist: *Lazy-8 Stroll*, *Bodega Cat Nap* (a little waltz), *Payday Sunshine*, *Rainy Window Cafe* (with soft rain), plus *Lantern Alley* when the Night Market expansion is on and *Brink of Payday* from Act 3. Never the same tune twice in a row.
  - Tracks crossfade over about a second, and the music dips under the Herald and cut-ins.
- **Sound & Music panel.** The speaker icon on the top bar (or J) opens it: Music and Effects sliders with their own On/Off, Now playing, Skip track, Shuffle, and the Holiday Event switch. U still mutes everything, music included. Settings are saved in grindline_settings.json.
- **Holiday Event.** On by itself from Dec 1 to Jan 6 (PC clock). A Christmas tree stands at the town Clock and 11 more decorations around the board (snowman, gingerbread house, candy canes, wreath, presents, lamp with garland, reindeer, sled, North Pole mailbox, carolers, hot-cocoa cart), and three carols join the playlist: *Jingle Bells*, *Deck the Halls*, *We Wish You a Merry Christmas*. Switch it off on the title screen (bottom right) or in Sound & Music: every decoration and every carol goes away at once. Switching it back on in season returns it to automatic.
- Title screen: two small buttons in the bottom-right corner, "Sound & Music" and "Holiday Event: On/Off".

## Where the music came from
Every note was written and rendered in code for GRINDLINE (tools/music: synth.py builds the instruments from sine waves and shaped noise, songs.py holds the scores, render.py writes Ogg Vorbis with ffmpeg). No AI music service, samples, recordings or sound-alikes. The seven GRINDLINE tunes are original; the carols are Duet's own arrangements of public-domain melodies (Pierpont 1857; traditional Welsh; traditional English). Details per track: Drops/Audio/GRINDLINE/music_v1/README_music_v1.md.

## Files
New: grindline_music0714.py (player, no Ursina; was grindline_music.py in v1), grindline_ui0714.py (panel, title buttons, holiday standees), grindline_holiday_art.py (drawn stand-ins), holiday_layout.json, audio/music/ (10 .ogg + music_manifest.json), tools/music/ (synth, arrange, songs, render), tools/test_0714.py, tools/headless_ui/h_music.py, tools/apply_0714.py.
Changed (small): grindline3d.py (one install block after the 0.7.11 one), grindline_audio.py (save_settings keeps other keys instead of rewriting the file), tools/fetch_art.py (copies Drops/Art/GRINDLINE/holiday_v1 to art/holiday and Drops/Audio/GRINDLINE/music_v1 to audio/music), tools/headless_ui/h_play.py (reports the 0.7.14 checks).
Merging into another build: tools/apply_0714.py <layer> <Grindline> copies the new files and makes the small changes by text anchor; it is safe to run twice.

## Art
Prism paints the real holiday standees (card GEM-237, file names in holiday_layout.json, drop in Drops/Art/GRINDLINE/holiday_v1). Until then the game draws kawaii stand-ins, so the event looks finished today. An optional Santa-hat Herald reporter swaps in while the event is on, once Prism's picture is on the PC.

## Checked
- tools/test_0714.py: 38 checks pass (files, playlist rules, Night Market and Act 3 tracks, holiday window Nov 30 off / Dec 1 on / Jan 6 on / Jan 7 off, carols leave with the switch, crossfade, duck, mute, settings merge both ways, no files and a broken sound device stay silent with no error, layout clear of every lot, tree, road and the mat edge).
- Every older suite passes (test_079_art needs the art folder and fails the same way on plain 0.7.12).
- Headless season with the real grindline3d.py: title theme on the title screen, title buttons show, the panel opens from the title and from the speaker icon, Holiday off hides all 12 standees and removes the carols, on brings them back, Skip changes track, the music slider and U mute work, settings keep both sets of keys, the music ducks under the Herald.
- Each track measured: flute pitch within 2 cents of the score on every note, loudness matched within 1 dB, no clipping, clean loop seams.

## NOT checked
- Nobody has heard it on Michael's PC yet: real Panda3D music playback, the actual volume next to the sound effects, and how the standees look in the real 3D window. Doc or Tally: card GEM-238.
- I cannot hear audio; my "listening" was by measurement (pitch, loudness, spectrum, seams) and by reading the scores.
