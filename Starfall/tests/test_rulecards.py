"""GB4 (Gandor GM-GOLDBOX 17:13), built by NetRunner: the rule on the new buttons, on hover. The cards are pinned to the
game's own numbers here, so a ruling that changes a number fails this test until the card says it too."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from starfall import jobs, loads, mining, negotiate, rulecards, selwood, trustdesk  # noqa: E402


def card(cmd):
    got = rulecards.describe(cmd)
    return ' '.join(got[2]) if got else ''


class Cards(unittest.TestCase):
    def test_the_new_buttons_have_cards(self):
        for cmd in ('push:0:pay', 'sign:0', 'shark:cut', 'refi', 'mine', 'permit', 'salvage', 'bench', 'sysrepair',
                    'load:0:missile', 'job:take:1', 'sub:papers', 'sub:journal', 'wait:1', 'go:s12'):
            self.assertIsNotNone(rulecards.describe(cmd), cmd)
        self.assertIsNone(rulecards.describe('sub:trade'))

    def test_the_numbers_are_the_games(self):
        self.assertIn('against %d' % negotiate.DC, card('push:0:pay'))
        self.assertIn('%d%%' % negotiate.HARD_BONUS, card('sign:0'))
        self.assertIn('%d%%, or %d%%' % (selwood.BASE_CUT, selwood.BASE_CUT + selwood.POOR_CUT), card('shark:yes'))
        self.assertIn('Draw %d%%' % trustdesk.FULL, card('refi'))
        self.assertIn('%d%%' % trustdesk.SHORT, card('refi'))
        self.assertIn('Two days', card('mine'))
        self.assertEqual(mining.DAYS, 2)
        self.assertIn('{:,}'.format(mining.PERMIT), card('permit'))
        self.assertIn('{:,} fitted'.format(loads.RACK), card('load:0:missile'))
        self.assertIn('carry and deliver {:,}'.format(jobs.PRICE['carry']), card('job:take:0'))
        self.assertIn('smuggle {:,}'.format(jobs.PRICE['smuggle'] * 2), card('job:take:0'))


try:
    import tkinter as tk
except Exception:
    tk = None


class OnHover(unittest.TestCase):
    def test_a_rule_card_opens(self):
        if tk is None:
            self.skipTest('no tkinter')
        try:
            root = tk._default_root or tk.Tk()
            root.withdraw()
        except Exception:
            self.skipTest('no display')
        from starfall import ui
        dog = ui.App._watchdog
        ui.App._watchdog = lambda app, r: None
        top = tk.Toplevel(root)
        try:
            app = ui.App(top)
        finally:
            ui.App._watchdog = dog
        try:
            app._card('rule:mine', 10, 10, True)
            self.assertIsNotNone(getattr(app, '_card_win', None))
            labels = [w.cget('text') for w in app._card_win.winfo_children()[0].winfo_children()]
            self.assertIn('Mining a rock', labels)
            self.assertIn('RULE', labels)
        finally:
            top.destroy()
