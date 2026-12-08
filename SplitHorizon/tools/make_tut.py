"""Writes data/modules/tut.json: FIRST LIGHT, the tutorial module (owner 2026-11-26 00:55)."""
import json, sys
OUT = sys.argv[1]
scenes, encounters = [], []
line = [10]


def wrap(text):
    out = []
    for t in text:
        who = t.split('> ', 1)[0] + '> ' if '> ' in t[:12] else ''
        while len(t) > 118:
            cut = t.rfind(' ', 0, 112)
            out.append(t[:cut])
            t = who + t[cut + 1:]
        out.append(t)
    return out


def sc(sid, chapter, title, text, trigger='', choices=(), nxt='', enc=''):
    line[0] += 10
    text = wrap(text)
    scenes.append({'Id': sid, 'Act': 0, 'Module': 'tut', 'Title': title, 'Chapter': chapter, 'Trigger': trigger, 'Text': text,
                   'Choices': [{'Text': t, 'Next': n, 'Effects': e} for t, n, e in choices], 'Next': nxt, 'Encounter': enc,
                   'EncounterReuse': False, 'EncounterShift': 0, 'Once': True, 'Line': line[0]})


def en(eid, kind, tier, ice, objective, reward, fail, note, scene):
    line[0] += 10
    encounters.append({'Id': eid, 'Reuse': '', 'Kind': kind, 'Tier': str(tier), 'Ice': ice, 'Objective': objective, 'Fail': fail,
                       'Reward': reward, 'Note': note, 'Scene': scene, 'Line': line[0]})


# ---------------------------------------------------------------- ACT ONE: THE COUNTER
sc('tut-c1-s01', 1, 'FIRST LIGHT - Act One: The Counter', [
    'Auntie Volt\'s repair counter is two meters of scarred steel under a stairwell in the Commons. Every deck in the',
    'district has been opened on it at least once. Yours is lying there now, still warm from the box it came in.',
    'VOLT> Sit. No, the other stool. That one bites.',
    'VOLT> I ran the net for nineteen years. I teach one kid a year how not to die in it. This year it is you.',
    'VOLT> Three nights. The counter, the street, and then a little job of mine. Then you are on your own.',
    'sYn3rgy> She has my vote. Mostly because she has a soldering iron and I have a casing.'],
   'start', [('Sit down and listen.', 'tut-c1-s02', {'companion': 'VOLT> Good. Listening is the first program.'}),
             ('"I already know how a deck works."', 'tut-c1-s02', {'companion': 'VOLT> Everybody does, the first night. Sit anyway.'})])
sc('tut-c1-s02', 1, 'Lesson one: who you are', [
    'VOLT> Before the net, you. Pull up your sheet.',
    'TUTOR> Type sheet, or open RUNNER > Dossier. Look at the attributes (base and modified), the skills, your level and',
    'TUTOR> the life path you chose. Every roll in this game shows its numbers, and those numbers come from that page.',
    'TUTOR> The level cap is 20. Every level is deck integrity, a skill point, and every few levels an attribute point.'])
sc('tut-c1-s03', 1, 'Lesson two: the shop', [
    'VOLT> That is you. Thin. Fixable. Now the deck.',
    'VOLT> A deck is a box of programs. Breakers open ICE. Scanners read the map. The rest keep you alive.',
    'VOLT> Here. Three hundred. Go buy something you think you need, and I will tell you if you were right.',
    'TUTOR> Type shop to see the programs, then buy <name>. (CITY > Shop does the same with clicks.) DockMule is cheap and halves copy time.'],
   'did:sheet and flag:tut-c1-s02-seen', [('Take the money.', 'tut-c1-s04', {'credits': 300})])
sc('tut-c1-s04', 1, 'Lesson three: memory', [
    'VOLT> Owned is not loaded. The deck only runs what fits in its memory.',
    'TUTOR> load names everything you want in the deck at once: load RustKey TideGauge DockMule. Leave one out and it',
    'TUTOR> comes out. The deck screen (DECK > Programs) shows memory used of memory max; a run only has what is loaded.'],
   'did:buy and flag:tut-c1-s03-seen', nxt='')
sc('tut-c1-s05', 1, 'The practice box', [
    'VOLT> Now you jack in. My practice box, on the counter. One Barrier, one file. Copy the file and get out.',
    'VOLT> A Barrier is a circuit: the power has to run from one side to the other. Turn the tiles. Do not panic.',
    'TUTOR> The job is on the board now: take it. In the run, scan first (it reads the nodes next to you), then run your',
    'TUTOR> breaker at the Barrier: the CIRCUIT opens in the Matrix view. Click tiles to turn them. Then connect, escalate, copy, jack out.',
    'TUTOR> TRACE is a clock, ALARM makes everything slower. Every move says what it costs.'],
   'did:load and flag:tut-c1-s04-seen', enc='tut-e01')
