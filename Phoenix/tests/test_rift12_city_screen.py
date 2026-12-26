"""RIFT-12 (Dexter 12-14): the city screen shows a district's own day or night card, and Tab swaps the words for the city's
map, where a click on a district the crew can walk to walks there and any other click does nothing."""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, 'view'))

try:
    os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
    os.environ.setdefault('SDL_AUDIODRIVER', 'dummy')
    import pygame  # noqa: E402
    import city as view  # noqa: E402
    from phoenix import city  # noqa: E402
except ImportError:
    pygame = None


class Key(object):
    def __init__(self, key, unicode=''):
        self.key, self.unicode = key, unicode


@unittest.skipIf(pygame is None, 'needs pygame')
class CityScreen(unittest.TestCase):
    def setUp(self):
        pygame.init()
        self.v = view.View(pygame.display.set_mode((view.W, view.H)), 7)

    def test_every_district_has_a_day_card_and_a_night_card(self):
        for d in self.v.c['data']['Districts']:
            for when in ('day', 'night'):
                name = 'look_d_%s_%s.png' % (d['Id'][4:] if d['Id'].startswith('the-') else d['Id'], when)
                self.assertTrue(os.path.exists(os.path.join(HERE, 'art', name)), name)

    def test_the_plate_is_the_districts_card_by_day_and_by_night(self):
        v = self.v
        v.draw()
        self.assertTrue(any(k[0] == 'd_melted-circuit_day' for k in v.pics))
        v.c['part'] = city.NIGHT_FROM + 1
        v.draw()
        self.assertTrue(any(k[0] == 'd_melted-circuit_night' for k in v.pics))

    def test_tab_shows_the_map_and_a_click_on_it_walks_only_where_the_engine_offers(self):
        v = self.v
        v.said = ['word'] * 40                                       # a full page of words: no room, no map
        v.draw()
        self.assertEqual(v.map_hits, [])
        v.key(Key(pygame.K_TAB))
        v.draw()
        self.assertEqual(len(v.map_hits), len(v.c['data']['Districts']))
        box = dict((n, r) for r, n in v.map_hits)
        at = v.c['at']
        v.click(box['the-upper-spires'].center)                      # not next door: nothing happens
        self.assertEqual(v.c['at'], at)
        v.click(box['the-underveil'].center)                         # next door: the crew walks
        self.assertEqual(v.c['at'], 'the-underveil')
        v.said = ['word'] * 40
        v.key(Key(pygame.K_TAB))
        v.draw()
        self.assertEqual(v.map_hits, [])

    def test_few_words_leave_room_and_the_map_fills_it(self):
        v = self.v
        v.said = ['One line.']
        v.draw()
        self.assertEqual(len(v.map_hits), len(v.c['data']['Districts']))
        box = dict((n, r) for r, n in v.map_hits)
        v.click(box['the-underveil'].center)
        self.assertEqual(v.c['at'], 'the-underveil')

    def test_the_choices_still_answer_with_the_map_up(self):
        v = self.v
        v.key(Key(pygame.K_TAB))
        v.draw()
        rect, cmd = v.buttons[0]
        v.click(rect.center)
        self.assertTrue(v.said)
        v.key(Key(pygame.K_1, '1'))
        self.assertTrue(v.said)


if __name__ == '__main__':
    unittest.main()
