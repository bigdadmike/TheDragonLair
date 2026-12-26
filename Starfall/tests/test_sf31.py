"""SF-31 (Doc): the Captain's Ledger - pairs traded, marks a day, prices seen, best pairs from what you saw."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from starfall import game, ledger, sector, trade  # noqa: E402

FIX = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fixtures', 'sf_saltmere_day16.json')


def fresh():
    st = game.load(FIX)
    st['Out'] = []
    st['Marks'] = 500000
    return st


class TheLedger(unittest.TestCase):
    def test_a_pair_is_written_with_its_marks_a_day(self):
        st = fresh()
        a = sector.here(st)
        gid = next(g for g in trade.GOODS if trade.sells(a, g))
        b = next(s for s in st['Sector']['Systems'] if s['Pattern'] and s['Id'] != a['Id'] and trade.buys(s, gid))
        trade.buy(st, a, gid, 2)
        st['Day'] += 7
        trade.sell(st, b, gid, 2)
        key = '%s>%s:%s' % (a['Id'], b['Id'], gid)
        p = st['Ledger']['Pairs'][key]
        self.assertEqual((p['Trips'], p['Lots'], p['Days']), (1, 2, 7))
        self.assertEqual(ledger.per_day(p), p['Gain'] // 7)
        text = '\n'.join(ledger.lines(st))
        self.assertIn('%s to %s' % (a['Name'], b['Name']), text)

    def test_selling_where_you_bought_is_not_a_pair(self):
        st = fresh()
        a = sector.here(st)
        gid = next(g for g in trade.GOODS if trade.sells(a, g) and trade.buys(a, g))
        trade.buy(st, a, gid, 1)
        trade.sell(st, a, gid, 1)
        self.assertFalse(st['Ledger']['Pairs'])

    def test_prices_seen_give_the_best_pairs(self):
        st = fresh()
        ports = [s for s in st['Sector']['Systems'] if s['Pattern']][:12]
        for s in ports:
            ledger.note_port(st, s)
        best = ledger.best_seen(st)
        self.assertTrue(best)
        margin, a, b, gid, day = best[0]
        self.assertEqual(margin, st['Ledger']['Ports'][b]['Goods'][gid][1] - st['Ledger']['Ports'][a]['Goods'][gid][0])
        self.assertEqual(margin, max(m for m, *_ in best))

    def test_the_exchange_view_notes_the_port_and_the_ledger_opens(self):
        st = fresh()
        game.command(st, 'sub:trade')
        self.assertIn(st['At'], st['Ledger']['Ports'])
        game.command(st, 'sub:')
        self.assertIn('sub:ledger', [o['Cmd'] for o in game.view(st)['Options']])
        game.command(st, 'sub:ledger')
        self.assertIn("THE CAPTAIN'S LEDGER", '\n'.join(game.view(st)['Text']))


if __name__ == '__main__':
    unittest.main()
