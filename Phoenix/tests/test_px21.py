"""PX-21: Shakespeare's words merged (band lines by approach, the cache, the journal, CheckWhat, death verbs, Exploit)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from phoenix import game  # noqa: E402
from tests.test_flow import bot  # noqa: E402


def to_round(approach, rolls):
    """Play to Part 1's round with the given approach; each crew member's own die is typed from rolls."""
    st = game.new_game(5)
    while st['Screen'] != 'part':
        o = game.options(st)
        cmd = {'style': 'style:thick', 'dice': 'dice:own'}.get(st['Screen'], o[0][1])
        game.act(st, cmd)
    game.act(st, 'app:' + approach)
    i = 0
    while st['Screen'] in ('assign', 'roll'):
        if st['Screen'] == 'roll':
            game.act(st, 'typed:%d' % rolls[min(i, len(rolls) - 1)])
            i += 1
        else:
            game.act(st, game.options(st)[0][1])
    return st


class Words(unittest.TestCase):
    def test_every_band_has_a_line_per_approach(self):
        for p in game.data('parts')['Parts'][:2]:
            keys = [a['Key'] for a in p['Approaches'] if not a.get('Do', {}).get('fight')]
            for band, r in p['Results'].items():
                self.assertEqual(sorted(r['ByApproach']), sorted(keys), (p['Id'], band))

    def test_the_approach_changes_the_line(self):
        a = to_round('quiet', [20])
        b = to_round('face', [20])
        self.assertIn('walkways', '\n'.join(a['Out']))
        self.assertIn('upside down', '\n'.join(b['Out']))

    def test_the_cache_is_given(self):
        st = to_round('quiet', [20])
        self.assertIn('cache', st['Flags'])
        while st['Screen'] == 'outcome':
            game.act(st, game.options(st)[0][1])
        self.assertIn(game.CACHE_ITEM, st.get('Carry', []))
        self.assertIn('Found a cache behind a false wall in the Underveil.', st['Journal'])

    def test_journal_has_no_letters_or_stage_directions(self):
        st, _, _ = bot(3)
        j = st['Journal']
        self.assertIn('Six hours.', j)
        self.assertIn('The Underveil: we went in quiet.', j)
        self.assertIn('Day one, 2 PM. We have Project Abyss. Somebody is selling Vault 43.', j)   # PX-43: P-1's last line, now mid-game
        self.assertIn('Day one, 8 PM. A safehouse. We slept, properly, for the first time today.', j)   # PX-52: mid-game now too
        self.assertIn('Day one, after midnight. Vault 42 is open behind us. We have the coordinates of Vault 43\'s shaft.', j)
        self.assertFalse([x for x in j if 'the round:' in x or x.startswith('Fight, ')])

    def test_small_words(self):
        self.assertEqual(game.data('parts')['Parts'][1]['CheckWhat']["Thieves' tools"], 'the outer locks')
        st = {'Fight': {'Dive': True}}
        self.assertEqual(game.dies(st, {'Construct': True}), 'comes apart into packets')
        self.assertEqual(game.dies({'Fight': {'Dive': False}}, {}), 'goes down and stays down')
        self.assertEqual(game.dies({'Fight': {'Dive': False}}, {'Construct': True}), 'goes dark')


if __name__ == '__main__':
    unittest.main()
