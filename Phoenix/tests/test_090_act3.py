"""0.9.0: Act 3. Havnholm, the sea road, the squad, the stair and eight endings; an ending can be lost, and The Four is always left."""
import copy
import json
import os
import random
import re
import sys
import tempfile
import unittest

os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
os.environ.setdefault('SDL_AUDIODRIVER', 'dummy')
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..')
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, 'view'))
try:
    import pygame
    import city as cityview
    import door
    import ending
except ImportError:
    pygame = None
from phoenix import act2, act3, city, missions3, needs, nights, saves  # noqa: E402

LINE = {'RES': 'Resistance', 'ZION': 'Zion', 'GUARD': 'Riftguard', 'SYN': 'Syndicate'}
BOTH = {'RES': ('ALL', 'KIND'), 'ZION': ('OBEY', 'CHOOSE'), 'GUARD': ('HOLD', 'COME'), 'SYN': ('OPEN', 'BURN')}


def there(seed=5, line=None, way='PAID', style='thick'):
    """A crew the morning after Act 2, sworn to line with its four missions behind it."""
    c = city.new_city(seed=seed, credits=900, difficulty=style, day=16)
    needs.end_act(c)
    if line:
        c['lines'], c['missions'][line], c['standing'][line] = [line], 2, 6
    city.act(c, 'act2 door')
    city.act(c, 'act2 leave')
    if line:
        c['missions'][line], c['standing'][line] = 4, 8
    c['act2']['done'] = 5
    act2.level_up(c, 9)
    act2._over(c, {'PAID': 'BARGAINED', 'OWED': 'BARGAINED'}.get(way, way), [])
    while city.changed(c):                                             # 0.10.0: level 8, and what the game would choose
        city.act(c, 'gift take')
    return c


def cmds(c):
    return [o['cmd'] for o in city.options(c) if o['cmd']]


def do(c, start):
    """The first choice that starts so. Whatever the breach has just given them, they take the first of (0.9.6)."""
    while city.changed(c):
        city.act(c, cmds(c)[0])
    k = next((x for x in cmds(c) if x.startswith(start)), None)
    assert k, (start, cmds(c))
    out = city.act(c, k)
    if (c.get('great') or {}).get('where') == 'rivals':                 # 0.10.4: they stop once, and ask
        out = out + city.act(c, 'act2 stand press')
    return out


def north(c):
    do(c, 'act3 door')
    return do(c, 'act3 leave')


def quiet(c):
    while nights.now(c):
        city.act(c, nights.bot_pick(c))


def days_in_havnholm(c, line=None):
    do(c, 'act3 A3-1')
    do(c, 'act3 say done')
    do(c, 'act3 A3-2')
    do(c, 'act3 A3-3')
    if line:
        do(c, 'mission %s-5' % line)
        while c.get('mission_ask'):
            do(c, 'mission')
    do(c, 'act3 A3-4')
    do(c, 'act3 turn')
    do(c, 'act3 A3-5')
    quiet(c)


def to_the_end(c, choice=None):
    do(c, 'act3 A3-6')
    n = 0
    while not c['over']:
        n += 1
        assert n < 400, cmds(c)
        o = cmds(c)
        k = next((x for x in o if choice and x == 'act3 choose %s' % choice), None) or next((x for x in ('act3 door SURE', 'act3 door OPEN') if x in o), o[0])
        city.act(c, k)
    return c


def life(line, choice, seed=5, way='PAID', style='thick'):
    c = there(seed, LINE.get(line), way, style)
    north(c)
    days_in_havnholm(c, line)
    if line and 'mission %s-6 go' % line in cmds(c):
        do(c, 'mission %s-6' % line)
        quiet(c)
    return to_the_end(c, choice)


def again(c):
    return saves.built('city', json.loads(json.dumps(saves.city_state(c, c['log'][-3:]))))