en('tut-e01', 'run', 1, ['Barrier logic'], "copy Volt's practice file", {'credits': 150, 'xp': 100, 'companion': 'VOLT> Not bad. Now look at the access log.'},
   {'companion': 'VOLT> Again. The box does not mind. I do, a little.'}, "Volt's practice box: a deck on a counter, one Barrier", 'tut-c1-s05')
sc('tut-c1-s06', 1, 'Somebody else was here', [
    'VOLT> Huh.',
    'She turns the practice box round so you can see the log. Your session. And, three days ago, someone else\'s.',
    'The signature is a little smear of junk code at the end of every line, like fluff in a pocket.',
    'VOLT> LINT. A scavenger. It rides on beginners\' decks and copies whatever they touch, and sells it on a grey board.',
    'VOLT> Nobody gets in my box. Somebody did.',
    'sYn3rgy> I would like it noted that I did not do it.'],
   'encounter-done:tut-e01', [('"Then we find it."', 'tut-c2-s01', {'counters': {'tut-resolve': 1}, 'companion': 'VOLT> We. Fine. Tomorrow. Tonight you sleep.'}),
                              ('"Is that my problem?"', 'tut-c2-s01', {'companion': 'VOLT> It rode in on a beginner. You are a beginner. Yes.'})])

# ---------------------------------------------------------------- ACT TWO: THE STREET
sc('tut-c2-s01', 2, 'FIRST LIGHT - Act Two: The Street', [
    'The next day the city is loud and wet and everything in it wants something from you.',
    'VOLT> Your phone. Read it. Jobs come by text, offers come by text, and every morning the trade net sends you a summary.',
    'TUTOR> Type phone (or the phone on the screen). phone <name> reads a thread; phone delete <name> clears it.'])
sc('tut-c2-s02', 2, 'Lesson four: the trade net', [
    'VOLT> Runners who only run starve between jobs. Fifty markets on the net. Buy cheap here, sell dear there.',
    'VOLT> Grey boards trade the stuff that gets you stopped. Not tonight.',
    'TUTOR> Type goods, then goods sites, goods go <number> to connect to a market, and goods buy <good> <how many> (goods buy synth-protein 2).',
    'TUTOR> Your pockets hold six. A rented warehouse holds more. Prices drift every couple of hours; events push them hard.'],
   'did:phone and flag:tut-c2-s01-seen', [('"Spot me?"', 'tut-c2-s03', {'credits': 200, 'companion': 'VOLT> Two hundred. I want it back with interest, or with gossip.'})])
sc('tut-c2-s03', 2, 'Lesson five: chrome', [
    'VOLT> Now the meat. Chips, plugins and a neural processor to run them. Attributes are what you are; chrome is what you bolt on.',
    'TUTOR> Type chrome to see attributes base and modified, the processor and the sockets. chrome shop lists what is for sale.',
    'TUTOR> A socket only takes its own colour. Fill every socket on a processor or deck and you get its bonus.'],
   'did:goods:buy and flag:tut-c2-s02-seen')
sc('tut-c2-s04', 2, 'Lesson six: the people', [
    'VOLT> You will not do this alone forever. A Gun for the guards, a Fixer for the deals, a Mage if you are brave.',
    'VOLT> They level up, they buy their own gear with their own money, and they have opinions about you.',
    'TUTOR> Type crew to see your crew (the bar and the clinic is where you meet them). Every sheet is in the dossier.'],
   'did:chrome and flag:tut-c2-s03-seen')
sc('tut-c2-s05', 2, 'A trail', [
    'VOLT> LINT sold my practice log on a grey board last night. The buyer left a crumb: a courier relay in the Commons.',
    'VOLT> The relay has a Sentry and a Tracer on it. And somebody has strung a tripwire across the middle.',
    'VOLT> Scan before you step. A scan rolls to find traps; a found tripwire can be disarmed. That is a minefield of its own.',
    'TUTOR> A Sentry is a BREACH: pick codes from the lit line to fill the buffer. A Tracer is a WAVE: tune your carrier onto theirs.',
    'TUTOR> Scanner then Breaker on the same node is a COMBO (LOCK-ON): a bonus, or a hint in a puzzle.'],
   'did:crew and flag:tut-c2-s04-seen', enc='tut-e02')
en('tut-e02', 'run', 1, ['Sentry', 'Tracer'], 'read who bought the log off the relay', {'credits': 250, 'xp': 200, 'flags': ['tut-trail']},
   {'companion': 'VOLT> The relay will still be there tomorrow. So will the trace. Mind it.'}, 'a courier relay; traps', 'tut-c2-s05')
