"""Duet, 1.9.66: GEM-506 (saves), GEM-507 (lost turns and stuck fights), GEM-508 (free XP, free goods, rewards that repeat), and
gear that wears only when it was used (Gandor s13.2). Each of these failed on 1.9.65."""
import copy
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from ashfall import barter, chargen, fight, game, gm, pulse, rng, rules, saves, wear  # noqa: E402
from tools import repeat_rewards  # noqa: E402


def table(name='Rook', role='warden', seed=3, start='hollow:square', party=1, ident='p1'):
    rng.init(seed)
    st, _ = game.new_game(chargen.quick('changed', role, 'pit', name, ident), seed=seed, tutor=False, start=start)
    for n in range(1, party):
        c = chargen.quick('pure', 'rover', 'vault', 'Mate%d' % n, 'm%d' % n)
        c['Bot'] = True
        st['Party'].append(c)
    return st


def write_old(state, folder, f, when=None):
    """A save the way 1.9.65 wrote it: the bare game."""
    p = os.path.join(folder, f)
    game.save(state, p)
    if when:
        os.utime(p, (when, when))
    return p


def press(st, words):
    """Take the reply that starts with these words."""
    cmd = next(c for label, c in game.options(st) if words in label)
    return game.command(st, cmd)


class Saves(unittest.TestCase):
    def setUp(self):
        self.box = tempfile.TemporaryDirectory()
        self.addCleanup(self.box.cleanup)
        self.dir = self.box.name
        self.shelf = saves.Shelf(self.dir)

    def test_a_new_wanderer_never_writes_over_the_old_one(self):
        old = table('Rook')
        old['Party'][0]['Xp'] = 5000
        self.shelf.keep(old, 'auto')
        self.shelf.keep(table('Wren', seed=4), 'auto')
        names = {self.shelf.open(i.slot)[0]['Party'][0]['Name']: self.shelf.open(i.slot)[0]['Party'][0].get('Xp') for i in self.shelf.list()}
        self.assertEqual(names['Rook'], 5000)
        self.assertIn('Wren', names)

    def test_two_wanderers_of_one_name_have_a_save_each(self):
        a, b = table('Rook', seed=3), table('Rook', seed=9)
        a['Day'], b['Day'] = 11, 22
        for st in (a, b):
            for kind in ('keep', 'quick', 'auto'):
                self.shelf.keep(st, kind)
        self.assertNotEqual(a['Slot'], b['Slot'])
        self.assertEqual(sorted(self.shelf.open(i.slot)[0]['Day'] for i in self.shelf.list()), [11] * 3 + [22] * 3)

    def test_continue_opens_the_newest_and_names_it(self):
        t = [100.0]
        self.shelf.kit.clock = lambda: t[0]
        st = table()
        self.shelf.keep(st, 'auto')
        t[0], st['Day'] = 200.0, 7
        self.shelf.keep(st, 'quick')                            # a quick save made after the autosave
        self.assertIn('Rook, level 1, day 7, ', self.shelf.newest().label)
        self.assertEqual(self.shelf.carry_on()[0]['Day'], 7)

    def test_a_damaged_save_says_so_and_the_one_before_it_opens(self):
        st = table()
        self.shelf.keep(st, 'auto')
        st['Day'] = 9
        info = self.shelf.keep(st, 'auto')
        with open(info.path, 'w', encoding='utf-8') as h:
            h.write('{"Party": [')
        back, got = self.shelf.carry_on()
        self.assertEqual(back['Day'], 1)
        self.assertTrue(got.why)
        os.replace(info.path + '.bak', info.path + '.gone')
        with self.assertRaises(saves.SaveRefused):
            self.shelf.carry_on()
        self.assertEqual([f for f, _ in self.shelf.damaged()], [os.path.basename(info.path)])
        self.assertTrue(os.path.exists(info.path), 'it is kept')

    def test_a_bad_save_never_touches_the_running_game(self):
        rng.init(5)
        before = rng.state()
        good = saves.state_of(table())
        rng.init(5)
        for spoil in ({'Party': []}, {'Party': 'x'}, {'Scene': 'nowhere-at-all'}, {'Module': 'nope'}, {'Seed': None}, {'Draws': -4}, {'Flags': 3},
                      {'Fight': {'Status': 'on'}}, {'Pending': [3]}, {'Day': 'two'}):
            with self.assertRaises(saves.SaveRefused, msg=str(spoil)):
                saves.game_from(dict(copy.deepcopy(good), **spoil))
            self.assertEqual(rng.state(), before)
        for junk in (None, [], 'x', {}, {'Party': [{}], 'Scene': 'x'}):
            with self.assertRaises(saves.SaveRefused):
                saves.game_from(junk)

    def test_a_save_that_cannot_be_written_says_so(self):
        blocked = os.path.join(self.dir, 'file')
        with open(blocked, 'w') as h:
            h.write('x')
        with self.assertRaises(saves.SaveRefused) as no:
            saves.Shelf(blocked).keep(table())
        self.assertIn('could not be saved', str(no.exception))

    def test_the_game_goes_on_just_the_same_after_a_load(self):
        st = table(start='tut:hounds', party=2)
        self.shelf.keep(st)
        def play(s):
            said = []
            for _ in range(60):
                ops = game.options(s)
                said += game.command(s, ops[len(said) % len(ops)][1])
            return said, rng.state()
        first = play(st)
        back, _ = self.shelf.open(self.shelf.newest().slot)
        saves.start_dice(back)
        self.assertEqual(play(back), first)

    def test_the_saves_of_1965_join_the_list_and_keep_their_day(self):
        st = table('Rook')
        st['Party'][0]['Xp'] = 77
        for f, day, when in (('Rook.json', 3, 1000), ('autosave.json', 5, 3000), ('quicksave.json', 4, 2000)):
            st['Day'] = day
            write_old(st, self.dir, f, when)
        with open(os.path.join(self.dir, 'Broken.json'), 'w') as h:
            h.write('{')
        got = self.shelf.list()
        self.assertEqual([(self.shelf.open(i.slot)[0]['Day'], i.saved_at) for i in got], [(5, 3000), (4, 2000), (3, 1000)])
        self.assertEqual([self.shelf.split(i.slot)[1] for i in got], ['auto', 'quick', 'keep'])
        self.assertEqual(len({self.shelf.split(i.slot)[0] for i in got}), 1, 'one wanderer')
        self.assertTrue(os.path.exists(os.path.join(self.dir, 'Rook.json.pre-savekit')), 'the old file is kept')
        self.assertEqual([f for f, _ in self.shelf.damaged()], ['Broken.json'])
        self.assertEqual(len(self.shelf.list()), 3, 'and they join it once')

    def test_a_file_from_elsewhere_is_a_wanderer_of_its_own(self):
        st = table()
        self.shelf.keep(st)
        with tempfile.TemporaryDirectory() as far:
            p = write_old(st, far, 'Ashfall-save.json')
            other = self.shelf.open_file(p)
            with open(p, encoding='utf-8') as h:
                bare = json.load(h)
            with open(p, 'w', encoding='utf-8') as h:           # the browser copy's file
                json.dump({'State': bare, 'Diff': 'normal'}, h)
            self.assertEqual(self.shelf.open_file(p)['Party'], other['Party'])
        self.shelf.keep(other)
        self.assertNotEqual(other['Slot'], st['Slot'])
        self.assertEqual(len(self.shelf.list()), 2)
        self.assertEqual(self.shelf.open_file(self.shelf.kit.path(st['Slot']))['Slot'], st['Slot'])

    def test_any_name_can_be_saved(self):
        for name in ('Auto', 'Automaton 9', 'quick', '...', 'Zoë', 'A' * 90, 'CON', '../../x'):
            st = table(name)
            for kind in ('keep', 'quick', 'auto'):
                self.shelf.keep(st, kind)
            for kind in ('keep', 'quick', 'auto'):
                self.assertEqual(self.shelf.split(self.shelf.slot(st['Slot'], kind)), (st['Slot'], kind))
                self.assertEqual(self.shelf.open(self.shelf.slot(st['Slot'], kind))[0]['Party'][0]['Name'], st['Party'][0]['Name'])