class EightEndings(unittest.TestCase):
    def test_every_ending_can_be_reached(self):
        got = set()
        for line, two in BOTH.items():
            choices = [x['Id'] for x in missions3.W(line + '-6')['Choice']] if 'Choice' in missions3.W(line + '-6') else two
            for ch in choices:
                for seed in (5, 6, 7, 8):                                      # the seal and mission five can go wrong: another crew, then
                    c = life(line, ch, seed)
                    got.add(c['act3']['over'])
                    if c['act3']['over'].startswith(line):
                        break
        got.add(life(None, None)['act3']['over'])
        self.assertEqual(got, set(act3.ENDINGS))

    def test_a_crew_sworn_to_nobody_comes_to_the_four(self):
        for seed in range(4):
            self.assertEqual(life(None, None, seed)['act3']['over'], 'FOUR')

    def test_a_line_left_unfinished_ends_as_the_four_and_never_in_nothing(self):
        for line in BOTH:
            c = there(5, LINE[line])
            north(c)
            days_in_havnholm(c)                                               # mission five was left on the table
            self.assertNotIn('mission %s-6 go' % line, cmds(c))
            to_the_end(c)
            self.assertEqual(c['act3']['over'], 'FOUR', line)

    def test_lives_at_random_all_end(self):
        ends = set()
        for seed in range(18):
            r = random.Random(seed)
            c = there(seed, r.choice([None] + list(LINE.values())), r.choice(['PAID', 'OWED', 'GIVEN', 'STOLEN']), r.choice(['story', 'thick', 'master']))
            n = 0
            while not c['over']:
                n += 1
                self.assertLess(n, 3000)
                o = [x for x in city.options(c) if x['cmd']]
                self.assertTrue(o)
                for x in o:
                    self.assertFalse(re.search(r'\{|FLAG|None|STANDIN|\(R\d', x['label']), x['label'])
                    if c['difficulty'] == 'master':
                        self.assertNotRegex(x['label'], r'\bDC \d')
                pri = [x for x in o if x['cmd'].split()[0] in ('act3', 'mission')]
                k = r.choice(pri if pri and r.random() < .35 else o)['cmd']
                out = city.act(c, k, result=r.choice(['Full', 'Half', 'Fewer'])) if k.startswith('job dive') else city.act(c, k)
                self.assertNotEqual(out, ['You cannot do that here.'], k)
                for x in out:
                    self.assertFalse(re.search(r'\{|FLAG|None\b(?! [a-z])|STANDIN|\(R\d|in Part 2|how Part 2', x), x)
                if n % 25 == 0:
                    b = again(c)
                    self.assertEqual([x['label'] for x in city.options(b)], [x['label'] for x in city.options(c)])
                    c = b
            ends.add(c['act3']['over'])
        self.assertIn('FOUR', ends)
        self.assertGreater(len(ends), 1)


