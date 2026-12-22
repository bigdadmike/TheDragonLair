"""Children of the Rift: the Metasphere as a PLACE (RIFT-00 step 3, NetRunner 12-14).

A dive is a walk through a site: nodes joined by data streams, on three layers (the Surface, the Deep, the Fractured).
At every node you do what Chapter 8 says a diver can do: FIND, BREAK, HIDE, FIGHT, RUN; or come out. Every rule and
number here is Chapter 8's (story/04_metasphere-and-gear.md) unless a line says "spike" (mine, for Gandor to rule).
Lifted in shape from Split Horizon 2's run (a seeded node map, an alarm that hunts you) and Altered Horizon's
(d20 checks shown before you choose). No pygame, no screen: options(dive) says what can be done and its odds,
act(dive, cmd) does it and returns the lines. Seeded: the same seed is the same site and the same dice.

  generate(seed, depth, difficulty)   a site: {'nodes': {id: node}, 'start', 'goal', 'want'}
  start(site, crew, seed, ...)        a dive: avatars with Integrity (full every dive), AC 10 + INT + firewall
  options(dive) / act(dive, cmd)      the walk
  bot(dive, plan)                     plays it; journal(dive) is its shorthand log

Characters are rules.py's (rules.new_crew()); from_hero() takes game.py's hero dicts.
"""
import json, os, random
from . import rules

HERE = os.path.dirname(os.path.abspath(__file__))
_WORDS = None

SAVE_DC = 13            # Chapter 8: data storm and digital virus, Intelligence save DC 13
CUT_DC = 13             # Chapter 8: cut a virus out, Metasphere DC 13
FIND_PUBLIC, FIND_HIDDEN = 10, 15      # Chapter 8, the Surface
BREAK_DC = {'company': 15, 'power': 18}   # Chapter 8, the Deep
GATE_DC = 18            # Chapter 8, Gates: Vaultlore DC 18
MASTER_DC = 2           # Gandor 12-22 12:29: on Master the net's own DCs (find, break, gate, the save, cutting a virus out) are 2 harder, as everywhere else
CHASE_FAR, CHASE_START = 4, 2          # R2 addendum 6 (Gandor 12-14 16:46): FOUR steps apart you are gone (Chapter 8 said five: 64 % away in 6.0 rolls; four is 69 % in 3.8). A chase starts two apart
ALARM_TURNS = 4         # spike: after an alarm, the sentries reach your node in four actions
SENTRY_RANK = {'company': 2, 'power': 3}  # sentries by the site's owner (rules.foe ranks)
SENTRY_N = {'company': 2, 'power': 2}     # Gandor 15:02: a company's net is TWO rank 2 sentries; a power's two rank 3
SENTRY_NAMES = ('the near sentry', 'the far sentry', 'the third sentry', 'the fourth sentry')   # Gandor 15:00: name them (stand-ins)
VOICE_COST = 1                            # Gandor 14:34: listening to the Sleeper's voice costs 1 Strain


def words():
    global _WORDS
    if _WORDS is None:
        with open(os.path.join(HERE, '..', 'data', 'metasphere.json'), encoding='utf-8') as h:
            _WORDS = json.load(h)
    return _WORDS


def line(key, **kw):
    t = words()['Lines'][key].format(**kw)
    if key in ('chase_start', 'chase_gone'):                       # RIFT-17 hand-play: the words still said "Five" after R2 addendum 6 made it four
        t = t.replace('Five', {3: 'Three', 4: 'Four', 5: 'Five', 6: 'Six'}.get(CHASE_FAR, str(CHASE_FAR)))
    return t


def net_dc(base, difficulty):
    """One of the net's own DCs at this table. A sentry's watch is not one of them: that goes by its rank."""
    return base + (MASTER_DC if difficulty == 'master' else 0)


# ---------------------------------------------------------------------------- the site
def _node(r, nid, kind, **kw):
    k = words()['Kinds'][kind]
    n = {'id': nid, 'kind': kind, 'layer': k['Layer'], 'name': r.choice(k['Names']), 'look': list(k['Look']),
         'exits': [], 'hidden': [], 'done': False}
    named = words().get('NodeLooks', {}).get(n['name'])                  # Shakespeare: a look for each named node, in place of the kind's one line
    if named:
        n['look'] = [named]
    n.update(kw)
    return n


