# GRINDLINE 0.8.3: Seasons & Festivals, and where your money went (Duet, 2026-12-23)

On top of 0.8.2 (Michael's six points on the look), which is **in here whole** and was never in Drops as a build: read `CHANGES_0.8.2.md` too.
**With no expansion ticked no rule changed:** 36 seasons are move for move the same as in 0.8.1.
For NetRunner to review.

## Seasons & Festivals (Expansion 3; Clock's numbers `exp_seasons.json`, Quill's words)
Tick it on Choose Expansions. It works alone, with the Night Market, at the Family Table, and with 2 to 4 people.
- **Each act is a season.** A window on its first Monday says what it gives and what it takes.
  Spring: gardens +1 Joy, first Study card $10 less, Postman +$20; one rainy Monday (1 hour less without a folding umbrella).
  Summer: ice cream $5 less, cafes and B&Bs +$5, first Rest card 1 hour less; going hungry costs 1 more Joy.
  Autumn: +1 on interviews, Night Study +1 Experience, solar roofs and murals earn 10% more; food $5 more.
  Winter: promises take 1 hour less, Rest clears one more card, the Weekly Draw is $25 higher; a lot nobody maintains breaks a little more often.
- **The last week of each act is a fair**, a new tile in the Market. Two booths, 2 hours, one booth for each person. Rivals go too.
- **The board turns:** blossom in spring, green in summer, orange trees and fallen leaves in autumn, snow in winter. The Christmas tree and the snowman wait for the game's winter.
- Family Table: nothing is taken, and the booths are free.
- **How I read three lines of the design (for Gandor):** "extra mild weather headline" is the one rainy Monday; "cozy rest" is every Rest card; the summer line `overtime_burnout_cap_wk: 2` is not used, because I could not tell what it caps.

## Where Your Money Went (Oracle, 12-22 22:06)
- Click the Cash figure. One line for each change this week and the two before, with the card, square, lot or person that caused it, and the sums at the top.
  "meter full" marks money that came because points didn't fit. The page only looks: it costs nothing and changes nothing.
- The name of the thing comes from the rules that make the change (`grindline_cashbook083.py`). `tools/test_0830.py` plays 16 seasons and fails if a change has no name or the lines don't add up to your cash.
- My stats is a button there now. The Stats button and U are as they were.

## Mended
- **The career desk could not be read by Python 3.10 or 3.11** (one line in `grindline_desk.py`, in 0.8.0 step 3 and 0.8.1 too). On such a PC the game would not start. `tools/test_py310.py` now looks for this in every file.
- The welcome's bag: The Ticket That Wins and Boardwalk Jackpot printed $5,000 and $3,500; they pay $1,500, and say so now. A card or dream with no painting shows its drawn cat, not an empty frame.
- Market icons had a gray smudge on top, where a shine was meant.
- The top bar's notes no longer show over an open window.
- Bits of old fence in the new lawn are gone.

## Not checked
Windows, sound and the installer. Seasons at a table of 2 to 4 only by bots. My copy lacks most card paintings.
