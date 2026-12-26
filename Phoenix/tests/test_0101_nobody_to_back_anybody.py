"""0.10.1 (NetRunner 12-23 08:24): three people with Paranoia, and no one can help anyone: the city goes on all the same."""
import os, random, subprocess, sys, unittest
os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
os.environ.setdefault('SDL_AUDIODRIVER', 'dummy')
HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
sys.path[:0] = [HERE, os.path.join(HERE, 'view'), os.path.join(HERE, 'tests')]
from phoenix import act2, act3, city, missions2, missions3, rounds, rules  # noqa: E402
from test_0100_flaws import made  # noqa: E402

ALL = ('marcus', 'flavia', 'jonah', 'nyx')


def crew(n):
    return [rules.new_character(k, 6, own=made(k, None, *(['Paranoia'] if i < n else []))) for i, k in enumerate(ALL)]


class NobodyToBackAnybody(unittest.TestCase):
    def test_every_round_has_a_button_and_help_only_where_there_is_some(self):
        for n in range(5):
            c = city.new_city(seed=3, crew=crew(n))
            c['at'] = act2.TERRACE
            for o in (act2._round_buttons(c, 'x', 'Go', ('Stealth', 'Tech'), 15, act2.TERRACE), act3._buttons(c, 'x', 'Go', ('Stealth', 'Tech'), (15,)), act3._buttons(c, 'x', 'Go', ('Tech',), (15, 17)),
                      missions3._round_buttons(c, 'RES-5', 'Go', ('Insight',), 15), missions3._buttons_RES(c, 'RES-5', missions3.W('RES-5'), ''), missions3._buttons_ZION(c, 'ZION-5', missions3.W('ZION-5'), ''),
                      missions3.seal(c)):
                self.assertEqual(len(o), 2 if n < 3 else 1, (n, o))
                self.assertEqual(['backs' in x['label'] for x in o], [False, True][:len(o)])
            self.assertEqual(act2.stair_help(c, 'A2-5') is None, n > 2)

    def test_the_best_of_them_asks_even_where_nobody_backs_them(self):
        c = city.new_city(seed=3, crew=crew(4))
        e, by = missions3._ask(c)
        self.assertIsNone(by)
        self.assertEqual(e['bonus'], max(x['bonus'] for x in rounds.entries(c['crew'], ('Insight',))))

    def test_three_and_four_of_them_come_to_the_end(self):
        for seed in range(6):
            r = random.Random(seed)
            c = city.new_city(seed=seed, crew=crew(3 + seed % 2))
            for _ in range(4000):
                if c['over']:
                    break
                o = [x for x in city.options(c) if x['cmd']]
                self.assertTrue(o)
                self.assertFalse([x['label'] for x in o if '...with Help' in x['label'] and x['cmd'].split()[0] in ('act2', 'act3', 'mission', 'hear')])
                try:
                    city.act(c, r.choice(o)['cmd'])
                except city.GoUnder:
                    break
            self.assertTrue(c['over'])
            self.assertEqual(c['act'], 3)


class Letters(unittest.TestCase):
    def test_the_growth_page_lives_through_a_second_start(self):
        """In a Python of its own: other tests here keep one window from beginning to end, and pygame.quit() closes that."""
        say = 'import pygame, growpage; pygame.init(); growpage.fonts(); pygame.quit(); pygame.init(); pygame.display.set_mode((64, 64)); print(growpage.fonts()["big"].render("again", True, (1, 2, 3)).get_width())'
        p = subprocess.run([sys.executable, '-c', 'import sys; sys.path[:0] = %r; %s' % ([HERE, os.path.join(HERE, 'view')], say)], capture_output=True, text=True, timeout=120)
        self.assertEqual(p.returncode, 0, p.stderr[-500:])
        self.assertGreater(int(p.stdout.split()[-1]), 20)


if __name__ == '__main__':
    unittest.main()
