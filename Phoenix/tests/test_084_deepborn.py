"""0.8.4: Vaultborn is read as Deepborn, a made Riftblade by Gandor's count, a fair word to a crew with nobody in front, and a key that comes as a letter."""
import glob
import json
import os
import re
import sys
import unittest

os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
os.environ.setdefault('SDL_AUDIODRIVER', 'dummy')
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..')
sys.path[:0] = [ROOT, os.path.join(ROOT, 'view')]

import pygame  # noqa: E402

import letters  # noqa: E402
import play  # noqa: E402
from phoenix import dice, game, own, rules, saves  # noqa: E402


def making(classes, origin='Vaultborn', n=4, chairs=()):
    st = game.new_game(7)
    st['Screen'] = 'crew'
    for c in ['crew:own', 'own:n|%d' % n, 'own:next'] + ['own:chair|%d' % k for k in chairs] + (['own:next'] if n < 4 else []):
        game.act(st, c)
    for c in classes:
        for x in ('own:pick|Origin|' + origin, 'own:suggest', 'own:next', 'own:suggest', 'own:next', 'own:pick|Class|' + c, 'own:all', 'own:next'):
            game.act(st, x)
    return st


class Deepborn(unittest.TestCase):
    def test_nowhere_to_read_but_the_key_stands(self):
        for f in glob.glob(os.path.join(ROOT, 'data', '*.json')) + glob.glob(os.path.join(ROOT, 'book', '*.html')) + glob.glob(os.path.join(ROOT, 'stories', '*.html')):
            with open(f, encoding='utf-8') as h:
                left = [m for m in re.findall(r'.{0,3}Vaultborn.{0,3}', h.read()) if '"Vaultborn":' not in m]
            self.assertEqual(left, [], f)
        self.assertIn('Vaultborn', own.ORIGINS)
        self.assertEqual([own.shown(k) for k in own.ORIGINS], ['Human', 'Lazarus-born', 'Deepborn', 'Synthetic', 'Riftborn'])

    def test_every_page_of_the_window(self):
        pygame.init()
        said, render = [], None
        st = game.new_game(7)
        v = play.View(pygame.display.set_mode((1024, 720)), st)
        st['Screen'] = 'crew'

        class F(object):
            def __init__(self, f): self.f = f
            def __getattr__(self, k): return getattr(self.f, k)
            def render(self, t, *a): said.append(t); return self.f.render(t, *a)
        for o in (v, v.own if hasattr(v, 'own') else v):
            for k, x in list(vars(o).items()):
                if isinstance(x, pygame.font.FontType):
                    setattr(o, k, F(x))
        v.do('crew:own'); v.do('own:n|1'); v.do('own:next'); v.do('own:chair|0'); v.do('own:next'); v.do('own:pick|Origin|Vaultborn')
        for _ in range(14):
            v.draw()
            if st['Screen'] != 'own':
                break
            if not own.done(st['Own']):
                v.do('own:suggest')
                v.draw()
            v.do('own:next')
        self.assertTrue(any('Deepborn' in t for t in said))
        self.assertEqual([t for t in said if 'aultborn' in t], [])
        self.assertEqual(st['Crew'][0]['Line'].split()[0], 'Deepborn')

    def test_somebody_made_before_still_opens(self):
        st = making(['Null-Tech'], n=1, chairs=(0,))
        game.act(st, 'own:suggest')
        game.act(st, 'own:next')
        kept = {'Kind': 'prelude', 'St': json.loads(json.dumps(st).replace('Deepborn', 'Vaultborn')), 'Dice': None, 'Rolled': []}
        new = saves.built('prelude', kept)
        self.assertEqual(new['Crew'][0]['Own']['Origin'], 'Vaultborn')
        self.assertTrue(new['Crew'][0]['Line'].startswith('Deepborn'))
        self.assertTrue(own.sheet(new['Crew'][0]['Own'], 6)['forged'])
        self.assertEqual(saves.renamed({'Own': {'Origin': 'Vaultborn', 'Name': 'Vaultborn Joe'}}), {'Own': {'Origin': 'Vaultborn', 'Name': 'Vaultborn Joe'}})


class Numbers(unittest.TestCase):
    def test_a_made_riftblade_by_gandor(self):
        r = {'Chair': 1, 'Name': 'Ada', 'Origin': 'Human', 'Affinity': 'Moderate', 'Class': 'Riftblade', 'Scores': dict(zip(own.AB, (15, 14, 13, 8, 12, 10))),
             'Plus2': 'STR', 'Plus1': 'CON', 'Skills': ['Acrobatics', 'Insight'], 'Free': 'Stealth'}
        for lv in range(3, 11):
            s, f = own.sheet(r, lv), rules.sheet('flavia', lv)
            self.assertEqual(s['attack']['edge'], (1, 8), lv)
            self.assertEqual((s['ac'], s['hp_max']), (11 + dice.mod(s['dex']), f['hp_max'] - lv), lv)
        self.assertEqual(rules.sheet('flavia', 9)['attack']['edge'], (2, 8))     # Flavia keeps her own row


