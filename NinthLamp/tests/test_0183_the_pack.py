"""0.18.3 (hand-play): P shows what the company carries and what each thing is for; and the pages open over a fight, as the line of keys has said since 0.15.5."""
import os
import re
import sys
import unittest

os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
os.environ.setdefault('SDL_AUDIODRIVER', 'dummy')
HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
sys.path[:0] = [HERE, os.path.join(HERE, 'view')]
import test_0156_tabletop as t56                 # noqa: E402
from test_0156_tabletop import setUpModule, view  # noqa: E402,F401
import pygame                                    # noqa: E402
import play                                      # noqa: E402
from ninthlamp import carried, party, world      # noqa: E402


def given():
    out = set()
    for f in sorted(os.listdir(os.path.join(HERE, 'data', 'story'))):
        if re.match(r'ch\d\d-.*\.md$', f):
            t = open(os.path.join(HERE, 'data', 'story', f), encoding='utf-8').read()
            out |= set(re.findall(r'(?:Do: |; |Leads to: )GIVE ([a-z-]+)', t))
    return out - {'item'}                                        # the writer's own note on how the word is used


def key(v, k):
    play.handle(v, v.w, pygame.event.Event(pygame.KEYDOWN, key=k, mod=0, unicode='', scancode=0))


class ThePack(unittest.TestCase):
    def test_everything_the_story_gives_has_its_line(self):
        know = {r['Id'] for r in carried.relics()} | set(carried.small())
        self.assertEqual(sorted(given() - know), [])
        self.assertGreater(len(given()), 15)

    def test_every_line_ends_and_none_has_a_long_dash(self):
        for k, t in carried.small().items():
            for s in [t['Text']] + [x['Text'] for x in t.get('Then', [])]:
                self.assertTrue(s.endswith(('.', '."', '?')), s)
                self.assertNotIn(chr(8212), s)

    def test_the_relics_stand_first_and_a_line_can_change(self):
        w = world.World(chapter='ch11', seed=3, heroes=party.ready_party(10))
        w.items = ['hand-lamp', 'torn-page', 'the-scale', 'oswins-spare-wick']
        r = carried.rows(w)
        self.assertEqual([x[0] for x in r], ['The Scale', 'The hand-lamp', 'The torn page', "Oswin's spare wick"])
        self.assertIn('It takes the memory of a kindness', r[0][1])
        self.assertIn('never been lit', r[3][1])
        w.chapter = 'ch12'
        self.assertIn('You will know which', carried.rows(w)[3][1])
        w.flags.append('has-the-scale')
        self.assertIn('it was right', carried.rows(w)[2][1])


class ThePagesOverAFight(unittest.TestCase):
    def setUp(self):
        self.v = view(t56.fight('ch01', 'ch01:s10', 'aldersford-green'))
        f = self.v.w.fight
        for _ in range(12):
            if f.hero_turn() and not f.can_light():
                break
            f.turn = (f.turn + 1) % len(f.order)
        self.assertTrue(f.hero_turn())

    def test_each_opens_and_closes_and_another_takes_over(self):
        v, f = self.v, self.v.w.fight
        was = (f.current(), f.acted, {k: (t['X'], t['Y']) for k, t in f.b.tokens.items()})
        key(v, pygame.K_p)
        self.assertEqual(v.journal_open, play.PACK)
        v.draw()
        key(v, pygame.K_j)
        self.assertIs(v.journal_open, True)
        v.draw()
        key(v, pygame.K_l)
        self.assertEqual(v.w.party[v.life_open]['Name'], f.current())       # whose turn it is
        v.draw()
        for k in (pygame.K_a, pygame.K_w, pygame.K_c):
            key(v, k)                                                      # nothing is ordered from behind a page
        self.assertTrue(v.page_open())
        key(v, pygame.K_SPACE)
        self.assertFalse(v.page_open())
        self.assertEqual(was, (f.current(), f.acted, {k: (t['X'], t['Y']) for k, t in f.b.tokens.items()}))

    def test_a_life_read_in_a_fight_has_the_fights_own_hit_points(self):
        v, f, said = self.v, self.v.w.fight, []
        n = f.current()
        f.tok(n)['Hp'] = 1
        v.open_page(life=v.whose_page())
        wrap = v.wrap
        v.wrap = lambda t, *a: said.append(t) or wrap(t, *a)
        v.draw()
        self.assertTrue(any(re.match('1 of \\d+ hit points', t) for t in said), said[:5])


if __name__ == '__main__':
    unittest.main()
