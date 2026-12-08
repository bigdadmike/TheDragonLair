"""1.9.25: your look (owner 2026-12-01 23:22), your dice (23:24), the camp (23:27)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from ashfall import chargen, dice, form, rng, settings  # noqa: E402


class Look(unittest.TestCase):
    def test_every_origin_and_role_draws(self):
        for o in ('pure', 'changed', 'beast', 'root', 'machine'):
            for r in ('warden', 'tinker', 'psion', 'speaker', 'rover'):
                f = form.default(o, r, 'Test', 'bear' if o == 'beast' else '')
                for k, v in form.parts(o, r):
                    for choice in v:
                        g = form.grid(dict(f, **{k: choice}))
                        self.assertEqual((len(g), len(g[0])), (32, 32))
                        self.assertTrue(all(len(c) == 3 and all(0 <= x <= 255 for x in c) for row in g for c in row))

    def test_role_decides_the_kit_and_origin_the_body(self):
        self.assertIn('Kit', dict(form.parts('pure', 'tinker')))
        self.assertEqual(dict(form.parts('pure', 'tinker'))['Kit'], form.ROLE_KIT['tinker'])
        self.assertIn('Head', dict(form.parts('machine', 'warden')))
        self.assertNotIn('Hair', dict(form.parts('machine', 'warden')))
        f = form.fit(form.default('pure', 'warden', 'A'), 'machine', 'tinker')
        self.assertIn(f['Kit'], form.ROLE_KIT['tinker'])

    def test_steady_and_saved(self):
        self.assertEqual(form.default('root', 'psion', 'Ivy'), form.default('root', 'psion', 'Ivy'))
        rng.init(3)
        ch = chargen.quick('changed', 'psion', 'seed', 'Juno')
        self.assertEqual(ch['Form']['Origin'], 'changed')
        self.assertIn(ch['Form']['Kit'], form.ROLE_KIT['psion'])
        self.assertIn('look', chargen.STEPS)
        self.assertEqual(chargen.STEPS[-1], 'name')

    def test_no_game_dice_used(self):
        rng.init(9)
        before = rng.state()
        form.grid(form.default('beast', 'rover', 'X', 'hound'))
        form.randomise(form.default('pure', 'warden', 'Y'), 5)
        self.assertEqual(rng.state(), before)


class Dice(unittest.TestCase):
    def test_faces(self):
        f = dice.faces(['[ROLL] Ash vs Sealed hatch: d20 14 +3 Tech +2 DEX = 19 vs DC 15. SUCCESS.', 'plain',
                        '[ROLL] Rust-hound 1 attacks Ash: d20 20 (natural 20) +4 attack = 24 vs AC 16. HIT.'], ['Ash'])
        self.assertEqual(f[0][:5], ('Ash', 14, 19, 15, 'win'))
        self.assertEqual(f[1][0], '')
        self.assertEqual(f[1][1], 20)
        self.assertEqual(f[1][5], 'Rust-hound 1')

    def test_dice_sets(self):
        body, ink, crit = form.dice_of({'Dice': 'Jade', 'Crit': 'Violet'})
        self.assertEqual(body, form.DICE['Jade'][0])
        self.assertEqual(form.dice_of(None), (form.DICE['Bone'][0], form.DICE['Bone'][1], form.CRITS['Gold']))

    def test_settings(self):
        self.assertFalse(settings.DEFAULTS['RollMyself'])
        self.assertTrue(settings.DEFAULTS['CampScreen'])


if __name__ == '__main__':
    unittest.main()


class Cast(unittest.TestCase):
    """1.9.31: the people you meet have faces."""
    def test_speakers(self):
        t = 'Madda Wick wipes a mug behind the bar. "Sit," she says. Doc Sallow, who is short, nods. The guard says no. Another says yes.'
        self.assertEqual(form.speakers(t), ['Madda Wick', 'Doc Sallow'])
        self.assertEqual(form.speakers('Nothing here moves.'), [])

    def test_strangers_are_steady_and_known_ones_fit_their_words(self):
        self.assertEqual(form.stranger('Ysolde'), form.stranger('Ysolde'))
        self.assertEqual(form.stranger('Cog')['Origin'], 'machine')
        self.assertEqual(form.stranger('Doc Sallow')['Hair'], 'Shaved')
        for n in ('Ysolde', 'Hesper', 'Brannoch', 'Dessa', 'Perrin'):
            g = form.grid(form.stranger(n))
            self.assertEqual(len(g), 32)

    def test_weather_kinds(self):
        from ashfall import battle, sky
        for k in sky.WEATHER:
            f = battle.falling(k)
            self.assertTrue(f is None or len(f) == 6, k)


class Journey(unittest.TestCase):
    """1.9.34: the road strip keeps where a journey began in the save; a save with it loads."""
    def test_extra_keys_round_trip(self):
        import tempfile
        from ashfall import game
        rng.init(4)
        ch = chargen.quick('pure', 'warden', 'caravan', 'Tess')
        st, _ = game.new_game(ch, seed=4, tutor=False, start='hollow:square')
        st['LastPlace'] = 'hollow'
        st['Travel'] = {'To': 'mall:mall-arrive', 'Left': 2, 'Days': 3, 'Terrain': 'lake shore', 'Seen': [], 'Route': 'road', 'From': 'hollow'}
        p = os.path.join(tempfile.mkdtemp(), 's.json')
        game.save(st, p)
        back = game.load(p)
        self.assertEqual(back['Travel']['From'], 'hollow')
        self.assertEqual(back['LastPlace'], 'hollow')
