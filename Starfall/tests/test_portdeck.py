"""Owner 18:05, Gandor RULINGS 18:15 item 4 (Shakespeare's port deck), built by NetRunner (v1): once on landing (1 in 6)
and each day in port (1 in 4), a card from the port's mix (safe, middling, rough), no repeats until all are seen. v1 plays
the pickpocket, the press gang, a friend from your career and a rival's captain."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from starfall import game, portdeck, rng, sector, trade  # noqa: E402

FIX = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fixtures', 'sf_saltmere_day16.json')


def fresh():
    st = game.load(FIX)
    st['Out'], st['Screen'], st['Sub'] = [], 'port', ''
    st.pop('Pending', None)
    return st


class rolls:
    def __init__(self, *seq):
        self.seq = list(seq)

    def __enter__(self):
        self.orig = rng.randint
        rng.randint = lambda a, b: self.seq.pop(0) if self.seq else a

    def __exit__(self, *a):
        rng.randint = self.orig


def card(st, kind, *extra):
    """Force a card: the chance roll hits, and the mix pick lands on it."""
    here = sector.here(st)
    mix = sorted(portdeck.MIX[portdeck.mix_of(here)].items())
    at = 0
    for k, w in mix:
        if k == kind:
            break
        at += w
    with rolls(1, at + 1, *extra):
        return portdeck.draw(st, here, portdeck.DAY_IN)


class TheMix(unittest.TestCase):
    def test_the_three_mixes(self):
        self.assertEqual(portdeck.mix_of({'Danger': 0, 'Law': 4}), 'safe')
        self.assertEqual(portdeck.mix_of({'Danger': 2, 'Law': 3}), 'middling')
        self.assertEqual(portdeck.mix_of({'Danger': 4, 'Law': 5}), 'rough')
        self.assertEqual(portdeck.mix_of({'Danger': 0, 'Law': 2}), 'rough')
        for m in portdeck.MIX.values():
            self.assertEqual(sum(m.values()), 12)

    def test_the_wait_says_its_odds(self):
        st = fresh()
        self.assertTrue(any('1 in 4' in t for t, c in game.options(st) if c == 'wait:1'))

    def test_no_repeat_until_all_seen(self):
        st = fresh()
        here = sector.here(st)
        mix = portdeck.MIX[portdeck.mix_of(here)]
        got = []
        for _ in range(len(mix)):
            with rolls(1, 1):
                portdeck.draw(st, here, 4)
            got.append(st['PortSeen'][-1])
            st.pop('PortCard', None)
            st['Screen'] = 'port'
        self.assertEqual(sorted(got), sorted(mix))


class Cards(unittest.TestCase):
    def setUp(self):
        self.st = fresh()
        sector.here(self.st)['Danger'] = 4          # rough: the pickpocket and the press gang are in the mix

    def test_pickpocket_let_go_costs_five_percent(self):
        st = self.st
        st['Marks'] = 20000
        self.assertEqual(card(st, 'pickpocket'), 'pickpocket')
        self.assertEqual(st['Screen'], 'portcard')
        game.command(st, 'pc:no')
        self.assertEqual(st['Marks'], 19000)
        self.assertEqual(st['Screen'], 'port')

    def test_pickpocket_caught(self):
        st = self.st
        st['Marks'] = 20000
        card(st, 'pickpocket')
        with rolls(20):
            game.command(st, 'pc:catch')
        self.assertEqual(st['Marks'], 20000)

    def test_press_gang_pay_or_lose_a_hand(self):
        st = self.st
        n = len(st['Ship']['Crew'])
        card(st, 'press', 1)
        mk = st['Marks']
        game.command(st, 'pc:pay')
        self.assertEqual((st['Marks'], len(st['Ship']['Crew'])), (mk - 500, n))
        st['PortSeen'] = []
        card(st, 'press', 1)
        game.command(st, 'pc:no')
        self.assertEqual(len(st['Ship']['Crew']), n - 1)

    def test_a_card_that_cannot_be_played_here_draws_nothing(self):
        st = self.st
        st['Gigs'] = [{'Key': 'a'}, {'Key': 'b'}, {'Key': 'c'}]           # three jobs held: the stranger has nothing for her
        self.assertFalse(portdeck._ready(st, 'stranger'))
        st['Booked'] = 99                                                  # no cabin free: no fare
        self.assertFalse(portdeck._ready(st, 'fare'))
        st['Marks'] = 0                                                    # no money: no deal
        self.assertFalse(portdeck._ready(st, 'deal'))
        self.assertEqual(st['Screen'], 'port')


def deal(st, kind, *extra, **fixed):
    """Put a G12 card on the table with what it rolls when dealt."""
    here = sector.here(st)
    with rolls(*extra):
        st['PortCard'] = {'Id': kind, 'Purse': 0}
        st['PortCard'].update(portdeck._deal(st, here, kind))
    st['PortCard'].update(fixed)
    st['PortBack'], st['Screen'] = 'port', 'portcard'
    return st['PortCard']


def cmds(st):
    return [c for _, c in game.options(st)]


class G12(unittest.TestCase):
    """Gandor RULING G12 (12-07 16:15): numbers for the five cards."""
    def setUp(self):
        self.st = fresh()
        self.st['Haggle'], self.st['HaggleWay'] = {}, {}
        self.here = sector.here(self.st)
        self.st['Marks'] = 20000

    def test_a_deal_is_the_ports_export_thirty_under(self):
        st, here = self.st, self.here
        g = portdeck.export(here)
        self.assertEqual(g, min([x for x in trade.GOODS if trade.sells(here, x)], key=lambda x: sector.pattern(here['Pattern'])['Sells'][x]))
        board = trade.buy_price(st, here, g)
        c = deal(st, 'deal', 2, 2, 3)                              # two lots, both honest
        self.assertEqual((c['Good'], c['Lots'], c['Short'], c['Price']), (g, 2, [False, False], board * 70 // 100))
        held = st['Ship']['Cargo'].get(g, 0)
        game.command(st, 'pc:buy')
        self.assertEqual((st['Marks'], st['Ship']['Cargo'][g]), (20000 - 2 * c['Price'], held + 2))
        self.assertEqual(st['Screen'], 'port')

    def test_a_short_lot_is_worth_half_the_board(self):
        st, here = self.st, self.here
        g = portdeck.export(here)
        board = trade.buy_price(st, here, g)
        c = deal(st, 'deal', 1, 1)                                 # one lot, and it is short (1 in 4)
        self.assertEqual(c['Short'], [True])
        held = st['Ship']['Cargo'].get(g, 0)
        game.command(st, 'pc:buy')
        self.assertEqual(st['Ship']['Cargo'].get(g, 0), held)
        self.assertEqual(st['Marks'], 20000 - c['Price'] + board * 50 // 100)

    def test_reading_a_deal_tells_her_and_keeps_the_card(self):
        st = self.st
        deal(st, 'deal', 1, 1)
        self.assertIn('pc:read', cmds(st))
        with rolls(20):
            game.command(st, 'pc:read')
        self.assertEqual(st['Screen'], 'portcard')
        self.assertTrue(st['PortCard']['Known'])
        self.assertNotIn('pc:read', cmds(st))
        self.assertTrue(any('the lot is short' in l for l in game.body(st)))
        self.assertNotIn('pc:buy', cmds(st))                       # she knows: there is nothing honest to buy
        game.command(st, 'pc:no')
        self.assertEqual(st['Marks'], 20000)

    def test_buying_knowing_takes_only_the_honest_lots(self):
        st, here = self.st, self.here
        g = portdeck.export(here)
        c = deal(st, 'deal', 2, 1, 3)                              # two lots: the first short, the second honest
        self.assertEqual(c['Short'], [True, False])
        with rolls(20):
            game.command(st, 'pc:read')
        self.assertTrue(any('Buy the honest lot.' in t for t, _ in game.options(st)))
        held = st['Ship']['Cargo'].get(g, 0)
        game.command(st, 'pc:buy')
        self.assertEqual((st['Marks'], st['Ship']['Cargo'][g]), (20000 - c['Price'], held + 1))

    def test_a_strangers_job_is_off_the_board_and_a_quarter_over(self):
        from starfall import jobs
        st, here = self.st, self.here
        st['Gigs'] = []
        c = deal(st, 'stranger')
        j = c['Job']
        self.assertNotIn(j['Key'], [x['Key'] for x in jobs.board(st, here)])
        plain = next(jobs._make(st, here, st['Day'], k) for k in range(40, 60) if (jobs._make(st, here, st['Day'], k) or {}).get('Key') == j['Key'])
        self.assertEqual(j['Pay'], plain['Pay'] * 125 // 100 // 50 * 50)
        game.command(st, 'pc:take')
        self.assertEqual([x['Key'] for x in st['Gigs']], [j['Key']])
        st2 = fresh()
        st2['Gigs'] = []
        deal(st2, 'stranger')
        game.command(st2, 'pc:no')
        self.assertEqual(st2['Gigs'], [])

    def test_a_brawl_three_ways(self):
        st, here = self.st, self.here
        fac = here['Faction']
        rep = st['Rep'].get(fac, 0)
        deal(st, 'brawl', 1)
        with rolls(20):
            game.command(st, 'pc:fight')                           # Melee 12, passed: +1 standing with the port's flag
        self.assertEqual((st['Rep'].get(fac, 0), st['Marks']), (rep + 1, 20000))
        c = deal(st, 'brawl', 1)
        hand = next(x for x in st['Ship']['Crew'] if x['Name'] == c['Who'])
        level = hand.get('Level', 0)
        with rolls(1):
            game.command(st, 'pc:fight')                           # a miss: 200 and a hand hurt 3 days
        self.assertEqual((st['Marks'], hand['Level']), (19800, level - 1))
        st['Day'] += 2
        trade.tick(st, 2)
        self.assertEqual(hand['Level'], level - 1)
        st['Day'] += 1
        trade.tick(st, 1)
        self.assertEqual(hand['Level'], level)                     # whole again on the third day
        deal(st, 'brawl', 1)
        game.command(st, 'pc:pay')
        self.assertEqual(st['Marks'], 19600)

    def test_leaving_a_brawl_before_it_starts(self):
        st = self.st
        deal(st, 'brawl', 1)
        with rolls(20):
            game.command(st, 'pc:leave')                           # Streetwise 8: out, no cost
        self.assertEqual((st['Screen'], st['Marks']), ('port', 20000))
        deal(st, 'brawl', 1)
        with rolls(1):
            game.command(st, 'pc:leave')                           # a miss: it starts
        self.assertEqual(st['Screen'], 'portcard')
        self.assertNotIn('pc:leave', cmds(st))

    def test_customs_on_a_clean_hold(self):
        st, here = self.st, self.here
        st['Ship']['Cargo'] = {}
        st['Ship']['Spec'] = []
        deal(st, 'customs')
        with rolls(20):
            game.command(st, 'pc:open')                            # Admin 8: papers in order
        self.assertEqual(st['PapersInOrder'], here['Id'])
        g = next(x for x in trade.GOODS if trade.sells(here, x))
        with rolls(10):
            trade.haggle(st, here, g)
        self.assertTrue(any('+1 papers in order' in l for l in st['Out']), st['Out'])
        self.assertNotIn('PapersInOrder', st)                      # the next haggle here, once
        deal(st, 'customs')
        with rolls(1):
            game.command(st, 'pc:open')                            # a miss: half a day and 100
        self.assertEqual(st['Marks'], 19900)

    def test_customs_with_something_aboard_is_the_landing_check(self):
        st, here = self.st, self.here
        here['Law'] = 5
        st['Ship']['Cargo'] = {'munitions': 2}                     # a grey good at Law 4+: seized outright (Gandor 16:54)
        deal(st, 'customs')
        self.assertTrue(portdeck._dirty(st, here))
        game.command(st, 'pc:open')
        self.assertNotIn('munitions', st['Ship']['Cargo'])
        self.assertTrue(any(l.startswith('CUSTOMS at') for l in st['Out']))

    def test_a_fare_is_the_cabin_fare_and_a_half(self):
        st = self.st
        st['Ship']['Cabins'] += 3
        c = deal(st, 'fare', 1)
        self.assertEqual(c['Pay'], 1800)
        self.assertIn(c['To'], portdeck.fare_ports(st))
        with rolls(1):
            game.command(st, 'pc:more')                            # a miss on Persuade loses nothing
        self.assertEqual((st['PortCard']['Pay'], st['Screen']), (1800, 'portcard'))
        self.assertNotIn('pc:more', cmds(st))
        c = deal(st, 'fare', 1)
        with rolls(20):
            game.command(st, 'pc:more')
        self.assertEqual(st['PortCard']['Pay'], 2400)
        game.command(st, 'pc:take')
        self.assertEqual(st['PortFare'], {'From': st['At'], 'To': c['To'], 'Pay': 2400, 'By': st['Day'] + 2})

    def test_the_fare_boards_only_for_their_port_in_time(self):
        st = self.st
        origin = sector.here(st)
        to, other = portdeck.fare_ports(st)[:2]
        st['PortFare'] = {'From': origin['Id'], 'To': to, 'Pay': 1800, 'By': st['Day'] + 2}
        self.assertEqual(portdeck.fare_aboard(dict(st), origin, to, 2)[0], 1800)
        self.assertEqual(portdeck.fare_aboard(dict(st), origin, other, 2)[0], 0)         # the wrong port
        self.assertEqual(portdeck.fare_aboard(dict(st), origin, to, 0)[0], 0)            # no cabin
        late = dict(st, Day=st['Day'] + 3)
        pay, sorry = portdeck.fare_aboard(late, origin, to, 2)
        self.assertEqual(pay, 0)
        self.assertIn('gave up waiting', sorry)

    def test_she_is_paid_when_she_sets_them_down(self):
        st = self.st
        st['Ship']['Cabins'] += 3
        st['Booked'] = 0
        to = portdeck.fare_ports(st)[0]
        st['PortFare'] = {'From': st['At'], 'To': to, 'Pay': 2400, 'By': st['Day'] + 2}
        game.command(st, 'sub:chart')
        game.command(st, 'go:%s' % to)
        self.assertNotIn('PortFare', st)
        self.assertGreaterEqual(st['Fares'], 2400)
        self.assertTrue(any('in the cabin' in l for l in st['Out']), st['Out'])

    def test_every_card_is_built_and_every_button_that_rolls_shows_odds(self):
        st = self.st
        st['Gigs'] = []
        st['Ship']['Cabins'] += 3
        self.assertEqual(sorted(portdeck.BUILT), sorted(set(k for m in portdeck.MIX.values() for k in m)))
        for kind in ('deal', 'stranger', 'brawl', 'customs', 'fare'):
            deal(st, kind, 1, 2)
            for t, c in game.options(st):
                self.assertTrue(c.startswith('pc:'), (kind, c))
                if any(w in t for w in ('Broker', 'Streetwise', 'Melee', 'Admin', 'Persuade')):
                    self.assertRegex(t, r'\d+%', (kind, t))
            self.assertTrue(game.body(st))
            game.command(st, game.options(st)[-1][1])
            if st['Screen'] == 'portcard':
                game.command(st, game.options(st)[0][1])
            self.assertEqual(st['Screen'], 'port', kind)


class TheRuleCard(unittest.TestCase):
    def test_the_card_has_the_games_numbers(self):
        from starfall import rulecards
        t = ' '.join(rulecards.describe('pc:catch')[2])
        for want in ('1 in %d' % portdeck.LAND_IN, '1 in %d' % portdeck.DAY_IN, '%d%%' % portdeck.PURSE_PCT,
                     'Streetwise %d' % portdeck.SPOT_DC, 'law %d+' % portdeck.WATCH_LAW, '%d' % portdeck.PRESS_PAY,
                     'Leadership %d' % portdeck.PRESS_DC, 'Persuade %d' % portdeck.TALK_DC,
                     '%d%% under' % portdeck.DEAL_UNDER, 'Broker %d' % portdeck.DEAL_READ_DC, 'lot in %d is short' % portdeck.DEAL_SHORT_IN,
                     '%d%% over' % portdeck.JOB_MORE, 'Melee %d' % portdeck.BRAWL_DC, '{:,}'.format(portdeck.FARE_MORE),
                     'Admin %d' % portdeck.CUSTOMS_DC, 'within %d days' % portdeck.FARE_DAYS, '%d days' % portdeck.BRAWL_HURT_DAYS):
            self.assertIn(want, t)


class Words(unittest.TestCase):
    """Shakespeare's hand play of SF-58 (12-07 17:17), BADs 1, 2 and 5."""
    def setUp(self):
        self.st = fresh()
        self.here = sector.here(self.st)

    def test_the_pickpocket_button_does_not_give_the_kid_away(self):
        deal(self.st, 'pickpocket')
        self.assertFalse([t for t, _ in game.options(self.st) if 'kid' in t])

    def test_the_friends_tip_says_both_prices_and_is_true(self):
        st, here = self.st, self.here
        t = portdeck.tip(st)
        self.assertNotIn('cheap', t)
        if 'paying' in t:
            good = t.split('.')[0]
            gid = next(g for g in trade.GOODS if trade.name(g) == good)
            port = next(sector.get(st, i) for i in here['Links'] if sector.get(st, i)['Name'] in t)
            self.assertIn('{:,}'.format(trade.buy_price({}, here, gid)), t)
            self.assertIn('{:,}'.format(trade.sell_price({}, port, gid)), t)
            self.assertGreater(trade.sell_price({}, port, gid), trade.buy_price({}, here, gid))

    def test_the_rivals_captain_speaks_their_own_line(self):
        from starfall import rivals
        st = self.st
        r = st['Rivals'][0]
        deal(st, 'rival', Rival=r['Id'])
        body = game.body(st)
        d = rivals.info(r)
        self.assertIn('%s> "%s"' % (d['Captain'], d['Words']['Bar']), body)          # Shakespeare 18:09: the bar line, not the ship-to-ship hail
        self.assertNotIn(rivals.hail(r), body)
        self.assertNotIn('%s> "Captain."' % d['Captain'], body)

    def test_every_rival_has_the_three_bar_lines(self):
        from starfall import rivals
        for r in self.st['Rivals']:
            w = rivals.info(r)['Words']
            for k in ('Bar', 'BarWarm', 'BarCold'):
                self.assertTrue(w.get(k) and '!' not in w[k] and w[k].isascii(), (r['Id'], k))

    def test_the_talk_ends_in_their_voice_warm_or_cold(self):
        from starfall import rivals
        for roll, key, moved in ((20, 'BarWarm', 1), (1, 'BarCold', 0)):
            st = fresh()
            r = st['Rivals'][0]
            d, was = rivals.info(r), r['Attitude']
            deal(st, 'rival', Rival=r['Id'])
            with rolls(roll):
                game.command(st, 'pc:talk')
            self.assertIn('%s> "%s"' % (d['Captain'], d['Words'][key]), '\n'.join(st['Out']))
            self.assertEqual(r['Attitude'] - was, moved)

    def test_a_rival_with_no_bar_line_still_hails(self):
        from starfall import rivals
        st = self.st
        r = st['Rivals'][0]
        w = rivals.info(r)['Words']
        bar = w.pop('Bar')
        try:
            deal(st, 'rival', Rival=r['Id'])
            self.assertIn('%s> "%s"' % (rivals.info(r)['Captain'], rivals.hail(r)), game.body(st))
        finally:
            w['Bar'] = bar
