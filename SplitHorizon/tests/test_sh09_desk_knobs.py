"""SH-09 (board, 12-08; Gandor SH-05 item 3): the desk can cost the net. Three knobs in tuning.json "Desk", all 0 by
default (the game plays as before): CalledTrace (the call reaches the net), BribeTrace (a bribe is a name in the
visitors' log), DcPlus (the desk's DC). The buttons say the cost before you pick. Numbers: Gandor's to rule."""
import unittest

import test_party
from splithorizon import console, desk, moves


class Knobs(object):
    def __init__(self, **kw):
        self.kw = kw

    def __enter__(self):
        self.old = {k: getattr(desk, k) for k in self.kw}
        for k, v in self.kw.items():
            setattr(desk, k, v)

    def __exit__(self, *a):
        for k, v in self.old.items():
            setattr(desk, k, v)


def at_desk():
    game, _ = test_party._start('face')
    game['State']['Credits'] = 5000
    t = test_party.CrewJobTests('test_a_face_plays_the_desk_and_sable_plays_the_net')
    job = t._offer(game, 'lobby')
    console.command(game, 'take %d' % t._number(game, job))
    assert game.get('Desk'), 'at the desk'
    return game


class KnobsOffPlayAsBefore(unittest.TestCase):
    """With all three at 0 the desk plays as before SH-09. (Gandor's ruling A, 12-08 17:55, sets them in tuning.json: SH-22.)"""
    def test_the_knobs_read_tuning_json(self):
        from splithorizon.tuning import tune
        self.assertEqual((desk.CALLED_TRACE, desk.BRIBE_TRACE, desk.DC_PLUS),
                         (tune('Desk', 'CalledTrace', 0), tune('Desk', 'BribeTrace', 0), tune('Desk', 'DcPlus', 0)))

    def test_walk_costs_alarm_only(self):
        with Knobs(CALLED_TRACE=0, BRIBE_TRACE=0, DC_PLUS=0):
            game = at_desk()
            run = game['Desk']['Run']
            ticks = int(run['Ticks'])
            labels = [m['Label'] for m in moves.moves(game)['Moves']]
            self.assertIn('Walk past the desk (they call it in: alarm +3)', labels)
            lines = console.command(game, 'walk')
            self.assertFalse(any('Trace +' in str(l) for l in lines))
            self.assertEqual(int(run['Ticks']), ticks)


class TheKnobsBite(unittest.TestCase):
    def test_a_call_costs_trace_and_the_button_says_so(self):
        with Knobs(CALLED_TRACE=15):
            game = at_desk()
            run = game['Desk']['Run']
            ticks = int(run['Ticks'])
            labels = [m['Label'] for m in moves.moves(game)['Moves']]
            self.assertIn('Walk past the desk (they call it in: alarm +3, trace +15)', labels)
            lines = console.command(game, 'walk')
            self.assertIn('Security is already watching the host. Trace +15 before you are in.', lines)
            self.assertEqual(int(run['Ticks']), ticks + 15)

    def test_a_bribe_costs_trace_and_the_button_says_so(self):
        with Knobs(BRIBE_TRACE=8):
            game = at_desk()
            run = game['Desk']['Run']
            ticks = int(run['Ticks'])
            bribe = next(m for m in moves.moves(game)['Moves'] if m['Command'] == 'talk bribe')
            self.assertTrue(bribe['Label'].endswith('(your name goes in the log: trace +8)'), bribe['Label'])
            lines = console.command(game, 'talk bribe')
            self.assertIn("Your name is in the visitors' log now. Trace +8 before you are in.", lines)
            self.assertEqual(int(run['Ticks']), ticks + 8)

    def test_dc_plus_raises_every_talk(self):
        with Knobs(DC_PLUS=0):
            game = at_desk()
            st, content, d = game['State'], game['Content'], game['Desk']
            before = {a['Id']: a['Dc'] for a in desk.approaches(st, content, d) if a['Id'] != 'bribe'}
        with Knobs(DC_PLUS=6):
            after = {a['Id']: a['Dc'] for a in desk.approaches(st, content, d) if a['Id'] != 'bribe'}
        self.assertEqual(after, {k: v + 6 for k, v in before.items()})


class Words(unittest.TestCase):
    def test_your_contacts_not_yours_s(self):
        game = at_desk()
        names = [n for a in desk.approaches(game['State'], game['Content'], game['Desk']) for _, n in a['Parts']]
        self.assertNotIn("your's contacts", names)


if __name__ == '__main__':
    unittest.main()
