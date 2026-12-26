"""SF-11 (BACKLOG-Starfall #13): the captains' board in the window - short rows with faces."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from starfall import game, rivals  # noqa: E402
try:
    from starfall import ui  # noqa: E402
    import tkinter  # noqa: F401,E402
except ImportError:                                       # a Python without Tk (the device's Linux shell): nothing to show
    ui = None


class Fake(object):
    _BOARD = ui.App._BOARD if ui else None
    _board_row = ui.App._board_row if ui else None


@unittest.skipIf(ui is None, 'SKIPPED: no tkinter here, so the window code was NOT checked by this run')
class CaptainsBoard(unittest.TestCase):
    def test_every_row_is_short_and_has_a_face(self):
        for path in ('sf_saltmere_day16.json',):
            st = game.load(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fixtures', path))
            f = Fake()
            f.state = st
            lines = rivals.board(st)
            rows = [l for l in lines if l.startswith('  ')]
            self.assertGreaterEqual(len(rows), 2)
            for r in st['Rivals'][:2]:
                r['Attitude'] = -4                       # a cold row, the longest kind
            for line in rivals.board(st)[2:]:
                got = f._board_row(line)
                self.assertIsNotNone(got, line)
                face, short = got
                self.assertTrue(face, line)
                self.assertLessEqual(len(short), 66, short)   # checked in the window: 66 at a size smaller does not wrap
            mine = [f._board_row(l)[1] for l in rivals.board(st)[2:] if '(you)' in f._board_row(l)[1]]
            self.assertEqual(len(mine), 1)
            self.assertIn('Captain %s, %s (you)' % (st['Pc']['Name'], st['Ship']['Name']), mine[0])

    def test_other_lines_are_left_alone(self):
        f = Fake()
        f.state = {}
        for line in ("THE CAPTAINS' BOARD. Worth is marks in hand.", '  Ilse Varga    Engineer  ...', 'Pay 9,000 mk, plus 2,250 mk'):
            self.assertIsNone(f._board_row(line))


if __name__ == '__main__':
    unittest.main()
