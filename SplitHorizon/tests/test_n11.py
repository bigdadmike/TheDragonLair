"""NetRunner N11 (2026-11-30, Doc 20:39): your gear. Dexter's 60 effect items (data/gear.json, as he filed it) under
Gandor's ruling G6 (data/gear_ruled.json): the third perks source, the run rows, the dealers' skill chips, crew gear,
one-shots, and the dealers' shelves with their gates and the back room. A thing on a shelf promises only what the
engine keeps."""
import glob
import hashlib
import json
import os
import unittest

from helpers import ROOT
from splithorizon import chrome, console, crewlife, factions, gear, perks


def start(role='decker', seed=7, credits=20000):
    game, _ = console.start('michael', seed, role=role)
    k = 0
    while console.prompt(game) == 'choice' and k < 20:
        console.command(game, '1')
        k += 1
    game['State']['Credits'] = credits
    return game


def say(game, line):
    return [str(l) for l in console.command(game, line)]


def trusted(game, faction, standing=60):
    game['State']['Standing'][faction] = standing


class TheTable(unittest.TestCase):
    def setUp(self):
        self.game = start()
        self.c = self.game['Content']
        self.book = gear.book(self.c)

    def test_dexters_file_is_as_he_filed_it(self):
        with open(os.path.join(ROOT, 'data', 'gear.json'), 'rb') as handle:
            self.assertEqual(hashlib.md5(handle.read()).hexdigest(), 'bf8ab87ea7607c894f0e1780ddcfc39e', 'rulings go in gear_ruled.json, not here')
        self.assertEqual(len(self.book['Items']), 60)
        self.assertEqual(len(self.book['Dealers']), 8)

    def test_what_is_on_a_shelf(self):
        items = self.book['Items'].values()
        ready = sorted(i['Id'] for i in items if gear.ready(self.c, i))
        self.assertEqual(len(ready), 59, 'no row waiting on a hook, and not held: 35, and two or four for each hook built since (N13 to N18), one each for SH2-29/30 [59 with N26]')
        self.assertNotIn('gad-04', ready, 'held (G6 change 1)')
        for i in items:
            if any(r['Kind'] == 'H' and r['Key'] not in self.book['HooksBuilt'] for r in i['Sh2']):
                self.assertFalse(gear.ready(self.c, i), '%s waits on a hook' % i['Id'])
        self.assertEqual(self.book['HooksBuilt'], ['RunUse', 'FirstTicks', 'DealerPct', 'DealerTrust', 'DeckMemory', 'RunPerk', 'HotScan', 'HotHide', 'FirstNoise', 'Guesses', 'AutoJackOut', 'StopPass', 'PremiumWeek', 'ChipSocket', 'FlatlineNoHumanity', 'HumanityWeekly', 'GetawayRetry', 'Cooldown'], 'the hooks that are in; each new one adds its name and moves the counts here')
        mine = sorted(i['Id'] for i in items if gear.for_you(self.c, i))
        self.assertEqual(len(mine), 50, 'SH2-29/30 brought four more on; the nine weapon and armour rows are crew gear until the player\'s own gear counts')
        self.assertIn('wpn-03', mine, 'the flare pistol is a perk row, not a fight row')
        self.assertNotIn('wpn-01', mine)

    def test_the_two_switches(self):
        self.book['SellHalfBuilt'] = True
        self.assertEqual(len([1 for i in self.book['Items'].values() if gear.ready(self.c, i)]), 59, 'with the half-built ones: Dexter\'s forty and what the hooks built since have brought on')
        self.assertEqual([r['Kind'] for r in gear.live_rows(self.c, self.book['Items']['chip-09'])], ['S', 'H'], 'SH2-30: both halves work now (Guesses built)')
        self.book['SellHalfBuilt'] = False
        self.book['HooksBuilt'] = ['DealerPct']
        self.assertTrue(gear.ready(self.c, self.book['Items']['chip-05']), 'a hook named as built brings its items on')
        self.assertEqual(sorted(r['Kind'] for r in gear.live_rows(self.c, self.book['Items']['chip-05'])), ['H', 'S'])
        self.book['HooksBuilt'] = ['YouGear']
        self.assertTrue(gear.for_you(self.c, self.book['Items']['wpn-01']))

    def test_held_means_held_and_a_thing_you_use_up_never_counts_while_carried(self):
        self.book['Held'] = ['gad-04', 'gad-06']
        self.assertFalse(gear.ready(self.c, self.book['Items']['gad-06']), 'held, though its row works')
        self.book['Held'] = ['gad-04']
        self.book['Items']['con-99'] = {'Id': 'con-99', 'Name': 'Test tin', 'Kind': 'consumables', 'Slot': '', 'Price': 1, 'Humanity': 0, 'Reads': 'x', 'Drawback': '',
                                        'Sh2': [{'Kind': 'P', 'Key': 'StopPct', 'Value': -50}], 'SoldBy': []}
        state = self.game['State']
        state['Gear'] = {'con-99': 1}
        self.assertEqual(gear.perk_rows(state, self.c), {})
        self.assertIsNotNone(chrome.chip(self.c, 'chip-09'), 'SH2-30: the Guesses hook is built, so the Handshake Primer is a chip the game knows')
        self.assertIsNotNone(chrome.chip(self.c, 'chip-05'), 'and one whose hook is built (DealerPct, N15) is')
        self.assertIsNotNone(chrome.chip(self.c, 'chip-01'))

    def test_every_key_is_one_the_game_reads(self):
        source = ''
        for path in glob.glob(os.path.join(ROOT, 'splithorizon', '*.py')):
            if not path.endswith('gear.py'):
                with open(path, encoding='utf-8') as handle:
                    source += handle.read()
        skills = {s['Id'] for s in self.c['Skills']}
        for i in self.book['Items'].values():
            if not gear.ready(self.c, i):
                continue
            for r in gear.live_rows(self.c, i):
                if r['Kind'] == 'P':
                    self.assertIn("'%s'" % r['Key'], source, '%s: nothing asks perks for %s' % (i['Id'], r['Key']))
                elif r['Kind'] == 'R':
                    self.assertIn(r['Key'], gear.RUN_KEYS, i['Id'])
                elif r['Kind'] == 'S':
                    self.assertIn(r['Key'], skills, i['Id'])
                elif r['Kind'] == 'U':
                    self.assertIn(r['Key'], ('DeckIntegrity', 'Heat', 'Xp'), i['Id'])
                elif r['Kind'] == 'G':
                    self.assertIn(r['Key'], ('Hit', 'Guard'), i['Id'])

    def test_the_ruled_lines(self):
        it = self.book['Items']
        self.assertEqual(it['gad-08']['Reads'], 'the scanner looks away once')
        self.assertEqual((it['arm-02']['Reads'], it['arm-03']['Reads']), ('street armour -1: per hit', 'street armour -2: per hit'))
        self.assertEqual((it['wpn-04']['Reads'], it['wpn-05']['Reads']), ('street damage +2: per hit', 'street damage +2: per hit'))
        for item_id in ('gad-10', 'wpn-02', 'wpn-06', 'arm-04'):
            self.assertNotIn(';', it[item_id]['Reads'], '%s: the waiting half is cut' % item_id)
        self.assertEqual(it['wpn-05']['Drawback'], 'Hot: counts against you when scanned.', 'the Tessellate half waits (change 1); HotScan is built (SH2-29), so the Hot words are back')
        self.assertEqual(it['cyb-01']['Reads'], 'stops -3: percent; one more face the sniffers look past', 'a near line is Shakespeare\'s (sh2_gear_reads.json, 8a6dc3eb)')
        for i in it.values():                                # change 4: the line says the number the row gives
            for r in i['Sh2']:
                if r['Kind'] == 'G':
                    self.assertIn('%+d' % int(r['Value']), i['Reads'], i['Id'])

    def test_no_files_is_an_empty_shop(self):
        content = dict(self.c)
        content['Gear'] = {'Items': {}, 'Dealers': {}, 'Districts': [], 'HooksBuilt': [], 'SellHalfBuilt': False, 'Held': []}
        state = self.game['State']
        self.assertEqual(gear.dealers_text(state, content), ['No dealer has anything on a shelf yet.'])
        self.assertEqual(gear.text(state, content), ['You have no gear. dealers lists who sells it.'])
        self.assertEqual((gear.perk_rows(state, content), gear.run_rows(state, content), gear.chip_records(content), gear.crew_gear(content, 'Gun')), ({}, {}, [], []))
        real = gear.HERE
        gear.HERE = os.path.join(ROOT, 'no-such-folder')
        try:
            fresh = {k: v for k, v in self.c.items() if k != 'Gear'}
            self.assertEqual(gear.book(fresh)['Items'], {})
        finally:
            gear.HERE = real


