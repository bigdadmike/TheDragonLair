# Starfall: Tutorial module, narration (S3). "The first fifty-six days."

Three acts, sixteen scenes, on Gandor's TUTORIAL-LEDGER (the quick-start Merchant: 6,000 mk, one share, 350,000 owed, four lots of ore). Scene names are headings so Doc can wire them by name. Narration is 60 to 120 words for the ear, counting the ship's lines. A paragraph that starts `{ship}> ` is the ship speaking (INTERFACE section 1). Every mark, DC and day in a "Leads to" is from the ledger or is my reading of it, and all of them are [CHECK] as a group: Doc and Gandor, change any number to fit. Numbers the reader says aloud are written as words.

The ship follows her three rules from BIBLE.md section 4: ledger order (what it is, what it costs, when it is due); the log, never an opinion; and "Acting-Captain" until the first payment is made. The crew say "Captain" from the first day. That difference is the tutorial's last beat, so please keep it.

New names in this module, each checked by grep today against Starfall's sheet and drafts, Ashfall's data, both Split Horizon builds and the card shop's data, zero hits: Averill (the Trust's clerk), Captain Olwen Kerr (the last owner), Elke Prew (the engineer who came with the ship), Nettie Halloran (the steward), Brandis (the chartmaker, first patron seed).

## Act I: The Paper

Anchorhold, day one. You inherit the ship and her debt, sell what is in the hold, find a crew of three, and go Long for the first time.

### Scene 1: The Clerk's Counter

Anchorhold, the counting hall of the Greyline Trust, day one. A clerk named Averill slides three things across the counter: a key card, a folder as thick as your wrist, and a will. The will is from a Captain Olwen Kerr, and it leaves you a ship. You have never heard of Captain Kerr. "The Marigold," says Averill. "A packet, forty years old, with three hundred and fifty thousand marks still owed on her. You have fifty-six days. After that it is eight thousand every twenty-eight. The Trust is patient the way a tide is patient." He holds out a pen.

Replies:

- "I sign."  
  Leads to: Scene 2: The Cold Pad.
- "Who was Captain Kerr, and why me?"  
  Leads to: Averill says, "The will has your name on it and two witnesses. The Trust does not ask why. The Trust asks when." Sets flag asked-kerr. Then Scene 2.
- "What happens if I miss a payment?"  
  Leads to: Averill says, "Miss one and we write to you. Miss two and we call on you. Miss three and we come for her." Then Scene 2.

### Scene 2: The Cold Pad

Pad nine is cold and smells of rain on hot metal. The Marigold sits on it like a kettle somebody forgot: two hundred tons of second-hand packet, patched in three colours. You climb the ramp. The lights come on one at a time. Then a voice, dry and careful, from everywhere at once.

{ship}> Good morning, Acting-Captain {name}. I am the {ship}. I keep the books.

{ship}> Item one. The paper. Three hundred and fifty thousand marks, owed to the Greyline Trust. First payment, eight thousand, due day fifty-six.

{ship}> Item two. You are Acting-Captain until that payment is made. It is not an insult. It is the entry.

Replies:

- "Good morning. What is item three?"  
  Leads to: Scene 3: Four Lots Of Ore.
- "What happened to Captain Kerr?"  
  Leads to: `{ship}> The log has Captain Kerr going ashore here, forty days ago. The log does not have her coming back.` Then Scene 3.
- "I know ships. Skip the briefing and open the hold."  
  Leads to: Scene 3, with flag skipped-brief. Doc: with this flag the ship's teaching paragraphs in Scenes 3, 5, 8 and 15 can be dropped and only her sums kept.

### Scene 3: Four Lots Of Ore

{ship}> Item three. The hold. Four lots of ore, left by Captain Kerr, yours by the will. Worth about seven thousand here. Not due anywhere.

The hold is eight lots long, and half of it is grey rock in nets. Through the open ramp you can see the exchange floor: a hall of boards and shouting, where every price on the wall moves while you watch.

