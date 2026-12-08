"""AH + NetRunner (Doc 18:00, owner 17:56): the road is shown, the sheet as you choose, a life so far."""
import os
import sys
import unittest

os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
os.environ.setdefault('SDL_AUDIODRIVER', 'dummy')
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, 'view'))
sys.path.insert(0, os.path.join(HERE, 'tools'))
from altered import career, fight, game  # noqa: E402

ANSWERS = ['go', 'thick', 'game', 'Vex', 'street', 'keep', 'runner']


def person(seed=7, upto=len(ANSWERS)):
    c = career.new(seed)
    for v in ANSWERS[:upto]:
        assert career.answer(c, v), v
    return c


def lines(st, word):
    return [l for l in st['Life'] if word in l]


class TheRoad(unittest.TestCase):
    def test_every_step_is_on_the_bar_and_one_is_on(self):
        for n in range(len(ANSWERS) + 1):
            bar = career.step_bar(person(upto=n))
            self.assertEqual(len(bar), 9)
            at = n if n < len(ANSWERS) else 8                 # the last answer ends the questions; the text game has no look step
            self.assertEqual([s for _, s in bar], ['done'] * at + ['on'] + ['todo'] * (8 - at))
        c = person()
        c['Step'] = 'look'                                    # the view's own step, after the last question
        self.assertEqual([n for n, s in career.step_bar(c) if s == 'on'], ['The look'])

    def test_still_to_choose_shrinks_to_nothing(self):
        seen = [len(career.still_to_choose(person(upto=n))) for n in range(1, len(ANSWERS) + 1)]
        self.assertEqual(seen, sorted(seen, reverse=True))
        self.assertEqual(career.still_to_choose(person()), [])


class TheSheet(unittest.TestCase):
    def test_it_grows_a_choice_at_a_time_and_shows_nothing_early(self):
        self.assertEqual(career.sheet_so_far(career.new(7)), [])
        before = ' '.join(career.sheet_so_far(person(upto=5)))          # raised, but the numbers not yet kept
        self.assertIn('Raised on the street: +2 Reflex, +1 Nerve.', before)
        self.assertNotIn('Grit', before)
        self.assertIn('Still to choose: numbers, work, the look.', before)
        full = career.sheet_so_far(person())
        c = person()
        for a in career.ABILITIES:
            self.assertTrue(any('%s %d (%+d)' % (a, c['Scores'][a], career.mod(c['Scores'][a])) in l for l in full), a)
        self.assertTrue(any(l.startswith('Work: Runner, +2 on Reflex') for l in full))
        self.assertTrue(any(l.startswith('The city: In the thick of it') or l.startswith('The city:') for l in full))

    def test_the_style_bonus_is_said_only_when_there_is_one(self):
        c = career.new(7)
        career.answer(c, 'go'); career.answer(c, 'story')
        self.assertIn('every check +2', career.sheet_so_far(c)[0])
        c = career.new(7)
        career.answer(c, 'go'); career.answer(c, 'thick')
        self.assertNotIn('every check', career.sheet_so_far(c)[0])


