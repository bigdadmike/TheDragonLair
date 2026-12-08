"""1.9.24: a pixel banner for every place, ten foe figures, a face for every origin and role (owner 2026-12-01 23:07)."""
import glob
import json
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from ashfall import art, chargen, pixel, rules  # noqa: E402

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')


class Pictures(unittest.TestCase):
    def test_every_module_has_a_banner(self):
        for f in glob.glob(os.path.join(ROOT, 'data', 'modules', '*.json')):
            with open(f, encoding='utf-8') as h:
                mid = json.load(h)['Id']
            self.assertIsNotNone(art.scene(mid, 'start'), mid)

    def test_deep_places_are_dark(self):
        self.assertTrue(art.scene('mall', 'mall-deep-1').endswith('deep.png'))

    def test_every_origin_role_has_a_face(self):
        for o in ('pure', 'changed', 'beast', 'root', 'machine'):
            for r in ('warden', 'tinker', 'psion', 'speaker', 'rover'):
                ch = {'Id': 'x', 'Name': 'Nobody', 'Origin': o, 'Role': r, 'Stock': 'hound' if o == 'beast' else ''}
                p = art.portrait(ch)
                self.assertTrue(p and os.path.basename(p).endswith('-%s.png' % r), (o, r, p))

    def test_foe_figures(self):
        for k, rows in pixel.SHAPES.items():
            self.assertEqual(len(rows), 16, k)
            self.assertTrue(all(len(r) == 16 for r in rows), k)
        shapes = {pixel.shape_for(c['Name']) for c in rules.content()['Creatures']}
        self.assertGreaterEqual(len(shapes), 9)
        self.assertEqual(pixel.foe_tint('Lampbat'), pixel.foe_tint('Lampbat'))


if __name__ == '__main__':
    unittest.main()
