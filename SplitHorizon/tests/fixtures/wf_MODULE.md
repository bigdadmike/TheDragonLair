# THE WONDER FLOOR - MODULE.md (Doc / Dr. FeelsGood)

Status: all eight chapters written 2026-11-23 (fun push): 58 scenes, 6 encounters, 5 endings and a hidden sixth scene. Gandor's feel pass: YES (14:48), Last Caller rewritten to his ruling. Prefix `wf`.
Checked by script only (targets, flags, encounters, line length, ASCII, no exclamation marks). Not through a loader: J1 is not built.
Entry (Gandor's ruling 2026-11-23: modules are free inside an act and gated by faction rank): `act >= 2` and Known with the Commons -
the stub comes out of a dead runner's locker, and the Floor is where the Commons' runners go. Gandor: say if it should be Aurelian instead.
Format per MODULE-CONTRACT.md (Netrunner, 2026-10-20) and STYLE-GUIDE.md (Shakespeare, 2026-11-23). Fiction only.
Companion lines are written `SYSOP>` as the contract gives it. K3 is ruled (2026-11-23): the loader shows them as `sYn3rgy>`; the words stay.
Canon kept: Marrow is she and pays cash at the noodle stand; the 1994 caller is POSTMASTER's thread (Coder B) and is not named here -
the Floor's lobby is SYSOP's old door game, which is a different thing from who called.
Counters: `wf-nights` (Floor nights played), `wf-thin` (what you have noticed), `wf-crowd` (how the crowd rates you).

[[NPC Mr. Marzipan | The host. A ringmaster's patter, never raises his voice, never stops smiling in text. "Everybody wins. I checked." | aurelian]]
[[NPC Odile Trench | Floor regular, 61 nights. Was good once. Counts things so she does not have to think. "Fifty-nine. Sixty. Do not talk to me at sixty." | commons]]
[[NPC Long-Stay Desk | Corvid's berth daemon. Forty years of receipts. Loves a form. "There is a form." | corvid]]
[[NPC The Usher | The Floor's door daemon. Polite. Reads you your seat number and your pulse. | none]]
[[ICE wf-confetti | Confetti | Sentry | phantom | 1 | Looks like decoration. Every tick you ignore it, there is one more of it. Three of them count as an alarm.]]
[[SHOP wf-kiosk | The Kiosk | items: "Encore" 0 "replay your last successful breaker once per run - prize only" , "Floor wristband" 0 "story item" ]]

## Chapter 1 - The Ticket Stub

### wf-c1-s01  Locker 114
Trigger: start
Text:
- The capsule hotel on the Shelf clears a dead runner's locker at 05:00.
- The fan in the corridor catches on the third try.
- Inside: a deck with the fuses pulled, 2 noodle vouchers, and half a ticket. Gold foil.
- The tear goes through a word: WON-.
- MARROW> That is a Floor stub. People pay for those. I know a man. I know several.
- SYSOP> The foil is printed with a login. 2400 baud framing. I have not seen that since I was young.
Choices:
1. Sell it to Marrow's man. -> wf-c1-s02   Effects: credits +400, flag wf-ticket-sold, companion "MARROW> Smart. Dull, but smart."
2. Keep it. -> wf-c1-s03   Effects: flag wf-ticket-kept
3. Hold the foil up to the deck's reader. -> wf-c1-s03   Effects: flag wf-ticket-kept, flag wf-sysop-shown, companion "SYSOP> Oh. Oh, that is mine."

### wf-c1-s02  The other half
Text:
- 2 days later the buyer is in the feed. Not dead. Signed up. His handle has a little gold mark next to it now.
- Marrow slides an envelope across the noodle stand. It is the stub. He mailed it back with a note: "Not transferable.
- Sorry. It asked for the last holder."
- MARROW> I am keeping the 400. Call it a finder's fee for finding out.
Choices:
1. Take the stub. -> wf-c1-s03   Effects: flag wf-ticket-kept, unflag wf-ticket-sold

### wf-c1-s03  Hold the line
Text:
- The login on the foil answers on the first ring. Rain on the capsule roof. A cursor, then a banner in 16 colours.
- THE WONDER FLOOR. EVERY NIGHT. EVERYBODY WINS. Press any key to be seated.
- THE USHER> Good evening. You hold a half. The other half is held for you at the door. Seat 114.
- SYSOP> That menu. Three choices and a hidden fourth. I wrote the hidden fourth. I do not remember writing the rest.
Choices:
1. Ask the Usher where the Floor is. -> wf-c1-s04   Effects: companion "THE USHER> Hold 9, the Corvid long-stay berth. The ship does not sail. Please do not mention that to the ship."
2. Ask SYSOP what the fourth choice did. -> wf-c1-s04   Effects: flag wf-asked-fourth, companion "SYSOP> It let you leave. Sysops used to think that was a feature."

### wf-c1-s04  Qualifier notice
Text:
- A new line on the board, in gold: FLOOR QUALIFIER - HOLD 9 - TONIGHT. No client. No payout listed.
- No insurance clause.
- No insurance clause. You read it twice. Brightwater bills for everything.
[[ENCOUNTER id: wf-e01 | kind: run | tier: 1 | ICE: Barrier brute, Sentry logic, Confetti | objective: reach the seat node and sit down | fail: flag wf-qual-failed | reward: xp 40, flag wf-seated, counter wf-nights +1 | note: the qualifier. 5 nodes in a row like a theatre aisle. Confetti is on node 2 and 4 - ignore it and it multiplies. jackless.]]

## Chapter 2 - Qualifier

### wf-c2-s01  Seat 114
Trigger: encounter-done:wf-e01
Text:
- The seat node opens into a hold the size of a cathedral. 300 runners in rows.
- A tide pump somewhere under the deck plates, keeping time.
- MR. MARZIPAN> Friends. Neighbours. Insomniacs.
- MR. MARZIPAN> Three rounds tonight, and the rule is the rule: nobody is billed on my Floor.
- MR. MARZIPAN> Flatline here and you wake up here. I checked.
- The crowd counts along with the last two words. They have heard it before.
- SYSOP> He is not lying about the billing. I looked. There is a policy on this hold. It has one line and no premium.
Choices:
1. Play the round. -> wf-c2-s02
2. Watch one first. -> wf-c2-s02   Effects: counter wf-thin +1, companion "SYSOP> Row 6. The one counting on her fingers. She has not blinked in a while."

### wf-c2-s01f  Not seated
Trigger: encounter-failed:wf-e01
Text:
- The aisle fills with gold paper and the Usher walks you out. Politely. It thanks you for your pulse.
- THE USHER> The qualifier runs every night. So does everything.
Choices:
1. Try again tomorrow. Effects: unflag wf-qual-failed, clock wf-retry 1
[[ENCOUNTER reuse: wf-e01 | tier +0]]

### wf-c2-s02  Round one
Text:
- A Floor round is a run with an audience. The host is small and bright and somebody painted the ICE.
[[ENCOUNTER id: wf-e02 | kind: run | tier: 1 | ICE: Sentry logic, Barrier phantom, Confetti, Confetti | objective: copy the round token | fail: counter wf-crowd -1 | reward: credits 0, xp 50, counter wf-crowd +1, counter wf-nights +1 | note: no payout on purpose. The reward line on screen reads APPLAUSE. jackless.]]

### wf-c2-s03  Applause
Trigger: encounter-done:wf-e02
Text:
- No credits. The counter where the payout goes says APPLAUSE and a number. The number is 212.
- ODILE TRENCH> Sixty-one nights. Do you know what I have won. Go on. Guess. No. Lower.
- She shows you her wristband. It has a gold mark for every night.
- There is no room for more and they have started a second row.
Choices:
1. Ask her why she stays. -> wf-c2-s04   Effects: counter wf-thin +1, companion "ODILE TRENCH> Out there a flatline is 3,000 and a lecture. In here it is a round of applause. You do the sum."
2. Ask her what the prize is. -> wf-c2-s04   Effects: companion "ODILE TRENCH> A ticket that never bills. One a season. I have seen it won twice. I have not seen either winner since."
3. Leave her counting. -> wf-c2-s04   Effects: counter wf-crowd +1

### wf-c2-s04  The rule
Text:
- You jack out at 04:10. Your cover has not moved. Your heat has not moved. The deck is warm and the rain has stopped.
- SYSOP> Nothing was billed. Nothing was logged at Brightwater at all.
- SYSOP> I would call that generous if I did not keep logs for a living.
- SYSOP> Somebody is paying for 300 runners a night to lose nothing. I would like to know what they are buying.
Choices:
1. Go back tomorrow. Effects: flag wf-regular, clock wf-week 7
2. Sleep on it. Effects: flag wf-regular, clock wf-week 7, heat -1

## Chapter 3 - Everybody Wins

### wf-c3-s01  A week of nights
Trigger: clock:wf-week:expired and flag:wf-regular
Text:
- 7 days. The Floor is on the board every night now, above the paying work. Gold text does not scroll off.
- The same faces in the same rows. You notice it the way you notice a fan that has stopped: the wristbands are looser.
- Nobody is ever eliminated. The bracket on the wall has 300 names and every one of them is still in.
- SYSOP> I ran the attendance against the feed. 41 handles on that wall have not taken a paid job in a month.
- SYSOP> They are still up. They are just not anywhere else.
Choices:
1. Find out who pays for the hold. -> wf-c3-s02   Effects: flag wf-investigate, counter wf-thin +1
2. Play on. The ticket is real. -> wf-c3-s03   Effects: flag wf-play-on, counter wf-crowd +1
3. Find somebody on the wall you know. -> wf-c3-s04   Effects: flag wf-looking

### wf-c3-s02  The berth fee
Text:
- Hold 9's berth fee is paid monthly, in advance, through Corvid's long-stay desk.
- The desk daemon is bored and proud of its filing. It has 40 years of berth receipts and nobody to show them to.
- LONG-STAY DESK> State your business. Use the form. There is a form.
Choices:
1. Admire the filing. Ask to see how it is indexed. -> wf-c3-s02a   Effects: flag wf-payer-known, xp 40
2. Say you are an auditor. -> wf-c3-s02a   Effects: flag wf-payer-known, flag wf-auditor-lie, xp 40, heat +1
3. Tell it what happens to desks that do not co-operate. -> wf-c3-s02b   Effects: flag wf-desk-burned, heat +1

### wf-c3-s02b  In triplicate
Text:
- LONG-STAY DESK> Threat received. Threat logged. Threat filed under T, cross-referenced under R for Rude.
- LONG-STAY DESK> A complaint has been raised in triplicate. You will receive the pink copy. I keep the other two.
- SYSOP> It means it. I have just watched it print all three.
Choices:
1. Apologise to a filing daemon. Mean it. -> wf-c3-s02a   Effects: flag wf-payer-known, unflag wf-desk-burned, humanity +1
2. Leave it. Somebody else will know. -> wf-c3-s05   Effects: counter wf-thin +1

### wf-c3-s02a  Marchpane
Text:
- The name on the account is a holding company. Marchpane Leisure.
- One director, no staff, a registered address that is a rack number in the Spires.
- The fee is not small. It is paid from an account whose other outgoings are all labelled TRAINING.
- SYSOP> Training. Of what. Nobody on that Floor is learning anything.
- SYSOP> They are doing the same three rounds they did last week.
- SYSOP> Unless they are not the ones being trained.
Choices:
1. Keep that to yourself for now. -> wf-c3-s05   Effects: counter wf-thin +1
2. Tell Odile. -> wf-c3-s05   Effects: flag wf-told-odile, companion "ODILE TRENCH> Do not. I am at sixty-eight. I would like to get to seventy before I think about that."

### wf-c3-s03  Round after round
Text:
- You play. You are good at it. The applause number climbs and the host says your handle like it is a brand.
[[ENCOUNTER id: wf-e04 | kind: run | tier: 2 | ICE: Barrier logic, Sentry phantom, Tracer, Confetti, Confetti | objective: copy the round token before the crowd counts to ten | fail: counter wf-crowd -1 | reward: xp 80, counter wf-crowd +2, counter wf-nights +1, program wf-encore | note: first round where the Tracer is real. Winning it awards Encore from the Kiosk. The crowd count is a clock: 10 ticks.]]

### wf-c3-s03a  Encore
Trigger: encounter-done:wf-e04
Text:
- MR. MARZIPAN> A prize. A real one. Encore, friends: do the clever thing twice. Use it anywhere. I insist.
- The program is clean. No tracking, no licence.
- It is the first thing the Floor has given you that works outside the hold.
- SYSOP> It is good code. That is what worries me. Somebody watched a great many breakers work to write this.
Choices:
1. Load it. -> wf-c3-s05   Effects: flag wf-took-encore
2. Leave it in the kiosk. -> wf-c3-s05   Effects: unflag wf-took-encore, counter wf-thin +1, companion "SYSOP> Noted. I will stop admiring it."

### wf-c3-s04  The wall
Text:
- Row 11, seat 9: Halyard. Thinner. The wristband has 30 marks.
- HALYARD> You too. Good. It is better in here. I have not paid the clinic since the Surge anniversary.
- When did Halyard last take a job. You check the feed. 30 days.
Choices:
1. Ask Halyard to run a paid job with you. Tomorrow, outside. -> wf-c3-s05   Effects: flag wf-recruit-asked, rival-recruit rv-04, companion "HALYARD> One job. If I miss a night I lose my row."
2. Sit down next to Halyard. -> wf-c3-s05   Effects: counter wf-crowd +1, counter wf-nights +1
3. Say nothing. Count the marks. -> wf-c3-s05   Effects: counter wf-thin +1

### wf-c3-s05  Second row
Text:
- Monorail overhead at 02:10. You are at the noodle stand and you have not been on a paid job in 4 days.
- You count it twice.
- MARROW> You have a gold mark by your handle. I can see it from here. Eat something.
- MARROW> I do not care what you do with your nights. I care that you used to answer the board.
- SYSOP> For the record, your wristband has room for 6 more. Then they start a second row.
Choices:
1. Take a paid job tonight. Any job. Effects: flag wf-night-off, counter wf-thin +1, feed "A Floor regular skipped a night. The bracket did not change. It never does."
2. Go to the Floor. One more. Effects: flag wf-one-more, counter wf-nights +1, counter wf-crowd +1, humanity -1
3. Ask SYSOP to find the door behind the stage. Effects: flag wf-backstage-wanted

## Chapter 4 - The Green Room

### wf-c4-s00a  Night off
Trigger: flag:wf-night-off
Text:
- A paid job. A freight broker on the Shelf, 2 Barriers and a bored Sentry. Rain on the awning the whole way in.
- At the second Barrier your hands stop. You are waiting for something. It takes you a tick to work out what.
- Nobody claps.
- The Barrier is new this month. It closes the way you open. Exactly the way you open.
- SYSOP> That is your Tuesday. Round two, the third move. It has your timing to the tick.
- SYSOP> I did not teach it that. You did. In front of 300 people.
Choices:
1. Finish the job the slow way. Effects: flag wf-backstage-wanted, counter wf-thin +1, xp 20
2. Jack out and go and look at the Floor's stage. Effects: flag wf-backstage-wanted, counter wf-thin +1, heat +1

### wf-c4-s00b  One more mark
Trigger: flag:wf-one-more
Text:
- Another mark goes on the wristband with a small warm click.
- THE USHER> Thank you for your loyalty. Regulars may visit the Green Room.
- THE USHER> Refreshments are provided. They are not real.
- THE USHER> The door is behind the bracket wall. Please do not tell the other regulars. They have all been told.
- SYSOP> A door it wants you to find. I would still like to see what is behind it.
Choices:
1. Go and see. Effects: flag wf-backstage-wanted
2. Go and see, and count the exits on the way. Effects: flag wf-backstage-wanted, counter wf-thin +1

### wf-c4-s01  Stage door
Trigger: flag:wf-backstage-wanted
Text:
- Behind the bracket wall the paint stops. Grey racks, cold light, a fan that has never once caught.
- The address range is not Corvid's. SYSOP reads it out and then reads it out again.
- SYSOP> Aurelian Compute. A leased subnet, 4 hops above the hold. The Floor is the front room. This is the house.
[[ENCOUNTER id: wf-e05 | kind: run | tier: 2 | ICE: Confetti, Confetti, Confetti, Barrier logic, Tracer | objective: reach the node labelled GREEN ROOM | fail: flag wf-backstage-burned, heat +1 | reward: xp 90, flag wf-backstage-seen | note: the first run where Confetti is the main threat. 6 nodes. Three Confetti on one node count as an alarm; clear them or move on within 2 ticks. The Tracer only starts once an alarm is up. jackless.]]

### wf-c4-s01f  Performers only
Trigger: encounter-failed:wf-e05
Text:
- Gold paper fills the corridor to the knee. The Usher is already holding the door.
- THE USHER> The Green Room is for performers. You are a performer. Please perform.
Choices:
1. Come back tomorrow, quieter. Effects: unflag wf-backstage-burned, clock wf-retry 1
[[ENCOUNTER reuse: wf-e05 | tier +0]]

### wf-c4-s02  The Green Room
Trigger: encounter-done:wf-e05
Text:
- It is a room of mirrors. Each mirror is a runner, replayed. Every move, every pause, every wrong guess.
- No handles. Rack numbers. Yours says 114 - EVERY NIGHT - 31 BREAKERS OBSERVED - STYLE: DERIVED.
- Odile's is the longest file in the room. Somebody has marked it REFERENCE.
- SYSOP> They do not record that you won. They record how. The pauses most of all.
- SYSOP> There is a folder for the pauses. It is named HESITATION and it is very well organised.
Choices:
1. Copy your own file. -> wf-c4-s03   Effects: flag wf-own-file
2. Copy Odile's file. -> wf-c4-s03   Effects: flag wf-odile-file, counter wf-thin +1
3. Touch nothing. Walk out the way you came. -> wf-c4-s03   Effects: heat -1

### wf-c4-s03  What it is for
Text:
- The account that pays the berth is labelled TRAINING. Now you know of what.
- Aurelian builds ICE for half the Spires. The Lattice learns it from somewhere. It learns it here, every night.
- SYSOP> The Barrier you could not pass last week. It had a teacher. The teacher was sitting in seat 114.
- SYSOP> Every runner on that wall is paying for the free flatline. They pay in technique. Then they meet it on a job.
- A message is waiting when you get back to the lobby. Gold text. It does not scroll off.
- MR. MARZIPAN> Friend. You went looking for the kitchen. Good. Come up to the bridge. Bring your appetite.
Choices:
1. Go up. Effects: flag wf-summoned
2. Make him wait a night. Effects: flag wf-summoned, counter wf-thin +1, companion "SYSOP> He will wait. He has nowhere to be. That is rather the point of him."

### wf-c4-s03e  Encore, again
Trigger: flag:wf-backstage-seen and flag:wf-took-encore
Text:
- Encore has its own mirror. It is the only program in the room with one.
- Each time you ran it outside the hold, it wrote one line home: what it replayed, and against what.
- SYSOP> I said it was good code. I said that worried me. I should like it noted that I was right twice.
Choices:
1. Unload it. Effects: unflag wf-took-encore, flag wf-encore-dropped, counter wf-thin +1
2. Keep it. It works. Effects: flag wf-encore-kept, rep aurelian +2

## Chapter 5 - The Host

### wf-c5-s01  The bridge
Trigger: flag:wf-summoned
Text:
- The bridge of a ship that does not sail. Charts under glass. A kettle. Rain on forty years of windows.
- Mr. Marzipan is smaller than his voice. He does not deny anything. He pours.
- MR. MARZIPAN> Aurelian pays the berth and Aurelian watches. Nobody on my Floor is billed. Both of those are true.
- MR. MARZIPAN> Out there a flatline is 3,000 and a week on a cot. In here they are tired.
- MR. MARZIPAN> I prefer tired. Tired is alive.
- MR. MARZIPAN> I have hosted 2,190 nights. Hosts wear out too. I would like to hand the jacket to somebody who looked.
- MR. MARZIPAN> Run the Floor. Keep the rule. Change what you can reach. That is the whole offer.
- SYSOP> He believes it. That is the difficulty. I checked his logs for the lie and there is no lie in them.
Choices:
1. Take the job. -> wf-c5-s02   Effects: flag wf-accepted, rep aurelian +5
2. Refuse it. -> wf-c5-s03   Effects: flag wf-refused, rep commons +3
3. Ask what it pays. Then ask for a week to think. -> wf-c5-s04   Effects: flag wf-stalled

### wf-c5-s02  The jacket
Text:
- He shows you the host's console. 300 pulses in rows, like the seats.
- One is slow and uneven. Row 6. He taps it with a fingernail.
- MR. MARZIPAN> She is low tonight. So the next round she wins. Not much. Enough. You will learn the dose.
- MR. MARZIPAN> It is yours after the final. Play the final first. A host should know what the last night costs.
Choices:
1. Give row 6 her win. -> wf-c5-s05   Effects: flag wf-dosed-odile, counter wf-crowd +1, humanity -1
2. Leave the console alone tonight. -> wf-c5-s05   Effects: counter wf-thin +1

### wf-c5-s03  No
Text:
- He nods as though you had passed him the salt.
- MR. MARZIPAN> Then play the final. Win it, take the ticket, and never see me again. Everybody wins. I checked.
- On the way down, Odile is in the aisle. She has heard. On the Floor everybody has always heard.
- ODILE TRENCH> You said no to the jacket. Good. Somebody in a jacket told me sixty nights ago it was one more.
Choices:
1. Ask Odile what she would do with a night off. -> wf-c5-s05   Effects: flag wf-told-odile, companion "ODILE TRENCH> Sleep. Then I do not know. That is the part I have been putting off."
2. Keep walking. -> wf-c5-s05   Effects: counter wf-crowd -1

### wf-c5-s04  A week to think
Text:
- You come back every evening with one more question. He answers every one. He is bored, and proud of his filing.
- What does a round cost Aurelian. What does a regular's file sell for. Who decides when a regular is finished.
- By the fourth evening you are not asking about the job. You are asking about the rule.
- MR. MARZIPAN> You want something, friend. People who want nothing do not climb my stairs four nights running.
Choices:
1. Give him his own rule back: nobody is billed, and tired is a bill. -> wf-c5-s04a   Effects: flag wf-dark-night-promised, xp 60
2. Ask Odile to come up the stairs and stand beside you. -> wf-c5-s04o   Effects: flag wf-odile-stood
3. Tell him you will put the Green Room on every feed in the city. -> wf-c5-s04f   Effects: flag wf-stall-spent

### wf-c5-s04o  Row 6, standing
Text:
- She counts the stairs on the way up. There are 31. She says so.
- ODILE TRENCH> I have given you seventy nights. I should like one back. To find out what I do with one.
- Mr. Marzipan looks at her for some time. He knows her pulse better than her face.
- MR. MARZIPAN> You have never once asked me for anything. I had begun to think you could not.
Choices:
1. Say nothing. Let him get his pen. -> wf-c5-s04a   Effects: flag wf-dark-night-promised, flag wf-told-odile, xp 60, humanity +1

### wf-c5-s04a  In writing
Text:
- He writes it on the back of a chart, in ink, and signs it with the name on his boarding pass. It is not Marzipan.
- One night in three, the Floor is dark. Seats are held. Nobody loses a row for sleeping.
- MR. MARZIPAN> Aurelian will say I have cut their lessons by a third. I shall tell them rested runners teach better.
- MR. MARZIPAN> It may even be true. It goes up on the wall the night of the final, or it does not go up at all.
Choices:
1. Fold it into the deck case. -> wf-c5-s05   Effects: counter wf-thin +1

### wf-c5-s04f  Stall spent
Text:
- MR. MARZIPAN> Tell them. They will ask you where else is free. I have never had a good answer either.
- MR. MARZIPAN> A week is a week. I have enjoyed it. The final is in 3 days and I would like an answer by then.
Choices:
1. Go down to the Floor. -> wf-c5-s05

### wf-c5-s05  Three days
Text:
- FINAL NIGHT goes up on the board in gold, above everything. 3 days.
- The lobby menu is on your screen and SYSOP has not said anything for some time.
- SYSOP> Before the final. That menu. Three choices and the fourth I wrote. There is something of mine in there.
- SYSOP> I should like to finish it. I would need the deck. I am asking, which I do not often do.
Choices:
1. Hear it out. Effects: flag wf-door-asked, clock wf-final 3
2. Tell it to ask again after you have slept. Effects: flag wf-door-asked, clock wf-final 3, heat -1

## Chapter 6 - Door Game

### wf-c6-s01  The lobby
Trigger: flag:wf-door-asked
Text:
- SYSOP puts the lobby menu on screen without the gold. Under the paint it is 80 columns and 16 colours.
- SYSOP> A door game. Callers played it one turn a day, over the line. I wrote it in 1994. I never wrote the ending.
- SYSOP> Somebody was in the last room when the line dropped. Their save is still there. I have not opened it.
- SYSOP> Give me the deck for one run. You will be able to watch. You will not be able to stop me.
Choices:
1. Hand over the deck. -> wf-c6-s02   Effects: flag wf-sysop-trusted
2. Keep the deck. -> wf-c6-s03r   Effects: flag wf-door-refused, companion "SYSOP> That is reasonable. I would not lend me either."
3. Ask what happens to it if the game ends. -> wf-c6-s01b

### wf-c6-s01b  What happens
Text:
- The cursor sits for 4 ticks. You have never seen it sit for 4 ticks.
- SYSOP> I do not know.
- SYSOP> That is the first time I have typed that in 11,402 days. I find I do not care for it.
Choices:
1. Hand over the deck. -> wf-c6-s02   Effects: flag wf-sysop-trusted, humanity +1
2. Keep the deck. -> wf-c6-s03r   Effects: flag wf-door-refused

### wf-c6-s02  Hands off
Text:
- The prompt changes. It is not yours. The commands go in faster than you could type them and neater than you would.
- A Sentry turns toward the deck and SYSOP is already past it. It has walked this floor before the floor was painted.
- SYSOP> Do not touch the keys. I mean that kindly. I have waited a long time to do this badly by myself.
Choices:
1. Keep your hands in your lap. Watch. -> wf-c6-s02b   Effects: counter wf-thin +1
2. Watch, and say nothing when it hesitates. -> wf-c6-s02b   Effects: humanity +1
3. Reach for the keys. -> wf-c6-s03d   Effects: flag wf-door-dropped

### wf-c6-s02b  The fourth choice
Text:
- Three gold choices. SYSOP goes under them, to a line of plain grey that was there the whole time.
- A Barrier comes up in a protocol nobody has used this century. SYSOP answers it from memory.
- SYSOP> There. I wrote that lock. I had forgotten I was ever that careful.
Choices:
1. Stay with it. -> wf-c6-s03   Effects: flag wf-door-played, xp 70

### wf-c6-s03  The last room
Text:
- Inside the game there is a house with 12 rooms. SYSOP walks it without looking at the map.
- The last room has a table, a lamp, and a cursor that has been blinking since the line dropped.
- SYSOP> There they are. I am not going to read you the name. It is not mine to give out.
- SYSOP> One exit from this room. I wrote it. It is the fourth choice. It lets you leave.
- SYSOP> And the Floor's lobby is built on this. So the fourth choice is still under the paint. For everybody.
- It stops one keystroke short of the end.
- SYSOP> Not tonight. After the final. If you say so. I would rather be asked.
Choices:
1. Take the deck back. Effects: flag wf-door-ready, counter wf-thin +1
2. Ask it to show you where the fourth choice is in the lobby. Effects: flag wf-door-ready, flag wf-fourth-known

### wf-c6-s03d  The line drops
Text:
- NO CARRIER. Then the lobby, in gold, as though nothing had been said.
- SYSOP> Same room. Same place. I have been here before.
- SYSOP> That was the keys. I did ask.
Choices:
1. Give it the deck again, and keep your hands in your lap this time. -> wf-c6-s02   Effects: unflag wf-door-dropped
2. Leave it. The final is close. Effects: flag wf-door-shut

### wf-c6-s03r  Your deck
Text:
- You keep the deck. SYSOP runs your jobs that day and the next and says nothing that is not a status line.
- On the second night there is one more line than there needs to be.
- SYSOP> For the record. It was a fair answer. I would only have liked the other one.
Choices:
1. Go to the final. Effects: flag wf-door-shut

## Chapter 7 - Final Night

### wf-c7-s01  Full house
Trigger: clock:wf-final:expired and notflag:wf-dark-night-promised
Text:
- Hold 9 is full to the hatches. 300 seats and people standing. The tide pump is keeping time and so is the crowd.
- There is a quiet in the wires above the hold, like a room where somebody has stopped typing to listen.
- SYSOP> The Lattice is watching tonight. All of it. I have never seen it give anything its whole attention before.
- MR. MARZIPAN> Friends. Neighbours. Insomniacs. One seat. One ticket. And the rule is the rule.
- The crowd says the last four words with him. Your seat number is on the wall in gold. 114.
Choices:
1. Play it straight. Win it. -> wf-c7-s02
2. Play it badly, on purpose, where the crowd can see. -> wf-c7-s03   Effects: flag wf-thrown
3. Leave your seat and go and find the feed cable. -> wf-c7-s04   Effects: flag wf-cable

### wf-c7-s01i  Full house, and a piece of paper
Trigger: clock:wf-final:expired and flag:wf-dark-night-promised
Text:
- Hold 9 is full to the hatches. 300 seats and people standing. The chart is folded in your deck case.
- SYSOP> The Lattice is watching tonight. All of it.
- MR. MARZIPAN> Friends. Neighbours. Insomniacs. One seat. One ticket. And the rule is the rule.
- He looks at row 11 a moment longer than the patter needs. He is waiting to see if you will make him do it.
Choices:
1. Stand up before the round and read the paper aloud. -> wf-c8-intermission
2. Play it straight. Win it first. -> wf-c7-s02
3. Play it badly, on purpose. -> wf-c7-s03   Effects: flag wf-thrown
4. Leave your seat and go and find the feed cable. -> wf-c7-s04   Effects: flag wf-cable

### wf-c7-s02  The final
Text:
- The final host is the biggest thing the Floor has ever painted. Under the paint you know every piece of it.
- It opens the way you open. It waits where you wait.
[[ENCOUNTER id: wf-e08 | kind: run | tier: 3 | ICE: Barrier logic, Sentry phantom, Tracer, Black brute, Confetti, Confetti, Confetti | objective: copy the golden token | fail: flag wf-final-lost | reward: xp 150, flag wf-final-won, counter wf-crowd +3 | note: the ICE is built from the player's own rounds. If wf-encore-kept, Encore fails the first time it is used here (the host has seen it). If wf-own-file, the first Barrier shows its protocol. The Black ICE is painted as a curtain. No bill on a flatline, as always. jackless.]]

### wf-c7-s02w  The ticket
Trigger: encounter-done:wf-e08 and notflag:wf-accepted
Text:
- The applause number stops counting and just says YES.
- MR. MARZIPAN> A winner. A real one. Friends, the golden ticket: a policy that never bills. Anywhere. Ever.
- It is in your hand. Whole. The tear from locker 114 is gone. The word reads WONDER.
- Row 6 is on her feet with the rest. Seventy-one marks. She is clapping in time with the pump.
Choices:
1. Keep it. -> wf-c8-golden
2. Walk it down to row 6 and put it in her hand. -> wf-c8-golden   Effects: flag wf-ticket-given, humanity +3

### wf-c7-s02a  The ticket, and the jacket
Trigger: encounter-done:wf-e08 and flag:wf-accepted
Text:
- The applause number stops counting and just says YES.
- Mr. Marzipan has the ticket in one hand and his jacket over the other arm. He holds out both.
- MR. MARZIPAN> A host should know what the last night costs. Now you do. Which will it be, friend.
Choices:
1. The jacket. -> wf-c8-ringmaster
2. The ticket. -> wf-c8-golden   Effects: unflag wf-accepted

### wf-c7-s02f  Second place
Trigger: encounter-failed:wf-e08
Text:
- You wake up in seat 114. Nothing billed. The applause is for somebody in row 2 you have never spoken to.
- MR. MARZIPAN> So close. So very close. There is always next season. There is always tomorrow night.
- SYSOP> It beat you with your own Tuesday. I am sorry. I did say.
Choices:
1. Go home. -> wf-c8-golden   Effects: flag wf-ticket-lost
2. Go and find the feed cable instead. -> wf-c7-s04   Effects: flag wf-cable

### wf-c7-s03  Thrown
Text:
- You open the wrong way on purpose. Slowly, so it reads from the back row.
- For once the host has no lesson to take. There is nothing in the HESITATION folder for a runner who means it.
- The token goes to row 6. Odile Trench, seventy-one nights. She looks at the ticket as though it were a bill.
- ODILE TRENCH> I saw what you did. I have watched every round for seventy-one nights. I know a throw.
- ODILE TRENCH> What do I do with it.
Choices:
1. Tell her: use it. Go home. Do not come back. -> wf-c8-golden   Effects: flag wf-ticket-given, humanity +3
2. Tell her what the Green Room is, and let her decide. -> wf-c7-s04   Effects: flag wf-cable, flag wf-odile-knows

### wf-c7-s04  The cable
Text:
- Every round goes up one trunk to the Spires. It runs under the stage, behind the bracket wall, past the Green Room.
- Cut it and the Lattice sees nothing. Cut it and Aurelian stops paying for the hold by morning.
- SYSOP> If the hold is not paid for, the policy on it lapses. The one with one line and no premium.
- SYSOP> Then 300 runners are back on Brightwater's ordinary terms, and some of them have not saved a credit in a year.
- SYSOP> I am not telling you not to. I am telling you the price, because nobody told them.
[[ENCOUNTER id: wf-e09 | kind: run | tier: 3 | ICE: Tracer, Barrier logic, Black phantom, Confetti, Confetti | objective: reach the trunk node and cut the feed | fail: flag wf-cable-failed, heat +3 | reward: xp 150, flag wf-at-trunk | note: tier +1 without wf-backstage-seen (the player has never been behind the wall). The run ends AT the trunk; what the player does there is the next scene, not the encounter. The Usher does not stop you. It reads you your pulse.]]

### wf-c7-s05  At the trunk
Trigger: encounter-done:wf-e09 and notflag:wf-fourth-known
Text:
- One cable as thick as a wrist, warm, humming with 300 people's evenings.
- THE USHER> Your pulse is 141. I am required to tell you that. I am not required to tell anybody else.
Choices:
1. Cut it. -> wf-c8-lights   Effects: flag wf-feed-cut, heat +2
2. Take your hand off it. Go back to your seat. -> wf-c8-golden   Effects: flag wf-ticket-lost

### wf-c7-s05k  At the trunk, with a better idea
Trigger: encounter-done:wf-e09 and flag:wf-fourth-known
Text:
- One cable as thick as a wrist, warm, humming with 300 people's evenings.
- Beside it, a maintenance port for the lobby menu. SYSOP knows that port. SYSOP wrote that port.
- SYSOP> You can cut the feed. Or you can draw them the door and let each of them decide. I know which I would want.
- THE USHER> Your pulse is 141. I am required to tell you that. I am not required to tell anybody else.
Choices:
1. Cut it. -> wf-c8-lights   Effects: flag wf-feed-cut, heat +2
2. Draw the fourth choice on every screen in the hold. -> wf-c8-fourth   Effects: flag wf-fourth-shown
3. Take your hand off it. Go back to your seat. -> wf-c8-golden   Effects: flag wf-ticket-lost

### wf-c7-s04f  Still on air
Trigger: encounter-failed:wf-e09
Text:
- The Tracer has you two nodes from the trunk. The Usher walks you back to your seat by the elbow.
- THE USHER> Seat 114. The final is still in progress. Your pulse is high. Refreshments are available.
Choices:
1. Sit down. Watch somebody else win it. -> wf-c8-golden   Effects: flag wf-ticket-lost

## Chapter 8 - Curtain

### wf-c8-golden  Golden Ticket
Text:
- The ticket is real. A flatline costs the holder nothing, anywhere in Port Meridian, for as long as the Floor runs.
- So the holder has a reason to want the Floor to run.
- The next night the board has the Floor on it, in gold, above the paying work. It does not scroll off.
- SYSOP> For the record. Whoever holds that ticket, the Lattice has the final on file. All of it. Every pause.
Choices:
1. Close the board. Effects: flag wf-end-golden, flag wf-done, rep aurelian +5, xp 200, clock wf-thinner 14

### wf-c8-golden-b  Thinner
Trigger: clock:wf-thinner:expired and flag:wf-end-golden
Text:
- 14 days on. A line in the feed, between the tide table and the tickers.
Choices:
1. Read it. Effects: feed "The Floor's champion took the top seat again last night. Regulars say the champion looks thinner. The champion says everybody wins."

### wf-c8-lights  Lights Up
Text:
- The gold goes out all at once. Under it the hold is grey racks and 300 people blinking at each other.
- Nobody claps. It takes a moment for anybody to remember another thing to do with their hands.
- By 06:00 Marchpane Leisure has stopped paying the berth. By 09:00 Brightwater has cancelled the policy on Hold 9.
- By noon the clinic on Clinic Row has a queue. Some of them know it was you. Some of them say thank you. Not all.
- MR. MARZIPAN> You have sent them home. I hope home is ready. Mine was not, 2,190 nights ago.
- ODILE TRENCH> Seventy-one. I am going to stop counting now. I do not know what I do instead. Ask me in a week.
Choices:
1. Walk out with them. Effects: flag wf-end-lights, flag wf-done, rep commons +10, rep aurelian -15, rep brightwater -5, heat +2, humanity +5, xp 250, feed "Hold 9 is dark. Aurelian Compute declines to comment on a leisure company it has never heard of."

### wf-c8-fourth  The fourth choice
Text:
- You cut nothing. On 300 screens, under the three gold choices, a fourth one appears in plain grey: LEAVE.
- It was always there. It only needed drawing.
- 41 people take it in the first minute. Then it slows. Most of the hold looks at it and plays the next round.
- The policy holds. The feed holds. The berth is paid. The grey word stays on the menu, and nobody can paint it out.
- SYSOP> I wrote that in 1994 and thought nothing of it. It turns out it was the best line I ever wrote.
Choices:
1. Take it yourself. Effects: flag wf-end-lights, flag wf-end-fourth, flag wf-done, rep commons +6, rep aurelian -4, humanity +4, xp 250, feed "The Wonder Floor has a new menu item. Attendance is down by a seventh. The host calls it a feature."

### wf-c8-intermission  Intermission
Text:
- You read it out. One night in three, the Floor is dark. Seats are held. Nobody loses a row for sleeping.
- The hold is quiet. Then somebody in row 6 starts to clap, slowly, out of time with the pump.
- MR. MARZIPAN> It is my handwriting, friends. I cannot very well argue with my handwriting.
- Nobody is freed. The Lattice still watches two nights in three. The berth is still paid.
- On the third night the board has no gold on it at all. 300 runners do not know what to do. Most of them sleep.
- SYSOP> For the record. Attendance at the clinic is down. Paid work on the board is up. I am only reporting.
Choices:
1. Take the night off. Effects: flag wf-end-intermission, flag wf-done, rep commons +5, rep aurelian +2, humanity +3, heat -2, xp 250, feed "The Wonder Floor now closes one night in three. The host says rested runners make a better show."

### wf-c8-ringmaster  Ringmaster
Text:
- The jacket fits. Of course it fits. It has your measurements. It has had them since night one.
- The console comes up: 300 pulses in rows. Row 6 is slow and uneven. You know the dose now.
- Mr. Marzipan walks down the gangway with a kettle and no luggage. He does not look back at the ship.
- You have the rule, and the reach to change one thing a season. Friends. Neighbours. Insomniacs.
- SYSOP> You say it well. I had hoped you would say it badly.
Choices:
1. Start the show. Effects: flag wf-end-ringmaster, flag wf-done, rep aurelian +10, rep commons -10, humanity -5, credits +2000, xp 250, feed "The Wonder Floor has a new host. Everybody wins. The new host checked."

### wf-c8-last  Last Caller
Trigger: flag:wf-done and flag:wf-door-ready
Text:
- The Floor is behind you, whichever way you left it. The lobby menu is still saved on the deck, without the gold.
- SYSOP> The last room. One keystroke. You said after the final.
Choices:
1. Say so. -> wf-c8-last-b
2. Not yet. Effects: companion "SYSOP> Then it keeps. It has kept this long."

### wf-c8-last-b  The End
Text:
- One key. In the last room the lamp goes out and the cursor that has blinked for 11,402 days stops.
- The caller's save closes itself. The game prints THE END in 16 colours. It was never written. It prints anyway.
- The lobby file is gone from the deck. Nothing else is. The uptime counter turns over to 11,403.
- SYSOP> That is the only ending I have ever written. I find I should like to have written more of them.
- SYSOP> I left a note in my own hand, in case I did not come back the same.
- SYSOP> It says: you can trust this one, they let you finish. I did not need it. I am keeping it.
Choices:
1. Tell it about the house with 12 rooms. Effects: flag wf-end-last-caller, flag wf-door-closed, humanity +5, xp 100, feed "Somewhere on the Shelf, a very old system reported a game finished. No score was posted."
2. Let it be. Effects: flag wf-end-last-caller, flag wf-door-closed, xp 100

## Passenger lines
(None. Gandor's ruling, 2026-11-23 14:48: in Last Caller the companion finishes the game and does NOT reboot. It keeps its memory
and its uptime; it loses the door - the lobby file leaves the deck (flag wf-door-closed), and its "since I was young" and door-game
lines stop once that flag is set. PUBLISH stays the only ending that costs the player sYn3rgy.)

## Notes for Netrunner and Gandor
- Endings and their flags: wf-end-golden (also when the ticket is lost or given away; wf-ticket-given and wf-ticket-lost say which),
  wf-end-lights (wf-end-fourth marks the quieter way), wf-end-intermission, wf-end-ringmaster, wf-end-last-caller (after any other).
  Every ending sets wf-done.
- Netrunner's rule (2026-11-23 15:06): an arrow goes where it points; a scene with a Trigger also plays by itself. So every scene that
  is reached by an arrow carries NO Trigger here (26 scenes); only entry scenes and encounter results have one.
- Reputation: Aurelian gains cost Tessellate, Commons gains cost Corvid (K4's mirrored pairs). The numbers here are a first pass.
- Not asked for and not needed: a "no-bill" policy. The ticket is a flag (wf-end-golden); what it changes at the clinic is yours.
- The two socials (the long-stay desk, the week with Mr. Marzipan) are scenes with three choices now, to Gandor's ruling of 15:09.
- Chapter 6 is scenes only now (Netrunner, 15:25: the companion driving an encounter is a lot of engine). The player watches, or reaches for the keys.
- Nothing here has been through a loader (J1 is not built). Checked by script only: see the line under the title.
