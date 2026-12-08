"""NetRunner N12c (2026-11-30): the one-cost rule for an Old World site (Gandor G5 section 2 as he amended it at 21:13).
A site whose era rolled 11 or more says its price at the door and takes it on the threshold: the Glow in the walls,
somebody hurt getting in, or a charge spent for good. A post-collapse site costs nothing."""
import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from ashfall import bill, chargen, game, gm, rng, rules, vault


def table(seed=11):
    rng.init(seed)
    ch = chargen.quick('changed', 'tinker', 'vault', 'Dex', 'p1')
    st, _ = game.new_game(ch, seed=seed, tutor=False, start='hollow:square')
    return st, ch


def a_site(st, era, tries=400):
    """Builds sites until one of the era comes up; returns its entry id. The site is the engine's own."""
    for n in range(tries):
        ent = gm.site(st, 'n12-', 'hollow:square')
        text = ' '.join(gm.scenes(st)[ent]['Text'])
        if '[Era: %s.' % era in text:
            return ent
    raise AssertionError('no %s site in %d tries' % (era, tries))


def enter(st, ent):
    """Walks from the door to the threshold (or the first room, for a site that costs nothing)."""
    game.goto(st, 'gm:' + ent)
    sc = gm.scenes(st)
    return 'n12-cost' if 'n12-cost' in sc else 'n12-r1'


class TheDoor(unittest.TestCase):
    def test_what_each_door_says(self):
        self.assertEqual(vault.door_line('post-collapse'), '')
        self.assertEqual(vault.door_line('late Old World'), 'The door says what it takes: the Glow in the walls. 6 rads to everyone who goes in, and no save.')
        self.assertTrue(vault.door_line('war-time').startswith('The door says what it takes: somebody is hurt getting in. One companion of your choosing, never you: '))
        self.assertIn('6 bv on the bill. With nobody beside you, 10 rads.', vault.door_line('war-time'))
        self.assertEqual(vault.door_line('deep Old World'), 'The door says what it takes: a charge spent for good. One charged thing of your choosing loses 1 from the most it can hold. With none, 10 rads.')

    def test_a_scavenging_days_house_costs_nothing(self):
        st, ch = table()
        ent = a_site(st, 'post-collapse')
        sc = gm.scenes(st)
        self.assertNotIn('n12-cost', sc)
        self.assertFalse([t for t in sc[ent]['Text'] if 'The door says' in t])
        targets = [c.get('Goto') or c['Check']['Pass'] for c in sc[ent]['Choices'][:-1]]
        self.assertTrue(all(t == 'n12-r1' for t in targets))

    def test_an_older_site_says_it_at_the_door_and_every_way_in_goes_by_the_threshold(self):
        for era in vault.PAYS:
            st, ch = table()
            ent = a_site(st, era)
            sc = gm.scenes(st)
            self.assertIn(vault.door_line(era), ' '.join(sc[ent]['Text']), era)
            ways = [c for c in sc[ent]['Choices'] if c['Text'] != 'Leave this place.']
            self.assertTrue(ways and all((c.get('Goto') or c['Check']['Pass']) == 'n12-cost' for c in ways), 'every way in')
            self.assertEqual(sc['n12-trap0']['Choices'][0]['Goto'], 'n12-cost', 'the trap on the way in leads there too')
            self.assertEqual(sc['n12-cost']['VaultCost'], {'Era': era, 'Prefix': 'n12-', 'Then': 'n12-r1', 'Out': 'hollow:square'})
            game.goto(st, 'gm:n12-cost')
            self.assertEqual(game.command(st, 'choose 0'), ['The door wants its price first.'], 'no way round it')
            self.assertEqual(game.command(st, 'vault nonsense'), ['That is not one of the ways through this door.'])
            self.assertEqual(st['Scene'], 'n12-cost')


