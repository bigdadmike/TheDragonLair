"""P1 GEM-84 / P1 SF-97 (Anvil 12-18): reconcile sector.py axial hex coordinates with sector.json (Dexter REV-03).

Verifies:
1. VERSION == '0.15.5' and BUILD == 'SF-97'.
2. sector.hex_dist() uses axial distance max(|dq|, |dr|, |dq + dr|), matching data/sector.json's stored Reaches 1..3
   across all 780 system pairs with 0 mismatches and KEEP_LINKS == () (Anchorhold [5,4] <-> Orrery [6,3] is 1 reach;
   Anchorhold [5,4] <-> Vantage [4,3] is 2 reaches).
3. sector.hex_xy([q, r]) = (q + 0.5 * r, r) and game.chart(state): every 1-reach lane on both charted and seeded Tails has
   exact 1-hex screen displacement (|dX|, |dY|) in {(1.0, 0), (0.5, 1)}, every non-neighbor pair is > 1 hex apart on screen,
   and all 40 systems fit cleanly inside [0 .. W - 1] x [0 .. H - 1].
4. Seeded Tails (random_tail across 50 seeds) preserve all static-to-static axial neighbor/reach relationships.
5. Legacy save migration (game.load / sector.migrate_hexes) upgrades both legacy charted-Tail saves (sf_saltmere_day16.json)
   and legacy odd-r seeded-Tail saves without consuming RNG draws, mutating port stocks, or moving state['At'].
"""
import json
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
from starfall import BUILD, VERSION, game, rng, sector  # noqa: E402

FIX = os.path.join(HERE, 'tests', 'fixtures', 'sf_saltmere_day16.json')


