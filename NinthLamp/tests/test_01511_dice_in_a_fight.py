"""0.15.11: a player who rolls the fights too is asked for each d20 of a hero's, and for no other."""
import os
import sys
import unittest

os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
os.environ.setdefault('SDL_AUDIODRIVER', 'dummy')
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [HERE, os.path.join(HERE, 'view')]
import pygame  # noqa: E402
import play  # noqa: E402
from ninthlamp import fight as F, looks, party, rng, rules, saves, world  # noqa: E402




def key(v, k, u=''):
    play.handle(v, v.w, pygame.event.Event(pygame.KEYDOWN, key=k, mod=0, unicode=u, scancode=0))


def number(v, n):
    for c in str(n):
        key(v, ord(c), c)
    key(v, pygame.K_RETURN, '\r')


class Dice(unittest.TestCase):
    def setUp(self):
        rules.OWN_D20[:] = []
        pygame.init()
        self.screen = pygame.display.set_mode((play.W, play.H))

    def fight(self, **kw):
        rng.init(kw.pop('seed', 5))
        lvl = kw.pop('level', 2)
        w = world.World(chapter='ch02', seed=5, own_dice=True, own_fight=kw.pop('own_fight', True))
        for h in w.party:
            h['Level'] = lvl
        w.scene = {'Id': 'ch02:s09', 'Stage': 'fight', 'Next': 'ch02:s10', 'Said': []}
        rows = ['.......', '...E.E.', '.......', '..P.P..', '.......', '.....E.', '.......']
        w.fight = F.Fight(w.party, rows, first=True, **kw)
        v = play.View(self.screen, w)
        v.setup = None
        return v, w

    def to_reach(self, v, w):
        """A foe is put beside the hero whose turn it is."""
        f = w.fight
        f._drain()
        t = f.tok(f.current())
        k = f.standing('foe')[0]
        free = next((t['X'] + dx, t['Y'] + dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1) if f.walkable(t['X'] + dx, t['Y'] + dy) and not f.b.at(t['X'] + dx, t['Y'] + dy))
        f.tok(k)['X'], f.tok(k)['Y'] = free
        return f.current(), k

    def test_a_blow_waits_for_the_die_and_uses_it(self):
        for d in (1, 20):
            v, w = self.fight()
            who, foe = self.to_reach(v, w)
            hp, at = w.fight.tok(foe)['Hp'], rng.state()
            v.strike(foe)
            self.assertEqual(v.ask_die['Check']['Hero'], who)
            self.assertEqual((w.fight.tok(foe)['Hp'], w.fight.acted, rng.state()), (hp, False, at))       # nothing has happened yet
            v.draw()
            number(v, d)
            if d == 1 and next(h for h in w.party if h['Name'] == who)['Species'] == 'Halfling':      # 0.18.0: thrown again
                self.assertIn('again', v.ask_die['Check']['Skill'])
                number(v, 1)
            self.assertIsNone(v.ask_die if w.fight and w.fight.current() == who else None)
            line = [m for m in v.msgs if m.startswith('[ROLL] %s' % who)][-1]
            self.assertIn('d20 %d ' % d, line)
            self.assertIn('MISS' if d == 1 else 'HIT', line)
            self.assertEqual(rules.OWN_D20, [])

    def test_escape_gives_the_blow_back(self):
        v, w = self.fight()
        who, foe = self.to_reach(v, w)
        v.strike(foe)
        key(v, pygame.K_ESCAPE)
        self.assertIsNone(v.ask_die)
        self.assertEqual((w.fight.current(), w.fight.acted), (who, False))

    def test_two_blows_ask_for_two_dice(self):
        v, w = self.fight(level=5)
        for _ in range(12):
            who, foe = self.to_reach(v, w)
            if w.fight.tok(who)['Hero']['Class'] in F.EXTRA_ATTACK:
                break
            w.fight.turn = (w.fight.turn + 1) % len(w.fight.order)
        self.assertIn(w.fight.tok(who)['Hero']['Class'], F.EXTRA_ATTACK)
        w.fight.tok(foe)['Hp'] = w.fight.tok(foe)['Max'] = 99
        v.strike(foe)
        number(v, 15)
        self.assertEqual(len(v.ask_die['Got']), 1)
        v.draw()
        self.assertTrue(any('d20 15 ' in m for m in v.msgs))                 # the first blow is told before the second is asked for
        key(v, pygame.K_ESCAPE)
        self.assertTrue(v.ask_die)
        number(v, 3)
        mine = [m for m in v.msgs if m.startswith('[ROLL] %s, ' % who) and 'initiative' not in m]
        self.assertEqual([('d20 15 ' in m, 'd20 3 ' in m) for m in mine], [(True, False), (False, True)])

    def test_the_same_dice_make_the_same_fight(self):
        """Typing the numbers the game would have rolled is the game's fight, line for line."""
        def play_it(own):
            v, w = self.fight(own_fight=own, seed=9)
            told = []
            for _ in range(60):
                f = w.fight
                if not f or f.over:
                    break
                ts = f.targets()
                go = f.walk_up() if not ts else None
                if go:
                    for dx, dy in f.path(*go[1]):
                        w.fight_do('step', dx, dy)
                what = 'attack' if f.targets() else 'end'
                got = []
                while own:
                    ck = w.fight_ask(what, (), got)
                    if not ck:
                        break
                    got.append(rng.aside(len(got), 1, 20))
                if not own:                                             # the other run's typed dice, in the same places
                    got = dice.pop(0) if dice else []
                else:
                    dice.append(list(got))
                rules.OWN_D20[:] = got
                told += w.fight_do(what)
                left, rules.OWN_D20[:] = list(rules.OWN_D20), []
                self.assertEqual(left, [])                              # as many as were asked for, and no more
            return told
        dice = []
        a = play_it(True)
        b = play_it(False)
        self.assertTrue(any('trained' in l for l in a))
        self.assertEqual(a, b)

    def test_the_game_rolls_it_for_you_and_never_twice(self):
        v, w = self.fight()
        who, foe = self.to_reach(v, w)
        v.strike(foe)
        a = rng.aside(0, 1, 20)
        self.assertEqual(a, rng.aside(0, 1, 20))
        key(v, pygame.K_g, 'g')
        self.assertTrue(any('d20 %d ' % a in m for m in v.msgs if m.startswith('[ROLL] %s, ' % who)))

    def test_only_who_asked_for_it(self):
        v, w = self.fight(own_fight=False)
        who, foe = self.to_reach(v, w)
        v.strike(foe)
        self.assertIsNone(v.ask_die)

    def test_kept_with_the_company(self):
        w = world.World(chapter='ch01', seed=3, own_dice=True, own_fight=True)
        w2 = saves.world_from(saves.state_of(w))
        self.assertTrue(w2.own_fight)
        d = saves.state_of(w)
        del d['own_fight']                                              # a save of 0.15.10: the fights stay the game's
        self.assertFalse(saves.world_from(d).own_fight)
        self.assertTrue(w2.next_chapter().own_fight if hasattr(w2, 'next_chapter') else True)

    def test_the_first_page_offers_it(self):
        self.assertEqual([k for k, _ in looks.DICE], ['game', 'mine', 'all'])
        self.assertEqual(set(looks.DICE_NAMES), {'game', 'mine', 'all'})


if __name__ == '__main__':
    unittest.main()
