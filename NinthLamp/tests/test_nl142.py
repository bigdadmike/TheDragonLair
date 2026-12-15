"""NL-142 (NetRunner 12-14 21:10): Gandor 20:58, the closing count line by ending (his 19:46 BAD 5)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from ninthlamp import world as W  # noqa: E402


class ClosingCount(unittest.TestCase):
    def line(self, ending):
        w = W.World.__new__(W.World)
        w.flags = ['count=12404,10731,0,9', 'reckoning=0', 'walked-in' if 'fourth' in ending else 'king-named', ending]
        return w.count_line()

    def test_each_ending(self):
        self.assertEqual(self.line('ending-named'), 'THE COUNT: LIVING 12,404. OWED DEAD: paid.')
        self.assertEqual(self.line('ending-fourth'), 'THE COUNT: LIVING 12,404. OWED DEAD 10,731, and falling.')
        self.assertEqual(self.line('ending-fourth-ysmay'), 'THE COUNT: LIVING 12,404. OWED DEAD 10,731, and falling.')
        self.assertEqual(self.line('ending-crowned'), 'THE COUNT: LIVING 12,404. OWED DEAD 10,731, held.')
        self.assertEqual(self.line('ending-relit'), 'THE COUNT: LIVING 12,404. OWED DEAD 10,731. LAMPS STILL LIT 9 of 9.')   # Gandor 10:19 BAD 11


if __name__ == '__main__':
    unittest.main()
