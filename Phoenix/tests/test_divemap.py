"""The dive's node map (Dexter 12-14, view\\divemap.py): it draws what the divers know and nothing more, the same way every time,
and never changes the dive."""
import copy
import os
import sys
import unittest

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, 'view'))
from phoenix import metasphere as M, rules as R  # noqa: E402

try:
    os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
    import pygame  # noqa: E402
    import divemap  # noqa: E402
except ImportError:
    pygame = None


@unittest.skipIf(pygame is None, 'needs pygame')
class DiveMap(unittest.TestCase):
    def setUp(self):
        pygame.init()
        self.scr = pygame.display.set_mode((1024, 720))
        self.rect = (24, 24, 976, 470)

    def dive(self, seed=11, depth='fractured', owner='power'):
        return M.start(M.generate(seed, depth, owner, 'thick'), R.new_crew(), seed=seed)

    def test_layers_stack_top_to_bottom_and_places_do_not_move(self):
        for seed in range(1, 13):
            site = M.generate(seed, 'fractured', 'power', 'thick')
            pos = divemap.layout(site, (0, 26, 976, 440))
            self.assertEqual(pos, divemap.layout(site, (0, 26, 976, 440)))
            ys = {name: [pos[n][1] for n in site['nodes'] if site['nodes'][n]['layer'] == name] for name in ('surface', 'deep', 'fractured')}
            self.assertLess(max(ys['surface']), min(ys['deep']))
            self.assertLess(max(ys['deep']), min(ys['fractured']))
            pts = list(pos.values())
            for i, a in enumerate(pts):                            # no two nodes on top of each other
                for b in pts[i + 1:]:
                    self.assertGreater(abs(a[0] - b[0]) + abs(a[1] - b[1]), 2 * divemap.R)

    def test_at_the_start_only_the_plaza_is_known_and_its_streams_end_in_points(self):
        d = self.dive()
        seen, stubs, streams = divemap.known(d)
        self.assertEqual(seen, {d['site']['start']})
        self.assertEqual(set(stubs), set(d['site']['nodes'][d['at']]['exits']))       # the hidden stream is not shown until found
        hits = divemap.draw(self.scr, self.rect, d, 0.0)
        self.assertEqual({n for _, n in hits}, seen | set(stubs))

    def test_a_click_is_only_ever_a_move_the_engine_offers(self):
        d = self.dive()
        hits = divemap.draw(self.scr, self.rect, d, 0.0)
        offered = {o['cmd'] for o in M.options(d)}
        for r, n in hits:
            cmd = divemap.click(d, hits, r.center)
            self.assertTrue(cmd is None or cmd in offered)
        nxt = d['site']['nodes'][d['at']]['exits'][0]
        r = next(r for r, n in hits if n == nxt)
        self.assertEqual(divemap.click(d, hits, r.center), 'go %s' % nxt)
        self.assertIsNone(divemap.click(d, hits, (2, 2)))

    def test_it_draws_every_step_of_a_dive_and_changes_nothing(self):
        for seed in (3, 7, 11):
            for depth, owner in (('deep', 'company'), ('fractured', 'power')):
                d = self.dive(seed, depth, owner)
                for step in range(40):
                    if d['over']:
                        break
                    before = copy.deepcopy({k: v for k, v in d.items() if k != 'dice'})
                    divemap.draw(self.scr, self.rect, d, step * 0.2)
                    self.assertEqual(before, {k: v for k, v in d.items() if k != 'dice'})
                    M.bot(d, 'careful', limit=1)

    def test_no_green_on_the_net(self):                           # green is the Breach, and only the Breach
        d = self.dive()
        M.bot(d, 'careful', limit=6)
        self.scr.fill((0, 0, 0))
        divemap.draw(self.scr, self.rect, d, 0.3)
        for x in range(30, 990, 7):
            for y in range(30, 480, 7):
                r_, g_, b_ = tuple(self.scr.get_at((x, y)))[:3]
                self.assertFalse(g_ > 120 and g_ > r_ + 40 and g_ > b_ + 40, (x, y, r_, g_, b_))


if __name__ == '__main__':
    unittest.main()
