"""0.4.15: when the file is closed, the game says what became of the people you met, and of the four of you."""
import json
import os
import re
import sys
import unittest

os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
os.environ.setdefault('SDL_AUDIODRIVER', 'dummy')
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, 'view'), os.path.join(ROOT, 'tests')]
import pygame                                        # noqa: E402
from clearance import after, sheet, world            # noqa: E402
from test_046_side_stories import debrief            # noqa: E402


class Words(unittest.TestCase):
    A = world.data('after')

    def test_every_flag_it_asks_for_is_one_the_game_sets(self):
        text = ''.join(json.dumps(world.data('mission0%d' % n)) for n in range(1, 7)) + json.dumps(world.asides()) + json.dumps(world.visits())
        with open(os.path.join(ROOT, 'clearance', 'world.py'), encoding='utf-8') as f:
            code = f.read()
        for P in self.A['People']:
            for f in [P['Met']] + [x for L in P['Lines'] for x in L['If']]:
                k = f.split(':', 1)[-1]
                if k.startswith('been-'):
                    self.assertIn(k[5:], world.data('mission0' + f[1])['Scenes'], f)
                elif ':' in f:
                    self.assertTrue('"%s"' % k in text or "'%s'" % k in code, f)
                else:
                    self.assertIn(f, dict(world.asides(), **world.visits()))

    def test_all_eight_classes_and_somebody_is_always_told(self):
        self.assertEqual(sorted(self.A['Classes']), sorted(sheet.IN_HAND))
        for P in self.A['People']:
            if not P['Met'][0] == 'S':
                self.assertEqual(P['Lines'][-1]['If'], [], P['Who'])
        for k in ('S1', 'S2', 'S3'):
            ends = {s['Reward']['flag'] for s in world.asides()[k]['Scenes'].values() if s.get('Reward')}
            P = next(p for p in self.A['People'] if p['Met'] == k)
            self.assertEqual({L['If'][0].split(':')[1] for L in P['Lines']}, ends)

    def test_only_those_you_met(self):
        w = debrief(5)
        w.ever, w.flags = set(), set()
        self.assertEqual([who for who, _ in after.people(w)], ['The form'])
        w.ever = {'m1:delivered', 'm1:stamped', 'm1:honest', 'S3', 'S3:side03_done_reused', 'J1', 'J1:missed', 'J6', 'J6:clap_now'}
        got = dict(after.people(w))
        self.assertEqual(list(got), ['Mr Bertram Lowe, level 12', 'Mr Simon Reed, level 19', 'Deputy Officer Lionel Frayne, level 9', 'The form'])
        self.assertIn('IN TRANSIT', got['Mr Bertram Lowe, level 12'])
        w.ever.discard('m1:honest')
        self.assertIn('drawn by hand', dict(after.people(w))['Mr Bertram Lowe, level 12'])

    def test_the_four(self):
        w = debrief(5)
        for cls in self.A['Classes']:
            for well in (0, 1):
                w.team[0].update({'class': cls, 'well': well, 'frowns': 9, 'stars': 5, 'spares_used': 1, 'sat': 6, 'club_did': 3})
                for who, text in after.four(w):
                    self.assertNotIn('{', text)
                    self.assertFalse(re.search(r'\b(he|she|his|her|him)\b', text), text)
        w.team[1]['retired'] = True
        self.assertIn('has retired', after.four(w)[1][1])


class Pages(unittest.TestCase):
    def test_every_page_fits_and_can_be_turned(self):
        import play
        pygame.init()
        s = pygame.display.set_mode((play.W, play.H))
        v = play.View(s, display_surface=s)
        w = debrief(5)
        w.ever = {'m1:delivered', 'm1:stamped', 'm1:been-s3', 'm2:been-s3', 'm2:invented', 'm3:been-s2', 'm3:umbrella', 'm4:been-s3', 'm4:went-round', 'm4:rook', 'm4:asked',
                  'm5:been-s2', 'm5:seconded', 'm6:been-s2', 'm6:note', 'S1', 'S1:side01_done_tag', 'S2', 'S2:side02_done_round', 'S3', 'S3:side03_done_carved'} | {
                  x for n in range(1, 7) for x in ('J%d' % n, 'J%d:x' % n)}
        for m in w.team:
            m.update(frowns=9, stars=5, spares_used=1, sat=6)
        v.w, v.titled = w, True
        v.open_end(w)
        said, n = [], 0
        while v.page == 'after':
            v.draw()
            self.assertLessEqual(v.after_low, 920)
            said += [who for who, _ in v.after_pages()[v.after_at][1]]
            v.page_key(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN, unicode=''))
            n += 1
            self.assertLess(n, 12)
        self.assertEqual(len(said), 17 + 1 + 4)
        v.draw()
        self.assertEqual(v.page, 'end')
        v.page_items()[1][2]()
        self.assertEqual((v.page, v.after_at), ('after', n - 1))
        v.page_items()[1][2]()
        self.assertEqual(v.after_at, n - 2)
        for _ in range(3):
            v.page_items()[0][2]()
        self.assertEqual(v.page, 'title')


if __name__ == '__main__':
    unittest.main()
