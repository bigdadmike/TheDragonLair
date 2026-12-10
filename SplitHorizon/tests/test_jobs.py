"""jobs.py - the board, the generated contracts, what a finished run pays, the sheet. Ported by meaning from the
reference's Test-SH.Campaign.ps1, Test-SH.Skill.ps1 (job pay) and Test-SH.Journal.ps1 (a session)."""
import unittest

from helpers import DATA  # noqa: F401
from splithorizon import console, jobs, journal, rng, state, system
from test_journal import Books

CONTENT = console.load_content()
CONTENT["Economy"] = dict(CONTENT["Economy"], Prep={"Days": []})        # these tests price a job, not the days after it (prep days: test_economy)
CORPS = [f for f in CONTENT['Factions'] if f.get('Kind') == 'corp']


def new_game(seed=9):
    rng.init(seed)
    return console.new_game(state.new_state('jobs', seed, start_skills=CONTENT['SkillStart']), CONTENT)


def summary(status='jackedout', success=True, loot=0, alarm=0, ticks=20, flatline=False):
    return {'Status': status, 'Success': success, 'Ticks': ticks, 'Alarm': alarm, 'Integrity': 5, 'Loot': loot, 'ObjectiveDone': success, 'Health': 3, 'Flatline': flatline}


JOB = {'Id': 'gen-x', 'Name': 'Test Office', 'Tier': 2, 'Faction': 'corvid', 'Payout': 1000, 'Brief': 'b', 'Generated': True}


class GeneratedSystemTests(unittest.TestCase):
    def test_every_generated_system_can_be_run(self):
        rng.init(1)
        seen_tiers, shortcuts, sides = set(), 0, set()
        for n in range(300):
            tier = 1 + n % 3
            made = jobs.generated_system(tier, CORPS[n % len(CORPS)], CONTENT['Ice'])
            self.assertEqual(system.check_template(made, CONTENT['Ice']), [], made['Id'])
            self.assertEqual(len(system.reachable(made)), len(made['Nodes']), 'every node can be reached')
            objectives = [node for node in made['Nodes'] if node['Objective']]
            self.assertEqual(len(objectives), 1)
            self.assertTrue(objectives[0]['IceId'] != '' and objectives[0]['Kind'] == 'DataStore', 'the objective is guarded')
            junctions = [node for node in made['Nodes'] if node['Kind'] in ('Junction', 'Security')]
            self.assertTrue(2 <= len(junctions) <= 2 + tier)
            loot = [node for node in made['Nodes'] if node['Loot'] > 0]
            self.assertTrue(1 <= len(loot) <= 2)
            self.assertTrue(all(40 * tier + 10 <= node['Loot'] <= 40 * tier + 60 and node['Loot'] % 10 == 0 for node in loot))
            self.assertTrue(250 * tier * tier <= made['Payout'] <= 250 * tier * tier + 300 and made['Payout'] % 50 == 0)
            self.assertEqual((made['Tier'], made['Entry'], made['Generated'], made['Faction']), (tier, 'n1', True, CORPS[n % len(CORPS)]['Id']))
            self.assertTrue(made['Name'].startswith(CORPS[n % len(CORPS)]['Name'] + ' '))
            self.assertEqual(made['Nodes'][0]['IceId'] != '', tier >= 2, 'from tier 2 the gateway is watched')
            for node in made['Nodes']:
                if node['IceId']:
                    record = next(i for i in CONTENT['Ice'] if i['Id'] == node['IceId'])
                    self.assertEqual(record['Tier'], tier)
                    self.assertTrue(record['Type'] != 'Black' or tier >= 3)
            seen_tiers.add(tier); sides.add(len(loot))
            shortcuts += len(made['Links']) - (len(made['Nodes']) - 1)
        self.assertEqual((seen_tiers, sides), ({1, 2, 3}, {1, 2}))
        self.assertGreater(shortcuts, 30, 'some systems have a second way in')


