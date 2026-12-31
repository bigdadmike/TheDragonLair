"""GEM-717: on a PC whose newest Python has no pygame, the game still starts (PC-Ops, Windows, 2026-12-22).

There is no Windows here, so a small reader below runs the .cmd files the way cmd.exe would, for the few commands they use, with a make-believe
PC: which Pythons it has, and which of them have or can get pygame. It is no proof about Windows; PC-Ops' double click is."""
import glob
import os
import re
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CMDS = sorted(os.path.basename(p) for p in glob.glob(os.path.join(ROOT, '*.cmd')))
PLAYS = [c for c in CMDS if c.startswith('Play-')]
CAN_GET = ('3.10', '3.11', '3.12', '3.13')                 # pygame 2.6.1 has ready copies for these


class PC:
    """have: {'3.13': True}: a Python and whether pygame is on it. py: is there a py command. store: Windows' empty "python" stand-in."""
    def __init__(self, have, py=True, python=None, online=True):
        self.have, self.py, self.python, self.online = dict(have), py, python, online
        self.ran, self.said, self.pips, self.links, self.paused, self.lines = [], [], [], 0, 0, 0

    def which(self, words):
        if words[0] == 'python':
            return self.python, words[1:]
        if words[0] != 'py' or not self.py:
            return None, words[1:]
        m = re.match(r'-3(\.\d+)?$', words[1])
        assert m, words
        if m.group(1):
            return (words[1][1:] if words[1][1:] in self.have else None), words[2:]
        new = sorted(self.have, key=lambda v: int(v.split('.')[1]))
        return (new[-1] if new else None), words[2:]

    def program(self, line):
        assert self.env.get('PYTHON_MANAGER_AUTOMATIC_INSTALL') == 'false', 'looking for a Python must not download one'
        """A program's exit code."""
        line = re.sub(r'\s*2?>nul', '', line).strip()
        if line.startswith('powershell '):
            self.links += 1
            return 0
        words = line.split()
        assert words[0] in ('py', 'python'), line
        ver, rest = self.which(words)
        if ver is None:
            return 9009 if words[0] == 'python' or not self.py else -1610612730      # Python's install manager (PC-Ops, 12-30): below zero
        rest = ' '.join(rest)
        if rest.startswith('-c "import sys; sys.exit(0 if sys.version_info >= (3, 10)'):
            return 0 if int(ver.split('.')[1]) >= 10 else 1
        if rest == '-c "import pygame"':
            return 0 if self.have[ver] else 1
        if rest.startswith('-m pip install --user --only-binary pygame pygame'):
            self.pips.append(ver)
            if self.online and ver in CAN_GET:
                self.have[ver] = True
                return 0
            return 1
        assert rest.startswith('view\\'), rest
        self.ran.append((ver, rest))
        return 0 if self.have[ver] else 1

    # the reader
    def play(self, name, args=''):
        self.env, self.err = {}, 0
        self.run(name, None, [name, args])
        return self

    def run(self, name, label, args):
        path = os.path.join(ROOT, *name.split('\\'))
        with open(path, 'rb') as h:
            lines = h.read().decode('ascii').split('\r\n')
        at = 0 if label is None else self.find(lines, label)
        while at < len(lines):
            self.lines += 1
            assert self.lines < 3000, 'going round in a ring'
            to = self.one(name, lines, self.fill(lines[at], args), args)
            if to == 'eof':
                return
            at = at + 1 if to is None else self.find(lines, to)

    @staticmethod
    def find(lines, label):
        hits = [i for i, l in enumerate(lines) if l.strip().lower() == ':' + label.lower()]
        assert len(hits) == 1, (label, hits)
        return hits[0] + 1

    def fill(self, line, args):
        line = line.replace('%~dp0', 'HERE\\').replace('%*', args[1] if args[0].endswith('.cmd') else '')
        line = re.sub(r'%~1', lambda m: args[1].strip('"'), line)
        line = re.sub(r'%1', lambda m: args[1], line)
        line = line.replace('%%', '\0')
        line = line.replace('%errorlevel%', str(self.err))
        line = re.sub(r'%(\w+)%', lambda m: 'HERE' if m.group(1) == 'CD' else self.env.get(m.group(1), ''), line)
        return line.replace('\0', '%%')

    def one(self, name, lines, s, args):
        s = s.strip().lstrip('@')
        low = s.lower()
        if not s or s[0] == ':' or low.startswith(('rem ', 'setlocal', 'echo off', 'cd ')):
            return None
        if low.startswith('echo'):
            self.said.append(s[5:])
            return None
        if low == 'pause':
            self.paused += 1
            return None
        m = re.match(r'if (not )?(errorlevel (\d+)|defined (\w+)|exist "([^"]*)") (.*)$', s)
        if m:
            if m.group(3):
                yes = self.err >= int(m.group(3))
            elif m.group(4):
                yes = bool(self.env.get(m.group(4)))
            else:
                yes = os.path.exists(os.path.join(ROOT, *m.group(5).split('\\')))
            return self.one(name, lines, m.group(6), args) if yes != bool(m.group(1)) else None
        m = re.match(r'if (not )?"([^"]*)"=="([^"]*)" (.*)$', s)
        if m:
            return self.one(name, lines, m.group(4), args) if (m.group(2) == m.group(3)) != bool(m.group(1)) else None
        m = re.match(r'for %%(\w) in \(([^)]*)\) do (.*)$', s)
        if m:
            for x in m.group(2).split():
                assert self.one(name, lines, m.group(3).replace('%%' + m.group(1), x), args) is None
            return None
        m = re.match(r'goto (:?)(\w+)$', s)
        if m:
            return m.group(2)
        m = re.match(r'set "(\w+)=(.*)"$', s)
        if m:
            self.env[m.group(1)] = m.group(2)
            return None
        m = re.match(r'call :(\w+) ?(.*)$', s)
        if m:
            self.run(name, m.group(1), [m.group(1), m.group(2)])
            return None
        m = re.match(r'call "([^"]+)"$', s)
        if m:
            self.run(m.group(1), None, [m.group(1), ''])
            return None
        assert not low.startswith(('if', 'for', 'call', 'set', 'goto', '(', ')')), s
        self.err = self.program(s)
        return None


