"""Shakespeare 12-08 14:18 BAD 13: the charts lead sends her to the Orrery; a chart counter there closes it."""
import unittest

from starfall import captlog, game


def at_orrery(flags):
    st = game.new_game(5)
    game.launch(st, 'Marigold')
    st['At'], st['Day'] = 'S37', 60
    st['Flags'] += flags
    return st


class ChartRoom(unittest.TestCase):
    def test_lead_has_somewhere_to_go(self):
        st = at_orrery(['brandis-copied'])
        self.assertEqual(game._story_port(st), 'chartroom:cr-1')
        self.assertIsNone(game._story_port(st))               # once a landing
        st['Day'] += 9
        self.assertEqual(game._story_port(st), 'chartroom:cr-1')

    def test_reading_the_book_closes_the_lead(self):
        st = at_orrery(['brandis-copied'])
        game.scene_start(st, game._story_port(st))
        before = [e[1] for e in captlog.entries(st)]
        self.assertTrue(any('corrected' in t for t in before))
        game._scene_act(st, 'pick:0')
        self.assertIn('chart-book-read', st['Flags'])
        after = [e[1] for e in captlog.entries(st)]
        self.assertFalse(any('corrected' in t for t in after))
        self.assertTrue(any('forty-one years' in t for t in after))
        self.assertIsNone(game._story_port(st))

    def test_no_lead_no_counter(self):
        self.assertIsNone(game._story_port(at_orrery([])))


if __name__ == '__main__':
    unittest.main()
