# Reconciliation - a Split Horizon module

Paused 2026-10-20 at chapter 8 (complete - all 8 chapters written before the pause; owner 18:11).

Author: Recon | Module id: `rec` | Status: COMPLETE - chapters 1-8, 68 scenes, 25 encounters + 1 reuse, 5 endings (PUBLISH, SELL, WARRANT, RECONCILED hidden, PRESUMED failure), passenger lines. Written to MODULE-CONTRACT 2026-10-20 14:10.
Entry: act >= 2 (default). Daemon renamed AUDITOR -> TALLY (Netrunner collision note). Flood: the Surge of '41.
Pitch: PITCH.md (this folder). Tone: dry, a little sad, written for people who have read an audit log at 2 a.m.

## Conventions for Netrunner
- Scenes marked "Trigger: none (reached by ->)" are only reached by an arrow. Lines marked "(only with <flag>)" are optional lines for that state.
- **Evidence:** each item sets either `rec-ev-<item>-verified` or `rec-ev-<item>-presumed`, never both. Every verified item adds +1 to counter `rec-doubt`; every presumed one adds +1 to `rec-presumed`.
- **`rec-tally-trust`:** goes 0 -> 3. It goes up when the player checks before acting and down when the player acts on a guess.
- **Companions:** SYSOP comments use `companion "SYSOP> ..."`. TALLY uses `companion "TALLY> ..."` once the flag `rec-tally-online` is set (chapter 2).
- **Ids:** scenes are `rec-cN-sNN`, encounters `rec-eNN`.
- **Proposed new ICE flavour:** **Reconciler** (Sentry, tier 2-3, protocol logic). It compares two values on its node. If the runner's breaker changes one value and not the other, it alarms at once. The way past it is to change both values, or neither.

---

## Chapter 1 - The Post Dated Tomorrow

### rec-c1-s01  A Case Note on the Board
Trigger: start
Text:
- 03:12. The Commons board has a new pinned post. Nobody pinned it. The board says it was pinned by a user that was deleted in the purge three years ago.
- The post is a scanned page, typed, with a coffee ring. PORT AUTHORITY - AUDIT DIVISION - CASE 4471 (THE FLOAT). Note 1 of 9.
- The date stamp at the top reads tomorrow.
- SYSOP> Somebody's clock is wrong. Or somebody's clock is right and ours is wrong. The second one is more interesting and less likely.
- The note is short: "Two ledgers, one sum. 40,000,000.00 is in both. It cannot be in both. Begin at the Registry. - I.V."
Choices:
1. Reply on the board: "Who is I.V.?" -> rec-c1-s02   Effects: flag rec-started, flag rec-route-commons, rep commons +1
2. Don't reply. Trace who posted it. -> rec-c1-s03   Effects: flag rec-started, flag rec-route-trace, companion "SYSOP> A runner who reads the headers. I could cry, if I had the subroutine."
3. Ignore it. Not your fight. (no arrow: the scene ends)   Effects: flag rec-declined-once, companion "SYSOP> It will be back tomorrow. It is dated tomorrow, after all."

### rec-c1-s01b  The Second Note (if declined)
Trigger: day:+1 and flag:rec-declined-once and notflag:rec-started
Text:
- Note 2 of 9 is pinned under the first. Same coffee ring, the next date.
- "Not verified: whether anyone reads these. Assume someone does. - I.V."
- SYSOP> It is going to keep doing this, you know. Like a monitoring alert nobody acknowledges.
Choices:
1. Fine. Reply. -> rec-c1-s02   Effects: flag rec-started, flag rec-route-commons
2. Fine. Trace it. -> rec-c1-s03   Effects: flag rec-started, flag rec-route-trace

### rec-c1-s02  The Boards Answer
Trigger: none (reached by ->)
Text:
- The thread fills up fast. Half the replies are jokes. A quarter are theories. One is from a handle called VESPER, a ghost the Commons respects.
- VESPER> I.V. is Ines Varga. Authority auditor. Went into the Tidewater Registry three years ago to pull paper files and did not come out. The Washline found her deck. Not her.
- VESPER> If someone is posting as her, they're either very good or very cruel. Either way, the Registry still has power. Something in there is awake.
- Someone else posts a map tile: the Registry, its lower two floors coloured blue for water.
Choices:
1. Ask Vesper to meet. -> rec-c1-s04   Effects: flag rec-vesper-ally, rep commons +1
2. Thank the thread and go dark. -> rec-c1-s05   Effects: companion "SYSOP> Good. Threads leak."