class Fights(unittest.TestCase):
    def stable(self, party=2):
        st = table(party=party)
        hero = st['Party'][0]
        hero['Hp']['cur'] = 0
        hero['Stable'] = True
        return st, hero

    def test_stabilised_then_won_then_the_next_fight_and_that_fighter_acts(self):
        st, hero = self.stable()
        fight.new_fight(st, [['hound', 1]] if rules.get('Creatures', 'hound') else [[rules.content()['Creatures'][0]['Id'], 1]])
        self.assertTrue(hero.get('Stable'), 'still down when it starts')
        st['FightNext'] = {'Win': 'hollow:square'}
        for x in st['Fight']['Foes']:
            x['Hp'] = 0
        game._fight_end(st)
        self.assertEqual(hero['Hp']['cur'], 1)
        hero['Stable'] = True                                   # as a save from 1.9.65 has it
        st['Party'] = [hero]
        fight.new_fight(st, [[rules.content()['Creatures'][0]['Id'], 1]])
        hero['Hp']['cur'] = hero['Hp']['max'] = 500
        fight.start_turns(st)
        self.assertEqual(fight.current(st), hero['Id'])
        self.assertTrue(game.options(st))

    def test_healed_in_the_fight_and_back_in_it(self):
        st, hero = self.stable()
        fight._heal(hero, 5, 'Stim')
        self.assertNotIn('Stable', hero)

    def test_a_save_made_inside_a_stuck_fight_is_mended(self):
        st = table()
        hero = st['Party'][0]
        fight.new_fight(st, [[rules.content()['Creatures'][0]['Id'], 2]])
        f = st['Fight']
        hero['Stable'] = True
        f['Turn'] = next(i for i, who in enumerate(f['Order']) if who != hero['Id'])
        self.assertEqual(game.options(st), [], 'no replies at all')
        back = saves.game_from(saves.state_of(st))
        self.assertEqual(fight.current(back), hero['Id'])
        self.assertTrue(game.options(back))
        draws = rng.state()
        game.command(back, 'attack 0 %s' % back['Fight']['Foes'][0]['Id'])
        self.assertGreater(rng.state()['Draws'], draws['Draws'])

    def test_a_companions_turn_is_the_only_one_a_bot_is_offered(self):
        st = table(party=2)
        fight.new_fight(st, [[rules.content()['Creatures'][0]['Id'], 1]])
        for i, who in enumerate(st['Fight']['Order']):
            st['Fight']['Turn'] = i
            m = fight.member(st, who)
            if m:
                self.assertEqual([c for _, c in game.options(st)] == ['bot'], bool(m.get('Bot')), who)

    def test_an_aimed_shot_and_a_held_one_spend_a_charge(self):
        gun = next(i for i in rules.content()['Items'] if i.get('Charges') and i.get('Kind') == 'weapon')
        for how in ('aim legs 0 %s', 'watch'):
            st = table(role='rover', start='tut:hounds')
            c = st['Party'][0]
            chargen.add_item(c, gun['Id'], 1)
            c['Equipped']['weapon'] = gun['Id']
            c['Hp'] = {'cur': 900, 'max': 900}
            fight.new_fight(st, [[rules.content()['Creatures'][0]['Id'], 1]])
            st['Fight']['Turn'] = st['Fight']['Order'].index(c['Id'])
            x = st['Fight']['Foes'][0]
            x['Hp'] = x['Max'] = 900
            before = c.get('Charges', {}).get(gun['Id'], gun['Charges'])
            fight.act(st, how % x['Id'] if '%' in how else how)
            self.assertEqual(c['Charges'][gun['Id']], before - 1, how)


