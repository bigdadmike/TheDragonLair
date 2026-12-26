"""0.9.7: Gandor's answers of 12-23 04:05."""
import inspect, os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from phoenix import act2, city


class Skyrail(unittest.TestCase):
    def test_the_squad_there_is_the_calm_row(self):
        self.assertEqual(city.CALM[9], [12, 10, 10])
        self.assertIn('city.CALM.get(min(10, c[', inspect.getsource(act2))


if __name__ == '__main__':
    unittest.main()
