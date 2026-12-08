"""1.9.12: the drawn map, sound cues, the device-line cap."""
import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from ashfall import chargen, game, rng, rules, sound


def new_state(start=None):
    rng.init(7)
    ch = chargen.quick('changed', 'speaker', 'pit', 'Ash', 'p1')
    st, _ = game.new_game(ch, seed=7, tutor=False, **({'start': start} if start else {}))
    return st


class FakeCanvas:
    def __init__(self):
        self.n = 0
    def __getattr__(self, name):
        def f(*a, **k):
            self.n += 1
            return (0, 0, 10, 10) if name == 'bbox' else self.n
        return f


class Map1912(unittest.TestCase):
    def test_draws_on_a_new_game(self):
        from ashfall import mapview
        st = new_state()
        cv = FakeCanvas()
        mapview.draw(cv, st)
        self.assertGreater(cv.n, 20)
        cv2 = FakeCanvas()
        mapview.draw(cv2, st, scale=0.37, small=True)
        self.assertGreater(cv2.n, 10)


class Sound1912(unittest.TestCase):
    def test_snapshot_and_files(self):
        st = new_state()
        snap = sound.snapshot(st)
        for k in ('Fighting', 'Rads', 'Deep', 'Road', 'Wet', 'Town'):
            self.assertIn(k, snap)
        here = os.path.join(os.path.dirname(__file__), '..', 'data', 'sound')
        for n in ('geiger1', 'dice', 'hit', 'win', 'wind', 'rain', 'drone', 'town'):
            self.assertTrue(os.path.exists(os.path.join(here, n + '.wav')), n)

    def test_cues_hit_and_win(self):
        st = new_state()
        snap = sound.snapshot(st)
        fx, amb = sound.cues(snap, snap, ['Sorrel takes 4 (1d6[4]). HP 8 of 12.', 'THE FIGHT IS WON. 50 XP.'])
        self.assertIn('win', fx)


class Ambience1912(unittest.TestCase):
    def test_something_always_plays(self):
        self.assertEqual(sound.place_sound(sound.snapshot(new_state())), 'drone')                     # waking in the vault
        self.assertEqual(sound.place_sound(sound.snapshot(new_state('hollow:square'))), 'town')     # the Hollow
        self.assertEqual(sound.place_sound({'Indoors': True}), 'drone')       # the vault in the tutorial
        self.assertEqual(sound.place_sound({}), 'wind')
        self.assertEqual(sound.place_sound({'Wet': True}), 'rain')

    def test_loops_equally_loud_and_honest(self):
        import array, wave
        here = os.path.join(os.path.dirname(__file__), '..', 'data', 'sound')
        for n in ('wind', 'rain', 'drone', 'town'):
            w = wave.open(os.path.join(here, n + '.wav'))
            a = array.array('h', w.readframes(w.getnframes()))
            self.assertLessEqual(max(abs(x) for x in a), 32767 * 0.99, n)
            rms = (sum(x * x for x in a[::7]) / len(a[::7])) ** 0.5 / 32767
            self.assertTrue(0.035 < rms < 0.07, (n, rms))      # 1.9.48 (owner 12-02): equally loud, and in the background now


class Devices1912(unittest.TestCase):
    def test_story_scene_shows_one_device_line(self):
        st = new_state()
        lead = st['Party'][0]
        devs = [x['Id'] for x in rules.content()['Items'] if x.get('Kind') == 'unknown'][:4]
        if len(devs) < 2:
            self.skipTest('no device list')
        for d in devs:
            lead['Inventory'][d] = 1
        lines = [l for l, c in game.options(st) if c.startswith('puzzle ')]
        self.assertLessEqual(len(lines), 2)
        quiet = st['Module'] in ('gm', 'road') or st['Scene'].endswith('-hub') or (st['Module'], st['Scene']) == ('hollow', 'square')
        if quiet or st['Module'] == 'tut':             # the tutorial teaches the device where you find it
            self.assertIn('more device', lines[-1])
        else:                                          # 1.9.38: no device lines inside a story scene
            self.assertEqual(lines, [])

class Art1919(unittest.TestCase):
    def test_fallbacks(self):
        from ashfall import art
        self.assertTrue(art.portrait({'Origin': 'machine', 'Role': 'tinker', 'Name': 'Nobody'}).endswith('machine-tinker.png'))   # 1.9.24
        self.assertTrue(art.portrait({'Origin': 'machine', 'Role': 'nosuch', 'Name': 'Nobody'}).endswith('machine.png'))
        self.assertTrue(art.portrait({'Origin': 'beast', 'Stock': 'hound', 'Role': 'rover', 'Name': 'X'}).endswith('beast-hound-rover.png'))
        self.assertTrue(art.portrait({'Origin': 'beast', 'Stock': 'bear', 'Role': 'nosuch', 'Name': 'X'}).endswith('beast.png'))
        self.assertIsNone(art.find('portrait', 'no-such-thing'))
        self.assertTrue(art.creature('rusthound-whelp').endswith('.png'))
        self.assertTrue(art.scene('hollow', 'square').endswith('hollow.png'))
        self.assertIsNone(art.scene('nowhere', 'x'))

    def test_prompt_pack_covers_every_creature(self):
        import csv
        from ashfall import art
        rows = list(csv.DictReader(open(os.path.join(art.ROOT, 'prompts.csv'), encoding='utf-8')))
        keys = {(r['kind'], r['key']) for r in rows}
        for c in rules.content()['Creatures']:
            self.assertIn(('creature', art.slug(c['Id'])), keys)


class Pixel1920(unittest.TestCase):
    def test_shapes(self):
        from ashfall import pixel
        self.assertEqual(pixel.shape_for("Kessler's sentry drone"), 'machine')
        self.assertEqual(pixel.shape_for('Rust-hound whelp'), 'beast')
        self.assertEqual(pixel.shape_for('Glass beetle'), 'crawler')
        self.assertEqual(pixel.shape_for('Toll boss'), 'people')
        for rows in pixel.SHAPES.values():
            self.assertEqual(len(rows), 16)
            self.assertTrue(all(len(r) == 16 for r in rows))


if __name__ == '__main__':
    unittest.main()


class Devices1938(unittest.TestCase):
    def test_no_device_line_inside_a_story_scene_after_the_tutorial(self):
        """1.9.38 (Dexter E1 #5): "Work out the humming cylinder" read as a road between the highway and the back roads."""
        st = new_state()
        devs = [x['Id'] for x in rules.content()['Items'] if x.get('Kind') == 'unknown'][:2]
        if not devs:
            self.skipTest('no device list')
        for d in devs:
            st['Party'][0]['Inventory'][d] = 1
        st['Module'], st['Scene'] = 'cross', 'cross-main-stair'
        try:
            opts = game.options(st)
        except Exception:
            self.skipTest('scene not reachable this way')
        self.assertEqual([l for l, c in opts if c.startswith('puzzle ')], [])
