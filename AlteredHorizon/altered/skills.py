"""skills.py - what a life in the city teaches (data/skills.json; Gandor, 2026-12-23 01:36, 12:19, 13:06).
Eighteen skills. Each covers one or two of the ways a check is made. A pass made that way counts one for its skill, and the 6th and
the 16th pass each give a rank (3rd and 8th for Field Medicine and Bargaining): +1 to every check made that way. Two are chosen at
the start (career's page after Work) and begin with a rank. After the sixth bill every DC is one higher, but not in Story. Fourteen
feats: when the 1st, 3rd and 6th bill is paid, one is chosen of three. What is owed waits in the life: st['SkillPick'] (how many
skills are still to choose, for a life made before 0.1.18), st['FeatsOwed'] (the bills whose feat is not chosen), st['FeatPick']
(the three on the table). A life with no st['Skills'] is one from before."""
import json
import os
import random

_DATA = {}
ABILITIES = ['Grit', 'Reflex', 'Wits', 'Nerve', 'Charm', 'Tech']


def data():
    if not _DATA:
        with open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'data', 'skills.json'), encoding='utf-8') as h:
            _DATA.update(json.load(h))
    return _DATA


def on(st):
    return isinstance(st.get('Skills'), dict)


def has(st, feat):
    return on(st) and feat in st.get('Feats', [])


def by_id(feat):
    return next(f for f in data()['Feats'] if f['Id'] == feat)


def skill_by_id(sid):
    return next((s for s in data()['Skills'] if s['Id'] == sid), None)


def ranks(skill):
    """The passes needed for each rank: this skill's own, or the shared list."""
    return (skill or {}).get('Ranks') or data()['Ranks']


def marker_every():
    """Bills between Call In a Marker uses (1 = once a bill; 2 = once every second bill)."""
    return int(data().get('MarkerEvery', 1))


def marker_rate_words():
    return 'once a bill' if marker_every() == 1 else 'once every second bill'


def marker_ready(st):
    return has(st, 'call-marker') and st.get('Paid', 0) - st.get('MarkerBill', -99) >= marker_every()


def clean_papers_ready(st):
    return has(st, 'clean-papers') and st.get('CleanPaperBill') != st.get('Paid', 0)


def begin(st, known):
    """A new life: the two she chose begin with a rank."""
    st['Skills'] = {i: ranks(skill_by_id(i))[0] for i in known}
    st['Feats'] = []


def owed(st):
    """A life made before 0.1.18 is opened: two skills to choose, and a feat for each of those bills already paid. True when it was one."""
    if on(st) or st.get('Over'):
        return False
    begin(st, [])
    st['SkillPick'] = data()['Start']
    if not st.get('Job') and not st.get('Fight') and not st.get('Strike'):
        st['Screen'] = 'district'                            # kept on the board or in the room: asked now, and not after the next move
    st['FeatsOwed'] = [b for b in data()['FeatBills'] if b <= st.get('Paid', 0)]
    return True


def push(st):
    """The city pushes back: 1 on every DC once this many bills are paid. Story has none."""
    return 1 if on(st) and st['Paid'] >= data()['PushBill'].get(st['C']['Style'], 10 ** 6) else 0


def paid(st, out):
    """A bill has just been paid."""
    if not on(st):
        return
    if st['Paid'] == data()['PushBill'].get(st['C']['Style']):
        out.append(data()['Pushed'])
    if st['Paid'] in data()['FeatBills']:
        st.setdefault('FeatsOwed', []).append(st['Paid'])
        if st['Paid'] == st['FeatsOwed'][0]:
            out.append(data()['Offer'])


def waiting(st):
    """Something is to be chosen, and this is the place for it: on the street, with no job, run or fight in hand."""
    if not on(st) or st.get('Over') or st.get('Fight') or st.get('Job') or st.get('Strike') or st['Screen'] != 'district':
        return False
    if st.get('SkillPick') or st.get('FeatPick'):
        return True
    if st.get('FeatsOwed'):                                  # the same three however often it is loaded
        bill = st['FeatsOwed'][0]
        free = [f['Id'] for f in data()['Feats'] if f['Id'] not in st['Feats']]
        st['FeatPick'] = sorted(random.Random('feat|%s|%d' % (st['City']['Seed'], bill)).sample(free, 3))
        return True
    return False


