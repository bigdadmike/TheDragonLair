"""Children of the Rift, prototype P-1 (Doc, 12-08; owner 15:04 greenlight). The rules and the flow, no drawing.

The screen is a state; options(st) is what the player can do; act(st, cmd) does it and leaves what happened in st['Out'].
The house start (lesson 1): the cold open, a welcome, the difficulty, who rolls the dice, then the crew.
Every roll is shown (lesson 9). Words live in data/ (lesson 6).
"""
import copy
import json
import os

from . import VERSION, dice, rules

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
_DATA = {}

STYLES = [('story', 'Story first', 'Every check you make gets +2, shown on the roll.'),     # Shakespeare's words come from data (cutscenes.json Welcome)
          ('thick', 'In the thick of it', ''),
          ('master', 'Master', 'Every check round is two harder.')]


def styles():
    w = data('cutscenes').get('Welcome', {}).get('Difficulty', {}).get('Choices', [])
    say = {c['Id']: c for c in w}
    return [(k, say.get(k, {}).get('Text', n).rstrip('.'), '%s %s' % (say.get(k, {}).get('Say', ''), rule)) for k, n, rule in STYLES]
TIERS = ('all', 'allbutone', 'half', 'fewer')


def data(name):
    if name not in _DATA:
        with open(os.path.join(ROOT, 'data', name + '.json'), encoding='utf-8') as h:
            _DATA[name] = json.load(h)
    return _DATA[name]


def new_game(seed=None):
    seed = seed if seed is not None else int.from_bytes(os.urandom(4), 'big')
    dice.seed(seed)
    st = {'Version': VERSION, 'Seed': seed, 'Screen': 'cut', 'Cut': {'Id': 'cs0', 'Frame': 0, 'Then': 'welcome'}, 'Style': 'thick', 'OwnDice': False,
          'Crew': [], 'Flags': [], 'Clocks': {k: 0 for k in data('parts')['Clocks']}, 'Part': 0, 'Out': [], 'Journal': [], 'Memories': ['cs0']}
    return st


# ------------------------------------------------------------------ the crew

def make_hero(sheet):
    h = copy.deepcopy(sheet)
    h['MaxHp'], h['Strain'], h['BpLeft'] = h['Hp'], 0, h['Bp']
    h['Down'] = False
    return h


def skill_bonus(h, skill):
    """The sheet's total if trained; else the ability modifier (a save uses the save line, else the ability)."""
    if skill in h['Skills']:
        return h['Skills'][skill], 'trained'
    ab = data('iconics')['SkillAbility'].get(skill, 'INT')
    if skill.endswith(' save') and ab in h.get('Saves', {}):
        return h['Saves'][ab], 'save'
    return dice.mod(h['Abilities'][ab]), ab


def best_skill(h, skills):
    return max(skills, key=lambda s: skill_bonus(h, s)[0])


def style_bonus(st):
    return 2 if st['Style'] == 'story' else 0


def dc_of(st, part):
    return part['Dc'] + (2 if st['Style'] == 'master' else 0)            # Gandor 16:47 BAD 4 (ruled): master is DC +2, the book (Chapter 10)


def odds(st, h, skill, dc, adv=False):
    b = skill_bonus(h, skill)[0] + style_bonus(st)
    need = dc - b
    p = max(5, min(95, (21 - need) * 5)) / 100.0
    return int(round(100 * (1 - (1 - p) ** 2))) if adv else int(round(100 * p))


def help_words(st, other, dc):
    """Gandor 16:47 BAD 3: the Help button says its odds. Shakespeare's line (story\\P-1_integrity-help-and-talk-trees_v1.md s2);
    {p}/{q} are the helped hero's best check this round with and without advantage. Master shows no odds (DCs are never shown)."""
    who = other['Name']
    if st['Style'] == 'master':
        return 'Help %s. (%s rolls with advantage; it counts for both of you.)' % (who, who)
    only = part(st).get('OnlyFor', {})
    sks = [x for x in part(st)['Checks'] if x not in only or st.get('Approach') in only[x]] or part(st)['Checks']
    sk = max(sks, key=lambda k: odds(st, other, k, dc))
    return 'Help %s. (%s rolls with advantage: %d%% to make it, up from %d%%.)' % (who, who, odds(st, other, sk, dc, True), odds(st, other, sk, dc))


def helped(st, name):
    hp = st.get('Help') or {}
    return hp.get('To') == name


def part(st):
    return data('parts')['Parts'][st['Part']]


def journal(st, line):
    st['Journal'].append(line)


def fill(st, clock, n):
    c = data('parts')['Clocks'][clock]
    st['Clocks'][clock] = min(c['Size'], st['Clocks'][clock] + n)
    st['Out'].append('CLOCK: %s fills %d (%d of %d).' % (c['Name'], n, st['Clocks'][clock], c['Size']))


def do(st, d):
    for f in d.get('flag', []):
        if f not in st['Flags']:
            st['Flags'].append(f)
    if d.get('clock'):
        fill(st, d['clock'][0], d['clock'][1])
    if d.get('choose') == 'sidequest':
        st['Pending'] = 'sidequest'
    if d.get('fight'):
        st['FightNext'] = {'Id': d['fight'], 'First': bool(d.get('first'))}


# ------------------------------------------------------------------ cutscenes

def cut_frames(st, cid):
    if cid == 'breach':
        return breach_frames(st)
    cs = data('cutscenes')['Cuts'][cid]
    return [f for f in cs['Frames'] if not f.get('If') or f['If'] in st['Flags']]


