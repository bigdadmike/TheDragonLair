"""SH2-20: changing a picked face. A face nobody changed is exactly what it was before SH2-20."""
import unittest

from splithorizon import portrait


class Look(unittest.TestCase):
    def test_join_split_round_trip(self):
        seed = portrait.join('Vex', {'Hair': 4, 'Cut': 2})
        self.assertEqual(portrait.split(seed), ('Vex', {'Hair': 4, 'Cut': 2}))
        self.assertEqual(portrait.join('Vex', {}), 'Vex')

    def test_step_moves_one_part_and_wraps(self):
        seed = 'Ilse'
        for _ in range(dict(portrait.PARTS)['Glow']):
            seed = portrait.step(seed, 'Glow', 'f')
        self.assertEqual(portrait.shown(seed, 'f')['Glow'], portrait.shown('Ilse', 'f')['Glow'], 'all the way round')
        one = portrait.step('Ilse', 'Hair', 'f')
        self.assertNotEqual(portrait.rows(one, (), '', '', 'f'), portrait.rows('Ilse', (), '', '', 'f'))
        self.assertEqual({k: v for k, v in portrait.shown(one, 'f').items() if k != 'Hair'},
                         {k: v for k, v in portrait.shown('Ilse', 'f').items() if k != 'Hair'})

    def test_a_bad_code_is_ignored_not_an_error(self):
        self.assertEqual(portrait.split('Vex#L:x,99,-1'), ('Vex', {}))
        self.assertEqual(len(portrait.rows('Vex#L:x,99,-1')), portrait.H)

    def test_the_saved_face_is_the_changed_one(self):
        seed = portrait.join('Mara', {'Backdrop': 1})
        self.assertEqual(portrait.for_state({'Portrait': {'Seed': seed, 'Gender': 'f'}}), (seed, 'f'))


if __name__ == '__main__':
    unittest.main()
