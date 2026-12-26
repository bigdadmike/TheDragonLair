"""0.9.4: the city's side says what it means when you point at it, the crew stands on it, and what was found can be read again."""
import json, os, sys, unittest

os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
os.environ.setdefault('SDL_AUDIODRIVER', 'dummy')
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'view'))
import pygame

from phoenix import act2, city, game, metasphere, needs

pygame.init()
SCREEN = pygame.display.set_mode((1024, 720))
import city as cityview          # noqa: E402  view/city.py


def key(k, ch=''):
    return pygame.event.Event(pygame.KEYDOWN, key=k, unicode=ch)


def view():
    v = cityview.View(SCREEN, seed=4)
    v.draw()
    return v


class Side(unittest.TestCase):
    def test_every_row_says_what_it_is_in_all_three_cities(self):
        for where in ('elysium_drift', 'new_jerusalem', 'havnholm'):
            c = city.new_city(data=city.load(where), seed=3, credits=100)
            v = cityview.View(SCREEN, c=c)
            for flux in (1, 5, 7, 9, 10):
                c['flux'] = {k: flux for k in c['flux']}
                for n in (-8, -4, -1, 0, 2, 4, 6):
                    c['standing'] = {k: n for k in c['standing']}
                    v.draw()
                    self.assertGreaterEqual(len(v.side_rows), 12, where)
                    for r, rows in v.side_rows:
                        self.assertGreaterEqual(len(rows), 2)
                        self.assertTrue(r.right <= 1024 and r.bottom <= 726, (where, r))
                        for t in rows:
                            self.assertTrue(t.rstrip()[-1] in '.!?"\')', t)
                            self.assertNotRegex(t, r'None|\{|\[|%')

    def test_a_clock_that_came_full_from_the_prelude_says_so(self):
        v = view()
        k = next(k for k in v.c['data']['Clocks'] if k['Id'] == 'project-abyss')
        v.c['clocks'][k['Id']] = k['Segments']
        self.assertIn('It is full', v.about_clock(k)[1])
        v.c['filled'].append(k['Id'])
        self.assertIn('has happened', v.about_clock(k)[1])

    def test_the_crew_is_on_the_side(self):
        v = view()
        said = [rows[0] for _, rows in v.side_rows]
        for h in v.c['crew']:
            self.assertTrue(any(x.startswith(h['name'] + '. ' + h['cls']) for x in said), h['name'])

    def test_no_two_rows_share_a_place(self):
        v = view()
        for i, (a, _) in enumerate(v.side_rows):
            for b, _ in v.side_rows[i + 1:]:
                self.assertLess(a.clip(b).h, 3)

    def test_under_the_net_the_divers_are_explained(self):
        v = view()
        v.d = metasphere.start(metasphere.generate(5), v.c['crew'], 5)
        v.c['job'] = {'who': 'Resistance'}
        v.draw()
        self.assertTrue(any('Integrity' in rows[0] for _, rows in v.side_rows))
        v.key(key(pygame.K_F2))                                        # no journal down there
        self.assertFalse(v.pages)


class Journal(unittest.TestCase):
    def test_what_was_found_can_be_read_again(self):
        v = view()
        v.key(key(pygame.K_F2))
        self.assertEqual([p[1][0][0] for p in v.pages], ['WHAT YOU ARE AFTER'])      # 0.9.6: nothing found yet, and what you came for
        v.pages = []
        S = city.shards()
        for sid in list(S)[:7]:
            city.shard_found(v.c, sid)
        v.c['things'].append({'quest': 'q46', 'id': 'loose_page', 'name': 'One loose page.', 'sells': 25, 'used': False})
        v.draw()
        v.do('log:book')
        read = ' '.join(ln for _, ls, _ in v.pages for ln, _ in ls)
        for sid in v.c['shards']:
            if sid not in v.c.get('shut', []):
                self.assertIn(S[sid]['Title'], read)
        self.assertIn('WHAT YOU WERE GIVEN', read)
        self.assertIn('one step further ahead', read)
        self.assertIsNone(v.now()[0].get('Page'))                      # it is no story day, and is not kept as one
        while v.pages:
            v.draw()
            v.key(key(pygame.K_SPACE, ' '))
        v.draw()

    def test_a_shut_page_stays_shut(self):
        c = city.new_city(seed=1)
        sid = next(iter(act2.SHUT))
        c['shards'], c['shut'] = [sid], [sid]
        text = city.shards()[sid].get('Text')
        self.assertFalse(any(text in ln for p in city.journal_pages(c) for ln in p))


class Ways(unittest.TestCase):
    def test_two_ways_to_do_one_thing_can_be_told_apart(self):
        v = view()
        name = ': The Price Of Going Down. '
        rows = ['STORY, the key (it takes the day)%s%s (check round, DC 14)' % (name, t) for t in
                ('Pay it in credits. 300 credits, counted out on the arm of the chair. Nobody owes anybody anything.',
                 'Owe him the favour. No money changes hands. They will name it later, and you will not like when.')]
        got = [v.clip_choice({'label': r, 'odds': {'Full': 57, 'Half': 30, 'Fewer': 13}}, 700, name) for r in rows]
        self.assertIn('Pay it in credits', got[0])
        self.assertIn('Owe him the favour', got[1])
        for g in got:
            self.assertIn('DC 14', g)
            self.assertLessEqual(v.small.size(g)[0], 700)
        self.assertEqual(cityview.NAMED.match(rows[0])[1], name)

    def test_the_die_says_what_it_is_for_on_the_way_they_chose(self):
        C = needs.W()['Parts']['KEY-1']['Check']
        for way, whys in C['Why'].items():
            self.assertLessEqual(set(whys), set(C['Skills']), way)
        self.assertNotIn('without the chair knowing', C['Why']['A']['Stealth'])


class Older(unittest.TestCase):
    def test_a_prelude_from_before_opens(self):
        st = game.new_game(3)
        st['Crew'] = [game.make_hero(h) for h in game.data('iconics')['Crew']]
        for h in st['Crew']:
            h['Level'] = 5
            h.pop('Blows', None)
        st['Assign'] = {'marcus': 'Arcana', 'flavia': 'Tech'}
        game.older(st)
        self.assertEqual(st['Assign'], {'marcus': 'Breachlore', 'flavia': 'Tech'})
        self.assertIn(2, [h.get('Blows') for h in st['Crew']])

    def test_no_check_is_called_arcana_any_more(self):
        self.assertNotIn('Arcana', json.dumps(game.data('parts')))


if __name__ == '__main__':
    unittest.main()
