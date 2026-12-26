"""0.15.11: the end of a chapter has a page of its own, in the words of the lives; F3 changes who rolls; the dark lets a walk go on."""
import os
import sys
import unittest

os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
os.environ.setdefault('SDL_AUDIODRIVER', 'dummy')
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [HERE, os.path.join(HERE, 'view')]
import pygame  # noqa: E402
import play  # noqa: E402
from ninthlamp import rng, saves, script, world  # noqa: E402

ALL = ['ch%02d' % n for n in range(1, 14)] + ['in%02d' % n for n in range(1, 10)]


def view(w):
    pygame.init()
    v = play.View(pygame.display.set_mode((play.W, play.H)), w)
    v.setup = None
    return v


def press(v, k):
    return play.handle(v, v.w, pygame.event.Event(pygame.KEYDOWN, key=k, mod=0, unicode='', scancode=0))


class ChapterEnds(unittest.TestCase):
    def test_every_chapter_has_its_name(self):
        names = [world.World.title_of(c) for c in ALL]
        self.assertTrue(all(names))
        self.assertEqual(names[1], 'What the River Owes')
        self.assertFalse([n for n in names if '(' in n or 'level' in n])

    def test_what_they_did_together_and_alone(self):
        w = world.World(chapter='ch02', seed=4)
        a, b, c, d = [h['Name'] for h in w.party]
        for h in (a, b, c, d):
            w.life(h, 'Crossed a bridge.')
        w.life(c, 'Found a slate.')
        both, own = w.this_chapter()
        self.assertIn('Crossed a bridge.', both)
        self.assertFalse(any('Set out on' in l for l in both + sum(own.values(), [])))      # that was before this chapter
        self.assertEqual((own[a], own[c]), ([], ['Found a slate.']))
        w2 = saves.world_from(saves.state_of(w))
        self.assertEqual(w2.this_chapter(), (both, own))

    def test_a_save_from_before(self):
        w = world.World(chapter='ch03', seed=4)
        d = saves.state_of(w)
        for bad in (None, 5, {'Galen': 'x'}):
            d['began'] = bad
            if bad is None:
                del d['began']
            both, own = saves.world_from(d).this_chapter()
            self.assertTrue(both or all(own.values()))

    def test_the_page_and_its_three_words(self):
        for c in ('ch02', 'ch05', 'in01', 'in05', 'ch12'):
            w = world.World(chapter=c, seed=4)
            for i in range(9):
                for h in w.party:
                    w.life(h['Name'], 'A thing they all did, the %d. of a good many, and it was long to tell.' % i)
                w.life(w.party[i % 4]['Name'], 'A thing of their own, the %d. of a good many, and it was longer to tell than you would think.' % i)
            w.scene, w.over = None, True
            v = view(w)
            self.assertTrue(v.chapter_done())
            v.draw()
            self.assertEqual([k for _, k in v.chapter_rects], ['next', 'journal', 'lives', 'pack'])
            self.assertTrue(all(r.left > 40 and r.right < play.W - 40 for r, _ in v.chapter_rects))
            play.handle(v, w, pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=v.chapter_rects[1][0].center))
            self.assertTrue(v.journal_open and v.w is w)
            v.open_page()
            press(v, pygame.K_RETURN)
            self.assertEqual(v.w.chapter, w.next_chapter_id())
            self.assertIn(v.w.title_of(v.w.chapter), v.msgs[0])

    def test_the_last_chapter_keeps_its_own_page(self):
        w = world.World(chapter='ch13', seed=4)
        w.scene, w.over = None, True
        w.flags.append(play.View.ENDINGS[0][0])
        v = view(w)
        self.assertTrue(v.the_end())
        self.assertFalse(v.chapter_done())

    def test_no_check_writes_its_own_button_into_a_life(self):
        """'Force it.: tried, and could not.' stood in a hero's life wherever no words were written for a check."""
        for c in ALL:
            rng.init(1)
            w = world.World(chapter=c, seed=1)
            for sid, sc in w.scenes.items():
                if sid[-4:] in ('s09a', 's09b', 's09c', 's09d'):
                    continue
                for r in sc['Replies']:
                    o = script.outcome(r['Leads'])
                    ck = o['Check']
                    if ck and (ck['SuccessDo'] or ck['FailureDo'] or o['Fight']) and not c.startswith('in'):
                        self.assertIsNotNone(w.life_checks.get(sid), (sid, r['Text']))


