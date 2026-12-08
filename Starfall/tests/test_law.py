"""NetRunner (2026-12-02, Doc's N3 of 14:00): G10 4, the law standing (-10..+10, six words), what moves it, what it
opens, robbing a port, and Shakespeare's G4 (the fence), G5 (the recruiter) and G6 (caught)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from starfall import commissions, core, freight, game, law, rng, sector, shipfight, specialty, trade  # noqa: E402

FIX = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fixtures', 'sf_saltmere_day16.json')


def fresh(n=0, at=None):
    st = game.load(FIX)
    st['Out'] = []
    st['Sub'] = ''
    st['Ship']['Cargo'] = {}
    st['Marks'] = 100000
    st['Flags'].append('first-payment')
    st['Law'] = n
    if at:
        st['At'] = next(s['Id'] for s in st['Sector']['Systems'] if s['Name'] == at)
    rng.init(9)
    return st


def contraband(st, n=1):
    for _ in range(n):
        specialty.lots(st).append({'Id': 'contraband', 'Day': st['Day'], 'Paid': 9000, 'Short': False})


class TheNumber(unittest.TestCase):
    def test_the_words(self):
        self.assertEqual([law.word(n) for n in range(-10, 11)],
                         ['Wanted'] * 5 + ['Crooked'] * 3 + ['Known'] * 2 + ['Plain'] * 3 + ['Steady'] * 3 + ['Bonded'] * 5)

    def test_it_stays_in_range_and_says_why(self):
        st = fresh(9)
        law.move(st, 5, 'test')
        self.assertEqual(st['Law'], 10)
        self.assertEqual(st['Out'][-1], '  Law standing +1 (test): Bonded.')
        law.move(st, -30, 'test')
        self.assertEqual(st['Law'], -10)

    def test_the_sheet_says_it(self):
        st = fresh(-4)
        game.command(st, 'sub:sheet')
        self.assertIn('  Law standing: Crooked (-4).', game.body(st))


class WhatMovesIt(unittest.TestCase):
    def test_four_deliveries_on_time_is_one_and_once_a_cycle(self):
        st = fresh()
        for _ in range(3):
            law.delivered_on_time(st)
        self.assertEqual(st['Law'], 0, 'three is not four')
        law.delivered_on_time(st)
        self.assertEqual(st['Law'], 1)
        for _ in range(8):
            law.delivered_on_time(st)
        self.assertEqual(st['Law'], 1, 'at most +1 a cycle')
        st['Day'] += 28
        law.delivered_on_time(st)
        self.assertEqual(st['Law'], 2, 'the count kept going; a new cycle pays it')

    def test_freight_on_time_counts_and_late_does_not(self):
        st = fresh()
        for late in (0, 0, 0, 2):
            dest = freight.offers(st)[0][0]
            freight.take(st, 0)
            freight.on_depart(st, late)
            st['At'] = dest
            st['Day'] += 7
            freight.on_land(st, sector.here(st))
        self.assertEqual((st['Law'], st['OnTime']), (0, 3), 'three on time, one late: no move yet')

    def test_contraband_through_customs_caught_or_not(self):
        st = fresh(at='Anchorhold')
        contraband(st, 2)
        specialty.on_land(st)
        self.assertEqual(st['Law'], -2, 'two lots through a customs roll')

    def test_beating_pirates(self):
        st = fresh()
        shipfight.start(st, [shipfight.make_foe('raider', 'LL')])
        shipfight._end(st, 'won')
        self.assertEqual(st['Law'], 1)

    def test_breaking_a_commission(self):
        st = fresh()
        st['Job'] = {'Kind': 'escort', 'Client': 'CH', 'By': st['Day'] + 10, 'Pay': 1000, 'Holds': 0}
        commissions._close(st, False)
        self.assertEqual(st['Law'], -1)


class WhatItOpens(unittest.TestCase):
    def test_customs(self):
        anch, salt = fresh(at='Anchorhold'), fresh(at='Saltmere')
        cu = specialty.good('contraband')['Rules']['Customs']
        for n, at_charter, elsewhere in ((0, 18, 18), (3, 17, 17), (6, 16, 16), (-3, 20, 18), (-6, 22, 18)):
            anch['Law'] = salt['Law'] = n
            self.assertEqual((specialty._customs_dc(anch, sector.here(anch), cu), specialty._customs_dc(salt, sector.here(salt), cu)), (at_charter, elsewhere), n)

    def test_wanted_gets_no_charter_freight_or_mail_and_bonded_gets_a_lot_more(self):
        st = fresh(-6, at='Anchorhold')
        self.assertEqual(freight.offers(st), [])
        self.assertTrue(freight.offers(fresh(-6)), 'Saltmere is not the Charter: its shipper still deals')
        st['Ship']['Crew'].append({'Name': 'G', 'Role': 'Gunner', 'Skill': 'Gunnery', 'Level': 2, 'Pay': 600})
        self.assertFalse(freight.can_sign(st))
        plain = freight.offers(fresh(0))
        bonded = freight.offers(fresh(6))
        self.assertEqual(bonded[0][1], plain[0][1] + 1)
        self.assertEqual(bonded[1:], plain[1:])

    def test_the_recruiter_at_plus_three_in_charter_space(self):
        st = fresh(2, at='Anchorhold')
        self.assertNotIn('scene:recruiter:g5', [c for _, c in game.options(st)])
        st['Law'] = 3
        game.command(st, 'scene:recruiter:g5')
        self.assertIn('%s> The log has the law standing at Steady.' % st['Ship']['Name'], game.body(st))
        game.command(st, 'pick:0')
        self.assertIn('navy-card', st['Flags'])


class TheFence(unittest.TestCase):
    def test_she_lets_you_in_at_minus_three(self):
        st = fresh(-2)
        self.assertNotIn('scene:fence:g4', [c for _, c in game.options(st)])
        st['Law'] = -3
        game.command(st, 'scene:fence:g4')
        self.assertIn('%s> The log has the law standing at Crooked, Captain. The log has the customs check at plus two in Charter space.' % st['Ship']['Name'], game.body(st))
        st['Law'] = -6
        self.assertFalse(any('plus two' in l for l in game.body(st)), 'at Wanted it is plus four: the line is not said')

    def test_fifteen_over_the_board(self):
        st = fresh(-3, at='Anchorhold')
        contraband(st, 2)
        board = specialty.price_sell(sector.here(st), specialty.lots(st)[0], st)
        marks = st['Marks']
        game.command(st, 'scene:fence:g4')
        game.command(st, 'pick:0')
        self.assertEqual(st['Marks'], marks + 2 * (board * 115 // 100))
        self.assertEqual(specialty.lots(st), [])
        st2 = fresh(-3, at='Kettle')
        contraband(st2, 1)
        self.assertEqual(law.fence_price(st2, sector.here(st2), specialty.lots(st2)[0]), 9000 * 150 // 100 * 115 // 100, 'no board here: a market board')


class Robbing(unittest.TestCase):
    def setUp(self):
        self.st = fresh(-3)
        game.command(self.st, 'scene:fence:g4')
        game.command(self.st, 'pick:1')
        self._check = core.check

    def tearDown(self):
        core.check = self._check

    def test_the_watch_opens_the_warehouse(self):
        self.assertIn('rob', [c for _, c in game.options(self.st)])
        self.assertNotIn('rob', [c for _, c in game.options(fresh(-3))], 'not without the fence')
        self.st['Law'] = -2
        self.assertNotIn('rob', [c for _, c in game.options(self.st)], 'not above -3')

    def test_the_watch_is_this_cycle_and_the_dc_is_the_ports(self):
        st = self.st
        self.assertEqual(law.rob_dc(sector.here(st)), 12 + sector.here(st)['Law'])
        st['Day'] += 28
        self.assertNotIn('rob', [c for _, c in game.options(st)], 'a cycle later the watch has changed its times')

    def test_a_clean_job(self):
        st = self.st
        core.check = lambda *a, **k: True
        game.command(st, 'rob')
        got = sum(st['Ship']['Cargo'].values())
        self.assertTrue(1 <= got <= 3)
        self.assertTrue(all(trade.sells(sector.here(st), g) for g in st['Ship']['Cargo']))
        self.assertEqual(st['Law'], -5)
        self.assertNotIn('rob', [c for _, c in game.options(st)], 'once a port a cycle')

    def test_caught(self):
        st = self.st
        core.check = lambda *a, **k: False
        marks, day = st['Marks'], st['Day']
        game.command(st, 'rob')
        self.assertEqual(st['Screen'], 'scene')
        self.assertIn('%s> The log has the fine. The log has seven days. The log has this port closed to us until day %d. The log has the law standing down three.' % (
            st['Ship']['Name'], day + 35), game.body(st))
        game.command(st, 'pick:0')
        self.assertEqual(st['Marks'], marks - max(3000, marks // 4))
        self.assertEqual((st['Day'], st['Law']), (day + 7, -6))
        opts = [c for _, c in game.options(st)]
        self.assertNotIn('sub:trade', opts)
        self.assertNotIn("scene:shipper:g1", opts)
        self.assertEqual(freight.offers(st), [])
        self.assertIn('sub:yard', opts, 'never stranded: the fuel barge sells to anyone')
        st['Day'] = day + 34
        self.assertNotIn('sub:trade', [c for _, c in game.options(st)])
        st['Day'] = day + 35
        self.assertIn('sub:trade', [c for _, c in game.options(st)], 'day 35 after: open again')


if __name__ == '__main__':
    unittest.main()
