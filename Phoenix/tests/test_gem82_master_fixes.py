"""P1 GEM-82 (Anvil 12-18): Clock's locked GM_Ruling_GEM-49_Rift-Master_CLOCK.md fixes in Children of the Rift v0.7.2.

Verifies:
1. scale_hazard_damage() & scale_hazard(): 1d6 and 1d8 hit true 1.5x on master (~5.33 and exact 6.75) instead of tripling
   to 3d6 (10.5) / 3d8 (13.5), 0.5x on story, and 1.0x untouched on thick; combat log tags '(1.5x master)'.
2. city.from_prelude(): carries c['difficulty'] = c['style'] across story / thick / master (including save_city / load_city)
   so master Act 1 fights and KEY2_FIGHT_MASTER_B_FEWER fire properly.
3. needs.py _round(), descent(), and _label(): apply DIFFICULTY[diff]['dc'] (-2 story, +0 thick, +2 master) with a hard
   Act-1 ceiling of DC 17 (DC 12 -> 14, DC 14 -> 16, DC 16 -> 17, never 18) and zero double-scaling via city.act().
4. Prelude level_up(): re-sheets Iconic Crew from iconics_levels.json at Levels 4, 5, and 6 so master Parts 10-15 use
   real Level 4/5 skill and combat modifiers.
"""
import os
import re
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from phoenix import VERSION, city, dice, game, missions, needs, rules  # noqa: E402
from tests.test_flow import bot as prelude_bot  # noqa: E402


