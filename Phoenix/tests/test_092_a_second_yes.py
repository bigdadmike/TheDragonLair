"""0.9.2 (Dexter, playing Act 3 by hand, twice): a key pressed fast opened the one door that cannot be shut again."""
import os
import re
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for p in (ROOT, os.path.join(ROOT, 'view'), os.path.join(ROOT, 'tests')):
    if p not in sys.path:
        sys.path.insert(0, p)
os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
os.environ.setdefault('SDL_AUDIODRIVER', 'dummy')
from phoenix import act3, city, missions3  # noqa: E402
import test_090_act3 as T  # noqa: E402

try:
    import pygame
    import city as cityview
except ImportError:
    pygame = None


class Key(object):
    type = pygame.KEYDOWN if pygame else 0

    def __init__(self, ch):
        self.unicode = ch
        self.key = {' ': pygame.K_SPACE, '\r': pygame.K_RETURN}.get(ch, ord(ch))


def at_the_door(seed=5):
    c = T.there(seed)
    T.north(c)
    T.days_in_havnholm(c)
    T.do(c, 'act3 A3-6')
    for _ in range(200):
        if c['act3']['ask'] == 'greta':
            return c
        city.act(c, T.cmds(c)[0])
    raise AssertionError('never at the door')


def the_end(seed):
    c = T.there(seed)
    T.north(c)
    T.days_in_havnholm(c)
    return T.to_the_end(c)


class TheDoor(unittest.TestCase):
    def test_key_one_pressed_for_ever_never_opens_it(self):
        c = at_the_door()
        for _ in range(30):
            city.act(c, T.cmds(c)[0])
            self.assertFalse(c['over'])
            self.assertEqual(c['act3']['ask'], 'greta')

    def test_the_second_yes_does(self):
        c = at_the_door()
        city.act(c, 'act3 door OPEN')
        self.assertEqual(T.cmds(c), ['act3 door WAIT', 'act3 door SURE'])
        city.act(c, 'act3 door SURE')
        self.assertNotEqual(c['act3']['ask'], 'greta')
        self.assertFalse(act3.has(c, 'hand-on-the-door'))

    def test_not_yet_can_still_be_asked_after_the_hand_is_taken_away(self):
        c = at_the_door()
        city.act(c, 'act3 door OPEN')
        city.act(c, 'act3 door WAIT')
        self.assertIn('act3 door NOT-YET', T.cmds(c))


class TheFirstDraft(unittest.TestCase):
    def ready(self, seed):
        c = T.there(seed, 'Resistance')
        T.north(c)
        for x in ('act3 A3-1', 'act3 say done', 'act3 A3-2', 'act3 A3-3'):
            T.do(c, x)
        return c

    def lines(self, seed):
        c = self.ready(seed)
        out = T.do(c, 'mission RES-5')
        tries = [x for x in out if x.startswith('[ROLL]') and ('the first try' in x or 'the second' in x or 'the third' in x)]
        climbed = any('SUCCESS' in x for x in tries)
        said = next(x for x in out if 'got through to her' in x)
        return climbed, said, c['act3']['anya'], 'Paid: 450 credits.' in out

    def test_a_full_that_is_short_of_one_needs_the_climb(self):
        seen = set()
        for seed in range(1, 60):
            climbed, said, band, got = self.lines(seed)
            self.assertEqual('a Full' in said, band == 'full', said)
            self.assertEqual(got, band == 'full')
            if 'the climb was made: a Full' in said:
                self.assertTrue(climbed)
            if 'would have carried' in said:
                self.assertFalse(climbed)
            seen.add(said.split('of you')[-1])
        self.assertTrue(any('would have carried' in x for x in seen), seen)

    def test_the_button_tells_the_same_odds(self):
        c, n = self.ready(3), 0
        for x in missions3.options(c):
            if x['cmd'] and 'RES-5' in x['cmd']:
                self.assertAlmostEqual(sum(x['odds'].values()), 100, delta=2)
                self.assertEqual(x['pct'], x['odds']['Full'])
                n += 1
        self.assertEqual(n, 2)


