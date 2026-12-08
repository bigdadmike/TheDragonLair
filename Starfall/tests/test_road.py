"""Dexter 12-07: the road of making a captain is shown, and the sheet fills as you choose (Doc's three, for Starfall)."""
import unittest

from starfall import game, ui


class Fake(object):
    ROAD = ui.App.ROAD
    road_steps = ui.App.road_steps
    sheet_lines = ui.App.sheet_lines

    def __init__(self, state):
        self.state = state


class Road(unittest.TestCase):
    def test_one_stop_is_now_and_the_ones_before_are_done(self):
        s = game.new_game(21)
        a = Fake(s)
        seen = []
        for cmd in ('style:thick', 'dice:game', 'name:Juno Vale'):
            seen.append([h for _, h in a.road_steps()])
            game.command(s, cmd)
        for _ in range(80):
            if s['Screen'] != 'create':
                break
            hows = [h for _, h in a.road_steps()]
            seen.append(hows)
            self.assertEqual(hows.count('now'), 1, s['Create']['Step'])
            at = hows.index('now')
            self.assertEqual(hows[:at], ['done'] * at)
            self.assertEqual(hows[at + 1:], ['to come'] * (len(hows) - at - 1))
            step = s['Create']['Step']
            game.command(s, 'ship:Marigold' if step == 'ship' else ('tail:charted' if step == 'tail' else game.view(s)['Options'][0]['Cmd']))
        self.assertNotEqual(s['Screen'], 'create')
        ats = [h.index('now') for h in seen]
        self.assertEqual(ats, sorted(ats))                       # the road never runs backward
        self.assertEqual(ats[0], 0)
        self.assertEqual(ats[-1], len(ui.App.ROAD) - 1)

    def test_the_sheet_shows_only_what_is_chosen(self):
        s = game.new_game(21)
        a = Fake(s)
        for cmd in ('style:thick', 'dice:game', 'name:Juno Vale'):
            game.command(s, cmd)
        text = ' | '.join(t for t, _ in a.sheet_lines())
        self.assertIn('Juno Vale', text)
        self.assertNotIn('Career:', text)
        self.assertIn('Still as it came:', text)
        a._look_touched = set(['Dice'])
        self.assertNotIn('Dice', [t for t, _ in a.sheet_lines()][-1])
        while s['Screen'] == 'create' and not s['Pc'].get('Career'):
            game.command(s, game.view(s)['Options'][0]['Cmd'])
        self.assertIn('Career:', ' | '.join(t for t, _ in a.sheet_lines()))


if __name__ == '__main__':
    unittest.main()