def cut_text(st, text):
    crew = st['Crew']
    names = [h['Name'] for h in crew]
    pockets = data('cutscenes')['Pockets']
    items = [pockets.get(n, 'a coin') for n in names]
    strange = max(range(len(items)), key=lambda i: len(items[i])) if items else 0
    diver = next((h['Name'] for h in crew if h.get('NetNative')), names[0] if names else 'you')
    reader = next((n for n in names if n.startswith('Marcus')), names[0] if names else 'your')
    rep = {'{pockets}': ', '.join(items[:-1]) + (', and ' if len(items) > 1 else '') + (items[-1] if items else ''),
           '{strangest}': items[strange] if items else 'nothing', '{owner}': names[strange] if names else 'you',
           '{diver}': diver, '{reader}': reader, '{lead}': names[0] if names else 'you'}
    for k, v in rep.items():
        text = text.replace(k, v)
    return text


def start_cut(st, cid, then):
    st['Screen'], st['Cut'] = 'cut', {'Id': cid, 'Frame': 0, 'Then': then}
    if cid not in st['Memories']:
        st['Memories'].append(cid)


def cut_frame(st):
    c = st['Cut']
    fr = cut_frames(st, c['Id'])
    f = fr[min(c['Frame'], len(fr) - 1)]
    title = 'THE BREACH' if c['Id'] == 'breach' else data('cutscenes')['Cuts'][c['Id']]['Title']
    return dict(f, Text=cut_text(st, f['Text']), Title=title, N=c['Frame'] + 1, Of=len(fr))


def end_cut(st):
    c = st['Cut']
    if c['Id'] == 'breach':                                       # Dexter PX-25: the Memory lines and the journal line, then on
        b = st.pop('BreachNow', None)
        if b:
            w = breach_words(st, b)
            for ln in w['Memory']:
                if ln:
                    st['Out'].append(ln)
            journal(st, w['Journal'])
        return goto(st, c['Then'])
    fr = cut_frames(st, c['Id'])
    cs = data('cutscenes')['Cuts'][c['Id']]
    journal(st, cut_text(st, cs.get('Memory') or MEMORY.get(c['Id']) or fr[-1]['Text']))   # PX-21: the cut's Memory, not its stage directions
    goto(st, c['Then'])


# ------------------------------------------------------------------ PX-21: Shakespeare's words (story\P-1_journal-and-small-words_v1.md, P-1_band-lines-by-approach_v1.md)

MEMORY = {'cs4': 'Your reflection was a second late. One of them smiled.'}
APPROACH_J = {'quiet': '{part}: we went in quiet.', 'face': '{part}: we walked up and talked.', 'both': '{part}: we played both sides.',
              'loud': '{part}: we went in loud.', 'dive': '{part}: we dove.'}
BAND_J = {'all': 'It went clean.', 'allbutone': 'It worked. {missed} was seen.', 'half': 'It worked, and it cost us.', 'fewer': 'It went wrong, and we kept going.'}
CACHE_ITEM = 'two med-patches and a breach lamp that still works'     # the written default until the Reward table (Ch 14) is wired


def dies(st, foe):
    """The death verb by kind (Shakespeare section 3)."""
    k = foe.get('Kind') or ('net' if (st.get('Fight') or {}).get('Dive') else ('construct' if foe.get('Construct') else 'person'))
    return {'net': 'comes apart into packets', 'construct': 'goes dark', 'riftstalker': 'tears back out of the world',
            'warped': 'goes still, the way a light goes off'}.get(k, 'goes down and stays down')


# ------------------------------------------------------------------ the flow

def goto(st, where):
    if st.get('BreachQueue'):                                     # Dexter PX-25: a mutation's cut plays at the next hinge, never mid-choice
        st['BreachNow'] = st['BreachQueue'].pop(0)
        return start_cut(st, 'breach', where)
    if where == 'part':
        st['Screen'] = 'part'
        st['Approach'], st['Assign'], st['Rolls'], st['Help'] = None, {}, {}, None
        if part(st).get('Dive') and 'cs4' not in st['Memories']:
            return start_cut(st, 'cs4', 'part')
    elif where == 'after-p1':
        start_cut(st, 'cs2', 'next')
    elif where == 'next':
        st['Part'] += 1
        if st['Part'] >= len(data('parts')['Parts']):
            st['Screen'] = 'end'
            journal(st, 'Day one, 2 PM. We have Project Abyss. Somebody is selling Vault 43.')   # PX-21 (Shakespeare)
        else:
            goto(st, 'part')
    else:
        st['Screen'] = where


