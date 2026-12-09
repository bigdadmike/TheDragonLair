"""AF-57 (Dexter 12-09; AF-40 step 5): the Seams on the map. An open Seam is a violet tear beside its Knot's place with six clock pips;
a burned Knot a scar; a Comer's place crossed; nothing at all while there are no Seams (they ship OFF). Drawn on a recording canvas."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from ashfall import mapview  # noqa: E402


class Rec:
    """A stand-in for a Tk canvas: keeps every create_* call."""
    def __init__(self):
        self.calls = []

    def __getattr__(self, name):
        if name.startswith('create_'):
            def f(*a, **kw):
                self.calls.append((name[7:], a, kw))
                return len(self.calls)
            return f
        if name == 'bbox':
            return lambda t: (0, 0, 10, 10)
        return lambda *a, **kw: None


def marks(state, small=False):
    cv = Rec()
    mp = mapview.load()
    mapview.seams_marks(cv, state, mp, lambda x, y: (x, y), 1.0, small)
    return cv.calls


class SeamsOnTheMap(unittest.TestCase):
    def test_nothing_without_seams(self):
        self.assertEqual(marks({}), [])
        self.assertEqual(marks({'Seams': {'Open': [], 'Burned': [], 'Comers': []}}), [])

    def test_an_open_seam_is_a_tear_with_its_clock(self):
        st = {'Seams': {'Open': [{'Id': 'seam1', 'Knot': 'knot-seams', 'Place': 'Hinge', 'Clock': 4, 'Name': 'the Knot at Hinge'}], 'Burned': [], 'Comers': []}}
        c = marks(st)
        lines = [x for x in c if x[0] == 'line']
        pips = [x for x in c if x[0] == 'oval']
        self.assertEqual(len(lines), 2, 'the dark of the tear and the light along it')
        self.assertEqual(len(pips), 6)
        self.assertEqual(sum(1 for p in pips if p[2].get('fill')), 4, 'filled to the clock')
        self.assertTrue(any('clock 4 of 6' in str(x[2].get('text', '')) for x in c))
        hinge = next(p for p in mapview.load()['Places'] if p['Name'] == 'Hinge')
        self.assertTrue(abs(lines[0][1][0] - hinge['X']) < 30, 'beside its place')

    def test_burned_and_lost(self):
        st = {'Seams': {'Open': [], 'Burned': ['knot-seams'], 'Comers': [{'Seam': 'seam2', 'Place': 'Cold Reach', 'Week': 30}]}}
        c = marks(st)
        reds = [x for x in c if x[0] == 'line' and x[2].get('fill') == mapview.INK['red']]
        self.assertEqual(len(reds), 2, "the Comer's place crossed")
        self.assertEqual(len([x for x in c if x[0] == 'line']), 4, 'and the burned Knot a scar (two strokes)')

    def test_the_small_map_has_no_words(self):
        st = {'Seams': {'Open': [{'Id': 'seam1', 'Knot': 'knot-seams', 'Place': 'Hinge', 'Clock': 2, 'Name': 'the Knot at Hinge'}]}}
        self.assertEqual([x for x in marks(st, small=True) if x[0] == 'text'], [])


if __name__ == '__main__':
    unittest.main()
