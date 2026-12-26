"""PX-43 (Dexter, 12-08): P-2's first sitting (Gandor's P-2 table; Shakespeare's P-2 words): P-1 plays on into Part 4, the
Intermission, Part 5 and Part 6, and ends in a safehouse with a long rest."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from phoenix import game  # noqa: E402


def start_at(pid, seed=3):
    st = game.new_game(seed)
    for c in ('cut:skip', 'go:style', 'style:thick', 'dice:game', 'crew:iconic', 'cut:skip'):
        game.act(st, c)
    st['Part'] = [p['Id'] for p in game.data('parts')['Parts']].index(pid)
    game.goto(st, 'part')
    while st['Screen'] == 'cut':
        game.act(st, 'cut:next')
    return st


class FirstSitting(unittest.TestCase):
    def test_the_parts_run_on(self):
        self.assertEqual([p['Id'] for p in game.data('parts')['Parts']], ['p1', 'p2', 'p3', 'p4', 'int', 'p5', 'p6', 'p7', 'p8', 'p9', 'p10', 'p11', 'p12', 'p13', 'p14', 'p15', 'p16', 'p17', 'p18'])   # PX-52, PX-61: P-3; PX-71: P-4

    def test_part_four_opens_with_cs5_and_offers_face_only(self):
        st = game.new_game(3)
        for c in ('cut:skip', 'go:style', 'style:thick', 'dice:game', 'crew:iconic', 'cut:skip'):
            game.act(st, c)
        st['Part'] = 3
        game.goto(st, 'part')
        self.assertEqual((st['Screen'], st['Cut']['Id']), ('cut', 'cs5'))
        game.act(st, 'cut:skip')
        self.assertEqual([c for _, c in game.options(st)], ['app:face'])

    def test_half_lets_the_player_pick_the_clock(self):
        st = start_at('p4')
        game.do(st, game.part(st)['Results']['half']['Do'])
        st['Screen'] = 'outcome'
        self.assertEqual([c for _, c in game.options(st)], ['clock:0', 'clock:1'])
        game.act(st, 'clock:0')
        self.assertEqual(st['Clocks']['Splinter'], 1)
        self.assertIn('truce', st['Flags'])

    def test_fewer_may_run_and_a_miss_costs(self):
        st = start_at('p4')
        game.do(st, game.part(st)['Results']['fewer']['Do'])
        st['Screen'] = 'outcome'
        self.assertIn('run:go', [c for _, c in game.options(st)])
        before = sum(h['Hp'] for h in st['Crew'])
        game.act(st, 'run:go')
        self.assertIsNone(st['FightNext'])
        self.assertLessEqual(sum(h['Hp'] for h in st['Crew']), before)
        self.assertTrue(all(l.startswith(('[ROLL]', 'You run')) for l in st['Out'] if l))

    def test_the_intermission_rests_then_one_check_each(self):
        st = start_at('int')
        self.assertEqual([c for _, c in game.options(st)], ['rest:none'])        # 0.9.4: nobody is hurt, and nothing else is offered
        st['Crew'][0]['Hp'] = 5
        self.assertEqual([c for _, c in game.options(st)], ['rest:one', 'rest:all', 'rest:none'])
        game.act(st, 'rest:all')
        self.assertGreater(st['Crew'][0]['Hp'], 5)
        picked = []
        for _ in range(4):
            o = game.options(st)
            cmd = o[0][1]
            picked.append(cmd.split('|')[-1])
            game.act(st, cmd)
        self.assertEqual(len(set(picked)), 4, 'one check each, no two the same')
        self.assertEqual(game.options(st), [('Go on.', 'go:after')])

    def test_loud_on_part_five_costs_a_clock_and_cs6_plays(self):
        st = start_at('p5')
        game.act(st, 'app:loud')
        self.assertEqual(st['Clocks']['Syndicate'], 1)
        game.act(st, 'fight:start')
        self.assertEqual(st['Cut']['Id'], 'cs6')
        game.act(st, 'cut:skip')
        self.assertEqual(st['Screen'], 'fight')
        self.assertEqual(len(st['Fight']['Foes']), 3)

    def test_the_sitting_ends_rested(self):
        st = start_at('p6')
        st['Crew'][1]['Hp'] = 3
        game.goto(st, 'next')                                     # PX-52: the sitting's end is a hinge into Part 7 now
        self.assertEqual(game.part(st)['Id'], 'p7')
        self.assertEqual(st['Crew'][1]['Hp'], st['Crew'][1]['MaxHp'])
        self.assertIn('Day one, 8 PM. A safehouse. We slept, properly, for the first time today.', st['Journal'])

    def test_the_pier_surge_finds_one(self):
        """Gandor PX-51: the breach surge on Part 5's pier hits ONE standing crew member, named."""
        st = start_at('p5')
        game.act(st, 'app:loud')
        game.act(st, 'fight:start')
        game.act(st, 'cut:skip')
        hz = game.data('parts')['Fights']['p5-container']['Hazard']
        st['Out'] = []
        game.hazard(st, hz)
        rolls = [l for l in st['Out'] if l.startswith('[ROLL]')]
        self.assertEqual(len(rolls), 1)
        self.assertIn('is on it', st['Out'][0])

    def test_the_keys_are_a_short_rest_you_choose(self):
        """Gandor 19:22 (PX-51): after Part 5, 'Open the keys and catch your breath: a short rest'; leave them and go on as you are."""
        st = start_at('p5')
        st['Screen'] = 'outcome'
        st['FightNext'] = None
        self.assertEqual([c for _, c in game.options(st)], ['keys:open', 'keys:run', 'keys:leave'])        # 0.9.5: Nyx has Lockbreak
        st['Crew'][0]['Hp'] = 4
        game.act(st, 'keys:open')
        self.assertIn('keys-opened', st['Flags'])
        self.assertGreater(st['Crew'][0]['Hp'], 4)
        self.assertEqual(game.options(st), [('Go on.', 'go:after')])


if __name__ == '__main__':
    unittest.main()