def options(st):
    s = st['Screen']
    if s == 'cut':
        c = st['Cut']
        last = c['Frame'] + 1 >= len(cut_frames(st, c['Id']))
        return [('Go on.' if not last else 'Begin.', 'cut:next'), ('Skip the scene. (It is kept in Memories.)', 'cut:skip')]
    if s == 'welcome':
        return [('Begin.', 'go:style')]
    if s == 'style':
        return [('%s. (%s)' % (n, w.strip()), 'style:' + k) for k, n, w in styles()]
    if s == 'dice':
        dc = {c['Id']: c for c in data('cutscenes').get('Welcome', {}).get('Dice', {}).get('Choices', [])}
        return [('%s (%s)' % (dc.get('mine', {}).get('Text', 'I roll my own.'), dc.get('mine', {}).get('Say', 'Type what you rolled.')), 'dice:own'),
                ('%s (%s)' % (dc.get('game', {}).get('Text', 'The game rolls.'), dc.get('game', {}).get('Say', 'Every roll is shown.')), 'dice:game')]
    if s == 'crew':
        return [('Take the crew: %s.' % ', '.join(h['Name'] for h in data('iconics')['Crew']), 'crew:iconic')]
    if s == 'part':
        return [(a['Text'], 'app:' + a['Key']) for a in part(st)['Approaches']]
    if s == 'assign':
        o = []
        dc = dc_of(st, part(st))
        for h in st['Crew']:
            if h['Name'] in st['Assign']:
                continue
            adv = helped(st, h['Name'])
            only = part(st).get('OnlyFor', {})
            for sk in [x for x in part(st)['Checks'] if x not in only or st.get('Approach') in only[x]]:   # NetRunner BAD 1: per approach
                b = skill_bonus(h, sk)[0] + style_bonus(st)
                tail = '' if st['Style'] == 'master' else ' (%d%%)' % odds(st, h, sk, dc, adv)        # Shakespeare's Master: DCs are never shown
                o.append(('%s: %s, %s %s%s%s' % (h['Name'], part(st)['CheckWhat'][sk], sk, dice.signed(b), ' with advantage' if adv else '', tail),
                          'pick:%s|%s' % (h['Name'], sk)))
            if not st.get('Help'):                                 # Gandor P-1 table: ONE character a round may Help another
                for other in st['Crew']:
                    if other['Name'] != h['Name'] and other['Name'] not in st['Assign']:
                        o.append(('%s: %s' % (h['Name'], help_words(st, other, dc)), 'help:%s|%s' % (h['Name'], other['Name'])))
            break                                                  # one hero at a time: everyone at the table chooses (lesson 5)
        return o
    if s == 'roll':
        return [('Type your d20 (1-20), then Enter.', 'noop')]
    if s == 'outcome':
        if st.get('Pending') == 'sidequest':
            return [('Take the Syndicate job: run breach amplifiers past the patrols. (400 credits)', 'sq:syndicate'),
                    ('Take the Resistance job: sabotage the relay nodes. (Vault keys)', 'sq:resistance')]
        if st.get('FightNext'):
            return [('To the fight.', 'fight:start')]
        return [('Go on.', 'go:after')]
    if s == 'fight':
        return fight_options(st)
    if s == 'end':
        return [('Play again.', 'restart')]
    return []


def act(st, cmd):
    st['Out'] = []
    s = st['Screen']
    verb, _, arg = cmd.partition(':')
    if s == 'cut' and verb == 'cut':
        if arg == 'skip':
            return end_cut(st)
        st['Cut']['Frame'] += 1
        if st['Cut']['Frame'] >= len(cut_frames(st, st['Cut']['Id'])):
            end_cut(st)
        return
    if verb == 'go':
        if arg == 'after':
            return after_part(st)
        return goto(st, arg)
    if verb == 'style':
        st['Style'] = arg
        return goto(st, 'dice')
    if verb == 'dice':
        st['OwnDice'] = arg == 'own'
        return goto(st, 'crew')
    if verb == 'crew':
        st['Crew'] = [make_hero(x) for x in data('iconics')['Crew']]
        return start_cut(st, 'cs1', 'part')
    if verb == 'app' and s == 'part':
        a = next(x for x in part(st)['Approaches'] if x['Key'] == arg)
        st['Approach'] = arg
        journal(st, APPROACH_J.get(arg, '{part}: ' + a['Text'].split(':')[0]).replace('{part}', part(st)['Title'].split(': ')[-1]))
        if a.get('Do', {}).get('fight'):                          # loud: the fight is the round
            do(st, a['Do'])
            st['Screen'] = 'outcome'
            st['Out'].append('Loud it is. The doors come down and the tower answers.')
            st['Tier'] = None
            return
        st['Screen'] = 'assign'
        return
    if verb == 'pick' and s == 'assign':
        name, sk = arg.split('|')
        st['Assign'][name] = sk
        if st['OwnDice']:
            st['Screen'], st['RollFor'] = 'roll', name
            return
        face = dice.d(20)
        if helped(st, name):
            f2 = dice.d(20)
            st['Out'].append('  (advantage: %d and %d)' % (face, f2))
            face = max(face, f2)
        roll_one(st, name, face)
        return maybe_resolve(st)
    if verb == 'help' and s == 'assign' and not st.get('Help'):
        by, to = arg.split('|')
        st['Help'] = {'By': by, 'To': to}
        st['Assign'][by] = 'help'
        st['Out'].append('%s helps %s.' % (by, to))
        return
    if verb == 'typed' and s == 'roll':
        n = int(arg)
        if not 1 <= n <= 20:
            st['Out'].append('A d20 shows 1 to 20.')
            return
        roll_one(st, st['RollFor'], n)
        st['Screen'] = 'assign'
        return maybe_resolve(st)
    if verb == 'sq' and s == 'outcome':
        st['Pending'] = None
        do(st, {'flag': ['sq-' + arg]})
        st['Out'].append('The %s job is yours.' % ('Syndicate' if arg == 'syndicate' else 'Resistance'))
        return
    if verb == 'fight' and arg == 'start':
        return fight_start(st)
    if s == 'fight':
        return fight_act(st, cmd)
    if verb == 'restart':
        st.clear()
        st.update(new_game())


def hero(st, name):
    return next(h for h in st['Crew'] if h['Name'] == name)