class ThePrice(unittest.TestCase):
    def at(self, era):
        st, ch = table()
        a_site(st, era)
        gm.scenes(st)['n12-r1'].pop('Glow', None)          # the first room's own Glow is another matter
        game.goto(st, 'gm:n12-cost')
        return st, ch

    def test_the_glow_in_the_walls(self):
        st, ch = self.at('late Old World')
        friend = chargen.quick('pure', 'rover', 'caravan', 'Ash', 'p2')
        tin = chargen.quick('machine', 'tinker', 'vault', 'Tin', 'p3')
        st['Party'] += [friend, tin]
        ch['Rads'], friend['Rads'] = 3, 0
        self.assertEqual(game.options(st)[:-1], [('Go in. (6 rads each, no save.)', 'vault glow')])
        self.assertEqual(game.options(st)[-1], ('Not today. Turn back and leave it.', 'vault leave'))   # Doc 1.9.5: the price said, the player may still go home
        lines = game.command(st, 'vault glow')
        self.assertEqual((ch['Rads'], friend['Rads'], tin.get('Rads', 0)), (9, 6, 0), 'no save; a machine takes none')
        self.assertIn('Dex takes 6 rads (now 9).', lines)
        self.assertEqual(st['Scene'], 'n12-r1', 'and you are in')
        self.assertEqual(st['Vault'], {'Prefix': 'n12-', 'Cost': '6 rads each', 'Took': {}})

    def test_somebody_is_hurt_and_the_town_mends_it_on_the_bill(self):
        st, ch = self.at('war-time')
        friend = chargen.quick('pure', 'rover', 'caravan', 'Ash', 'p2')
        other = chargen.quick('pure', 'warden', 'caravan', 'Bryn', 'p3')
        st['Party'] += [friend, other]
        con, hp = rules.abilities(friend)['CON'], friend['Hp']['max']
        self.assertEqual(game.options(st)[:-1], [('Ash takes the hurt (1 HP, -1 CON until the next town)', 'vault hurt p2'), ('Bryn takes the hurt (1 HP, -1 CON until the next town)', 'vault hurt p3')],
                         'the player names who; never the lead')
        self.assertEqual(game.command(st, 'vault hurt p1'), ['That is not one of the ways through this door.'])
        lines = game.command(st, 'vault hurt p2')
        self.assertEqual(lines[0], 'Ash goes first, and the door takes its price. Ash is at 1 HP and -1 CON until a town can mend it.')
        self.assertEqual((friend['Hp']['cur'], rules.abilities(friend)['CON'], other['Hp']['cur']), (1, con - 1, other['Hp']['max']))
        self.assertLessEqual(friend['Hp']['max'], hp)
        self.assertEqual(st['Vault']['Cost'], 'Ash, hurt at the door')
        ch['Inventory'] = {'Scrap': 20}
        friend['Inventory'], other['Inventory'] = {}, {}
        owed = bill.book(st)['Owed']
        lines = game.goto(st, 'hollow:square')
        self.assertIn('The clinic sets what the door broke in Ash: CON is back. 6 bv goes on the bill.', lines)
        self.assertEqual((rules.abilities(friend)['CON'], friend['Hp']['max'], 'VaultHurt' in friend), (con, hp, False))
        self.assertIn('Paid from the packs: 6 Scrap.', lines)
        self.assertEqual((ch['Inventory']['Scrap'], bill.book(st)['Owed']), (14, owed))
        self.assertFalse([l for l in game.goto(st, 'hollow:square') if 'clinic sets' in l], 'once')

    def test_with_nobody_beside_you_it_is_ten_rads(self):
        st, ch = self.at('war-time')
        self.assertEqual(game.options(st)[:-1], [('Nobody is beside you. You take it: 10 rads.', 'vault rads')])
        ch['Rads'] = 0
        game.command(st, 'vault rads')
        self.assertEqual((ch['Rads'], st['Vault']['Cost']), (10, '10 rads to Dex'))

    def test_a_charge_spent_for_good(self):
        st, ch = self.at('deep Old World')
        ch['Inventory'] = {'Medi-cube': 1, 'Scrap': 3}
        ch['Charges'] = {'Medi-cube': 3}
        self.assertEqual(game.options(st)[:-1], [('The Medi-cube gives up a charge for good (Dex carries it; it holds 3, then 2)', 'vault charge p1 Medi-cube')])
        lines = game.command(st, 'vault charge p1 Medi-cube')
        self.assertEqual(lines[0], 'The door drinks from the medi-cube. It will never hold more than 2 now.')
        self.assertEqual((ch['ChargeCap'], ch['Charges']['Medi-cube'], rules.charge_max(ch, 'Medi-cube')), ({'Medi-cube': 2}, 2, 2))
        ch['Charges']['Medi-cube'] = 0
        ch['Inventory']['Power cell'] = 1
        game.goto(st, 'hollow:square')
        label = next(l for l, c in game.pack_actions(st, ch) if c.startswith('recharge'))
        self.assertIn('(0/2)', label, 'the pack shows the new most')
        game.command(st, next(c for l, c in game.pack_actions(st, ch) if c.startswith('recharge')))
        self.assertEqual(ch['Charges']['Medi-cube'], 2, 'a power cell fills it to the new most, not the old')
        self.assertEqual(rules.charge_max(ch, 'Sun-lance'), 6, 'a thing no door has touched holds what it always did')

    def test_a_half_spent_thing_keeps_its_charges_and_nothing_charged_is_ten_rads(self):
        st, ch = self.at('deep Old World')
        ch['Inventory'] = {'Medi-cube': 1}
        ch['Charges'] = {'Medi-cube': 1}
        game.command(st, 'vault charge p1 Medi-cube')
        self.assertEqual((ch['Charges']['Medi-cube'], ch['ChargeCap']['Medi-cube']), (1, 2))
        st, ch = self.at('deep Old World')
        ch['Inventory'] = {'Scrap': 2}
        self.assertEqual(game.options(st)[:-1], [('You carry nothing with a charge. You take it: 10 rads.', 'vault rads')])

    def test_the_debrief_names_what_it_cost_beside_what_it_gave(self):
        st, ch = self.at('late Old World')
        game.command(st, 'vault glow')
        game.effects(st, {'give': {'Medi-cube': 1, 'Scrap': 9}})
        game.effects(st, {'give': {'Scrap': 5}})
        self.assertEqual(st['Vault']['Took'], {'Medi-cube': 1, 'Scrap': 14})
        self.assertFalse([l for l in game.goto(st, 'gm:n12-r1') if l.startswith('Cost:')], 'still inside')
        lines = game.goto(st, 'hollow:square')
        self.assertIn('Cost: 6 rads each. Took: 1 Medi-cube, 14 Scrap.', lines)
        self.assertNotIn('Vault', st)
        game.effects(st, {'give': {'Scrap': 1}})
        self.assertFalse([l for l in game.goto(st, 'hollow:tavern') if l.startswith('Cost:')], 'once')

    def test_paid_on_entry_found_something_or_not(self):
        st, ch = self.at('late Old World')
        game.command(st, 'vault glow')
        self.assertIn('Cost: 6 rads each. Took: nothing.', game.goto(st, 'hollow:square'))

    def test_the_numbers_are_tuning(self):
        from ashfall import tuning
        tuning.load()['VaultCost'] = {'Rads': 4, 'NoneRads': 7, 'MendBv': 9}
        try:
            self.assertIn('4 rads to everyone', vault.door_line('late Old World'))
            self.assertIn('9 bv on the bill. With nobody beside you, 7 rads.', vault.door_line('war-time'))
            st, ch = self.at('late Old World')
            ch['Rads'] = 0
            game.command(st, 'vault glow')
            self.assertEqual(ch['Rads'], 4)
        finally:
            tuning._CACHE.pop('all', None)


if __name__ == '__main__':
    unittest.main()
