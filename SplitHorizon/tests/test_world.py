"""world.py - the runner's days. Ported by meaning from what the reference's Campaign, Console, Journal, Deck and
Skill checks say about the new day, insurance, the clinic, events, achievements and skills by use."""
import unittest

from helpers import DATA
from splithorizon import content, journal, rng, state, world, worldlog


class Base(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.game = content.load_content(DATA)

    def setUp(self):
        rng.init(31)
        self.s = state.new_state('days', 31, start_skills=self.game['SkillStart'])
        self.s['Rivals'] = worldlog.new_rivals(self.game)

    def entries(self, stat):
        return [e for e in self.s['Journal'] if e['Stat'] == stat or e['Stat'].startswith(stat + ':')]

    def to_day(self, day):
        """Days pass until the state is ON the given day (the last new_day's lines are returned)."""
        lines = []
        while self.s['Day'] < day:
            lines = world.new_day(self.s, self.game)
        return lines


class InsuranceTests(Base):
    def test_premium(self):
        s = self.s
        self.assertEqual([world.premium(s, t) for t in ('none', 'basic', 'standard', 'platinum', 'gold')], [0, 60, 150, 400, 0])
        s['Heat'], s['Flatlines'], s['Premium'] = 4, 2, 30
        self.assertEqual(world.premium(s, 'basic'), 60 + 20 + 50 + 30)
        self.assertEqual(world.premium(s), 0)
        s['Insurance'] = 'standard'
        self.assertEqual(world.premium(s), 150 + 100)

    def test_set_insurance(self):
        self.assertEqual(world.set_insurance(self.s, 'basic'), 'Cover set to basic. Premium 60 credits a week, taken every 7th day.')
        self.assertEqual(self.s['Insurance'], 'basic')
        self.assertIn('No such cover', world.set_insurance(self.s, 'gold'))
        self.assertEqual(self.s['Insurance'], 'basic')
        self.assertIn('Cover cancelled', world.set_insurance(self.s, 'none'))
        self.assertEqual(self.s['Insurance'], 'none')


class ClinicTests(Base):
    def test_without_cover_and_with_the_money(self):
        s = self.s
        journal.add_credits(s, 2000, 'test', 'a float')
        lines = world.clinic(s, self.game)
        self.assertEqual((s['Credits'], s['Debt'], s['Flatlines'], s['LastFlatlineDay'], s['Day'], s['Humanity']), (2400 - 1100, 0, 1, 1, 3, 96))
        self.assertIn('BRIGHTWATER> Welcome back. Neural interruption resolved. Bill: 1100. Your absent cover paid 0.', lines)
        self.assertIn('You pay 1100 on the way out.', lines)
        self.assertIn('Two days gone. The rent did not stop.', lines)
        self.assertTrue(any(line.startswith('ACHIEVEMENT  ') for line in lines))
        self.assertEqual([(e['Amount'], e['Kind'], e['Text']) for e in self.entries('credits')][-1], (-1100, 'clinic', 'clinic bill'))
        self.assertEqual(self.entries('humanity')[-1]['Text'], 'a flatline')

    def test_exactly_the_money_is_enough(self):
        s = self.s
        journal.add_credits(s, 700, 'test', 'to 1100 exactly')
        lines = world.clinic(s, self.game)
        self.assertEqual((s['Credits'], s['Debt']), (0, 0))
        self.assertIn('You pay 1100 on the way out.', lines)
        self.assertEqual(self.entries('debt'), [])

    def test_without_the_money_the_rest_is_debt(self):
        s = self.s
        lines = world.clinic(s, self.game)
        self.assertEqual((s['Credits'], s['Debt']), (0, 700))
        self.assertIn('You pay what you have. 700 goes on the account. Debt: 700. Interest is 5 percent a week.', lines)
        self.assertEqual((self.entries('credits')[-1]['Amount'], self.entries('debt')[-1]['Amount']), (-400, 700))

    def test_cover_pays_its_share(self):
        paid = {}
        for tier in ('basic', 'standard', 'platinum'):
            s = state.new_state('c', 1)
            s['Insurance'] = tier
            s['Act'] = 2
            journal.add_credits(s, 5000, 'test', 'a float')
            world.clinic(s, self.game)
            paid[tier] = 5400 - s['Credits']
        self.assertEqual(paid, {'basic': 650, 'standard': 195, 'platinum': 0})

    def test_a_dead_sector_takes_a_bought_program_never_a_starter(self):
        s = self.s
        s['Deck']['Owned'] += ['brk-2']
        s['Deck']['Loaded'] = ['brk-1', 'brk-2', 'scn-1']
        lines = world.clinic(s, self.game)
        self.assertIn('The deck came back with a dead sector. brk-2 is gone.', lines)
        self.assertEqual((s['Deck']['Loaded'], 'brk-2' in s['Deck']['Owned']), (['brk-1', 'scn-1'], False))
        lines = world.clinic(s, self.game)
        self.assertFalse(any('dead sector' in line for line in lines))
        covered = state.new_state('c', 1)
        covered['Insurance'] = 'standard'
        covered['Deck']['Owned'] += ['brk-2']
        covered['Deck']['Loaded'] = ['brk-2']
        world.clinic(covered, self.game)
        self.assertEqual(covered['Deck']['Loaded'], ['brk-2'])

    def test_the_third_flatline_marks_the_deck(self):
        s = self.s
        world.clinic(s, self.game); world.clinic(s, self.game)
        self.assertEqual((s['Deck']['Integrity'], s['Deck']['BaseIntegrity']), (5, 5))
        lines = world.clinic(s, self.game)
        self.assertIn('Something did not come back whole. Deck integrity -1, permanently.', lines)
        self.assertEqual((s['Deck']['Integrity'], s['Deck']['BaseIntegrity'], self.entries('deck')[-1]['Amount']), (4, 4, -1))
        world.clinic(s, self.game); world.clinic(s, self.game)
        self.assertEqual(s['Deck']['Integrity'], 3, 'never below 3')
        self.assertEqual(s['Achievements'].count('flatline'), 1)


class NewDayTests(Base):
    def test_an_ordinary_day(self):
        s = self.s
        before = rng.state()
        lines = world.new_day(s, self.game)
        self.assertEqual((s['Day'], s['Credits'], lines, rng.state()), (2, 400, [], before))
        self.assertEqual(len([r for r in s['WorldLog'] if r['Day'] == 2 and r['Kind'] == 'market']), 5)

    def test_billing_day_rent_and_heat(self):
        s = self.s
        journal.add_heat(s, 5, 'alarms')
        lines = self.to_day(7)
        self.assertEqual(lines, ['Rent 70.', 'Living (decent) 80.', 'Rig upkeep 50.'])      # the economy pass: a week of living and the rig too
        self.assertEqual((s['Credits'], s['Heat']), (200, 3))
        self.assertEqual([(e['Kind'], e['Amount'], e['Text']) for e in self.entries('credits')], [('rent', -70, 'the capsule, a week'), ('living', -80, 'decent living, a week'), ('upkeep', -50, 'the rig: power, cooling, licences')])
        self.assertEqual(self.entries('heat')[-1]['Text'], 'a week went by')
        s['Act'] = 3
        self.assertEqual(self.to_day(14)[:3], ['Rent 130.', 'Living (decent) 80.', 'Rig upkeep 150.'])

    def test_the_premium_is_taken_or_the_cover_lapses(self):
        s = self.s
        world.set_insurance(s, 'basic')
        lines = self.to_day(7)
        self.assertEqual(lines[0], 'Billing day. Brightwater took 60 for your basic cover.')
        self.assertEqual((s['Credits'], s['Insurance']), (400 - 60 - 70 - 80 - 50, 'basic'))
        journal.add_credits(s, -s['Credits'] + 10, 'test', 'down to ten')
        lines = self.to_day(14)
        self.assertEqual(lines[0], 'Billing day. You could not pay the premium. COVER LAPSED. Clause 19 applies to your continuity assets.')
        self.assertEqual((s['Insurance'], s['Humanity'], s['Credits'], self.entries('humanity')[-1]['Text']), ('none', 98, 0, 'the cover lapsed'))

    def test_exactly_the_premium_keeps_the_cover(self):
        s = self.s
        world.set_insurance(s, 'basic')
        self.to_day(6)
        journal.add_credits(s, -s['Credits'] + 60, 'test', 'down to the premium exactly')
        lines = self.to_day(7)
        self.assertEqual(lines[0], 'Billing day. Brightwater took 60 for your basic cover.')
        self.assertEqual(s['Insurance'], 'basic')

    def test_ten_thousand_exactly_is_rich(self):
        s = self.s
        journal.add_credits(s, 9999 - s['Credits'], 'test', 'one short')
        world.new_day(s, self.game)
        self.assertNotIn('rich', s['Achievements'])
        journal.add_credits(s, 1, 'test', 'the last one')
        world.new_day(s, self.game)
        self.assertEqual(s['Credits'], 10000)
        self.assertIn('rich', s['Achievements'])

    def test_debt_grows_and_a_big_debt_is_sold(self):
        s = self.s
        journal.add_debt(s, 701, 'the clinic')
        lines = self.to_day(7)
        self.assertIn('Debt interest 36. You owe 737. Type pay <amount> to pay it down.', lines)        # 5 percent of 701, rounded up
        self.assertEqual((self.entries('debt')[-1]['Amount'], self.entries('debt')[-1]['Text']), (36, 'a week of interest, 5 percent'))
        self.assertEqual(s['Standing']['washline'], 0)
        journal.add_debt(s, 3000, 'more')
        lines = self.to_day(14)
        self.assertIn('Your debt has been sold to a Washline collector. The Washline is not pleased to own it.', lines)
        self.assertEqual((s['Standing']['washline'], self.entries('standing')[-1]['Text']), (-5, 'your debt was sold to a collector'))

    def test_achievements_of_the_day(self):
        s = self.s
        s['Runs'] = 5
        self.to_day(9)
        self.assertNotIn('uptime', s['Achievements'])
        lines = self.to_day(10)                      # ten days since the last flatline (none: day 0), five runs
        self.assertEqual(len([l for l in lines if l.startswith('ACHIEVEMENT  ')]), 1)
        self.assertIn('uptime', s['Achievements'])
        journal.add_credits(s, 10000, 'test', 'rich')
        lines = world.new_day(s, self.game)
        self.assertIn('rich', s['Achievements'])
        self.assertEqual(world.unlock_achievement(s, self.game, 'rich'), [])
        self.assertEqual(world.unlock_achievement(s, self.game, 'no-such-one'), ['ACHIEVEMENT  no-such-one'])

    def test_sixty_days_and_every_number_is_booked(self):
        s = self.s
        world.set_insurance(s, 'standard')
        journal.add_debt(s, 500, 'the clinic')
        journal.add_heat(s, 9, 'alarms')
        for day in range(60):
            before = {'credits': s['Credits'], 'debt': s['Debt'], 'heat': s['Heat'], 'humanity': s['Humanity'], 'standing:washline': s['Standing']['washline']}
            count = len(s['Journal'])
            if day == 20:
                world.clinic(s, self.game)
            else:
                world.new_day(s, self.game)
            after = {'credits': s['Credits'], 'debt': s['Debt'], 'heat': s['Heat'], 'humanity': s['Humanity'], 'standing:washline': s['Standing']['washline']}
            for stat in after:
                booked = sum(e['Amount'] for e in s['Journal'][count:] if e['Stat'] == stat)
                self.assertEqual(after[stat] - before[stat], booked, (day, stat))
        self.assertFalse(any(e['Text'] == 'no reason given' for e in s['Journal']))
        self.assertEqual(state.check(s), [])


class EventTests(Base):
    def test_conditions(self):
        s = self.s
        self.assertTrue(world.event_condition(s, ''))
        self.assertFalse(world.event_condition(s, 'insured'))
        s['Insurance'] = 'basic'
        self.assertTrue(world.event_condition(s, 'insured'))
        s['Day'] = 12
        self.assertTrue(world.event_condition(s, 'day%7==5'))
        s['Day'] = 13
        self.assertFalse(world.event_condition(s, 'day%7==5'))
        s['Flags'].append('osric-account')
        self.assertEqual([world.event_condition(s, c) for c in ('flag:osric-account', 'flag:other', 'heat>=1', 'heat>=0', 'credits>=400', 'credits>=401', 'act>=1', 'act>=2', 'moon:full')],
                         [True, False, False, True, True, False, True, False, False])

    def test_every_condition_in_the_games_events_is_one_the_engine_reads(self):
        known = ('', 'insured', 'day%7==5')
        for event in [e for e in self.game['Events'] if not e.get('Fate')]:
            cond = event.get('Cond', '')
            self.assertTrue(cond in known or cond.split(':')[0] == 'flag' or cond.split('>=')[0] in ('heat', 'credits', 'act'), cond)

    def test_one_look_a_day_and_about_one_day_in_three(self):
        s = self.s
        fired = 0
        for day in range(2, 302):
            s['Day'] = day
            event = world.select_event(s, self.game['Events'])
            if event is not None:
                fired += 1
                self.assertIn(event['Id'], s['Events'])
                self.assertTrue(world.event_condition(s, event.get('Cond', '')))
            draws = rng.state()['Draws']
            self.assertIsNone(world.select_event(s, self.game['Events']))
            self.assertEqual(rng.state()['Draws'], draws)
        self.assertTrue(70 <= fired <= 135, fired)

    def test_an_event_does_not_come_back_until_the_list_runs_dry(self):
        s = self.s
        events = [{'Id': 'a', 'Weight': 1, 'Cond': ''}, {'Id': 'b', 'Weight': 1, 'Cond': ''}]
        seen = []
        day = 1
        while len(seen) < 2:
            day += 1
            s['Day'] = day
            event = world.select_event(s, events)
            if event:
                seen.append(event['Id'])
        self.assertEqual(sorted(seen), ['a', 'b'])
        dry = None
        while dry is None or s['Events']:
            day += 1
            s['Day'] = day
            dry = world.select_event(s, events) or 'looked'
            if s['Events'] == []:
                break
        self.assertEqual(s['Events'], [], 'when nothing is left the list starts over')
        self.assertIsNone(world.select_event(state.new_state('e', 1), []))

    def test_weight_and_condition_decide(self):
        events = [{'Id': 'never', 'Weight': 5, 'Cond': 'heat>=99'}, {'Id': 'zero', 'Weight': 0, 'Cond': ''}, {'Id': 'yes', 'Weight': 1, 'Cond': ''}]
        picked = set()
        for day in range(2, 80):
            s = state.new_state('e', day)
            s['Day'] = day
            event = world.select_event(s, events)
            if event:
                picked.add(event['Id'])
        self.assertEqual(picked, {'yes'})


class SkillUseTests(Base):
    def test_use_raises_a_skill_at_most_once_a_day_and_off_the_main_sequence(self):
        s = self.s
        draws = rng.state()
        ups = 0
        for day in range(1000, 1060):
            s['Day'] = day
            before = journal.skill_rank(s, 'negotiation')
            lines = [l for l in world.use_skill(s, self.game, 'negotiation', 'practice') if not l.startswith('[ROLL]')]
            mid = journal.skill_rank(s, 'negotiation')
            self.assertEqual(world.use_skill(s, self.game, 'negotiation', 'again the same day'), [])
            self.assertEqual(journal.skill_rank(s, 'negotiation'), mid)
            self.assertEqual(len(lines), mid - before)
            ups += mid - before
        self.assertTrue(4 <= ups <= 9, ups)
        self.assertEqual(rng.state(), draws)
        by_use = [e for e in s['Journal'] if e['Text'] == 'by use: practice']
        self.assertEqual(len(by_use), ups)

    def test_no_use_no_roll(self):
        s = self.s
        for day in range(1, 200):
            world.new_day(s, self.game)
        self.assertEqual(s['Skills'], self.game['SkillStart'], 'idle days raise nothing')

    def test_the_odds_are_the_data(self):
        def rises(start_rank, odds):
            game = dict(self.game, SkillUse=odds)
            count = 0
            for day in range(1, 401):
                s = state.new_state('u', 77, start_skills={'fencing': start_rank} if start_rank else None)
                s['Day'] = day
                count += len([l for l in world.use_skill(s, game, 'fencing', 'x') if not l.startswith('[ROLL]')])
            return count
        real = self.game['SkillUse']
        low, mid, high = rises(0, real), rises(5, real), rises(8, real)
        self.assertTrue(100 <= low <= 175, low)           # 34 in 100
        self.assertTrue(25 <= mid <= 75, mid)             # 12 in 100
        self.assertTrue(3 <= high <= 35, high)            # 4 in 100
        self.assertEqual(rises(7, real), rises(5, real), 'rank 7 is still the middle band')
        self.assertEqual(rises(0, {'BelowRank5': 0, 'Rank5To8': 100, 'AboveRank8': 100}), 0)
        self.assertEqual(rises(5, {'BelowRank5': 0, 'Rank5To8': 100, 'AboveRank8': 0}), 400)
        self.assertEqual(rises(9, {'BelowRank5': 0, 'Rank5To8': 0, 'AboveRank8': 100}), 400)
        self.assertEqual(rises(10, {'BelowRank5': 100, 'Rank5To8': 100, 'AboveRank8': 100}), 0)

    def test_a_skill_that_is_not_on_the_list(self):
        self.assertEqual(world.use_skill(self.s, self.game, 'whistling', 'x'), [])
        self.assertNotIn('whistling', self.s['SkillUsed'])

    def test_the_same_day_and_seed_give_the_same_answer(self):
        results = []
        for _ in range(2):
            s = state.new_state('u', 5)
            s['Day'] = 44
            results.append(world.use_skill(s, self.game, 'intrusion', 'x'))
        self.assertEqual(results[0], results[1])


if __name__ == '__main__':
    unittest.main()