def roll_one(st, name, face):
    h, sk = hero(st, name), st['Assign'][name]
    p = part(st)
    dc = dc_of(st, p)
    b, why = skill_bonus(h, sk)
    sb = style_bonus(st)
    total = face + b + sb
    ok = total >= dc
    st['Rolls'][name] = 2 if (ok and face == 20) else (1 if ok else 0)       # Gandor P-1: a natural 20 counts two
    st['LastRoll'] = {'Name': name, 'Face': face, 'Total': total, 'Ok': ok, 'Dc': dc, 'Skill': sk}
    hp = st.get('Help') or {}
    if hp.get('To') == name:
        st['Rolls'][hp['By']] = 1 if ok else 0                                  # the helper's slot shares the helped roll
    bits = '%s %s' % (dice.signed(b), sk) + (' +2 story' if sb else '')
    st['Out'].append('[ROLL] %s, %s: d20 %d%s %s = %d%s. %s.' % (
        name, p['CheckWhat'][sk], face, ' (natural 20)' if face == 20 else (' (natural 1)' if face == 1 else ''), bits, total,
        '' if st['Style'] == 'master' else ' vs DC %d' % dc, 'SUCCESS' if ok else 'FAILED'))
    if hp.get('To') == name:                                   # Shakespeare 15:46, the Help button's after-lines
        st['Out'].append('  ' + ("%s steadies %s's hand. It is enough." % (hp['By'], name) if ok else 'Two pairs of eyes, and both missed it.'))
    if face == 1:
        st['Out'].append('  A natural 1: something goes wrong even if the round works.')
        st.setdefault('Complications', []).append(name)
    if not ok and p.get('FailCost'):
        lost, faces = dice.roll(p['FailCost']['Integrity'])
        h['Integrity'] = max(0, h.get('Integrity', integrity_max(h)) - lost)
        st['Out'].append('  The feedback takes %d Integrity (%s: %s). %s has %d.' % (lost, dice.spec_words(p['FailCost']['Integrity']), faces, name, h['Integrity']))


def tier_of(n_ok, n):
    if n_ok == n:
        return 'all'
    if n_ok == n - 1:
        return 'allbutone'
    if n_ok * 2 >= n:
        return 'half'
    return 'fewer'


def maybe_resolve(st):
    if len(st['Rolls']) < len(st['Crew']):
        return
    p = part(st)
    n_ok = min(len(st['Crew']), sum(st['Rolls'].values()))
    tier = tier_of(n_ok, len(st['Crew']))
    st['Tier'] = tier
    if tier == 'fewer':
        if 'round-fewer' not in st['Flags']:
            st['Flags'].append('round-fewer')
    missed = [n for n, v in st['Rolls'].items() if not v]
    st['Help'] = None
    r = p['Results'][tier]
    st['Out'].append('')
    twice = any(v == 2 for v in st['Rolls'].values()) and sum(1 for v in st['Rolls'].values() if v) < len(st['Crew'])
    word = {'all': 'Everyone.', 'allbutone': 'All but one.', 'half': 'Half.', 'fewer': 'Fewer than half.'}[tier]
    if twice:                                                  # Gandor 16:47 BAD 1: "Everyone" only when everyone made it
        st['Out'].append('THE ROUND: %d of %d (a natural 20 counts twice).%s' % (n_ok, len(st['Crew']), '' if tier == 'all' else ' ' + word))
    else:
        st['Out'].append('THE ROUND: %d of %d. %s' % (n_ok, len(st['Crew']), word))
    text = (r.get('ByApproach') or {}).get(st.get('Approach')) or r['Text']      # PX-21: the approach changes the line you read
    fill_in = lambda t: t.replace('{missed}', missed[0] if missed else 'nobody').replace('{lead}', st['Crew'][0]['Name'])
    st['Out'].append(fill_in(text))
    do(st, r.get('Do', {}))
    for who in st.pop('Complications', []):                    # NetRunner BAD 4: a natural 1 is said where it lands (Doc's words, for Shakespeare)
        lines = data('words_shakespeare_v1').get('Complication') or ['{who} slipped, and somebody saw. Not now, but it will come back.']
        line = lines[sum(map(ord, who + p['Id'])) % len(lines)]          # PX-45: Shakespeare's three (PX-06); picked without a dice draw
        st['Out'].append('COMPLICATION: ' + line.replace('{who}', who))
        f = 'complication-%s-%s' % (p['Id'], who.split()[0].lower())
        if f not in st['Flags']:
            st['Flags'].append(f)
        journal(st, '%s was seen, in %s. It will come back.' % (who, p['Title'].split(': ')[-1]))
    journal(st, fill_in(BAND_J[tier]))
    st['Screen'] = 'outcome'


def after_part(st):
    p = part(st)
    st['Out'] += [''] + p.get('AfterLines', []) + p.get('Foreshadow', [])
    if p.get('After'):
        do(st, p['After'])
    if p['Id'] == 'p1' and 'cache' in st['Flags'] and 'cache-found' not in st['Flags']:   # PX-21: the cache is named, so it is given
        st['Flags'].append('cache-found')
        st.setdefault('Carry', []).append(CACHE_ITEM)
        st['Out'] += ['', 'Behind the false wall: a crate with the serial numbers burned off. Inside, %s.' % CACHE_ITEM]
        journal(st, 'Found a cache behind a false wall in the Underveil.')
    if p['Id'] == 'p1':
        return goto(st, 'after-p1')
    goto(st, 'next')


# ------------------------------------------------------------------ the fight (abstract board: the node, the echoes, the crew)

INTEGRITY_RULE = 'pool'         # Gandor 12-08 15:41: Integrity is its own pool, full at every dive: hit point maximum (Net-Native + proficiency).


def integrity_max(h):
    return rules.integrity_max(h['MaxHp'], h.get('Prof', 2), bool(h.get('NetNative')))


