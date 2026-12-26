"""0.9.3: three crews of the hand-play, to the other six endings, and what they tripped over."""
import json
import os
import random
import sys
import unittest

sys.path[:0] = [os.path.dirname(os.path.abspath(__file__))]
import test_090_act3 as T  # noqa: E402
from phoenix import act2, act3, city, metasphere as M, missions3, nights, rounds, rules as R  # noqa: E402

pygame = T.pygame
ROOT = T.ROOT


def said(c, start):
    return ' '.join(T.do(c, start))


class TheNorth(unittest.TestCase):
    def crew(self, line, way='PAID', seed=5):
        c = T.there(seed, line, way)
        T.north(c)
        return c

    def test_anya_is_met_once(self):
        c = self.crew('Resistance')
        T.do(c, 'act3 A3-1'); T.do(c, 'act3 say done')
        self.assertTrue(any('and why she left' in o['label'] for o in city.options(c)))
        T.do(c, 'mission RES-5')
        o = next(o for o in city.options(c) if (o['cmd'] or '').startswith('act3 A3-2'))
        self.assertNotIn('why she left', o['label'])
        out = said(c, 'act3 A3-2')
        self.assertNotIn('learn to fall off things', out)
        self.assertNotIn('why she left.', out.split('Your goal')[1][:90])
        c = self.crew('Resistance')
        T.do(c, 'act3 A3-1'); T.do(c, 'act3 say done')
        self.assertIn('learn to fall off things', said(c, 'act3 A3-2'))

    def test_a_drawing_that_was_rubbed_out_is_not_carried(self):
        seen = set()
        for seed in range(60):
            c = self.crew(None, seed=seed)
            T.do(c, 'act3 A3-1'); T.do(c, 'act3 say done')
            out = said(c, 'act3 A3-2')
            rubbed = 'rubs it out' in out
            seen.add(rubbed)
            self.assertEqual('carry a chalk drawing' in out, not rubbed)
            self.assertEqual('in your head' in out, rubbed)
            self.assertEqual(c['act3']['done'], 2)
        self.assertEqual(seen, {True, False})

    def test_the_lights_are_a_stair_only_for_who_has_seen_the_stair(self):
        for first in (True, False):
            c = self.crew('Riftguard')
            T.do(c, 'act3 A3-1'); T.do(c, 'act3 say done'); T.do(c, 'act3 A3-2')
            if not first:
                self.assertIn('keeps three old trawlers', said(c, 'act3 A3-3'))
            out = said(c, 'mission GUARD-5')
            while c.get('mission_ask'):
                out += said(c, 'mission')
            self.assertEqual('You know what they are now' in out, not first)
            self.assertEqual('You do not know yet' in out, first)
            if first:
                self.assertIn('bell that all four of you have rung', said(c, 'act3 A3-3'))

    def test_no_day_with_nothing_under_it(self):
        for seed in range(8):
            c = self.crew('Zion', seed=seed)
            lines = []
            for k in ('act3 A3-1', 'act3 say done', 'act3 A3-2', 'act3 A3-3', 'act3 A3-4', 'act3 turn'):
                lines = T.do(c, k)
                for a, b in zip(lines, lines[1:]):
                    self.assertFalse(a.startswith('-- Day') and b.startswith('-- Day'), (a, b))


class HomeAgain(unittest.TestCase):
    def home(self, line, way='PAID', seed=5):
        c = T.there(seed, T.LINE.get(line), way)
        T.north(c)
        T.days_in_havnholm(c, line)
        return c

    def test_zen_counts_them_once(self):
        c = self.home('RES')
        c['at'] = c['data']['Fixer']['At']
        self.assertIn('You are thinner', said(c, 'fixer'))
        self.assertNotIn('You are thinner', said(c, 'fixer'))
        self.assertIn('zen-home', T.again(c)['act3']['flags'])

    def test_whose_they_are_and_why(self):
        for line, whose in (('RES', "Zion's"), ('ZION', "Throne's work"), ('GUARD', "Syndicate's"), ('SYN', "Riftguard's")):
            c = self.home(line)
            out = said(c, 'act3 A3-6')
            S = act3.S('A3-6', 'sent')
            signed = 'the people in Zion who' in out or act3.S('A3-6', 'signed') in out
            self.assertEqual(sum(x in out for x in S.values()) + signed, 1, line)
            if not signed:
                self.assertIn(whose, out)
            self.assertNotIn('a masked cell hand', out)

    def test_from_the_needle_they_walk_back(self):
        c = self.home('RES')
        T.do(c, 'mission RES-6'); T.quiet(c); T.do(c, 'act3 A3-6')
        out = T.do(c, 'act3 choose ALL')
        self.assertIn(act3.S('A3-7', 'back'), out)
        self.assertLess(out.index(act3.S('A3-7', 'back')), out.index(act3.W('A3-6')['After']))
        c = self.home('GUARD')
        self.assertNotIn(act3.S('A3-7', 'back'), T.do(c, 'act3 A3-6'))

    def test_the_guard_is_not_told_the_same_way_twice(self):
        met = 0
        for seed in range(12):
            c = self.home(None, seed=seed)
            T.do(c, 'act3 A3-6'); T.do(c, 'act3 bed'); T.do(c, 'act3 A3-7')
            told = []
            while c.get('great'):
                c = T.again(c)                                           # kept and opened between two rounds
                told.append(T.do(c, 'act2 stand press')[0])
            for a, b in zip(told, told[1:]):
                self.assertNotEqual(a, b)
            met += len(told) > 2
        self.assertTrue(met)

    def test_the_page_has_the_fifth_mission_on_it(self):
        for line, choice in (('RES', 'ALL'), ('ZION', 'CHOOSE'), ('GUARD', 'HOLD'), ('SYN', 'OPEN')):
            c = T.life(line, choice)
            did = c['act3']['page']['did']
            self.assertIn(act3.S('Page5', T.LINE[line]), did)
            self.assertLessEqual(len(did), 11)
        self.assertFalse(set(act3.S('Page5').values()) & set(T.life(None, None)['act3']['page']['did']))


