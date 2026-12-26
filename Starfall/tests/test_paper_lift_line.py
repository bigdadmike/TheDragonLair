"""NetRunner SF-paper-lift-line (2026-12-02, Doc 10:57): since the paper waits for the captain to leave port (Gandor
09:57), the late paper is no longer "Paid on landing". Lifting: "Paid as you lifted from <port>". Waiting a day or a
week in port: "Paid at <port>"."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from starfall import game, sector, ship  # noqa: E402

FIX = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fixtures', 'sf_saltmere_day16.json')


def landed_late():
    st = game.load(FIX)
    st['Out'] = []
    st['Marks'] = 500000
    st['Day'] = st['Due'] + 7
    ship.announce(st)
    st['Out'] = []
    return st


class TheLine(unittest.TestCase):
    def test_lifting_says_lifted(self):
        st = landed_late()
        ship.settle(st, lifting=True)
        line = next(l for l in st['Out'] if 'PAPER' in l)
        self.assertIn('while you were in the Long. Paid as you lifted from %s: ' % sector.here(st)['Name'], line)
        self.assertNotIn('on landing', line)

    def test_waiting_in_port_says_where(self):
        st = landed_late()
        ship.settle(st)
        line = next(l for l in st['Out'] if 'PAPER' in l)
        self.assertIn('Paid at %s: ' % sector.here(st)['Name'], line)

    def test_the_wait_command_pays_at_the_port(self):
        st = landed_late()
        game.command(st, 'sub:')
        waits = [c for _, c in game.options(st) if c.startswith('wait')]
        game.command(st, 'wait:1' if 'wait:1' in waits else waits[0])
        line = next((l for l in st['Out'] if 'PAPER' in l), '')
        self.assertIn('while you were in the Long. Paid at %s: ' % sector.here(st)['Name'], line)


if __name__ == '__main__':
    unittest.main()
