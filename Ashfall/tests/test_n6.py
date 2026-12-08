"""NetRunner N6 (2026-11-30): the study rule as Gandor ruled it (GM-RULINGS-G5 section 4). The first study of an Old World
thing is free at DC 13; each one after costs an hour and is 2 harder (15, 17, 19); four in all. The count belongs to
the thing. Ashfall keeps no clock: an hour costs what an hour costs in a Glow zone, one more exposure, and nothing
anywhere else (that was N6; N10 gives the hour its price outside the Glow: tests/test_n10.py)."""
import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from ashfall import chargen, game, puzzle, rng, rules, tuning

ITEM = 'Humming cylinder'
OPEN = 'puzzle Humming_cylinder %s'
HOUR = 'An hour goes by, bent over the humming cylinder.'


def table(seed=11):
    rng.init(seed)
    ch = chargen.quick('changed', 'tinker', 'vault', 'Dex', 'p1')
    st, _ = game.new_game(ch, seed=seed, tutor=False, start='hollow:square')
    chargen.add_item(ch, ITEM, 1)
    return st, ch


class Study(unittest.TestCase):
    def setUp(self):
        self.st, self.ch = table()
        self.asked, self.exposed = [], []
        self.real_check, self.real_expose = rules.check, rules.expose
        self.result = True

        def check(state, ch, skill, dc, adv=0, what='', **more):
            self.asked.append((ch['Id'], dc, adv))
            return self.result, ['[ROLL] (the test) DC %d' % dc]
        rules.check = check
        rules.expose = lambda state, ch, glow, *a: self.exposed.append((ch['Id'], glow)) or ['(exposed %s)' % ch['Name']]

    def tearDown(self):
        rules.check, rules.expose = self.real_check, self.real_expose
        tuning._CACHE.pop('all', None)

    def study_label(self):
        return next((label for label, cmd in game.options(self.st) if cmd == 'hint'), None)

    def test_free_once_then_an_hour_and_two_harder_each_time(self):
        st = self.st
        game.command(st, OPEN % 'p1')
        self.result = False                                   # a failed study shows nothing, so there is always a place left to find
        said = []
        for n, dc in enumerate((13, 15, 17, 19)):
            self.assertEqual(self.study_label(), 'Study it first (Tech or Lore, DC 13): may reveal a symbol' if n == 0 else 'Study it again: an hour and one water (Tech or Lore, DC %d)' % dc)
            out = game.command(st, 'hint')
            self.assertEqual(out, ([HOUR, '- Water'] if n else []) + ['[ROLL] (the test) DC %d' % dc, 'The markings make no sense to you yet.'])
            said += out
        self.assertEqual([dc for _, dc, _ in self.asked], [13, 15, 17, 19])
        self.assertEqual(said.count(HOUR), 3, 'the first was free')
        self.assertEqual((puzzle.studies(st['Puzzle']), st['Puzzle']['Hinted']), (4, True))
        self.assertIsNone(self.study_label(), 'four in all')
        self.assertEqual(game.command(st, 'hint'), ['There is nothing more to learn by looking at it.'], 'and no hour is charged for asking')
        self.assertEqual(len(self.asked), 4)

    def test_a_pass_shows_a_place_each_time_and_stops_when_all_are_known(self):
        st = self.st
        game.command(st, OPEN % 'p1')
        game.command(st, 'hint')
        game.command(st, 'hint')
        self.assertEqual(len(st['Puzzle']['Shown']), 2)
        st['Puzzle']['Shown'] = {i: st['Puzzle']['Code'][i] for i in range(puzzle.LENGTH)}
        self.assertIsNone(self.study_label())
        self.assertEqual(game.command(st, 'hint'), ['Every place is known already.'])
        self.assertEqual(puzzle.studies(st['Puzzle']), 2, 'nothing spent')

    def test_the_count_belongs_to_the_thing(self):
        st, ch = self.st, self.ch
        friend = chargen.quick('pure', 'rover', 'caravan', 'Ash', 'p2')
        st['Party'].append(friend)
        self.result = False
        game.command(st, OPEN % 'p1')
        game.command(st, 'hint')
        game.command(st, 'giveup')
        game.command(st, OPEN % 'p1')
        self.assertEqual(self.study_label(), 'Study it again: an hour and one water (Tech or Lore, DC 15)', 'putting it away does not hand the free one back')
        game.command(st, 'giveup')
        ch['Inventory'].pop(ITEM)
        chargen.add_item(friend, ITEM, 1)
        game.command(st, OPEN % 'p2')
        self.assertIn(HOUR, game.command(st, 'hint'))
        self.assertEqual(self.asked, [('p1', 13, 1), ('p2', 15, 0)], 'nor does handing it to someone else; the one holding it rolls, with their own edge')

    def test_a_thing_kept_from_before_the_count(self):
        self.assertEqual(puzzle.studies({'Hinted': True}), 1)
        self.assertEqual(puzzle.studies({'Hinted': False}), 0)
        self.assertEqual(puzzle.studies({'Hinted': True, 'Studies': 3}), 3)
        st = self.st
        game.command(st, OPEN % 'p1')
        st['Puzzle']['Hinted'] = True                         # as a 1.9.3 save has it: studied, no count
        self.assertEqual(self.study_label(), 'Study it again: an hour and one water (Tech or Lore, DC 15)')
        self.assertEqual(game.command(st, 'hint')[0], HOUR)
        self.assertEqual(st['Puzzle']['Studies'], 2)

    def test_an_hour_in_the_glow_is_an_exposure_for_everyone_standing(self):
        st = self.st
        friend = chargen.quick('pure', 'rover', 'caravan', 'Ash', 'p2')
        st['Party'].append(friend)
        game.modules()['hollow']['Scenes']['n6-hot'] = {'Text': ['x'], 'Glow': 2, 'Choices': [{'Text': 'Go.', 'Goto': 'square'}]}
        try:
            game.goto(st, 'hollow:n6-hot')
            self.exposed.clear()                              # walking in is its own exposure
            self.result = False
            game.command(st, OPEN % 'p1')
            game.command(st, 'hint')
            self.assertEqual(self.exposed, [], 'the free study costs nothing here either')
            out = game.command(st, 'hint')
            self.assertEqual(out[:3], [HOUR, '(exposed Dex)', '(exposed Ash)'])
            self.assertEqual(self.exposed, [('p1', 2), ('p2', 2)])
            friend['Dead'] = True
            game.command(st, 'hint')
            self.assertEqual(self.exposed[2:], [('p1', 2)], 'only the living')
        finally:
            del game.modules()['hollow']['Scenes']['n6-hot']

    def test_an_hour_anywhere_else_is_a_water_and_nothing_more(self):
        st = self.st
        water = self.ch['Inventory']['Water']
        before = (st['Day'], self.ch['Hp']['cur'])
        game.command(st, OPEN % 'p1')
        self.result = False
        for _ in range(4):
            game.command(st, 'hint')
        self.assertEqual(self.exposed, [])
        self.assertEqual(self.ch['Inventory']['Water'], water - 3, 'three paid hours, three water (G5 v1.1; test_n10 has the rest)')
        self.assertEqual((st['Day'], self.ch['Hp']['cur']), before, 'no day and no harm')

    def test_the_numbers_are_tuning(self):
        tuning.load()['Puzzle'] = {'StudyDc': 12, 'StudyStep': 3, 'Studies': 2}
        st = self.st
        game.command(st, OPEN % 'p1')
        self.result = False
        self.assertEqual(self.study_label(), 'Study it first (Tech or Lore, DC 12): may reveal a symbol')
        game.command(st, 'hint')
        self.assertEqual(self.study_label(), 'Study it again: an hour and one water (Tech or Lore, DC 15)')
        game.command(st, 'hint')
        self.assertIsNone(self.study_label())
        self.assertEqual([dc for _, dc, _ in self.asked], [12, 15])

    def test_never_more_than_nine_replies(self):
        st = self.st
        game.command(st, OPEN % 'p1')
        self.result = False
        for step in ('hint', 'pick Gear', 'hint', 'pick Bolt', 'pick Eye', 'hint', 'pick Leaf', 'hint'):
            self.assertLessEqual(len(game.options(st)), 9, step)
            game.command(st, step)
        self.assertLessEqual(len(game.options(st)), 9)


if __name__ == '__main__':
    unittest.main()
