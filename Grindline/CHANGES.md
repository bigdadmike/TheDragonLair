# GRINDLINE 0.7.12 — Clock's Balance Pass, Comebacks, and the Town's Own Words
Date: 2026-12-20 | Seat: Claude, built on 0.7.11 (CurrentVersion GRINDLINE_v0.7.11_20261220-1145).
Checked: every test suite (tools/test_0712.py is new, 14 checks; four older tests updated to Clock's new numbers),
120 bot seasons (GRINDLINE_0712_balance_report.md), and a hand-played Master season to week 28
(tools/HANDPLAY_0712_journal.md). NOT checked: the real Ursina window.

## Clock's balance pass (P1_GEM-207, delivered after 0.7.8 and never built in until now)
- Season pacing per mode: a win can count from week 28 in a 36-week season, 37 in 48 weeks, 13 in 24, and 19 in
  Endless. Anything earlier is On the Brink.
- Win rules: Polymath needs 3 tracks and Tier 4 again (it was nearly impossible), Early Retirement needs $3,000 left
  after the Loft ($3,500 in 48 weeks), Corner Office needs 88 Clout, 78 Bankroll and 78 Joy.
- Loft buyout $14,000 in 36 weeks and Endless, $18,000 in 48. Bankroll divisor 280 (36) and 380 (48).
- Shift pay for Trades, Creator, Corporate and Tech; Trades goes back to 9-hour shifts at the top tiers.
- Tanner eases off a little (96% shift efficiency).
- The Burnout Clinic looks for 5 clutter cards in a Monday hand, and its Sunday limits are 16, 14 and 12.
- Bots, 120 seasons: Clinic stays fell from 188 to 17, the most wins for one seat is 30% (was 37%). Four-Meter
  Finish still wins 68% of seasons against Clock's 15-28% target: that's on GEM-232 for Clock.

## Comebacks (Gandor fix 3, now complete)
- Last place in net worth keeps two cards from each Payday Pack. The window says so and asks for a second pick.

## Quill's words for the Weekly Draw and visits (GEM-225)
- Roz reads every Monday draw. When a stranger wins, the Herald and Roz name them (Linnea from the Harbor Ferry,
  Tomas the Northgate Baker and friends).
- New Herald headline, Jackpot Fever: that Monday's draw is a guaranteed Special Draw.
- The free ticket for last place now tells you where it came from.
- Every stop-in ends with one of Quill's scene lines, and the Ticker mentions the visit.
- The Security Gate turns the Bandit and the Clown away with Quill's lines.

## Prism's art
- The installer now copies Prism's Market button and category icons (ui_0710). The Market button uses Prism's
  picture when it's there.

## Fixes
- Payday and Act-End packs said "Reveal three" over four cards. They count the cards now.

# GRINDLINE 0.7.11 — Make It Yours: Add-ons, the Weekly Draw, On the Brink, and the Clinic Stay
Date: 2026-12-20 | Seat: Claude, built on 0.7.10.1 (CurrentVersion GRINDLINE_v0.7.10.1_20261220-0320).
Numbers are Clock's GEM-217 and GEM-224, words are Quill's GEM-218 and GEM-225, standee names are Prism's GEM-219.
Checked: every test suite (tools/test_0711.py is new, 27 checks), 240 bot seasons (GRINDLINE_0711_balance_report.md),
stand-in 3D renders of the add-on, signature, stop-in and Weekly Draw windows and the standings strip, and a full
36-week hand-played season (tools/HANDPLAY_0711_journal.md). NOT checked: the real Ursina window, and the add-on
standees on the 3D lots (the stand-in doesn't draw the board; the code counted them).

## Make it yours (property improvements, Michael approved the design)
- Add-ons: Cafe, Corner Shop, Community Garden, Neighborhood Mural, Solar Roof, Rooftop Deck and Security Gate. One of
  each kind per lot, one build a week, each raises the rent and the Sunday income. Sell one for half what it cost.
- At level 2 a lot becomes Nice Place, The Villa or a Bed & Breakfast. Each has its own slots, upkeep and perk.
- Stop-in visits: once a week, at an improved lot you land on or walk past, you can stop in for an event (coffee,
  a picnic, a sunset, a night's stay). You pay the rent; on your own lot it's free and takes half the hours.
- The Corner Shop's visit gives a 20% coupon for one Tier 1 shop item that week, and the shop's owner gets a cut.
- Every add-on, signature build and visit shows as a card that says what it costs and what it does.
- Add-ons stand on the lot as small standees (Prism's pictures where they're on the PC, drawn ones until then).
  A Villa or B&B swaps the building for its own standee.

## The Weekly Draw (Michael's lottery)
- Tickets at the City Desk (W in the text game, Market > Weekly Draw in 3D): $15 each, up to 3 a week.
- Every Monday a ticket is pulled. The Draw Die rolls first: on a 6 it's a Special Draw that pays double (about 1 week
  in 6). The pot is capped. The town holds 10 tickets too, so most weeks a stranger wins. Last place gets a free ticket.
- The result prints in the Herald's IN BRIEF column every Monday.

## Gandor's two fixes
- On the Brink: a win met before the last act starts no longer ends the season. Everyone sees it (standings strip,
  the race line, Roz on the Ticker), the Tax Collector heads that way, and the seat wins only if it still holds the
  win when the last act begins. Endless keeps the instant win.
- Burnout no longer ends your season. It's a two-week Clinic Stay: you skip two weeks, pay 15% of your cash and 5 Clout,
  and every Burnout card is cleared. Master can switch the old season loss back on with --iron-grind.
- Comebacks (fix 3, Clock's numbers): the Postman's cheque is 1.5 times bigger for last place, and before the Clown
  passes the hands everyone keeps one card of their choice. Last place keeping two Payday Pack cards is still to come.
- Bots, 120 seasons each: the leader won 48 times (was 60), the first win came in week 28 (was 23), nobody lost a season.

## Fixes from the hand-played season
- The Property window with nothing owned now says how to buy and names the next three lots for sale, with prices.
- Travellers don't chase a seat in a Clinic Stay, and no more than two end the week on one square.
- Rent lines say "you drop" and "you pay", not "You drops". The draw line says "for you".
- The closing story said "Twenty-four weeks" after a 36-week season. It follows the season length now.
- Visit choices in the text game no longer print each effect twice.

# GRINDLINE 0.7.10.1 — The Card Library and Help
Date: 2026-12-20 | Seat: Claude, built on 0.7.10 (CurrentVersion GRINDLINE_v0.7.10_20261220-0230).
Checked: every test suite, the Library and Help data tests (35 of 35) and screen tests (41 of 41), stand-in renders
of both screens at the title and in week 2. NOT checked: the real Ursina window (text sizes, wheel and keys want one
look on Michael's PC).

## The Card Library and Help (Michael asked for both)
- Card Library: every card, item, upgrade, event, headline, traveller, place and Market offering (about 700), with
  its front picture, its normal side, a plain description and what kind of thing it is. Type to search, filter by
  kind, Enter to zoom. Open it with C or F2, the new card-fan icon beside Help, or Card Library on the title screen.
- Help: 42 topics in 9 groups with search and an A to Z index, linked into the Library. F1, ?, the Help icon, or
  Help on the title screen. Topics for things not built yet say "soon".
- Esc closes either screen. While one is open, typing never sets off a game hotkey.
- Help's Travellers, Market, character and Herald pages now describe what 0.7.10 actually does.

## Quill's words
- The Market cards use Quill's plain descriptions and flavour lines for all 55 items (GEM-222).
- The travellers have Quill's names and lines (GEM-215): Arthur Bell the Postman, Pippo Grin the Clown, Milton Ledger
  the Tax Collector, Ricky Slate the Bandit and Sal Marino the Ice Cream Man. The Bike Lock, Bodyguard (Gus) and
  Accountant carry Quill's descriptions. The Newspaper Boy keeps placeholder words until GEM-228.
- Each traveller has a one-line description of what it does, which the Library shows.

## Fixes
- The old Shop, Insurance, Stocks and Property buttons could show behind the Market button before week 1. They stay
  hidden now (B, I, X and P still work).

# GRINDLINE 0.7.10 — Pick Your Character, Six Travellers, the Market, and a Real Newspaper
Date: 2026-12-20 | Seat: Claude (GEM-213), built on 0.7.9 (CurrentVersion GRINDLINE_v0.7.9_20261220-0055).
Checked: every test suite (tools/test_0710.py is new, 12 tests), 240 bot seasons with and without travellers
(GRINDLINE_0710_travellers_report.md), stand-in 3D renders of the character picker, traveller windows, roster
portraits, the Market hub and the newspaper Herald, and 29 hand-played weeks (tools/HANDPLAY_0710_journal.md).
NOT in this build: Clock's GEM-214 and GEM-229 numbers and Quill's GEM-215, 222 and 228 words (placeholders are in),
Prism's market cards and Herald page (drawn stand-ins). NOT checked: the real Ursina window.

## Who you are (Michael, Dec 20)
- Character creation has a sixth step, Who You Are: pick one of five kawaii characters (grindline_characters.json).
  The look never changes the numbers.
- Every seat's piece on the board is its 2D standee on a base, facing the camera. Rivals use their own standees.
  The old token badge over your piece is gone.
- The player list on the left shows each seat's portrait, cut from the same standee, so the side matches the board.
- Prism's standees reach your PC through the installer (art/standees). Until they're there, a drawn stand-in in the
  character's colour shows instead.

## Six travellers walk the board (Michael approved them as written)
- The Postman (good): a letter. Draw 2 cards, a $120 cheque, or a tip on a rival's plans.
- The Clown (chaos): swap squares with a rival (the option says where they are and how rich), or pass every hand one
  seat left. The game tells you what you ended up with. A swap is not a landing, and a gated lot keeps him out.
- The Tax Collector: 10% of your cash or $40 a lot, whichever is more, capped at $600. Any insurance policy or an
  Accountant on Retainer halves it.
- The Bandit: takes your best card and you skip next week's move. A Heavy Bike Lock stops him once; a Bodyguard
  stops him for four weeks; a gated lot keeps him off.
- The Ice Cream Man: +2 Joy and one Burnout cleared for $15. Anyone within 3 squares can run over for +1 Joy ($10).
- The Newspaper Boy (new today): draw a Headline card, half good news and half bad (cash, Joy, Clout, Credentials,
  a card draw or a Burnout). Your story runs in next Monday's Herald under IN BRIEF.
- They start walking in week 2. The good ones lean toward whoever is behind; the Tax Collector and the Bandit lean
  toward the leader (Gandor's fix 3). The Newspaper Boy just walks.
- Monday's Ticker gives one "On the road" line naming each traveller's square, instead of five lines.
- Lock, Bodyguard and Accountant are sold at the Herald counters in the shops; bots buy a lock when the Bandit is near.
- Bot seasons: no bankruptcies with travellers (2 without), your seat's win share went from 13 to 22 of 120, and the
  median win week is about the same.

## One Market button (Michael, Dec 20)
- The Shop, Insurance, Stocks and Property buttons are now one Market button (K). It opens a hub of picture tiles;
  each tile opens its window with every item as a card: what it does in plain words, its price, and Buy.
- Every insurance policy says plainly what it covers. 55 items have plain descriptions (grindline_market_text.json;
  Quill's GEM-222 rewrites them). The old hotkeys B, I, X and P still work.

## The Herald is a newspaper (Michael, Dec 20)
- Masthead, a date line, a lead story with its picture, an IN BRIEF column, a notices strip, and a kawaii reporter
  beside the page with the week's line in a speech bubble. Prism's GEM-226 page and reporter replace the drawn ones.
- The text game's paper shows IN BRIEF lines too.

## Fixes
- Good-tenant and Herald-photo property lines no longer show a stray {lot} or {clout}; Clout from those events is applied.
- In Endless seasons lot prices, upgrades and values follow the same cost inflation as everything else.
- Insurance and other card windows no longer let long text run off the card.

## For the team
- Prism: GEM-220 Market buttons, GEM-221 market cards, GEM-226 Herald page and reporter, GEM-227 Newspaper Boy.
- Quill: GEM-215 traveller words, GEM-222 market descriptions, GEM-228 Headline deck.
- Clock: GEM-214 traveller numbers, GEM-229 Newspaper Boy odds. Tally: GEM-216 play-test.

# GRINDLINE 0.7.9 — Prism's Card Art in the Box, and Hover to Read
Date: 2026-12-20 | Seat: Claude (GEM-209), built on 0.7.8 (CurrentVersion GRINDLINE_v0.7.8_20261219-2300).
Checked: every test suite (tools/test_079_art.py is new, 5 tests), parity and gem09, stand-in 3D renders of the
rack hover, the card window, the Payday Pack, a property window, the Night Market and the bubble buttons, and a hand-played Story week (Hospitality).
NOT in this build: Clock's GEM-207 retune had not landed. NOT checked: the real Ursina window.

## Card art now ships inside the download
- 122 of Prism's full-art pictures are in the box (art/cards_base_v2, 640 px tall), so players who download from
  The Dragon Lair see them without Michael's Drive. Install-Game.cmd still fetches every picture in Drive and swaps
  in the full-size one where Drive has it, so Michael's own install gets all 273.
- Ten of Prism's pictures were saved under names the game didn't know. They now show on the right cards:
  Office Birthday Cake, Walk the Neighbor's Dogs, Double-Back, Flat-Pack Assembly, Update Your Profile, Train the
  New Kid, HR Was CC'd, Reply-All Back, Leak the Salary Spreadsheet and Unplug Their Monitor.
- Cards with art in this download:
- Common (39): All-Nighter, Backyard Cookout, Breakroom Gossip, Carpool, Clopen, Commute Podcast, Coupon Wednesday, Curb Find, Resold, Double-Back, Driving Tonight, Flat-Pack Assembly, Holiday Pay, Inbox Zero, Inventory Night, Leave at Five, Library Afternoon, Long Walk, No Phone, Lunch You Can't Afford, Make a List, Matinee, Alone, Moving Day Muscle, Office Birthday Cake, Office Hours, Office Pool, Paid Focus Group, Put It on the Card, Quiet Shift, Say Yes to Everything, Sunday Meal Prep, Sunday Nap, The Thoughtful Reply, Third Coffee, Train the New Kid, Tutor a Teenager, Update Your Profile, Very Long Bath, Volunteer Saturday, Walk the Neighbor's Dogs, Weekend Cashier.
- Uncommon (16): A Good Hour, A Mentor Notices, A Side Gig That Works, Ask for the Raise, Automate the Boring Part, Buy the Dip, Call in a Favor, Coffee With Your Rival, Crunch Week, Negotiate the Rent, Quarterly Bonus, Recruiter Calls You, Second Wind, Streamline the Deck, The Side Project, Use the Vacation Days.
- Career path (32): Behind the Scenes, Bonus Season, Brand Deal, Break Room Debrief, Calendar Jigsaw, Charting Catch-Up, Client Golf, Collab With a Bigger Channel, Comment Section, Emergency Call-Out, Expense the Dinner, Family Meal, Fix It Yourself, Float Pool, Hedge, Hire Your First Person, Hostile Takeover, Market Open, Menu Tasting, On-Call Pager, Open-Source Weekend, Patient Thank-You Card, Pitch Night, Pivot, Ramen Month, Regular's Big Tip, Remote Day, Ship It Friday, Slammed Saturday, Synergy Meeting, Teach an Apprentice, Union Hall Coffee.
- Signature (24): Automate Script, Buyout Check, Delegate, Double Shift, Equity Vest, Franchise Royalties, Golden Parachute, House Regulars, Insider Signal, Limit Order, Networking Lunch, No-Bid Contract, Overtime Surge, Private Practice, Scale Up, Short Sell, Side Hustle, Sponsor Read, Syndication Deal, Tip Jar, Tool Belt, Triage, Viral Clip, Work From Home.
- Interruption (3): Not Today, Out of Office, Unplug Their Monitor.
- Shop items (8): Comedy Club Night, Energy Drink Six-Pack, Gala Ticket, Hot Tip, Lucky Interview Socks, Scratch-Off Strip, Spa Day, Unlimited Data Week.
- Still to paint (Prism, GEM-210): 219 cards, starting with the starting hand. The list is in Drops/GRINDLINE/design.

## Hover, click and double click (Michael, Dec 20)
- Hover a card in the rack: you see its normal side, the text card with its effect and flavor. The art stays in the
  rack. Cards without art yet already were the normal card, so they look the same as before.
- Click a card: the card window opens on the normal side, with Play Card and Put Back. Click the card in the window
  to see the art, and again to read it.
- Double-click a card in the rack: it plays straight away. This replaces 0.7.6's "Play Card button only" rule.
- The game's own frame loop used to open the Play window whenever the pointer was over the rack, which hid the
  hover preview. It now only drives the preview.
- The Payday Pack works the same way: hover an art card to read its normal side.
- The help line under the rack now reads "Hover a card to read it · Click to open · Double-click to play".

## Property and the Night Market
- Property windows show Prism's district postcards and building pictures (art/board_kawaii/property). The installer
  now copies that folder too; before this it never did.
- The Night Market stalls show their own pictures (art/exp_nightmarket). The stall picture path was wrong before.
- 11 of Prism's property files (the Northgate and Southside buildings, the rent, tax, market and repair icons, the
  owner flag and the lock and for-sale signs) are not in the download; the installer fetches them from Drive.

## Bubble buttons
- Buttons use Prism's bubble button art (art/ui_077, GEM-206), stretched without squashing the round ends. The
  drawn pastel bubbles from 0.7.7 stay as the fallback when the pictures aren't there.

## Found in play
- Text game: the hand renumbers after each card, so typing several numbers in a row plays the wrong cards.
  Worth a look by Quill or Clock; 3D is not affected.

# GRINDLINE 0.7.8 — Tally's Bugs, Full-Art Starters and Fixes From a Hand-Played Season
Date: 2026-12-20 | Seat: Claude (GEM-208), built on 0.7.7 (CurrentVersion GRINDLINE_v0.7.7_20261219-2215).
Checked: every test suite (tools/test_078_fixes.py is new, 8 tests), parity and gem09, a hand-played Story season
(36 weeks, Creator & Media, ended in week 20) and Master weeks 1-3 (Trades), journal in the build thread's notes.
NOT in this build: Clock's GEM-207 retune and Prism's GEM-206 button sprites had not landed when it shipped.
NOT checked: the real Ursina window.

## Tally's GEM-196 bugs
- Barnaby's Velvet Portfolio now does what it promises: next week's prices land in Sunday's Ticker, and Monday's
  real Herald headline is tucked inside when you buy it (it is the one that prints).
- Noise-Canceling Earbuds give +1 Joy every Sunday in the text game too (it was 3D only); 3D no longer adds it twice.
- Save fingerprints: already read the true square on the 40-square board; a test now holds squares 28-39 to it.

## Prism's full-art cards (GEM-168)
- The old starter ids (shift_1 to shift_5, study_1, study_2) show Prism's Standard Shift and Night Class art.

## Fixes from hand-play
- Text game: a stray Enter at "Play which?" ended the whole week. Now it says how many hours and cards are left
  and only e ends the week early. (3D already asked.)
- Text game: with no --mode it played the old 24-week season; it now starts the same 36-week season as 3D.
- Roz's Tier 5 and Tier 6 lines named weeks 13 and 19 and Acts Three and Four in every season length. They now name
  the week the gate really opens (19 and 28 in 36 weeks) and the act you are in. The "not until week N" line too.
- Role unlock labels no longer say "(Week 13+)" or "(Week 19+)".
- Act 1's closing line no longer says you paid rent six times (that was the 24-week count).
- Haggle at Pawn & Refurb only offers items you can buy at your tier; I spent a haggle on a Tier 2 Storage Unit.
- Your own bump reads "You bumped Sloane back 5 squares", not "You bumps Sloane".
- Property repair lines read "-$55", not "--$55".

## Found in play, for the Annex
- Clock (GEM-207): the Story season ended in week 20 of 36 with Tanner's Early Retirement, before Tier 6 even opens.
- Quill: the dream's last step is one line mid-week; it deserves Roz and the people on Sunday. The desk fan's
  "saved you" line talks about a heat wave when it countered Calendar Jigsaw. Ruth's phone call can be asked and
  due the same week, with the nag printed under the ask.

# GRINDLINE 0.7.7 — Balance, Bubble Buttons and the Haggle Fix
Date: 2026-12-20 | Seat: Claude (GEM-202), built on 0.7.6 (CurrentVersion GRINDLINE_v0.7.6_20261219-2105).
Numbers: Clock P0_GEM-182 (Drops/GRINDLINE/balance_076, v2 patch 21:53 PT) and P2_GEM-199 leftovers. Catches: Tally
P1_GEM-188 (Clock approved). Michael's own play: the Haggle trap, Esc, and the button look.
Checked: every test suite (tools/test_077_balance.py is new), parity and gem09, 900 bot seasons
(tools/GRINDLINE_077_balance_report.md), the stand-in 3D rig, and 3 hand-played Story weeks (journal in the build
thread's notes). NOT checked: the real Ursina window, a full hand-played season, Master by hand.

## Michael's bug: stuck at Haggle (fixed)
- Pawn & Refurb's Haggle greys out with "Nothing left to haggle on" once the shelf is empty, and the text game says so.
- The haggle pick window has a Never mind button, and never opens with nothing in it.
- Any window with nothing to press gets a Close button, and Esc leaves every window that can be left. The few that
  need a pick (title, dream, difficulty, a pack) say "Pick one of the choices to go on" instead of doing nothing.

## Bubble buttons (Michael)
- One shared look for every interface button (grindline_bubble.py): a rounded pastel pill with a shine on top, a
  darker lip and a soft shadow so it looks raised; it brightens under the mouse and sinks a little when pressed.
  Cream for normal, mint for the main action, peach for End Week and Close, grey for greyed-out.
- Drawn in code. Prism's sprites (new card GEM-206) drop into art/ui_077/bubble_<kind>.png with no code change.

## Clock's GEM-182 balance (grindline_077_balance.json, applied to every non-legacy game)
- Pay: Entrepreneur, Healthcare and Creator trimmed; Corporate, Tech, Trades and Hospitality lifted; Corporate and
  Trades shifts stay 8 hours at every tier; signature cards per Clock. Finance unchanged.
- Wins: Polymath needs all 4 tracks, Tier 5, Bankroll 80 and Joy 85; Early Retirement needs $2,000 left after the
  Loft; Corner Office Clout 90, Bankroll 80, Joy 80 at Tier 6. Loft buyout $10,500 (36w, Endless), $12,000 (48w),
  $8,000 (classic 24).
- Season pacing (grindline_modes.json): Bankroll $240 a point (36w, Endless) and $320 (48w); Market Singularity
  $42,000 (36w, Endless, fixing Endless's old $19,500) and $58,000 (48w); Corner Office open to week 33 / 44.
- Property: a little more income per district, upkeep 4/10/18, tax 0.5% of value, bots buy and build a bit sooner.
- Burnout Clinic: Monday hand of 4 clutter (was 5); Sunday 12/10/8 Burnout and Hangry (Story/Thick/Master).
- Difficulty promise: Master starts $200 down, adds $15 a week to groceries, -1 on interviews, rivals' shifts pay 8%
  more; Story +1 on interviews, rivals' shifts 10% less, and the Clinic is a sabbatical, never a lost season.
- Endless: costs rise 12% every 12 weeks from week 37, up to 2.5x; from Year 2 a Sunday wealth assessment of 1.5% on
  net worth between $40,000 and $100,000 and 2.5% above it (Clock to confirm it's per bracket, as built).

## Clock's GEM-199 leftovers
- Night Market: dumplings once a week; the swap meet has a $20 booth fee and is once a week; the felt hat is $380.
- Pocket Ledger: +10% CTSE dividends (was 5%). Your Own Corner Desk (r_upgrade) stays out of the week-1 rare deal.

## Tally's GEM-188 catches
- Family Table shows Quill's gentle EFFECT line (with the real numbers) and takes Joy hits off the Herald.
- The race strip's Polymath stops at 99% while tracks, Burnout/Hangry or the tier gate are open, with the gate shown.
- A role card's cash cost must be in hand up front: a $0 seat can't play Weekend Flip Lot or Market Stall Lease.

## The three role cards 0.7.6 left unwired
- Downside Collar Hedge (fin_r11): pays back this week's drops on your CTSE shares since last Sunday's close (up to
  $600, Claude's cap until Clock's GEM-204).
- Own Your Own Badge (ent_r07): layoff and firing headlines take nothing from you this week.
- Chief of Triage Calm (hlth_r13): no clutter penalties this week (no Joy loss from Burnout/Hangry, no Clinic).

## Also fixed while playing
- Running grindline_play.py directly, the other modules couldn't find it, so the Night Market swap meet was always
  greyed out and a few captions were missing. It registers itself now.
- The text game's opening line no longer says gear, housing and stocks are on autopilot.

## Balance check for Clock (900 bot seasons, tools/GRINDLINE_077_balance_report.md)
- 36w: median win week 23 (Clock's target 29-33); Early Retirement 51%, Singularity 24%, Four-Meter 20%, Corner
  Office 4%, Polymath 0%. Trades wins 51% of its seats, Creator 5%.
- 48w: median win week 27; the same shape.
- Burnout Clinic losses about 1 seat a game (Clock's target was 5-8% on Master): worth a second look at 12/10/8.
- Property return median +9% (36w), +15% (48w); 21-28% of buyers lose money (was 40%+).

# GRINDLINE 0.7.6 — Six Quick Wins
Date: 2026-12-20 | Seat: Claude (GEM-184), from Michael's pick of all six quick wins in the 0.7.3 review.
Built on 0.7.5 (CurrentVersion GRINDLINE_v0.7.5_20261219-2016). Rules: Clock GEM-185 (grindline_076_rules.json,
GRL-10 levers 1-4 all on). Words: Quill GEM-186 (grindline_076_text.json). Cards: Archimedes' 112 role cards
(grindline_role_decks.json). Prism's GEM-187 icons had not landed: the race strip uses text badges, and her PNGs drop
into art/ui_076/ (race_<win>.png, grudge.png) later with no code change.
Checked with every test suite, 32 bot seasons and the stand-in 3D rig (tools/headless_ui). NOT checked in the real
Ursina window, and no full season hand-played yet.

## 1. Role decks (grindline076.py Roles)
- Each career has 14 role cards. They unlock by job tier, credentials and a new Experience stat (0-100: +2 a week
  worked, shifts, role plays, +5 on a promotion; half carries over if you change path).
- At the end of a week with new unlocks, the Role Draft window offers up to 3: keep one, or stay lean for +$40 and
  +2 Joy. A role deck holds 6; a seventh asks which to retire. Promotion packs offer unlocked role cards first.
- The stat sheet shows your role, tier, Experience and the next unlock. Bots draft their best card.
- Clock's fixes are in (crt_r02, hosp_r02, tech_r03, tech_r05). Simplified for now: "next card costs less" plays as
  bonus hours, discounts are paid as cash back. Not wired yet: fin_r11's shield, ent_r07's firing immunity,
  hlth_r13's clutter-penalty immunity. `--no-role-decks` turns it all off.

## 2. Play Card button only
- Clicking a card in your hand opens the Play Card window straight away. A double click no longer plays a card;
  only Play Card (or Enter on it) does.

## 3. You buy your own things
- The game no longer buys insurance, gym, suits, gear or a new home for your seat (bots still shop for themselves).
- City Desk > Shop > Move House: four homes with Prism's room art, rent, what each gives, the Loft buyout, and the gym
  and FinePrint subscriptions.

## 4. Rivals hold grudges
- Hit a rival with a card or bump them and they may hold a grudge for 4 weeks: they aim at you first, and Roz says so
  on the Ticker. Paying it back clears it and starts a cooldown. At most 2 rivals hold one against the same seat.

## 5. Race to the finish
- Standings has a "Closest to the Finish" strip under the table: each seat's nearest of the five wins, with its
  percent, the gate it still needs (LOFT + $0 DEBT, WAIT: BOOM, Wk <= 29, CLOSED), and who holds a grudge. "Show all
  five" lists every path. A slim line on the HUD shows your own. The text game prints it on Sundays.

## 6. Family Table
- A house rule on the expansions screen (not an expansion number): no rival sabotage or move cards, no bumping, Story
  difficulty, gentler Herald headlines (Quill's), half rent to rivals' lots, +$150 at the start, and a Burnout
  Clinic visit becomes a week's sabbatical instead of ending your season.

## Also in
- Clock's GRL-10 levers: Heart acts capped early, milestone gates by act, Full Table ending at 21, Corner Office
  needs Clout 85, Bankroll 75, Joy 75 and Tier 6; Burnout Clinic checks on Monday (5+ clutter) and Sunday.
- Prism's town: her painting for the 40-square board and six scenes placed on it: park, boats, fair, market and
  parade on a week cycle (so every season length gets them), snow in the winter weeks.
- Prism's three home interiors (art/homes), and fetch_art copies her jones_polish folder into art/homes.
- The district sign no longer sits over an open window.
- test_074's auto-season check accepts the auto seat winning.

## Balance note (bots, seeds 1-8, 36 weeks)
- Seasons run a little longer on In the Thick of It (average week 30.8 vs 25.8 in 0.7.5), likely the harder Corner
  Office. Story and Master are close to 0.7.5. No Burnout Clinic losses seen in 32 seasons (Clock's model expected some on
  Master): for Tally (GEM-188) and Clock to look at.

# GRINDLINE 0.7.5 — Property and the 40-Square Board
Date: 2026-12-20 | Seat: Claude (property thread), from Michael's asks tonight. Built on 0.7.4.1.
Numbers: Clock GEM-178 v2 and GEM-191; words: Quill GEM-179 v2 and GEM-192. Checked with every test suite and the
stand-in 3D rig (tools/headless_ui), not the real Ursina renderer.

## The board grows to 40 squares
- Every empty stretch of road is now a square: 12 new ones on the two crossover roads (6 each, the centre crossing
  kept clear), 8 property lots and 4 event squares, mixed property / event / property per district.
- The board's size and road order come from grindline_squares.json ("board": order, start), read through the new
  grindline_board.py. The 28 that was written into about 80 places in the code is gone; the count can change again
  with no code change. Square ids 0-27 keep their numbers; the new ones are 28-39.
- Legacy rules (--legacy-053, --legacy-061) keep the classic 28-square road, so the 0.6.0 parity checks still match.
- Town mat: yards and name labels for the 12 new squares are painted onto board_mat_v03.jpg as stand-ins
  (tools placement in grindline_lots.json, trees under the new yards taken off) until Prism's GEM-167 town lands.

## Property (grindline_property.py, grindline_property.json, grindline_property_text.json)
- Land on a property square to buy it, or open your lots any time with the [P] button / P key.
- Nobody buys on their first time round the board: property opens for each seat (bots and rivals too) once it passes
  START. Landing on a lot before then shows it with "opens after your first lap".
- Buy with cash; nicer districts also need a tier or credentials. Up to 3 lots each. Two upgrades per lot (empty lot,
  rental, nice place), once a week each, bought on the lot or from the Properties window.
- Others landing on your lot pay rent, capped, and the last-place seat pays half. A full district set adds a bonus.
- Sunday bill: tenants pay you by level; you pay upkeep by level and property tax on the lot's value; repairs roll
  (Harborline Shield covers them); a good-tenant bonus can land. If you can't pay, a lot is sold to cover it.
- 35 property events: 17 draws on the event squares, 10 repairs, 8 town events (fair weeks, a market crash, tax
  reassessment, transit upgrade...). Values rise and fall with them.
- Bots buy and build sensibly with their own dice, so property never moves the game's other dice.
- Property counts in net worth; it saves and loads with the game (Continue replays it).
- Expansions can add squares, lots and events from their own data file (board_add / squares / property): ticking one
  on the new-game screen joins its squares to the road with no code change. Night Market adds none.

## Rules folded in from 0.7.4's list
- Shortcuts (Clock GEM-191): #5 Payday and #7 Northgate Campus resolve first, then offer the ride to #21 / #14 as a
  choice ("Take it" / "Stay on track"); bots ride 35% of the time; the square you ride to doesn't run that turn.
  Northgate gets its visits back (8 bot seasons: #7 resolved 2 -> 18 times, #8-13 61 -> 86).
- Starting rares (GEM-191): rares that pay every week (r_angel, r_royalty_stream, r_four_day_week) stay out of the
  week-1 deal; act scaling follows the season length (9-week acts on 36 weeks, 12 on 48).
- Entrepreneur job offers: Tier-1 shifts +$8 / -$5 / -$8 (were +$15 / -$10 / -$15) for its 4-hour shifts.
- Season pacing for the bigger board (Clock GEM-178): Corner Office before week 30 (36 weeks) / 40 (48 weeks);
  Bankroll $180 a point (36 weeks, Endless) / $240 (48 weeks); Endless runs 9-week acts with 36-week years.
- Endless: at each act end from week 18 you can keep playing or retire and print the final Herald.
- Landing windows name the new squares by their short names (0.7.4.1's board-name titles).
- The dice screen no longer names a career path before character creation picks one.

## Tools
- tools/test_075_property.py (property, first-lap lock, rent caps, Sunday bill, events, windows, saves, the 40-square
  board, expansions) and tools/test_075_rules.py (shortcuts, rares, offers, modes, Endless retire).
- tools/balance_075_sim.py: a few hundred seeded bot seasons per mode; report in Drops/GRINDLINE/design
  (GRINDLINE_075_balance_report.md) for Clock's GEM-182.

# GRINDLINE 0.7.4.1 — Hotfix: pack-card crash, doubled subtitles, square names
Date: 2026-12-20 | Seat: Claude (0.7.4 build thread), from NetScraper's 0.7.3 real-window check (GEM-157 part 2, card GEM-200).

- Fixed a crash (P0, GEM-200): clicking a card face in a pack window while the mouse rested on it closed the game.
  The window closed, then Ursina sent the gone card its "mouse left" event and the lift effect touched an empty
  node. Pack cards now ignore hover once they are gone, the hand tray's hover does the same, and window, hand and
  cut-in buttons are un-hovered before they are destroyed (grindline_ui072.py, grindline_ui073.py, grindline3d.py).
  Checked in the real game under Ursina: 0.7.4 crashed on the first pack pick by card face; 0.7.4.1 took three pack
  picks the same way (weeks 3, 4 and 6) and played on to week 7 with no errors.
- Window subtitles no longer print twice joined by " | " (How many players, the Overtime Thursday dilemma, Choose
  Your Ambition): a note that repeats the subtitle is dropped.
- Landing windows now carry the board name, so square #8 reads "Park Gazebo · Family Milestone" and #22 "Harbor
  Pier · Family Milestone", matching the board labels. Abbreviated board names are spelled out in the window.
- Saves from 0.7.4 load in 0.7.4.1 (same rules build).
- Still open from that check: autopilot buying for the human (E-Scooter in week 2, $500 in week 1) is 0.7.6 quick
  win #3 (GEM-184 batch); the dice screen naming a path before character creation picks one goes to 0.7.5.

# GRINDLINE 0.7.4 — Town Polish, New-Game Setup with Expansions, Night Market, Save/Load, One Launcher
Date: 2026-12-20 | Seat: Claude (main channel), from Michael's 0.7.3 play and his notes tonight. Built from 0.7.3.
Checked in the real 3D game (Ursina under a virtual display), not only the stand-in.

## Board and look
- The town mat was rebuilt (art/make_board_art_v03.py -> art/board_kawaii/board_mat_v03.jpg + grindline_lots.json):
  each of the 28 buildings sits on its own set-back lot facing the camera, with its name label placed where no
  road, building, shadow or other label can cover it. The DMV no longer sits on "Permits"; no label is cut off.
- Cozy-town pass (original art and sound only): fenced yards with gates and stepping stones, flower verges along
  the road, 46 painted trees (the ones near the road get small swaying 3D crowns), a few birds, and a district
  welcome sign with a four-note chime when your piece walks into a new district (grindline_districts.json).
- Only the plaque of the focused square and the active player's square shows, so plaques stop stacking up.

## Interface (Talisman-clean)
- The "What rivals did" text card over the top-right of the board is gone. A player roster on the left lists
  every seat: colour, portrait, tier and job, cash, Joy and last week's line. Click a row for that stat sheet;
  R folds it. The roster header carries Save (F5).
- Shop, Gear, Insurance, Stocks, Night Market, Barnaby and the new-game screens draw their choices as a row of big,
  evenly spaced cards (name, cost, what it does) in one framed window (grindline_ui074.py).
- Card captions wrap onto two lines instead of ending in "...". The ticker no longer runs out left of the
  CROSSTOWN chip; the small board map hides in the whole-board view; the desk buttons sit beside the hint pill.
- Players sharing a square stack their name tags in a staircase.

## New-game setup, seasons and expansions
- Title screen -> New Game: Season Length (36 weeks standard, 48 extended, Endless, classic 24) -> Choose
  Expansions (tick boxes) -> welcome, players, dice, character. Seasons live in grindline_modes.json; expansions in
  grindline_expansions.json (module + class per entry, so later expansions drop in without code changes).
- Acts, the HUD week label, tier gates, the deck's act, the finale and the save label follow the season. Endless:
  wins become milestones, the HUD shows Year / Week / Score, the Herald reshuffles after its 36 headlines.
- Market Singularity bar per Clock's GEM-137 ruling: $35,000 for 36 weeks (was $27,000, Tally GEM-138), $46,000 for 48.
- Text front: --mode standard_36|extended_48|endless|classic_24 and --expansions nightmarket. 3D: same flags, plus
  the 0.6.1 --exp nightmarket.

## Night Market (expansion 1)
- grindline_nightmarket074.py, from exp_nightmarket.json (the 0.6.1 engine zip wasn't on the Drive, so this is a
  clean build from the stall data): a fourth desk window, Night Mkt [L]. Free on Pawn & Refurb (#04), otherwise a
  1-hour errand, once a week; +2 Joy at the entrance. Dumpling Cart, Benny's crate (1d6 resale), Neon Repair Bench,
  Alleyway Swap Meet, Barnaby's two exclusives (the felt hat's +2 rides on interviews).

## Save and load (were placeholders)
- grindline_save074.py: F5 / Ctrl+S / Save button, autosave every Sunday, Continue on the title screen (newest of
  slot1 and autosave). A save is the seed, the setup and every answer; Continue replays it silently to the exact
  screen, mid-week included, and checks a fingerprint (week, every seat's cash, tier, square). Other-build and
  damaged saves give a clear message. Format v2 has an "extra" block for later state (0.7.5 property).
- Verified in the real game: 36 weeks, 48 weeks and Endless, each saved after a Night Market visit and restored to
  an identical fingerprint.

## Wiring pass
- All eight starter gear items work (three were greyed out "coming in a later build"; others only half applied):
  grindline_gear074.py adds the tablet (-15% tuition, +1 Cred on the first Study each week), transit pass (nudge
  your commute once per Act), earbuds (+1 Joy every Sunday, first overtime Burnout blocked), pocket ledger (free
  Exchange visit per Act, +5% dividends), umbrella (cancels the first bad Weather/Transit headline each Act) and
  lunchbox (no Hangry in Act 1).
- The season screen inside character creation no longer shows "Coming to the 3D table in a later build".
- Every top-bar icon, desk button and hotkey checked against a handler.
- Tally fixes: study-friendly offer text now shows each path's real hours (Tally GEM-149); City Hall permit rebate
  $30 -> $24 (GEM-177); Stocks window says dividends pay every 4th Sunday (GEM-177); Herald reshuffle (GEM-138).

## One launcher
- GRINDLINE.cmd replaces Play-Grindline.cmd, Play-Grindline-3D.cmd, Play-Grindline-3D-NightMarket.cmd and
  Play-Grindline-Multiplayer.cmd (GRINDLINE.cmd --text for the text edition). Install-Game.cmd retires the old
  launchers in the install folder and the GRINDLINE Multiplayer Start-menu shortcut.

## Tests
- New tools/test_074_suite.py (seasons, expansions, Night Market, save round trip, starter gear, Herald, full
  36/48/24 seasons). tools/test_072_welcome.py and the headless stand-in were updated for the new screens. All
  suites pass: 062 suite, gem56 hooks, 072 welcome, 072 headless UI, 073 desk+squares, 073 headless UI,
  070 multiplayer, 074 suite, parity_week4, gem09_check.

## Doc's GEM-190 fold-in (Clock GEM-175, Tally GEM-138/149, NetScraper GEM-157)
- Done: Crosstown Continuity insurance $40/$20 -> $30/$15; 2% brokerage fee ($5 minimum, none on the Finance path)
  on sales from the Stocks window (bot trading unchanged, so rival balance and the parity checks stay put);
  dividends copy; square #20 choice b +$24; Extended/36-week Singularity $35,000; Herald reshuffle; season choices
  (now on the title screen, all playable); all starter gear wired; GEM-48 counter rule (shorter-shift headlines
  always apply, counters only stop longer shifts).
- Deferred to 0.7.5: the #5/#7 shortcuts firing before the square resolves (waiting on Clock's GEM-191 ruling);
  GRL-10 watch-list levers (Clock marks them pending Gandor's fine-tuning); Endless "Keep Playing" banner, Rival
  Challenger Waves and "Retire & Print Final Herald" (Endless already keeps going and records milestones).
- Left as is: the one U+25D0 character is in an unused "prop" string (NetScraper: never reaches the screen).

## Annex drops seen tonight (for 0.7.5 / 0.7.6, not in this build)
- Clock: grindline_board_075_CLOCK_v1.json and GM ruling GEM-178 (new squares and property); Quill:
  grindline_board_075_text_QUILL_v1.json (GEM-179); Claude: 0.7.5 town layout guide and coordinates for Prism.
  These belong to the 0.7.5 board growth.
- Tally balance notes left for Clock: non-cash starting rares escape Act scaling (r_angel, r_upgrade); Entrepreneur
  jo_ent_a +$15 on 4h shifts; whether one remote shop errand should open all stores for the week.

# GRINDLINE 0.7.3 — City Desk (Shop / Insurance / Stocks), Every Square Does Something, the 1d6 Bump, Card Clicks, and a Painted Town
Date: 2026-12-19 | Seat: Claude (main channel), from Michael's 0.7.2 play-test. Built from 0.7.2 (with the newer C:\Scripts\Grindline installer).
Square values: Clock (GM, GEM-165). Square and bump text: Quill (GEM-166), laid over Clock's file. Town backdrop: Claude's stand-in until Prism's GEM-167.

## Why you couldn't find where to buy items, insurance or stock
0.6.2 (GEM-121 / GEM-127) added the RULES for a remote shop errand, the CTSE exchange unlock and three insurance
policies (grindline_062_systems.py), but never the windows to use them: there was no buy function and no button.
On top of that, the 3D game never switched the 0.6.2 rules module on at all, and the human seat's Auto-Invest is
off by default, so in 0.7.2 you could only shop by landing on a store square and could never buy a share yourself.

## What's new
- **City Desk** (grindline_desk.py, grindline_ui073.py). Three labelled buttons beside your hand: **Shop [B]**,
  **Insurance [I]**, **Stocks [X]**, live during your turn, each showing its hour cost.
  - Shop: pick any of the four stores (their full shop window) or **Gear & Big Buys** (E-Scooter, Tailored Suit,
    Dual-Monitor Rig... with a bargain-bin toggle). Errand costs 1h, once a week; the store you stand on is free,
    and gear is free at Auto & Tech.
  - Insurance: buy or cancel Crosstown Care / Harborline Shield / Crosstown Continuity, Standard or Cut-Rate. 0h;
    premiums are billed every Sunday after rent.
  - Stocks: buy/sell every CTSE ticker at this week's price (1, 5, 10 or all), and switch Auto-Invest on/off.
    1h the first time each week; free on #16 CTSE Exchange, on the finance path, or with a Dual-Monitor Rig.
  - Standing on a store, #16 or #18 lights the matching button and says it's free.
  - The text game has them too: s / i / x at the "Play which?" prompt.
- **0.6.2 rules now on in 3D** (insurance claims, idle pay, exchange unlock, hand cap 8). --legacy-061 turns them off.
- **Every square does something** (grindline_squares.json + grindline_squares.py, no square hard-coded).
  Landing opens a window with the square's painted tile, a flavour line, the result, and any choice as buttons.
  Rolls use their own dice stream, so the rest of the season's dice are unchanged. --no-squares turns it off.
- **The 1d6 bump.** Land on a square with another seat and you choose: Bump them back 1d6, or Leave them be.
  The bumped seat resolves the square it lands on (hours it wins or loses carry into its next week). Once per target
  per week; never off START (#0). Bots bump seats whose net worth is at least 90% of theirs, and never bump you on
  Story difficulty. Your piece hops back with a "BUMPED BACK" banner; rivals' pieces hop too.
- **Card hover / click / double click.** Hover shows a large copy to read (full-art cards also show their standard text
  side next to the art). Single click opens the Play Card / Put Back window (after a 0.3 s double-click check).
  Double click plays the card at once. In the Play window, clicking a full-art card flips it to its text side.
- **Painted town under the board.** art/board_kawaii/town/town_base.jpg (a 4096 x 2944 kawaii map: Northgate hills,
  campus and clinic, the Harborline coast and boardwalk, Southside walk-ups, Midtown towers, City Hall and the
  Exchange, a river with bridges, and a fairground above the table). town_scene_fair.png shows extra fair crowds on
  weeks 6, 12, 18 and 24 (town_scenes.json). The sky is pastel instead of black, and Dexter's board mat
  (board_mat_v02_nobuildings) now ships in the game (it was never copied by the installer, which is why the table
  looked navy). Prism's final painting (GEM-167) drops in with no code change.
- Installer: fetch_art.py also copies Drops/Art/GRINDLINE/town (full 4096 px) for Prism's backdrop.

## Square count
Kept at 28 (Clock confirmed, GM_Ruling_GEM-165): one d6 a week is 3.5 squares, so 8 weeks a lap, 3 laps in a 24-week
season (4.5 in Extended); each square comes up about 3 times per seat per season. The 3D board, art and every
"% 28" are built for 28. The problem was about 14 squares that did nothing, not too few squares.

## All 28 squares (Clock's v1 values)
Built-in rules still run underneath: Payday (+$80 x tier), Family, Audit, the Gridlock/DMV traps, store counters, deed tolls.

| # | Square | District | Type | On landing |
|---|---|---|---|---|
| 0 | Walk-Up Apts | Southside | home | clear 1 Burnout/Hangry, +1 Joy |
| 1 | Life Crossroads | Southside | crossroads | choose: Pause and take stock (1h): +2 Joy, +1 Clout OR Pay for a quick workshop ($25): +2 Cred, +1 Clout OR walk on |
| 2 | QuickCup Coffee | Southside | choice | choose: Large oat latte ($6): +2 Joy OR Work from the window seat (2h): +$45 OR walk on |
| 3 | Gridlock Zone | Southside | hazard | -1 Joy |
| 4 | Pawn & Refurb | Southside | shop | +$15; free visit: Pawn & Refurb |
| 5 | Payday / Hustle | Southside | payday | +$10 x tier, +1 Joy |
| 6 | Corner Bodega | Southside | shop | +1 Joy; free visit: Corner Bodega |
| 7 | Northgate Campus | Northgate | choice | choose: Audit an open seminar ($20 + 2h): +3 Cred OR Tutor on the quad (2h): +$42, +1 Clout OR walk on |
| 8 | Family Milestone | Northgate | family | +1 Joy |
| 9 | Trades Hall | Northgate | choice | choose: Pick up a bench gig (2h): +$46 OR Safety & craft clinic ($15 + 2h): +2 Cred, +1 Clout OR walk on |
| 10 | DMV / Permit Office | Northgate | trap | -1 Joy, -1h |
| 11 | Crosstown Clinic | Northgate | choice | choose: Quick wellness check ($30 + 1h): clear 1 Burnout/Hangry, +2 Joy OR Paid health survey (1h): +$22 OR walk on |
| 12 | Market Pulse | Northgate | lucky | roll d6: 1 -$30; 2-4 +$25; 5-6 +$60, +1 Joy |
| 13 | Gym & Sauna | Northgate | choice | choose: Drop-in sauna & stretch ($20 + 2h): clear 1 Burnout/Hangry, +3 Joy OR Quick track lap (1h): +2 Joy OR walk on |
| 14 | Midtown Towers | Midtown | choice | choose: Lobby coffee chat ($12 + 1h): +3 Clout OR Temp filing sprint (2h): +$44, +1 Clout OR walk on |
| 15 | Life Crossroads | Midtown | crossroads | choose: Mentor a junior (2h): +2 Clout, +2 Joy OR Pitch a quick contract (2h): +$48 OR walk on |
| 16 | CTSE Exchange | Midtown | exchange | +1 Clout; free visit: Stocks window |
| 17 | Audit / Legal | Midtown | civic | roll d6: 1-2 -$35; 3-4 +1 Cred; 5-6 +$55, +1 Clout |
| 18 | FinePrint Mutual | Midtown | insurance | +$20; free visit: Insurance window |
| 19 | Market Pulse | Midtown | market | roll d6: 1 -$45; 2-3 +$20; 4-5 +$45; 6 +$90, +1 Clout |
| 20 | City Hall / Courts | Midtown | civic | choose: Speak at public comment (1h): +3 Clout OR File a permit rebate (1h): +$30, +1 Cred OR walk on |
| 21 | Harborline Lofts | Harborline | choice | choose: Rooftop mixer ($25 + 1h): +3 Clout, +2 Joy OR Waterfront walk (1h): +2 Joy OR walk on |
| 22 | Family Milestone | Harborline | family | +2 Joy |
| 23 | Auto & Tech | Harborline | shop | +1 Cred; free visit: Auto & Tech |
| 24 | Street Wildcard | Harborline | wildcard | roll d6: 1 +1 Burnout, -$20; 2 move +2; 3 +3 Joy; 4 +$55; 5 +3 Clout, +1 Joy; 6 +$85, clear 1 Burnout/Hangry |
| 25 | Media Studio | Harborline | choice | choose: Guest on local podcast (2h): +4 Clout, +1 Joy OR Voice-over booth gig (2h): +$48 OR walk on |
| 26 | Payday / Hustle | Harborline | payday | +$10 x tier, +1 Clout |
| 27 | The Boardwalk | Harborline | shop | +2 Joy; free visit: The Boardwalk |

## Bot journal (shorthand, 40 bot seasons each, seeds 1-40)
- sq off: wins MktSing 8 / 4Meter 12 / EarlyRet 6 / CornerOff 7 / Polymath 1 / none 6; avg win wk 17.4; bankrupt 2, burnout 0.
- sq on: MktSing 13 / 4Meter 9 / EarlyRet 4 / CornerOff 8 / Polymath 4 / none 2; avg win wk 18.7; bankrupt 2, burnout 1.
- ~61 landings + 5.8 bumps per season among 4 bots. No early wins (all after wk 13). Squares add life, don't swing seasons.

## Tests
- New tools/test_073_desk_squares.py (10 checks): each desk window opens and completes a buy (store item, gear,
  insurance Standard + Cut-Rate billed Sunday and cancelled, stocks buy/sell/auto-invest), hour costs, every one of the
  28 squares changes something, the landing window + choice, the bump rules, 5 full bot seasons, and the engine's
  card loop taking a desk pick.
- New tools/test_073_ui_headless.py (15 checks, stub Ursina, 4 weeks): hover big card + text side, single click waits
  then opens Play window, hover hidden while it's open, flip, double click plays without the window, the three desk
  buttons each open their window and buy, landing windows every week, squares for every seat.
- Still passing: test_gem56_hooks (incl. 9-way 0.6.0 parity), test_062_suite, test_070_multiplayer, test_072_welcome,
  test_072_ui_headless.
- NOT checked: a real Ursina window. The stub proves the flows and windows, not the look: how the town backdrop,
  board mat and new windows read under the real camera, and the 0.3 s double-click feel, need a live play.

## Known gaps
- Gear/housing autopilot still buys for you when you have a big surplus (as since 0.5); the desk lets you buy first.
- Quill's text was written against Claude's placeholder squares, so lines that don't fit Clock's numbers fall back to
  Clock's own lines: 18 of 22 choice lines and 12 of 16 roll lines. Titles, all flavour lines and the bump lines are
  Quill's. Follow-up: GEM-173.

# GRINDLINE 0.7.2 — Real Running Ticker, Standings Table, Icon Top Bar, Title Screen & Character Creation (P0_GEM-156)
Date: 2026-12-19 | Seat: Claude (main channel), covering Coro while the Gemini seat was down. Built from 0.7.1.

No rule numbers or engine files changed: grindline_play.py, grindline_deck.py, grindline_heart.py, grindline_shop.py,
grindline_news.py, grindline_062_systems.py, grindline_hotseat.py, grindline_audio.py and every .json from 0.7.1 are
byte-identical. Character creation only acts on interactive 3D games (bots, shots, --dice and --no-setup skip it).

## Why the 0.6.3 UI work never showed up
0.6.3/0.7.1 put the ticker band and standings helpers (`_v063_*`) at the very end of grindline3d.py, AFTER `app.run()`.
That code never ran, so the owner still saw the big "Hide Ticker" panel. 0.7.2 moves all of it into
`grindline_ui072.py`, which grindline3d.py installs before `app.run()` (if it ever fails to load, the game prints why
and falls back to the 0.7.1 layout instead of crashing).

## GEM-156 Section A checklist
Renders: `renders_072/` in Drive (Drops/GRINDLINE/build_0.7.2/renders_072) holds approximate renders of every window below from the headless rig
(quads, textures and text drawn with Pillow; the 3D board is not drawn). They are layout checks, NOT real Ursina
screenshots: a live play-test on the owner's PC still needs to confirm the look.
Before: the owner's recording frames in Drops/GRINDLINE/owner_playtest_071/.
- [x] **A1 Running ticker.** The big top-left "Hide Ticker" panel is gone. A thin espresso band with brass edges sits
  under the top bar and scrolls right to left: CTSE prices with this week's move in green/red, the Herald headlines,
  and city news. Hover pauses it; click opens The Crosstown Herald. (renders: 18_hud_week1.jpg)
- [x] **A2 Standings.** Framed "WEEK N STANDINGS" window (Prism's runtime_modal_wide frame): Seat | Tier | Bankroll |
  Clout | Cred | Joy | Cash, seat colour stripes, up/down arrows for the week, your row highlighted with your name,
  and Stats buttons for every seat. Open it with the trophy icon or T; Esc or the close circle shuts it.
  (21_standings.jpg)
- [x] **A3 Debug headers.** "DETAILS" and "CHOICES" are gone from every decision window (How many players, packs,
  city events, dilemmas, shops). Button labels no longer show [1], [B2], [STORY], [Enter / Esc] hints; the keys still
  work. (03_welcome_difficulty.jpg, 23_heart_dilemma.jpg)
- [x] **A4 Top bar.** The row of ~12 small word buttons is replaced by four groups of round icon buttons with hover
  labels: News · Standings · Rivals | My Stats · Help | Speed · Sound (+ volume slider) | Home · Board View.
  The Herald icon shows a dot while headlines are active; the speed icon shows 1x / 2x / instant. (18_hud_week1.jpg)
- [x] **A5 Prism runtime art.** Windows are drawn with runtime_modal_wide, nine-sliced to each window's exact size so
  corners stay crisp (decision windows, standings, setup, end of week, help, stat sheet, play-card window, end-week
  prompt); normal buttons use runtime_btn_secondary_cream; toasts use runtime_toast_pill with cream text; standings
  closes with runtime_btn_close_circle. Missing files fall back to the procedural kit.
- [x] **A6 Hand.** Hovering a card shows only a bigger copy of the card above the tray (no window). Clicking selects
  it and opens the Play Card window (Play Card / Put Back). (19_hand_hover.jpg, 20_hand_selected_play_window.jpg)
- [x] **A7 Payday Pack as card faces.** Payday, Promotion and Act-end packs show each card's face (art from
  cards_base_v2 where it exists, otherwise the painted kawaii card) with a Keep button under it; the subtitle counts
  the real number of cards. (24_deck_pack.jpg)

## Title screen, welcome and character creation (GEM-145/146/147, GEM-156 B)
Order, per the studio rule for every game: Title screen -> friendly welcome with the difficulty choice (Story-Heavy /
In the Thick of It / Master) -> How many players -> who rolls the dice -> character creation -> Clock In.
- Title: Start New Game, Continue (dimmed: the 3D table has no saving yet), Field Guide, Quit to Desktop.
- Step 1 name (type it, or Roll a Crosstown Name), 2 career path (8), 3 first job offer (3 per path), 4 two starting
  rares from 6 dealt, 5 starter gear (8), 6 board token (8, with art), 7 season length, then a receipt with Clock In
  or Start Character Over. Every step has Back. Hovering an option shows its full text at the bottom of the window.
- What the engine applies: job offer signing cash, starting Credentials and Standing, Tier-1 shift pay and hours
  (on your seat's own copy of the path, so rivals on the same path are untouched and it ends at Tier 2), the
  High-Visibility +1 to the Tier-2 interview; the two rares go into the Week-1 deck with cash at 50% in Act 1, 75% in
  Act 2 and full from Act 3 (Clock's guardrail); your name shows in Standings; your token rides above your piece.
- Starter gear live in 0.7.2: Travel Flask (+1 hour every week), Thrift Blazer (+1 interviews, +1 Standing),
  Earbuds (+1 Joy), Crosstown Pass and Tiffin Lunchbox (+$15 back each week). Study Tablet, Pocket Ledger and
  Folding Umbrella show dimmed "coming in a later build" because their rules need engine work.
- Season length: only the 24-week season is offered on the 3D table; 36-week and Endless are shown dimmed because
  the 3D client does not run the 0.6.2 season systems (Systems062) yet.
- Quill's words are `grindline_char_creation.json`; the wizard state machine is Coro's
  `grindline_char_creation.py` (from build_0.7.2/wip, 15:20 PT copy); the flow and engine hooks are
  `grindline_welcome072.py`.

## Art: what ships inside, what the installer adds (GEM-156 B)
Two limits shaped this: the Drive connector this seat used caps downloads per session (87 of the 211 art files could be
read), and it caps uploads at about 7 MB per file, so a 48 MB all-art zip could not be put in Drive.
- **Inside the zip (4.7 MB):** Prism's 5 runtime_*.png (ui_kit_v3, scaled to 800 px; they are nine-sliced in game) and
  all 16 char_creation PNGs (512 px). These are the ones the new 0.7.2 screens need.
- **Install-Game.cmd now runs tools/fetch_art.py**, which copies everything else from the studio folders on the same
  PC into Grindline/art/ (it looks for a Drops folder above the game, then G:\My Drive\#SS and G:\#SS; or pass the
  folder: `py -3 tools\fetch_art.py "<...>\Drops\Art\GRINDLINE"`). It converts JPEG-named-.png files to real PNG and
  caps size at 1024 px. Tested here against a copy of the Drops layout.
Folder by folder:
- ui_kit_v3 runtime_*.png (5): used (frames, cream buttons, toast, close circle). Mockups 01-06: not shipped,
  they are reference pictures (and JPEG data).
- char_creation (16): used (gear and token art in character creation, token above your piece).
- ui_redesign_v2 (33), ui (17), cards_base_v2 (50), squares (28), stickers (34): used by the HUD, cards and board;
  copied in by the installer. Anything missing is drawn procedurally, as before.
- jones_polish, exp_nightmarket: not shipped. Nothing in the 3D game loads them yet (clerks, apartments and the
  Night Market squares need new screens).
- ref: not shipped (reference sheets).
- Note for Prism: most files in cards_base_v2, squares and stickers are JPEG data under a .png name.

## Installer
Install-Game.cmd now installs the game to **C:\Scripts\Grindline** (owner's ask, Dec 19), wherever the zip was unpacked.
Before, it set up the game in place and pointed the shortcuts at that folder, so an icon made by an older install kept
opening the older copy. Run from anywhere, it now (via tools/install.ps1):
1. copies the game into C:\Scripts\Grindline (or the folder given as its first argument), never touching `saves\` or
   `grindline_settings.json` there;
2. finds any older GRINDLINE shortcut on the Desktop or in the Start menu and brings its folder's `saves\` and
   `grindline_settings.json` across (only files the new folder lacks; the old folder is left as it was);
3. makes sure the 3D town's Ninth Lamp kit is reachable: if none is next to C:\Scripts\Grindline it copies one into
   C:\Scripts\Grindline\NinthLamp3D from beside the old install or from the Drive mirror
   (#SS\Drops\GRINDLINE\phase3\NinthLamp3D_frame\NinthLamp3D); grindline3d.py now also looks there;
4. installs ursina and pillow, fetches the art (tools/fetch_art.py now also searches above the unpack folder: `--near`),
   builds grindline.ico;
5. rewrites Desktop + Start > Simulacrum Studios shortcuts (GRINDLINE, GRINDLINE Multiplayer) to C:\Scripts\Grindline,
   and repoints any other GRINDLINE shortcut that still opens an older copy.
Saves and settings live in C:\Scripts\Grindline\saves and C:\Scripts\Grindline\grindline_settings.json.
Not run on Windows here (no PowerShell in the build box): first live install is the test.
5 launchers as before (Install-Game, Play-Grindline, Play-Grindline-3D, Play-Grindline-3D-NightMarket,
Play-Grindline-Multiplayer), all CRLF.

## Tests (this build)
- tools/test_gem56_hooks.py PASS · tools/test_062_suite.py PASS · tools/test_070_multiplayer.py PASS (5 tests)
- tools/test_072_welcome.py PASS (22 checks: title, difficulty, Back, rolls, rares, gear, interview and hours hooks,
  rare cash scaling, shared path data untouched)
- tools/test_072_ui_headless.py PASS: runs the real grindline3d.py under a stand-in Ursina (tools/headless_ui/) through
  the whole welcome flow and 3 weeks of play; checks hover/click, standings rows, ticker band, pack card faces, no
  DETAILS/CHOICES, character creation applied. Also run by hand: 6 weeks solo, 2-player hot-seat, and --bot 4.
- Every .py compiles. No __pycache__ in the zip.

## Not checked (needs the owner's PC)
- Real Ursina rendering: fonts, text fitting inside the new frames, the scrolling speed of the ticker, hover/exit
  events on real mouse movement, icon readability. The headless renders are approximations.
- tools/fetch_art.py against the real G: Drive mirror path.

## Found, not changed (for the board)
- 0.7.1's "How many players" choice only locks the dice for 2+ players; the 3D season still has one human seat
  (grindline_play.run_season makes one "You"). Real hot-seat turns are not in the 3D client yet.
- The 3D client does not run Systems062 (insurance, idle-hour pay, season modes) that the text game has.

---

# GRINDLINE 0.7.1 — Hot-Seat Multiplayer Welcome Flow & Launcher (P1_GEM-153)
Date: 2026-12-19 | Seat: Coro (Gemini — Anvil + Lift lanes)

## Changes in 0.7.1 (closing Doc's 12:00 PT gap on 0.7.0)
- **In-Game Welcome Flow:** Added `"How many players at this computer?"` (1-4) right after the difficulty choice in both `grindline_play.py` and `grindline3d.py`, followed by name + color setup per human, optional AI rival fill, and the dice rule (`"Roll my own dice"` dimmed with `"Multiplayer games use the game's dice"` for 2+ humans). `--players N` continues to work for automated tests.
- **Dedicated Launcher:** Added `Play-Grindline-Multiplayer.cmd` alongside `Install-Game.cmd`, `Play-Grindline.cmd`, `Play-Grindline-3D.cmd`, and `Play-Grindline-3D-NightMarket.cmd` (5 `.cmd` files total).
- **Clean Archive:** Stripped all `__pycache__` folders (including empty ones) and `.pyc` files from `GRINDLINE_0.7.1.zip`.

---

# GRINDLINE 0.6.3 (UI Kit v3 Overhaul + 1x Walk Speed — P0_GEM-150 & GEM-119)

## 0.6.3 UI Overhaul & Piece-Walk Speed (Coro covering Lift/Anvil, 2026-12-19 — `P0_GEM-150`, `P1_GEM-152`, `GEM-119`)

- **1. Real Running Ticker Band (`P0_GEM-150 §1` + `KIT.md §3.04`):**
  - Replaced the tall left-side `"Hide Ticker"` box with a thin `38px` (`#2A1F1D` espresso + `2px #C9A24D` metro-brass borders) continuous crawl ribbon scrolling `CTSE` prices (`▲/▼` green/red deltas), active `Crosstown Herald` headline, and weekly city items right-to-left (`_v063_step_running_ticker`, `gch.build_running_ticker_stream`).
- **2. Framed Standings Table & UI Kit v3 Components (`P0_GEM-150 §2–4` + `KIT.md §1–5`):**
  - Upgraded `grindline_clean_hud.py` to v4: auto-loads Prism's lossless 32-bit RGBA `ui_kit_v3/` runtime frames (`runtime_modal_wide.png`, `runtime_modal_compact.png`, `runtime_toast_pill.png`, `runtime_btn_secondary_cream.png`, `runtime_btn_close_circle.png`) with 2x Lanczos supersampled fallbacks, `#2A1F1D` edge alpha-bleeding, Panda3D `FT_linear` + `WM_clamp` + `TransparencyAttrib.M_alpha` anti-artifact pipeline, and strict Z-layer separation.
  - Added seat-ordered Standings Table data builder (`Seat | Tier | Bankroll | Clout | Credentials | Joy | Cash`, 6px seat stripes, gold `You` highlight, formatted `$1,079` cash, inline weekly deltas), 2-slot FIFO single toast lane (`ToastQueueState`), and `deduplicate_card_copy()` fixing duplicate flavor text in card detail popups.
- **3. Slower, Readable `1x` Piece-Walk Speed (`GEM-119`):**
  - Halved `1x` standee angular speed (`2.85 -> 1.425 rad/s`) and doubled `1x` per-square walk cadence (`0.16s -> 0.32s` player, `0.12s -> 0.24s` rival, `hop_dur 0.44s -> 0.76s`) so `1x` movement takes ~2x as long as `0.6.1`/`0.6.2`, while `2x` stays snappy and `Instant` snaps immediately.
- **4. Zero Rules / RNG Drift:**
  - All `0.6.2` engine files (`grindline_play.py`, `grindline_deck.py/.json`, `grindline_062_systems.py`, `grindline_heart.py/.json`, `grindline_shop.py/.json`, `grindline_news.py`, `grindline_herald.json`) remain 100% byte-identical.

---

# GRINDLINE 0.6.2 (Consolidated Gameplay, +105 Base Cards, Night Market & Clean HUD — Anvil + Lift)

## 0.6.2 Consolidated Build (2026-12-19 — `P1_GEM-119`, `P1_GEM-121`, `P1_GEM-127`, `P1_GEM-128` v3, `P1_GEM-131`, `P2_GEM-22`, `P2_GEM-137`)

- **1. `+105` Base Card Expansion (`243` Total Base Cards — `P1_GEM-124` v1.2 / `P1_GEM-131`):**
  - Merged all `105` expansion cards (`+7` starters -> `14` total, `+39` commons -> `78`, `+16` uncommons -> `32`, `+9` rares -> `17` keeping both `r_flash_windfall` and `r_clear_the_calendar`, `+21` rival interactions -> `42`, `+10` movement cards -> `20`, `+3` playable clutter -> `8`: `parking_boot`, `spam_inbox`, `jury_duty`) plus flavor/effect lines in `grindline_card_flavor.json`.
  - Applied Tally's 4 pre-wiring catches + Clock's GM audit (`c_hallway_nod` `Mochi`, `retire_self: true` one-time retirement on `u_side_retainer`, `r_royalty_stream`, `r_four_day_week`, `u_split_lease`, and `c_payday_loan`, `r_clear_the_calendar` capped at `6..16h` at `+$58/hr`, `c_workshop_pass` copy alignment, and `parking_boot` `-$85` cost check).
  - Starter deal now samples `5 Shift + 2 Study` from the `14`-card starter pool; Payday and Act-End packs reveal **`4` distinct cards (keep `1`)**.
- **2. Insurance, `$5/hr` Idle-Hour Pay, `8`-Card Hand Cap & Mid-Week Redraw (`P1_GEM-127` / `GM_Ruling_GEM-126`):**
  - Added `grindline_062_systems.py` (`Systems062`, isolated RNG `seed * 211 + 43`): `0h` Insurance Desk (*Crosstown Care* `$35/$18`, *Harborline Shield* `$30/$15`, *Crosstown Continuity* `$40/$20`) with Warranty/Herald Counter precedence, Cut-Rate `d6 = 1` Section 4B claim denial (`-$35` fee, `-1 Joy`), and Sunday Upkeep billing with clean lapse.
  - Added `$5/hr` flat Idle-Hour Pay on unused regular base hours (`<= 40h`; `$0` Clout/Cred/Joy/Exp; `GEM-20` `-1` Clout slip preserved).
  - Added *Smart Planner* (`$320`/`$240` at `#23 Auto & Tech`), hard hand cap `8` (`+1h/wk` overflow bonus if > 8), and `-5h` Mid-Week Redraw (`1x/wk`, `1–3` non-clutter cards).
- **3. Manual Remote Shop (`-1h`) & CTSE Stock Exchange (`-1h`) + Season Modes (`P1_GEM-121` & `P2_GEM-137`):**
  - Remote Shop Errand (`-1h`, `1/wk`) and Manual CTSE Stock Exchange (`-1h` weekly unlock; `0h` on `#16`, `finance`, `Dual-Monitor Rig`, or *Flash Boom*; human Auto-Invest default `OFF` in interactive play).
  - Added `--season-mode standard|extended|endless` (`24w`, `36w` Extended, and `Endless` `Year N · Week W` with `+10%` 12w inflation capped at `2.0x`) plus `--legacy-061` and `--legacy-053` parity flags.
- **4. Night Market SW Corner Expansion (`P2_GEM-22`) & Mouse-First Clean Tabletop HUD v3 (`P1_GEM-128` + `P1_GEM-119`):**
  - Bundled `exp_nightmarket.json` & `Play-Grindline-3D-NightMarket.cmd` (`--exp nightmarket`), `grindline_mouse_polish.py`, and `grindline_clean_hud.py` v3 (auto-loading all `22` `ui_redesign_v2/` PNGs, `cards_base_v2/`, and `cards_role/`), plus `68/68` mouse-first label cleanups and `P1_GEM-119` tightened News Ticker (`0.46` width).
- **Verification (this build):**
  - `tools/test_gem56_hooks.py`: 9-way `0.6.1` / `0.5.3` legacy parity (`--legacy-061` / `--legacy-053` across Seeds `1, 2, 7`) + `week_events` + `stat_sheet` + structured menus PASS.
  - `tools/test_062_suite.py`: `243` base cards, `5+2` starter sample, `1-of-4` packs, Insurance Standard/Cut-Rate Section 4B/clean lapse, `$5/hr` idle pay, `Endless` inflation, and full 24w `0.6.2` runs PASS.
  - `tools/bot_heart.py 25 thick`: `25/25` exit `0`, median win week `19` (`p25 16`, `p75 20`), `0.0% < wk13`, `0.0%` no winner, `28.0%` human wins.

---

# GRINDLINE 0.6.1 (Consolidated Ship Build — P0 GEM-72) — CHANGES

## 0.6.1 Consolidated Ship Build (Anvil, 2026-12-18 — `P0 GEM-72`: `GEM-68` + `GEM-25` + HUD Cash Pin & EOW Money Fixes)

**Why & Scope:** Consolidates both independently `PASS`ed `0.6.1` branches — Lift's `P0_GEM-68` owner-playtest 3D UI (`Anvil P0_GEM-70 PASS`) and Lift's `P2_GEM-25` synthesized tactile audio (`Anvil P2_GEM-69 PASS`) — into one clean `GRINDLINE 0.6.1` ship build (`Drops/GRINDLINE/build_0.6.1_ship/`) with `VERSION.txt = 0.6.1`. Per `P0_GEM-72`, the `--exp nightmarket` expansion (`P2_GEM-22`) is intentionally excluded so it ships later on its own check. All **`28/28` shared `engine_0.6.1` files**, `words_0.6.1` JSONs (`grindline_window_text.json`, `grindline_card_flavor.json`), `grindline_cutins.json`, `grindline_style_tokens.json`, `Install-Game.cmd`, and `Play-*.cmd` launchers remain **byte-identical**.

- **1. 3-Way Branch Merge (`grindline3d.py` + `grindline_audio.py`, `0` conflicts):**
  - Layered `P2_GEM-25` (`grindline_audio.py`, Top Bar `SFX [U]` / `Muted [U]` speaker toggle, interactive `0%..100%` volume slider, `grindline_settings.json` persistence, `--mute` / `--no-audio` / `--volume` / `--shot-audio` flags, and all `10` stdlib-synthesized 44.1 kHz WAV cues) onto `P0_GEM-68` (`_lookup_card_meta`, rival replay real hours/cash/rarity, ellipsis-safe `_no_bang`, Stat Sheet & EOW balance sign fixes, `@ #NN Short` location sync, Promise fallback labels, and dynamically scaled tray badges).
- **2. `hud_title` Cash Right-Pin & Dynamic Fit (`grindline3d.py`, Doc2 `STATUS.md` / `P2_GEM-69` / `P0_GEM-70` flag):**
  - Pinned ` · Cash {_fmt_money(me.cash)}` outside `textwrap.shorten` on the middle role/location segment (`width=46`, fitting every Tier 1–6 career title + board short name in the game untruncated) and added `_fit_hud_title()` (called in `refresh_board_and_hud()` and `relayout_hud()`) to clamp `hud_title.scale` strictly left of `mute_btn_rim` across all tiers, location names, cash amounts, and aspect ratios (`0` clipping on Tier 5/6 + `DMV / Permits` with Audio controls visible).
- **3. Negative Cash & Rival Replay Cash-Cost Formatting (`grindline3d.py`, `P0_GEM-70` catch):**
  - Updated `open_eow_modal()` (`cash=_fmt_money(cash_v)`) plus modal, Barnaby cut-in, and Bankroll tooltip headers so negative player cash always renders as `Cash -$125` instead of `Cash $-125`.
  - Updated UI-side `_show_rival_replay_step()` subtitle formatting so cash-cost cards render `Card played · 9h, -$130 · -$130, +14 Cred`, matching the card face `9h / -$130` while keeping engine `effect_text` untouched.

---

## 0.6.1 Tactile Sound & Audio Delivery (Lift, 2026-12-18 — `P2 GEM-25`, Anvil `P2 GEM-69` PASS)

- **Pure-Python Synthesized WAV Engine (`grindline_audio.py`):** Synthesizes and caches `10` 16-bit 44.1 kHz mono WAV cues (`card_hover`, `card_play`, `payday`, `herald_thump`, `overtime_chime`, `bodega_purr`, `dice_roll`, `walk_step`, `cutin_alert`, `ui_click`) using stdlib only (`0` external audio assets, `0` game/bot RNG calls, graceful headless `NullAudioManager` safety under `xvfb`).
- **Top Bar Mute Toggle & Volume Slider:** Added `SFX [U]` / `Muted [U]` button + draggable `0%..100%` volume slider persisted atomically in `grindline_settings.json` (`--mute`, `--no-audio`, `--volume`, `--shot-audio`).

---

## 0.6.1 3D UI Fixes (Lift, 2026-12-18 — `P0 GEM-68`, Anvil `P0 GEM-70` PASS)

**Why & Lane Isolation:** Resolves all UI polish defects flagged by Anvil's `P0_GEM-66` re-check (`build_0.6.1_3d/` left untouched; delivered to `build_0.6.1_3d_gem68/`). Keeps **`28/28` shared `engine_0.6.1` files byte-identical**, plus `words_0.6.1` (`grindline_window_text.json`, `grindline_card_flavor.json`), `grindline_cutins.json`, and `grindline_style_tokens.json` untouched (`0` rules/RNG diffs).

- **1. Rival Replay Enlarged Card Hours, Cash Cost & Rarity (`_show_rival_replay_step`, `get_or_make_kawaii_card_tex`):**
  - Added `_lookup_card_meta()` indexing `DATA["starter_deck"]`, `DATA["credentials"]`, `DATA["paths"][*]["signature_cards"]`, `grindline_deck.json` (`starter`, `common`, `uncommon`, `rare`, `path`, `interaction`, `movement`, `clutter_play`), and `grindline_heart.json` (zero RNG).
  - Updated `_show_rival_replay_step()` to pass real `ch=ev.get("cost_hours")` (with `"Nh"` fallback), `cc=ev.get("cost_cash")`, resolved `rarity`/`text` metadata, and included `rarity` + `rules_txt` in `PROC_KAWAII_CARD_CACHE` keys (e.g., `Coffee & Walk` shows `4h` + `REST · STARTER`; `Night Class` shows `8h`; `Online Module at 1 AM` shows `9h` + `-$130`).
- **2. Ellipsis Preservation (`_no_bang`):**
  - Fixed `_no_bang()` replacing `".."` globally across `textwrap.shorten(..., placeholder="...")` strings (End-of-Week Herald summary, Stat Sheet plays, Help, Rival captions, Shop buttons), preserving `"..."` while still normalizing `"!"` and stray double periods (`re.sub(r"(?<!\.)\.\.(?!\.)", ".", s)`).
- **3. Stat Sheet & EOW Balance Signs, Location Sync, Promise Label & Tray Badges:**
  - Removed spurious `+` on current balances in `open_stat_sheet()` (`Cash $336`, `Net Worth $590` / `-$593` via `_fmt_money()`) and `open_eow_modal()` (`Net Worth: $590`), while preserving `+`/`-` on weekly deltas (`+$290`, `+$15 wk`, `-$4 wk`).
  - Synced Stat Sheet location label to match the Top HUD (`@ #NN Short`, e.g. `@ #15 Plaza Fntn`).
  - Replaced zero-delta Promise `'worked'` fallback in Stat Sheet `LAST 3 PLAYS` with `_describe_promise_fallback_061()` (e.g. `Keep Promise (Marcus +1)`), plus `Dream step` / `Item used` / `Board move` for other zero-delta actions.
  - Replaced `short_eff = eff[:8]` in `build_hand_ui()` with word-boundary `textwrap.shorten` + dynamic badge scaling (`card_w * 1.02`, clean `"..."` with no 4-dot `"...."`), eliminating mid-word cuts (`"1·4h +6 Joy..."`, `"7·0h -$120 Shred"`).

---

## 0.6.1 3D Owner Playtest UI Delivery (Lift, 2026-12-18 — `P0 GEM-55` on Anvil `P0 GEM-56` + Archimedes `P0 GEM-57` + Lift `P1 GEM-24`)

**Why & Lane Isolation:** Completes the full owner playtest 3D UI overhaul on top of Anvil's `engine_0.6.1` (`28/28` shared `.py`/`.json`/`tools/*.py`/`art/*.py` files kept **byte-identical** to `Drops/GRINDLINE/engine_0.6.1/`, `0` rules diffs), Archimedes' `words_0.6.1` (`grindline_window_text.json`, `grindline_card_flavor.json`), Lift's `P1 GEM-23` cut-ins (`grindline_cutins.json`) & `P1 GEM-24` QoL suite (Deck/Discard modal, Turn Speed `1x / 2x / Instant`, What Rivals Did card, Herald Broadsheet Finale, and `saved_lines` fix), plus Doc2's `GEM-23` UI polish notes.

- **1. Structured Clickable Windows Across All `24` Menus + Passive City Events (`grindline3d.py`):**
  - Eliminated raw numbered terminal text dumps across `gui_ask()` and `gui_on_event()`. Reads `gp.current_menu()` (`human_pick`, `commute_roll`, `interview_roll`, `shop_visit`, `shop_warranty`, `shop_haggle_pick`, `news_counter_shop`, `heart_intake_dream`, `heart_rename_confirm`, `heart_rename_input`, `heart_dilemma`, `heart_bring_one`, `deck_pack`, `deck_retire`, `deck_retire_plain`, `deck_replay`, `deck_change_path`, `deck_target`, `deck_react`, `deck_move`, `deck_space`, `deck_barnaby`, `deck_barnaby_rare`, `deck_barnaby_card`), plus passive City Events (`on_event` `"event"`), rendering framed 3-section `GEM-16` modals with clickable `Action · Cost · Effect` buttons, `[key]` badges, Shop right-column Bargain toggles (`[b1]`/`[b2]`, `1-in-6 flaw`), disabled state explanations, rich bold/green/red typography, `<=62` chars/line wrapping, and **0 `!`** in 0.6.1 UI text.
- **2. Pre-Game Dice Setup + Physical Commute Die & Step-by-Step Board Walk (`grindline3d.py`):**
  - Added startup `CROSSTOWN SETUP · DICE RULES` modal offering `The Game Rolls [1 / Enter]` vs `I Roll My Own Dice [2]` (`--dice own|system`, `--no-setup`).
  - Wired `gp.PLAY["split_commute"] = True` with animated d6 face reveal banner and sequential square-by-square `Standee3D` traversal lighting hollow rings on passed squares (`WALK_HIGHLIGHT_RINGS`) plus arc hops for shortcuts; `--dice own` prompts `1-6` commute and `1-20` interview d20 inputs cleanly.
- **3. Watch Rivals Play Chronologically + End-of-Week Summary (`grindline3d.py`):**
  - Holds rival pawns at start-of-week positions during You's turn (`rival_hold_pos`) and replays each rival sequentially after End Week from `gp.week_events(q, week)` with square-by-square walking, face-up played card inset (`rival_card_inset`), 1-line `words_0.6.1` caption, `Skip [Space]`, and speed selector (`1x / 2x / Instant`).
  - Followed by `WEEK N CLOSED` 3-section End-of-Week summary (`Roz's Line`, `This Week's Numbers`, `Next`) with `Stat Sheet` and `Start Week N+1 [Enter]` (fixed scheduled rent calculation via `me_p.monthly_rent(d_obj, loft_sold)` and single `Herald:` prefix).
- **4. Any-Seat Stat Sheet Modal (`grindline3d.py`):**
  - Zero-RNG modal via `gp.stat_sheet(seat)` displaying selectable `[You] / [Tanner] / [Sloane] / [Devon]` tabs (`1-4`), 4 progress bars with promo target ticks and weekly delta labels, `Gear & Holdings`, `Herald` net status, and `Last 3 Plays`.
  - Accessible from `[Tab]`, Top Bar `Stats [Tab]`, clicking any standee (`_pick_standee_under_mouse()`), clicking seat buttons under Roz's Ticker, and End of Week.
- **5. Click-to-Select Cards & Upgraded Top Stat Panel (`grindline3d.py`):**
  - Clicking, hovering, or pressing `1-8` on hand cards now **only selects & opens** the Big Card Inspector (`italic` `flavor`, green/red `effect_line`, and exact `disabled_reason`); cards execute ONLY via clicking `Play Card [Enter]` or pressing `Enter`.
  - Top Stat Panel displays Row 1 session headline + utility buttons (`News`, `Speed [V]`, `Rivals [R]`, `Stats [Tab]`, `Help [?]`, `Home`, `Street/Mini [M]`) and Row 2 labelled meter bars (`Bankroll`, `Clout`, `Credentials`, `Joy`, `Hours` with promotion target ticks and animated delta arrows).
- **6. Doc2 `GEM-23` Polish + Help Modal (`grindline3d.py`):**
  - Switched multi-counter incoming cut-in layout (`>=3` counters) to `2x2` button grid (0 truncation), refreshed HUD counters before opening cut-ins/modals, formatted Barnaby deals as structured `[1..5]` buttons without `!`, and added `[?]` / `[F1]` 3-section `How Crosstown Works` modal + `--shot-suite` captures (`19` distinct `1920x1080` PNGs including `7` new `061_*.png` screens).

---

## 0.6.1 Engine Hooks Delivery (Anvil, 2026-12-18 — `P0 GEM-56` for Lift `P0 GEM-55` & Archimedes `GEM-57`)


**Why & Lock Scope:** Resumed expired `P0_GEM-56` lock (`12-18 03:06 PT`) to unblock Lift (`P0_GEM-55`) on 3D rival turn playback, seat stat sheets, structured button menus, and split player commute roll/move. Built on `#SS/Drops/GRINDLINE/build_0.6.0_gem19/GRINDLINE_0.6.0_gem19.zip`. Per `P0_GEM-56` / `P0_GEM-55` lane isolation, **`grindline3d.py` (`281,882` bytes, `sha256=86803e0fc8952003f26784a6d309c5a330d448da2095505103dbf03646b80117`) remains byte-identical to `0.6.0_gem19`** so Lift can layer `engine_0.6.1` + `words_0.6.1` cleanly onto `build_0.6.0_3d_gem23`.

- **1. Per-Seat Replay Event Log (`grindline_play.py`, `grindline_deck.py`, `grindline_shop.py`, `grindline_heart.py`, `grindline_news.py`):**
  - Added `record_event(seat, ev_dict)`, `week_events(seat, week=None)`, and `all_week_events(week=None)` backed by `PLAY["events"]` (0 RNG calls).
  - Records chronological events per seat (`week`, `seat`, `type`, `caption`, plus type-specific fields `from_sq`, `to_sq`, `path`, `roll`, `source`, `shortcut`, `card_id`, `name`, `act`, `cost`, `effect_text`, `qty`, `ticker`, `tier`, `job`, etc.) covering `roll`, `move` (`commute`, `card`, `detour`, `pushed`, `swap`), `shortcut`, `card`, `buy`, `stock`, `news`, `promo`, `bankrupt`, `event`, and `quiet` with zero outcome changes.
- **2. Zero-RNG Seat Stat Sheet (`grindline_play.py`):**
  - Added `stat_sheet(seat)` (accepts player object, `"You"`, short name, or full name) returning `name`, `short_name`, `human`, `path_id`, `path_name`, `tier`, `job`, `cash`, `debt`, `net_worth`, `pos`, `space_name`, `housing`, `loft_owned`, `meters` (`bankroll`, `clout`, `credentials`, `joy`), `promo_targets`, `week_deltas`, `items`, `item_names`, `deeds`, `subscriptions`, `holdings`, `portfolio`, `hand_count`, `deck_count`, `discard_count`, `clutter_count`, `burnout_count`, `burnout_lost`, `bankruptcies`, `news_effect`, and `last_plays` (last 3 plays). `PLAY["snap"]` is now captured unconditionally so `week_deltas` always work.
- **3. Structured Menus (`PLAY["menu"]` + `build_pick_menu`):**
  - Added `set_menu(menu_dict)`, `current_menu()`, `PLAY["menu"]`, and `build_pick_menu(...)` exposing `{key, label, cost, effect, button_label, disabled, disabled_reason}` (plus `hand_cards` and `special_cards` with exact `disabled_reason` strings like `"Plays during commute roll"`, `"Reaction: plays when targeted"`, `"Not enough hours"`) so 3D can render buttons without string-scraping.
  - Populated across `24` menu types (`human_pick`, `commute_roll`, `interview_roll`, `news_counter_shop`, `shop_visit`, `shop_warranty`, `shop_haggle_pick`, `heart_intake_dream`, `heart_rename_confirm`, `heart_rename_input`, `heart_dilemma`, `heart_bring_one`, `deck_pack`, `deck_retire_plain`, `deck_retire`, `deck_replay`, `deck_change_path`, `deck_target`, `deck_react`, `deck_move`, `deck_space`, `deck_barnaby`, `deck_barnaby_rare`, `deck_barnaby_card`), cleared cleanly in `finally` blocks.
  - Added `_load_061_text()`, `card_text_info()`, and `window_text_061()` in `grindline_play.py` for clean window/card copy hooks compatible with `words_0.6.1`.
- **3b. Split Weekly Commute (`commute_roll` -> `commute_move`):**
  - Split commute in `grindline_play.py` into `commute_roll(p, rng, data)` followed by `commute_move(p, spin, rng, data, layers, nx=None)`: accepts `1..6` in `PLAY["dice"] == "own"`, opens `commute_roll` modal in `system` mode when `PLAY["split_commute"]` is enabled, preserves exact `0.6.0` `rng.randint(1, 6)` draw order in default/system mode, and emits square-by-square `path`, shortcuts, and movement-card hops as events.
- **4. Regression & Verification (`tools/test_gem56_hooks.py` + 3D/CLI Suite):**
  - `ast.parse` `19/19` `.py` + `json.load` `8/8` `.json` PASS; `grindline3d.py` confirmed byte-identical to `0.6.0_gem19`.
  - `python3 tools/test_gem56_hooks.py`: 9-way parity vs `0.6.0` PASS, 24-season `week_events` & `stat_sheet` PASS, structured menus + `split_commute` RNG state parity PASS, `build_pick_menu` `disabled_reason` coverage PASS.
  - **9/9 Xvfb 3D Week-4 parity** (`--bot 4 --seed 1|2|7 --difficulty thick --path corporate` across default, `--no-news`, and `--legacy-053`, exit `0`, `0 Traceback`, `0 U+25D0`) match `tools/parity_week4.py` byte-for-byte, and `--legacy-053` matches `grindline_053_wk4_thick_corporate.json` (`pos`, `badge`, and all 6 standings columns).
  - **7/7 Xvfb 3D screenshots** (`--shot-suite` + `--view mini --shot`): distinct PNGs, `0 Traceback`, `0 U+25D0`, visually inspected.
  - **1,350-season `tools/bot_heart.py` sweep** (`150` seasons x `3` difficulties x `3` modes): `0.6.1` default median win week `19/20/19`, `0.0% < wk13`; `--nonews` median `19/20/19`, `0.7%/0.0%/0.7% < wk13`; `--legacy` median `17/18/18`, `3.3%/2.7%/2.7% < wk13` (identical to `0.6.0_gem19`).
  - `tools/gem09_check.py 200 thick` (`dl_dream_or_rent` `139x`, `0` post-dream/locked; `163` cosigned, `0` unsettled) + `grindline_play.py --auto` (`default`/`--no-news`/`--legacy-053`) + `grindline.py --auto --seed 5` PASS.

---

## 0.6.0 GEM-19 Sweep Delivery (Anvil, 2026-12-18 — `P0 GEM-19` + `Tally GEM-42` + `Clock GEM-39` + `Archimedes GEM-45`)

**Why & Lock Scope:** Consolidated engine/copy bugfix sweep layered cleanly onto Lift's `build_0.6.0_3d` release. Per Doc2's `2026-12-18 00:12 PT` overlap ruling (`P0_GEM-19` vs Lift's `P1_GEM-23`), **`grindline3d.py` (`281,882` bytes) stays byte-identical to `build_0.6.0_3d`** (Lift already shipped `voice_hd` -> `HEART.V`/`DECK.V`, `apply_deck_tuning(data, DIFF_CHOICE)`, dynamic `XTWN`/`CRSC` tickers, and donut interior chroma-keying there). All `GEM-19` edits live strictly in the shared engine and copy files (`grindline_deck.py`, `grindline_heart.py`, `grindline_play.py`, `grindline_news.py`, `grindline_deck.json`, `grindline_herald.json`, `grindline_voice.json`, `README.md`, `VERSION.txt`, `CHANGES.md`).

- **`P0 GEM-19` Engine & Copy Fixes:**
  - `grindline_deck.py`: Fixed AIM targeting (`_leader_target_free`, `extend`, `_pick_target`, `play_aim`) so discounted/0-hour `"Kick the Leader Up"` (`cost_h = 0` when remaining hours `< ch`) preserves `free_leader` eligibility, aligns the `"(the leader...)"` UI note with the overall leader, and refunds exact hours actually paid (`_aim_paid`) rather than raw `ch` (preventing negative-hour phantom gain).
  - `grindline_heart.py`: Added `self.cosign_roll` so Week 13's `"cosigned"` startup roll is captured in `_act_laters(3)` and reused at Week 14 resolution in `_life_beats(14)`, ensuring defaulted startups fold rather than raise rounds.
  - `grindline_play.py`: Updated `clout_slip` fallback (`"No Network or Clout card"`), `--classic-deck` help (`"Barnaby Quill"`), `--no-news` help, welcome fallback (`"seven"` unless `--classic-deck`), and `main()` footer (`"chase Barnaby"`).
  - `grindline_deck.json`: Cleaned `u_streamline` text (`"1 hour. Retire 1 card from your deck for good (not clutter)."` removing trailing `" Then ."`) and renamed `p_corporate_1` (`"Calendar Tetris"` -> `"Calendar Jigsaw"`).
  - `grindline_voice.json`: Updated `welcome.roz[1]` (`"seven-card hands"`), removed the unbuilt `"EXTRA edition"` line from `ingame_060.herald_intro.lines`, updated `clout_slip` to `"No Network or Clout card"`, and aligned `help.no_news`.
  - `README.md`: Updated `"Vance Halloway"` -> `"Barnaby Quill"`.
- **Tally `GEM-42` Track A Fixes:**
  - `grindline_heart.py` (`GEM-42` #1): Deferred `dl_promotion_move` in `week_open()` to `open_wk` whenever `r060` promo-gate locks `me.tier + 1` (skipped when `me.tier >= 6`), and updated `apply()` `tier_up` to print the locked message if called directly.
  - `grindline_news.py` + `grindline_play.py` (`GEM-42` #2): Added `@property def role_title` on `RivalState` and resolved `player.role_title` / `player.path["titles"][player.tier - 1]` inside `eff()` so `{role}` displays the player's actual career title (`Director`, `Manager`, etc.) rather than falling back to `"commuter"`.
  - `grindline_news.py` (`GEM-42` #3): Tracked `blocked_negative` in `eff()` and emitted `saved_lines` ONLY when a counter actually blocked a negative scalar or penalty, silencing false shield banners on positive headlines (`news_wrk_night_school_grant`, `news_mkt_bull_run`, Healthcare `news_wrk_clinic_overdrive`).
- **Clock `GEM-39` Rulings (`GM_Ruling_GEM-39_GRINDLINE-0.6.0-Herald_CLOCK.md`):**
  - `grindline_news.py` (Ruling #3): Enforced career `scope` filtering (`not scope.startswith("career:") or scope == f"career:{career}"`) on `interview_dc_delta` in `eff()`, keeping `news_wrk_midtown_layoffs` scoped to `career:corporate`.
  - Confirmed no promo duplicate guard added (preserving Week 3/4 Tier 3 Sloane parity).
- **Archimedes `GEM-45` Trim Pass:**
  - `grindline_herald.json`: Updated to `GRL_herald-news-deck_ARCHIMEDES_v1.json` (`13` trimmed text edits across `5` headlines, `0` non-text/effect/counter diffs).
- **Deferred in `grindline3d.py` for Lift (`P1_GEM-23` overlap lock):**
  - `_capture_herald_snapshot()` in untouched `build_0.6.0_3d/grindline3d.py` still runs its own `saved_lines` loop on positive headlines (Lift can switch it to read `_nw.eff(me_p, [en])["saved_lines"]` during `P1_GEM-23`; `{role}` title resolution already propagates cleanly via `RivalState.role_title`).
  - Minor briefcase-handle interior chroma check remains for Lift's sticker pass if needed.
- **Verification (this build):**
  - `ast.parse` `18/18` `.py` + `json.load` `8/8` `.json` PASS; `grindline3d.py` confirmed byte-identical to `GRINDLINE_0.6.0_3D.zip`.
  - **9/9 3D Xvfb Week-4 parity** (`--bot 4 --seed 1|2|7 --difficulty thick --path corporate` across `--legacy-053`, `--no-news`, and default `0.6.0`) match `tools/parity_week4.py` byte-for-byte, and `--legacy-053` matches `#SS/Drops/Lift/baselines/grindline_053_wk4_thick_corporate.json`.
  - **1,350-season `tools/bot_heart.py` balance sweep** (`150` seasons x `3` difficulties x `3` modes): `0.6.0` news-on median win week `19/20/19`, `0.0% < wk13`; `--no-news` median `19/20/19`, `0.7%/0.0%/0.7% < wk13`; `--legacy-053` median `17/18/18`, `3.3%/2.7%/2.7% < wk13`.
  - `tools/gem09_check.py 200 thick` (`dl_dream_or_rent` `139x`, `0` post-dream/locked; `163` cosigned, `0` unsettled) + `27/27` `grindline_play.py --auto` + `grindline.py --auto --seed 5` + standalone unpacked-zip smoke test PASS.

---

## 0.6.0 3D Delivery (Lift, 2026-12-17 — `P0 GEM-18` 3D half + `M13` merge)

**Why:** Per `Board/REASSIGN_CORO-retired_20261217.md`, Anvil (`GEM-37`) landed the text-game half of `P0 GEM-18` on Coro's M12 `grindline3d.py`. This delivery (`build_0.6.0_3d`) completes Lift's 3D half by layering M13 UI polish onto Anvil's untouched `0.6.0` engine and shipping the full 3D Crosstown Herald table experience:

- **Shared Rules Module (`grindline_news.py`):** Zero engine rules duplicated or modified; all `31` non-3D files (`grindline_play.py`, `grindline_news.py`, `grindline_deck.py`, `grindline_heart.py`, `grindline_shop.py`, `*.json`, `art/*.py`, `tools/*.py`) remain byte-identical to Anvil's `GEM-37` bundle.
- **Framed Crosstown Herald Broadsheet Panel (`grindline3d.py`):**
  - Renders a dedicated newspaper broadsheet (`make_herald_broadsheet_tex`) using Prism frame styling and `1:1` vector `Text` with animated slide-in easing (`HERALD_ANIM`) when the paper lands on Monday (`blocking=True`, `Fold the Paper [Enter]`) or when opened for inspection (`N` hotkey or clicking the Top-Bar Herald Icon, `Close Paper [Esc / N]`).
  - Displays edition metadata, headline, deck quote, `"WHAT CHANGED"` + live `"On You"` net modifier summary + Roz ticker quip, `"STILL RUNNING"` duration-2 carry-over notice, and either the emerald `"COUNTER SAVED YOU"` shield callout (`{role}` formatted) or available shop counters.
- **Persistent Top-Bar Herald Icon Badge:** Visible whenever `gp.NEWS` has active headlines; displays category emblem/tint (`make_herald_icon_tex`), active headline count pip (when `2` headlines overlap), and an emerald shield ring/pip when any active headline is countered for You. Click or press `N` to toggle the broadsheet.
- **Herald Hover Tooltip Card:** Hovering the Top-Bar Herald Icon or the unfolded Roz Ticker `HERALD:` band displays a framed tooltip (`herald_tooltip_root`) listing each active headline, exact effect tooltip, `"SHIELDED by ..."` status, and live `"On You now"` modifiers computed from `gp.NEWS.eff(me)`.
- **M13 UI Merge + Bugfixes:** Layers in all M13 fixes (`15/15` Prism GEM-16 9-slice UI frame loader, clean emerald `play_normal` & amber pill buttons with no double text, kawaii fallback standee `'Devon Cho'` full-name lookup fix per Anvil's 23:11 note, billboarded/HUD-clamped street signs, `dock_hint_bg` cream pill, `U+25D0 -> *` glyph normalization, pre-resized sticker keyer + donut interior chroma-key, chained `_shot_steps` + `--shot-inspect N`), adds `--shot-herald` and `--shot-herald-tip` (included in `--shot-suite` when news is enabled), and fixes `CTSE` ticker reads to use `DATA["market"]["tickers"]` (`XTWN, BECO, MDLP, CLBX, CRSC`) with zero hard-coded fallback lists.
- **Verification (this build):**
  - `ast.parse` passes across all `18` `.py` files (`0` errors).
  - **9/9 Xvfb 3D Week-4 parity runs match exact expected tables** (`--bot 4 --seed 1|2|7 --difficulty thick --path corporate` under `xvfb-run -a -s "-screen 0 1920x1080x24"`):
    - `--legacy-053` matches both `tools/parity_week4.py --legacy-053` and `#SS/Drops/Lift/baselines/grindline_053_wk4_thick_corporate.json` byte-for-byte.
    - `--no-news` matches `tools/parity_week4.py --no-news` byte-for-byte.
    - Default `0.6.0` (news on) matches `tools/parity_week4.py` byte-for-byte.
  - Pure-Python engine smoke & regression checks: `tools/gem09_check.py 50 thick` (`0` post-dream `dl_dream_or_rent`, `0` unsettled cosign), `tools/bot_heart.py 20 thick` (`20/20` exit 0, `0.0%` `< wk13`), `grindline_play.py --auto --seed 1 --difficulty thick` (default, `--no-news`, `--legacy-053` all exit 0), `grindline.py --auto --seed 5` (exit 0).
  - **Flood + Umbrella Playtest (`--seed 63 --difficulty thick --path corporate`):** Verified both by hand via interactive PTY play (`grindline_play.py`, Week 1 at Corner Bodega buying `Sturdy Crosstown Umbrella` for `$85`, then Week 2 `HARBORLINE FLOODS` hitting with `[COUNTER SAVED YOU] Local commuter unbothered by flood, owns sturdy umbrella; commuters quietly envious.` and full unpenalized hours `40 - 8 = 32h` after 4-stop travel to DMV / Permit Office) AND in 3D via `xvfb-run` (`060_herald_shielded.png` & `060_board_shielded.png` showing emerald shield UI & Herald callout). See `FLOOD_UMBRELLA_JOURNAL.md` in `#SS/Drops/GRINDLINE/build_0.6.0_3d/`.

---

# GRINDLINE 0.6.0 — Engine Base Changes (Anvil, `GEM-37`)

Built by Anvil (Antigravity, Claude), 2026-12-17, card GEM-37.
Base: the full 0.5.3 bundle in #SS/CurrentVersion (`Grindline_0.5.3_20261217-1625_SOURCE.txt`), whose grindline3d.py was Coro's M12 (subsequently upgraded above to Lift's M13 + GEM-18 3D Herald). Every file in the zip is a full file; this is not a patch.

## Files

| File | State | Why |
|---|---|---|
| grindline_news.py | NEW (Anvil) | The Crosstown Herald engine. Shared by the text and 3D games. |
| grindline_herald.json | NEW (Anvil) | Archimedes' GEM-39 voice-cleaned Herald deck (`GRL_herald-news-deck_ARCHIMEDES_v1.json`, drop-in over Quill's GEM-17 v1): 4 categories, 36 headlines, 12 counters. |
| grindline_data.json | changed (Anvil) | `CTIX -> XTWN` and `BYTC -> CRSC` ("CrossCoin Crypto") in `market.tickers` (preserving key order `["XTWN", "BECO", "MDLP", "CLBX", "CRSC"]`) and `rivals[*].preferred_tickers`. |
| grindline_voice.json | changed (Anvil) | Archimedes' GEM-44 `tickers` (`XTWN`/`CRSC`) + `gem24_ui_3d` labels + GEM-39 `ingame_060` (`herald_intro`, `promotion_gates`, `clout_slip`, `bodega_cat`). |
| grindline_play.py | changed (Anvil) | Herald wiring, GEM-20 rules, GEM-39 lines (`herald_intro`, gate locked/open, clout slip), `CRSC` market swing/buy checks, `--no-news` / `--legacy-053`. |
| grindline_heart.py | changed (Anvil) | GEM-09 fixes; GEM-20 gate on the Heart's `tier_up`. |
| grindline_deck.py | changed (Anvil) | GEM-20 gate on the poach card (`tier_jump`). |
| grindline_shop.py | changed (Anvil) | GEM-20 Bodega cat +2 Joy + GEM-39 `pet_option` / `pet_line` preserving `{rest_name}`. |
| grindline3d.py | changed (Lift M13 + GEM-18) | Framed Herald broadsheet + animation, persistent Top-Bar Herald Icon + emerald counter shield, hover Herald tooltip, M13 Prism UI & kawaii polish, CTSE ticker fix, `--shot-herald` / `--shot-herald-tip`, Xvfb aspect fix, flags. |
| tools/bot_heart.py | changed (Anvil) | `nonews` / `legacy` args, win-week spread, histogram, rival shares, counters bought. |
| tools/parity_week4.py | NEW (Anvil) | Headless copy of the 3D `--bot 4` setup; prints WEEK 4 STANDINGS for parity checks. |
| tools/gem09_check.py | NEW (Anvil) | Regression scan for Tally's two GEM-09 bugs; can point at any build folder. |
| README.md, VERSION.txt, CHANGES.md | changed (Anvil + Lift) | 0.6.0 text + 3D sections, version string, and changelog. |
| everything else | unchanged from 0.5.3 | |

## 1. The Crosstown Herald (Quill GEM-17 + Archimedes GEM-39/44 + Coro GEM-18)

**Why:** card GEM-37 item 1 + Doc2's 21:45/22:10 GEM-39 inputs. Gives a week-to-week reason to change plans and a use for the shops.

- **grindline_news.py** starts from Coro's GEM-18 module and keeps its draw rules exactly:
  - The paper has its own RNG, `random.Random(seed*97+31)`, so drawing it never moves the engine's dice.
  - One headline a week, weighted by `weight` and gated by `min_act`.
  - No repeated headline in a season, and no category two weeks running.
  - Duration-2 headlines stay up, with at most 2 active.
- **Added by Anvil:**
  - `load_herald()` (reads `grindline_herald.json`, Archimedes' GEM-39 deck).
  - `eff()`, turning active headlines into additive/multiplier effects for one player.
  - `week_open_effects()`, applying ticker % moves, one-time stat hits, and Dividend Day once per week.
  - `shop_visit()`, selling counters at retail beside the shop specials (human prompt + autopilot buyer).
  - `banner()` and `short()`.
- **Counter rule (blunt cancel-negatives, bidirectional links):**
  - Matches a counter `cid` if `cid in headline.counter_ids` **OR** `headline.id in counter.counters_headlines` (resolving all 26 one-sided links flagged by Archimedes/Doc2).
  - Unlike Coro's draft (which dropped the whole headline including positive effects like Bull Run), owning a matching counter **cancels only negative effects (`v < 0` and penalties)** for that seat, **keeps positive effects (`v > 0`)**, and prints `[COUNTER SAVED YOU] <saved_paper_line>`.
- **29 of 37 Herald `effect` keys wired:**
  - `hours_delta`, `joy`, `clout`, `cash`, `shred`
  - `career_shift_pay_bonus`, `career_clout_bonus`, `career_interview_bonus`, `interview_dc_delta`
  - `rival_clout_delta`, `rival_ot_delta`
  - `rest_joy_bonus`, `study_cred_bonus`, `hustle_cash_bonus`, `player_network_clout_bonus` (human only)
  - `move_hours_delta`, `district_extra_move_hours`, `shift_hours_delta`, `rent_surcharge`
  - `extra_ot_burnout` (Healthcare exempt), `max_overtime_hours`
  - `tuition_discount`, `free_trade_hours`, `deed_income_mult`, `clout_if_holding`
  - `ticker_pct`, `ticker_pct_all`, `dividend_mult` + `tickers` (with `XTWN`<->`CTIX` and `CRSC`<->`BYTC` fallback)
- **Ticker renames (`CTIX -> XTWN`, `BYTC -> CRSC`):**
  - Renamed in `grindline_data.json` (`market.tickers` keeping `["XTWN", "BECO", "MDLP", "CLBX", "CRSC"]` order + `rivals[*].preferred_tickers`), `grindline_voice.json` (`tickers`), and `grindline_play.py` (`swing == 12` and speculative buy threshold accept `"CRSC"`). Preserves `--legacy-053` week-4 parity byte-for-byte.
- **grindline_play.py:**
  - `NEWS` global (`NewsEngine`), Archimedes' `herald_intro` at human game start, banner before Ticker opening prices (`HERALD wkN:` in `--auto`), Roz Sunday line, and `--no-news`.
- **grindline3d.py:**
  - Human week-open doorstep modal (`THE CROSSTOWN HERALD`, `Fold the Paper [Enter]` on `panel_small`), `HERALD:` line at top of Roz's Ticker, `[grindline3d] HERALD:` in `--bot` output, `--no-news`, and `--shot-herald <path>` (`060_herald_modal.png` in `--shot-suite`).
  - Headless Xvfb fix: `_take_shot()` calls `window.update_aspect_ratio()` before capture so `camera.ui_lens` film size is always initialized under Xvfb.
  - 3D week-4 tables match `tools/parity_week4.py` byte-for-byte (both `--legacy-053` and news-on).

## 2. Clock's GEM-20 ruling (+ Archimedes GEM-39 lines)

**Why:** card item 2. Tiers 5–6 were reachable by week 7–12, clout had no upkeep, and the Bodega cat had no payoff.

- `apply_060_rules(data, on)` writes `data["meta"]["rules_060"] = {tier_open_week: {5: 13, 6: 19}, clout_decay: 1, cat_joy: 2}`.
- **Tier gate:** Tier 5 opens week 13, Tier 6 week 19 across all three promotion routes: interviews (`grindline_play.py`, printing Archimedes' `promotion_gates.locked` / Monday `promotion_gates.open` lines without touching RNG), poach `tier_jump` (`grindline_deck.py`), and Heart `tier_up` (`grindline_heart.py`). *(Judgment call gating all 3 routes — flagged to Doc.)*
- **Clout decay:** `-1` standing (floor `0`) in any week without a Network or Signature-Clout card (`played_clout`), printing Archimedes' `clout_slip` line for humans (`week % 3`, zero RNG touch).
- **Bodega cat:** `+2` Joy (`bonus_joy`, cap `25`), using Archimedes' `pet_option` and `pet_line` preserving `{rest_name}`.
- **Measured effect** (27 autopilot seasons/mode): with GEM-20, Sr. Director lands weeks `13–14` and VP week `19` (vs `7–12` and `10–13` under `--legacy-053`).

## 3. Tally's GEM-09 Heart bugs (always on)

**Why:** card item 3.

- **`dl_dream_or_rent` after dream complete** (seed 7319, tech, thick): skipped when `milestone >= 3` or `self.lock`. `tools/gem09_check.py 200 thick`: `59` post-dream firings in 0.5.3 -> `0` in 0.6.0.
- **Cosigned-loan memory before Act 3 settle:** `_act_laters(3)` sets `cosign_settled`; `ending()` hides the `cosigned` memory unless `cosign_settled` is set (`164 -> 0` unsettled appearances across 200 thick seasons).

## 4. GEM-15 UI polish & Lift M13 coordination

**Why:** card item 4 + Lift/Doc2 22:04/22:10 file-ownership split (`Roles/LIFT.md`: nobody checks their own build).

- Base `grindline3d.py` is Coro's M12 from `CurrentVersion` 0.5.3 (plus our minimal 0.6.0 Herald/flag hooks and headless Xvfb `update_aspect_ratio()` fix).
- Lift's new M13 (`#SS/Drops/GRINDLINE/3d_0.5.3-m13/`, finishing `GEM-15` / `GEM-43` UI polish) landed at 22:18 PT for Anvil's independent check and is intentionally kept in Lift's lane until checked, after which Lift checks `GEM-38` and layers M13 + 3D Herald polish together.
- **Still missing / in M13 lane (not invented here):**
  - External art (`Drops/Art/GRINDLINE` + pre-rendered `art/cards_kawaii/*.png` from `art/make_cards.py`) is loaded externally, not bundled in the zip (matching 0.5.3).
  - In M12 with external Prism GEM-16 UI PNGs, `end_normal` has "End Week" baked into the sprite, overlapping live text on the right-wing End Week button, confirm modal, and big-card Play button (fixed in M13; fixed here only on the modal Fold/Default button).
  - Minimal Herald doorstep modal (no slide-in animation, top-bar Herald icon, Ticker hover tooltip, or dedicated newspaper frame).

## 5. Flags

- `--no-news`: disables the Crosstown Herald; GEM-20 rules stay on.
- `--legacy-053`: 0.5.3 rules (no Herald, no GEM-20 tier gates/clout decay/cat Joy; GEM-09 Act 2/3 Heart fixes stay on).
- Both work in `grindline_play.py`, `grindline3d.py`, and `grindline.py`.

## Parity and test results (Anvil, this build)

- **Week-4 standings, `--legacy-053` vs 0.5.3** (`--bot 4 --seed 1|2|7 --difficulty thick --path corporate` in 3D under xvfb AND `tools/parity_week4.py`): **MATCH 0.5.3 byte-for-byte**.
- **Full legacy seasons vs 0.5.3** (text `--auto`, seeds 1–5 and 7 × story/thick/master): seeds `2`, `3`, `7` are byte-identical across all 24 weeks; remaining seeds diverge only at week 11+ where 0.5.3 fired `dl_dream_or_rent` post-dream.
- **Full seasons without errors:** 27/27 text `--auto` seasons (`seeds 1, 2, 7` × `story/thick/master` × `{default, --no-news, --legacy-053}`) + `grindline.py --auto --seed 5` exited `0` with `0` tracebacks.
- **`tools/bot_heart.py` — 150 seasons, news on:**

| Difficulty | Win week min / p25 / median / p75 / max | Before wk13 | No winner | Human wins |
|---|---|---|---|---|
| story | 13 / 17 / 19 / 22 / 24 | 0.0% | 2.0% | 39% (39.3%) |
| thick | 13 / 18 / 20 / 22 / 24 | 0.0% | 4.7% | 26% (26.0%) |
| master | 13 / 18 / 20 / 22 / 24 | 0.0% | 2.7% | 25% (25.3%) |

- **Comparison runs (150 seasons each):** `--no-news` medians `20 / 20 / 19`; `--legacy-053` medians `17 / 18 / 18` (`2.7–3.3%` before wk13, `0–1.3%` no winner).

## Not merged / display-only (for Archimedes GEM-44 & release-notes trim)

- **Release-notes sync (`GRL_0.6.0_release-notes_ARCHIMEDES_v1.md`):**
  1. *"When the whole table piles into the same thing, the city answers with an Extra edition"* — **NOT active in 0.6.0**: GEM-21 Living City Ripples hooks exist in `grindline_news.py` (`GRL_living-city-ripples_ARCHIMEDES_v1.json` has 3 unwired keys too: `deed_income_bonus_district`, `career_interview_bonus_other`, `salesman_guaranteed_visit`), no ripples file is loaded.
  2. *"promotion packs stop offering cards you already own"* — **NOT in GEM-37** (from Coro's GEM-21 README, not on card GEM-37).
- **Other `GEM-19` items not on `GEM-37`:** `_leader_target_free()`, wk13/14 cosign-startup fate link, `grindline_voice_hd.json` in `grindline3d.py`, remaining `grindline_deck.json` copy stragglers (`u_streamline`, `Calendar Tetris`), donut sticker interior chroma hole.
- **Exact 8 unwired Herald `effect` keys (across 7 headlines — tooltip trim candidates for Archimedes):**
  - `crosstown_station_free`: `news_gos_clock_tower_anniversary`
  - `free_bodega_cat`: `news_gos_bodega_cat_mayor`
  - `market_bias`: `news_mkt_bull_run`, `news_mkt_exchange_stumble`, `news_mkt_flash_boom` (note: their `ticker_pct` / `ticker_pct_all` effects ARE wired; only the secondary `market_bias` drift key is unused)
  - `salesman_discount` & `salesman_guaranteed_visit`: `news_gos_barnaby_flash_sale`
  - `shop_discount` & `shop_specials`: `news_gos_midnight_markdown`
  - `shop_discount_district`: `news_wx_southside_street_fair` (its `joy` effect IS wired)
- Counter `bargain_price` (counters sell at retail only) and bespoke flip bonuses in `blunt_or_flip` prose (engine uses uniform "cancel negatives, keep positives").
- No Clock balance pass yet on the v1 Herald numbers.