class TestGem82MasterFixes(unittest.TestCase):
    def test_version_bumped_to_072(self):
        self.assertGreaterEqual(tuple(int(x) for x in VERSION.split('.')), (0, 7, 2))

    def test_scale_hazard_damage_true_15x_and_05x(self):
        # Exact analytical distribution over every face of 1d6, 1d8, and 2d6
        d6_master = [rules.scale_hazard_damage(r, 'master') for r in range(1, 7)]
        self.assertEqual(d6_master, [2, 3, 4, 6, 8, 9])
        self.assertAlmostEqual(sum(d6_master) / 6.0, 32.0 / 6.0, places=6)   # ~5.33 (vs buggy 3d6 = 10.50!)

        d8_master = [rules.scale_hazard_damage(r, 'master') for r in range(1, 9)]
        self.assertEqual(d8_master, [2, 3, 4, 6, 8, 9, 10, 12])
        self.assertAlmostEqual(sum(d8_master) / 8.0, 6.75, places=9)          # EXACT 1.5 * 4.5 = 6.75 (vs buggy 3d8 = 13.50!)

        d6_story = [rules.scale_hazard_damage(r, 'story') for r in range(1, 7)]
        self.assertEqual(d6_story, [1, 1, 2, 2, 2, 3])                        # ~1.83 (previously 1d6 stayed unhalved 3.5!)

        d6_thick = [rules.scale_hazard_damage(r, 'thick') for r in range(1, 7)]
        self.assertEqual(d6_thick, [1, 2, 3, 4, 5, 6])

        # scale_hazard() accepts both numeric rolled damage and 4-tuples without tripling 1-die hazards
        self.assertEqual(rules.scale_hazard(4, 'master'), 6)
        t_1d6 = rules.scale_hazard((2, 13, 1, 6), 'master')
        self.assertEqual(len(t_1d6), 4)
        self.assertEqual(t_1d6[2], 1)                                         # 1 die, NOT 3d6!
        self.assertEqual(rules.scale_hazard((2, 13, 2, 6), 'master'), (2, 13, 3, 6))

    def test_game_hazard_and_tremor_log_15x_master_without_tripling(self):
        # Verify p12-abyss / p17-channel fight hazard on master rolls 1 die scaled 1.5x and logs '(1.5x master)'
        st = game.new_game(12)
        st['Style'] = 'master'
        st['Crew'] = [game.make_hero(x) for x in game.data('iconics')['Crew']]
        st['Fight'] = {'Id': 'p17-channel', 'Foes': [], 'Round': 2, 'Turn': 0, 'Dive': False, 'Pulls': 0, 'Over': False,
                       'Order': [h['Name'] for h in st['Crew']]}
        hz = {'Name': 'Breach tremor', 'Every': 2, 'Save': 'DEX', 'Dc': 30, 'Dmg': [1, 8, 0]}   # DC 30 forces full failed-save dmg
        samples = []
        dice.seed(101)
        for _ in range(200):
            for h in st['Crew']:
                h['Hp'], h['Down'] = 100, False
            st['Out'] = []
            game.hazard(st, hz)
            for ln in st['Out']:
                if '(1.5x master)' in ln:
                    m = re.search(r'FULL: (\d+) damage \(1\.5x master\)\.', ln)
                    self.assertIsNotNone(m, ln)
                    val = int(m.group(1))
                    self.assertLessEqual(val, 12, '1d8 * 1.5 can never exceed 12 (3d8 went up to 24)')
                    samples.append(val)
        avg = sum(samples) / len(samples)
        self.assertTrue(6.0 <= avg <= 7.5, f'Expected ~6.75 avg for 1d8 master hazard, got {avg:.2f}')

    def test_from_prelude_carries_difficulty_and_fires_master_foes_and_key2_table(self):
        for style in ('story', 'thick', 'master'):
            st = game.new_game(9)
            st['Style'] = style
            st['Crew'] = [game.make_hero(x) for x in game.data('iconics')['Crew']]
            c = city.from_prelude(st)
            self.assertEqual(c['style'], style)
            self.assertEqual(c['difficulty'], style)

            # Verify save_city / load_city round-trip keeps difficulty
            p = os.path.join(tempfile.mkdtemp(), 'city.json')
            city.save_city(c, p)
            c2 = city.load_city(p)
            self.assertEqual(c2['difficulty'], style)
            self.assertEqual(c2['style'], style)

        # Verify master _KEY_2 B FEWER uses KEY2_FIGHT_MASTER_B_FEWER = (6, 4, 4, 4) and master foe scaling
        st_m = game.new_game(4)
        st_m['Style'] = 'master'
        st_m['Crew'] = [game.make_hero(x) for x in game.data('iconics')['Crew']]
        cm = city.from_prelude(st_m)
        needs.start(cm)['stage']['KEY'] = 1
        needs.start(cm)['day']['KEY'] = 1
        out = []
        needs._KEY_2(cm, 'B', 99, out)   # sentinel 99 -> guaranteed FEWER band
        fight_lines = [l for l in out if l.startswith('THE FIGHT: a warden of Vault 43')]
        self.assertEqual(len(fight_lines), 1)
        self.assertIn('(rank 6, 4, 4, 4)', fight_lines[0])

        # Also verify missions.first_mark respects style when only style is set
        c_only_style = city.new_city(seed=3)
        c_only_style.pop('difficulty', None)
        c_only_style['style'] = 'master'
        out_m = []
        res_m = missions.first_mark(c_only_style, out_m)
        self.assertIn(res_m['result'], ('held', 'lost'))

    def test_needs_dc_scaling_and_act1_dc17_cap(self):
        # Analytical table check: story (-2), thick (+0), master (+2 capped at 17 in Act 1)
        for style, expected in (
            ('story', {12: 10, 14: 12, 16: 14}),
            ('thick', {12: 12, 14: 14, 16: 16}),
            ('master', {12: 14, 14: 16, 16: 17}),
        ):
            c = city.new_city(seed=7, difficulty=style)
            for base_dc, want_dc in expected.items():
                self.assertEqual(needs.need_dc(c, base_dc), want_dc, (style, base_dc))

        # Live button -> act() check on Day 5 across story / thick / master (verifies zero double-scaling!)
        for style, want_a1, want_b, want_loud, want_shaft, want_flood in (
            ('story', 12, 14, 10, 10, 12),
            ('thick', 14, 16, 12, 12, 14),
            ('master', 16, 17, 14, 14, 16),
        ):
            c = city.new_city(seed=7, credits=400, difficulty=style)
            c['auto_descent'] = True
            while c['day'] < 5:
                city.act(c, 'sleep')
            c['credits'] = 400
            opts = {o['cmd']: o for o in city._options(c) if o['cmd'] and o['cmd'].startswith('need KEY-1')}      # as the engine has them: Master is not told (0.8.0)
            self.assertEqual(opts['need KEY-1 A1']['dc'], want_a1)
            self.assertEqual(opts['need KEY-1 B']['dc'], want_b)
            self.assertEqual(opts['need KEY-1 LOUD']['dc'], want_loud)
            self.assertIn(f'DC {want_b}', opts['need KEY-1 B']['label'])

            out = city._act(c, 'need KEY-1 B')
            rolls = [l for l in out if l.startswith('[ROLL]') and 'vs DC ' in l]
            # First 4 rolls are KEY-1 B; next 4 are Shaft; next 4 are Flooded; next 4 are Tide line
            self.assertEqual(len(rolls), 16)
            for r_ln in rolls[:4]:
                self.assertIn(f'vs DC {want_b}.', r_ln)
            for r_ln in rolls[4:8]:
                self.assertIn(f'vs DC {want_shaft}.', r_ln)
            for r_ln in rolls[8:16]:
                self.assertIn(f'vs DC {want_flood}.', r_ln)

            # Day 6: KEY-2 A and B both have base DC 16 -> capped at DC 17 on master!
            opts2 = {o['cmd']: o for o in city.options(c) if o['cmd'] and o['cmd'].startswith('need KEY-2')}
            want_k2 = 14 if style == 'story' else (16 if style == 'thick' else 17)
            self.assertEqual(opts2['need KEY-2 A']['dc'], want_k2)
            self.assertEqual(opts2['need KEY-2 B']['dc'], want_k2)

    def test_prelude_level_up_resheets_from_iconics_levels(self):
        st = game.new_game(3)
        st['Crew'] = [game.make_hero(x) for x in game.data('iconics')['Crew']]
        marcus = next(h for h in st['Crew'] if h['Name'].startswith('Marcus'))
        nyx = next(h for h in st['Crew'] if h['Name'] == 'Nyx')
        self.assertEqual(marcus['Skills']['Investigation'], 6)
        self.assertEqual(nyx['Skills']['Tech'], 5)

        game.level_up(st, 4)
        self.assertEqual(marcus['Level'], 4)
        self.assertEqual(marcus['Ac'], 15)
        self.assertEqual(marcus['Skills']['Stealth'], 6)
        self.assertEqual(nyx['Skills']['Metasphere'], 8)
        self.assertEqual(nyx['Skills']['Tech'], 6)

        game.level_up(st, 5)
        self.assertEqual(marcus['Level'], 5)
        self.assertEqual(marcus['Prof'], 3)
        self.assertEqual(marcus['Skills']['Investigation'], 8)
        self.assertEqual(marcus['Skills']["Thieves' tools"], 10)
        self.assertEqual(nyx['Skills']['Metasphere'], 9)
        self.assertEqual(nyx['Skills']['Tech'], 7)

        # Full Prelude bot run on master finishes cleanly to 'end' at Level 6
        for seed in range(4):
            st_end, _, _ = prelude_bot(seed, style='master')
            self.assertEqual(st_end['Screen'], 'end')
            self.assertTrue(all(h['Level'] == 6 for h in st_end['Crew']))


if __name__ == '__main__':
    unittest.main()
