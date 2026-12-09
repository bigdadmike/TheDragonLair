"""tut_acts23.py - adds S3 Acts II and III (scenes 7-15) to data/modules/tut.json. Shakespeare's words from scribe/tutorial-module.md;
the wiring is Doc's. Bridging edits (listed in the D-mail): fixed prices and cash sums became live slots or were dropped, because the
game is not on rails after scene 6. Run again safely: it replaces the scenes it owns."""
import json
import os
import sys

PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'data', 'modules', 'tut.json')
P = 'provisions'
GO = [{'Text': 'Go on.', 'Goto': 'end'}]
FIGHT = {'Foe': 'wasps', 'Faction': 'LL', 'Band': 'long', 'Then': 'made-port', 'Flag': 'fought-lowlaners', 'Text': [
    'A ship fight goes by rounds, and in each round every station does one thing. The pilot holds the range or changes it. The gunner fires. The engineer keeps the screens up or mends what broke. The captain gives one order. The Wasps come in fast, and the painted Tern hangs back, because she wants your cargo whole.',
    '{ship}> I will show every roll. One turret. To break off: two wins at the helm, at long range.',
    'Prew\'s voice comes up the pipe. "She has been shot at before, Captain. She did not like it then either."']}
LOW = [{'Text': '"Run for the port."', 'Do': {'fight': FIGHT}},
       {'Text': '"Guns up. Stations."', 'Do': {'fight': FIGHT}},
       {'Text': '"Strike. Let them count the hold."', 'Goto': 'struck', 'Do': {'lose': [P, 2]}}]
