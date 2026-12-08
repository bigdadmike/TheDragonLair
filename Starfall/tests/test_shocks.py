"""Gandor RULINGS 12-02 18:15 item 2, "what news moves a price": the EVENT moves it and the paper reports it. Shortage
+40% (28 days), glut -30% and the port will not buy it (14), boom +20% on everything (28), strike shuts the exchange (7),
plague doubles medicine (21), a raid on a port takes a quarter of its stock and adds 10% (7). NetRunner, 12-07."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from starfall import game, news, sector, shocks, specialty, trade  # noqa: E402

FIX = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fixtures', 'sf_saltmere_day16.json')


def fresh():
    st = game.load(FIX)
    st['Out'], st['Screen'], st['Sub'] = [], 'port', ''
    st.pop('Pending', None)
    st['Haggle'], st['HaggleWay'] = {}, {}
    for s in st['Sector']['Systems']:
        s.pop('Shock', None)
    return st


class TheEvents(unittest.TestCase):
    def setUp(self):
        self.st = fresh()
        self.here = sector.here(self.st)
        self.buys = [g for g in trade.GOODS if trade.buys(self.here, g)]
        self.sells = [g for g in trade.GOODS if trade.sells(self.here, g)]

    def test_shortage_is_forty_percent_on_one_good_for_28_days(self):
        st, here = self.st, self.here
        before = {g: trade.sell_price(st, here, g) for g in self.buys}
        k = shocks.start(st, here, 'shortage')
        self.assertEqual((k['Until'] - k['From'], k['Good'] in self.buys), (28, True))
        for g in self.buys:
            want = int(before[g] * 1.4) if g == k['Good'] else before[g]
            self.assertAlmostEqual(trade.sell_price(st, here, g), want, delta=2)

    def test_glut_is_thirty_under_and_the_port_will_not_buy_it(self):
        st, here = self.st, self.here
        g0 = self.sells[0]
        before = trade.buy_price(st, here, g0)
        k = shocks.start(st, here, 'glut')
        self.assertEqual((k['Good'], k['Until'] - k['From']), (g0, 14))
        self.assertAlmostEqual(trade.buy_price(st, here, g0), int(before * 0.7), delta=2)
        st['Ship']['Cargo'][g0] = 2
        self.assertEqual(trade.can_sell(st, here, g0), 0)

    def test_boom_lifts_everything_a_fifth(self):
        st, here = self.st, self.here
        before = {g: trade.buy_price(st, here, g) for g in self.sells}
        shocks.start(st, here, 'boom')
        for g in self.sells:
            self.assertAlmostEqual(trade.buy_price(st, here, g), int(before[g] * 1.2), delta=2)

    def test_strike_shuts_the_exchange_and_says_why(self):
        st, here = self.st, self.here
        g = self.sells[0]
        self.assertGreater(trade.can_buy(st, here, g), 0)
        k = shocks.start(st, here, 'strike')
        self.assertEqual(k['Until'] - k['From'], 7)
        self.assertEqual(trade.can_buy(st, here, g), 0)
        self.assertTrue(trade.why_not(st, here)[0].startswith('WHY NOT: STRIKE at'))

    def test_plague_doubles_medicine(self):
        st, here = self.st, self.here
        lot = {'Id': 'medicine', 'Day': st['Day'], 'Paid': 0, 'Short': False}
        before = specialty.price_sell(here, lot, st)
        shocks.start(st, here, 'plague')
        after = specialty.price_sell(here, lot, st)
        if before is not None:
            self.assertAlmostEqual(after, before * 2, delta=2)
        self.assertEqual(shocks.factor(here, 'medicine'), 2.0)
        self.assertEqual(shocks.factor(here, 'ore'), 1.0)

    def test_raid_takes_a_quarter_of_the_stock_and_adds_a_tenth(self):
        st, here = self.st, self.here
        g = self.sells[0]
        stock, price = here['Port'][g]['Stock'], trade.buy_price(st, here, g)
        shocks.start(st, here, 'raid')
        self.assertEqual(here['Port'][g]['Stock'], stock * 75 // 100)
        self.assertAlmostEqual(trade.buy_price(st, here, g), int(price * 1.1), delta=2)

    def test_one_at_a_port_and_it_ends(self):
        st, here = self.st, self.here
        self.assertIsNotNone(shocks.start(st, here, 'boom'))
        self.assertIsNone(shocks.start(st, here, 'strike'))
        st['Day'] += 29
        shocks.tick(st, 1)
        self.assertIsNone(shocks.at(here))

    def test_she_never_sells_above_the_buy_price_in_an_event(self):
        st, here = self.st, self.here
        both = [g for g in self.sells if g in self.buys]
        shocks.start(st, here, 'boom')
        for g in both:
            self.assertLessEqual(trade.sell_price(st, here, g), trade.buy_price(st, here, g))


class TheNews(unittest.TestCase):
    def test_the_bell_and_the_ticker_carry_it(self):
        st = fresh()
        here = sector.here(st)
        k = shocks.start(st, here, 'strike')
        heads = [h for _, p, h in news.stories(st) if p == 'bell']
        self.assertTrue(any(h.startswith('STRIKE at %s' % here['Name']) for h in heads))
        self.assertTrue(any(t.startswith('STRIKE at %s' % here['Name']) and 'to day %d' % k['Until'] in t for t in news.ticker_items(st)))

    def test_how_often(self):
        st = fresh()
        st['Day'] = 400
        st.pop('ShockDay', None)
        for s in st['Sector']['Systems']:
            s.pop('Shock', None)
        for day in range(shocks.FROM_DAY, 400):
            st['Day'] = day
            shocks.tick(st, 1)
            self.assertLessEqual(len(shocks.running(st)), shocks.MAX_RUNNING)
        self.assertEqual(st['ShockDay'], 399)
        self.assertEqual(shocks.tick(st, 1), [])              # a day already rolled is never rolled twice

    def test_none_before_day_14_and_the_dice_are_untouched(self):
        from starfall import rng
        st = fresh()
        st['Day'] = 5
        st.pop('ShockDay', None)
        calls = []
        real = rng.randint
        rng.randint = lambda a, b: calls.append((a, b)) or a
        try:
            for d in range(1, 14):
                st['Day'] = d
                self.assertEqual(shocks.tick(st, 1), [])
            st['Day'] = 300
            shocks.tick(st, 200)
        finally:
            rng.randint = real
        self.assertEqual(calls, [])

    def test_a_raid_she_fights_at_a_port_starts_one(self):
        st = fresh()
        here = sector.here(st)
        news.raid(st, here, 'The Gull', 4000)
        self.assertEqual(shocks.at(here)['Kind'], 'raid')




class TheExchangeInAStrike(unittest.TestCase):
    def test_no_buttons_to_buy_sell_or_haggle(self):
        st = fresh()
        shocks.start(st, sector.here(st), 'strike')
        game.command(st, 'sub:trade')
        cmds = [c for _, c in game.options(st)]
        self.assertFalse([c for c in cmds if c.startswith(('buy:', 'sell:', 'haggle:', 'sub:qty', 'sbuy:', 'ssell:'))], cmds)

    def test_the_rule_card_has_the_numbers(self):
        from starfall import rulecards
        t = ' '.join(rulecards.describe('sub:papers')[2])
        for s in ('+%d%%' % shocks.PCT['shortage'], '%d%% under' % -shocks.PCT['glut'], '+%d%%' % shocks.PCT['boom'], '%d days' % shocks.DAYS['strike'],
                  'a quarter of its stock', '+%d%%' % shocks.PCT['raid']):
            self.assertIn(s, t)


class G13(unittest.TestCase):
    """Gandor RULING G13 (12-07 16:31): the four asks stand as built; two additions."""
    def test_none_at_her_port_on_the_day_she_lands(self):
        hit = 0
        for seed in range(1, 400):
            st = fresh()
            st['Seed'], st['Day'] = seed, 100
            st.pop('ShockDay', None)
            here = sector.here(st)
            for s in st['Sector']['Systems']:              # every port but hers has one already: hers is the only free port
                if s.get('Pattern') and s is not here:
                    s['Shock'] = {'Kind': 'boom', 'Good': None, 'From': 99, 'Until': 200}
            shocks.MAX_RUNNING, keep = 99, shocks.MAX_RUNNING
            try:
                st['LandDay'] = 100
                shocks.tick(st, 1)
                self.assertIsNone(shocks.at(here), seed)       # she landed today: not here
                st['Day'], st['LandDay'] = 101, 100
                shocks.tick(st, 1)                             # the next day it may
                hit += bool(shocks.at(here))
            finally:
                shocks.MAX_RUNNING = keep
        self.assertGreater(hit, 10)

    def test_the_line_says_how_much(self):
        st = fresh()
        here = sector.here(st)
        k = shocks.start(st, here, 'shortage')
        room = here['Port'][k['Good']]['Room']
        line = shocks.words(here, k)
        self.assertEqual(line, 'SHORTAGE %s at %s, +40 %%, wants about %d lots, to day %d. Law %d, danger %d' % (
            trade.name(k['Good']).lower(), here['Name'], room, k['Until'], here['Law'], here['Danger']))        # Gandor 12-07 18:19: law and danger
        here['Port'][k['Good']]['Room'] = room - 7                 # she sells seven lots in: the ticker's figure falls
        self.assertIn('wants about %d lots' % (room - 7), shocks.ticker_items(st)[0])
        del here['Shock']
        k = shocks.start(st, here, 'glut')
        self.assertIn('about %d lots on the dock' % here['Port'][k['Good']]['Stock'], shocks.words(here, k))

    def test_every_plain_line_ends_with_the_ports_law_and_danger(self):
        st = fresh()
        kind = next(s for s in st['Sector']['Systems'] if s['Name'] == 'Kindling')
        for k in ('shortage', 'glut', 'boom', 'strike', 'plague', 'raid'):
            kind.pop('Shock', None)
            if shocks.start(st, kind, k):
                self.assertTrue(shocks.ticker_items(st)[-1].endswith('. Law %d, danger %d' % (kind['Law'], kind['Danger'])), k)
        self.assertEqual((kind['Law'], kind['Danger']), (0, 5))


class Voiced(unittest.TestCase):
    """Shakespeare's papers-price-events.md: the Bell is plain; the port's own paper and the Gazette speak in their voices."""
    def test_each_paper_in_its_own_voice_with_the_fact_kept(self):
        st = fresh()
        st['Papers'] = []
        here = sector.here(st)                                  # Saltmere, Halden: the Barge
        k = shocks.start(st, here, 'strike')
        by = {p: h for _, p, h in news.stories(st)}
        self.assertEqual(sorted(by), ['barge', 'bell', 'gazette'])
        self.assertEqual(by['barge'], 'THE DOCKERS OF %s ARE OUT, and good for them. Exchange shut to day %d.' % (here['Name'], k['Until']))
        self.assertIn('The Gazette takes no side.', by['gazette'])
        self.assertTrue(by['bell'].startswith('STRIKE at %s' % here['Name']))

    def test_a_good_that_opens_a_sentence_takes_its_capital(self):
        st = fresh()
        here = sector.here(st)
        k = shocks.start(st, here, 'shortage')
        name = trade.name(k['Good']).lower()
        self.assertIn('. %s%s is not to be had.' % (name[0].upper(), name[1:]), shocks.voiced(here, k, 'gazette'))
        self.assertIn('with %s are requested' % name, shocks.voiced(here, k, 'gazette'))

    def test_six_papers_six_events_and_every_line_has_its_day(self):
        ev = news.rules()['Events']
        papers = [p for p in ev if not p.startswith('_')]
        self.assertEqual(sorted(papers), ['barge', 'bulletin', 'gazette', 'line', 'lowword', 'vellum'])
        for p in papers:
            self.assertEqual(sorted(ev[p]), sorted(shocks.DAYS))
            for kind, text in ev[p].items():
                self.assertIn('{where}', text)
                self.assertIn('{day}', text)


class QuietColumns(unittest.TestCase):
    """Shakespeare 12-07 (found by hand on SF-56, day 8): a paper is never blank."""
    def test_a_paper_with_no_news_prints_a_standing_item(self):
        st = fresh()
        st['Papers'] = []
        lines = news.paper_lines(st)
        self.assertNotIn('  (nothing this fortnight)', lines)
        q = news.rules()['Quiet']
        for pid in news.rules()['Order']:
            self.assertEqual(len(q[pid]), 6)
            item = news.quiet(st, pid)
            self.assertTrue(item and '{port}' not in item, pid)
            self.assertIn('  ' + item, lines)

    def test_no_repeat_until_all_six_are_seen(self):
        st = fresh()
        seen = []
        for fortnight in range(6):
            st['Day'] = 14 * fortnight + 3
            seen.append(news.rules()['Quiet']['gazette'].index(news.quiet(st, 'gazette')))
        self.assertEqual(sorted(seen), [0, 1, 2, 3, 4, 5])

    def test_news_pushes_the_standing_item_out(self):
        st = fresh()
        st['Papers'] = []
        news.post(st, 'gazette', 'LANE INCIDENT AT Saltmere. The court will hear the matter.')
        self.assertNotIn('  ' + news.quiet(st, 'gazette'), news.paper_lines(st))


if __name__ == '__main__':
    unittest.main()
