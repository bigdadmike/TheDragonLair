"""Gandor 12-08 14:54: the mate who copied the charts leads to Purser Lorne at Anchorhold (Shakespeare's words). Doc SF-05."""
import unittest

from starfall import captlog, game, life


def at(name, flags, day=70):
    st = game.new_game(5)
    game.launch(st, 'Marigold')
    st['At'] = next(s['Id'] for s in st['Sector']['Systems'] if s['Name'] == name)
    st['Day'] = day
    st['Flags'] += flags
    return st


def titles(st):
    return [e[1] for e in captlog.entries(st)]


class Lorne(unittest.TestCase):
    def test_the_mate_lead_points_to_anchorhold(self):
        st = at('Anchorhold', ['chart-book-read'])
        lead = next(e for e in captlog.entries(st) if 'mate who copied' in e[1])
        self.assertIn('Anchorhold', str(lead))

    def test_lorne_once_and_the_lead_turns(self):
        st = at('Anchorhold', ['chart-book-read'])
        self.assertEqual(game._story_port(st), 'lorne:lorne-1')
        game.scene_start(st, 'lorne:lorne-1')
        game._scene_act(st, 'pick:0')
        game._scene_act(st, 'pick:1')
        self.assertIn('heard-mate', st['Flags'])
        t = titles(st)
        self.assertFalse(any('mate who copied' in x for x in t))
        self.assertTrue(any('Listen for a Home Fleet call sign' in x for x in t))
        self.assertIsNone(game._story_port(st))
        self.assertTrue(any('Purser Lorne' in str(x) for x in st.get('Life', [])) or 'heard-mate' in st.get('LifeOnce', []))
        st['Flags'].append('boat-seen')
        self.assertFalse(any('Listen for a Home Fleet call sign' in x for x in titles(st)), 'closes when the Lifeboat comes in')

    def test_pay_reply_only_with_the_contact(self):
        st = at('Anchorhold', ['chart-book-read'])
        ch = game.modules()['lorne']['Scenes']['lorne-1']['Choices']
        self.assertFalse(game.shows(st, ch[1]))
        st['Flags'].append('creation-lorne-contact')
        self.assertTrue(game.shows(st, ch[1]))

    def test_not_elsewhere_and_not_without_the_book(self):
        self.assertNotEqual(game._story_port(at('Anchorhold', [])), 'lorne:lorne-1')
        self.assertNotEqual(game._story_port(at('Saltmere', ['chart-book-read'])), 'lorne:lorne-1')


if __name__ == '__main__':
    unittest.main()
