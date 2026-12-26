"""Gandor PX-05: the Echoes' Static (on) and Phase (built, off in P-1)."""
import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from phoenix import game, dice  # noqa: E402
class Echoes(unittest.TestCase):
    def test_data(self):
        fo = game.data('parts')['Fights']['echoes']['Foes']
        self.assertTrue(all(f.get('Static') for f in fo))
        self.assertFalse(any(f.get('Phase') for f in fo))
    def test_disadvantage_rolls_two_takes_low(self):
        st = {'Out': []}
        foe = {'Name': 'Echo', 'Ac': 1}
        game.hit(st, 'Nyx', foe, 0, [1, 4, 0], 'a blade', dis=True)
        self.assertTrue(any('disadvantage, static' in l for l in st['Out']))
    def test_adv_and_dis_cancel(self):
        st = {'Out': []}
        game.hit(st, 'Nyx', {'Name': 'Echo', 'Ac': 1}, 0, [1, 4, 0], 'a blade', adv=True, dis=True)
        self.assertFalse(any('advantage' in l for l in st['Out']))
if __name__ == '__main__':
    unittest.main()
