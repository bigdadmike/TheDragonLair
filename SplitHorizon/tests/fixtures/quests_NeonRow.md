# J7 - Neon Row: five side quests (Shakespeare, 2026-11-23)

[data] Written to MODULE-CONTRACT.md's scene shape (prefix `nr`). Each quest is 3 to 4 scenes and moves ONE faction's standing (K4 pairs:
a gain costs half with the rival). Entry: any act, offered on Neon Row's board or by walking in. Fiction. Style guide applies.
[[NPC Mama Ozu | short, about money, remembers everything | commons]]  [[NPC Old Teru | never smiles, counts twice | washline]]
[[NPC the Vendor | feeds everyone, tells nobody | washline]]  [[NPC Razor Ichi | polite, expensive, loyal to the invoice | commons]]

## Quest 1 - The Long Bowl (Washline)
### nr-q1-s01  Someone paid
Trigger: start
Text:
- The noodle stall under the monorail. The Vendor pushes a bowl at you before you order.
- VENDOR> Sumimasen. Paid already. Three days running, for you. I do not know the face.
- sYn3rgy> Somebody is feeding you. In my experience that is either kindness or a tab.
Choices:
1. Ask her to describe the hands, not the face. -> nr-q1-s02   Effects: xp +10, flag nr-q1-asked
2. Eat and let it be. -> nr-q1-s03   Effects: humanity +1, flag nr-q1-let-be