class TheSlate(unittest.TestCase):
    def test_gridcorp_gives_no_job_in_havnholm(self):
        c = T.there(5)
        T.north(c)
        who = set()
        for d in range(c['day'], c['day'] + 120):
            for j in city.board(c, d):
                self.assertNotEqual(j['who'], j['hit'])
                who.add(j['who'])
        self.assertNotIn('GridCorp', who)
        self.assertTrue({'Resistance', 'Syndicate', 'Zion', 'Riftguard'} <= who, who)


    def test_no_job_is_wanted_two_days_running(self):
        for north in (False, True):
            for seed in range(1, 9):
                c = T.there(seed)
                if north:
                    T.north(c)
                before = []
                for d in range(20, 80):
                    now = [j['_t'] for j in city.board(c, d) if j['kind'] == 'street']
                    self.assertEqual(len(now), len(set(now)))
                    if north:                                     # ten lines there; six in the two southern cities
                        self.assertFalse(set(now) & set(before), (d, now))
                    before = now


@unittest.skipUnless(pygame, 'pygame is not here')
class Keys(unittest.TestCase):
    def setUp(self):
        pygame.init()
        self.v = cityview.View(pygame.display.set_mode((cityview.W, cityview.H)), c=T.there(5))

    def test_a_number_turns_no_page(self):
        v = self.v
        v.pages, v.page_at = [{}, {}], 0
        for ch in '1207':
            v.key(Key(ch))
            self.assertEqual((len(v.pages), v.page_at), (2, 0))
        self.assertIn('Space', v.note[0])
        v.key(Key(' '))
        self.assertEqual(v.page_at, 1)


class TheLastGuard(unittest.TestCase):
    def test_it_asks_after_every_round(self):
        many = 0
        for seed in range(1, 12):
            c = T.there(seed)
            T.north(c)
            T.days_in_havnholm(c)
            T.do(c, 'act3 A3-6')
            asked = 0
            for _ in range(200):
                if c['act3']['ask'] in ('greta', 'again') or c['over']:
                    break
                if c.get('great'):
                    before = c['great']['rnd']
                    asked += 1
                    out = city.act(c, next(x for x in T.cmds(c) if x.startswith('act2 stand')))
                    self.assertEqual(len([x for x in out if x.startswith('Round ')]), 1)
                    if c.get('great'):
                        self.assertEqual(c['great']['rnd'], before + 1)
                        self.assertTrue(out[-1].startswith('You: '), out)
                    else:
                        self.assertTrue([x for x in out if x.startswith('THE FIGHT: ')])
                else:
                    city.act(c, T.cmds(c)[0])
            many = max(many, asked)
        self.assertGreater(many, 1)


class ComingHome(unittest.TestCase):
    def test_the_circuit_has_one_wall_and_a_signed_treaty_is_remembered(self):
        c = T.there(5, 'Resistance')
        T.north(c)
        T.days_in_havnholm(c)
        self.assertEqual(c['at'], 'the-melted-circuit')
        self.assertIn('one wall', ' '.join(city.arrive(c)))
        self.assertNotIn('opposite walls', ' '.join(city.arrive(c)))
        first = act3.W('A3-4')['TreatyWind']['Choices'][0]['Id']
        for signed in (True, False):
            d = T.there(5, 'Resistance')
            T.north(d)
            T.days_in_havnholm(d)
            d['act3']['flags'] = [f for f in d['act3']['flags'] if not f.startswith('treaty ')] + (['treaty %s' % first] if signed else [])
            self.assertEqual(act3.squad(d)[0], 'Zion')
            self.assertEqual(act3.S('A3-6', 'signed') in city.act(d, 'act3 A3-6 go'), signed)


@unittest.skipUnless(pygame, 'pygame is not here')
class APocket(unittest.TestCase):
    def test_one_thing_goes_to_the_next_crew_and_only_to_them(self):
        import tempfile
        import door
        from phoenix import saves
        pygame.init()
        shelf = saves.Shelf(tempfile.mkdtemp())
        v = cityview.View(pygame.display.set_mode((cityview.W, cityview.H)), c=the_end(5))
        v.keep, v.pages = door.Keeper(shelf), []
        v.c['things'] = [{'name': 'x', 'quest': 'q44'}, {'name': 'Her old name', 'quest': 'hv6'}, {'name': 'y', 'quest': 'hv5'}, {'name': 'z', 'quest': 'q46', 'used': True}]
        v.draw()
        v.key(Key(' '))
        self.assertIsNone(v.keep.leave)
        v.draw()
        self.assertEqual([x for x, _ in v.ask.options], ['A betting slip, made out to the bearer.', 'A brass thimble, worn through at the tip.', act3.S('Pocket', 'nothing')])
        v.keep.answer(v, 'pocket:1')
        self.assertEqual(v.keep.leave, 'front')
        c, again = city.new_city(seed=3), city.new_city(seed=4)
        door.left_by_the_last(shelf, c)
        door.left_by_the_last(shelf, again)
        self.assertIn('One of you finds something in a coat pocket: a brass thimble, worn through at the tip. None of you put it there.', c['log'])
        self.assertNotIn('found', again)
        c = city.from_plain(city.to_plain(c))
        c['day'] = 5
        who = [x for x in T.cmds(c) if x.startswith('talk ')][0]
        out = city.act(c, who)
        self.assertTrue(any('I knew somebody who had one of those' in x for x in out), out)
        self.assertFalse(any('I knew somebody' in x for x in city.act(c, who)))

    def test_nothing_is_an_answer_too(self):
        import tempfile
        import door
        from phoenix import saves
        shelf = saves.Shelf(tempfile.mkdtemp())
        saves.put_in_pocket(shelf.folder, None)
        c = city.new_city(seed=3)
        door.left_by_the_last(shelf, c)
        self.assertNotIn('found', c)


