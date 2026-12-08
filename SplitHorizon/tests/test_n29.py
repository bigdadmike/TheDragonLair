"""NetRunner N29 (2026-12-02): the eight canon districts on the map (BACKLOG #8; Gandor RULINGS 1 A1, 11-30 15:57).
Meridian has eight districts (K2): Neon Row, the Spires, the Shelf, the Wash, Dockside, Lantern Market, Clinic Row, the
Deep Racks. The map of Meridian, the job pins, the trade net's fifty markets and the glossary use them; the old second
map (Aurelian Heights, the Towers, Corvid Docks, Tessellate Park, the Commons and Port Authority as places) is gone.
The Washline and the Commons stay as FACTIONS. Also Gandor 12-02 10:03 item 3: the wet-03 Reads line in his words."""
import importlib.util
import json
import os
import unittest

from helpers import ROOT
from splithorizon import console, glossary, jobs, life, trade, window

DATA = os.path.join(ROOT, 'data')
EIGHT = {'Neon Row', 'The Spires', 'The Shelf', 'The Wash', 'Dockside', 'Lantern Market', 'Clinic Row', 'The Deep Racks'}
OLD = ('Aurelian Heights', 'Corvid Docks', 'Tessellate Park', 'Dinner on the Heights', "the Towers'", 'Towers\' foot',
       'heatwave in the Washline', 'Locker at the Washline', 'above the Heights', 'on the Heights')
# "the Washline repair counter" and "the Washline stacks" are the gang's (Gandor A1). The rest: test_n31.


def read(*parts):
    with open(os.path.join(DATA, *parts), encoding='utf-8') as handle:
        return json.load(handle)


def every_string(x):
    if isinstance(x, dict):
        for k, v in x.items():
            if not str(k).startswith('_'):
                yield from every_string(v)
    elif isinstance(x, list):
        for v in x:
            yield from every_string(v)
    elif isinstance(x, str):
        yield x


class TheMap(unittest.TestCase):
    def test_the_map_has_the_eight_and_nothing_else(self):
        districts = read('art', 'art.json')['Districts']
        self.assertEqual({name for name, _x, _y in districts.values()}, EIGHT)
        self.assertEqual(districts['aurelian'], districts['halvorsen'], 'two corps, one district: the Spires')
        self.assertEqual(districts[''][0], 'Neon Row', 'a job with no faction pins on Neon Row')
        places = {(x, y) for _name, x, y in districts.values()}
        self.assertEqual(len(places), 8, 'one spot a district')
        self.assertTrue(all(160 <= x <= 800 for x, _y in places), 'a 740-wide window shows the strip from 110 to 850')

    def test_the_drawing_tool_and_the_art_file_agree(self):
        spec = importlib.util.spec_from_file_location('make_art', os.path.join(ROOT, 'tools', 'make_art.py'))
        try:
            tool = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(tool)
        except ImportError as e:                                  # no PIL on this machine: nothing to compare
            self.skipTest(str(e))
        self.assertEqual({k: list(v) for k, v in tool.DISTRICTS.items()}, read('art', 'art.json')['Districts'])

    def test_two_corps_in_the_spires_get_two_pins_side_by_side(self):
        game, _ = console.start('michael', 7, role='decker')
        k = 0
        while console.prompt(game) == 'choice' and k < 20:
            console.command(game, '1')
            k += 1
        board = jobs.board(game)
        board[0]['Faction'], board[1]['Faction'] = 'aurelian', 'halvorsen'
        art = read('art', 'art.json')
        pins = window.picture_model(game, art)['Pins']
        first, second = [p for p in pins if p['Number'] in (1, 2)]
        self.assertEqual((first['X'], first['Y']), (330, 45))
        self.assertEqual((second['X'], second['Y']), (356, 45), 'the second pin in a district steps right')