{ship}> A port sells what it makes and buys what it lacks. Anchorhold makes nothing and lacks nothing, so it pays the plain price. Every lot you sell pushes the price down a little. The fourth lot never gets the first lot's price.

Replies:

- "Sell all four here."  
  Leads to: Gain 7,200 mk. Cash 13,200. Scene 4: A Crew Of Three.
- "Ask the floor for a better price first."  
  Leads to: Check: Broker, DC 12. Success: 5 percent more on the four lots. Failure: the plain price, and a dealer who remembers your face. Then Scene 4.
- "Sell two and keep two. Ore may be worth more somewhere else."  
  Leads to: `{ship}> Kettle is a farm. Saltmere is a market. The log does not have either paying over the plain price for ore.` The player may still keep them: they fill two lots of the hold until sold. Then Scene 4.

### Scene 4: A Crew Of Three

In the engine space a woman in a patched coverall is lying under the drive with one boot showing. She slides out, wipes her hand, and does not offer it. "Prew. Engineer. I came with the ship." She does not say why, and her face says not to ask twice.

{ship}> Item four. Crew. Customs wants three aboard anywhere the Charter still counts. We have two. Engineer Prew is twelve hundred a cycle. A steward is six hundred. A pilot is twelve hundred, or you fly me yourself and keep it.

Out on the dock, a small brisk woman with a carpet bag is reading your pad number off a hiring slip.

Replies:

- "Hire the steward, and I will fly her myself."  
  Leads to: Nettie Halloran signs on at 600 a cycle. Every Pilot check is the player's own. Saves 1,200 a cycle against the ledger. Scene 5: The Board.
- "Hire the steward and a pilot."  
  Leads to: Halloran, and one pilot from the hiring pool at 1,200 a cycle (Doc: any pool pilot; the pilot has no lines in this module). Scene 5.
- "Prew, why did you come with the ship?"  
  Leads to: Check: Persuade, DC 14. Success: "Because somebody ought to be here when she talks in her sleep." Sets flag prew-sleep. Failure: "I came with the ship." Either way, choose again from the first two replies.

### Scene 5: The Board

Halloran has the galley stove lit before her bag is unpacked. She reads the port board off her slate standing up, like a woman reading a menu she does not think much of. "Charter mail for Kettle, two thousand, and the Charter always pays. One cabin passenger for Kettle, twelve hundred. And every dealer on the floor wants to sell you provisions." She looks at you over the slate. "Kettle is a farm, Captain. You do not carry bread to the baker."

{ship}> Fuel for two spans, one thousand. Berth, two hundred and fifty. Both due before the ramp closes.

Replies:

- "Take the mail and the passenger. Buy fuel. Buy no cargo."  
  Leads to: Pay 1,250. Cash 11,950. Scene 6: The First Fall.
- "Take the mail only. I do not want a stranger aboard yet."  
  Leads to: Pay 1,250. `{ship}> One cabin empty. Twelve hundred not earned. Entered.` Scene 6.
- "Buy two lots of provisions anyway."  
  Leads to: The player may. At Kettle they sell under what was paid, the ship reads out the loss in one line, and Halloran says nothing, loudly. Scene 6.

### Scene 6: The First Fall

Anchorhold drops away behind. Ahead is the mark where ships go Long: a patch of nothing with a buoy beside it. Plotting the fall is your work, or your pilot's. Seven days aboard, whatever the distance, if the plot is clean.

{ship}> Kettle. One span. Seven days. Fuel is paid.

Below, something knocks twice in the drive, and Prew knocks back with a spanner, as if she is answering it. "She does that," Prew says up the pipe. "Every time. Do not let it worry you. Let it worry me."

Replies:

- "Plot it carefully and go."  
  Leads to: Check: Astrogation, DC 10. Success: Kettle on day 9. Failure: one day late. Halloran serves an eighth dinner without comment, and Prew collects on a bet. No other cost. Then Act II, Scene 7.
- "Marigold, check my plot."  
  Leads to: `{ship}> I keep the books, Acting-Captain. I do not hold the pen. The log has a great many clean plots to Kettle. Yours matches them.` Plus 2 on the check. Then as the first reply.
