"""The city's map (Dexter 12-14, RIFT-09, view\\citymap.py): every district is on it once, a click is only ever a walk the
engine offers, and drawing it changes nothing in the city."""
import copy
import os
import sys
import unittest

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, 'view'))
from phoenix import city as C  # noqa: E402

try:
    os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
    import pygame  # noqa: E402
    import citymap  # noqa: E402
except ImportError:
    pygame = None


@unittest.skipIf(pygame is None, 'needs pygame')
class CityMap(unittest.TestCase):
    def setUp(self):
        pygame.init()
        self.scr = pygame.display.set_mode((1024, 720))
        self.rect = (24, 24, 976, 470)

    def test_every_district_has_a_plate_inside_the_picture_and_none_overlap(self):
        c = C.new_city(seed=7)
        for rect in (self.rect, (10, 158, 754, 366), (10, 158, 754, 300)):       # full width, and beside the city screen's side panel
            hits = citymap.draw(self.scr, rect, c, 0.0)
            self.assertEqual(sorted(n for _, n in hits), sorted(d['Id'] for d in c['data']['Districts']))
            box = pygame.Rect(rect)
            for i, (r, n) in enumerate(hits):
                self.assertTrue(box.contains(r), (rect, n))
                for r2, n2 in hits[i + 1:]:
                    self.assertFalse(r.colliderect(r2), (rect, n, n2))

    def test_a_click_is_a_walk_the_engine_offers(self):
        c = C.new_city(seed=7)
        hits = citymap.draw(self.scr, self.rect, c, 0.0)
        offered = {o['cmd'] for o in C.options(c)}
        walks = 0
        for r, n in hits:
            cmd = citymap.click(c, hits, r.center)
            self.assertEqual(cmd, 'go %s' % n if 'go %s' % n in offered else None)
            walks += cmd is not None
        self.assertEqual(walks, sum(1 for o in offered if o.startswith('go ')))
        self.assertIsNone(citymap.click(c, hits, (1, 1)))

    def test_it_draws_every_day_of_a_played_city_and_changes_nothing(self):
        for seed in (3, 7):
            c = C.new_city(seed=seed)
            for day in range(8):
                C.options(c)                                        # RIFT-15: the needs' state is made on first asking; that is not the map's doing
                before = copy.deepcopy({k: v for k, v in c.items() if k not in ('dice', 'data')})
                citymap.draw(self.scr, self.rect, c, day * 0.3)
                self.assertEqual(before, {k: v for k, v in c.items() if k not in ('dice', 'data')})
                C.bot(c, 'careful', days=1)

    def test_a_closed_district_and_a_city_with_other_names_still_draw(self):
        c = C.new_city(seed=7)
        c['closed'] = {'the-underveil': c['day']}
        c['flux']['the-underveil'] = 10
        citymap.draw(self.scr, self.rect, c, 0.5)
        d = copy.deepcopy(c['data'])
        for x in d['Districts']:
            x['Id'] = 'x-' + x['Id']
            x['Links'] = ['x-' + e for e in x['Links']]
        d['Start'] = 'x-' + d['Start']
        c2 = C.new_city(data=d, seed=1)
        self.assertEqual(len(citymap.draw(self.scr, self.rect, c2, 0.0)), len(d['Districts']))


if __name__ == '__main__':
    unittest.main()
