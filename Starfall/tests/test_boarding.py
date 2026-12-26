"""test_boarding.py - the boarding fight. Run it from anywhere:

    python -W error netrunner\\test_boarding.py          (from Fun\\Starfall)
    python -W error -m unittest tests.test_boarding      (from the game folder, once boarding.py is merged into starfall\\)

It finds the game beside it (..\\game) or above it, and loads boarding.py from the game's starfall folder if it is
there, else from this folder, as starfall.boarding either way.
"""
import copy
import importlib
import importlib.util
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
GAME = next((p for p in (os.path.join(HERE, '..', 'game'), os.path.join(HERE, '..')) if os.path.isdir(os.path.join(p, 'starfall'))), None)
if GAME is None:
    raise SystemExit('Cannot find the game folder (a folder with starfall\\ in it) beside or above %s' % HERE)
sys.path.insert(0, os.path.abspath(GAME))

from starfall import core, dice, rng                                                     # noqa: E402

if os.path.isfile(os.path.join(GAME, 'starfall', 'boarding.py')):
    boarding = importlib.import_module('starfall.boarding')
else:
    _spec = importlib.util.spec_from_file_location('starfall.boarding', os.path.join(HERE, 'boarding.py'))
    boarding = importlib.util.module_from_spec(_spec)
    sys.modules['starfall.boarding'] = boarding
    _spec.loader.exec_module(boarding)

MARINE = {'Name': 'Bess Cole', 'Role': 'Marine', 'Skill': 'Gun Combat', 'Level': 2, 'Pay': 900}
MEDIC = {'Name': 'Emre Pike', 'Role': 'Medic', 'Skill': 'Medic', 'Level': 2, 'Pay': 800}
ENGINEER = {'Name': 'Joss Rao', 'Role': 'Engineer', 'Skill': 'Engineer', 'Level': 3, 'Pay': 700}
STEWARD = {'Name': 'Una Whit', 'Role': 'Steward', 'Skill': 'Broker', 'Level': 1, 'Pay': 600}
PILOT = {'Name': 'Kiri Vane', 'Role': 'Pilot', 'Skill': 'Pilot', 'Level': 1, 'Pay': 700}


def new_state(crew=(), marks=4000, skills=None, abilities=None, cargo=None):
    """The least of a game state the module reads: the captain, the ship, the strongbox, the day."""
    pc = {'Name': 'Ash Marlow', 'Abilities': dict({'STR': 7, 'DEX': 9, 'END': 7, 'INT': 7, 'EDU': 7, 'SOC': 7}, **(abilities or {})),
          'Skills': dict(skills if skills is not None else {'Gun Combat': 1}), 'Level': 1, 'Xp': 0}
    return {'Pc': pc, 'Ship': {'Name': 'Second Wind', 'Crew': [dict(c) for c in crew], 'Cargo': dict(cargo if cargo is not None else {'ore': 3, 'grain': 2}), 'Balance': 20000},
            'Marks': marks, 'Day': 10, 'Out': [], 'Screen': 'port', 'Flags': [], 'Rep': {}, 'Stats': {}}


class Scripted:
    """Puts chosen numbers on the dice: every rng.randint takes the next one; choice takes the first; shuffled keeps
    the order. A script that runs out fails the test loudly."""

    def __init__(self, test, rolls):
        self.rolls, self.test = list(rolls), test
        self.keep = (rng.randint, rng.choice, rng.shuffled)
        rng.randint = self.randint
        rng.choice = lambda items: list(items)[0]
        rng.shuffled = lambda items: list(items)
        test.addCleanup(self.restore)

    def randint(self, low, high):
        self.test.assertTrue(self.rolls, 'the script ran out of dice')
        value = self.rolls.pop(0)
        self.test.assertTrue(low <= value <= high, 'scripted %d is not on a %d..%d die' % (value, low, high))
        return value

    def restore(self):
        rng.randint, rng.choice, rng.shuffled = self.keep


def cmds(state):
    return [cmd for _, cmd in boarding.options(state)]


def label(state, cmd):
    return next(text for text, c in boarding.options(state) if c == cmd)


def do(state, cmd):
    state['Out'] = []
    boarding.act(state, cmd)
    return state['Out']


