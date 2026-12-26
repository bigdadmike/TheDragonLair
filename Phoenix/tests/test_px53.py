"""PX-53 (Gandor desk 12-09): Part 8's Echo modifiers at first blood, the relic reactions, Part 7's seal before the fight (book Ch 7)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from phoenix import game  # noqa: E402
from tests.test_px43_p2_first_sitting import start_at  # noqa: E402


def chamber(seed=3):
    st = start_at('p8', seed)
    game.act(st, 'app:ambush')
    game.act(st, 'alcove:rest')
    game.act(st, 'fight:start')
    while st['Screen'] == 'cut':
        game.act(st, 'cut:skip')
    return st


class LeftOvers(unittest.TestCase):
    def test_a_guardian_bloodied_rolls_the_echo_die_once(self):
        seen = 0
        for seed in range(30):
            st = chamber(seed)
            g = st['Fight']['Foes'][0]
            g['Hp'] = g['MaxHp'] // 2
            st['Out'] = []
            game.echoes(st)
            self.assertTrue(g['Bloodied'])
            self.assertIn('The echo die', ' '.join(st['Out']))
            seen += any(k in ' '.join(st['Out']) for k in ('ADAPTS', 'SURGE', 'SPLITS', 'THE VAULT SHIFTS'))
            st['Out'] = []
            game.echoes(st)
            self.assertNotIn('The echo die: d4', ' '.join(x for x in st['Out'] if g['Name'] in x))
        self.assertGreater(seen, 10)                       # it fires on 2-4 of a d4: about 3 in 4

    def test_splits_makes_two(self):
        st = chamber(4)
        n = len(st['Fight']['Foes'])
        g = st['Fight']['Foes'][0]
        g['Hp'] = 18
        import phoenix.game as G
        rolls = iter([3, 3])
        old = G.dice.d
        G.dice.d = lambda n: next(rolls)
        try:
            game.echoes(st)
        finally:
            G.dice.d = old
        self.assertEqual(len(st['Fight']['Foes']), n + 1)
        self.assertEqual(g['Hp'], 9)

    def test_the_relics_react_on_first_touch(self):
        st = chamber(5)
        st['Out'] = []
        game.relic_reactions(st)
        out = ' '.join(st['Out'])
        for r in ('Fire Relic', 'Frozen Light', 'Prism'):
            self.assertIn(r, out)

    def test_the_seal_before_the_fight(self):
        st = start_at('p7')
        game.do(st, {'fight': 'p7-gate'})
        st['Screen'] = 'outcome'
        self.assertEqual(game.options(st)[0][1], 'seal:early')
        game.act(st, 'seal:early')
        self.assertIn('seal-tried', st['Flags'])
        woke = st['FightNext'].get('FoesFirst')
        banked = st.get('SealBank', 0)
        self.assertTrue(woke or banked == 1)
        self.assertEqual([c for _, c in game.options(st)], ['fight:start'])
        game.act(st, 'fight:start')
        self.assertEqual(st['Fight']['SealN'], banked)


if __name__ == '__main__':
    unittest.main()
