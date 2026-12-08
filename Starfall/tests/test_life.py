"""A life so far, Starfall's engine side (NetRunner 12-07). What writes a line: starfall/life.py's header."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from starfall import freight, game, jobs, life, rivals, sector, shipfight, travel  # noqa: E402

FIX = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fixtures', 'sf_saltmere_day16.json')


def fresh():
    st = game.load(FIX)
    st['Out'], st['Sub'], st['Screen'] = [], '', 'port'
    st.pop('Pending', None)
    st.pop('Life', None)
    st.pop('LifeOnce', None)
    return st


def has(st, word):
    return [l for l in life.lines(st) if word in l]


class ALife(unittest.TestCase):
    def test_it_opens_with_the_ship_and_an_old_save_has_a_page(self):
        st = fresh()
        self.assertEqual(len(life.lines(st)), 1)
        self.assertTrue(life.lines(st)[0].startswith("Day 1. Took the %s on the Greyline Trust's paper" % st['Ship']['Name']))
        head, body = life.page(st)
        self.assertIn(st['Pc']['Name'].upper(), head[0])
        self.assertEqual(body, life.lines(st))

    def test_the_page_is_on_the_port_menu_and_only_reads(self):
        st = fresh()
        self.assertIn('sub:life', [c for _, c in game.options(st)])
        v = game.command(st, 'sub:life')
        self.assertIn('A LIFE SO FAR.', v['Text'])
        self.assertEqual([o['Cmd'] for o in v['Options']], ['sub:'])
        self.assertIn('life', game.NOTHING_FREE)

    def test_no_line_twice_running_and_once_is_once(self):
        st = fresh()
        life.add(st, 'x'); life.add(st, 'x')
        life.once(st, 'k', 'y'); life.once(st, 'k', 'y again')
        self.assertEqual([t for _, t in st['Life']][1:], ['x', 'y'])
        self.assertEqual(st['Life'][-1][0], st['Day'])

    def test_a_port_first_made_is_a_line_and_a_second_call_is_not(self):
        st = fresh()
        here = sector.here(st)
        to = next(i for i in here['Links'] if sector.get(st, i).get('Pattern'))
        st['Seen'] = [x for x in st['Seen'] if x != to]
        name = sector.get(st, to)['Name']
        st['At'] = to
        travel.land(st)
        self.assertEqual(len(has(st, 'First made port at %s.' % name)), 1)
        travel.land(st)
        self.assertEqual(len(has(st, 'First made port at %s.' % name)), 1)

    def test_the_first_three_ports_then_each_fifth_with_the_count(self):
        # Gandor 12-07 19:12 (G11 s12), Shakespeare's count line
        st = fresh()
        made = [s for s in st['Sector']['Systems'] if s.get('Pattern')][:11]
        for s in made:
            life.port(st, s)
        got = [t for _, t in st['Life']][1:]
        self.assertEqual(got, ['First made port at %s.' % made[0]['Name'], 'First made port at %s.' % made[1]['Name'], 'First made port at %s.' % made[2]['Name'],
                               'Five ports made now. The last of them %s.' % made[4]['Name'], 'Ten ports made now. The last of them %s.' % made[9]['Name']])

    def test_lost_fights_fold_by_the_payment_month_after_the_first(self):
        st = fresh()
        st['Day'] = 30
        life.fight_lost(st, 'the Final Notice')                      # the first: its own line
        life.fight_lost(st, 'the No Refunds')                        # the same month: one line
        life.fight_lost(st, 'the Short Change')                      # and it grows in place
        st['Day'] = 60
        life.fight_lost(st, 'the Small Print')                       # the next month (28 days): a new line
        life.add(st, 'Struck colours to the Bad Penny.')
        life.fight_lost(st, 'the Bad Penny')                         # the same month, after another line: still that month's line
        self.assertEqual([t for _, t in st['Life']][1:], [
            'Lost a ship fight to the Final Notice, and was left drifting.',
            'Lost two ship fights in the month, the last to the Short Change.',
            'Lost two ship fights in the month, the last to the Bad Penny.',
            'Struck colours to the Bad Penny.'])
        self.assertEqual([d for d, _ in st['Life']][1:], [30, 30, 60, 60])

    def test_what_a_scene_tells_her_is_a_line_once(self):
        st = fresh()
        st['Flags'] = [f for f in st['Flags'] if f not in ('old-lien-known', 'brandis-copied', 'brandis-waiting', 'heard-shoal')]
        for flag in ('heard-shoal', 'brandis-copied', 'old-lien-known', 'old-lien-known'):
            game.effects(st, {'flag': flag})
        name = st['Ship']['Name']
        self.assertEqual([t for _, t in st['Life']][1:], ["Learned that somebody corrected the %s's charts by hand, for years." % name,
                                                          'Found an old claim on the %s that the Trust never wrote down.' % name])

    def test_rows_for_the_drawn_page_and_one_line_is_one_line(self):
        st = fresh()
        self.assertEqual(life.rows(st), [(d, t) for d, t in st['Life']])
        self.assertIn('A life so far. (1 line)', [t for t, _ in game.options(st)])

    def test_the_first_payment_and_a_missed_one(self):
        from starfall import ship as shipmod
        st = fresh()
        st['Flags'] = [f for f in st['Flags'] if f not in ('first-payment', 'first-missed')]
        st['Marks'] = 500000
        st['Day'] = st['Due'] + 1
        shipmod.settle(st)
        self.assertEqual(len(has(st, 'Met the first payment to the Trust.')), 1)
        st['Marks'] = 0
        st['Day'] = st['Due'] + 1
        shipmod.settle(st)
        self.assertEqual(len(has(st, 'Missed a payment. The Trust wrote it down.')), 1)

    def test_a_job_done_first_only_and_every_job_lost(self):
        st = fresh()
        for paid in (300, 400, 0, 0):
            g = {'Verb': 'carry', 'Phase': 'go', 'Lots': 0, 'Object': 'a crate of valves', 'Place': st['At']}
            st.setdefault('Gigs', []).append(g)
            jobs._finish(st, g, paid)
        self.assertEqual(len(has(st, 'Did a first job off a board')), 1)
        self.assertEqual(len(has(st, 'Took a job and did not do it')), 1)        # the same line twice running is one line

    def test_a_rival_met_is_one_line_each(self):
        from starfall import portdeck
        st = fresh()
        r = st['Rivals'][0]
        for _ in range(2):
            st['PortCard'] = {'Id': 'rival', 'Purse': 0, 'Rival': r['Id']}
            st['PortBack'], st['Screen'] = 'port', 'portcard'
            game.body(st)
        d = rivals.info(r)
        self.assertEqual(has(st, 'Met Captain'), ['Day %d. Met Captain %s of the %s, in a bar at %s.' % (st['Day'], d['Captain'], d['Ship'], sector.here(st)['Name'])])

    def test_the_uncle_is_in_it(self):
        st = fresh()
        st['At'] = next(s['Id'] for s in st['Sector']['Systems'] if freight.post_office(s))
        st['Flags'].append('first-payment') if 'first-payment' not in st['Flags'] else None
        st.pop('UncleLetter', None)
        st['Marks'] = 5000
        game.command(st, 'uncle:help')
        st['Day'] += 56
        game.command(st, 'uncle:collect')
        self.assertEqual(len(has(st, 'Wrote to the uncle. Asked for help.')), 1)
        self.assertEqual(len(has(st, 'The uncle answered with money, and word that it was the last.')), 1)


if __name__ == '__main__':
    unittest.main()


class SixthSitting(unittest.TestCase):
    """Shakespeare's AAA pass, sixth sitting (12-07 19:21): BAD 10 and 11, OK 8."""
    def test_every_board_job_can_be_done_in_its_time(self):
        st = fresh()
        seen = 0
        for s in [x for x in st['Sector']['Systems'] if x.get('Pattern')][:12]:
            for day in range(1, 40, 3):
                st['Day'] = day
                for j in jobs.board(st, s):
                    spans = max(1, sector.distance(st, s['Id'], j['Place']))
                    trip = 7 * spans * (2 if j['Verb'] in ('fetch', 'survey') else 1)
                    self.assertGreaterEqual(j['Due'] - day, trip + 2, (s['Name'], j['Verb'], spans, j['Comp']))
                    seen += 1
        self.assertGreater(seen, 100)

    def test_the_old_claim_lead_says_why_not_yet(self):
        from starfall import captlog
        st = fresh()
        st['Flags'] = [f for f in st['Flags'] if f not in ('lien-seen', 'lien-to-charter')] + ['old-lien-known']
        lead = lambda: next(d for k, t, w, d in captlog.entries(st) if k == 'LEADS' and 'old claim' in t)
        st['Day'] = 65
        self.assertIn('The old books come out when a payment is on the counter, and not before.', lead())
        st['At'] = next(s['Id'] for s in st['Sector']['Systems'] if s['Name'] == 'Anchorhold')
        self.assertIn('Come back with a payment on the counter.', lead())
        game.command(st, 'sub:log')
        i = next(i for i, e in enumerate(captlog.entries(st)) if 'old claim' in e[1])
        v = game.command(st, 'logsee:%d' % i)
        self.assertIn('  You are here.', v['Text'])
        self.assertFalse(any('Here from here' in t for t in v['Text']))
        st['Day'] = 84
        self.assertTrue(lead().endswith("Anchorhold's counting hall."))