class NobodyInFront(unittest.TestCase):
    def test_who_is_told(self):
        for cls, want in ((['Breach Medic'] * 4, True), (['Breach Medic', 'Technowarlock', 'Breacher', 'Riftblade'], False)):
            self.assertEqual(bool(own.nobody_in_front(making(cls)['Own'])), want, cls)
        o = making(['Breach Medic', 'Technowarlock', 'Technomancer', 'Riftblade'])['Own']
        self.assertEqual(own.nobody_in_front(o)[0], 'Only %s stands in front.' % o['People']['3']['Name'])
        self.assertEqual(own.nobody_in_front(making(['Breach Medic', 'Technowarlock'], n=2, chairs=(0, 1))['Own'])[0], 'Only Jonah Cross stands in front.')     # Nyx works from behind
        self.assertEqual(own.nobody_in_front(making(['Breach Medic', 'Technowarlock', 'Breach Medic'], n=3, chairs=(0, 1, 2))['Own'])[0],
                         'Nobody in this crew stands in front. Somebody will have to learn.')

    def test_they_may_go_down(self):
        st = making(['Breach Medic'] * 4)
        self.assertEqual(st['Own']['Page'], 'last')
        game.act(st, 'own:suggest')
        game.act(st, 'own:next')
        self.assertNotEqual(st['Screen'], 'own')


class AKeyThatIsALetter(unittest.TestCase):
    def test_enter_and_a_number(self):
        E = lambda **k: pygame.event.Event(pygame.KEYDOWN, k)
        self.assertEqual(letters.plain(E(key=0, unicode='\r')).key, pygame.K_RETURN)
        self.assertEqual(letters.plain(E(key=0, unicode='L')).key, pygame.K_l)
        self.assertEqual(letters.plain(E(key=pygame.K_a, unicode='a')).key, pygame.K_a)
        self.assertEqual(letters.plain(E(key=0, unicode='\u00e9')).key, 0)
        self.assertEqual(letters.plain(pygame.event.Event(pygame.QUIT)).type, pygame.QUIT)

    def test_every_window_listens_so(self):
        for f in ('city.py', 'door.py', 'play.py'):
            with open(os.path.join(ROOT, 'view', f), encoding='utf-8') as h:
                self.assertNotIn('pygame.event.get(', h.read(), f)


class ThrownOut(unittest.TestCase):
    def test_the_line_after_the_dive_knows_who_was_hurt(self):
        i = next(i for i, p in enumerate(game.data('parts')['Parts']) if p.get('AfterThrown'))
        for hurt, want in ((None, 'Your bodies are whole'), (['Oona Fell'], 'all but what threw Oona Fell out. Your hands do not'), (['A', 'B', 'C'], 'threw A, B and C out.')):
            st = game.new_game(3)
            st['Part'], st['Out'] = i, []
            if hurt:
                st['Thrown'] = hurt
            game.after_part(st)
            self.assertIn(want, ' '.join(st['Out']))
            self.assertNotIn('Thrown', st)


class TheSameAgain(unittest.TestCase):
    def test_a_stare_is_not_found(self):
        st = making(['Riftblade'] * 4)
        game.act(st, 'own:suggest')
        game.act(st, 'own:next')
        i = next(i for i, p in enumerate(game.data('parts')['Parts']) if (p.get('SkillLines') or {}).get('Intimidation') and 'Intimidation' in p.get('CheckWhat', {}))
        st.update(Part=i, Screen='assign', Out=[], Assign={}, Rolls={})
        for h in st['Crew'][:2]:
            st['Assign'][h['Name']] = 'Intimidation'
            game.roll_one(st, h['Name'], 20)
        self.assertTrue(any(x.endswith('does the same, and it works again.') for x in st['Out']), st['Out'])


class FromThePier(unittest.TestCase):
    def fight(self, seed=3):
        st = making(['Riftblade'] * 4)
        game.act(st, 'own:suggest')
        game.act(st, 'own:next')
        for h in st['Crew']:
            h['Static'] = True                                       # an Echo's, from the net
        st['FightNext'] = {'Id': next(k for k, v in game.data('parts')['Fights'].items() if not v.get('Dive') and v.get('Foes'))}
        dice.seed(seed)
        game.fight_start(st)
        st['Screen'] = 'fight'
        return st

    def test_static_stays_in_the_net(self):
        self.assertFalse(any(h.get('Static') for h in self.fight()['Crew']))

    def test_a_blow_that_misses_keeps_its_breach_point(self):
        seen = set()
        for seed in range(40):
            st = self.fight(seed)
            h, foe = game.current(st), game.standing_foes(st)[0]
            h['BpLeft'], st['Out'] = 3, []
            game.act(st, 'edge:%d' % foe['Id'])
            hit = any('Breach Edge: +' in x for x in st['Out'])
            self.assertEqual(h['BpLeft'], 2 if hit else 3)
            seen.add(hit)
        self.assertEqual(seen, {True, False})


if __name__ == '__main__':
    unittest.main()
