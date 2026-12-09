"""NL-61 (Gandor desk 12-09): chapter 3 "The Clerk's Road" plays from chapter 2's end to its own (Shakespeare's scribe ch03, Gandor K13)."""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
from ninthlamp import fight as fight_mod, rng, world  # noqa: E402
from tests.test_ch02 import play, walk_on  # noqa: E402


def road(seed, start=0, plan='lamp'):
    w = world.World(chapter='ch03', seed=seed)
    out, seen = [], []
    for _ in range(800):
        if w.over:
            break
        sc = w.scene
        if sc and sc['Stage'] == 'fight':
            out += w.auto(plan)
        elif sc and sc['Stage'] == 'choose':
            out += w.choose_price(0)
        elif sc and sc['Stage'] == 'pick':
            seen.append(sc['Id'])
            out += w.pick(start if sc['Id'] == 'ch03:s09' else 0)
        elif sc and sc['Stage'] == 'after':
            out += w.go_on()
        elif not walk_on(w, out):                         # NL-66: the King's Road east is walked between its scenes
            break
    return w, out, seen


class ChapterThree(unittest.TestCase):
    def test_chapter_two_hands_on_to_three(self):
        self.assertEqual(world.World(chapter='ch02', seed=3).next_chapter_id(), 'ch03')

    def test_three_plays_to_its_end_and_levels_to_3(self):
        w, out, seen = road(4)
        self.assertTrue(w.over, seen[-3:])
        self.assertEqual(seen[0], 'ch03:s01')
        self.assertIn('ch03:s12', seen)
        self.assertTrue(all(h['Level'] == 3 for h in w.party), 'K13 s0: LEVEL-UP 3 at the end')
        self.assertIn('torn-page', w.items)

    def test_one_fight_from_scene_10_and_both_starts(self):
        for start, flag in ((0, 'start-at-lamp'), (1, 'start-facing')):
            w, out, seen = road(5, start)
            self.assertIn(flag, w.flags)
            self.assertEqual(sum(1 for x in out if 'flickers: d6' in x) >= 1, True)
            self.assertEqual(seen.count('ch03:s10'), 1)

    def test_the_board_four_duns_and_the_flicker(self):
        rows = fight_mod.parse_rows(open(os.path.join(HERE, 'data', 'story', 'ch03-the-ninth-lamp.md')).read(), 'clerks-road')
        self.assertEqual(rows[-1], '#EEE.E#')
        w = world.World(chapter='ch03', seed=6)
        w.party[0]['Hp'] = w.party[0]['MaxHp']
        f = fight_mod.Fight(w.party, rows, first=True, fourth=False, flicker=True, foes=['a', 'b', 'c', 'd'])
        self.assertEqual(len(f.standing('foe')), 4)
        self.assertTrue(f.flicker)
        self.assertFalse(f.price_owed)

    def test_tearing_the_cloth_costs_nothing(self):
        for seed in range(12):
            w, out, seen = road(seed)
            if 'cloth-torn' in w.flags:
                self.assertIn('It was never out, and it asks nothing.', ' '.join(out))
                self.assertNotIn('The price, shown once', ' '.join(out))
                return
        self.fail('no seed of 12 tore the cloth')

    def test_the_burned_line_is_never_printed(self):
        """K13 s1 (bible 4.5): scene 6 shows the gap as dashes, never the line the Ninth took."""
        w = world.World(chapter='ch03', seed=7)
        text = ' '.join(w.words(t) for t in w.scenes['ch03:s06']['Text'])
        self.assertIn('- - - - - -', text)
        self.assertIn('A line you do not know.', text)
        self.assertNotIn('ENGINE NOTE', text)

    def test_the_company_carries_over_from_two(self):
        w2 = world.World(chapter='ch02', seed=3)
        w2.flags += ['knew-her-name']
        w2.items.append('constance-note')
        w2.over = True
        w3 = w2.next_chapter()
        self.assertEqual(w3.chapter, 'ch03')
        self.assertIs(w3.party, w2.party)
        self.assertIn('constance-note', w3.items)


if __name__ == '__main__':
    unittest.main()