class TheDaysOfAct3(unittest.TestCase):
    def test_the_boat_waits_after_act_2_in_either_city(self):
        for way, n in (('PAID', 3), ('STOLEN', 2)):
            c = there(5, None, way)
            self.assertIn('act3 door', cmds(c))
            day = c['day']
            north(c)
            self.assertEqual(c['day'] - day, n)
            self.assertEqual(c['data']['Name'], 'Havnholm')

    def test_nobody_is_attacked_at_the_outer_moorings(self):
        """The boats there carry families. No fight, no trouble at night, no job that is one (Oracle: no children in a fight)."""
        c = there()
        north(c)
        moor = next(d['Id'] for d in c['data']['Districts'] if 'Outer Moorings' in d['Name'])
        for seed in range(40):
            d = copy.deepcopy(c)
            d['dice'].r.seed(seed) if hasattr(d['dice'], 'r') else None
            d['at'] = moor
            for x in city.options(d):
                self.assertNotIn('(a fight', x['label'])
            city.act(d, 'sleep') if 'sleep' in cmds(d) else do(d, 'bed') if any(x.startswith('bed') for x in cmds(d)) else None
            ev = nights.now(d)
            self.assertFalse(ev and ev.get('kind') in ('street', 'beast', 'kill squad'), ev)

    def test_the_draught_goes_up_with_noise_and_ends_on_the_ice(self):
        c = there()
        north(c)
        out = []
        for n in range(1, 6):
            act3.draught(c, 1, 'a loud thing', out)
        text = ' '.join(out + c['log'][-30:])
        self.assertIn('Aslaug Brannigan is waiting', text)
        self.assertFalse(c['over'])
        quiet(c)
        self.assertTrue(cmds(c))

    def test_a_lost_climb_is_tried_again_and_the_guard_is_tired(self):
        import phoenix.act3 as a
        c = there(5)
        north(c)
        days_in_havnholm(c)
        for h in c['crew']:
            h['hp_max'] = h['hp'] = 6                                          # a crew that cannot win the first time
        do(c, 'act3 A3-6')
        n = 0
        while not c['act3'].get('tries') and not c['over'] and n < 60:
            n += 1
            o = cmds(c)
            city.act(c, o[0])
        self.assertFalse(c['over'])
        self.assertGreaterEqual(c['act3']['tries'], 1)
        self.assertTrue(cmds(c), a)

    def test_an_old_save_after_act_2_goes_on(self):
        c = there(7, 'Zion')
        plain = json.loads(json.dumps(saves.city_state(c, c['log'][-3:])))
        self.assertNotIn('"act3"', json.dumps(plain))
        d = saves.built('city', plain)
        self.assertIn('act3 door', cmds(d))
        north(d)
        self.assertEqual(again(d)['data']['Name'], 'Havnholm')


class FoundByHand(unittest.TestCase):
    """What playing a crew of our own to its ending turned up."""
    def test_the_accord_stops_when_the_queen_has_been_told(self):
        c = there(5)
        north(c)
        do(c, 'act3 A3-1')
        do(c, 'act3 say done')
        do(c, 'act3 A3-2')
        do(c, 'act3 A3-3')
        c['clocks']['the-accord'], c['clocks']['the-sentence'] = 4, 0
        do(c, 'act3 A3-4')
        self.assertFalse(act3.stopped(c, 'the-accord'))
        do(c, 'act3 turn B')
        was = c['clocks']['the-accord']
        for _ in range(12):
            city.act(c, 'sleep')
            quiet(c)
        self.assertEqual(c['clocks']['the-accord'], was)

    def test_the_hunters_find_a_crew_that_walks_beside_the_boat(self):
        c = there(5)
        north(c)
        out = []
        act3.ice_road(c, out, 'Zion', 'sea')
        self.assertEqual(out, [act3.S('Ice', 'at_sea'), act3.T('Ice', 'before')])
        out = []
        act3.ice_road(c, out, 'Zion', 'ashore')
        self.assertEqual(out, [act3.T('Ice', 'before')])

    def test_terms_are_said_the_right_way_round(self):
        self.assertEqual(city.terms('Zion', 'Hunted', ' now'), 'Zion are now HUNTING the crew.')
        self.assertEqual(city.terms('The Alliance', 'Trusted', ' now'), 'The crew are now TRUSTED by the Alliance.')
        self.assertEqual(city.terms('They', 'Hostile'), 'They are HOSTILE to the crew.')
        self.assertEqual(set(city.TERMS), set(city.BAND_ORDER))

    def test_a_night_line_is_whole_for_somebody_who_never_saw_the_day(self):
        for f in ('city_elysium_drift.json', 'city_havnholm.json', 'city_new_jerusalem.json'):
            with open(os.path.join(ROOT, 'data', f), encoding='utf-8') as h:
                for d in json.load(h)['Districts']:
                    self.assertFalse(city.by_night(d).startswith('The same'), d['Id'])

    def test_every_fixer_keeps_the_fourth_job_somewhere_of_their_own(self):
        c = there(5)
        north(c)
        c.setdefault('things', []).append({'quest': 'q43', 'thing': 'the thirteenth name', 'used': False})
        out = ' '.join(city.act(c, 'thing q43'))
        self.assertNotIn('under the bar', out)
        self.assertIn('the back of the slate', out.lower())
        self.assertTrue(c['data']['Fixer']['Fourth'])

    def test_the_way_the_pattern_was_got_is_never_left_off_the_page(self):
        if pygame is None:
            self.skipTest('pygame is not installed')
        pygame.init()
        means = set(act3.T('Page', 'the_means').values())
        P = life(None, None)['act3']['page']
        P = dict(P, did=P['did'][:1] + [m for m in P['did'] if m in means] + ['You did a thing that takes a good many words to tell, and then you did another one after it. (%d)' % i for i in range(20)] + P['did'][-2:])
        seen = []
        real, ending.wrap = ending.wrap, lambda t, f, w: seen.append(t) or real(t, f, w)
        try:
            n = ending.draw_crew(pygame.Surface((cityview.W, cityview.H)), P)
        finally:
            ending.wrap = real
        self.assertLess(n, len(P['did']))
        self.assertTrue(means & set(seen[-n - 12:]))


