"""GEM-532: Go on, a game that keeps itself, and saves that cannot be lost by one key. Both windows, driven by their own loops."""
import json
import os
import random
import shutil
import sys
import tempfile
import unittest

os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
os.environ.setdefault('SDL_AUDIODRIVER', 'dummy')
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
sys.path.insert(0, os.path.join(HERE, '..', 'view'))
try:
    import pygame
    import city as cityview  # noqa: E402  view/city.py
    import door
    import play
except ImportError:
    pygame = None
from phoenix import city, dice, game, saves, savekit  # noqa: E402

ESC, F5, F9, ENTER, SPACE = (27, 1073741886, 1073741890, 13, 32)


def play_on(st, n=400, seed=1, stop=lambda st: False):
    r = random.Random(seed)
    for _ in range(n):
        if stop(st) or st['Screen'] in ('end', 'tocity'):
            break
        game.act(st, 'typed:%d' % r.randint(1, 20) if st['Screen'] == 'roll' else r.choice(game.options(st))[1])
    return st


def live(c, days, seed=1):
    r = random.Random(seed)
    while c['day'] < days and not c['over']:
        cmds = [o['cmd'] for o in city.options(c) if o['cmd'] and not o['cmd'].startswith('job drop')]
        city.act(c, r.choice(cmds))
    return c


def text(x):
    return json.dumps(x, sort_keys=True)


def plain(c):
    """needs['shards'] is an empty old list that a load drops (RIFT-25)."""
    p = json.loads(json.dumps(city.to_plain(c)))
    p['needs'].pop('shards', None)
    return json.dumps(p)


@unittest.skipIf(pygame is None, 'pygame is not installed')
class Case(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.dir, True)
        pygame.init()
        self.t = [1000.0]

    def shelf(self):
        s = saves.Shelf(self.dir)
        s.kit.clock = self.tick
        return s

    def tick(self):
        self.t[0] += 60
        return self.t[0]

    def run_icon(self, first, script, **kw):
        """The icon, double-clicked. script(app) is called once a frame and gives the events of that frame; it returns None to look only.
        Returns the App: what was on the screen."""
        app = App(script)
        old = (pygame.event.get, play.loop, cityview.loop, door.show, saves.Shelf, pygame.time.Clock)

        def spy(real, kind):
            def f(screen, v, keep):
                app.v = v
                app.trail.append(kind)
                return real(screen, v, keep)
            return f

        def show(screen, page):
            app.page = page
            app.trail.append(page.title)
            try:
                return old[3](screen, page)
            finally:
                app.page = None
        make = saves.Shelf

        def shelf(folder):
            s = make(folder)
            s.kit.clock = self.tick
            return s
        pygame.event.get = app.events
        play.loop, cityview.loop, door.show, saves.Shelf = spy(old[1], 'prelude'), spy(old[2], 'city'), show, shelf
        pygame.time.Clock = Clock
        try:
            door.run(first, folder=self.dir, **kw)
        finally:
            pygame.event.get, play.loop, cityview.loop, door.show, saves.Shelf, pygame.time.Clock = old
            pygame.init()
        return app


class Clock(object):
    def tick(self, *_):
        return 33

    def get_time(self):
        return 33


class App(object):
    def __init__(self, script):
        self.script, self.v, self.page, self.trail, self.frames = script(self), None, None, [], 0

    def events(self, *_):
        self.frames += 1
        assert self.frames < 5000, 'the window never closed: %s' % self.trail
        try:
            got = next(self.script)
        except StopIteration:
            return [pygame.event.Event(pygame.QUIT)]
        return [press(got)] if isinstance(got, (int, str)) else [got] if got is not None else []


def press(k):
    if isinstance(k, str):
        return pygame.event.Event(pygame.KEYDOWN, key=ord(k), unicode=k, mod=0)
    return pygame.event.Event(pygame.KEYDOWN, key=k, unicode='', mod=0)


def to_part_one(app):
    """From the first cut to Part 1 with the crew chosen, by keys alone."""
    while app.v is None:
        yield None
    while app.v.st['Screen'] != 'part':
        yield pygame.K_RETURN if app.v.st['Screen'] != 'cut' else '2'     # 0.10.0: Space goes on and never chooses


