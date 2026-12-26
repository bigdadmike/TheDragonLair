"""0.9.6: Parts 13 to 18 by hand: one more program, what each of them did, where the drone shoots, and words that fit what happened."""
import copy, os, random, unittest

os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
import pygame
import play
from phoenix import aims, city, dice, game, moves, needs, own, tally
from test_095_class_moves import Loaded, fight, heroes, made, turn


def at_part(pid, crew):
    st = game.new_game(3)
    st['Style'], st['Crew'] = 'thick', crew
    st['Part'] = next(i for i, p in enumerate(game.data('parts')['Parts']) if p['Id'] == pid)
    st['Screen'] = 'part'
    return st


class Program(unittest.TestCase):
    def made(self):
        r = made('Vaultbreaker', 'Null-Tech', 'Technomancer', 'Breach Medic')
        r[2]['Programs'] = ['Patch', 'Firewall', 'Puppet']
        return [game.make_hero(own.hero(x, 4)) for x in r]

    def test_the_fourth_is_yours_to_choose(self):
        st = at_part('p14', self.made())
        said = game.level_up(st, 5)
        self.assertTrue([x for x in said if 'one more program, and it is theirs to choose' in x])
        game.goto(st, 'part')
        self.assertEqual(st['Screen'], 'learn')
        got = [c for _, c in game.options(st)]
        self.assertEqual(sorted(got), sorted('learn:' + p for p in moves.PROGRAMS if p not in ('Patch', 'Firewall', 'Puppet')))
        game.act(st, 'learn:Data Scrape')
        self.assertEqual(st['Screen'], 'part')
        self.assertEqual(moves.programs(st['Crew'][2]), ('Patch', 'Firewall', 'Puppet', 'Data Scrape'))
        self.assertIsNone(game.learner(st))
        self.assertTrue(st['Out'][0].startswith('Bettina learns Data Scrape. One true thing'))

    def test_nobody_else_is_asked(self):
        for crew in ([game.make_hero(h) for h in game.data('iconics')['Crew']], heroes('Vaultbreaker', 'Riftblade', 'Null-Tech', 'Breach Medic')):
            st = at_part('p14', crew)
            game.level_up(st, 5)
            for _ in st['Crew']:                                       # 0.10.0: level 4 was passed on the way
                game.goto(st, 'part')
                self.assertEqual(st['Screen'], 'grow')
                game.act(st, 'grow:take')
            self.assertEqual(st['Screen'], 'part')

    def test_somebody_made_before_there_was_a_choice_is_not_asked(self):
        r = made('Technomancer')[0]
        r.pop('Programs', None)
        self.assertEqual(game.learns(game.make_hero(own.hero(r, 5))), 0)

    def test_a_level_gives_everything_back(self):
        st = at_part('p13', self.made())
        st['Crew'][2]['RunsLeft'], st['Crew'][1]['FieldsLeft'], st['Crew'][3]['MedkitLeft'] = 0, 0, 1
        game.level_up(st, 5)
        self.assertEqual((game.runs(st['Crew'][2]), game.fields(st['Crew'][1]), st['Crew'][3].get('MedkitLeft')), (3, 3, None))


class Arms(unittest.TestCase):
    def test_the_drone_shoots_at_the_one_who_was_struck(self):
        st = fight('p17-channel', heroes('Vaultbreaker', 'Null-Tech', 'Technomancer', 'Breach Medic', level=5))
        h = turn(st, 'Bettina')
        foe = st['Fight']['Foes'][1]
        with Loaded(15, 4, 4, 15, 4):
            game.act(st, 'atk:%d' % foe['Id'])
        struck = [x for x in st['Out'] if 'a strafe at' in x]
        self.assertTrue(struck and ('a strafe at %s:' % foe['Name']) in struck[0], st['Out'])

    def test_and_at_the_weakest_when_that_one_has_fallen(self):
        st = fight('p17-channel', heroes('Vaultbreaker', 'Null-Tech', 'Technomancer', 'Breach Medic', level=5))
        turn(st, 'Bettina')
        a, b, c = st['Fight']['Foes']
        a['Hp'], b['Hp'], c['Hp'] = 40, 5, 1
        with Loaded(15, 4, 4, 15, 4):
            game.act(st, 'atk:%d' % c['Id'])
        self.assertIn('a strafe at %s:' % b['Name'], ' '.join(st['Out']))


