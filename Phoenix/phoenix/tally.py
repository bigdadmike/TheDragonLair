"""What each of the crew did in the Prelude (0.9.6). By hand: eighteen Parts, and the last page said how the clocks stood and not one word about the four
who had walked it. Read from what the game has just said (st['Out']), after every choice, so nothing else has to keep count. No die, no drawing."""

import re

ROLL = re.compile(r'^\[ROLL\] (.+?), (.+?): d20 (\d+)')
DMG = re.compile(r'^  (\d+) damage')
CHARGE = re.compile(r'^(.+?) (?:throws a breach grenade|throws a charge|reads a rite, and it burns): ')
BACK = re.compile(r"^(.+?)(?:'s medkit| sees to | runs Patch on )[^:]*: (\d+) back")
KEYS = ('Felled', 'Dealt', 'Best', 'Made', 'Tried', 'Twenties', 'Back', 'Fell')


def whose(st, name):
    """The hero a line is about: themselves, their drone, their second blade."""
    return next((h['Name'] for h in st['Crew'] if name == h['Name'] or name.startswith(h['Name'] + "'s ")), None)


def read(st):
    """Add up what was said since the last choice."""
    if not st.get('Crew') or st['Screen'] == 'own':
        return
    if 'Deeds' not in st:
        st['Deeds'] = {'From': st.get('Part', 0)}
    D, by, thrower = st['Deeds'], None, None
    row = lambda n: D.setdefault(n, dict.fromkeys(KEYS, 0))
    for ln in st['Out']:
        m = CHARGE.match(ln)
        if m:
            by, thrower = None, whose(st, m.group(1))
            continue
        m = BACK.match(ln)
        if m and whose(st, m.group(1)):
            row(whose(st, m.group(1)))['Back'] += max(0, int(m.group(2)))
            continue
        m = ROLL.match(ln)
        if m:
            who, by = whose(st, m.group(1)), None
            if thrower and who is None and ', Dexterity save: ' in ln:                 # a charge: what each of them took
                got = re.search(r'(?:HALF|FULL): (\d+)\. (.*)$', ln)
                if got:
                    row(thrower)['Dealt'] += int(got.group(1))
                    row(thrower)['Felled'] += not re.search(r'\d+ left\.', got.group(2))
                continue
            thrower = None
            if who is None:
                continue
            r = row(who)
            r['Twenties'] += int(m.group(3)) == 20
            if ln.endswith(' HIT.'):
                by = who
            elif not ln.endswith(' MISS.') and re.search(r'(SUCCESS|FAILED)\.?', ln):
                r['Tried'] += 1
                r['Made'] += 'SUCCESS' in ln
            continue
        m = DMG.match(ln)
        if m and by:
            r, n = row(by), int(m.group(1))
            r['Dealt'] += n
            r['Best'] = max(r['Best'], n)
            r['Felled'] += not re.search(r' has \d+ left\.$', ln)
            by = None
    was = set(D.get('Down', []))
    now = [h['Name'] for h in st['Crew'] if h.get('Down')]
    for n in now:
        row(n)['Fell'] += n not in was
    D['Down'] = now


NUMBER = 'no one two three four five six seven eight nine ten eleven twelve'.split()


def say(n):
    return NUMBER[n] if n < len(NUMBER) else str(n)


def times(n):
    return {1: 'once', 2: 'twice'}.get(n, say(n) + ' times')


def lines(st):
    """One line for each of them, for the last page; [] when nothing was counted."""
    D, out = st.get('Deeds') or {}, []
    for h in st['Crew']:
        r = D.get(h['Name'])
        if not r:
            continue
        o = []
        if r['Felled'] or r['Dealt']:
            o.append(('put down %s of them' % say(r['Felled']) if r['Felled'] else 'put down nobody, and hurt a few') + (', the hardest blow %d' % r['Best'] if r['Best'] else ''))
        if r['Tried']:
            o.append('made %d of %d checks' % (r['Made'], r['Tried']))
        if r['Back']:
            o.append('gave %d hit points back' % r['Back'])
        if r['Twenties']:
            o.append('threw %s' % ('a natural 20' if r['Twenties'] == 1 else say(r['Twenties']) + ' natural 20s'))
        o.append('went down %s' % times(r['Fell']) if r['Fell'] else 'never went down')
        if h.get('Mutations'):
            o.append('came back with something of the breach in them')
        out.append('%s: %s.' % (h['Name'], '; '.join(o)))
    return out


# ---------------------------------------------------------------------------- the same in the cities, where a fight is told in a line or two
ASKED = re.compile(r'^\[ROLL\] (.+?), .+?: d20 (\d+) .*\. (SUCCESS|FAILED)')
HITS = re.compile(r' (?:hits|burns) (.+) for (\d+)$|: (.+) takes (\d+)$')
GOT = re.compile(r'(\d+) back$')
CITY = ('Dealt', 'Best', 'Made', 'Tried', 'Twenties', 'Back', 'Fell')


def _mine(c, name):
    return c.setdefault('deeds', {}).setdefault(name, dict.fromkeys(CITY, 0))


def fought(c, f):
    """What each of the crew did in a fight, from its own log. It may be asked as often as you like: what was counted is not counted again."""
    who = [h['name'] for h in f.crew]
    new, f.tallied = f.log[getattr(f, 'tallied', 0):], len(f.log)
    for x in new:
        n = next((w for w in who if x.startswith(w)), None)
        if not n:
            continue
        r, m, b = _mine(c, n), HITS.search(x), GOT.search(x)
        if x == n + ' is down':
            r['Fell'] += 1
        elif m:
            k = int(m.group(2) or m.group(4))
            r['Dealt'] += k
            r['Best'] = max(r['Best'], k)
        elif b:
            r['Back'] += int(b.group(1))


def rolled(c, out):
    """The dice of a round, from what the city has just said."""
    who = [h['name'] for h in c['crew']]
    for x in out:
        m = ASKED.match(x)
        if m and m.group(1) in who:
            r = _mine(c, m.group(1))
            r['Tried'] += 1
            r['Made'] += m.group(3) == 'SUCCESS'
            r['Twenties'] += m.group(2) == '20'


def carried(st):
    """The Prelude's count goes with them: {name: row}."""
    return {k: {x: v.get(x, 0) for x in CITY} for k, v in (st.get('Deeds') or {}).items() if isinstance(v, dict)}


def city_lines(c):
    """One line for each of them; [] when nothing was counted (a game from before 0.9.6)."""
    out = []
    for h in c['crew']:
        r = (c.get('deeds') or {}).get(h['name'])
        if not r:
            continue
        o = []
        if r['Tried']:
            o.append('made %d of %d checks%s' % (r['Made'], r['Tried'], '' if not r['Twenties'] else ', one of them on a natural 20' if r['Twenties'] == 1 else ', %s of them on a natural 20' % say(r['Twenties'])))
        if r['Dealt']:
            o.append('dealt %s damage, the hardest blow %d' % ('{:,}'.format(r['Dealt']), r['Best']))
        if r['Back']:
            o.append('gave %s hit points back' % '{:,}'.format(r['Back']))
        o.append('went down %s' % times(r['Fell']) if r['Fell'] else 'never went down')
        out.append('%s: %s.' % (h['name'], '; '.join(o)))
    if out and c.get('deeds_from'):
        out.append('(Counted since day %d. Nobody was counting before that.)' % c['deeds_from'])
    return out
