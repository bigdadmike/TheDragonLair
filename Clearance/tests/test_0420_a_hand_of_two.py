"""0.4.20 (Gandor, 12-28 14:13): the 96 deck cards in a fight. A hand of two, one a fight, spent until the next mission; what a card says is what it does."""
import json
import os
import random
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from clearance import hand, rules, sheet, world  # noqa: E402
from clearance.world import World  # noqa: E402


def in_a_fight(seed=4, cls='Courier', mi=0, style='thick', stars=1, level=None, hands=None):
    w = World(seed)
    for c in ('ring', 'style ' + style, 'dice sunny', 'name Ada Finch', 'class ' + cls, 'score auto'):
        w.act(c)
    for k in sheet.klass(cls)['Skills'][:2]:
        w.act('skill ' + k)
    for c in ('sign', 'envelope', 'begin'):
        w.act(c)
    while w.mi < mi:
        w.next_mission()
    for v in w.team:
        v['stars'], v['level'] = stars, level or v['level']
        w._sync_unlocked_cards(v)
    out = w.goto(next(k for k, x in w.mission['Scenes'].items() if x.get('Fight')))
    if hands:
        w.fight['hands'][w.team[0]['name']] = list(hands)
    w.said = out
    return w


def cmds(w):
    return [c for _, c in w.options()]


class Dealing(unittest.TestCase):
    def test_two_each_and_the_newest_first(self):
        w = in_a_fight()
        self.assertEqual({len(h) for h in w.fight['hands'].values()}, {2})
        for v in w.team:
            self.assertEqual([hand.cards()[c] is not None for c in w.hand_of(v)], [True, True])
        first = list(w.fight['hands']['Ada Finch'])
        self.assertIn('Each of you has two cards in hand.', ' '.join(w.said))
        w.next_mission()
        me = w.team[0]
        me['level'] = 2
        w._sync_unlocked_cards(me)
        again = w.goto(next(k for k, x in w.mission['Scenes'].items() if x.get('Fight')))
        self.assertEqual(w.fight['hands']['Ada Finch'], ['clr_cou_15', 'clr_cou_16'])      # what a new level brings is in the hand at once
        self.assertNotIn('Each of you has two cards in hand.', ' '.join(again))           # said once
        n = []
        for _ in range(4):
            w._deal_hands()
            n += w.fight['hands']['Ada Finch']
        self.assertEqual(set(n), set(w.deck_of(me)))                                       # in order: nobody waits for a die to see a card
        self.assertEqual(first, ['clr_cou_11', 'clr_cou_12'])

    def test_a_card_for_machines_waits_for_a_machine(self):
        for mi, want in ((0, True), (1, False)):
            w = in_a_fight(cls='Technician', mi=mi)
            seen = set()
            for _ in range(6):
                w._deal_hands()
                seen |= set(w.fight['hands']['Ada Finch'])
            self.assertEqual('clr_tec_11' in seen, want)
            self.assertIn('clr_tec_13', seen)

    def test_a_commendation_is_dealt_and_the_card_it_replaced_is_not(self):
        w = in_a_fight(stars=2)
        me = w.team[0]
        me['commendations'], me['swapped_cards'] = ['clr_com_02'], ['clr_cou_11']
        w._deal_hands()
        self.assertIn('clr_com_02', w.fight['hands']['Ada Finch'])
        self.assertNotIn('clr_cou_11', w.deck_of(me))

    def test_an_older_save_in_the_middle_of_a_fight_gets_a_hand(self):
        j = in_a_fight().to_json()
        for k in ('hands', 'played', 'guard'):
            del j['fight'][k]
        for v in j['team']:
            v.pop('deal', None)
        w = World.from_json(json.loads(json.dumps(j)))
        self.assertEqual({len(h) for h in w.fight['hands'].values()}, {2})


