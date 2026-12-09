"""AH-24 (Gandor 11:03): street trouble, the third source. trouble.check alone; the spend() hook is tested once it is in game.py."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from altered import career, game, trouble  # noqa: E402


def person(seed=7, style='thick'):
    c = career.new(seed)
    for v in ['go', style, 'game', 'Nix', 'street', 'keep', 'runner']:
        assert career.answer(c, v), v
    return c


class TroubleTests(unittest.TestCase):
    def test_kinds_by_danger(self):
        self.assertEqual(trouble.kinds(0), [])
        self.assertEqual(trouble.kinds(1), ['A mugger crew'])
        self.assertEqual(len(trouble.kinds(2)), 2)
        self.assertEqual(len(trouble.kinds(5)), 3)

    def test_danger_0_never_finds_you(self):
        st = game.new(person())
        d = dict(game.here(st)); d['Danger'] = 0
        for night in range(200):
            st['Night'], st['Watch'] = night, 1
            self.assertFalse(trouble.check(st, d, 1, []))

    def test_rate_is_p_times_danger_and_a_lost_fight_is_a_restore(self):
        st = game.new(person())
        d = dict(game.here(st)); d['Danger'] = 3
        hits = 0
        for night in range(2000):
            st['Night'], st['Watch'] = night, 1
            st['Fight'] = None
            out = []
            if trouble.check(st, d, 3, out):
                hits += 1
                self.assertFalse(st['Fight']['Cell'])
                opens = [o for k in trouble.WORDS.values() for o in k['Open']]          # AH-26: the opener alone, no tail
                self.assertTrue(any(l.startswith(tuple(o.split('{')[0][:30] for o in opens)) or 'finds you on the street' in l for l in out))
        self.assertAlmostEqual(hits / 2000.0, trouble.P * 3, delta=0.03)

    def test_a_won_trouble_pays_and_a_won_sweep_cools(self):
        st = game.new(person())
        creds = st['Creds']
        out = []
        self.assertEqual(trouble.won(st, {'Kind': 'A mugger crew', 'Danger': 3}, 'the Dock Unions', out), 60)
        self.assertEqual(st['Creds'], creds + 60)
        st['Heat']['the Dock Unions'] = 4
        self.assertEqual(trouble.won(st, {'Kind': trouble.SWEEP, 'Danger': 3}, 'the Dock Unions', out), 0)
        self.assertEqual(st['Heat']['the Dock Unions'], 3)

    def test_the_hook_is_in_spend(self):
        st = game.new(person())
        d = game.here(st)
        d['Danger'] = 5
        was = trouble.P
        trouble.P = 1.0                                  # it always finds you
        try:
            out = []
            st['Watch'] = 0
            game.spend(st, 1, out)
        finally:
            trouble.P = was
        self.assertTrue(st.get('Fight') and st['Fight'].get('Trouble'))
        self.assertFalse(st['Fight']['Cell'])

    def test_same_watch_same_answer(self):
        st = game.new(person())
        d = dict(game.here(st)); d['Danger'] = 3
        a = [trouble.check(dict(st, Fight=None), d, 3, []) for _ in range(3)]
        self.assertEqual(len(set(a)), 1)


if __name__ == '__main__':
    unittest.main()
