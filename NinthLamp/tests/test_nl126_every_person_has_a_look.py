"""NL-126 (Dexter 12-14): every person who stands on a map has a look of their own; none is the plain grey stand-in."""
import glob
import json
import os
import sys
import unittest

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(HERE, 'view'))
try:
    os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
    import play  # noqa: E402
except ImportError:
    play = None


@unittest.skipIf(play is None, 'needs pygame')
class Looks(unittest.TestCase):
    def test_no_one_on_a_map_is_the_stand_in(self):
        missing = set()
        for f in glob.glob(os.path.join(HERE, 'data', 'story', 'ch*-map.json')):
            for m in json.load(open(f, encoding='utf-8'))['Maps'].values():
                for p in m.get('People', []):
                    pid = p['Talk'].split(':')[1]
                    if pid not in play.NPC_LOOKS:
                        missing.add(pid)
        self.assertEqual(missing, set())


    def test_an_interlude_told_by_one_person_names_a_look_that_exists(self):      # NL-128
        for iid, who in (('in01', 'gwilym'), ('in02', 'leofric'), ('in03', 'viggo'), ('in04', 'judith'), ('in06', 'ebba'), ('in07', 'cuthbert'),
                         ('in08', 'oswin'), ('in09', 'king')):
            m = json.load(open(os.path.join(HERE, 'data', 'story', iid + '-map.json'), encoding='utf-8'))
            self.assertEqual(m['Player']['Look'], who)
            self.assertIn(who, play.NPC_LOOKS)


    def test_interlude_5_hands_the_telling_from_ysmay_to_aldwin(self):          # NL-131
        sys.path.insert(0, HERE)
        from ninthlamp import world
        w = world.World(chapter='in05', seed=3)
        self.assertEqual(play.teller(w)['Look'], 'ysmay')
        w.scene_start('in05:s04')
        self.assertEqual(play.teller(w)['Look'], 'aldwin')
        self.assertIsNone(play.teller(world.World(chapter='ch01', seed=3)))

    def test_ysmay_is_younger_in_the_old_capital(self):                         # NL-132: a person's look can differ by chapter
        self.assertEqual(play.NPC_LOOKS['ysmay@ch09']['Hair'], 'brown')
        self.assertEqual(play.NPC_LOOKS['ysmay']['Hair'], 'grey')

if __name__ == '__main__':
    unittest.main()
