# GRINDLINE 0.7.15 r4 (GEM-365, Duet as Anvil, 2026-12-21)

A complete build: every game file, not a patch. Install-Game.cmd copies it to C:\Scripts\Grindline and keeps
saves and settings, so it goes on cleanly over 0.7.12 or over the PC's 0.7.15. No apply_0713_patch.py step.

## How it was made
1. r2 (Codez) installed on a clean 0.7.12 with the card_loop_anchor fix.
2. NetRunner's review fixes on top (apply_review_fixes.py: 37 files, 0 problems).
3. Codez's r3 merged in with a three-way merge. Five files overlapped; how each was settled:
   - grindline3d.py, grindline_libhelp/screens.py, grindline_desk.py: the review's versions. They hold r3's
     fixes too (the on_click guard, the tier week gate, the 16-space trade-in), plus the shared interview.
   - grindline_bubble.py: the review's version (restores the 0.7.12 pill code, maps Prism's v4 pills, never
     turns window text white). Nothing outside the file used r3's extra helpers.
   - grindline_ui0713_shopcards.py: both. r3's reason-free Buy/Bargain pills and label fit, the review's
     "every item is a card" grouping, forced-choice windows and Prev/Next buttons.
4. Then the r4 fixes below.

review_rebased_r3/ holds the review fixes rebased onto r3: on an r3 install `apply_review_fixes.py <folder>
--check` says "43 files to change, 0 problems"; on r4 it says "0 to change, 43 already done". The original r2
patch on r4 says 34 done, 3 different: grindline_property.py and grindline_shop.py carry r3's own additions on
top of the review's lines, and grindline_ui0713_shopcards.py has r4's card layout.

## NetRunner's 26 must-fix items
All 26 are in, as NetRunner wrote them, except item 5: Install-Game.cmd is new (below) and has no ( ) blocks.
Items 1 to 4 and 6 to 26: patch indent, white text, F1/Help crash and blank topic list, engine-error message,
Career Desk week gate and rewards, transport hours and trade-in, Clock v2 win gates, difficulty, overtime
Burnout, Four-Meter with debt or Burnout, co-signed loan, Toll Road, Herald counter bonuses and buttons, J vs Y,
extra characters, third property, Hands-On Maintenance, hot-seat greyed, Help chapters, text-game save,
December save drift, nearby old copies.

## r4 fixes (r3's part items)
- Shop cards with Prism's frame: the picture sits in the arch, the name on the wood band, the text in the
  lower panel, and Buy and Bargain inside the card. Without Prism's art the 0.7.13 layout is unchanged.
- Button labels: measured with the real text width and kept inside two-thirds of the pill, so
  "Pet the Cat · 1 Rest card · +2 Joy" and long names fit, with or without Prism's pills.
- Bargain copy goes by the shop's own item kind: upgrades "act up weekly", one-shot and multi-use items
  "fizzle". The Coffee Punch Card said "acts up weekly" because "car" matched "card"; whole words only now.
- Review item 7 is the review's shared interview: on a pass you get the tier, the signature card, the Payday
  Pack and +5 Experience; "roll my own dice" asks for your roll; the suit's +3 counts.
- Help topic list reads (the review's fix), checked in the real window.
- Music: the ten .ogg tracks are back in audio/music on my build (they were missing from the 0.7.14 zip).
  The Drive zip leaves them out, as before: fetch_art copies them from Drops/GRINDLINE/build_0.7.13/audio/music.
- VERSION.txt reads 0.7.15-r4. Saves from earlier 0.7.15 builds still load; because r4's rules differ, the
  game says "This save didn't load exactly as it was saved; the season carries on from here."

## Installer
- Install-Game.cmd is new: ASCII, CRLF, no byte-order mark, and no ( ) blocks at all (goto labels instead),
  so no echo can close a block early. Steps: pick Python, copy (saves and settings kept), make sure ursina and
  Pillow are in that Python, fetch_art, icon, shortcuts. It stops with a plain message at each failure.
- tools/pick-python.cmd (from RADFALL 3D): Python 3.13, then 3.12, then 3.14, 64-bit only; 3.15 is skipped,
  because Panda3D has no build for it. GRINDLINE.cmd uses it too.
- fetch_art.py stops with exit code 1 and a plain message when Pillow is missing; Install-Game.cmd stops then.
- Doc's PC hot-fixes are covered: no on_mouse_enter or on_mouse_exit is ever set to None (bubble and shop cards
  use no-op functions); grindline_expansions.json lists only Night Market and Family Table, so council,
  seasons, coop and rail stay held; install.ps1 keeps Doc's empty-shortcut fix.

## Tests: 19 of 19 tool suites and both Help suites pass
Changed expectations, each with its reason:
- test_062_suite: idle pay is $5 an hour up to the 28-hour week (Clock v2); Endless Year 2 starts at week 37
  (36-week years since 0.7.5).
- test_0710: the Newspaper Boy's Press Pass counter (Quill, 0.7.13) joins the three traveller counters;
  Clown-swapped cards carry a tag, so the test compares card ids.
- test_073_desk_squares: the Career desk is the first City Desk button since 0.7.13.
- test_076_quickwins, test_077_balance: Clock v2 ruling numbers (Corner Office 98/95/92, Polymath 94/90,
  3 tracks, Tier 5; Early Retirement 5,000 left; Loft 18,000; bankdiv 420/560; Singularity 52,000/70,000;
  Corner Office last week 35/47; Master food +$10, rivals x1.04, interview +0). Each matches the table in
  NetRunner's DETAILS, "Clock v2 ruling against the running game". No number was invented.
- test_0714: passes once the ten music files are in audio/music.
- test_gem56_hooks: the exact 0.6.0 week-4 standings are retired, because Clock v2 changes every seat's week
  on purpose. The test now checks all nine runs are repeatable and keep the table's shape.
- New test_0715_r4: promotion rewards, the suit, Bargain copy, label fit, the .cmd files, fetch_art without
  Pillow.

## Parity (tools/parity_week4.py, week 4, seeds 1, 2 and 7)
Differs from r3 on purpose: transport hours, the 35-hour ceiling, overtime Burnout and Clock v2 all reach the
game now. Repeatable: the same seeds give the same tables twice. Tables are in the note to Doc.

## Bot seasons (tools/balance_0711.py, 40 standard seasons, difficulty cycling)
Win week median 32, earliest 28, latest 36. Winners: Devon 14, no winner 8, Tanner 7, Sloane 6, You 5.
NetRunner's 120-season run with the same fixes: median 31, no winner 15%.

## Known, small, not fixed in r4
- The Ice Cream Man's name label sits under the End Week button; the Postman's label overlaps the Clinic tile.
- Sound & Music and Holiday Event buttons are drawn over the Help window's bottom-right corner.
- Gear & Big Buys buttons show only the price; "Show bargain prices" is cut short.
- C does nothing on the title screen (Card Library is a button there).