class BoardTests(unittest.TestCase):
    def test_the_board_of_a_day(self):
        game = new_game()
        s = game['State']
        before = rng.state()
        first = jobs.board(game)
        self.assertEqual(rng.state(), before, 'making the board does not move the player\'s dice')
        self.assertEqual([j['Id'] for j in first[:2]], ['sys-pawn', 'sys-freight'])
        self.assertEqual((len(first), [j['Tier'] for j in first[2:]]), (5, [1, 1, 1]), 'act 1: tier 1 only')
        self.assertIs(jobs.board(game)[2], first[2], 'kept for the day')
        other = new_game()
        self.assertEqual(jobs.board(other), first, 'the same seed and day: the same board')
        s['Day'] = 2
        second = jobs.board(game)
        self.assertNotEqual([j['Id'] for j in second[2:]], [j['Id'] for j in first[2:]])
        s['Flags'] = ['done:sys-pawn']; s['Unlocked'] = s['Unlocked'] + ['sys-clinic']; s['Act'] = 3; s['Day'] = 3
        third = jobs.board(game)
        self.assertEqual([j['Id'] for j in third[:2]], ['sys-freight', 'sys-clinic'], 'a story job is done once')
        tiers = set()
        for day in range(4, 40):
            s['Day'] = day
            tiers |= {j['Tier'] for j in jobs.board(game)[2:]}
        self.assertEqual(tiers, {1, 2, 3}, 'act 3 and later: contracts up to tier 3')

    def test_a_modules_open_encounter_is_first_on_the_board(self):
        game = new_game()
        s = game['State']
        s['Module'] = 'he'; s['OpenEncounters'] = ['he-e01|0']
        self.assertEqual(jobs.board(game)[0]['Encounter'], 'he-e01')
        self.assertEqual(len(jobs.board(game)), 6)


