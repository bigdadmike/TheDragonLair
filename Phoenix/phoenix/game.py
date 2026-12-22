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
    return blank(seed)


def blank(seed):
    """A game's first moment. The dice are not touched, so a save can be filled in from one while a game runs (GEM-532)."""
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
    dc = part['Dc']
    over = (part.get('DcIf') or {}).get(st.get('Approach'))         # PX-61 (P-3 table): an approach or a flag changes the DC
    if over and (not over.get('flag') or over['flag'] in st['Flags']):
        dc = over['Dc']
        for f, v in (over.get('IfFlag') or {}).items():
            if f in st['Flags']:
                dc = v
    return dc + (2 if st['Style'] == 'master' else 0)            # Gandor 16:47 BAD 4 (ruled): master is DC +2, the book (Chapter 10)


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
    st['Clocks'][clock] = max(0, min(c['Size'], st['Clocks'][clock] + n))
    st['Out'].append(('CLOCK: %s fills %d (%d of %d).' if n >= 0 else 'CLOCK: %s empties %d (%d of %d).') % (c['Name'], abs(n), st['Clocks'][clock], c['Size']))


def do(st, d):
    for f in d.get('flag', []):
        if f not in st['Flags']:
            st['Flags'].append(f)
    if d.get('clock'):
        fill(st, d['clock'][0], d['clock'][1])
    if d.get('choose') == 'sidequest':
        st['Pending'] = 'sidequest'
    if d.get('fight'):
        st['FightNext'] = {'Id': d['fight'], 'First': bool(d.get('first')), 'FoesFirst': bool(d.get('foes_first')), 'Joins': d.get('joins')}
        if d.get('may_flee'):                                     # PX-43 (Gandor P-2 table, Part 4 FEWER): the crew may RUN instead
            st['MayRun'] = True
    if 'turrets' in d:                                            # PX-52 (P-2 table, Part 7): turrets still firing on HALF / FEWER
        st['Turrets'] = int(d['turrets'])
    if d.get('clock_pick'):                                      # PX-43 (Part 4 HALF): the PLAYER picks which clock fills
        st['Pending'] = 'clockpick'
        st['ClockPick'] = d['clock_pick']


# ------------------------------------------------------------------ cutscenes

def cut_frames(st, cid):
    if cid == 'breach':
        return breach_frames(st)
    cs = data('cutscenes')['Cuts'][cid]
    return [f for f in cs['Frames'] if (not f.get('If') or f['If'] in st['Flags']) and f.get('IfNot') not in st['Flags']]   # PX-66: IfNot, a frame a variant replaces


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
           '{diver}': diver, '{reader}': reader, '{lead}': names[0] if names else 'you', '{holder}': names[0] if names else 'you',   # PX-64
           '{looked}': st.get('Looked') or (names[0] if names else 'you')}            # PX-56: the one whose eyes found the prism (Part 8's check)
    if '{greta_line}' in text:                                                       # PX-56: Greta's d12, picked from the crew, no die drawn
        gl = (data('words_shakespeare_v1').get('Greta') or {}).get('Lines') or ['...is anyone there...']
        rep['{greta_line}'] = '"%s"' % gl[sum(map(ord, ''.join(names))) % len(gl)]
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
    return dict(f, Text=cut_text(st, f['Text']), Title=title, N=c['Frame'] + 1, Of=len(fr), **({'Super': cut_text(st, f['Super'])} if f.get('Super') else {}))   # PX-66: a super's tokens too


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
APPROACH_J = {'fight': '{part}: we went in.', 'descend': '{part}: we went down.', 'prism': '{part}: we went down the way the Prism showed.',
              'seal': '{part}: we tried to put it back to sleep.', 'data': '{part}: we took what GridCorp came for.',
              'stealth': '{part}: we slipped past them.', 'ambush': '{part}: we struck first.', 'distraction': '{part}: one of us was the bait.',
              'quiet': '{part}: we went in quiet.', 'face': '{part}: we walked up and talked.', 'both': '{part}: we played both sides.',
              'loud': '{part}: we went in loud.', 'dive': '{part}: we dove.',
              'run': '{part}: we ran, and the tunnels took us in.'}  # PX-43/PX-54: Shakespeare's line for Part 6's only approach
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
        st['Downtime'] = {}
        if part(st).get('Dive') and 'cs4' not in st['Memories']:
            return start_cut(st, 'cs4', 'part')
        cb = part(st).get('CutBefore')                            # PX-43: a P-2 Part's cutscene before it (cs5 before Part 4)
        if cb and cb not in st['Memories'] and cb in data('cutscenes')['Cuts']:
            return start_cut(st, cb, 'part')
    elif where == 'fightnext':                                     # PX-43: back from a fight's cutscene into the fight
        return fight_start(st)
    elif where == 'after-p1':
        start_cut(st, 'cs2', 'next')
    elif where == 'next':
        if part(st).get('LongRestAfter') and st['Part'] + 1 < len(data('parts')['Parts']):   # PX-61: Part 9's camp IS the long rest; Day two
            long_rest(st)
            journal(st, part(st)['LongRestAfter'])
        es = part(st).get('EndSitting')
        if es and st['Part'] + 1 < len(data('parts')['Parts']):   # PX-52: the first sitting's end is a hinge now, not the end
            st['Out'] += ['', es['Text']] + [v for k, v in (es.get('IfFlag') or {}).items() if k in st['Flags']]
            long_rest(st)
            journal(st, 'Day one, 8 PM. A safehouse. We slept, properly, for the first time today.')
        if part(st)['Id'] == 'p3':                                # PX-21 (Shakespeare): P-1's last line; PX-43: the day goes on into P-2
            journal(st, 'Day one, 2 PM. We have Project Abyss. Somebody is selling Vault 43.')
        st['Part'] += 1
        if st['Part'] >= len(data('parts')['Parts']):
            st['Screen'] = 'end'
            last = data('parts')['Parts'][-1]
            if last.get('EndSitting'):                            # PX-43: P-2's first sitting ends in a safehouse with a long rest
                es = last['EndSitting']
                st['Out'] += ['', es['Text']] + [v for k, v in (es.get('IfFlag') or {}).items() if k in st['Flags']]
                long_rest(st)
                journal(st, 'Day one, 8 PM. A safehouse. We slept, properly, for the first time today.')
        else:
            goto(st, 'part')
    else:
        st['Screen'] = where