class Playing(unittest.TestCase):
    def test_one_a_fight_and_spent_for_the_mission(self):
        w = in_a_fight(hands=['clr_cou_13', 'clr_cou_12'])
        me = w.team[0]
        out = w.act('fight deck clr_cou_13')
        self.assertIn('FRAGILE', out[0])
        self.assertEqual(w._hero(), w.team[1])                                             # it was the turn
        self.assertEqual(w.hand_of(me), [])
        self.assertEqual(me['cards_down'], ['clr_cou_13'])
        for v in w.team[1:]:
            v['hp'] = v['max_hp'] = 99
        w.fight['acted'] = set()
        self.assertFalse([c for c in cmds(w) if c.startswith('fight deck')])
        self.assertEqual(w.act('fight deck clr_cou_12'), ['That card is not in the hand just now.'])
        w.next_mission()
        self.assertEqual(me['cards_down'], [])

    def test_at_whom_costs_nothing(self):
        w = in_a_fight(hands=['clr_cou_12', 'clr_cou_13'])
        before = w.dice.state()
        self.assertEqual(w.act('fight deck clr_cou_12'), ['Wrong Floor, Right Pace: at whom?'])
        self.assertEqual(cmds(w), ['fight deck clr_cou_12 0', 'fight deck clr_cou_12 1', 'fight deck clr_cou_12 2', 'fight deck back'])
        self.assertEqual([c['cmd'] for c in w.card_options()], cmds(w))
        w2 = World.from_json(json.loads(json.dumps(w.to_json())))                          # and it is kept like that
        self.assertEqual(cmds(w2), cmds(w))
        w.act('fight deck back')
        self.assertIn('fight hit 0', cmds(w))
        self.assertEqual(w.dice.state(), before)
        self.assertEqual(w._hero(), w.team[0])
        w.fight['foes'][0]['down'] = w.fight['foes'][1]['down'] = True
        self.assertNotIn('at whom', w.act('fight deck clr_cou_12')[0])                     # one left: nothing to ask

    def test_the_window_and_the_console_have_the_same_cards(self):
        for seed in range(30):
            r, w = random.Random(seed), in_a_fight(seed, r_class(seed), seed % 6, rules.STYLES[seed % 3], 1 + seed % 9, 1 + seed % 5)
            for _ in range(60):
                if not w.fight:
                    break
                self.assertEqual(cmds(w), [c['cmd'] for c in w.card_options() if c['playable']])
                w.act(r.choice([c for c in cmds(w) if c != 'fight run']))

    def test_what_a_foe_is_left_with(self):
        w = in_a_fight(cls='Archivist', hands=['clr_arc_15', 'clr_arc_11'])
        f = w.fight
        w.act('fight deck clr_arc_15 0')
        self.assertTrue(f['foes'][0]['worse'])
        f['acted'] = {1, 2, 3, 0}
        for v in w.team:
            v['hp'] = v['max_hp'] = 99
        out = [l for l in w.act('fight foes') if l.startswith('[ROLL] the senior')]
        self.assertIn('(of ', out[0])
        self.assertNotIn('worse', f['foes'][0])                                            # once

    def test_the_next_blow_says_where_its_help_comes_from(self):
        w = in_a_fight(cls='Lift Attendant', hands=['clr_lft_11', 'clr_lft_12'])
        plain = w._to_hit(w.team[1], w.fight['foes'][0])[0]
        w.act('fight deck clr_lft_11')
        self.assertEqual(w._to_hit(w.team[1], w.fight['foes'][0])[0], plain + 2)
        self.assertIn('Floor Announced', next(c for c in w.card_options() if c['cmd'] == 'fight hit 0')['detail'])
        out = w.act('fight hit 0')
        self.assertEqual(out[0], 'From Floor Announced: +2 to hit.')
        self.assertNotIn('next', w.fight)

    def test_a_card_stands_somebody_up_and_never_past_what_they_had(self):
        w = in_a_fight(cls='Caterer', mi=3, level=2, hands=['clr_cat_15', 'clr_cat_11'])
        w.team[2]['hp'], w.team[2]['down'] = 0, True
        w.act('fight deck clr_cat_15')
        self.assertFalse(w.team[2]['down'])
        self.assertTrue(0 < w.team[2]['hp'] <= w.team[2]['max_hp'])

    def test_no_card_that_would_do_nothing(self):
        w = in_a_fight(cls='Caterer', hands=['clr_cat_18', 'clr_cat_11'])
        c = next(c for c in w.card_options() if c['cmd'] == 'fight deck clr_cat_18')
        self.assertEqual((c['playable'], c['reason']), (False, 'Nobody is hurt yet'))
        w.team[1]['hp'] -= 3
        self.assertIn('fight deck clr_cat_18', cmds(w))

    def test_the_blow_that_does_not_count(self):
        w = in_a_fight(cls='Safety Steward', mi=3, stars=4, hands=['clr_saf_20', 'clr_saf_11'])
        w.act('fight deck clr_saf_20')
        w.fight['acted'], was = {0, 1, 2, 3}, sum(v['hp'] for v in w.team)
        w.fight['foes'] = w.fight['foes'][:1]
        w.dice.forced = [20, 20]
        out = ' '.join(w.act('fight foes'))
        self.assertIn('Zero Incidents Today: it does not count.', out)
        self.assertEqual(sum(v['hp'] for v in w.team), was)

    def test_your_own_dice_are_asked_for_by_name(self):
        w = in_a_fight(cls='Lift Attendant', mi=3, stars=4, hands=['clr_lft_19', 'clr_lft_12'])
        w.own_dice = True
        w.act('fight deck clr_lft_19')
        c, given = cmds(w)[0], []
        while w.wants(c, given):
            given.append(15)
        self.assertEqual(len(given), 2)                                                    # two dice, and both of them yours
        self.assertIn('(of 15 and 15)', ' '.join(w.act_with(c, given)))

    def test_all_ninety_six_are_played_and_each_is_kept(self):
        seen, all_of = set(), list(hand.cards())
        for seed in range(192):
            cls = world.ability_card_by_id(all_of[seed // 2])['class']
            cls = cls if cls in hand.OWN else r_class(seed)
            w = in_a_fight(seed, cls, (0, 2)[seed % 2], rules.STYLES[seed % 3], 4, 5, hands=[all_of[seed // 2], 'clr_com_01'])
            me = w.team[0]
            me['hp'] = 2
            w.team[1]['hp'], w.fight['played'][w.team[2]['name']] = 1, 1
            for cid in list(w.fight['hands'][me['name']]):
                w2 = World.from_json(json.loads(json.dumps(w.to_json())))
                if w2._no_use(cid, w2.team[0]):
                    continue
                out = w2.act('fight deck ' + cid)
                if w2.fight and w2.fight.get('ask'):
                    self.assertGreater(len(cmds(w2)), 2)
                    out = w2.act(cmds(w2)[0])
                self.assertTrue(out[0].startswith('The card ' + world.ability_card_by_id(cid)['name']), out[0])
                self.assertNotRegex(' '.join(out), r'[{}]|None')
                seen.add(cid)
                json.dumps(w2.to_json())
        self.assertEqual(seen, set(hand.cards()))


def r_class(seed):
    return [c['Name'] for c in sheet.book()['Classes']][seed % 8]


class Swapping(unittest.TestCase):
    def debrief(self):
        w = in_a_fight(cls='Technician', stars=2)
        w.fight, w.screen, w.scene = None, 'debrief', None
        w.team[0]['level'] = 2
        w._sync_unlocked_cards(w.team[0])
        for _ in range(4):
            if 'commend' not in cmds(w):
                w.act(cmds(w)[0])
        return w

    def test_you_say_which_card_goes(self):
        w = self.debrief()
        me = w.team[0]
        w.act('commend')
        w.act('commend pick clr_com_02')
        self.assertEqual(me['commendations'], [])                                          # nothing is spent yet
        self.assertEqual(cmds(w)[:-1], ['commend give ' + x for x in me['unlocked_cards']])
        self.assertEqual([c['cmd'] for c in w.card_options()], cmds(w))
        w = World.from_json(json.loads(json.dumps(w.to_json())))
        me = w.team[0]
        w.act('commend keep')
        self.assertIn('commend pick clr_com_02', cmds(w))
        w.act('commend pick clr_com_02')
        out = w.act('commend give clr_tec_12')
        self.assertIn('swaps the card Bypass Panel for the Commendation card Complimentary Umbrella', out[0])
        self.assertEqual((me['commendations'], me['swapped_cards']), (['clr_com_02'], ['clr_tec_12']))
        self.assertIsNone(w.deck_view)
        w.act('cards')
        c = next(c for c in w.card_options() if c['title'] == 'Bypass Panel')
        self.assertEqual((c['playable'], c['reason']), (False, 'Given for a Commendation'))
        self.assertNotIn('clr_tec_12', w.deck_of(me))


class Words(unittest.TestCase):
    def test_every_card_has_its_words_and_says_what_it_does(self):
        A = world.ability_cards()
        ids = {c['id'] for c in A['class_cards'] + A['commendation_cards']}
        self.assertEqual(ids, set(hand.cards()))
        for cid, C in hand.cards().items():
            cls = world.ability_card_by_id(cid)['class']
            v = sheet.make('Ada Finch', cls if cls in hand.OWN else 'Courier')
            for me in ('you', 'Ada Finch'):
                t = hand.says(cid, v, me)
                self.assertTrue(t.endswith('.') and 10 <= len(t) <= 190, (cid, t))
                self.assertNotRegex(t, r'[{}]|None|\ba [AEI]|!')
            self.assertIn('{who}', C['Do'])
            self.assertNotRegex(C['Do'], r'!|\b(he|she|his|her|him)\b|\u2014')

    def test_three_cards_as_the_book_has_them(self):
        g = world.ability_card_by_id
        self.assertTrue(g('clr_cat_15')['lost'] and g('clr_tec_18')['lost'])
        self.assertEqual((g('clr_mor_15')['name'], g('clr_mor_16')['name']), ('Post-Incident Pep', 'Morning Pep Talk'))

    def test_a_card_blow_is_not_a_spanner(self):
        for k in ('CardHit', 'CardMiss'):
            L = world.data('fight')[k]
            self.assertGreaterEqual(len(L), 6)
            self.assertFalse([x for x in L if 'weapon' in x.lower() or '!' in x])

    def test_the_folder_says_both(self):
        w = in_a_fight()
        c = w._expansion_card_entry(world.ability_card_by_id('clr_cou_12'), 'cards show clr_cou_12')
        self.assertEqual(c['here'], 'A blow, with +1 to hit.')
        self.assertIn('squares', c['top_text'])


if __name__ == '__main__':
    unittest.main()
