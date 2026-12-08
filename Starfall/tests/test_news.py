"""Owner 18:03/18:05/18:06 (Doc 18:08-18:11; Gandor 18:15 items 2-3; Shakespeare 5d691984), built by NetRunner: the papers
of the Tail and the ticker. A raid is headed by the Gazette, the system's own paper and the Low Word; the Bell rings the
houses; the top prices come from the papers (two to five days late, one in six slanted) or the ledger ("seen")."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from starfall import game, ledger, news, sector, trade  # noqa: E402

FIX = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fixtures', 'sf_saltmere_day16.json')


def fresh():
    st = game.load(FIX)
    st['Out'], st['Screen'], st['Sub'] = [], 'port', ''
    st.pop('Pending', None)
    return st


class Papers(unittest.TestCase):
    def test_seven_papers_in_shakespeares_words(self):
        r = news.rules()
        self.assertEqual(len(r['Order']), 7)
        self.assertEqual(r['Papers']['gazette']['Last'], 'FLEET NOTICES: No further news.')

    def test_a_raid_three_ways_once_each(self):
        st = fresh()
        here = sector.here(st)                      # Saltmere, the Halden Free Worlds: the Barge
        news.raid(st, st['At'], 'The Grey Widow', 3000)
        papers = [s[1] for s in news.stories(st)]
        self.assertEqual(papers, ['gazette', 'barge', 'lowword'])
        self.assertIn('ANOTHER RAID AT %s' % here['Name'], news.stories(st)[1][2])
        st2 = fresh()
        st2['At'] = next(s['Id'] for s in st2['Sector']['Systems'] if s['Name'] == 'Anchorhold')
        news.raid(st2, st2['At'], 'The Grey Widow', 3000)
        self.assertEqual([s[1] for s in news.stories(st2)], ['gazette', 'lowword'], 'a Charter port: the Gazette once')

    def test_the_papers_screen_from_the_port(self):
        st = fresh()
        self.assertIn('sub:papers', [c for _, c in game.options(st)])
        game.command(st, 'sub:papers')
        text = game.view(st)['Text']
        self.assertTrue(any(l.startswith('THE CHARTER GAZETTE') for l in text))
        self.assertTrue(any(' best: ' in l for l in text))

    def test_the_bell_rings_the_houses(self):
        st = fresh()
        st['Day'] = 200
        trade.tick(st, 0)
        self.assertTrue(any(s[1] == 'bell' for s in news.stories(st)))


class Prices(unittest.TestCase):
    def test_late_and_sometimes_slanted(self):
        st = fresh()
        lines = news.top_prices(st)
        self.assertTrue(lines)
        for l in lines:
            day = int(l.rsplit('day ', 1)[1].rstrip(')'))
            self.assertTrue(st['Day'] - 5 <= day <= st['Day'] - 2 or '(seen' in l, l)

    def test_what_she_saw_is_marked_seen(self):
        st = fresh()
        best = max((s for s in st['Sector']['Systems'] if s.get('Pattern') and s.get('Port') and 'ore' in s['Port'] and trade.buys(s, 'ore')),
                   key=lambda s: trade.sell_price({}, s, 'ore'))
        ledger.note_port(st, best)
        self.assertTrue(any(l.startswith('ORE best: %s' % best['Name']) and '(seen, day %d)' % st['Day'] in l for l in news.top_prices(st)))


class Ticker(unittest.TestCase):
    def test_in_port_the_ports_goods_come_first_then_seen_then_the_papers(self):
        st = fresh()
        news.raid(st, st['At'], 'The Grey Widow', 3000)
        ledger.note_port(st, sector.here(st))
        items = ledger.ticker(st)                       # Doc's SF-53 ticker, with the news items around it
        self.assertRegex(items[0], r'^[A-Z ]+ HERE (buy|sell) ')
        self.assertTrue(any('(seen, day %d)' % st['Day'] in i for i in items))
        self.assertTrue(any(' best: ' in i for i in items), 'the papers carry the goods she has not seen')
        self.assertTrue(any(i.startswith('FUEL ') for i in items))
        self.assertEqual(items[-1], "The Grey Widow took a hauler at %s. Clean job. Nobody hurt. Tribute's up." % sector.here(st)['Name'])

    def test_never_raises_without_a_ship(self):
        self.assertEqual(news.ticker_items({}), [])


try:
    import tkinter as tk
except Exception:
    tk = None


def _root():
    """One Tk for the whole run, made when first needed (test_own_dice makes its own at import; two roots break images)."""
    if tk is None:
        return None
    try:
        r = tk._default_root or tk.Tk()
        r.withdraw()
        return r
    except Exception:
        return None


class TheStrip(unittest.TestCase):
    def setUp(self):
        root = _root()
        if root is None:
            self.skipTest('no display')
        from starfall import ui
        self._dog = ui.App._watchdog
        ui.App._watchdog = lambda app, root: None
        self.top = tk.Toplevel(root)
        try:
            self.app = ui.App(self.top)
        finally:
            ui.App._watchdog = self._dog
        self.app.state = fresh()
        self.app.show(game.view(self.app.state))

    def tearDown(self):
        self.top.destroy()

    def test_docs_ticker_carries_the_port(self):
        self.app._tick()
        self.assertIn('HERE', self.app.ticker.cget('text') + ''.join(news.ticker_items(self.app.state)))

    def test_a_click_opens_the_papers(self):
        w = self.app.papers()
        self.assertIsNotNone(w)
        w.destroy()