class TheFilm(unittest.TestCase):
    def test_no_direction_for_a_camera_is_read_by_a_player(self):
        from phoenix import game
        bad = re.compile(r'\b(EXT|INT)\.|CLOSE|SMASH|\bCUT\b|camera|\bWide\b|\(static\)|^Hold|FIXER|GUARD:|OPERATIVE|slow pan|four frames')
        for cid, c in game.data('cutscenes')['Cuts'].items():
            for f in c['Frames']:
                self.assertFalse(bad.search(f.get('Say') or f['Text']), (cid, f.get('Say') or f['Text']))

    def test_every_picture_of_the_films_is_there_and_none_of_them_is_marked(self):
        from phoenix import game
        art = os.path.join(ROOT, 'art')
        for c in game.data('cutscenes')['Cuts'].values():
            for f in c['Frames']:
                self.assertTrue(any(os.path.exists(os.path.join(art, 'look_%s%s' % (f['Look'], x))) for x in ('.png', '.jpg')), f['Look'])
        self.assertEqual([x for x in os.listdir(os.path.join(art, 'panels')) if x != 'panels.json'], [])


class WhatALevelGives(unittest.TestCase):
    def test_a_line_for_each_of_them(self):
        c = T.there(5)
        out = __import__('phoenix.act2', fromlist=['x']).level_up(c, 10)
        self.assertEqual(out[0], 'LEVEL 10.')
        self.assertEqual([x.split(':')[0] for x in out[1:]], [h['name'] for h in c['crew']])
        self.assertTrue(all('hit points (+' in x for x in out[1:]), out)


@unittest.skipUnless(pygame, 'pygame is not here')
class ShortPages(unittest.TestCase):
    def test_no_page_for_one_short_line(self):
        pygame.init()
        v = cityview.View(pygame.display.set_mode((cityview.W, cityview.H)), c=T.there(5))
        room = max(4, (cityview.H - cityview.PAGE_PIC - 70) // (v.font.get_height() + 3))
        for n in range(room - 1, room + 8):
            p = v.paginate([('camp', ['A line.'] * n)])
            self.assertEqual(sum(len(x[1]) for x in p), n)
            self.assertTrue(all(len(x[1]) <= room for x in p))
            self.assertTrue(len(p) == 1 or len(p[-1][1]) > 2, [len(x[1]) for x in p])


@unittest.skipIf(pygame is None, 'no pygame')
class ThePictureTakesTheRoom(unittest.TestCase):
    def test_a_scene_that_waits_shows_more_of_its_picture_and_loses_no_words(self):
        seen = set()
        for seed in (5, 6, 7):
            c = T.there(seed)
            T.north(c)
            T.days_in_havnholm(c)
            v = cityview.View(pygame.display.set_mode((cityview.W, cityview.H)), c=c)
            said = T.do(c, 'act3 A3-6')
            for _ in range(60):
                if c['over'] or not v.waiting():
                    break
                v.said, v.pages = [x for x in said if x][-7:], []
                v.draw_city()
                top = v.plate_height()
                seen.add(top)
                if top > 150:
                    self.assertFalse(v.cut_off, said)
                    v.map_on = True
                    self.assertEqual(v.plate_height(), 150)
                    v.map_on = False
                said = city.act(c, T.cmds(c)[0])
        self.assertIn(330, seen)


if __name__ == '__main__':
    unittest.main()
