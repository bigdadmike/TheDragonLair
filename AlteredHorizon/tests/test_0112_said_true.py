"""GEM-702 (0.1.12): what the board says is true, over 400 runs a danger; the ending counts; a node is a node; a city she has left stands still."""
import collections
import copy
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_0111_leave_home import N, at, game, netrun, play, system  # noqa: E402
import pygame  # noqa: E402
from altered import ending, run as run_mod, shop  # noqa: E402

FREE = 'Nothing in there has to be broken.'


def paid_out(st, o, broken=None):
    """The game's own moves, inside the trace: can she walk in, copy the objective, and jack out PASSED, and break nothing (but one, if
    named)? Her deck's decoy and shield count. NetRunner, on the first 0.1.12: the way in was looked at, the way out was not."""
    netrun.start(st, copy.deepcopy(o))
    for n in st['Run']['System']['Nodes']:
        if broken and n['Ice'] and n['Ice']['Name'] == broken['Name']:
            n['Ice']['Broken'] = True
    todo, seen = collections.deque([st['Run']]), {}
    while todo:
        run = todo.popleft()
        here = system.node(run['System'], run['Position'])
        cool = tuple(-max(0, run['ReadyAt'].get(i, 0) - run['Ticks']) for i in ('dcy-1', 'shd-1'))
        key = (run['Health'], run['Integrity'], run['ShieldPoints'], run['DecoyCharges'], -run['Alarm'], -run['Ticks']) + cool
        old = seen.setdefault((run['Position'], run['ObjectiveDone'], here['Access']), [])
        if any(all(x >= y for x, y in zip(k, key)) for k in old):
            continue
        old.append(key)
        moves = [lambda r, n=n: run_mod.move(r, n) for n in system.neighbors(run['System'], run['Position'])]
        if run['ObjectiveDone']:
            r = copy.deepcopy(run)
            run_mod.jack_out(r)
            if netrun.result(run_mod.summary(r)) == 'passed':
                return True
        elif here['Objective']:
            moves += [run_mod.escalate, run_mod.copy]
        for p in run['Loadout']:
            if p['Category'] in ('Decoy', 'Shield') and run['DecoyCharges'] < 3 and run['ShieldPoints'] < 9:
                def trick(r, i=p['Id']):
                    while r['Status'] == 'active' and r['Ticks'] < r['ReadyAt'].get(i, 0):
                        run_mod.wait(r)
                    run_mod.run_program(r, i)
                moves.append(trick)
        for m in moves:
            r = copy.deepcopy(run)
            m(r)
            if r['Status'] == 'active':
                todo.append(r)
    return False


class TheBoard(unittest.TestCase):
    def test_four_hundred_runs_a_danger(self):
        """Free on the board is free all the way: in, the copy, and out with it."""
        for danger in (2, 3, 4, 5):
            free = 0
            for seed in range(400):
                st = at(danger, seed=seed)
                o = N.run_job(st)['Run']
                if FREE in netrun.long_odds(st, o):
                    free += 1
                    self.assertTrue(paid_out(st, o), (danger, seed))
            self.assertGreater(free, 30, danger)

    def test_and_when_it_says_break_there_is_no_way_without(self):
        """The other side of it, with the deck she has, a decoy, or a shield: never told to break what she could have left alone."""
        said = collections.Counter()
        for danger in (2, 3, 4, 5):
            for seed in range(40):
                for deck in (['brk-1', 'scn-1'], ['dcy-1', 'brk-1'], ['shd-1', 'brk-1']):
                    st = at(danger, seed=seed)
                    st['Programs'], st['Loaded'] = netrun.owned(st) + deck[:1], deck
                    o = N.run_job(st)['Run']
                    free = FREE in netrun.long_odds(st, o)
                    said[deck[0], free] += 1
                    self.assertEqual(paid_out(st, o), free, (danger, seed, deck))
        self.assertGreater(said['dcy-1', True], said['brk-1', True])
        self.assertGreater(said['shd-1', True], said['brk-1', True])

    def test_the_one_it_names_is_enough_when_one_is(self):
        """NetRunner's danger 4 run and the rest: the objective's own Attack ICE is named when the deck cannot take it twice."""
        kinds, enough = collections.Counter(), 0
        for danger in (3, 4, 5):
            for seed in range(150):
                st = at(danger, seed=seed)
                o = N.run_job(st)['Run']
                ice = netrun.has_to_break(o, st)
                if not ice:
                    continue
                kinds[ice['Type']] += 1
                live = netrun.as_run(o)
                n = next(n for n in live['Nodes'] if n['Ice'] and n['Ice']['Id'] == ice['Id'])
                if netrun.paid_way_out(live, netrun.loadout(st), [n['Id']]):
                    enough += 1
                    self.assertTrue(paid_out(st, o, broken=ice), (danger, seed))
        self.assertGreater(enough, 50)
        self.assertGreater(min(kinds[k] for k in ('Barrier', 'Attack', 'Black')), 3, kinds)


class TheEnding(unittest.TestCase):
    def said(self, aired, sold):
        st = at(3, seed=1)
        st['Broadcast'] = {p: 9 for p in ('the Dock Unions', 'the Night Markets', 'the Arcology Board')[:aired]}
        st['Sold'] = ['W1', 'W2', 'W3'][:sold]
        return ' '.join(ending.page(st))

    def test_it_counts_what_she_did(self):
        for aired, sold, words in ((0, 1, 'You sold one.'), (0, 3, 'You sold three of them'), (1, 0, 'One of them you gave to the Channel'),
                                   (2, 0, 'You gave two of them to the Channel'), (1, 1, 'One of them you put on the air for nothing.'),
                                   (2, 1, 'Some of them you gave away on the air'), (1, 3, 'Some of them you gave away on the air')):
            self.assertIn(words, self.said(aired, sold), (aired, sold))


