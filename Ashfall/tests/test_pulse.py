"""Town pulse: factors stay in range, crises arise and can be fixed, quests lift towns, and pulse scenes are whole."""
import unittest

from ashfall import chargen, fight, game, gm, pulse, rng
from tests.test_gm import whole


def fresh(seed, start='hollow:square'):
    rng.init(seed)
    ch = chargen.quick('changed', 'speaker', 'pit', 'Ash', 'p1')
    st, _ = game.new_game(ch, seed=seed, tutor=False, start=start)
    chargen.add_item(ch, 'Water', 50)
    chargen.add_item(ch, 'Jerky', 10)
    return st, ch


class TestPulse(unittest.TestCase):
    def test_towns_listed(self):
        ts = pulse.towns()
        self.assertIn('hollow', ts)
        self.assertGreaterEqual(len(ts), 8)

    def test_factors_in_range_and_crises_happen(self):
        st, _ = fresh(1)
        crises = 0
        for day in range(2, 400):
            st['Day'] = day
            for town in ('hollow', 'mall', 'salt'):
                t = pulse.tick(st, town)
                for f in pulse.FACTORS:
                    self.assertTrue(0 <= t[f] <= 100)
                if t.get('Crisis'):
                    crises += 1
                    t['Crisis'] = None
        self.assertGreater(crises, 0)

    def test_fixing_a_crisis(self):
        st, _ = fresh(2)
        t = pulse.state_of(st, 'hollow')
        t['Stores'] = 10
        t['Crisis'] = 'shortage'
        key = pulse.scene(st, 'hollow', 'Cinder Hollow', 'hollow:square')
        whole(self, st)
        game.goto(st, 'gm:' + key)
        opts = game.options(st)
        share = next(c for l, c in opts if 'Share your own food' in l)
        game.command(st, share)
        game.command(st, game.options(st)[0][1])
        self.assertIsNone(pulse.state_of(st, 'hollow')['Crisis'])
        self.assertGreater(pulse.state_of(st, 'hollow')['Stores'], 10)

    def test_hub_offers_pulse(self):
        st, _ = fresh(3)
        cmds = [c for l, c in game.options(st)]
        self.assertIn('gm around', cmds)
        game.command(st, 'gm around')
        pick = next(c for l, c in game.options(st) if "town's pulse" in l)
        game.command(st, pick)
        self.assertNotIn('gm', st.get('Pulse', {}))          # the real town, not a phantom one
        back = next(c for l, c in game.options(st) if l.startswith('Back'))
        game.command(st, back)
        self.assertEqual((st['Module'], st['Scene']), ('hollow', 'square'))


if __name__ == '__main__':
    unittest.main()
