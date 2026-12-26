import json
import os
import random
import tempfile
import unittest

from starfall import career, commissions, core, dice, game, rng, sector, ship, shipfight, trade
from tools import soak


def fresh(seed=3, bot_turns=0):
    return soak.play(seed, bot_turns, 'trader') if bot_turns else game.new_game(seed)


def through_creation(seed=3):
    s = game.new_game(seed)
    R = random.Random(seed)
    n = 0
    while s['Screen'] in ('create', 'scene', 'arrive') and n < 400:
        game.command(s, R.choice(game.view(s)['Options'])['Cmd'])
        n += 1
    return s


class Creation(unittest.TestCase):
    def test_every_seed_makes_a_captain_with_a_ship(self):
        for seed in range(1, 40):
            s = through_creation(seed)
            self.assertIn(s['Screen'], ('port', 'portcard'), 'in port (a port card may be on the table: Gandor 18:15 4)')
            self.assertTrue(s['Pc']['Name'] and s['Ship']['Name'])
            self.assertTrue(all(2 <= v <= 15 for v in s['Pc']['Abilities'].values()))
            self.assertGreaterEqual(len(s['Pc']['Terms']), 1)

    def test_creation_cannot_kill(self):
        for seed in range(1, 60):
            s = through_creation(seed)
            self.assertNotEqual(s['Screen'], 'over')

    def test_typed_name_is_kept(self):
        s = game.new_game(1)
        game.command(s, 'name:Michael King')
        self.assertEqual(s['Pc']['Name'], 'Michael King')

    def test_shares_cut_the_loan(self):
        s = through_creation(5)
        self.assertLessEqual(s['Ship']['Balance'], 400000)


class Sector(unittest.TestCase):
    def test_the_chart_is_the_forty_systems(self):
        rng.init(1)
        sec = sector.generate()
        self.assertEqual(len(sec['Systems']), 40)
        names = [x['Name'] for x in sec['Systems']]
        self.assertEqual(len(names), len(set(names)))
        home = [x for x in sec['Systems'] if x['Id'] == sec['Home']][0]
        self.assertEqual((home['Name'], home['Danger']), ('Anchorhold', 0))
        self.assertEqual([x['Danger'] for x in sec['Systems'] if x['Name'] in ('Blacktide', 'the Shoal')], [5, 5])
        self.assertEqual(sum(1 for x in sec['Systems'] if not x['Pattern']), 5)

    def test_reaches_are_mutual(self):
        rng.init(1)
        sec = sector.generate()
        by = {x['Id']: x for x in sec['Systems']}
        for x in sec['Systems']:
            for j in x['Links']:
                self.assertIn(x['Id'], by[j]['Links'])