class InWhoseLife(unittest.TestCase):
    """Brogan's company, chapter 4: what one of them did stood in all four lives, and who forgot stood in none."""
    def at(self, sid, flags=(), items=()):
        w = world.World(chapter=sid[:4], seed=4)
        w.scene = {'Id': sid, 'Stage': 'pick', 'Said': []}
        w.flags += list(flags)
        w.items += list(items)
        return w

    def has(self, w, words):
        return [h['Name'] for h in w.party if any(words in l for l in h['Life'])]

    def test_the_ring_that_takes_reasons(self):
        from ninthlamp import rules
        for dice, kept, said in (([20, 1, 1, 20], 2, 'two of you keep'), ([20, 20, 20, 20], 4, 'all of you keep'), ([1, 1, 20, 1], 1, 'one of you keeps'), ([1, 1, 1, 1], 0, 'nobody keeps')):
            w = self.at('ch04:s06', ['undercroft-forgetting'])
            i = next(n for n, r in enumerate(w.replies()) if 'Tie yourselves' in r)
            self.assertIn('with a rope, and say', w.replies()[i])                 # they left the cord on its post
            rules.OWN_D20[:] = dice
            out = w.pick(i)
            rules.OWN_D20[:] = []
            self.assertIn(said, out[0])
            self.assertEqual(len(self.has(w, 'Kept hold of the reason')), kept)
            self.assertEqual(len(self.has(w, 'led by the hand')), 4 - kept)
            self.assertEqual(any('the others lead them' in l for l in out), 0 < kept < 4)
        w = self.at('ch04:s06', ['undercroft-forgetting'], ['grey-cord'])
        self.assertTrue(any('with the grey cord, and say' in r for r in w.replies()))
        w = self.at('ch04:s06', ['undercroft-bare'])
        w.pick(0)
        self.assertEqual((len(self.has(w, 'led by the hand')), len(self.has(w, 'an iron box'))), (0, 4))

    def test_a_class_is_trained_in_two_saves(self):
        from ninthlamp import rules
        self.assertEqual(set(rules.SAVES), set(rules.CLASSES))
        self.assertTrue(all(len(v) == 2 for v in rules.SAVES.values()))
        w = world.World(chapter='ch04', seed=4)
        for h in w.party:
            self.assertEqual(any(n == 'trained' for _, n in w.save_parts(h)), h['Class'] in ('Cleric', 'Druid', 'Paladin', 'Warlock', 'Wizard'), h['Class'])

    def test_who_paid_the_scale(self):
        w = self.at('ch04:s09', (), ['the-scale'])
        w.pick(0)
        self.assertEqual(w.scene['Stage'], 'choose')
        self.assertEqual(self.has(w, 'on the Scale'), [])
        w.choose_price(0)                                          # 0.16.0: first who takes it in hand
        self.assertEqual(self.has(w, 'on the Scale'), [])
        w.choose_price(0)
        self.assertEqual(len(self.has(w, 'on the Scale')), 1)


class WhoRolls(unittest.TestCase):
    def test_the_three_cards_hold_their_words(self):
        from ninthlamp import looks
        v = view(world.World(chapter='ch01', seed=4))
        for text in [t for _, t in looks.DICE_NAMES.values()] + [s[2] for s in looks.STYLES]:
            self.assertLessEqual(len(v.wrap(text, v.font, (play.W - 60 - 36) // 3 - 40)), 5, text)

    def test_f3_and_a_click(self):
        w = world.World(chapter='ch02', seed=4)
        v = view(w)
        seen = []
        for _ in range(3):
            press(v, pygame.K_F3)
            seen.append((w.own_dice, w.own_fight))
        self.assertEqual(seen, [(True, False), (True, True), (False, False)])
        v.draw()
        self.assertTrue(v.dice_rect.width > 20)
        play.handle_click(v, v.dice_rect.center)
        self.assertEqual((w.own_dice, w.own_fight), (True, False))


class TheDark(unittest.TestCase):
    def test_a_walk_goes_on_when_the_dark_has_spoken(self):
        w = world.World(chapter='ch02', seed=4)
        w.scene = None
        w.played = [s for s in w.scenes]
        w.map_id, w.x, w.y = 'overworld', 14, 9
        steps = w.path_to(18, 12)
        self.assertGreater(len(steps), 4)
        v = view(w)
        v.route, v.route_to, v.route_talk, v.route_wait = list(steps), (18, 12), None, 0
        w._dark_step = lambda: ['The dark sends one: a shape.']
        for _ in range(play.WALK_EVERY):
            v.walk_tick()
        self.assertTrue(v.route)
        self.assertLess(v.route_wait, 0)                      # it stands a moment, to be read
        for _ in range(60 * len(steps)):
            v.walk_tick()
        self.assertEqual((w.x, w.y), (18, 12))


if __name__ == '__main__':
    unittest.main()