class TheWords(unittest.TestCase):
    def test_in_a_run_they_are_nodes(self):
        pygame.init()
        said = []
        v = play.View(pygame.display.set_mode((play.W, play.H)))
        real = v.text
        v.text = lambda t, *a, **k: said.append(str(t)) or real(t, *a, **k)
        for running in (False, True):
            st = at(3, seed=2)
            if running:
                netrun.start(st, N.run_job(st)['Run'])
            v.st, v.msgs = st, []
            said.clear()
            v.draw_city()
            line = next(t for t in said if t.startswith('1-9 or'))
            self.assertEqual(('joined node' in line, 'joined district' in line), (running, not running))

    def test_the_decks_page_says_its_line_once_a_night(self):
        st = at(3, seed=2)
        st['Programs'] = netrun.owned(st) + ['dcy-1']
        st['Screen'], n = 'board', 0
        for night in (3, 4):
            st['Night'] = night
            for _ in range(3):
                n += shop.words('load', 'title') in ' '.join(game.command(st, 'deck'))
                self.assertEqual(st['Screen'], 'deck')
                game.command(st, 'back')
        self.assertEqual(n, 2)


class TheCitySheHasLeft(unittest.TestCase):
    def test_it_stands_still_until_she_is_back_for_a_bill(self):
        """Gandor, 10:09. It did already: only the city she stands in changes."""
        st = at(3, seed=5)
        st['Creds'] = 10 ** 6
        home = copy.deepcopy(st['City'])
        self.assertTrue(hasattr(game, 'change_moods'))
        away = copy.deepcopy(st)
        away['City']['Seed'], away['City']['Name'] = 777, 'Elsewhere'
        left = copy.deepcopy(home)
        for night in (8, 15, 22):
            away['Night'] = night
            game.change_moods(away, [])
        self.assertEqual(home, left)
        self.assertNotEqual([d['Mood'] for d in away['City']['Districts']], [d['Mood'] for d in home['Districts']])


    def test_the_news_is_not_told_the_same_way_twice_when_she_crosses(self):
        """Found by hand: the delivery kid had his biscuit in Port Halloran, and a week later the same biscuit in Port Ostra."""
        for seed in range(40):
            st, said = game.new(N.person(3)), []
            for i, night in enumerate((8, 15, 22, 29)):
                st['Night'], st['City']['Seed'] = night, seed * 10 + i          # another city each week
                game.change_moods(st, said)
            self.assertEqual(len({l[:14] for l in said}), 4, seed)


class WhatYouJustHeard(unittest.TestCase):
    """Found by hand: the Line's new city said eleven lines and four of them showed, the last four."""
    def setUp(self):
        self.v = play.View(pygame.display.set_mode((play.W, play.H)), seed=7)
        self.v.st = game.new(N.person(7))

    def key(self, k, u=''):
        self.v.key(pygame.event.Event(pygame.KEYDOWN, key=k, unicode=u, mod=0))

    def hear(self, lines):
        real, game.command = game.command, lambda st, cmd: list(lines)
        try:
            self.v.do('board')
        finally:
            game.command = real
        self.v.draw()

    def test_words_that_do_not_fit_say_so_and_h_shows_them_all(self):
        said = ['Line number %d of what the city said.' % i for i in range(11)]
        self.hear(said)
        r = next(r for r, w in self.v.hot if w[0] == 'said')
        self.assertEqual([l for l, _ in self.v.said_lines()], said)
        self.v.click(r.center)
        self.assertTrue(self.v.said_open)
        self.v.draw()
        was = copy.deepcopy(self.v.st)
        self.key(pygame.K_1, '1')                                   # numbers wait while it is open
        self.assertEqual(self.v.st, was)
        self.v.click((300, 300))                                    # any tap closes it, and presses nothing
        self.assertFalse(self.v.said_open)
        self.assertEqual(self.v.st, was)
        for shut in (pygame.K_h, pygame.K_ESCAPE):
            self.key(pygame.K_h, 'h')
            self.assertTrue(self.v.said_open)
            self.key(shut, '')
            self.assertFalse(self.v.said_open)

    def test_words_that_fit_look_as_they_did(self):
        self.hear(['One line.'])
        self.assertFalse([w for _, w in self.v.hot if w[0] == 'said'])

    def test_a_move_says_its_own_words_only(self):
        self.hear(['Old %d.' % i for i in range(9)])
        self.hear(['New.'])
        self.assertEqual([l for l, _ in self.v.said_lines()], ['New.'])

    def test_no_move_says_more_than_the_page_holds(self):
        import random
        R = random.Random(12)
        for seed in range(6):
            self.v.st = st = game.new(N.person(seed))
            st['Creds'] = 900
            for _ in range(250):
                if st['Over']:
                    break
                self.v.do(R.choice([c for _, c in game.options(st) if c != 'no']))
                self.v.ask = None
                self.assertLessEqual(len(self.v.said_lines(play.W - 210)), 24)


if __name__ == '__main__':
    unittest.main()
