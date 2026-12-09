"""PX-37 (NetRunner 12-08): an attack's [ROLL] line says "(natural 20)" or "(natural 1)", crew and foes, as a check's does."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from phoenix import dice, game  # noqa: E402


def to_round(style='thick', own=True, seed=4):
    st = game.new_game(seed)
    for c in ('cut:skip', 'go:style', 'style:' + style, 'dice:' + ('own' if own else 'game'), 'crew:iconic', 'cut:skip', 'app:quiet'):
        game.act(st, c)
    return st


class Faces(object):
    def __init__(self, face):
        self.face = face

    def __enter__(self):
        self.d = dice.d
        dice.d = lambda sides: self.face if sides == 20 else sides
        return self

    def __exit__(self, *a):
        dice.d = self.d


class AttackNaturals(unittest.TestCase):
    def test_crew(self):
        for face, word in ((20, ' (natural 20) '), (1, ' (natural 1) '), (12, None)):
            st = to_round()
            with Faces(face):
                game.hit(st, 'Marcus', {'Name': 'a dummy', 'Ac': 12}, 3, [1, 8, 0], 'a cut')
            line = [l for l in st['Out'] if l.startswith('[ROLL]')][-1]
            if word:
                self.assertIn('d20 %d%s+3' % (face, word), line)
            else:
                self.assertNotIn('natural', line)

    def test_foes(self):
        st = to_round(own=False)
        n = 0
        while st['Screen'] != 'fight' and n < 400:
            n += 1
            game.act(st, game.options(st)[0][1])
        with Faces(20):
            game.foes_act(st)
        self.assertTrue(any(l.startswith('[ROLL]') and ': d20 20 (natural 20) +' in l for l in st['Out']), st['Out'])


if __name__ == '__main__':
    unittest.main()