def options(st):
    s = st['Screen']
    if s == 'cut':
        c = st['Cut']
        last = c['Frame'] + 1 >= len(cut_frames(st, c['Id']))
        if data('cutscenes')['Cuts'].get(c['Id'], {}).get('Skippable') is False:     # PX-64: CS12 is the hook: it cannot be skipped
            return [('Go on.' if not last else 'Begin.', 'cut:next')]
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
        if part(st).get('Downtime'):
            return downtime_options(st)
        if part(st).get('NoRoll'):                                 # PX-52: Part 9, the camp: no roll
            return [(part(st).get('CampButton') or 'Make camp at the foot of the chamber.', 'camp:go')]   # PX-74: Part 18's own words
        return [(a['Text'].replace('{holder}', st['Crew'][0]['Name']), 'app:' + a['Key']) for a in part(st)['Approaches']]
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
        if st.get('Pending') == 'clockpick':
            return [('%s is angry about it. (%s fills %d)' % (name, name, n), 'clock:%d' % i) for i, (name, n) in enumerate(st['ClockPick'])]
        if st.get('Alcove'):                                       # PX-52 (P-2 table, Part 8): the game never skips the rest
            al = part(st).get('Alcove') or {}                    # PX-64: Shakespeare's landing words where a Part has them
            return [(al.get('Button', 'Rest here: a short rest. (The chamber beyond is the day\'s hardest room.)'), 'alcove:rest'),
                    (al.get('Skip', 'Go on without resting. (Without a rest, the next room is a good deal harder.)'), 'alcove:on')]
        if st.get('FightNext') and part(st)['Id'] == 'p7' and not ({'sq-resistance', 'seal-tried'} & set(st['Flags'])):   # PX-53: the seal before the fight
            h = seal_hand(st)
            sk = best_skill(h, data('parts')['Fights']['p7-gate']['Seal']['Skills'])
            return [('%s works the seal first (%s %s vs DC 15, %d%%: one of the three; a failure wakes them at once)' % (h['Name'], sk,
                     dice.signed(skill_bonus(h, sk)[0] + style_bonus(st)), odds(st, h, sk, 15)), 'seal:early'),
                    ('To the fight.', 'fight:start')]
        if st.get('FightNext') and st.get('MayRun'):
            return [('To the fight.', 'fight:start'),
                    ('Run. (Each of you: Athletics or Stealth, DC 13; a miss costs 1d6.)', 'run:go')]
        if st.get('FightNext'):
            return [('To the fight.', 'fight:start')]
        if part(st)['Id'] == 'p5' and not ({'keys-opened', 'keys-left'} & set(st['Flags'])):   # Gandor 19:22: the keys ARE the rest
            h = max([x for x in st['Crew'] if not x['Down']] or st['Crew'], key=lambda x: skill_bonus(x, 'Tech')[0])
            return [('Open the keys and catch your breath: a short rest. (%s reads them: Tech %s vs DC 15, %d%%)' % (
                        h['Name'], dice.signed(skill_bonus(h, 'Tech')[0] + style_bonus(st)), odds(st, h, 'Tech', 15)), 'keys:open'),
                    ('Leave the keys for later and go on as you are.', 'keys:leave')]
        return [('Go on.', 'go:after')]
    if s == 'fight':
        return fight_options(st)
    if s == 'tocity':                                             # RIFT-23: a window that cannot open the city (the browser) is not left empty
        return [('Elysium Drift opens in the PC game. Play again.', 'restart')]
    if s == 'end':                                                # RIFT-23: the prelude goes on into the city with this crew
        return [('Go on to Elysium Drift: act 1, with this crew.', 'tocity'), ('Play again.', 'restart')]
    return []


def act(st, cmd):
    st['Out'] = []
    s = st['Screen']
    verb, _, arg = cmd.partition(':')
    if s == 'cut' and verb == 'cut':
        if arg == 'skip' and data('cutscenes')['Cuts'].get(st['Cut']['Id'], {}).get('Skippable') is not False:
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
        if part(st).get('ApproachChecks'):                         # PX-52: Part 8, its own shape
            return part8(st, arg)
        if a.get('Prism'):                                         # PX-61 (P-3 table, Part 11): the Prism's true path costs its holder a Strain
            holder = st['Crew'][0]
            st['Flags'].append('prism-showed-the-path')
            pw = part(st).get('PrismWords') or {}
            st['Out'].append(pw.get('Used', '{holder} looks through the Prism. For a moment it has a color, and the color is a path.').replace('{holder}', holder['Name']))
            if pw.get('Journal'):
                journal(st, pw['Journal'].replace('{holder}', holder['Name']))
            strain_rise(st, holder, 'the Prism showed the path')
        if a.get('Do', {}).get('fight'):                          # loud: the fight is the round
            if arg == 'loud' and part(st)['Id'] == 'p10':
                st['Flags'].append('loud-10')
            if any(f in st['Flags'] for f in part(st).get('FoesFirstIf', [])):
                a = dict(a, Do=dict(a['Do'], foes_first=True))
            do(st, a['Do'])
            st['Screen'] = 'outcome'
            st['Out'].append(a.get('Say') or 'Loud it is. The doors come down and the tower answers.')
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
    if verb == 'clock' and st.get('Pending') == 'clockpick':
        name, n = st['ClockPick'][int(arg)]
        st['Pending'] = None
        fill(st, CLOCK_BY_NAME.get(name, name), n)
        return
    if verb == 'keys' and s == 'outcome':                          # Gandor 19:22 (PX-51): opening the data keys after Part 5 is a short rest
        if arg == 'leave':
            st['Flags'].append('keys-left')
            st['Out'].append('You put the keys away. The tunnels will not wait.')
            return
        st['Flags'].append('keys-opened')
        short_rest(st, 'all')
        h = max([x for x in st['Crew'] if not x['Down']] or st['Crew'], key=lambda x: skill_bonus(x, 'Tech')[0])
        b = skill_bonus(h, 'Tech')[0] + style_bonus(st)
        face = dice.d(20)
        ok = face == 20 or (face != 1 and face + b >= 15)
        st['Out'].append('[ROLL] %s, Tech: d20 %d %s = %d vs DC 15. %s.' % (h['Name'], face, dice.signed(b), face + b, 'PASS' if ok else 'MISS'))
        if ok:
            do(st, {'flag': ['knows-vault42']})
            st['Out'].append('The keys open on coordinates: Vault 42.')
        else:
            st['Out'].append('The keys stay shut. You keep them.')
        return
    if verb == 'alcove' and st.get('Alcove'):
        st['Alcove'] = False
        if arg == 'rest':
            st['Out'].append(cut_text(st, part(st)['Alcove'].get('Done', 'You sit with your backs to the cut stone, and for a while nobody says anything.')))
            short_rest(st, 'all')
            journal(st, part(st)['Alcove'].get('Journal', 'We rested in an alcove somebody built ten thousand years ago.'))
        else:
            st['Out'].append('You go on as you are.')
        return
    if verb == 'seal' and arg == 'early' and st.get('FightNext'):
        st['Flags'].append('seal-tried')
        h = seal_hand(st)
        sl = data('parts')['Fights']['p7-gate']['Seal']
        sk = best_skill(h, sl['Skills'])
        b = skill_bonus(h, sk)[0] + style_bonus(st)
        face = dice.d(20)
        ok = face == 20 or (face != 1 and face + b >= sl['Dc'])
        st['Out'].append('[ROLL] %s, working the seal before anything rises: d20 %d %s %s = %d vs DC %d. %s.' % (h['Name'], face, dice.signed(b), sk, face + b, sl['Dc'], 'SUCCESS' if ok else 'FAILED'))
        if ok:
            st['SealBank'] = 1
            st['Out'].append('  One ring of glyphs goes still. Two to go.')
        else:
            st['FightNext']['FoesFirst'] = True
            st['Out'].append('  The glyphs flare under %s\'s hands. Under the platform, something wakes at once.' % h['Name'])
        return
    if verb == 'camp' and s == 'part' and part(st).get('NoRoll'):
        return part9(st)
    if verb == 'run' and s == 'outcome' and st.get('MayRun'):
        return run_away(st)
    if verb in ('rest', 'down') and s == 'part' and part(st).get('Downtime'):
        return downtime_act(st, verb, arg)
    if verb == 'fight' and arg == 'start':
        st['MayRun'] = False
        cs = data('parts')['Fights'][st['FightNext']['Id']].get('Cutscene')   # PX-43: cs6 plays before the container fight
        if cs and cs not in st['Memories'] and cs in data('cutscenes')['Cuts']:
            return start_cut(st, cs, 'fightnext')
        return fight_start(st)
    if s == 'fight':
        return fight_act(st, cmd)
    if verb == 'tocity' and s == 'end':                          # RIFT-23: the view hands the crew to the city (city.from_prelude)
        st['Screen'] = 'tocity'
        return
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
    sl = (p.get('SkillLines') or {}).get(sk)                   # PX-65: the skill's own line (Shakespeare's P-1/P-2/P-3 words)
    if sl:                                                     # Pass a success; Close a miss by 1 to 3; Miss a failure
        key = 'Pass' if ok else ('Close' if dc - total <= 3 else 'Miss')
        if sl.get(key):
            said = st.setdefault('RoundSaid', {}) if len(st['Rolls']) > 1 else st.__setitem__('RoundSaid', {}) or st['RoundSaid']
            if key == 'Pass' and '%s|%s' % (sk, key) in said:            # RIFT-29 (Shakespeare 12:40, 5): the same task's success line once a round
                st['Out'].append('  %s finds the same.' % name)
            else:
                st['Out'].append('  ' + sl[key].replace('{name}', name))
            said['%s|%s' % (sk, key)] = name                  # a str key: the state is saved as JSON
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
    do(st, (r.get('DoBy') or {}).get(st.get('Approach'), r.get('Do', {})))      # PX-61: a result's effect by approach (Part 13)
    if p.get('Tremor'):                                          # PX-61 (P-3 table, Part 11): one breach tremor after the round
        tm = p['Tremor']
        st['Out'] += ['', tm['Text']]
        htag = ' (1.5x master)' if st['Style'] == 'master' else ''
        for h in st['Crew']:
            b = h.get('Saves', {}).get(tm['Save'], dice.mod(h['Abilities'][tm['Save']]))
            face = dice.d(20)
            dmg = roll_hazard_damage(st, tm['Dmg'])
            dmg = dmg // 2 if face + b >= tm['Dc'] else dmg
            h['Hp'] = max(1, h['Hp'] - dmg)
            st['Out'].append('[ROLL] %s, %s save: d20 %d %s = %d vs DC %d. %d damage%s.' % (h['Name'], tm['Save'], face, dice.signed(b), face + b, tm['Dc'], dmg, htag))
    if p.get('Alcove') and not p.get('ApproachChecks'):          # PX-61: the landing (never skipped), Part 8's alcove shape
        st['Alcove'] = True
        st['Out'] += ['', p['Alcove']['Text'], p['Alcove']['Say']]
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
    fs = p.get('Foreshadow', [])
    st['Out'] += [''] + p.get('AfterLines', []) + ([fs] if isinstance(fs, str) else fs)
    if p.get('Always'):                                           # PX-43 (P-2 table, Part 4 ALWAYS): the message from nobody
        do(st, p['Always'])
    if p.get('After'):
        do(st, p['After'])
    if p['Id'] == 'p1' and 'cache' in st['Flags'] and 'cache-found' not in st['Flags']:   # PX-21: the cache is named, so it is given
        st['Flags'].append('cache-found')
        st.setdefault('Carry', []).append(CACHE_ITEM)
        st['Out'] += ['', 'Behind the false wall: a crate with the serial numbers burned off. Inside, %s.' % CACHE_ITEM]
        journal(st, 'Found a cache behind a false wall in the Underveil.')
    if p.get('LevelTo') and not p.get('NoRoll'):                 # PX-61: Part 13 ends P-3 at LEVEL 5
        level_up(st, p['LevelTo'])
        st['Out'].append('LEVEL %d. %s' % (p['LevelTo'], p.get('Level', '')))
    if p.get('EndJournal'):
        journal(st, p['EndJournal'])
    if p.get('CutAfter') and p['CutAfter'] not in st['Memories'] and p['CutAfter'] in data('cutscenes')['Cuts']:   # PX-64: CS12, the hook
        return start_cut(st, p['CutAfter'], 'next')
    if p['Id'] == 'p1':
        return goto(st, 'after-p1')
    goto(st, 'next')


