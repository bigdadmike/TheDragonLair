"""Checks ssgms-words_v1.json against the SSGMS tools as they stand (Shakespeare, SS-09). Exit 0 = green."""
import json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..', '..')
d = json.load(open(os.path.join(HERE, 'ssgms-words_v1.json'), encoding='utf-8'))
forge = open(os.path.join(ROOT, 'SSGMS_Map_Forge.html'), encoding='utf-8').read()
bad = []
def strs(js): return [s.replace("\\'", "'") for s in re.findall(r"'((?:[^'\\]|\\')*)'", js)]
boss_line = re.search(r'^const BOSS=\{.*?\};?\s*$', forge, re.M | re.S)
bl = forge[forge.index('const BOSS={'):]
bl = bl[:bl.index('};') + 2] if '};' in bl else bl.split('\n', 1)[0]
boss = set(s for s in strs(bl) if ' ' in s)
says = d['MasterSays']
for k in boss - set(says): bad.append('BOSS in the Forge has no lines: %r' % k)
for k in set(says) - boss: bad.append('lines for a master the Forge does not have: %r' % k)
for k, v in says.items():
    if len(v) != 4: bad.append('%r has %d lines, not 4' % (k, len(v)))
fb = strs(re.search(r'FACT_B=\[(.*?)\]', forge).group(1))
if sorted(d['Names']['Say']) != sorted(fb): bad.append('Say keys %s != FACT_B %s' % (sorted(d['Names']['Say']), sorted(fb)))
def lint(where, s):
    if not s.isascii(): bad.append(where + ': not ASCII')
    if '!' in s: bad.append(where + ': exclamation mark')
    if "'" in s: bad.append(where + ': apostrophe (breaks a single-quoted JS paste)')
for k, v in says.items():
    for i, s in enumerate(v): lint('%s[%d]' % (k, i), s)
TOK = {'%T', '%F', '%G', '%S', '%P', '%R', '%O', '%N', '%H', '%W', '%X', '%FROM', '%UPDOWN'}
def walk(node, where):
    if isinstance(node, str):
        if where.endswith('_about'): return
        lint(where, node)
        for t in re.findall(r'%[A-Z]+', node):
            if t not in TOK: bad.append('%s: unknown token %s' % (where, t))
    elif isinstance(node, list): [walk(x, '%s[%d]' % (where, i)) for i, x in enumerate(node)]
    elif isinstance(node, dict): [walk(v, '%s.%s' % (where, k)) for k, v in node.items()]
walk(d['Tracker'], 'Tracker')
N = d['Names']
for land, p in N['PlaceByLand'].items():
    if len(p['Front']) != 10 or len(p['Back']) != 10 or len(set(p['Back'])) != 10: bad.append('place %s: want 10 FRONT, 10 different BACK' % land)
    if len(N['BynameByLand'][land]) != 12: bad.append('byname %s: want 12' % land)
if len(N['First']) != 60 or len(set(N['First'])) != 60: bad.append('First: want 60 different')
SCREENED = 'Petra Bram Una Tegan Maud Jory Hester Nesta Hywel Ebba Wenna Osric Ines Bryn Sorrel Harrow'.split()
allnames = N['First'] + sum(N['BynameByLand'].values(), [])
for n in SCREENED:
    if n in allnames: bad.append('screened-out name is back: ' + n)
old = strs(re.search(r'const FIRST=\[(.*?)\]', forge).group(1))
for n in set(N['First']) & set(old): bad.append('First %s is already in the Forge FIRST pool' % n)
n_lines = sum(map(len, says.values()))
print('ssgms-words_v1.json: %d masters (%d lines) vs %d in the Forge BOSS; %d first names; %d problems' % (len(says), n_lines, len(boss), len(N['First']), len(bad)))
for b in bad: print('  BAD', b)
sys.exit(1 if bad else 0)
