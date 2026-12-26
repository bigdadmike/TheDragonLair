"""0.4.7 (Duet, by hand): the slip in the envelope asked for something, and no card in the game could do it. Now each of the 24 can be done, a lie at the
debrief comes back, and the others may report you, as Gandor's core rules have it (section 7)."""
import json
import os
import random
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for p in (ROOT, os.path.join(ROOT, 'view')):
    if p not in sys.path:
        sys.path.insert(0, p)
os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
os.environ.setdefault('SDL_AUDIODRIVER', 'dummy')
from clearance import rules, saves, sheet  # noqa: E402
from clearance.world import World, data, orders_book  # noqa: E402


def boot(seed=5, cls='Archivist', style='thick', own=False):
    w = World(seed)
    for c in ('ring', 'style %s' % style, 'dice %s' % ('own' if own else 'sunny'), 'name Odette', 'class %s' % cls, 'score auto'):
        w.act(c)
    while w.screen == 'skills':
        w.act(w.options()[0][1])
    for c in ('sign', 'envelope', 'begin'):
        w.act(c)
    return w


def at(mi, order, seed=5, **k):
    """The start of a mission, with this slip in your pocket."""
    w = boot(seed, **k)
    w.mi, w.mission = mi, data(w.missions[mi])
    w._settle()
    w.done, w.flags, w.fight = set(), set(), None
    w.team[0]['order'] = order
    w.goto('s1')
    return w


def cmds(w):
    o, c = w.options(), [x for x in w.card_options() if x['playable']]
    assert [x for _, x in o] == [x['cmd'] for x in c], (o, [x['cmd'] for x in c])
    return [x for _, x in o]


def debrief(seed=5, did=False, **k):
    w = at(0, data('mission01')['Orders'][3], seed, **k)
    if did:
        w.flags.add('order-did')
    w.goto('end')
    return w


class Orders(unittest.TestCase):
    def test_every_slip_can_be_done_and_its_card_is_met(self):
        for mi in range(6):
            for order in data('mission0%d' % (mi + 1))['Orders']:
                did = 0
                for seed in range(12):
                    w, r = at(mi, order, seed), random.Random(seed)
                    for _ in range(300):
                        if w.screen == 'debrief' or w.gone:
                            break
                        o = cmds(w)
                        O = w._order_words()
                        want = [c for c in o if c == 'pick secret' or c == 'pick %s' % {'note': 'note', 'held': 'hold', 'page': 'page'}.get(O.get('Have'), '-')]
                        stay = [c for c in o if c not in ('pick go', 'pick home', 'pick give', 'pick close', 'pick leave', 'pick door')]
                        w.act(want[0] if want else r.choice(stay or o))
                    did += w.order_done()
                self.assertGreater(did, 2, (mi + 1, order))

    def test_you_do_it_alone_and_once(self):
        w = at(1, data('mission02')['Orders'][2])
        w.act('pick go')
        c = next(c for c in w.card_options() if c['cmd'] == 'pick secret')
        self.assertEqual((c['who'], c['kind']), ('Odette', 'Secret Order'))
        self.assertEqual(w.order_says(), 'There is a card for it here.')
        w.dice.forced = [1]
        out = w.act('pick secret')
        self.assertTrue(any('Odette, ' in x and 'FAILED' in x for x in out))
        self.assertFalse(w.order_done())
        self.assertNotIn('pick secret', cmds(w))
        self.assertEqual(w.order_says(), 'Tried, and not done.')

    def test_the_card_waits_for_what_it_needs(self):
        w = at(2, data('mission03')['Orders'][0])
        w.act('pick go')
        self.assertNotIn('pick secret', cmds(w))
        self.assertIn('She has to take the key first', [c['reason'] for c in w.card_options()])
        w.flags.add('accepted')
        self.assertIn('pick secret', cmds(w))

    def test_no_card_for_another_mission_or_a_side_story(self):
        for mi in range(6):
            for order in data('mission0%d' % (mi + 1))['Orders']:
                O = orders_book()['M%d' % (mi + 1)][order]
                w = at(mi, order)
                for sid, sc in w.mission['Scenes'].items():
                    if sc.get('Choices'):
                        w.scene = sid
                        self.assertEqual(w._secret() is not None, O['Scene'] == sid and 'Text' in O)