class ALife(unittest.TestCase):
    def test_it_starts_with_the_train_and_the_first_district(self):
        st = game.new(person(3))
        self.assertEqual(len(st['Life']), 2)
        self.assertTrue(st['Life'][0].startswith('Night 1. Stepped off the night train into %s.' % st['City']['Name']))
        self.assertIn('First saw %s.' % game.here(st)['Name'], st['Life'][1])

    def test_a_place_first_seen_is_one_line_once(self):
        st = game.new(person(3))
        home = st['At']
        game.command(st, 'move')
        game.command(st, next(c for _, c in game.options(st) if c.startswith('go:')))
        there = game.here(st)['Name']
        self.assertEqual(len(lines(st, 'First saw %s.' % there)), 1)
        for to in (home, None):                              # home again, then back there: no second line
            for _ in range(4):
                if st['Watch'] >= 2:
                    game.command(st, 'room'); game.command(st, 'sleep')
            game.command(st, 'move')
            go = [c for _, c in game.options(st) if c.startswith('go:')]
            pick = [c for c in go if (int(c.split(':')[1]) == home) == (to == home)] or go
            game.command(st, pick[0])
        self.assertEqual(len(lines(st, 'First saw %s.' % there)), 1)
        self.assertEqual(len(st['Life']), len(set(st['Life'])))

    def job(self, st, die):
        game.command(st, 'board')
        game.command(st, next(c for _, c in game.options(st) if c.startswith('take:')))
        power = st['Job']['Power']
        for _ in range(3):
            if not st['Job']:
                break
            st['Own'].append(die)
            game.command(st, game.options(st)[0][1])
        return power

    def test_the_first_job_kept_with_a_power_is_a_line_and_the_rest_are_the_count(self):
        st = game.new(person(3))
        power = self.job(st, 20)
        self.assertEqual(len(lines(st, 'Kept a first job')), 1)
        self.assertIn(power, lines(st, 'Kept a first job')[0])
        while st['Watch'] >= 2 and not st['Over']:
            game.command(st, 'sleep')
        if self.job(st, 20) == power:
            self.assertEqual(len(lines(st, 'Kept a first job')), 1)
        self.assertEqual(st['Kept'], 2)
        self.assertIn('Jobs kept 2, blown 0.', ' '.join(game.life_page(st)[0]))

    def test_a_job_not_kept_is_a_line(self):
        st = game.new(person(3))
        self.job(st, 1)
        self.assertEqual(st['Blown'], 1)
        self.assertEqual(len(lines(st, 'did not keep it')), 1)

    def test_the_hard_month_is_written_by_the_week(self):
        # Gandor 18:39: a job not kept is its own line only the first time with each power; after that, one line a week.
        self.assertEqual(game.bad_week(['the Dock Unions', 'the Open Channel', 'the Dock Unions']), "A bad week: three jobs lost, two of them the Dock Unions'.")
        self.assertEqual(game.bad_week(['the Open Channel']), "A bad week: one job lost, the Open Channel's.")
        self.assertEqual(game.bad_week(['the Open Channel'] * 2), "A bad week: two jobs lost, all of them the Open Channel's.")
        self.assertIsNone(game.bad_week([]))
        st = game.new(person(3))

        def lose(power):
            st['Job'] = {'Power': power, 'Text': 'Carry a message', 'Misses': 2, 'Beat': 1, 'Tier': 1, 'Pay': 10, 'Short': False, 'Marks': []}
            game.wrap(st, [])
        for p in ('the Dock Unions', 'the Open Channel', 'the Dock Unions', 'the Dock Unions', 'the Open Channel'):
            lose(p)
        self.assertEqual(len(lines(st, 'did not keep it')), 2)              # the first with each power
        self.assertEqual(st['WeekLost'], ['the Dock Unions', 'the Dock Unions', 'the Open Channel'])
        out = []
        while st['Night'] < 8:
            game.new_night(st, out)
        self.assertEqual(lines(st, 'A bad week'), ["Night 7. A bad week: three jobs lost, two of them the Dock Unions'."])
        self.assertEqual(st['WeekLost'], [])
        while st['Night'] < 15:                                # a week with none lost writes nothing
            game.new_night(st, out)
        self.assertEqual(len(lines(st, 'A bad week')), 1)
        self.assertEqual(st['Blown'], 5)

    def test_a_fight_is_a_line_each_way(self):
        for want, word in (('won', 'they backed off'), ('off', 'Walked away from a fight')):
            st = game.new(person(3, ))
            game.here(st)['Danger'] = 2
            fight.start(st, 'the Dock Unions', 2, 'Boxed in.')
            for _ in range(30):
                if not st.get('Fight'):
                    break
                st['Own'].append(20)
                o = [c for _, c in game.options(st)]
                game.command(st, next(c for c in o if c.startswith('fight:off')) if want == 'off' else next(c for c in o if not c.startswith('fight:off')))
            self.assertEqual(len(lines(st, word)), 1, st['Life'])

    def test_the_cell_and_a_power_that_starts_to_watch(self):
        st = game.new(person(3))
        out = []
        game.add_heat(st, 'the Dock Unions', 5)
        game.add_heat(st, 'the Dock Unions', 1)
        self.assertEqual(lines(st, 'began to watch'), ['Night 1. The Dock Unions began to watch.'])
        game.add_heat(st, 'the Dock Unions', 3)
        self.assertEqual(len(lines(st, 'began to hunt')), 1)
        game.cell(st, 'the Dock Unions', out)
        self.assertEqual(len(lines(st, 'Spent a night in a cell.')), 1)

    def test_no_line_for_a_routine_check_or_creds(self):
        st = game.new(person(3))
        self.job(st, 20)
        self.assertFalse([l for l in st['Life'] if 'creds' in l or 'clean' in l or 'missed' in l])

    def test_an_enforcer_not_a_enforcer(self):
        c = career.new(3)
        for v in ANSWERS[:-1] + ['enforcer']:
            career.answer(c, v)
        st = game.new(c)
        self.assertIn('working as an enforcer.', st['Life'][0])
        self.assertIn('working as an enforcer.', game.life_page(st)[0][0])
        self.assertIn('working as an enforcer.', career.last_line(c))
        self.assertIn('working as a runner.', career.last_line(person()))

    def test_the_page(self):
        st = game.new(person(3))
        head, body = game.life_page(st)
        self.assertTrue(head[0].startswith('Vex. Raised on the street, working as a runner.'))
        self.assertEqual(body, st['Life'])
        del st['Life']                                       # a game begun before this build
        self.assertEqual(game.life_page(st)[1], ['Nothing yet. The city has not noticed you.'])
        game.life(st, 'x')
        self.assertEqual(st['Life'], ['Night 1. x'])


