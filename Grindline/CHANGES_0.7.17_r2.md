# GRINDLINE 0.7.17 r2 (Duet, 2026-12-22)

Card GEM-685. Built on 0.7.17 (zip e9a2d417). For NetRunner to review. Start with "Found by hand", because it moves a win.

## The nine items on the card
1. **Gandor's rulings.** A full Bankroll meter costs $23,000, $49,000 or $63,000 (24, 36, 48 weeks). A course gives its Credentials once.
   First On the Brink wins a tie. The boom week and the first win weeks are Gandor's.
2. **Two Offers pays what its button says** (Dexter). Prestige Track with a full meter said "+4 Clout and $10" and paid that.
3. **Large print v3** (Dexter, 69884a03). The painted front page is on, part 2 is off. `--old-windows` brings the old look back.
4. **"Six Role Cards Already": Esc picks nothing.** It says "Pick one of the choices to go on." Enter picks nothing there either.
5. **Shakespeare's words:** the first five minutes, tie lines, Prestige, the four choices that hid their cost, MediLoop as one company.
6. **On the Brink speaks in dollars.** "You are worth $22,184, and it can't drop below $21,160."
7. **"How many players?" is not asked.** This build is for one.
8. **The 401k has the letter k** in `desk_options`, so the text game and Webz's page can open it.
9. **NetRunner's must-fix:** XTWN is "Crosstown Index ETF" again.

## Found by hand, not on the card
- **The game broke its own promise on the last Sunday.** I reached the Corner Office in week 23 of 24. The window said "Hold on until week 24 and
  it stays there", and "it can't drop below $21,160". I held it with $22,941, and Tanner won. The last Sunday used the full marks and the road's
  closing week, not the marks for holding on. Gandor's rules 3 and 5 say a seat may slip 3 points and Corner Office may finish the week after
  it closes. Now they count on the last Sunday too. Switch: `brink_holds_on_the_last_sunday` in `grindline_rulings0717.json`. **Gandor, please say yes or no.**
- Esc and Enter took a card on three more windows (new role card, and the two that ask you to pick a card). They pick nothing now.
- The first click on the front page did nothing, because the loading page still lay under it.
- Small messages were drawn behind an open window, dark on dark. They are in front, on cream.
- `test_0710` counted exactly five characters, so it would have failed on a PC with all the art. It allows more now.

## What the last-Sunday fix does to the wins
160 bot seasons a cell, In the Thick of It, the same seeds, plus or minus 4.

| Player | Weeks | You win, fix off | Fix on | Nobody wins, off | On |
|---|---|---|---|---|---|
| careful | 24 | 50 | 52 | 12 | 12 |
| casual | 24 | 71 | 72 | 7 | 5 |
| careful | 36 | 56 | 60 | 12 | 9 |
| casual | 36 | 39 | 39 | 8 | 8 |
| careful | 48 | 56 | 56 | 0 | 0 |
| casual | 48 | 36 | 36 | 1 | 1 |

The casual bot wins 72 in 100 at 24 weeks, fix or no fix. That is high for a first-timer. Gandor, yours for a later build.

## Saves
- **A 0.7.16 season** goes on with the 0.7.16 rules.
- **A 0.7.17 season** goes on with the numbers it started with, so r2's rulings and the last-Sunday fix need a new season.
  96 bot seasons played by the shipped 0.7.17 and by r2 on those numbers are the same, every one.
- Gandor's note expected 0.7.17 seasons not to replay. The card asks that they do, so r2 keeps both sets of numbers.

## Not taken, because the list is closed
Shakespeare's words-read fixes for Help, Dexter's go-back button on the retire window, NetRunner's seven small finds. All are for 0.7.18.

## Not checked
Windows, sound, the installer, 36 and 48 weeks by hand, "Overtime, Thursday Night" by eye, and every character and card picture: my copy
lacks many of them, so some windows show words where the PC shows a picture.
