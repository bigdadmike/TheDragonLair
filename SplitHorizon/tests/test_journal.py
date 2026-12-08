"""journal.py - the doors. Ported by meaning from the reference's Journal (27), Faction (the F1/F2 half), Skill
(the door half) and Deck (the base half) checks. The first test is the rule itself, read from the source."""
import os
import re
import unittest

from helpers import DATA, PACKAGE
from splithorizon import content, factions, journal, state


def new_runner():
    return state.new_state('books', 7, start_skills={'intrusion': 1})


def numbers(s):
    out = {'credits': s['Credits'], 'debt': s['Debt'], 'heat': s['Heat'], 'humanity': s['Humanity'], 'xp': s['Xp'],
           'level': s['Level'], 'skillpoints': s['SkillPoints'],
           'deck:memory': s['Deck']['MemoryMax'], 'deck:integrity': s['Deck']['Integrity']}
    out.update({'standing:' + k: v for k, v in s['Standing'].items()})
    out.update({'skill:' + r['Id']: journal.skill_rank(s, r['Id']) for r in journal.skill_catalog()})
    return out


class Books:
    """Checks after every action that each number moved by exactly what the new journal entries say."""

    def __init__(self, case, s):
        self.case, self.s, self.steps, self.moved = case, s, 0, set()

    def step(self, action):
        before, count = numbers(self.s), len(self.s['Journal'])
        result = action()
        after, new = numbers(self.s), self.s['Journal'][count:]
        sums = {}
        for entry in new:
            sums[entry['Stat']] = sums.get(entry['Stat'], 0) + entry['Amount']
        for stat in after:
            self.case.assertEqual(after[stat] - before[stat], sums.get(stat, 0), 'unbooked %s' % stat)
            if after[stat] != before[stat]:
                self.moved.add(stat.split(':')[0])
        for stat in sums:
            self.case.assertIn(stat, after, 'an entry for a number nobody has: %s' % stat)
        if new:
            self.case.assertEqual(new[-1]['Balance'], self.s['Credits'])
        self.steps += 1
        return result


class TheRuleTests(unittest.TestCase):
    def test_only_the_journal_module_changes_the_runners_numbers(self):
        """A tripwire, not a proof: it reads the source for a direct assignment such as state['Credits'] = ...
        A write through another name (x = state['Standing']; x[f] = 1) would pass it. The Books check is the proof."""
        patterns = [
            r"\[['\"](Credits|Debt|Heat|Humanity|Xp|Level|SkillPoints)['\"]\]\s*(=|\+=|-=)(?!=)",
            r"\[['\"](Standing|Skills)['\"]\]\s*\[[^\]]+\]\s*(=|\+=|-=)(?!=)",
            r"\[['\"](BaseMemory|BaseIntegrity|MemoryMax|TraceBonus|Cooling)['\"]\]\s*(=|\+=|-=)(?!=)",
        ]
        strays = []
        for name in sorted(os.listdir(PACKAGE)):
            if not name.endswith('.py') or name == 'journal.py':
                continue
            with open(os.path.join(PACKAGE, name), encoding='utf-8') as handle:
                for number, line in enumerate(handle, 1):
                    if any(re.search(p, line) for p in patterns):
                        strays.append('%s:%d %s' % (name, number, line.strip()))
        self.assertEqual(strays, [], 'a number is assigned outside journal.py')

    def test_the_pattern_would_catch_a_stray(self):
        pattern = r"\[['\"](Credits|Debt|Heat|Humanity|Xp|Level|SkillPoints)['\"]\]\s*(=|\+=|-=)(?!=)"
        self.assertTrue(re.search(pattern, "state['Credits'] = 5"))
        self.assertTrue(re.search(pattern, 'state["Heat"] += 1'))
        self.assertFalse(re.search(pattern, "if state['Credits'] == 5:"))


class DoorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        content.load_content(DATA)

    def test_credits(self):
        s = new_runner()
        self.assertEqual(journal.add_credits(s, -30, 'buy', 'a thing'), -30)
        self.assertEqual(journal.add_credits(s, 0, 'job', 'nothing'), 0)
        self.assertEqual(journal.add_credits(s, -5000, 'rent', 'too much'), -370)
        entries = s['Journal']
        self.assertEqual(len(entries), 2)
        self.assertEqual(entries[0], {'Day': 1, 'Stat': 'credits', 'Amount': -30, 'Value': 370, 'Kind': 'buy', 'Text': 'a thing', 'Balance': 370})
        self.assertEqual((entries[1]['Amount'], entries[1]['Value'], s['Credits']), (-370, 0, 0))

    def test_debt(self):
        s = new_runner()
        self.assertEqual(journal.add_debt(s, 700, 'the clinic'), 700)
        self.assertEqual(journal.add_debt(s, -900, 'paid down'), -700)
        self.assertEqual(journal.add_debt(s, -5, 'nothing owed'), 0)
        self.assertEqual([(e['Stat'], e['Amount'], e['Value'], e['Text']) for e in s['Journal']], [('debt', 700, 700, 'the clinic'), ('debt', -700, 0, 'paid down')])

    def test_heat_and_humanity_book_what_really_moved(self):
        s = new_runner()
        journal.add_heat(s, 19, 'up'); journal.add_heat(s, 5, 'over'); journal.add_heat(s, 3, 'nothing')
        journal.add_humanity(s, -97, 'down'); journal.add_humanity(s, -9, 'under')
        got = [(e['Stat'], e['Amount'], e['Value'], e['Text']) for e in s['Journal']]
        self.assertEqual(got, [('heat', 19, 19, 'up'), ('heat', 1, 20, 'over'), ('humanity', -97, 3, 'down'), ('humanity', -3, 0, 'under')])
        self.assertTrue(all(e['Balance'] == 400 and e['Day'] == 1 for e in s['Journal']))

    def test_an_entry_without_a_reason_says_so(self):
        s = new_runner()
        journal.add_heat(s, 1)
        self.assertEqual(s['Journal'][-1]['Text'], 'no reason given')

    def test_the_journal_keeps_the_newest_400(self):
        s = new_runner()
        for index in range(430):
            journal.add_credits(s, 1, 'job', 'n%d' % index)
        self.assertEqual((len(s['Journal']), s['Journal'][-1]['Text'], s['Journal'][0]['Text'], s['Journal'][-1]['Value']), (400, 'n429', 'n30', 830))

    def test_a_gain_costs_half_with_the_rival(self):
        s = new_runner()
        self.assertEqual(journal.add_standing(s, 'commons', 10, 'a favour'), 10)
        self.assertEqual((s['Standing']['commons'], s['Standing']['corvid']), (10, -5))
        last = s['Journal'][-2:]
        self.assertEqual((last[0]['Stat'], last[0]['Amount'], last[1]['Stat'], last[1]['Amount'], last[1]['Text']),
                         ('standing:commons', 10, 'standing:corvid', -5, 'their rival gained: a favour'))
        journal.add_standing(s, 'commons', 1, 'small'); journal.add_standing(s, 'commons', 3, 'odd')
        self.assertEqual((s['Standing']['commons'], s['Standing']['corvid']), (14, -6))

    def test_a_loss_costs_nothing_and_the_rivals_loss_moves_nobody(self):
        s = new_runner()
        journal.add_standing(s, 'commons', -8, 'a loss')
        self.assertEqual((s['Standing']['commons'], s['Standing']['corvid']), (-8, 0))
        journal.add_standing(s, 'aurelian', 20, 'one way')
        self.assertEqual((s['Standing']['aurelian'], s['Standing']['tessellate']), (20, -10))

    def test_at_the_top_the_cost_is_half_of_what_really_moved(self):
        s = new_runner()
        journal.add_standing(s, 'washline', 98, 'up')
        before = s['Standing']['brightwater']
        self.assertEqual(journal.add_standing(s, 'washline', 10, 'over the top'), 2)
        self.assertEqual((s['Standing']['washline'], s['Standing']['brightwater']), (100, before - 1))
        journal.add_standing(s, 'washline', -500, 'floor')
        self.assertEqual(s['Standing']['washline'], -100)

    def test_a_faction_nobody_has_does_nothing(self):
        s = new_runner()
        self.assertEqual(journal.add_standing(s, 'nobody', 10, 'x'), 0)
        self.assertEqual(s['Journal'], [])

    def test_the_rank_ladder(self):
        edges = [(-100, 'Burned'), (-75, 'Burned'), (-74, 'Hunted'), (-40, 'Hunted'), (-39, 'Distrusted'), (-10, 'Distrusted'), (-9, 'Unknown'),
                 (0, 'Unknown'), (9, 'Unknown'), (10, 'Known'), (29, 'Known'), (30, 'Trusted'), (59, 'Trusted'), (60, 'Connected'), (84, 'Connected'), (85, 'Made'), (100, 'Made')]
        self.assertEqual([factions.rank_name(v) for v, _ in edges], [n for _, n in edges])
        self.assertEqual((factions.rank_index(name='Known'), factions.rank_index(name='Sideways'), factions.rank_index(standing=0)), (4, -1, 3))
        self.assertEqual([r['Name'] for r in factions.ranks()], ['Burned', 'Hunted', 'Distrusted', 'Unknown', 'Known', 'Trusted', 'Connected', 'Made'])
        pairs = {f: factions.rival_of(f) for f in state.FACTIONS}
        self.assertTrue(all(pairs[pairs[f]] == f and pairs[f] != f for f in pairs))

    def test_levels(self):
        self.assertEqual([journal.level_for_xp(x) for x in (0, 99, 100, 299, 300, 600, 1000, 78000, 10 ** 7)], [1, 1, 2, 2, 3, 4, 5, 20, 20])
        s = new_runner()
        lines = journal.add_xp(s, 300, 'a job')
        self.assertEqual((s['Xp'], s['Level'], s['SkillPoints'], len(lines)), (300, 3, 2, 2))
        self.assertEqual((s['Deck']['BaseIntegrity'], s['Deck']['Integrity'], s['Deck']['BaseMemory'], s['Deck']['MemoryMax']), (7, 7, 5, 5))
        self.assertIn('LEVEL 3: Weefle. Deck integrity +1, memory +1. A skill point.', lines)
        self.assertEqual(journal.add_xp(s, 0, 'nothing'), [])
        self.assertEqual(journal.add_xp(s, -50, 'never down'), [])
        self.assertEqual(s['Xp'], 300)
        self.assertEqual((journal.rank_title(1), journal.rank_title(4), journal.rank_title(20)), ('Weefle', 'Script Kid', 'Myth'))

    def test_the_deck_base_moves_the_total_with_it(self):
        s = new_runner()
        s['Deck']['MemoryMax'] = 6          # as if a part gave +2
        journal.add_deck_base(s, 'memory', 1, 'a story gift')
        journal.add_deck_base(s, 'integrity', -1, 'the clinic')
        self.assertEqual((s['Deck']['BaseMemory'], s['Deck']['MemoryMax'], s['Deck']['BaseIntegrity'], s['Deck']['Integrity']), (5, 7, 4, 4))
        self.assertEqual([(e['Stat'], e['Amount'], e['Value'], e['Text']) for e in s['Journal']], [('deck:memory', 1, 7, 'a story gift'), ('deck:integrity', -1, 4, 'the clinic')])
        self.assertEqual(journal.add_deck_base(s, 'memory', 0, 'nothing'), 0)

    def test_skills(self):
        s = new_runner()
        self.assertEqual((journal.skill_rank(s, 'intrusion'), journal.skill_rank(s, 'negotiation')), (1, 0))
        self.assertEqual(journal.add_skill(s, 'negotiation', 2, 'a test'), ['Negotiation is now rank 2.'])
        self.assertEqual(s['Journal'][-1], {'Day': 1, 'Stat': 'skill:negotiation', 'Amount': 2, 'Value': 2, 'Kind': 'skill', 'Text': 'a test', 'Balance': 400})
        journal.add_skill(s, 'negotiation', 20, 'over')
        self.assertEqual(journal.skill_rank(s, 'negotiation'), 10)
        self.assertEqual(journal.add_skill(s, 'negotiation', 1, 'nothing'), [])
        journal.add_skill(s, 'negotiation', -50, 'under')
        self.assertEqual(journal.skill_rank(s, 'negotiation'), 0)
        self.assertEqual(journal.add_skill(s, 'whistling', 1, 'x'), [])
        self.assertNotIn('whistling', s['Skills'])

    def test_training(self):
        s = new_runner()
        self.assertIn('no skill point', journal.spend_skill_point(s, 'negotiation')[0])
        journal.add_xp(s, 100, 'a level')
        self.assertEqual(journal.spend_skill_point(s, 'Negotiation'), ['Negotiation is now rank 1.'])
        self.assertEqual((s['SkillPoints'], s['Journal'][-1]['Text']), (0, 'a skill point'))
        journal.add_xp(s, 5000, 'levels')
        points = s['SkillPoints']
        journal.add_skill(s, 'negotiation', 5, 'to six')
        self.assertIn('need a trainer', journal.spend_skill_point(s, 'negotiation')[0])
        self.assertIn('no such skill', journal.spend_skill_point(s, 'whistling')[0])
        self.assertEqual(s['SkillPoints'], points)

    def test_a_session_where_everything_moves_and_every_move_is_booked(self):
        s = new_runner()
        books = Books(self, s)
        actions = [
            lambda: journal.add_credits(s, 2000, 'job', 'Delta Pawn and Loan'), lambda: journal.add_credits(s, -600, 'buy', 'program brk-2'),
            lambda: journal.add_xp(s, 250, 'job done'), lambda: journal.add_heat(s, 3, 'alarms'), lambda: journal.add_heat(s, -9, 'a week went by'),
            lambda: journal.add_standing(s, 'corvid', -4, 'you ran Corvid'), lambda: journal.add_standing(s, 'commons', 9, 'a favour'),
            lambda: journal.add_standing(s, 'washline', 200, 'a legend'), lambda: journal.add_humanity(s, -12, 'implant'),
            lambda: journal.add_humanity(s, 50, 'rest'), lambda: journal.add_skill(s, 'intrusion', 1, 'by use'),
            lambda: journal.spend_skill_point(s, 'fencing'), lambda: journal.add_deck_base(s, 'integrity', -1, 'the clinic'),
            lambda: journal.add_credits(s, -99999, 'clinic', 'all you had'), lambda: journal.add_xp(s, 4000, 'a long night'),
        ]
        for day, action in enumerate(actions, 1):
            s['Day'] = day
            books.step(action)
        self.assertEqual(books.steps, 15)
        self.assertEqual(books.moved, {'credits', 'heat', 'humanity', 'xp', 'level', 'skillpoints', 'standing', 'skill', 'deck'})
        self.assertFalse(any(e['Text'] == 'no reason given' for e in s['Journal']))
        self.assertEqual(state.check(s), [])

    def test_reading_the_journal(self):
        s = new_runner()
        self.assertIn('empty', journal.text(s)[0])
        journal.add_credits(s, -30, 'buy', 'a thing'); journal.add_heat(s, 2, 'alarms'); journal.add_standing(s, 'commons', 10, 'a favour')
        for index in range(12):
            journal.add_credits(s, 1, 'job', 'n%d' % index)
        self.assertEqual(len(journal.text(s)), 10)
        four = journal.text(s, 4)
        self.assertEqual(len(four), 4)
        self.assertRegex(four[-1], r'day\s+1\s+job\s+\+1\s+=\s+382\s+n11')
        money = journal.text(s, 50, 'money')
        self.assertEqual(len(money), 13)
        self.assertIn('-30', money[0])
        standing = journal.text(s, 50, 'standing')
        self.assertEqual(len(standing), 2)
        self.assertTrue(all('standing:' in line for line in standing))
        self.assertIn('alarms', journal.text(s, 5, 'heat')[0])
        self.assertIn('Nothing of that kind', journal.text(s, 5, 'humanity')[0])


if __name__ == '__main__':
    unittest.main()
