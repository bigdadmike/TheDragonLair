"""NetRunner (2026-12-02, Doc's push N1; backlog #12): rivals remember what you did to them. Dexter's rivals.json Rules:
attitude -5..+5; "MeetsYou lists what moves it"; at +3 a rival helps, at -3 it works against you, at -5 an enemy; "every
change of attitude is written ... with the day and the reason, so the Captains' Board can show why a rival is cold"."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from starfall import game, rivals, sector, travel  # noqa: E402

FIX = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fixtures', 'sf_saltmere_day16.json')


def fresh():
    st = game.load(FIX)
    st['Out'] = []
    return st


class Memory(unittest.TestCase):
    def test_feel_keeps_to_the_range_and_remembers_the_day_and_why(self):
        st = fresh()
        r = rivals.by_id(st, 'R02')
        line = rivals.feel(st, r, -2, 'you undercut him')
        self.assertEqual((r['Attitude'], r['Memory'][-1]), (-2, [st['Day'], -2, 'you undercut him']))
        self.assertEqual(line, '(Captain Emeric Farrow will remember that: you undercut him.)')
        rivals.feel(st, r, -9, 'worse')
        self.assertEqual(r['Attitude'], -5)
        self.assertEqual(rivals.feel(st, r, -1, 'more'), '', 'at -5 there is nothing left to remember')
        for i in range(10):
            rivals.feel(st, r, 1 if i % 2 else -1, 'n%d' % i)
        self.assertLessEqual(len(r['Memory']), 6, 'the last six')

    def test_crossing_three_is_dock_talk_and_the_board_says_why(self):
        st = fresh()
        r = rivals.by_id(st, 'R11')
        rivals.feel(st, r, 3, 'you fought beside him')
        self.assertIn('Dock talk: Captain Niall Kasimir of the', st['News'][-1][1])
        board = '\n'.join(rivals.board(st))
        self.assertIn('warm to you (day %d, you fought beside him)' % st['Day'], board)
        rivals.feel(st, r, -6, 'you broke a commission')
        self.assertIn('cold to you (day %d, you broke a commission)' % st['Day'], '\n'.join(rivals.board(st)))


class Triggers(unittest.TestCase):
    def test_the_rules_come_from_the_rivals_own_lines(self):
        st = fresh()
        sizes = {r['Id']: (rivals.rule_size(r, 'beat-pirate'), rivals.rule_size(r, 'derelict')) for r in st['Rivals']}
        self.assertEqual(sizes['R01'], (1, 0), 'the hunter: "you beat a pirate first" attitude +1')
        self.assertEqual(sizes['R03'], (0, -2), 'the speculator: "you jump her claim on a derelict" attitude -2')
        self.assertEqual(sum(1 for v in sizes.values() if v != (0, 0)), 2)

    def test_only_on_her_lanes(self):
        st = fresh()
        orrery = next(s['Id'] for s in st['Sector']['Systems'] if s['Name'] == 'Orrery')
        self.assertEqual(rivals.on(st, 'derelict', st['At']), [], 'Saltmere is not one of her haunts')
        lines = rivals.on(st, 'derelict', orrery)
        self.assertEqual(rivals.by_id(st, 'R03')['Attitude'], -2)
        self.assertEqual(lines, ['(Captain Ottilie Pascoe will remember that: you boarded a wreck they had a claim on.)'])

    def test_a_hail_answered_is_worth_one_a_cycle(self):
        st = fresh()
        r = rivals.by_id(st, 'R02')
        self.assertTrue(rivals.answered(st, r))
        self.assertEqual(rivals.answered(st, r), '', 'not twice in a cycle')
        st['Day'] += rivals.NEWS_EVERY
        rivals.answered(st, r)
        self.assertEqual(r['Attitude'], 2)


class AtTheDock(unittest.TestCase):
    def _meet(self, rid, attitude):
        """Drives travel._event's rival branch: the arrival roll comes up 20 and meet() returns this rival."""
        from starfall import rng
        st = fresh()
        st['Stats']['Spans'] = 5
        r = rivals.by_id(st, rid)
        r['Attitude'] = attitude
        dest = sector.here(st)
        dest['Danger'], dest['Seat'] = 0, False
        real_randint, real_meet = rng.randint, rivals.meet
        rng.randint = lambda a, b: 20 if (a, b) == (1, 20) else real_randint(a, b)
        rivals.meet = lambda state, sid: r
        try:
            travel._event(st, dest, dest)
        finally:
            rng.randint, rivals.meet = real_randint, real_meet
        return st, r, dest

    def test_a_cold_rival_sells_into_the_board_first(self):
        st, r, dest = self._meet('R04', -3)
        self.assertEqual(st['Event'], 'rival')
        self.assertIn('They make sure they are down first, and sell into the best of the board before you are on the pad.', st['Out'])
        before = {g: p['Room'] for g, p in fresh()['Sector']['Systems'][[s['Id'] for s in fresh()['Sector']['Systems']].index(dest['Id'])]['Port'].items()}
        self.assertTrue(all(dest['Port'][g]['Room'] == max(0, before[g] - 6) for g in before))

    def test_a_warm_rival_gives_a_tip_and_a_neutral_one_neither(self):
        st, r, dest = self._meet('R11', 3)
        self.assertTrue(any(l.startswith('Niall Kasimir> "') for l in st['Out'] if 'Kasimir> "' in l and l != 'Niall Kasimir> "%s"' % rivals.hail(r)))
        st, r, dest = self._meet('R11', 0)
        self.assertFalse(any('sells into the best of the board' in l for l in st['Out']))

    def test_winning_the_race_costs_her_and_answering_gains(self):
        from starfall import core
        st, r, dest = self._meet('R02', 0)
        real = core.check
        core.check = lambda *a, **k: True
        try:
            travel.event_act(st, 'ev:race')
        finally:
            core.check = real
        self.assertEqual(r['Attitude'], -1)
        self.assertIn('(Captain Emeric Farrow will remember that: you beat them to the dock.)', st['Out'])
        st, r, dest = self._meet('R02', 0)
        travel.event_act(st, 'ev:news')
        self.assertEqual(r['Attitude'], 1)


class TheHooks(unittest.TestCase):
    def _sid(self, st, name):
        return next(s['Id'] for s in st['Sector']['Systems'] if s['Name'] == name)

    def test_a_pirate_beaten_on_the_hunters_lanes(self):
        from starfall import shipfight
        st = fresh()
        st['At'] = self._sid(st, 'Anchorhold')
        shipfight.start(st, [shipfight.make_foe('raider', 'LL')], why='pirates')
        shipfight._end(st, 'won')
        self.assertEqual(rivals.by_id(st, 'R01')['Attitude'], 1)
        self.assertIn('(Captain Annika Corliss will remember that: you beat pirates on their lanes.)', st['Out'])

    def test_a_wreck_boarded_in_the_speculators_haunt(self):
        from starfall import core
        st = fresh()
        st['At'] = self._sid(st, 'Orrery')
        st['Event'] = 'derelict'
        real = core.check
        core.check = lambda *a, **k: True
        try:
            travel.event_act(st, 'ev:board')
        finally:
            core.check = real
        self.assertEqual(rivals.by_id(st, 'R03')['Attitude'], -2)


if __name__ == '__main__':
    unittest.main()
