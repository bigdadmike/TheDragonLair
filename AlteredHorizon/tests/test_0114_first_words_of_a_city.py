"""Dexter, 2026-12-22: the tickets keep their keys after a reload, and a new city's first words open on a page of their own."""
import json
import os
import sys
import unittest

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, 'view'))
sys.path.insert(0, os.path.join(HERE, 'tests'))
os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
os.environ.setdefault('SDL_AUDIODRIVER', 'dummy')
from altered import game  # noqa: E402
import test_netrun as N  # noqa: E402


class TheLine(unittest.TestCase):
    def test_a_save_that_sorts_its_cities_does_not_move_the_tickets(self):
        st = {'City': {'Name': 'Port Ostra'}, 'FirstCity': 'Saltgrid', 'PaidHere': 0,
              'Elsewhere': {'Port Halloran': {}, 'Saltgrid': {}, 'Ironhaven': {}}}
        was = game.line(st)
        self.assertEqual(was, game.line(json.loads(json.dumps(st, sort_keys=True))))
        self.assertEqual([n for n, _ in was], ['Saltgrid', 'Ironhaven', 'Port Halloran'])      # home first


class TheWindow(unittest.TestCase):
    def test_stepping_off_the_line_opens_the_page_and_space_goes_on(self):
        import pygame
        import play
        pygame.init()
        v = play.View(pygame.display.set_mode((play.W, play.H)))
        v.st = game.new(N.person(7))
        v.said, v.said_open = ['You step off the Line into Port Ostra.'], True
        self.assertTrue(v.arrived())
        v.key(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_SPACE, unicode=' '))
        self.assertFalse(v.said_open)


if __name__ == '__main__':
    unittest.main()
