"""AF-40 step 6 (Dexter, 12-09): the end reads the Seams (S17 4): Knots burned, Comers stayed, and whether the unredeemed one
(the first Seam's Comer, Dexter's reading for Gandor) got what it came for. Before the end's own last line. No Seams: no lines."""
import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from ashfall import chargen, game, rng, seams


def end(setup):
    rng.init(11)
    st, _ = game.new_game(chargen.quick('pure', 'speaker', 'pit', 'Pat'), seed=11, tutor=False)
    s = seams.ensure(st)
    setup(s)
    return game.goto(st, 'rain:the-end')


class Step6(unittest.TestCase):
    def test_no_seams_no_lines(self):
        out = end(lambda s: None)
        self.assertFalse(any('Seams' in l for l in out))

    def test_stayed(self):
        out = end(lambda s: s.update(N=1, Comers=[{'Seam': 'seam1', 'Place': 'Hinge', 'Week': 16}]))
        self.assertTrue(any('one Comer stayed, in Hinge' in l for l in out), out)
        self.assertTrue(any('got what it came for, and stays' in l for l in out), out)
        self.assertTrue(out[-1].endswith('Well done.'), out[-1])          # the end's own last line stays last

    def test_burned_and_unpaid(self):
        out = end(lambda s: s.update(N=2, Burned=['knot-seams', 'knot-north'], Closed=[{'Id': 'seam1', 'Way': 'line'}, {'Id': 'seam2', 'Way': 'line'}]))
        self.assertTrue(any('2 Knots burned out for good, and no Comer stayed' in l for l in out), out)
        self.assertTrue(any('went back through with nothing' in l for l in out), out)

    def test_paid(self):
        out = end(lambda s: s.update(N=1, Closed=[{'Id': 'seam1', 'Way': 'price'}]))
        self.assertTrue(any(l.startswith('The first of them got what it came for.') for l in out), out)


if __name__ == '__main__':
    unittest.main()