def fight_start(st):
    fid = st['FightNext']['Id']
    fd = data('parts')['Fights'][fid]
    foes = []
    for i, f in enumerate(fd['Foes']):
        f = by_difficulty(st, f)
        foes.append(dict(f, Id=i, Name='%s %s' % (f['Name'], 'ABC'[i]), MaxHp=f['Hp']))
    dive = bool(fd.get('Dive'))
    for h in st['Crew']:
        if dive:
            h.setdefault('Integrity', integrity_max(h))
        h['AtNode'] = False
        h['Down'] = (h['Integrity'] <= 0) if dive else h['Hp'] <= 0
        h['ExploitUsed'] = False
    st['Fight'] = {'Id': fid, 'Foes': foes, 'Round': 1, 'Turn': 0, 'Dive': dive, 'Pulls': 0, 'Over': False,
                   'Order': [h['Name'] for h in st['Crew']], 'First': st['FightNext'].get('First')}
    st['FightNext'] = None
    st['Screen'] = 'fight'
    fw = part(st).get('FightWords') if fd.get('Node') else None
    st['Out'].append('FIGHT: %s. %s' % (fd['Title'], ('%s successes at the node pull the fragment and end it.' % {2: 'Two', 3: 'Three'}.get(fd['Node']['Need'], str(fd['Node']['Need']))) if fd.get('Node') else 'Put them down.'))
    if fw:
        st['Out'] += [fw['Intro'], fw['Objective']]
    if st['Fight']['First']:                                     # Gandor 15:41: ALL on the round = the crew first AND a surprise round
        st['Fight']['Surprise'] = True
        st['Out'].append('You are on them before they know it: a surprise round. They do not act this round.')
    else:                                                        # SRD initiative, measured as each side d20+2 (sim_phx_p1_part3 'init')
        crew_first, rolls = rules.side_initiative(lambda: dice.d(20))
        for c, fo in rolls:
            st['Out'].append('[ROLL] Initiative: the crew d20+2 = %d, %s d20+2 = %d.%s' % (c, 'the ' + plural(foes[0]['Name'].rsplit(' ', 1)[0].lower()), fo, '' if c != fo else ' A tie: again.'))
        st['Out'].append('The crew moves first.' if crew_first else 'They move first.')
        if not crew_first:
            foes_act(st)
    skip_down(st)


def plural(word):
    """echo -> echoes, tower guard -> tower guards (the initiative line)."""
    return word + ('es' if word.endswith(('o', 's', 'x', 'ch', 'sh')) else 's')


def by_difficulty(st, f):
    """Gandor 15:55 (Chapter 10, as measured): story = one rank lower; master = +1 to hit and +10% hit points. A foe with a
    'Rank' takes its numbers from rules.foe(); one without keeps what the data says."""
    if 'Rank' not in f or st['Style'] == 'thick':
        return f
    r = rules.foe(f['Rank'], f['Name'], st['Style'])
    return dict(f, Hp=r['hp'], Ac=r['ac'], Atk=r['atk'], Dmg=[0, 1, r['dmg']], Save=r['sv'])


def standing_foes(st):
    return [f for f in st['Fight']['Foes'] if f['Hp'] > 0]


def life(h, dive):
    return h['Integrity'] if dive else h['Hp']


def current(st):
    f = st['Fight']
    return hero(st, f['Order'][f['Turn']])


def fight_options(st):
    f = st['Fight']
    if f['Over']:
        return [('Go on.', 'fend')]
    h = current(st)
    fd = data('parts')['Fights'][f['Id']]
    o = []
    for foe in standing_foes(st):
        pct, why = attack_odds(h, foe)
        o.append(('%s: %s at %s (%s to hit AC %d, %d%%%s; %s)' % (h['Name'], h['Attack']['Name'], foe['Name'], dice.signed(h['Attack']['Bonus']), foe['Ac'],
                  pct, why, dice.spec_words(h['Attack']['Dmg'])), 'atk:%d' % foe['Id']))
    if h.get('Edge') and h['BpLeft'] > 0:
        for foe in standing_foes(st):
            pct, why = attack_odds(h, foe)
            o.append(('%s: %s with %s at %s (%d%%%s; 1 Breach Point of %d; +%s)' % (h['Name'], h['Attack']['Name'], h['Edge']['Name'], foe['Name'], pct, why,
                      h['BpLeft'], dice.spec_words(h['Edge']['Dmg'])), 'edge:%d' % foe['Id']))
    if h.get('Charges') and h.get('ChargesLeft', h['Charges']) > 0 and len(standing_foes(st)) >= 1:
        n = min(2, len(standing_foes(st)))                    # Dexter PX-26: it says how many it will catch
        o.append(('%s: throw a charge (%s, DC 13 Dexterity, 2d6; %d left today)' % (h['Name'], 'two of them' if n == 2 else 'the one left', h.get('ChargesLeft', h['Charges'])), 'charge'))
    if fd.get('Node'):
        if h['AtNode']:
            sk = best_skill(h, fd['Node']['Skills'])
            o.append(('%s: work the node (%s %s vs DC %d, %d%%; %d of %d pulled)' % (h['Name'], sk, dice.signed(skill_bonus(h, sk)[0] + style_bonus(st)),
                      fd['Node']['Dc'], odds(st, h, sk, fd['Node']['Dc']), f['Pulls'], fd['Node']['Need']), 'node'))
        else:
            o.append(('%s: get to the node (the turn)' % h['Name'], 'tonode'))
    return o


def attack_odds(h, foe):
    """Dexter PX-26 (house rule 9: the number on the button is the number): the odds of the roll that will be made, as hit() makes
    it: Shock Code's advantage against a construct, an Echo's Static (disadvantage on the next attack), and the two cancelling."""
    p = max(5, min(95, (21 - (foe['Ac'] - h['Attack']['Bonus'])) * 5)) / 100.0
    adv = bool(h['Attack'].get('AdvVs') == 'construct' and foe.get('Construct'))
    dis = bool(h.get('Static'))
    if adv and dis:
        return int(round(100 * p)), ', Static and advantage cancel'
    if adv:
        return int(round(100 * (1 - (1 - p) ** 2))), ', advantage: a construct'
    if dis:
        return int(round(100 * p * p)), ', disadvantage: Static'
    return int(round(100 * p)), ''

