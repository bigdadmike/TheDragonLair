"""NL 0.5.0 (owner 12-07 17:56, from what SSGMS does well): the road of making a company is shown, the sheet is shown
as you choose, and each hero keeps a life so far."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from ninthlamp import looks, world  # noqa: E402


class Life(unittest.TestCase):
    def test_the_step_bar_shows_the_whole_road(self):
        st = looks.new_setup()
        self.assertEqual([s for _, s in looks.step_bar(st)], ['on'] + ['todo'] * 7)
        st['Step'], st['Seat'] = 'seats', 2
        bar = looks.step_bar(st)
        self.assertEqual([s for _, s in bar], ['done'] * 5 + ['on', 'todo', 'todo'])
        self.assertEqual(bar[5][0], st['Seats'][2]['Name'])

    def test_still_as_they_came_shrinks_as_you_choose(self):
        st = looks.new_setup()
        s = st['Seats'][0]
        self.assertEqual(looks.as_they_came(s), ['name', 'kind', 'abilities', 'background', 'skills', 'picture', 'voice', 'look', 'threads'])
        s['Name'] = 'Bryn'
        st['Row'] = looks.SEAT_ROWS.index('Class')
        looks.change(st, 'Class', 1)
        self.assertNotIn('name', looks.as_they_came(s))
        self.assertNotIn('kind', looks.as_they_came(s))

    def test_the_sheet_follows_the_choices(self):
        st = looks.new_setup()
        before = looks.sheet_lines(st, 0)
        looks.change(st, 'Class', 1)
        after = looks.sheet_lines(st, 0)
        self.assertNotEqual(before[0], after[0])
        self.assertIn(st['Seats'][0]['Class'], after[0])

    def test_a_hero_keeps_a_life_so_far(self):
        w = world.World(seed=3)
        for h in w.party:
            self.assertEqual(len(h['Life']), 1)
            self.assertIn('Set out on the King', h['Life'][0])
        w.life(w.party[1]['Name'], 'Did a thing.')
        self.assertEqual(w.party[1]['Life'][-1], 'Did a thing.')
        w.life('nobody of that name', 'x')                    # never raises


    def test_only_what_mattered(self):
        """Gandor 12-07 18:19 s4: a place first seen, a person met by name; the start is not 'first seen'; an Elf is 'An Elf'."""
        w = world.World(seed=3)
        self.assertIn('seen=%s' % w.map_id, w.flags)
        w._go({'Map': 'aldersford', 'At': [1, 1]})
        w._go({'Map': 'aldersford', 'At': [1, 1]})
        for h in w.party:
            self.assertEqual(sum(1 for l in h['Life'] if l == 'First saw Aldersford.'), 1)
        w.talking = 'oswin'
        w.ask('NAME')
        w.talking = 'oswin'
        w.ask('NAME')
        self.assertEqual(sum(1 for l in w.party[0]['Life'] if l.startswith('Met Oswin')), 1)
        elf = next((h for h in w.party if h['Species'][:1] in 'AEIOU'), None)
        if elf:
            self.assertTrue(elf['Life'][0].startswith('An '))

    def test_a_life_records_only_what_mattered(self):
        """NL-03 (Gandor 18:19 s4, Shakespeare's life-lines-ch01.json): a ruled check writes its own line, passed or failed,
        with no numbers; a routine check writes nothing."""
        from ninthlamp import rules
        for d20, want in ((20, 'Unhooked a horse'), (1, 'Tried to free a horse')):
            w = world.World(seed=3)
            w.scene_start('ch01:s04')
            rules.OWN_D20 = [d20]
            w.pick(next(j for j, t in enumerate(w.replies()) if t.startswith('Unhook')))
            lines = [l for h in w.party for l in h['Life'][1:]]
            self.assertEqual(len(lines), 1)
            self.assertTrue(lines[0].startswith(want))
            self.assertNotRegex(lines[0], r'\d')
        w = world.World(seed=3)
        w.scene_start('ch01:s04')
        rules.OWN_D20 = [20]
        w.pick(next(j for j, t in enumerate(w.replies()) if 'look before' in t))
        self.assertEqual([h['Life'][1:] for h in w.party], [[]] * len(w.party))
        rules.OWN_D20 = []

    def test_chapter_2_life_lines_and_moments(self):
        """NL-63 (K12 s5): ch02's checks write their pair; a moment (not a check) goes in every hero's life."""
        from ninthlamp import rules
        w = world.World(chapter='ch02', seed=5)
        w.scene_start('ch02:s07')
        w.pick(0)
        for h in w.party:
            self.assertEqual(h['Life'][-1], 'Drank tea on the stilts with the woman who put out the Ninth.')
        w.scene_start('ch02:s04')
        rules.OWN_D20 = [1]
        w.pick(next(j for j, t in enumerate(w.replies()) if 'who sends' in t))
        rules.OWN_D20 = []
        self.assertTrue(any(l.startswith('Asked who sends the dead') for h in w.party for l in h['Life']))
        w.scene_start('ch02:s09')
        w.pick(next(j for j, t in enumerate(w.replies()) if t.startswith('Put the hand-lamp')))
        self.assertEqual(w.party[0]['Life'][-1], "Put the light out on the weir and let the river's dead go by.")

if __name__ == '__main__':
    unittest.main()
