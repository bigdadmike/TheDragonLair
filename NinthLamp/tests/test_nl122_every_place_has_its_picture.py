"""NL-122 (Dexter 12-14): every place the Ninth Lamp walks has its painted picture now (Wickmere Cross by day for chapter 1, the
House of Arrears for chapter 7, with chapters 11 to 13's places in NL-119), each at 16 pixels a tile. Only chapter 1's long road is
still drawn tile by tile, by choice: it is the one map the walk scrolls along."""
import glob
import json
import os
import unittest

STORY = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'data', 'story')


def png_size(path):
    with open(path, 'rb') as fh:
        h = fh.read(24)
    return int.from_bytes(h[16:20], 'big'), int.from_bytes(h[20:24], 'big')


class Pictures(unittest.TestCase):
    def test_every_place_but_the_first_road_has_its_picture_at_sixteen_a_tile(self):
        missing = []
        for f in sorted(glob.glob(os.path.join(STORY, 'ch*-map.json'))):
            ch = os.path.basename(f)[:4]
            for n, m in json.load(open(f, encoding='utf-8'))['Maps'].items():
                if not m.get('Picture'):
                    missing.append((ch, n))
                    continue
                self.assertEqual(png_size(os.path.join(STORY, m['Picture'])), (len(m['Rows'][0]) * 16, len(m['Rows']) * 16), (ch, n))
        self.assertEqual(missing, [('ch01', 'overworld')])


if __name__ == '__main__':
    unittest.main()
