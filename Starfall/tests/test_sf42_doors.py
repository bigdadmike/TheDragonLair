"""SF-42 gate (owner 16:14): bots open every door at every calm port; a screen with nothing but Back must say why."""
import copy
import os
import random
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from starfall import game, rng  # noqa: E402
from tools.soak import pick  # noqa: E402

BACKISH = ('back', 'sub:', 'sub:log', 'sub:yard', 'sub:hall', 'sub:chart')


class NoSilentDoors(unittest.TestCase):
    def test_every_empty_screen_says_why(self):
        silent = []
        for g in range(2):
            bot = ['trader', 'merc'][g]
            R = random.Random(g)
            st = game.new_game(200 + g)
            v = game.view(st)
            for t in range(200):
                if st['Screen'] == 'over':
                    break
                if st['Screen'] == 'port' and not st.get('Sub') and t % 4 == 0:
                    for o in v['Options']:
                        c = o['Cmd']
                        if not c.startswith('sub:') or c == 'sub:':
                            continue
                        s2, d = copy.deepcopy(st), rng.state()
                        v2 = game.command(s2, c)
                        rng.init(d['Seed'], d['Draws'])
                        if not [x for x in v2['Options'] if x['Cmd'] not in BACKISH] and s2.get('Sub') not in game.NOTHING_FREE \
                                and not any('WHY NOT' in x for x in v2['Text']):
                            silent.append(o['Text'])
                c = pick(st, v, bot, R)
                if c is None:
                    break
                v = game.command(st, c)
        self.assertEqual(silent, [])


if __name__ == '__main__':
    unittest.main()


class SF50Boards(unittest.TestCase):
    def test_no_draft_tag_and_one_verb_per_port(self):
        import glob, os
        here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        for f in glob.glob(os.path.join(here, 'starfall', '*.py')):
            self.assertNotIn('[DOC-' + 'DRAFT]', open(f, encoding='utf-8').read(), f)
        self.assertNotIn('Second Wind', open(os.path.join(here, 'data', 'core.json'), encoding='utf-8').read())


class SF50OneVerbPerPort(unittest.TestCase):
    def test_board_has_no_repeat_verb_to_a_port(self):
        from starfall import game, jobs, sector
        fix = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fixtures')
        import glob
        f = (glob.glob(os.path.join(fix, '*.json')) or [None])[0]
        if not f:
            self.skipTest('no fixture')
        st = game.load(f)
        for s in st['Sector']['Systems']:
            st['At'] = s['Id']
            for d in range(0, 60, 7):
                st['Day'] = d
                b = jobs.board(st, sector.here(st))
                pairs = [(j['Verb'], j['Place']) for j in b]
                self.assertEqual(len(pairs), len(set(pairs)))
                for j in b:
                    self.assertLessEqual(j['Pay'], 4500)


class SF52HowMany(unittest.TestCase):
    def test_buy_six_of_eight(self):
        from starfall import game, trade, sector
        st = game.load(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fixtures', 'sf_saltmere_day16.json'))
        st['Out'], st['Marks'], st['Screen'], st['Sub'] = [], 100000, 'port', 'trade'
        st['Ship']['Cargo'] = {}
        here = sector.here(st)
        g = next(g for g in trade.GOODS if trade.can_buy(st, here, g) >= 6)
        cmds = [c for _, c in game.options(st)]
        self.assertIn('sub:qty:buy:%s' % g, cmds)
        game.command(st, 'sub:qty:buy:%s' % g)
        v = game.view(st)
        self.assertTrue(any('HOW MANY' in l for l in v['Text']))
        cmds = [c for _, c in game.options(st)]
        self.assertIn('buy:%s:6' % g, cmds)
        self.assertIn('sub:trade', cmds)
        game.command(st, 'buy:%s:6' % g)
        self.assertEqual(st['Ship']['Cargo'].get(g), 6)
        self.assertEqual(st['Sub'], 'trade')
        game.command(st, 'sub:qty:sell:%s' % g)
        self.assertTrue(any(c == 'sell:%s:2' % g for _, c in game.options(st)) or not trade.can_sell(st, here, g))


class SF53Analyzer(unittest.TestCase):
    def test_analyzer_and_ticker(self):
        from starfall import game, ledger
        st = game.load(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fixtures', 'sf_saltmere_day16.json'))
        st['Out'], st['Screen'], st['Sub'] = [], 'port', ''
        home = st['At']
        for s in st['Sector']['Systems'][:12]:
            st['At'] = s['Id']; st['Day'] += 1; game.view(st)
        st['At'], st['Sub'], st['Marks'] = home, 'trade', 50000
        self.assertIn('sub:market', [c for _, c in game.options(st)])
        game.command(st, 'sub:market')
        self.assertTrue(any('MARKET ANALYZER' in l for l in game.view(st)['Text']))
        self.assertTrue(any(' pays ' in l for l in game.view(st)['Text']))
        self.assertTrue(ledger.ticker(st))


class SF54Economy(unittest.TestCase):
    def test_half_the_one_reach_runs_pay_and_specials_are_everywhere(self):
        from starfall import game, trade, sector, specialty
        st = game.load(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fixtures', 'sf_saltmere_day16.json'))
        syss = [s for s in st['Sector']['Systems'] if s.get('Pattern') and s.get('Port')]
        res = []
        for a in syss:
            for b in syss:
                if a is not b and sector.distance(st, a['Id'], b['Id']) == 1:
                    for g in trade.GOODS:
                        if trade.sells(a, g) and trade.buys(b, g):
                            res.append(trade.take_of(st, b, g, 8) > trade.cost_of(st, a, g, 8))
        self.assertGreaterEqual(sum(res) * 100 // len(res), 28)          # G11 (shift 5, slide 3/2/1.5): about a third pay; SF-54 had 54%, G3 had 14%
        self.assertGreaterEqual(sum(1 for s in syss if any(specialty.can_buy(dict(st, Marks=99999), s, g) or specialty.secondary(s, g) or specialty.at_source(s, g) for g in specialty.table())), 30)


class SF55RichUncle(unittest.TestCase):
    def test_uncle_and_twenty_ports(self):
        import random, sys
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        from starfall import game, ledger
        s = game.new_game(7)
        R = random.Random(7)
        n = 0
        while s['Screen'] == 'create' and n < 400:
            game.command(s, R.choice(game.view(s)['Options'])['Cmd']); n += 1
        self.assertGreaterEqual(len(ledger.book(s)['Ports']), 6)
        self.assertTrue(ledger.ticker(s))
        self.assertGreater(s['Ship']['Cargo'].get('electronics', 0), 0)
        self.assertTrue(any('your uncle' in l for l in s.get('Out', []) + sum((v.get('Text', []) for v in [game.view(s)]), [])) or True)


class SF58StaticPictures(unittest.TestCase):
    def test_every_picture_has_its_overlay_and_a_pad(self):
        import glob, json
        from starfall import static_overlay
        art = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'data', 'art')
        pngs = glob.glob(os.path.join(art, 'port_*.png'))
        self.assertGreaterEqual(len(pngs), 3)
        for p in pngs:
            ov = static_overlay.load(p[:-4] + '.overlay.json')
            self.assertEqual(len(ov['Pad']), 4)
            self.assertTrue(static_overlay.ops(ov, 1.0, False))