- "I go below and ask Prew about the knocking."  
  Leads to: Doc: show the ship's first quirk here, by its Name and Text from QUIRKS-text.json, in Prew's mouth. This is where the player learns a ship has quirks. Then as the first reply.

## Act II: The Lanes

Kettle and Saltmere, days 9 to 25. Customs, buying at a farm, a rumour, a passenger who notices something, selling at a market, and the first empty hold.

### Scene 7: Kettle Customs

Kettle is yellow from orbit, and up close it is towers: grain towers as tall as a dock crane, row behind row to the edge of the sky. The customs boat is alongside before your drive is cool. An officer with a wet coat and a dry voice wants your crew list, your manifest and the ship's papers, in that order.

{ship}> Three aboard. Mail under Charter seal. One passenger. Paper current. Nothing owing here.

Replies:

- "Hand it over, in order, and wait."  
  Leads to: Check: Admin, DC 10. Success: cleared inside the hour. Failure: half a day on the pad and a 100 mk fee for a form nobody has heard of. Scene 8: Buy At The Farm.
- "Offer the officer something hot from the galley."  
  Leads to: Check: Persuade, DC 10, with advantage if the ship has the quirk A Proper Galley. Success: cleared, and the officer tells you which dealer weighs fairly. Failure: as above. Scene 8.
- "Halloran, this is yours."  
  Leads to: Cleared, no check and no experience. Halloran says, "That is what you pay me for, Captain." Scene 8.

### Scene 8: Buy At The Farm

The mail goes ashore under seal and the passenger goes ashore under an umbrella. Three thousand two hundred marks come back the other way. Kettle's exchange is a shed with a tin roof, and its board has one line that matters: provisions, well under the plain price, because here they grow them.

{ship}> Provisions. Sixteen hundred and eighty a lot, first lot. Each lot bought moves the next one up. The hold is eight lots.

Halloran is already counting on her fingers. "Six," she says. "Leave two. An empty lot is not a mistake if you chose it."

Replies:

- "Buy six lots."  
  Leads to: Gain 3,200 for the mail and the fare. Pay 11,100 for six lots and 100 for the berth. Cash 3,950. Scene 9: Ask Around.
- "Buy eight. Fill her."  
  Leads to: `{ship}> Eight lots, fifteen thousand three hundred. Cash, fifteen thousand one hundred and fifty. Short.` The player may buy seven, or six. Scene 9.
- "Buy four, and keep cash in hand."  
  Leads to: A smaller round and more cash. Nobody scolds. Scene 9.

### Scene 9: Ask Around

The board at Kettle is a chalk wall outside a grain office. A cabin passenger for Saltmere, twelve hundred. An ice berth for Saltmere, three hundred: a sleeper in a cold box, who pays less and eats nothing. And in the bar across the road are haulers who have just come from where you are going.

{ship}> Asking around costs one day. One day is two hundred and eighty-six marks of the next payment.

Replies:

- "Take both fares, then spend the day in the bar."  
  Leads to: A day passes. Check: Streetwise, DC 12. Success: a hauler says Saltmere is short of provisions this week; the first sale there is 10 percent better. Failure: you learn that the beer is good and that haulers lie. Scene 10: The Passenger.
- "Take both fares and go."  
  Leads to: Scene 10.
- "Take the cabin passenger only. Leave the cold box."  
  Leads to: Scene 10, 300 mk lighter at Saltmere.

### Scene 10: The Passenger

The cabin passenger is a tall woman named Brandis, with ink on her cuffs and a case she will not let Halloran carry. On the third day of the fall she finds the chart table, and she stays there. "Your tables have been corrected by hand," she says. "For years. By somebody who knew one corner of the Tail better than the Orrery does. Do you know which corner?"

{ship}> The log has the corrections. The log does not have who made them.

Brandis looks at the ceiling for a moment, as people do. "I make charts," she says. "I would pay to copy these."

Replies:

- "Copy them. What do you pay?"  
  Leads to: Gain 500 mk. Brandis is a contact (G-CONTACT). Sets flag brandis-copied. Scene 11: Saltmere.