def generate(seed, depth='deep', owner='company', difficulty='thick', sentries=None, voice=False):
    """A site by seed. depth 'deep': the Surface, then a company's (or a power's) network: a firewall, a sentry's round,
    an archive with the file. depth 'fractured': the same, and below it the cracked net: a storm or a virus, an echo,
    a mirror, and a Gate. want: 'file' (deep) or 'gate' (fractured). A hidden stream on the Surface goes round the firewall.
    sentries: (rank, how many) in place of the owner's usual. voice: the Sleeper's voice can be heard (a FLAG, off unless asked:
    Gandor 14:34, not simmed; only ever in the Deep layer of a power's site)."""
    r = random.Random('metasphere-%s-%s-%s' % (seed, depth, owner))
    nodes, order = {}, []

    def add(kind, **kw):
        nid = 'n%d' % (len(nodes) + 1)
        nodes[nid] = _node(r, nid, kind, **kw)
        order.append(nid)
        return nid

    def link(a, b):
        nodes[a]['exits'].append(b)
        nodes[b]['exits'].append(a)

    rank, many = sentries or (SENTRY_RANK[owner], SENTRY_N[owner])
    p1 = add('plaza')
    p2 = add('plaza')
    link(p1, p2)
    fw = add('firewall', dc=net_dc(BREAK_DC[owner], difficulty), locked=True)
    link(p2, fw)
    se = add('sentry', rank=rank, foes=many, seen=False)
    link(fw, se)
    ar = add('archive', holds='file' if depth == 'deep' else 'intel')
    link(se, ar)
    side = add('archive', holds='intel')                      # a side room: intel that helps below
    link(se, side)
    co = add('conduit')
    link(ar, co)
    nodes[p1]['hidden'].append(se)                            # the unlisted stream: Find DC 15 on the first plaza, round the firewall
    goal, want = ar, 'file'
    if depth == 'fractured':
        hz = add(r.choice(['storm', 'virus']))
        link(co, hz)
        ec = add('echo', sort=r.choice(['talks', 'repeats', 'fights']), rank=rank)
        link(hz, ec)
        mi = add('mirror')
        link(ec, mi)
        ga = add('gate', dc=net_dc(GATE_DC, difficulty), open=False)
        link(mi, ga)
        hz2 = add('storm' if nodes[hz]['kind'] == 'virus' else 'virus')   # the other hazard, on a way round the mirror
        link(ec, hz2)
        link(hz2, ga)
        goal, want = ga, 'gate'
    tells = list(words().get('Tells') or ['a stream'])                    # Gandor 15:00: one thing to tell each unknown stream by
    tr = random.Random('tells-%s-%s-%s' % (seed, depth, owner))             # (its own stream, so a seed's site is the site it was)
    tr.shuffle(tells)
    for i, nid in enumerate(order):
        nodes[nid]['tell'] = tells[i % len(tells)]
    sn = list(words().get('SentryNames') or [])                            # Shakespeare: sentries have names, no repeats in a site
    tr.shuffle(sn)
    return {'seed': seed, 'depth': depth, 'owner': owner, 'difficulty': difficulty, 'nodes': nodes, 'order': order,
            'start': p1, 'goal': goal, 'want': want, 'sentry': {'rank': rank, 'n': many, 'names': sn}, 'voice': bool(voice) and owner == 'power'}


# ---------------------------------------------------------------------------- the divers
def avatar(ch, firewall=1, whole=False):
    """Chapter 8, Diving: Intelligence in place of Strength and Dexterity; AC 10 + INT + firewall (a deck's +1 to +3);
    Integrity its own pool, full at the start of every dive unless worn down earlier that day (RIFT-18 SQ5: Yusra's best chair starts whole)."""
    im = rules.mod(ch['int'])
    p = rules.prof(ch['level'])
    a = ch['attack']
    imax = rules.integrity_max(ch['hp_max'], p, ch.get('net_native', False))
    cur = imax if (whole or ch.get('integrity') is None) else max(1, min(imax, int(ch['integrity'])))
    return {'name': ch['name'], 'key': ch.get('key'), 'ch': ch, 'int': im, 'prof': p,
            'meta': rules.skill_bonus(ch, 'Metasphere'), 'vault': rules.skill_bonus(ch, 'Vaultlore'),
            'save': im + (p if ch.get('cls') == 'Technomancer' else 0),        # spike: a Technomancer is proficient in INT saves
            'ac': 10 + im + firewall, 'atk': p + im, 'dice': tuple(a['dice']), 'plus': im, 'weapon': a['name'],
            'integrity_max': imax,
            'integrity': cur, 'out': False, 'virus': False}


def from_hero(h):
    """A rules.py character from one of game.py's heroes (the sheet in data/iconics.json), so a dive can start from a saved game."""
    ab = {k.lower(): v for k, v in h['Abilities'].items()}
    atk = h.get('Attack') or {}
    ch = {'name': h['Name'], 'key': h.get('Key'), 'cls': h.get('Class', ''), 'level': h.get('Level', 3), 'hp_max': h['MaxHp'], 'hp': h['Hp'],
          'skills': dict(h.get('Skills', {})), 'strain': h.get('Strain', 0), 'mutations': 0, 'bp': h.get('BpLeft', 0), 'bp_max': h.get('Bp', 0),
          'attack': {'name': atk.get('Name', 'code'), 'dice': tuple(atk.get('Dice', (1, 8))[:2])}, 'net_native': bool(h.get('NetNative'))}
    ch.update(ab)
    return ch


def start(site, crew, seed=None, firewall=1, chair=False, loose_page=False, thimble=False):
    """Go under. crew: rules.py characters (each needs a rig or a trait; the caller decides who dives).
    chair (SQ5): Yusra's best chair, one dive starts with Integrity whole. loose_page (SQ6): one chase starts one step further ahead."""
    if chair:
        for ch in crew:
            ch.pop('integrity', None)
    d = {'site': site, 'at': site['start'], 'avatars': [avatar(c, firewall, whole=chair) for c in crew], 'dice': rules.Dice(seed),
         'alarm': None, 'chase': None, 'fight': None, 'seen': False, 'found': [], 'intel': 0, 'turns': 0, 'over': None,
         'visited': [site['start']], 'mapped': False, 'log': [], 'journal': [],
         'chair_used': bool(chair), 'loose_page': bool(loose_page), 'loose_page_used': False, 'thimble': bool(thimble)}
    if chair:
        d['log'].append("Half an hour on Yusra's best chair first: every diver goes under with Integrity whole.")
        _note(d, 'THING q45 chair')
    d['log'].append(line('dive_in'))
    _note(d, 'IN %s seed %s %s/%s' % (site['start'], site['seed'], site['depth'], site['owner']))
    _arrive(d)
    return d


def standing(d):
    return [a for a in d['avatars'] if not a['out']]


def lead(d, skill='meta'):
    """Who makes the check: the standing avatar best at it (the crew's diver)."""
    return max(standing(d), key=lambda a: a[skill])


def here(d):
    return d['site']['nodes'][d['at']]


def _note(d, text):
    d['journal'].append('t%d %s' % (d['turns'], text))


def aim(d):
    """What the dive is for, in a line (Doc RIFT-09 BAD 3; Shakespeare's aim_ lines): for the side of the screen."""
    W = words()['Lines']
    if d.get('got') and 'aim_got' in W:
        return W['aim_got']
    return W.get('aim_%s' % d['site']['want'], 'You came for: the %s.' % d['site']['want'])