class TheTradeNet(unittest.TestCase):
    def test_the_districts_are_canon_and_every_market_has_its_own_name(self):
        content = console.load_content()
        names = dict(trade.rules(content)['Districts'])
        self.assertEqual(set(names.values()) - {'The Spires Floor', "The Spinner's Yard", 'The Undertow'}, EIGHT - {'Neon Row'})
        sites = trade.sites(content)
        self.assertEqual(len(sites), 50)
        self.assertEqual(len({s['Name'] for s in sites}), 50, 'two districts in the Spires, still fifty names')
        self.assertEqual(trade.site(content, 'Dockside Freight depot')['Id'], 'corvid-depot')
        self.assertEqual(trade.site(content, 'The Deep Racks Exchange')['District'], 'tessellate')

    def test_goods_sites_takes_the_district_a_player_reads_on_the_map(self):
        game, _ = console.start('michael', 3, role='decker')
        content = game['Content']
        listed = [l for l in trade.sites_text(game['State'], content, 'spires') if l.startswith('  ') and '. ' in l]
        self.assertEqual(len(listed), 10, 'the Spires and the Spires Floor, five markets each')
        self.assertTrue(any('The Glass Floor' in l for l in listed), 'a market with its own name is still in its district')
        self.assertTrue(any('Kato Quiet Room' in l for l in listed))
        self.assertEqual(len([l for l in trade.sites_text(game['State'], content, 'the shelf') if l.startswith('  ') and '. ' in l]), 5)

    def test_the_storage_and_the_events_say_where(self):
        content = console.load_content()
        r = trade.rules(content)
        storage = {w['Id']: w['Name'] for w in r['Warehouses']}
        self.assertEqual(storage['locker'], 'Locker in the Wash')
        self.assertEqual(storage['hangar'], 'Hangar under the Spires')
        said = ' | '.join(e.get('Text', '') for e in r['Events'])
        for line in ('A heatwave in the Wash.', "A glut of salvage after the Spires' refit.", 'Fashion week on Neon Row.'):
            self.assertIn(line, said)


class TheWords(unittest.TestCase):
    def test_no_place_from_the_old_map_is_left_in_the_data(self):
        for name in sorted(os.listdir(DATA)):
            if not name.endswith('.json') or name == 'gear.json':          # gear.json is Dexter's file
                continue
            said = list(every_string(read(name)))
            for old in OLD:
                self.assertFalse([s for s in said if old in s], '%s still says %r' % (name, old))

    def test_the_lines_gandor_named(self):
        economy = json.dumps(read('economy.json'))
        self.assertIn('A converted print shop on the rain line under the Spires.', economy)
        self.assertIn('"Dinner in the Spires"', economy)
        self.assertIn('Dinner in the Spires is only a hundred and fifty', json.dumps(read('npcs.json')))
        fixers = {f['Name']: f['From'] for f in read('fixers.json')['Fixers']}
        self.assertEqual(fixers['Sallow Jack'], 'Dockside')
        self.assertEqual(read('gear_ruled.json')['Reads']['wet-03'], 'ticks -1: every action while the alarm is 6 or more')

    def test_the_washline_is_still_a_faction(self):
        factions = {f['Id']: f['Name'] for f in read('factions.json')}
        self.assertEqual(factions['washline'], 'The Washline')
        self.assertEqual(factions['commons'], 'The Commons')


class TheGlossary(unittest.TestCase):
    def test_the_eight_have_cards_and_the_places_say_where_they_are(self):
        glossary._CACHE.clear()
        cards = glossary.entries(DATA)
        for name in EIGHT:
            self.assertEqual(cards[name][0], 'district', name)
        self.assertEqual(cards['The Undertow'], ('place', 'The Undertow', ['Under the fish market, Dockside.']))
        self.assertEqual(cards["The Spinner's Yard"][2], ['A place in the Wash.'])
        self.assertEqual(cards['The Spires Floor'][2], ['The exchange floor, in the Spires.'])
        self.assertEqual(cards['The Washline'][0], 'faction')
        self.assertNotIn('Aurelian Heights', cards)


class Travel(unittest.TestCase):
    def test_the_walkup_is_in_the_wash_with_the_pawnshop(self):
        content = console.load_content()
        home = life.rules(content)['Travel']['Home']
        self.assertEqual((home['capsule'], home['walkup'], home['loft']), ('Neon Row', 'the Wash', 'the Spires'))
        game, _ = console.start('michael', 7, role='decker')
        state = game['State']
        from splithorizon import economy
        economy.ensure(state)['Home'] = 'walkup'
        self.assertEqual(life.travel_hours(state, content, 'pawn'), 0, 'the pawnshop is round the corner')
        economy.ensure(state)['Home'] = 'capsule'
        self.assertEqual(life.travel_hours(state, content, 'pawn'), 1, 'Neon Row to the Wash is a ferry')


if __name__ == '__main__':
    unittest.main()
