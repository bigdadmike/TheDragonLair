"""SF-5: the glossary cards, the port pictures, the hold grid, the captain's look (pure parts; the window by tools.uisoak)."""
import os
import unittest

from starfall import form, glossary, scenes


class Glossary(unittest.TestCase):
    def test_every_kind_has_cards(self):
        kinds = {v[0] for v in glossary.entries().values()}
        self.assertEqual(kinds, {'world', 'flag', 'good', 'skill', 'career', 'homeworld', 'hull', 'rival', 'rule', 'quirk', 'gear'})

    def test_links_find_names_and_longest_wins(self):
        names = [n for _, _, n in glossary.links('Ore sells at Kettle, the Halden Free Worlds.')]
        self.assertIn('Kettle', names)
        self.assertIn('the Halden Free Worlds', names)
        self.assertNotIn('Halden', names)

    def test_every_card_has_words(self):
        for name, (kind, title, lines) in glossary.entries().items():
            self.assertTrue(title and any(lines), name)
            self.assertFalse(any('Src' in l or 'G3 v' in l for l in lines), 'no notes for us in a card: %s' % name)


class Pictures(unittest.TestCase):
    def test_same_world_same_picture_and_patterns_differ(self):
        a, _ = scenes.paint_rows('Kettle', 'farm', 'HA', 60, 20)
        self.assertEqual(a, scenes.paint_rows('Kettle', 'farm', 'HA', 60, 20)[0])
        self.assertNotEqual(a, scenes.paint_rows('Kettle', 'mine', 'HA', 60, 20)[0])
        for pat in ('mine', 'farm', 'foundry', 'depot', 'market', 'yard', 'haven', 'hub', None):
            rows, gy = scenes.paint_rows('X', pat, '-', 80, 30)
            self.assertEqual((len(rows), len(rows[0])), (30, 80), pat)

    def test_hold_lots(self):
        self.assertEqual(scenes.lots({'Cargo': {'ore': 2, 'data': 1}, 'Holds': 5}), ['data', 'ore', 'ore', None, None])
        self.assertEqual(len(scenes.lots({'Cargo': {'ore': 12}, 'Holds': 8})), 8)

    def test_every_good_has_an_icon(self):
        from starfall import core
        t = core.by_file('trade.json')
        for g in t['Bulk'] + t['Specialty']:
            self.assertIn(g['Id'], scenes.CARGO)


class Look(unittest.TestCase):
    def test_career_change_keeps_what_fits(self):
        pc = {'Name': 'Juno Vale', 'Career': 'navy'}
        f = dict(form.captain(pc))
        f['Coat'] = list(form.COAT)[0]
        pc['Form'] = f
        pc['Career'] = 'rockjack'
        g = form.captain(pc)
        self.assertEqual(g['Coat'], list(form.COAT)[0])
        self.assertIn(g['Kit'], form.ROLE_KIT[form.CAREER_ROLE['rockjack']])


if __name__ == '__main__':
    unittest.main()


class HaggleNoPump(unittest.TestCase):
    """Doc's hand play 2026-12-02: after a good haggle at Saltmere, buy 1 / sell 1 of machinery made 263 mk a time, forever."""
    def load(self):
        from starfall import game
        return game, game.load(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fixtures', 'sf_saltmere_day16.json'))

    def test_buying_and_selling_back_at_one_port_never_makes_money(self):
        game, st = self.load()
        self.assertEqual(st['Haggle'].get('machinery'), 5)
        game.command(st, 'buy:machinery:1')
        start = st['Marks']
        for _ in range(10):
            game.command(st, 'sell:machinery:1')
            game.command(st, 'buy:machinery:1')
        self.assertLessEqual(st['Marks'], start)

    def test_a_haggle_still_helps_the_deal_it_was_for(self):
        from starfall import sector, trade
        game, st = self.load()
        here = sector.here(st)
        st['Ship']['Cargo']['machinery'] = 2
        haggled = trade.take_of(st, here, 'machinery', 2)
        st['Haggle']['machinery'] = 0
        self.assertGreater(haggled, trade.take_of(st, here, 'machinery', 2))


class NoNotesForUs(unittest.TestCase):
    def test_no_world_line_talks_about_the_game(self):
        """Doc's hand play: Anchorhold's line ended 'The tutorial starts here.' (a note for us, shown to the player)."""
        from starfall import core
        for s in core.by_file('sector.json')['Systems']:
            self.assertNotRegex(s.get('Line', ''), r'(?i)tutorial|\bG3\b|ruling|TODO')


class SF8FromPlay(unittest.TestCase):
    def load(self):
        from starfall import game
        return game, game.load(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fixtures', 'sf_saltmere_day16.json'))

    def test_wait_a_day(self):
        game, st = self.load()
        st['Sub'] = ''
        cmds = [o['Cmd'] for o in game.view(st)['Options']]
        self.assertIn('wait:1', cmds)
        day, marks = st['Day'], st['Marks']
        game.command(st, 'wait:1')
        self.assertEqual(st['Day'], day + 1)
        self.assertLess(st['Marks'], marks)

    def test_the_chart_lists_neighbours_by_name(self):
        game, st = self.load()
        st['Sub'] = 'chart'
        names = [o['Text'][len('Go Long for '):].split('.')[0] for o in game.view(st)['Options'] if o['Cmd'].startswith('go:')]
        key = [n.lower().replace('the ', '') for n in names]
        self.assertEqual(key, sorted(key))

    def test_the_haggle_reply_names_the_risk(self):
        game, st = self.load()
        st['Sub'], st['Haggle'] = 'trade', {}
        self.assertTrue(any('3 days' in o['Text'] for o in game.view(st)['Options'] if o['Cmd'].startswith('haggle:')))


class SF9(unittest.TestCase):
    def test_every_hull_has_its_own_outline(self):
        from starfall import core, look
        shapes = {}
        for h in core.by_file('ships.json')['Hulls']:
            rows = look.hull_rows(h['Id'])
            self.assertEqual((len(rows), len(rows[0])), (14, 32), h['Id'])
            shapes[h['Id']] = tuple(rows)
        self.assertEqual(len(set(shapes.values())), len(shapes))

    def test_rules_words_have_cards(self):
        for w in ('The paper', 'the Long', 'Rating', 'Defence', 'courier'):
            self.assertEqual(glossary.describe(w)[0], 'rule', w)

    def test_the_galley_is_steady(self):
        a = scenes.galley_rows('Marigold')
        self.assertEqual(a, scenes.galley_rows('Marigold'))
        self.assertEqual((len(a), len(a[0])), (40, 150))