def natural(face):
    """PX-37: an attack's roll line says a natural 20 or 1, as a check's does (lesson 9: show every roll)."""
    return ' (natural 20)' if face == 20 else (' (natural 1)' if face == 1 else '')


def hit(st, who, target, bonus, spec, what, adv=False, dis=False):
    face = dice.d(20)
    if adv and dis:
        adv = dis = False                                       # SRD: advantage and disadvantage cancel
    if adv:
        f2 = dice.d(20)
        st['Out'].append('  (advantage: %d and %d)' % (face, f2))
        face = max(face, f2)
    if dis:                                                    # Gandor PX-05: an Echo's Static
        f2 = dice.d(20)
        st['Out'].append('  (disadvantage, static: %d and %d)' % (face, f2))
        face = min(face, f2)
    tot = face + bonus
    ok = face == 20 or (face != 1 and tot >= target['Ac'])
    st['Out'].append('[ROLL] %s, %s at %s: d20 %d%s %s = %d vs AC %d. %s.' % (who, what, target['Name'], face, natural(face), dice.signed(bonus), tot, target['Ac'], 'HIT' if ok else 'MISS'))
    st['Crit'] = ok and face == 20
    if ok:
        dmg, faces = dice.roll(spec)
        if face == 20:                                         # Gandor 16:47 BAD 2 (ruled): a natural 20 doubles the damage dice (the sims)
            more, f2 = dice.roll([spec[0], spec[1], 0])
            dmg += more
            faces = faces + f2
            st['Out'].append('  A natural 20: the damage dice are doubled.')
        return dmg, faces
    return 0, []


def crit_spec(st, spec):
    """On a natural 20 the extra dice double too (sim_phx_adventure_iconics.py: Breach Edge 2d8, Exploit 4d6)."""
    return [spec[0] * 2, spec[1], spec[2]] if st.get('Crit') else spec