class StartTests(unittest.TestCase):
    def setUp(self):
        rng.init(5)

    def test_the_fight_opens_as_a_screen_and_remembers_where_to_go_back(self):
        s = new_state([MARINE, MEDIC])
        s['Screen'] = 'arrive'
        boarding.start(s, 'raiders', why='test')
        f = s['Boarding']
        self.assertEqual((s['Screen'], boarding.SCREEN, f['Back'], f['Over'], f['Round'], f['Room'], f['Why']), ('boarding', 'boarding', 'arrive', False, 1, 0, 'test'))
        self.assertEqual(s['Out'], ['The lock cycles without your leave. Lowlane raiders, through the lock.'])
        self.assertEqual([p['Name'] for p in f['Side']], ['Ash Marlow', 'Bess Cole', 'Emre Pike'])
        self.assertEqual(len(f['Party']), 3)
        self.assertIsNotNone(boarding.fight(s))
        self.assertIsNone(boarding.last(s))
        own = new_state()
        boarding.start(own, 'wake', text=['They are aboard.'])
        self.assertEqual(own['Out'], ['They are aboard.'])

    def test_up_to_three_hands_marines_first_then_a_medic_then_seniority(self):
        picked = boarding.pick_hands([STEWARD, ENGINEER, MEDIC, PILOT, MARINE])
        self.assertEqual([c['Name'] for c in picked], ['Bess Cole', 'Emre Pike', 'Joss Rao'])
        self.assertEqual(boarding.pick_hands([]), [])
        s = new_state([STEWARD, ENGINEER, MEDIC, PILOT, MARINE])
        boarding.start(s, 'marines')
        self.assertEqual(len(s['Boarding']['Side']), 4, 'you and three')
        self.assertEqual(len(s['Ship']['Crew']), 5, 'the crew list itself is not touched')

    def test_a_party_never_outnumbers_you_by_more_than_one(self):
        for crew, kind, count in (((), 'raiders', 2), ((), 'wake', 2), ((MARINE,), 'wake', 3), ((MARINE, MEDIC), 'wake', 4), ((MARINE, MEDIC, PILOT), 'marines', 4),
                                  ((MARINE, MEDIC, PILOT), 'raiders', 3)):
            s = new_state(crew)
            boarding.start(s, kind)
            self.assertEqual(len(s['Boarding']['Party']), count, (len(crew), kind))
            self.assertEqual(len({e['Name'] for e in s['Boarding']['Party']}), count, 'no two of them share a name')

    def test_who_is_who(self):
        s = new_state([MARINE, MEDIC, STEWARD], skills={'Gun Combat': 2, 'Medic': 0}, abilities={'DEX': 11, 'STR': 5, 'END': 11})
        boarding.start(s, 'raiders')
        you, marine, medic, steward = s['Boarding']['Side']
        self.assertEqual((you['Hp'], you['MaxHp'], you['Defence'], you['You'], you['Role']), (10 + 2, 12, 10 + 2, True, 'Captain'))
        self.assertEqual((you['Gun'], you['Melee'], you['Medic']), ([(2, 'Gun Combat'), (2, 'DEX')], [(-3, 'Melee'), (-1, 'STR')], 0))
        self.assertEqual((marine['Hp'], marine['Defence'], marine['Gun'], marine['Melee']), (14, 11, [(2, 'Gun Combat'), (2, 'Marine')], [(2, 'Melee'), (2, 'Marine')]))
        self.assertEqual((medic['Medic'], medic['Gun'], steward['Medic'], steward['Hp']), (2, [(0, 'no fighter')], None, 12))
        weak = new_state(abilities={'END': 2})
        boarding.start(weak, 'raiders')
        self.assertEqual(weak['Boarding']['Side'][0]['Hp'], 7, '10 - 3 (REV-01 CHANGE 6)')
        untrained = new_state(skills={})
        boarding.start(untrained, 'raiders')
        self.assertEqual((untrained['Boarding']['Side'][0]['Gun'][0], untrained['Boarding']['Side'][0]['Medic']), ((-3, 'Gun Combat'), None))

    def test_every_number_has_a_name_and_the_tuning_file_can_change_it(self):
        from starfall import tuning
        for name, value in boarding.RULES.items():
            self.assertEqual(boarding.rule(name), value, name)
        keep = dict(tuning._CACHE)
        self.addCleanup(lambda: (tuning._CACHE.clear(), tuning._CACHE.update(keep)))
        tuning._CACHE['all'] = {'Boarding': {'HandsMax': 1, 'GunDamage': '2d4'}}
        self.assertEqual((boarding.rule('HandsMax'), boarding.rule('GunDamage'), boarding.rule('PatchDc')), (1, '2d4', 12))
        self.assertEqual(len(boarding.pick_hands([MARINE, MEDIC])), 1)
        tuning._CACHE['all'] = {'Boarding': {'HpBase': 2}}
        frail = new_state(abilities={'END': 2})
        boarding.start(frail, 'raiders')
        self.assertEqual(frail['Boarding']['Side'][0]['Hp'], 4, 'nobody starts a fight with less than 4')
        for kind, party in boarding.PARTIES.items():
            self.assertEqual(sorted(party), ['Count', 'Defence', 'Gun', 'Hp', 'Melee', 'One', 'What'], kind)
        self.assertGreaterEqual(len(boarding.BOARDER_NAMES), max(p['Count'] for p in boarding.PARTIES.values()))