def journal(d):
    """The bot's shorthand log (the owner's rule: bots journal too, in shorthand)."""
    return list(d['journal'])


def pct(bonus, dc):
    """The chance a d20 + bonus meets dc, in whole percent (no auto-miss on a 1: Chapter 10)."""
    return max(0, min(100, (21 - (dc - bonus)) * 5))


# ---------------------------------------------------------------------------- hurting and leaving
def _hurt(d, a, dmg, out):
    a['integrity'] = max(0, a['integrity'] - dmg)
    a['ch']['integrity'] = max(1, a['integrity'])
    if a['integrity'] == 0 and not a['out']:
        a['out'] = True
        fb = d['dice'].d(1, 6, what='feedback (%s)' % a['name'])             # Chapter 8: at 0 Integrity you are dumped
        a['ch']['hp'] = max(1, a['ch'].get('hp', a['ch']['hp_max']) - fb)
        rises = rules.add_strain(a['ch'], d['dice'], 1, why='dumped from the dive')
        out.append(line('dumped', who=a['name'], fb=fb))
        for x in rises:
            out.append('[ROLL] %s, the mutation die: d20 %d vs Strain %d. %s%s' % (a['name'], x['roll'], x['strain'], rules.mut_text(x) if x['mutated'] else 'Nothing yet.', rules.coil_note(x)))
        _note(d, 'DUMP %s fb%d' % (a['name'].split()[0], fb))
        if not standing(d):
            out.append(line('all_dumped'))
            d['over'] = 'dumped'
            d['fight'] = d['chase'] = None
            _note(d, 'OVER dumped')


def _save(d, a, what, out):
    dc = net_dc(SAVE_DC, d['site']['difficulty'])
    r = rules.check(d['dice'], a['save'], dc, who=a['name'], skill='Intelligence save')
    out.append('[ROLL] %s, Intelligence save (%s): d20 %d %+d = %d vs DC %d. %s' % (a['name'], what, r['d20'], a['save'], r['total'], dc, 'SUCCESS' if r['ok'] else 'FAILED'))
    return r['ok']


def _storm(d, out):
    """Chapter 8, Data storm: every avatar in the area, Intelligence save DC 13 or 2d6 psychic to Integrity."""
    for a in list(standing(d)):
        if _save(d, a, 'the data storm', out):
            out.append(line('storm_safe', who=a['name']))
        else:
            dmg = d['dice'].d(2, 6, what='data storm')
            out.append(line('storm_hit', who=a['name'], dmg=dmg))
            _hurt(d, a, dmg, out)
    _note(d, 'STORM left ' + ' '.join('%s%d' % (a['name'][0], a['integrity']) for a in d['avatars']))


def _virus_tick(d, out):
    """Chapter 8, Digital virus: lose 1d6 Integrity at the start of each turn until it is cut out."""
    for a in list(standing(d)):
        if a['virus']:
            dmg = d['dice'].d(1, 6, what='virus')
            out.append(line('virus_tick', who=a['name'], dmg=dmg))
            _hurt(d, a, dmg, out)


# ---------------------------------------------------------------------------- arriving
def _arrive(d):
    n, out = here(d), d['log']
    L = words()['Layers'][n['layer']]
    out.append('%s: %s.' % (L['Name'].upper(), n['name']))
    out.extend(n['look'])
    if n['kind'] == 'gate' and d.get('thimble') and not n.get('thimble_said'):
        n['thimble_said'] = True
        out.append("In a pocket, the old man's brass thimble is warm.")
    _note(d, '@%s %s' % (d['at'], n['kind']))
    if d['over']:
        return
    if n['kind'] == 'storm' and not n['done']:
        n['done'] = True
        _storm(d, out)
    elif n['kind'] == 'virus' and not n['done']:
        n['done'] = True
        a = lead(d)
        if not _save(d, a, 'the virus', out):
            a['virus'] = True
            out.append(line('virus_in', who=a['name']))
            _note(d, 'VIRUS %s' % a['name'].split()[0])
    elif n['kind'] == 'echo' and not n['done']:
        n['done'] = True
        if n['sort'] == 'talks':
            clue = d['dice'].choice(words()['Clues'])
            out.append(line('echo_talks', clue=clue))
            d['intel'] += 1                                              # spike: a clue is intel (advantage at the Gate)
            _note(d, 'ECHO talks +intel')
        elif n['sort'] == 'repeats':
            out.append(line('echo_repeats'))
            _note(d, 'ECHO repeats')
        else:
            out.append(line('echo_fights'))
            _fight_start(d, [rules.foe(n['rank'], 'Echo', d['site']['difficulty'])], out)
    elif n['kind'] == 'mirror' and not n['done']:
        n['done'] = True
        a = lead(d)
        out.append(line('mirror'))
        m = {'n': '%s\'s reflection' % a['name'], 'rank': 0, 'hp': a['integrity_max'], 'hp_max': a['integrity_max'], 'ac': a['ac'],
             'atk': a['atk'], 'dmg': None, 'dice': a['dice'], 'plus': a['plus'], 'construct': False, 'mirror': True}   # Chapter 8: your stats
        _fight_start(d, [m], out)


def _fight_start(d, foes, out):
    d['fight'] = {'foes': foes, 'round': 0}
    d['chase'] = None
    d['seen'] = True
    out.append('A fight: %s.' % ', '.join('%s (AC %d, %d)' % (f['n'], f['ac'], f['hp']) for f in foes))
    _note(d, 'FIGHT ' + ','.join('%s:%d' % (f['n'].split()[0], f['hp']) for f in foes))


