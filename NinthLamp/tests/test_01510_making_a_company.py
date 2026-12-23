"""0.15.10 (Duet, by hand): the first five minutes. The pages before the road had no picture, a hero lost the painting with the first letter of a
new name, and nothing said what a class or a number does."""
import os
import sys
import unittest

os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
os.environ.setdefault('SDL_AUDIODRIVER', 'dummy')
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for p in (ROOT, os.path.join(ROOT, 'view')):
    if p not in sys.path:
        sys.path.insert(0, p)
import pygame  # noqa: E402
import play  # noqa: E402
import stand  # noqa: E402
from ninthlamp import fight, looks, party, rules, world  # noqa: E402

PAINTED = os.path.isfile(os.path.join(ROOT, 'art', 'standees', 'standee_galen.png'))


def view():
    pygame.init()
    v = play.View(pygame.display.set_mode((play.W, play.H)), world.World(seed=5))
    v.setup = looks.new_setup()
    return v


def seat(**k):
    return dict(looks.seat(party.READY[0]), **k)


class Figures(unittest.TestCase):
    def test_a_new_name_keeps_the_painting(self):
        for spec in party.READY:
            s = looks.seat(spec)
            s['Name'] = 'Hafren'
            self.assertEqual(looks.figure_of(s), spec['Name'].lower())
            self.assertEqual(looks.colours_of(s), {})

    def test_every_class_has_a_figure_and_every_figure_its_layers(self):
        self.assertEqual(set(looks.FIGURE_OF), set(rules.CLASSES))
        for fig in set(looks.FIGURE_OF.values()):
            for k in looks.PAINTED_LAYERS[fig]:
                name = {'Skin': 'skin', 'Hair': 'hair', 'Color': 'cloth', 'Cloak': 'cloak'}[k]
                p = os.path.join(stand.LAYERS, '%s_%s.png' % (fig, name))
                self.assertTrue(os.path.isfile(p), p)
                if PAINTED:
                    self.assertEqual(pygame.image.load(p).get_size(), pygame.image.load(stand.painted(fig)).get_size())

    def test_changing_the_class_changes_the_figure_and_back(self):
        st = looks.new_setup()
        s = st['Seats'][0]
        for _ in rules.CLASSES:
            looks.change(st, 'Class', 1)
            self.assertEqual(s['Figure'], looks.FIGURE_OF[s['Class']])
        s['Figure'] = 'drawn'                                      # asked for: it stays
        looks.change(st, 'Class', 1)
        self.assertEqual(s['Figure'], 'drawn')

    def test_an_orcs_green_does_not_stay_on_a_human(self):
        st = looks.new_setup()
        seen = {}
        for _ in rules.SPECIES:
            s = looks.change(st, 'Species', 1)
            seen[s['Species']] = s['Look']['Skin']
        self.assertEqual((seen['Orc'], seen['Tiefling'], seen['Human'], seen['Halfling']), ('green', 'red', 'tan', 'tan'))

    def test_a_company_from_before_has_figures_too(self):
        h = dict(party.ready_party()[0], Look=dict(looks.READY_LOOKS['Galen']))
        self.assertEqual(looks.figure_of(h), 'galen')
        h.update(Name='Brogan', Class='Ranger')
        self.assertEqual(looks.figure_of(h), 'celyn')
        self.assertEqual(looks.colours_of(h)['cloth'], dict(looks.COLORS)['red'])

    def test_the_hero_of_the_road_is_the_hero_of_the_page(self):
        st = looks.new_setup()
        st['Seats'][1].update(Figure='idwal')
        st['Seats'][1]['Look']['Color'] = 'green'
        h = looks.build_party(st)[1]
        self.assertEqual((h['Figure'], looks.colours_of(h)['cloth']), ('idwal', dict(looks.COLORS)['green']))
        self.assertEqual(play.hero_look(h)['Weapon'], 'staff')      # the small one on the map holds what the painted one holds

    @unittest.skipUnless(PAINTED, 'the painted figures are in the second part')
    def test_the_colours_are_on_the_painting(self):
        view()
        plain, red = seat(), seat(Look=dict(looks.READY_LOOKS['Galen'], Color='green'))
        a, b = stand._painting(stand.of_hero(plain))[0], stand._painting(stand.of_hero(red))[0]
        at = (250, 250)                                            # his tunic
        self.assertGreater(a.get_at(at)[0], a.get_at(at)[1])
        self.assertGreater(b.get_at(at)[1], b.get_at(at)[0])
        self.assertEqual(a.get_at((430, 320)), b.get_at((430, 320)))      # not the shield

    @unittest.skipUnless(PAINTED, 'the painted figures are in the second part')
    def test_going_through_every_colour_does_not_fill_the_memory(self):
        view()
        for c, _ in looks.COLORS:
            for sk, _ in looks.SKINS:
                stand._painting(stand.of_hero(seat(Look=dict(looks.READY_LOOKS['Galen'], Color=c, Skin=sk))))
        self.assertLessEqual(len([k for k in stand._RAW if '|' in k]), 13)