class Words(unittest.TestCase):
    def test_what_there_is_to_hold(self):
        for fid, w in (('p17-channel', 'the channel'), ('p12-abyss', 'the stabilizer')):
            st = fight(fid, heroes('Vaultbreaker', 'Null-Tech', 'Technomancer', 'Breach Medic', level=5))
            self.assertTrue([t for t, c in game.options(st) if ': hold %s (' % w in t], fid)
            game.act(st, 'hold')
            self.assertIn('holding %s:' % w, ' '.join(st['Out']))

    def last(self, fid, k):
        st = fight(fid, heroes('Vaultbreaker', 'Null-Tech', 'Technomancer', 'Breach Medic', level=5))
        turn(st, 'Otto')
        for i, f in enumerate(st['Fight']['Foes']):
            f['Hp'] = 1 if i == k else 0
        with Loaded(19, 5):
            game.act(st, 'atk:%d' % st['Fight']['Foes'][k]['Id'])
        return ' '.join(st['Out'])

    def test_the_lead_gives_up_last_or_from_the_floor(self):
        t = self.last('p17-channel', 0)
        self.assertIn('Abyss lead A goes down on one knee, and has had enough.', t)
        self.assertIn('Nobody here wants to fight any more. The lead puts his hands up last', t)
        self.assertNotIn('stays down', t)
        t = self.last('p17-channel', 1)
        self.assertIn('The last of them is gone. The lead has not passed out.', t)
        self.assertNotIn('puts his hands up last', t)

    def test_the_operative_too(self):
        self.assertIn('The last operative drops his rifle', self.last('p12-abyss', 0))
        t = self.last('p12-abyss', 2)
        self.assertIn('On the gallery floor', t)
        self.assertNotIn('The last operative drops', t)

    def test_a_rest_that_nobody_needed(self):
        st = at_part('p16', heroes('Vaultbreaker', 'Null-Tech', 'Riftblade', 'Breach Medic', level=5))
        game.short_rest(st, 'all')
        self.assertEqual([x for x in st['Out'] if 'rest' in x or 'sit down' in x], ['Nobody needs a hit die. It is good to sit down, all the same.'])
        st['Crew'][0]['Hp'], st['Out'] = 3, []
        game.short_rest(st, 'all')
        self.assertEqual(len([x for x in st['Out'] if x.endswith('hit dice left.')]), 3)


class Tally(unittest.TestCase):
    def test_it_adds_up_what_was_said(self):
        crew = [{'Name': 'Ilse Quist'}, {'Name': 'Domingo Reyes', 'Down': True}]
        st = {'Crew': crew, 'Screen': 'fight', 'Part': 0, 'Out': [
            '[ROLL] Ilse Quist, Shock Code at Echo B: d20 20 (natural 20) +7 = 27 vs AC 13. HIT.', '  A natural 20: the damage dice are doubled.',
            '  11 damage (2d8: 3 and 8). Echo B has 12 left.', "[ROLL] Ilse Quist's drone, a strafe at Echo A: d20 9 +7 = 16 vs AC 13. HIT.",
            '  7 damage (1d8+3: 4). Echo A comes apart into packets.', '[ROLL] Echo C at Domingo Reyes: d20 18 +4 = 22 vs AC 14. HIT.', '  30 damage.',
            '[ROLL] Ilse Quist, find the glyph: d20 12 +4 Vaultlore = 16 vs DC 16. SUCCESS.', '[ROLL] Ilse Quist, the same: d20 2 +4 Vaultlore = 6 vs DC 16. FAILED.',
            "Domingo Reyes's medkit, Ilse Quist: 12 back (3d8: 1, 5 and 6). 4 dice left today."]}
        tally.read(st)
        self.assertEqual(tally.lines(st), ['Ilse Quist: put down one of them, the hardest blow 11; made 1 of 2 checks; threw a natural 20; never went down.',
                                           'Domingo Reyes: gave 12 hit points back; went down once.'])
        st['Out'] = []
        tally.read(st)
        self.assertEqual(st['Deeds']['Domingo Reyes']['Fell'], 1)

    def test_a_charge(self):
        st = {'Crew': [{'Name': 'Doc'}], 'Screen': 'fight', 'Out': ['Doc throws a charge: 9 (4 and 5).',
              '[ROLL] Hollow A, Dexterity save: d20 3 +1 = 4 vs DC 13. FULL: 9. It goes dark.', '[ROLL] Hollow B, Dexterity save: d20 19 +1 = 20 vs DC 13. HALF: 4. 6 left.']}
        tally.read(st)
        self.assertEqual((st['Deeds']['Doc']['Felled'], st['Deeds']['Doc']['Dealt']), (1, 13))


