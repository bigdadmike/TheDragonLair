"""RIFT-23 (NetRunner 12-15 push 2): the prelude's crew, money and choices go on into Elysium Drift; the city saves and loads."""
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from phoenix import city as C, game  # noqa: E402


def prelude_end(flags=()):
    st = game.new_game(5)
    st['Crew'] = [game.make_hero(x) for x in game.data('iconics')['Crew']]
    st['Crew'][0]['Strain'] = 2
    st['Crew'][1]['Mutations'] = [{'MarkN': 3}]
    st['Flags'] += list(flags)
    st['Journal'] = ['Day one, 8 PM. A safehouse.']
    st['Screen'] = 'end'
    return st


class Carry(unittest.TestCase):
    def test_the_end_screen_goes_on_to_the_city(self):
        st = prelude_end()
        self.assertIn('tocity', [c for _, c in game.options(st)])
        game.act(st, 'tocity')
        self.assertEqual(st['Screen'], 'tocity')
        self.assertTrue(game.options(st))

    def test_crew_money_and_choices_carry(self):
        c = C.from_prelude(prelude_end(['sq-syndicate', 'cache-found']))
        self.assertEqual(c['credits'], 200)                       # Doc 12:27: the Syndicate's advance, 200
        self.assertEqual([h['level'] for h in c['crew']], [6, 6, 6, 6])
        self.assertEqual(c['crew'][0]['strain'], 2)
        self.assertEqual(c['crew'][1]['mutations'], 1)
        self.assertIn('cache-found', c['prelude_flags'])
        st = prelude_end()
        st['Clocks'] = {'Syndicate': 2, 'Splinter': 1, 'Abyss': 5}
        self.assertEqual(C.from_prelude(st)['clocks'], {'riftflare-crossroads': 2, 'the-splinter': 1, 'project-abyss': 5})
        self.assertIn('Day one, 8 PM. A safehouse.', c['journal'])
        C.PRELUDE_PAY['paid-test'] = 150
        try:
            self.assertEqual(C.from_prelude(prelude_end(['paid-test']))['credits'], 350)
        finally:
            C.PRELUDE_PAY.pop('paid-test')

    def test_the_city_saves_and_plays_on_the_same(self):
        def bot(c, n):
            out = []
            for i in range(n):
                o = [x for x in C.options(c) if x['cmd']]
                if not o:
                    break
                cmd = o[(i * 7) % len(o)]['cmd']
                out.append((cmd, C.act(c, cmd)))
            return out
        a = C.from_prelude(prelude_end(['sq-syndicate']))
        bot(a, 15)
        path = os.path.join(tempfile.mkdtemp(), 'city.json')
        C.save_city(a, path)
        b = C.load_city(path)
        self.assertEqual(bot(a, 40), bot(b, 40))


if __name__ == '__main__':
    unittest.main()