class TheDealers(unittest.TestCase):
    def test_the_list_and_a_shelf(self):
        game = start()
        lines = say(game, 'dealers')
        self.assertTrue(lines[0].startswith('THE DEALERS.'))
        self.assertTrue(any(l.strip().startswith('Thumbs') and 'the Wash' in l and '6 of  7' in l for l in lines), lines)
        shelf = say(game, 'dealer thumbs')
        self.assertEqual(shelf[0], 'THUMBS, the Wash. Your standing with washline: 5.')
        self.assertEqual(shelf[1], '  gad-06   Paper notebook                 35 cr  handshake +1: one symbol shown at every handshake')
        self.assertEqual(shelf[-2], 'THE BACK ROOM is shut to you (standing 60 with washline).')
        self.assertFalse([l for l in shelf if 'con-03' in l], 'what is in a shut back room is not shown')
        self.assertEqual(say(game, 'dealer nobody'), ['? no such dealer. dealers lists them.'])
        self.assertEqual(say(game, 'dealer the tally')[0], 'TALLY, Dockside. Your standing with corvid: 0.')

    def test_trust_opens_the_next_shelf_and_sixty_the_back_room(self):
        game = start()
        state, c = game['State'], game['Content']
        self.assertEqual(say(game, 'dealer tally buy gad-08'), ['! the Tally will not sell you that yet: standing 30 with corvid.'])
        self.assertEqual(gear.count(state, 'gad-08'), 0)
        trusted(game, 'corvid', 30)
        self.assertEqual(say(game, 'dealer tally buy gad-08')[0], 'the Tally: Faraday bag, 800 cr.')
        self.assertEqual(say(game, 'dealer thumbs buy con-03'), ['! Thumbs will not sell you that yet: standing 60 with washline.'])
        trusted(game, 'washline', 59)
        self.assertFalse([s for i, s in gear.shelf(state, c, 'dl-thumbs') if i['Id'] == 'con-03' and s['Open']])
        trusted(game, 'washline', 60)
        shelf = say(game, 'dealer thumbs')
        self.assertIn('THE BACK ROOM', shelf)
        self.assertTrue(any('con-03' in l and 'Burner handle' in l for l in shelf[shelf.index('THE BACK ROOM'):]))
        self.assertEqual(say(game, 'dealer thumbs buy con-03')[0], 'Thumbs: Burner handle, %d cr.' % next(s['Price'] for i, s in gear.shelf(state, c, 'dl-thumbs') if i['Id'] == 'con-03'))

    def test_the_open_shelf_has_no_gate_unless_they_are_hunting_you(self):
        game = start()
        state = game['State']
        self.assertEqual(state['Standing']['brightwater'], -2, 'a new runner is a little under zero with Brightwater')
        self.assertEqual(say(game, 'dealer ledger buy cyb-01')[0], 'Nurse Ledger: Tide-gauge wrist, 1260 cr. Humanity -6.')
        state['Standing']['brightwater'] = -40
        self.assertEqual(say(game, 'dealer ledger buy cyb-03'), ['! Nurse Ledger will not sell you that yet: brightwater is hunting you.'])
        state['Standing']['brightwater'] = -39
        self.assertEqual(say(game, 'dealer ledger buy cyb-03')[0], 'Nurse Ledger: Monorail knees, 1680 cr. Humanity -7.')

    def test_a_quartermaster_sells_by_rank(self):
        game = start()
        state, c = game['State'], game['Content']
        it = gear.item(c, 'chip-01')
        qm = next(s for s in gear.sellers(state, c, it) if s['Id'] == 'qm-commons')
        self.assertEqual((qm['Open'], qm['Needs'], qm['Price']), (False, 'Trusted with commons', 700))
        state['Standing']['commons'] = 30                    # ranks.json: Trusted is 30 to 59
        self.assertEqual(factions.rank_name(30), 'Trusted')
        self.assertTrue(next(s for s in gear.sellers(state, c, it) if s['Id'] == 'qm-commons')['Open'])
        self.assertEqual(say(game, 'dealer librarian buy chip-01')[0], 'the Librarian: Locksmith, first edition, 700 cr. Humanity -2.')

    def test_money_and_the_things_a_dealer_will_not_do(self):
        game = start(credits=100)
        state = game['State']
        self.assertEqual(say(game, 'dealer thumbs buy gad-02'), ['! Cable tester is 220 at Thumbs. You have 100.'])
        self.assertEqual(say(game, 'dealer thumbs buy cyb-01'), ['! Thumbs does not sell that. dealer thumbs shows the shelf.'])
        self.assertEqual(say(game, 'dealer thumbs buy wpn-01'), ['! Thumbs does not sell that. dealer thumbs shows the shelf.'])
        self.assertEqual(say(game, 'dealer tally buy wpn-01'), ['! the Tally does not sell that. dealer tally shows the shelf.'], 'not to the player: crew gear')
        built = gear.book(game['Content'])['HooksBuilt']
        built.remove('ChipSocket')                       # N22 built the Second jack's hook; the rule still stands for one that is not
        try:
            self.assertEqual(say(game, 'dealer ledger buy cyb-04'), ['! Nurse Ledger does not sell that. dealer ledger shows the shelf.'], 'its hook is not built')
        finally:
            built.append('ChipSocket')
        self.assertEqual((state['Credits'], state.get('Gear', {})), (100, {}))
        journal_before = len(state['Journal'])
        say(game, 'dealer thumbs buy gad-06')
        self.assertEqual(state['Credits'], 65)
        self.assertEqual(len(state['Journal']), journal_before + 1, 'the money went through the journal')
        self.assertEqual(say(game, 'dealer thumbs buy gad-06'), ['! you already carry a Paper notebook. A second does nothing more.'])


