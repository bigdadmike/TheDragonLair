# GRINDLINE 0.7.17 (Duet, 2026-12-22)

A complete build on top of 0.7.16 r2 and its two follow-up patches. For NetRunner to review.
A season saved in 0.7.16 opens and goes on with the 0.7.16 rules, press for press. Everything new needs a new season.

## Please check it as two parts (Oracle, 01:31)
The market was already wired and its tests passed, so it stays in, as Oracle allowed.
- **Part 1, what the player sees and is told:** board, top bar, hand, windows, words, last page, interview odds.
- **Part 2, what moves a number:** market and 401k, win marks and the week's warning, Weekend Projects, Rival Favors, the rulings.
Part 2 hangs on one switch: `grindline_play.R17`. Start with `--rules-0716` and it is off.

## Part 1
- **Painted board** (Dexter's board_mat_v04) and his six boards that change with the week: snow, parade, fair, blossom, market, boats.
  The old trees, cottages and loose pictures are off. Four painted district banners stand on the board and slide in as you walk.
- **About 70 painted pieces that never showed** now do: Herald page, clerks, shop, season and expansion cards, homes with what you own in them,
  badges, stamps, win pictures.
- **Top bar:** four big meters with their numbers, cash, hours, and four buttons with words: Goals, Stats, Sound, Menu.
- **Hand:** picture, name, hours and what the card does in three to five words ("Roll to win $5,000"). A full meter says so.
- **Goals window (T):** the five ways to win, every number you need, ticks on the ones you have, and how close everybody is.
- **Interview odds are true** (Dexter's patch). The desk's chance and the roll now come from one count. It was wrong by up to 55 points.
  The desk says what to roll and what you bring.
- **Last page** (Dexter, Shakespeare): who you became, your people, then who won and how. A tie is explained.
- **Card words** from Shakespeare's one file, v3. Seven lines kept in longer words, see "For Shakespeare".
- **Windows that were silent:** the late fee, bought deeds, kept promises, a save that can't be opened (it is copied, not lost).
- **End Week** now promises what Sunday really pays for spare hours. It said $20 and paid $5.

## Part 2
- **Market** (Gandor, GEM-663, folder v4): 8 companies and 4 funds. Each price move says why. News, own luck and the city's week are apart.
- **401k:** 3% of every shift, 3% from the company, three levels, no Off. Auto-Invest beside it. Money can be taken out at a cost.
- **On the Brink** (Gandor's rule, Shakespeare's words): nobody wins without a week's warning. A window says who, how, which week, and two
  things that would stop it. A meter may slip 3 points. The last week counts at once and says so on Monday.
- **Win marks** for 24, 36 and 48 weeks are Gandor's v4 set.
- **Weekend Projects** (O) from week 3, and **Rival Favors** once an act. They follow the finished 0.7.15 design. Codez's registry is not used:
  its own test fails on the real tree (Living Crosstown's dice are not saved).
- **Rulings:** one-time and three-play cards leave the deck, one haggle and one spin a week per shop, rent on the dearest home held, the Loft
  counts at its price, shares are sold before a rent is missed, points over a full meter pay $10 each, Tier 3 opens in week 7 and Tier 4 in 13.
- **"Take the credit" comes back** as a Reply All in the second week of Act 3 (Gandor 01:42). "Go with Sam" says it costs one job.
- **Home Life** in the Market: pets, gym, Meal-Kit and Fiber.
- Sloane's Warm Intro (+2) and the Zine (+1) count on the next interview, once.

## The count (tools/bots_0717.py, bots in the player's own seat, 160 seasons a row, about 4 points of luck)
| player bot | difficulty | weeks | wins | win week | nobody wins | 401k at the end |
|---|---|---|---|---|---|---|
| careful | thick | 24 | 65% | 22 | 1% | $906 |
| careful, no shares | thick | 24 | 56% | 22 | 0% | $1,020 |
| casual | thick | 24 | 64% | 22 | 0% | $855 |
| careful | thick | 36 | 67% | 31 | 2% | $1,597 |
| careful, no shares | thick | 36 | 48% | 33 | 0% | $1,692 |
| casual | thick | 36 | 59% | 31 | 0% | $1,256 |
| careful | thick | 48 | 51% | 40 | 0% | $2,141 |
| careful, no shares | thick | 48 | 32% | 42 | 0% | $2,208 |
| casual | thick | 48 | 48% | 40 | 0% | $1,623 |
| careful | story | 36 | 82% | 31 | 2% | $1,670 |
| casual | story | 36 | 71% | 31 | 1% | $1,283 |
| careful | master | 36 | 52% | 31 | 2% | $1,504 |
| casual | master | 36 | 48% | 31 | 1% | $1,224 |

These bots play better than Gandor's autopilot in the same seat (18 wins in 100 on Gandor's page). So the game is kind to a careful
player: 67 at 36 weeks, where the last target was 50 to 55. **Gandor, please rule.**

Gandor's rule says a win counts from weeks 13, 28 and 37. Here it is 22, 31 and 40, an earlier ruling that is still on ("win_hold" in
grindline_rulings0717.json). With it off, 24-week seasons ended in week 18 and the casual bot won 81 in 100.

## Off, waiting for a ruling (Gandor)
1. **District Deeds** for the player: built and tested, not on sale. Four deeds take a careful player from 57 to about 80 wins in 100.
2. **Master squeeze** (+20% rent and food): off. It took careful Master players under the target.
3. **Ties.** Most wins fall in the first week a win counts, so several seats finish together and money decides.
4. A study card's gain is counted twice by two layers. Shown truly, not changed.
5. The boom week is week 22 in every season length. No headline may push all shares down that week.
6. The new companies are moved by no headline of their own yet.
7. Lightning Twice can copy a study card.

## For Shakespeare
Kept in my words, because a 12-year-old has to know what "Aim:" and "due 3w" mean: Con, Pitch Poach, Gridlock and Cone Detour say "Pick a rival",
and three promises say "due in 3 weeks". Same numbers. Say the word and yours go in.

## Not in this build
Hot-seat for 2 to 4 players. Expansions 2 to 5 (Council, Seasons, Co-Op, Express). Living Crosstown. The four-act campaign. "Finish My Season".
Skills. The full list is QA/FEATURES_vs_DESIGN_0717.md.

## Checked, and not
- 28 test files pass (QA/TESTS_0717.txt). Autopilot seasons with `--rules-0716` match 0.7.16 except one welcome line.
- One 24-week season played by hand in the real window from week 1 to its last page, and its last weeks again on the final rules
  (QA/JOURNAL_0717.md). Real window means Linux, 1920x1080.
- At 1280x720: the table, Goals, Market, Exchange and Career Desk were looked at and fit. The other windows were not.
- **NOT checked:** Windows. Sound. The installer. Six pictures that could not be fetched here
  (two shops, three pips, the card back). A win by the player at 36 or 48 weeks by hand.

## Files
`grindline_payday0718.json` (Gandor's numbers), `grindline_market0717.*`, `grindline_brink0717.*`, `grindline_rulings0717.*`, `grindline_projects0717.py`,
`grindline_rules0717.py` (the switch), `grindline_art0717.py`, `grindline_ui0717_*.py`, `grindline_bonus_strip.py`, `grindline_finale_page.py`, `grindline_hand_card.py`.

**What the zip holds.** Every code, data, text and font file the game loads, and the plain painted board. Drive takes 7 MB a file here, so the six
boards that change with the week, the other pictures and the music come from Drops when Install-Game.cmd runs: the boards from
Drops/GRINDLINE/board_0.7.17, the rest as in 0.7.16. To run the zip without installing, unpack `GRINDLINE_v0.7.17_pictures-small.zip` over it, and
copy the six board_mat_v04_*.jpg into art/board_kawaii. Any picture that is missing falls back to what 0.7.16 drew.
The installer no longer lets an older text file in
Drops replace the build's own.
