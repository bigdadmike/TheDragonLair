"""NetRunner N9 (2026-11-30): a Gun's job opens like everyone's. Dexter counted it (19:19) and Gandor ruled it an engine
fault (G6): when your approach is the floor, _take returned into the floor fight before the four things every other
way in does at the door. Now the advance and the negotiation use are done at the door, and the rival and the stairs
when the floor is settled. Crew jobs (a job with Parts) are not changed here."""
import unittest

from helpers import ROOT  # noqa: F401  (puts the game on the path)
from splithorizon import console, contracts, crewjobs, jobs, meatside, party, rivalrun, world


def start(role, seed=7):
    game, _ = console.start('michael', seed, role=role)
    k = 0
    while console.prompt(game) == 'choice' and k < 20:
        console.command(game, '1')
        k += 1
    return game


class Counted(unittest.TestCase):
    def setUp(self):
        self.calls = []
        self.real = (rivalrun.enter, meatside.arm, contracts.taken, world.use_skill)

        def enter(state, content, run, job):
            self.calls.append('enter')
            return ['(a rival is in here)']

        def arm(state, content, run, job):
            self.calls.append('arm')
            return self.real[1](state, content, run, job)

        def taken(state, content, job):
            self.calls.append('taken')
            return self.real[2](state, content, job)

        def use_skill(state, content, skill, why=''):
            if skill == 'negotiation':
                self.calls.append('negotiation')
            return self.real[3](state, content, skill, why)
        rivalrun.enter, meatside.arm, contracts.taken, world.use_skill = enter, arm, taken, use_skill

    def tearDown(self):
        rivalrun.enter, meatside.arm, contracts.taken, world.use_skill = self.real

    def floor(self, game):
        said = []
        for _ in range(200):
            if not game.get('Fight'):
                break
            said += console.command(game, party.gun_step(game))
        return said

    def test_a_gun_at_the_door_and_after_the_floor(self):
        for seed in (3, 7, 12):
            self.calls.clear()
            game = start('gun', seed)
            out = console.command(game, 'take 1')
            self.assertTrue(game.get('Fight'), 'a gun goes in by the floor')
            self.assertEqual(sorted(self.calls), ['negotiation', 'taken'], 'at the door: the terms and the talking; not yet the rival or the stairs')
            self.assertTrue(game['Fight']['Run'].get('FloorFirst'))
            said = self.floor(game)
            self.assertIsNotNone(game['Run'], 'the run is on')
            self.assertEqual(sorted(self.calls), ['arm', 'enter', 'negotiation', 'taken'], 'each once')
            self.assertIn('(a rival is in here)', [str(l) for l in said], 'what the rival pass says is printed')
            self.assertNotIn('FloorFirst', game['Run'])

    def test_a_decker_is_as_before(self):
        game = start('decker')
        console.command(game, 'take 1')
        self.assertEqual(sorted(self.calls), ['arm', 'enter', 'negotiation', 'taken'])
        self.assertNotIn('FloorFirst', game['Run'])

    def test_a_later_fight_does_not_open_the_run_again(self):
        game = start('gun')
        console.command(game, 'take 1')
        self.floor(game)
        self.calls.clear()
        game['Run']['Alarm'] = 8
        game['Run'].pop('Meat', None)
        console.command(game, 'jackout')                    # the way out: another fight, after the run
        self.floor(game)
        self.assertNotIn('enter', self.calls)
        self.assertNotIn('arm', self.calls)

    def test_a_crew_jobs_floor_gets_the_two_ruled_calls_and_not_the_other_two(self):
        game = start('decker')
        game['State']['Credits'] = 5000
        console.command(game, 'hire brask')
        r = crewjobs.rules(game['Content'])
        keep = dict(r)
        r['Chance'] = 100
        r['Jobs'] = [dict(j, Act=1) for j in keep['Jobs'] if j['Id'] == 'nightshift']
        try:
            job = crewjobs.offer(game['State'], game['Content'])
        finally:
            game['Content']['CrewJobs'] = keep
        self.assertEqual(job['CrewJob'], 'nightshift')
        number = next(n for n, j in enumerate(jobs.board(game), 1) if j['Id'] == job['Id'])
        self.calls.clear()
        console.command(game, 'take %d' % number)
        self.assertTrue(game.get('Fight'))
        self.assertFalse(game['Fight']['Run'].get('FloorFirst'))
        self.floor(game)
        self.assertEqual(self.calls, ['negotiation', 'taken'], 'ruled 2026-11-30 21:18 (N9b): the advance and the skill use at the door; the rival and the stairs stay off a crew job')


class TheAdvance(unittest.TestCase):
    def test_a_gun_who_took_advance_terms_is_paid_the_advance(self):
        paid = 0
        for seed in (1, 2, 3, 4, 5, 6):
            game = start('gun', seed)
            state = game['State']
            number = next((n for n, j in enumerate(jobs.board(game), 1) if contracts.negotiable(j)), 0)
            if not number:
                continue
            job = jobs.board(game)[number - 1]
            console.command(game, 'terms %d advance' % number)
            due = contracts.advance(state, game['Content'], job, int(job['Payout']))
            self.assertGreater(due, 0)
            before = int(state['Credits'])
            out = [str(l) for l in console.command(game, 'take %d' % number)]
            if out[0].startswith(('?', '!')):
                continue
            self.assertIn('ADVANCE: %d now, on the terms.' % due, out)
            self.assertEqual(int(state['Credits']), before + due)
            self.assertEqual(state['AdvanceOn']['Paid'], due, 'and it is on the book, to come off the payout')
            paid += 1
        self.assertGreaterEqual(paid, 3)


if __name__ == '__main__':
    unittest.main()
