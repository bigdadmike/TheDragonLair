"""0.1.18, Gandor's rulings of 2026-12-23 01:36: skills learned by doing, two chosen at the start; one feat of three when a bill is paid;
the city pushes back after the sixth. And a life made before them is given what it is owed."""
import copy
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'tools'))
import bot  # noqa: E402
from altered import career, fight, game, netrun, rng, saves, skills  # noqa: E402

ALL = [f['Id'] for f in skills.data()['Feats']]


def life(style='thick', **kw):
    st = game.new(bot.person(7, style))
    st['Skills'] = {}
    st.update(kw)
    return st


def before(**kw):
    """A life as 0.1.17 kept it."""
    st = life(**kw)
    for k in ('Skills', 'Feats'):
        del st[k]
    del st['C']['Known']
    return st


class Skills(unittest.TestCase):
    def test_every_way_has_one_skill_and_every_ability_some(self):
        ways = [w for s in skills.data()['Skills'] for w in s['Ways']]
        self.assertEqual((len(ways), len(skills.data()['Skills'])), (len(set(ways)), 18))
        for w, ab in game.WAYS_IN + game.WAYS_OUT + [('steady hands', 'Nerve')] + [(k, v[0]) for k, v in game.KINDS.items()]:
            self.assertEqual(skills.of(w)['Ability'], ab, w)
        self.assertEqual({s['Ability'] for s in skills.data()['Skills']}, set(career.ABILITIES))

    def test_six_passes_and_sixteen_and_no_more(self):
        st = life()
        said = [skills.used(st, 'slip') for _ in range(40)]
        self.assertEqual([i + 1 for i, l in enumerate(said) if l], [6, 16])
        self.assertIn('Quiet Feet is now rank 1: +1 to slipping in.', said[5])
        self.assertIn((2, 'Quiet Feet'), game.parts(st, 'Reflex', 'slip'))
        self.assertNotIn('Quiet Feet', [w for _, w in game.parts(st, 'Reflex', 'run')])
        self.assertEqual(skills.page(st), ['Skills: Quiet Feet 2.'])
        st['Skills'] = {skills.of('slip')['Id']: 7, skills.of('run')['Id']: 3}
        self.assertEqual(skills.page(st), ['Skills: Quiet Feet 1 (7 of 16).', 'Learning: Running (3 of 6).'])
        st['Feats'] = ['fast-learner']
        self.assertEqual(skills.page(st)[:2], ['Skills: Quiet Feet 1 (7 of 14).', 'Learning: Running (3 of 4).'])

    def test_two_are_chosen_after_work_and_begin_with_a_rank(self):
        c = career.new(7)
        for v in ('go', 'thick', 'game', 'V', 'street', 'keep', 'medic'):
            career.answer(c, v)
        self.assertEqual((c['Step'], len(career.prompt(c)[1])), ('skill', 18))
        self.assertTrue(career.answer(c, 'field-medicine'))
        self.assertFalse(career.answer(c, 'field-medicine'))                 # not the same one twice
        self.assertEqual((c['Step'], len(career.prompt(c)[1])), ('skill', 17))
        self.assertTrue(career.answer(c, 'signals'))
        self.assertEqual(c['Step'], 'done')
        st = game.new(c)
        self.assertEqual(skills.page(st), ['Skills: Signals 1 (6 of 16), Field Medicine 1 (3 of 8).'])
        self.assertIn((1, 'Field Medicine'), game.parts(st, 'Wits', 'mend'))
        self.assertIn('Field Medicine (+1 to mending)', ' '.join(career.sheet_so_far(c)))


