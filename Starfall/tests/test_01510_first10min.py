"""0.15.10 (Anvil, P1_GEM-735): First Ten Minutes fixes — Quick Captain (skip to the will),
First Port Dockside 1-line freight/fuel/Chart cue, and Top Ribbon debt hover explanation."""
import unittest

import starfall
from starfall import career, game


class FirstTenMinutes01510(unittest.TestCase):
    def test_version_is_01510(self):
        self.assertEqual(starfall.VERSION, '0.15.10')

    def test_quick_captain_skips_career_terms_straight_to_will(self):
        st = game.new_game(seed=5)
        career.act(st, 'style:thick')
        career.act(st, 'dice:game')
        career.act(st, 'name:Vesper')
        career.act(st, 'keep')
        home_id = career.options(st)[0][1].split(':', 1)[1]
        career.act(st, 'home:' + home_id)
        self.assertEqual(st['Create']['Step'], 'career')
        opts = career.options(st)
        self.assertIn(('Quick Captain (skip to the will)', 'quick_captain'), opts)
        career.act(st, 'quick_captain')
        self.assertEqual(st['Create']['Step'], 'ship')
        self.assertEqual(st['Pc']['Name'], 'Vesper')
        self.assertGreater(st['Marks'], 0)
        self.assertEqual(st['Shares'], 1)

    def test_first_port_dockside_shows_first_run_cue(self):
        st = game.new_game(seed=5)
        career.act(st, 'style:thick')
        career.act(st, 'dice:game')
        career.act(st, 'ready:0')
        career.act(st, 'ship:Marigold')
        career.act(st, 'tail:charted')
        # Clear opening scene if any so we inspect port dockside body directly
        st['Screen'] = 'port'
        st['Sub'] = ''
        st['Stats']['Spans'] = 0
        st['Job'] = None
        body = game._port_body(st)
        want = 'First run: take a nearby freight job, buy 2 spans of fuel, and open the Chart to plot your span.'
        self.assertIn(want, body)
        self.assertNotIn('!', want)


if __name__ == '__main__':
    unittest.main()
