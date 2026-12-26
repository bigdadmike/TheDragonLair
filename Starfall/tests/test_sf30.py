"""SF-30 (Doc): Shakespeare's act I hook and act II beats 1, 4, 5, 6 (Gandor RULINGS-G8) as modules, their triggers,
the Shoal's prices on secret-out, and the date on screen."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from starfall import game, rng, sector, trade  # noqa: E402

FIX = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fixtures', 'sf_saltmere_day16.json')
NEW = ('boat', 'won', 'orrery', 'lastlight', 'turn')


def fresh():
    st = game.load(FIX)
    st['Out'] = []
    return st


def sysid(st, name):
    return next(s['Id'] for s in st['Sector']['Systems'] if s['Name'] == name)


class TheModules(unittest.TestCase):
    def test_every_goto_and_check_lands_on_a_scene(self):
        mods = game.modules()
        for m in NEW:
            sc = mods[m]['Scenes']
            for sid, s in sc.items():
                for c in s.get('Choices', []):
                    for t in ([c['Check']['Pass'], c['Check']['Fail']] if c.get('Check') else [c.get('Goto', 'end')]):
                        mod, _, rest = t.partition(':')
                        target = rest if rest else mod
                        self.assertTrue(target == 'end' or target in sc, '%s %s -> %s' % (m, sid, t))
                    ft = (c.get('Do') or {}).get('fight')
                    if ft:
                        self.assertIn(ft['Foe'], ('picket',))

    def test_the_ruled_numbers_and_names(self):
        text = str(game.modules()['orrery']) + str(game.modules()['lastlight']) + str(game.modules()['turn'])
        for want in ('Day 300', 'two hundred and six', 'thirty-one', 'twelve hundred', 'Edmund Pryce', 'Resolute', 'Edwin Tresham'):
            self.assertIn(want, text)
        self.assertNotIn('[CHECK', text)


class WhereTheyFire(unittest.TestCase):
    def test_the_lifeboat_waits_for_the_first_payment_and_an_empty_system(self):
        st = fresh()
        dest = sector.get(st, sysid(st, 'Lowlane'))
        st['Day'] = 70
        self.assertIsNone(game._boat_fire(st, dest))
        st['Flags'].append('first-payment')
        self.assertIsNone(game._boat_fire(st, sector.get(st, sysid(st, 'Anchorhold'))))
        self.assertEqual(game._boat_fire(st, dest), 'boat:boat-1')
        self.assertIsNone(game._boat_fire(st, dest))                 # once
        st['Flags'].append('boat-left')
        self.assertEqual(game._boat_fire(st, dest), 'boat:boat-2')   # left, it finds you again

    def test_who_won_at_a_hub_with_her_aboard(self):
        st = fresh()
        st['Flags'] += ['boat-survivor-aboard']
        st['BerthDay'] = st['Day']
        st['At'] = sysid(st, 'Anchorhold')
        self.assertEqual(game._story_port(st), 'won:won-1')
        self.assertIsNone(game._story_port(st))

    def test_the_orrery_lastlight_and_the_turn(self):
        st = fresh()
        st['Day'] = 90
        st['Flags'] += ['told-sarai']
        st['At'] = 'S37'
        self.assertEqual(game._story_port(st), 'orrery:orrery-1')
        st['At'] = 'S39'
        self.assertEqual(game._story_port(st), 'lastlight:ll-1')
        anch = sector.get(st, sysid(st, 'Anchorhold'))
        self.assertIsNone(game._turn_fire(st, anch))                 # day 90, nothing known
        st['Day'] = 160
        st['Flags'].append('knows-the-date')
        self.assertEqual(game._turn_fire(st, anch), 'turn:turn-1')   # in the dock queue: on arrival
        self.assertIsNone(game._turn_fire(st, anch))


class WhatTheyDo(unittest.TestCase):
    def test_play_who_won_telling_the_trust(self):
        st = fresh()
        owed = st['Ship']['Balance']
        game.scene_start(st, 'won:won-1')
        for cmd in ('pick:0', 'pick:0', 'pick:0', 'pick:2', 'pick:0'):
            game._scene_act(st, cmd)
        self.assertIn('told-trust', st['Flags'])
        self.assertEqual(st['Ship']['Balance'], owed - 10000)
        self.assertEqual(st['Screen'], 'port')

    def test_telling_nobody_signs_her_on(self):
        st = fresh()
        game.scene_start(st, 'won:won-4')
        game._scene_act(st, 'pick:3')
        self.assertTrue(any(c['Name'] == 'Lieutenant Ada Corwen' for c in st['Ship']['Crew']))

    def test_the_shoal_is_buying_once_the_secret_is_out(self):
        st = fresh()
        st['Flags'].append('secret-out')
        trade.shoal_pct(st, sector.here(st), 'provisions')
        ports = [sector.get(st, i) for i in st['ShoalNear'] if sector.get(st, i)['Pattern']]
        self.assertTrue(ports)
        near, gid = next((p, g) for p in ports for g in ('provisions', 'machinery') if sector.pattern(p['Pattern'])['Buys'].get(g) is not None)
        st['Flags'].remove('secret-out')
        before = trade.sell_price(st, near, gid)
        st['Flags'].append('secret-out')
        self.assertGreater(trade.sell_price(st, near, gid), before)
        far = sector.get(st, sysid(st, 'Anchorhold'))
        st2 = fresh()
        self.assertEqual(trade.buy_price(st, far, 'provisions'), trade.buy_price(st2, far, 'provisions'))

    def test_the_date_shows_once_known(self):
        st = fresh()
        self.assertNotIn('The date', dict(game.ribbon(st)))
        st['Flags'].append('knows-the-date')
        self.assertIn(('The date', 'day 300'), game.ribbon(st))


if __name__ == '__main__':
    unittest.main()


class TheStoryFindsTheCaptain(unittest.TestCase):
    """GM-E6 (Gandor 13:45): a beat whose day has come reaches a captain on any pair as a paid letter."""
    def test_a_letter_to_the_orrery_pays_her_travel(self):
        st = fresh()
        st['Flags'] += ['first-payment', 'told-sarai', 'lien-seen']
        st['Day'] = 90
        st['Screen'], st['Sub'] = 'port', ''
        opts = [o['Cmd'] for o in game.view(st)['Options'] if o['Cmd'].startswith('letter:')]
        self.assertEqual(len(opts), 1)
        game.command(st, opts[0])
        lt = st['Letter']
        self.assertEqual(sector.get(st, lt['To'])['Name'], 'Orrery')
        self.assertEqual(lt['Pay'] % (2 * 7 * game.LETTER_PER_DAY), 0)
        marks = st['Marks']
        st['At'] = lt['To']
        game.letter_arrive(st, sector.here(st))
        self.assertEqual(st['Marks'], marks + lt['Pay'])
        self.assertIsNone(st['Letter'])

    def test_no_letter_before_the_first_payment_or_for_a_beat_seen(self):
        st = fresh()
        st['Day'] = 300
        self.assertEqual(game.letters(st), [])
        st['Flags'] += ['first-payment', 'lien-seen', 'orrery-seen', 'lastlight-seen', 'turn-seen']
        self.assertEqual(game.letters(st), [])

    def test_the_berth_is_a_lot_until_she_wakes(self):
        st = fresh()
        free = trade.free_holds(st)
        st['Flags'].append('boat-survivor-aboard')
        self.assertEqual(trade.free_holds(st), free - 1)
        st['Flags'].append('survivor-known')
        self.assertEqual(trade.free_holds(st), free)
