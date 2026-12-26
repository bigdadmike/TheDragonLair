"""GEM-703 (0.7.5): the city asks who rolls the dice, and the player's own dice are the ones that count. And the small ones on the card."""
import json
import os
import random
import sys
import tempfile
import unittest

os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
os.environ.setdefault('SDL_AUDIODRIVER', 'dummy')
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
sys.path.insert(0, os.path.join(HERE, '..', 'view'))
try:
    import pygame
    import city as cityview  # noqa: E402  view/city.py
    import door
    import play
except ImportError:
    pygame = None
from phoenix import city, game, rules, saves  # noqa: E402


class Key(object):
    def __init__(self, key, ch=''):
        self.type, self.key, self.unicode = getattr(pygame, 'KEYDOWN', 0), key, ch


def plain(v):
    return json.dumps(city.to_plain(v.c), sort_keys=True) + repr(v.said) + repr(sorted(v.d['visited']) if v.d else None)


@unittest.skipIf(pygame is None, 'pygame is not installed')
class WhoRolls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.init()
        cls.scr = pygame.display.set_mode((cityview.W, cityview.H))

    def view(self, seed=1, own=True, credits=2000):
        c = city.new_city(seed=seed, credits=credits)
        c['own_dice'] = own
        return cityview.View(self.scr, c=c)

    def type(self, v, n):
        while v.roll['reading']:                                           # 0.8.1: the page before the die is read first
            v.draw()
            v.key(Key(pygame.K_SPACE, ' '))
        for ch in str(n):
            v.key(Key(0, ch))
        v.key(Key(pygame.K_RETURN))

    def test_the_door_asks_both_questions(self):
        page = door.who_rolls()
        self.assertEqual([a for _, a in page.options], ['dice:own', 'dice:game'])
        self.assertIn('Who rolls the dice?', [t for t, _ in page.lines])
        for first, second, want in (('style:master', 'dice:own', ('master', True)), ('style:story', 'dice:game', ('story', False))):
            got, answers = [], [first, 'back', first, second]              # Esc at the second goes back to the first
            old = (door.show, cityview.loop)
            door.show, cityview.loop = lambda s, p: answers.pop(0), lambda s, v, k: got.append(v.c) or 'quit'
            try:
                door.run('city', seed=3, folder=tempfile.mkdtemp())
            finally:
                door.show, cityview.loop = old
            self.assertEqual(((got[0]['difficulty'], got[0]['own_dice']), answers), (want, []))
        pygame.init()
        type(self).scr = pygame.display.set_mode((cityview.W, cityview.H))

    def test_a_carried_crew_keeps_its_answer(self):
        for own in (True, False):
            st = game.new_game(3)
            st['OwnDice'] = own
            self.assertIs(city.from_prelude(st)['own_dice'], own)

    def test_a_city_from_074_rolls_as_it_did(self):
        c = city.new_city(seed=2)
        c.pop('own_dice', None)
        v = cityview.View(self.scr, c=city.from_plain(json.loads(json.dumps(city.to_plain(c)))))
        r = random.Random(4)
        for _ in range(200):
            if v.c['over']:                                                   # 0.9.2: this life now ends before the 200th choice
                break
            v.do(r.choice([o['cmd'] for o in v.options() if o['cmd']]))
            self.assertIsNone(v.roll)
            v.pages = []

    def walk(self, v, r, moves):
        """Random choices; every die asked for is typed. Yields after each choice: (what was asked, what was typed)."""
        for _ in range(moves):
            v.pages = []
            if v.c['over']:
                return
            cmds = [o['cmd'] for o in v.options() if o['cmd']]
            jobs = [x for x in cmds if x.startswith(('job ', 'take ', 'quest ', 'hear ', 'mission ', 'need '))]
            v.do(r.choice(jobs if jobs and r.random() < .6 else cmds))
            asked, typed, before = [], [], plain(v)
            while v.roll:
                self.assertEqual(plain(v), before, 'nothing has happened until the last die is typed')
                v.draw()
                asked.append(v.roll['ask'])
                typed.append(r.randint(1, 20))
                self.type(v, typed[-1])
            yield asked, typed

    def test_every_die_typed_is_the_die_used(self):
        kinds, dice, two = set(), 0, 0
        for seed in range(12):
            v, r = self.view(seed), random.Random(seed)
            for asked, typed in self.walk(v, r, 90):
                shown = ' '.join(x for x in v.said)
                for a, n in zip(asked, typed):
                    dice += 1
                    two += a['of'] == 2
                    kinds.add('chase' if 'against' in a else 'check')
                    if a['of'] == 1 and 'dc' in a and not v.pages:
                        self.assertIn('%d %+d = %d' % (n, a['bonus'], n + a['bonus']), shown)
                for x in [v.c['dice']] + ([v.d['dice']] if v.d else []):
                    self.assertIsNone(x.hand)
        self.assertGreater(dice, 300)
        self.assertGreater(two, 3)
        self.assertIn('check', kinds)

    def test_a_chase_shows_the_rolls_before_the_next_one(self):
        """A street chase is one choice and many rolls: each is seen before the next is asked for."""
        c = city.new_city(seed=4)
        first = json.dumps(city.to_plain(c))
        typed, seen = [], []
        for _ in range(30):
            d = city.from_plain(json.loads(first))
            d['dice'].hand = hand = rules.Hand(typed)
            try:
                got = city.street_chase(d)
                break
            except rules.YourRoll as need:
                self.assertEqual(need.ask['against'], 'the patrol')
                self.assertEqual(hand.said[:len(seen)], seen, 'the same dice as before fall for the patrol')
                self.assertEqual(len([x for x in hand.said if x.startswith('[ROLL]')]), len(typed))
                seen = list(hand.said)
                typed.append(20)
        self.assertEqual((got['result'], got['steps']), ('away', 4))

    def test_a_chase_under_the_net(self):
        v, r, chased = None, random.Random(8), 0
        for seed in range(60):
            v = self.view(seed)
            v.c['job'] = next((j for day in range(4, 12) for j in city.board(v.c, day) if j['kind'] == 'dive'), None)
            if not v.c['job']:
                continue
            v.do('job dive')
            for _ in range(80):
                if not v.d:
                    break
                cmds = [o['cmd'] for o in v.options() if o['cmd'] and o['cmd'] != 'out']
                v.do(r.choice(cmds or ['out']))
                while v.roll:
                    if v.roll['ask'].get('against') == 'the sentries':
                        chased += 1
                    v.draw()
                    self.type(v, r.randint(1, 20))
            if chased > 3:
                break
        self.assertGreater(chased, 3)

    def test_the_players_twenties_and_ones(self):
        """A street job with four 20s is Full; with four 1s it is not."""
        for face, good in ((20, True), (1, False)):
            v = self.view(5)
            while v.c['job'] is None:
                take = [o['cmd'] for o in v.options() if o['cmd'] and o['cmd'].startswith('take ')]
                street = [k for k in take if next(j for j in city.board(v.c) if j['id'] == k[5:])['kind'] != 'dive']
                v.do(street[0] if street else 'sleep')
            v.do('job quiet')
            n = 0
            while v.roll:
                n += 1
                self.type(v, face)
            self.assertGreaterEqual(n, 1)
            text = ' '.join(v.said)
            self.assertEqual('SUCCESS' in text and 'FAILED' not in text, good)

    def to_a_roll(self, seed=1):
        v, r = self.view(seed), random.Random(seed)
        while not v.roll:
            v.pages = []
            v.do(r.choice([o['cmd'] for o in v.options() if o['cmd']]))
        return v

    def test_esc_and_what_is_not_a_die(self):
        v = self.to_a_roll()
        while v.roll['reading']:
            v.key(Key(pygame.K_SPACE, ' '))
        for ch in ('0', 'x', '-', '²', ''):
            v.key(Key(0, ch))
        self.assertEqual(v.typed, '')
        v.key(Key(pygame.K_RETURN))
        self.assertEqual(v.roll['typed'], [])
        for ch in '21':                                                    # 21 is not on a d20: the 1 is not taken
            v.key(Key(0, ch))
        self.assertEqual(v.typed, '2')
        v.key(Key(pygame.K_BACKSPACE))
        self.assertEqual(v.typed, '')
        v.do('sleep')                                                      # nothing else answers a roll
        cityview.handle(v, type('E', (), {'type': pygame.MOUSEWHEEL, 'y': 1})())
        self.assertTrue(v.roll)
        self.assertTrue(v.shut())                                          # Esc before the first die: back to the choices
        self.assertIsNone(v.roll)

    def test_a_press_on_the_number(self):
        v = self.to_a_roll()
        while v.roll['reading']:
            v.key(Key(pygame.K_SPACE, ' '))
        v.draw()
        rect = next(r for r, n in v.buttons if n == 17)
        cmd = v.roll['cmd']
        v.click(rect.center)
        self.assertTrue(v.roll is None or (v.roll['typed'] == [17] and v.roll['cmd'] == cmd))

    def test_leaving_in_the_middle_of_a_roll(self):
        """The save is the game just before the choice, and it opens there."""
        v, r = None, random.Random(2)
        for seed in range(40):
            v = self.to_a_roll(seed)
            self.type(v, 11)
            if v.roll and not v.d:
                break
        self.assertTrue(v.roll and v.roll['typed'] and not v.d)
        shelf = saves.Shelf(tempfile.mkdtemp())
        v.keep = door.Keeper(shelf, fresh=True)
        self.assertFalse(v.shut())
        v.keep.ask_leave(v)
        self.assertIn('middle of a roll', v.ask.lines[0][0])
        v.keep.answer(v, 'quit')
        c, state, _ = shelf.open(shelf.auto('city'), 'city')
        self.assertTrue(c['own_dice'])
        w = cityview.View(self.scr, c=c)
        w.back(c, state)
        self.assertIsNone(w.roll)
        old, new = [json.loads(json.dumps(city.to_plain(x))) for x in (v.c, w.c)]
        for x in (old, new):
            x['needs'].pop('shards', None)                                 # an empty old list that a load drops (RIFT-25)
        self.assertEqual(new, old)

    def test_the_voice_keeps_its_two_dice_to_itself(self):
        d = rules.Dice(3)
        d.hand = rules.Hand()
        r = rules.check(d, 2, 10, adv=True, who='Nyx', skill='Tech', secret=True)
        self.assertEqual(len(r['rolls']), 2)
        with self.assertRaises(rules.YourRoll):
            rules.check(d, 2, 10, adv=True, who='Nyx', skill='Tech')

    # -------------------------------------------------------------- the small ones
    def test_going_back_to_f5_starts_on_the_safe_answer(self):
        v = self.view()
        v.keep = door.Keeper(saves.Shelf(tempfile.mkdtemp()), fresh=True)
        v.keep.f5(v)
        v.keep.f9(v)
        self.assertEqual(v.ask.handle(Key(pygame.K_RETURN)), 'stay')
        self.assertEqual(v.ask.options[1][1], 'f9')

    def test_the_top_line_says_day_once(self):
        v, said = self.view(own=False), []
        real = v.small

        class Spy(object):
            def render(self, t, *a):
                said.append(t)
                return real.render(t, *a)

            def __getattr__(self, n):
                return getattr(real, n)
        v.small = Spy()
        for part in (1, city.PARTS_A_DAY):
            v.c['part'] = part
            v.draw()
        lines = [t for t in said if ', Part ' in t]
        self.assertTrue(lines[0].startswith('Day %d, Part 1' % v.c['day']), lines)
        self.assertTrue(all(t.lower().count('day') == 1 for t in lines), lines)

    def test_no_pause_menu_is_promised(self):
        text = ' '.join(game.data('cutscenes')['Welcome']['Text'])
        self.assertNotIn('pause menu', text)
        self.assertIn('until you start again', text)


if __name__ == '__main__':
    unittest.main()
