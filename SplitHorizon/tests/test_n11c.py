"""NetRunner N11c (2026-11-30, Gandor 21:13): the Hot line. Thirteen items said "Hot: counts against you when scanned."
and nothing in SH2 scans what you carry. The words come off until the HotScan hook is built; the table keeps them."""
import json
import os
import unittest

from helpers import ROOT
from splithorizon import console, gear

WORDS = 'Hot: counts against you when scanned.'


def content():
    game, _ = console.start('michael', 7)
    return game, game['Content']


class TheHotLine(unittest.TestCase):
    def test_thirteen_rows_in_the_table_still_say_it(self):
        with open(os.path.join(ROOT, 'data', 'gear.json'), encoding='utf-8') as handle:
            table = json.load(handle)
        self.assertEqual(len([i for i in table['Items'] if WORDS in i['Drawback']]), 13, 'Dexter\'s file keeps the flag and the words')

    def test_with_hotscan_built_the_thirteen_say_it_again(self):
        """SH2-29: the HotScan hook is in, so the words come back by themselves (Gandor 11-30 21:13), and they are true."""
        game, c = content()
        book = gear.book(c)
        self.assertEqual(len([i for i in book['Items'].values() if WORDS in i['Drawback']]), 13)
        self.assertEqual(book['Items']['cyb-06']['Drawback'], 'Uses the eyes slot.', 'another drawback is left as it is')

    def test_hot_gear_counts_at_a_stop_and_the_bag_hides_one(self):
        game, c = content()
        st = game['State']
        hot = [i['Id'] for i in gear.book(c)['Items'].values() if gear.is_hot(i) and i['Kind'] in ('gadgets', 'weapons and armour')][:2]
        have = gear.have(st)
        for h in hot:
            have[h] = 1
        st.setdefault('Gear', {})
        self.assertEqual(gear.hot_count(st, c)[0], len(hot))
        have['gad-08'] = 1
        self.assertEqual(gear.hot_count(st, c), (len(hot), 1))

    def test_the_day_the_hook_is_built_the_words_come_back(self):
        game, c = content()
        with open(os.path.join(ROOT, 'data', 'gear_ruled.json'), encoding='utf-8') as handle:
            ruled = json.load(handle)
        self.assertEqual(ruled['SaidOnlyWhenBuilt'], {'HotScan': WORDS})
        real = gear._read
        gear._read = lambda name: dict(real(name), HooksBuilt=['HotScan']) if name == 'gear_ruled.json' else real(name)
        try:
            fresh = {k: v for k, v in c.items() if k != 'Gear'}
            book = gear.book(fresh)
        finally:
            gear._read = real
        self.assertEqual(len([i for i in book['Items'].values() if WORDS in i['Drawback']]), 13)
        self.assertEqual(book['Items']['wpn-05']['Drawback'], WORDS, 'and the half that waits on something else stays cut')


if __name__ == '__main__':
    unittest.main()