def fight_act(st, cmd):
    f = st['Fight']
    if cmd == 'fend':
        st['Screen'] = 'outcome'
        st['Fight'] = None
        st['Out'].append('The fight is over.')
        return
    h = current(st)
    fd = data('parts')['Fights'][f['Id']]
    if cmd == 'charge':
        h['ChargesLeft'] = h.get('ChargesLeft', h['Charges']) - 1
        tg = sorted(standing_foes(st), key=lambda x: x['Hp'])[:2]
        dmg, faces = dice.roll([2, 6, 0])
        st['Out'].append('%s throws a charge: %d (%s).' % (h['Name'], dmg, faces))
        for foe in tg:
            face = dice.d(20)
            ok = face + foe.get('Save', 0) >= 13
            got = dmg // 2 if ok else dmg
            if foe.get('Phase') and got:                          # Gandor PX-05: Phase halves a charge too (fire or force)
                got = max(1, got // 2)
            foe['Hp'] = max(0, foe['Hp'] - got)
            st['Out'].append('[ROLL] %s, Dexterity save: d20 %d +%d = %d vs DC 13. %s: %d. %s.' % (foe['Name'], face, foe.get('Save', 0), face + foe.get('Save', 0),
                             'HALF' if ok else 'FULL', got, 'It ' + dies(st, foe) if foe['Hp'] == 0 else '%d left' % foe['Hp']))
    elif cmd.startswith('atk:') or cmd.startswith('edge:'):
        foe = next(x for x in standing_foes(st) if x['Id'] == int(cmd.split(':')[1]))
        adv = h['Attack'].get('AdvVs') == 'construct' and foe.get('Construct')
        dmg, faces = hit(st, h['Name'], foe, h['Attack']['Bonus'], h['Attack']['Dmg'], h['Attack']['Name'], adv, dis=h.pop('Static', False))
        if dmg and foe.get('Phase'):                            # Gandor PX-05: Phase halves all but breach and psychic damage
            dmg = max(1, dmg // 2)
            st['Out'].append('  It is half here and half not: the blow lands for %d.' % dmg)
        if cmd.startswith('edge:'):
            h['BpLeft'] -= 1
            if dmg:
                more, f2 = dice.roll(crit_spec(st, h['Edge']['Dmg']))
                dmg += more
                st['Out'].append('  %s: +%d breachfire.' % (h['Edge']['Name'], more))
        if dmg and h.get('Extra') and not h['ExploitUsed']:
            more, _ = dice.roll(crit_spec(st, h['Extra']['Dmg']))
            dmg += more
            h['ExploitUsed'] = True
            st['Out'].append('  %s finds the gap. (+%d %s)' % (h['Name'], more, h['Extra']['Name']))
        if dmg:
            foe['Hp'] = max(0, foe['Hp'] - dmg)
            st['Out'].append('  %d damage%s. %s %s.' % (dmg, (' (%s: %s)' % (dice.spec_words(h['Attack']['Dmg']), faces)) if faces else '', foe['Name'], dies(st, foe) if foe['Hp'] == 0 else 'has %d left' % foe['Hp']))
        if h.get('Drone') and standing_foes(st):                   # Nyx's drone, her bonus action
            t = standing_foes(st)[0]
            dmg, faces = hit(st, 'Nyx\'s drone', t, h['Drone']['Bonus'], h['Drone']['Dmg'], 'a strafe')
            if dmg and t.get('Phase'):
                dmg = max(1, dmg // 2)
            if dmg:
                t['Hp'] = max(0, t['Hp'] - dmg)
                st['Out'].append('  %d damage. %s %s.' % (dmg, t['Name'], dies(st, t) if t['Hp'] == 0 else 'has %d left' % t['Hp']))
    elif cmd == 'tonode':
        h['AtNode'] = True
        st['Out'].append('%s pushes through the data streams to the node.' % h['Name'])
    elif cmd == 'node' and h['AtNode']:
        sk = best_skill(h, fd['Node']['Skills'])
        face = dice.d(20)
        b = skill_bonus(h, sk)[0] + style_bonus(st)
        ok = face + b >= fd['Node']['Dc']
        st['Out'].append('[ROLL] %s, working the node: d20 %d %s %s = %d vs DC %d. %s.' % (h['Name'], face, dice.signed(b), sk, face + b, fd['Node']['Dc'], 'SUCCESS' if ok else 'FAILED'))
        if ok:
            f['Pulls'] += 1
            if f['Pulls'] >= fd['Node']['Need']:
                fw = part(st).get('FightWords') or {}
                st['Out'].append(fw.get('Win', 'The fragment comes free. The echoes unravel as the connection is cut.'))
                if fw.get('After'):
                    st['Out'].append(fw['After'])
                return fight_over(st, True)
    else:
        return
    if not standing_foes(st):
        st['Out'].append('The last of them is gone.')
        return fight_over(st, True)
    next_turn(st)


def next_turn(st):
    f = st['Fight']
    f['Turn'] += 1
    if f['Turn'] >= len(f['Order']):
        f['Turn'] = 0
        if f.pop('Surprise', False):
            st['Out'].append('The surprise round ends.')
        else:
            foes_act(st)
        if f['Over']:
            return
        f['Round'] += 1
        st['Out'].append('-- Round %d --' % f['Round'])
        fd = data('parts')['Fights'][f['Id']]
        hz = fd.get('Hazard')
        if hz and f['Round'] % hz['Every'] == 0:
            hazard(st, hz)
            if f['Over']:
                return
    skip_down(st)


def skip_down(st):
    f = st['Fight']
    for _ in range(len(f['Order'])):
        if not current(st)['Down']:
            return
        f['Turn'] += 1
        if f['Turn'] >= len(f['Order']):
            f['Turn'] = 0
            foes_act(st)
            if f['Over']:
                return
            f['Round'] += 1


def hurt(st, h, dmg):
    dive = st['Fight']['Dive']
    if dive:
        h['Integrity'] = max(0, h['Integrity'] - dmg)
        if h['Integrity'] == 0 and not h['Down']:
            h['Down'] = True
            fb, faces = dice.roll([1, 6, 0])                     # Chapter 8: psychic feedback 1d6 to the body, and 1 Strain
            h['Hp'] = max(1, h['Hp'] - fb)
            st['Out'].append('  %s is dumped out of the dive: feedback %d to the body (1d6: %s).' % (h['Name'], fb, faces))
            journal(st, '%s was thrown out of the net.' % h['Name'])
            strain_rise(st, h, 'dumped from the dive')
    else:
        h['Hp'] = max(0, h['Hp'] - dmg)
        if h['Hp'] == 0 and not h['Down']:
            h['Down'] = True
            st['Out'].append('  %s goes down.' % h['Name'])
            h['WentDown'] = True


def strain_rise(st, h, why):
    """RULINGS-P1 1: Strain rises; roll a d20 where everyone can see it; on your Strain or less, a mutation, and Strain goes to 0."""
    h['Strain'] += 1
    face = dice.d(20)
    if face <= h['Strain']:
        st['Out'].append('[ROLL] %s, the mutation die (%s): d20 %d vs Strain %d. A MUTATION. Strain goes to 0.' % (h['Name'], why, face, h['Strain']))
        h['Strain'] = 0
        mutate(st, h, face)                                       # Dexter PX-25: Gandor's table (PX-08), the Breach Cut at the next hinge
    else:
        st['Out'].append('[ROLL] %s, the mutation die (%s): d20 %d vs Strain %d. Nothing yet. Next rise: %d in 20.' % (h['Name'], why, face, h['Strain'], h['Strain'] + 1))


def foes_act(st):
    f = st['Fight']
    dive = f['Dive']
    for foe in standing_foes(st):
        up = [h for h in st['Crew'] if not h['Down']]
        if not up:
            break
        h = up[dice.d(len(up)) - 1]                               # each foe picks one of the standing crew (Gandor's sim spreads its attacks)
        face = dice.d(20)
        tot = face + foe['Atk']
        ok = face == 20 or (face != 1 and tot >= h['Ac'])
        st['Out'].append('[ROLL] %s at %s: d20 %d%s +%d = %d vs AC %d. %s.' % (foe['Name'], h['Name'], face, natural(face), foe['Atk'], tot, h['Ac'], 'HIT' if ok else 'MISS'))
        if ok:
            dmg, faces = dice.roll(foe['Dmg'])
            if face == 20:                                     # Gandor 16:47 BAD 2 (ruled): foes too; the sims double the total
                dmg *= 2
                st['Out'].append('  A natural 20: %d damage, doubled.' % dmg)
            else:
                st['Out'].append('  %d damage.' % dmg)
            if foe.get('Static'):                               # Gandor PX-05: Static: the next attack of the one hit has disadvantage
                h['Static'] = True
                st['Out'].append('  Static crawls over %s: their next attack is at disadvantage.' % h['Name'])
            hurt(st, h, dmg)
    if not [h for h in st['Crew'] if not h['Down']]:
        st['Out'].append('All four are down.')
        fight_over(st, False)


def hazard_dice(st, spec):
    """Chapter 10: story halves the hazard's dice, master makes 2d6 into 3d6 (rules.scale_hazard)."""
    h = rules.scale_hazard((0, 0, spec[0], spec[1]), st['Style'])
    return [h[2], h[3], spec[2]]


def hazard(st, hz):
    st['Out'].append('%s. Everyone: a DC %d %s save.' % (hz['Name'], hz['Dc'], hz['Save']))
    for h in st['Crew']:
        if h['Down']:
            continue
        b = h.get('Saves', {}).get(hz['Save'], dice.mod(h['Abilities'][hz['Save']]))
        face = dice.d(20)
        dmg, _ = dice.roll(hazard_dice(st, hz['Dmg']))
        ok = face + b >= hz['Dc']
        dmg = dmg // 2 if ok else dmg
        st['Out'].append('[ROLL] %s, %s save: d20 %d %s = %d vs DC %d. %s: %d damage.' % (h['Name'], hz['Save'], face, dice.signed(b), face + b, hz['Dc'], 'HALF' if ok else 'FULL', dmg))
        hurt(st, h, dmg)
    if not [h for h in st['Crew'] if not h['Down']]:
        fight_over(st, False)


def fight_over(st, won):
    f = st['Fight']
    f['Over'], f['Won'] = True, won
    for h in st['Crew']:
        if not f['Dive'] and h['Hp'] <= 0:
            h['Hp'] = 1                                           # P-1: the down get up at 1 after the fight (death saves are Gandor's to rule in)
        h['Down'] = False
        h.pop('AtNode', None)
    if f['Dive']:
        for h in st['Crew']:
            h.pop('Integrity', None)
    names = [x['Name'] for x in data('parts')['Fights'][f['Id']]['Foes']]
    groups = [(n, names.count(n)) for n in dict.fromkeys(names)]
    nums = {1: 'a', 2: 'two', 3: 'three', 4: 'four', 5: 'five', 6: 'six'}
    foe = ' and '.join(('%s %s' % (nums.get(c, c), plural(n) if c > 1 else n)) for n, c in groups)
    downed = [h['Name'] for h in st['Crew'] if h.get('WentDown')]
    journal(st, 'Fought %s in %d rounds.%s%s' % (foe, f['Round'], (' %s went down.' % ' and '.join(downed)) if downed else '', '' if won else ' We lost.'))
    for h in st['Crew']:
        h.pop('WentDown', None)
    if not won:
        st['Flags'].append('lost-' + f['Id'])
        st['Out'].append('You wake in the safehouse with the taste of copper. The day goes on without what you went in for.')


# ------------------------------------------------------------------ Dexter PX-25: mutations (Gandor's table, PX-08; Shakespeare's Breach Cut words)

def mutate(st, h, face):
    """One gift and one mark from data/mutations.json (story/thick/master all ROLL here: story's "keep one of two marks" is not
    built yet). A mark already held is rolled again; a gift already held is rolled again unless it is Enhanced. The Rule goes on
    the sheet; the Effect keys are NOT applied yet (they need picks: an ability, a sense). The cut plays at the next hinge."""
    m = data('mutations')
    held = h.setdefault('Mutations', [])
    marks_held = {x.get('MarkN') for x in held if isinstance(x, dict)}
    gifts_held = {x.get('GiftId') for x in held if isinstance(x, dict)}
    g = None
    for _ in range(20):
        g = m['Gifts'][dice.d(6) - 1]
        if g['Id'] == 'enhanced' or g['Id'] not in gifts_held:
            break
    k = None
    for _ in range(20):
        k = m['Marks'][dice.d(6) - 1]
        if k['N'] not in marks_held:
            break
    held.append({'GiftId': g['Id'], 'Gift': g['Name'], 'GiftRule': g['Rule'], 'MarkN': k['N'], 'MarkId': k['Id'], 'Mark': k['Name'], 'MarkRule': k.get('Rule', '')})
    st['Out'].append('[ROLL] %s, the mutation die, the gift: d6 %d = %s. %s' % (h['Name'], g['N'], g['Name'], g['Rule']))
    st['Out'].append('[ROLL] %s, the mutation die, the mark: d6 %d = %s. %s' % (h['Name'], k['N'], k['Name'], k.get('Rule', '')))
    st.setdefault('BreachQueue', []).append({'Hero': h['Name'], 'Gift': g['Name'], 'Mark': k['Name'], 'MarkN': k['N'], 'MarkId': k['Id'], 'Face': face})


def breach_words(st, b):
    w = data('breachcut')
    first = b['Hero'].split()[0]
    gift = w['Gifts'].get(b['Gift'], {})
    return {'Mutate': w['Strain']['Mutate'].replace('{rolled}', str(b['Face'])),
            'Frame': gift.get('Frame', b['Gift'].upper()), 'Name': first.upper(),
            'Memory': [gift.get('Memory', '').replace('{name}', b['Hero']), w['Marks'].get(b['Mark'], '').replace('{name}', b['Hero'])],
            'Journal': w['Journal'].replace('{day}', 'Day one').replace('{time}', part(st).get('Time', '')).replace('{name}', b['Hero'])
                       .replace('{gift}', b['Gift']).replace('{mark}', b['Mark'])}


def breach_frames(st):
    b = st.get('BreachNow') or {}
    w = breach_words(st, b) if b else {'Mutate': '', 'Frame': '', 'Name': ''}
    return [{'Look': 'breach', 'Stage': 'line', 'Text': w['Mutate']},
            {'Look': 'breach', 'Stage': 'mark', 'Text': '%s   %s' % (w['Name'], w['Frame'])}]


# ------------------------------------------------------------------ saves

def save(st, path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8') as h:
        json.dump(st, h, indent=1)


def load(path):
    with open(path, encoding='utf-8') as h:
        return json.load(h)
