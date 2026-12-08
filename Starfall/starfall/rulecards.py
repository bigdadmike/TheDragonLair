"""rulecards.py - GB4, THE RULE ON EVERY NEW BUTTON (Gandor GM-GOLDBOX 17:13, his pick for this push: "audit the new
buttons"; owner 17:52 "look and feel of interface"; NetRunner 2026-12-02, and my AAA pass: "the workbench button never says
what it does").

Hover a reply button and, if its command has a rule card, the card shows the rule in the book's words (the same card the
glossary uses, marked RULE). The rule cards cover the buttons added in this push and the ones the AAA pass found blind.
Each card is the rule as ruled; the numbers are read from the game where the game has them, so they cannot drift."""
# (command prefix, title, lines). The first prefix that matches wins: longer prefixes first.
CARDS = [
    ('push:', 'Negotiating a contract', [
        'Three tries a commission. Each is Broker or Persuade, your better one, against 12, and 2 harder for each try after the first.',
        'A pass moves that term one step. A miss by 5 cools the agent: one try fewer.',
        'A natural 1 worsens that term, and one time in three the agent walks away with the contract.']),
    ('sign:', 'Signing a commission', [
        'The advance and the hiring allowance, if you won them, are paid now. The rest is paid when the job is done.',
        'Each hard part met (on time; the hull at half or better; the cargo whole) pays 15% more.']),
    ('shark:', 'Mister Selwood', [
        'He clears what the Trust wants today. You pay him a cut of your earnings (trade profit, job and freight pay) for six settlements, every 28 days.',
        '20%, or 30% if you are worth under 20,000. And half your worth, out of the ship when you trade her in.',
        'Persuade 12, two tries: each pass takes 5 off the cut or 10 off the stake. A natural 1 adds 5 to the cut.',
        'Miss a cut and his people meet you in the Long. Miss two and he sells the debt to the Red Wake. He comes once a game.']),
    ('refi', 'Refinancing at the Trust', [
        'Draw 15% of what she is worth over the paper (Admin 12; a miss, 10%). The Trust keeps 5%, and the payment rises by a fiftieth of the draw.',
        'Once every 168 days, and never while a payment is missed.']),
    ('mine', 'Mining a rock', [
        'Two days and a quarter span of fuel a try. Pilot 12 to close on the rock (once a rock), then Engineer 12 to cut 1d3 lots of ore, +1 for each 5 over.',
        'A natural 20 is rare metals. A natural 1, the rock splits: hull, or a system. A rock holds 2d6 lots.',
        'At danger 3+, one try in six a claim-jumper comes round the rock. On a Charter rock without a permit, the Charter notices one try in six.']),
    ('permit', 'A Charter mining permit', ['500 at a Charter port, Admin 8. It covers every Charter rock and belt.']),
    ('salvage', 'Salvaging a wreck', [
        'One try, a day: Sensors 12 to find what is worth cutting, then Mechanic or Engineer 12 to cut it.',
        'A d6: 1-2 spares, 3 a lot of her cargo, 4 a span of fuel, 5 ship parts, 6 her log and a lot of salvage.']),
    ('bench', 'A workbench', [
        'One lot of the hold, for good. A lot of machinery makes 6 spares (Mechanic 8, half a day).',
        'Salvage and machinery make a lot of ship parts (Mechanic 12, a day).',
        'With a bench aboard, a DAMAGED system is rolled in flight too, not only a DOWN one.']),
    ('sysrepair', 'The yard', ['Every damaged system back to OK, a day a system, priced by the system. Power and shields that are only mending after a fight come back free at a port.']),
    ('load:', 'Turret loads', [
        'A missile rack: 2,000 fitted, missiles 400 each, 6 to a load, 3d6; her gunner can shoot one down on 11+.',
        'A sandcaster: 3,000 fitted, canisters 100, ten to a load: on your order, every hit on you that round soaks 2 more.']),
    ('job:take', 'A job from the board', ['Flat pay: carry and deliver 1,000; fetch, run and survey 1,500; smuggle 3,000. Half again at danger 3+. Past one span, 950 a day for each span more. Late: half.']),
    ('sub:papers', 'The papers', ['Seven papers, one story each way. Their best prices are two to five days old, and one in six is off by up to a tenth. Trust what you saw yourself.',
                                  'The papers do not move a price; what they report does. A shortage: that good +40% there, 28 days. A glut: 30% under, and the port will not buy it, 14 days.',
                                  'A boom: everything +20%, 28 days. A strike: the exchange is shut 7 days. Fever: medicine pays double, 21 days. A raid: the port loses a quarter of its stock and prices are +10%, 7 days.']),
    ('sub:journal', 'The adventure journal', ['A numbered entry for each of the ten places, written the first time you come down there. The book uses the same numbers.']),
    ('wait', 'A day in port', ['Berthing for the day. What the Trust and the crew are owed is settled when the day passes. In some ports, things happen while you wait.']),
    ('pc:', 'The port deck', [
        'Once on landing (1 in 6), and each day in port (1 in 4), something happens: a card from the port\'s mix. Rough ports draw rough cards. No card twice until you have seen them all.',
        'The pickpocket takes 5% of your cash (Streetwise 8 to catch them; the watch brings it back at law 4+). The press gang wants 500, or Leadership 15, or the hand.',
        'A friend buys a drink and a true tip. A rival\'s captain talks shop (Persuade 12: they think better of you).',
        'A deal: one or two lots of the port\'s export at 30% under the board. Broker 12 reads it. One lot in 4 is short, worth half.',
        'A stranger\'s job: off the board, 25% over its pay, now or never. Streetwise 12 shows who is behind it.',
        'A brawl: Melee 12 ends it (+1 standing here; a miss is 200 and a hand hurt 3 days). Or pay 200. Or leave first, Streetwise 8.',
        'Customs: with a clean hold, Admin 8 (papers in order: +1 on your next haggle here; a miss is half a day and 100). With something aboard, the landing check.',
        'A fare: 1,800 to a named port, or 2,400 on Persuade 12. A cabin, and you must lift for it within 2 days.']),
    ('go:', 'Going Long', ['Seven days in the Long, whatever the distance, and a span of fuel each span. What waits at the far end is rolled when you arrive: danger and the port decide it.']),
]


def describe(cmd):
    """('rule', title, lines) for a button's command, or None."""
    c = str(cmd or '')
    for prefix, title, lines in sorted(CARDS, key=lambda x: -len(x[0])):
        if c.startswith(prefix):
            return 'rule', title, list(lines)
    return None


def audit(commands):
    """The commands among these with no rule card (for the GB4 audit)."""
    return [c for c in commands if describe(c) is None]

