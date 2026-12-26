"""0.8.5: a player who rolls their own rolls in the Prelude's fights too, and everywhere else a die of the crew's falls; the game's own dice
fall as they always did; what is kept while a die is asked for is the game before the choice; and Dexter's two (the stabilizer at 100, the last page)."""
import copy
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
    import door
    import play
except ImportError:
    pygame = None
from phoenix import dice, game, saves  # noqa: E402


class Key(object):
    def __init__(self, key, ch=''):
        self.type, self.key, self.unicode = getattr(pygame, 'KEYDOWN', 0), key, ch


def plain(st):
    return json.dumps(st, sort_keys=True)


@unittest.skipIf(pygame is None, 'pygame is not installed')
class YourOwnDice(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.init()
        cls.scr = pygame.display.set_mode((play.W, play.H))

    def step(self, v, r):
        """The next press of somebody who presses anything."""
        st = v.st
        if v.reading:
            return 'read:on'
        if st['Screen'] == 'crew':
            return 'crew:iconic'
        if st['Screen'] == 'roll':
            return 'typed:%d' % r.randint(1, 20)
        if st['Screen'] == 'cut':
            return 'cut:skip'
        return r.choice(v.options())[1]

    def to_a_fight(self, seed=1, style='thick', own=True, fid=None):
        """A window at the crew's first choice in a fight."""
        r = random.Random(seed)
        v = play.View(self.scr, game.new_game(seed))
        for _ in range(900):
            st = v.st
            if st['Screen'] == 'fight' and not v.roll and not st['Fight']['Over'] and fid in (None, st['Fight']['Id']):
                return v
            if v.roll:
                a = v.roll['ask']
                v.do('die:%d' % r.randint(a['N'], a['N'] * a['Sides']))
            elif st['Screen'] == 'style':
                v.do('style:' + style)
            elif st['Screen'] == 'dice':
                v.do('dice:' + ('own' if own else 'game'))
            else:
                v.do(self.step(v, r))
        self.fail('no fight')

    def test_whole_preludes_on_the_players_dice(self):
        asked, drawn = set(), set()
        for seed in range(24):
            r = random.Random(seed)
            v = play.View(self.scr, game.new_game(seed))
            for n in range(1500):
                st = v.st
                if v.roll:
                    a = v.roll['ask']
                    asked.add((a['What'], a['Sides']))
                    self.assertNotEqual(plain(v.now()[0]['St']), '')
                    same = (a['Who'], a['What'], a['N'], a['Sides'], a['Of'], st['Screen'])
                    if same not in drawn:
                        drawn.add(same)
                        v.draw()
                        rows = [(b, c) for b, c in v.buttons if c.startswith('die:')]
                        want = ['die:%d' % k for k in range(a['N'], a['N'] * a['Sides'] + 1)] + ['die:game'] + ['die:back'] * (not v.roll['typed'])
                        self.assertEqual([c for _, c in rows], want)
                        for i, (b, _) in enumerate(rows):
                            self.assertTrue(self.scr.get_rect().contains(b) and b.bottom <= play.CHOICE_BOTTOM, (same, b))
                            self.assertFalse(any(b.colliderect(b2) for b2, _ in rows[i + 1:]), same)
                    self.assertEqual(v.options(), [])                # nothing else can be chosen
                    v.do('die:%d' % r.randint(a['N'], a['N'] * a['Sides']))
                elif st['Screen'] == 'dice':
                    v.do('dice:own')
                elif st['Screen'] == 'end' and not v.reading:
                    break
                else:
                    v.do(self.step(v, r))
            else:
                self.fail('seed %d never ended' % seed)
        whats = set(w for w, _ in asked)
        for w in ('initiative', 'the mutation die', 'damage', 'breachfire', 'a hit die', 'DEX save', 'Stealth'):
            self.assertIn(w, whats)
        self.assertTrue([w for w in whats if 'save' in w])
        self.assertTrue(any(s == 20 for _, s in asked) and any(s not in (20,) for _, s in asked))

    def test_the_games_dice_fall_as_they_did(self):
        """The same presses, once with the game's dice and once with every die handed back to the game: the same game to the last die."""
        for seed in range(12):
            r1, r2, seen = random.Random(seed), random.Random(seed), []
            for own, r in ((False, r1), (True, r2)):
                v, lines = play.View(self.scr, game.new_game(seed)), []
                for n in range(1500):
                    if v.roll:
                        v.do('die:game')
                        continue
                    if v.st['Screen'] == 'end' and not v.reading:
                        break
                    v.st['OwnDice'] = False                          # the check rounds ask on a page of their own, as before
                    cmd = self.step(v, r)
                    v.st['OwnDice'] = own and v.st['Screen'] != 'assign'
                    v.do('dice:game' if v.st['Screen'] == 'dice' else cmd)
                    if not v.roll:
                        lines += v.st['Out']
                v.st['OwnDice'] = False
                seen.append((plain(v.st), dice.state(), v.log, len([x for x in lines if '[ROLL]' in x]) > 0))
            self.assertEqual(seen[0][0], seen[1][0], seed)
            self.assertEqual(seen[0][1:3], seen[1][1:3], seed)

    def test_a_check_round_asks_with_the_same_page(self):
        v = play.View(self.scr, game.new_game(2))
        for c in ('cut:skip', 'go:style', 'style:thick', 'dice:own', 'crew:iconic', 'cut:skip', 'app:quiet'):
            v.do(c)
        self.assertEqual(v.st['Screen'], 'assign')
        at, first = plain(v.st), v.options()[0][1]
        v.do(first)
        v.draw()
        a = v.asked()
        self.assertEqual((a['Who'], a['What'], a['Sides']), (v.st['RollFor'], first.split('|')[1], 20))
        self.assertTrue(v.shut())                                    # not yet: the check is chosen again
        self.assertEqual((v.st['Screen'], v.st['Assign'], v.st['Rolls']), ('assign', {}, {}))
        v.do(first)
        r = next(b for b, c in v.buttons if c == 'die:17')           # with the mouse, which could not do it before
        v.click(r.center)
        self.assertEqual((v.st['LastRoll']['Face'], len(v.st['Rolls'])), (17, 1))
        helper = next(c for _, c in v.options() if c.startswith('help:'))
        v.do(helper)
        v.do(v.options()[0][1])
        self.assertIn('higher', v.roll_words()[1])
        v.key(Key(pygame.K_g, 'g'))                                  # the game rolls it, both dice in sight
        self.assertTrue(any('advantage' in x for x in v.st['Out']))
        self.assertEqual(len(v.st['Rolls']), 3)

    def test_an_attack_is_yours_and_theirs_is_not(self):
        v = self.to_a_fight(3)
        cmd = next(c for _, c in v.options() if c.startswith('atk:'))
        h = game.current(v.st)
        v.do(cmd)
        a = v.roll['ask']
        self.assertEqual((a['Who'], a['Sides'], a['Plus']), (h['Name'], 20, h['Attack']['Bonus']))
        for ch in '20':
            v.key(Key(0, ch))
        v.key(Key(pygame.K_RETURN))
        while v.roll and v.roll['ask']['Sides'] == 20:               # a second d20, with advantage
            v.do('die:20')
        a = v.roll['ask']
        self.assertEqual((a['What'], a['N'], a['Sides']), ('damage', 2 * h['Attack']['Dmg'][0], h['Attack']['Dmg'][1]))
        self.assertTrue(any('doubled' in x for x in v.st['Out']))    # said before the dice are asked for
        most = a['N'] * a['Sides']
        v.do('die:%d' % (most + 1))
        v.do('die:%d' % (a['N'] - 1))
        self.assertEqual(v.roll['ask'], a)                           # the dice cannot show that
        v.do('die:%d' % most)
        while v.roll:                                                # and what follows a hit: the extra dice, a drone, the turn's end
            v.do('die:%d' % v.roll['ask']['N'])
        self.assertTrue(any('natural 20' in x for x in v.log[-40:]))
        self.assertTrue(any('you rolled %d)' % most in x for x in v.log[-40:]), v.log[-12:])

    def test_what_is_kept_is_the_game_before_the_choice(self):
        v = self.to_a_fight(5)
        before, log, stand = copy.deepcopy(v.st), list(v.log), dice.state()
        cmd = next(c for _, c in v.options() if c.startswith('atk:'))
        v.do(cmd)
        v.do('die:19')
        self.assertTrue(v.roll)
        state, _ = v.now()
        self.assertEqual((plain(state['St']), state['Dice'], state['Log']), (plain(before), stand, log[-len(state['Log']):]))
        self.assertFalse(v.shut())                                   # a die has fallen: Esc asks to leave, it takes nothing back
        keep = door.Keeper(saves.Shelf(tempfile.mkdtemp()))
        keep.ask_leave(v)
        v.draw()                                                     # and it says what is kept (a random player's crash)
        self.assertIn('before this choice', v.ask.lines[0][0])
        v.ask = None
        v.back(copy.deepcopy(state['St']), state)
        self.assertEqual((plain(v.st), v.roll), (plain(before), None))
        self.assertIsNone(dice.hand)
        v.do(cmd)
        self.assertTrue(v.shut())                                    # nothing rolled yet: back to the choices
        self.assertEqual((plain(v.st), v.roll, v.log, dice.state()), (plain(before), None, log, stand))
        self.assertTrue(v.options())

    def test_the_browser_copy_keeps_no_half_a_choice(self):
        src = open(os.path.join(HERE, '..', 'web', 'main.py'), encoding='utf-8').read()
        env = {'json': json}
        a, b = src.index('def snapshot'), src.index('def main')
        exec(src[src.index('BAD_SAVE_MSG ='):src.index('def make')] + src[a:b], env)
        v = self.to_a_fight(6)
        before = plain(v.st)
        v.do(next(c for _, c in v.options() if c.startswith('atk:')))
        self.assertTrue(env['needs_enter'](v))
        kept = env['snapshot'](v)
        self.assertEqual(plain(kept['St']), before)
        env['restore'](v, kept)
        self.assertEqual((plain(v.st), v.roll, env['needs_enter'](v)), (before, None, False))

    def test_a_number_too_many_chooses_nothing(self):
        v = self.to_a_fight(3)
        v.do(next(c for _, c in v.options() if c.startswith('atk:')))
        while v.roll:
            v.do('die:%d' % v.roll['ask']['N'])
        at = plain(v.st)
        v.key(Key(pygame.K_1, '1'))
        self.assertEqual((plain(v.st), v.roll), (at, None))
        for _ in range(30):
            v.tick(0.033)
        v.key(Key(pygame.K_1, '1'))
        self.assertTrue(v.roll or plain(v.st) != at)

    def test_the_log_carries_on_and_says_nothing_twice(self):
        v = self.to_a_fight(8)
        log = list(v.log)
        v.do(next(c for _, c in v.options() if c.startswith('atk:')))
        n = 0
        while v.roll:
            self.assertEqual(v.log, (log + v.st['Out'])[-400:])
            v.do('die:15' if v.roll['ask']['Sides'] == 20 else 'die:%d' % v.roll['ask']['N'])
            n += 1
        self.assertGreaterEqual(n, 1)
        self.assertEqual(v.log, (log + v.st['Out'])[-400:])

    def test_the_stabilizer_is_offered_when_there_is_something_to_hold(self):
        fid = next(k for k, f in game.data('parts')['Fights'].items() if f.get('Integrity'))
        v = self.to_a_fight(4, own=False, fid=fid)
        for full, offered in ((100, False), (90, True)):
            v.st['Fight']['Integrity'] = full
            self.assertEqual('hold' in [c for _, c in v.options()], offered)
            v.draw()

    def test_the_last_page_points_at_nothing_that_is_over(self):
        st = game.new_game(1)
        st['Flags'] += ['sq-resistance']
        said = ' '.join(play.View(self.scr, st).carried())
        self.assertNotIn('Part 6', said)
        self.assertIn('Deep 42', said)


if __name__ == '__main__':
    unittest.main()
