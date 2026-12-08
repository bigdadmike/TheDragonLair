"""The letter to the uncle (Gandor, the Post table, 12-07 18:39; NetRunner). Rules in words: starfall/uncle.py's header."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from starfall import captlog, freight, game, ledger, sector, uncle  # noqa: E402

FIX = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fixtures', 'sf_saltmere_day16.json')


def at_post(paid=True):
    st = game.load(FIX)
    st['Out'], st['Sub'], st['Screen'], st['Marks'] = [], '', 'port', 5000
    st.pop('Pending', None)
    st.pop('UncleLetter', None)
    st['At'] = next(s['Id'] for s in st['Sector']['Systems'] if freight.post_office(s))
    st['Flags'] = [f for f in st['Flags'] if f != 'first-payment'] + (['first-payment'] if paid else [])
    return st


def cmds(st):
    return [c for _, c in game.options(st)]


def owed(st):
    return [e for e in captlog.entries(st) if e[0] == 'OWED']


class TheLetter(unittest.TestCase):
    def test_nothing_before_the_first_payment(self):
        st = at_post(paid=False)
        self.assertEqual([c for c in cmds(st) if c.startswith('uncle:')], [])
        self.assertEqual(owed(st), [])

    def test_owed_in_the_log_and_two_buttons_at_a_post_office_only(self):
        st = at_post()
        self.assertEqual([c for c in cmds(st) if c.startswith('uncle:')], ['uncle:news', 'uncle:help'])
        for t, c in game.options(st):
            if c.startswith('uncle:'):
                self.assertIn('20 mk', t)
                self.assertIn('56 days', t)
        e = owed(st)
        self.assertEqual((len(e), e[0][1]), (1, 'A letter to your uncle'))
        self.assertEqual(e[0][2], st['At'])                              # she is at one: it is the nearest
        st['At'] = next(s['Id'] for s in st['Sector']['Systems'] if s.get('Pattern') and not freight.post_office(s))
        self.assertEqual([c for c in cmds(st) if c.startswith('uncle:')], [])
        self.assertTrue(freight.post_office(sector.get(st, owed(st)[0][2])))

    def test_posting_costs_20_closes_the_line_and_is_once(self):
        st = at_post()
        game.command(st, 'uncle:help')
        self.assertEqual(st['Marks'], 5000 - uncle.COST)
        self.assertEqual(st['UncleLetter']['Ready'], st['Day'] + 56)
        self.assertIn('You write to your uncle. Three lines. You tear up the first two drafts.', st['Out'])
        self.assertEqual(owed(st), [])
        self.assertEqual([c for c in cmds(st) if c.startswith('uncle:')], [])
        game.command(st, 'uncle:news')                                   # a typed command does nothing either
        self.assertEqual((st['Marks'], st['UncleLetter']['Ask']), (5000 - uncle.COST, 'help'))

    def test_no_postage_no_letter(self):
        st = at_post()
        st['Marks'] = 19
        game.command(st, 'uncle:news')
        self.assertEqual((st['Marks'], st.get('UncleLetter')), (19, None))
        self.assertIn('The clerk reads the tariff card to you. Twenty marks. You have not got it.', st['Out'])
        self.assertTrue(all('WHY NOT: postage is 20 mk and you have 19 mk.' in t for t, c in game.options(st) if c.startswith('uncle:')))     # Gandor 19:08: the button says why

    def test_help_is_2000_after_56_days_and_does_not_come_twice(self):
        st = at_post()
        game.command(st, 'uncle:help')
        st['Day'] += 55
        self.assertEqual(([c for c in cmds(st) if c.startswith('uncle:')], owed(st)), ([], []))
        st['Day'] += 1
        self.assertEqual([c for c in cmds(st) if c.startswith('uncle:')], ['uncle:collect'])
        self.assertEqual(owed(st)[0][1], "Your uncle's answer is waiting")
        m = st['Marks']
        game.command(st, 'uncle:collect')
        self.assertEqual(st['Marks'], m + 2000)
        self.assertEqual(([c for c in cmds(st) if c.startswith('uncle:')], owed(st)), ([], []))
        game.command(st, 'uncle:collect'); game.command(st, 'uncle:help')
        self.assertEqual(st['Marks'], m + 2000)

    def test_news_is_the_ten_nearest_boards_as_of_that_day(self):
        st = at_post()
        game.command(st, 'uncle:news')
        st['Day'] += 56
        here = sector.here(st)
        near = sorted((sector.distance(st, here['Id'], s['Id']), s['Name'], s['Id']) for s in st['Sector']['Systems']
                      if s.get('Pattern') and s.get('Port') and s['Id'] != here['Id'])[:10]
        seen = []
        keep = ledger.note_port
        ledger.note_port = lambda state, system: (seen.append(system['Id']), keep(state, system))[1]
        try:
            m = st['Marks']
            game.command(st, 'uncle:collect')
        finally:
            ledger.note_port = keep
        self.assertEqual(sorted(set(seen) - {here['Id']}), sorted(i for _, _, i in near))     # (the game notes her own dock on every call)
        self.assertEqual(st['Marks'], m)                                  # news is not money
        self.assertTrue(any(near[0][1] in l and 'as of day %d' % st['Day'] in l for l in st['Out']))

    def test_the_answer_is_collected_only_at_a_post_office(self):
        st = at_post()
        game.command(st, 'uncle:help')
        st['Day'] += 60
        st['At'] = next(s['Id'] for s in st['Sector']['Systems'] if s.get('Pattern') and not freight.post_office(s))
        m = st['Marks']
        game.command(st, 'uncle:collect')
        self.assertEqual(st['Marks'], m)
        self.assertTrue(freight.post_office(sector.get(st, owed(st)[0][2])))       # the log says where


if __name__ == '__main__':
    unittest.main()
