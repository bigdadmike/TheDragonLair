"""0.4.21: at five Frowns a Wellness visit is scheduled (Gandor's core rules, 5). For fifteen campaigns by hand nobody came."""
import os
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, 'tests')]
from clearance import rules, saves, world  # noqa: E402
from clearance.world import World  # noqa: E402


def at_debrief(seed=4, frowns=4, mate=0, style='thick'):
    w = World(seed)
    for c in ('ring', 'style ' + style, 'dice sunny', 'name Ada Finch', 'class Courier', 'score auto', 'skill Deception', 'skill Insight'):
        if c.split(' ')[-1] in ' '.join(x for _, x in w.options()) or not c.startswith('skill'):
            w.act(c)
    while w.screen == 'skills':
        w.act(w.options()[0][1])
    for c in ('sign', 'envelope', 'begin'):
        w.act(c)
    w.team[0]['frowns'], w.team[2]['frowns'] = frowns, mate
    return w


class AVisit(unittest.TestCase):
    def called(self, n=1, **k):
        w = at_debrief(**k)
        for _ in range(n):
            w.team[0]['frowns'] = 4
            rules.frown(w.team[0], 1, 'thick', 'a test')
            self.assertTrue(w.team[0]['wellness'])
            out = w.next_mission()
        return w, out

    def test_it_comes_and_then_the_mission(self):
        for v in ('truth', 'fine', 'ask'):
            w, out = self.called()
            self.assertEqual((w.scene, w.screen), ('V1.s1', 'scene'))
            self.assertIn('Officer Pim', ' '.join(out))
            self.assertEqual(saves.place(w), 'Mission 2, A Wellness Visit')
            cmds = [c for _, c in w.options()]
            self.assertEqual([c for c in cmds if c.startswith('pick')], ['pick truth', 'pick fine', 'pick ask'])
            p = os.path.join(tempfile.mkdtemp(), 'v.json')
            w.save(p)
            w = World.load(p)
            self.assertEqual([c for _, c in w.options()], cmds)
            before = (w.team[0]['frowns'], w.team[0]['smiles'])
            w.act('pick ' + v)
            while w.hold:
                w.act(w.options()[0][1])
            self.assertEqual(w.scene, 's1')
            self.assertTrue(any(x.startswith('V1:') for x in w.ever))
            after = (w.team[0]['frowns'], w.team[0]['smiles'])
            if v == 'truth':
                self.assertEqual(before, after)

    def test_what_the_cards_say_is_what_they_do(self):
        got = set()
        for seed in range(40):
            for v in ('fine', 'ask'):
                w, _ = self.called(seed=seed)
                w.team[0]['smiles'] = 0
                f = w.team[0]['frowns']
                w.act('pick ' + v)
                ok = 'V1:' + v in w.ever
                d = (w.team[0]['frowns'] - f, w.team[0]['smiles'])
                self.assertEqual(d, {('fine', True): (-1, 0), ('fine', False): (1, 0), ('ask', True): (0, 1), ('ask', False): (0, 0)}[v, ok])
                got.add((v, ok))
        self.assertEqual(len(got), 4)

    def test_asking_badly_books_a_follow_up(self):
        for seed in range(60):                                          # Gandor 12-28 15:46: whatever your Frowns are then
            w, _ = self.called(seed=seed)
            w.team[0]['frowns'] = 0
            self.assertIn('there is a visit before the next mission too', ' '.join(str(c) for c in w.card_options()))
            out = w.act('pick ask')
            missed = 'V1:missed' in w.ever
            self.assertEqual(w.team[0]['wellness'], missed)
            self.assertEqual(world.data('visits')['Again'] in out, missed)
            if missed:
                w.next_mission()
                self.assertEqual(w.scene, 'V2.s1')
                while w.mi < 5:
                    w.next_mission()
                w.goto('V3.s1')
                self.assertIn('A miss costs nothing', ' '.join(str(c) for c in w.card_options()))
                return
        self.fail('nobody missed')

    def test_found_out_in_a_club_calls_one_too(self):
        w = at_debrief(frowns=0)
        w.short, me = world.FOUND_BY, w.team[0]
        me['quirk'] = 'Lucky'
        out = ['x']
        w._club_heard(False, out)
        self.assertTrue(me['wellness'])
        self.assertEqual(sum('A Wellness visit is scheduled' in x for x in out), 1)
        self.assertLess(me['frowns'], rules.FROWN_WELLNESS)
        w.next_mission()
        self.assertEqual(w.scene, 'V1.s1')
        w = at_debrief(frowns=4)                                        # one visit a mission at most, and told once
        w.short, w.team[0]['quirk'], out = world.FOUND_BY, 'Lucky', ['x']
        w._club_heard(False, out)
        self.assertEqual(sum('A Wellness visit is scheduled' in x for x in out), 1)

    def test_a_card_is_always_called_a_card(self):
        import inspect
        from clearance import hand
        t = inspect.getsource(hand)
        self.assertEqual(t.count("'%s. %s' % (name, _cap(C['Do']"), 0)
        self.assertEqual(world.ability_card_by_id('clr_mor_15')['name'], 'Post-Incident Pep')

    def test_no_visit_without_the_line(self):
        w = at_debrief(frowns=6)
        w.next_mission()
        self.assertEqual(w.scene, 's1')

    def test_three_visits_and_then_a_look_in(self):
        w, _ = self.called(3)
        self.assertEqual(w.scene, 'V3.s1')
        w, out = self.called(4)
        self.assertEqual(w.scene, 's1')
        self.assertTrue(any(x in out for x in world.data('visits')['LooksIn']))

    def test_a_teammate_is_a_line(self):
        w = at_debrief(frowns=0, mate=4)
        rules.frown(w.team[2], 1, 'thick', 'a test')
        out = w.next_mission()
        self.assertEqual(w.scene, 's1')
        self.assertTrue(any(w.team[2]['name'] in x and ('Wellness' in x or 'cushion' in x) for x in out))

    def test_officer_pim_remembers(self):
        w, _ = self.called()
        w.ever.add('V1:ask')
        w.team[0]['wellness'] = True
        out = w.next_mission()
        self.assertTrue(any('The staircase' in x for x in out))
        w = at_debrief()
        w.ever.add('V1')
        while w.mi < 5:
            w.next_mission()
        self.assertTrue(any('at your knees' in x for x in w.goto('s2')))
        self.assertTrue(any('puts a cushion down' in x for x in w.goto('s4')))


if __name__ == '__main__':
    unittest.main()
