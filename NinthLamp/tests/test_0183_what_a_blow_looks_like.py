"""0.18.3: a fight told its numbers and nothing else. Now a blow has a few words between the damage and what is left; they roll no die and change no number."""
import os
import re
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
if os.path.join(HERE, '..') not in sys.path:
    sys.path.insert(0, os.path.join(HERE, '..'))
from ninthlamp import blows, looks, rng, world


def fight(turns=40):
    w = world.World(chapter='ch10', seed=77, heroes=looks.build_party(looks.new_setup(), 9))
    w.items += ['hand-lamp']
    w.scene = {'Id': next(iter(w.scenes)), 'Stage': 'pick', 'Said': []}
    out = list(w._start_fight({'Fight': 'sixth-door'}, False, [], pour=False))
    while turns and w.fight and not w.fight.over:
        out += w.auto('fight')
        turns -= 1
    return out


class Blows(unittest.TestCase):
    def test_the_words_change_no_number(self):
        bare = lambda out: [re.findall(r'\d+', l) for l in out if l.startswith('[ROLL]') or re.match(r'  (The dice count twice\. )?\d+ damage', l)]
        with_words = fight()
        kept = dict(blows.words())
        try:
            for k in list(blows._ALL):
                del blows._ALL[k]
            blows._ALL['none'] = []                                 # a copy with no words file
            without = fight()
        finally:
            blows._ALL.clear()
            blows._ALL.update(kept)
        self.assertEqual(bare(with_words), bare(without))
        self.assertGreater(sum(map(len, with_words)), sum(map(len, without)))
        self.assertTrue(any(re.search(r'\d+ damage[^.]*\. .+[.!] .+ has \d+ left\.$', l) for l in with_words), with_words[-20:])

    def test_the_same_fight_reads_the_same(self):
        self.assertEqual(fight(), fight())

    def test_every_line_is_short_and_whole(self):
        for key, lines in blows.words().items():
            self.assertEqual(len(lines), len(set(lines)), key)
            for l in lines:
                self.assertLessEqual(len(l), 66 if key.startswith('falls') else 56, l)
                self.assertRegex(l, r'^[A-Z{].*\.$')
                self.assertFalse(set(re.findall(r'\{(\w+)\}', l)) - {'who', 'at'}, l)
                self.assertNotIn('\u2014', l)

    def test_who_is_struck_is_known(self):
        self.assertEqual([blows.kind(n) for n in ('a door guard 3', 'the first rat', 'a clerk 2', 'the third drowned sailor', 'a grateful dead')], ['dead', 'rat', 'living', 'dead', 'dead'])
        self.assertEqual([blows.tool(n) for n in ('longsword', 'mace', 'longbow', 'fire bolt', 'cold blast', 'thorn lash', 'open hand', 'rapier')], ['blade', 'blunt', 'arrow', 'fire', 'cold', 'thorn', 'hand', 'blade'])

    def test_none_comes_back_before_the_rest(self):
        n = len(blows.words()['miss'])
        f = world.World(chapter='ch10', seed=77)
        f._start_fight({'Fight': 'sixth-door'}, False, [], pour=False)
        got = [blows.say(f.fight, 'miss') for _ in range(n)]
        self.assertEqual(len(set(got)), n)


if __name__ == '__main__':
    unittest.main()
