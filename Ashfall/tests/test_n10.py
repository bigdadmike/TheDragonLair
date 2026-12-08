"""NetRunner N10 (2026-11-30): what an hour costs, as Gandor ruled it (GM-RULINGS-G5 v1.1 section 8). Ashfall keeps no
clock. Outside a Glow zone an hour costs ONE WATER from the pack; with no water, 1 HP. Inside a zone it is one more
exposure, as before. The price is on the button before it is paid."""
import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from ashfall import chargen, game, rng, rules

ITEM = 'Humming cylinder'
OPEN = 'puzzle Humming_cylinder %s'
HOUR = 'An hour goes by, bent over the humming cylinder.'


def table(origin='changed', seed=11):
    rng.init(seed)
    ch = chargen.quick(origin, 'tinker', 'vault', 'Dex', 'p1') if origin != 'machine' else chargen.quick('machine', 'tinker', 'vault', 'Dex', 'p1')
    st, _ = game.new_game(ch, seed=seed, tutor=False, start='hollow:square')
    chargen.add_item(ch, ITEM, 1)
    return st, ch


class TheHour(unittest.TestCase):
    def setUp(self):
        self.real_check, self.real_expose = rules.check, rules.expose
        self.exposed = []
        rules.check = lambda state, ch, skill, dc, adv=0, what='', **more: (False, ['[ROLL] (the test) DC %d' % dc])
        rules.expose = lambda state, ch, glow, *a: self.exposed.append(ch['Id']) or ['(exposed %s)' % ch['Name']]

    def tearDown(self):
        rules.check, rules.expose = self.real_check, self.real_expose

    def label(self, st):
        return next((l for l, c in game.options(st) if c == 'hint'), None)

    def second_study(self, st):
        game.command(st, OPEN % 'p1')
        game.command(st, 'hint')                            # the free one

    def test_one_water_from_the_pack(self):
        st, ch = table()
        ch['Inventory']['Water'] = 2
        hp = ch['Hp']['cur']
        self.second_study(st)
        self.assertEqual(ch['Inventory']['Water'], 2, 'the first study is free')
        self.assertEqual(self.label(st), 'Study it again: an hour and one water (Tech or Lore, DC 15)')
        self.assertEqual(game.command(st, 'hint')[:2], [HOUR, '- Water'])
        self.assertEqual((ch['Inventory']['Water'], ch['Hp']['cur']), (1, hp))
        game.command(st, 'hint')
        self.assertNotIn('Water', ch['Inventory'], 'the last one')
        self.assertEqual(ch['Hp']['cur'], hp)

    def test_the_water_may_be_in_anyones_pack(self):
        st, ch = table()
        friend = chargen.quick('pure', 'rover', 'caravan', 'Ash', 'p2')
        st['Party'].append(friend)
        ch['Inventory'].pop('Water', None)
        friend['Inventory']['Water'] = 1
        self.second_study(st)
        self.assertEqual(self.label(st), 'Study it again: an hour and one water (Tech or Lore, DC 15)')
        self.assertEqual(game.command(st, 'hint')[:2], [HOUR, '- Water'])
        self.assertNotIn('Water', friend['Inventory'])

    def test_no_water_and_the_one_working_goes_without(self):
        st, ch = table()
        friend = chargen.quick('pure', 'rover', 'caravan', 'Ash', 'p2')
        st['Party'].append(friend)
        for c in (ch, friend):
            c['Inventory'].pop('Water', None)
        hp, other = ch['Hp']['cur'], friend['Hp']['cur']
        self.second_study(st)
        self.assertEqual(self.label(st), 'Study it again: an hour, and 1 HP for want of water (Tech or Lore, DC 15)')
        out = game.command(st, 'hint')
        self.assertEqual(out[:2], [HOUR, 'There is no water to drink over it. Dex goes without: 1 HP. HP %d.' % (hp - 1)])
        self.assertEqual((ch['Hp']['cur'], friend['Hp']['cur']), (hp - 1, other), 'the one bent over it, nobody else')

    def test_whoever_holds_it_pays_and_the_button_is_theirs(self):
        st, ch = table()
        friend = chargen.quick('pure', 'rover', 'caravan', 'Ash', 'p2')
        st['Party'].append(friend)
        for c in (ch, friend):
            c['Inventory'].pop('Water', None)
        ch['Inventory'].pop(ITEM)
        chargen.add_item(friend, ITEM, 1)
        ch['Hp']['cur'] = 1                                   # you have nothing to give; Ash has
        hp = friend['Hp']['cur']
        game.command(st, OPEN % 'p2')
        game.command(st, 'hint')
        self.assertEqual(self.label(st), 'Study it again: an hour, and 1 HP for want of water (Tech or Lore, DC 15)', 'Ash\'s price, not yours')
        out = game.command(st, 'hint')
        self.assertEqual(out[1], 'There is no water to drink over it. Ash goes without: 1 HP. HP %d.' % (hp - 1))
        self.assertEqual((ch['Hp']['cur'], friend['Hp']['cur']), (1, hp - 1))

    def test_it_never_takes_the_last_hit_point(self):
        st, ch = table()
        ch['Inventory'].pop('Water', None)
        ch['Hp']['cur'] = 2
        self.second_study(st)
        game.command(st, 'hint')
        self.assertEqual(ch['Hp']['cur'], 1)
        self.assertEqual(self.label(st), 'Study it again: an hour (Tech or Lore, DC 17)', 'nothing left to charge, and the button does not promise a cost')
        out = game.command(st, 'hint')
        self.assertEqual(out[:2], [HOUR, 'There is no water to drink over it, and Dex has nothing left to give.'])
        self.assertEqual(ch['Hp']['cur'], 1, 'as thirst on the road: never the last one')
        self.assertEqual(game.mode(st), 'puzzle')

    def test_a_machine_drinks_nothing(self):
        st, ch = table('machine')
        self.assertEqual(ch['Origin'], 'machine')
        ch['Inventory']['Water'] = 3
        hp = ch['Hp']['cur']
        self.second_study(st)
        self.assertEqual(self.label(st), 'Study it again: an hour (Tech or Lore, DC 15)')
        self.assertEqual(game.command(st, 'hint')[0:2], [HOUR, '[ROLL] (the test) DC 15'])
        self.assertEqual((ch['Inventory']['Water'], ch['Hp']['cur']), (3, hp))
        ch['Inventory'].pop('Water')
        game.command(st, 'hint')
        self.assertEqual(ch['Hp']['cur'], hp, 'nor goes without')

    def test_in_the_glow_the_hour_is_an_exposure_and_no_water(self):
        st, ch = table()
        ch['Inventory']['Water'] = 2
        hp = ch['Hp']['cur']
        game.modules()['hollow']['Scenes']['n10-hot'] = {'Text': ['x'], 'Glow': 1, 'Choices': [{'Text': 'Go.', 'Goto': 'square'}]}
        try:
            game.goto(st, 'hollow:n10-hot')
            self.exposed.clear()
            self.second_study(st)
            self.assertEqual(self.label(st), 'Study it again: an hour in the Glow (Tech or Lore, DC 15)')
            self.assertEqual(game.command(st, 'hint')[:2], [HOUR, '(exposed Dex)'])
            self.assertEqual((self.exposed, ch['Inventory']['Water'], ch['Hp']['cur']), (['p1'], 2, hp), 'one cost, not both')
            ch['Inventory'].pop('Water')
            game.command(st, 'hint')
            self.assertEqual(ch['Hp']['cur'], hp, 'no thirst charged in the Glow')
        finally:
            del game.modules()['hollow']['Scenes']['n10-hot']

    def test_the_price_in_words_with_nobody_named(self):
        st, ch = table()
        self.assertEqual(game.hour_price(st), 'an hour and one water')
        ch['Inventory'].pop('Water', None)
        self.assertEqual(game.hour_price(st), 'an hour, and 1 HP for want of water')
        before = ch['Hp']['cur']
        self.assertEqual(game._an_hour(st, 'waiting')[0], 'An hour goes by, waiting.')
        self.assertEqual(ch['Hp']['cur'], before - 1, 'with nobody named it is you')


if __name__ == '__main__':
    unittest.main()