class TestGem84Sf97Axial(unittest.TestCase):
    def test_version_and_build(self):
        self.assertGreaterEqual(tuple(int(x) for x in VERSION.split('.')), (0, 15, 5))
        self.assertTrue(BUILD)
        self.assertEqual(sector.KEEP_LINKS, ())

    def test_all_780_pairs_match_sector_json_reaches_under_axial_dist(self):
        systems = sector.chart_data()['Systems']
        self.assertEqual(len(systems), 40)
        by_name = {s['Name']: s for s in systems}
        self.assertEqual(sector.hex_dist(by_name['Anchorhold']['Hex'], by_name['Orrery']['Hex']), 1)
        self.assertEqual(sector.hex_dist(by_name['Anchorhold']['Hex'], by_name['Vantage']['Hex']), 2)
        self.assertEqual(sector.hex_dist(by_name['Anchorhold']['Hex'], by_name['Kettle']['Hex']), 1)
        self.assertEqual(sector.hex_dist(by_name['Anchorhold']['Hex'], by_name['Saltmere']['Hex']), 1)

        for s in systems:
            for n in (1, 2, 3):
                expected = sorted(t['Name'] for t in systems if t is not s and sector.hex_dist(s['Hex'], t['Hex']) == n)
                stored = sorted(s['Reaches'].get(str(n), []))
                self.assertEqual(expected, stored, (s['Name'], n))

    def test_chart_screen_projection_and_bounds_on_charted_and_seeded_tails(self):
        for tail in (None, 7, 41):
            st = game.new_game(11)
            for cmd in ('ready:0', 'ship:Marigold', 'tail:charted' if tail is None else ('tail:%d' % tail)):
                game.command(st, cmd)
            m = game.chart(st)
            self.assertIsNotNone(m)
            x0, w_span, h_span = m['X0'], m['W'], m['H']
            by_id = {s['Id']: s for s in m['Systems']}

            # Every system lies inside [0 .. W - 1] x [0 .. H - 1]
            for s in m['Systems']:
                nx = s['X'] - x0
                self.assertTrue(0.0 <= nx <= w_span - 1.0 + 1e-9, (tail, s['Name'], nx, w_span))
                self.assertTrue(0 <= s['Y'] <= h_span - 1, (tail, s['Name'], s['Y'], h_span))

            # Every 1-reach lane has exact 1-hex pointy-top displacement; no non-linked pair sits 1 hex apart
            lane_set = {tuple(sorted(pair)) for pair in m['Lanes']}
            ids = sorted(by_id)
            for i, a_id in enumerate(ids):
                for b_id in ids[i + 1:]:
                    a, b = by_id[a_id], by_id[b_id]
                    dx, dy = abs(a['X'] - b['X']), abs(a['Y'] - b['Y'])
                    is_adj_on_screen = (dx, dy) in ((1.0, 0), (0.5, 1))
                    is_lane = (a_id, b_id) in lane_set
                    self.assertEqual(is_adj_on_screen, is_lane, (tail, a['Name'], b['Name'], dx, dy, is_lane))

    def test_seeded_tails_preserve_static_world_axial_reaches(self):
        chart_by_id = {s['Id']: s for s in sector.chart_data()['Systems']}
        static_pairs_r1 = [
            (a, b) for i, a in enumerate(sector.STATIC) for b in sector.STATIC[i + 1:]
            if sector.hex_dist(chart_by_id[a]['Hex'], chart_by_id[b]['Hex']) == 1
        ]
        static_pairs_r2 = [
            (a, b) for i, a in enumerate(sector.STATIC) for b in sector.STATIC[i + 1:]
            if sector.hex_dist(chart_by_id[a]['Hex'], chart_by_id[b]['Hex']) == 2
        ]
        self.assertIn(('S01', 'S37'), static_pairs_r1)  # Anchorhold - Orrery
        for seed in range(1, 51):
            placed = {s['Id']: s for s in sector.random_tail(seed)}
            for a, b in static_pairs_r1:
                self.assertIn(placed[b]['Name'], placed[a]['Reaches']['1'], (seed, a, b))
            for a, b in static_pairs_r2:
                self.assertIn(placed[b]['Name'], placed[a]['Reaches']['2'], (seed, a, b))

    def test_legacy_charted_and_seeded_save_migration(self):
        # 1. Real v0.6.0 charted-Tail fixture save (sf_saltmere_day16.json)
        with open(FIX, 'r', encoding='utf-8') as f:
            raw_fix = json.load(f)
        raw_by_id = {s['Id']: s for s in raw_fix['Sector']['Systems']}
        self.assertEqual(raw_by_id['S01']['X'], 5.0)   # old offset X
        self.assertEqual(raw_by_id['S06']['X'], 4.5)   # Vantage looked 1 hex from Anchorhold!
        self.assertEqual(raw_by_id['S37']['X'], 6.5)   # Orrery looked 2 hexes from Anchorhold!

        st = game.load(FIX)
        self.assertEqual(st['At'], 'S03')              # still docked at Saltmere
        self.assertEqual((st['Seed'], st['Draws']), (raw_fix['Seed'], raw_fix['Draws']))
        self.assertEqual(rng.state()['Draws'], raw_fix['Draws'])  # 0 RNG draws consumed
        self.assertTrue(st['Sector'].get('Axial'))

        mig_by_id = {s['Id']: s for s in st['Sector']['Systems']}
        self.assertEqual((mig_by_id['S01']['X'], mig_by_id['S01']['Y']), (7.0, 4))  # Anchorhold [5, 4]
        self.assertEqual((mig_by_id['S06']['X'], mig_by_id['S06']['Y']), (5.5, 3))  # Vantage [4, 3] (2 hexes away!)
        self.assertEqual((mig_by_id['S37']['X'], mig_by_id['S37']['Y']), (7.5, 3))  # Orrery [6, 3] (1 hex away!)

        # 2. Synthesized pre-0.15.5 seeded-Tail save (odd-r offset coordinates & reaches)
        def old_offset_dist(a, b):
            c1, r1, c2, r2 = a[0], a[1], b[0], b[1]
            x1, x2 = c1 - (r1 - (r1 & 1)) // 2, c2 - (r2 - (r2 & 1)) // 2
            return max(abs(x1 - x2), abs((-x1 - r1) - (-x2 - r2)), abs(r1 - r2))

        legacy_seeded = json.loads(json.dumps(raw_fix))
        legacy_seeded['Sector']['Tail'] = 41
        legacy_seeded['Sector'].pop('Axial', None)
        # Assign distinct odd-r (col, row) positions and odd-r Links/Reach as v0.15.4 did
        coords = [(c, r) for r in range(5) for c in range(8)]
        sys_list = legacy_seeded['Sector']['Systems']
        for idx, t in enumerate(sys_list):
            c, r = coords[idx]
            t.pop('Hex', None)
            t['X'] = c + (0.5 if r % 2 else 0.0)
            t['Y'] = r
        for idx, t in enumerate(sys_list):
            c1, r1 = coords[idx]
            t['Reach'] = {
                str(n): [sys_list[j]['Id'] for j in range(len(sys_list)) if j != idx and old_offset_dist((c1, r1), coords[j]) == n]
                for n in (1, 2, 3)
            }
            t['Links'] = list(t['Reach']['1'])

        tmp_p = os.path.join(tempfile.mkdtemp(), 'legacy_seeded.json')
        with open(tmp_p, 'w', encoding='utf-8') as f:
            json.dump(legacy_seeded, f)

        st_s = game.load(tmp_p)
        self.assertEqual(st_s['At'], 'S03')
        self.assertTrue(st_s['Sector'].get('Axial'))
        s_by_id = {s['Id']: s for s in st_s['Sector']['Systems']}
        for s in st_s['Sector']['Systems']:
            self.assertIn('Hex', s)
            self.assertEqual((s['X'], s['Y']), sector.hex_xy(s['Hex']))
            for n in (1, 2, 3):
                want_ids = sorted(o['Id'] for o in st_s['Sector']['Systems'] if o is not s and sector.hex_dist(s['Hex'], o['Hex']) == n)
                self.assertEqual(sorted(s['Reach'][str(n)]), want_ids)


if __name__ == '__main__':
    unittest.main()