class Feats(unittest.TestCase):
    def bill(self, st, n):
        st.update(Night=7 * n, Watch=2, Creds=2000, Paid=n - 1)
        out = []
        game.new_night(st, out)
        return out

    def test_a_bill_paid_offers_three_and_one_is_taken(self):
        st = life()
        self.assertIn(skills.data()['Offer'], self.bill(st, 1))
        rows = game.options(st)
        self.assertEqual((len(rows), {c[:5] for _, c in rows}), (3, {'feat:'}))
        self.assertEqual(rows, game.options(copy.deepcopy(st)))
        self.assertEqual((game.command(st, 'board'), st['Screen']), ([], 'district'))          # nothing else until it is chosen
        game.command(st, 'feat:not-one')
        self.assertEqual(st['Feats'], [])
        game.command(st, rows[1][1])
        self.assertEqual((st['Feats'], st['FeatsOwed']), ([rows[1][1][5:]], []))
        self.assertIn('board', [c for _, c in game.options(st)])
        self.assertNotIn(skills.data()['Offer'], self.bill(st, 2))
        self.assertIn('board', [c for _, c in game.options(st)])
        self.bill(st, 3)
        self.assertNotIn(rows[1][1], [c for _, c in game.options(st)])

    def test_a_fight_at_the_turn_of_the_night_is_fought_first(self):
        st = life()
        self.bill(st, 1)
        fight.start(st, 'X', 2, 'why')
        self.assertTrue(all(c.startswith('fight:') for _, c in game.options(st)))

    def test_what_each_one_does(self):
        def pair():
            return life(Feats=[]), life(Feats=list(ALL))
        a, b = pair()
        self.assertEqual(game.bill_now(a) - game.bill_now(b), 40)
        self.assertEqual(game.mend_cost(b), game.mend_cost(a) // 2)
        a['Hurt'] = b['Hurt'] = 1
        self.assertIn((-1, 'hurt'), game.parts(a, 'Grit'))
        self.assertNotIn('hurt', [w for _, w in game.parts(b, 'Grit')])
        self.assertIn((3, 'Soft Steps'), game.parts(b, 'Nerve', 'sweep'))
        self.assertIn((1, 'Quick Fingers'), game.parts(b, 'Tech', 'run program'))
        fight.start(a, 'X', 3, 'why')
        fight.start(b, 'X', 3, 'why')
        self.assertEqual(a['Fight']['Threat'] - b['Fight']['Threat'], 1)
        a, b = pair()
        for st in (a, b):
            st['Heat'][game.here(st)['Power']] = 6
            for _ in range(4):
                st['Watch'] = 2
                game.new_night(st, [])
        self.assertEqual((game.heat(a), game.heat(b)), (6, 4))                 # every second night, where she sleeps
        a, b = pair()
        for st in (a, b):
            game.command(st, 'board')
            game.command(st, next(c for _, c in game.options(st) if c.startswith('take:')))
        self.assertEqual(game.loud(a['Job']) - game.loud(b['Job']), 1)
        a['Skills'], b['Skills'] = {'quiet-feet': 4}, {'quiet-feet': 4}
        self.assertEqual((skills.part(a, 'slip'), skills.part(b, 'slip')), ([], [(1, 'Quiet Feet')]))

    def test_the_first_bed_is_free_and_the_second_is_not(self):
        st = life(Feats=['clinic-friend'], Creds=500)
        out = []
        game.restore(st, 90, out, 'x')
        self.assertEqual(st['Creds'], 500)
        self.assertIn('nobody mentions the bed', out[0])
        game.restore(st, 90, out, 'x')
        self.assertEqual(st['Creds'], 410)
        self.assertIn('90 creds for the bed', out[-1])


class ThePush(unittest.TestCase):
    def test_every_dc_is_one_higher_after_the_sixth_bill_but_not_in_story(self):
        for style, more in (('story', 0), ('thick', 1), ('master', 1)):
            seen = []
            for paid in (5, 6):
                st = life(style, Paid=paid)
                game.command(st, 'board')
                game.command(st, next(c for _, c in game.options(st) if c.startswith('take:')))
                f = life(style, Paid=paid)
                fight.start(f, 'X', 2, 'why')
                seen.append((game.dc_for(st, st['Job'], 0), fight.dc(f), netrun.dc_for(60, st)))
            self.assertEqual([y - x for x, y in zip(*seen)], [more] * 3, style)

    def test_it_is_said_once(self):
        st = life()
        said = []
        for n in range(1, 9):
            st.update(Night=7 * n, Watch=2, Creds=2000)
            out = []
            game.new_night(st, out)
            said.append(skills.data()['Pushed'] in out)
        self.assertEqual(said, [False] * 5 + [True, False, False])


class LivesFromBefore(unittest.TestCase):
    def opened(self, st):
        rng.init(5)
        return saves.life_from(saves.state_of(st, ['the last words']))[:2]

    def test_it_is_given_two_skills_and_its_feats_and_goes_on(self):
        old = before(Paid=3, Night=23)
        self.assertEqual((skills.part(old, 'slip'), skills.page(old), skills.push(old)), ([], [], 0))
        st, msgs = self.opened(old)
        self.assertEqual(msgs, ['the last words', skills.data()['Owed']])
        for ab, skill in (('Reflex', 'running'), ('Charm', 'bargaining')):
            self.assertEqual(len(game.options(st)), 6)
            game.command(st, 'know:' + ab)
            self.assertEqual(game.options(st)[-1][1], 'back')
            game.command(st, 'know:' + skill)
        self.assertEqual(skills.page(st), ['Skills: Running 1 (6 of 16), Bargaining 1 (3 of 8).'])
        for n in (1, 2):                                      # the first bill's and the third's
            self.assertEqual({c[:5] for _, c in game.options(st)}, {'feat:'})
            game.command(st, game.options(st)[0][1])
            self.assertEqual(len(st['Feats']), n)
        self.assertIn('board', [c for _, c in game.options(st)])
        again, msgs = self.opened(st)
        self.assertEqual((again['Skills'], again['Feats'], len(msgs)), (st['Skills'], st['Feats'], 1))

    def test_back_from_an_ability(self):
        st, _ = self.opened(before())
        game.command(st, 'know:Tech')
        game.command(st, 'back')
        self.assertEqual(len(game.options(st)), 6)

    def test_a_job_in_hand_is_finished_first(self):
        old = before()
        game.command(old, 'board')
        game.command(old, next(c for _, c in game.options(old) if c.startswith('take:')))
        st, _ = self.opened(old)
        self.assertTrue(all(not c.startswith('know:') for _, c in game.options(st)))


if __name__ == '__main__':
    unittest.main()
