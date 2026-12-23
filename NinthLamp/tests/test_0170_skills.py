"""0.17.0: what a hero is good at is the player's to pick, from the class's own list (SRD 5.2.1)."""
import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'view'))
from ninthlamp import growth, looks, party, rules, skills


class Lists(unittest.TestCase):
    def test_every_class_has_a_list_and_its_old_skills_are_on_it(self):
        self.assertEqual(set(skills.OF), set(rules.CLASSES))
        self.assertEqual(set(skills.SAYS), set(rules.SKILLS))
        for c, (n, L) in skills.OF.items():
            self.assertTrue(set(L) <= set(rules.SKILLS))
            self.assertEqual(len(looks.CLASS_KIT[c][1]), n, c)
            self.assertTrue(set(looks.CLASS_KIT[c][1]) <= set(L), c)
            self.assertIn(n, looks.NUMBER)
            self.assertIn(len(L), looks.NUMBER)

    def test_whoever_changes_nothing_gets_what_they_came_with(self):
        """0.18.0: the background's two, the class's own number of others, and an elf's or a human's one more; none of them twice."""
        st = looks.new_setup()
        for h, spec in zip(looks.build_party(st), party.READY):
            back = growth.BACKGROUNDS[growth.background(h)][0]
            self.assertTrue(set(back) <= set(h['Skills']))
            self.assertTrue(set(spec['Skills']) <= set(h['Skills']))
            self.assertEqual(len(h['Skills']), len(set(h['Skills'])))
            self.assertEqual(len(h['Skills']), 2 + skills.of(h['Class'])[0] + (h['Species'] in ('Elf', 'Human')))

    def test_the_road_asks_for_every_one_of_them(self):
        self.assertTrue(all(skills.asked().values()), skills.asked())


class Picking(unittest.TestCase):
    def test_the_first_taken_makes_room_and_a_gap_is_filled(self):
        st = looks.new_setup()
        s = st['Seats'][0]
        sug, back = looks.suggested(s), looks.from_before(st)                      # a fighter who was a soldier has Athletics from there
        self.assertEqual(skills.theirs(s, sug, back), ('Perception', 'Insight'))
        self.assertIn('Perception', skills.press(s, 'Survival', sug, back))
        self.assertEqual(s['Skills'], ['Insight', 'Survival'])
        self.assertEqual(skills.press(s, 'Arcana', sug, back), '')                 # not a fighter's
        self.assertIn('already', skills.press(s, 'Athletics', sug, back))
        skills.press(s, 'Insight', sug, back)
        self.assertEqual(s['Skills'], ['Survival'])
        got = looks.build_party(st)[0]['Skills']
        self.assertEqual(len(got), 5)
        self.assertTrue({'Survival', 'Perception'} <= set(got))

    def test_another_class_starts_from_its_own(self):
        st = looks.new_setup()
        skills.press(st['Seats'][0], 'Survival', looks.suggested(st['Seats'][0]), looks.from_before(st))
        looks.change(st, 'Class', 1)
        h = looks.build_party(st)[0]
        self.assertTrue(set(looks.CLASS_KIT[h['Class']][1]) <= set(h['Skills']))
        self.assertNotIn('Survival', h['Skills'])

    def test_nobody_is_said_and_then_not(self):
        st = looks.new_setup()
        self.assertEqual(looks.nobody(st), [])                                     # 0.18.0: the four as they come leave no gap
        for s in st['Seats']:
            looks.change(dict(st, Seats=[s], Seat=0), 'Class', next(i for i in range(12) if rules.CLASSES[(rules.CLASSES.index(s['Class']) + i) % 12] == 'Barbarian'))
        self.assertTrue(looks.nobody(st))


class Window(unittest.TestCase):
    def setUp(self):
        os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
        try:
            import pygame, play
        except ImportError:
            self.skipTest('pygame is not installed')
        self.pg, self.play = pygame, play

    def test_by_keys_and_by_clicks_for_every_class(self):
        pg, play = self.pg, self.play
        pg.init()
        v = play.View(pg.display.set_mode((play.W, play.H)), play.world.World())
        v.setup = looks.new_setup()
        v.setup['Step'] = 'seats'
        key = lambda k: play.handle_setup(v, pg.event.Event(pg.KEYDOWN, key=k, mod=0, unicode='', scancode=0))
        for c in rules.CLASSES:
            s = v.setup['Seats'][0]
            while s['Class'] != c:
                looks.change(v.setup, 'Class', 1)
            row = looks.seat_rows(s).index('Skills')
            v.setup['Row'] = row
            key(pg.K_RETURN)
            v.draw_setup()
            self.assertEqual(len([1 for _, (w, _) in v.setup_rects if w == 'skill']), len(skills.of(c)[1]))
            self.assertTrue(all(r.bottom < play.H - 56 for r, (w, _) in v.setup_rects if w == 'skill'))
            last = [r for r, (w, _) in v.setup_rects if w == 'skill'][-1]
            play.click_setup(v, last.center)
            v.draw_setup()
            self.assertIn(skills.of(c)[1][-1], looks.build_party(v.setup)[0]['Skills'])
            key(pg.K_RETURN)
            self.assertIsNone(v.setup.get('Pick'))
            self.assertEqual(v.setup['Row'], row + 1)
            v.draw_setup()


if __name__ == '__main__':
    unittest.main()