class Debrief(unittest.TestCase):
    def test_the_truth_and_a_lie(self):
        w = debrief(did=True)
        self.assertEqual([c['badge'] for c in w.card_options()], ['+1 Smile', 'Too Modest'])
        w.act('order done')
        self.assertFalse(w.team[0].get('lied'))
        w = debrief()
        self.assertEqual([c['badge'] for c in w.card_options()], ['+1 Smile · a Lie', 'The Truth'])
        n = w.team[0]['smiles']
        w.act('order done')
        self.assertEqual(w.team[0]['smiles'], n + 1)
        self.assertTrue(w.team[0]['lied'])

    def reported(self, **k):
        for seed in range(80):
            w = debrief(seed, **k)
            w.act('order done')
            if w.report:
                return w
        raise AssertionError('nobody ever reports anybody')

    def test_a_lie_comes_back_with_the_next_report(self):
        w = self.reported()
        self.assertTrue(w.team[0]['lied'])
        n = w.team[0]['frowns']
        w.dice.forced = [1, 1]                                      # nobody puts a hand up
        out = w.act('answer nothing')
        self.assertEqual(w.team[0]['frowns'], n + 1)
        self.assertIn(data('team')['Debrief']['LieNoted'], out)
        self.assertFalse(w.team[0]['lied'])
        self.assertIn('next', cmds(w))

    def test_no_lie_outlives_the_last_debrief(self):
        for seed in range(20):
            w = at(5, data('mission06')['Orders'][3], seed)
            w.goto('end')
            w.act('order done')
            self.assertTrue(w.report, seed)

    def test_no_card_when_the_thing_is_done_already(self):
        order = next(o for o in data('mission04')['Orders'] if o.startswith('Get Ms Rook'))
        w = at(3, order)
        w.goto('s4')
        self.assertIn('pick secret', cmds(w))
        w.flags.add('asked')
        self.assertNotIn('pick secret', cmds(w))
        self.assertTrue(w.order_done())

    def test_the_dossier_says_what_the_card_waits_for(self):
        order = next(o for o in data('mission05')['Orders'] if o.startswith('Vote against'))
        w = at(4, order)
        w.goto('s2')
        self.assertIn('seconded first', w.order_says())
        w.flags.add('seconded')
        self.assertNotIn('seconded first', w.order_says())

    def test_most_must_agree_and_a_tie_does_not_stick(self):
        for dice, end in (([20, 20], 1), ([20, 1], 0), ([1, 1], 0)):
            w = self.reported(did=True)
            by = w.team[w.report['by']]
            f, s = w.team[0]['frowns'], by['smiles']
            w.dice.forced = list(dice)
            w.act('answer nothing')
            self.assertEqual(w.team[0]['frowns'] - f, end)
            if not end:
                self.assertEqual(by['smiles'], s)
            self.assertIsNone(w.report)

    def test_a_good_answer_keeps_hands_down(self):
        w = self.reported(did=True)
        need = 10 - (3 if w.report['cause'] else 0)
        w.dice.forced = [20, need, need]
        f = w.team[0]['frowns']
        w.act('answer explain')
        self.assertEqual(w.team[0]['frowns'], f)

    def test_i_was_told_to_needs_three_stars(self):
        w = self.reported(did=True)
        self.assertNotIn('answer told', cmds(w))
        w.team[0]['stars'] = 3
        self.assertIn('answer told', cmds(w))
        f = w.team[0]['frowns']
        w.act('answer told')
        self.assertEqual(w.team[0]['frowns'], f)

    def test_a_report_of_your_own(self):
        w = debrief(did=True)
        w.act('order done')
        if w.report:
            w.act('answer nothing')
        self.assertIn('accuse', cmds(w))
        w.act('accuse')
        self.assertEqual(len(cmds(w)), 7)
        w.act('accuse none')
        w.act('accuse')
        me, v = w.team[0]['smiles'], w.team[1]['smiles']
        w.dice.forced = [20, 20]
        w.act('accuse good 1')
        self.assertEqual((w.team[0]['smiles'], w.team[1]['smiles']), (me + 1, v + 1))
        self.assertEqual(w.team[1]['grudge'], -1)
        self.assertNotIn('accuse', cmds(w))

    def test_a_witness_makes_it_stick(self):
        w = debrief(did=True)
        w.act('order done')
        if w.report:
            w.act('answer nothing')
        w.flags.add('witness')
        w.act('accuse')
        f = w.team[2]['frowns']
        w.dice.forced = [2, 2]
        w.act('accuse bad 2')
        self.assertEqual(w.team[2]['frowns'], f + 1)

    def test_two_smiles_for_a_frown(self):
        w = debrief(did=True)
        w.act('order done')
        if w.report:
            w.act('answer nothing')
        w.team[0].update(smiles=3, frowns=2)
        self.assertIn('mend', cmds(w))
        w.act('mend')
        self.assertEqual((w.team[0]['smiles'], w.team[0]['frowns']), (1, 1))
        self.assertNotIn('mend', cmds(w))

    def test_a_kept_game_opens_in_the_middle_of_a_report(self):
        w = self.reported(did=True)
        back = saves.built(json.loads(json.dumps(saves.state_of(w))))[0] if hasattr(saves, 'built') else World.from_json(json.loads(json.dumps(w.to_json())))
        self.assertEqual(back.report, w.report)
        self.assertEqual(cmds(back), cmds(w))
        old = w.to_json()
        del old['report']
        self.assertIsNone(World.from_json(old).report)

    def test_your_own_die_for_your_answer(self):
        w = self.reported(did=True, own=True)
        self.assertIn('Odette, ', w.wants('answer explain'))
        self.assertEqual(w.wants('answer nothing'), '')


class Window(unittest.TestCase):
    def view(self, w):
        import pygame
        import play
        pygame.init()
        v = play.View(pygame.display.set_mode((play.W, play.H)))
        v.w = w
        v.titled = True
        return v

    def test_the_dossier_and_the_form_fit(self):
        try:
            import pygame  # noqa: F401
        except ImportError:
            self.skipTest('no pygame')
        for q in sheet.book()['Quirks']:
            w = debrief()
            w.team[0]['quirk'] = q['Name']
            self.view(w).draw()
        w = World(3)
        for c in ('ring', 'style thick', 'dice sunny', 'name Odette', 'class Archivist'):
            w.act(c)
        self.assertEqual(w.options()[0][1], 'score auto')
        for a in ('Int', 'Dex', 'Con'):
            w.act(next(c for _, c in w.options() if c.startswith('score %s' % a)))
            self.view(w).draw()

    def test_every_skill_and_ability_has_its_line(self):
        s = data('skills')
        self.assertEqual(set(s['Skills']), set(sheet.book()['Skills']))
        self.assertEqual(set(s['Abilities']), set(rules.ABILITIES))


if __name__ == '__main__':
    unittest.main()