class TheWindow(unittest.TestCase):
    def setUp(self):
        import pygame
        import play
        self.pygame, self.play = pygame, play
        pygame.init()
        self.v = play.View(pygame.display.set_mode((play.W, play.H)), seed=7)

    def key(self, k, u=''):
        self.v.key(self.pygame.event.Event(self.pygame.KEYDOWN, key=k, unicode=u))

    def test_every_setup_screen_draws_with_the_road_and_the_sheet(self):
        K, v = self.pygame, self.v
        v.draw()
        for step in ('style', 'dice', 'name'):
            self.key(K.K_RETURN); v.draw()
        for ch in 'Vex':
            self.key(K.K_v, ch)
        for _ in range(4):
            self.key(K.K_RETURN); v.draw()
        self.assertEqual(v.c['Step'], 'look')
        v.draw()
        for _ in range(len(v.look_rows()) - 1):
            self.key(K.K_DOWN)
        self.key(K.K_RETURN)
        self.assertIsNotNone(v.st)
        v.draw()

    def test_L_opens_the_life_and_L_or_Esc_closes_it_and_clicks_wait(self):
        K, v = self.pygame, self.v
        for a in ANSWERS:
            career.answer(v.c, a)
        from altered import looks
        v.c['Look'] = looks.default_look(v.c)
        v.begin()
        self.key(K.K_l, 'l')
        self.assertTrue(v.life_open)
        v.draw()
        before = (v.st['Screen'], v.st['Watch'])
        for r, _ in list(v.hot):
            v.click(r.center)
        self.assertEqual((v.st['Screen'], v.st['Watch']), before)       # nothing under the page is clicked
        self.key(K.K_ESCAPE)
        self.assertFalse(v.life_open)
        self.key(K.K_l, 'l'); self.key(K.K_j, 'j')
        self.assertEqual((v.life_open, v.journal_open), (False, True))   # one page at a time


if __name__ == '__main__':
    unittest.main()