class ScreenTests(unittest.TestCase):
    def setUp(self):
        rng.init(5)
        self.s = new_state([MARINE, MEDIC])
        boarding.start(self.s, 'raiders')

    def test_the_body_says_where_you_are_and_how_everyone_is(self):
        s = self.s
        lines = boarding.body(s)
        self.assertEqual(lines[0], 'ROUND 1. The lock. You are in the open.')
        self.assertEqual(lines[2:6], ['YOUR SIDE', '  Ash Marlow         Captain   [######] 10/10  Defence 11', '  Bess Cole          Marine    [######] 14/14  Defence 11',
                                      '  Emre Pike          Medic     [######] 14/14  Defence 11'])
        self.assertEqual(lines[7], 'THEM: lowlane raiders')
        self.assertTrue(all(line.endswith('raider    [######] 6/6  Defence 11') for line in lines[8:]))
        self.assertEqual(len(lines), 11)
        f = s['Boarding']
        f['Cover'], f['Room'] = True, 2
        f['Side'][1]['Hp'], f['Side'][1]['Down'] = 0, True
        lines = boarding.body(s)
        self.assertEqual(lines[0], 'ROUND 1. The bridge. You are behind cover. There is nowhere left to fall back to.')
        self.assertEqual(lines[3:5], ['  Ash Marlow         Captain   [######] 10/10  Defence 15', '  Bess Cole          Marine    [------] 0/14  Defence 15  DOWN'])
        f['Melee'] = True
        self.assertEqual(boarding.body(s)[0][:44], 'ROUND 1. The bridge. You are hand to hand. T')
        self.assertTrue(boarding.body(s)[3].endswith('Defence 11'), 'cover counts for nothing in melee')
        self.assertTrue(all(len(line) <= 100 for line in boarding.body(s)))

    def test_the_orders_and_their_odds(self):
        s = self.s
        self.assertEqual(cmds(s), ['fire', 'close', 'cover', 'back', 'yield'])
        self.assertEqual(label(s, 'fire'), 'Fire. (3 of you: you 60%, Bess 70%, Emre 50%)', 'the captain: +1 Gun Combat +1 DEX against Defence 11; each hand by their own')
        self.assertEqual(label(s, 'close'), 'Close to melee. (you 35%, Bess 70%, Emre 50%; harder hits; cover stops counting for both sides)')
        self.assertEqual(label(s, 'cover'), 'Take cover. (+4 Defence; you fire at -2: you 50%, Bess 60%, Emre 40%)')
        self.assertEqual(label(s, 'back'), 'Fall back to the corridor. (They must come through the hatch after you.)')
        self.assertEqual(label(s, 'yield'), 'Yield. (They take the cargo and 10% of the strongbox, and go.)')
        f = s['Boarding']
        f['Cover'] = True
        self.assertEqual(cmds(s), ['fire', 'close', 'back', 'yield'], 'already in cover')
        self.assertEqual(label(s, 'fire'), 'Fire. (3 of you: you 50%, Bess 60%, Emre 40%)')
        f['Hatch'] = True
        self.assertEqual(label(s, 'fire'), 'Fire. (3 of you: you 60%, Bess 70%, Emre 50%)', 'they are in the hatch: +2')
        f['Melee'], f['Cover'], f['Hatch'] = True, False, False
        self.assertEqual(cmds(s), ['close', 'back', 'yield'])
        self.assertEqual(label(s, 'close'), 'Fight on, hand to hand. (3 of you: you 35%, Bess 70%, Emre 50%)')
        f['Room'] = 2
        self.assertEqual(cmds(s), ['close', 'yield'], 'the bridge is the last compartment')
        f['Side'][1]['Down'] = f['Side'][2]['Down'] = True
        self.assertEqual(label(s, 'close'), 'Fight on, hand to hand. (1 of you: 35%)')

    def test_the_medic_is_offered_only_when_there_is_someone_to_patch(self):
        s = self.s
        f = s['Boarding']
        self.assertNotIn('patch', cmds(s))
        f['Side'][0]['Hp'] = 4
        self.assertEqual(label(s, 'patch'), 'Emre Pike patches you. (Medic, DC 12, 55%; Emre Pike does not fire)')
        f['Side'][1]['Hp'], f['Side'][1]['Down'] = 0, True
        self.assertEqual(label(s, 'patch')[:28], 'Emre Pike patches Bess Cole.', 'someone down comes before someone hurt')
        f['Side'][2]['Down'] = True
        self.assertNotIn('patch', cmds(s), 'the medic is down and nobody else is one')
        both = new_state([MARINE, MEDIC], skills={'Medic': 0})
        boarding.start(both, 'raiders')
        both['Boarding']['Side'][1]['Hp'] = 3
        self.assertEqual(label(both, 'patch')[:28], 'Emre Pike patches Bess Cole.', 'the better medic does it: the hand at 2, not the captain at 0')
        own = new_state([MARINE], skills={'Medic': 1, 'Gun Combat': 0}, abilities={'EDU': 11})
        boarding.start(own, 'raiders')
        own['Boarding']['Side'][1]['Hp'] = 2
        self.assertEqual(label(own, 'patch'), 'Patch Bess Cole yourself. (Medic, DC 12, 60%; you do not fire)')
        own['Boarding']['Side'][1]['Hp'] = 14
        own['Boarding']['Side'][0]['Hp'] = 1
        self.assertNotIn('patch', cmds(own), 'a medic does not patch themselves in a fight')

    def test_every_order_offered_is_taken_and_one_not_offered_is_refused(self):
        s = self.s
        for cmd in cmds(s):
            probe = copy.deepcopy(s)
            out = do(probe, cmd)
            self.assertNotIn('(That is not something you can do just now.)', out, cmd)
        for cmd in ('patch', 'dance', '', 'run'):
            probe = copy.deepcopy(s)
            before = rng.state()
            self.assertEqual(do(probe, cmd), ['(That is not something you can do just now.)'], cmd)
            self.assertEqual((probe['Boarding']['Round'], rng.state()), (1, before), 'a refused order costs no round and no dice')
        melee = copy.deepcopy(s)
        melee['Boarding']['Melee'] = True
        self.assertEqual(do(melee, 'fire'), ['(That is not something you can do just now.)'])
        self.assertEqual(do(melee, 'cover'), ['(That is not something you can do just now.)'])
        last_room = copy.deepcopy(s)
        last_room['Boarding']['Room'] = 2
        self.assertEqual(do(last_room, 'back'), ['(That is not something you can do just now.)'])