S = {
 'customs': {'Text': [
    'Kettle is yellow from orbit, and up close it is towers: grain towers as tall as a dock crane, row behind row to the edge of the sky. The customs boat is alongside before your drive is cool. An officer with a wet coat and a dry voice wants your crew list, your manifest and the ship\'s papers, in that order.',
    '{ship}> Crew list, manifest, paper. Paper current. Nothing owing here.'],
  'Choices': [
    {'Text': '"Hand it over, in order, and wait."', 'Check': {'Skill': 'Admin', 'Dc': 10, 'What': 'Kettle customs', 'Pass': 'farm', 'Fail': 'customs-slow'}},
    {'Text': '"Offer the officer something hot from the galley."', 'Check': {'Skill': 'Persuade', 'Dc': 10, 'What': 'a hot cup for the officer', 'Pass': 'customs-tip', 'Fail': 'customs-slow'}},
    {'Text': '"Halloran, this is yours."', 'Goto': 'customs-hall', 'If': {'crew': 'Halloran'}}]},
 'customs-slow': {'On': {'mk': -100}, 'Text': ['Half a day on the pad, and a fee for a form nobody has heard of.'], 'Choices': [{'Text': 'Go on.', 'Goto': 'farm'}]},
 'customs-tip': {'On': {'haggle': [P, 5]}, 'Text': ['Cleared inside the hour. The officer drinks the cup standing, and tells you which dealer weighs fairly.'],
                 'Choices': [{'Text': 'Go on.', 'Goto': 'farm'}]},
 'customs-hall': {'Text': ['Cleared. Halloran says, "That is what you pay me for, Captain."'], 'Choices': [{'Text': 'Go on.', 'Goto': 'farm'}]},
 'farm': {'Text': [
    'Kettle\'s exchange is a shed with a tin roof, and its board has one line that matters: provisions, well under the plain price, because here they grow them.',
    '{ship}> Provisions. {buy:provisions} a lot, first lot. Each lot bought moves the next one up. Cash, {marks}.',
    'Halloran is already counting on her fingers. "Six," she says. "Leave two. An empty lot is not a mistake if you chose it."'],
  'Choices': [
    {'Text': '"Buy six lots."', 'Goto': 'ask', 'Do': {'buy': [P, 6]}},
    {'Text': '"Buy eight. Fill her."', 'Goto': 'ask', 'Do': {'buy': [P, 8]}},
    {'Text': '"Buy four, and keep cash in hand."', 'Goto': 'ask', 'Do': {'buy': [P, 4]}},
    {'Text': '"I will walk the floor myself."', 'Goto': 'ask'}]},
 'ask': {'Text': [
    'The board at Kettle is a chalk wall outside a grain office. A cabin passenger for Saltmere, twelve hundred. An ice berth for Saltmere, three hundred: a sleeper in a cold box, who pays less and eats nothing. And in the bar across the road are haulers who have just come from where you are going.',
    '{ship}> Asking around costs one day. One day is two hundred and eighty-six marks of the next payment.'],
  'Choices': [
    {'Text': '"Take both fares, then spend the day in the bar."', 'Do': {'passenger': 1, 'ice': 1, 'flag': 't9-cabin', 'days': 1},
     'Check': {'Skill': 'Streetwise', 'Dc': 12, 'What': 'asking around', 'Pass': 'ask-good', 'Fail': 'ask-bad'}},
    {'Text': '"Take both fares and go."', 'Goto': 'ask-go', 'Do': {'passenger': 1, 'ice': 1, 'flag': 't9-cabin'}},
    {'Text': '"Take the cabin passenger only. Leave the cold box."', 'Goto': 'ask-go', 'Do': {'passenger': 1, 'flag': 't9-cabin'}}]},
 'ask-good': {'On': {'flag': 'salt-short'}, 'Text': ['A hauler with a split thumbnail says Saltmere is short of provisions this week. The first sale there will go better for it.',
                                                    '{ship}> Saltmere is one span. The fares are booked for her. Entered.'], 'Choices': GO},
 'ask-bad': {'Text': ['You learn that the beer is good and that haulers lie.', '{ship}> Saltmere is one span. The fares are booked for her. Entered.'], 'Choices': GO},
 'ask-go': {'Text': ['{ship}> Saltmere is one span. The fares are booked for her. Entered.'], 'Choices': GO},
 'brandis': {'Text': [
    'The cabin passenger is a tall woman named Brandis, with ink on her cuffs and a case she will not let anybody carry. On the third day of the fall she finds the chart table, and she stays there. "Your tables have been corrected by hand," she says. "For years. By somebody who knew one corner of the Tail better than the Orrery does. Do you know which corner?"',
    '{ship}> The log has the corrections. The log does not have who made them.',
    'Brandis looks at the ceiling for a moment, as people do. "I make charts," she says. "I would pay to copy these."'],
  'Choices': [
    {'Text': '"Copy them. What do you pay?"', 'Goto': 'brandis-yes', 'Do': {'mk': 500, 'contact': 'Brandis', 'flag': 'brandis-copied'}},
    {'Text': '"Not until I know what they are."', 'Goto': 'brandis-no', 'Do': {'contact': 'Brandis', 'flag': 'brandis-waiting'}},
    {'Text': '"Which corner is it?"', 'Goto': 'brandis-shoal', 'Do': {'flag': 'heard-shoal'}, 'If': {'noflag': 'heard-shoal'}}]},
 'brandis-shoal': {'Text': ['Brandis says, "The Shoal. Where nobody goes, and somebody went, often."'], 'Choices': [{'Text': 'Go on.', 'Goto': 'brandis'}]},
 'brandis-yes': {'Text': ['She copies for two days, in a small square hand, and pays in clean notes.'], 'Choices': GO},
 'brandis-no': {'Text': ['Brandis nods, and leaves her card on the chart table.'], 'Choices': GO},
 'saltmere': {'Text': [
    'Saltmere has no ground. The port is a raft of barges a mile across, lashed together, and the exchange is the biggest barge, with the prices flown on flags. Provisions fly high today: a market eats what it cannot grow. Halloran reads the flags once and puts her slate away.',
    '{ship}> Provisions. {sell:provisions} a lot, first lot. Each lot sold moves the next one down.'],
  'Choices': [
    {'Text': '"Sell the provisions at the flags."', 'Goto': 'loop', 'Do': {'sell': [P, 99]}, 'If': {'holds': P, 'noflag': 'salt-short'}},
    {'Text': '"Sell the provisions. The hauler said they are short."', 'Goto': 'loop', 'Do': {'haggle': [P, 10], 'sell': [P, 99]}, 'If': {'holds': P, 'flag': 'salt-short'}},
    {'Text': '"Haggle."', 'Goto': 'saltmere-sell', 'Do': {'hagglefor': P}, 'If': {'holds': P, 'noflag': 'salt-short'}},
    {'Text': '"I will sell on the floor myself."', 'Goto': 'empty'}]},
 'saltmere-sell': {'Text': ['The dealer chalks the price and waits.'], 'Choices': [{'Text': '"Sell."', 'Goto': 'loop', 'Do': {'sell': [P, 99]}}]},
 'loop': {'Text': ['"In at the farm, out at the market," says Halloran. "That is the loop, Captain. It wears out if you run it hard."'],
          'Choices': [{'Text': 'Go on.', 'Goto': 'empty'}]},
 'empty': {'Text': [
    'The hold echoes when you walk in it. You have {marks} and a choice. Kettle is a week away and wants nothing that Saltmere sells cheaply. The only cargo on the flags is machinery, at a market\'s price, which is dear.',
    '{ship}> Empty to Kettle: seven days, nothing earned, wages running. Or four lots of machinery: bought dear here, sold a little dearer there. One part in twenty.',
    'Halloran shrugs. "Machinery wants a foundry, Captain. The nearest is three spans into Combine space. That is next year\'s lesson."'],
  'Choices': [
    {'Text': '"We go empty. I want to know what it costs."', 'Goto': 'end', 'Do': {'flag': 'went-empty'}},
    {'Text': '"Four lots of machinery."', 'Goto': 'end', 'Do': {'buy': ['machinery', 4]}},
    {'Text': '"Then at least fill the cabins."', 'Goto': 'end', 'Do': {'passenger': 1}}]},
 'fullhold': {'Text': [
    'Kettle again, and this time you know the shed, the tin roof and the line on the board. The eighth lot costs a good deal more than the first. Prew comes up from the drive to watch the nets go in, which she has not done before. "Full hold," she says. "She sits better full. She was built to carry."',
    '{ship}> Provisions. {buy:provisions} a lot, first lot. Cash, {marks}. A full hold is everything we own.'],
  'Choices': [
    {'Text': '"Load all eight and go."', 'Goto': 'end', 'Do': {'buy': [P, 8]}},
    {'Text': '"Load six and keep some cash."', 'Goto': 'end', 'Do': {'buy': [P, 6]}},
    {'Text': '"I will load her my own way."', 'Goto': 'end'}]},
 'lowlaners': {'Text': [
    'You come out of the Long at Saltmere\'s mark, and the screen is wrong. Three ships are sitting where no ship should be: two small fast ones, and a packet like yours with her name painted over. Lowlaners. They have been waiting for somebody exactly your size.',
    '{ship}> Three contacts. Two Wasps and a Tern. Long range. They are hailing.',
    'The voice on the hail is cheerful. "Morning, {ship}. Two thousand marks and you are on your way. Or we come over and count your hold ourselves."',
    '{ship}> Cash, {marks}. Long range is the only range we can break off from.'],
  'Choices': [
    {'Text': '"Pay them."', 'Goto': 'paid', 'Do': {'mk': -2000, 'flag': 'paid-lowlaners'}, 'If': {'marks': 2000}},
    {'Text': '"Talk them down."', 'Check': {'Skill': 'Persuade', 'Dc': 14, 'What': 'talking the Lowlaners down', 'Pass': 'talked', 'Fail': 'lowlaners-more'}}] + LOW},
 'lowlaners-more': {'Text': ['The cheerful voice stops being cheerful. "Twenty-five hundred, now. For my time."'],
  'Choices': [{'Text': '"Pay them."', 'Goto': 'paid', 'Do': {'mk': -2500, 'flag': 'paid-lowlaners'}, 'If': {'marks': 2500}}] + LOW},
 'talked': {'On': {'mk': -1000, 'flag': 'paid-lowlaners'}, 'Text': ['They take a thousand and a joke at your expense.'], 'Choices': [{'Text': 'Go on.', 'Goto': 'made-port'}]},
 'paid': {'Text': ['They keep their word. The Lowlane Raiders remember a captain who pays.'], 'Choices': [{'Text': 'Go on.', 'Goto': 'made-port'}]},
 'struck': {'Text': ['They take two lots and leave, politely.'], 'Choices': [{'Text': 'Go on.', 'Goto': 'made-port'}]},
 'made-port': {'Text': ['Saltmere\'s flags again, a mile of barges, and nobody on them who knows what the morning cost.', '{ship}> Saltmere. Entered.'], 'Choices': GO},
}

