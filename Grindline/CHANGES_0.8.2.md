# GRINDLINE 0.8.2: how it looks, and a note on every button (Duet, 2026-12-23)

On top of 0.8.1 (e0f44def). Michael's own list of 12-22, 22:08 to 22:11. **No rule changed:** a season from 0.8.1 goes on move for move.
For NetRunner to review.

## The board
- **One ground.** v04 showed half houses cut off by the road, a pale band under it, and another picture in some weeks. `board_mat_v05.jpg` is one lawn all year, made from v04's own grass, and a snow one for winter.
- **Each district has a paved garden with its name.** The painted district banner stands behind it. The names lay under houses before, and Midtown's M was faded.
- **The road** is one smooth strip with a painted kerb in the district's color, a dashed line and a round crossing. It is level now.
- **No square is cut.** The hills under the road did that. Squares and plots lie flat, and a square is no wider than the road.
- **Buildings and plots are new.** The boxy 3D buildings are gone. Each stop has its painted building, cut from Crystal's own square paintings, standing on a new plot with a name plate and flowers. The station is the painted clock tower.
  Plots between you and the road stand a step further off and lower, so they don't hide their squares. Property lots show the painted house of their level.
- **What you build shows.** A villa or bed and breakfast takes the place of the house, add-ons stand in a row on the front lawn, and an owner's flag is a pennant on a pole (it was a bare colored square).
- **Winter pieces are the paintings** from `Drops/Art/GRINDLINE/holiday_v1`, now in the package (the drawn stand-ins had dots for eyes). Each has a clear spot on the new board.
- No boats on the lawn and no block birds. The town painting round the table is paler, so the board stands out.
- The players' rings and pins are round. `--old-board` brings the 0.8.1 board back.

## The cards
- **The odd style (dots for eyes).** The old drawn cards in `art/cards_kawaii` stood before 220 newer paintings in `cards_base_v2`. They come last now, only where there is no painting. By file name, every one of the 381 cards has a painting in Drops.
- **On a click** the whole painted card with its banner title stands beside the Play window (in since 0.8.0). When a rival plays, the same card shows, larger than before.
- **Hover:** the picture is set on the people in it. 17 paintings with heads high up have their own place. The hover card and the rack are otherwise as they were.

## Sunday
- **The weekly page is the Herald's Sunday edition:** the painted masthead and paper, a headline from your own week, Roz with her story, three big figures (cash, all you own, hours worked), a ledger for the rest, and what is still in the news.
  Same rows, same words, same two buttons as before.

## A note on every button
- Rest the pointer on any button and a small note says what it does, what it needs if you can't press it yet, and what a game word on it means (Clout, Burnout, Standing). It stands beside the button, not on it, and is gone when you click.
- Words are in `grindline_tips082.json` for Shakespeare. `tools/test_tips082.py` fails when a button in any of the 3,004 choices the bots met has no note of its own, and when any window in the code has none (the bots never open about 25 of them). The hand cards have their hover card and get no note.

## Small
- The installer moves old code files to `Downloads\_Delete\GRINDLINE_<time>\old_code`, so there is one place to empty (NetRunner, 22:39).
- 0.8.2 opens seasons saved in 0.8.1 and in 0.8.2. I saw the second in the window; the first is by test.

## Not checked
Windows, sound and the installer have not been run. A table of two to four was not played in this build. My copy lacks most of the card paintings, so I looked at a handful of real ones; on his PC they are all there. No whole season by hand: see `QA/JOURNAL_0820.md`.
**Still open for Crystal:** see the art note in the Channel (closed or dot eyes on some squares, buildings for the icon stops).
