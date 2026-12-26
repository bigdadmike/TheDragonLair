"""CLEARANCE 0.4.4 (GEM-563, GEM-717): your own dice, lines that match what you did, the last Spare, and keys that come without a key."""
import copy
import os
import random
import re
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, 'view')]
os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
os.environ.setdefault('SDL_AUDIODRIVER', 'dummy')

from clearance import rules, saves
from clearance.world import World

try:
    import pygame
    import play
except ImportError:
    pygame = None


def ready(seed=3, name='Hester Pym', cls='Archivist', own=True):
    w = World(seed)
    for cmd in ('ring', 'style thick', 'dice own' if own else 'dice sunny', 'name ' + name, 'class ' + cls, 'score auto'):
        w.act(cmd)
    for _ in range(2):
        w.act(w.options()[0][1])
    for cmd in ('sign', 'envelope', 'begin'):
        w.act(cmd)
    return w


def in_fight(seed=3, **k):
    w = ready(seed, **k)
    w.act('pick go') if any(c == 'pick go' for _, c in w.options()) else None
    F = next(sc['Fight'] for sc in w.mission['Scenes'].values() if sc.get('Fight'))
    w._fight_start(F)
    w.scene = next(k for k, sc in w.mission['Scenes'].items() if sc.get('Fight'))
    return w


class OwnDice(unittest.TestCase):
    def test_asking_plays_nothing(self):
        w = in_fight()
        before = saves.state_of(w)
        self.assertEqual(w.wants('fight hit 0'), 'Hester Pym attacks')
        self.assertEqual(saves.state_of(w), before)

    def test_every_d20_of_yours_is_asked_for_and_none_is_left_over(self):
        """Whole random games with own dice: SUNNY is never quietly given one of yours, and every number is used by the card it was rolled for."""
        asked, kinds = 0, set()
        for seed in range(24):
            r, w = random.Random(seed), ready(seed, cls=('Archivist', 'Courier', 'Morale Officer', 'Lift Attendant')[seed % 4])
            for _ in range(260):
                if w.screen == 'over':
                    break
                cmd = r.choice(w.options())[1]
                kept = list(w.hold['given']) if w.hold and cmd == 'opinion go' else []      # 0.4.9: thrown for the second opinion, and used now
                given = []
                while w.wants(cmd, given):
                    what = w.wants(cmd, given)
                    kinds.add(re.sub('^[A-Z][a-z]+ [A-Z][a-z]+', 'X', what))
                    given.append(r.randint(1, 20))
                    asked += 1
                n = len(w.dice.log)
                w.act_with(cmd, given)
                rolled = [v for what, sides, v in w.dice.log[n:] if sides == 20]
                self.assertEqual((w.dice.given, w.dice.asking), ([], False))
                if w.hold:                                       # nothing is played yet: the dice wait on the card
                    self.assertEqual(w.hold['given'], given)
                    continue
                given = kept + given
                for g in given:
                    self.assertIn(g, rolled)
                    rolled.remove(g)
                self.assertFalse([1 for what, sides, v in w.dice.log[n:] if sides == 20 and what.startswith(w.team[0]['name']) and v not in given])
        self.assertGreater(asked, 300)
        for k in ('X attacks', 'X, the Review', 'X, was anyone looking'):
            self.assertIn(k, kinds)
        self.assertTrue(any('second die' in k for k in kinds), kinds)

    def test_no_roll_no_question(self):
        w = ready()
        self.assertEqual([c for _, c in w.options() if w.wants(c) and 'DC' not in _ and '%' not in _ and 'check' not in _
                          and not next(x for x in w.mission['Scenes'][w.scene]['Choices'] if x['Id'] == c.split()[1])['Do'].get('seen_frown')], [])
        s = ready(own=False)
        self.assertEqual([c for _, c in s.options() if s.wants(c)], [])

    def test_sunny_may_roll_one(self):
        w = in_fight()
        out = w.act_with('fight hit 0', [None])
        self.assertTrue(any('[ROLL]' in x for x in out))

    def test_two_dice_are_both_named(self):
        d = rules.Dice(1)
        d.forced = [9, 13]
        r = rules.check(d, 2, 12, adv=1)
        self.assertEqual((rules.said(r), r['ok']), ('13 (of 9 and 13)', True))
        d.forced = [9]
        self.assertEqual(rules.said(rules.check(d, 2, 12)), '9')


class TrueLines(unittest.TestCase):
    def debrief(self, mi, flags):
        w = ready()
        from clearance import world
        w.mi, w.mission = mi, world.data(w.missions[mi])
        w.flags = set(flags)
        return '\n'.join(w.goto('end'))

    def test_the_file_room(self):
        self.assertIn('file room again', self.debrief(5, ['been-s3']))
        home = self.debrief(5, ['been-s2'])
        self.assertIn('which is better."', home)
        self.assertNotIn('file room', home)

    def test_granny(self):
        self.assertIn('kind to her', self.debrief(1, ['truth']))
        self.assertNotIn('kind to her', self.debrief(1, ['turned']))
        self.assertIn('a kettle that should not exist', self.debrief(1, ['turned']))

    def test_ms_thrupp(self):
        for met, again in ((True, True), (False, False)):
            w = ready()
            if met:
                w.flags.add('thrupp')
            for _ in range(3):
                w.next_mission()
            texts = [c['Text'] for sc in w.mission['Scenes'].values() for c in sc.get('Choices', []) if 'Thrupp' in c['Text']]
            self.assertEqual(len(texts), 1)
            self.assertEqual('again' in texts[0], again)
            back, _ = saves.world_from(saves.state_of(w))
            self.assertEqual([c['Text'] for sc in back.mission['Scenes'].values() for c in sc.get('Choices', []) if 'Thrupp' in c['Text']], texts)

    def test_a_and_an(self):
        w = World(1)
        for cmd in ('ring', 'style thick', 'dice sunny', 'name A', 'class Archivist'):
            w.act(cmd)
        self.assertIn('for an Archivist', w.options()[0][0])
        self.assertIn('for an Archivist', [c['label'] for c in w.card_options() if c['cmd'] == 'score auto'][0])