class Trade(unittest.TestCase):
    def test_no_dock_is_a_money_pump(self):
        s = through_creation(4)
        s['Haggle'] = {}                      # the tutorial may have left a haggle on at the port where creation ended
        for sysm in s['Sector']['Systems']:
            if not sysm['Pattern']:
                continue
            for g in trade.GOODS:
                s['At'], s['Marks'], s['Ship']['Cargo'], s['Paid'] = sysm['Id'], 10 ** 7, {}, {}
                n = trade.buy(s, sysm, g, 8)
                if n and trade.buys(sysm, g):
                    sysm['Port'][g]['Room'] = 99
                    trade.sell(s, sysm, g, n)
                    self.assertLessEqual(s['Marks'], 10 ** 7, '%s %s' % (sysm['Name'], g))

    def test_each_lot_bought_costs_more_and_each_sold_pays_less(self):
        s = through_creation(4)
        slag = [x for x in s['Sector']['Systems'] if x['Name'] == 'Slag'][0]
        self.assertLess(trade.buy_price(s, slag, 'machinery', 0), trade.buy_price(s, slag, 'machinery', 1))
        self.assertGreater(trade.sell_price(s, slag, 'ore', 0), trade.sell_price(s, slag, 'ore', 1))
        self.assertEqual(trade.buy_price(s, slag, 'machinery'), int(round(4200 * 0.69)))   # G11 amended: patterns sell 6 points cheaper
        big = [x for x in s['Sector']['Systems'] if x['Size'] == 'large' and trade.sells(x, 'ore')][0]
        self.assertEqual(trade.buy_price(s, big, 'ore', 1) * 100 // trade.buy_price(s, big, 'ore', 0), 101)   # G11: a lot moves a large port 1.5%

    def test_cannot_overfill_or_overspend(self):
        s = through_creation(4)
        here = sector.here(s)
        for g in trade.GOODS:
            trade.buy(s, here, g, 999)
        self.assertGreaterEqual(s['Marks'], 0)
        self.assertGreaterEqual(trade.free_holds(s), 0)


class Paper(unittest.TestCase):
    def test_the_marigolds_paper_is_as_ruled(self):
        s = game.new_game(1)
        game.command(s, 'ready:0')
        game.command(s, 'ship:Marigold')
        game.command(s, 'tail:charted')
        self.assertEqual((s['Ship']['Balance'], s['Ship']['Payment'], s['Due']), (350000, 8000, 56))
        self.assertEqual(s['Ship']['Cargo']['ore'], 4)                      # SF-55: plus the uncle's electronics
        self.assertEqual(sum(s['Ship']['Cargo'].values()), s['Ship']['Holds'])
        self.assertEqual(len(s['Rivals']), 12)
        self.assertEqual((s['Ship']['MaxHp'], s['Ship']['Holds'], s['Ship']['Turrets'], s['Ship']['Soak']), (20, 8, 1, 2))

    def test_three_missed_payments_and_no_cash_ends_it(self):
        s = through_creation(3)
        s['Marks'], s['Difficulty'] = 0, 'thick'
        s['Day'] = 56 + 28 * 3
        ship.month_end(s)
        self.assertEqual(s['Screen'], 'shark', 'Gandor 18:00 4: the first time, Mister Selwood is at the counter')
        game.command(s, 'shark:no')
        self.assertEqual(s['Screen'], 'over')

    def test_the_second_time_the_trust_takes_her(self):
        s = through_creation(3)
        s['Marks'], s['Difficulty'] = 0, 'thick'
        s['Flags'].append('selwood-bailout')
        s['Day'] = 56 + 28 * 3
        ship.month_end(s)
        self.assertEqual(s['Screen'], 'over')


class Rules(unittest.TestCase):
    def test_mod(self):
        self.assertEqual([core.mod(v) for v in (3, 5, 7, 9, 11, 13)], [-2, -1, 0, 1, 2, 3])

    def test_natural_20_and_1(self):
        self.assertTrue(dice.passed(20, [(-9, 'x')], 30))
        self.assertFalse(dice.passed(1, [(9, 'x')], 2))

    def test_illegal_command_changes_nothing(self):
        s = through_creation(6)
        before = json.dumps({k: v for k, v in s.items() if k != 'Out'}, sort_keys=True)
        game.command(s, 'buy:Ore:999999')
        game.command(s, 'go:nowhere')
        game.command(s, 'sub:trade')
        before = json.dumps({k: v for k, v in s.items() if k != 'Out'}, sort_keys=True)
        game.command(s, 'buy:ore:99')
        game.command(s, 'sell:machinery:3')
        self.assertEqual(before, json.dumps({k: v for k, v in s.items() if k != 'Out'}, sort_keys=True))


class LongGames(unittest.TestCase):
    def test_bots_never_crash_and_state_stays_sane(self):
        for bot in ('random', 'trader', 'merc'):
            for seed in range(1, 13):
                s = soak.play(seed, 400, bot)
                if s.get('Ship'):
                    self.assertGreaterEqual(s['Ship']['Fuel'], 0)
                    self.assertGreaterEqual(trade.free_holds(s), 0)
                    self.assertLessEqual(s['Ship']['Fighters'], s['Ship']['Bays'])

    def test_save_and_load_carry_on_the_same(self):
        s = soak.play(7, 150, 'merc')
        s.pop('_bot', None)
        path = os.path.join(tempfile.mkdtemp(), 's.json')
        game.save(s, path)
        t = game.load(path)
        a = [game.command(t, game.view(t)['Options'][0]['Cmd'])['Text'] for _ in range(20)]
        rng.init(s['Seed'], s['Draws'])
        b = [game.command(s, game.view(s)['Options'][0]['Cmd'])['Text'] for _ in range(20)]
        self.assertEqual(a, b)

    def test_a_commission_can_be_done(self):
        self.assertTrue(any(soak.play(seed, 500, 'merc')['Stats'].get('Jobs') for seed in range(1, 8)))

    def test_a_fight_can_be_won_and_lost_without_ending_the_game(self):
        s = through_creation(9)
        shipfight.start(s, [shipfight.make_foe('cutter', 'CH')], why='test')
        n = 0
        while s['Screen'] == 'fight' and n < 200:
            game.command(s, 'fire')
            n += 1
        self.assertIn(s['Screen'], ('port', 'arrive'))
        self.assertGreater(s['Ship']['Hp'], 0)


class Story(unittest.TestCase):
    def test_every_scene_link_lands(self):
        for mod in game.modules().values():
            for sid, sc in mod['Scenes'].items():
                self.assertTrue(sc.get('Choices'), sid)
                for ch in sc['Choices']:
                    for t in [ch.get('Goto')] + [ch.get('Check', {}).get(k) for k in ('Pass', 'Fail')]:
                        if t and t != 'end':
                            self.assertIn(t, mod['Scenes'], '%s -> %s' % (sid, t))

    def test_48_career_events_all_on_the_menu(self):
        ev = core.by_file('events.json')
        self.assertEqual(sum(len(v) for k, v in ev.items() if k != '_about'), 48)
        for k, v in ev.items():
            if k == '_about':
                continue
            for sc in v:
                for ch in sc['Choices']:
                    for code, arg in ch['Codes']:
                        self.assertIn(code, career.CODE_HINT)

    def test_the_first_berth_plays_through_to_kettle_and_the_ship_says_captain_after_day_56(self):
        s = game.new_game(4)
        game.command(s, 'ready:0')
        game.command(s, 'ship:Marigold')
        game.command(s, 'tail:charted')
        n = 0
        while s['Screen'] == 'scene' and n < 30:
            game.command(s, 'pick:0')
            n += 1
        self.assertEqual(sector.here(s)['Name'], 'Kettle')
        self.assertEqual([c['Name'] for c in s['Ship']['Crew']], ['Elke Prew', 'Nettie Halloran'])
        self.assertEqual(game.title_of(s), 'Acting-Captain')
        s['Screen'], s['Marks'], s['Day'] = 'port', 50000, 57
        ship.month_end(s)
        self.assertEqual(game.title_of(s), 'Captain')
        self.assertEqual(s.get('Pending'), 'tut:day56')


class Words(unittest.TestCase):
    BANNED = ['Brine', 'Gannet', 'Kestrel', 'the Drift', 'Concord', 'the Fold', 'Fold-', 'ticket', 'Ticket', 'Belter', 'Guild', 'Fixer', 'Brightwater', 'Kessane', 'Red Tally', 'Ashlane',
              'Imperium', 'Jump drive', 'Credits', 'credits', 'Cr ', 'parsec', 'Starport', 'low berth', 'Zhodani', 'Vargr', 'Aslan', 'Scout Service', 'Free Trader',
              'Far Trader', 'Mustering', 'Fedspace', 'StarDock', 'Ferrengi', 'C-bill', 'MechWarrior', 'Inner Sphere', 'the Matrix']

    def test_none_of_their_words_in_our_game(self):
        root = core.ROOT
        for folder in ('starfall', 'data'):
            for base, _, files in os.walk(os.path.join(root, folder)):
                for f in files:
                    if f.endswith(('.py', '.json')) and f not in ('core.json', 'speech.py'):
                        with open(os.path.join(base, f), encoding='utf-8') as h:
                            text = h.read()
                        for w in self.BANNED:
                            self.assertFalse(w in text, '%s in %s' % (w, f))

if __name__ == '__main__':
    unittest.main()
