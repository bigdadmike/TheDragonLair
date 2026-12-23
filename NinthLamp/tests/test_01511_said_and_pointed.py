"""0.15.11, two finds of a hand-played fight on the weir: a missed check says something, and A strikes the foe under the mouse."""
import os
import re
import sys
import unittest

os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
os.environ.setdefault('SDL_AUDIODRIVER', 'dummy')
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [HERE, os.path.join(HERE, 'view')]
import pygame  # noqa: E402
import play  # noqa: E402
from ninthlamp import fight as F, rng, rules, script, world  # noqa: E402


class Said(unittest.TestCase):
    def test_every_check_says_something_either_way(self):
        used = set()
        for n in range(1, 14):
            rng.init(1)
            ch = 'ch%02d' % n
            scenes = world.World(chapter=ch, seed=1).scenes
            for sid, sc in scenes.items():
                for i, r in enumerate(sc['Replies']):
                    ck = script.outcome(r['Leads'])['Check']
                    if not ck or ck['Skill'].lower().startswith('wisdom saving'):      # those tell each hero's roll and how it went
                        continue
                    for die in (1, 20):
                        w = world.World(chapter=ch, seed=1)
                        w.scene = {'Id': sid, 'Stage': 'pick', 'Next': None, 'Said': []}
                        if i not in w.visible():
                            m = re.match(r'\(With FLAG ([a-z0-9-]+)', r['Text'])
                            if not m:
                                continue
                            w.flags.append(m.group(1))
                            if i not in w.visible():
                                continue
                        w.replies()
                        rules.OWN_D20[:] = [die, die]
                        out = w.pick(w.visible().index(i))
                        rules.OWN_D20[:] = []
                        k = next(j for j, l in enumerate(out) if ' vs DC ' in l)
                        good = 'SUCCESS' in out[k]
                        said = (ck['Success'] if good else ck['Failure']) or w.unsaid(sid, r['Text'], good)
                        if not said and sid.endswith('s09c'):                          # Shakespeare's own line, in the code since NL-03
                            continue
                        self.assertTrue(said, (sid, r['Text'], good))
                        self.assertGreater(len(out), k + 1, (sid, r['Text'], out))
                        self.assertNotIn('{', ' '.join(out))
                        if w.unsaid(sid, r['Text'], good):
                            used.add((sid, r['Text']))
        have = {(s, t) for s, d in world.World._unsaid.items() if s != '_' for t in d}
        self.assertEqual(have - used, set())                                           # and no line is there for a reply that is not


class Pointed(unittest.TestCase):
    def test_a_strikes_the_one_under_the_mouse(self):
        pygame.init()
        screen = pygame.display.set_mode((play.W, play.H))
        rng.init(5)
        w = world.World(chapter='ch02', seed=5, own_dice=True, own_fight=True)
        w.scene = {'Id': 'ch02:s09', 'Stage': 'fight', 'Next': 'ch02:s10', 'Said': []}
        w.fight = f = F.Fight(w.party, ['.......', '...E.E.', '.......', '..P.P..', '.......', '.....E.', '.......'], first=True)
        v = play.View(screen, w)
        v.setup = None
        t = f.tok(f.current())
        free = [(t['X'] + dx, t['Y'] + dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1) if f.walkable(t['X'] + dx, t['Y'] + dy) and not f.b.at(t['X'] + dx, t['Y'] + dy)]
        two = f.standing('foe')[:2]
        for k, sq in zip(two, free):
            f.tok(k)['X'], f.tok(k)['Y'] = sq
        v.draw()
        ox, oy, cs = v.fight_geom
        for k in two:
            v.mouse = lambda k=k: (ox + f.tok(k)['X'] * cs + cs // 2, oy + f.tok(k)['Y'] * cs + cs // 2)
            v.draw()
            v.attack_key(f.current())
            self.assertIn(k, v.ask_die['Check']['Skill'])
            v.ask_die = None
        v.mouse = lambda: (-1, -1)
        v.attack_key(f.current())
        self.assertIn(f.aim(f.targets()), v.ask_die['Check']['Skill'])


if __name__ == '__main__':
    unittest.main()