### nr-q1-s02  The hands
Trigger: flag:nr-q1-asked
Text:
- Burn scars on the knuckles. A dock ring on the thumb. Pays in old Corvid scrip, exact change.
- [[ENCOUNTER id: nr-e01 | kind: run | tier: 1 | ICE: Sentry logic, Barrier brute | objective: copy the stall's payment log | fail: heat +1 | reward: flag nr-q1-name | note: a noodle stall's till. The ICE is the till's own.]]
Choices:
1. Read the name. -> nr-q1-s03   Effects: flag nr-q1-asked

### nr-q1-s03  The tab
Trigger: encounter-done:nr-e01
Text:
- A crane driver from Dockside. You pulled a manifest once that kept his crew from being blamed for a missing crate. He never knew your handle. He knew the stall.
- The Vendor is watching you read. She already knew.
Choices:
1. Pay for his next ten bowls. Say nothing. -> end   Effects: credits -60, humanity +3, rep washline +6, flag nr-q1-done
2. Find him. Tell him it is square. -> end   Effects: rep washline +4, rep corvid -2, flag nr-q1-done
3. Keep eating free. -> end   Effects: humanity -2, flag nr-q1-done

## Quest 2 - Exact Change (Halvorsen-Kato)
### nr-q2-s01  The machine that pays out
Trigger: start
Text:
- A pachinko parlour on the Row has one machine that pays every fourth night. Always the same seat. Always the same old man.
- MAMA OZU> The parlour thinks it is luck. The bank that owns the parlour thinks it is theft. They will pay to know which. So will the old man, to not know.
Choices:
1. Take the bank's side of it. -> nr-q2-s02   Effects: flag nr-q2-bank
2. Take the old man's. -> nr-q2-s02   Effects: flag nr-q2-oldman

### nr-q2-s02  Inside the machine
Trigger: flag:nr-q2-bank
Text:
- [[ENCOUNTER id: nr-e02 | kind: puzzle | tier: 2 | objective: read the payout table | fail: heat +2 | reward: flag nr-q2-table | note: a HANDSHAKE of length 4; the machine's firmware is older than you are.]]
- The payout table has a line nobody at the bank wrote. It is a pension. Somebody set it up eleven years ago, the week of the Surge, and signed it with a teller's id.
- sYn3rgy> That is not a bug. That is a decision somebody made at a desk and never told anyone.
Choices:
1. Give the bank the table. -> nr-q2-s03   Effects: credits +500, rep halvorsen +8, humanity -3, flag nr-q2-told
2. Tell the bank it is a firmware fault. -> nr-q2-s03   Effects: credits +150, rep halvorsen +3, humanity +2, flag nr-q2-lied
3. Move the line where no audit will look. -> nr-q2-s03   Effects: heat +2, rep halvorsen -4, humanity +4, flag nr-q2-hid

### nr-q2-s03  Fourth night
Trigger: flag:nr-q2-table
Text:
- Four nights later you walk past the parlour. You look at the seat.
- (If nr-q2-told: it is empty, and the machine has a new front panel. If nr-q2-lied or nr-q2-hid: he is there. He does not look up. The machine pays.)
Choices:
1. Keep walking. -> end   Effects: flag nr-q2-done

## Quest 3 - Paper Lanterns (the Commons)
### nr-q3-s01  A job they will not post
Trigger: start
Text:
- Lantern-4 of the Paper Lanterns finds you at the monorail stairs. No handshake. A folded paper lantern, the kind kids sell, with an address inside.
- LANTERN-4> We lost one of ours in an Aurelian host. Not flatlined. Still in there. We cannot ask the board. You are not us. Go and look.
Choices:
1. Go and look. -> nr-q3-s02   Effects: flag nr-q3-in
2. Not your crew, not your problem. -> end   Effects: rep commons -3, flag nr-q3-done

### nr-q3-s02  Still in there
Trigger: flag:nr-q3-in
Text:
- [[ENCOUNTER id: nr-e03 | kind: run | tier: 2 | ICE: Sentry phantom, Tracer logic, Barrier logic | objective: reach the held session | fail: heat +3 | reward: flag nr-q3-found | note: one node shows a second runner who does not move.]]
- Their runner is alive and jacked in, held by a Tracer that never finishes. Somebody at Aurelian is keeping the session open on purpose and reading it.
Choices:
1. Cut the session. They wake up with nothing. -> nr-q3-s03   Effects: rep commons +8, heat +2, flag nr-q3-cut
2. Feed the reader a false trail first, then cut. -> nr-q3-s03   Effects: rep commons +10, heat +4, xp +30, flag nr-q3-cut
3. Copy what Aurelian has read so far. Then cut. -> nr-q3-s03   Effects: rep commons +4, credits +300, flag nr-q3-cut, flag nr-q3-copied

### nr-q3-s03  A lantern on your door
Trigger: flag:nr-q3-cut
Text:
- A paper lantern is hanging on your capsule door in the morning. Lit. No note.
- sYn3rgy> That is either thanks or a marker. With crews it is usually both.
Choices:
1. Leave it lit. -> end   Effects: flag nr-q3-done, flag lanterns-owe-you
2. Take it down. -> end   Effects: flag nr-q3-done

## Quest 4 - The Invoice (Tessellate)
### nr-q4-s01  Razor Ichi is owed
Trigger: start
Text:
- Razor Ichi is eating alone, which he does not do. A Tessellate subcontractor hired him for a week and paid for three days.
- RAZOR ICHI> I do not want revenge. I want four days at my rate. It is on their books as 'pending review'. I would like it to stop pending.
Choices:
1. Take it. A tenth of what you recover. -> nr-q4-s02   Effects: flag nr-q4-in
2. Tell him to hire a lawyer. -> end   Effects: flag nr-q4-done

### nr-q4-s02  Accounts payable
Trigger: flag:nr-q4-in
Text:
- [[ENCOUNTER id: nr-e04 | kind: run | tier: 2 | ICE: Barrier logic, Sentry brute, Attack logic | objective: approve one invoice | fail: heat +2, flag nr-q4-failed | reward: flag nr-q4-paid | note: an accounts system. Nothing here is secret. Everything is slow.]]
- The invoice is in a queue with two hundred others. All mercs. All 'pending review'. It is not an error. It is the policy.
Choices:
1. Approve his and get out. -> nr-q4-s03   Effects: credits +160, rep tessellate -3
2. Approve all two hundred. -> nr-q4-s03   Effects: heat +5, rep tessellate -10, rep commons +6, humanity +3, flag nr-q4-all
3. Approve his, and sell Tessellate the hole you used. -> nr-q4-s03   Effects: credits +560, rep tessellate +8, humanity -2

### nr-q4-s03  Paid
Trigger: encounter-done:nr-e04
Text:
- Razor Ichi counts it twice.
- RAZOR ICHI> Next job you need hands, I come at the old rate. Once.
- (If nr-q4-all: every merc on the Row knows your handle by nightfall. Nobody says how.)
Choices:
1. Shake on it. -> end   Effects: flag nr-q4-done, flag ichi-owes-one

## Quest 5 - Sign Language (the Authority)
### nr-q5-s01  The sign that lies
Trigger: start
Text:
- The big sign over the Row's east end shows the tide height. People set their sandbags by it. For a week it has read a hand lower than the water.
- A Port Authority clerk, off duty, out of uniform, buys you a drink she cannot afford.
- CLERK> It is not broken. Somebody pays to have it read low. I cannot prove it and I cannot fix it. You can do one of those.
Choices:
1. Find who pays. -> nr-q5-s02   Effects: flag nr-q5-prove
2. Just fix the sign. -> nr-q5-s02   Effects: flag nr-q5-fix

### nr-q5-s02  Who owns a number
Trigger: flag:nr-q5-prove
Text:
- [[ENCOUNTER id: nr-e05 | kind: run | tier: 1 | ICE: Barrier phantom, Sentry logic | objective: read the sign's feed source | fail: heat +1 | reward: flag nr-q5-source | note: an advertising host. The tide reading is sold as a slot like any other.]]
- The tide slot is rented by an insurer's agent. Flood claims on the Row are denied when the sign read 'safe'. The sign has read safe for a week.
Choices:
1. Give the clerk the proof. -> nr-q5-s03   Effects: rep authority +8, rep halvorsen -4, flag nr-q5-told
2. Point the sign at the real gauge and say nothing. -> nr-q5-s03   Effects: rep authority +3, humanity +3, flag nr-q5-fixed
3. Sell the agent your silence. -> nr-q5-s03   Effects: credits +700, humanity -5, rep authority -6, flag nr-q5-sold

### nr-q5-s03  High water
Trigger: flag:nr-q5-source
Text:
- The next spring tide comes in on a Thursday.
- (If nr-q5-told or nr-q5-fixed: the sign reads true and the Row is sandbagged by dusk. If nr-q5-sold: the sign reads safe. The Vendor's stall is a hand deep by nine.)
Choices:
1. Watch the water. -> end   Effects: flag nr-q5-done