d = json.load(open(PATH, encoding='utf-8'))
clash = [k for k in S if k in d['Scenes'] and not d['Scenes'][k].get('_acts23')]
if clash:
    sys.exit('scene ids already used: %s' % clash)
# SF-74 (NetRunner 12-09): the scenes this script owns have since been edited in tut.json by hand (SF-71, SF-72, Shakespeare's words).
# A re-run would put the old text back over them, so it stops and names them unless you pass --force.
changed = [k for k in S if k in d['Scenes'] and {a: b for a, b in d['Scenes'][k].items() if a != '_acts23'} != S[k]]
if changed and '--force' not in sys.argv:
    sys.exit('these scenes in tut.json have been edited since this script made them, and a re-run would lose the edits: %s\n'
             'Edit the lines here first, or pass --force to overwrite them.' % ', '.join(sorted(changed)))
for k, v in S.items():
    v['_acts23'] = True
    d['Scenes'][k] = v
d['_about'] = ("Shakespeare's S3 (scribe/tutorial-module.md), wired by Doc: Act I scenes 1-6 and scene 16 on rails; Acts II and III (scenes 7-15) fire where "
               "the ship is (game.TUT_PORT, game.TUT_ARRIVE). His words; the wiring and the bridging edits are Doc's and are listed in the D-mails.")
json.dump(d, open(PATH, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
print('scenes now', len(d['Scenes']))
