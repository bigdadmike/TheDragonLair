# J7 - five side quests for Lantern Market (Dexter, 2026-11-23)

Same contract and same checks as SIDEQUESTS_DeepRacks.md. Prefixes lma to lme. District: Lantern Market (K2) - the night market under the
overpass; blankets, crates, no receipts; the black market, dealers, heat. Tier 1 to 2, all `jackless`. Suggested gate: none for lma and lmd
(the market is open to anyone with wet shoes); Known with the Commons for lmc; lme wants act>=2.
People: Old Teru (dealers.json; the fencing trainer in Gandor's skills.json, which names it "The Float (Lantern Market lma)" - lma is that quest; renamed from "The House Edge" 11-23, Gandor's module has that name);
the Paper Lanterns (crews.json: Vesper rv-10, Lantern rv-08, Halyard rv-04); Escrow, the stock clerk (dealers.json); Thumbs (dealers.json).
The inspector, the woman with the blanket and the buyer are unnamed. Nobody dies. Not played: no loader (J1). Flavor fiction.
Dependencies: none on items that are not in the game. lma-done is the flag C3 can read to open fencing training with Old Teru.

---

## lma - The Float  (moves: the Commons; opens fencing with Old Teru)
PITCH: The market keeps one shared till, the float. It has been short for nine nights, by the same small amount.

### lma-c1-s01  The float
Trigger: start
Text:
- Lantern Market. 01:30. Rain on the overpass, none under it. Old Teru is counting a cash box that is not his.
- TERU> Nine nights. Forty credits a night. Never more. A thief with manners is still a thief.
- sYn3rgy> Forty, every night. That is not a thief. That is a subscription.
Choices:
1. Offer to look at the till. -> lma-c1-s02   Effects: flag lma-on-it
2. Ask who else counts it. -> lma-c1-s02   Effects: flag lma-on-it, flag lma-asked-who, xp +5

