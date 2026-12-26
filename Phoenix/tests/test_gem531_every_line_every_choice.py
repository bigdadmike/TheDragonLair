"""GEM-531: every new line can be read and every choice can be seen, in both windows. Walks 60 Preludes and 40 city lives."""
import os
import random
import re
import sys
import unittest

os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
os.environ.setdefault('SDL_AUDIODRIVER', 'dummy')
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
sys.path.insert(0, os.path.join(HERE, '..', 'view'))
try:
    import pygame
    import city as cityview  # noqa: E402  view/city.py
    import citymap
    import play
except ImportError:
    pygame = None
from phoenix import city, game  # noqa: E402


class Key(object):
    type = 0

    def __init__(self, key, ch=''):
        self.key, self.unicode = key, ch


class Ink(object):
    """A font that writes down every line it is asked to draw."""
    seen = []

    def __init__(self, f):
        self.f = f

    def render(self, text, *a, **k):
        Ink.seen.append(text)
        return self.f.render(text, *a, **k)

    def __getattr__(self, n):
        return getattr(self.f, n)


def squash(lines):
    return ''.join(''.join(lines).split())


@unittest.skipIf(pygame is None, 'pygame is not installed')
class Everything(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.init()
        cls.scr = pygame.display.set_mode((play.W, play.H))

    def spy(self, v):
        for n in ('font', 'small', 'big'):
            setattr(v, n, Ink(getattr(v, n)))
        Ink.seen = []
        return v

    # -------------------------------------------------------------- the Prelude
    def all_new_lines(self, v):
        """What a player can read by staying on this screen and reading back."""
        got, was = set(), None
        fight = v.st['Screen'] == 'fight' and not v.reading
        if fight:
            v.key(Key(pygame.K_l))
        for _ in range(60):
            Ink.seen = []
            v.draw()
            got |= set(Ink.seen)
            if v.back_up == was or v.seen[0] < v.seen[2] - v.new_rows:     # past the oldest of the new lines
                break
            was = v.back_up
            v.key(Key(pygame.K_PAGEUP))
        if fight:
            v.key(Key(pygame.K_l))
        v.back_up = 0
        return got

    def test_a_short_box_skips_nothing(self):
        """Webz, 0.7.4: with a box of 8 lines, Page Up went back 8 and the two marks covered 2 that were never shown."""
        lines = ['line number %d.' % i for i in range(60)]
        for rows in range(3, 16):
            for step in ('key', 'press', 'wheel'):
                v = self.spy(play.View(self.scr, game.new_game(1)))
                lh = v.small.get_height() + 3
                for _ in range(80):
                    v.draw_words(lines, len(lines), 0, 0, 600, rows * lh)
                    if v.seen[0] == 0:
                        break
                    if step == 'key':
                        v.key(Key(pygame.K_PAGEUP))
                    elif step == 'press':
                        v.do('log:up')
                    else:
                        v.read_back(3)
                missing = [ln for ln in lines if not any(ln in s for s in Ink.seen)]
                self.assertEqual(missing, [], '%d rows, by %s' % (rows, step))

    def test_sixty_preludes(self):
        most, faces, met = 0, set(), set()                           # met: a list or a result seen once is not drawn again
        for seed in range(60):
            r = random.Random(seed)
            v = self.spy(play.View(self.scr, game.new_game(seed)))
            for step in range(900):
                sc, read = v.st['Screen'], bool(v.reading)
                if sc == 'end' and not v.reading:
                    break
                if sc == 'cut' and not v.reading:
                    v.do(r.choice(v.options())[1])
                elif sc == 'crew' and not v.reading:                 # 0.8.2: two doors, on a page of their own (test_082)
                    v.do('crew:iconic')
                else:
                    while v.roll:                                    # 0.8.5: a die of the player's own (test_085 looks at its page)
                        a = v.roll['ask']
                        v.do('die:%d' % r.randint(a['N'], a['N'] * a['Sides']))
                    sc, read = v.st['Screen'], bool(v.reading)
                    if sc in ('end', 'cut', 'crew', 'own') and not read:
                        continue
                    opts = v.options()
                    most = max(most, len(opts)) if sc != 'grow' else most     # 0.10.0: that page has its own keys: Enter, and 1 to 6
                    v.die_t = 9.0
                    same = (sc, read, len(v.log) > 8, tuple(opts))
                    if same not in met:
                        met.add(same)
                        v.draw()
                        rows = [(b, c) for b, c in v.buttons if not c.startswith('log:')]
                        if sc == 'roll' and not read:                # 0.8.5: the d20's own twenty numbers
                            self.assertEqual([c for _, c in rows], ['die:%d' % i for i in range(1, 21)] + ['die:game', 'die:back'])
                        else:
                            self.assertEqual([c for _, c in rows], [c for _, c in opts], '%s, seed %d' % (sc, seed))
                            faces.add((v.layout[0], v.layout[1].get_height()))
                        for i, (b, _) in enumerate(rows):
                            self.assertTrue(self.scr.get_rect().contains(b), (sc, b))
                            self.assertFalse(any(b.colliderect(b2) for b2, _ in rows[i + 1:]))
                    if sc == 'roll' and not v.reading:
                        v.do('typed:%d' % r.randint(1, 20))
                    else:
                        v.do(r.choice(opts)[1])
                # every line that came of it can be read, on this screen, before anything else is done
                if v.st['Out'] and not v.roll and not read and tuple(v.st['Out']) not in met:
                    met.add(tuple(v.st['Out']))
                    got = self.all_new_lines(v)
                    wd = 0
                    for raw in v.st['Out']:
                        want = [ln for ln in raw.split()]
                        if want:
                            text = squash(got)
                            self.assertIn(want[-1], ' '.join(got), (sc, raw))
                            self.assertTrue(all(w in text for w in want), (sc, v.st['Screen'], raw))
            else:
                self.fail('seed %d never ended' % seed)
        self.assertGreater(most, 9)                                  # the walk met lists that nine keys could not reach
        self.assertLessEqual(most, len(play.KEYS))                   # and every choice has a key of its own
        self.assertTrue(all(h >= v.tiny.get_height() for _, h in faces), faces)       # in letters of the usual size, or one size down where
        # this machine's fonts run wide (Webz, 0.7.6); never in the last resort's

    def test_the_tenth_and_eleventh_choice_have_keys(self):
        v = play.View(self.scr, game.new_game(3))
        done = []
        v.options = lambda: [('choice %d' % i, 'c%d' % i) for i in range(11)]
        v.do = done.append
        v.st['Screen'] = 'fight'
        v.key(Key(pygame.K_0, '0'))
        v.key(Key(pygame.K_MINUS, '-'))
        self.assertEqual(done, ['c9', 'c10'])

    def test_the_first_turn_of_part_one_offers_nyx(self):
        v = play.View(self.scr, game.new_game(1))
        for c in ('cut:skip', 'go:style', 'style:thick', 'dice:game', 'crew:iconic', 'cut:skip'):
            v.do(c)
        v.do(v.options()[0][1])
        v.draw()
        self.assertEqual(v.st['Screen'], 'assign')
        self.assertIn('help:Marcus Antonius|Nyx', [c for _, c in v.buttons])

    # -------------------------------------------------------------- the city
    def city_lines(self, v):
        got = set()
        Ink.seen = []
        v.draw()
        got |= set(Ink.seen)
        for _ in range(40):
            if v.pages:
                Ink.seen = []
                v.draw()
                got |= set(Ink.seen)
                if v.page_at + 1 >= len(v.pages):
                    break
                v.page_at += 1
                continue
            if v.back_up is None and not v.cut_off:
                break
            v.key(Key(pygame.K_PAGEUP if v.back_up is None else pygame.K_PAGEDOWN))
            if v.back_up is None:
                break
            Ink.seen = []
            v.draw()
            got |= set(Ink.seen)
        v.page_at = 0
        v.back_up = None
        return got

    def test_forty_city_lives(self):
        most, met = 0, set()
        for seed in range(40):
            r = random.Random(1000 + seed)
            v = self.spy(cityview.View(self.scr, seed))
            for step in range(45):
                if v.pages:
                    v.pages, v.page_at = [], 0
                o = v.options()
                if not o:
                    break
                most = max(most, len(o))
                v.at = None
                live = [x for x in o if x['cmd'] is not None]
                v.draw()
                rows = [(b, c) for b, c in v.buttons if not c.startswith('log:')]
                self.assertEqual([c for _, c in rows], [x['cmd'] for x in live])
                page = any(str(x['cmd']).startswith('gift take') or str(x['cmd']).startswith('gift trait') for x in live)      # 0.10.0: a page of its own, over the whole window
                for b, _ in rows:
                    self.assertTrue(self.scr.get_rect().contains(b) and (b.y >= 150 or page), (seed, step, b))
                if step % 9 == 0 and not page:                       # from the keyboard: each choice, whole
                    for x in live:
                        v.key(Key(pygame.K_DOWN))
                        self.assertEqual(o[v.at]['cmd'], x['cmd'])
                        Ink.seen = []
                        v.draw()
                        self.assertTrue(squash([v.whole(x)]) in squash(Ink.seen), x['label'])
                for x in live:
                    if 'ACT ENDS' in x['label']:                     # before the press, with nothing chosen
                        v.at, Ink.seen = None, []
                        v.draw()
                        self.assertTrue(any(s.startswith('THE ACT ENDS TONIGHT') for s in Ink.seen))
                v.do(r.choice(live)['cmd'])
                if tuple(v.said) not in met:
                    met.add(tuple(v.said))
                    text = squash(self.city_lines(v))
                    for raw in v.said if not v.pages else []:
                        if not v.d and raw.startswith(city.district(v.c)['Name'].upper() + ', '):
                            continue                                 # the plate says it
                        if raw.startswith('You: '):                  # 0.10.3: drawn, with the same numbers, where there is room for the picture
                            Ink.seen = []
                            v.draw()
                            for n in re.findall(r'\d+ of \d+', raw):
                                self.assertTrue(squash([n]) in squash(Ink.seen), (seed, step, raw, n))
                            continue
                        self.assertTrue(all(w in text for w in raw.split()), (seed, step, raw))
        self.assertGreater(most, 17)

    def test_the_act_ends_is_said_first(self):
        c = city.new_city(seed=5)
        c['day'], c['part'] = 12, 1
        n = c['needs']
        n['stage']['REASON'], n['day']['REASON'] = 1, 10
        v = cityview.View(self.scr, c=c)
        x = next(x for x in v.options() if 'ACT ENDS TONIGHT' in x['label'])
        for width in (play.W - play.SIDE - 70,):
            self.assertTrue(v.clip_choice(x, width).startswith('THE ACT ENDS TONIGHT'))
        self.assertIn(x['cmd'], [o['cmd'] for o in city.options(c)])

    def test_the_map_never_closes_the_window(self):
        v = cityview.View(self.scr, 7)
        real = v.options()
        for n in (3, 12, 20, 26, 28):
            v.options = lambda n=n: (real * 5)[:n]
            v.map_on = False
            v.key(Key(pygame.K_TAB))
            v.draw()
            self.assertEqual(len(v.map_hits), len(v.c['data']['Districts']), n)
            v.key(Key(pygame.K_TAB))
            v.draw()
            self.assertTrue(v.buttons)
        for h in (0, 1, 30, citymap.MIN_H - 1):
            self.assertEqual(citymap.draw(self.scr, (10, 160, 700, h), v.c), [])

    def test_a_result_is_not_hidden_by_the_pointer_on_the_next_list(self):
        v = self.spy(cityview.View(self.scr, 7))
        real = pygame.mouse.get_pos
        try:
            v.draw()
            at = v.buttons[-1][0].center
            pygame.mouse.get_pos = lambda: at
            v.draw()
            v.click(at)
            v.draw()
            self.assertIsNone(v.at)                                  # the pointer has not moved since the press
            self.assertIsNone(v.shown_whole)
        finally:
            pygame.mouse.get_pos = real


if __name__ == '__main__':
    unittest.main()