class RoundTests(unittest.TestCase):
    """Each test puts its own numbers on the dice, so every line is known."""

    def start(self, crew=(MARINE,), kind='raiders', **kw):
        s = new_state(crew, **kw)
        dice_now = Scripted(self, [])
        boarding.start(s, kind)
        s['Out'] = []
        return s, dice_now

    def test_fire_every_one_of_yours_then_every_one_of_theirs_each_roll_shown(self):
        s, script = self.start()
        script.rolls += [15, 4,          # the captain hits Scar for 4
                         3,              # the marine misses
                         18, 5,          # Scar hits the captain for 5
                         2,              # Lodge misses
                         9]              # Stroop: 9 + 1 = 10 against Defence 11, a miss
        out = do(s, 'fire')
        self.assertEqual(out, ['[ROLL] Ash Marlow, gun at Scar: d20 15 +1 Gun Combat +1 DEX = 17 vs Defence 11. HIT.', '  4 damage. Scar has 2 left.',
                               '[ROLL] Bess Cole, gun at Scar: d20 3 +2 Gun Combat +2 Marine = 7 vs Defence 11. MISS.',
                               '[ROLL] Scar, gun at Ash Marlow: d20 18 +1 Gun Combat = 19 vs Defence 11. HIT.', '  5 damage. Ash Marlow has 5 left.',
                               '[ROLL] Lodge, gun at Ash Marlow: d20 2 +1 Gun Combat = 3 vs Defence 11. MISS.',
                               '[ROLL] Stroop, gun at Ash Marlow: d20 9 +1 Gun Combat = 10 vs Defence 11. MISS.'])
        self.assertEqual((s['Boarding']['Round'], script.rolls), (2, []))
        self.assertTrue(all(dice.is_roll(line) or line.startswith('  ') for line in out), 'every roll is a [ROLL] line')

    def test_meeting_the_defence_is_a_hit_and_one_short_is_not(self):
        s, script = self.start(crew=())
        script.rolls += [9, 1, 1, 1]                     # 9 + 2 = 11 against 11: a hit for 1; both of them roll a natural 1
        self.assertIn('HIT', do(s, 'fire')[0])
        script.rolls += [8, 1, 1]                        # 8 + 2 = 10
        self.assertIn('MISS', do(s, 'fire')[0])

    def test_cover_adds_to_your_defence_and_costs_your_aim(self):
        s, script = self.start(crew=())
        script.rolls += [10,                             # the captain: 10 + 2 - 2 = 10 against 11, a miss from cover
                         13, 14, 4]                      # 13 + 1 = 14 against 15: a miss; 14 + 1 = 15: a hit for 4
        out = do(s, 'cover')
        self.assertEqual(out[0], 'Heads down. Whatever is bolted to the deck is between you and them now.')
        self.assertEqual(out[1], '[ROLL] Ash Marlow, gun at Scar: d20 10 +1 Gun Combat +1 DEX -2 from cover = 10 vs Defence 11. MISS.')
        self.assertEqual(out[2:], ['[ROLL] Scar, gun at Ash Marlow: d20 13 +1 Gun Combat = 14 vs Defence 15. MISS.',
                                   '[ROLL] Lodge, gun at Ash Marlow: d20 14 +1 Gun Combat = 15 vs Defence 15. HIT.', '  4 damage. Ash Marlow has 6 left.'])
        self.assertTrue(s['Boarding']['Cover'])

    def test_closing_to_melee_hits_harder_and_cover_stops_counting(self):
        s, script = self.start(crew=(MARINE,), kind='wake')
        s['Boarding']['Cover'] = True
        script.rolls += [20, 6,                          # the captain, untrained with a blade, on a natural 20: 6 + 1 = 7
                         10, 3,                          # the marine: 10 + 4 = 14 against 12: 3 + 1 = 4
                         8, 2,                           # Scar is down. Lodge: 8 + 3 = 11 against Defence 11 (no cover now): 2 + 1 = 3
                         1]                              # Stroop: a natural 1 never hits
        out = do(s, 'close')
        self.assertEqual(out[0], 'You go in. Too close for anybody to hide now.')
        self.assertEqual(out[1:3], ['[ROLL] Ash Marlow, blade at Scar: d20 20 (natural 20) -3 Melee = 17 vs Defence 12. HIT.', '  7 damage. Scar has 1 left.'])
        self.assertEqual(out[3:5], ['[ROLL] Bess Cole, blade at Scar: d20 10 +2 Melee +2 Marine = 14 vs Defence 12. HIT.', '  4 damage. Scar is DOWN.'])
        self.assertEqual(out[5:7], ['[ROLL] Lodge, blade at Ash Marlow: d20 8 +3 Melee = 11 vs Defence 11. HIT.', '  3 damage. Ash Marlow has 7 left.'])
        self.assertIn('(natural 1)', out[7])
        self.assertEqual(script.rolls, [], 'the one who is down did not roll')
        f = s['Boarding']
        self.assertEqual((f['Melee'], f['Cover'], [e['Down'] for e in f['Party']]), (True, False, [True, False, False]))
        script.rolls += [2, 2, 2, 2]
        self.assertEqual(do(s, 'close')[0][:40], '[ROLL] Ash Marlow, blade at Lodge: d20 2', 'fighting on says nothing new and goes for someone standing')

    def test_falling_back_costs_them_a_round_and_puts_them_in_the_hatch(self):
        s, script = self.start(crew=())
        s['Boarding']['Melee'] = True
        out = do(s, 'back')
        self.assertEqual(out, ['You give ground: back through the hatch into the corridor, dragging whoever cannot walk.',
                               'They come on after you. For one round they are in the hatch, in the open.'])
        f = s['Boarding']
        self.assertEqual((f['Room'], f['Melee'], f['Cover'], f['Hatch'], f['Round'], script.rolls), (1, False, True, True, 2, []), 'nobody rolled: they spent the round following')
        script.rolls += [9, 3, 1, 1]
        out = do(s, 'fire')
        self.assertEqual(out[0], '[ROLL] Ash Marlow, gun at Scar: d20 9 +1 Gun Combat +1 DEX -2 from cover +2 they are in the hatch = 11 vs Defence 11. HIT.')
        self.assertFalse(f['Hatch'], 'the hatch is one volley')
        script.rolls += [9, 1, 1]
        self.assertIn('= 9 vs Defence 11. MISS.', do(s, 'fire')[0])
        do(s, 'back')
        self.assertEqual((f['Room'], boarding.ROOMS[f['Room']]), (2, 'the bridge'))
        self.assertNotIn('back', cmds(s))

    def test_at_zero_a_person_is_down_not_dead_and_is_left_alone(self):
        s, script = self.start(crew=(MARINE,), abilities={'END': 2})          # the captain has 7 max HP
        s['Boarding']['Side'][0]['Hp'] = 5
        script.rolls += [2, 2,                           # yours miss
                         19, 6,                          # Scar hits the captain for 6
                         19, 2,                          # Lodge and Stroop now have only the marine to go for
                         2]
        out = do(s, 'fire')
        self.assertIn('  6 damage. Ash Marlow is DOWN, breathing, out of it.', out)
        self.assertIn('[ROLL] Lodge, gun at Bess Cole: d20 19 +1 Gun Combat = 20 vs Defence 11. HIT.', out)
        f = s['Boarding']
        self.assertEqual((f['Side'][0]['Hp'], f['Side'][0]['Down'], s['Screen']), (0, True, 'boarding'), 'the fight goes on with the captain down')
        self.assertEqual(label(s, 'fire'), 'Fire. (1 of you: 70%)')
        self.assertTrue(boarding.body(s)[3].endswith('0/7  Defence 11  DOWN'))

    def test_the_medic_patches_instead_of_firing(self):
        s, script = self.start(crew=(MARINE, MEDIC))
        f = s['Boarding']
        f['Side'][1]['Hp'], f['Side'][1]['Down'] = 0, True
        script.rolls += [10, 3,                          # Medic: 10 + 2 = 12 against DC 12: up with 3
                         2, 2,                           # the captain and the marine (back up) both miss; the medic does not fire
                         2, 2, 2]
        out = do(s, 'patch')
        self.assertEqual(out[:2], ['[ROLL] Emre Pike, patching Bess Cole: d20 10 +2 Medic = 12 vs DC 12. SUCCESS.', '  Bess Cole is back on their feet, 3 of 14.'])
        self.assertEqual([line.split(',')[0] for line in out[2:4]], ['[ROLL] Ash Marlow', '[ROLL] Bess Cole'])
        self.assertFalse(any(line.startswith('[ROLL] Emre Pike, gun') for line in out))
        self.assertEqual((f['Side'][1]['Hp'], f['Side'][1]['Down']), (3, False))
        f['Side'][0]['Hp'] = 5
        script.rolls += [9, 2, 2, 2, 2, 2]               # 9 + 2 = 11: failed
        out = do(s, 'patch')
        self.assertEqual(out[:2], ['[ROLL] Emre Pike, patching Bess Cole: d20 9 +2 Medic = 11 vs DC 12. FAILED.', '  Not this round. There is too much blood and not enough light.'])
        f['Side'][1]['Hp'] = 14
        script.rolls += [15, 4, 2, 2, 2, 2, 2]
        out = do(s, 'patch')
        self.assertEqual(out[1], '  Ash Marlow is steadier, 9 of 10.')
        f['Side'][0]['Hp'] = 9
        script.rolls += [15, 4, 2, 2, 2, 2, 2]
        do(s, 'patch')
        self.assertEqual(f['Side'][0]['Hp'], 10, 'never above the top')


