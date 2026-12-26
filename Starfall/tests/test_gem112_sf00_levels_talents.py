"""P1 GEM-112 / P1 SF-00 (SF-96): Starfall levels 1 to 20 milestones, talents and boarding HP matching the TTRPG book."""
import copy
import json
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)

from starfall import (  # noqa: E402
    BUILD,
    VERSION,
    boarding,
    commissions,
    core,
    game,
    glossary,
    negotiate,
    portdeck,
    rng,
    rulecards,
    sector,
    ship as shipmod,
    shipfight,
    specialty,
    systems,
    talents,
    trade,
    travel,
    trustdesk,
)
from tools import soak  # noqa: E402

FIX = os.path.join(HERE, 'tests', 'fixtures', 'sf_saltmere_day16.json')


def launched_captain(ready_idx=0, seed=17):
    st = game.new_game(seed)
    for cmd in ('style:thick', 'dice:game', 'ready:%d' % ready_idx, 'ship:Marigold', 'tail:charted'):
        game.command(st, cmd)
    n = 0
    while st['Screen'] in ('create', 'scene', 'arrive', 'portcard') and n < 100:
        opts = game.view(st)['Options']
        game.command(st, opts[0]['Cmd'])
        n += 1
    if st['Screen'] == 'port':
        game.command(st, 'sub:sheet')
        while st['Screen'] in ('create', 'scene', 'arrive', 'portcard') and n < 120:
            opts = game.view(st)['Options']
            game.command(st, opts[0]['Cmd'])
            n += 1
    st['Screen'] = 'port'
    st['Sub'] = ''
    return st


