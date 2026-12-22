"""GEM-205 (Altered Horizon 0.1.8): GEM-201 the option list fits above the keys line; Clock's GEM-199 s4 clerk (120 creds, no heat);
Quill's GEM-203 words (FAR_ARRIVAL names the city you started in, a pronoun-aware life line, WHY NOT lines, city.py comments)."""
import os
import sys
import unittest

os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
os.environ.setdefault('SDL_AUDIODRIVER', 'dummy')
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, 'tests'))
sys.path.insert(0, os.path.join(HERE, 'view'))

import altered
from altered import city, game
from test_ah07_gate import at_gate

try:
    import pygame
except ImportError:
    pygame = None


def third_city_gate(seed=1, creds=900):
    """A Gate district in the third city, two cities held behind you, a bill paid here, copies on the rail: the long list."""
    st = at_gate(seed=seed, creds=900)
    game.command(st, 'gate')
    st['At'], st['Watch'], st['PaidHere'], st['Creds'] = city.gate_id(st['City']), 0, 1, 900
    game.command(st, 'gate:new')
    st['At'], st['Watch'], st['PaidHere'], st['Creds'] = city.gate_id(st['City']), 0, 1, creds
    assert st['Cities'] == 3 and st['Copies'] == 2, (st['Cities'], st['Copies'])
    return st


class TheVersion(unittest.TestCase):
    def test_version_is_018(self):
        self.assertIn(altered.VERSION, ('0.1.8', '0.1.8.1', '0.1.8.2', '0.1.9', '0.1.10', '0.1.11', '0.1.12', '0.1.13'))   # 0.1.8 line and its 0.1.9 rulings patch


class TheClerk(unittest.TestCase):          # Clock, GM_Ruling_GEM-199 s4
    def test_clearing_a_copy_is_120_creds_and_no_heat(self):
        st = third_city_gate()
        self.assertEqual(game.CLEAR_COPY_COST, 120)
        opts = dict((c, t) for t, c in game.options(st))
        self.assertIn('clear:copy', opts)
        self.assertIn('120 creds', opts['clear:copy'])
        self.assertIn('no heat', opts['clear:copy'])
        copies, creds = st['Copies'], st['Creds']
        game.command(st, 'clear:copy')
        self.assertEqual(st['Copies'], copies - 1)
        self.assertEqual(st['Creds'], creds - 120)
        self.assertEqual(st['Heat'].get(city.GATE_HOLDER, 0), 0)

    def test_short_of_creds_the_clerk_door_says_why_not(self):
        st = third_city_gate(creds=100)
        rows = [(t, c) for t, c in game.options(st) if t.startswith('CLEAR A COPY')]
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0][1], 'no')
        self.assertIn('WHY NOT: the splice clerk wants 120 creds and you hold 100.', rows[0][0])

    def test_short_of_creds_the_gate_says_why_not_after_the_four_doors(self):
        st = at_gate(seed=7, creds=100)
        o = game.options(st)
        self.assertEqual(o[0][0], "THE BOARD: %s work tonight." % (game.here(st)['Power'] + ("'" if game.here(st)['Power'].endswith('s') else "'s")))
        self.assertEqual(o[-1], ('THE GATE: WHY NOT: a ticket on the Line costs 150 creds and you hold 100.', 'no'))

    def test_the_life_line_follows_pronouns_and_is_neutral_without_them(self):
        st = third_city_gate()
        game.command(st, 'clear:copy')
        self.assertIn('Scrubbed a Gate copy off the archive rail.', st['Life'][-1] if isinstance(st['Life'][-1], str) else str(st['Life'][-1]))
        st = third_city_gate()
        st['C']['Pronouns'] = 'he/him'
        game.command(st, 'clear:copy')
        self.assertIn('a copy of himself', str(st['Life'][-1]))


