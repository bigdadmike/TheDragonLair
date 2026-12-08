"""shell.py - ported by meaning from the reference's Test-SH.Shell.ps1 (27 checks)."""
import unittest

from helpers import ROOT  # noqa: F401
from splithorizon import shell


class ShellTests(unittest.TestCase):
    def test_splitting(self):
        self.assertEqual(shell.split_line('scan'), ['scan'])
        self.assertEqual(shell.split_line('run "two words" --deep'), ['run', 'two words', '--deep'])
        self.assertEqual(shell.split_line(''), [])
        self.assertEqual(shell.split_line('    '), [])
        self.assertEqual(shell.split_line('run ""'), ['run', ''])
        self.assertEqual(shell.split_line('run\tn2'), ['run', 'n2'])
        self.assertEqual(shell.split_line('  a   b  '), ['a', 'b'])
        self.assertEqual(shell.split_line('pre"fix ed"post'), ['prefix edpost'])
        self.assertEqual(shell.split_line(None), [])

    def test_an_open_quote_is_an_error(self):
        with self.assertRaisesRegex(shell.ShellError, 'Unterminated quote'):
            shell.split_line('run "n2')

    def test_parse(self):
        command = shell.parse('LS "two words" n3 --Deep')
        self.assertEqual(command, {'Verb': 'scan', 'Arguments': ['two words', 'n3'], 'Options': ['deep'], 'Raw': 'LS "two words" n3 --Deep'})
        self.assertEqual(shell.parse(''), {'Verb': '', 'Arguments': [], 'Options': [], 'Raw': ''})
        self.assertEqual(shell.parse('Wibble x')['Verb'], 'wibble')

    def test_aliases(self):
        pairs = {'ls': 'scan', 'cd': 'connect', 'cp': 'copy', 'rm': 'wipe', 'exit': 'jackout', '?': 'help', 'sleep': 'wait'}
        self.assertEqual({alias: shell.parse(alias + ' x')['Verb'] for alias in pairs}, pairs)
        self.assertTrue(all(shell.is_verb(verb) for verb in pairs.values()))

    def test_verbs(self):
        self.assertTrue(shell.is_verb('RUN'))
        self.assertFalse(shell.is_verb('nope'))
        self.assertFalse(shell.is_verb(''))
        self.assertEqual(len(shell.VERBS), 23)       # 14, the mage's five, use, read and jam (the diehard pass), disarm (the trap pass)
        self.assertEqual(sorted(shell.VERBS), list(shell.VERBS))


if __name__ == '__main__':
    unittest.main()