class PayTests(unittest.TestCase):
    def setUp(self):
        self.game = new_game()
        self.s = self.game['State']
        self.books = Books(self, self.s)

    def settle(self, result, job=None):
        return self.books.step(lambda: jobs.complete_job(self.game, result, dict(job or JOB)))

    def test_negotiation_raises_the_pay(self):
        s = self.s
        self.assertEqual(jobs.pay_with_negotiation(s, 1000), 1000)
        journal.add_skill(s, 'negotiation', 3, 'test')
        self.assertEqual((jobs.pay_with_negotiation(s, 1000), jobs.pay_with_negotiation(s, 333)), (1090, 362))
        journal.add_skill(s, 'negotiation', 7, 'test')
        self.assertEqual(jobs.pay_with_negotiation(s, 1000), 1300, '30 percent at most')

    def test_a_job_done(self):
        s = self.s
        lines = self.settle(summary(loot=100, alarm=4))
        self.assertIn('JOB DONE. Payout 1000.', lines)
        self.assertEqual((s['Credits'], s['Runs'], s['Wins'], s['CleanRuns'], s['Day']), (1400, 1, 1, 0, 2))       # the data (100) is in the bag for the fence now
        self.assertEqual((s['Xp'], s['Heat'], s['Standing']['corvid']), (60 * 2 + 20, 2, -8))
        self.assertEqual(s['Rep'], {'Street': 10, 'Reliability': 3, 'Notoriety': 4})
        self.assertIn('first-blood', s['Achievements']); self.assertNotIn('clean-ten', s['Achievements'])
        money = [e for e in s['Journal'] if e['Stat'] == 'credits'][-1]
        self.assertEqual((money['Amount'], money['Kind'], money['Text'], money['Day']), (1000, 'job', 'Test Office', 1))
        self.assertTrue(any(line.startswith('sYn3rgy> ') for line in lines), 'the companion has a line for it')
        self.assertTrue(any(line.startswith('LEVEL 2') for line in lines))

    def test_clean_rush_tier_three_and_the_noise_filter(self):
        s = self.s
        s['Rush'] = True
        lines = self.settle(summary(), dict(JOB, Tier=3))
        self.assertIn('JOB DONE. Payout 2300.', lines)
        self.assertEqual((s['Rush'], s['CleanRuns'], s['Heat']), (False, 1, 0))
        self.assertTrue({'clean-ten', 'tier3'} <= set(s['Achievements']))
        self.assertIn('JOB DONE. Payout 1000.', self.settle(summary(alarm=3)), 'rush is for one job')
        self.assertEqual(s['Heat'], 1, 'alarm 3 is heat 1')
        s['Deck']['Owned'].append('utl-2'); s['Deck']['Loaded'] = ['utl-2']
        self.settle(summary(alarm=1))
        self.assertEqual(s['Heat'], 1, 'the loaded utl-2 takes one heat off')
        self.settle(summary(alarm=4))
        self.assertEqual(s['Heat'], 2, 'one off, not two: alarm 4 is heat 2, less 1')

    def test_heat_is_a_third_of_the_alarm_rounded_up(self):
        for alarm, heat in ((0, 0), (1, 1), (3, 1), (4, 2), (10, 4)):
            game = new_game()
            jobs.complete_job(game, summary(alarm=alarm), dict(JOB))
            self.assertEqual(game['State']['Heat'], heat, alarm)

    def test_an_encounter_is_not_a_story_win_and_a_job_with_no_faction_costs_no_standing(self):
        s = self.s
        self.settle(summary(), {'Id': 'he-e01', 'Name': 'THE HOUSE EDGE', 'Tier': 1, 'Payout': 0, 'Brief': 'b', 'Encounter': 'he-e01'})
        self.assertEqual((s['Wins'], s['Runs'], s['Credits']), (0, 1, 400))
        self.assertEqual([e for e in s['Journal'] if e['Stat'].startswith('standing')], [])

    def test_out_early_traced_deck_failure_and_flatline(self):
        s = self.s
        lines = self.settle(summary(success=False, loot=60, alarm=2))
        self.assertIn('Out without the objective. No payout.', lines)
        self.assertEqual((s['Credits'], s['Wins'], s['Xp'], s['Heat'], s['Rep']['Reliability']), (400, 0, 10, 1, -2))       # data in the bag, not the bank
        lines = self.settle(summary(status='traced', success=False, loot=500))
        self.assertIn('TRACED. You pulled the plug with nothing. The client is not pleased. Heat +4.', lines)
        self.assertEqual((s['Credits'], s['Heat'], s['Xp'], s['Rep']['Reliability']), (400, 5, 25, -7))
        lines = self.settle(summary(status='deckfail', success=False, loot=500))
        self.assertIn('DECK FAILURE. Everything in the buffer is gone. The tech charges 200 to bring it back.', lines)
        self.assertEqual((s['Credits'], s['Flatlines']), (200, 0))
        self.assertEqual(s['Journal'][[e['Kind'] for e in s['Journal']].index('repair')]['Text'], 'deck brought back after a failure')
        day = s['Day']
        lines = self.settle(summary(status='deckfail', success=False, flatline=True))
        self.assertIn('WHITE LIGHT. A CEILING. The sound of a cheap monitor.', lines)
        self.assertEqual((s['Flatlines'], s['Credits'], s['Debt'], s['Day']), (1, 0, 900 + 45 + 70 + 80 + 50, day + 3), 'two days in the clinic and the day of the run; day 7 was billing day: 5 percent on 900, then rent, living and the rig it could not pay go on the debt')
        self.assertEqual(s['Runs'], 4)

    def test_reliability_has_a_floor(self):
        s = self.s
        s['Rep']['Reliability'] = -49
        self.settle(summary(status='traced', success=False))
        self.assertEqual(s['Rep']['Reliability'], -50)
        self.settle(summary(success=False))
        self.assertEqual(s['Rep']['Reliability'], -50)

    def test_the_acts(self):
        s = self.s
        cases = [(dict(Wins=1), 1), (dict(Wins=2), 2), (dict(Wins=9, Act=2), 2), (dict(Wins=2, Flags=['knows-clause19']), 3),
                 (dict(Wins=6, Act=3, Flags=['knows-clause19']), 3),
                 (dict(Wins=7, Act=3, Flags=['knows-clause19'], Scenes=['a3-nemesis']), 4),                 # SH-53: Act 4 waits for the nemesis
                 (dict(Wins=7, Act=3, Flags=['knows-clause19'], Scenes=['a3-juno'], Day=10, JunoDay=8), 3),  # ... not yet
                 (dict(Wins=7, Act=3, Flags=['knows-clause19'], Scenes=['a3-juno'], Day=16, JunoDay=8), 4),  # ... or 8 days after Juno (SH-74)
                 (dict(Wins=7, Act=3, Flags=['knows-clause19'], Scenes=[], Day=40, Act3Day=8), 3),           # SH-74: no Juno yet, Act 4 waits
                 (dict(Wins=10, Act=3, Flags=['knows-clause19'], Scenes=['a3-nemesis']), 4), (dict(Wins=10, Act=4, Flags=['knows-clause19']), 5),
                 (dict(Wins=0, Flags=['done:sys-vault']), 6), (dict(Wins=0, Flags=['ending']), 6)]
        for changes, act in cases:
            probe = dict(s, Act=1, Flags=[])
            probe.update(changes)
            self.assertEqual(jobs.act_for(probe), act, changes)
        s['Wins'] = 1
        self.settle(summary())
        self.assertEqual(s['Act'], 2, 'the second win opens act 2')
        s['Act'] = 5
        self.settle(summary())
        self.assertEqual(s['Act'], 5, 'an act never goes back')


