"""Doc, 1.9.5 (Gandor's 12-01 play notes 5 and 6; G5 section 3, the clinic purge at 4 bv)."""
import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from ashfall import barter, chargen, game, rng


def table(role='tinker', seed=11, start='hollow:square'):
    rng.init(seed)
    ch = chargen.quick('changed', role, 'vault', 'Dex', 'p1')
    st, lines = game.new_game(ch, seed=seed, tutor=False, start=start)
    st['_lines'] = lines
    return st, ch


class Hounds(unittest.TestCase):
    def test_the_hounds_give_a_way_out_without_jerky_with_its_odds(self):
        st, ch = table(start='tut:hounds')
        for c in st['Party']:
            c['Inventory'].pop('Jerky', None)
        labels = [l for l, _ in game.options(st)]
        self.assertTrue(labels[0].startswith('Stand your ground'))
        self.assertTrue(any(l.startswith('Back off down the road') and 'Stealth DC' in l and '%]' in l for l in labels), labels)

    def test_the_after_line_counts_the_whelps(self):
        for role, said in (('tinker', 'where it was feeding'), ('warden', 'where they were feeding')):
            st, ch = table(role, start='tut:after-hounds')
            text = ' '.join(st['_lines'])
            self.assertIn(said, text, role)
            st, ch = table(role, start='tut:hounds-angry')
            text = ' '.join(st['_lines'])
            self.assertIn('it comes for seconds' if role == 'tinker' else 'they come for seconds', text, role)


class Clinic(unittest.TestCase):
    def test_the_purge_costs_four_bv_and_is_not_offered_short(self):
        st, ch = table(start='hollow:clinic')
        for c in st['Party']:
            c['Inventory'] = {}
        st['Party'][0]['Inventory']['Water'] = 2
        st['Party'][0]['Rads'] = 15
        labels = [l for l, _ in game.options(st)]
        self.assertFalse(any('clear the party' in l for l in labels), labels)
        self.assertTrue(any('less than 4 bv' in l for l in labels), labels)
        st['Party'][0]['Inventory']['Scrap'] = 3
        before = barter.wealth(st)
        opts = game.options(st)
        i = [n for n, (l, _) in enumerate(opts) if 'clear the party' in l][0]
        game.command(st, opts[i][1])
        self.assertEqual(barter.wealth(st), before - 4)
        game.command(st, game.options(st)[0][1])      # "Thank the Doc and go": the drip does its work
        self.assertEqual(st['Party'][0]['Rads'], 0)
        st['Party'][0]['Inventory']['Water'] = 20
        self.assertFalse(any('rads' in l for l, _ in game.options(st)), 'no purge offered to a party with no rads')


if __name__ == '__main__':
    unittest.main()
