import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from altered import career, city, play


class Frame(unittest.TestCase):
    def test_house_rule_order(self):
        self.assertEqual(career.STEPS[:3], ['welcome', 'style', 'dice'])

    def test_full_creation_and_first_check(self):
        feed = iter(['1', '3', '2', 'Vex', '1', '2 5 5 3', '14', '', '', '', '', '1', '3', '1', '1', '14'])
        said = []
        c, town = play.main(inp=lambda p='': next(feed), out=said.append, seed=7)
        self.assertEqual((c['Style'], c['Dice'], c['Root'], c['Edge']), ('master', 'mine', 'street', 'splicer'))
        self.assertTrue(any('[ROLL]' in s for s in said))
        self.assertTrue(any(town['Name'] in s for s in said))

    def test_bad_answer_says_why(self):
        feed = iter(['1', '9', '1', '1', 'Ana', '2', '1', '1', '1', '1'])
        said = []
        play.main(inp=lambda p='': next(feed), out=said.append, seed=3)
        self.assertTrue(any('not one of the choices' in s for s in said))

    def test_city_same_seed_and_connected(self):
        for s in range(30):
            a, b = city.generate(s), city.generate(s)
            self.assertEqual(a, b)
            self.assertEqual(len(city.reachable(a)), len(a['Districts']))

    def test_shared_dice_present(self):
        from altered import dice, rng, tuning, speech
        self.assertTrue(dice.TAG)


if __name__ == '__main__':
    unittest.main()
