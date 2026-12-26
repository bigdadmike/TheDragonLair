"""AH-08 (Shakespeare, 2026-12-08; words: scribe\\ah9-street-voices-and-small-fixes.md): the street has eight voices and a
night does not hear one twice; "the patrols of {power}"; a power that starts a sentence is capitalised; the heat line
says the word, not the number."""
import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from altered import career, city, game


def person(seed=3):
    c = career.new(seed)
    for v in ['go', 'thick', 'game', 'Bot', 'street', 'keep', 'runner']:
        assert career.answer(c, v), v
    return c


class Words(unittest.TestCase):
    def test_street_voices_do_not_repeat_in_a_night(self):
        st = game.new(person())
        night, said = st['Night'], []
        for _ in range(3):
            st['Screen'], st['Seen'] = 'district', st['Seen'][:1]          # districts still unheard of
            out = game.command(st, 'street')
            if st['Night'] != night:
                break
            said.append(next(l for l in out if '"' in l))
        self.assertGreaterEqual(len(said), 2)
        self.assertEqual(len(st['StreetHeard']), len(set(st['StreetHeard'])))
        self.assertEqual(len(set(s.split(':')[0].split('"')[0] for s in said)), len(said))
        for v in game.STREET:                       # every voice fills its tokens
            s = v.format(d='Glass Grid', mood='booming', Mood='Booming', p='the Dock Unions', P='The Dock Unions', n='three', N='Three', s='s')
            self.assertNotIn('{', s)
            self.assertTrue(s.isascii() and '!' not in s)

    def test_grammar(self):
        self.assertIn('the patrols of {power}', city.ARRIVE['curfewed'])
        d = {'Name': 'Glass Grid', 'Mood': 'booming', 'Power': 'the Open Channel'}
        line = city.ARRIVE['booming'].format(district=d['Name'], power='the Open Channel', Power='The Open Channel')
        self.assertIn('There is work with the Open Channel', line)

    def test_heat_line_is_the_word(self):
        self.assertEqual(game.heat_line('the Dock Unions', 2), 'Heat with the Dock Unions: nobody yet.')
        self.assertEqual(game.heat_line('the Dock Unions', 5), 'Heat with the Dock Unions: WATCHED.')


if __name__ == '__main__':
    unittest.main()
