"""1.9.21: the battle screen's command menu and the device-face puzzle (owner 2026-12-01 22:50, Phantasy Star)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from ashfall import battle, chargen, fight, game, pixel, settings  # noqa: E402

OPTS = [('Attack Rust-hound 1 with Machete (1d8, 75%)', 'attack 0 f1'), ('Attack Rust-hound 2 with Machete (1d8, 75%)', 'attack 0 f2'),
        ('Ignition thought at Rust-hound 1 (1d10, 60%, 2 left)', 'power Ignition_thought f1'), ('Second Wind (heal 1d10 + 4)', 'wind'),
        ('Use Stim on Bram', 'item Stim bram'), ('Run for it (the party flees: DEX check DC 12)', 'flee')]


class Menu(unittest.TestCase):
    def test_groups_in_order_and_nothing_lost(self):
        g = battle.group(OPTS)
        self.assertEqual([n for n, _ in g], ['Fight', 'Skill', 'Item', 'Talk / Run'])
        self.assertEqual(sorted(c for _, items in g for _, c in items), sorted(c for _, c in OPTS))

    def test_forced_choices_stay_plain(self):
        self.assertIsNone(battle.group([('Roll a death save', 'deathsave')]))
        self.assertIsNone(battle.group([('(Tamsin is acting...)', 'bot')]))
        self.assertIsNone(battle.group([]))

    def test_target_and_short_words(self):
        t = battle.for_target(OPTS, 'f1')
        self.assertEqual([c for _, c in t], ['attack 0 f1', 'power Ignition_thought f1'])
        self.assertEqual(battle.short(OPTS[0][0], 'Rust-hound 1'), 'Machete (1d8, 75%)')
        self.assertEqual(battle.short(OPTS[2][0], 'Rust-hound 1'), OPTS[2][0])

    def test_every_real_fight_option_lands_in_a_command(self):
        from ashfall import rng
        rng.init(3)
        ch = chargen.quick('changed', 'psion', 'seed', 'Juno')
        st, _ = game.new_game(ch, seed=3, tutor=False, start='hollow:board')
        fight.new_fight(st, [('rusthound', 2)])
        fight.start_turns(st)
        opts = fight.options(st)
        g = battle.group(opts)
        self.assertIsNotNone(g)
        self.assertEqual(sum(len(i) for _, i in g), len(opts))
        self.assertNotIn('Other', [n for n, _ in g])

    def test_changes(self):
        self.assertEqual(battle.changes({'a': 10, 'b': 5}, {'a': 7, 'b': 5, 'c': 3}), {'a': -3})


class Look(unittest.TestCase):
    def test_backdrops(self):
        self.assertEqual(battle.backdrop({'Indoors': True}), 'vault')
        self.assertEqual(battle.backdrop({'Deep': True}), 'deep')
        self.assertEqual(battle.backdrop({'Town': True}), 'town')
        self.assertEqual(battle.backdrop({'Town': True, 'Road': True}), 'road')
        self.assertEqual(battle.backdrop({}), 'ruin')
        self.assertEqual(len(battle.sky('nonesuch')), 2)

    def test_glyph_for_every_mark(self):
        from ashfall import puzzle
        for s in puzzle.SYMBOLS:
            self.assertIn(s, pixel.GLYPHS)
            self.assertEqual(len(pixel.GLYPHS[s]), 8)
            self.assertTrue(all(len(r) == 8 for r in pixel.GLYPHS[s]))

    def test_setting(self):
        self.assertEqual(settings.DEFAULTS['FightMenu'], 'Commands')
        self.assertIn('FightMenu', settings.LABELS)
        self.assertEqual(settings.migrate({'SettingsVersion': 1914})['FightMenu'], 'Commands')


if __name__ == '__main__':
    unittest.main()


class Street(unittest.TestCase):
    """1.9.27: the town's street (owner 22:55, Phantasy Star as the guide)."""
    def test_every_town_hub_has_a_street(self):
        import json
        root = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'data', 'modules')
        for mod, scene in battle.TOWN_HUBS.items():
            with open(os.path.join(root, mod + '.json'), encoding='utf-8') as h:
                d = json.load(h)
            self.assertIn(scene, d['Scenes'], mod)
            opts = [(c['Text'], 'choose %d' % i) for i, c in enumerate(d['Scenes'][scene].get('Choices', []))]
            st = battle.street(opts)
            self.assertTrue(st, mod)
            kinds = [k for k, _, _ in st]
            self.assertEqual(kinds, [k for k, _, _ in battle.PLACES if k in kinds])    # street order
        self.assertTrue(battle.is_town_hub('hollow', 'square'))
        self.assertFalse(battle.is_town_hub('hollow', 'clinic'))


class Corridor(unittest.TestCase):
    """1.9.29: a Deep Place seen from inside."""
    def test_ways(self):
        w = battle.corridor([('West, into the storerooms.', 'a'), ('East, toward the dripping.', 'b'), ('Try the gated stair.', 'c'),
                             ('Go back.', 'd'), ('Fight!', 'e'), ('Wave a lantern and move on.', 'f'), ('Hold still and look.', 'g')])
        self.assertEqual({k: [c for _, c in v] for k, v in w.items()},
                         {'left': ['a'], 'right': ['b'], 'down': ['c'], 'back': ['d'], 'fight': ['e'], 'ahead': ['f']})

    def test_every_deep_scene_reads(self):
        import glob
        import json
        root = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'data', 'modules')
        walked = 0
        for f in glob.glob(os.path.join(root, '*.json')):
            with open(f, encoding='utf-8') as h:
                d = json.load(h)
            for k, v in d['Scenes'].items():
                if 'deep' in k:
                    w = battle.corridor([(c['Text'], str(i)) for i, c in enumerate(v.get('Choices', []))])
                    walked += any(x in w for x in ('left', 'right', 'ahead', 'down'))
        self.assertGreater(walked, 30)
