"""PX-66 (Shakespeare desk 12-09): P-3 played: the supers, CS12's two variants by flag, Part 12's words, one stabilizer line."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from phoenix import game  # noqa: E402
from tests.test_px43_p2_first_sitting import start_at  # noqa: E402


def frames(st, cid):
    return [game.cut_text(st, f['Text']) for f in game.cut_frames(st, cid)]


class P3Played(unittest.TestCase):
    def test_the_supers_are_there(self):
        st = start_at('p10')
        cuts = game.data('cutscenes')['Cuts']
        self.assertEqual([f.get('Super') for f in cuts['cs10']['Frames']][2], 'DAY TWO. 9 AM.')
        self.assertIn('THE IRON SPIRE IS LISTENING.', [f.get('Super') for f in cuts['cs12']['Frames']])
        st['Cut'] = {'Id': 'cs10', 'Frame': 2, 'Then': 'next'}
        self.assertEqual(game.cut_frame(st)['Super'], 'DAY TWO. 9 AM.')

    def test_cs12_by_flag(self):
        st = start_at('p13')
        plain = frames(st, 'cs12')
        self.assertEqual(len(plain), 5)
        st['Flags'].append('engine-open')
        self.assertEqual(len(frames(st, 'cs12')), 6)
        self.assertTrue(any('turns a little faster' in t for t in frames(st, 'cs12')))
        st['Flags'].remove('engine-open')
        st['Flags'].append('it-noticed')
        f = frames(st, 'cs12')
        self.assertEqual(len(f), 5)
        self.assertTrue(f[-1].startswith('Wide on the chamber. For one frame'))

    def test_the_gallery_is_cs11_s_room(self):
        p = [q for q in game.data('parts')['Parts'] if q['Id'] == 'p12'][0]
        self.assertIn('long room cut in the rock', p['Text'][0])
        self.assertNotIn('integrity', p['FightWords']['Objective'].lower())


if __name__ == '__main__':
    unittest.main()
