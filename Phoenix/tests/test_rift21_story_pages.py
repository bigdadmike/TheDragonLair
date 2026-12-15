"""RIFT-21 (Dexter 12-14): a story day of act 1 is read as pages, the day's picture above the words, and nothing scrolls away:
every line the engine said is on some page, a key or a click reads on, and the last page gives the city back."""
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
except ImportError:
    pygame = None


class Key(object):
    def __init__(self, key, unicode=' '):
        self.key, self.unicode = key, unicode


@unittest.skipIf(pygame is None, 'needs pygame')
class StoryPages(unittest.TestCase):
    def setUp(self):
        pygame.init()
        self.v = view.View(pygame.display.set_mode((view.W, view.H)), 7)
        self.v.c['day'], self.v.c['part'] = 5, 1

    def test_every_picture_the_pages_can_ask_for_is_there(self):
        for look in list(view.STORY_LOOK.values()) + list(view.DESCENT_LOOKS) + [x for x in view.CUT_A1.values() if x]:
            self.assertTrue(os.path.exists(os.path.join(HERE, 'art', 'look_%s.png' % look)), look)

    def test_a_need_day_becomes_pages_with_every_line_on_one(self):
        for cmd in [o['cmd'] for o in self.v.options() if o['cmd'] and o['cmd'].startswith('need ')]:
            v = view.View(self.v.screen, 7)
            v.c['day'], v.c['part'] = 5, 1
            v.do(cmd)
            self.assertTrue(v.pages, cmd)
            on_pages = ' '.join(l for _, lines, _k in v.pages for l, _ in lines).split()
            day = next((i for i, l in enumerate(v.said) if l.startswith('-- Day')), len(v.said))
            said = ' '.join(v.said[:day]).split()                    # the day turn stays with the city's log
            self.assertEqual(on_pages, said, cmd)
            room = (view.H - view.PAGE_PIC - 70) // (v.font.get_height() + 3)
            self.assertTrue(all(len(lines) <= room for _, lines, _k in v.pages), cmd)

    def test_the_descent_has_its_three_rooms_and_the_camp(self):
        self.v.do('need KEY-1 B')
        looks = [p[0] for p in self.v.pages]
        self.assertEqual(looks[0], 'key1_chair')
        for k in ('vault43_shaft', 'vault43_flooded', 'vault43_tide', 'vault43_engine'):
            self.assertIn(k, looks)

    def test_keys_and_clicks_read_on_and_the_last_page_gives_the_city_back(self):
        self.v.do('need KEY-1 A')
        n = len(self.v.pages)
        self.v.draw()
        self.v.key(Key(pygame.K_SPACE))
        self.assertEqual(self.v.page_at, 1 if n > 1 else 0)
        if n > 1:
            self.v.key(Key(pygame.K_PAGEUP, ''))                       # PgUp goes back a page
            self.assertEqual(self.v.page_at, 0)
            self.v.key(Key(pygame.K_PAGEDOWN, ''))
            self.assertEqual(self.v.page_at, 1)
        while self.v.pages:
            self.v.click((10, 10))
        self.v.draw()
        self.assertEqual(self.v.pages, [])
        self.v.do('need VOICE-0 talk') if any(o['cmd'] == 'need VOICE-0 talk' for o in self.v.options()) else None
        if self.v.pages:
            self.v.key(Key(pygame.K_ESCAPE, ''))
            self.assertEqual(self.v.pages, [])


@unittest.skipIf(pygame is None, 'needs pygame')
class ActEnd(unittest.TestCase):
    def setUp(self):
        pygame.init()
        self.v = view.View(pygame.display.set_mode((view.W, view.H)), 7)
        self.v.c['day'], self.v.c['part'] = 5, 1

    def test_the_act_ends_as_a_cut_six_shots_and_two_cards(self):
        v = self.v
        for step in range(400):
            if v.c.get('act_over'):
                break
            o = [x['cmd'] for x in v.options() if x['cmd']]
            need = [x for x in o if x.startswith('need ')]
            pick = need[0] if need else ('sleep' if 'sleep' in o else ('story' if 'story' in o else o[-1]))
            v.do(pick)
            if not v.c.get('act_over'):
                v.pages = []
        kinds = [p[2] for p in v.pages]
        self.assertEqual(kinds.count('shot'), 6)
        self.assertEqual(kinds.count('card'), 2)
        self.assertEqual([p[0] for p in v.pages if p[2] == 'shot'], ['a1_roof', 'a1_spire_lit', 'a1_key', 'a1_spire_out', None, 'a1_spire_lit'])
        while v.pages:
            v.draw(); v.read_on()


if __name__ == '__main__':
    unittest.main()