- "Not until I know what they are."  
  Leads to: Brandis nods, and leaves her card on the chart table. Brandis is a contact (G-CONTACT). Sets flag brandis-waiting. Scene 11.
- "Which corner is it?"  
  Leads to: Brandis says, "The Shoal. Where nobody goes, and somebody went, often." Sets flag heard-shoal. Then choose again from the first two replies.

### Scene 11: Saltmere

Saltmere has no ground. The port is a raft of barges a mile across, lashed together, and the exchange is the biggest barge, with the prices flown on flags. Provisions fly high today: a market eats what it cannot grow. Halloran reads the flags once and puts her slate away.

{ship}> Provisions. Twenty-six hundred and forty a lot, first lot. Each lot sold moves the next one down.

"Eleven thousand in, fourteen out," says Halloran. "That is the loop, Captain. It wears out if you run it hard."

Replies:

- "Sell all six at the flags."  
  Leads to: Gain 14,250 for six lots and 1,500 in fares. Pay 1,000 for fuel and 100 for the berth. Cash 18,600. Scene 12: The Empty Hold.
- "Haggle."  
  Leads to: Check: Broker, DC 12. Success: 5 percent more for each 3 the roll beats the DC by. Failure: the price on the flags. Then as the first reply.
- "Sell three, and wait a day for the price to come back."  
  Leads to: A day passes. The second three sell near the first lot's price. `{ship}> One day spent. About four hundred marks gained. Entered.` Then as the first reply.

### Scene 12: The Empty Hold

The hold is empty, and it echoes when you walk in it. You have eighteen thousand marks and a choice. Kettle is a week away and wants nothing that Saltmere sells cheaply. The only cargo on the flags is machinery, at a market's price, which is dear.

{ship}> Empty to Kettle: seven days, nothing earned, wages running. Or four lots of machinery: bought dear here, sold a little dearer there. One part in twenty.

Halloran shrugs. "Machinery wants a foundry, Captain. The nearest is three spans into Combine space. That is next year's lesson."

Replies:

- "We go empty. I want to know what it costs."  
  Leads to: Kettle on day 25. On arrival: `{ship}> Seven days. Nothing in. About eleven hundred out in wages and air. Entered.` Act III, Scene 13.
- "Four lots of machinery."  
  Leads to: A profit of about 5 percent on the four lots at Kettle. The ship reads both sums. Act III, Scene 13.
- "Then at least fill the cabins."  
  Leads to: Any fares on Saltmere's board for Kettle (Doc: one cabin at 1,200 if the board has none). Act III, Scene 13.

## Act III: Arrival Trouble

Kettle to Saltmere with a full hold, days 25 to 56. The one fight the tutorial owes the player, and the first payment.

### Scene 13: A Full Hold

Kettle again, and this time you know the shed, the tin roof and the line on the board. This time there is money for all eight lots, though the eighth costs a good deal more than the first. Prew comes up from the drive to watch the nets go in, which she has not done before. "Full hold," she says. "She sits better full. She was built to carry."

{ship}> Eight lots of provisions. Fifteen thousand three hundred. Cash after, three thousand two hundred. Everything we own is in the hold.

Replies:

- "Load all eight and go."  
  Leads to: Pay 15,300 and 100 for the berth. Cash 3,200. Scene 14: Out Of The Long.
- "Load six and keep some cash."  
  Leads to: Pay about 11,100 and 100. Scene 14, with less to lose and less to sell.

### Scene 14: Out Of The Long

You come out of the Long at Saltmere's mark, and the screen is wrong. Three ships are sitting where no ship should be: two small fast ones, and a packet like yours with her name painted over. Lowlaners. They have been waiting for somebody exactly your size.

{ship}> Three contacts. Two Wasps and a Tern. Long range. They are hailing.

The voice on the hail is cheerful. "Morning, Marigold. Two thousand marks and you are on your way. Or we come over and count your hold ourselves."

{ship}> Cash, three thousand two hundred. Cargo, about eighteen thousand. Long range is the only range we can break off from.