class TheWords(unittest.TestCase):
    FILES = ('act3_spine', 'act3_words', 'act3_missions5_finales', 'city_havnholm')

    def test_nobody_shouts_and_the_names_are_michaels(self):
        for f in self.FILES:
            with open(os.path.join(ROOT, 'data', f + '.json'), encoding='utf-8') as h:
                t = h.read()
            json.loads(t)
            self.assertNotIn('!', t, f)
            self.assertNotRegex(t, r'Vault 4|Vault 5|Vaultborn', f)
            self.assertNotIn('\u2014', t, f)

    def test_the_crews_page(self):
        c = life('SYN', 'BURN')
        P = c['act3']['page']
        self.assertEqual(P, again(c)['act3']['page'])
        self.assertLessEqual(len(P['did']), 11)
        self.assertLessEqual(len(P['remembers']), 4)
        self.assertEqual(len(P['remembers']), len({x[0] for x in P['remembers']}))
        self.assertEqual(P['crew'], [h['name'] for h in c['crew']])
        if P['ending'] == 'SYN-B':
            self.assertNotIn('credit.', P['carry'])


@unittest.skipIf(pygame is None, 'pygame is not installed')
class TheWindow(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.init()
        cls.scr = pygame.display.set_mode((cityview.W, cityview.H))

    def view(self, c):
        v = cityview.View(self.scr, c=c)
        v.keep = door.Keeper(saves.Shelf(tempfile.mkdtemp()), fresh=True)
        v.draw()
        return v

    def go(self, v, cmd):
        v.do(cmd)
        seen = []
        while v.pages:
            v.draw()
            seen.append(v.pages[v.page_at])
            v.read_on()
        v.draw()
        return seen

    def test_every_picture_named_is_there(self):
        looks = set(cityview.STORY_LOOK.values()) | set(cityview.HOME6.values()) | set(cityview.turns3().values()) | set(act3.T('Cut', 'CS-A4', 'Pictures'))
        for e in act3.ENDINGS:
            looks |= {x for x in act3.T('Endings', e, 'Pictures') if x}
        for d in city.load(act3.CITY if hasattr(act3, 'CITY') else 'city_havnholm.json')['Districts']:
            looks |= {'d_%s_%s' % (re.sub('^the-', '', d['Id']), t) for t in ('day', 'night')}
        self.assertEqual(sorted(x for x in looks if not ending.picture(x)), [])

    def test_the_red_door_is_not_shown_before_the_top_of_the_stair(self):
        for line in BOTH:
            c = there(5, LINE[line])
            north(c)
            days_in_havnholm(c, line)
            v = self.view(c)
            if 'mission %s-6 go' % line not in cmds(c):
                continue
            for look, _, _ in self.go(v, 'mission %s-6 go' % line) + self.go(v, next(x for x in cmds(v.c) if x.startswith('act3 A3-6'))):
                self.assertNotIn(look, ('a4_through', 'a4_door', 'a4_greta'), line)

    def test_an_ending_closed_in_the_middle_opens_at_the_same_page(self):
        c = there(5)
        north(c)
        days_in_havnholm(c)
        v = self.view(c)
        n = 0
        self.go(v, next(x for x in cmds(v.c) if x.startswith('act3 A3-6')))
        while not v.c['over']:
            n += 1
            self.assertLess(n, 80)
            o = cmds(v.c)
            k = next((x for x in ('act3 door SURE', 'act3 door OPEN') if x in o), o[0])
            if k == 'act3 door SURE':
                v.do(k)
            else:
                self.go(v, k)
        self.assertTrue(v.pages)
        v.read_on()
        v.read_on()
        page, pages = v.page_at, v.pages
        good, bad = v.keep.shelf.look()
        self.assertFalse(bad)
        g, state, _ = v.keep.shelf.open(good[0].slot, 'city')
        w = cityview.View(self.scr, c=g)
        w.back(g, state)
        self.assertEqual((w.page_at, w.pages), (page, pages))
        self.assertEqual(saves.endings(v.keep.shelf.folder), [v.c['act3']['over']])

    def test_the_page_is_kept_as_a_picture_and_none_is_written_over(self):
        c = life(None, None)
        v = self.view(c)
        v.pages, v.page_at = [], 0
        v.draw()
        v.key(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_F12, unicode=''))
        self.assertIn('saves\\crew_', v.note[0])
        v.click(v.buttons[0][0].center)
        self.assertEqual(sorted(x for x in os.listdir(v.keep.shelf.folder) if x.startswith('crew_')), ['crew_the-four.png', 'crew_the-four_2.png'])

    def test_space_on_the_crews_page_goes_to_the_first_screen(self):
        """Found by hand: the page said so, and the window stayed where it was."""
        v = self.view(life(None, None))
        events = iter([[pygame.event.Event(pygame.KEYDOWN, key=pygame.K_SPACE, unicode=' ', mod=0)]])
        real, cityview.letters.events = cityview.letters.events, lambda: next(events)
        try:
            self.assertEqual(cityview.loop(self.scr, v, v.keep), 'front')
        finally:
            cityview.letters.events = real

    def test_the_first_turn_of_play_is_reached_with_keys_only(self):
        """Oracle, December 22: every screen up to the first turn of play can be worked from the keyboard. Enter alone does it, and so does 1."""
        import play

        class There(Exception):
            pass
        for icon in ('prelude', 'city'):
            for k, ch in ((pygame.K_RETURN, '\r'), (pygame.K_1, '1')):
                seen, n = [None], [0]
                was = [(m, m.View.__init__, m.letters.events) for m in (play, cityview)]

                def watched(init):
                    def made(v, *a, **kw):
                        init(v, *a, **kw)
                        seen[0] = v
                    return made

                def events():
                    v, n[0] = seen[0], n[0] + 1
                    if v and (v.kind == 'city' or (v.st['Screen'] == 'part' and not v.reading)):
                        raise There
                    self.assertLess(n[0], 200, (icon, ch))
                    return [pygame.event.Event(pygame.KEYDOWN, key=k, unicode=ch, mod=0)]
                try:
                    for m, init, _ in was:
                        m.View.__init__ = watched(init)
                        m.letters.events = events
                    self.assertRaises(There, door.run, icon, folder=tempfile.mkdtemp())
                finally:
                    for m, init, real in was:
                        m.View.__init__, m.letters.events = init, real

    def test_nothing_is_wider_than_its_place(self):
        """Every page of a life, both ways to read it: no line runs off the window."""
        for line, ch in (('RES', 'ALL'), ('GUARD', 'COME')):
            c = there(5, LINE[line])
            v = self.view(c)
            for k in ('act3 door', 'act3 leave', 'act3 A3-1 go'):
                for look, lines, kind in self.go(v, k):
                    f = v.font if kind == 'page' else v.big
                    for t, _ in lines:
                        self.assertLessEqual(f.size(t)[0], cityview.W - 40, t)


if __name__ == '__main__':
    unittest.main()