class TestGem112Sf00LevelsTalents(unittest.TestCase):
    def test_version_and_book_xp_table(self):
        self.assertEqual(VERSION, '0.15.10')
        self.assertEqual(BUILD, 'GEM-724')
        rows = talents.data()['Levels']
        self.assertEqual([r['Level'] for r in rows], list(range(1, 21)))
        # REV-01 CHANGE 1: next level costs current level * 100; total at L20 is 19,000 XP
        running = 0
        for lv in range(1, 21):
            self.assertEqual(talents.level_row(lv)['TotalXp'], running)
            running += core.need_xp(lv)
        self.assertEqual(talents.level_row(20)['TotalXp'], 19000)

    def test_boarding_hp_matches_rev01_book_ruling(self):
        # REV-01 CHANGE 6: Level 1 HP = 10 + END mod + 2 * terms -> Juno 18, Bram 17, Lyra 20
        ready = core.data()['Ready']
        juno_l1 = dict(ready[0], Level=1)
        bram_l1 = dict(ready[1], Level=1)
        lyra_l1 = dict(ready[2], Level=1)
        self.assertEqual(boarding.captain_hp(juno_l1), 18)
        self.assertEqual(boarding.captain_hp(bram_l1), 17)
        self.assertEqual(boarding.captain_hp(lyra_l1), 20)
        # Lyra (Survey Service) earns 100 XP on her first jump to Kettle -> reaches Level 2 (20 + 2 = 22 HP)
        lyra_kettle = launched_captain(2)
        self.assertEqual((lyra_kettle['Pc']['Level'], boarding.captain_hp(lyra_kettle['Pc'])), (2, 22))
        # SF-91: +2 HP per level (+3 when END mod >= +1; Bram has END 10 -> mod +1)
        juno_l5 = dict(juno_l1, Level=5)
        bram_l5 = dict(bram_l1, Level=5)
        self.assertEqual(boarding.captain_hp(juno_l5), 18 + 2 * 4)
        self.assertEqual(boarding.captain_hp(bram_l5), 17 + 3 * 4)

    def test_full_level_1_to_20_walk_and_caps(self):
        st = launched_captain(0)
        pc = st['Pc']
        core.gain_xp(st, 19000, 'twenty cycles of command')
        self.assertEqual(pc['Level'], 20)
        self.assertEqual(pc['Picks'], 19)
        self.assertEqual(pc['AbilityPicks'], 5)          # Levels 4, 8, 12, 16, 19
        self.assertEqual(pc['LegendAbilityPicks'], 2)    # Level 20 Legend of the Tail (+1 to any two)
        self.assertEqual(pc['TalentPicks'], [1, 1, 2, 2, 3, 3, 3, 4, 4, 4])
        self.assertEqual(pc['MilestonePicks'], ['favor', 'mastery', 'decree'])
        for mid in ('signature-edge', 'hardened-crew', 'brokered-name', 'fleet-voice',
                    'veterans-ledger', 'sector-standing', 'legend-of-the-tail'):
            self.assertTrue(talents.has_milestone(st, mid), mid)
        self.assertEqual(talents.skill_cap(pc), 8)

        # Spend all progression choices cleanly through Train
        game.command(st, 'sub:train')
        guard = 0
        while talents.pending_count(pc) > 0 and guard < 100:
            guard += 1
            opts = [o['Cmd'] for o in game.view(st)['Options']]
            pick = next(c for c in opts if c.startswith(('ability:', 'train:', 'talent:', 'ms:')))
            game.command(st, pick)
        self.assertEqual(talents.pending_count(pc), 0)
        self.assertEqual(len(pc['Talents']), 10)
        self.assertNotIn('coalition-broker', pc['Talents'])
        self.assertIsNotNone(pc.get('Mastery'))
        self.assertIsNotNone(pc.get('Decree'))
        # At Level 11+, skills can train above 6 up to 8
        self.assertTrue(any(v > 6 for v in pc['Skills'].values()))

    def test_tabletop_only_talents_and_levels_screen_listed_honestly(self):
        st = launched_captain(0)
        game.command(st, 'sub:sheet')
        v = game.command(st, 'sub:levels')
        body = '\n'.join(v['Text'])
        self.assertIn('LEVELS 1 TO 20, MILESTONES AND TALENTS', body)
        self.assertIn('Coalition Broker [TABLETOP ONLY]', body)
        self.assertIn('TABLETOP-ONLY RULES & CLAUSES', body)
        # Glossary & rulecards have entries for the new buttons and talents
        self.assertEqual(glossary.describe('Coalition Broker')[0], 'rule')
        self.assertEqual(glossary.describe('Overpressure Drive')[0], 'rule')
        self.assertIsNotNone(rulecards.describe('sub:levels'))
        self.assertIsNotNone(rulecards.describe('talent:trim-the-margin'))

    def test_tier1_and_tier2_economy_and_port_talents(self):
        st = launched_captain(0)
        here = sector.here(st)
        st['Marks'] = 50000
        st['Ship']['Cargo'] = {}

        # Trim the Margin: first two lots on a port visit suffer no price step; still never pumps money
        st['Pc']['Talents'].append('trim-the-margin')
        g = next(x for x in trade.GOODS if trade.sells(here, x))
        p0 = trade.buy_price(st, here, g, 0)
        p1 = trade.buy_price(st, here, g, 1)
        self.assertGreater(p1, p0)
        self.assertEqual(trade.cost_of(st, here, g, 2), 2 * p0)
        trade.buy(st, here, g, 2)
        # Second buy on same port visit uses normal movement
        self.assertGreater(trade.cost_of(st, here, g, 2), 2 * trade.buy_price(st, here, g, 0))

        # Jury-Rig: patches 1 hull or damaged drive free once per span
        st['Pc']['Talents'].append('jury-rig')
        st['Ship']['Hp'] = st['Ship']['MaxHp'] - 2
        before_mk = st['Marks']
        self.assertTrue(talents.use_jury_rig(st))
        self.assertEqual(st['Ship']['Hp'], st['Ship']['MaxHp'] - 1)
        self.assertEqual(st['Marks'], before_mk)
        self.assertFalse(talents.use_jury_rig(st))  # once per span

        # Ear to the Dock: waiting a day in port automatically hears a market tip
        st['Pc']['Talents'].append('ear-to-the-dock')
        v = game.command(st, 'wait:1')
        self.assertTrue(any('Ear to the Dock:' in line for line in v['Text']))

        # Cold Calculation & Brokered Name in commission negotiation
        st['Pc']['Talents'].append('cold-calculation')
        st['Pc']['Milestones'].append('brokered-name')
        offer = {'Kind': 'courier', 'Target': 'S02', 'By': 60, 'Pay': 4000, 'Weeks': 2, 'Salvage': 20, 'Support': False}
        negotiate.ensure(offer)
        self.assertIn((1, 'Brokered Name'), negotiate._parts(st))
        self.assertTrue(talents.use_cold_calc(st, offer, 'pay'))
        self.assertEqual(offer['Pay'], 4400)
        self.assertFalse(talents.use_cold_calc(st, offer, 'pay'))  # once per cycle

        # Shadow Bulkhead: 2 lots of contraband stay hidden even when a customs roll fails (natural 1)
        st['Pc']['Talents'].append('shadow-bulkhead')
        st['Ship']['Spec'] = [{'Id': 'contraband', 'Day': st['Day'], 'Paid': 4000, 'Short': False},
                              {'Id': 'contraband', 'Day': st['Day'], 'Paid': 4000, 'Short': False}]
        law_before = st.get('Law', 0)
        keep_rand = rng.randint
        rng.randint = lambda a, b: 1
        try:
            specialty.customs(st, here)
        finally:
            rng.randint = keep_rand
        self.assertEqual(len(st['Ship']['Spec']), 2)
        self.assertEqual(st.get('Law', 0), law_before)

    def test_boarding_and_shipfight_and_travel_talents(self):
        st = launched_captain(1)  # Bram Okafor
        st['Pc']['Talents'].extend(['first-through-the-hatch', 'field-surgeon', 'quick-burn',
                                    'target-the-turret', 'wing-commander', 'fleet-tactician'])
        st['Pc']['Milestones'].extend(['signature-edge', 'fleet-voice'])

        # Boarding: First Through the Hatch (+2 dmg on first hit) & Field Surgeon (free patch, medic still fires)
        st['Ship']['Crew'] = [{'Name': 'Emre Pike', 'Role': 'Medic', 'Skill': 'Medic', 'Level': 2, 'Pay': 1000}]
        boarding.start(st, 'raiders')
        f = st['Boarding']
        f['Side'][0]['Hp'] = 5  # wound captain so Field Surgeon heals captain while Emre still fires
        keep_rand = rng.randint
        rng.randint = lambda a, b: min(b, max(a, 15 if (a, b) == (1, 20) else 3))
        try:
            st['Out'] = []
            boarding.act(st, 'patch')
        finally:
            rng.randint = keep_rand
        joined = '\n'.join(st['Out'])
        self.assertIn('Field Surgeon:', joined)
        self.assertIn('First Through the Hatch: +2 damage', joined)
        self.assertIn('Emre Pike, gun at', joined)  # medic STILL fired!
        st['Screen'] = 'port'
        st.pop('Boarding', None)

        # Shipfight: Target the Turret (-2 aim instead of -4), Quick Burn (+2 Evade on range shift), Wing Commander intercept
        st['Ship']['Bays'] = 2
        st['Ship']['Fighters'] = 2
        foe = shipfight.make_foe('raider', 'LL', 'Test Raider')
        shipfight.start(st, [foe], band='medium')
        self.assertEqual(shipfight._aim_mod(st), -2)
        st['Fight']['Out'] = 2
        shipfight.act(st, 'close')
        if st['Fight']:
            self.assertGreaterEqual(st['Fight']['EvadeWas'], 1)  # +2 Quick Burn (or +1 if Signature Edge spent -1)
        st['Fight'] = None
        st['Screen'] = 'port'

        # Overpressure Drive: 1-span Tern jumps 2 reaches
        st['Pc']['Talents'].append('overpressure-drive')
        st['Ship']['Fuel'] = 4
        r1 = set(sector.reach(st, 1))
        r2 = [i for i in sector.reach(st, 2) if i not in r1]
        self.assertTrue(r2)
        target_2 = r2[0]
        self.assertEqual(travel.can_go(st, target_2, overpressure=False), 'That is beyond one span for this ship.')
        self.assertEqual(travel.can_go(st, target_2, overpressure=True), '')
        travel.depart(st, target_2, overpressure=True)
        self.assertEqual(st['At'], target_2)
        self.assertTrue(any('Overpressure Drive:' in line for line in st['Out']))

    def test_unshakeable_paper_sector_standing_name_on_hull_and_decrees(self):
        st = launched_captain(0)
        # Move to Anchorhold (hub)
        anchor = next(s['Id'] for s in st['Sector']['Systems'] if s['Name'] == 'Anchorhold')
        st['At'] = anchor
        st['Rep']['CH'] = 2
        st['Pc']['Milestones'].append('sector-standing')
        # Even with 400k balance on a 350k used Tern (0 equity), friendly hub grants 25,000 mk word-collateral
        st['Ship']['Balance'] = 400000
        self.assertEqual(trustdesk.unmortgaged(st), 25000)

        # Unshakeable Paper negates a 3rd missed payment / repossession on Admin DC 15 pass
        st['Pc']['Talents'].append('unshakeable-paper')
        st['Pc']['Skills']['Admin'] = 6
        st['Marks'] = 0
        st['Difficulty'] = 'thick'
        st['PaperFalls'] = 4
        st['Ship']['Missed'] = 2
        st['Day'] = st['Due'] + 1
        keep_rand = rng.randint
        rng.randint = lambda a, b: 18
        try:
            shipmod.month_end(st)
        finally:
            rng.randint = keep_rand
        self.assertNotEqual(st['Screen'], 'over')
        self.assertEqual(st['Ship']['Missed'], 0)
        self.assertIn('unshakeable-paper-used', st['Flags'])

        # Name on the Hull refunds berthing & halves fuel cost for the port call
        st['Pc']['Talents'].append('name-on-the-hull')
        base_fuel = shipmod.span_fuel_cost(st['Ship'])
        self.assertTrue(talents.invoke_name_hull_port(st))
        self.assertEqual(shipmod.span_fuel_cost(st['Ship'], st), base_fuel // 2)
        self.assertEqual(shipmod.berth_fee(sector.here(st), st), 0)

        # Level 20 Free-Port Charter waives berthing everywhere permanently
        st['Pc']['Decree'] = 'free-port-charter'
        other = next(s for s in st['Sector']['Systems'] if s['Id'] != anchor and s.get('Pattern'))
        self.assertEqual(shipmod.berth_fee(other, st), 0)

    def test_legacy_save_migration_zero_rng_drift_and_retroactive_catchup(self):
        with open(FIX, encoding='utf-8') as f:
            raw = json.load(f)
        st = game.load(FIX)
        self.assertEqual(rng.state()['Draws'], raw['Draws'])  # 0 RNG drift on real legacy save
        self.assertEqual(st['Pc']['ProgressedTo'], raw['Pc']['Level'])
        if raw['Pc']['Level'] >= 2:
            self.assertEqual(st['Pc']['TalentPicks'], [1])

        # Simulate a legacy Level 8 save (had Level=8 without ProgressedTo / Talents / Milestones)
        legacy8 = copy.deepcopy(raw)
        legacy8['Pc']['Level'] = 8
        for k in ('Talents', 'TalentPicks', 'Milestones', 'MilestonePicks', 'ProgressedTo'):
            legacy8['Pc'].pop(k, None)
        tmp = os.path.join(tempfile.mkdtemp(), 'legacy8.json')
        with open(tmp, 'w', encoding='utf-8') as f:
            json.dump(legacy8, f)
        st8 = game.load(tmp)
        self.assertEqual(rng.state()['Draws'], raw['Draws'])  # STILL 0 RNG draws consumed!
        self.assertEqual(st8['Pc']['ProgressedTo'], 8)
        self.assertEqual(st8['Pc']['TalentPicks'], [1, 1, 2, 2])
        self.assertEqual(st8['Pc']['MilestonePicks'], ['favor'])
        self.assertIn('signature-edge', st8['Pc']['Milestones'])
        self.assertIn('hardened-crew', st8['Pc']['Milestones'])

    def test_bot_campaign_shows_levels_by_day(self):
        rows = [soak.play(seed, 350, 'merc') for seed in (1, 2, 3)]
        summary = soak.level_timeline(rows)
        self.assertIn('levels by day:', summary)
        self.assertTrue(any(int(s['Pc']['Level']) >= 2 for s in rows))
        self.assertIn('L2@d', summary)


if __name__ == '__main__':
    unittest.main()
