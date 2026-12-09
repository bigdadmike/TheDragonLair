"""NL-68 (Gandor desk 12-09): interlude 2 (Leofric) and chapter 4 "The First Undercroft" (Shakespeare's scribe files, Gandor K14)."""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
from ninthlamp import world  # noqa: E402


def play(w, picks=None, plan='lamp', steps=900):
    out, seen = [], []
    for _ in range(steps):
        if w.over:
            break
        sc = w.scene
        if sc and sc['Stage'] == 'fight':
            out += w.auto(plan)
        elif sc and sc['Stage'] == 'choose':
            out += w.choose_price(0)
        elif sc and sc['Stage'] == 'pick':
            seen.append(sc['Id'])
            want = (picks or {}).get(sc['Id'], 0)
            vis = w.visible()
            out += w.pick(want if want < len(vis) else 0)
        elif sc and sc['Stage'] == 'after':
            out += w.go_on()
        else:
            break
    return out, seen


def leofric(picks):
    w = world.World(chapter='in02', seed=3)
    out, seen = play(w, picks)
    return w, out, seen


class InterludeTwo(unittest.TestCase):
    def test_three_hands_on_to_the_interlude_then_four(self):
        self.assertEqual(world.World(chapter='ch03', seed=3).next_chapter_id(), 'in02')
        self.assertEqual(world.World(chapter='in02', seed=3).next_chapter_id(), 'ch04')

    def test_the_interlude_sets_one_of_each_three(self):
        for a in range(3):
            for b in range(3):
                for c in range(2):
                    w, out, seen = leofric({'in02:s02': a, 'in02:s03': b, 'in02:s05': c})
                    self.assertTrue(w.over)
                    f = set(w.flags)
                    self.assertEqual(len(f & {'undercroft-guardian', 'undercroft-forgetting', 'undercroft-bare'}), 1)
                    self.assertEqual(len(f & {'undercroft-truth', 'undercroft-lie', 'undercroft-silent'}), 1)
                    self.assertEqual(len(f & {'leofric-key-river', 'leofric-key-kept'}), 1)

    def test_the_kings_name_is_a_gap(self):
        w, out, seen = leofric({'in02:s04': 0})
        self.assertIn('---- ----', ' '.join(out))


class ChapterFour(unittest.TestCase):
    def four(self, a, b=0, c=0, picks=None, plan='lamp', seed=5):
        w, out, seen = leofric({'in02:s02': a, 'in02:s03': b, 'in02:s05': c})
        w4 = w.next_chapter()
        self.assertEqual(w4.chapter, 'ch04')
        for h in w4.party:
            h['Level'] = 3
        out, seen = play(w4, picks, plan)
        return w4, out, seen

    def test_the_guardian_steps_aside_for_the_words(self):
        w, out, seen = self.four(0)
        self.assertTrue(w.over)
        self.assertIn('guardian-stepped-aside', w.flags)
        self.assertIn('Nothing is lit. Nothing is asked.', ' '.join(out))
        self.assertTrue(all(h['Level'] == 4 for h in w.party))
        self.assertIn('the-scale', w.items)

    def test_forgetting_rolls_each_hero(self):
        w, out, seen = self.four(1)
        self.assertEqual(sum(1 for x in out if ', Wisdom save:' in x), 4)

    def test_the_wall_shows_only_its_own_words(self):
        w, out, seen = self.four(2, b=1)
        w2 = world.World(chapter='ch04', seed=1)
        w2.flags.append('undercroft-lie')
        w2.scene = {'Id': 'ch04:s05', 'Stage': 'pick', 'Said': []}
        text = ' '.join(w2.scene_text())
        self.assertIn('SICKNESS', text)
        self.assertNotIn('WE LIT THE ROAD', text)
        self.assertNotIn('(With FLAG', text)

    def test_the_key_only_if_kept(self):
        w2 = world.World(chapter='ch04', seed=1)
        w2.flags.append('leofric-key-river')
        w2.scene = {'Id': 'ch04:s03', 'Stage': 'pick', 'Said': []}
        self.assertEqual(len(w2.visible()), 2)

    def test_the_scale_takes_a_thread_shown_first(self):
        w, out, seen = self.four(2, picks={'ch04:s09': 0})
        self.assertIn('weighed-the-patron', w.flags)
        joined = ' '.join(out)
        self.assertIn('The price, shown once', joined)
        self.assertIn('The Scale wants its price', joined)


if __name__ == '__main__':
    unittest.main()
