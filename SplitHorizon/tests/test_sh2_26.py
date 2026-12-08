"""SH2-26: tattoos in the face changer (BACKLOG-SplitHorizon2 #17)."""
import unittest

from splithorizon import portrait


class Ink(unittest.TestCase):
    def test_no_seed_has_ink_so_old_faces_are_unchanged(self):
        for name in ('Vex', 'Kade', 'Sable', 'runner', 'Marrow', 'Osric'):
            self.assertEqual(portrait.shown(name)['Ink'], 0, name)

    def test_a_code_from_before_ink_still_reads(self):
        old = 'Vex#L:1,2,3,0,1,2,0,1'                    # eight parts, as SH2-20 to SH2-25 wrote it
        base, look = portrait.split(old)
        self.assertEqual(base, 'Vex')
        self.assertNotIn('Ink', look)
        self.assertEqual(portrait.shown(old)['Ink'], 0)

    def test_each_ink_draws_and_round_trips(self):
        plain = portrait.rows('Vex#L:-1,-1,0,-1,-1,-1,-1,-1,0')
        seen = set()
        for k in range(1, len(portrait.INKS)):
            seed = portrait.join('Vex', {'Ink': k, 'Cut': 0})
            self.assertEqual(portrait.split(seed)[1]['Ink'], k)
            face = portrait.rows(seed)
            self.assertNotEqual(face, plain, portrait.INKS[k])
            seen.add(str(face))
        self.assertEqual(len(seen), len(portrait.INKS) - 1)
        self.assertEqual(portrait.step('Vex', 'Ink'), portrait.join('Vex', {'Ink': 1}))


if __name__ == '__main__':
    unittest.main()
