"""0.9.1 (Duet): Gandor's ruling on the climb, Dexter's finds of 18:39 and 20:15, and what I met by hand."""
import json
import os
import re
import sys
import unittest

os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
os.environ.setdefault('SDL_AUDIODRIVER', 'dummy')
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, '..'), os.path.join(HERE, '..', 'view')]
import test_090_act3 as t90  # noqa: E402
from phoenix import city, game, saves  # noqa: E402
try:
    import pygame
    import city as cityview  # noqa: E402  view/city.py
    import door
    import fx
except ImportError:
    pygame = None


class TheClimb(unittest.TestCase):
    def climb(self, style):
        c = t90.there(5, 'Resistance', style=style)
        t90.north(c)
        for x in ('act3 A3-1', 'act3 say done', 'act3 A3-2', 'act3 A3-3'):
            t90.do(c, x)
        out = t90.do(c, 'mission RES-5')
        return [x for x in out if re.search(r', (Athletics|Acrobatics), the ', x)]

    def test_two_higher_and_never_over_twenty(self):
        """Gandor 20:15: one success in three rolls is kept, and the DC goes up by two unless that passes 20."""
        for style, dc in (('story', None), ('thick', 18), ('master', 20)):
            got = self.climb(style)
            self.assertTrue(1 <= len(got) <= 3, got)
            self.assertTrue(all(int(n) <= 20 for x in got for n in re.findall(r'vs DC (\d+)', x)), got)
            if dc == 18:
                self.assertTrue(all('vs DC 18' in x for x in got), got)
            self.assertTrue(all('FAILED' in x for x in got[:-1]), got)


class TheBedSaysWhatWaits(unittest.TestCase):
    def bed(self, c):
        return next(o['label'] for o in city.options(c) if o['cmd'] == 'sleep')

    def test_a_story_day_is_offered_in_the_morning_and_the_bed_says_so_later(self):
        c = t90.there(5, 'Resistance')
        self.assertEqual(self.bed(c), 'Find a bed: the day ends')            # in the morning the days themselves are on the list
        self.assertTrue(any(x.startswith('act3') for x in t90.cmds(c)))
        c['part'] = 2
        self.assertFalse(any(x.startswith('act3') for x in t90.cmds(c)))
        self.assertIn('(waiting in the morning: the story', self.bed(c))

    def test_what_it_says_is_there_when_the_morning_comes(self):
        seen = 0
        for seed in range(1, 9):
            c = city.new_city(seed=seed, credits=900, day=6)
            c['standing'].update({'Resistance': 5, 'Zion': 4})
            c['part'] = 2
            said, before = self.bed(c), json.dumps(city.to_plain(c), sort_keys=True)
            self.assertEqual(json.dumps(city.to_plain(c), sort_keys=True), before)      # asking changes nothing
            city.act(c, 'sleep')
            got = t90.cmds(c)
            if c.get('job') or c['part'] != 1 or 'story' in got:
                continue
            if 'the story' in said:
                seen += 1
                self.assertTrue(any(x.split()[0] in ('need', 'act2', 'act3') for x in got), (said, got))
            self.assertEqual('a mission for' in said, any(x.startswith('mission ') for x in got), (said, got))
        self.assertTrue(seen)

    def test_asking_changes_nothing_in_an_old_game(self):
        c = city.new_city(seed=3, credits=900, day=6)
        c['part'] = 2
        c.pop('needs', None)
        a = json.dumps(city.to_plain(c), sort_keys=True)
        city._at_dawn(c)
        self.assertEqual(json.dumps(city.to_plain(c), sort_keys=True), a)


class ThePlansMarks(unittest.TestCase):
    def test_no_mark_of_the_plan_is_on_a_players_page(self):
        """By hand, day 5: "KEY-1. THE PRICE OF GOING DOWN" and "A: Owe him the favour." Lives at random through Act 1."""
        import random
        pages = set()
        for seed in range(6):
            c, r = city.new_city(seed=seed, credits=1500), random.Random(seed)
            for _ in range(160):
                if c['over'] or c.get('act_over'):
                    break
                o = [x for x in city.options(c) if x['cmd']]
                for x in o:
                    self.assertIsNone(re.search(r'(?:^|\. |\) |> )[A-D]: |\b[A-Z]+-\d', x['label']), x['label'])
                pick = [x for x in o if x['cmd'].startswith('need')] or o
                for ln in city.act(c, r.choice(pick)['cmd']):
                    self.assertIsNone(re.search(r'^> [A-D]:|^[A-Z]+-\d\.', ln), ln)
                    pages |= {h for h in t90.needs.HEAD.values() if ln.startswith(h + '. ')}
        self.assertEqual(pages, set(t90.needs.HEAD.values()))


class TheMorning(unittest.TestCase):
    def test_a_district_never_says_the_same_line_two_mornings_running(self):
        c = city.new_city(seed=3)
        for d in c['data']['Districts']:
            more = d.get('DayMore')
            if isinstance(more, str) or not more or len(more) < 2:
                continue
            seen = []
            for day in range(4, 13):
                c['day'], c['part'], c['at'] = day, 1, d['Id']
                seen.append([x for x in city.arrive(c) if x in more][0])
            self.assertTrue(all(a != b for a, b in zip(seen, seen[1:])), seen)
            self.assertEqual(set(seen), set(more))


