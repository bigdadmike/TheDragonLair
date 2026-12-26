# GRINDLINE 0.7.18 (Duet, 2026-12-22)

Card GEM-689 v2, with everything added to it up to 10:53 PT. Built on 0.7.17 r2 (zip e5546680). For NetRunner to review.

## The nine items on the card
1. **Large print v4.1** (Dexter, 28e4db74). Selling says what you really get. You can go back from "Make Room for a Card".
2. **Gandor's numbers, counted together.** A full Bankroll costs $23,500, $52,000 or $67,000 (24, 36, 48 weeks).
3. **Auto-Invest:** $25, $50, $100, $250, $500 or $1,000 a week, and "Turn it off". Once a season, with over $5,000 lying still, Sunday says so.
4. **Finish My Season.** When somebody wins, the last page asks: Finish My Season, or End the Year Here. Nobody aims at you after that. If you get
   there too, a window says so, and the last page prints a second time. "End the Year Here" is in the Menu, and it asks first.
5. **Six O'Clock,** the main story v1.2, and six side stories v1.1 (Shakespeare). Weeks for 24, 36 and 48.
6. **NetRunner's seven finds:** name tags on a shared square, the Market button's second line, "$-192", Enter on the green choice while you make a
   character, "Clout is full at 40 until your next promotion", names used twice, two dreams.
7. **Words and data.** "Boxes for Mom" is the promise's new name. The old 40-hour week is out of the data files; only the rules of 0.5.3 and 0.6.1
   still use it. The five lots with two ids are the same lots; the second id is only in two example files that tests read.
8. **A promotion is a big moment:** the picture of the job, your title, Shakespeare's line, the new pay beside the old, the card, the roll.
9. **Living Crosstown: cut,** as the card allows. It was last on the list.

## Added after the card
- **Half the rent** (Dexter, b5786b40; Gandor: yes). With a partner you need your half in hand, not all of it.
- **Dexter's finds 1, 2 and 4 from r2:** the two sums on the last page, "Needs 15 Credentials" on The Poach, small words.
- **The first pages in large print:** Season Length, Expansions, Your Name, Who You Are.
- **A class pays what its card prints** (Oracle, NetRunner). Library Study Group, Office Hours, Audit the Lecture, Saturday Skill Clinic, and Online
  Module at 1 AM, which now takes its 3 Joy.
- **Ask for the Raise and Recruiter Calls You** no longer give 6 Clout that nobody was told of (NetRunner).
- **A promotion from a card raises your pay the same week** (Oracle).
- **One Joy ceiling.** Events and travellers stop at it, and what does not fit is paid out at $10 a point, as the cards do. Santa's Clout too.
- **Seven windows where Enter chose for you** now ask (Dexter, b52160dd). Esc as well. Haggle Success is one of them.

The rule changes sit in `grindline_rulings0717.json`: `class_pays` (classes and the two Clout cards), `raise_now`, `one_joy_ceiling`.

## Found by hand, not on the card
- **The favor window hid its price.** It said "Split the bill" and not that it was 1 hour and $45. It lists what you give, what you get and what
  the rival gets.
- **The Poach said "Needs 2 hours"** with 28 hours left. It says "Needs 15 Credentials" now.
- The hint "Pick one of the choices to go on" was gone in under a second at the Instant speed. It stays 3 seconds.
- The district's sign lay over the message about your walk. It waits its turn.
- "Deck" and "Disc" lay on the eighth card between two plays.
- "+1 hours", "1 squares", "$1000 a week".

## For Gandor and Oracle
- **Projects: three a season, not two.** One story choice needs three districts, and with two nobody could reach it. Yes or no?
- **Bots, 160 seasons a cell, In the Thick of It, plus or minus 4.**

| Player | Weeks | You win, r2 | 0.7.18 | Nobody wins |
|---|---|---|---|---|
| careful | 24 | 52 | 54 | 11 |
| casual | 24 | 72 | 68 | 4 |
| careful | 36 | 60 | 62 | 4 |
| casual | 36 | 39 | 26 | 11 |
| careful | 48 | 56 | 56 | 1 |
| casual | 48 | 36 | 28 | 1 |

- No cell has more than 20 seasons in 100 without a winner. "No road under 9" does not hold for the bots: Market Singularity is 0 to 3 in 100 of
  their wins, and Polymath 2 to 6 for the careful bot at 24 and 36 weeks.
- **The story's roads,** 36 weeks, 100 a cell: careful wins 48 to 65, casual 25 to 43, best when you sign and keep the hours. Those who lost had 2 to
  3 weeks left to play on, and 71 to 90 in 100 of them got there too.

## Saves
Seasons from 0.7.16, 0.7.17 and r2 go on with the rules they started with. 48 bot seasons under r2's rules came out the same in the shipped r2 and
in this build. The story and Finish My Season need a new season.

## Cards
`tools/cards_pay_0718.py` holds every play against the card's own numbers. 54,096 plays of 305 cards: none is wrong now. It does not look at cards
drawn, peeks, rent, or movement.

## Words of mine, for Shakespeare to replace
The idle cash line ("Your money is lying still. Auto-Invest is at the Exchange, in the Market."), "Clout is full at 40 until your next promotion", and
"before keepsakes" on the tie line.

## Pictures that are missing
Two More Hours, Your Face on the Bus, Whose Hour It Was and Initials have no painting that fits, so they show words. The old name may still be painted
on the card for "Boxes for Mom".

## Not checked
Windows, sound, the installer, and 48 weeks by hand. Finish My Season was seen in the window in a 24-week season whose win I forced, not after a
win that came by itself; the bots took it in 1,000 story seasons. Of the seven windows where Enter asks, I pressed Enter on two (Two Offers, a favor) and Esc
on one. The other five rest on Dexter's test. My copy lacks many character and card paintings, so some windows show words where the PC shows a picture.