class Rewards(unittest.TestCase):
    def test_lend_a_hand_once_a_day_in_each_town(self):
        st = table()
        t = pulse.state_of(st, 'hollow')
        t['Crisis'] = None
        def visit(town):
            pulse.state_of(st, town)['Crisis'] = None
            return game.goto(st, 'gm:' + pulse.scene(st, town, town, 'hollow:square'))
        visit('hollow')
        xp = st['Party'][0].get('Xp', 0)
        press(st, 'Lend a hand')
        press(st, 'Back')
        got = st['Party'][0]['Xp']
        self.assertGreater(got, xp)
        visit('hollow')
        self.assertFalse([l for l, _ in game.options(st) if 'Lend a hand' in l])
        visit('salt')
        self.assertTrue([l for l, _ in game.options(st) if 'Lend a hand' in l], 'another town')
        st['Day'] += 1
        visit('hollow')
        self.assertTrue([l for l, _ in game.options(st) if 'Lend a hand' in l], 'another day')

    def test_no_shop_pays_what_it_asks_for_a_thing_it_stocks(self):
        st = table()
        for sid, sh in barter.shops().items():
            if not isinstance(sh, dict):
                continue
            barter.open_shop(st, sid)
            for deal in (-20, 0, 20, 35):
                st['Shop']['Deal'] = deal
                for k in sh['Stock']:
                    self.assertLess(barter.price_sell(st, k), barter.price_buy(st, k), (sid, k, deal))

    def test_the_lore_keepers_pay_once(self):
        st = table()
        for seed in range(400):
            rng.init(seed)
            gm.settlement(st, 'ruins', None, 'hollow:square')
            sc = gm.scenes(st)
            ask = [i for i, c in enumerate(sc['e-v-in']['Choices']) if c['Text'].startswith('Ask the lore-keepers')]
            if ask:
                break
        self.assertTrue(ask)
        st['Module'], st['Scene'] = 'gm', 'e-v-in'
        self.assertTrue(game.shows(st, sc['e-v-in']['Choices'][ask[0]]))
        st['Scene'] = 'e-v-lore'
        game.command(st, game.options(st)[0][1])
        self.assertGreater(st['Party'][0]['Xp'], 0)
        self.assertEqual(st['Scene'], 'e-v-in')
        self.assertFalse(game.shows(st, sc['e-v-in']['Choices'][ask[0]]))

    def test_every_story_reward_pays_once(self):
        n, same, later, never = repeat_rewards.run()
        self.assertGreater(n, 5000)
        self.assertEqual(same, [])
        self.assertEqual(never, [])
        self.assertEqual([w for w in later if not repeat_rewards.why(w)], [], 'each one left has a reason')

    def test_the_second_time_the_story_still_goes_on(self):
        st = table()
        do = {'xp': 80, 'give': {'Medi-cube': 1}, 'flag': 'x-seen', 'hp': -1, 'take': {'Water': 1}}
        c = {'Text': 'Take it.'}
        game.effects(st, game.first_time(st, 'hollow', 'square', c, 'Do', do))
        st['Flags'].remove('x-seen')
        me = copy.deepcopy(st['Party'][0])
        lines = game.effects(st, game.first_time(st, 'hollow', 'square', c, 'Do', do))
        self.assertIn(game.HAD, lines)
        self.assertIn('x-seen', st['Flags'])
        now = st['Party'][0]
        self.assertEqual((now['Xp'], now['Inventory'], now['Hp']['cur']), (me['Xp'], me['Inventory'], me['Hp']['cur'] - 1))
        self.assertEqual(do['xp'], 80, 'the module itself is not changed')
        json.dumps(st['Had'])

    def test_one_prize_offered_by_two_replies_is_one_reward(self):
        st = table()
        for i in range(2):                                      # "Keep it. Walk the ring again." and "Keep it. Back to the hub."
            st['Module'], st['Scene'] = 'seams', 'seams-ev-10'
            game._choose(st, i)
        self.assertEqual(st['Party'][0]['Xp'], 120)

    def test_a_new_one_is_not_as_broken_as_the_old_one(self):
        st = table()
        c = st['Party'][0]
        sid, k = next((s, k) for s, sh in barter.shops().items() if isinstance(sh, dict) for k in sh['Stock'] if (rules.item(k) or {}).get('Kind') == 'weapon')
        barter.open_shop(st, sid)
        c['Wear'] = {k: 'BROKEN'}
        chargen.add_item(c, 'Scrap', 5000)
        self.assertTrue(barter.buy(st, c, k)[0].startswith('Bought'))
        self.assertEqual(wear.cond(c, k), 'GOOD')