class SheetTests(unittest.TestCase):
    def test_the_sheet_and_the_skills(self):
        game = new_game()
        s = game['State']
        lines = jobs.sheet(s, CONTENT)
        self.assertEqual(lines[0], 'jobs   level 1 (Weefle)   xp 0 / 100   act 1   day 1')
        self.assertEqual(lines[1], 'credits 400   debt 0   heat 0/20   humanity 100/100   cover none (0/week)')
        self.assertEqual(lines[2], 'deck street: memory 4, integrity 5, trace bonus +0, parts none')
        self.assertEqual(lines[3:5], ['implants: none', 'reputation: street 0   reliability 0   notoriety 0   city 0'])
        self.assertTrue(lines[6].startswith('standing: Aurelian Compute Unknown 0, '))        # line 5: satisfaction (the economy pass)
        self.assertEqual(lines[7:], ['record: runs 0, wins 0, clean 0, flatlines 0   achievements 0', 'skills: Intrusion 1, Streetwise 1, Endurance 1   points 0'])
        jobs.complete_job(game, summary(loot=50), dict(JOB))
        lines = jobs.sheet(s, CONTENT)
        self.assertIn('standing moved, the last three:', lines)
        self.assertIn('money, the last three (journal shows more):', lines)
        self.assertTrue(lines[0].startswith('jobs   level 2 (Weefle)   xp 130 / 300   act 1   day 2'))
        text = jobs.skills_text(s, CONTENT)
        self.assertEqual(text[0], CONTENT['Skills'][0]['Family'].upper())
        self.assertEqual(text[-2], 'Skill points: 1. train <skill> spends one (to rank 6; higher needs a trainer). Skills also rise by use.')
        self.assertEqual(len([t for t in text if t.startswith('  ')]), len(CONTENT['Skills']))
        self.assertEqual(jobs.skills_text(s, dict(CONTENT, Skills=[])), ['No skill list is loaded.'])


if __name__ == '__main__':
    unittest.main()