def level_up(st, to):
    """GM_Ruling_GEM-49 s1.2.4: re-sheet Iconic Crew from iconics_levels.json at Levels 4, 5, and 6 during Prelude."""
    for h in st['Crew']:
        avg, sides, lvl = hit_die(h)
        cur_lvl = h.get('Level', lvl)
        if cur_lvl >= to:
            continue
        key = h['Name'].split()[0].lower()
        if key in rules.ICONICS:
            s = rules.sheet(key, to)
            pb = rules.prof(to)
            h['Level'] = to
            h['MaxHp'] = s['hp_max']
            h['Hp'] = h['MaxHp']
            h['HitDice'] = to
            h['Ac'] = s['ac']
            h['Prof'] = pb
            h['Bp'] = rules.bp_pool(to, s['affinity'])
            h['BpLeft'] = h['Bp']
            h['Abilities'] = {ab: s[ab.lower()] for ab in ('STR', 'DEX', 'CON', 'INT', 'WIS', 'CHA')}
            h['Init'] = dice.mod(h['Abilities']['DEX'])
            for ab in list(h.get('Saves', {}).keys()):
                h['Saves'][ab] = pb + dice.mod(h['Abilities'][ab])
            h['Skills'] = {("Thieves' tools" if k == "thieves' tools" else k): v for k, v in s['skills'].items()}
            sa = s['attack']
            h['Attack']['Bonus'] = sa['bonus']
            h['Attack']['Dmg'] = [sa['dice'][0], sa['dice'][1], sa['plus']]
            if 'exploit' in sa and 'Extra' in h:
                h['Extra']['Dmg'] = [sa['exploit'][0], sa['exploit'][1], 0]
            if 'edge' in sa and 'Edge' in h:
                h['Edge']['Dmg'] = [sa['edge'][0], sa['edge'][1], 0]
            if 'drone' in sa and 'Drone' in h:
                h['Drone'] = {'Bonus': sa['drone']['bonus'], 'Dmg': [sa['drone']['dice'][0], sa['drone']['dice'][1], sa['drone']['plus']]}
            if 'charges' in sa and 'Charges' in h:
                h['Charges'] = sa['charges']
                h['ChargesLeft'] = sa['charges']
        else:
            h['MaxHp'] += avg + dice.mod(h['Abilities']['CON'])
            h['Level'] = to
            h['Hp'] = h['MaxHp']
            h['HitDice'] = to


# ------------------------------------------------------------------ the fight (abstract board: the node, the echoes, the crew)

INTEGRITY_RULE = 'pool'         # Gandor 12-08 15:41: Integrity is its own pool, full at every dive: hit point maximum (Net-Native + proficiency).


def integrity_max(h):
    return rules.integrity_max(h['MaxHp'], h.get('Prof', 2), bool(h.get('NetNative')))


