"""NetRunner N9b (2026-12-01): a crew job pays its advance. Gandor 2026-11-30 21:18: "the ADVANCE and the skill use
apply to a crew job too; a bargain made is a bargain paid ... The rival and the stairs stay OFF crew jobs." A job
with Parts that pause it (the desk, the ward, the floor) used to return before all four door calls; now the two
ruled ones are done at the door, once, and the other two are left exactly as they were."""
import unittest

from helpers import ROOT  # noqa: F401  (puts the game on the path)
from splithorizon import console, contracts, crewjobs, jobs, meatside, moves, party, rivalrun, world

WHO = {'lobby': 'face', 'nightshift': 'gun', 'crossing': 'mage', 'convoy': 'rigger', 'gala': 'face', 'warehouse': 'gun'}


def start(role, seed=7):
    game, _ = console.start('michael', seed, role=role)
    k = 0
    while console.prompt(game) == 'choice' and k < 20:
        console.command(game, '1')
        k += 1
    return game


def offer(game, record_id):
    keep = crewjobs.rules(game['Content'])
    r = dict(keep)
    game['Content']['CrewJobs'] = r
    r['Chance'] = 100
    r['Jobs'] = [dict(j, Act=1) for j in keep['Jobs'] if j['Id'] == record_id]
    game['State']['Flags'] = list(game['State']['Flags']) + ['heist-offered-%d' % int(game['State']['Act'])]
    try:
        job = crewjobs.offer(game['State'], game['Content'])
    finally:
        game['Content']['CrewJobs'] = keep
    return job, next(n for n, j in enumerate(jobs.board(game), 1) if j['Id'] == job['Id'])


def play_parts(game):
    """The parts before the net, by the bots; your own part by the first move offered. Returns what was said."""
    said = []
    for _ in range(400):
        if game['Run'] is not None or not (game.get('Fight') or game.get('Desk') or game.get('Getaway') or game.get('Ritual')):
            break
        line = party.gun_step(game) if game.get('Fight') else party.bot_line(game)[1]
        if not line:
            line = moves.moves(game)['Moves'][0]['Command']
        said += console.command(game, line)
    return said


class Counted(unittest.TestCase):
    def setUp(self):
        self.calls = []
        self.real = (rivalrun.enter, meatside.arm, contracts.taken, world.use_skill)

        def enter(state, content, run, job):
            self.calls.append('enter')
            return self.real[0](state, content, run, job)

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

    def test_a_crew_job_whose_parts_pause_it_pays_at_the_door_once(self):
        for record_id in ('lobby', 'nightshift', 'crossing', 'gala', 'warehouse'):
            for seed in (2, 7):
                game = start(WHO[record_id], seed)
                state = game['State']
                job, n = offer(game, record_id)
                self.assertTrue(contracts.negotiable(job), 'a crew job can be bargained')
                console.command(game, 'terms %d advance' % n)
                owed = contracts.advance(state, game['Content'], job, int(job['Payout']))
                self.assertGreater(owed, 0)
                before = int(state['Credits'])
                self.calls.clear()
                out = [str(l) for l in console.command(game, 'take %d' % n)]
                where = '%s seed %d' % (record_id, seed)
                self.assertIsNone(game['Run'], where + ': the part comes first')
                self.assertEqual(self.calls, ['negotiation', 'taken'], where)
                self.assertEqual(out.count('ADVANCE: %d now, on the terms.' % owed), 1, where)
                self.assertEqual(int(state['Credits']), before + owed, where)
                self.assertEqual(state['SkillUsed'].get('negotiation'), int(state['Day']), where)
                self.assertEqual(state['AdvanceOn']['Paid'], owed)
                said = [str(l) for l in play_parts(game)]
                self.assertEqual(self.calls, ['negotiation', 'taken'], where + ': nothing a second time; no rival, no stairs (ruled OFF)')
                self.assertFalse([l for l in said if l.startswith('ADVANCE: ')], where)
                self.assertEqual(game['Run'] is not None, 'run' in job['Parts'], where)

    def test_the_advance_is_settled_at_the_end_of_a_job_with_no_net(self):
        game = start('face', 7)
        state = game['State']
        job, n = offer(game, 'gala')
        console.command(game, 'terms %d advance' % n)
        runs = int(state['Runs'])
        console.command(game, 'take %d' % n)
        self.assertIn('AdvanceOn', state)
        play_parts(game)
        self.assertEqual(int(state['Runs']), runs + 1, 'the part was the job, and it is over')
        self.assertNotIn('AdvanceOn', state, 'the advance was reckoned when the job was settled')

    def test_no_advance_terms_no_advance(self):
        game = start('face', 7)
        state = game['State']
        job, n = offer(game, 'lobby')
        before = int(state['Credits'])
        out = [str(l) for l in console.command(game, 'take %d' % n)]
        self.assertEqual(self.calls, ['negotiation', 'taken'])
        self.assertFalse([l for l in out if l.startswith('ADVANCE: ')])
        self.assertEqual(int(state['Credits']), before)
        self.assertNotIn('AdvanceOn', state)

    def test_a_crew_job_whose_parts_do_not_pause_it_is_as_it_was(self):
        game = start('rigger', 7)
        state = game['State']
        job, n = offer(game, 'convoy')
        console.command(game, 'terms %d advance' % n)
        before = int(state['Credits'])
        out = [str(l) for l in console.command(game, 'take %d' % n)]
        self.assertIsNotNone(game['Run'])
        self.assertEqual(sorted(self.calls), ['arm', 'enter', 'negotiation', 'taken'], 'each of the four once, as before N9b; not the two twice')
        self.assertEqual(len([l for l in out if l.startswith('ADVANCE: ')]), 1)
        self.assertEqual(int(state['Credits']), before + state['AdvanceOn']['Paid'])
        self.assertNotIn('DoorDone', game['Run'], 'the mark is used up')

    def test_a_board_job_is_as_it_was(self):
        game = start('decker', 7)
        n = next(i for i, j in enumerate(jobs.board(game), 1) if contracts.negotiable(j) and not j.get('Parts'))
        console.command(game, 'terms %d advance' % n)
        out = [str(l) for l in console.command(game, 'take %d' % n)]
        self.assertEqual(sorted(self.calls), ['arm', 'enter', 'negotiation', 'taken'])
        self.assertEqual(len([l for l in out if l.startswith('ADVANCE: ')]), 1)


if __name__ == '__main__':
    unittest.main()