class TheLastActIsHere(unittest.TestCase):
    def test_a_save_from_before_act_3_no_longer_says_it_is_missing(self):
        from phoenix import saves
        c = city.new_city(seed=3)
        old = 'Act 2 is over. That is as far as the story goes in this version. The last act is written, and it is not in the game yet.'
        c['log'] += [old, 'New Jerusalem stays open.']
        state = saves.city_state(c, [old, 'New Jerusalem stays open.'])
        self.assertFalse([x for x in saves.built('city', state)['log'] if 'in this version' in x])
        self.assertEqual(saves.told_now(state['Said']), ['New Jerusalem stays open.'])


class TheRound(unittest.TestCase):
    def round(self, face):
        st = game.new_game()
        game.act(st, 'style:thick') if st['Screen'] == 'style' else None
        n = 0
        while st['Screen'] != 'assign' and n < 60:
            n += 1
            game.act(st, game.options(st)[0][1])
        self.assertEqual(st['Screen'], 'assign')
        p = game.part(st)
        sk = next(s for s in p['SkillLines'] if p['SkillLines'][s].get('Pass') and p['SkillLines'][s].get('Close'))
        for h in st['Crew']:
            st['Assign'][h['Name']] = sk
        n0 = len(st['Out'])
        st['Rolls'] = {}
        for h in st['Crew']:
            f = face(st, h, sk) if callable(face) else face
            game.roll_one(st, h['Name'], f)
        return st, sk, st['Out'][n0:]

    def test_four_alike_are_told_four_ways(self):
        st, sk, out = self.round(19)
        same = [x for x in out if any(x.endswith(' %s.' % s) for s in game.SAME_FIND + game.SAME_DO)]
        self.assertEqual(len(same), 3, out)
        self.assertEqual(len({x.split(' ', 3)[-1] for x in same}), 3, same)

    def test_a_near_miss_says_that_it_is_one(self):
        def face(st, h, sk):
            b, _ = game.skill_bonus(h, sk)
            return max(2, min(19, game.dc_of(st, game.part(st)) - 1 - b - game.style_bonus(st)))
        st, sk, out = self.round(face)
        self.assertTrue(any(x.startswith('  Close, and not enough. ') for x in out), out)


@unittest.skipIf(pygame is None, 'pygame is not installed')
class TheWindow(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.init()
        cls.scr = pygame.display.set_mode((cityview.W, cityview.H))

    def test_a_finished_prelude_steps_back_for_the_city(self):
        class Kept(object):
            def __init__(self, kind, label, at):
                self.kind, self.label, self.at, self.when, self.slot, self.own = kind, label, at, 'today', kind, False

        class Shelf(object):
            folder = os.path.join(HERE, 'nowhere')

            def __init__(self, *k):
                self.k = list(k)

            def look(self):
                return self.k, []
        p = door.front('prelude', Shelf(Kept('prelude', 'finished', 2), Kept('city', 'day 9, Zion, Elysium Drift, 40 credits', 1)))
        self.assertTrue(p.options[0][0].startswith('Go on with your crew: day 9'), p.options)
        self.assertEqual(p.options[1][1], 'open:prelude')
        self.assertIn('last page', p.options[1][0])
        p = door.front('prelude', Shelf(Kept('prelude', 'finished', 2)))
        self.assertTrue(p.options[0][0].startswith('The Prelude is finished. Go on'), p.options)
        p = door.front('prelude', Shelf(Kept('prelude', 'Part 3, night', 2), Kept('city', 'day 9', 1)))
        self.assertTrue(p.options[0][0].startswith('Go on with the Prelude: Part 3'), p.options)

    def test_no_old_choice_is_drawn_while_a_die_is_asked_for(self):
        c = city.new_city(seed=1, credits=2000)
        c['own_dice'] = True
        v = cityview.View(self.scr, c=c)
        k = next(o['cmd'] for o in v.options() if o['cmd'] and o['cmd'].startswith(('hear', 'take')))
        v.do(k)
        if not v.roll:
            v.do(next(o['cmd'] for o in v.options() if o.get('odds')))
        self.assertTrue(v.roll)
        while v.roll['reading']:
            v.read_on()
        words, was = [], cityview.View.wrap
        v.draw_city()
        self.assertEqual(v.buttons, [])
        v.draw()
        self.assertEqual(len(v.buttons), 20)                                 # the d20, and nothing else

    def test_a_number_floats_only_over_the_one_it_is_for(self):
        f = fx.FX(os.path.join(HERE, 'nowhere'))
        f.on = True
        f.pops = [['-7', (255, 0, 0), 'Somebody long gone', 0.0]]
        s = pygame.Surface((300, 200))
        f.begin()
        f.finish(s)
        self.assertEqual(pygame.mask.from_threshold(s, (0, 0, 0), (1, 1, 1)).count(), 300 * 200)
        f.mark('Somebody long gone', (100, 80, 60, 40))
        f.finish(s)
        self.assertNotEqual(pygame.mask.from_threshold(s, (0, 0, 0), (1, 1, 1)).count(), 300 * 200)


if __name__ == '__main__':
    unittest.main()