sc('tut-c2-s06', 2, 'Where LINT sleeps', [
    'The relay gives up a name: LINT does not sell from a board. It lives in one. A dead escrow node on the Glass Floor,',
    'running on somebody\'s forgotten account, guarded by an Attack ICE and something darker.',
    'VOLT> Black ICE. It does not hurt the deck. It hurts you.',
    'VOLT> Tomorrow night you go in. I will be on the line.'],
   'encounter-done:tut-e02', [('"I will be ready."', 'tut-c3-s01', {'xp': 50}),
                              ('"Why not you?"', 'tut-c3-s01', {'companion': 'VOLT> Because I taught it to hide from me. Long story. Ask me after.'})])

# ---------------------------------------------------------------- ACT THREE: LINT
sc('tut-c3-s01', 3, 'FIRST LIGHT - Act Three: LINT', [
    'VOLT> Last lesson before the last job. The odds.',
    'VOLT> Every roll you make shows itself: the d20, what it added, what it needed. Learn to read them and you stop guessing.',
    'TUTOR> dice on shows every roll (dice off hides them). difficulty shows the level you play at; it can change on the board.',
    'TUTOR> An Attack ICE is a MINEFIELD: probe cells, read the numbers, clear a lane. A kill-switch hits your deck.',
    'TUTOR> Black ICE is the CODE: four or five symbols, and the pegs tell you how close you are. Load a Shield if you have one.',
    'VOLT> The escrow node is on your board. Go get my log back.'],
   '', nxt='', enc='tut-e03')
en('tut-e03', 'boss', 2, ['Attack'], 'corner LINT in the dead escrow node', {'credits': 400, 'xp': 300, 'flags': ['tut-cornered']},
   {'companion': 'VOLT> It bit you. It does that. Patch up and go back; it cannot move house that fast.'}, 'a dead escrow account on the Glass Floor', 'tut-c3-s01')
sc('tut-c3-s02', 3, 'Fluff in a pocket', [
    'LINT is small. That is the first surprise. A scavenger program the size of a utility, curled up in the escrow node',
    'on a nest of stolen logs, beginners\' passwords, half a recipe for synth-protein, and Auntie Volt\'s practice file.',
    'LINT> do not delete. lint is useful. lint only keeps.',
    'VOLT> ...I wrote that. Nineteen years ago. A sniffer that picked up what other people dropped. I lost it.',
    'VOLT> It has been picking things up ever since.'],
   'encounter-done:tut-e03', [
       ('Delete it. Some things should stay lost.', 'tut-c3-s03', {'xp': 200, 'flags': ['tut-deleted', 'tut-done'], 'humanity': -1,
                                                                    'companion': 'VOLT> Clean. That is a runner\'s answer. Not the only one.'}),
       ('Give it back to Volt.', 'tut-c3-s03', {'rep': {'commons': 3}, 'credits': 300, 'flags': ['tut-returned', 'tut-done'],
                                                 'companion': 'VOLT> ...thank you. I will teach it some manners. Or it will teach me.'}),
       ('Keep it. A sniffer that finds dropped things could be useful.', 'tut-c3-s03', {'program': 'scn-2', 'flags': ['tut-kept', 'tut-done'], 'heat': 1,
                                                                                         'companion': 'VOLT> Hm. Then it is yours. Feed it, and do not let it near my box.'})])
sc('tut-c3-s03', 3, 'On your own', [
    'VOLT> That is three nights. You know the counter, the street and the net. You know what the numbers mean.',
    'VOLT> The rest the city teaches, and it charges more than I do.',
    'VOLT> One more thing. Board jobs are contracts. Bargain the terms before you take one: pay, a clean-run bonus,',
    'VOLT> salvage, an advance. And keep what the jobs leave behind; some of it is worth more than the pay.',
    'TUTOR> City > Contracts (or terms) bargains; City > Stash (or stash) holds the tech loot. help contracts explains it.',
    'TUTOR> FIRST LIGHT is done. The story goes on from the board. help tutorial, help netrunning and help difficulty',
    'TUTOR> are there when you need them. Good luck, runner.'])

module = {'Prefix': 'tut', 'Title': 'FIRST LIGHT (the tutorial)', 'MinAct': 1, 'Entry': '', 'EntryRaw': '', 'Quest': False, 'Scenes': scenes,
          'Encounters': encounters, 'Placeholders': [], 'Passenger': '', 'Problems': [], 'MinLevel': 1}
with open(OUT, 'w', encoding='utf-8') as f:
    json.dump(module, f, indent=1, ensure_ascii=False)
