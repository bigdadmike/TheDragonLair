"""0.4.21, by hand (a Caterer, Story-heavy, own dice): what an answer was good for, and a line for each of the four in the last fight."""
import json
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, 'tests')]
from clearance import world  # noqa: E402
from test_0420_a_hand_of_two import in_a_fight  # noqa: E402


class SmallWords(unittest.TestCase):
    def test_a_down_line_for_every_foe(self):
        for n in range(1, 7):
            with open(os.path.join(ROOT, 'clearance', 'data', 'mission%02d.json' % n), encoding='utf-8') as h:
                for sid, s in json.load(h)['Scenes'].items():
                    F = s.get('Fight')
                    if F:
                        L = [F['Down']] + F.get('Downs', [])
                        self.assertEqual(len(L), len(set(L)))
                        self.assertGreaterEqual(len(L), len(F['Foes']), (n, sid))

    def test_a_good_answer_says_what_it_was_good_for(self):
        good = bad = 0
        for seed in range(30):
            w = in_a_fight(seed=seed)
            w.report = {'by': 1, 'why': 'a lift button', 'cause': False}
            out = []
            how = next(k for k, a in world.orders_book()['Debrief']['Answers'].items() if a.get('Skills'))
            w._answered(how, out)
            ok = any('SUCCESS' in x for x in out)
            said = [x for x in out if x.startswith('It helps.')]
            self.assertEqual(len(said), int(ok))
            if ok:
                good += 1
                self.assertIn('on 16 or more now, and not on 10', said[0])
                self.assertTrue(any('on 16 or more' in x for x in out if 'votes' in x))
            else:
                bad += 1
        self.assertTrue(good and bad)

    def test_a_played_card_is_shredded_until_the_tea_break(self):
        w = in_a_fight()
        said = ' '.join(w.said) + ' '.join(str(c) for c in w.card_options() if c['form_code'].startswith('CARD '))
        self.assertIn('shredded', said)
        self.assertNotIn('spent until', said)
        me = w.team[0]
        me['cards_down'] = list(w.fight['hands'][me['name']][:1])
        out = w.next_mission()
        self.assertTrue(any('a tea break, and a new copy of the card that was shredded' in x for x in out))
        self.assertEqual(me['cards_down'], [])
        self.assertFalse(any('tea break, and' in x for x in w.next_mission()))

    def test_the_tray_says_where_the_hand_is(self):
        os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
        sys.path.insert(0, os.path.join(ROOT, 'view'))
        import pygame
        import play
        pygame.init()
        heads, draw = [], play.draw_framed_panel
        play.draw_framed_panel = lambda *a, **k: (heads.append(k.get('title') or ''), draw(*a, **k))[1]
        try:
            for mi, want in ((0, '2 in Hand, Page 1 and 2'), (1, '2 in Hand)'), (2, '2 in Hand, Page 2')):
                w = in_a_fight(mi=mi)
                v = play.View(pygame.display.set_mode((play.W, play.H)), w)
                del heads[:]
                v.draw()
                self.assertTrue(any(want in h for h in heads), (mi, heads))
        finally:
            play.draw_framed_panel = draw


if __name__ == '__main__':
    unittest.main()