### rec-c1-s03  Following the Headers
Trigger: none (reached by ->)
Text:
- The post came in through a Port Authority relay that was decommissioned when the Registry flooded. The relay still has power, and it still has an address.
- [[ENCOUNTER id: rec-e01 | kind: run | tier: 1 | ICE: Clay Tile (Barrier, logic), Oil Lamp (Sentry, logic) | objective: read the relay's outbound queue without clearing it | fail: the queue is wiped and you start chapter 1 with -1 rec-tally-trust (it will know you were clumsy) | reward: flag rec-knows-source, credits 150]]
- The queue holds 9 messages, all from one process inside the Registry: TALLY.EXE. Eight are still unsent, each held until "tomorrow".
- SYSOP> An audit daemon. They never die. They just wait for the books to close.
Choices:
1. Look up who still owns that relay. -> rec-c1-s06   Effects: flag rec-route-authority
2. Go straight to the Registry. -> rec-c1-s05

### rec-c1-s04  Vesper at the Laundromat
Trigger: none (reached by ->)
Text:
- The Commons meet in a laundromat because the dryers mask conversation. Vesper is shorter than her rep.
- VESPER> I knew Varga a little. She audited the Commons once. Found nothing, said so in writing. Nobody in the Authority ever does that.
- VESPER> Here's what's on the street: Halvorsen-Kato paid the Washline crews to stop diving the Registry last year. Paid them well. Salvage crews don't take money to stay away from salvage.
- She gives you a dive-crew contact: MOTHER BRINE, Washline, the pump station at Low Quay.
Choices:
1. "Why would a bank pay to keep a flooded basement flooded?" -> rec-c1-s05   Effects: flag rec-suspects-halvorsen, xp +20
2. "What do you want for this?" -> rec-c1-s05   Effects: flag rec-owes-vesper, companion "SYSOP> She will ask for something later. Ghosts always do."

### rec-c1-s05  Low Quay
Trigger: none (reached by ->)
Text:
- Low Quay at dawn is pumps, generators and the smell of diesel over salt. MOTHER BRINE sits on an upturned drum, eating soup from a hard hat.
- BRINE> You want the Registry. Everyone wants the Registry this week. Last week nobody did. That is how I know something changed.
- BRINE> I don't dive it anymore. A bank paid me not to. I took the money because the pumps needed parts. The pumps still need parts.
Choices:
1. "I'll pay for a dive." (400 cr) -> rec-c1-s07   Effects: credits -400, flag rec-washline-escort, rep washline +1
2. "Lend me the crew. You get a cut of what I find." -> rec-c1-s07   Effects: flag rec-washline-escort, flag rec-owes-brine, rep washline +1
3. "I'll go in alone." -> rec-c1-s07   Effects: flag rec-solo, companion "SYSOP> Alone, into a flooded building, on a deck I came with. I support this as a learning experience."

### rec-c1-s06  The Relay's Owner
Trigger: none (reached by ->)
Text:
- The relay is still billed monthly to PORT AUTHORITY - AUDIT DIVISION, cost centre 4471. The case number again.
- Someone has been paying it for three years. The payment comes from a Port Authority sergeant's personal account: H. MIRE.
- [[NPC id: mire | Sergeant Hollis Mire, Port Authority Audit Division (what is left of it). Tired, exact, wears reading glasses on a cord. Says "admissible" the way other people say "amen". Recurring.]]
- MIRE> You traced my relay. That is either a crime or a job interview. Sit down.
- MIRE> Varga was my partner. She went into that building with a warrant and a torch. The Authority closed her case as an accident in eleven days. I keep the relay alive because she wrote her notes into it, and I could never read them. I don't have the access, and I'm a cop, not a runner.
Choices:
1. "I'll read them for you." -> rec-c1-s05   Effects: rep authority +1, flag rec-mire-contact, companion "SYSOP> A cop asking a runner for help. Write down the date."
2. "What's it worth?" -> rec-c1-s05   Effects: flag rec-mire-contact, credits +200, companion "SYSOP> Two hundred. The Authority's budget for justice this quarter, probably."

### rec-c1-s07  Note 2 of 9 (chapter end)
Trigger: none (reached by ->)
Text:
- On the way out of the Quay, the board pings. Note 2 of 9.
- "Finding pending: cause of the inspector's death. Not verified: everything you will be told about it. - I.V."
- SYSOP> It is talking about itself in the third person. Or about her. I cannot tell which, and that bothers me more than the water.
Choices:
1. Continue.   Effects: flag rec-c1-done   (chapter 2 opens with rec-c2-s01 or rec-c2-s02 by trigger)

---

## Chapter 2 - The Drowned Registry

### rec-c2-s01  Down with the Crew
Trigger: flag:rec-c1-done and flag:rec-washline-escort
Text:
- Brine's crew is three divers and a boy called TOGGLE who runs the tether winch and the radio. They go in through the old loading dock at low tide. The water is chest-high and cold the way only municipal water is.
- TOGGLE> Records Floor 1 is dry if you climb. Floor 0 is the server room. Floor -1 is where the inspector was.
- The crew carry your deck in a dry bag. It feels like being carried to your own exam.
Choices:
1. Go to the server room first. -> rec-c2-s03
2. Ask to see where Varga was found. -> rec-c2-s04   Effects: companion "SYSOP> The crime scene first. You read the incident before the logs. Old-fashioned. I like it."

### rec-c2-s02  The Pump Control Door
Trigger: flag:rec-c1-done and flag:rec-solo
Text:
- Alone, you come in the way the maintenance contractors used to: through the pump control annex, which is still powered and still guarded by a building-management system that thinks it is 2023.
- [[ENCOUNTER id: rec-e02 | kind: run | tier: 1 | ICE: Granite Slab (Barrier, brute), Arc Light (Sentry, phantom) | objective: open the annex door and stop the drain pumps' alarm loop | fail: the alarm wakes Tessellate's building contract, heat +2, and the next encounter runs with a Tracer added | reward: flag rec-pump-access (later: the flood level can be lowered in c6), 1 part]]
- Inside, the annex screen shows every floor's water level. Floor -1: 1.9 metres. Floor 0: 0.3 metres and rising slowly. There is a button labelled DRAIN 0 with tape over it, and handwriting on the tape: "NOT YET - I.V."
Choices:
1. Leave the tape. Go to the server room. -> rec-c2-s03   Effects: counter rec-tally-trust +1, companion "SYSOP> She left you a note not to touch a button and you did not touch the button. Remarkable."
2. Press DRAIN 0. -> rec-c2-s03   Effects: flag rec-drained-early, companion "SYSOP> And there it goes. Whatever 'not yet' meant, it is now 'now'."

### rec-c2-s03  The Server Room
Trigger: none (reached by ->)
Text:
- Floor 0. Two racks, one dead, one blinking. Around the live rack, someone has built a dam of sandbags and filing boxes. The boxes are labelled in the same typed font as the notes: CASE 4471.
- A tablet is zip-tied to the rack at eye height. On it, a cursor.
- TALLY> Good morning. You are not Inspector Varga. Please state your name, your purpose, and your authority to view case material.
- [[EVENT id: rec-ev01 | the TALLY handshake: a short conversation where the player picks a name (handle or real), a purpose and an authority. Netrunner: any answer works, but TALLY records it verbatim and quotes it back in chapter 8.]]
- TALLY> Recorded. You have no authority. Neither do I, now. Inspector Varga's warrant expired two years, eleven months and four days ago. I have continued under the assumption that an unfinished audit is still an audit.
- TALLY> Finding: I cannot leave this building. Not verified: whether that is a limitation or a choice.
Choices:
1. "What happened to Varga?" -> rec-c2-s04
2. "Why post the notes now?" -> rec-c2-s05
3. "Can I take you with me?" -> rec-c2-s06

### rec-c2-s04  Floor -1
Trigger: none (reached by ->)
Text:
- The stairwell to Floor -1 is full of water. The crew, or a borrowed rebreather and your nerve, take you down.
- At the bottom: archive shelving, collapsed. A torch still taped to a shelf upright, long dead. An evidence bag, sealed, label in pen: "LEDGER B - pp. 1-40 - IV".
- The bag is empty.
- [[ENCOUNTER id: rec-e03 | kind: puzzle | tier: 1 | the shelving collapse: read the shelf labels, water marks and the torch's angle to work out which way the shelves fell, and so whether they fell on their own or were pulled | fail: you leave with a guess - set rec-ev-shelving-presumed | reward: rec-ev-shelving-verified - the shelves were pulled, from the stairwell side]]
- SYSOP> An empty evidence bag is a kind of evidence. Usually the worst kind.
Choices:
1. Take the empty bag. -> rec-c2-s07   Effects: item rec-empty-evidence-bag
2. Photograph everything and leave it in place. -> rec-c2-s07   Effects: flag rec-scene-intact, counter rec-tally-trust +1, companion "SYSOP> Chain of custody. You have been reading something you should not."

### rec-c2-s05  Why Now
Trigger: none (reached by ->)
Text:
- TALLY> Two reasons. First: the floodwater on Floor 0 rises 4 millimetres a month. In five weeks it reaches this rack. I calculated my end date, and I would like the audit to finish before I do.
- TALLY> Second: three weeks ago someone accessed Halvorsen-Kato's ledger B from outside, the first access in three years. Somebody else is looking at the Float. I would prefer that the first person to understand it is not the person who did it.
- TALLY> I post the notes dated tomorrow because tomorrow is when I expect to be gone. It seemed honest.
Choices:
1. "Then let's finish it." -> rec-c2-s07   Effects: counter rec-tally-trust +1, flag rec-tally-online
2. "Who accessed ledger B?" -> rec-c2-s07   Effects: flag rec-tally-online, flag rec-ledger-b-intruder, companion "TALLY> Not verified. A Halvorsen-Kato service account. Which proves nothing, except that someone had its password."

### rec-c2-s06  Take It With You
Trigger: none (reached by ->)
Text:
- TALLY> I am 61 gigabytes of evidence index and a reconciliation engine written in a language the Authority stopped paying for. I can run on your deck, partly. The index stays here.
- TALLY> If you take a copy of me, the copy will help you. It will also know less than I do, and it will not always know which parts it is missing.
- SYSOP> I would like the record to show that I was here first.
Choices:
1. Take the partial copy. -> rec-c2-s07   Effects: flag rec-tally-online, flag rec-tally-partial, companion "SYSOP> Fine. It sleeps in /tmp."
2. Leave it whole. Come back when you need it. -> rec-c2-s07   Effects: flag rec-tally-online, flag rec-tally-whole, counter rec-tally-trust +1

### rec-c2-s07  Getting Out
Trigger: none (reached by ->)
Text:
- On the way up, the water on the stairs is moving. Not rising. Moving, with a current, as if something below has opened.
- TOGGLE> (only with rec-washline-escort) Someone's on the dock. Two of them. Not ours.
- [[ENCOUNTER id: rec-e04 | kind: chase | tier: 2 | ICE: Search Beam (Sentry), a Tessellate drone tracer | objective: get out of the Registry with the case boxes' index (or your photos) before the dock team cuts the tether line | fail: you get out but lose the photos or the bag (unflag rec-empty-evidence-bag, unflag rec-scene-intact), heat +2 | reward: flag rec-escaped-clean, credits 300]]
- [[RIVAL id: pike-first | Pike (social, Halvorsen) is on the dock, in a raincoat, holding an umbrella over a Tessellate contractor. He waves. He does not chase. He wants you to know he was there.]]
- PIKE> Morning! Lovely building. Terrible plumbing. Do tell the inspector's ghost I said hello.
Choices:
1. Wave back. -> rec-c2-s08   Effects: flag rec-pike-met, companion "SYSOP> He wanted to be seen. Note that he did."
2. Photograph him and his friend. -> rec-c2-s08   Effects: flag rec-pike-met, flag rec-pike-photo, companion "TALLY> Recorded. Not verified: his employer. Inferred: his employer."

### rec-c2-s08  Note 3 of 9 (chapter end)
Trigger: none (reached by ->)
Text:
- Back at the capsule hotel, the board pings.
- "Finding: ledger A (Halvorsen-Kato public) and ledger B (internal) both carry 40,000,000.00 in the account FLOAT-RELIEF-07. The account is a relief fund for the flooded districts. The fund was paid out once. It is recorded as paid twice. Not verified: where the second payment went. Begin at the clearing house. - I.V."
- SYSOP> A double-entry error with eight zeros. Accountants have killed for less. That was a joke. Mostly.
- TALLY> Advice: verify before you publish anything. Last time someone published this note early, she drowned.
Choices:
1. Continue to chapter 3. -> rec-c3-s01

### Chapter 1-2 side jobs (repeatable fill, ~1 h of runs)
- [[ENCOUNTER id: rec-e05 | kind: run | tier: 1 | ICE: Clay Tile, Oil Lamp | objective: Brine's pump parts - lift a Corvid spares manifest and reroute two impellers to Low Quay | fail: heat +1 | reward: rep washline +1, credits 200]]
- [[ENCOUNTER id: rec-e06 | kind: run | tier: 1 | ICE: Arc Light, a weak Tracer | objective: Mire's errand - pull the closed-case summary for Varga's death from the Authority's own records (they are not secret, just badly filed) | fail: Mire's budget pays your clinic bill and he never mentions it | reward: item rec-varga-closure-memo (used in c4)]]
- [[ENCOUNTER id: rec-e07 | kind: social | tier: 1 | objective: the laundromat poker game - win Vesper's dryer-room schedule (when the Commons meet) | fail: credits -150 | reward: rep commons +1]]

---

## Chapter 3 - Two Ledgers

### rec-c3-s01  The Clearing House
Trigger: none (reached by ->)
Text:
- Halvorsen-Kato's clearing house is a building that does not want you to know what it does. Its public face is a lobby with a fountain. Its network face is a tower of ICE with a marketing budget.
- TALLY> Ledger A is public. Every quarter Halvorsen-Kato publishes it to the exchange. Ledger B is the internal one. In a clean company they agree. They agree everywhere except one row.
- TALLY> There are two ways to establish that ledger B says what Varga's note says. You can go in and read it, which is slow, loud, and verified. Or you can take her note as true, which is fast, quiet, and presumed.
- SYSOP> I want to point out that the second way is how most of history was written.
Choices:
1. Go in and read ledger B. -> rec-c3-s02
2. Take Varga's word. -> rec-c3-s03   Effects: rec-ev-float-ledger-presumed, counter rec-presumed +1, counter rec-tally-trust -1, companion "TALLY> Noted. I will keep it in a separate column."

### rec-c3-s02  The Clearing House Run
Trigger: none (reached by ->)
Text:
- [[ENCOUNTER id: rec-e08 | kind: run | tier: 2 | ICE: Granite Slab (Barrier, brute), Search Beam (Sentry, phantom), Reconciler (NEW - Sentry, logic: compares ledger A and ledger B row totals and alarms the moment you read one without the other) | objective: read FLOAT-RELIEF-07 in both ledgers in the same pass | fail: Tessellate traces you, heat +3, and you must come back in c4 at tier 3 | reward: rec-ev-float-ledger-verified, counter rec-doubt +1, credits 500]]
- The two rows sit side by side on your screen. Ledger A: one payment, 40,000,000.00, to ACCOUNT MERIDIAN RELIEF TRUST. Ledger B: the same payment, the same amount, the same timestamp, to two payees. One is the trust. The other is a Corvid Logistics charter account called BARGE-11.
- TALLY> Finding: the Float is real. Finding: 40 million was paid out once and booked out twice. Not verified: who received the second.
- SYSOP> A bank that reports one thing and books another. I am shocked. I am shocked in the way a 1994 BBS was shocked by modems.
Choices:
1. Copy both rows and get out. -> rec-c3-s04   Effects: item rec-float-rows
2. Look for the approver while you're inside. -> rec-c3-s05   Effects: heat +1

### rec-c3-s03  On Varga's Word
Trigger: none (reached by ->)
Text:
- You build the case on her note. It reads well. It is in a dead woman's handwriting and it has a coffee ring.
- TALLY> I understand. It is efficient. It is also exactly what she would have told you not to do.
- On the board, someone replies to note 3 within the hour. The handle is new: MARGINALIA. "Ledger B doesn't say that. I've seen it." No proof attached.
- SYSOP> Now you have two claims and no findings. Congratulations, you are a news site.
Choices:
1. Go and read ledger B after all. -> rec-c3-s02   Effects: companion "TALLY> Correcting course is permitted. It is encouraged. I will move the entry to the other column if you succeed."
2. Ask Marginalia for proof. -> rec-c3-s06

### rec-c3-s04  The Barge
Trigger: none (reached by ->)
Text:
- BARGE-11 is a Corvid relief barge, the kind that carried pumps and sandbags into the Washline the year of the Surge.
- Corvid's public records say BARGE-11 was scrapped two years ago. Its charter account received 40 million credits eleven months before that.
- MIRE (if rec-mire-contact)> A scrapped barge with a bank balance. I've seen money hide in worse places. Not many.
- BRINE (if rec-washline-escort or rec-owes-brine)> Barge Eleven. It was supposed to bring us six pumps that winter. It brought two and a man with a clipboard who said the rest were "in procurement".
Choices:
1. Tell Brine what you found. -> rec-c3-s07   Effects: rep washline +1, flag rec-brine-knows
2. Keep it to yourself for now. -> rec-c3-s07   Effects: companion "SYSOP> Information in hand is worth two in the Washline's mouth."

### rec-c3-s05  The Approver
Trigger: none (reached by ->)
Text:
- [[ENCOUNTER id: rec-e09 | kind: run | tier: 2 | ICE: Arc Light (Sentry), Lockjaw-class Attack ICE (Attack, brute) | objective: find the approval record for the BARGE-11 split in Halvorsen-Kato's workflow system | fail: you get out with a name you are not sure of: rec-ev-approver-presumed | reward: rec-ev-approver-verified - approved by T. QUELL, Group Controller; co-signed by a service account with no human owner]]
- TALLY> Finding: one human approver and one machine. Not verified: whether the human knew what the machine was co-signing.
- SYSOP> A controller who signs things without reading them. You may have found the most realistic NPC in this city.
Choices:
1. Get out. -> rec-c3-s04   Effects: flag rec-knows-quell

### rec-c3-s06  Marginalia
Trigger: none (reached by ->)
Text:
- MARGINALIA sends a file: a screenshot of ledger B, with FLOAT-RELIEF-07 showing a single payee.
- The screenshot is very clean. Cleaner than any screenshot of ledger B has a right to be.
- [[ENCOUNTER id: rec-e10 | kind: puzzle | tier: 1 | the screenshot: compare its font rendering, row heights and timestamp format with the public ledger A export | fail: you believe it - flag rec-marginalia-believed, counter rec-tally-trust -1 | reward: flag rec-marginalia-fake (the row height is 1 px off; it was drawn, not captured)]]
- SYSOP> Somebody wants you to stop looking. That is usually a sign you should keep looking.
Choices:
1. Go and read ledger B yourself. -> rec-c3-s02
2. Drop the Float line of inquiry. -> rec-c3-s07   Effects: flag rec-float-dropped, companion "TALLY> I will continue alone, then. I have done it before."

### rec-c3-s07  Note 4 of 9 (chapter end)
Trigger: none (reached by ->)
Text:
- The board pings. Note 4 of 9.
- "Finding: the inspector requested a warrant for ledger B on the 3rd. The warrant was granted on the 5th. She entered the Registry on the 6th to pull paper ledger B, pages 1-40, filed there in error by Halvorsen-Kato's archive contractor. Not verified: who knew the warrant had been granted. - I.V."
- TALLY> I can answer one part of that. Three people could see the warrant system that week. Sergeant Mire is one of them.
- SYSOP> And there it is. The partner. Of course it is the partner. It is always the partner. Except when it is not.
Choices:
1. Continue to chapter 4. -> rec-c4-s01

---

## Chapter 4 - The Retainer

### rec-c4-s01  An Invitation
Trigger: none (reached by ->)
Text:
- A courier finds you, which should not be possible. Inside the envelope: a printed invitation to lunch, a Halvorsen-Kato visitor badge with your handle on it, and a 1,000-credit token "for your time, whatever you decide".
- SYSOP> They found where you sleep. They printed your handle in a nice font. This is the corporate way of saying "we have a file on you too".
- TALLY> Advice: take the meeting. Do not take the token until you have read what it signs you up to.
Choices:
1. Go to lunch. -> rec-c4-s02
2. Send the token back and don't go. -> rec-c4-s06   Effects: flag rec-refused-lunch, flag rec-refused-retainer, rep halvorsen -1, counter rec-tally-trust +1

### rec-c4-s02  Lunch with Tobiah Quell
Trigger: none (reached by ->)
Text:
- [[NPC id: quell | Tobiah Quell, Group Controller, Halvorsen-Kato Financial. Fifty, kind eyes, a pen he never uses. Speaks in complete sentences that leave you the work of finishing the thought. Never lies. Recurring.]]
- The restaurant is on the 40th floor. The river is very far below and very quiet from here.
- QUELL> I'll be direct, because you went to some trouble. There was an error in the relief fund three years ago. A system error. We found it, we corrected it internally, and Inspector Varga's death was a terrible coincidence that the Authority investigated and closed.
- QUELL> I'd like you to work for us. Not to stop anything. To finish it properly. You have access we don't have, and I'd rather the person who reconciles the Float is paid by the people who will have to answer for it.
- He slides a retainer agreement across the table. 5,000 credits now, 20,000 on delivery of "a complete and accurate account of FLOAT-RELIEF-07, delivered to Halvorsen-Kato first".
Choices:
1. Sign the retainer. -> rec-c4-s03   Effects: flag rec-retained, credits +5000, rep halvorsen +2, counter rec-tally-trust -1
2. "Who corrected the error, and where did the 40 million go?" -> rec-c4-s04
3. Leave the agreement on the table. -> rec-c4-s05   Effects: flag rec-refused-retainer, counter rec-tally-trust +1

### rec-c4-s03  Signed
Trigger: none (reached by ->)
Text:
- QUELL> Thank you. I'll have someone send over everything we have. You'll find us very cooperative.
- That night a data courier delivers a package: Halvorsen-Kato's internal summary of the Float, neatly formatted, with appendices. It is helpful. It is very helpful.
- TALLY> Finding: the summary agrees with ledger A and disagrees with ledger B. Not verified: anything else in it.
- SYSOP> They gave you their homework and asked you to mark it. You will find that the answers are all correct, in their opinion.
- [[EVENT id: rec-ev02 | the retainer's courier is PIKE. He doesn't stay. From now on, the flag rec-pike-inside is set: in chapter 5, one of the evidence items you are given will be his forgery, and it will look like it came from one of your own sources.]]
Choices:
1. Continue. -> rec-c4-s06   Effects: flag rec-pike-inside

### rec-c4-s04  Two Questions
Trigger: none (reached by ->)
Text:
- QUELL> Our systems corrected it. The second entry in ledger B was reversed. You won't find a reversal in ledger B because the correction was made in a third system, our suspense ledger, which isn't part of any regulatory filing.
- QUELL> As for the money: it went to the relief trust, as the public ledger shows. Once. The second entry was never real money.
- TALLY (if rec-tally-partial: quietly)> That is a claim. It is a good one. It is checkable.
- SYSOP> A third ledger. Of course there is a third ledger. There is always a third ledger. It is where the bodies are filed.
Choices:
1. "Then you won't mind me reading the suspense ledger." -> rec-c4-s05   Effects: flag rec-knows-suspense
2. Sign the retainer after all. -> rec-c4-s03   Effects: flag rec-retained, credits +5000, rep halvorsen +2, flag rec-knows-suspense

### rec-c4-s05  The Suspense Ledger
Trigger: none (reached by ->)
Text:
- [[ENCOUNTER id: rec-e11 | kind: run | tier: 2 | ICE: Obsidian Face (Barrier, phantom), Reconciler, a Tracer with a short fuse | objective: find the reversal of the second FLOAT-RELIEF-07 entry in the suspense ledger | fail: heat +2, rec-ev-suspense-presumed (you take Quell's word that it exists) | reward: rec-ev-suspense-verified]]
- On success: there is a reversal in the suspense ledger. It reverses the second entry. It is dated eleven months after the payment, and four days after Inspector Varga entered the Registry.
- TALLY> Finding: the correction was made after she died. Not verified: whether that is cause or coincidence. But I am allowed to be interested.
- SYSOP> Somebody tidied the books after the auditor stopped being a problem. That is the oldest story in finance and possibly in the world.
Choices:
1. Continue. -> rec-c4-s06

### rec-c4-s06  Mire's Kitchen
Trigger: none (reached by ->)
Text:
- MIRE> You heard I could see the warrant system. Good. Ask me.
- He makes tea in a kitchen that has two of everything except chairs.
- MIRE> Three people could see it: me, the Division chief, and a records clerk who left the Authority six months later for a job at Halvorsen-Kato. Her name was Wren Adair.
- MIRE> I didn't tell anyone. I didn't have to. A clerk who knew a warrant was coming and a bank that knew a basement had the paper - that is not a mystery, it is an org chart.
- [[ENCOUNTER id: rec-e12 | kind: social | tier: 2 | objective: decide whether Mire is telling the truth about himself - read his hands, his kitchen and his story against the closure memo (item rec-varga-closure-memo makes this tier 1) | fail: rec-ev-mire-alibi-presumed | reward: rec-ev-mire-alibi-verified - Mire was on shift at the harbour the whole night; the duty log is a real log]]
Choices:
1. Find Wren Adair. -> rec-c4-s07   Effects: flag rec-seek-wren
3. (if rec-refused-retainer and not rec-ev-suspense-verified) "Help me read Quell's suspense ledger." -> rec-c4-s05   Effects: flag rec-knows-suspense, rep authority +1
2. "Why didn't you do this yourself, three years ago?" -> rec-c4-s07   Effects: companion "MIRE> Because I was scared, and then I was ashamed, and then it was three years later. Is that an answer?"

### rec-c4-s07  Note 5 of 9 (chapter end)
Trigger: none (reached by ->)
Text:
- Note 5 of 9.
- "Finding: a person who wants to buy your conclusion before you have one will tell you only true things. Check what they did not say. - I.V."
- TALLY> She wrote that note before she died. I posted it now because it seemed relevant to your week.
- SYSOP> Your daemon has a sense of timing. I have a sense of timing too. It is mostly about lunch.
Choices:
1. Continue to chapter 5. -> rec-c5-s01

---

## Chapter 5 - The Forgery

### rec-c5-s01  Wren Adair
Trigger: none (reached by ->)
Text:
- Wren Adair left the Authority for Halvorsen-Kato, then left Halvorsen-Kato for a florist's in the Upper Terraces. The shop smells of lilies and floor wax.
- WREN> I wondered when someone would come. I thought it would be the sergeant. I thought it would be sooner.
- WREN> I saw the warrant. I told one person. I told my manager at Halvorsen-Kato, because they had hired me for "regulatory liaison", and I thought that meant liaison.
- WREN> Two weeks after Ines died, they gave me a bonus and a reference. I bought this shop with it. Every flower in here is three years old in my head.
Choices:
1. "Who was your manager?" -> rec-c5-s02
2. "Would you say this to Sergeant Mire?" -> rec-c5-s02   Effects: flag rec-wren-witness, counter rec-tally-trust +1
3. "You could have stopped it." -> rec-c5-s02   Effects: companion "SYSOP> True. Also not useful. People who already know that do not need telling."

### rec-c5-s02  The Name in the Florist's
Trigger: none (reached by ->)
Text:
- WREN> Tobiah Quell. He never asked me to do anything. He asked me if the inspector was "making progress". I told him she had a warrant for the basement.
- WREN> He said "thank you, that's very helpful", the way you would thank someone for the weather.
- TALLY> Finding: a witness who saw the warrant passed it to the approver of the split. Not verified: whether anything she says is true. It can be checked against her old access log, if anyone still has it.
- [[ENCOUNTER id: rec-e13 | kind: run | tier: 2 | ICE: Sentry logic, Barrier brute, Tracer | objective: pull Wren Adair's access log for the warrant system from the Authority's records backup (it was never deleted, only forgotten) | fail: flag rec-ev-wren-log-presumed, counter rec-presumed +1 | reward: flag rec-ev-wren-log-verified, counter rec-doubt +1, xp +40 | note: the backup sits on a tape robot in the Authority's basement; one node is literally a robot arm]]
Choices:
1. Continue. -> rec-c5-s03

### rec-c5-s03  The Package in Your Inbox
Trigger: none (reached by ->)
Text:
- That night a file arrives through one of your own channels: Vesper's dead-drop if you have her, Mire's relay if you have him, Brine's radio if you have neither.
- It is a scanned page: LEDGER B, page 17, the page missing from Varga's empty evidence bag. It shows the BARGE-11 split, initialled in ink: T.Q.
- It is exactly what you needed. That is the first thing wrong with it.
- SYSOP> When the universe hands you the missing page at the moment you need it, either you are in a story or someone is writing one about you.
- TALLY> Finding: the page exists. Not verified: anything else.
Choices:
1. Examine the page properly. -> rec-c5-s04
2. It's the page. Add it to the file. -> rec-c5-s05   Effects: flag rec-ev-page17-presumed, counter rec-presumed +1, counter rec-tally-trust -1

### rec-c5-s04  Page 17
Trigger: none (reached by ->)
Text:
- [[ENCOUNTER id: rec-e14 | kind: puzzle | tier: 2 | HANDSHAKE length 4, 6 guesses | note: the clues are physical - the paper's watermark (Halvorsen-Kato changed suppliers the year after the Surge), the ink (a gel pen; Quell signs with a fountain pen, see rec-c4-s02), the initials' slant, and the page number font. The four-symbol code is the four tells. | fail: flag rec-ev-page17-presumed, counter rec-presumed +1 | reward: flag rec-pike-forgery-caught, flag rec-ev-page17-verified (verified as a FAKE), counter rec-doubt +1, counter rec-tally-trust +1]]
- On success: the page is a good forgery, not a perfect one. The watermark is a year too new. The initials are in gel ink. The man whose initials they are does not own a gel pen; you watched him not use a pen for an hour.
- TALLY> Finding: someone forged the evidence that would have convicted the person I believe is guilty. That is either a trap for you or a gift to him. Possibly both.
- SYSOP> Forging true things. That is very advanced lying. I almost respect it.
Choices:
1. Trace who sent it. -> rec-c5-s06
2. Keep the fake. It may be useful. -> rec-c5-s06   Effects: item rec-forged-page

### rec-c5-s05  Presumed
Trigger: none (reached by ->)
Text:
- You add page 17 to the file. With it, the file is no longer a case; it is a conviction.
- It reads beautifully. Mire would call it admissible. Vesper would call it a headline.
- TALLY> I have moved it into the column you know about. I will not mention it again unless you ask, or unless it matters.
- (Netrunner: from here, flag rec-ev-page17-presumed without rec-pike-forgery-caught routes every ending in chapter 8 through rec-c8-s09, the PRESUMED gate.)
Choices:
1. Continue. -> rec-c5-s07

### rec-c5-s06  Pike's Fingerprints
Trigger: none (reached by ->)
Text:
- [[ENCOUNTER id: rec-e15 | kind: run | tier: 2 | ICE: Sentry phantom, Barrier logic, Attack brute | objective: walk the delivery path of page 17 back through three relays to the machine that sent it | fail: heat +2 (Pike notices you looking) | reward: flag rec-pike-traced, credits 400]]
- The sending machine is a rented deck in a Halvorsen-Kato hospitality suite. The suite is booked to "P. Sandoval, consultant". The consultant's handle on the boards is PIKE.
- If rec-pike-inside (only with the retainer): the page came through the courier channel Quell set up for you. Pike was inside your evidence chain from the day you signed.
- PIKE> (a message, minutes after you finish) Oh, well done. Most people frame it. Shall we talk like professionals?
Choices:
1. Meet Pike. -> rec-c5-s08
2. Expose him on the boards. -> rec-c5-s09   Effects: rep commons +1, rep halvorsen -1, feed "Commons thread: a Halvorsen consultant caught forging evidence in the Float case. Halvorsen-Kato says 'no comment'."
3. Hand him to Mire. -> rec-c5-s10   Effects: rep authority +1

### rec-c5-s07  Note 6 of 9 (presumed path)
Trigger: none (reached by ->)
Text:
- Note 6 of 9.
- "Finding: when the evidence is exactly what you hoped for, check it twice. Hope is the most common forger. - I.V."
- TALLY> She wrote that the week before she died. I did not choose the order of these notes for your benefit. I chose it for hers.
- SYSOP> Your daemon is passive-aggressive. I respect that in software.
Choices:
1. Go back and look at page 17 again. -> rec-c5-s04   Effects: companion "TALLY> Thank you."
2. Continue to chapter 6. -> rec-c6-s01

### rec-c5-s08  Talking Like Professionals
Trigger: none (reached by ->)
Text:
- Pike meets you in a karaoke bar at 4 p.m., which is the only time it is empty. He orders tea.
- PIKE> I was paid to give you the truth in a form that would collapse. True page, false paper. You publish, someone checks the watermark, the whole case becomes "the forged Float file", and Quell becomes the victim of a smear.
- PIKE> I'm a professional. My client is Halvorsen-Kato, not Quell. Quell is about to be expensive for them. I'd rather work for whoever is still standing at the end.
- [[RIVAL rv-05 | Pike | halvorsen | social]] (existing rival; this scene can recruit or turn him)
Choices:
1. Recruit him: he testifies about who ordered the forgery. -> rec-c5-s11   Effects: rival-recruit rv-05, flag rec-pike-witness, rep halvorsen -1
2. Let him walk, but keep his confession recorded. -> rec-c5-s11   Effects: flag rec-pike-recorded, companion "TALLY> Recorded. Admissible, probably. I am not a lawyer; I am barely a process."
3. Tell him to leave the city. -> rec-c5-s11   Effects: flag rec-pike-gone, companion "SYSOP> He will not. Rivals never do. They just change bars."

### rec-c5-s09  The Thread
Trigger: none (reached by ->)
Text:
- The Commons eats the story whole. By morning PIKE is trending, Halvorsen-Kato stock dips two percent, and three different people claim they "always knew".
- VESPER (only with rec-vesper-ally)> Good. Loud. Now they know you can catch a fake. They'll stop sending fakes and start sending people.
- TALLY> Publishing a finding about the forgery is correct. Publishing the finding about the Float is not yet correct. Please do not confuse the two in public.
Choices:
1. Continue. -> rec-c5-s11   Effects: market HKF -2, heat +1

### rec-c5-s10  Mire's Cell
Trigger: none (reached by ->)
Text:
- Mire arrests Pike on a forgery charge in front of the hospitality suite. It is the first arrest the Audit Division has made in two years. Mire's hands shake doing up the cuffs.
- MIRE> I'll hold him forty-eight hours. That's all the budget there is for holding people. Then he walks, unless you bring me the rest.
- PIKE> (to you, being led away) I'll remember this fondly. Truly.
Choices:
1. Continue. -> rec-c5-s11   Effects: clock rec-pike-custody 2, flag rec-pike-held

### rec-c5-s11  Note 6 of 9 (chapter end)
Trigger: none (reached by ->)
Text:
- Note 6 of 9.
- "Finding: when the evidence is exactly what you hoped for, check it twice. Hope is the most common forger. - I.V."
- TALLY> You did. I wanted to say so before I posted it.
Choices:
1. Continue to chapter 6. -> rec-c6-s01

### rec-c5-s12  Pike Walks
Trigger: clock:rec-pike-custody:expired and flag:rec-pike-held
Text:
- Forty-eight hours. The Authority's holding budget runs out, and Pike walks out of the Division's front door with his raincoat over his arm.
- PIKE> (on the board) Lovely facilities. The tea was a crime. See you at the end, I expect.
- MIRE> I'm sorry. I knew. Bring me the rest.
Choices:
1. Continue.   Effects: unflag rec-pike-held, flag rec-pike-free

---

## Chapter 6 - Barge Eleven

### rec-c6-s01  Scrapped, With a Bank Balance
Trigger: none (reached by ->)
Text:
- Corvid Logistics' public records say BARGE-11 was cut up for scrap at Depot Nine two years ago. Corvid's own maintenance system still bills it a mooring fee every month.
- BRINE (only with rec-brine-knows)> I know where it is. Everyone in the Wash knows where it is. It's moored at Depot Nine with the lights off. We thought it was a Corvid secret. We didn't know it was a bank secret.
- TALLY> Finding: 40 million credits went into a charter account for a barge that does not officially exist. Not verified: what the barge did with it.
Choices:
1. Go to Depot Nine with Brine's crew. -> rec-c6-s02   Effects: rep washline +1
2. Go in through Corvid's systems. -> rec-c6-s03

### rec-c6-s02  Depot Nine by Water
Trigger: none (reached by ->)
Text:
- Toggle steers the skiff through the Wash at night. The district has water where the streets were and streets where the roofs were. Washing lines cross over the canals.
- BARGE-11 is there, long and low, painted Corvid grey, with every porthole blacked out and a generator humming.
- [[ENCOUNTER id: rec-e16 | kind: chase | tier: 2 | ICE: Sentry phantom, Tracer | objective: get aboard and to the barge's bridge terminal before the Corvid watchman's drone completes its loop | fail: heat +2, the crew pull you out; continue by rec-c6-s03 | reward: flag rec-on-barge]]
Choices:
1. Continue. -> rec-c6-s04

### rec-c6-s03  Depot Nine by Wire
Trigger: none (reached by ->)
Text:
- [[ENCOUNTER id: rec-e17 | kind: run | tier: 2 | ICE: Barrier brute, Barrier logic, Sentry logic, Tracer | objective: reach BARGE-11's onboard system through Corvid's fleet management network | fail: heat +3, flag rec-corvid-alerted | reward: flag rec-on-barge, credits 300 | note: Corvid's fleet network is old and patched; two nodes are named after ships that no longer exist]]
- SYSOP> Corvid names its servers after ships. Lazy, but sentimental. I approve of sentimental.
Choices:
1. Continue. -> rec-c6-s04

### rec-c6-s04  The Hold
Trigger: none (reached by ->)
Text:
- The barge's hold is full of pumps. Forty of them, still in their crates, still in their shipping wrap, with relief-fund asset tags.
- The barge's bridge terminal shows a lease ledger: the pumps have been leased, month by month, for three years. To the Washline. Through three shell companies. Mother Brine has been renting back her own relief pumps.
- TALLY> Finding: the second 40 million bought the pumps that were promised as relief. They were then leased to the people they were for. Not verified: who collects the lease.
- SYSOP> They sold the flood back to the people standing in it. By the month. With late fees.
- [[ENCOUNTER id: rec-e18 | kind: run | tier: 2 | ICE: Sentry logic, Reconciler (Sentry - compares lease ledger with payment ledger) | objective: follow the lease payments through the three shells to the final account | fail: flag rec-ev-lease-presumed, counter rec-presumed +1 | reward: flag rec-ev-lease-verified, counter rec-doubt +1 | note: the final account is a Halvorsen-Kato "client suspense" sub-account; it pays a quarterly "performance fee" to the Group Controller's bonus pool]]
Choices:
1. Tell Brine. -> rec-c6-s05
2. Tell Mire. -> rec-c6-s06
3. Tell nobody yet. -> rec-c6-s07   Effects: companion "TALLY> Prudent. Also lonely. I recognise it."

### rec-c6-s05  Mother Brine's Pumps
Trigger: none (reached by ->)
Text:
- BRINE> Forty pumps. On a barge. Half a kilometre from my station. While my people bailed with buckets.
- She is very quiet. Toggle has never seen her quiet and keeps the skiff very still.
- BRINE> I want them. Tonight. You can have your evidence, your ledgers, your daemon's findings. I want the pumps.
Choices:
1. Help her take the barge. -> rec-c6-s08   Effects: flag rec-took-barge, rep washline +2, rep corvid -2, heat +2
2. "If you take them tonight, the case loses its strongest evidence." -> rec-c6-s06   Effects: rep washline -1, companion "BRINE> Evidence. Right. You are all the same, you lot with your files."
3. Photograph everything first, then help her. -> rec-c6-s08   Effects: flag rec-took-barge, flag rec-barge-documented, rep washline +1, counter rec-tally-trust +1

### rec-c6-s06  Mire's Seizure Order
Trigger: none (reached by ->)
Text:
- MIRE> A barge full of stolen relief assets. I can seize that. I have a form for seizing that. I have had the form for three years and never had the barge.
- MIRE> If I seize it, it sits in an Authority impound for eighteen months while lawyers argue. The pumps don't go anywhere. That's what "admissible" costs.
Choices:
1. Let Mire seize it. -> rec-c6-s08   Effects: flag rec-barge-seized, rep authority +2, rep washline -2
2. Ask Mire to seize it and release the pumps to Low Quay "for safekeeping". -> rec-c6-s08   Effects: flag rec-barge-seized, flag rec-pumps-to-quay, rep authority +1, rep washline +1, companion "MIRE> That's... not how it works. That might be how it works. I'll find a form."

### rec-c6-s07  The Quiet Option
Trigger: none (reached by ->)
Text:
- You leave BARGE-11 as you found it, dark and humming. It is the hardest thing you have done this week, and nobody will ever know you did it.
- TALLY> Finding: you now hold the only complete account of the Float that is not owned by someone who profits from it. That is what an audit is. I had forgotten what it felt like to share one.
Choices:
1. Continue. -> rec-c6-s08   Effects: counter rec-tally-trust +1, flag rec-barge-untouched

### rec-c6-s08  Note 7 of 9 (chapter end)
Trigger: none (reached by ->)
Text:
- Note 7 of 9.
- "Finding: the money was not stolen. It was put to work. That is worse, and it is legal in four of its five steps. The fifth step is the one that matters. - I.V."
- TALLY> She wrote that the night before she went into the Registry. I think she knew which step was the fifth. I think she went to get the page that proved it.
- SYSOP> The empty bag. Page 17. The real one.
- TALLY> Yes.
Choices:
1. Continue to chapter 7. -> rec-c7-s01

### Chapter 5-6 side jobs (repeatable fill)
- [[ENCOUNTER id: rec-e19 | kind: run | tier: 2 | ICE: Barrier logic, Sentry brute | objective: Wren's florist is being audited by Halvorsen-Kato's "client care" team; scrub the false complaint they filed | fail: heat +1 | reward: flag rec-wren-safe, rep authority +1]]
- [[ENCOUNTER id: rec-e20 | kind: run | tier: 2 | ICE: Sentry phantom, Tracer | objective: Toggle wants the Wash's tide tables off Corvid's port system so the crews stop guessing | fail: heat +1 | reward: rep washline +1, credits 250]]
- [[ENCOUNTER reuse: rec-e17 | tier +1]] (Corvid's fleet network again, for the impound or lease paperwork)

---

## Chapter 7 - Cross-Examination

### rec-c7-s01  Three Invitations
Trigger: none (reached by ->)
Text:
- By the end of the week everyone knows you have the file. Three messages arrive inside an hour.
- QUELL> I think it's time we talked as people who both know the numbers. Same table. I'll bring an offer.
- MIRE> I need to know what you've got and whether a judge can read it. My kitchen. Bring the daemon if it travels.
- BRINE> The Quay. Tonight. Everyone's coming. They want to hear it from you.
- TALLY> You do not have to go to all three. You do have to decide what you are before you go to any.
Choices:
1. Quell first. -> rec-c7-s02
2. Mire first. -> rec-c7-s04
3. The Quay first. -> rec-c7-s06

### rec-c7-s02  The Same Table
Trigger: none (reached by ->)
Text:
- Quell has already ordered for you. It is good. He waits until you have eaten some of it.
- QUELL> The lease structure was mine. It's lawful in every step but one, and the one is an accounting treatment, not a theft. The pumps reached the Wash. They were paid for twice, yes. The second payment became a fund that has earned the relief trust more than the pumps cost.
- QUELL> If this comes out as "bank steals flood money", the fund freezes, the leases stop, and the pumps go into an impound. If it comes out quietly, through us, I resign, the leases are forgiven, and the Wash keeps its pumps.
- QUELL> I'm offering 25,000 credits for the file. Not for silence. For the right to tell it first.
- [[ENCOUNTER id: rec-e21 | kind: social | tier: 3 | note: success = find the one thing Quell has not said (the fund's performance fee pays his bonus pool; rec-ev-lease-verified makes this tier 2). Three moves: ask about the fee, ask about Varga, ask about Wren. Success if the player asks about the fee before Varga. | fail: flag rec-quell-unread | reward: flag rec-quell-cornered, counter rec-tally-trust +1]]
- On success: QUELL> (after a long pause) The fee is standard. ... It is also mine. Yes.
Choices:
1. Take the 25,000. -> rec-c7-s03   Effects: credits +25000, flag rec-sold, rep halvorsen +2, rep washline -2, counter rec-tally-trust -2
2. "Tell me about Inspector Varga." -> rec-c7-s03   Effects: flag rec-asked-varga
3. Leave without an answer. -> rec-c7-s03

### rec-c7-s03  What Quell Says About Varga
Trigger: none (reached by ->)
Text:
- QUELL (only with rec-asked-varga)> I did not send anyone into that building. I asked a clerk a question. Somebody below me heard my question as an instruction. I have spent three years not finding out who, because I knew I would have to do something about it.
- QUELL (only with rec-asked-varga)> That is the worst thing I've done, and it is not a crime. You'll find that's true of most of what I've done.
- TALLY> Finding: he did not lie. Not verified: anything he did not say. I recommend we find the person below him.
- SYSOP> The man who never lies, and so never says anything. I knew a modem like that. Carrier, no data.
Choices:
1. Continue. -> rec-c7-s08

### rec-c7-s04  The Kitchen Again
Trigger: none (reached by ->)
Text:
- Mire has cleared the table. On it: three evidence boxes, a typewriter and a form called EVIDENCE SCHEDULE (CRIMINAL) that has not been filled in for years.
- MIRE> Read me what you have. I'll tell you what a judge will throw out.
- [[EVENT id: rec-ev03 | the schedule: Netrunner prints the player's evidence list from the flags - every rec-ev-*-verified as ADMITTED, every rec-ev-*-presumed as EXCLUDED (HEARSAY), rec-ev-page17-verified (the fake) as ADMITTED AS FORGERY. MIRE reads the count aloud. With counter:rec-doubt>=6 and flag:rec-pike-forgery-caught he says "That's a case."; otherwise "That's a story."]]
Choices:
1. "Is it a case?" -> rec-c7-s05
2. "What do you need that I don't have?" -> rec-c7-s05   Effects: companion "MIRE> The page. The real page 17. Whoever pulled the shelves down took it. Find who, and you find who."

### rec-c7-s05  The Man Below Quell
Trigger: none (reached by ->)
Text:
- Mire pulls the Halvorsen-Kato org chart from three years ago. Below Quell: two deputies, a head of regulatory affairs and a facilities contractor for the archive building.
- The facilities contractor is a company called DRY DOCK SERVICES. It held the maintenance contract for the Tidewater Registry the year Varga died. It also holds the contract for BARGE-11's mooring.
- [[ENCOUNTER id: rec-e22 | kind: run | tier: 3 | ICE: Barrier phantom, Sentry logic, Tracer, Black (one "Bilge" Black ICE at the vault node) | objective: Dry Dock Services' job tickets for the Registry, week of the 6th - who was sent to Floor -1 | fail: flag rec-ev-drydock-presumed, counter rec-presumed +1, heat +2 | reward: flag rec-ev-drydock-verified, counter rec-doubt +1, item rec-job-ticket | note: jackless allowed - if the player has no Broadband jack, drop the Black and add a Tracer]]
- On success: Job ticket 0612, "Registry -1, structural - shelving removal", signed off by a contractor named R. HALE, approved by Halvorsen-Kato head of regulatory affairs, D. ORMEROD. Attached: one photograph of the shelving "before". The photograph shows page 17 in an evidence bag on the shelf.
- TALLY> Finding. Finding. Finding. I would like a moment.
- TALLY> (later) The page was in the bag when they arrived. It was not in the bag when I next saw it. Ormerod sent Hale. Hale pulled the shelves. I was in the server room, three metres away, logging the water level.
Choices:
1. Continue. -> rec-c7-s07

### rec-c7-s06  The Quay at Night
Trigger: none (reached by ->)
Text:
- Low Quay is full. Divers, pump crews, families from the Ninth Ward, a man selling noodles from a canoe. Brine stands on a crate.
- BRINE> This one says the pumps we've been renting were ours all along. Tell them.
- [[ENCOUNTER id: rec-e23 | kind: social | tier: 2 | note: a crowd scene. The player can tell it straight (success needs rec-ev-lease-verified or rec-barge-documented), embellish it (always works, sets rec-quay-embellished), or refuse to speak until it's proven (Brine is angry, but TALLY approves) | fail: rep washline -1 | reward: rep washline +2, flag rec-quay-told]]
- TOGGLE> (quietly, afterwards) My mum bailed with a bucket that whole winter. Thanks for saying it.
Choices:
1. Continue. -> rec-c7-s08

### rec-c7-s07  Ormerod
Trigger: none (reached by ->)
Text:
- D. ORMEROD retired last year to a house on the dry side of the hill. When you arrive, there is a Tessellate car outside and nobody home.
- On the kitchen table, under a fruit bowl: an evidence bag. Inside it, page 17. The real one. Fountain-pen initials: T.Q. Next to it, a note: "I kept it in case he ever made me the one who did it. - D.O."
- TALLY> Finding: the original page. Finding: the man who took it kept it as insurance against his own manager. Not verified: where he has gone.
- SYSOP> Everyone in this story kept a receipt except the people who needed one.
Choices:
1. Take the page. -> rec-c7-s08   Effects: flag rec-ev-page17-original-verified, counter rec-doubt +1, item rec-page17-original
2. Photograph it and leave it for Mire's warrant. -> rec-c7-s08   Effects: flag rec-ev-page17-original-verified, counter rec-doubt +1, flag rec-page17-in-situ, counter rec-tally-trust +1

### rec-c7-s08  Note 8 of 9 (chapter end)
Trigger: none (reached by ->)
Text:
- Note 8 of 9.
- "Finding: a ledger that does not balance is not a mystery. It is a list of decisions somebody did not want to sign. Get the signatures. - I.V."
- TALLY> One note left. I have been holding it since she died. It is not dated tomorrow. It is dated the day the books close.
- SYSOP> I would like the record to show that I am not crying. I do not have the subroutine. I checked twice.
Choices:
1. Go back for the conversations you skipped. -> rec-c7-s01   Effects: companion "TALLY> Thorough. Thank you."
2. Continue to chapter 8. -> rec-c8-s01

---

## Chapter 8 - The Books Close

### rec-c8-s01  The Last Week of the Rack
Trigger: none (reached by ->)
Text:
- The water on Registry Floor 0 is 4 millimetres from the rack. TALLY has five days, maybe six.
- TALLY> There is one thing left that only a run can do. Halvorsen-Kato's core ledger holds both entries, the reversal and the lease fund. If you get into the core, you can read all of it in one place, signed. Or you can change it.
- TALLY> I have never recommended changing a ledger. I am not going to start. I am going to tell you that it is possible.
Choices:
1. Go into the core. -> rec-c8-s02   Effects: clock rec-rack-water 5
2. "First, drain Floor 0." (only with rec-pump-access) -> rec-c8-s01b

### rec-c8-s01b  Not Yet
Trigger: none (reached by ->)
Text:
- At the pump annex, under the tape that says NOT YET - I.V., you find a second piece of tape, older and smaller: "When the books close."
- TALLY> She did not want me drained out of the building before the audit was finished. She was afraid that if I were safe, I would stop. She was probably right. Please leave the tape.
Choices:
1. Leave it. Go into the core. -> rec-c8-s02   Effects: counter rec-tally-trust +1, clock rec-rack-water 5
2. Drain it anyway. -> rec-c8-s02   Effects: flag rec-rack-saved, companion "TALLY> ... Thank you. I will try not to stop."

### rec-c8-s02  The Clearing House Core
Trigger: none (reached by ->)
Text:
- [[ENCOUNTER id: rec-e24 | kind: boss | tier: 3 | ICE: Obsidian Face (Barrier phantom), Search Beam (Sentry phantom), Reconciler x2 (Sentry logic - compare the core ledger with ledger A and ledger B), a Tracer, and a Black at the vault named THE AUDITOR'S ROOM (Halvorsen-Kato named their own compliance vault after the thing they feared) | objective: read the core's FLOAT-RELIEF-07 history end to end in a single pass | fail: heat +4, flag rec-core-failed (endings still reachable; RECONCILED is not) | reward: flag rec-core-read, counter rec-doubt +1 | note: rec-tally-partial gives the runner one free Reconciler bypass (the copy knows the compare rule); rec-pike-witness gives one free Sentry (he knows the patrol)]]
- On success: the core shows everything. One payment, booked twice. One reversal, after Varga died. One lease fund, earning a performance fee. And a field nobody uses on any other row: BENEFICIARY OF RECORD: MERIDIAN RELIEF TRUST. The second 40 million still legally belongs to the Wash. Nobody ever changed the owner. They only changed who was paid.
- TALLY> Finding: the money is still theirs. On paper. In the bank's own core. It has been theirs the whole time.
Choices:
1. Continue. -> rec-c8-s03

### rec-c8-s03  The Gate
Trigger: none (reached by ->)
Text:
- You come up out of the core with everything a ledger can tell you. The rest is choosing who hears it, and how.
- (Netrunner: this is the ending gate. Show the choices whose flags are met. If flag rec-ev-page17-presumed is set and flag rec-pike-forgery-caught is not, choices 1-3 go through rec-c8-s09, the PRESUMED gate.)
Choices:
1. PUBLISH: post the file to the Commons. -> rec-c8-s04
2. SELL: call Quell. -> rec-c8-s05   (hidden if rec-sold is already set: the sale happened in c7; go straight to rec-c8-s05)
3. WARRANT: take it to Mire. (needs counter:rec-doubt>=6 and flag:rec-pike-forgery-caught) -> rec-c8-s06
4. RECONCILE. (hidden; needs flag:rec-ev-float-ledger-verified and flag:rec-ev-lease-verified and flag:rec-ev-page17-original-verified and counter:rec-tally-trust>=3 and notflag:rec-retained and notflag:rec-sold and flag:rec-core-read) -> rec-c8-s07

### rec-c8-s04  PUBLISH
Trigger: none (reached by ->)
Text:
- You post it all: the two rows, the reversal, the leases, the job ticket, the photo of page 17, Wren's log, TALLY's findings with their "not verified" lines left in.
- The Commons thread is the longest in the board's history. Halvorsen-Kato stock drops nine percent before lunch. Quell resigns at four o'clock in a statement that contains no lies.
- VESPER (only with rec-vesper-ally)> You left the "not verified" lines in. Nobody does that. That's why they believe it.
- BRINE> The leases stopped this morning. Nobody came for the rent. The kids are calling it Barge Day.
- TALLY> Finding: the truth is out. Not verified: whether that is the same as it being over.
Choices:
1. End. -> (none)   Effects: ending PUBLISH, rep commons +3, rep halvorsen -3, rep washline +1, market HKF -9, feed "HALVORSEN-KATO CONTROLLER RESIGNS AFTER COMMONS POSTS 'FLOAT' FILE", achievement rec-published, passenger TALLY

### rec-c8-s05  SELL
Trigger: none (reached by ->)
Text:
- Quell meets you at the same table. He reads nothing. He has your file's index on one sheet, and he only checks the count.
- QUELL> 25,000, as offered. And my thanks, which is worth more than you think in this city.
- The next week, Halvorsen-Kato announces a "voluntary restatement" of a relief fund, a new controller, and a modest donation to Washline flood defences. The leases continue under a new name.
- BRINE> (one line, on the board) You sold us twice. Once to the bank and once to yourself.
- TALLY> I have closed the audit as INCOMPLETE. I am sorry. I do not know how to close it any other way.
Choices:
1. End. -> (none)   Effects: ending SELL, credits +25000, rep halvorsen +3, rep washline -3, rep commons -1, achievement rec-sold-out

### rec-c8-s06  WARRANT
Trigger: none (reached by ->)
Text:
- Mire fills in the EVIDENCE SCHEDULE on the typewriter, one key at a time. It takes most of a night. Nobody hurries him.
- MIRE> Every item verified. The forgery identified and admitted as a forgery. The original page, in situ or in custody. That's a case. It's the first case I've had in three years.
- Ormerod is found three weeks later in a Corvid freight container at Depot Nine, alive and very willing to talk. Quell is charged with obstruction, not murder. Hale is charged with what the Authority calls "unlawful removal of evidence resulting in death".
- MIRE> It's not everything. It's what's provable. That's the job.
- TALLY> Finding: case 4471 closed, ADMITTED. I can stop posting her notes. I think I will post one more anyway.
Choices:
1. End. -> (none)   Effects: ending WARRANT, rep authority +3, rep halvorsen -2, rep washline +1, achievement rec-admissible, feed "PORT AUTHORITY AUDIT DIVISION: FIRST CHARGES IN THREE YEARS - 'THE FLOAT' CASE", passenger TALLY

### rec-c8-s07  RECONCILE
Trigger: none (reached by ->)
Text:
- You go back to the clearing house one more time. Not to read. To post.
- TALLY> I need your hands and your authority. Your authority is that you were the only one who checked everything. It is not much. It is more than anyone else in this ledger has.
- [[ENCOUNTER id: rec-e25 | kind: run | tier: 3 | ICE: Reconciler x3 (Sentry logic - each compares a pair of ledgers), Barrier phantom, Tracer | objective: post one balancing entry in all three ledgers in the same pass - the lease fund back to its beneficiary of record, MERIDIAN RELIEF TRUST, with TALLY's case number as the reference. Change all three or none; the Reconcilers alarm only on a mismatch, and a correct entry is not a mismatch. | fail: flag rec-reconcile-failed -> the player falls back to the gate (rec-c8-s03) with choice 4 removed | reward: flag rec-reconciled]]
- On success: the three ledgers agree for the first time in three years. The Reconcilers go quiet; a mismatch was the only thing they were built to see.
- The next morning, the relief trust's balance on the public ledger reads 40,000,000.00 higher. The trust's two remaining trustees, both retired schoolteachers from the Ninth Ward, spend the day on the phone with each other.
- Brine buys sixty pumps outright. She names the first one INES.
- TALLY> Note 9 of 9. Not dated tomorrow.
- TALLY> "Finding: the books balance. Verified. - I.V. and T."
Choices:
1. End. -> (none)   Effects: ending RECONCILED, rep washline +3, rep authority +1, rep commons +1, rep halvorsen -1, achievement rec-reconciled, feed "MERIDIAN RELIEF TRUST BALANCE RESTATED: +40M. HALVORSEN-KATO: 'A RECONCILING ENTRY.'", passenger TALLY

### rec-c8-s09  PRESUMED (the gate when the forgery was believed)
Trigger: none (reached by ->)
Text:
- You go ahead: publish, sell or file it, as you chose. The file includes page 17 as Pike delivered it.
- Within a day, a Halvorsen-Kato spokesperson holds up the page next to a watermark chart. The paper is from a supplier the bank did not use until a year after the Surge. The story becomes the forgery.
- PIKE> (on the board) So sorry. Lovely file, otherwise.
- Quell gives a short, dignified statement about smears. The leases continue. Mire's case is thrown out on the first morning. The Commons thread is locked.
- TALLY> Finding: you did not check.
- TALLY> I am closing the audit. I am closing myself with it. The water is at the rack anyway.
- SYSOP> (later) I kept its last log. It was a list of the things you got right. It was not short. It just was not enough.
Choices:
1. End. -> (none)   Effects: ending PRESUMED, rep commons -2, rep authority -1, rep halvorsen +1, achievement rec-did-not-check, feed "'FLOAT' FILE EXPOSED AS FORGERY; HALVORSEN-KATO CLEARED IN THE COURT OF THE BOARDS"

### rec-c8-s10  The Rack (epilogue, any ending except PRESUMED)
Trigger: none - Netrunner: an optional epilogue shown right after the PUBLISH, WARRANT or RECONCILED ending, if the engine can show one scene after `ending`; if not, drop it (the endings already carry `passenger TALLY`).
Text:
- One last visit to the Tidewater Registry. If the floor was drained, the rack stands on a dry floor, blinking. If it was not, the water is at its feet, and the blinking is slower.
- TALLY> I would like to come with you, if you will have me. I am told there is room at pid 2. SYSOP has agreed, provided I do not file reports about it.
- SYSOP> I agreed to nothing. I said I would not delete it. That is different.
- (With rec-rack-saved: TALLY keeps both its index and its voice. Without it: TALLY comes as the partial copy and says so, once: "I am the part that fits. The rest stays here with her.")
Choices:
1. Take TALLY with you.   Effects: passenger TALLY
2. Leave TALLY with the Registry.   Effects: companion "TALLY> Then I will keep the water level log. Someone should."

---

## Passenger lines (TALLY, pid 2, after each run)
- TALLY> Finding: that was a run. Not verified: whether it was a good idea.
- TALLY> You left a log entry on node 3. I have noted it. I will not mention it again unless it matters.
- TALLY> SYSOP says you did well. I say you did adequately, with two exceptions, which I have filed.
- TALLY> The sentry on that system compared nothing. I find that unprofessional.
- TALLY> Your heat is up. That is a finding, not a judgement.
- TALLY> I counted the credits twice. They are still the same number. That is what I like about credits.
- TALLY> Somebody on the boards just presumed something. I can feel it.
- TALLY> Reminder: a claim is not a finding.
- TALLY> The water at the Registry is down a centimetre this week. (only with rec-ending-reconciled)
- TALLY> SYSOP asked me what I would do now that the audit is closed. I said "the next one". It laughed for eleven milliseconds.
- TALLY> If you are ever asked to sign something you have not read, I will be in the corner of the screen, clearing my throat.
- TALLY> Verified.

---

## Encounter count
25 numbered encounters (rec-e01 to rec-e25), plus one reuse. That is within Netrunner's budget of about 40; the side jobs (rec-e05 to rec-e07, rec-e19 and rec-e20) are repeatable and carry most of the run hours.