def fight_start(st):
    fid = st['FightNext']['Id']
    fd = data('parts')['Fights'][fid]
    foes = []
    first_foes = fd['Waves'][0] if fd.get('Waves') else fd['Foes']      # PX-52: Part 8 comes in two waves
    nt = int(st.pop('Turrets', 0) or 0)
    if fd.get('Turrets') and nt:
        first_foes = list(first_foes) + [fd['Turrets']['Foe']] * nt
    for i, f in enumerate(first_foes):
        f = by_difficulty(st, f)
        foes.append(dict(f, Id=i, Name='%s %s' % (f['Name'], 'ABCDEFG'[i]), MaxHp=f['Hp']))   # PX-43: four foes in the plaza
    dive = bool(fd.get('Dive'))
    for h in st['Crew']:
        if dive:
            h.setdefault('Integrity', integrity_max(h))
        h['AtNode'] = False
        h['AtObj'] = False                                       # PX-43: the stabilizer (Part 6)
        h['Down'] = (h['Integrity'] <= 0) if dive else h['Hp'] <= 0
        h['ExploitUsed'] = False
    st['Fight'] = {'Id': fid, 'Foes': foes, 'Round': 1, 'Turn': 0, 'Dive': dive, 'Pulls': 0, 'Over': False,
                   'Order': [h['Name'] for h in st['Crew']], 'First': st['FightNext'].get('First'), 'Wave': 0, 'SealN': st.pop('SealBank', 0),
                   'SealOpen': bool(fd.get('Seal')) and fd['Seal']['OpenWith'] in st['Flags']}
    if fd.get('Integrity'):                                       # PX-61 (P-3 table, Part 12): the stabilizer
        st['Fight']['Integrity'] = fd['Integrity']['Fewer'] if fd['Integrity'].get('FewerFlag', 'integrity-60') in st['Flags'] else fd['Integrity']['Start']   # PX-71: its own flag
        st['Out'].append('%s: integrity %d. It drops %d a round while their technician stands.' % (fd['Integrity'].get('Name', 'THE STABILIZER'), st['Fight']['Integrity'], fd['Integrity']['Drop']))   # PX-71: THE CHANNEL
    if fd.get('Seal') and st['Fight']['SealOpen']:
        st['Out'].append('The Resistance codes are good: the seal opens before anything rises. The constructs stop to greet the vault.')
        st['Fight']['Stunned'] = True
    st['FoesFirstNext'] = bool(st['FightNext'].get('FoesFirst'))
    st['JoinsNext'] = st['FightNext'].get('Joins')
    st['FightNext'] = None
    st['Screen'] = 'fight'
    fw = part(st).get('FightWords')                               # PX-81 (Dexter): every fight that has an Intro says it (Part 6's stalkers never did)
    fw = fw if fw and fw.get('Intro') and fw.get('Id', fd.get('Id', st['Fight']['Id'])) == st['Fight']['Id'] else None
    st['Out'].append('FIGHT: %s. %s' % (fd['Title'], ('%s successes at the node pull the fragment and end it.' % {2: 'Two', 3: 'Three'}.get(fd['Node']['Need'], str(fd['Node']['Need']))) if fd.get('Node') else 'Put them down.'))
    if fw:
        intro = fw['Intro']
        if any(x['Name'].startswith('turret') for x in foes) and intro.startswith('As the last turret dies, '):   # hand-play BAD: a turret is still up
            intro = 'A turret is still firing when ' + intro[len('As the last turret dies, '):]
        if st['Fight'].get('SealOpen') and intro.startswith('As the last turret dies, '):   # PX-80 (Shakespeare's hand-play): the codes opened the seal
            intro = ('The gate swings open on the Resistance\'s codes, and the Riftveil constructs rise from under the platform and turn to it, '
                     'like flowers to a lamp. The Syndicate reinforcements do not: they come round the corner with breach-lit eyes.')
        objective = fw.get('Objective', '')
        if objective and st['Fight'].get('Integrity') is not None:     # PX-64: the stabilizer's words carry its number and the holder's odds
            hd = fd['Integrity']['Hold']
            best = max([x for x in st['Crew'] if not x['Down']] or st['Crew'], key=lambda x: skill_bonus(x, hd['Skill'])[0])
            objective = objective.replace('{integrity}', str(st['Fight']['Integrity'])).replace('{holder_odds}', '%s %d%%' % (best['Name'], odds(st, best, hd['Skill'], hd['Dc'])))
        st['Out'] += [intro] + ([objective] if objective and not st['Fight'].get('SealOpen') else [])
    st['Fight']['Joins'] = st.get('JoinsNext')
    if st.get('FoesFirstNext'):                                   # PX-43 (P-2 table): LOUD on Part 5 / FEWER: they act first
        st['FoesFirstNext'] = False
        st['Out'].append('They move first.')
        foes_act(st)
        return skip_down(st)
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
    if fd.get('Objective'):                                         # PX-43 (Gandor P-2 table, Part 6): the glitching stabilizer
        ob = fd['Objective']
        if h.get('AtObj'):
            o.append(('%s: work %s (%s %s vs DC %d, %d%%; the Hollowbacks lose Phase step for a round)' % (h['Name'], ob['Name'], ob['Skill'],
                      dice.signed(skill_bonus(h, ob['Skill'])[0] + style_bonus(st)), ob['Dc'], odds(st, h, ob['Skill'], ob['Dc'])), 'obj'))
        else:
            o.append(('%s: get to %s (the turn)' % (h['Name'], ob['Name']), 'toobj'))
    if fd.get('Integrity'):
        hd = fd['Integrity']['Hold']
        o.append(('%s: hold the stabilizer (%s %s vs DC %d, %d%%; integrity %d, +%d)' % (h['Name'], hd['Skill'], dice.signed(skill_bonus(h, hd['Skill'])[0] + style_bonus(st)),
                  hd['Dc'], odds(st, h, hd['Skill'], hd['Dc']), f['Integrity'], hd['Up']), 'hold'))
    if fd.get('Seal') and not f.get('SealOpen'):                    # PX-52 (P-2 table, Part 7): three successes open the gate
        sl = fd['Seal']
        sk = best_skill(h, sl['Skills'])
        o.append(('%s: work the seal (%s %s vs DC %d, %d%%; %d of %d; it opens: the constructs lose their next turn)' % (h['Name'], sk,
                  dice.signed(skill_bonus(h, sk)[0] + style_bonus(st)), sl['Dc'], odds(st, h, sk, sl['Dc']), f['SealN'], sl['Need']), 'seal'))
    if fd.get('Node'):
        if h['AtNode']:
            sk = best_skill(h, fd['Node']['Skills'])
            o.append(('%s: work the node (%s %s vs DC %d, %d%%; %d of %d pulled)' % (h['Name'], sk, dice.signed(skill_bonus(h, sk)[0] + style_bonus(st)),
                      fd['Node']['Dc'], odds(st, h, sk, fd['Node']['Dc']), f['Pulls'], fd['Node']['Need']), 'node'))
        else:
            o.append(('%s: get to the node (the turn)' % h['Name'], 'tonode'))
    return o