class Launchers(unittest.TestCase):
    def test_the_files(self):
        self.assertIn('Install-Game.cmd', CMDS)
        self.assertTrue(PLAYS)
        for name in CMDS + ['tools/pick-python.cmd']:
            with open(os.path.join(ROOT, name), 'rb') as h:
                raw = h.read()
            raw.decode('ascii')
            self.assertEqual(raw.count(b'\n'), raw.count(b'\r\n'), name + ': Windows needs its own line ends to find a label')
            if name != 'tools/pick-python.cmd':
                self.assertIn(b'call "tools\\pick-python.cmd"', raw)
                self.assertNotIn(b'py -3', raw)

    def test_michaels_pc(self):                             # 3.15 is the newest and has no pygame; 3.13 has it
        for name in PLAYS:
            pc = PC({'3.15': False, '3.13': True}).play(name)
            self.assertEqual([v for v, _ in pc.ran], ['3.13'], name)
            self.assertEqual((pc.pips, pc.paused, pc.said), ([], 0, []))
        pc = PC({'3.15': False, '3.13': True}).play('Install-Game.cmd')
        self.assertEqual((pc.pips, pc.links), ([], 1))
        self.assertIn('  Python found: py -3.13', pc.said)

    def test_the_one_that_has_pygame_comes_first(self):
        for name in PLAYS:
            pc = PC({'3.15': False, '3.13': False, '3.12': True}).play(name)
            self.assertEqual((pc.ran[0][0], pc.pips), ('3.12', []))
            pc = PC({'3.15': True, '3.13': False}).play(name)               # some day 3.15 has it too
            self.assertEqual((pc.ran[0][0], pc.pips), ('3.15', []))

    def test_pygame_is_added_to_one_that_can_have_it(self):
        for name in PLAYS:
            pc = PC({'3.15': False, '3.14': False, '3.13': False}).play(name)
            self.assertEqual((pc.pips, [v for v, _ in pc.ran]), (['3.13'], ['3.13']))
        pc = PC({'3.15': False, '3.12': False}).play('Install-Game.cmd')
        self.assertEqual((pc.pips, pc.links), (['3.12'], 1))

    def test_only_the_newest(self):                         # it says what to do, and does not open and shut
        for name in PLAYS:
            pc = PC({'3.15': False}).play(name)
            self.assertEqual((pc.ran, pc.paused), ([], 1))
            self.assertIn('Python 3.13', ' '.join(pc.said))
        pc = PC({'3.15': False}).play('Install-Game.cmd')
        self.assertEqual((pc.links, pc.paused), (0, 1))
        self.assertIn('Python 3.13', ' '.join(pc.said))

    def test_no_python_and_an_old_one(self):
        for have, py in (({}, True), ({}, False), ({'3.9': True}, True)):
            for name in CMDS:
                pc = PC(have, py=py).play(name)
                self.assertEqual((pc.ran, pc.pips, pc.links, pc.paused), ([], [], 0, 1), (name, have))
                self.assertIn('Python 3.13', ' '.join(pc.said))

    def test_no_py_command(self):
        for name in PLAYS:
            pc = PC({'3.12': True}, py=False, python='3.12').play(name)
            self.assertEqual(pc.ran[0][0], '3.12')

    def test_what_it_starts_is_there(self):
        for name in PLAYS:
            ran = PC({'3.13': True}).play(name, '--load').ran[0][1].split()
            self.assertTrue(os.path.exists(os.path.join(ROOT, *ran[0].split('\\'))), ran)


class Installer(unittest.TestCase):
    def test_an_old_shortcut_that_is_not_there_is_no_failure(self):
        """PC-Ops, 2026-12-22 20:11: both shortcuts were made, and the installer said they were not."""
        with open(os.path.join(ROOT, 'Install-Game.cmd'), encoding='utf-8', newline='') as f:
            text = f.read()
        line = next(ln for ln in text.split('\r\n') if 'CreateShortcut' in ln)
        self.assertLess(line.index('Test-Path -LiteralPath $q'), line.index('Move-Item'))
        for gone in ('Remove-Item', '.Delete(', ' del ', 'rmdir', 'erase'):                  # Doc 2050: an installer moves, and never deletes
            self.assertNotIn(gone.lower(), text.lower())
        self.assertIn('Downloads\\_Delete', line)
        self.assertTrue(line.endswith('} catch { exit 1 }; exit 0"'), line[-60:])
        self.assertIn("$ErrorActionPreference = 'Stop'; try {", line)


class Icon(unittest.TestCase):
    def test_the_window_wears_the_games_own(self):
        try:
            import pygame
        except ImportError:
            self.skipTest('pygame is not installed')
        import sys
        if not os.path.exists(os.path.join(ROOT, 'view', 'winicon.py')):
            self.skipTest('this game had its own icon already')
        sys.path.insert(0, os.path.join(ROOT, 'view'))
        import winicon
        for ico in glob.glob(os.path.join(ROOT, '*.ico')):
            self.assertEqual(winicon.picture(ico).get_size(), (64, 64))
        self.assertFalse(winicon.put_on('not there.ico'))
        self.assertTrue(pygame)


if __name__ == '__main__':
    unittest.main()
