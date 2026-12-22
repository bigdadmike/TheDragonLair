"""P1_GEM-103 / P2_AH-07 (Altered Horizon v0.1.7): completes H2 steps b-d — Carrier standing across the Gate, sYn3rgy's arrival
echoes, echoes about YOU never in the home city, teller trust on broken rumours, clearing a Gate copy (Act 3), and {city}/{district} formatting."""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, 'tests'))

import altered
from altered import city, echoes, game
from test_h2 import fresh
from test_ah07_gate import at_gate


class Gem103Ah07Complete(unittest.TestCase):
    def test_version_is_017(self):
        self.assertIn(altered.VERSION, ('0.1.7', '0.1.8', '0.1.8.1', '0.1.8.2', '0.1.9', '0.1.10', '0.1.11', '0.1.12', '0.1.13'))     # 0.1.8 (GEM-205) builds on 0.1.7

    def test_all_echo_texts_are_ascii_no_exclamation_and_format_tokens(self):
        self.assertEqual(len(echoes.data()), 72)
        self.assertEqual(len(echoes.arrival_data()), 4)
        self.assertEqual(len(echoes.self_data()), 6)
        st = fresh(7)
        st['Copies'] = 3
        for e in echoes.all_data():
            raw = e['Text']
            self.assertTrue(raw.isascii(), e['Id'])
            self.assertNotIn('!', raw, e['Id'])
            rendered = echoes._say(e, st)
            self.assertNotIn('{', rendered, (e['Id'], rendered))
            self.assertNotIn('}', rendered, (e['Id'], rendered))
        # Specifically verify pre-existing W6, F2, F6 placeholders now resolve to real city/district names
        self.assertIn(st['City']['Name'], echoes._say(echoes.by_id('W6'), st))
        self.assertIn(game.here(st)['Name'], echoes._say(echoes.by_id('F2'), st))
        self.assertIn(game.here(st)['Name'], echoes._say(echoes.by_id('F6'), st))

    def test_syn3rgy_echo_on_arriving_in_each_new_city_not_on_return(self):
        st = at_gate(seed=7, creds=900)
        first = st['City']['Name']
        out1 = game.command(st, 'gate')
        self.assertIn('S1', st['Echoes'])
        self.assertEqual(st['Echoes']['S1'], 'held')
        self.assertTrue(any('sYn3rgy' in ln for ln in out1))

        # Returning to the first city is NOT a new city -> no S2 yet
        st['Creds'] = 900
        st['At'] = city.gate_id(st['City'])
        out_back = game.command(st, 'gate')
        self.assertEqual(st['City']['Name'], first)
        self.assertNotIn('S2', st['Echoes'])
        self.assertFalse(any('sYn3rgy' in ln for ln in out_back))

        # Back to second city, pay a bill, then cross to third (new) city -> S2 arrives
        st['Creds'] = 900
        st['At'] = city.gate_id(st['City'])
        game.command(st, 'gate')
        st['PaidHere'] = 1
        st['Creds'] = 900
        st['At'] = city.gate_id(st['City'])
        out3 = game.command(st, 'gate:new')
        self.assertIn('S2', st['Echoes'])
        self.assertTrue(any('sYn3rgy' in ln for ln in out3))

    def test_echoes_about_you_never_in_home_city_and_appear_and_settle_elsewhere(self):
        st = fresh(11)
        self.assertTrue(echoes.in_home_city(st))
        # Exhaust every power/world echo in home city and verify Y1..Y6 are STILL never picked in home city
        for e in echoes.data():
            echoes.cache(st)[e['Id']] = 'held'
        for night in range(1, 30):
            st['Night'] = night
            st.pop('RumourNight', None)
            self.assertIsNone(echoes.hear(st, game.here(st)['Power'], []))
            self.assertIsNone(echoes.witness(st, game.here(st)['Power'], [], key=str(night)))
            self.assertIsNone(echoes.run_record(st, game.here(st)['Power'], []))
        self.assertFalse(any(eid.startswith('Y') for eid in st['Echoes']))

        # Cross to second city: in_home_city is False, so Y1..Y6 are eligible and settle on runs
        st['Creds'] = 600
        st['At'] = city.gate_id(st['City'])
        game.command(st, 'gate')
        self.assertFalse(echoes.in_home_city(st))
        got_ru = echoes.hear(st, game.here(st)['Power'], [])
        self.assertIn(got_ru, ('Y1', 'Y2'))

        # Force both Y1 (true) and Y2 (false) grey, then run_record settles both outside home
        st['Echoes']['Y1'] = 'grey'
        st['Echoes']['Y2'] = 'grey'
        out_run = []
        got_re = echoes.run_record(st, game.here(st)['Power'], out_run)
        self.assertIn(got_re, ('Y5', 'Y6'))
        self.assertEqual(st['Echoes']['Y1'], 'held')
        self.assertEqual(st['Echoes']['Y2'], 'broken')

        # Cross BACK to the home city: in_home_city becomes True again!
        st['Creds'] = 600
        st['At'] = city.gate_id(st['City'])
        game.command(st, 'gate')
        self.assertTrue(echoes.in_home_city(st))

    def test_teller_trust_drops_on_broken_rumour_and_burned_teller_holds_back(self):
        st = fresh(5)
        teller = echoes.TELLERS[0]
        # Seed a false grey rumour attributed to this teller
        echoes.cache(st)['A1'] = 'grey'
        st['EchoTeller']['A1'] = teller
        out = []
        echoes.run_record(st, 'the Arcology Board', out)
        self.assertEqual(st['Echoes']['A1'], 'broken')
        self.assertEqual(echoes.teller_trust(st, teller), -1)
        self.assertTrue(any('loses a step of your trust' in ln for ln in out))

        # Burned teller holds back rumours on the street, without consuming RumourNight for honest tellers
        st['Night'] += 1
        out_street = []
        got = echoes.hear(st, 'the Arcology Board', out_street, teller=teller)
        self.assertIsNone(got)
        self.assertTrue(any('remembers the last bad rumour' in ln for ln in out_street))
        # Another teller on the next watch CAN still share tonight's rumour
        out_ok = []
        got2 = echoes.hear(st, 'the Arcology Board', out_ok, teller=echoes.TELLERS[1])
        self.assertIsNotNone(got2)

    def test_carrier_standing_moves_and_crosses_the_gate_while_street_heat_stays(self):
        # Pick a district whose power has at least one Carrier behind it
        st = fresh(42)
        backed_d = next(d for d in st['City']['Districts'] if city.behind(st['City'], d['Power']))
        st['At'] = backed_d['Id']
        buyer = backed_d['Power']
        carriers = city.behind(st['City'], buyer)
        rival = echoes.RIVALS[buyer]
        eid1 = next(e['Id'] for e in echoes.data() if e['Power'] == rival and e['Grade'] == 'RE')
        eid2 = [e['Id'] for e in echoes.data() if e['Power'] == rival and e['Grade'] == 'RE'][1]
        echoes.cache(st)[eid1] = 'held'
        echoes.cache(st)[eid2] = 'held'
        st['Heat'][buyer] = 4

        # Sell two echoes to buyer -> Carrier standing behind buyer reaches +2 (favoured)
        game.command(st, 'sell:' + eid1)
        st.pop('Fight', None)
        game.command(st, 'sell:' + eid2)
        st.pop('Fight', None)
        for c in carriers:
            self.assertEqual(echoes.carrier_standing(st, c), 2)

        # Cross the Gate: street Heat resets to {}, while CarrierStanding crosses intact!
        st['Creds'] = 600
        st['At'] = city.gate_id(st['City'])
        st['Watch'] = 0
        out_cross = game.command(st, 'gate')
        self.assertEqual(st['Heat'], {})
        for c in carriers:
            self.assertEqual(echoes.carrier_standing(st, c), 2)
        self.assertTrue(any('On the Carrier trunk behind' in ln for ln in out_cross))

        # In the new city, any power backed by one of those favoured Carriers gets +1 on talk/bluff
        new_backed = next(p for p in city.POWERS if set(city.behind(st['City'], p)) & set(carriers))
        pts = game.parts(st, 'Charm', way='talk', mood='booming', power=new_backed)
        self.assertIn((1, 'a Carrier file in your favour'), pts)
        cache_txt = '\n'.join(echoes.lines(st))
        self.assertIn('CARRIER FILES (crosses the Line):', cache_txt)

    def test_clearing_a_copy_via_splice_clerk_and_via_transit_authority_run(self):
        st = at_gate(seed=7, creds=900)
        game.command(st, 'gate')  # City 2, Copies = 1
        st['Copies'] = 4          # weekly bill = 270
        self.assertEqual(game.bill_now(st), 270)
        st['Creds'] = 600
        st['At'] = city.gate_id(st['City'])
        st['Watch'] = 0

        # 1. District door clear:copy scrubs 1 copy (4 -> 3, bill 270 -> 260) for 120 creds, 0 TA heat, 1 watch (0.1.8: Clock GEM-199 s4)
        cmds = [c for _, c in game.options(st)]
        self.assertIn('clear:copy', cmds)
        out = game.command(st, 'clear:copy')
        self.assertEqual(st['Copies'], 3)
        self.assertEqual(game.bill_now(st), 260)
        self.assertEqual(st['Creds'], 480)
        self.assertEqual(st['Heat'].get(city.GATE_HOLDER, 0), 0)
        self.assertTrue(any('burns the parity strip' in ln for ln in out))

        # 2. Passing a Transit Authority run scrubs another copy for free out of the side data (3 -> 2, bill 260 -> 250)
        st['Job'] = {'Key': 'run:ta', 'Kind': 'run', 'Ability': 'Tech', 'Text': 'A fixer\'s run on the Transit Authority Ledger',
                     'Tier': 3, 'Pay': 600, 'In': game.WAYS_IN[:3], 'Out': game.WAYS_OUT[:3],
                     'Power': city.GATE_HOLDER, 'Mood': 'booming', 'Run': {'Tier': 3},
                     'Beat': 1, 'Misses': 0, 'Short': False, 'Shaken': False, 'Marks': ['clean']}
        st['RunResult'] = 'passed'
        st['RunSummary'] = {'Loot': 120, 'Status': 'out', 'Flatline': False}
        out_run = []
        game.run_take(st, 'run:jack', out_run)
        self.assertEqual(st['Copies'], 2)
        self.assertEqual(game.bill_now(st), 250)
        self.assertTrue(any('four-second continuity buffer with your own handle' in ln for ln in out_run))


if __name__ == '__main__':
    unittest.main()