class Pages(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.init()
        cls.sc = pygame.display.set_mode((1024, 720))

    def test_the_whole_way_in_the_window(self):
        """A made crew from the first Part to the last page: asked for a program once, every new Part starts with a clean table."""
        r = made('Vaultbreaker', 'Null-Tech', 'Technomancer', 'Breach Medic')
        r[2]['Programs'] = ['Patch', 'Firewall', 'Puppet']
        g = game.new_game(4)
        g['Style'], g['Crew'] = 'story', [game.make_hero(own.hero(x, 3)) for x in r]
        game.goto(g, 'part')
        v, R, asked, parts = play.View(self.sc, g), random.Random(2), 0, set()
        for _ in range(3000):
            v.draw()
            s = v.st['Screen']
            if s == 'end' and not v.reading:
                break
            asked += s == 'learn' and not v.reading
            if v.st.get('Approach') and v.in_part == v.st['Part'] and v.st['Part'] not in parts:
                parts.add(v.st['Part'])
                self.assertFalse([x for x in v.log[v.part_at:] if 'THE ROUND:' in x and v.st['Screen'] == 'assign' and not v.st['Assign']])
            if v.reading or not v.options():
                v.key(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_SPACE, unicode=' ', mod=0))
            else:
                v.do(R.choice(v.options())[1])
        self.assertEqual(v.st['Screen'], 'end')
        self.assertEqual(asked, 1)
        self.assertGreater(len(parts), 10)
        self.assertEqual(len(tally.lines(v.st)), 4)
        self.assertIn('What each of you did.', [t for t, _ in v.options()])
        v.do('look:deeds')
        v.draw()
        self.assertIn('What you carry forward.', [t for t, _ in v.options()])



class After(unittest.TestCase):
    """What the crew is after: the journal's first page, and Zen's first word."""
    def test_zen_says_it_once_and_only_to_somebody_new(self):
        c = city.new_city(seed=3)
        c['at'] = c['data']['Fixer']['At']
        self.assertIn('A key, a voice, and a reason. I heard.', ' '.join(city.act(c, 'fixer')))
        self.assertIn('Read it like everyone else.', ' '.join(city.act(c, 'fixer')))
        c = city.new_city(seed=3)
        c['at'] = c['data']['Fixer']['At']
        needs.start(c)['stage']['KEY'] = 1
        self.assertNotIn('A key, a voice', ' '.join(city.act(c, 'fixer')))

    def test_the_first_page_says_how_the_three_stand(self):
        c = city.new_city(seed=3)
        c['day'] = 3
        p = city.journal_pages(c)[0]
        self.assertEqual(p[0], 'WHAT YOU ARE AFTER')
        self.assertEqual(len([x for x in p if 'Not begun.' in x]), 3)
        self.assertTrue(p[3].endswith('The Resistance will want a job done for it first.'))
        c['standing']['Resistance'] = 4
        self.assertTrue(city.journal_pages(c)[0][3].endswith('Not begun.'))
        self.assertIn('from day %d' % needs.OPENS, p[-1])
        needs.start(c)['stage'].update(KEY=2, VOICE=1)
        c['day'] = 9
        p = city.journal_pages(c)[0]
        self.assertTrue(p[2].endswith('You have it.') and 'still to do' in p[3] and 'Not begun' in p[4])
        self.assertNotIn('from day', p[-1])

    def test_in_every_act(self):
        c = city.new_city(seed=3)
        c['act_over'] = True
        self.assertIn('skyrail to New Jerusalem', aims.page(c)[-1])
        for done in range(7):
            p = aims._act2(dict(c, act2={'done': done, 'arrived': 1, 'flags': [], 'ask': None, 'over': None}))
            self.assertIn('Next: ', ' '.join(p))
            self.assertEqual('the boat north' in ' '.join(p), done == 6)
        for done in range(8):
            p = aims._act3(dict(c, act3={'done': done, 'over': None}))
            self.assertEqual('Next: ' in ' '.join(p), done < 7)
        self.assertIn('Next: The North Stair. (7 of 7)', aims._act3(dict(c, act3={'done': 6, 'over': None})))


if __name__ == '__main__':
    unittest.main()