def picks(st):
    if st.get('SkillPick'):
        ab = st.get('SkillAbility')
        if not ab:
            return [('%s: %s' % (a, ', '.join(s['Name'] for s in data()['Skills'] if s['Ability'] == a)), 'know:%s' % a) for a in ABILITIES]
        return [('%s. %s.%s' % (s['Name'], s['What'], (' ' + s['Note']) if s.get('Note') else ''), 'know:%s' % s['Id'])
                for s in data()['Skills'] if s['Ability'] == ab and not rank(st, s)] + [('Back.', 'back')]
    return [('%s. %s' % (by_id(i)['Name'], by_id(i)['Does']), 'feat:%s' % i) for i in st.get('FeatPick', [])]


def choose(st, cmd, out):
    """One answer to picks(st)."""
    if cmd not in [c for _, c in picks(st)]:
        return
    what = cmd.split(':')[-1]
    if cmd.startswith('feat:'):
        st['Feats'].append(what)
        st.pop('FeatPick')
        st['FeatsOwed'].pop(0)
        f = by_id(what)
        out.append('%s %s: %s' % (f['Said'], f['Name'], f['Does'][0].lower() + f['Does'][1:]))
    elif cmd == 'back':
        st.pop('SkillAbility')
    elif what in ABILITIES:
        st['SkillAbility'] = what
    else:
        s = skill_by_id(what)
        st['Skills'][what] = max(st['Skills'].get(what, 0), ranks(s)[0])
        st.pop('SkillAbility')
        st['SkillPick'] -= 1
        out.append('%s %s, rank 1: +1 to %s.' % (s['Said'], s['Name'], s['What'][0].lower() + s['What'][1:]))


def _feat_label(st, fid):
    name = by_id(fid)['Name']
    if fid == 'clean-papers':
        return '%s (%s)' % (name, 'ready' if clean_papers_ready(st) else 'used')
    if fid == 'call-marker':
        return '%s (%s)' % (name, 'ready' if marker_ready(st) else 'used')
    return name


def page(st):
    """The sheet's lines: what she has learned, best first, and her feats."""
    if not on(st):
        return []
    tale = sorted(((rank(st, s), s, int(st['Skills'].get(s['Id'], 0))) for s in data()['Skills'] if st['Skills'].get(s['Id'])),
                  key=lambda x: (-x[0], -x[2], x[1]['Name']))

    def far(s, r, n):                                           # Gandor 12-23 12:19: show the count, here and not on the buttons
        need = ranks(s)[r:r + 1]
        return ' (%d of %d)' % (n, max(1, need[0] - (2 if has(st, 'fast-learner') else 0))) if need else ''
    known, new = ([(s, r, k) for r, s, k in tale if bool(r) == w] for w in (True, False))
    return ['Skills: %s.' % (', '.join('%s %d%s' % (s['Name'], r, far(s, r, k)) for s, r, k in known) or 'none yet. You learn by doing')] + (
        ['Learning: %s.' % ', '.join('%s%s' % (s['Name'], far(s, r, k)) for s, r, k in new)] if new else []) + (
        ['Feats: %s.' % ', '.join(_feat_label(st, i) for i in st['Feats'])] if st.get('Feats') else [])


def of(way):
    return next((s for s in data()['Skills'] if way in s['Ways']), None)


def rank(st, skill):
    n = int(st['Skills'].get(skill['Id'], 0))
    return sum(1 for need in ranks(skill) if n >= max(1, need - (2 if has(st, 'fast-learner') else 0)))


def part(st, way):
    """[(bonus, name)] for a check made this way."""
    s = of(way) if on(st) and way else None
    return [(rank(st, s), s['Name'])] if s and rank(st, s) else []


def used(st, way):
    """A pass made this way. Returns the line for a new rank, or ''."""
    s = of(way) if on(st) else None
    if s is None:
        return ''
    was = rank(st, s)
    st['Skills'][s['Id']] = int(st['Skills'].get(s['Id'], 0)) + 1
    now = rank(st, s)
    return '%s %s is now rank %d: %+d to %s.' % (s['Said2' if now > 1 else 'Said'], s['Name'], now, now, s['What'][0].lower() + s['What'][1:]) if now > was else ''
