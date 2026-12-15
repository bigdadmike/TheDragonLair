"""RIFT-25 (NetRunner 12-15 push 2): Gandor's 10:45 lore-shard faults: one list of Ids, the Set and Title on screen, old saves mapped."""
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from phoenix import city as C  # noqa: E402


class Shards(unittest.TestCase):
    def test_sixty_in_twelve_sets_of_five(self):
        S = C.shards()
        self.assertEqual(len(S), 60)
        sets = {}
        for s in S.values():
            sets[s['Set']] = sets.get(s['Set'], 0) + 1
        self.assertEqual(sorted(sets.values()), [5] * 12)
        for sid in C.QUEST_SHARD.values():
            self.assertIn(sid, S)

    def test_a_side_quest_keeps_the_id_and_says_set_and_title(self):
        c = C.new_city(seed=3)
        q = next(x for x in c['data']['Quests'] if x['Number'] == '4.1')
        c['at'] = q['At']
        C.act(c, 'hear %s' % q['Id'])
        out = C.act(c, 'quest %s 1' % q['Id'])
        self.assertIn('sky-burning-3', c['shards'])
        self.assertIn('A lore shard: The Sky Burning, Hour Three.', out)
        self.assertTrue(any(l.startswith('(Journal: The Sky Burning,') for l in out))
        self.assertFalse(any(l.startswith('A shard: ') for l in out))

    def test_an_old_save_maps_prose_to_ids(self):
        c = C.new_city(seed=3)
        q = next(x for x in c['data']['Quests'] if x['Number'] == '4.6')
        c['shards'] = [q['Shard']]
        c['needs']['shards'] = ['deep-tap-vault-43']
        path = os.path.join(tempfile.mkdtemp(), 'c.json')
        C.save_city(c, path)
        b = C.load_city(path)
        self.assertEqual(b['shards'], ['deep-tap-runner', 'deep-tap-vault-43'])
        self.assertNotIn('shards', b['needs'])


if __name__ == '__main__':
    unittest.main()
