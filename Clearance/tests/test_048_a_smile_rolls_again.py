"""0.4.8 (Gandor's core rules, 5, and his yes of 12-22 23:18): one Smile rolls one d20 again, once a scene."""
import copy
import json
import os
import random
import sys
import unittest

sys.path[:0] = [os.path.dirname(os.path.abspath(__file__))]
from test_047_secret_orders import boot  # noqa: E402
from clearance import rules  # noqa: E402
from clearance.world import World  # noqa: E402


def cards(w):
    return [c for _, c in w.options()]


def failing(kind='check', ask=True, own=False, smiles=2, start=1):
    """A world with a card in hand whose roll will fail and could go again; (world, card)."""
    for seed in range(start, start + 400):
        w = boot(seed, own=own)
        w.team[0]['smiles'] = smiles
        R = random.Random(seed)
        for _ in range(12):
            if w.screen != 'scene':
                break
            picks = [c for c in cards(w) if c.startswith('pick ')]
            for c in picks:
                ch = next((k for k in w.choices() if 'pick ' + k['Id'] == c), None)
                if ch and ch['Do'].get(kind) and '__' not in c:
                    t = copy.deepcopy(w)
                    t.asks_smiles = True
                    t.act(c)
                    if t.hold:
                        w.asks_smiles = ask
                        return w, c
            w.act(R.choice(picks))
    raise AssertionError('no failing %s found' % kind)


class Smile(unittest.TestCase):
    def test_it_asks_and_yes_rolls_again(self):
        for kind in ('check', 'round'):
            w, c = failing(kind)
            told = w.act(c)
            self.assertTrue(w.hold)
            self.assertTrue(any('FAILED' in x for x in told))
            self.assertEqual(cards(w), ['smile no', 'smile yes'])
            self.assertEqual([k['cmd'] for k in w.card_options()], cards(w))
            self.assertIn('%', w.card_options()[1]['detail'])
            here = w.scene
            out = w.act('smile yes')
            self.assertFalse(w.hold)
            self.assertEqual(w.team[0]['smiles'] >= 1, True)
            self.assertIn((here, 'smile'), w.done)
            self.assertTrue(any(', again: d20' in x for x in out))
            self.assertFalse([x for x in out if x in told and x.startswith('[ROLL]')])     # nothing is read twice

    def test_no_is_the_card_as_it_always_was(self):
        for kind in ('check', 'round'):
            w, c = failing(kind)
            old = copy.deepcopy(w)
            old.asks_smiles = False
            want = old.act(c)
            got = w.act(c) + w.act('smile no')
            self.assertEqual(got, want)
            a, b = w.to_json(), old.to_json()
            self.assertEqual(json.dumps(a, sort_keys=True, default=str), json.dumps(b, sort_keys=True, default=str))

    def test_once_a_scene_and_only_with_a_smile(self):
        w, c = failing('check')
        w.done.add((w.scene, 'smile'))
        w.act(c)
        self.assertFalse(w.hold)
        w, c = failing('check')
        w.team[0]['smiles'] = 0
        w.act(c)
        self.assertFalse(w.hold)

    def test_the_question_is_kept(self):
        w, c = failing('check')
        w.act(c)
        k = World.from_json(json.loads(json.dumps(w.to_json())))
        self.assertEqual(cards(k), ['smile no', 'smile yes'])
        self.assertEqual(k.act('smile yes'), w.act('smile yes'))
        old = w.to_json()
        del old['hold']                                          # a campaign of 0.4.7
        self.assertIsNone(World.from_json(old).hold)

    def test_a_changed_question_is_refused_and_not_a_crash(self):
        from clearance import saves
        w, c = failing('check')
        w.act(c)
        st = saves.state_of(w, [])
        self.assertTrue(saves.world_from(st)[0].hold)
        for bad in ({'cmd': 'pick nothing', 'given': [], 'lines': [], 'what': w.hold['what']}, {'cmd': c}, 'x', {'cmd': c, 'given': [], 'lines': [], 'what': {}}):
            t = json.loads(json.dumps(st, default=str))
            t['world']['hold'] = bad
            self.assertRaises(saves.SaveRefused, saves.world_from, t)

    def test_nothing_else_is_taken_while_it_waits(self):
        w, c = failing('check')
        w.act(c)
        was = json.dumps(w.to_json(), default=str)
        w.act(c)
        w.act('fight attack')
        self.assertEqual(json.dumps(w.to_json(), default=str), was)

    def test_your_own_dice(self):
        w, c = failing('check', own=True)
        given = []
        while w.wants(c, given):
            given.append(1)
        w.act_with(c, given)
        self.assertTrue(w.hold)
        asks = w.wants('smile yes')
        self.assertIn('again for a Smile', asks)
        self.assertTrue(w.hold)                                  # asking for the die plays nothing
        more = []
        while w.wants('smile yes', more):
            more.append(20)
        out = w.act_with('smile yes', more)
        self.assertTrue(any('again: d20 20' in x and 'SUCCESS' in x for x in out), out)
        w, c = failing('check', own=True)
        given = []
        while w.wants(c, given):
            given.append(1)
        w.act_with(c, given)
        self.assertEqual(w.wants('smile no'), '')
        self.assertTrue(w.act('smile no'))
        self.assertFalse(w.hold)

    def test_a_bot_is_not_asked(self):
        w, c = failing('check', ask=False)
        w.act(c)
        self.assertFalse(w.hold)

    def test_no_smile_for_a_card_that_can_simply_be_tried_again(self):
        w = boot(1)
        w.asks_smiles = True
        w.goto('s3')                                             # "Find someone to swap places with": it stays, and it is free
        w.dice.forced = [2]
        out = w.act('pick swap')
        self.assertTrue(any('FAILED' in x for x in out), out)
        self.assertFalse(w.hold)
        self.assertIn('pick swap', cards(w))

    def test_was_anyone_looking(self):
        w = boot(1)
        w.asks_smiles, w.team[0]['smiles'], w.team[0]['quirk'] = True, 1, 'Echo'
        w.dice.forced = [2, 19]
        w.act('pick supplement')
        self.assertEqual(cards(w), ['smile no', 'smile yes'])
        w.act('smile yes')
        self.assertEqual((w.team[0]['smiles'], w.team[0]['frowns']), (0, 0))

    def test_whole_campaigns_where_it_asks(self):
        spent = 0
        for seed in range(12):
            w = World(seed)
            w.asks_smiles = True
            R = random.Random(seed)
            for _ in range(700):
                o = w.options()
                if not o or w.screen == 'over':
                    break
                c = R.choice(o)[1]
                was = w.team[0]['smiles'] if w.team else 0
                w.act('name Odette' if c == 'name ?' else c)
                spent += c == 'smile yes'
                if w.team:
                    self.assertGreaterEqual(w.team[0]['smiles'], 0)
                if c == 'smile no':
                    self.assertFalse(w.hold)
                json.dumps(w.to_json(), default=str)
        self.assertGreater(spent, 3)


if __name__ == '__main__':
    unittest.main()