def phased(st, foe):
    """Phase (Gandor PX-05): every hit lands half; PX-43: not while the stabilizer holds (Part 6's objective, ruled: 1 round)."""
    f = st.get('Fight') or {}
    if foe.get('PhaseStep'):                                      # Gandor 19:22: Phase STEP is a move (teleport 15 ft), not half damage
        return False
    return bool(foe.get('Phase')) and f.get('SteadyUntil', 0) < f.get('Round', 0)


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
            if phased(st, foe) and got:                          # Gandor PX-05: Phase halves a charge too (fire or force)
                got = max(1, got // 2)
            foe['Hp'] = max(0, foe['Hp'] - got)
            st['Out'].append('[ROLL] %s, Dexterity save: d20 %d +%d = %d vs DC 13. %s: %d. %s.' % (foe['Name'], face, foe.get('Save', 0), face + foe.get('Save', 0),
                             'HALF' if ok else 'FULL', got, 'It ' + dies(st, foe) if foe['Hp'] == 0 else '%d left' % foe['Hp']))
    elif cmd.startswith('atk:') or cmd.startswith('edge:'):
        foe = next(x for x in standing_foes(st) if x['Id'] == int(cmd.split(':')[1]))
        adv = h['Attack'].get('AdvVs') == 'construct' and foe.get('Construct')
        dmg, faces = hit(st, h['Name'], foe, h['Attack']['Bonus'], h['Attack']['Dmg'], h['Attack']['Name'], adv, dis=h.pop('Static', False))
        if dmg and phased(st, foe):                            # Gandor PX-05: Phase halves all but breach and psychic damage
            dmg = max(1, dmg // 2)
            st['Out'].append('  It is half here and half not: the blow lands for %d.' % dmg)
        if dmg and foe.get('ResistVs') == h['Attack']['Name']:  # PX-53 (Ch 7 Echo 1, Adapts): it learned this weapon
            dmg = max(1, dmg // 2)
            st['Out'].append('  It has learned %s: the blow lands for %d.' % (h['Attack']['Name'], dmg))
        st['LastBlow'] = h['Attack']['Name']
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
            if dmg and phased(st, t):
                dmg = max(1, dmg // 2)
            if dmg:
                t['Hp'] = max(0, t['Hp'] - dmg)
                st['Out'].append('  %d damage. %s %s.' % (dmg, t['Name'], dies(st, t) if t['Hp'] == 0 else 'has %d left' % t['Hp']))
    elif cmd == 'tonode':
        h['AtNode'] = True
        st['Out'].append('%s pushes through the data streams to the node.' % h['Name'])
    elif cmd == 'toobj':
        h['AtObj'] = True
        st['Out'].append('%s gets to %s.' % (h['Name'], fd['Objective']['Name']))
    elif cmd == 'obj' and h.get('AtObj'):
        ob = fd['Objective']
        b = skill_bonus(h, ob['Skill'])[0] + style_bonus(st)
        face = dice.d(20)
        ok = face == 20 or (face != 1 and face + b >= ob['Dc'])
        st['Out'].append('[ROLL] %s, working %s: d20 %d %s %s = %d vs DC %d. %s.' % (h['Name'], ob['Name'], face, dice.signed(b), ob['Skill'], face + b, ob['Dc'], 'SUCCESS' if ok else 'FAILED'))
        if ok:
            f['SteadyUntil'] = f['Round'] + 1
            st['Out'].append('  The stabilizer catches. The air goes still; for a round the Hollowbacks are only here.')
    elif cmd == 'hold' and fd.get('Integrity'):
        hd = fd['Integrity']['Hold']
        b = skill_bonus(h, hd['Skill'])[0] + style_bonus(st)
        face = dice.d(20)
        ok = face == 20 or (face != 1 and face + b >= hd['Dc'])
        st['Out'].append('[ROLL] %s, holding the stabilizer: d20 %d %s %s = %d vs DC %d. %s.' % (h['Name'], face, dice.signed(b), hd['Skill'], face + b, hd['Dc'], 'SUCCESS' if ok else 'FAILED'))
        hw = (part(st).get('FightWords') or {}).get('Hold') or {}
        if ok:
            f['Integrity'] = min(100, f['Integrity'] + hd['Up'])
            st['Out'].append('  ' + hw.get('Pass', 'Integrity back up.').replace('{name}', h['Name']) + ' (integrity %d)' % f['Integrity'])
        elif hw.get('Miss'):
            st['Out'].append('  ' + hw['Miss'].replace('{name}', h['Name']))
    elif cmd == 'seal' and fd.get('Seal') and not f.get('SealOpen'):
        sl = fd['Seal']
        sk = best_skill(h, sl['Skills'])
        b = skill_bonus(h, sk)[0] + style_bonus(st)
        face = dice.d(20)
        ok = face == 20 or (face != 1 and face + b >= sl['Dc'])
        st['Out'].append('[ROLL] %s, working the seal: d20 %d %s %s = %d vs DC %d. %s.' % (h['Name'], face, dice.signed(b), sk, face + b, sl['Dc'], 'SUCCESS' if ok else 'FAILED'))
        if ok:
            f['SealN'] += 1
            if f['SealN'] >= sl['Need']:
                f['SealOpen'] = f['Stunned'] = True
                st['Out'].append('  The glyphs on the gate go still, one ring at a time, and it opens. The constructs turn to it, and stop.')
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
    echoes(st)
    if fd.get('Integrity') and not f.get('TechDownSaid') and any(x.get('Technician') and x['Hp'] <= 0 for x in f['Foes']):   # PX-64
        f['TechDownSaid'] = True
        td = (part(st).get('FightWords') or {}).get('TechDown')
        if td:
            st['Out'].append(td)
    if not standing_foes(st):
        waves = fd.get('Waves') or []
        if f.get('Wave', 0) + 1 < len(waves):                     # PX-52: the next wave rises at once
            f['Wave'] = f.get('Wave', 0) + 1
            for nf in waves[f['Wave']]:
                nf = by_difficulty(st, nf)
                f['Foes'].append(dict(nf, Id=len(f['Foes']), Name='%s %s' % (nf['Name'], 'ABCDEFGHIJ'[len(f['Foes'])]), MaxHp=nf['Hp']))
            st['Out'].append((part(st).get('FightWords') or {}).get('Wave2', 'More of them rise.'))
            return next_turn(st)
        st['Out'].append('The last of them is gone.')
        if fd.get('Seal') and not f.get('SealOpen'):
            f['SealOpen'] = True
            st['Out'].append('With nothing left to stop you, you work the seal at your own pace. It opens.')
        fw = part(st).get('FightWords') or {}
        if fd.get('Seal') or fd.get('Waves') or fd.get('Integrity') or fd.get('WinWords'):   # PX-71: Part 16's door opens however it is won
            st['Out'].append(fw.get('Win', ''))
            if fd.get('WinWords') and fw.get('After'):
                st['Out'].append(fw['After'])
        if fd.get('Win'):
            do(st, fd['Win'])
        if fd.get('Integrity') and f.get('Integrity', 100) <= fd['Integrity']['Fail']:   # PX-61: it held, barely, or it did not
            do(st, {'flag': [fd['Integrity'].get('FailFlag', 'stabilizer-failing')], 'clock': ['Abyss', 1]})   # PX-71: channel-broken in Part 17
            st['Out'].append((part(st).get('FightWords') or {}).get('Failing', 'THE STABILIZER: integrity {integrity}. It is failing.').replace('{integrity}', str(f['Integrity'])))
        elif fd.get('Integrity') and (part(st).get('FightWords') or {}).get('Holding'):
            st['Out'].append(part(st)['FightWords']['Holding'].replace('{integrity}', str(f['Integrity'])))
        if fd.get('RelicReactions'):
            relic_reactions(st)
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
        if f['Round'] == 1 and f.get('Joins'):                    # PX-43 (P-2 table, Part 6 FEWER, ruled): he joins at the END of round 1
            j = (data('parts')['Fights'][f['Id']].get('Joins') or {})
            if j.get('Foe'):
                nf = by_difficulty(st, j['Foe'])
                f['Foes'].append(dict(nf, Id=len(f['Foes']), Name='%s %s' % (nf['Name'], 'ABCDEFG'[len(f['Foes'])]), MaxHp=nf['Hp']))
                st['Out'].append('Boots behind you. A Syndicate enforcer comes down the tunnel and joins the fight.' if 'scarred-guard' not in st['Flags']
                                 else 'Boots behind you. The scarred guard from the morning walks into the tunnel light, rifle up, unhurried.')
            f['Joins'] = None
        f['Round'] += 1
        st['Out'].append('-- Round %d --' % f['Round'])
        fd = data('parts')['Fights'][f['Id']]
        if fd.get('Integrity') and any(x.get('Technician') for x in standing_foes(st)):   # PX-61: it falls while the technician works
            f['Integrity'] = max(0, f['Integrity'] - fd['Integrity']['Drop'])
            il = ((part(st).get('FightWords') or {}).get('IntegrityLines') or {}).get(str(f['Integrity']))
            st['Out'].append('%s: integrity %d.%s' % (fd['Integrity'].get('Name', 'THE STABILIZER'), f['Integrity'], (' ' + il) if il else ''))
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
    dive = (st.get('Fight') or {}).get('Dive')                   # PX-43: RUN hurts outside a fight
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
    stunned = f.pop('Stunned', False)
    for foe in standing_foes(st):
        up = [h for h in st['Crew'] if not h['Down']]
        if not up:
            break
        if stunned and foe.get('Construct'):                      # PX-52: the gate opened; the constructs lose this turn
            st['Out'].append('%s stands turned to the open gate, and does nothing.' % foe['Name'])
            continue
        h = up[dice.d(len(up)) - 1]                               # each foe picks one of the standing crew (Gandor's sim spreads its attacks)
        face = dice.d(20)
        tot = face + foe['Atk']
        ok = face == 20 or (face != 1 and tot >= h['Ac'])
        st['Out'].append('[ROLL] %s at %s: d20 %d%s +%d = %d vs AC %d. %s.' % (foe['Name'], h['Name'], face, natural(face), foe['Atk'], tot, h['Ac'], 'HIT' if ok else 'MISS'))
        if ok:
            dmg, faces = dice.roll(foe['Dmg'])
            if foe.get('Surge'):                                  # PX-53 (Ch 7 Echo 2, Surge): +1d6 breach damage
                dmg += dice.d(6)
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
    """Legacy tuple helper wrapping rules.scale_hazard without tripling 1-die hazards."""
    h = rules.scale_hazard((0, 0, spec[0], spec[1]), st['Style'])
    return [h[2], h[3], spec[2]]


def roll_hazard_damage(st, spec):
    """GM_Ruling_GEM-49 s1.1: keep base dice intact (1d6, 1d8, 2d6) and scale rolled damage total by DIFFICULTY[style]['hazard']."""
    raw, _ = dice.roll(spec)
    return rules.scale_hazard_damage(raw, st['Style'])


def hazard(st, hz):
    who = [h for h in st['Crew'] if not h['Down']]
    if hz.get('One') and who:                                     # Gandor PX-51: the surge runs along the pier edge and finds ONE of them
        pick = who[dice.d(len(who)) - 1]
        st['Out'].append(hz.get('OneLine', '%s runs along the edge. {name} is on it: a DC %d %s save.' % (hz['Name'], hz['Dc'], hz['Save'])).format(name=pick['Name']))
        who = [pick]
    else:
        st['Out'].append('%s. Everyone: a DC %d %s save.' % (hz['Name'], hz['Dc'], hz['Save']))
    htag = ' (1.5x master)' if st['Style'] == 'master' else ''
    for h in who:
        if h['Down']:
            continue
        b = h.get('Saves', {}).get(hz['Save'], dice.mod(h['Abilities'][hz['Save']]))
        face = dice.d(20)
        dmg = roll_hazard_damage(st, hz['Dmg'])
        ok = face + b >= hz['Dc']
        dmg = dmg // 2 if ok else dmg
        st['Out'].append('[ROLL] %s, %s save: d20 %d %s = %d vs DC %d. %s: %d damage%s.' % (h['Name'], hz['Save'], face, dice.signed(b), face + b, hz['Dc'], 'HALF' if ok else 'FULL', dmg, htag))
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
    names = [x['Name'] for x in f['Foes']]
    names = [n.rsplit(' ', 1)[0] if len(n.rsplit(' ', 1)) == 2 and len(n.rsplit(' ', 1)[1]) == 1 else n for n in names]   # PX-52: waves and turrets count too
    groups = [(n, names.count(n)) for n in dict.fromkeys(names)]
    nums = {1: 'a', 2: 'two', 3: 'three', 4: 'four', 5: 'five', 6: 'six'}
    foe = ' and '.join(('%s %s' % (nums.get(c, c) if not (c == 1 and n[:1].lower() in 'aeiou') else 'an', plural(n) if c > 1 else n)) for n, c in groups)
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


# ------------------------------------------------------------------ PX-43 (Dexter, staged): P-2's first sitting: the Intermission, RUN, the rests

CLOCK_BY_NAME = {'The Splinter': 'Splinter', 'Riftflare Crossroads': 'Syndicate', 'Project Abyss': 'Abyss'}


def hit_die(h):
    """Each iconic's hit die (rules.ICONICS, Appendix A): the average the sims use, its sides, and current hero level."""
    k = h['Name'].split()[0].lower()
    ic = rules.ICONICS.get(k, {})
    return ic.get('hdie', 7), ic.get('hdie_sides', 8), h.get('Level', ic.get('level', 3))


def short_rest(st, spend):
    """Gandor P-2 table, the Intermission: each spends hit dice as they choose: 'one', 'all' or 'none' (the button says which)."""
    for h in st['Crew']:
        avg, sides, lvl = hit_die(h)
        h.setdefault('HitDice', lvl)
        n = {'one': 1, 'all': h['HitDice'], 'none': 0}[spend]
        n = min(n, h['HitDice'])
        if n and h['Hp'] < h['MaxHp']:
            before, used = h['Hp'], 0
            h['Hp'] = max(0, h['Hp'])
            while used < n and h['Hp'] < h['MaxHp']:              # PX-43 hand-play: a die at a time, and none spent once whole
                h['Hp'] = min(h['MaxHp'], h['Hp'] + max(1, dice.d(sides) + dice.mod(h['Abilities']['CON'])))
                used += 1
            n = used
            h['HitDice'] -= n
            h['Down'] = h['Hp'] <= 0
            st['Out'].append('[ROLL] %s spends %d hit %s (d%d + CON each): %d back. %d of %d.' % (h['Name'], n, 'die' if n == 1 else 'dice', sides, h['Hp'] - before, h['Hp'], h['MaxHp']))
        else:
            st['Out'].append('%s rests. %d of %d, %d hit dice left.' % (h['Name'], h['Hp'], h['MaxHp'], h['HitDice']))
    st['Rested'] = True


def long_rest(st):
    """RULINGS-P1 / rules.long_rest: hit points and hit dice full, Breach Points back, Strain down 2."""
    for h in st['Crew']:
        h['Hp'], h['Down'] = h['MaxHp'], False
        h['HitDice'] = hit_die(h)[2]
        h['BpLeft'] = h['Bp']
        h['Strain'] = max(0, h.get('Strain', 0) - 2)
    st['Out'].append('A long rest: hit points, hit dice and Breach Points back; Strain down 2.')


def downtime_options(st):
    """The Intermission: rest first (spend 1 / spend all / none), then each character picks ONE downtime check (DC 13), odds shown."""
    p = part(st)
    if not st.get('Rested'):
        return [('Rest: each of you spends one hit die.', 'rest:one'), ('Rest: each of you spends all your hit dice.', 'rest:all'),
                ('Rest without spending hit dice.', 'rest:none')]
    dt = p['Downtime']
    taken = set(st['Downtime'].values())
    for h in st['Crew']:
        if h['Name'] in st['Downtime']:
            continue
        o = []
        for sk, w in dt['Skills'].items():
            if sk in taken:
                continue
            tail = '' if st['Style'] == 'master' else ' (%d%%)' % odds(st, h, sk, dt['Dc'])
            o.append(('%s: %s %s %s%s' % (h['Name'], w['Do'], sk, dice.signed(skill_bonus(h, sk)[0] + style_bonus(st)), tail), 'down:%s|%s' % (h['Name'], sk)))
        return o or [('%s: sit with the others.' % h['Name'], 'down:%s|-' % h['Name'])]
    return [('Go on.', 'go:after')]


def downtime_act(st, verb, arg):
    p = part(st)
    if verb == 'rest':
        st['Out'].append(p['Scene'][0] if p.get('Scene') else '')
        return short_rest(st, arg)
    name, sk = arg.split('|')
    st['Downtime'][name] = sk
    if sk == '-':
        return
    w = p['Downtime']['Skills'][sk]
    h = hero(st, name)
    b = skill_bonus(h, sk)[0] + style_bonus(st)
    face = dice.d(20)
    dc = p['Downtime']['Dc'] + (2 if st['Style'] == 'master' else 0)
    ok = face == 20 or (face != 1 and face + b >= dc)
    st['Out'].append('[ROLL] %s, %s: d20 %d %s = %d vs DC %d. %s.' % (name, sk, face, dice.signed(b), face + b, dc, 'PASS' if ok else 'MISS'))
    st['Out'].append(w['Pass'] if ok else w['Miss'])
    dd = w.get('DoPass' if ok else 'DoMiss') or {}
    fl = dd.get('flag')
    do(st, {'flag': [fl] if isinstance(fl, str) else (fl or [])})
    if dd.get('owe'):
        do(st, {'flag': ['owes-' + dd['owe'].lower()]})
    for it in dd.get('item', []):
        st.setdefault('Carry', []).append(it)
    if len(st['Downtime']) == len(st['Crew']) and p.get('Foreshadow'):
        pass


def seal_hand(st):
    sl = data('parts')['Fights']['p7-gate']['Seal']
    up = [h for h in st['Crew'] if not h['Down']] or st['Crew']
    return max(up, key=lambda h: skill_bonus(h, best_skill(h, sl['Skills']))[0])


ECHO_MODS = {1: 'Adapts', 2: 'Surge', 3: 'Splits', 4: 'The vault shifts'}


def echoes(st):
    """PX-53 (Ch 7, Echo modifiers in a vault fight): when a guardian is first bloodied, d4: it fires on 2-4; then d4."""
    f = st['Fight']
    for foe in list(standing_foes(st)):
        if not foe.get('Echo') or foe.get('Bloodied') or foe['Hp'] > foe['MaxHp'] // 2:
            continue
        foe['Bloodied'] = True
        t = dice.d(4)
        if t == 1:
            st['Out'].append('[ROLL] %s is bloodied. The echo die: d4 %d. The breach in it gutters, and goes quiet.' % (foe['Name'], t))
            continue
        m = dice.d(4)
        st['Out'].append('[ROLL] %s is bloodied. The echo die: d4 %d, it answers; d4 %d: %s.' % (foe['Name'], t, m, ECHO_MODS[m].upper()))
        if m == 1:
            foe['ResistVs'] = st.get('LastBlow')
            st['Out'].append('  It flickers, and comes back knowing %s now. It will not take that the same way twice.' % (('the ' + st['LastBlow'].lower()) if st.get('LastBlow') else 'what hit it'))
        elif m == 2:
            foe['Surge'] = True
            st['Out'].append('  Breach light pours down its arms like water. Its blows carry an extra d6 now.')
        elif m == 3:
            half = max(1, foe['Hp'] // 2)
            foe['Hp'] = half
            twin = dict(foe, Id=len(f['Foes']), Name='%s %s' % (foe['Name'].rsplit(' ', 1)[0], 'ABCDEFGHIJKL'[len(f['Foes'])]), Hp=half, Bloodied=True)
            f['Foes'].append(twin)
            st['Out'].append('  It comes apart down the middle without falling, and there are two of it, each half as whole.')
        else:
            for h in st['Crew']:
                h['AtObj'] = h['AtNode'] = False
            st['Out'].append('  The vault shifts: the floor turns a quarter under your feet, and nobody is standing where they were.')


RELIC_REACT = {3: 'Overload', 4: 'Wakes', 5: 'Takes in the breach', 6: 'Visions'}


def relic_reactions(st):
    """PX-53 (Ch 7, Relic Reactions): each relic the first time it is handled: d6, fires on 3-6; then d6."""
    up = [h for h in st['Crew'] if h['Hp'] > 0] or st['Crew']
    for relic in ('the Annunaki Fire Relic', 'the Shard of Frozen Light', 'the Prism of the Forgotten'):
        h = up[dice.d(len(up)) - 1]
        t = dice.d(6)
        if t <= 2:
            st['Out'].append('[ROLL] %s picks up %s: d6 %d. It lies in the hand like any stone.' % (h['Name'], relic, t))
            continue
        r = dice.d(6)
        kind = RELIC_REACT.get(r, 'Dormant')
        st['Out'].append('[ROLL] %s picks up %s: d6 %d, it stirs; d6 %d: %s.' % (h['Name'], relic, t, r, kind.upper()))
        if kind == 'Overload':
            dmg, _ = dice.roll([2, 6, 0])
            for x in st['Crew']:
                b = x.get('Saves', {}).get('DEX', dice.mod(x['Abilities']['DEX']))
                face = dice.d(20)
                got = dmg // 2 if face + b >= 13 else dmg
                x['Hp'] = max(1, x['Hp'] - got)
                st['Out'].append('  %s: DEX save d20 %d %s = %d vs DC 13, %d breach damage.' % (x['Name'], face, dice.signed(b), face + b, got))
        elif kind == 'Wakes':
            h['BpLeft'] = h.get('BpLeft', 0) + 1
            st['Out'].append('  It knows %s. One Breach Point more, for now (gone at the next long rest).' % h['Name'])
        elif kind == 'Takes in the breach':
            strain_rise(st, h, 'a relic took in the breach')
        elif kind == 'Visions':
            st['Out'].append('  For a breath %s sees a stair going down under Vault 43, and a light at the bottom of it that is not a lamp.' % h['Name'])
            journal(st, '%s saw a stair under Vault 43, holding %s.' % (h['Name'], relic))
        else:
            st['Out'].append('  It stirs, and settles, and waits. Nothing yet.')


def part8(st, key):
    """PX-52 (P-2 table, Part 8): one Perception check with Help first; then the approach as a round each, auto-rolled with every die shown;
    then the alcove (the game never skips the rest); then the chamber."""
    p = part(st)
    oc = p['OneCheck']
    up = [h for h in st['Crew'] if not h['Down']] or st['Crew']
    best = sorted(up, key=lambda x: skill_bonus(x, oc['Skill'])[0], reverse=True)
    h = best[0]
    st['Looked'] = h['Name']                                                         # PX-56: {looked} in the Bell cutscene
    b = skill_bonus(h, oc['Skill'])[0] + style_bonus(st)
    f1, f2 = dice.d(20), dice.d(20)
    face = max(f1, f2) if oc.get('Help') and len(best) > 1 else f1
    ok = face == 20 or (face != 1 and face + b >= oc['Dc'])
    st['Out'].append('[ROLL] %s, %s%s: d20 %d %s = %d vs DC %d. %s.' % (h['Name'], oc['Skill'], (' (%s helps: %d and %d)' % (best[1]['Name'], f1, f2)) if oc.get('Help') and len(best) > 1 else '',
                     face, dice.signed(b), face + b, oc['Dc'], 'SUCCESS' if ok else 'FAILED'))
    st['Out'].append(oc['Pass'] if ok else oc['Miss'])
    ac = p['ApproachChecks'][key]
    n_ok, bait_failed = 0, False
    for i, h in enumerate(st['Crew']):
        c = ac['Bait'] if ('Bait' in ac and i == 0) else (ac['Rest'] if 'Rest' in ac else ac)
        b = skill_bonus(h, c['Skill'])[0] + style_bonus(st)
        face = dice.d(20)
        good = face == 20 or (face != 1 and face + b >= c['Dc'])
        n_ok += good
        if 'Bait' in ac and i == 0:
            bait_failed = not good
        st['Out'].append('[ROLL] %s, %s%s: d20 %d %s = %d vs DC %d. %s.' % (h['Name'], c['Skill'], ' (the bait)' if ('Bait' in ac and i == 0) else '', face, dice.signed(b), face + b, c['Dc'], 'SUCCESS' if good else 'FAILED'))
    tier = tier_of(n_ok, len(st['Crew']))
    if 'Bait' in ac and bait_failed and tier in ('all', 'allbutone'):   # hand-play BAD: a bait nobody follows is no distraction
        tier = 'half'
    st['Tier'] = tier
    st['Out'].append('THE ROUND: %d of %d. %s' % (n_ok, len(st['Crew']), {'all': 'Everyone.', 'allbutone': 'All but one.', 'half': 'Half.', 'fewer': 'Fewer than half.'}[tier]))   # PX-56: the same band words as every round
    first = tier in ('all', 'allbutone') and key != 'stealth' or (key == 'stealth' and tier == 'all')
    st['Out'].append({'stealth': 'You reach the pedestals unseen. The moment a hand touches a relic, the glyphs wake everything anyway.',
                      'ambush': 'You strike from the bend before they turn.', 'distraction': 'The patrol goes after the bait; the rest of you are at the pedestals.'}[key]
                     if tier in ('all', 'allbutone') else ('Nobody follows the bait. ' if bait_failed else '') + ('They see you at the last moment.' if tier == 'half' else 'They see you coming a long way off.'))
    journal(st, '%s: %s' % (p['Title'].split(': ')[-1], {'all': 'it went clean.', 'allbutone': 'it worked. Mostly.', 'half': 'it worked, and it cost us.', 'fewer': 'it went wrong, and we kept going.'}[tier]))   # PX-56: small letter after the colon
    do(st, {'fight': p['FightWords']['Id'], 'first': first, 'foes_first': tier == 'fewer'})
    st['Alcove'] = bool(p.get('Alcove'))
    if st['Alcove']:
        st['Out'] += ['', p['Alcove']['Text'], p['Alcove']['Say']]
    st['Screen'] = 'outcome'


def part9(st):
    """PX-52 (P-2 table, Part 9): no roll. The loot, the coordinates, LEVEL 4, cs9; a save point."""
    p = part(st)
    for k, words in (p.get('Loot') or {}).items():
        st.setdefault('Carry', []).append(words.split('.')[0])
        st['Out'].append(words)
    if p.get('Coordinates'):
        st['Out'] += ['', p['Coordinates']]
    en = p.get('Ending')                                          # PX-71 (P-4 table, Part 18): what she said, by the channel
    if en:
        broken = any(f in st['Flags'] for f in en.get('BrokenIf', []))
        st['Out'] += ['', en['Broken'] if broken else en['Held']]
        st['Flags'].append(en['BrokenFlag'] if broken else en['HeldFlag'])
    for c, (full, notyet) in (p.get('ClockLines') or {}).items():  # PX-71: every clock's line closes the adventure
        size = data('parts')['Clocks'][c]['Size']
        st['Out'].append(full if st['Clocks'].get(c, 0) >= size else notyet)
        if st['Clocks'].get(c, 0) >= size:
            journal(st, full)
    do(st, {'flag': p.get('Flags', [])})
    level_up(st, p['LevelTo'])
    st['Out'].append('LEVEL %d. %s' % (p['LevelTo'], p['Level']))
    journal(st, p.get('EndJournal') or 'Day one, after midnight. Vault 42 is open behind us. We have the coordinates of Vault 43\'s shaft.')
    st['Out'] += [''] + p['Hook']
    st['Screen'] = 'outcome'
    if p.get('Cut') and p['Cut'] not in st['Memories'] and p['Cut'] in data('cutscenes')['Cuts']:
        return start_cut(st, p['Cut'], 'outcome')


def run_away(st):
    """Gandor P-2 table, Part 4 FEWER: RUN instead of the brawl: one Athletics or Stealth check each, DC 13; any miss costs that character 1d6."""
    fd = data('parts')['Fights'][st['FightNext']['Id']]
    mr = fd.get('MayRun') or {'Dc': 13, 'Skills': ['Athletics', 'Stealth'], 'MissCost': [1, 6, 0]}
    st['Out'].append('You run.')
    for h in st['Crew']:
        sk = best_skill(h, mr['Skills'])
        b = skill_bonus(h, sk)[0] + style_bonus(st)
        face = dice.d(20)
        ok = face == 20 or (face != 1 and face + b >= mr['Dc'])
        line = '[ROLL] %s, %s: d20 %d %s = %d vs DC %d. %s.' % (h['Name'], sk, face, dice.signed(b), face + b, mr['Dc'], 'CLEAR' if ok else 'CAUGHT A BLOW')
        if not ok:
            dmg, _ = dice.roll(mr['MissCost'])
            line += ' %d damage.' % dmg
            hurt(st, h, dmg)
        st['Out'].append(line)
    st['FightNext'], st['MayRun'] = None, False
    do(st, {'flag': ['ran-from-the-plaza']})
    journal(st, 'We ran from the plaza. Nobody won it.')


# ------------------------------------------------------------------ saves

def save(st, path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + '.tmp'                                           # GEM-532: beside the old file, then swapped in
    with open(tmp, 'w', encoding='utf-8') as h:
        json.dump(st, h, indent=1)
    os.replace(tmp, path)


def load(path):
    """The state from a file. Raises ValueError when it is not one; the caller's running game is never touched."""
    with open(path, encoding='utf-8') as h:
        st = json.load(h)
    if not isinstance(st, dict) or not isinstance(st.get('Screen'), str):
        raise ValueError('That save could not be read: it is not a Prelude.')
    for k, v in blank(st.get('Seed', 1)).items():                 # GEM-532: a part an older version did not have yet
        st.setdefault(k, v)
    return st