class WhatItDoes(unittest.TestCase):
    def test_a_gadget_is_a_third_source_of_perks(self):
        game = start()
        state, c = game['State'], game['Content']
        before = perks.value(state, 'StopPct', content=c)
        say(game, 'dealer thumbs buy gad-01')
        self.assertEqual(perks.value(state, 'StopPct', content=c), before - 3)
        self.assertIn('your gear -3', perks.why(state, 'StopPct', content=c))
        trusted(game, 'authority', 30)
        with_standing = perks.value(state, 'StopPct', content=c)          # standing has perks of its own
        say(game, 'dealer sump buy gad-09')
        self.assertEqual(perks.value(state, 'StopPct', content=c), with_standing - 6, 'rows of the same key add up')
        self.assertEqual(gear.perk_rows(state, c), {'StopPct': -9})
        hints = perks.value(state, 'PuzzleHints', content=c)
        say(game, 'dealer thumbs buy gad-06')
        self.assertEqual(perks.value(state, 'PuzzleHints', content=c), hints + 1)

    def test_cyberware_one_to_a_slot_humanity_once_and_its_run_row(self):
        game = start()
        state, c = game['State'], game['Content']
        humanity, integrity = int(state['Humanity']), chrome.run_mods(state, c)['Integrity']
        self.assertEqual(say(game, 'dealer ledger buy cyb-02'), ['Nurse Ledger: Crane-operator grip, 1960 cr. Humanity -8.', 'Installed. ' + gear.item(c, 'cyb-02')['Reads']])
        self.assertEqual(int(state['Humanity']), humanity - 8)
        self.assertEqual(chrome.run_mods(state, c)['Integrity'], integrity + 1)
        self.assertEqual(say(game, 'dealer ledger buy cyb-02'), ['! you already have the Crane-operator grip.'])
        self.assertEqual(say(game, 'dealer ledger buy cyb-01'), ['! your arms already carries the Crane-operator grip. One to a slot.'])
        self.assertEqual(int(state['Humanity']), humanity - 8)
        self.assertEqual(say(game, 'dealer ledger buy cyb-03')[1].split('.')[0], 'Installed')
        state['Humanity'] = 16
        self.assertEqual(say(game, 'dealer ledger buy cyb-05'), ['! not with that humanity: the Pump-room lungs filter costs 6 and you have 16.'])
        state['Humanity'] = 17
        self.assertEqual(say(game, 'dealer ledger buy cyb-05')[0], 'Nurse Ledger: Pump-room lungs filter, 1540 cr. Humanity -6.')

    def test_a_dealers_chip_counts_only_in_a_socket_with_a_charge(self):
        game = start()
        state, c = game['State'], game['Content']
        skill, breaker = chrome.skill(state, c, 'icebreaking'), chrome.run_mods(state, c)['BreakerPlus']
        say(game, 'dealer sumi buy chip-01')
        self.assertEqual(chrome.ensure(state, c)['Chips'][-1], {'Id': 'chip-01', 'Charges': 3, 'Socket': -1})
        self.assertEqual((chrome.skill(state, c, 'icebreaking'), gear.run_rows(state, c)), (skill, {}), 'in the drawer it does nothing')
        self.assertFalse([l for l in say(game, 'chrome shop') if 'chip-01 ' in l or 'Locksmith' in l], 'the Chip Den does not list a dealer\'s chip')
        self.assertEqual(say(game, 'chrome buy chip-01'), ['! the Chip Den does not stock that. A dealer does: dealers'])
        proc = chrome.processors(c)[0]
        chrome.ensure(state, c)['Processor'] = proc['Id']
        out = say(game, 'chrome socket chip-01')
        self.assertIn('socketed', out[0], out)
        self.assertEqual(chrome.skill(state, c, 'icebreaking'), skill + 1)
        self.assertEqual(gear.run_rows(state, c), {'Breaker': 1})
        self.assertEqual(chrome.run_mods(state, c)['BreakerPlus'], (skill + 1) // 2 + 1)
        self.assertTrue(any('socketed, 3 charges' in l for l in say(game, 'gear')))
        chrome.ensure(state, c)['Chips'][-1]['Charges'] = 0
        self.assertEqual((chrome.skill(state, c, 'icebreaking'), gear.run_rows(state, c)), (skill, {}), 'spent: nothing')

    def test_a_chip_burns_a_charge_a_job(self):
        game = start()
        state, c = game['State'], game['Content']
        say(game, 'dealer sumi buy chip-02')
        chrome.ensure(state, c)['Processor'] = chrome.processors(c)[0]['Id']
        self.assertIn('socketed', say(game, 'chrome socket chip-02')[0])
        say(game, 'take 1')
        self.assertEqual(chrome.ensure(state, c)['Chips'][-1]['Charges'], 2)

    def test_one_shots(self):
        game = start()
        state, c = game['State'], game['Content']
        say(game, 'dealer teru buy con-01')
        say(game, 'dealer teru buy con-01')
        self.assertEqual(state['Gear'], {'con-01': 2}, 'you may carry more than one of a thing you use up')
        self.assertEqual((perks.value(state, 'StopPct', content=c), gear.run_rows(state, c)), (perks.value(dict(state, Gear={}), 'StopPct', content=c), {}), 'carried, it does nothing')
        base, integrity = int(state['Deck']['Integrity']), chrome.run_mods(state, c)['Integrity']
        self.assertEqual(say(game, 'gear use con-01'), ['You use the Clinic patch. It is gone.', 'Deck integrity +2 on your next run.'])
        self.assertEqual((state['Gear'], int(state['Deck']['Integrity'])), ({'con-01': 1}, base), 'a patch, not a part: the deck itself is as it was')
        self.assertEqual(chrome.run_mods(state, c)['Integrity'], integrity + 2)
        self.assertEqual(say(game, 'gear use clinic patch'), ['! one patch is on the deck already. It lasts the next run.'])
        self.assertIn('  a patch is on the deck for your next run', say(game, 'gear'))
        say(game, 'take 1')
        run = game['Run'] or (game.get('Fight') or {}).get('Run')
        self.assertEqual(int(run['Integrity']), base + integrity + 2, 'the run has it')
        self.assertNotIn('GearNext', state, 'and it is spent')
        self.assertEqual(chrome.run_mods(state, c)['Integrity'], integrity)
        self.assertEqual(state['Gear'], {'con-01': 1}, 'the second one is still in the pack')

    def test_heat_and_xp_one_shots_and_things_you_cannot_use(self):
        game = start()
        state = game['State']
        trusted(game, 'authority', 0)
        say(game, 'dealer sump buy con-03')
        state['Heat'] = 5
        self.assertEqual(say(game, 'gear use con-03'), ['You use the Burner handle. It is gone.', 'Heat -2: now 3.'])
        self.assertEqual(state.get('Gear'), {})
        trusted(game, 'commons', 60)
        say(game, 'dealer spare buy gad-10')
        xp = int(state['Xp'])
        self.assertEqual(say(game, 'gear use gad-10')[:2], ['You use the Dead man\'s deck log. It is gone.', 'XP +50.'])
        self.assertTrue(int(state['Xp']) == xp + 50 or int(state['Level']) > 1, 'the journal\'s own door')
        say(game, 'dealer thumbs buy gad-06')
        self.assertEqual(say(game, 'gear use gad-06'), ['! the Paper notebook is not a thing you use up. It works while you have it.'])
        self.assertEqual(say(game, 'gear use spoon'), ['? you do not have that. gear lists what you carry.'])
        self.assertEqual(say(game, 'gear frob'), ['! gear: gear (what you have), gear use <id>, gear tune <program>. dealers and dealer <name> for the shops.'])

    def test_items_says_what_you_carry(self):
        game = start()
        self.assertEqual(say(game, 'items'), ['You carry: nothing.', 'No gear installed or carried. dealers lists who sells it.'])
        self.assertEqual(say(game, 'gear'), ['You have no gear. dealers lists who sells it.'])
        say(game, 'dealer thumbs buy gad-01')
        say(game, 'dealer ledger buy cyb-02')
        out = say(game, 'items')
        self.assertEqual(out[:2], ['Finds from jobs: none.', 'YOUR GEAR'])
        self.assertIn('  cyb-02   Crane-operator grip        (installed, arms)  ' + gear.item(game['Content'], 'cyb-02')['Reads'], out)
        self.assertIn('  gad-01   Pocket tide chart          (carried)  stops -3: percent; the quiet way round is on the chart', out)
        self.assertEqual(out[-1], 'Counting now: stops 3 percent fewer, in a run, integrity +1.')

    def test_it_saves_as_it_is(self):
        game = start()
        say(game, 'dealer thumbs buy gad-01')
        say(game, 'dealer teru buy con-01')
        say(game, 'gear use con-01')
        state = game['State']
        self.assertEqual(json.loads(json.dumps({k: state[k] for k in ('Gear', 'GearNext')})), {'Gear': {'gad-01': 1}, 'GearNext': {'Integrity': 2}})


class CrewGear(unittest.TestCase):
    def test_weapons_and_armour_are_a_guns_gear_with_the_rows_numbers(self):
        game = start()
        c = game['Content']
        mine = {g['Id']: g for g in gear.crew_gear(c, 'Gun')}
        self.assertEqual(sorted(mine), ['arm-01', 'arm-02', 'arm-03', 'arm-04', 'wpn-01', 'wpn-02', 'wpn-04', 'wpn-05', 'wpn-06'])
        self.assertEqual((mine['wpn-04']['Hit'], mine['wpn-01']['Hit'], mine['arm-03']['Guard'], mine['arm-01']['Guard']), (2, 1, -2, -1))
        self.assertEqual(mine['wpn-04']['What'], 'street damage +2: per hit  Hot: counts against you when scanned.')   # SH2-29: HotScan built
        self.assertNotIn('Guard', mine['wpn-01'])
        self.assertEqual(gear.crew_gear(c, 'Mage'), [])
        every = crewlife._gear(c, 'Gun')
        own = [g['Id'] for g in crewlife.rules(c)['Classes']['Gun']['Gear']]
        self.assertEqual([g['Id'] for g in every][:len(own)], own, 'the class\'s own gear first, as it was')
        self.assertEqual([g['Id'] for g in every][len(own):], [g['Id'] for g in sorted(mine.values(), key=lambda g: (g['Price'], g['Id']))], 'then the dealers\', cheapest first')
        self.assertEqual(len(crewlife.rules(c)['Classes']['Gun']['Gear']), len(own), 'the data is not written to')

    def test_a_crew_gun_who_has_one_is_better_for_it(self):
        game = start()
        state, c = game['State'], game['Content']
        say(game, 'hire brask')
        s = crewlife.sheet(state, c, 'brask')
        hit, guard = crewlife.bonus(state, c, 'brask', 'hit'), crewlife.bonus(state, c, 'brask', 'guard')
        s['Gear'] = list(s['Gear']) + ['wpn-04', 'arm-03']
        self.assertEqual((crewlife.bonus(state, c, 'brask', 'hit'), crewlife.bonus(state, c, 'brask', 'guard')), (hit + 2, guard - 2))

    def test_the_players_own_gear_waits_for_its_hook(self):
        game = start('gun')
        state, c = game['State'], game['Content']
        hit, guard = crewlife.bonus(state, c, 'you', 'hit'), crewlife.bonus(state, c, 'you', 'guard')
        state['Gear'] = {'wpn-01': 1, 'wpn-04': 1, 'arm-01': 1, 'arm-03': 1}
        self.assertEqual((crewlife.bonus(state, c, 'you', 'hit'), crewlife.bonus(state, c, 'you', 'guard')), (hit, guard), 'nothing, until YouGear is built')
        gear.book(c)['HooksBuilt'] = ['YouGear']
        self.assertEqual((crewlife.bonus(state, c, 'you', 'hit'), crewlife.bonus(state, c, 'you', 'guard')), (hit + 2, guard - 2), 'then the best of each, not the sum')
        self.assertEqual(gear.you_gear(dict(state, Gear={}), c, 'hit'), 0)


if __name__ == '__main__':
    unittest.main()
