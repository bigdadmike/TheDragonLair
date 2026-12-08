"""synergy.py - the companion's line bank. Ported by meaning from the reference's Test-SH.Synergy.ps1 (14 checks)."""
import os
import re
import unittest

from helpers import DATA, PACKAGE
from splithorizon import content, rng, state, synergy


class SynergyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bank = content.load_content(DATA)['Synergy']
        cls.lines = {}
        for moment in cls.bank['Moments']:
            for entry in moment['Lines']:
                cls.lines[(moment['Moment'], entry['Line'])] = entry['MinDeck']

    def setUp(self):
        rng.init(11)
        self.s = state.new_state('syn', 11)

    def body(self, said):
        self.assertTrue(said.startswith('sYn3rgy> '), said)
        return said[len('sYn3rgy> '):]

    def test_no_companion_line_lives_in_the_engine(self):
        for name in os.listdir(PACKAGE):
            if name.endswith('.py'):
                with open(os.path.join(PACKAGE, name), encoding='utf-8') as handle:
                    source = handle.read()
                self.assertIsNone(re.search(r"['\"]sYn3rgy> \w", source), name)
                self.assertNotIn('2400 baud', source)

    def test_after_a_run_every_line_is_a_line_of_its_moment(self):
        cases = [('success', 5, 'success'), ('success', 0, 'success_clean'), ('traced', 3, 'traced'), ('flatline', 3, 'flatline'), ('deckfail', 3, 'deckfail'), ('early', 3, 'early')]
        seen = set()
        for outcome, alarm, moment in cases:
            for _ in range(60):
                text = self.body(synergy.after_run(self.s, self.bank, outcome, ticks=23, alarm=alarm))
                self.assertNotRegex(text, r'\{.\}')
                unfilled = [line for (m, line) in self.lines if m == moment and line.replace('{0}', '23') == text]
                self.assertEqual(len(unfilled), 1, (moment, text))
                seen.add(text)
        self.assertGreater(len(seen), 20)
        self.assertEqual(synergy.after_run(self.s, self.bank, 'something else'), '')

    def test_the_deck_decides_what_it_has_to_say(self):
        high = {line.replace('{0}', '9') for (m, line), deck in self.lines.items() if m == 'success' and deck >= 2}
        self.assertTrue(high)
        street = [self.body(synergy.line(self.s, self.bank, 'success', ticks=9)) for _ in range(200)]
        self.assertEqual([t for t in street if t in high], [])
        self.s['Deck']['Chassis'] = 'top'
        top = [self.body(synergy.line(self.s, self.bank, 'success', ticks=9)) for _ in range(200)]
        self.assertGreater(len([t for t in top if t in high]), 0)
        self.assertEqual([synergy.deck_tier({'Deck': {'Chassis': c}}) for c in ('street', 'pro', 'top', 'wibble')], [1, 2, 3, 1])

    def test_the_other_slots_are_filled(self):
        self.s['Deck']['Chassis'] = 'top'
        for _ in range(60):
            for moment in ('rival_on_node', 'corp_reacts', 'rep_up', 'rep_down', 'merc_hired', 'world_turn'):
                text = synergy.line(self.s, self.bank, moment, ticks=7, runner='Saltwire', faction='Corvid Logistics', direction='up')
                self.assertNotRegex(text, r'\{.\}', moment)
        raw = [line for (m, line) in self.lines if '{R}' in line or '{F}' in line]
        self.assertTrue(raw, 'the bank has lines with runner or faction slots')

    def test_silence(self):
        self.assertEqual(synergy.line(self.s, self.bank, 'no_such_moment'), '')
        self.assertEqual(synergy.line(self.s, None, 'success'), '')
        self.assertEqual(synergy.line(self.s, {}, 'success'), '')
        before = rng.state()['Draws']
        self.s['Companion'] = False
        self.assertEqual(synergy.line(self.s, self.bank, 'success'), '')
        self.s['Companion'] = True
        self.s['Flags'].append('sysop-gone')
        self.assertEqual(synergy.line(self.s, self.bank, 'success'), '')
        self.assertEqual(rng.state()['Draws'], before, 'silence takes no draw')

    def test_a_dying_deck_glitches(self):
        tails = self.bank['GlitchTails']
        healthy = [synergy.line(self.s, self.bank, 'success', ticks=5) for _ in range(40)]
        self.assertFalse(any(text.endswith(tail) for text in healthy for tail in tails))
        self.s['Deck']['Integrity'] = 1
        dying = [synergy.line(self.s, self.bank, 'success', ticks=5) for _ in range(40)]
        glitched = [text for text in dying if any(text.endswith(' ' + tail) for tail in tails)]
        self.assertGreater(len(glitched), 30)
        for text in glitched:
            whole = [line.replace('{0}', '5') for (m, line) in self.lines if m == 'success']
            cut = self.body(text)
            self.assertTrue(any(line.startswith(cut[:cut.rfind(' ', 0, len(cut) - max(len(t) for t in tails if cut.endswith(t)))].rstrip()) for line in whole), text)

    def test_one_draw_a_line_two_when_it_glitches(self):
        before = rng.state()['Draws']
        synergy.line(self.s, self.bank, 'success')
        self.assertEqual(rng.state()['Draws'], before + 1)
        self.s['Deck']['Integrity'] = 0
        said = synergy.line(self.s, self.bank, 'flatline')
        self.assertIn(rng.state()['Draws'] - before, (2, 3))
        self.assertTrue(said.startswith('sYn3rgy> '))

    def test_which_lines_are_the_companions(self):
        self.assertTrue(synergy.is_companion_line('sYn3rgy> Hello.'))
        self.assertTrue(synergy.is_companion_line('SYSOP> Hello.'))
        self.assertFalse(synergy.is_companion_line('MARROW> Hello.'))
        self.assertFalse(synergy.is_companion_line('A line that mentions sYn3rgy> in passing.'))


if __name__ == '__main__':
    unittest.main()