class WornByUse(unittest.TestCase):
    def fought(self, do):
        st = table(start='tut:hounds', party=2)
        fight.new_fight(st, [[rules.content()['Creatures'][0]['Id'], 1]])
        hero = st['Party'][0]
        st['Fight']['Turn'] = st['Fight']['Order'].index(hero['Id'])
        for c in st['Party']:
            c['Hp'] = {'cur': 900, 'max': 900}
        x = st['Fight']['Foes'][0]
        x['Hp'] = x['Max'] = 900
        do(st, hero, x)
        real = rng.randint
        rng.randint = lambda a, b: 1                            # every die that is thrown for wear comes up
        try:
            lines = wear.after_fight(st)
        finally:
            rng.randint = real
        self.assertFalse(any('Fought' in c for c in st['Party']))
        return hero, lines

    def test_a_talk_wears_nothing(self):
        self.assertEqual(self.fought(lambda st, hero, x: None)[1], [])

    def test_a_blow_wears_the_weapon_and_being_attacked_the_armour(self):
        real = fight._after_party_turn
        fight._after_party_turn = lambda state: []
        try:
            hero, lines = self.fought(lambda st, hero, x: fight.act(st, 'attack 0 %s' % x['Id']))
            self.assertEqual(lines, ["%s's %s is worn now." % (hero['Name'], hero['Equipped']['weapon'])])
        finally:
            fight._after_party_turn = real
        hero, lines = self.fought(lambda st, hero, x: (st['Party'].__delitem__(slice(1, None)), fight._foe_turn(st, x)))
        self.assertEqual(lines, ["%s's %s is worn now." % (hero['Name'], hero['Equipped']['armor'])])


if __name__ == '__main__':
    unittest.main()