Replies:

- "Pay them."  
  Leads to: Pay 2,000. They keep their word. Sets flag paid-lowlaners: the Lowlane Raiders remember a captain who pays. Scene 16: Day Fifty-Six.
- "Talk them down."  
  Leads to: Check: Persuade or Deceive, DC 14. Success: they take 1,000 and a joke at your expense. Scene 16. Failure: the price is now 2,500; choose again.
- "Run for the port."  
  Leads to: Scene 15: By Rounds, starting with the break-off.
- "Guns up. Stations."  
  Leads to: Scene 15: By Rounds.

### Scene 15: By Rounds

A ship fight goes by rounds, and in each round every station does one thing. The pilot holds the range or changes it. The gunner fires. The engineer keeps the screens up or mends what broke. The captain gives one order. The Wasps come in fast, and the painted Tern hangs back, because she wants your cargo whole.

{ship}> I will show every roll. One turret. To break off: two wins at the helm, at long range.

Prew's voice comes up the pipe. "She has been shot at before, Captain. She did not like it then either."

Replies:

- "Hold the range and break off."  
  Leads to: Check: Pilot, DC 12, each round; two successes and the Marigold is clear. Each failure, one Wasp gets a shot. Then Scene 16.
- "Close on the nearest Wasp and fire."  
  Leads to: Check: Gunnery, DC 12, each round. A Wasp at half hull breaks away, and when one goes the others follow. Then Scene 16, with flag fought-lowlaners.
- "Strike. Let them count the hold."  
  Leads to: They take two lots and leave, politely. Then Scene 16.

Rule for this scene only (Gandor's ledger: the tutorial owes the player one fight he cannot lose the ship in): if the Marigold's hull falls to a quarter, Saltmere's guard boat arrives and the Lowlaners go. `{ship}> One contact, Halden colours. Three contacts leaving. Damage entered.`

### Scene 16: Day Fifty-Six

Saltmere's flags again, and the hold empties at a price that makes Halloran almost smile. One more round of the loop, or a commission off the board, and then it is day fifty-six. The Trust keeps an office on every hub. This one is a barge with a brass door. Inside, a clerk who could be Averill's cousin takes eight thousand marks and stamps the paper once.

{ship}> Payment one. Eight thousand. Received, day fifty-six. Next payment due day eighty-four.

{ship}> Good evening, Captain {name}.

It is the first time she has left a word out.

Replies:

- "Good evening, Marigold."  
  Leads to: End of the tutorial. Experience for the module. The chart opens.
- "Why did Kerr leave you to me?"  
  Leads to: `{ship}> The log has the will. The log does not have the reason.` Then `{ship}> The log has one more thing. An old claim on me that the Trust never wrote down. I found it the week you signed.` Sets flag old-lien-known (the first thread of act two, BIBLE.md section 3). End of the tutorial.
- "What do we owe now?"  
  Leads to: The ship reads the balance, the next due day and the cash in hand, in that order. End of the tutorial.

If the player cannot pay on day 56 the scene is the same to the stamp, and then: `{ship}> Payment one. Eight thousand. Not received. Entered.` and `{ship}> Good evening, Acting-Captain {name}.` The game goes on; missing one is not the end (Scene 1 said so).

## Notes for Doc and Gandor

- The days between Scene 15 and Scene 16 (33 to 56) are free play on the ledger's last row. Scene 16 should fire on day 56 wherever the ship is berthed, or at the next hub she reaches.
- Flags set here that later modules can read: asked-kerr, skipped-brief, prew-sleep, brandis-copied, brandis-waiting, heard-shoal, paid-lowlaners, fought-lowlaners, old-lien-known.
- Scene 10 leans on the quirk Somebody's Old Charts and Scene 16 on An Old Lien, so the Marigold wants q10 and q20 fixed (asked in my 16:59 mail). If she rolls her quirks instead, Scene 10 still reads, because Brandis is talking about the tables and not a rule.
- Halloran's line in Scene 11 is Gandor's, with "four thousand in" changed to "eleven thousand in" to match his own row for day 9.
