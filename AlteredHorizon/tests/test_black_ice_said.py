"""Dexter, by hand on 0.1.11: a tier 5 run said nothing in there had to be broken, and the only step to the objective was a flatline."""
import copy
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_0111_leave_home import N, at, game, netrun, play, system  # noqa: E402
from altered import fight, trouble  # noqa: E402


def objective(live):
    return next(n for n in live['Nodes'] if n['Objective'])


class TheBoard(unittest.TestCase):
    def test_when_it_says_nothing_has_to_be_broken_she_can_walk_there_alive(self):
        said = {True: 0, False: 0}
        for danger in (2, 3, 4, 5):
            for seed in range(60):
                st = at(danger, seed=seed)
                o = N.run_job(st)['Run']
                free = 'Nothing in there has to be broken.' in netrun.long_odds(st, o)
                said[free] += 1
                if not free:
                    continue
                live = netrun.as_run(o)
                health, todo = {live['Entry']: 3}, [live['Entry']]
                while todo:                                      # the most health she can stand on each node with
                    here = todo.pop(0)
                    for nid in system.neighbors(live, here):
                        ice = system.node(live, nid)['Ice']
                        if ice and ice['Type'] == 'Barrier':
                            continue
                        left = health[here] - (netrun.run_mod.black_hit({'Health': health[here]}, ice['Damage']) if ice and ice['Type'] == 'Black' else 0)
                        if left > health.get(nid, 0):
                            health[nid] = left
                            todo.append(nid)
                self.assertGreater(health.get(objective(live)['Id'], 0), 0, (danger, seed))
        self.assertTrue(said[True] and said[False], said)

    def test_a_decoy_on_the_deck_is_a_way_past(self):
        changed = 0
        for seed in range(200):
            st = at(5, seed=seed)
            o = N.run_job(st)['Run']
            before = netrun.long_odds(st, o)
            st['Programs'], st['Loaded'] = netrun.owned(st) + ['dcy-1'], ['dcy-1']
            changed += 'Nothing in there' in netrun.long_odds(st, o) and 'Nothing in there' not in before
        self.assertGreater(changed, 0)


class TheButtons(unittest.TestCase):
    def beside(self, danger, kind, seeds=60):
        """A run, with her standing beside ICE of this kind that she has read: (st, node id)."""
        for seed in range(seeds):
            st = at(danger, seed=seed)
            netrun.start(st, N.run_job(st)['Run'])
            live = st['Run']['System']
            for n in live['Nodes']:
                if n['Ice'] and n['Ice']['Type'] == kind and n['Id'] != live['Entry']:
                    st['Run']['Position'] = system.neighbors(live, n['Id'])[0]
                    n['Revealed'] = True
                    st['Run']['Scanned'].append(n['Id'])
                    yield st, n['Id']
                    break

    def test_the_step_says_what_it_costs_and_that_is_what_it_costs(self):
        for danger, health, dead in ((3, 3, False), (4, 3, False), (5, 3, False), (3, 1, True), (4, 1, True), (5, 2, True)):
            st, nid = next(self.beside(danger, 'Black'))
            st['Run']['Health'] = health
            text = next(t for t, c in netrun.options(st) if c == 'run:move:' + nid)
            self.assertIn('it hits you for', text)
            self.assertEqual('A FLATLINE' in text, dead, text)
            netrun.run_mod.move(st['Run'], nid)
            self.assertEqual(bool(st['Run'].get('Flatline')), dead)
            self.assertEqual(st['Run']['Health'], 0 if dead else 1)                      # Gandor 10:09: the first leaves her at 1

    def test_what_she_has_not_read_is_not_given_away(self):
        st, nid = next(self.beside(5, 'Black'))
        st['Run']['Scanned'].remove(nid)
        text = next(t for t, c in netrun.options(st) if c == 'run:move:' + nid)
        self.assertNotIn('hits you', text)
        self.assertIn('something is running there', text)

    def test_with_a_decoy_out_the_step_is_free_and_leaving_is_not(self):
        st, nid = next(self.beside(5, 'Black'))
        st['Run']['DecoyCharges'], st['Run']['Health'] = 1, 2
        self.assertNotIn('hits you', next(t for t, c in netrun.options(st) if c == 'run:move:' + nid))
        netrun.run_mod.move(st['Run'], nid)
        self.assertEqual(st['Run']['Health'], 2)
        self.assertIn('A FLATLINE', next(t for t, c in netrun.options(st) if c == 'run:leave'))

    def test_a_shut_door_says_so(self):
        st, nid = next(self.beside(4, 'Barrier'))
        text = next(t for t, c in netrun.options(st) if c == 'no' and 'is shut' in t and t.startswith(nid + ','))
        self.assertIn('is shut. WHY NOT: %s is a Barrier' % system.node(st['Run']['System'], nid)['Ice']['Name'], text)
        before = copy.deepcopy(st['Run'])
        game.command(st, 'no')
        self.assertEqual(before, st['Run'])