### lma-c1-s02  One node, under a noodle cart
Text:
- The float runs on one old host under a noodle cart. It rounds every sale down and keeps the difference.
[[ENCOUNTER id: lma-e01 | kind: run | tier: 1 | ICE: Sentry logic | objective: read the float's rounding rule | fail: heat +1, flag lma-tripped | reward: xp +20, flag lma-read-the-rule | note: jackless, two nodes]]

### lma-c1-s03  Who wrote the rule
Trigger: encounter-done:lma-e01
Text:
- The rule is nine nights old. The remainder goes to an account named OVERPASS REPAIR FUND. The author is Old Teru.
- sYn3rgy> He is stealing from the market to fix the roof over the market. And he forgot he did it.
Choices:
1. Tell him, quietly. -> lma-c1-s04   Effects: rep commons +5, flag lma-told-teru
2. Tell the whole market. -> lma-c1-s04   Effects: rep commons +2, rep washline +2, flag lma-told-market
3. Say the till is fine and leave the rule running. -> lma-c1-s04   Effects: xp +10, flag lma-kept-quiet

### lma-c1-s04  The edge
Text:
- TERU> Forty a night. The house always takes a little. The trick is the house says so.
- He writes the rule on a card and hangs it on the cash box. Then he looks at you for a while.
- TERU> You read a ledger before you read a face. Come back. I will show you what things are worth.
Choices:
1. Come back. Effects: xp +15, flag lma-done, flag lma-teru-will-teach

---

## lmb - No Receipts  (moves: Meridian Port Authority)
PITCH: An inspector needs one receipt from Lantern Market to close a file. The market has never written one.

### lmb-c1-s01  The clipboard
Trigger: start
Text:
- A Port Authority inspector stands at the edge of the market with a clipboard, in the rain, not under the overpass.
- INSPECTOR> One receipt. Any stall. Then this file closes and I never come back.
- sYn3rgy> He will not step under the roof. Somebody told him where the line is.
Choices:
1. Ask what the file is. -> lmb-c1-s02   Effects: flag lmb-asked
2. Walk past. Effects: flag lmb-done, xp +5

### lmb-c1-s02  The file
Text:
- INSPECTOR> "Unlicensed market, no evidence of trade." Eleven years open. I inherited it. I retire in a month.
Choices:
1. Write him a receipt yourself. -> lmb-c1-s03   Effects: flag lmb-forging
2. Ask Old Teru for a real one. -> lmb-c1-s04   Effects: flag lmb-asking-teru
3. Tell him no evidence is the right answer. -> lmb-c1-s05   Effects: rep commons +3, flag lmb-no-evidence

### lmb-c1-s03  A receipt
Text:
- The Authority's forms host has a receipt template. It wants a stall number. The market has no stall numbers.
[[ENCOUNTER id: lmb-e01 | kind: puzzle | tier: 1 | objective: make the form accept a stall with no number | fail: heat +1, flag lmb-form-rejected | reward: xp +20, flag lmb-receipt-made | note: jackless, handshake length 3]]

### lmb-c1-s04  Teru's answer
Text:
- TERU> A receipt says a thing was sold. Then somebody asks where it came from. No.
- He tears a corner off a noodle menu and writes on it: "One bowl. Paid." He signs it with a thumbprint in broth.
Choices:
1. Take it to the inspector. -> lmb-c1-s05   Effects: flag lmb-noodle-receipt

### lmb-c1-s05  Closed
Trigger: encounter-done:lmb-e01
Text:
- The inspector reads what you give him, or what you tell him. He writes one line and closes the clipboard.
- INSPECTOR> Eleven years. Thank you. I am going to stand somewhere dry.
Choices:
1. Watch him go. Effects: rep authority +5, xp +15, flag lmb-done

---

## lmc - A Fourth Lantern  (moves: the Commons)
Entry: `rank:commons>=Known`
PITCH: Three lamps on the overpass mean the Paper Lanterns are working. Tonight there are four.

### lmc-c1-s01  Count them
Trigger: start
Text:
- Three lanterns on the overpass rail, as always. And a fourth, a little apart, a little too white.
- VESPER> We lit three. Somebody wants the market to think we are four. Or wants us to count.
Choices:
1. Go up and look at it. -> lmc-c1-s02   Effects: flag lmc-up
2. Watch who looks at it. -> lmc-c1-s03   Effects: flag lmc-watching

### lmc-c1-s02  The lamp
Text:
- It is not a lantern. It is a camera in a paper shade, on a Tessellate bracket, pointed at the market.
- sYn3rgy> It has been recording for six hours. I can see its light. It cannot see mine.
[[ENCOUNTER id: lmc-e01 | kind: run | tier: 2 | ICE: Sentry phantom, Tracer | objective: read what the fourth lantern has recorded | fail: heat +2, flag lmc-seen-on-camera | reward: xp +30, flag lmc-has-footage | note: jackless, four nodes]]

### lmc-c1-s03  Who looks up
Text:
- Most people do not look up. One does, every ten minutes, from a stall that sells nothing.
- HALYARD> That stall was empty last week. Leave him. Now we know which stall.
Choices:
1. Leave him, as Halyard says. -> lmc-c1-s05   Effects: rep commons +4, flag lmc-left-the-watcher
2. Go up and deal with the lamp anyway. -> lmc-c1-s02   Effects: flag lmc-up

### lmc-c1-s04  Six hours of market
Trigger: encounter-done:lmc-e01
Text:
- Six hours of blankets and crates. Every face that bought from Old Teru. Yours, at 01:30.
Choices:
1. Wipe it and leave the lamp burning. -> lmc-c1-s05   Effects: rep commons +6, heat -1, flag lmc-wiped
2. Loop the first hour and leave it running. -> lmc-c1-s05   Effects: rep commons +5, rep tessellate -3, flag lmc-looped
3. Take the lamp down. -> lmc-c1-s05   Effects: rep commons +3, rep tessellate -5, heat +1, flag lmc-took-it-down

### lmc-c1-s05  Four
Text:
- VESPER> Then we are four tonight. Light yours, or do not. The market will count either way.
Choices:
1. Light one. Effects: xp +15, rep commons +2, flag lmc-done, flag lmc-lit-a-lantern
2. Leave it at three. Effects: xp +15, flag lmc-done

---

## lmd - The Blanket  (moves: the Washline)
PITCH: A woman from the Wash has laid a blanket in Old Teru's spot. She is selling what came out of her flat.

### lmd-c1-s01  His spot
Trigger: start
Text:
- A blanket where Old Teru's crate goes. A kettle, six cups, a radio, a drive in a zip bag. Everything has been dried.
- Teru is standing beside it with his crate under his arm, saying nothing.
- sYn3rgy> He has had that spot since before the overpass leaked. He is not moving.
Choices:
1. Ask her about the drive. -> lmd-c1-s02   Effects: flag lmd-asked-drive
2. Ask Teru if he wants her moved. -> lmd-c1-s03   Effects: flag lmd-asked-teru

### lmd-c1-s02  The drive
Text:
- WOMAN> It was my husband's. He kept the building's accounts. I do not know what is on it. Thirty credits.
[[ENCOUNTER id: lmd-e01 | kind: puzzle | tier: 1 | objective: read a drive that was under water | fail: flag lmd-drive-dead | reward: xp +20, flag lmd-read-drive | note: jackless, handshake length 4]]

### lmd-c1-s03  What Teru does
Text:
- TERU> Moved. No. She was flooded. I was only rained on.
- He puts his crate down next to her blanket and starts laying out his stock one row short.
Choices:
1. Buy the drive from her. -> lmd-c1-s02   Effects: credits -30, flag lmd-asked-drive, flag lmd-paid-her
2. Buy the kettle. Effects: credits -15, rep washline +3, xp +10, flag lmd-done

### lmd-c1-s04  The building's accounts
Trigger: encounter-done:lmd-e01
Text:
- Rent ledgers for forty flats in the Wash. The last entry is a week before the water. Every tenant paid.
- A second file: the landlord's insurance claim, dated the week after. It lists all forty as vacant.
Choices:
1. Give the drive back and tell her what is on it. -> lmd-c1-s05   Effects: rep washline +6, flag lmd-told-her
2. Copy it to the Commons board. -> lmd-c1-s05   Effects: rep commons +4, rep washline +3, flag lmd-copied
3. Sell the claim file to Brightwater. -> lmd-c1-s05   Effects: credits +400, rep brightwater +4, rep washline -6, flag lmd-sold-it

### lmd-c1-s05  One row short
Text:
- The woman folds the blanket at dawn. Teru's crate is still one row short. He has not moved it back.
Choices:
1. Go home. Effects: xp +15, flag lmd-done

---

## lme - Sold As Seen  (moves: Halvorsen-Kato Financial)
Entry: `act>=2`
PITCH: Somebody from the Spires bought a prototype at the market. It is a brick. The market does not do refunds.

### lme-c1-s01  Dry shoes, again
Trigger: start
Text:
- A buyer in a good coat is holding a sealed box at arm's length. Thumbs is not looking at him.
- BUYER> It does not power on. I paid 4,000. I would like to speak to whoever is responsible.
- THUMBS> Sold as seen. You saw it.
Choices:
1. Offer to look at the box. -> lme-c1-s02   Effects: flag lme-looking
2. Stay out of it. Effects: xp +5, flag lme-done

### lme-c1-s02  The brick
Text:
- It is a Halvorsen-Kato prototype case with a paving stone inside. The serial on the case is real.
- sYn3rgy> The case is worth more than he paid. Neither of them knows. My favourite kind of evening.
[[ENCOUNTER id: lme-e01 | kind: run | tier: 2 | ICE: Barrier logic, Sentry brute | objective: look the serial up in Halvorsen-Kato's stock list | fail: heat +2, flag lme-serial-flagged | reward: xp +30, flag lme-knows-serial | note: jackless, five nodes]]

### lme-c1-s03  Misplaced Tuesday
Trigger: encounter-done:lme-e01
Text:
- The stock list says the prototype was "misplaced" on Tuesday, on the 12th floor. The clerk who signed is Escrow.
- The case left the Spires full. It reached the market empty. Somebody in between owns a prototype.
Choices:
1. Tell the buyer the case alone is worth his 4,000. -> lme-c1-s04   Effects: rep halvorsen +3, flag lme-told-buyer
2. Tell Thumbs, and let him buy the case back cheap. -> lme-c1-s04   Effects: rep washline +4, credits +200, flag lme-told-thumbs
3. Go and ask Escrow who carried it down. -> lme-c1-s04   Effects: rep halvorsen +5, heat +1, flag lme-asked-escrow

### lme-c1-s04  As seen
Text:
- By 04:00 the box has changed hands again and nobody is shouting. The paving stone is on Thumbs's shelf, priced.
- THUMBS> Sold as seen. Somebody will want it. It has been in a prototype.
Choices:
1. Leave it there. Effects: xp +15, flag lme-done