class EndTests(unittest.TestCase):
    def start(self, crew=(MARINE,), kind='raiders', **kw):
        s = new_state(crew, **kw)
        script = Scripted(self, [])
        s['Screen'] = 'arrive'
        boarding.start(s, kind, why='a test', then={'Job': 7})
        return s, script

    def test_half_of_them_down_and_the_rest_break(self):
        s, script = self.start(crew=(MARINE,))
        for e in s['Boarding']['Party'][:1]:
            e['Hp'], e['Down'] = 0, True
        script.rolls += [15, 6, 2]                       # the captain puts a second one down; two of three is over half
        out = do(s, 'fire')
        self.assertIn('They have had enough. The ones who can still run drag the others back to their boat, and it cuts loose.', out)
        self.assertIn('What they left behind is worth 240 mk.', out)
        self.assertIn('  +150 XP (boarders repelled)', out)
        result = boarding.last(s)
        self.assertEqual((result['How'], result['PutDown'], result['Marks'], result['Rounds'], result['Down'], result['Then'], result['Why'], result['Kind']),
                         ('broke', 2, 240, 1, [], {'Job': 7}, 'a test', 'raiders'))
        self.assertEqual((s['Marks'], s['Screen'], s['Ship']['Cargo'], s['Day']), (4240, 'arrive', {'ore': 3, 'grain': 2}, 10))
        self.assertIsNone(boarding.fight(s))
        self.assertEqual(boarding.options(s), [('Stand down.', 'done')])
        self.assertEqual(boarding.body(s), ['The deck is quiet.'])
        self.assertEqual(do(s, 'fire'), [], 'an order after the end does nothing')

    def test_exactly_half_down_is_enough(self):
        s, script = self.start(crew=())                  # a lone captain meets two
        self.assertEqual(len(s['Boarding']['Party']), 2)
        script.rolls += [15, 6]
        do(s, 'fire')
        self.assertEqual((boarding.last(s)['How'], boarding.last(s)['PutDown']), ('broke', 1))

    def test_standing_down_with_nobody_of_yours_standing_is_a_loss(self):
        s, script = self.start(crew=())
        s['Boarding']['Side'][0]['Hp'], s['Boarding']['Side'][0]['Down'] = 0, True
        self.assertEqual(cmds(s), ['done'])
        do(s, 'done')
        self.assertEqual(boarding.last(s)['How'], 'ransomed')

    def test_one_of_three_down_is_not_yet_half(self):
        s, script = self.start(crew=(MARINE,))
        script.rolls += [15, 6, 2, 2, 2]                 # one of three down; the two standing answer
        do(s, 'fire')
        self.assertEqual((s['Screen'], len(boarding.standing(s['Boarding']['Party']))), ('boarding', 2))

    def test_every_one_of_them_down_is_won(self):
        s, script = self.start(crew=())
        s['Boarding']['Party'][0]['Hp'] = 1
        s['Boarding']['Party'][1]['Hp'] = 1
        s['Boarding']['Party'][1]['Down'] = False
        boarding.RULES['BreakShare'] = 101               # nobody breaks in this test
        self.addCleanup(lambda: boarding.RULES.update(BreakShare=50))
        script.rolls += [15, 1, 2]                       # one down, the other answers and misses
        do(s, 'fire')
        self.assertEqual(s['Screen'], 'boarding')
        script.rolls += [15, 1]
        out = do(s, 'fire')
        self.assertEqual((out[2], boarding.last(s)['How'], s['Marks']), ('The last of them is down.', 'won', 4240))

    def test_yield_costs_the_cargo_and_a_tenth(self):
        s, script = self.start()
        out = do(s, 'yield')
        self.assertEqual(out[0], 'You put your hands where they can see them. They are quick about it: 5 lots of cargo and 400 mk from the strongbox, and they are gone.')
        self.assertEqual(out[1], '  +40 XP (boarded, and still flying)')
        result = boarding.last(s)
        self.assertEqual((result['How'], result['Marks'], result['Cargo'], result['Days']), ('yielded', -400, 5, 0))
        self.assertEqual((s['Marks'], s['Ship']['Cargo'], s['Screen'], script.rolls), (3600, {}, 'arrive', []))
        one = new_state(cargo={'ore': 1}, marks=-50)
        boarding.start(one, 'raiders')
        self.assertIn('1 lot of cargo and 0 mk', do(one, 'yield')[0], 'a debt is not a strongbox')
        self.assertEqual(one['Marks'], -50)

    def lose(self, **kw):
        s, script = self.start(crew=(MARINE,), abilities={'END': 2}, **kw)
        s['Boarding']['Side'][0]['Hp'] = 5
        s['Boarding']['Side'][1]['Hp'] = 1
        script.rolls += [2, 2, 19, 6, 19, 1]             # yours miss; the captain (5) and the marine (1) go down
        return s, do(s, 'fire')

    def test_lost_with_a_strongbox_is_a_ransom(self):
        s, out = self.lose()
        self.assertIn('They are businesslike. 1,000 mk buys the ship and everyone aboard her back, the hold is theirs anyway, and they leave you the drive.', out)
        self.assertEqual(out[-1], 'Ash Marlow and Bess Cole are back on their feet by the next watch. Nobody is dead.')
        result = boarding.last(s)
        self.assertEqual((result['How'], result['Marks'], result['Cargo'], result['Days'], result['Note'], result['Down']),
                         ('ransomed', -1000, 5, 1, 0, ['Ash Marlow', 'Bess Cole']))
        self.assertEqual((s['Marks'], s['Day'], s['Ship']['Cargo'], s['Ship']['Balance'], s['Screen']), (3000, 11, {}, 20000, 'arrive'))
        self.assertEqual(s['Pc']['Xp'], 40)
        self.assertEqual(len(s['Ship']['Crew']), 1, 'the hand is still aboard')

    def test_lost_with_nothing_to_pay_is_a_prize_court_and_never_the_end(self):
        s, out = self.lose(marks=499)
        self.assertIn('A prize court hands her back 6 days later, against a note for 5,000 mk on top of what you already owe on her.', out)
        result = boarding.last(s)
        self.assertEqual((result['How'], result['Marks'], result['Note'], result['Days']), ('taken', 0, 5000, 6))
        self.assertEqual((s['Marks'], s['Day'], s['Ship']['Balance'], s['Ship']['Cargo'], s['Screen']), (499, 16, 25000, {}, 'arrive'))
        edge, _ = self.lose(marks=500)
        self.assertEqual((boarding.last(edge)['How'], edge['Marks']), ('ransomed', 375), 'exactly the floor can be ransomed')

    def test_one_down_reads_as_one(self):
        s, script = self.start(crew=(MARINE,))
        s['Boarding']['Side'][1]['Hp'], s['Boarding']['Side'][1]['Down'] = 0, True
        for e in s['Boarding']['Party'][:2]:
            e['Hp'], e['Down'] = 0, True
        out = do(s, 'done')
        self.assertEqual(out[-1], 'Bess Cole is back on their feet by the next watch. Nobody is dead.')