class TheHelpingHand(unittest.TestCase):
    def test_it_is_enough_only_when_it_was_needed(self):
        got = set()
        for seed in range(80):
            d, out = R.Dice(seed), []
            crew = R.new_crew()
            es = rounds.entries(crew, ['Insight', 'Persuasion'])
            rounds.roll(d, es, 14, out, True)
            i = next(i for i, x in enumerate(out) if 'advantage:' in x)
            first = int(out[i].split('advantage: ')[1].split(' ')[0])
            bonus = int(out[i].split('d20 ')[1].split(' ')[1])
            alone = first + bonus >= 14
            self.assertEqual('is not needed' in out[i + 1], alone and 'SUCCESS' in out[i], out[i:i + 2])
            got.add(out[i + 1].split("'s ")[-1])
        self.assertGreaterEqual(len(got), 2)


class JobsInTheNet(unittest.TestCase):
    def words(self):
        W = set()
        for f in ('elysium_drift', 'new_jerusalem', 'havnholm'):
            with open(os.path.join(ROOT, 'data', 'city_%s.json' % f), encoding='utf-8') as h:
                W |= set(json.load(h)['Lines']['Jobs']['dive'])
        return W

    def test_every_job_on_a_wall_says_what_it_is_for(self):
        E = M.words()['Errands']
        plain = {w for w in self.words() if w not in E}
        self.assertEqual(len(plain), 1)                                  # a file is a file
        self.assertIn('a file', plain.pop())
        self.assertFalse({k for k in E if k != '_about'} - self.words())
        for depth in ('deep', 'fractured'):
            for w in self.words():
                s = M.errand(M.generate(w, depth, shape='rooms'), w)
                d = M.start(s, R.new_crew(level=7), seed=1)
                self.assertTrue(M.aim(d).startswith('The job'))
                self.assertEqual('gate' in M.aim(d).lower(), depth == 'fractured')

    def test_the_words_move_no_die(self):
        for seed in range(12):
            for depth in ('deep', 'fractured'):
                w = '{who} want something left in a node, where {owner} people will find it and think it was always there.'
                a = M.bot(M.start(M.generate(seed, depth), R.new_crew(level=6), seed=seed))
                b = M.bot(M.start(M.errand(M.generate(seed, depth), w), R.new_crew(level=6), seed=seed))
                self.assertEqual(M.journal(a), M.journal(b))
                if a.get('got'):
                    self.assertIn(M.words()['Errands'][w]['Done'], b['log'])
                    self.assertFalse([x for x in b['log'] if 'You have what you came for' in x])

    def test_without_the_map_no_room_gives_itself_away_and_with_it_the_wrong_ones_do(self):
        s = M.errand(M.generate('r', 'deep', shape='rooms'), '{who} want an hour of what a camera saw, before {owner} people wipe it.')
        d = M.start(s, R.new_crew(), seed=1)
        labels = {}
        for mapped in (False, True):
            d['mapped'] = mapped
            for k, n in s['nodes'].items():
                if n['kind'] == 'archive':
                    d['at'] = k
                    labels[mapped, n['holds']] = next(o['label'] for o in M.options(d) if o['cmd'] == 'find')
        self.assertEqual(labels[False, 'file'], labels[False, 'intel'])
        self.assertNotEqual(labels[True, 'file'], labels[True, 'intel'])

    def test_who_saw_a_dive_is_not_a_coin(self):
        """The player's own clean dive was 'seen' half the time; the engine's bot never was."""
        for seen in (False, True):
            for seed in range(12):
                c = city.new_city(seed=seed, credits=100)
                j = {'id': 'd4-1', 'day': 4, 'who': 'Resistance', 'hit': 'Zion', 'kind': 'dive', 'major': False, 'rank': 2, 'pay': 200, 'at': 'the-riftnet', 'text': 'x', 'dc': 14,
                     'dive': {'seed': 'x', 'depth': 'deep', 'owner': 'power'}}
                c['job'] = j
                was = c['standing']['Zion']
                city.act(c, 'job dive', result=('Full', seen))
                self.assertEqual(c['standing']['Zion'], was - seen)

    @unittest.skipUnless(pygame, 'pygame is not here')
    def test_the_window_tells_the_city_what_was_seen(self):
        pygame.init()
        scr = pygame.display.set_mode((T.cityview.W, T.cityview.H))
        c = city.new_city(seed=9, credits=100)
        c['job'] = next(j for s in range(40) for j in city.board(c, 4 + s) if j['kind'] == 'dive' and j['hit'] and not j['major'])
        v = T.cityview.View(scr, c=c)
        v.do('job dive')
        self.assertEqual(v.d['site']['shape'], M.shape_of(c['job']['dive']['seed']))
        goal = v.d['site']['nodes'][v.d['site']['goal']]
        v.d['got'] = goal['done'] = True
        hit, was = c['job']['hit'], c['standing'][c['job']['hit']]
        v.do('out')
        self.assertEqual(v.c['standing'][hit], was)                      # hidden all the way: they do not know


if __name__ == '__main__':
    unittest.main()
