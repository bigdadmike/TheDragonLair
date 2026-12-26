"""CLR-15 + GEM-40 + GEM-28 regression suite (path-independent)."""
import json, os, sys, unittest

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from clearance import rules, sheet, VERSION
from clearance.world import World, _foes_move_label, data as load_mission


def _setup_world(seed=42, name='Hester', cls='Lift Attendant'):
    w = World(seed)
    sks = sheet.klass(cls)['Skills'][:2]
    for cmd in ('ring', 'style thick', 'dice sunny', 'name ' + name, 'class ' + cls, 'score auto',
                'skill ' + sks[0], 'skill ' + sks[1], 'sign', 'envelope', 'begin'):
        w.act(cmd)
    return w


class TestCLR15(unittest.TestCase):
    def test_version_and_words_cleanup(self):
        self.assertGreaterEqual(tuple(map(int, VERSION.split('.'))), (0, 4, 2))
        m1 = load_mission('mission01')
        self.assertNotIn('VANE', json.dumps(m1))
        self.assertIn('MR BERTRAM LOWE, RECEIVING', m1['Scenes']['s5']['Text'][0])
        m5 = load_mission('mission05')
        self.assertNotIn('STAND-IN', json.dumps(m5))
        self.assertEqual(sheet.book()['Skills']['Queueing'], 'Con')

    def test_dynamic_foe_move_label(self):
        self.assertEqual(_foes_move_label([{'name': 'a Wellness officer', 'down': False}]), 'A Wellness officer moves.')
        self.assertEqual(_foes_move_label([{'name': 'the press', 'down': False}]), 'The press moves.')
        self.assertEqual(_foes_move_label([{'name': 'a steward of the Sub-Committee', 'down': False}]), 'A steward of the Sub-Committee moves.')
        self.assertEqual(_foes_move_label([{'name': 'a steward of the Sub-Committee', 'down': False}, {'name': 'another steward', 'down': False}]), 'The stewards move.')
        self.assertEqual(_foes_move_label([{'name': 'Usher Perpetua Nolan', 'down': False}, {'name': 'Mr Hobb', 'down': False}]), 'Usher Nolan and the Mr Hobbs move.')
        self.assertEqual(_foes_move_label([{'name': 'the senior Hygiene Unit', 'down': False}, {'name': 'a Hygiene Unit', 'down': False}]), 'The Hygiene Units move.')

    def test_review_smile_spend_and_auto_teammate_review(self):
        w = _setup_world(42, 'Hester', 'Archivist')
        w.screen = 'debrief'
        w.team[0]['smiles'] = 7
        w.team[1]['smiles'] = 5
        w.flags.add('order-did')
        out = w.act('order done')
        if w.report:
            out += w.act('answer nothing')
        self.assertTrue(any("SUNNY reviews " in l for l in out))
        self.assertEqual(w.team[1]['smiles'], 0)
        opts = dict((cmd, lab) for lab, cmd in w.options())
        for k in ('review 5', 'review 6', 'review 7'):
            self.assertIn(k, opts)
        w.act('review 5')
        self.assertEqual(w.team[0]['smiles'], 3)  # 7 + 1 (order done) - 5 (review 5)

    def test_mission4_act_commendation_floor(self):
        w = _setup_world(7, 'Pippa', 'Technician')
        w.mi = 3
        w.mission = load_mission('mission04')
        w.team[0]['stars'] = 2
        w.team[1]['stars'] = 1
        lines = w._end()
        self.assertTrue(any('ACT COMMENDATION' in l.upper() for l in lines))
        self.assertEqual(w.team[0]['stars'], 2)  # 2-star floor preserves existing 2-star
        self.assertEqual(w.team[1]['stars'], 2)  # 1-star lifted to 2-star floor

    def test_mission6_double_gap_free_spare(self):
        w = _setup_world(7, 'Pippa', 'Technician')
        v = w.team[0]
        v['free_spare'] = 1
        sp_lines = rules.spare(v, w.dice, 'thick')
        self.assertTrue(any('second roll' in l for l in sp_lines))
        self.assertEqual(len(v.get('gaps', [])), 2)
        self.assertEqual(v['free_spare'], 0)

    def test_express_lift_dedup_on_m4_s2(self):
        w = _setup_world(11, 'Hester', 'Lift Attendant')
        w.mi = 3
        w.mission = load_mission('mission04')
        for v in w.team:
            v['level'] = 2
        w.goto('s2')
        cmds = [c for _, c in w.options()]
        express_cmds = [c for c in cmds if c.endswith('__express')]
        self.assertEqual(express_cmds, ['pick trade__express'])
        out = w.act('pick trade__express')
        txt = '\n'.join(out)
        self.assertIn('Express', txt)
        self.assertNotIn('Odile Thrupp', txt)
        self.assertEqual(w.scene, 's3')

    def test_to_json_and_from_json_deep_copy(self):
        w1 = _setup_world(15, 'Ada', 'Courier')
        w1.goto('s4')  # M1 Hygiene fight
        j = w1.to_json()
        w2 = World.from_json(j)
        self.assertIsNot(w1.team[0], w2.team[0])
        self.assertIsNot(w1.fight, w2.fight)
        w2.team[0]['spares'] -= 1
        w2.team[0]['frowns'] += 1
        w2.fight['foes'][0]['hp'] = 0
        self.assertEqual(w1.team[0]['spares'], rules.SPARES)
        self.assertEqual(w1.team[0]['frowns'], 0)
        self.assertGreater(w1.fight['foes'][0]['hp'], 0)

    def test_mop_up_recomputes_is_const_and_triggers_body_stops(self):
        w = _setup_world(1, 'Dora', 'Hygienist')
        w.team[0]['level'] = 2
        w.screen = 'fight'
        w.fight = {
            'foes': [
                {'name': 'a Hygiene Unit', 'rank': 1, 'hp': 1, 'max': 11, 'ac': 5, 'hit': 3, 'dmg': (1, 4, 1), 'down': False, 'body': False},
                {'name': 'the press', 'rank': 1, 'hp': 1, 'max': 11, 'ac': 5, 'hit': 3, 'dmg': (1, 4, 1), 'down': False, 'body': True},
                {'name': "the press's right arm", 'rank': 1, 'hp': 8, 'max': 8, 'ac': 11, 'hit': 3, 'dmg': (1, 4, 1), 'down': False, 'body': False},
            ],
            'round': 1, 'turn': 0,
            'F': {'Hit': '{foe} hits {who}.', 'Down': '{foe} stops.', 'BodyStops': True, 'After': 'end'},
            'acted': set(), 'spares_before': 0,
        }
        w.dice.forced = [18, 18]  # both hit and Mop Up hit
        out = w.act('fight hit 0')
        txt = '\n'.join(out)
        self.assertIn('Mop Up', txt)
        self.assertIn('goes still', txt)
        self.assertIsNone(w.fight)  # BodyStops ended the fight!

        # Part B: dropping a construct must NOT carry +2 Thorough damage onto a non-construct nxt_foe
        w2 = _setup_world(2, 'Dora', 'Hygienist')
        w2.team[0]['level'] = 2
        w2.team[0]['scores']['Str'] = 10
        w2.team[0]['scores']['Dex'] = 10  # ensure dm = 0 regardless of d8/d6 weapon
        w2.team[0]['weapon'] = {'name': 'test baton', 'dmg': [1, 1]}  # always rolls 1 dmg
        w2.screen = 'fight'
        w2.fight = {
            'foes': [
                {'name': 'a Hygiene Unit', 'rank': 1, 'hp': 1, 'max': 11, 'ac': 5, 'hit': 3, 'dmg': (1, 4, 1), 'down': False, 'body': False},
                {'name': 'a Wellness officer', 'rank': 1, 'hp': 10, 'max': 10, 'ac': 5, 'hit': 3, 'dmg': (1, 4, 1), 'down': False, 'body': False},
            ],
            'round': 1, 'turn': 0,
            'F': {'Hit': '{foe} hits {who}.', 'Down': '{foe} stops.', 'After': 'end'},
            'acted': set(), 'spares_before': 0,
        }
        w2.dice.forced = [18, 18]  # hit first foe, then Mop Up hits Wellness officer
        out2 = w2.act('fight hit 0')
        self.assertEqual(w2.fight['foes'][1]['hp'], 9)  # 1 dmg only (not 1+2=3!)
        self.assertTrue(any('1 Mop Up damage' in l for l in out2))

    def test_stand_clear_gated_to_level_2(self):
        # Level 1 Safety Steward must NOT intercept with Stand Clear!
        w1 = _setup_world(1, 'Stew', 'Safety Steward')
        w1.screen = 'fight'
        w1.fight = {
            'foes': [{'name': 'a Hygiene Unit', 'rank': 1, 'hp': 10, 'max': 10, 'ac': 11, 'hit': 3, 'dmg': (1, 4, 1), 'down': False}],
            'round': 1, 'turn': 0,
            'F': {'Hit': '{foe} hits {who}.', 'Down': '{foe} stops.', 'After': 'end'},
            'acted': set(), 'spares_before': 0,
        }
        for v in w1.team[1:]:
            v['hp'] = 1  # low HP so Lv2 Stand Clear would trigger if unlocked
        out1 = w1._foes_turn()
        self.assertFalse(any('Stand Clear!' in l for l in out1))

        # Level 2 Safety Steward DOES intercept for a low-HP ally when targeting non-steward
        w2 = _setup_world(2, 'Stew', 'Safety Steward')
        w2.team[0]['level'] = 2
        w2.screen = 'fight'
        w2.fight = {
            'foes': [{'name': 'a Hygiene Unit', 'rank': 1, 'hp': 10, 'max': 10, 'ac': 11, 'hit': 3, 'dmg': (1, 4, 1), 'down': False}],
            'round': 1, 'turn': 0,
            'F': {'Hit': '{foe} hits {who}.', 'Down': '{foe} stops.', 'After': 'end'},
            'acted': set(), 'spares_before': 0,
        }
        for v in w2.team[1:]:
            v['hp'] = 1
        # Force foe to pick team[1] (index 2 in 1..4)
        w2.dice.r = type('DummyR', (), {'randint': lambda self, a, b: 2 if b == 4 else 1})()
        out2 = w2._foes_turn()
        self.assertTrue(any('Stand Clear!' in l for l in out2))

    def test_pep_talk_is_turn_action_with_cha_cap(self):
        w = _setup_world(5, 'Clem', 'Morale Officer')
        w.team[0]['scores']['Cha'] = 12  # Cha mod = +1 -> cap 1/mission
        out_start = w.goto('s4')  # M1 Hygiene fight
        self.assertFalse(any('Pep Talk' in l for l in out_start))
        self.assertEqual(w.team[0]['temp_hp'], 0)
        opts = [c for _, c in w.options()]
        self.assertIn('fight peptalk', opts)
        out_pep = w.act('fight peptalk')
        self.assertTrue(any('Pep Talk' in l for l in out_pep))
        self.assertGreater(sum(v['temp_hp'] for v in w.team), 0)
        # Turn spent; next hero is teammate, and once cap is hit Clem no longer sees Pep Talk
        w.fight['acted'].clear()
        opts2 = [c for _, c in w.options()]
        self.assertNotIn('fight peptalk', opts2)


if __name__ == '__main__':
    unittest.main()