class WholeFightTests(unittest.TestCase):
    """Real dice, many seeds: a fight always ends, soon, in one of the five ways, and never breaks the state."""

    def play(self, seed, crew, kind, pick):
        rng.init(seed)
        s = new_state(crew, marks=1000 + seed * 37)
        boarding.start(s, kind)
        rounds = 0
        while s['Screen'] == 'boarding':
            rounds += 1
            self.assertLess(rounds, 80, 'seed %d never ended' % seed)
            options = boarding.options(s)
            self.assertTrue(options and all(isinstance(text, str) and isinstance(cmd, str) for text, cmd in options))
            self.assertTrue(all(isinstance(line, str) for line in boarding.body(s)))
            out = do(s, pick(s, [cmd for _, cmd in options], rounds))
            self.assertNotIn('(That is not something you can do just now.)', out)
        return s, rounds

    def test_every_seed_ends_soon_and_nobody_is_dead(self):
        ways, longest = set(), 0
        policies = (lambda s, o, n: 'fire' if 'fire' in o else 'close', lambda s, o, n: 'close',
                    lambda s, o, n: 'patch' if 'patch' in o else ('back' if 'back' in o and n % 3 == 0 else ('cover' if 'cover' in o else o[0])),
                    lambda s, o, n: o[(n * 7 + len(o)) % len(o)] if o[(n * 7 + len(o)) % len(o)] != 'yield' else o[0])
        for seed in range(1, 121):
            crew = ((), (MARINE,), (MARINE, MEDIC), (MARINE, MEDIC, ENGINEER, STEWARD))[seed % 4]
            kind = sorted(boarding.PARTIES)[seed % 3]
            before_crew = len(crew)
            s, rounds = self.play(seed, crew, kind, policies[seed % len(policies)])
            result = boarding.last(s)
            ways.add(result['How'])
            longest = max(longest, rounds)
            self.assertIn(result['How'], ('won', 'broke', 'ransomed', 'taken'))
            self.assertEqual((s['Screen'], len(s['Ship']['Crew'])), ('port', before_crew), 'back where you were, with everyone you had')
            self.assertGreaterEqual(s['Marks'], 0)
            self.assertEqual(result['Marks'] > 0, result['How'] in ('won', 'broke'))
            self.assertEqual(s['Day'], 10 + result['Days'])
            self.assertTrue(all(dice.is_roll(line) or not line.startswith('[') for line in s['Out']))
        self.assertEqual(ways, {'won', 'broke', 'ransomed', 'taken'} & ways)
        self.assertTrue({'broke', 'ransomed'} <= ways, ways)
        self.assertLessEqual(longest, 40, 'short rounds, short fights')

    def test_the_same_seed_is_the_same_fight(self):
        pick = lambda s, o, n: 'fire' if 'fire' in o else 'close'                        # noqa: E731
        a, _ = self.play(31, (MARINE, MEDIC), 'wake', pick)
        b, _ = self.play(31, (MARINE, MEDIC), 'wake', pick)
        c, _ = self.play(32, (MARINE, MEDIC), 'wake', pick)
        self.assertEqual(a, b)
        self.assertNotEqual(a['Boarding'], c['Boarding'])

    def test_it_stands_beside_the_real_game(self):
        """With a captain made by the real game: the module reads only what INTERFACE.md section 3 says it may."""
        import random
        from starfall import game
        s = game.new_game(9)
        chooser = random.Random(9)
        while s['Screen'] in ('create', 'scene', 'arrive'):
            game.command(s, chooser.choice(game.view(s)['Options'])['Cmd'])
        keys_before = set(s)
        s['Out'] = []
        boarding.start(s, 'raiders')
        turns = 0
        while s['Screen'] == 'boarding' and turns < 80:
            turns += 1
            do(s, [cmd for _, cmd in boarding.options(s)][0])
        self.assertEqual(s['Screen'], 'port')
        self.assertEqual(set(s) - keys_before, {'Boarding'}, 'one key of its own, and nothing else added')
        self.assertTrue(boarding.last(s)['Over'])

    def test_none_of_the_words_the_game_bans(self):
        banned = ['the Drift', 'Concord', 'the Fold', 'Fold-', 'ticket', 'Ticket', 'Belter', 'Guild', 'Fixer', 'Imperium', 'Jump drive', 'Credits', 'credits', 'Cr ',
                  'parsec', 'Starport', 'low berth', 'Scout Service', 'Free Trader', 'Far Trader', 'Mustering', 'the Matrix']
        with open(boarding.__file__, encoding='utf-8') as handle:
            text = handle.read()
        for word in banned:
            self.assertNotIn(word, text, word)
        for forbidden in ('import random', 'tkinter', 'open('):
            self.assertNotIn(forbidden, text, 'section 3: no random, no Tk, no file writes')


if __name__ == '__main__':
    unittest.main()