class Threads(unittest.TestCase):
    def test_a_made_hero_is_no_he_and_no_she(self):
        st = looks.new_setup()
        for s in st['Seats']:
            s['Name'] = 'Hafren' + s['Ready'][0]
        for h, spec in zip(looks.build_party(st), party.READY):
            for part in ('person', 'place', 'promise'):
                a, b = h['Threads'][part], spec['Threads'][part]
                self.assertEqual(a.split(',')[0].split(' ')[0], b.split(',')[0].split(' ')[0])       # the same person, the same thing
                self.assertNotRegex(a, r'\b(he|him|his)\b', a)
            self.assertNotRegex(h['Memory'], r'\b(he|him|his|hers)\b')
        self.assertEqual(looks.build_party(looks.new_setup())[1]['Threads'], dict(party.READY[1]['Threads']))      # the ready four keep theirs


class Pages(unittest.TestCase):
    def test_every_row_says_what_it_is_and_it_fits(self):
        v = view()
        st = v.setup
        st['Step'] = 'seats'
        for cls in rules.CLASSES:
            for fig in ('galen', 'celyn', 'drawn'):
                st['Seats'][0].update(Class=cls, Figure=fig)
                rows = looks.seat_rows(st['Seats'][0]) + ['Next']
                step, gap = play.row_step(len(rows))
                top = 88 + 36 + step * len(rows) + 3 * (gap - step) + 4
                for i, r in enumerate(rows):
                    head, said = looks.row_says(st, r)
                    self.assertTrue(head and said and all(said), r)
                    low = min(top + 38 + step * len(sum((v.wrap(t, f, play.W - 440 - 24 - 26) for t in said), [])) for f, step in ((v.small, 19), (v.fine, 16)))
                    self.assertLessEqual(low, play.H - 60, (cls, fig, r))

    def test_the_class_page_tells_the_games_own_numbers(self):
        st = looks.new_setup()
        for i in range(12):
            looks.change(st, 'Class', 1)
            s = st['Seats'][0]
            text = ' '.join(looks.row_says(st, 'Class')[1])
            kit = fight.KIT[s['Class']]
            h = looks.build_party(st)[0]
            self.assertIn('Armour class %d.' % looks.growth.ac(h, kit['Ac']), text)
            m = rules.mod(h['Abilities'][kit['Attack'][1]])
            self.assertIn('d20%+d to hit, %dd%d%+d' % (m + 2, kit['Attack'][2], kit['Attack'][3], m), text)
            self.assertEqual('two strikes' in text, s['Class'] in fight.EXTRA_ATTACK)

    def test_the_first_pages_by_keys_and_nothing_off_the_screen(self):
        v = view()
        for step in ('welcome', 'style', 'dice', 'seats'):
            self.assertEqual(v.setup['Step'], step)
            v.draw_setup()
            for r, _ in v.setup_rects:
                self.assertTrue(pygame.Rect(0, 0, play.W, play.H).contains(r), (step, r))
            if step != 'seats':
                play.handle_setup(v, pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN, unicode='\r', mod=0))

    def test_left_and_right_choose_a_card(self):
        v = view()
        v.setup['Step'] = 'style'
        play.handle_setup(v, pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RIGHT, unicode='', mod=0))
        self.assertEqual(v.setup['Style'], 'master')
        play.handle_setup(v, pygame.event.Event(pygame.KEYDOWN, key=pygame.K_LEFT, unicode='', mod=0))
        self.assertEqual(v.setup['Style'], 'thick')

    def test_your_own_company_stands_on_the_first_page(self):
        import tempfile
        from ninthlamp import saves
        v = view()
        v.shelf = saves.Shelf(tempfile.mkdtemp())
        st = looks.new_setup()
        st['Seats'][0].update(Name='Brogan', Figure='celyn')
        v.w = world.World(seed=5, heroes=looks.build_party(st))
        v.shelf.new_company(v.w)
        v.shelf.autokeep(v.w)
        v.look_for_saves()
        self.assertEqual([h['Name'] for h in v.kept_party()][:2], ['Brogan', 'Elspet'])
        self.assertEqual(looks.figure_of(v.kept_party()[0]), 'celyn')
        v.draw_setup()
        v.kept_at = 1                                              # "A new company"
        self.assertEqual(v.kept_party(), [])
        v.draw_setup()

    def test_the_first_page_with_kept_companies(self):
        v = view()
        for n in (1, 3, 9):
            v.kept = [('s%d' % i, 'Galen, Elspet, Celyn, Idwal. Chapter 1, Aldersford', 'Today, 21:04') for i in range(n)]
            v.kept_at = n
            v.setup_note = 'That company could not be opened. It was not deleted.'
            v.draw_setup()
            for r, _ in v.setup_rects:
                self.assertTrue(pygame.Rect(0, 0, play.W, play.H - 100).contains(r), (n, r))


if __name__ == '__main__':
    unittest.main()