def _sentries(d, n=None):
    s = d['site']
    many = n or s['sentry']['n']
    foes = [rules.foe(s['sentry']['rank'], 'Sentry', s['difficulty']) for _ in range(many)]
    for i, f in enumerate(foes):
        names = s['sentry'].get('names') or []
        if names:
            f['n'] = names[i % len(names)]
        elif many > 1:
            f['n'] = SENTRY_NAMES[i % len(SENTRY_NAMES)]
            f['n'] = f['n'][0].upper() + f['n'][1:]
        f['roll'] = (2, 6, f['dmg'] - 7)                                   # Gandor 15:00: 2d6 + 3 reads better than a flat 10 (the same average)
    return foes


def _chase_start(d, out, steps=CHASE_START):
    if d.get('loose_page') and steps == CHASE_START:
        d['loose_page'] = False
        d['loose_page_used'] = True
        steps = CHASE_START + 1
        out.append('The runner\'s loose page: a single road, in pencil, "if they are behind you." You start one step further ahead.')
        _note(d, 'THING q46 loose_page')
    d['chase'] = {'steps': steps}
    d['fight'] = None
    out.append(line('chase_start', steps=steps))
    _note(d, 'CHASE %d' % steps)


# ---------------------------------------------------------------------------- what can be done
def options(d):
    """[{'cmd', 'label', 'pct'}]: what the divers can do now. pct is the chance shown on the button (None: no die)."""
    if d['over']:
        return []
    o = []
    n = here(d)
    L = lead(d)
    at = lambda base: net_dc(base, d['site']['difficulty'])      # noqa: E731
    if d['fight']:
        f = min([x for x in d['fight']['foes'] if x['hp'] > 0] or d['fight']['foes'], key=lambda x: x['hp'])   # Doc RIFT-09: the one they will strike, not one already down
        o.append({'cmd': 'fight', 'label': 'Fight: every avatar strikes, %s first (the chance is your best diver\'s to hit)' % f['n'].replace('The ', 'the '), 'pct': pct(max(a['atk'] for a in standing(d)), f['ac'])})
        if not any(x.get('mirror') for x in d['fight']['foes']):
            o.append({'cmd': 'run', 'label': 'Run: break off, and they follow (a chase)', 'pct': None})
        o.append({'cmd': 'out', 'label': 'Come out: an action; each of them gets a swing first', 'pct': None})
        return o
    if d['chase']:
        sb = 3 + d['site']['sentry']['rank']
        o.append({'cmd': 'flee', 'label': 'Run: Metasphere against theirs (%d steps between you)' % d['chase']['steps'], 'pct': _contest_pct(L['meta'], sb)})
        o.append({'cmd': 'turn', 'label': 'Turn and fight them', 'pct': None})
        o.append({'cmd': 'out', 'label': 'Come out: an action; each of them gets a swing first', 'pct': None})
        return _with_bp(d, n, L, o)                                # R2 addendum 6: the chase roll offers a Breach Point too
    if any(a['virus'] for a in standing(d)):
        o.append({'cmd': 'cut', 'label': 'Cut the virus out (Metasphere DC %d)' % at(CUT_DC), 'pct': pct(L['meta'], at(CUT_DC))})
    k = n['kind']
    blocked = k == 'sentry' and not n.get('passed') and not n.get('cleared')
    if k == 'plaza':
        if not d['mapped']:
            o.append({'cmd': 'find', 'label': 'Find what is public here (Metasphere DC %d)' % at(FIND_PUBLIC), 'pct': pct(L['meta'], at(FIND_PUBLIC))})
        if n['hidden'] and not n.get('searched'):
            o.append({'cmd': 'find deep', 'label': 'Find what is NOT public (Metasphere DC %d)' % at(FIND_HIDDEN), 'pct': pct(L['meta'], at(FIND_HIDDEN))})
    if k == 'firewall' and n['locked']:
        o.append({'cmd': 'break', 'label': 'Break the firewall (Metasphere DC %d; fail by 5 and an alarm goes)' % n['dc'], 'pct': pct(L['meta'], n['dc'])})
    if blocked:
        dc = 10 + 3 + n['rank']                                           # spike: the sentry's passive watch, 10 + its Metasphere (3 + rank)
        o.append({'cmd': 'hide', 'label': 'Hide: pass the sentry unseen (Metasphere DC %d)' % dc, 'pct': pct(L['meta'], dc)})
        o.append({'cmd': 'attack', 'label': 'Fight the sentry', 'pct': None})
    if k == 'archive' and not n['done']:
        o.append({'cmd': 'find', 'label': 'Find the file (Metasphere DC %d)' % at(FIND_HIDDEN), 'pct': pct(L['meta'], at(FIND_HIDDEN))})
    if k == 'gate' and not n['open']:
        V = lead(d, 'vault')
        adv = d['intel'] > 0
        p = pct(V['vault'], n['dc'])
        o.append({'cmd': 'open', 'label': 'Open the Gate: the glyph sequence (Vaultlore DC %d%s)' % (n['dc'], ', advantage: you have a clue' if adv else ''),
                  'pct': (100 - (100 - p) * (100 - p) // 100) if adv else p})
    if k == 'gate' and n['open']:
        o.append({'cmd': 'through', 'label': 'Go through the Gate (1 Strain each)', 'pct': None})
    for e in n['exits'] + [h for h in n['hidden'] if h in d['found']]:
        t = d['site']['nodes'][e]
        back = e in d['visited']
        if not back and (blocked or (k == 'firewall' and n['locked'])):
            continue                                                       # the way on is shut; the way back is not
        known = back or d['mapped']
        o.append({'cmd': 'go %s' % e, 'label': 'Follow the stream %s%s' % ('back to ' if back else 'to ', t['name'] if known else None), 'pct': None})
        if not known:                                                      # Shakespeare's button form: "Follow {tell}."
            o[-1]['label'] = 'Follow %s. (You have not been there.)' % t.get('tell', 'a stream')
    o.append({'cmd': 'out', 'label': 'Come out of the dive', 'pct': None})
    return _with_voice(d, n, _with_bp(d, n, L, o))


BP_CHECKS = ('find', 'find deep', 'break', 'hide', 'cut', 'flee')     # the Metasphere checks (the Gate's glyphs are Vaultlore; a chase is a contest)


def _adv(p, kind=1):
    """A chance in whole percent with advantage (kind 1) or disadvantage (kind -1)."""
    return round(100 - (100 - p) * (100 - p) / 100.0) if kind > 0 else round(p * p / 100.0) if kind < 0 else p


def _with_bp(d, n, L, o):
    """Gandor 14:34: 1 Breach Point gives advantage on one Metasphere check, at most once a node; overdraw adds Strain as anywhere else."""
    ch = L['ch']
    if n.get('bp_used') or 'bp' not in ch:
        return o
    left, over = ch.get('bp', 0), rules.can_overdraw(ch) if 'level' in ch else 0
    if left <= 0 and over <= 0:
        return o
    how = ('%d left' % left) if left > 0 else 'OVERDRAW: 1 Strain, and the mutation die'
    more = []
    for x in o:
        more.append(x)
        if x['cmd'] in BP_CHECKS and x['pct'] is not None:
            more.append({'cmd': x['cmd'] + ' bp', 'label': '  ...with a Breach Point: advantage (%s, %s)' % (L['name'], how), 'pct': _adv(x['pct'])})
    return more


def _with_voice(d, n, o):
    """The Sleeper's voice (Gandor 14:34, behind the site's 'voice' flag): only in the Deep layer of a power's site, at most once a
    dive. It offers two things about the site, one true and one false, never marked. Listening costs 1 Strain. MY READING of
    'two things about the site': each is about a check still ahead; act on a true one and that check has advantage, on a false
    one disadvantage, and the roll shows only the die that was kept, so the game never says which was which (C1)."""
    if not d['site'].get('voice'):
        return o
    if d.get('voice') is None and n['layer'] == 'deep' and not d['fight'] and not d['chase']:
        o.insert(len(o) - 1, {'cmd': 'listen', 'label': 'Something under the node is speaking. Listen (1 Strain to %s)' % lead(d)['name'], 'pct': None})
    more = []
    for x in o:
        more.append(x)
        for c in (d.get('voice') or []):
            if not c['used'] and x['cmd'] == c['about']:
                more.append({'cmd': x['cmd'] + ' voice', 'label': '  ...the way the voice said', 'pct': None})     # no odds: you do not know which it was
    return more


def _contest_pct(mine, theirs):
    """The chance d20 + mine beats d20 + theirs (a tie is rolled again: counted out)."""
    win = sum(1 for a in range(1, 21) for b in range(1, 21) if a + mine > b + theirs)
    tie = sum(1 for a in range(1, 21) for b in range(1, 21) if a + mine == b + theirs)
    return round(100.0 * win / (400 - tie)) if tie < 400 else 50


# ---------------------------------------------------------------------------- doing it
def _check(d, a, skill, bonus, dc, out, adv=False, dis=False, secret=False):
    """secret: the voice's way: two dice are rolled and only the kept one is shown, so nobody can tell advantage from its opposite."""
    if adv and dis:
        adv = dis = False
    r = rules.check(d['dice'], bonus, dc, adv=adv, dis=dis, who=a['name'], skill=skill, secret=secret)      # the voice rolls its two where nobody sees
    both = (' (advantage: %s)' % ' and '.join(str(x) for x in r['rolls'])) if (adv and not secret) else ''
    out.append('[ROLL] %s, %s: d20 %d %+d = %d vs DC %d%s. %s' % (a['name'], skill, r['d20'], bonus, r['total'], dc, both, 'SUCCESS' if r['ok'] else 'FAILED'))
    return r


def act(d, cmd):
    """Do one thing. Returns the lines it produced (also kept in d['log'])."""
    if d['over']:
        return []
    out = []
    ok = [o['cmd'] for o in options(d)]
    if cmd not in ok:
        return ['You cannot do that here.']
    n, L = here(d), lead(d)
    at = lambda base: net_dc(base, d['site']['difficulty'])      # noqa: E731
    d['turns'] += 1
    bp = voice = False
    if cmd.endswith(' bp'):
        cmd, bp = cmd[:-3], True
    elif cmd.endswith(' voice'):
        cmd, voice = cmd[:-6], True
    if cmd != 'out':
        _virus_tick(d, out)
        if d['over']:
            return _done(d, out)
        if not standing(d):
            return _done(d, out)
        L = lead(d)
    K = {'adv': False, 'dis': False, 'secret': False}
    if bp:
        got = rules.spend_bp(L['ch'], d['dice'], 1, why='a Breach Point in the dive')
        if got['refused']:
            return _done(d, out + ['%s has nothing left to spend: %s.' % (L['name'], got['refused'])])
        n['bp_used'] = True
        K['adv'] = True
        out.append('%s spends a Breach Point: advantage. (%d left%s)' % (L['name'], L['ch']['bp'], ', OVERDRAWN: 1 Strain' if got['overdrawn'] else ''))
        for x in got['strain']:
            out.append('[ROLL] %s, the mutation die: d20 %d vs Strain %d. %s%s' % (L['name'], x['roll'], x['strain'], rules.mut_text(x) if x['mutated'] else 'Nothing yet.', rules.coil_note(x)))
        _note(d, 'BP %s%s' % (cmd, ' overdraw' if got['overdrawn'] else ''))
    if voice:
        c = next(x for x in d['voice'] if x['about'] == cmd and not x['used'])
        c['used'] = True
        K['adv' if c['true'] else 'dis'] = True
        K['secret'] = True
        out.append(line('voice_trust'))
        _note(d, 'VOICE trust %s' % cmd)                                    # the journal does not say which either
    if cmd == 'listen':
        _listen(d, n, L, out)
    elif cmd == 'out':
        if d['fight'] or d['chase']:                                       # Chapter 8: coming out takes an action
            foes = d['fight']['foes'] if d['fight'] else _sentries(d)
            _foes_strike(d, foes, out)
        if not d['over']:
            out.append(line('dive_out'))
            d['over'] = 'out'
            _note(d, 'OVER out %s' % ('with the ' + d['site']['want'] if d.get('got') else 'empty-handed'))
    elif cmd == 'fight':
        _fight_round(d, out)
    elif cmd == 'run':
        _foes_strike(d, d['fight']['foes'], out)                           # spike: breaking off gives each a swing (an opportunity attack)
        if not d['over']:
            _chase_start(d, out)
    elif cmd == 'flee':
        _chase_round(d, out, adv=K['adv'])
    elif cmd == 'turn':
        _fight_start(d, _sentries(d), out)
    elif cmd == 'cut':
        r = _check(d, L, 'Metasphere', L['meta'], at(CUT_DC), out, **K)
        if r['ok']:
            for a in standing(d):
                if a['virus']:
                    a['virus'] = False
                    out.append(line('virus_cut', who=a['name']))
            _note(d, 'CUT ok')
        else:
            out.append(line('virus_cut_fail'))
    elif cmd == 'find' and n['kind'] == 'plaza':
        r = _check(d, L, 'Metasphere', L['meta'], at(FIND_PUBLIC), out, **K)
        if r['ok']:
            d['mapped'] = True
            out.append(line('find_public'))
        else:
            out.append(line('find_nothing'))
        _note(d, 'FIND public %s' % ('ok' if r['ok'] else 'no'))
    elif cmd == 'find deep':
        r = _check(d, L, 'Metasphere', L['meta'], at(FIND_HIDDEN), out, **K)
        n['searched'] = True                                                # one try a plaza (spike)
        if r['ok']:
            for h in n['hidden']:
                d['found'].append(h)
                if n['id'] not in d['site']['nodes'][h]['exits']:
                    d['site']['nodes'][h]['exits'].append(n['id'])           # found, it runs both ways
                out.append(line('find_hidden', name=d['site']['nodes'][h]['name']))
        else:
            out.append(line('find_nothing'))
        _note(d, 'FIND hidden %s' % ('ok' if r['ok'] else 'no'))
    elif cmd == 'break':
        r = _check(d, L, 'Metasphere', L['meta'], n['dc'], out, **K)
        if r['ok']:
            n['locked'] = False
            out.append(line('break_ok'))
            _note(d, 'BREAK ok')
        elif r['total'] <= n['dc'] - 5:                                     # Chapter 8: a failure by 5 trips an alarm
            out.append(line('break_alarm'))
            _alarm(d, out)
        else:
            out.append(line('break_fail'))
            _note(d, 'BREAK no')
    elif cmd == 'hide':
        dc = 10 + 3 + n['rank']
        r = _check(d, L, 'Metasphere (in place of Stealth)', L['meta'], dc, out, **K)
        if r['ok']:
            n['passed'] = True
            out.append(line('hide_ok'))
            _note(d, 'HIDE ok')
        else:
            out.append(line('hide_fail'))
            _note(d, 'HIDE no')
            _fight_start(d, _sentries(d, n['foes']), out)
            d['fight']['node'] = n['id']
    elif cmd == 'attack':
        _fight_start(d, _sentries(d, n['foes']), out)
        d['fight']['node'] = n['id']
    elif cmd == 'find' and n['kind'] == 'archive':
        r = _check(d, L, 'Metasphere', L['meta'], at(FIND_HIDDEN), out, **K)
        if r['ok']:
            n['done'] = True
            if n['holds'] == 'file':
                d['got'] = True
                out.append(line('file'))
                _note(d, 'GOT file')
            else:
                d['intel'] += 1
                out.append(line('intel', what=d['dice'].choice(words()['Intel'])))
                _note(d, 'GOT intel')
        else:
            out.append(line('find_file_fail') if (n['holds'] == 'file' and 'find_file_fail' in words()['Lines']) else line('find_nothing'))
            _note(d, 'FIND file no')
    elif cmd == 'open':
        V = lead(d, 'vault')
        r = _check(d, V, 'Vaultlore', V['vault'], n['dc'], out, adv=(d['intel'] > 0) or K['adv'], dis=K['dis'], secret=K['secret'])
        if r['ok']:
            n['open'] = True
            out.append(line('gate_open'))
            _note(d, 'GATE open')
        else:
            out.append(line('gate_fail'))
            _note(d, 'GATE no')
    elif cmd == 'through':
        out.append(line('gate_through'))                                   # Chapter 8: going through costs everyone who goes 1 Strain
        for a in standing(d):
            for x in rules.add_strain(a['ch'], d['dice'], 1, why='the Gate'):
                out.append('[ROLL] %s, the mutation die: d20 %d vs Strain %d. %s%s' % (a['name'], x['roll'], x['strain'], rules.mut_text(x) if x['mutated'] else 'Nothing yet.', rules.coil_note(x)))
        d['got'] = True
        d['over'] = 'through'
        _note(d, 'OVER through')
    elif cmd.startswith('go '):
        d['at'] = cmd[3:]
        d['visited'].append(d['at'])
        out.append(line('run', name=here(d)['name']))
        mark = len(d['log'])
        _arrive(d)
        out += d['log'][mark:]
        del d['log'][mark:]
    if d['alarm'] is not None and not d['over'] and not d['fight'] and not d['chase']:
        d['alarm'] -= 1
        if d['alarm'] <= 0:
            out.append(line('alarm_found'))
            d['alarm'] = None
            d['alarmed'] = True
            _chase_start(d, out)
        else:
            out.append(line('alarm_tick', n=d['alarm']))
    return _done(d, out)


VOICE_ABOUT = ('hide', 'find', 'break', 'open', 'cut')


def _listen(d, n, L, out):
    """Two things about the site, one true, one false, never marked; 1 Strain to the one who listens."""
    S = d['site']['nodes'].values()
    ahead = []
    if any(x['kind'] == 'sentry' and not x.get('passed') and not x.get('cleared') for x in S): ahead.append('hide')
    if any(x['kind'] == 'archive' and not x['done'] for x in S): ahead.append('find')
    if any(x['kind'] == 'firewall' and x['locked'] for x in S): ahead.append('break')
    if any(x['kind'] == 'gate' and not x['open'] for x in S): ahead.append('open')
    if any(x['kind'] == 'virus' for x in S): ahead.append('cut')
    r = d['dice']
    while len(ahead) < 2:
        ahead.append(r.choice([k for k in VOICE_ABOUT if k not in ahead]))  # it will also talk about what is already behind you
    a = r.choice(ahead)
    b = r.choice([k for k in ahead if k != a])
    truth = r.random() < 0.5
    d['voice'] = [{'about': a, 'true': truth, 'used': False}, {'about': b, 'true': not truth, 'used': False}]
    out.append(line('voice_speaks'))
    for c in d['voice']:
        out.append('  ' + words()['Voice'][c['about']])
    for x in rules.add_strain(L['ch'], d['dice'], VOICE_COST, why='the voice'):
        out.append('[ROLL] %s, the mutation die: d20 %d vs Strain %d. %s%s' % (L['name'], x['roll'], x['strain'], rules.mut_text(x) if x['mutated'] else 'Nothing yet.', rules.coil_note(x)))
    _note(d, 'VOICE heard %s,%s' % (a, b))


def _done(d, out):
    d['log'] += out
    return out


def _alarm(d, out):
    if d['alarm'] is None and not d.get('alarmed'):
        d['alarm'] = ALARM_TURNS
        _note(d, 'ALARM')


def _foes_strike(d, foes, out):
    for f in foes:
        if f['hp'] <= 0 or not standing(d):
            continue
        t = d['dice'].choice(standing(d))
        hit, crit = rules._atk(d['dice'], f['atk'], t['ac'])
        if f.get('mirror'):
            dmg = rules._dd(d['dice'], f['dice'][0] * (2 if crit else 1), f['dice'][1]) + f['plus']
        elif f.get('roll'):
            dmg = max(1, rules._dd(d['dice'], f['roll'][0] * (2 if crit else 1), f['roll'][1]) + f['roll'][2])
        else:
            dmg = f['dmg'] * (2 if crit else 1)
        if hit:
            named = f['n'] in (d['site']['sentry'].get('names') or [])
            out.append('  %s: %d to Integrity%s.' % (line('sentry_hits', name=f['n'], who=t['name']) if named else '%s hits %s' % (f['n'], t['name']), dmg, ' (a natural 20)' if crit else ''))
            _hurt(d, t, dmg, out)
        else:
            out.append('  %s misses %s.' % (f['n'], t['name']))


def _fight_round(d, out):
    """One exchange: every standing avatar strikes (Intelligence to hit; the weapon's dice as psychic damage: Chapter 8), then they do."""
    F = d['fight']
    F['round'] += 1
    up = [f for f in F['foes'] if f['hp'] > 0]
    who = ', '.join('%s (%d)' % (f['n'], f['hp']) for f in up)
    if 'sentry_round' in words()['Lines'] and not any(f.get('mirror') for f in up) and all(f['n'] in (d['site']['sentry'].get('names') or []) for f in up):
        out.append('Round %d. ' % F['round'] + (line('sentry_round_one', names=who) if len(up) == 1 else
                                               line('sentry_round', n={2: 'Two', 3: 'Three', 4: 'Four'}.get(len(up), str(len(up))), names=who)))
    else:
        out.append('Round %d. %s against you: %s.' % (F['round'], {1: 'One stands', 2: 'Two stand', 3: 'Three stand'}.get(len(up), '%d stand' % len(up)), who))
    for a in standing(d):
        foes = [f for f in F['foes'] if f['hp'] > 0]
        if not foes:
            break
        f = min(foes, key=lambda x: x['hp'])
        adv = bool(a['ch'].get('attack', {}).get('adv_vs_construct')) and f.get('construct')
        hit, crit = rules._atk(d['dice'], a['atk'], f['ac'], adv=adv)
        if hit:
            dmg = max(1, rules._dd(d['dice'], a['dice'][0] * (2 if crit else 1), a['dice'][1]) + a['plus'])
            f['hp'] = max(0, f['hp'] - dmg)
            out.append('  %s, %s as code: %d psychic%s. %s' % (a['name'], a['weapon'], dmg, ' (a natural 20)' if crit else '',
                                                             ((line('sentry_down', name=f['n']) if f['n'] in (d['site']['sentry'].get('names') or []) else '%s comes apart.' % f['n'])) if f['hp'] == 0 else '%s has %d left.' % (f['n'], f['hp'])))
        else:
            out.append('  %s misses %s.' % (a['name'], f['n']))
    left = [f for f in F['foes'] if f['hp'] > 0]
    if not left:
        out.append(line('fight_won'))
        node = d['site']['nodes'].get(F.get('node') or '')
        if node:
            node['cleared'] = True
        d['fight'] = None
        d['seen'] = False
        _note(d, 'WON r%d left %s' % (F['round'], ' '.join('%s%d' % (a['name'][0], a['integrity']) for a in d['avatars'])))
        return
    _foes_strike(d, left, out)


def _chase_round(d, out, adv=False):
    """Chapter 8, Metasphere chases: each round each side makes a Metasphere check; the higher closes or opens one step.
    Four apart (R2 addendum 6), the runner is gone; a Breach Point gives the runner's roll advantage; at zero, caught. A natural 1 by anyone drops a hazard into the chase."""
    C, L = d['chase'], lead(d)
    sb = 3 + d['site']['sentry']['rank']
    while True:
        ask = dict(who=L['name'], skill='Metasphere', bonus=L['meta'], against='the sentries')
        mine, _ = d['dice'].mine(what='%s Metasphere (chase)' % L['name'], **ask)
        if adv:                                                    # R2 addendum 6: the chase roll takes a Breach Point like every other dive roll
            second, _ = d['dice'].mine(what='%s Metasphere (chase, the Breach Point)' % L['name'], second=True, **ask)
            out.append('[ROLL] With advantage: d20 %d and %d, the better kept.' % (mine, second))
            mine = max(mine, second)
        theirs, _ = d['dice'].d20(what='the sentries (chase)')
        out.append('[ROLL] The chase: %s d20 %d %+d = %d against the sentries d20 %d %+d = %d.' % (L['name'], mine, L['meta'], mine + L['meta'], theirs, sb, theirs + sb))
        d['dice'].say(out[-1])
        if mine + L['meta'] != theirs + sb:
            break
    if 1 in (mine, theirs):
        out.append(line('chase_hazard'))
        _storm(d, out)
        if d['over']:
            return
    if mine + L['meta'] > theirs + sb:
        C['steps'] += 1
        if C['steps'] >= CHASE_FAR:
            out.append(line('chase_gone'))
            d['chase'] = None
            d['seen'] = False
            _note(d, 'CHASE gone')
            return
        out.append(line('chase_open', steps=C['steps']))
    else:
        C['steps'] -= 1
        if C['steps'] <= 0:
            out.append(line('chase_caught'))
            _fight_start(d, _sentries(d), out)
            return
        out.append(line('chase_close', steps=C['steps']))
    _note(d, 'CHASE %d' % C['steps'])


# ---------------------------------------------------------------------------- the bot
def bot(d, plan='careful', limit=200, bp=False, voice=None):
    """Plays a dive to its end. 'careful': maps the Surface, looks for the hidden stream, hides from sentries, comes out
    when anyone is under a third. 'loud': breaks and fights. bp: spends a Breach Point from the pool (never overdraws) on
    hiding and on breaking. voice: None (does not listen), 'both' (listens and acts on both things it was told), 'one'
    (acts on the first only), 'hear' (listens, acts on neither). Returns d; journal(d) is its shorthand log."""
    n = 0
    while not d['over'] and n < limit:
        n += 1
        o = {x['cmd']: x for x in options(d)}
        low = any(a['integrity'] * 3 < a['integrity_max'] for a in standing(d))
        want = d['site']['want']
        node = here(d)
        if d['fight']:
            cmd = 'out' if (plan == 'careful' and low and 'out' in o and d.get('got')) else 'fight'
        elif d['chase']:
            cmd = 'flee' if plan == 'careful' else 'turn'
        elif 'cut' in o:
            cmd = 'cut'
        elif d.get('got') and want == 'file':
            cmd = 'out'
        elif plan == 'careful' and low and not d.get('got') and want == 'file':
            cmd = 'out'
        elif 'through' in o:
            cmd = 'through'
        elif 'open' in o:
            cmd = 'open' if not node.get('tries', 0) >= 6 else 'out'
            node['tries'] = node.get('tries', 0) + 1
        elif 'find' in o and node['kind'] == 'archive':
            node['tries'] = node.get('tries', 0) + 1
            cmd = 'find' if node['tries'] <= 4 else None
        elif plan == 'careful' and 'find' in o and node['kind'] == 'plaza' and node.get('tries', 0) < 2:
            node['tries'] = node.get('tries', 0) + 1
            cmd = 'find'
        elif plan == 'careful' and 'find deep' in o:
            cmd = 'find deep'
        elif 'break' in o:
            cmd = 'break'
        elif 'hide' in o:
            cmd = 'hide' if plan == 'careful' else 'attack'
        else:
            cmd = None
        if voice and 'listen' in o and not d['fight'] and not d['chase']:
            cmd = 'listen'
        if cmd in ('hide', 'break', 'find', 'open', 'cut'):
            told = [i for i, c in enumerate(d.get('voice') or []) if c['about'] == cmd and not c['used']]
            if told and (voice == 'both' or (voice == 'one' and told[0] == 0)) and cmd + ' voice' in o:
                cmd += ' voice'
            elif bp and cmd in ('hide', 'break') and cmd + ' bp' in o and lead(d)['ch'].get('bp', 0) > 0:
                cmd += ' bp'
        if cmd is None:
            fresh = [c for c in o if c.startswith('go ') and c[3:] not in d['visited']]
            hidden = [c for c in fresh if c[3:] in d['found']]
            back = [c for c in o if c.startswith('go ')]
            path = _toward(d, d['site']['goal'])
            if not path:                                                    # the way is shut somewhere ahead: go and stand at it
                shut = [k for k, x in d['site']['nodes'].items() if (x['kind'] == 'firewall' and x['locked']) or (x['kind'] == 'sentry' and not x.get('passed') and not x.get('cleared'))]
                path = next((p for p in (_toward(d, k) for k in shut) if p), None)
            cmd = ('go %s' % path) if path and ('go %s' % path) in o else (hidden or fresh or back or ['out'])[0]
        act(d, cmd)
    if not d['over']:
        d['over'] = 'stuck'
        _note(d, 'OVER stuck')
    return d


def _toward(d, goal):
    """The bot's next node on the shortest way to goal: it reads the site (a bot may), but goes through a shut firewall or
    an unpassed sentry only by dealing with it first, and uses a hidden stream only once it is found."""
    S = d['site']['nodes']
    seen, q = {d['at']: None}, [d['at']]
    while q:
        c = q.pop(0)
        if c == goal:
            while seen[c] is not None and seen[c] != d['at']:
                c = seen[c]
            return c if c != d['at'] else None
        n = S[c]
        shut = (n['kind'] == 'firewall' and n['locked']) or (n['kind'] == 'sentry' and not n.get('passed') and not n.get('cleared'))
        if shut and c != d['at']:
            continue
        for e in n['exits'] + [h for h in n['hidden'] if h in d['found']]:
            if e not in seen and (not shut or e in d['visited']):
                seen[e] = c
                q.append(e)
    return None
