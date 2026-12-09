"""NL-43 (Doc 12-08): chapter 2 "What the River Owes" plays from chapter 1's end to its own (Shakespeare's scribe ch02, Gandor K12)."""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
from ninthlamp import world  # noqa: E402


def play(w, pick_at=None, steps=600):
    """Pick reply 0 everywhere (or pick_at[scene id]), fight by the frame's own bot, go on, until the chapter ends."""
    out, seen = [], []
    for _ in range(steps):
        if w.over:
            break
        if w.scene and w.scene['Stage'] == 'fight':
            out += w.auto('lamp')
            continue
        if w.scene and w.scene['Stage'] == 'choose':
            out += w.choose_price(0)
            continue
        if w.scene and w.scene['Stage'] == 'pick':
            seen.append(w.scene['Id'])
            out += w.pick((pick_at or {}).get(w.scene['Id'], 0))
            continue
        if w.scene and w.scene['Stage'] == 'after':
            out += w.go_on()
            continue
        break
    return out, seen


class ChapterTwo(unittest.TestCase):
    def test_chapter_one_hands_on_to_two(self):
        self.assertEqual(world.World(seed=3).next_chapter_id(), 'ch02')

    def test_two_plays_to_its_end_waiting_out_the_weir(self):
        w = world.World(chapter='ch02', seed=4)
        out, seen = play(w)
        self.assertTrue(w.over, seen[-3:])
        self.assertIn('END OF CHAPTER 2.', out)
        self.assertEqual(seen[0], 'ch02:s01')
        self.assertIn('ch02:s12', seen)
        self.assertIsNone(w.next_chapter_id(), 'no chapter 3 files yet: the chapter ends there')
        self.assertTrue(all(h['Level'] <= 2 for h in w.party), 'K12 s4: no LEVEL-UP in chapter 2')

    def test_the_weir_fight(self):
        w = world.World(chapter='ch02', seed=5)
        out, seen = play(w, pick_at={'ch02:s09': 1})
        self.assertTrue(w.over)
        self.assertIn('ch02:s10', seen)

    def test_the_company_carries_over(self):
        w1 = world.World(seed=3)
        w1.flags += ['river-road-lead', 'ninth-lit']
        w1.items.append('hand-lamp')
        w1.over = True
        w2 = w1.next_chapter()
        self.assertEqual(w2.chapter, 'ch02')
        self.assertIs(w2.party, w1.party)
        self.assertIs(w2.journal, w1.journal)
        self.assertIn('river-road-lead', w2.flags)
        self.assertIn('hand-lamp', w2.items)

    def test_a_chapter_two_save_loads_into_chapter_two(self):
        import tempfile
        os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
        sys.path.insert(0, os.path.join(HERE, 'view'))
        import play
        play.SAVE = os.path.join(tempfile.mkdtemp(), 'quick.json')
        w = world.World(chapter='ch02', seed=6)
        play_out = play.save(w)
        back = world.World(seed=7)
        self.assertTrue(play.load(back))
        self.assertEqual(back.chapter, 'ch02')
        self.assertIn('ch02:s01', back.scenes)


if __name__ == '__main__':
    unittest.main()