class TheShelf(Case):
    def test_a_prelude_and_a_city_come_back_the_same_and_play_on_the_same(self):
        s = self.shelf()
        for seed in range(12):
            st = play_on(game.new_game(seed), 20 + seed * 21, seed)
            s.keep('prelude', saves.prelude_state(st, ['one', 'two']), saves.prelude_place(st))
            game.dice.seed(99)
            back, state, why = s.open('auto-prelude', 'prelude')
            self.assertEqual(text(back), text(st))
            self.assertEqual((state['Log'], why), (['one', 'two'], ''))
            dice.set_state(state['Dice'])
            a = text(play_on(json.loads(json.dumps(st)), 60, seed))
            dice.set_state(state['Dice'])
            self.assertEqual(text(play_on(back, 60, seed)), a)
        for seed in range(8):
            c = live(city.new_city(seed=seed, credits=200), 5 + seed, seed)
            s.keep('city', saves.city_state(c, c['log'][-5:]), saves.city_place(c))
            back, _, _ = s.open('auto-city', 'city')
            self.assertEqual(plain(back), plain(c))
            self.assertEqual(plain(live(back, c['day'] + 4, seed)), plain(live(c, c['day'] + 4, seed)))

    def test_a_cut_off_file_opens_the_one_before_it_or_is_refused_in_words(self):
        s = self.shelf()
        c = city.new_city(seed=3)
        s.keep('city', saves.city_state(c, []), 'first')
        live(c, 6)
        s.keep('city', saves.city_state(c, []), 'second')
        path = s.kit.path('auto-city')
        whole = open(path, encoding='utf-8').read()
        for cut in (0, 1, len(whole) // 2, len(whole) - 2):
            with open(path, 'w', encoding='utf-8') as h:
                h.write(whole[:cut])
            back, _, why = s.open('auto-city', 'city')
            self.assertEqual(back['day'], 4)
            self.assertIn('the one before it', why)
        os.remove(path + '.bak')
        with self.assertRaises(saves.SaveRefused) as no:
            s.open('auto-city', 'city')
        self.assertIn('That save could not be read', str(no.exception))
        self.assertTrue(os.path.exists(path))                        # nothing is deleted
        good, bad = s.look()
        self.assertEqual((good, len(bad)), ([], 1))

    def test_an_older_city_is_filled_in_and_lives_on(self):
        """flux_day and last_loss were what closed the window, days later."""
        c = live(city.new_city(seed=5, credits=200), 7)
        obj = json.loads(json.dumps(city.to_plain(c)))
        for k in ('flux_day', 'last_loss', 'clock_hold', 'missions', 'lines', 'mission_flags', 'mission_wait', 'mission_pending', 'needs', 'things', 'owed', 'difficulty', '_dice'):
            old = {x: y for x, y in obj.items() if x != k}
            with open(os.path.join(self.dir, 'city.json'), 'w', encoding='utf-8') as h:
                json.dump(old, h)
            s = self.shelf()
            self.assertEqual(s.take_in_old(), [], k)
            back, _, _ = s.open('city', 'city')
            self.assertEqual((back['day'], back['credits'], back['at']), (c['day'], c['credits'], c['at']))
            self.assertGreaterEqual(live(back, 20, 2)['day'], 16)
        del obj['flux_day']
        with open(os.path.join(self.dir, 'raw.json'), 'w', encoding='utf-8') as h:
            json.dump(obj, h)
        self.assertGreaterEqual(live(city.load_city(os.path.join(self.dir, 'raw.json')), 18)['day'], 16)

    def test_the_old_files_become_the_f5_saves(self):
        st = play_on(game.new_game(4), 60, 4)
        c = live(city.new_city(seed=5, credits=200), 9)
        for k in ('Memories', 'Journal'):
            st.pop(k)                                                # an even older one
        game.save(st, os.path.join(self.dir, 'quick.json'))
        city.save_city(c, os.path.join(self.dir, 'city.json'))
        s = self.shelf()
        self.assertEqual(s.take_in_old(), [])
        good, bad = s.look()
        self.assertEqual((sorted(k.slot for k in good), bad), (['city', 'prelude'], []))
        self.assertEqual(plain(s.open('city', 'city')[0]), plain(c))
        self.assertEqual(s.open('prelude', 'prelude')[0]['Memories'], ['cs0'])
        self.assertTrue(os.path.exists(os.path.join(self.dir, 'city.json.pre-savekit')))
        self.assertEqual(s.take_in_old(), [])                        # once

    def test_what_is_not_a_save_is_left_where_it_is(self):
        for name, words in (('quick.json', '{"Screen": "part", "Part": 99, "Crew": []}'), ('city.json', '{"day": 5'), ('quick.json', '[]'), ('city.json', '{"day": 5}')):
            path = os.path.join(self.dir, name)
            with open(path, 'w', encoding='utf-8') as h:
                h.write(words)
            bad = self.shelf().take_in_old()
            self.assertEqual(len(bad), 1, words)
            self.assertIn('could not be read', bad[0])
            self.assertEqual(open(path, encoding='utf-8').read(), words)
            os.remove(path)

    def test_a_refused_save_leaves_the_running_game_and_its_dice(self):
        s = self.shelf()
        st = play_on(game.new_game(4), 60, 4)
        v = play.View(pygame.display.set_mode((play.W, play.H)), st)
        v.keep = door.Keeper(s)
        v.keep.f5(v)
        with open(s.kit.path('prelude'), 'w') as h:
            h.write('{')
        was = json.dumps(v.st), dice.state()
        v.keep.f9(v)
        self.assertEqual((json.dumps(v.st), dice.state()), was)
        self.assertIn('That save could not be read', v.note[0])
        self.assertIsNone(v.ask)

    def test_the_kit_is_the_studios_own(self):
        kit = savekit.SaveKit(self.dir, 'x', '1')
        self.assertFalse(kit.new_slot('Automaton').startswith('auto'))


class TheIcons(Case):
    def test_the_first_time_there_is_no_question(self):
        def script(app):
            yield None
            yield None
            self.assertEqual(app.trail, ['prelude'])
            self.assertEqual(app.v.st['Screen'], 'cut')
        self.run_icon('prelude', script)
        self.assertEqual(self.shelf().look(), ([], []))              # nothing is kept before the crew is

    def test_a_new_city_asks_how_tonight_should_feel_and_is_never_the_same_one(self):
        seeds = set()
        for key, style in (('1', 'story'), ('2', 'thick'), ('3', 'master')):
            def script(app, key=key):
                yield None
                self.assertEqual(app.trail, ['ELYSIUM DRIFT'])
                yield key
                yield None
                self.assertEqual(app.page.lines[0][0], 'Who rolls the dice?')      # GEM-703
                yield '2'
                yield None
            app = self.run_icon('city', script)
            c = self.shelf().open('auto-city', 'city')[0]
            self.assertEqual((c['difficulty'], c['style'], c['credits'], c['day']), (style, style, city.COLD_CREDITS, 4))
            seeds.add(c['seed'])
            shutil.rmtree(self.dir)
            os.makedirs(self.dir)
        self.assertEqual(len(seeds), 3)

    def test_go_on_opens_at_the_same_place_from_either_icon(self):
        kept = {}

        def first(app):
            yield from to_part_one(app)
            yield '1'
            yield '2'
            yield None
            kept['st'] = text(app.v.st)
        self.run_icon('prelude', first)
        for icon in ('prelude', 'city'):
            def again(app):
                yield None
                self.assertEqual(app.trail, ['CHILDREN OF THE RIFT'])
                self.assertTrue(app.page.options[0][0].startswith('Go on with the Prelude: Part 1'))
                yield ENTER
                yield None
                self.assertEqual(text(app.v.st), kept['st'])
                self.assertIn(app.v.st['Screen'], ('assign', 'roll'))
            self.run_icon(icon, again)

    def test_esc_in_a_fight_asks_and_the_fight_is_kept(self):
        s = self.shelf()
        st = play_on(game.new_game(2), 900, 2, stop=lambda st: st['Screen'] == 'fight')
        self.assertEqual(st['Screen'], 'fight')
        s.keep('prelude', saves.prelude_state(st, []), 'x')

        def script(app):
            yield ENTER
            yield None
            was = text(app.v.st)
            yield ESC
            yield None
            self.assertEqual(app.v.ask.title, 'LEAVE THE GAME?')
            yield ESC                                                # Esc again: no, stay
            yield None
            self.assertIsNone(app.v.ask)
            self.assertEqual(text(app.v.st), was)
            yield '1'
            yield None
            self.assertNotEqual(text(app.v.st), was)
            self.now = text(app.v.st)
            yield ESC
            yield '2'                                                # Leave
            self.fail('it did not leave')
        self.run_icon('prelude', script)
        self.assertEqual(text(self.shelf().open('auto-prelude', 'prelude')[0]), self.now)

    def test_no_single_key_ends_a_game(self):
        s = self.shelf()
        s.keep('city', saves.city_state(city.new_city(seed=3), []), 'x')

        def script(app):
            yield ENTER
            yield None
            for k in [ESC, ESC, F5, F9, ESC] + list(range(97, 123)) + [pygame.K_TAB, pygame.K_PAGEUP, pygame.K_PAGEDOWN]:
                yield chr(k) if isinstance(k, int) and 97 <= k < 123 else k
                yield None
                self.assertIsNone(app.v.keep.leave)
                if app.v.ask:
                    yield ESC
        self.run_icon('city', script)

    def test_every_dawn_is_kept_and_f9_asks_first(self):
        s = self.shelf()
        s.keep('city', saves.city_state(city.new_city(seed=3, credits=200), []), 'x')

        def script(app):
            yield ENTER
            yield F5
            yield '0'                                                # find a bed
            yield None
            self.assertEqual(app.v.c['day'], 5)
            self.assertEqual(self.shelf().open('auto-city', 'city')[0]['day'], 5)
            self.assertEqual(self.shelf().open('city', 'city')[0]['day'], 4)
            yield F9
            yield None
            self.assertIn('day 4', app.v.ask.lines[0][0])
            yield '1'                                                # stay: the safe answer comes first (GEM-703)
            yield None
            self.assertEqual(app.v.c['day'], 5)
            yield F9
            yield '2'
            yield None
            self.assertEqual(app.v.c['day'], 4)
        self.run_icon('city', script)

    def test_a_second_prelude_does_not_write_over_the_city(self):
        s = self.shelf()
        old = live(city.new_city(seed=3, credits=200), 9)
        s.keep('city', saves.city_state(old, []), saves.city_place(old))
        st = play_on(game.new_game(8), 2000, 8, stop=lambda st: st['Screen'] == 'end')
        s.keep('prelude', saves.prelude_state(st, []), saves.prelude_place(st))

        def script(app):
            yield None
            self.assertIn('day 9', app.page.options[0][0])           # 0.9.1: the city first
            self.assertIn('finished', app.page.options[1][0])
            yield '2'
            yield '1'                                                # on to Elysium Drift
            yield None
            self.assertEqual(app.v.ask.title, 'A CITY IS KEPT ALREADY')
            self.assertIn('day 9', app.v.ask.lines[0][0])
            yield SPACE                                              # the first answer is the safe one
            yield None
            self.assertEqual((app.trail[-1], app.v.st['Screen']), ('prelude', 'end'))
            self.assertEqual(plain(self.shelf().open('auto-city', 'city')[0]), plain(old))
            yield '1'
            yield '2'                                                # yes
            yield None
            yield None
            self.assertEqual(app.trail[-1], 'city')
            self.assertTrue(app.v.c['carried'])
        self.run_icon('prelude', script)
        self.assertTrue(self.shelf().open('auto-city', 'city')[0]['carried'])
        gone = os.listdir(os.path.join(self.dir, '_Delete'))
        self.assertTrue(any(f.startswith('auto-city') for f in gone))    # put away, not destroyed

    def test_new_asks_and_the_old_one_stays_until_the_new_one_has_a_crew(self):
        s = self.shelf()
        st = play_on(game.new_game(8), 90, 8)
        s.keep('prelude', saves.prelude_state(st, []), saves.prelude_place(st))
        s.keep('prelude', saves.prelude_state(st, []), saves.prelude_place(st), own=True)

        def new(app):
            yield None
            at = next(i for i, (_, a) in enumerate(app.page.options) if a == 'new:prelude')
            yield str(at + 1)
            yield None
            self.assertEqual(app.trail[-1], 'START AGAIN?')
            yield ESC
            yield None
            self.assertEqual(app.trail[-1], 'CHILDREN OF THE RIFT')
            yield str(at + 1)
            yield '2'
            yield None
            self.assertEqual(app.v.st['Screen'], 'cut')
        self.run_icon('prelude', new)                                # closed at once: the old one is still there
        self.assertEqual(text(self.shelf().open('auto-prelude', 'prelude')[0]), text(st))

        def play_it(app):
            yield None
            at = next(i for i, (_, a) in enumerate(app.page.options) if a == 'new:prelude')
            yield str(at + 1)
            yield '2'
            yield from to_part_one(app)
        self.run_icon('prelude', play_it)
        good, _ = self.shelf().look()
        self.assertEqual([(k.slot, k.label) for k in good], [('auto-prelude', 'Part 1: The Underveil, 10 AM')])

    def test_the_dive_is_not_kept_and_says_so(self):
        c = next(c for c in (city.new_city(seed=n, credits=200) for n in range(60)) if any(j['kind'] == 'dive' for j in city.board(c)))
        c['job'] = dict(next(j for j in city.board(c) if j['kind'] == 'dive'), given_at=c['at'])
        s = self.shelf()
        s.keep('city', saves.city_state(c, []), 'x')

        def script(app):
            yield ENTER
            yield '1'
            yield None
            self.assertTrue(app.v.d)
            yield F5
            yield None
            self.assertIn('Come out of the dive first', app.v.note[0])
            yield ESC
            yield None
            self.assertIn('dive starts over', app.v.ask.lines[0][0])
            yield '2'
        self.run_icon('city', script)
        self.assertEqual(plain(self.shelf().open('auto-city', 'city')[0]), plain(c))

    def test_a_story_day_opens_at_its_page(self):
        c = city.new_city(seed=3, credits=200)
        while not any((o['cmd'] or '').startswith('need ') for o in city.options(c)):
            city.act(c, 'sleep')
        s = self.shelf()
        s.keep('city', saves.city_state(c, []), 'x')

        def script(app):
            yield ENTER
            yield None
            i = next(i for i, o in enumerate([o for o in app.v.options() if o['cmd'] not in cityview.FIXED]) if (o['cmd'] or '').startswith('need '))
            yield '123456789abcdefghijk'[i]
            yield SPACE
            yield None
            self.assertEqual(app.v.page_at, 1)
            self.pages = app.v.pages
        self.run_icon('city', script)

        def again(app):
            yield ENTER
            yield None
            self.assertEqual((app.v.page_at, app.v.pages), (1, self.pages))
            yield ESC                                                # closes the day, not the game
            yield None
            self.assertEqual((app.v.pages, app.v.ask), ([], None))
        self.run_icon('city', again)

    def test_a_full_disk_is_said_and_leaving_asks(self):
        s = self.shelf()
        s.keep('city', saves.city_state(city.new_city(seed=3, credits=200), []), 'x')

        def script(app):
            yield ENTER
            yield None

            def full(*a, **k):
                raise saves.SaveRefused('The game could not be saved (No space left on device). Your last save is untouched.')
            app.v.keep.shelf.kit.save = full
            yield '0'
            yield None
            self.assertIn('could not be saved', app.v.note[0])
            self.assertEqual(app.v.c['day'], 5)
            yield pygame.event.Event(pygame.QUIT)
            yield None
            self.assertEqual(app.v.ask.title, 'IT COULD NOT BE SAVED')
            yield '2'
        self.run_icon('city', script)


class TheBrowser(unittest.TestCase):
    @unittest.skipIf(pygame is None, 'pygame is not installed')
    def test_the_page_has_no_keeper_and_esc_is_as_it_was(self):
        pygame.init()
        v = play.View(pygame.display.set_mode((play.W, play.H)), game.new_game(1))
        self.assertIsNone(v.keep)
        self.assertFalse(play.handle(v, press(ESC)))
        self.assertTrue(play.handle(v, press(SPACE)))
        page = json.loads(json.dumps(saves.prelude_state(v.st, ['x'])))    # what the page's Load file reads
        self.assertEqual((page['St']['Screen'], page['Log']), (v.st['Screen'], ['x']))
        for n in ('BROWSER_MODE', 'CHOICE_BOTTOM', 'SAVE'):
            self.assertTrue(hasattr(play, n))


if __name__ == '__main__':
    unittest.main()
