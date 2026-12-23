"""Frame 0.0.1 tests: the bible's rules and Gandor's K5 rulings, held in code."""
import glob
import json
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
from ninthlamp import board, dice, journal, lamps, party, rng, rules  # noqa: E402

BLOCKED = ('Tallow', 'Tally', 'Ledger', 'Warden', 'Assessor', 'Garrick', 'Fenwick', 'Vault', 'Lampworks', 'Last Lamp',
           'Harrow', 'the Unpaid', 'Brightwater', 'Lantern', 'Reckoner', 'Forgotten King', 'Thornwick')


class Rules(unittest.TestCase):
    def test_proficiency_and_mod(self):
        self.assertEqual([rules.proficiency(l) for l in (1, 4, 5, 9, 13)], [2, 2, 3, 4, 5])
        self.assertEqual([rules.mod(s) for s in (8, 10, 15, 20)], [-1, 0, 2, 5])

    def test_ready_party(self):
        p = party.ready_party()
        self.assertEqual(len(p), 4)
        self.assertEqual(p[0]['MaxHp'], 10 + rules.mod(p[0]['Abilities']['CON']))
        rng.init(5)
        ok, lines = rules.check(p[2], 'Stealth', 12, what='past the lamp house')
        self.assertTrue(dice.is_roll(lines[0]))


class Journal(unittest.TestCase):
    def setUp(self):
        rng.init(1)
        self.j = journal.Journal()
        for h in party.ready_party():
            party.write_threads(self.j, h)
        self.m = [self.j.add('Galen', 'the smell of bread at the mill'), self.j.add('Galen', 'his first sword'),
                  self.j.add('Celyn', 'a song about rain')]

    def test_paid_memory_leaves_a_gap_and_is_never_printed(self):
        words = self.j.offer(self.m[0])
        self.assertEqual(words, 'the smell of bread at the mill')       # shown before it is paid (4.3)
        self.assertTrue(self.j.pay(self.m[0]))
        self.assertIsNone(self.j.offer(self.m[0]))
        text = '\n'.join(self.j.recap())
        self.assertNotIn('bread', text)                                   # gone, not hidden (4.5)
        self.assertIn(journal.GAP, text)

    def test_threads_never_spent_in_a_fight(self):
        th = [l['Id'] for l in self.j.lines if l['Kind'] == 'thread'][0]
        self.assertFalse(self.j.pay(th, in_fight=True))
        self.assertNotIn(th, [l['Id'] for l in self.j.payable(in_fight=True)])
        self.assertTrue(self.j.pay(th, in_fight=False))                   # a relic or a great lamp may take it

    def test_dark_takes_unchosen_memories_never_threads_and_is_noticed_at_camp(self):
        taken = self.j.dark_takes(5)
        self.assertEqual(taken, 3)                                        # only the three memories
        self.assertTrue(all(not l['Gone'] for l in self.j.lines if l['Kind'] == 'thread'))
        said = self.j.notice_at_camp()
        self.assertEqual(len(said), 1)
        self.assertEqual(self.j.notice_at_camp(), [])


class Dark(unittest.TestCase):
    def test_tally(self):
        t = lamps.DarkCount()
        for lit in (True, False, False, True):
            t.turn_begins(lit)
        self.assertEqual(t.lines_owed(), 1)                               # 2 points -> 1 line
        t.hero_down(False)
        self.assertEqual(t.points, 5)
        self.assertEqual(t.lines_owed(), 2)
        self.assertEqual(lamps.DarkCount().lines_owed(), 0)                   # all in the light: nothing

    def test_only_the_owed_dead_strike_from_the_dark(self):
        self.assertTrue(lamps.foe_advantage({'Owed': True}, attacker_square_lit=False))
        self.assertFalse(lamps.foe_advantage({'Owed': True}, attacker_square_lit=True))
        self.assertFalse(lamps.foe_advantage({'Owed': False}, attacker_square_lit=False))


class Grid(unittest.TestCase):
    def test_board(self):
        with self.assertRaises(ValueError):
            board.Board(8, 5)
        b = board.Board(7, 5, lamps=[(1, 2, 2)])
        self.assertTrue(b.lit(0, 0) and b.lit(3, 4) and not b.lit(4, 2))
        b.place('galen', 0, 1, Side='party', Hp=12, Name='Galen')
        self.assertTrue(b.move('galen', 2, 3))
        self.assertTrue(b.hurt('galen', 30))                              # down, never dead by dice
        self.assertEqual(b.tokens['galen']['Hp'], 0)
        self.assertIn('down', b.sentence('galen'))
        self.assertEqual(board.Board.distance((0, 0), (3, 2)), 3)


class Names(unittest.TestCase):
    def test_no_blocked_name_in_data_or_code(self):
        root = os.path.join(HERE, '..')
        files = glob.glob(os.path.join(root, 'data', '**', '*.json'), recursive=True) + \
            glob.glob(os.path.join(root, 'ninthlamp', '*.py')) + glob.glob(os.path.join(root, 'view', '*.py'))
        for f in files:
            with open(f, encoding="utf-8") as h:
                text = h.read()
            for word in BLOCKED:
                self.assertNotIn(word, text, '%s in %s' % (word, os.path.basename(f)))


if __name__ == '__main__':
    unittest.main()