class TheLastSpare(unittest.TestCase):
    def lose(self, who, spares=0):
        w = in_fight(own=False)
        for i, v in enumerate(w.team):
            if i in who:
                v['spares'], v['down'], v['hp'] = spares, True, 0
        return w, w._fight_end(lost=len(who) == 4)

    def test_one_goes_and_the_rest_go_on(self):
        w, out = self.lose({0})
        self.assertTrue(w.team[0]['retired'])
        self.assertTrue(any('was your own Volunteer' in x for x in out))
        self.assertIsNot(w.lead(), w.team[0])
        r = random.Random(1)
        for _ in range(250):
            if w.screen == 'over':
                break
            w.card_options()
            w.act(r.choice(w.options())[1])

    def test_all_four_go_and_it_ends_in_words(self):
        w, out = self.lose({0, 1, 2, 3})
        self.assertEqual((w.screen, w.gone, w.fight), ('over', True, None))
        self.assertIn('last of the team', '\n'.join(out))
        self.assertEqual([c['cmd'] for c in w.card_options()], [c for _, c in w.options()])
        self.assertFalse(saves.can_keep(w))

    def test_a_shared_name_costs_no_turn(self):
        w = in_fight(name='Ida Brisket', own=False)
        self.assertEqual([v['name'] for v in w.team].count('Ida Brisket'), 2)
        turns = []
        while w._hero() is not None and len(turns) < 9 and w.fight:
            turns.append(id(w._hero()))
            w.fight['acted'].add(next(i for i, v in enumerate(w.team) if v is w._hero()))
        self.assertEqual(turns, [id(v) for v in w.team])
        w.fight['acted'] = {0, 2}
        back, _ = saves.world_from(saves.state_of(w))
        self.assertEqual(back._hero()['name'], w._hero()['name'])

    def test_a_fight_saved_before_044(self):
        w = in_fight(own=False)
        w.fight['acted'] = {w.team[0]['name'], w.team[1]['name']}
        self.assertIs(w._hero(), w.team[2])


@unittest.skipIf(pygame is None, 'pygame is not installed')
class Window(unittest.TestCase):
    def view(self, w):
        pygame.init()
        v = play.View(pygame.Surface((play.W, play.H)), w)
        v.draw()
        return v

    def press(self, v, key, ch=''):
        v.key(pygame.event.Event(pygame.KEYDOWN, key=key, unicode=ch, mod=0))
        v.draw()

    def test_only_1_to_20_and_the_box_stays_open(self):
        v = self.view(in_fight())
        self.press(v, pygame.K_RETURN, '\r')
        self.assertEqual(v.pending[3], 'Hester Pym attacks')
        said = len(v.said)
        for typed in ('', '0', '25', '00'):
            for ch in typed:
                self.press(v, ord(ch), ch)
            self.press(v, pygame.K_RETURN, '\r')
            self.assertTrue(v.pending, typed)
            self.assertTrue(v.note)
            self.assertEqual(len(v.said), said)
        for ch in '17':
            self.press(v, ord(ch), ch)
        self.press(v, pygame.K_RETURN, '\r')
        self.assertTrue(any('d20 17 ' in x for x in v.said))
        self.assertTrue(any('Hester Pym at' in x and 'd20 17' in x for x in v.said[said:]))

    def test_s_and_the_mouse_let_sunny_roll(self):
        v = self.view(in_fight())
        self.press(v, pygame.K_RETURN)
        self.press(v, pygame.K_s, 's')
        self.assertIsNone(v.pending)
        self.press(v, pygame.K_RETURN)
        v.last_play = -10 ** 6
        v.click(v.die_sunny_rect.center)
        self.assertIsNone(v.pending)

    def test_the_question_fits_its_box(self):
        w = in_fight(name='W' * 24)
        v = self.view(w)
        self.press(v, pygame.K_RETURN)
        self.assertTrue(v.die_sunny_rect.right < play.READER_RECT.right - 16)

    def test_enter_without_a_key(self):
        """Some keyboards and helpers send only the letter. It plays the card all the same (PC-Ops, Windows, Dec 22)."""
        v = self.view(World(5))
        self.press(v, 0, '\r')
        self.assertEqual(v.w.screen, 'style')
        self.press(v, 0, '2')
        self.press(v, 0, '\r')
        self.assertEqual(v.w.screen, 'dice')

    def test_the_file_is_closed(self):
        w = in_fight(own=False)
        for v in w.team:
            v['spares'], v['down'], v['hp'] = 0, True, 0
        view = self.view(w)
        view.said += w._fight_end(lost=True)
        view.draw()
        self.assertEqual(view.title(), 'The file is closed')
        self.press(view, pygame.K_RETURN)
        self.assertEqual(view.w.screen, 'welcome')


if __name__ == '__main__':
    unittest.main()