class QuillsWords(unittest.TestCase):       # GEM-203
    def test_far_arrival_names_the_city_you_started_in(self):
        st = at_gate(seed=3, creds=900)
        first = st['FirstCity']
        self.assertTrue(any('{first_city}' in f for f in game.FAR_ARRIVAL))
        self.assertFalse(any('Port Meridian' in f for f in game.FAR_ARRIVAL))
        for seed in range(40):
            st = at_gate(seed=seed, creds=900)
            first = st['FirstCity']
            game.command(st, 'gate')
            st['At'], st['Watch'], st['PaidHere'], st['Creds'] = city.gate_id(st['City']), 0, 1, 900
            out = game.command(st, 'gate:new')
            text = ' '.join(out)
            self.assertNotIn('{', text, seed)
            if 'Nobody here has heard of' in text:
                self.assertIn('Nobody here has heard of %s.' % first, text)
                return
        self.fail('no seed in 40 drew the third FAR_ARRIVAL line')

    def test_no_hard_coded_herself_in_the_games_own_lines(self):
        src = open(os.path.join(HERE, 'altered', 'game.py')).read()
        self.assertEqual(src.count('herself'), 1)            # only in the pronoun table
        for k, v in game.WHY_NOT.items():
            self.assertTrue(v.startswith('WHY NOT: ') and v.isascii() and '!' not in v, k)

    def test_city_comments_name_port_halloran(self):
        src = open(os.path.join(HERE, 'altered', 'city.py')).read()
        self.assertIn("Port Halloran is Altered Horizon's canonical starting city (FirstCity)", src)
        self.assertIn('The Five Carriers spanning Port Halloran, Port Meridian, and the Gate rail', src)


class TheInstaller(unittest.TestCase):      # 0.1.8.1: the studio's Install-Game.cmd and a desktop icon, like the other games
    def test_install_game_names_files_that_ship(self):
        raw = open(os.path.join(HERE, 'Install-Game.cmd'), 'rb').read()
        self.assertIn(b'\r\n', raw)                                   # Windows line ends
        text = raw.decode('ascii')
        for key, name in (('PLAY', 'Play-AlteredHorizon.cmd'), ('ICON', 'altered.ico')):
            self.assertIn('set "%s=%s"' % (key, name), text)
            self.assertTrue(os.path.exists(os.path.join(HERE, name)), name)
        self.assertIn('set "PKGS=pygame"', text)
        self.assertEqual(open(os.path.join(HERE, 'altered.ico'), 'rb').read(4), b'\x00\x00\x01\x00')


@unittest.skipIf(pygame is None, 'pygame is not installed')
class TheOptionListFits(unittest.TestCase):  # GEM-201 (NetScraper's GEM-110 catch: option 7 over the keys line)
    def setUp(self):
        pygame.init()
        import play
        self.play = play
        self.screen = pygame.display.set_mode((play.W, play.H))
        self.v = play.View(self.screen, 1)

    def tearDown(self):
        pygame.quit()

    def check(self, st):
        self.v.st = st
        self.v.draw()
        lay = self.v.fit_options(game.options(st))
        bottom = lay['top'] + lay['step'] * sum(len(lay['rows'][i]) for i in lay['shown'])
        self.assertLessEqual(bottom, self.play.H - 20)
        return lay

    def test_the_long_gate_list_fits_whole(self):
        st = third_city_gate()
        n = len(game.options(st))
        self.assertGreaterEqual(n, 8)
        lay = self.check(st)
        self.assertEqual(lay['shown'], list(range(n)))
        self.assertEqual((lay['above'], lay['below']), (0, 0))

    def test_a_list_too_long_scrolls_and_says_so(self):
        st = third_city_gate()
        base = game.options

        def long_options(s):
            return base(s) + [('A very long made-up door to test the scroll, ' * 4, 'no')] * 12
        game.options = long_options
        try:
            lay = self.check(st)
            self.assertGreater(lay['below'], 0)
            self.v.scroll(100)
            lay = self.check(st)
            self.assertEqual(lay['below'], 0)
            self.assertGreater(lay['above'], 0)
        finally:
            game.options = base


if __name__ == '__main__':
    unittest.main()
