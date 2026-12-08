"""Owner 17:52 / Gandor GB8: who is speaking to you, framed above the replies (people.who and ui._encounter)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from starfall import game, people, rivals  # noqa: E402

try:
    import tkinter as tk
    _root = tk._default_root or tk.Tk()  # one Tk for the whole run (test_own_dice may have made it)
    _root.withdraw()
except Exception:                        # no display: the window tests are skipped, the game's are not
    _root = None


def state(**k):
    s = {'Pc': {'Name': 'Ada Vell'}, 'Ship': {'Name': 'Marigold', 'Crew': [{'Name': 'Rook Tannis', 'Role': 'Engineer'}]}, 'Day': 1}
    s.update(k)
    return s


class Who(unittest.TestCase):
    def test_clerk_from_the_scene(self):
        w = people.who(state(), ['A clerk named Averill slides three things across the counter.', '"The Marigold," says Averill. "A packet."'])
        self.assertEqual((w['Name'], w['Role']), ('Averill', 'clerk'))

    def test_nobody_speaking(self):
        self.assertIsNone(people.who(state(), ['The dock is quiet. Cranes, rain, a long wait.']))

    def test_not_you_and_not_your_ship(self):
        self.assertIsNone(people.who(state(), ['Marigold> The log has two other ships on this pair.', '"Fine," says Ada.']))

    def test_crew(self):
        w = people.who(state(), ['Rook> "The coupling is cooked, Captain."'])
        self.assertEqual((w['Name'], w['Role'], w['Tone']), ('Rook Tannis', 'your engineer', 'good'))

    def test_crew_by_surname(self):
        w = people.who(state(), ['"That is the loop, Captain," says Tannis.'])
        self.assertEqual(w['Role'], 'your engineer')

    def test_rival_mood_follows_attitude(self):
        d = rivals.roster()[0]
        cap = rivals.info({'Id': d['Id']})['Captain']
        for att, word, tone in ((4, 'warm to you', 'good'), (0, 'neutral', 'plain'), (-1, 'wary of you', 'warn'), (-4, 'cold to you', 'bad')):
            w = people.who(state(Rivals=[{'Id': d['Id'], 'Attitude': att}]), ['%s> "Nobody is working that pair."' % cap])
            self.assertEqual((w['Mood'], w['Tone']), (word, tone), att)
            self.assertIn('rival trader', w['Role'])

    def test_den_keeper(self):
        w = people.who(state(), ['THE FREE EXCHANGE, Maud Pennal.', 'Maud Pennal> "New face. Sit."'])
        self.assertEqual(w['Role'], 'keeper of the Free Exchange')

    def test_last_speaker_wins(self):
        w = people.who(state(), ['"Go on," says Averill.', 'Maud Pennal> "Sit."'])
        self.assertEqual(w['Name'], 'Maud Pennal')

    def test_a_place_is_not_a_speaker(self):
        self.assertIsNone(people.who(state(), ['A hauler with a split thumbnail says Saltmere is short of provisions this week.']))

    def test_never_raises_on_odd_lines(self):
        self.assertIsNone(people.who(state(Ship={}), [None, 3, '', '>>']))


@unittest.skipIf(_root is None, 'no display')
class Frame(unittest.TestCase):
    def setUp(self):
        from starfall import ui
        self._dog = ui.App._watchdog
        ui.App._watchdog = lambda app, root: None            # no main loop in a test: the hang watchdog must not fire
        self.top = tk.Toplevel(_root)
        try:
            self.app = ui.App(self.top)
        finally:
            ui.App._watchdog = self._dog

    def tearDown(self):
        self.top.destroy()

    def texts(self):
        cv = self.app.whobox
        return [cv.itemcget(i, 'text') for i in cv.find_all() if cv.type(i) == 'text']

    def test_the_clerk_is_framed_at_the_counter(self):
        st = game.new_game(5)
        for c in ('style:thick', 'dice:game', 'ready:0', 'ship:Marigold', 'tail:charted'):
            game.command(st, c)
        self.app.state = st
        self.app.show(game.view(st))
        if not any('says Averill' in l for l in game.view(st)['Text']):
            self.skipTest('the opening scene has moved')
        self.assertTrue(self.app.who_on)
        self.assertIn('AVERILL', self.texts())
        self.assertIn('Clerk', self.texts())

    def test_hidden_when_nobody_speaks_or_pictures_off(self):
        st = game.new_game(5)
        for c in ('style:thick', 'dice:game', 'ready:0', 'ship:Marigold', 'tail:charted'):
            game.command(st, c)
        self.app.state = st
        v = game.view(st)
        self.app.show(dict(v, Text=['The dock is quiet.']))
        self.assertFalse(self.app.who_on)
        self.app.show(dict(v, Text=['Maud Pennal> "Sit."']))
        self.assertTrue(self.app.who_on)
        self.app.prefs['Pictures'] = False
        self.app.show(dict(v, Text=['Maud Pennal> "Sit."']))
        self.assertFalse(self.app.who_on)