class TheStreet(unittest.TestCase):
    def test_the_words_count_the_men_the_mat_draws(self):
        want = {1: 'Two grown men', 2: 'Three grown men', 3: 'Three grown men', 4: 'Four grown men', 5: 'Four grown men'}
        seen = set()
        for tier in want:
            for seed in range(400):
                st = at(5, seed=3)
                st['City']['Seed'], out = seed, []
                d = st['City']['Districts'][st['At']]
                if trouble.check(st, d, tier, out) and 'grown men' in out[0]:
                    self.assertTrue(out[0].startswith(want[tier]), out[0])
                    self.assertEqual(st['Fight']['Start'], {'Two': 2, 'Three': 3, 'Four': 4}[out[0].split()[0]])
                    seen.add(tier)
                    break
        self.assertEqual(seen, set(want))

    def test_a_rival_alone_is_not_one_of_them(self):
        for kind, words in (('A rival runner', 'that one landed.'), ('A mugger crew', 'one of them is out of it.')):
            st = at(5, seed=3)
            fight.start(st, 'the Night Markets', 5, 'why')
            st['Fight']['Trouble'], st['Own'] = {'Kind': kind, 'Danger': 5, 'Power': 'the Night Markets', 'Name': 'X'}, [20]
            out = []
            for _ in range(1):
                out = game.command(st, next(c for t, c in game.options(st) if c.startswith('fight:')))
            self.assertIn(words, ' '.join(out))

    def test_her_life_says_who_it_was(self):
        for kind, words in (('A rival runner', 'Stood against a rival runner,'), ('A mugger crew', 'Stood against a mugger crew,'),
                            (trouble.SWEEP, "Stood against the Night Markets' people,"), (None, "Stood against the Night Markets' people,")):
            st = at(5, seed=3)
            fight.start(st, 'the Night Markets', 5, 'why')
            if kind:
                st['Fight']['Trouble'] = {'Kind': kind, 'Danger': 5, 'Power': 'the Night Markets', 'Name': 'X'}
            for _ in range(4):
                st['Own'] = [20]
                game.command(st, next(c for t, c in game.options(st) if c.startswith('fight:')))
            self.assertIn(words, ' '.join(st['Life']))

    def test_no_power_ends_in_ss(self):
        for power in ('the Night Markets', 'the Arcology Board'):
            for pick in range(3):
                for key in ('Open', 'Won', 'Off', 'Lost'):
                    self.assertNotIn("s's", trouble.say({'Kind': trouble.SWEEP, 'Power': power, 'Name': 'X'}, key, pick=pick))
            self.assertNotIn("s's", game.whose(power))


class TheLog(unittest.TestCase):
    def test_the_list_of_nodes_never_shows_after_the_run(self):
        src = open(play.__file__, encoding='utf-8').read()
        self.assertIn('for m in netmap.plain(self.msgs)[-6:]', src)


if __name__ == '__main__':
    unittest.main()
