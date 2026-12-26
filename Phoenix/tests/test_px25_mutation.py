"""Dexter PX-25: a mutation rolls its gift and mark from Gandor's table (data/mutations.json), the Breach Cut plays at the next
hinge, and its end writes Shakespeare's Memory lines and the journal line."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from phoenix import dice, game  # noqa: E402


def crew_game():
    st = game.new_game(7)
    st['Crew'] = [game.make_hero(h) for h in game.data('iconics')['Crew']]
    for h in st['Crew']:
        h.setdefault('Strain', 0)
    st['Part'] = 1
    return st


class Forced(object):
    def __init__(self, faces):
        self.faces, self.real = list(faces), dice.d

    def __enter__(self):
        dice.d = lambda s: self.faces.pop(0) if self.faces else self.real(s)

    def __exit__(self, *a):
        dice.d = self.real


class Mutation(unittest.TestCase):
    def test_gift_and_mark_from_the_table(self):
        st = crew_game()
        h = st['Crew'][3]
        with Forced([1, 3, 3]):
            game.strain_rise(st, h, 'test')
        m = h['Mutations'][-1]
        self.assertEqual((m['Gift'], m['Mark'], m['MarkN']), ('A new sense', 'Bioluminescence', 3))
        self.assertEqual(h['Strain'], 0)
        self.assertTrue(any('the mutation die, the mark: d6 3 = Bioluminescence' in l for l in st['Out']))
        self.assertEqual(st['BreachQueue'][0]['Hero'], h['Name'])

    def test_a_held_mark_is_rolled_again(self):
        st = crew_game()
        h = st['Crew'][0]
        with Forced([1, 2, 5, 1, 4, 5, 6]):
            game.strain_rise(st, h, 'one')
            game.strain_rise(st, h, 'two')
        self.assertEqual([m['MarkN'] for m in h['Mutations']], [5, 6])

    def test_the_cut_plays_at_the_hinge_and_writes_the_journal(self):
        st = crew_game()
        h = st['Crew'][3]
        with Forced([1, 3, 3]):
            game.strain_rise(st, h, 'test')
        game.goto(st, 'part')
        self.assertEqual(st['Screen'], 'gift')                          # 0.9.6: which sense, first
        game.act(st, game.options(st)[0][1])
        self.assertEqual((st['Screen'], st['Cut']['Id'], st['Cut']['Then']), ('cut', 'breach', 'part'))
        self.assertEqual(len(game.cut_frames(st, 'breach')), 2)
        st['Cut']['Frame'] = 1
        self.assertIn('A NEW SENSE', game.cut_frame(st)['Text'])
        game.end_cut(st)
        self.assertEqual(st['Screen'], 'part')
        self.assertIn('Nyx: A new sense and Bioluminescence', st['Journal'][-1])
        self.assertNotIn('BreachNow', st)


if __name__ == '__main__':
    unittest.main()
