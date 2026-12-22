"""Dexter, for 0.1.11: the run, seen. The picture tells no more than the list of nodes did, a click goes where a button goes, and the words fit."""
import os
import sys
import unittest

os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
os.environ.setdefault('SDL_AUDIODRIVER', 'dummy')
HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, 'view'))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pygame  # noqa: E402
import netmap  # noqa: E402
from altered import game, netrun, rng, run as run_mod, system  # noqa: E402
from test_netrun import city, take  # noqa: E402

pygame.init()
MAP = pygame.Rect(16, 56, 660, 420)


def fonts():
    return pygame.font.Font(None, 26), pygame.font.Font(None, 20), pygame.font.Font(None, 18)


def jacked_in():
    st = city()
    take(st, own=20)
    game.command(st, 'run:start')
    return st


class NetMap(unittest.TestCase):
    def test_only_what_she_has_found_is_drawn(self):
        st = jacked_in()
        big, small, tiny = fonts()
        hot = netmap.draw(pygame.Surface((1040, 760)), MAP, st['Run'], big, small, 0, tiny)
        self.assertEqual({i for _, i in hot}, {n['Id'] for n in st['Run']['System']['Nodes'] if n['Revealed']})
        self.assertLess(len(hot), len(st['Run']['System']['Nodes']))
        self.assertTrue(all(MAP.contains(r) for r, _ in hot))

    def test_a_guard_she_has_not_read_keeps_its_name(self):
        st = jacked_in()
        for n in st['Run']['System']['Nodes']:
            words = netmap.guard(st['Run'], n)[0]
            listed = netrun._ice_words(st['Run'], n)
            if n['Ice'] and listed == 'something is running there':
                self.assertEqual(words, 'guarded')
            elif n['Ice']:
                self.assertIn(n['Ice']['Name'], words)

    def test_nothing_moves_when_a_node_is_found(self):
        st = jacked_in()
        live, area = st['Run']['System'], pygame.Rect(24, 140, 644, 320)
        before = netmap.places(live, area)
        for n in live['Nodes']:
            n['Revealed'] = True
        self.assertEqual(before, netmap.places(live, area))

    def test_the_words_the_picture_replaces_are_the_only_ones_left_out(self):
        st = jacked_in()
        said = ['[ROLL] Nix, Tech: d20 11', 'RustKey broke Clay Tile on n3.', 'Moved to n4. Arc Light saw you: alarm +3.', '--- Night 2, dusk.']
        self.assertEqual(netmap.plain(said + netrun.lines(st)), said)

    def test_the_words_stay_off_each_other_on_every_size_of_system(self):
        rng.init(5)
        big, small, tiny = fonts()
        page, crowded = pygame.Surface((1040, 760)), 0
        for tier in (1, 2, 3, 4):
            for seed in range(60):
                rng.push(seed * 7 + tier)
                live = system.new_instance(netrun.generated_system(tier, 'the Night Markets', netrun.ice_catalog()), netrun.ice_catalog())
                rng.pop()
                for k, n in enumerate(live['Nodes']):
                    n['Revealed'], n['Visited'] = True, k % 2 == 0
                netmap.draw(page, MAP, run_mod.new_run(live, [], trace_max=40, integrity=5), big, small, 0, tiny)
                crowded += max(netmap.COVER.values()) > 150
        self.assertEqual(crowded, 0)

    def test_a_click_on_a_node_is_the_same_as_its_button(self):
        import play
        v = play.View(pygame.display.set_mode((1040, 760)), seed=7)
        v.st, v.mode = jacked_in(), 'city'
        for n in v.st['Run']['System']['Nodes']:                # every door open, so there is somewhere to click
            if n['Ice']:
                n['Ice']['Broken'] = True
        v.paint()
        can = [c for _, c in netrun.options(v.st) if c.startswith('run:move:')]
        on_map = [w[1] for r, w in v.hot if w[0] == 'cmd' and r.bottom <= MAP.bottom]
        self.assertEqual(sorted(on_map), sorted(can))
        r = next(r for r, w in v.hot if w == ('cmd', can[0]) and r.bottom <= MAP.bottom)
        v.click(r.center)
        self.assertEqual(v.st['Run']['Position'], can[0].split(':')[-1])


if __name__ == '__main__':
    unittest.main()
