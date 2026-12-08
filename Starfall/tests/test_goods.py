"""NetRunner (2026-12-02): Gandor GM-DESIGN s18 (owner 15:47 "i want more cargo also like tradewars"). Eight bulk goods
from the 18.1 table; every exchange lists every good (18.0); electronics only at a Tech 4+ hub, and a thief at Scuttle;
chemicals' papers (+2 at Law 4+); munitions, the grey good (customs DC 14 at Law 4+, seized on a fail, no buyer there).
An older save's ports get the new goods without a die rolled."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from starfall import core, game, rng, sector, trade, travel  # noqa: E402

FIX = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fixtures', 'sf_saltmere_day16.json')


def table():
    st = game.load(FIX)
    st['Out'] = []
    return st, {s['Name']: s for s in st['Sector']['Systems']}


class TheTable(unittest.TestCase):
    def test_eight_bulk_goods_with_gandors_numbers(self):
        want = {'ore': (1800, 0.08), 'provisions': (2400, 0.10), 'machinery': (4200, 0.06), 'textiles': (2600, 0.06),
                'chemicals': (3400, 0.08), 'electronics': (6500, 0.10), 'water': (1000, 0.05), 'munitions': (5000, 0.12)}
        self.assertEqual(set(trade.GOODS), set(want))
        self.assertEqual(trade.GOODS[:3], ('ore', 'provisions', 'machinery'), 'the backbone three stay first')
        for gid, (base, swing) in want.items():
            self.assertEqual((trade.good(gid)['Base'], trade.good(gid)['DailySwing']), (base, swing), gid)

    def test_who_makes_and_who_wants(self):
        P = {p['Id']: p for p in core.by_file('trade.json')['PortPatterns']}
        made = {('textiles', 'farm'): -25, ('chemicals', 'mine'): -20, ('chemicals', 'foundry'): -10, ('electronics', 'hub'): -10,
                ('water', 'depot'): -30, ('munitions', 'foundry'): -15}
        for (g, p), pct in made.items():
            self.assertEqual(P[p]['Sells'][g], pct - 6, (g, p))     # G11 amended: sells 6 cheaper
        wanted = {('textiles', 'hub'): 20, ('textiles', 'mine'): 15, ('textiles', 'haven'): 15, ('textiles', 'foundry'): 5,
                  ('textiles', 'yard'): 5, ('chemicals', 'farm'): 20, ('chemicals', 'yard'): 15, ('electronics', 'haven'): 25,
                  ('electronics', 'mine'): 20, ('electronics', 'yard'): 15, ('electronics', 'farm'): 10, ('water', 'mine'): 25,
                  ('water', 'haven'): 20, ('water', 'farm'): 10, ('water', 'foundry'): 10, ('munitions', 'haven'): 30,
                  ('munitions', 'yard'): 10}
        for (g, p), pct in wanted.items():
            self.assertEqual(P[p]['Buys'][g], pct + 6, (g, p))     # G11 amended: buys 6 dearer
        for p in ('depot', 'market'):
            self.assertIsNone(P[p]['Sells']['munitions'], 'no depot or market deals in munitions')
        self.assertEqual((P['depot']['Sells']['water'], P['depot']['Buys']['water']), (-36, None))   # G11 amended
        self.assertEqual((P['market']['Sells']['textiles'], P['market']['Buys']['textiles']), (9, 16))   # G11 amended

    def test_the_backbone_three_are_as_they_were(self):
        P = {p['Id']: p for p in core.by_file('trade.json')['PortPatterns']}
        self.assertEqual((P['mine']['Sells']['ore'], P['foundry']['Buys']['ore'], P['foundry']['Sells']['machinery']), (-36, 31, -31))   # G11 amended: +/-6


class Rules(unittest.TestCase):
    def test_electronics_only_at_a_tech_4_hub(self):
        st, n = table()
        self.assertEqual((sector.tech(n['Anchorhold']['Id']), sector.tech(n['Causeway']['Id'])), (4, 3))
        self.assertTrue(trade.sells(n['Anchorhold'], 'electronics'))
        self.assertFalse(trade.sells(n['Causeway'], 'electronics'))
        self.assertTrue(trade.buys(n['Causeway'], 'electronics'), 'a hub still buys them at 0')
        self.assertTrue(trade.sells(n['Causeway'], 'ore'))

    def test_no_buyer_for_munitions_at_law_4(self):
        st, n = table()
        yard = n['Brace']
        self.assertTrue(trade.buys(yard, 'munitions'), 'a Law 3 yard buys them: grey, not barred')
        yard['Law'] = 4
        self.assertFalse(trade.buys(yard, 'munitions'))
        self.assertTrue(trade.buys(yard, 'ore'))

    def test_a_tick_refills_only_what_a_port_deals_in(self):
        st, n = table()
        cw = n['Causeway']
        cw['Port']['electronics']['Stock'] = 0
        trade.tick(st, 5)
        self.assertEqual(cw['Port']['electronics']['Stock'], 0)


class OldSaves(unittest.TestCase):
    def test_a_save_from_before_gets_the_new_goods_without_dice(self):
        import json
        with open(FIX, encoding='utf-8') as h:
            raw = json.load(h)
        self.assertNotIn('textiles', next(s for s in raw['Sector']['Systems'] if s['Name'] == 'Saltmere')['Port'])
        st, n = table()
        self.assertEqual(rng.state()['Draws'], raw['Draws'], 'no die rolled on load')
        p = n['Saltmere']['Port']['textiles']
        self.assertEqual((p['Stock'], p['Room'], p['Move']), (p['Cap'] // 2, p['Cap'] // 2, 0))
        self.assertEqual(n['Kettle']['Port']['electronics']['Stock'], 0, 'a farm makes none')
        for s in st['Sector']['Systems']:
            if s['Pattern']:
                self.assertEqual(set(s['Port']), set(trade.GOODS), s['Name'])

    def test_a_new_game_has_every_good_at_every_port(self):
        rng.init(5)
        for tail in (None, 77):
            for s in sector.generate(tail)['Systems']:
                if s['Pattern']:
                    self.assertEqual(set(s['Port']), set(trade.GOODS), s['Name'])
                    self.assertEqual(s['Port']['electronics']['Stock'] > 0, trade.sells(s, 'electronics'), s['Name'])


class TheBoard(unittest.TestCase):
    def test_every_good_on_the_board_and_where_the_missing_ones_are(self):
        st, n = table()
        st['Sub'] = 'trade'
        body = game.body(st)
        for gid in trade.GOODS:
            self.assertTrue(any(l.startswith(trade.name(gid) + ':') for l in body), gid)
        self.assertIn('Munitions: not here: sold at Slag, 4 spans.', body)
        self.assertIn('SPECIALTY GOODS not sold here:', body)
        self.assertIn('  Live cargo: not here: sold at Kettle, 1 span.', body)
        self.assertFalse(any(l.startswith('  Medicine: not here') for l in body))   # Doc 12-08: Saltmere's market has it as a lot
        self.assertTrue(any(l.startswith('  Medicine: 6,') for l in body))

    def test_a_specialty_sold_here_is_not_in_the_not_here_list(self):
        st, n = table()
        st['At'] = n['Kettle']['Id']
        lines = trade.specialty_not_here(st, n['Kettle'])
        self.assertFalse(any(l.startswith('  Live cargo:') for l in lines))
        self.assertTrue(any(l.startswith('  Medicine:') for l in lines))

    def test_the_nearest_seller_by_spans(self):
        st, n = table()
        far = trade.spans_from_here(st)
        self.assertEqual(far[st['At']], 0)
        self.assertEqual(far[n['Kettle']['Id']], 1)
        self.assertEqual(trade.nearest(st, lambda s: s['Name'] == 'Pale', far), 'Pale, 2 spans')
        self.assertEqual(trade.nearest(st, lambda s: False, far), '')


class Landing(unittest.TestCase):
    def land_at(self, name, cargo, roll):
        st, n = table()
        here = n[name]
        st['At'] = here['Id']
        st['Ship']['Cargo'] = dict(cargo)
        real_r = rng.randint
        rng.randint = lambda a, b: roll
        try:
            trade.on_land(st, here)
        finally:
            rng.randint = real_r
        return st, here

    def test_a_thief_at_scuttle_takes_a_lot_of_electronics(self):
        st, here = self.land_at('Scuttle', {'electronics': 3}, 1)
        self.assertEqual(st['Ship']['Cargo']['electronics'], 2)
        self.assertIn('At Scuttle a lot of electronics walks off the pad while you are signing the berth papers.', st['Out'])
        st, here = self.land_at('Scuttle', {'electronics': 3}, 2)
        self.assertEqual(st['Ship']['Cargo']['electronics'], 3, 'five in six it stays')
        st, here = self.land_at('Scuttle', {'electronics': 1}, 1)
        self.assertNotIn('electronics', st['Ship']['Cargo'], 'the last lot gone leaves no empty line in the hold')
        st, here = self.land_at('Blacktide', {'electronics': 3}, 1)
        self.assertEqual(st['Ship']['Cargo']['electronics'], 3, 'only at Scuttle')

    def test_no_die_without_the_goods(self):
        st, n = table()
        here = n['Scuttle']
        st['At'], st['Ship']['Cargo'] = here['Id'], {'ore': 2}
        rng.init(3)
        trade.on_land(st, here)
        self.assertEqual(rng.state()['Draws'], 0)

    def test_munitions_at_law_4_are_seized_without_a_roll(self):
        st, here = self.land_at('Anchorhold', {'munitions': 4, 'ore': 1}, 20)
        self.assertNotIn('munitions', st['Ship']['Cargo'])
        self.assertEqual(st['Ship']['Cargo']['ore'], 1)
        self.assertTrue(any(l.startswith('CUSTOMS at Anchorhold: 4 lots of munitions seized.') for l in st['Out']), st['Out'])
        self.assertFalse(any('[ROLL]' in l for l in st['Out']), 'Gandor 16:54: seized at 4+, no roll')

    def test_munitions_at_law_3_meet_customs_dc_14(self):
        st, here = self.land_at('Saltmere', {'munitions': 4}, 1)
        self.assertNotIn('munitions', st['Ship']['Cargo'])
        st, here = self.land_at('Saltmere', {'munitions': 4}, 20)
        self.assertEqual(st['Ship']['Cargo']['munitions'], 4)
        self.assertIn('Customs at Saltmere look at the munitions and look away.', st['Out'])

    def test_munitions_are_legal_below_law_3(self):
        st, here = self.land_at('Kettle', {'munitions': 4}, 1)
        self.assertEqual(st['Ship']['Cargo']['munitions'], 4)
        self.assertFalse(any('CUSTOMS' in l for l in st['Out']))

    def test_the_chart_button_says_it_first(self):
        st, n = table()
        st['Ship']['Cargo'] = {'munitions': 2, 'electronics': 1}
        self.assertEqual(trade.warn(st, n['Anchorhold']), 'the munitions will be seized: Law 4')
        self.assertTrue(trade.warn(st, n['Saltmere']).startswith('customs look at the munitions (DC '))
        self.assertEqual(trade.warn(st, n['Scuttle']), 'one lot of electronics in 6 walks off the dock')
        self.assertEqual(trade.warn(st, n['Kettle']), '')
        st['Ship']['Cargo'] = {'munitions': 2}
        st['Sub'] = 'chart'
        labels = [t for t, c in game.options(st) if c == 'go:' + n['Anchorhold']['Id']]
        self.assertTrue(labels and '(the munitions will be seized: Law 4)' in labels[0], labels)

    def test_chemicals_want_papers_at_law_4(self):
        st, n = table()
        st['Ship']['Cargo'] = {'chemicals': 1}
        self.assertEqual((trade.papers_dc(st, n['Anchorhold']), trade.papers_dc(st, n['Saltmere'])), (2, 0))
        st['Ship']['Cargo'] = {'ore': 1}
        self.assertEqual(trade.papers_dc(st, n['Anchorhold']), 0)

    def test_the_customs_boat_reads_the_papers(self):
        st, n = table()
        st['At'] = n['Anchorhold']['Id']
        st['Event'] = 'customs'
        st['Ship']['Cargo'] = {}
        plain = travel.event_options(st)[0][0]
        st['Ship']['Cargo'] = {'chemicals': 1}
        harder = travel.event_options(st)[0][0]
        pct = lambda t: int(t.split('Admin ')[1].split('%')[0])
        self.assertGreater(pct(plain), pct(harder))

    def test_the_papers_roll_itself_is_harder(self):
        st, n = table()
        st['At'] = n['Anchorhold']['Id']
        seen = []
        real = core.check
        core.check = lambda state, skill, dc, *a, **k: seen.append(dc) or True
        try:
            for cargo in ({}, {'chemicals': 1}):
                st['Event'], st['Ship']['Cargo'] = 'customs', dict(cargo)
                travel.event_act(st, 'ev:papers')
        finally:
            core.check = real
        self.assertEqual(seen[1] - seen[0], 2)


if __name__ == '__main__':
    unittest.main()
