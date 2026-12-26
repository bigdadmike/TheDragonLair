"""Children of the Rift, prototype P-1 (Doc, 12-08; owner 15:04 greenlight). The rules and the flow, no drawing.

The screen is a state; options(st) is what the player can do; act(st, cmd) does it and leaves what happened in st['Out'].
The house start (lesson 1): the cold open, a welcome, the difficulty, who rolls the dice, then the crew.
Every roll is shown (lesson 9). Words live in data/ (lesson 6).
"""
import copy
import json
import os

from . import VERSION, dice, flaws, gifts, grow, moves, own, paths, rules, tally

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
          'Crew': [], 'Flags': [], 'Clocks': {k: 0 for k in data('parts')['Clocks']}, 'Part': 0, 'Out': [], 'Journal': [], 'Memories': ['cs0'], 'Grow': True}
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
    return max(skills, key=lambda s: skill_bonus(h, s)[0] + 4 * (gifts.lean(h, s)[0] or paths.lean(h, s)[0]))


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


def lean(st, h, skill, adv=False, dis=False):
    """1 with advantage, -1 at disadvantage, 0 with neither or with both; and why, where it is a gift or a mark of the breach (0.9.6)."""
    dark = st['Part'] < len(data('parts')['Parts']) and part(st)['Id'] in gifts.DARK_PARTS
    n, why = gifts.lean(h, skill, dark)
    more, how = paths.lean(h, skill, dark)                         # 0.10.0
    if more:
        n, why = max(-1, min(1, n + more)), how if n >= 0 else ''
    here = part(st) if st['Part'] < len(data('parts')['Parts']) else {}
    less, how = flaws.lean(h, skill, here.get('Id') in flaws.NARROW)
    if not less and here.get('Dive') and skill.endswith(' save') and not st.get('Up'):    # played: the door left open did nothing to a check round in the net
        less, how = flaws.lean(h, 'net save')
    if less:
        n, why = max(-1, n - 1), how if n <= 0 else ''
    way = int(bool(adv or n > 0)) - int(bool(dis or n < 0))
    return way, why if way == n and not adv and not dis else ''


def twice(st, h, skill, adv=False):
    """' with advantage (another limb)', for a button."""
    way, why = lean(st, h, skill, adv)
    return '' if not way else (' with advantage' if way > 0 else ' at disadvantage') + (' (%s)' % why if why else '')


def odds(st, h, skill, dc, adv=False):
    b = skill_bonus(h, skill)[0] + style_bonus(st)
    need = dc - b
    p = max(5, min(95, (21 - need) * 5)) / 100.0
    way = lean(st, h, skill, adv)[0]
    return int(round(100 * (1 - (1 - p) ** 2 if way > 0 else p * p if way < 0 else p)))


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
    return hp.get('To') == name or name in (st.get('Progs') or {})


def part(st):
    return data('parts')['Parts'][st['Part']]


def part_text(st):
    """The part's own words, with the one of this crew who is sharpest at looking things up where one of the four was named (GEM-715)."""
    who = max(st['Crew'], key=lambda h: skill_bonus(h, 'Investigation')[0])['Name'].split()[0] if st['Crew'] else 'you'
    return [t.replace('{reader}', who) for t in part(st)['Text']]


def journal(st, line):
    st['Journal'].append(line)


def fill(st, clock, n):
    c = data('parts')['Clocks'][clock]
    if n > 0 and st['Clocks'][clock] >= c['Size'] or n < 0 and st['Clocks'][clock] <= 0:      # 0.9.4: "fills 1 (6 of 6)", when it was full already
        st['Out'].append('CLOCK: %s is %s already (%d of %d).' % (c['Name'], 'full' if n > 0 else 'empty', st['Clocks'][clock], c['Size']))
        return
    was = st['Clocks'][clock]
    st['Clocks'][clock] = max(0, min(c['Size'], was + n))
    n = st['Clocks'][clock] - was or n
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
    items = [h.get('Thing') or pockets.get(h['Name'], 'a coin') for h in crew]
    strange = max(range(len(items)), key=lambda i: (bool(crew[i].get('Thing')), len(items[i]))) if items else 0     # what a player put on the table comes first
    diver = next((h['Name'] for h in crew if h.get('NetNative')), max(crew, key=lambda h: skill_bonus(h, 'Metasphere')[0])['Name'] if crew else 'you')
    reader = max(crew, key=lambda h: skill_bonus(h, 'Investigation')[0])['Name'] if crew else 'your'      # with the four it is Marcus (GEM-715, 0.8.2)
    rep = {'{pockets}': ', '.join(items[:-1]) + (', and ' if len(items) > 1 else '') + (items[-1] if items else ''),
           '{strangest}': items[strange] if items else 'nothing', '{owner}': names[strange] if names else 'you',
           '{diver}': diver, '{reader}': reader, '{lead}': names[0] if names else 'you', '{holder}': holder(st)['Name'] if names else 'you',   # PX-64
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
    return dict(f, Text=cut_text(st, f.get('Say') or f['Text']), Title=title, N=c['Frame'] + 1, Of=len(fr), **({'Super': cut_text(st, f['Super'])} if f.get('Super') else {}))   # PX-66: a super's tokens too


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
    journal(st, cut_text(st, cs.get('Memory') or MEMORY.get(c['Id']) or fr[-1].get('Say') or fr[-1]['Text']))   # PX-21: the cut's Memory, not its stage directions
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


def by_name(st, name):
    """Whether the last of them to fall was this one."""
    return any(x['Id'] == st['Fight'].get('LastDown') and x['Name'].startswith(name) for x in st['Fight']['Foes'])


def held(fd):
    """What there is to hold in this fight, as the player reads it on the board: the stabilizer, or Greta's channel (0.9.6: the button said stabilizer to both)."""
    return fd['Integrity'].get('Name', 'THE STABILIZER').lower()


def dies(st, foe):
    """The death verb by kind (Shakespeare section 3)."""
    f = st.get('Fight') or {}
    if f.get('Foes'):
        f['LastDown'] = foe.get('Id')
        w = (part(st).get('FightWords') or {}).get('Yields', {}) if (part(st).get('FightWords') or {}).get('Id') == f.get('Id') else {}
        if w and len(standing_foes(st)) == 0 and any(foe['Name'].startswith(k) for k in w):       # 0.9.6: the last of them gives up, as the words after it say
            f['Yielded'] = True
            return next(v for k, v in w.items() if foe['Name'].startswith(k))
    k = foe.get('Kind') or ('net' if (st.get('Fight') or {}).get('Dive') else ('construct' if foe.get('Construct') else 'person'))
    return {'net': 'comes apart into packets', 'construct': 'goes dark', 'riftstalker': 'tears back out of the world',
            'warped': 'goes still, the way a light goes off'}.get(k, 'goes down and stays down')


# ------------------------------------------------------------------ the flow

def changed(st):
    """0.9.6: whoever has had something from the breach that is still theirs to choose, or None."""
    return next((h for h in st.get('Crew') or [] if gifts.wants(h)), None)


def goto(st, where):
    if changed(st):                                               # 0.9.6: what the breach gave has a choice in it, and it is theirs
        st['Screen'], st['GiftThen'] = 'gift', where
        return
    if st.get('BreachQueue'):                                     # Dexter PX-25: a mutation's cut plays at the next hinge, never mid-choice
        st['BreachNow'] = st['BreachQueue'].pop(0)
        return start_cut(st, 'breach', where)
    if where == 'part' and growing(st):
        st['Screen'] = 'grow'
        return
    if where == 'part' and pathless(st):                          # 0.10.0: somebody made before there were Paths
        st['Screen'] = 'path'
        return
    if where == 'part' and learner(st):                           # 0.9.6: a program you have not chosen yet
        st['Screen'] = 'learn'
        return
    if where == 'part':
        st['Screen'] = 'part'
        st.pop('LastRoll', None)                                  # 0.9.6 (by hand): the last Part's die lay on the new Part's table
        st['Approach'], st['Assign'], st['Rolls'], st['Help'] = None, {}, {}, None
        st['Downtime'], st['Progs'] = {}, {}
        st.pop('Again', None)
        flaws.part_begins(st)                                     # 0.10.0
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
            journal(st, 'Day one, 2 PM. We have Project Abyss. Somebody is selling Deep 43.')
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


# 0.9.4: a clock is not angry; the people who wind it are
WHOSE = {'The Splinter': 'The Resistance', 'Riftflare Crossroads': 'The Syndicate', 'Project Abyss': 'GridCorp'}


def options(st):
    o = plain_options(st) + mend_options(st)
    if st['Style'] == 'master':                                      # played: no DC in a check round, and one on every button of a fight
        o = [(dice.no_odds(dice.plain(w)), c) for w, c in o]
    return o


def plain_options(st):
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
        return [('Take the crew: %s.' % ', '.join(h['Name'] for h in data('iconics')['Crew']), 'crew:iconic'), ('Make your own.', 'crew:own')]
    if s == 'own':
        return own.options(st)
    if s == 'gift':
        return [(w, 'gift:' + k) for w, k in gifts.choices(changed(st))]
    if s == 'grow':
        return [(w, 'grow:' + k) for w, k in grow.options(growing(st), grow_sel(st))]
    if s == 'path':
        h = pathless(st)
        return [('%s. %s' % (p, ' '.join(paths.WORDS[moves.cls(h), p][:2])), 'path:' + p) for p in paths.PATHS[moves.cls(h)]]
    if s == 'learn':
        h = learner(st)
        return [(moves.PROG_WORDS[x], 'learn:' + x) for x in moves.PROGRAMS if x not in h['Own']['Programs']]
    if s == 'part':
        if part(st).get('Downtime'):
            return downtime_options(st)
        if part(st).get('NoRoll'):                                 # PX-52: Part 9, the camp: no roll
            return [(part(st).get('CampButton') or 'Make camp at the foot of the chamber.', 'camp:go')]   # PX-74: Part 18's own words
        def way(t):                                                # 0.9.4: "1  A: Quiet." had a number and a letter, and the loud way had neither A nor C
            t = t.replace('{holder}', holder(st)['Name'])
            return 'Loud. ' + t[6:] if t.startswith('LOUD: ') else t[3:] if t[1:3] == ': ' else t

        def easier(key):                                           # and what an earlier part of the day has earned here is said where you choose
            x = (part(st).get('DcIf') or {}).get(key) or {}
            if x.get('flag') in st['Flags'] and st['Style'] != 'master':
                return ' What you did earlier helps here: DC %d, not %d.' % (x['Dc'], part(st)['Dc'])
            return ''
        no_card = lambda t: t if 'gridcorp-card' in st['Flags'] else t.replace("With GridCorp's own card it is easier. Once.", "GridCorp's own card would make it easier. You have none.")
        return [(no_card(way(a['Text'])) + easier(a['Key']), 'app:' + a['Key']) for a in part(st)['Approaches']]
    if s == 'assign' and st.get('Again') == 'ask':                # 0.10.0
        return [('%s rolls it again. (Heroic Inspiration; %s %s%s)' % (h['Name'], st['Assign'][h['Name']], dice.signed(skill_bonus(h, st['Assign'][h['Name']])[0]), twice(st, h, st['Assign'][h['Name']], helped(st, h['Name'])) + ('' if st['Style'] == 'master' else ', %d%%' % odds(st, h, st['Assign'][h['Name']], dc_of(st, part(st)), helped(st, h['Name'])))), 'again:' + h['Name']) for h in again_who(st)] + [
                ('Let it lie as it fell.', 'again:no')]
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
                o.append(('%s: %s, %s %s%s%s' % (h['Name'], part(st)['CheckWhat'][sk], sk, dice.signed(b), twice(st, h, sk, adv), tail),
                          'pick:%s|%s' % (h['Name'], sk)))
                prog = (part(st).get('Programs') or {}).get(sk)            # 0.9.5: a camera that sees an empty hall
                who = not adv and prog and runner(st, prog)
                if who:
                    o.append(('%s: the same, %s %s with advantage%s: %s %s. (%s)' % (h['Name'], sk, dice.signed(b), '' if st['Style'] == 'master' else ' (%d%%)' % odds(st, h, sk, dc, True),
                              who['Name'] if who is not h else 'by', 'runs ' + prog if who is not h else 'running ' + prog, runs_left(who)), 'prog:%s|%s' % (h['Name'], sk)))
            if not st.get('Help'):                                 # Gandor P-1 table: ONE character a round may Help another
                for other in st['Crew']:
                    if other['Name'] != h['Name'] and other['Name'] not in st['Assign'] and not flaws.has(h, 'Paranoia') and not flaws.has(other, 'Paranoia'):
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
            return [('%s is angry about it. (%s fills %d)' % (WHOSE.get(name, name), name, n), 'clock:%d' % i) for i, (name, n) in enumerate(st['ClockPick'])]
        if st.get('Alcove'):                                       # PX-52 (P-2 table, Part 8): the game never skips the rest
            al = part(st).get('Alcove') or {}                    # PX-64: Shakespeare's landing words where a Part has them
            return [(al.get('Button', 'Rest here: a short rest. (The chamber beyond is the day\'s hardest room.)'), 'alcove:rest'),
                    (al.get('Skip', 'Go on without resting. (Without a rest, the next room is a good deal harder.)'), 'alcove:on')]
        if st.get('FightNext') and part(st)['Id'] == 'p7' and not ({'sq-resistance', 'seal-tried'} & set(st['Flags'])):   # PX-53: the seal before the fight
            h = seal_hand(st)
            sk = best_skill(h, data('parts')['Fights']['p7-gate']['Seal']['Skills'])
            return [('%s works the seal first (%s %s vs DC 15, %d%%: one of the three; a failure wakes them at once)' % (h['Name'], sk,
                     dice.signed(skill_bonus(h, sk)[0] + style_bonus(st)), odds(st, h, sk, 15)), 'seal:early')] + (
                    [('The same, and %s runs Lockbreak on it: with advantage, %d%%. (%s)' % (h['Name'], odds(st, h, sk, 15, True), runs_left(h)), 'seal:run')] if can_run(h, 'Lockbreak') else []) + [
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
                   ] + ([('The same, and %s runs Lockbreak on them: with advantage, %d%%. (That leaves %d of %d runs until the next rest.)' % (h['Name'], odds(st, h, 'Tech', 15, True), h['Prof'] - 1, h['Prof']),
                          'keys:run')] if 'Lockbreak' in moves.programs(h) else []) + [
                    ('Leave the keys for later and go on as you are.', 'keys:leave')]
        return [('Go on.', 'go:after')]
    if s == 'fight':
        return fight_options(st)
    if s == 'tocity':                                             # RIFT-23: a window that cannot open the city (the browser) is not left empty
        return [('Elysium Drift opens in the PC game. Play again.', 'restart')]
    if s == 'end':                                                # RIFT-23: the prelude goes on into the city with this crew
        return [('Go on to Elysium Drift: act 1, with this crew.', 'tocity')] + (
            [('What you carry forward.', 'look:carry')] if st.get('Look') == 'deeds' else [('What each of you did.', 'look:deeds')] if tally.lines(st) else []) + [('Play again.', 'restart')]
    return []


def act(st, cmd):
    """One choice, played. What it said is what the tally reads (0.9.6)."""
    play(st, cmd)
    tally.read(st)
    if st['Style'] == 'master':
        st['Out'] = [dice.no_odds(dice.plain(x)) for x in st['Out']]


def play(st, cmd):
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
    if verb == 'own' and s == 'own':
        return own.act(st, arg)
    if verb == 'crew' and arg == 'own':                          # GEM-715 (0.8.2): the pages of making your own
        return own.start(st)
    if verb == 'crew':
        st['Crew'] = [make_hero(x) for x in data('iconics')['Crew']]
        return start_cut(st, 'cs1', 'part')
    if verb == 'mend':
        if cmd in [c for _, c in mend_options(st)]:
            mend(st, arg)
        return
    if verb == 'app' and s == 'part':
        a = next(x for x in part(st)['Approaches'] if x['Key'] == arg)
        st['Approach'] = arg
        journal(st, APPROACH_J.get(arg, '{part}: ' + a['Text'].split(':')[0]).replace('{part}', part(st)['Title'].split(': ')[-1]))
        if part(st).get('ApproachChecks'):                         # PX-52: Part 8, its own shape
            return part8(st, arg)
        if a.get('Prism'):                                         # PX-61 (P-3 table, Part 11): the Prism's true path costs its holder a Strain
            who = holder(st)
            st['Flags'].append('prism-showed-the-path')
            pw = part(st).get('PrismWords') or {}
            st['Out'].append(pw.get('Used', '{holder} looks through the Prism. For a moment it has a color, and the color is a path.').replace('{holder}', who['Name']))
            if pw.get('Journal'):
                journal(st, pw['Journal'].replace('{holder}', who['Name']))
            if paths.on(who, 'Relic Hunter'):
                st['Out'].append('  %s knows how long is too long, and lowers it in time. No Strain. (Relic Hunter)' % who['Name'])
            else:
                strain_rise(st, who, 'the Prism showed the path')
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
    if verb in ('pick', 'prog') and s == 'assign':
        name, sk = arg.split('|')
        if verb == 'prog':
            prog = (part(st).get('Programs') or {}).get(sk)
            who = prog and not helped(st, name) and runner(st, prog)
            if not who:
                return
            run(who)
            st.setdefault('Progs', {})[name] = [who['Name'], prog]
            st['Out'].append('%s runs %s. %s (%s)' % (who['Name'], prog, PROG_SAY[prog], runs_left(who)))
        st['Assign'][name] = sk
        if st['OwnDice']:
            st['Screen'], st['RollFor'] = 'roll', name
            return
        roll_one(st, name, game_rolls(st, name))
        return maybe_resolve(st)
    if verb == 'help' and s == 'assign' and not st.get('Help'):
        by, to = arg.split('|')
        if flaws.has(hero(st, by), 'Paranoia') or flaws.has(hero(st, to), 'Paranoia'):
            return
        st['Help'] = {'By': by, 'To': to}
        st['Assign'][by] = 'help'
        st['Out'].append('%s helps %s.' % (by, to))
        return
    if verb == 'again' and s == 'assign' and st.get('Again'):      # 0.10.0: Heroic Inspiration
        return again(st, arg)
    if verb == 'unpick' and s == 'roll' and not st.get('Again'):                          # 0.8.5: nothing rolled yet, so the check can be chosen again
        st['Assign'].pop(st['RollFor'], None)
        back = (st.get('Progs') or {}).pop(st['RollFor'], None)
        if back:                                                  # and the program with it
            run(hero(st, back[0]), -1)
        st['Screen'] = 'assign'
        return
    if verb == 'typed' and s == 'roll':
        if arg == 'game':                                          # the game rolls this one
            arg = game_rolls(st, st['RollFor'])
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
        if arg == 'run' and 'Lockbreak' in moves.programs(h):
            run(h)
            st['Out'].append('%s runs Lockbreak. %s' % (h['Name'], PROG_SAY['Lockbreak']))
        face = roll20(st, h, 'Tech', b, 15, 'to open the data keys', arg == 'run' and 'Lockbreak' in moves.programs(h), lone=True)
        ok = face == 20 or (face != 1 and face + b >= 15)
        st['Out'].append('[ROLL] %s, Tech: d20 %d %s = %d vs DC 15. %s.' % (h['Name'], face, dice.signed(b), face + b, 'PASS' if ok else 'MISS'))
        if ok:
            do(st, {'flag': ['knows-vault42']})
            st['Out'].append('The keys open on coordinates: Deep 42.')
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
    if verb == 'seal' and arg in ('early', 'run') and st.get('FightNext'):
        st['Flags'].append('seal-tried')
        h = seal_hand(st)
        easy = arg == 'run' and can_run(h, 'Lockbreak')
        if easy:
            run(h)
            st['Out'].append('%s runs Lockbreak. %s (%s)' % (h['Name'], PROG_SAY['Lockbreak'], runs_left(h)))
        sl = data('parts')['Fights']['p7-gate']['Seal']
        sk = best_skill(h, sl['Skills'])
        b = skill_bonus(h, sk)[0] + style_bonus(st)
        face = roll20(st, h, sk, b, sl['Dc'], 'to work the seal before anything rises', easy, lone=True)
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
    if verb == 'look' and s == 'end':                            # 0.9.6: the last page has two sides
        st['Look'] = arg
        return
    if verb == 'gift' and s == 'gift':
        h = changed(st)
        said = gifts.pick(h, arg)
        if said:
            st['Out'].append(said)
            for b in st.get('BreachQueue') or []:                    # the cut shows the mark that stayed
                e = h['Mutations'][b['I']] if b['Hero'] == h['Name'] and 'I' in b else {}
                if e and arg.startswith('mark') and not e.get('Marks2'):
                    b.update(Mark=e['Mark'], MarkN=e['MarkN'], MarkId=e['MarkId'])
            goto(st, st.pop('GiftThen'))
        return
    if verb == 'grow' and s == 'grow':
        return grown(st, arg)
    if verb == 'path' and s == 'path':
        return take_path(st, arg)
    if verb == 'learn' and s == 'learn':
        return learn(st, arg)
    if verb == 'tocity' and s == 'end':                          # RIFT-23: the view hands the crew to the city (city.from_prelude)
        st['Screen'] = 'tocity'
        return
    if verb == 'restart':
        st.clear()
        st.update(new_game())


def hero(st, name):
    return next(h for h in st['Crew'] if h['Name'] == name)


def game_rolls(st, name):
    """The game's own d20 for a check of the round: two of them with advantage or at disadvantage, and the one that counts."""
    way, why = lean(st, hero(st, name), st['Assign'][name], helped(st, name))
    face = dice.d(20)
    if way:
        f2 = dice.d(20)
        st['Out'].append('  (%s%s: %d and %d)' % ('advantage' if way > 0 else 'disadvantage', ', ' + why if why else '', face, f2))
        face = max(face, f2) if way > 0 else min(face, f2)
    return face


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
                n = said['again'] = said.get('again', -1) + 1
                st['Out'].append('  %s %s.' % (name, (SAME_FIND if sk in FINDS else SAME_DO)[n % 3]))    # 0.8.4: nobody "finds" a stare
            elif '%s|%s' % (sk, key) in said:                     # 0.9.5 (by hand): two on one ladder, and "A rung comes out of the rock" twice
                n = said['worse'] = said.get('worse', -1) + 1
                st['Out'].append('  %s %s.' % (name, SAME_MISS[n % 3]))
            else:
                st['Out'].append('  ' + ('Close, and not enough. ' if key == 'Close' else '') + sl[key].replace('{name}', name))     # 0.9.1: half of these read like a success (Dexter 1839)
            said['%s|%s' % (sk, key)] = name                  # a str key: the state is saved as JSON
    if hp.get('To') == name:                                   # Shakespeare 15:46, the Help button's after-lines
        st['Out'].append('  ' + ("%s steadies %s's hand. It is enough." % (hp['By'], name) if ok else 'Two pairs of eyes, and both missed it.'))
    if face == 1:
        st['Out'].append('  A natural 1: something goes wrong even if the round works.')
        st.setdefault('Complications', []).append(name)
    if not ok and p.get('FailCost'):
        lost, faces = dice.roll(p['FailCost']['Integrity'])
        more = flaws.has(h, 'Meta-Virus Susceptibility')             # 0.10.0
        lost += more
        h['Integrity'] = max(0, h.get('Integrity', integrity_max(h)) - lost)
        st['LastRoll']['Lost'] = lost
        st.setdefault('Fed', {})[name] = lost
        st['Out'].append('  The feedback takes %d Integrity (%s%s: %s). %s has %d.' % (lost, dice.spec_words(p['FailCost']['Integrity']), ' and 1 by the open door' if more else '', faces, name, h['Integrity']))


def tier_of(n_ok, n):
    if n_ok == n:
        return 'all'
    if n_ok == n - 1:
        return 'allbutone'
    if n_ok * 2 >= n:
        return 'half'
    return 'fewer'


def again_who(st):
    """0.10.0: whoever missed and has a Heroic Inspiration, where one more would change what comes of the round. Played: all four had missed, all four had
    one, and nobody was asked, since one alone would have changed nothing. So too where they can do it between them."""
    n = len(st['Crew'])
    now = min(n, sum(st['Rolls'].values()))
    hp = st.get('Help') or {}
    tries = (flaws.A_ROUND or 99) - st.get('Tries', 0)
    who = [h for h in st['Crew'] if not st['Rolls'].get(h['Name']) and flaws.left(h) and h['Name'] != hp.get('By')] if tries > 0 else []
    adds = [2 if hp.get('To') == h['Name'] else 1 for h in who]
    one = [h for h, a in zip(who, adds) if tier_of(min(n, now + a), n) != tier_of(now, n)]
    return one or (who if tier_of(min(n, now + sum(sorted(adds, reverse=True)[:tries])), n) != tier_of(now, n) else [])


def again(st, name):
    if name == 'no':
        st['Again'] = 'no'
        return maybe_resolve(st)
    h = next((x for x in again_who(st) if x['Name'] == name), None)
    if not h:
        return
    st['Out'].append('%s takes a breath, and tries it again. (%s)' % (name, flaws.spend(h)))
    st['Rolls'].pop(name)
    st['Tries'] = st.get('Tries', 0) + 1
    if name in (st.get('Complications') or []):
        st['Complications'].remove(name)
    back = st.get('Fed', {}).pop(name, 0)                            # played: the roll that did not count had still cost six Integrity
    if back:
        h['Integrity'] += back
        st['Out'].append('  The %d Integrity comes back: that one did not happen.' % back)
    if st['OwnDice']:
        st['Screen'], st['RollFor'] = 'roll', name
        return
    roll_one(st, name, game_rolls(st, name))
    maybe_resolve(st)


def maybe_resolve(st):
    if len(st['Rolls']) < len(st['Crew']):
        return
    if st.get('Again') != 'no' and again_who(st):
        st['Again'] = 'ask'
        return
    st.pop('Again', None)
    st.pop('Fed', None)
    st.pop('Tries', None)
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
        up = field_raised(st)                                    # 0.9.5: the field goes up for it, once of the times a day
        st['Out'] += ['', tm['Text'] + (' %s raises the dampening field: it does half. (%s)' % (up['Name'], fields_left(up)) if up else '')]
        htag = ' (1.5x master)' if st['Style'] == 'master' else ''
        for h in st['Crew']:
            b = h.get('Saves', {}).get(tm['Save'], dice.mod(h['Abilities'][tm['Save']]))
            face = roll20(st, h, tm['Save'] + ' save', b, tm['Dc'], 'against the tremor', bool(up), True, lone=True)
            dmg = roll_hazard_damage(st, tm['Dmg'])
            dmg = shielded(st, h, dmg // 2 if face + b >= tm['Dc'] else dmg, up=bool(up))
            h['Hp'] = max(1, h['Hp'] - dmg)
            st['Out'].append('[ROLL] %s, %s save: d20 %d %s = %d vs DC %d. %s: %d damage%s.' % (h['Name'], tm['Save'], face, dice.signed(b), face + b, tm['Dc'], 'HALF' if face + b >= tm['Dc'] else 'FULL', dmg, htag))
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


# 0.9.1 (Dexter 1839): two or three who make it alike in one round do not all "find the same"
SAME_FIND = ('finds the same', 'comes to it from the other side, and it is the same', 'nods: the same again')
SAME_DO = ('does the same, and it works again', 'is right behind, and it holds', 'makes it look like a habit by now')
SAME_MISS = ('fares no better', 'gets no further than that either', 'has the same trouble in the same place')
FINDS = ('Perception', 'Investigation', 'Insight', 'Tech', 'Metasphere', 'Vaultlore', 'Breachlore', 'History', 'Nature', 'Religion', 'Survival', 'Medicine')


def after_part(st):
    p = part(st)
    fs = p.get('Foreshadow', [])
    hurt, after = st.pop('Thrown', []), list(p.get('AfterLines', []))
    if hurt and p.get('AfterThrown'):                             # 0.8.4: not everybody's body is whole (seen by hand)
        a, b = p['AfterThrown']
        after = [x.replace(a, b.replace('{names}', ' and '.join([', '.join(hurt[:-1])] * (len(hurt) > 1) + hurt[-1:]))) for x in after]
    st['Out'] += [''] + after + ([fs] if isinstance(fs, str) else fs)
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
        got = level_up(st, p['LevelTo'])
        st['Out'] += ['LEVEL %d. %s' % (p['LevelTo'], p.get('Level', ''))] + got
    if p.get('EndJournal'):
        journal(st, p['EndJournal'])
    if p.get('CutAfter') and p['CutAfter'] not in st['Memories'] and p['CutAfter'] in data('cutscenes')['Cuts']:   # PX-64: CS12, the hook
        return start_cut(st, p['CutAfter'], 'next')
    if p['Id'] == 'p1':
        return goto(st, 'after-p1')
    goto(st, 'next')


def gains(a, b):
    """0.9.4: what a level brought one of them, in a line: the city says it, and the Prelude said only "The crew reaches level 4"."""
    o = ['%d hit points, from %d' % (b['MaxHp'], a['MaxHp'])]
    o += ['%s %d' % (own.AB_NAME[k], b['Abilities'][k]) for k in own.AB if b['Abilities'][k] > a['Abilities'][k]]
    for k, w in (('Attack', None), ('Extra', None), ('Edge', None), ('Drone', 'the drone')):
        x, y = a.get(k), b.get(k)
        if x and y and (x.get('Dmg') != y.get('Dmg') or x.get('Bonus') != y.get('Bonus')):
            o.append('%s %s%s' % ((w or (y['Name'] if y['Name'][1:] != y['Name'][1:].lower() else y['Name'].lower())) if k != 'Extra' else y['Name'], '%s, ' % dice.signed(y['Bonus']) if y.get('Bonus') is not None else '', dice.spec_words(y['Dmg'])))
    if TWO_BLOWS and b.get('Blows', 1) > a.get('Blows', 1):
        o.append('two blows a turn')
    if b.get('Charges', 0) > a.get('Charges', 0):
        o.append('%d %s a day' % (b['Charges'], 'rites' if b.get('ChargeWord') == 'rite' else 'charges'))
    if b.get('Medkit') and b['Medkit']['Dice'] > (a.get('Medkit') or b['Medkit'])['Dice']:
        o.append('%d medkit dice a day' % b['Medkit']['Dice'])
    if moves.dodges(b) and not moves.dodges(a):
        o.append('Uncanny Dodge: the first blow that lands on them in a round does half')
    new = [x for x in moves.programs(b) if x not in moves.programs(a)]
    if new:
        o.append('one more program, and it is theirs to choose' if b.get('Own') and learns(b) else '%s: %s' % ('one more program' if len(new) == 1 else 'more programs', ', '.join(new)))
    o += paths.brought(a, b)                                          # 0.10.0
    if b['Bp'] > a['Bp']:
        o.append('%d Breach Points' % b['Bp'])
    if b['Prof'] > a['Prof']:
        o.append('every skill they know is 1 better')
    return '%s: %s.' % (b['Name'], '; '.join(o))


learns = moves.learns


LIVED = ('Hp', 'BpLeft', 'ChargesLeft', 'MedkitLeft', 'RunsLeft', 'FieldsLeft', 'PurgesLeft', 'Bled', 'Overdrawn', 'HitDice', 'Strain', 'Down', 'once', 'owed', 'Insp', 'Shaky', 'Drawn')


def growing(st):
    """0.10.0: whoever has reached level 4 or 8 and has not said what came of it."""
    return next((h for h in st.get('Crew') or [] if grow.owes(h)), None)


def grow_sel(st):
    h = growing(st)
    if not (st.get('Growing') or {}).get('Who') == h['Name']:
        st['Growing'] = {'Who': h['Name'], 'Sel': grow.start(h)}
    return st['Growing']['Sel']


def grown(st, key):
    h, sel = growing(st), grow_sel(st)
    if key not in [k for _, k in grow.options(h, sel)]:
        return
    if key != 'take':
        st['Growing']['Sel'] = grow.press(h, sel, key)
        return
    said = grow.keep(h, sel)
    st.pop('Growing', None)
    st['Out'].append(said)
    journal(st, said)
    goto(st, 'part')


def anew(h, was):
    """The same hero, the same level, from a recipe that has changed. What was spent stays spent, and what is new of a pool is full."""
    lv = h.get('Level', 3)
    h['Level'] = lv - 1
    level_them({'Crew': [h]}, lv)
    for k in LIVED:
        if k in was:
            h[k] = was[k]
        elif k != 'owed':
            h.pop(k, None)
    h['Hp'] = max(1 if was['Hp'] > 0 else 0, was['Hp'] + h['MaxHp'] - was['MaxHp'])
    h['BpLeft'] = max(0, was['BpLeft'] + h['Bp'] - was['Bp'])


def pathless(st):
    return next((h for h in st.get('Crew') or [] if paths.asks(h)), None)


def take_path(st, p):
    h = pathless(st)
    if h and p in paths.PATHS[moves.cls(h)]:
        h['Own']['Path'] = p
        level = h.get('Level', 3)
        n = own.hero(h['Own'], level)                              # a Saboteur's row is another one
        if n.get('Extra'):
            h['Extra'] = n['Extra']
        st['Out'].append('%s: %s.' % (h['Name'], p))
        journal(st, '%s: %s. %s' % (h['Name'], p, paths.WORDS[moves.cls(h), p][0]))
    goto(st, 'part')


def learner(st):
    return next((h for h in st.get('Crew') or [] if learns(h)), None)


def learn(st, prog):
    h = learner(st)
    if h and prog in moves.PROGRAMS and prog not in h['Own']['Programs']:
        h['Own']['Programs'] = list(h['Own']['Programs']) + [prog]
        st['Out'].append('%s learns %s. %s' % (h['Name'], prog, moves.PROG_WORDS[prog].split(': ', 1)[1].capitalize()))
        journal(st, '%s learned %s.' % (h['Name'], prog))
    goto(st, 'part')


def level_up(st, to):
    """Everybody to this level. Returns what it brought, a line for each."""
    was = copy.deepcopy(st['Crew'])
    level_them(st, to)
    return [gains(grow.bare(a), grow.bare(b)) for a, b in zip(was, st['Crew'])] if any(a['MaxHp'] != b['MaxHp'] for a, b in zip(was, st['Crew'])) else []


def level_them(st, to):
    """GM_Ruling_GEM-49 s1.2.4: re-sheet Iconic Crew from iconics_levels.json at Levels 4, 5, and 6 during Prelude."""
    for h in st['Crew']:
        avg, sides, lvl = hit_die(h)
        cur_lvl = h.get('Level', lvl)
        if cur_lvl >= to:
            continue
        if h.get('Own') or h['Name'].split()[0].lower() in rules.ICONICS:      # 0.10.0: a choice that is theirs
            owed = list(h.get('owed') or []) + [x for x in grow.AT if cur_lvl < x <= to]
            if owed:
                h['owed'] = owed
        for k in ('RunsLeft', 'FieldsLeft', 'PurgesLeft', 'MedkitLeft', 'Bled'):       # 0.9.6: a level gave everything back but these
            h.pop(k, None)
        key = h['Name'].split()[0].lower()
        if h.get('Own'):                                         # somebody the player made: their own row, and what they have lived
            n = make_hero(own.hero(h['Own'], to))
            h.update({k: v for k, v in n.items() if k not in ('Strain', 'Down')})
            h['HitDice'] = to
            h.pop('ChargesLeft', None)
            h.pop('MedkitLeft', None)
        elif key in rules.ICONICS:
            s = rules.sheet(key, to, h.get('grow'))
            pb = rules.prof(to)
            h['Level'] = to
            h['MaxHp'] = s['hp_max']
            h['Hp'] = h['MaxHp']
            h['HitDice'] = to
            h['Ac'] = s['ac']
            h['Prof'] = pb
            h['Bp'] = rules.bp_pool(to, s['affinity']) + s.get('bp_extra', 0)
            h['Affinity'] = s['affinity']
            h['BpLeft'] = h['Bp']
            h['Abilities'] = {ab: s[ab.lower()] for ab in ('STR', 'DEX', 'CON', 'INT', 'WIS', 'CHA')}
            h['Init'] = dice.mod(h['Abilities']['DEX'])
            for ab in list(h.get('Saves', {}).keys()):
                h['Saves'][ab] = pb + dice.mod(h['Abilities'][ab])
            h['Skills'] = {("Thieves' tools" if k == "thieves' tools" else k): v for k, v in s['skills'].items()}
            sa = s['attack']
            h['Blows'] = sa.get('attacks', 1)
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
            continue
        if h.get('Mutations'):
            gifts.again(h, h['Mutations'])                       # 0.9.6: the sheet was made anew, and the breach did not take anything back


# ------------------------------------------------------------------ the fight (abstract board: the node, the echoes, the crew)

INTEGRITY_RULE = 'pool'         # Gandor 12-08 15:41: Integrity is its own pool, full at every dive: hit point maximum (Net-Native + proficiency).


def integrity_max(h):
    return rules.integrity_max(h['MaxHp'], h.get('Prof', 2), bool(h.get('NetNative'))) + (max(0, dice.mod(h['Abilities']['WIS'])) if paths.oracle(h, 'Riftwalker') else 0)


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
        for k in ('Bonus', 'Unseen', 'Away', 'Dodged', 'DroneKit', 'Arm', 'Close'):
            h.pop(k, None)
        if not dive and part(st)['Id'] in flaws.NARROW and flaws.has(h, 'Claustrophobia'):      # 0.10.0
            h['Close'] = True
        h.pop('Static', None)                                    # 0.8.4: what an Echo did in the net does not follow them to the pier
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
        st['Out'].append('They were ready for you. They move first.')
        foes_act(st)
        return skip_down(st)
    if st['Fight']['First']:                                     # Gandor 15:41: ALL on the round = the crew first AND a surprise round
        st['Fight']['Surprise'] = True
        st['Out'].append('You are on them before they know it: a surprise round. They do not act this round.')
    else:                                                        # SRD initiative, measured as each side d20+2 (sim_phx_p1_part3 'init')
        quick = 2 if any(grow.has(h, 'Combat Reflexes') and not h['Down'] for h in st['Crew']) else 0      # 0.10.0
        whose = []                                               # the crew's d20 and theirs, by turns
        crew_first, rolls = rules.side_initiative(lambda: whose.append(1) or (dice.mine('The crew', 'initiative', 2 + quick, why='who moves first') if len(whose) % 2 else dice.d(20)), 2 + quick)
        for c, fo in rolls:
            st['Out'].append('[ROLL] Initiative: the crew d20+%d = %d, %s d20+2 = %d.%s' % (2 + quick, c, 'the ' + plural(foes[0]['Name'].rsplit(' ', 1)[0]), fo, '' if c != fo else ' A tie: again.'))
        st['Out'].append('The crew moves first.' if crew_first else 'They move first.')
        if not crew_first:
            foes_act(st)
    skip_down(st)


def plural(word):
    """echo -> echoes, tower guard -> tower guards (the initiative line)."""
    word = ' '.join(w if w in ('GridCorp', 'Syndicate', 'Abyss', 'Riftveil', 'Spire', 'Breach') else w.lower() for w in word.split())      # 0.9.4: "the gridcorp securitys"
    if word.endswith('security'):
        return word
    return word + ('es' if word.endswith(('o', 's', 'x', 'ch', 'sh')) else 's')


def by_difficulty(st, f):
    """Gandor 15:55 (Chapter 10, as measured): story = one rank lower; master = +1 to hit and +10% hit points. A foe with a
    'Rank' takes its numbers from rules.foe(); one without keeps what the data says."""
    if 'Rank' not in f or st['Style'] == 'thick':
        return f
    r = rules.foe(f['Rank'], f['Name'], st['Style'])
    return dict(f, Hp=r['hp'], Ac=r['ac'], Atk=r['atk'], Dmg=[0, 1, r['dmg']], Save=r['sv'])


def standing_foes(st):
    return [f for f in st['Fight']['Foes'] if f['Hp'] > 0 and not f.get('Turned')]


def life(h, dive):
    return h['Integrity'] if dive else h['Hp']


def current(st):
    f = st['Fight']
    return hero(st, f['Order'][f['Turn']])


def more_on(h, foe):
    """0.9.5 (by hand): what rides on the blow that lands, while it is still to be had: nothing on the button said that Exploit was not used yet."""
    x = h.get('Extra')
    if not x or x.get('Vs') and not (foe.get(x['Vs']) or foe.get('Powered')) or not x.get('Vs') and h.get('ExploitUsed'):
        return ''
    return '; +%s %s' % (dice.spec_words(x['Dmg']), x['Name'] if not x.get('Vs') else 'on what is built')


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
                  pct, why, dice.spec_words(h['Attack']['Dmg']) + (', twice' if TWO_BLOWS and h.get('Blows', 1) > 1 else '') + more_on(h, foe)), 'atk:%d' % foe['Id']))
    if h.get('Edge') and h['BpLeft'] > 0:
        for foe in standing_foes(st):
            pct, why = attack_odds(h, foe)
            o.append(('%s: %s with %s at %s (%d%%%s; 1 Breach Point of %d if it hits; +%s)' % (h['Name'], h['Attack']['Name'], h['Edge']['Name'], foe['Name'], pct, why,
                      h['BpLeft'], dice.spec_words(h['Edge']['Dmg'])), 'edge:%d' % foe['Id']))
    if h.get('Charges') and h.get('ChargesLeft', h['Charges']) > 0 and len(standing_foes(st)) >= 1:
        n = min(2, len(standing_foes(st)))                    # Dexter PX-26: it says how many it will catch
        o.append(('%s: %s (%s, DC %d Dexterity, %s%s; %d left today)' % (h['Name'], {'rite': 'read a rite'}.get(h.get('ChargeWord'), 'throw a charge'), 'two of them' if n == 2 else 'the one left',
                  h.get('ChargeDc', 13), dice.spec_words(h.get('ChargeDice', [2, 6, 0])),
                  '; 1 Breach Point of %d: +%d' % (h['BpLeft'], h['Channel']) if h.get('Channel') and h['BpLeft'] > 0 else '', h.get('ChargesLeft', h['Charges'])), 'charge'))
        if h.get('Channel') and h['BpLeft'] <= 0 and paths.on(h, 'Corruption Embodied') and h.get('Overdrawn', 0) < h['Prof']:      # 0.10.0: with a point they do not have
            o.append(('%s: the same, and a Breach Point that is not there: +%d (a d20: on 11 or more it costs nothing, else 1 Strain; %s has %d)' % (h['Name'], h['Channel'], h['Name'].split()[0], h['Strain']), 'chargeover'))
        if paths.on(h, 'Glyph Weaver') and f['Round'] == 1 and not h.get('Bonus'):
            o.append(('%s: say the word, and the rite you wrote on the way in goes off (%s, DC %d Dexterity, %s; then your turn; %d left today)' % (h['Name'], 'two of them' if n == 2 else 'the one left',
                      h.get('ChargeDc', 13), dice.spec_words(h.get('ChargeDice', [2, 6, 0])), h.get('ChargesLeft', h['Charges'])), 'glyph'))
    if grenades(st):
        o.append(('%s: throw a breach grenade (%s, DC 13 Dexterity, 2d6; %s)' % (h['Name'], 'two of them' if len(standing_foes(st)) > 1 else 'the one left',
                  'the last grenade' if grenades(st) == 1 else '%d grenades left' % grenades(st)), 'grenade'))
    if fd.get('Objective'):                                         # PX-43 (Gandor P-2 table, Part 6): the glitching stabilizer
        ob = fd['Objective']
        if h.get('AtObj'):
            o.append(('%s: work %s (%s %s vs DC %d, %d%%; the Hollowbacks lose Phase step for a round)' % (h['Name'], ob['Name'], ob['Skill'],
                      dice.signed(skill_bonus(h, ob['Skill'])[0] + style_bonus(st)), ob['Dc'], odds(st, h, ob['Skill'], ob['Dc'])), 'obj'))
        else:
            o.append(('%s: get to %s (the turn)' % (h['Name'], ob['Name']), 'toobj'))
    if fd.get('Integrity'):
        hd = fd['Integrity']['Hold']
        if f['Integrity'] < 100:                                    # Dexter 18:39: it was offered with nothing to hold
            o.append(('%s: hold %s (%s %s vs DC %d, %d%%; integrity %d, +%d)' % (h['Name'], held(fd), hd['Skill'], dice.signed(skill_bonus(h, hd['Skill'])[0] + style_bonus(st)),
                  hd['Dc'], odds(st, h, hd['Skill'], hd['Dc']), f['Integrity'], hd['Up']), 'hold'))
    if fd.get('Seal') and not f.get('SealOpen'):                    # PX-52 (P-2 table, Part 7): three successes open the gate
        sl = fd['Seal']
        sk = best_skill(h, sl['Skills'])
        o.append(('%s: work the seal (%s %s vs DC %d, %d%%; %d of %d%s)' % (h['Name'], sk,
                  dice.signed(skill_bonus(h, sk)[0] + style_bonus(st)), sl['Dc'], odds(st, h, sk, sl['Dc']), f['SealN'], sl['Need'],
                  '; it opens: the constructs lose their next turn' if any(x.get('Construct') for x in standing_foes(st)) else ''), 'seal'))
        if can_run(h, 'Lockbreak'):
            o.append(('%s: the same, and Lockbreak on it (with advantage, %d%%; %s)' % (h['Name'], odds(st, h, sk, sl['Dc'], True), runs_left(h)), 'sealrun'))
    if fd.get('Node'):
        if h['AtNode']:
            sk = best_skill(h, fd['Node']['Skills'])
            o.append(('%s: work the node (%s %s vs DC %d, %d%%; %d of %d pulled)' % (h['Name'], sk, dice.signed(skill_bonus(h, sk)[0] + style_bonus(st)),
                      fd['Node']['Dc'], odds(st, h, sk, fd['Node']['Dc']), f['Pulls'], fd['Node']['Need']), 'node'))
        else:
            o.append(('%s: get to the node (the turn)' % h['Name'], 'tonode'))
    if flaws.left(h) and not h.get('Arm'):                          # 0.10.0
        o.append(('%s: hold a Heroic Inspiration ready (no time: the next d20 %s fails is rolled again)' % (h['Name'], h['Name'].split()[0]), 'insp'))
    return o + move_options(st, h, fd)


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
    built = bool(h['Attack'].get('AdvVs') == 'construct' and foe.get('Construct'))
    adv = built or bool(h.get('Unseen')) or bool(foe.get('Lit'))
    dis = bool(h.get('Static') or h.get('Close'))
    if adv and dis:
        return int(round(100 * p)), ', %s and advantage cancel' % ('Static' if h.get('Static') else 'the walls')
    if adv:
        return int(round(100 * (1 - (1 - p) ** 2))), ', advantage: %s' % ('a construct' if built else 'unseen' if h.get('Unseen') else 'it burns')
    if dis:
        return int(round(100 * p * p)), ', disadvantage: %s' % ('Static' if h.get('Static') else 'the walls')
    return int(round(100 * p)), ''

def vs(st, dc):
    """What a die the player rolls is up against: master hides it, as on every check."""
    return '' if st['Style'] == 'master' else 'DC %d' % dc


def cap(name):
    return name[:1].upper() + name[1:]


def natural(face):
    """PX-37: an attack's roll line says a natural 20 or 1, as a check's does (lesson 9: show every roll)."""
    return ' (natural 20)' if face == 20 else (' (natural 1)' if face == 1 else '')


def hit(st, who, target, bonus, spec, what, adv=False, dis=False):
    if adv and dis:
        adv = dis = False                                       # SRD: advantage and disadvantage cancel
    die = lambda k: dice.mine(who, what, bonus, 'AC %d' % target['Ac'], 'at %s' % target['Name'], k, 2 if adv or dis else 1, 'better' if adv else 'worse')
    face = die(1)
    if adv:
        f2 = die(2)
        st['Out'].append('  (advantage: %d and %d)' % (face, f2))
        face = max(face, f2)
    if dis:                                                    # Gandor PX-05: an Echo's Static
        f2 = die(2)
        st['Out'].append('  (disadvantage%s: %d and %d)' % (', the walls' if any(x['Name'] == who and x.get('Close') for x in st.get('Crew') or ()) else ', static', face, f2))
        face = min(face, f2)
    tot = face + bonus
    ok = face == 20 or (face != 1 and tot >= target['Ac'])
    st['Out'].append('[ROLL] %s, %s at %s: d20 %d%s %s = %d vs AC %d. %s.' % (who, what, target['Name'], face, natural(face), dice.signed(bonus), tot, target['Ac'], 'HIT' if ok else 'MISS'))
    me = None if ok else next((x for x in st.get('Crew') or () if x['Name'] == who and x.get('Arm')), None)
    if me:                                                         # 0.10.0: Heroic Inspiration
        me.pop('Arm')
        st['Out'].append('  %s will not have it. Again. (%s)' % (who, flaws.spend(me)))
        return hit(st, who, target, bonus, spec, what, adv, dis)
    st['Crit'] = ok and face == 20
    if ok:
        if face == 20:                                         # Gandor 16:47 BAD 2 (ruled): a natural 20 doubles the damage dice (the sims)
            st['Out'].append('  A natural 20: the damage dice are doubled.')
            spec = [spec[0] * 2, spec[1], spec[2]]
        dmg, faces = dice.my_roll(spec, who, 'damage', what)
        return dmg, faces
    return 0, []


def kit_dice(h, spec, why):
    """A Breach Medic's dice. 0.10.0: a Field Surgeon rolls the ones again, once; whoever rolls their own dice does that at the table, and types what it came to."""
    again = paths.on(h, 'Field Surgeon')
    if not again or dice.hand is not None:
        return dice.my_roll(spec, h['Name'], 'the medkit', why + (' (roll each 1 again, once)' if again else ''))
    first = [dice.d(spec[1]) for _ in range(spec[0])]
    last = [x if x > 1 else dice.d(spec[1]) for x in first]
    ones = first.count(1)
    return sum(last) + spec[2], ' + '.join(str(x) for x in last) + (' + %d' % spec[2] if spec[2] else '') + ('; %s again' % {1: 'a 1 rolled', 2: 'two 1s rolled'}.get(ones, '%d 1s rolled' % ones) if ones else '')


def medkit(st, h):
    """A Breach Medic's bonus action (0.8.2): whoever is worst hurt, once they are under half, gets dice back. There are no bodies in the net."""
    m, f = h['Medkit'], st['Fight']
    left = h.get('MedkitLeft', m['Dice'])
    low = min(st['Crew'], key=lambda x: x['Hp'] / float(x['MaxHp']))
    if f['Dive'] or f['Over'] or not standing_foes(st) or left <= 0 or low['Hp'] >= low['MaxHp'] / 2.0:      # 0.9.4: with nobody left to fight it can wait: the player sees to it
        return
    n = min(left, m['Most'])
    got, faces = kit_dice(h, [n, m['Sides'], m['Plus']], 'hit points back for %s' % ('themselves' if low is h else low['Name']))
    was = low['Hp']
    low['Hp'] = min(low['MaxHp'], max(0, was) + got)
    h['MedkitLeft'] = left - n
    st['Out'].append("%s's medkit, %s: %d back (%s: %s). %d %s left today." % (h['Name'], 'on themselves' if low is h else low['Name'], low['Hp'] - was, dice.spec_words([n, m['Sides'], m['Plus']]), faces,
                     h['MedkitLeft'], 'die' if h['MedkitLeft'] == 1 else 'dice'))
    if low['Down']:
        low['Down'] = False
        st['Out'].append('  %s is up again.' % low['Name'])


PATCH = [2, 4, 2]                                                    # 0.9.4: a med-patch closes what the SRD's potion of healing does


def patches(st):
    return st.get('Patches', 2 if 'cache-found' in st['Flags'] else 0)


def purged(h, bad):
    """How much a Purge takes. 0.10.0: a Purifier's takes 2."""
    return min(bad['Strain'], 2 if paths.on(h, 'Purifier') else 1)


def mend_options(st):
    """0.9.4: before the next thing, somebody who is hurt can be seen to: a Breach Medic's dice (the book: a touch, not only in a fight), and the two
    med-patches from behind the false wall, which nobody could put on."""
    hurt = [h for h in st['Crew'] if h['MaxHp'] - h['Hp'] >= 4]        # a scratch is not offered
    if not (st['Screen'] == 'part' and not part(st).get('NoRoll') and not (part(st).get('Downtime') and st.get('Rested')) or st['Screen'] == 'outcome' and st.get('FightNext') and not st.get('Pending') and not st.get('Alcove')):
        return []
    o = []
    bad = max(st['Crew'], key=lambda h: h['Strain'], default=None)
    for h in st['Crew']:                                                # 0.9.5: Purge
        if moves.purges(h) and bad['Strain'] > 0 and h.get('PurgesLeft', moves.prof(h)) > 0:
            o.append(('%s purges %s: %d Strain off. (%s has %d; %d of %d left today)' % (h['Name'], 'themselves' if bad is h else bad['Name'], purged(h, bad), bad['Name'], bad['Strain'], h.get('PurgesLeft', moves.prof(h)), moves.prof(h)), 'mend:purge|' + h['Name']))
    built = to_patch(st)
    for h in st['Crew']:
        if built and can_run(h, 'Patch'):
            o.append(('%s runs Patch on %s: %s back. (%d of %d; %s)' % (h['Name'], 'themselves' if built is h else built['Name'], dice.spec_words([2, 8, moves.intelligence(h)]), max(0, built['Hp']), built['MaxHp'], runs_left(h)), 'mend:prog|' + h['Name']))
    if not hurt:
        return o
    low = min(hurt, key=lambda h: h['Hp'] / float(h['MaxHp']))
    has = '%s has %d of %d' % (low['Name'], max(0, low['Hp']), low['MaxHp'])
    for h in st['Crew']:
        m = h.get('Medkit')
        left = h.get('MedkitLeft', m['Dice']) if m else 0
        if left > 0:
            o.append(('%s sees to %s: %s back. (%s; %d %s left today)' % (h['Name'], 'themselves' if low is h else low['Name'], dice.spec_words([min(left, m['Most']), m['Sides'], m['Plus']]), has,
                                                                          left, 'die' if left == 1 else 'dice'), 'mend:kit|' + h['Name']))
    if patches(st):
        o.append(('Put a med-patch on %s: %s back. (%s; %s)' % (low['Name'], dice.spec_words(PATCH), has, 'two of them' if patches(st) == 2 else 'the last one'), 'mend:patch'))
    return o


def mend(st, arg):
    if arg.startswith('purge|'):
        h, bad = hero(st, arg.split('|')[1]), max(st['Crew'], key=lambda x: x['Strain'])
        h['PurgesLeft'] = h.get('PurgesLeft', moves.prof(h)) - 1
        n = purged(h, bad)
        bad['Strain'] -= n
        st['Out'].append('%s lays a hand on %s, and draws it out like a splinter: %d Strain off. %s has %d. (%d of %d left today)' % (h['Name'], 'the place where it sits' if bad is h else bad['Name'], n, bad['Name'], bad['Strain'], h['PurgesLeft'], moves.prof(h)))
        return
    if arg.startswith('prog|'):
        return patch(st, hero(st, arg.split('|')[1]), to_patch(st))
    low = min((h for h in st['Crew'] if h['MaxHp'] - h['Hp'] >= 4), key=lambda h: h['Hp'] / float(h['MaxHp']))
    was = low['Hp']
    if arg == 'patch':
        got, faces = dice.my_roll(PATCH, low['Name'], 'the med-patch', 'hit points back')
        st['Patches'] = patches(st) - 1
        say, spec, tail = 'The med-patch goes on %s' % low['Name'], PATCH, 'One is left.' if st['Patches'] else 'That was the last one.'
    else:
        h = next(x for x in st['Crew'] if x['Name'] == arg.split('|')[1])
        m = h['Medkit']
        left = h.get('MedkitLeft', m['Dice'])
        spec = [min(left, m['Most']), m['Sides'], m['Plus']]
        got, faces = kit_dice(h, spec, 'hit points back for %s' % ('themselves' if low is h else low['Name']))
        left -= spec[0]
        h['MedkitLeft'] = left
        say, tail = '%s sees to %s' % (h['Name'], 'themselves' if low is h else low['Name']), '%d %s left today.' % (left, 'die' if left == 1 else 'dice')
    low['Hp'] = min(low['MaxHp'], max(0, was) + got)
    st['Out'].append('%s: %d back (%s: %s). %s has %d of %d. %s' % (say, low['Hp'] - max(0, was), dice.spec_words(spec), faces, low['Name'], low['Hp'], low['MaxHp'], tail))


def runs(h):
    return h.get('RunsLeft', moves.prof(h))


def run(h, n=1):
    h['RunsLeft'] = min(moves.prof(h), runs(h) - n)


def can_run(h, prog):
    return prog in moves.programs(h) and runs(h) > 0


def runner(st, prog):
    """Whoever in the crew can run it now, or None."""
    return next((h for h in st['Crew'] if can_run(h, prog)), None)


def runs_left(h):
    return '%d of %d runs left until a rest' % (runs(h), moves.prof(h))


PROG_SAY = {'Ghost Loop': 'The cameras and the sensors see an empty place, and go on seeing it.',
            'Lockbreak': 'The lock gives up everything it knows about being a lock.',
            'Data Scrape': 'One true thing comes up out of the machine, and it is the one to start with.',
            'Puppet': 'Something with a motor in it turns its head, and it is theirs now.'}


def roll20(st, h, what, b, dc, why, adv=False, sore=False, lone=False):
    """A hero's d20, with advantage or without: the face that counts. lone: one die outside a fight and a round, so a Heroic Inspiration sees to it by itself."""
    sore = sore and flaws.lean(h, 'breach save')[1]                # 0.10.0: a save against the breach
    way, because = lean(st, h, what, adv, bool(sore))
    because = because or (sore if way < 0 else '')
    keep = 'worse' if way < 0 else 'better'
    face = dice.mine(h['Name'], what, b, vs(st, dc), why, 1, 2 if way else 1, keep)
    if way:
        f2 = dice.mine(h['Name'], what, b, vs(st, dc), why, 2, 2, keep)
        st['Out'].append('  (%s%s: %d and %d)' % ('advantage' if way > 0 else 'disadvantage', ', ' + because if because else '', face, f2))
        face = max(face, f2) if way > 0 else min(face, f2)
    if (h.get('Arm') or lone and flaws.left(h)) and face + b < dc:
        h.pop('Arm', None)
        st['Out'].append('  %s: d20 %d %s = %d, and that will not do. Again. (%s)' % (h['Name'], face, dice.signed(b), face + b, flaws.spend(h)))
        return roll20(st, h, what, b, dc, why, adv, sore)
    return face


# ------------------------------------------------------------------ 0.9.5: the class moves (moves.py has who and how often)
HIDE_DC = 12
SHADOW_AGAIN = True        # Gandor 12-23 03:08: whenever they hit unseen, as the book has it; it was once a fight


def fields(h):
    return h.get('FieldsLeft', moves.prof(h)) if moves.fields(h) else 0


def fields_left(h):
    return '%d of %d left today' % (fields(h), moves.prof(h))


def field_raised(st):
    """Outside a fight there is time to see it coming: a Null-Tech puts the field up. Who, or None. Never the last of the day (by hand: a tremor
    of 1d6 on the shaft took it, and the room below is where it is wanted): that one is the player's."""
    h = next((x for x in st['Crew'] if fields(x) > 1 and x['Hp'] > 0), None)
    if h:
        h['FieldsLeft'] = fields(h) - 1
    return h


def field_up(st):
    """In a fight: whose field stands round the crew, or None. It goes down with whoever keeps it."""
    who = (st.get('Fight') or {}).get('Field')
    return next((h for h in st['Crew'] if h['Name'] == who and not h['Down']), None)


def breach_here(st, fd):
    """Whether anything in this fight burns with breachfire."""
    return 'Breach' in (fd.get('Hazard') or {}).get('Name', '') or any(x.get('Surge') for x in standing_foes(st))


def field_word(st, what='Breach'):
    """0.9.4: a Null-Tech halves every surge for everybody, and nothing on the screen ever said so."""
    h = field_up(st) if 'Breach' in what else None
    return " %s's field takes half of it, and steadies everybody in it." % h['Name'] if h else ''


def shielded(st, h, dmg, what='Breach', up=False):
    """What breachfire does to somebody breach-forged, or in a dampening field."""
    return dmg // 2 if 'Breach' in what and (h.get('Forged') or up or gifts.resists(h) or grow.has(h, 'Breachfire Affinity') or field_up(st)) else dmg


def worst_foe(st):
    """The one who hits hardest, of those still standing."""
    up = [x for x in standing_foes(st) if not x.get('Scrambled')]
    return max(up, key=lambda x: (x['Dmg'][0] * (x['Dmg'][1] + 1) / 2.0 + x['Dmg'][2], x['Atk'], -x['Id'])) if up else None


def to_patch(st):
    """Who a Patch would do most for: somebody built, and hurt. Not in the net, where there is no body to mend."""
    low = [x for x in st['Crew'] if moves.synthetic(x) and x['MaxHp'] - x['Hp'] >= 4]
    return min(low, key=lambda x: x['Hp'] / float(x['MaxHp'])) if low and not (st.get('Fight') or {}).get('Dive') else None


def to_dress(st):
    """0.9.6 (Gandor 12-23 03:08: anybody may put a med-patch on anybody, the medic too): whoever is worst hurt in a fight, once they are under half; the down first."""
    if not patches(st) or st['Fight']['Dive']:
        return None
    low = min(st['Crew'], key=lambda x: x['Hp'] / float(x['MaxHp']))
    return low if low['Hp'] * 2 < low['MaxHp'] else None


def move_options(st, h, fd):
    """What this hero's class can do besides a blow. Ghost Step and the field are a bonus action: the turn goes on."""
    f, o, me = st['Fight'], [], h['Name']
    if moves.steps(h) and not h.get('Bonus') and not (gifts.marked(h, 'Bioluminescence') and gifts.hurt(h)):      # 0.9.6: nobody steps out of sight with their veins alight
        o.append(('%s: Ghost Step, out of sight (Stealth %s vs DC %d, %d%%; then your turn: the next blow has advantage, or do something else and nobody picks you this round)' % (
                  me, dice.signed(skill_bonus(h, 'Stealth')[0] + style_bonus(st)), HIDE_DC, odds(st, h, 'Stealth', HIDE_DC)), 'ghost:hide'))
        near = [x for x in standing_foes(st) if not moves.gun(x['Name']) or paths.on(h, 'Breachwalker')]      # 0.10.0: ten feet further, and that is out of anybody's reach
        if near:
            o.append(('%s: Ghost Step, out of reach (then your turn: this round %s get to you)' % (me, 'nobody here can' if len(near) == len(standing_foes(st)) else 'whoever has no gun cannot'), 'ghost:away'))
    ward = paths.on(h, 'Warden')                                       # 0.10.0: 1 more armor for everybody in it, so it is worth raising anywhere
    if fields(h) > 0 and not h.get('Bonus') and not f.get('Field') and (ward and not f['Dive'] or breach_here(st, fd)):
        o.append(('%s: raise the dampening field (then your turn: until the fight is over %sbreachfire does half to all of you, and you save against it with advantage; %s)' % (me, 'you all have 1 more armor, ' if ward else '', fields_left(h)), 'field'))
    t = worst_foe(st)
    if t and can_run(h, 'Scrambler'):
        need = moves.save_dc(h) - t.get('Save', 0)
        o.append(('%s: run Scrambler on %s (%d%% that it takes, and then its next attack is at disadvantage; %s)' % (me, t['Name'], 100 - 5 * max(0, min(20, 21 - need)), runs_left(h)), 'scram:%d' % t['Id']))
    if can_run(h, 'Puppet'):
        for t in [x for x in standing_foes(st) if x.get('Powered')]:
            b = skill_bonus(h, 'Tech')[0] + style_bonus(st)
            o.append(('%s: run Puppet on %s (Tech %s vs DC 15, %d%%; it is yours then, and fires on your turns; %s)' % (me, t['Name'], dice.signed(b), odds(st, h, 'Tech', 15), runs_left(h)), 'puppet:%d' % t['Id']))
            break
    low = to_dress(st)
    if low:
        o.append(('%s: put a med-patch on %s (%s back%s; %d of %d; %s)' % (me, 'themselves' if low is h else low['Name'], dice.spec_words(PATCH), ', and they are up again' if low['Down'] else '', max(0, low['Hp']), low['MaxHp'],
                  'two of them' if patches(st) == 2 else 'the last one'), 'dress'))
    low = to_patch(st) if can_run(h, 'Patch') else None
    if low:
        o.append(('%s: run Patch on %s (%s back; %d of %d; %s)' % (me, 'themselves' if low is h else low['Name'], dice.spec_words([2, 8, moves.intelligence(h)]), max(0, low['Hp']), low['MaxHp'], runs_left(h)), 'patch'))
    return o


def patch(st, h, low):
    """The program Patch: 2d8 and Intelligence, for a synthetic."""
    run(h)
    spec = [2, 8, moves.intelligence(h)]
    got, faces = dice.my_roll(spec, h['Name'], 'Patch', 'hit points back for %s' % ('themselves' if low is h else low['Name']))
    was = max(0, low['Hp'])
    low['Hp'] = min(low['MaxHp'], was + got)
    st['Out'].append('%s runs Patch on %s: %d back (%s: %s). %d of %d. (%s)' % (h['Name'], 'themselves' if low is h else low['Name'], low['Hp'] - was, dice.spec_words(spec), faces, low['Hp'], low['MaxHp'], runs_left(h)))
    if low['Down']:
        low['Down'] = False
        st['Out'].append('  %s is up again.' % low['Name'])


def move_act(st, h, cmd):
    """A class move in a fight. 'on': the turn goes on; 'done': that was the action; None: it is none of these, or cannot be done now."""
    f = st['Fight']
    if cmd not in [c for _, c in move_options(st, h, data('parts')['Fights'][f['Id']])]:
        return None
    if cmd == 'ghost:hide':
        h['Bonus'] = True
        b = skill_bonus(h, 'Stealth')[0] + style_bonus(st)
        face = roll20(st, h, 'Stealth', b, HIDE_DC, 'to step out of sight')
        ok = face == 20 or (face != 1 and face + b >= HIDE_DC)
        st['Out'].append('[ROLL] %s, Ghost Step: d20 %d %s Stealth = %d vs DC %d. %s.' % (h['Name'], face, dice.signed(b), face + b, HIDE_DC, 'SUCCESS' if ok else 'FAILED'))
        if ok:
            h['Unseen'] = True
            if SHADOW_AGAIN:
                h['ExploitUsed'] = False
        st['Out'].append('  %s' % ('One step, and there is nobody there.' if ok else 'One step, and somebody turns their head with it.'))
        return 'on'
    if cmd == 'ghost:away':
        h['Bonus'] = h['Away'] = True
        st['Out'].append('%s is one step further off than anybody can reach.' % h['Name'])
        return 'on'
    if cmd == 'field':
        h['Bonus'], f['Field'] = True, h['Name']
        h['FieldsLeft'] = fields(h) - 1
        st['Out'].append('%s raises the dampening field. The air goes flat and quiet, and stays that way. (%s)' % (h['Name'], fields_left(h)))
        return 'on'
    if cmd == 'patch':
        patch(st, h, to_patch(st))
        return 'done'
    if cmd == 'dress':
        low = to_dress(st)
        got, faces = dice.my_roll(PATCH, h['Name'], 'the med-patch', 'hit points back for %s' % ('themselves' if low is h else low['Name']))
        st['Patches'] = patches(st) - 1
        was, low['Hp'] = max(0, low['Hp']), min(low['MaxHp'], max(0, low['Hp']) + got)
        st['Out'].append('%s puts a med-patch on %s: %d back (%s: %s). %s' % (h['Name'], 'the worst of it' if low is h else low['Name'], low['Hp'] - was, dice.spec_words(PATCH), faces, 'One is left.' if st['Patches'] else 'That was the last one.'))
        if low['Down']:
            low['Down'] = False
            st['Out'].append('  %s is up again.' % low['Name'])
        return 'done'
    foe = next(x for x in standing_foes(st) if x['Id'] == int(cmd.split(':')[1]))
    run(h)
    if cmd.startswith('scram:'):
        face, sv, dc = dice.d(20), foe.get('Save', 0), moves.save_dc(h)
        ok = face + sv >= dc
        st['Out'].append('%s runs Scrambler on %s. (%s)' % (h['Name'], foe['Name'], runs_left(h)))
        st['Out'].append('[ROLL] %s, Intelligence save: d20 %d %s = %d vs DC %d. %s' % (cap(foe['Name']), face, dice.signed(sv), face + sv, dc, 'It shakes it off.' if ok else 'Its next attack is at disadvantage.'))
        if not ok:
            foe['Scrambled'] = True
    else:
        b = skill_bonus(h, 'Tech')[0] + style_bonus(st)
        face = roll20(st, h, 'Tech', b, 15, 'to run Puppet on %s' % foe['Name'])
        ok = face == 20 or (face != 1 and face + b >= 15)
        st['Out'].append('[ROLL] %s, Puppet on %s: d20 %d %s Tech = %d vs DC 15. %s. (%s)' % (h['Name'], foe['Name'], face, dice.signed(b), face + b, 'SUCCESS' if ok else 'FAILED', runs_left(h)))
        if ok:
            foe['Turned'] = h['Name']
            st['Out'].append('  %s' % PROG_SAY['Puppet'])
    return 'done'


# 0.9.4. The class cards promise both, the book and the city give both, and the Prelude gave neither:
TWO_BLOWS = True           # "from level 5, two blows a turn": Parts 14 to 18
EVERY_TURN = 0             # built and off, a question for Gandor: Exploit and Shadow Strike once a turn, not once a fight; the city gives them on 7 hits in 10 (.7)

# 0.9.4: what the extra dice are, by who they belong to: only a Vaultbreaker finds a gap
EXTRA_SAY = {'Shadow Strike': '%s comes in from the side nobody is guarding.', 'against anything built': '%s knows how a built thing comes apart.'}


def crit_spec(st, spec):
    """On a natural 20 the extra dice double too (sim_phx_adventure_iconics.py: Breach Edge 2d8, Exploit 4d6)."""
    return [spec[0] * 2, spec[1], spec[2]] if st.get('Crit') else spec


def grenades(st):
    """0.9.4: the breach grenades somebody lifted in the Melted Circuit. They were in the bag, and nobody could throw one."""
    f = st.get('Fight') or {}
    return 0 if f.get('Dive') else st.get('Carry', []).count('breach-grenade')


def blow_at(st, h, foe, edge, again=False):
    """One blow of a hero's at one foe, with all that rides on it."""
    adv, lit = h['Attack'].get('AdvVs') == 'construct' and foe.get('Construct'), False
    seen = not h.get('Unseen')
    if h.pop('Unseen', False):                             # 0.9.5: they never saw it come, and now they have
        adv = True
    if foe.pop('Lit', None):                               # 0.10.0: a Breachfire Adept's edge still burns on it
        adv = True
        st['Out'].append('  It burns, and %s can see where to put it.' % h['Name'])
    st['Fight']['Struck'] = foe['Id']
    dmg, faces = hit(st, h['Name'], foe, h['Attack']['Bonus'], h['Attack']['Dmg'], h['Attack']['Name'] + (', the second blow' if again else ''), adv, dis=bool(h.pop('Static', False) or h.get('Close')))
    if dmg and phased(st, foe):                            # Gandor PX-05: Phase halves all but breach and psychic damage
        dmg = max(1, dmg // 2)
        st['Out'].append('  It is half here and half not: the blow lands for %d.' % dmg)
    if dmg and foe.get('ResistVs') == h['Attack']['Name']:  # PX-53 (Ch 7 Echo 1, Adapts): it learned this weapon
        dmg = max(1, dmg // 2)
        st['Out'].append('  It has learned %s: the blow lands for %d.' % (h['Attack']['Name'], dmg))
    st['LastBlow'], base = h['Attack']['Name'], dmg
    if edge:
        if dmg:                                            # 0.8.4, the book: "when you hit". A miss keeps its Breach Point, as in the city
            h['BpLeft'] -= 1
            if flaws.astray(h, lambda: dice.mine(h['Name'], 'where it goes', why='Ley Line Dissonance: on a 1 it goes off ten feet away', sides=6)):      # 0.10.0
                st['Out'].append('  %s: the line has moved. It goes off in a wall, ten feet from there. (Ley Line Dissonance: a 1)' % h['Edge']['Name'])
            else:
                more, f2 = dice.my_roll(crit_spec(st, h['Edge']['Dmg']), h['Name'], 'breachfire', h['Edge']['Name'])
                dmg += more
                st['Out'].append('  %s: +%d breachfire.' % (h['Edge']['Name'], more))
                if paths.on(h, 'Breachfire Adept'):
                    lit = True
    if dmg and h.get('Extra') and not h['ExploitUsed'] and (not h['Extra'].get('Vs') or foe.get(h['Extra']['Vs']) or foe.get('Powered')):      # 0.9.4, the book: "and anything powered": a turret is
        more, _ = dice.my_roll(crit_spec(st, h['Extra']['Dmg']), h['Name'], 'extra damage', h['Extra']['Name'])
        dmg += more
        h['ExploitUsed'] = not h['Extra'].get('Vs')
        say = (EXTRA_SAY.get(h['Extra']['Name'], '%s finds the gap.') if seen or h['Extra']['Name'] != 'Shadow Strike' else '%s was never where they were looking.') % h['Name']
        st['Out'].append('  %s (+%d %s)' % (say, more, h['Extra']['Name']))
    if dmg:
        foe['Hp'] = max(0, foe['Hp'] - dmg)
        if lit and foe['Hp']:
            foe['Lit'] = True
        st['Out'].append('  %d damage%s%s. %s %s.' % (dmg, ' in all' if dmg > base else '', (' (%s: %s)' % (dice.spec_words(crit_spec(st, h['Attack']['Dmg'])), faces)) if faces else '', cap(foe['Name']), dies(st, foe) if foe['Hp'] == 0 else 'has %d left' % foe['Hp']))


def beside(st):
    """0.9.6 (by hand): Ilse shot at one of them and her drone at another, and a second blade cut somebody across the room. The one who was just
    struck, while they stand; else whoever is nearest to falling."""
    up = standing_foes(st)
    return next((x for x in up if x['Id'] == st['Fight'].get('Struck')), None) or min(up, key=lambda x: x['Hp'])


def bonus_arms(st, h):
    """A drone, a second blade, and a turret that has changed its mind: what strikes besides the hero's own hand."""
    for also, what in (('Drone', 'a strafe'), ('Second', 'the other hand')):      # a drone, or a second blade: the bonus action
        if not h.get(also) or not standing_foes(st):
            continue
        t = beside(st)
        dmg, faces = hit(st, "%s's %s" % (h['Name'], {'Drone': 'drone', 'Second': 'second blade'}[also]), t, h[also]['Bonus'], h[also]['Dmg'], what, bool(t.pop('Lit', None)))
        if dmg and phased(st, t):
            dmg = max(1, dmg // 2)
        if dmg:
            t['Hp'] = max(0, t['Hp'] - dmg)
            st['Out'].append('  %d damage (%s: %s). %s %s.' % (dmg, dice.spec_words(crit_spec(st, h[also]['Dmg'])), faces, cap(t['Name']), dies(st, t) if t['Hp'] == 0 else 'has %d left' % t['Hp']))
    if h.get('Drone') and paths.on(h, 'Artificer') and not h.get('DroneKit') and not st['Fight']['Dive']:      # 0.10.0
        low = min(st['Crew'], key=lambda x: x['Hp'] / float(x['MaxHp']))
        if low['Hp'] * 2 < low['MaxHp']:
            h['DroneKit'] = True
            got, faces = dice.my_roll([1, 6, 0], "%s's drone" % h['Name'], 'the medkit it carries', 'hit points back for %s' % low['Name'])
            was, low['Hp'] = max(0, low['Hp']), min(low['MaxHp'], max(0, low['Hp']) + got)
            st['Out'].append("%s's drone lands beside %s and opens the box it carries: %d back. (Once a fight)" % (h['Name'], low['Name'] if low is not h else 'them', low['Hp'] - was))
            if low['Down']:
                low['Down'] = False
                st['Out'].append('  %s is up again.' % low['Name'])
    for t in [x for x in st['Fight']['Foes'] if x.get('Turned') == h['Name'] and x['Hp'] > 0]:      # 0.9.5: Puppet
        if not standing_foes(st):
            break
        at = beside(st)
        dmg, faces = hit(st, "%s's %s" % (h['Name'], t['Name']), at, t['Atk'], [1, 6, 0], 'a burst')
        if dmg and phased(st, at):
            dmg = max(1, dmg // 2)
        if dmg:
            at['Hp'] = max(0, at['Hp'] - dmg)
            st['Out'].append('  %d damage. %s %s.' % (dmg, cap(at['Name']), dies(st, at) if at['Hp'] == 0 else 'has %d left' % at['Hp']))


def fight_act(st, cmd):
    f = st['Fight']
    if cmd == 'fend':
        st['Screen'] = 'outcome'
        was, st['Fight'] = f, None
        for x in st['Crew']:
            x.pop('Arm', None)
        st['Out'].append('The fight is over.')
        if was['Dive']:
            flaws.dived(st)                                       # 0.10.0
        return
    h = current(st)
    fd = data('parts')['Fights'][f['Id']]
    if cmd == 'insp':                                             # 0.10.0: held ready, or put back
        if flaws.left(h) and not h.get('Arm'):
            h['Arm'] = True
            st['Out'].append('%s holds a Heroic Inspiration ready.' % h['Name'])
        return
    if cmd == 'grenade' and not grenades(st):
        return
    did = move_act(st, h, cmd)
    if did == 'on':                                               # a bonus action: the turn is still theirs
        return
    if did:
        bonus_arms(st, h)
    elif cmd in ('charge', 'grenade', 'glyph', 'chargeover'):
        if cmd in ('glyph', 'chargeover') and cmd not in [c for _, c in fight_options(st)]:
            return
        his = cmd != 'grenade'                                    # a grenade off the smuggler in the Circuit: the book, 2d6 fire, DC 13 Dexterity for half
        if his:
            h['ChargesLeft'] = h.get('ChargesLeft', h['Charges']) - 1
        else:
            st['Carry'].remove('breach-grenade')
        tg = sorted(standing_foes(st), key=lambda x: x['Hp'])[:2]
        dmg, faces = dice.my_roll(h.get('ChargeDice', [2, 6, 0]) if his else [2, 6, 0], h['Name'], 'damage', 'the breach grenade' if not his else 'the rite' if h.get('ChargeWord') == 'rite' else 'the charge')
        cdc, plus = h.get('ChargeDc', 13) if his else 13, ''
        if his and h.get('Channel') and h['BpLeft'] > 0:               # Breach Channel (0.8.2): a Breach Point puts more into it
            h['BpLeft'] -= 1
            dmg += h['Channel']
            plus = ' +%d, 1 Breach Point' % h['Channel']
        elif cmd == 'chargeover':
            dmg += h['Channel']
            plus = ' +%d, a Breach Point that is not there' % h['Channel']
            h['Overdrawn'] = h.get('Overdrawn', 0) + 1
            free = h['Overdrawn'] == 1 and grow.has(h, 'Breach Affinity')                    # 0.10.2 (NetRunner): the first of a day costs nothing here too
            if free:
                st['Out'].append('  %s, Breach Affinity: the first of the day, and it takes nothing for it.' % h['Name'])
            face = 20 if free else dice.mine(h['Name'], 'the breach', why='on 11 or more it takes nothing for it')
            if not free:
                st['Out'].append('[ROLL] %s, Corruption Embodied: d20 %d. %s' % (h['Name'], face, 'It takes nothing for it.' if face >= 11 else 'It takes what it is owed.'))
            if face < 11:
                strain_rise(st, h, 'a Breach Point that was not there')
        st['Out'].append('%s %s: %d (%s%s).' % (h['Name'], 'throws a breach grenade' if not his else {'rite': 'reads a rite, and it burns'}.get(h.get('ChargeWord'), 'throws a charge'), dmg, faces, plus))
        blow = st['LastBlow'] = 'breach grenade' if not his else 'rite' if h.get('ChargeWord') == 'rite' else 'charge'      # 0.9.4: a guardian burned by a rite learned the maul that had missed it
        for foe in tg:
            face = dice.d(20)
            ok = face + foe.get('Save', 0) >= cdc
            got = dmg // 2 if ok else dmg
            if his and paths.on(h, 'Demolitionist') and (foe.get('Construct') or foe.get('Powered')):      # 0.10.0
                got *= 2
            if phased(st, foe) and got:                          # Gandor PX-05: Phase halves a charge too (fire or force)
                got = max(1, got // 2)
            if got and foe.get('ResistVs') == blow:
                got = max(1, got // 2)
                st['Out'].append('  %s has learned the %s: half of it lands.' % (cap(foe['Name']), blow))
            foe['Hp'] = max(0, foe['Hp'] - got)
            st['Out'].append('[ROLL] %s, Dexterity save: d20 %d +%d = %d vs DC %d. %s: %d. %s.' % (foe['Name'], face, foe.get('Save', 0), face + foe.get('Save', 0), cdc,
                             'HALF' if ok else 'FULL', got, 'It ' + dies(st, foe) if foe['Hp'] == 0 else '%d left' % foe['Hp']))
        if cmd == 'glyph':                                        # the turn is still theirs
            h['Bonus'] = True
            if standing_foes(st) or not field_clear(st):
                return
            return
    elif cmd.startswith('atk:') or cmd.startswith('edge:'):
        foe = next(x for x in standing_foes(st) if x['Id'] == int(cmd.split(':')[1]))
        blow_at(st, h, foe, cmd.startswith('edge:'))
        if TWO_BLOWS and h.get('Blows', 1) > 1 and standing_foes(st):       # Extra Attack: the same one, or the next if it fell
            blow_at(st, h, foe if foe['Hp'] > 0 else standing_foes(st)[0], False, again=True)
        bonus_arms(st, h)
    elif cmd == 'tonode':
        h['AtNode'] = True
        st['Out'].append('%s pushes through the data streams to the node.' % h['Name'])
    elif cmd == 'toobj':
        h['AtObj'] = True
        st['Out'].append('%s gets to %s.' % (h['Name'], fd['Objective']['Name']))
    elif cmd == 'obj' and h.get('AtObj'):
        ob = fd['Objective']
        b = skill_bonus(h, ob['Skill'])[0] + style_bonus(st)
        face = roll20(st, h, ob['Skill'], b, ob['Dc'], 'to work %s' % ob['Name'])
        ok = face == 20 or (face != 1 and face + b >= ob['Dc'])
        st['Out'].append('[ROLL] %s, working %s: d20 %d %s %s = %d vs DC %d. %s.' % (h['Name'], ob['Name'], face, dice.signed(b), ob['Skill'], face + b, ob['Dc'], 'SUCCESS' if ok else 'FAILED'))
        if ok:
            f['SteadyUntil'] = f['Round'] + 1
            st['Out'].append('  The stabilizer catches. The air goes still; for a round the Hollowbacks are only here.')
    elif cmd == 'hold' and fd.get('Integrity'):
        hd = fd['Integrity']['Hold']
        b = skill_bonus(h, hd['Skill'])[0] + style_bonus(st)
        face = roll20(st, h, hd['Skill'], b, hd['Dc'], 'to hold ' + held(fd))
        ok = face == 20 or (face != 1 and face + b >= hd['Dc'])
        st['Out'].append('[ROLL] %s, holding %s: d20 %d %s %s = %d vs DC %d. %s.' % (h['Name'], held(fd), face, dice.signed(b), hd['Skill'], face + b, hd['Dc'], 'SUCCESS' if ok else 'FAILED'))
        hw = (part(st).get('FightWords') or {}).get('Hold') or {}
        if ok:
            f['Integrity'] = min(100, f['Integrity'] + hd['Up'])
            say = hw.get('Pass', 'Integrity back up.') if not f.get('Held') else '{name} has hold of it, and the gauge climbs back ten.'      # 0.9.5: once is a line, twice is a tape
            f['Held'] = True
            st['Out'].append('  ' + say.replace('{name}', h['Name']) + ' (integrity %d)' % f['Integrity'])
        elif hw.get('Miss'):
            st['Out'].append('  ' + hw['Miss'].replace('{name}', h['Name']))
    elif cmd in ('seal', 'sealrun') and fd.get('Seal') and not f.get('SealOpen'):
        easy = cmd == 'sealrun' and can_run(h, 'Lockbreak')
        if easy:
            run(h)
            st['Out'].append('%s runs Lockbreak. %s (%s)' % (h['Name'], PROG_SAY['Lockbreak'], runs_left(h)))
        sl = fd['Seal']
        sk = best_skill(h, sl['Skills'])
        b = skill_bonus(h, sk)[0] + style_bonus(st)
        face = roll20(st, h, sk, b, sl['Dc'], 'to work the seal', easy)
        ok = face == 20 or (face != 1 and face + b >= sl['Dc'])
        st['Out'].append('[ROLL] %s, working the seal: d20 %d %s %s = %d vs DC %d. %s.' % (h['Name'], face, dice.signed(b), sk, face + b, sl['Dc'], 'SUCCESS' if ok else 'FAILED'))
        if ok:
            f['SealN'] += 1
            if f['SealN'] >= sl['Need']:
                f['SealOpen'] = f['Stunned'] = True
                st['Out'].append('  The glyphs on the gate go still, one ring at a time, and it opens. The constructs turn to it, and stop.')
    elif cmd == 'node' and h['AtNode']:
        sk = best_skill(h, fd['Node']['Skills'])
        b = skill_bonus(h, sk)[0] + style_bonus(st)
        face = roll20(st, h, sk, b, fd['Node']['Dc'], 'to work the node')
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
    if h.get('Medkit'):
        medkit(st, h)
    echoes(st)
    if fd.get('Integrity') and not f.get('TechDownSaid') and any(x.get('Technician') and x['Hp'] <= 0 for x in f['Foes']):   # PX-64
        f['TechDownSaid'] = True
        td = (part(st).get('FightWords') or {}).get('TechDown')
        if td:
            st['Out'].append(td)
    if not standing_foes(st) and field_clear(st):
        return
    next_turn(st)


def field_clear(st):
    """Nobody of theirs is standing: the next wave comes, or the fight is won. True when it is over."""
    f = st['Fight']
    fd = data('parts')['Fights'][f['Id']]
    waves = fd.get('Waves') or []
    if f.get('Wave', 0) + 1 < len(waves):                     # PX-52: the next wave rises at once
        f['Wave'] = f.get('Wave', 0) + 1
        for nf in waves[f['Wave']]:
            nf = by_difficulty(st, nf)
            f['Foes'].append(dict(nf, Id=len(f['Foes']), Name='%s %s' % (nf['Name'], 'ABCDEFGHIJ'[len(f['Foes'])]), MaxHp=nf['Hp']))
        st['Out'].append((part(st).get('FightWords') or {}).get('Wave2', 'More of them rise.'))
        return False
    st['Out'].append('Nobody here wants to fight any more.' if f.get('Yielded') else 'The last of them is gone.')
    if fd.get('Seal') and not f.get('SealOpen'):
        f['SealOpen'] = True
        st['Out'].append('With nothing left to stop you, you work the seal at your own pace. It opens.')
    fw = part(st).get('FightWords') or {}
    if fd.get('Seal') or fd.get('Waves') or fd.get('Integrity') or fd.get('WinWords'):   # PX-71: Part 16's door opens however it is won
        by = fw.get('WinBy')                                   # 0.9.6 (by hand): the lead went down and stayed down, and then "puts his hands up last"
        st['Out'].append(fw['WinElse'] if by and not by_name(st, by) else fw.get('Win', ''))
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
    fight_over(st, True)
    return True


def next_turn(st):
    f = st['Fight']
    if EVERY_TURN:
        current(st)['ExploitUsed'] = dice.d(100) > 100 * EVERY_TURN
    f['Turn'] += 1
    if f['Turn'] >= len(f['Order']) and round_over(st):
        return
    skip_down(st)
    h = current(st) if not f['Over'] else None
    if h and gifts.mends(h) and not f['Dive'] and 0 < h['Hp'] < h['MaxHp']:                    # 0.9.6: Regeneration
        h['Hp'] += 1
    if h and grow.has(h, 'Ley Line Attunement') and h['BpLeft'] < h['Bp'] and not f['Dive'] and breach_here(st, data('parts')['Fights'][f['Id']]):      # 0.10.0
        h['BpLeft'] += 1
        st['Out'].append('%s stands where the lines cross: 1 Breach Point back. (%d)' % (h['Name'], h['BpLeft']))


def round_over(st):
    """Everybody has had a turn: the foes' turn, the next round, and what comes with it. True when the fight ended there.
    0.9.5 (by hand): when the last in the order was down, the round went over by another road, and nothing that comes with a round came:
    no surge, no stabilizer running down, nobody joining, no line that says which round it is."""
    f = st['Fight']
    f['Turn'] = 0
    if f.pop('Surprise', False):
        st['Out'].append('The surprise round ends.')
        look_again(st)
    else:
        foes_act(st)
    if f['Over']:
        return True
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
            return True
    return False


def skip_down(st):
    f = st['Fight']
    for _ in range(2 * len(f['Order'])):
        if not current(st)['Down']:
            return
        f['Turn'] += 1
        if f['Turn'] >= len(f['Order']) and round_over(st):
            return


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
            st.setdefault('Thrown', []).append(h['Name'])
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
    face = dice.mine(h['Name'], 'the mutation die', why='%s. On a %d or less, a mutation' % (why[0].upper() + why[1:], h['Strain']) if h['Strain'] > 1 else '%s. On a 1, a mutation' % (why[0].upper() + why[1:]))
    if face <= h['Strain']:
        st['Out'].append('[ROLL] %s, the mutation die (%s): d20 %d vs Strain %d. A MUTATION. Strain goes to 0.' % (h['Name'], why, face, h['Strain']))
        h['Strain'] = 0
        mutate(st, h, face)                                       # Dexter PX-25: Gandor's table (PX-08), the Breach Cut at the next hinge
    else:
        st['Out'].append('[ROLL] %s, the mutation die (%s): d20 %d vs Strain %d. Nothing yet. Next rise: %d in 20.' % (h['Name'], why, face, h['Strain'], h['Strain'] + 1))


def look_again(st):
    """The round is over: they look for whoever stepped away, and everybody has their bonus action again."""
    for h in st['Crew']:
        for k in ('Unseen', 'Away', 'Bonus'):
            h.pop(k, None)


def foes_act(st):
    f = st['Fight']
    dive = f['Dive']
    stunned = f.pop('Stunned', False)
    for h in st['Crew']:
        h.pop('Dodged', None)
    for foe in standing_foes(st):
        up = [h for h in st['Crew'] if not h['Down']]
        if not up:
            break
        if stunned and foe.get('Construct'):                      # PX-52: the gate opened; the constructs lose this turn
            st['Out'].append('%s stands turned to the open gate, and does nothing.' % cap(foe['Name']))
            continue
        up = [h for h in up if not h.get('Unseen') and not (h.get('Away') and (not moves.gun(foe['Name']) or paths.on(h, 'Breachwalker')))] or up      # 0.9.5: Ghost Step
        h = up[dice.d(len(up)) - 1]                               # each foe picks one of the standing crew (Gandor's sim spreads its attacks)
        face = dice.d(20)
        if foe.pop('Scrambled', False):                           # 0.9.5
            f2 = dice.d(20)
            st['Out'].append('  (disadvantage, scrambled: %d and %d)' % (face, f2))
            face = min(face, f2)
        tot = face + foe['Atk']
        if (grow.has(h, 'Annunaki Blood') and (foe.get('Construct') or foe.get('Powered'))) and h['Name'] not in f.setdefault('Wary', []) and not dive:      # 0.10.0
            f['Wary'].append(h['Name'])
            f2 = dice.d(20)
            st['Out'].append('  (it hesitates over %s: disadvantage, %d and %d)' % (h['Name'], face, f2))
            face = min(face, f2)
            tot = face + foe['Atk']
        w = field_up(st)
        ac = h['Ac'] + (1 if w and paths.on(w, 'Warden') else 0)      # 0.10.0
        ok = face == 20 or (face != 1 and tot >= ac)
        st['Out'].append('[ROLL] %s at %s: d20 %d%s +%d = %d vs AC %d. %s.' % (foe['Name'], h['Name'], face, natural(face), foe['Atk'], tot, ac, 'HIT' if ok else 'MISS'))
        if not ok and paths.on(h, 'Mirror Edge'):
            cut = dice.d(6)
            foe['Hp'] = max(0, foe['Hp'] - cut)
            st['Out'].append('  %s\'s reflection answers: %d. %s %s.' % (h['Name'], cut, cap(foe['Name']), dies(st, foe) if foe['Hp'] == 0 else 'has %d left' % foe['Hp']))
        if ok and face != 20 and tot < ac + moves.prof(h) and can_run(h, 'Firewall') and (dive or moves.gun(foe['Name'])):      # 0.9.5: a reaction, and only when it is enough
            run(h)
            ok = False
            st['Out'].append('  %s runs Firewall: armor %d, this once. It goes wide after all. (%s)' % (h['Name'], ac + moves.prof(h), runs_left(h)))
        if ok:
            dmg, faces = dice.roll(foe['Dmg'])
            if foe.get('Surge'):                                  # PX-53 (Ch 7 Echo 2, Surge): +1d6 breach damage
                dmg += shielded(st, h, dice.d(6))
            if face == 20:                                     # Gandor 16:47 BAD 2 (ruled): foes too; the sims double the total
                dmg *= 2
                st['Out'].append('  A natural 20: %d damage, doubled.' % dmg)
            else:
                st['Out'].append('  %d damage.' % dmg)
            if foe.get('Static'):                               # Gandor PX-05: Static: the next attack of the one hit has disadvantage
                h['Static'] = True
                st['Out'].append('  Static crawls over %s: their next attack is at disadvantage.' % h['Name'])
            if moves.dodges(h) and not h.get('Dodged') and dmg > 1:      # 0.9.5: Uncanny Dodge, the reaction
                h['Dodged'] = True
                dmg = dmg // 2
                st['Out'].append('  %s sees it coming and goes with it: %d. (Uncanny Dodge, once a round)' % (h['Name'], dmg))
            if dive and flaws.has(h, 'Meta-Virus Susceptibility'):      # 0.10.0
                dmg += 1
                st['Out'].append('  It finds the door that was left open in %s: 1 more.' % h['Name'])
            if not dive and st['Style'] != 'master' and h['Hp'] >= h['MaxHp'] > 1 and dmg >= h['Hp']:      # 0.10.4 (Gandor 12-23 12:10): never from full health to nothing in one blow, short of Master
                dmg = h['Hp'] - 1
                st['Out'].append('  %s was whole a moment ago, and is still up, with 1 hit point.' % h['Name'])
            hurt(st, h, dmg)
            if gifts.resists(h) and not h.get('Bled') and not dive and not moves.gun(foe['Name']):      # 0.9.6: Breachfire blood
                h['Bled'] = True
                burn, faces = dice.roll([2, 6, 0])
                foe['Hp'] = max(0, foe['Hp'] - burn)
                st['Out'].append("  Where it wounds %s, breachfire comes out: %s takes %d (2d6: %s).%s" % (h['Name'], foe['Name'], burn, faces, '' if foe['Hp'] else ' %s %s.' % (cap(foe['Name']), dies(st, foe))))
    look_again(st)
    if not [h for h in st['Crew'] if not h['Down']]:
        st['Out'].append('All four are down.')
        fight_over(st, False)
    elif not standing_foes(st):                                  # 0.9.6: what is in somebody's blood took the last of them
        field_clear(st)


def hazard_dice(st, spec):
    """Legacy tuple helper wrapping rules.scale_hazard without tripling 1-die hazards."""
    h = rules.scale_hazard((0, 0, spec[0], spec[1]), st['Style'])
    return [h[2], h[3], spec[2]]


def roll_hazard_damage(st, spec, more=0):
    """GM_Ruling_GEM-49 s1.1: keep base dice intact (1d6, 1d8, 2d6) and scale rolled damage total by DIFFICULTY[style]['hazard']."""
    raw, _ = dice.roll(spec)
    return rules.scale_hazard_damage(raw + (dice.d(more) if more else 0), st['Style'])


def hazard(st, hz):
    who = [h for h in st['Crew'] if not h['Down']]
    if hz.get('One') and who:                                     # Gandor PX-51: the surge runs along the pier edge and finds ONE of them
        pick = who[dice.d(len(who)) - 1]
        st['Out'].append(hz.get('OneLine', '%s runs along the edge. {name} is on it: a DC %d %s save.' % (hz['Name'], hz['Dc'], hz['Save'])).format(name=pick['Name']) + field_word(st, hz['Name']))
        who = [pick]
    else:
        st['Out'].append('%s. Everyone: a DC %d %s save.%s' % (hz['Name'], hz['Dc'], hz['Save'], field_word(st, hz['Name'])))
    htag = ' (1.5x master)' if st['Style'] == 'master' else ''
    for h in who:
        if h['Down']:
            continue
        b = h.get('Saves', {}).get(hz['Save'], dice.mod(h['Abilities'][hz['Save']]))
        dc, more = hz['Dc'], rules.KNOWN if 'Breach' in hz['Name'] and h.get('Affinity') == 'High' else 0        # 0.9.7: one die more, for whoever it knows
        face = roll20(st, h, hz['Save'] + ' save', b, dc, hz['Name'], 'Breach' in hz['Name'] and bool(field_up(st)), 'Breach' in hz['Name'])
        dmg = roll_hazard_damage(st, hz['Dmg'], more)
        ok = face + b >= dc
        dmg = shielded(st, h, dmg // 2 if ok else dmg, hz['Name'])
        st['Out'].append('[ROLL] %s, %s save: d20 %d %s = %d vs DC %d. %s: %d damage%s.' % (h['Name'], hz['Save'], face, dice.signed(b), face + b, dc, 'HALF' if ok else 'FULL', dmg, htag + (', one die more, since the breach knows them' if more else '')))
        # 0.10.5 breach-hazard mercy (Gandor 12-23 13:06 PT): below Master, full-HP hero survives at 1 HP
        if str(st.get('Style', 'thick')).lower() != 'master' and h.get('Hp', 0) >= h.get('MaxHp', 0) > 1 and dmg >= h.get('Hp', 0):
            dmg = h['Hp'] - 1
        hurt(st, h, dmg)
    f = st.get('Fight') or {}
    if 'Breach' in hz['Name'] and f and not f.get('Dive'):         # 0.10.0: Breachfire Affinity, once a fight
        for h in who:
            left = standing_foes(st)
            if left and not h['Down'] and grow.has(h, 'Breachfire Affinity') and h['Name'] not in f.setdefault('Caught', []):
                f['Caught'].append(h['Name'])
                t = min(left, key=lambda x: x['Hp'])
                got, faces = dice.my_roll([1, 10, max(dice.mod(v) for v in h['Abilities'].values())], h['Name'], 'breachfire, thrown back', 'at %s' % t['Name'])
                t['Hp'] = max(0, t['Hp'] - got)
                st['Out'].append('%s catches some of it, and throws it: %s takes %d (%s). %s' % (h['Name'], t['Name'], got, faces, '%s %s.' % (cap(t['Name']), dies(st, t)) if t['Hp'] == 0 else '%d left.' % t['Hp']))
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
        if not f['Dive'] and gifts.mends(h) and h['Hp'] < h['MaxHp']:
            h['Hp'] = h['MaxHp']                                  # 0.9.6: half their level a minute, and there are minutes now
            st['Out'].append('By the time the dust is down, %s has no mark of it. (Regeneration)' % h['Name'])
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
    """One gift and one mark from data/mutations.json. A mark already held is rolled again; a gift already held is rolled again unless it is
    Enhanced. On Story two marks are rolled and one is kept. What they do is in gifts.py (0.9.6; until then they were words); what is theirs
    to choose is asked, and the cut plays, at the next hinge."""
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
    new = {'GiftId': g['Id'], 'Gift': g['Name'], 'GiftRule': g['Rule'], 'MarkN': k['N'], 'MarkId': k['Id'], 'Mark': k['Name'], 'MarkRule': k.get('Rule', '')}
    held.append(new)
    st['Out'].append('[ROLL] %s, the mutation die, the gift: d6 %d = %s. %s' % (h['Name'], g['N'], g['Name'], gifts.says(g['Name'], g['Rule'])))
    st['Out'].append('[ROLL] %s, the mutation die, the mark: d6 %d = %s. %s' % (h['Name'], k['N'], k['Name'], gifts.says(k['Name'], k.get('Rule', ''))))
    left = [x for x in m['Marks'] if x['N'] not in marks_held and x is not k]
    if st['Style'] == 'story' and left:
        k2 = left[dice.d(len(left)) - 1]
        as_mark = lambda x: {'MarkN': x['N'], 'MarkId': x['Id'], 'Mark': x['Name'], 'MarkRule': x.get('Rule', '')}
        new['Marks2'] = [as_mark(k), as_mark(k2)]
        st['Out'].append('  The other mark: %s. %s On Story, one of the two stays, and you say which.' % (k2['Name'], gifts.says(k2['Name'], k2.get('Rule', ''))))
    gifts.settle(h)
    st.setdefault('BreachQueue', []).append({'Hero': h['Name'], 'Gift': g['Name'], 'Mark': k['Name'], 'MarkN': k['N'], 'MarkId': k['Id'], 'Face': face, 'I': len(held) - 1})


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
    if h.get('Own'):
        x = own.CLASSES[h['Own']['Class']]
        return own.AVG[x['die']] + dice.mod(h['Abilities']['CON']), x['die'], h.get('Level', 3)
    k = h['Name'].split()[0].lower()
    ic = rules.ICONICS.get(k, {})
    grown = dice.mod(h['Abilities']['CON']) - dice.mod(ic.get('con', 10)) if ic else 0      # 0.9.6: Enhanced
    return ic.get('hdie', 7) + max(0, grown), ic.get('hdie_sides', 8), h.get('Level', ic.get('level', 3))


def worth_a_die(h):
    """0.9.4: a hit die went on one hit point, twice in one rest. A scratch (less than half of what a die gives back) is left alone."""
    avg, sides, _ = hit_die(h)
    return (h['MaxHp'] - h['Hp']) * 2 >= max(2, (sides + 1) / 2.0 + dice.mod(h['Abilities']['CON']))


def short_rest(st, spend):
    """Gandor P-2 table, the Intermission: each spends hit dice as they choose: 'one', 'all' or 'none' (the button says which)."""
    for h in st['Crew']:
        avg, sides, lvl = hit_die(h)
        h.setdefault('HitDice', lvl)
        n = {'one': 1, 'all': h['HitDice'], 'none': 0}[spend]
        n = min(n, h['HitDice'])
        if n and worth_a_die(h):
            before, used = h['Hp'], 0
            h['Hp'] = max(0, h['Hp'])
            while used < n and worth_a_die(h):                    # PX-43 hand-play: a die at a time, and none spent once whole
                h['Hp'] = min(h['MaxHp'], h['Hp'] + max(1, dice.mine(h['Name'], 'a hit die', dice.mod(h['Abilities']['CON']), why='%d of %d hit points' % (h['Hp'], h['MaxHp']), sides=sides) + dice.mod(h['Abilities']['CON'])))
                used += 1
            n = used
            h['HitDice'] -= n
            h['Down'] = h['Hp'] <= 0
            st['Out'].append('[ROLL] %s spends %d hit %s (d%d + CON each): %d back. %d of %d.' % (h['Name'], n, 'die' if n == 1 else 'dice', sides, h['Hp'] - before, h['Hp'], h['MaxHp']))
        else:
            st['Out'].append('%s rests. %d of %d, %d hit dice left.' % (h['Name'], h['Hp'], h['MaxHp'], h['HitDice']))
    whole = [ln for ln in st['Out'] if ln.endswith(' hit dice left.')]
    if len(whole) == len(st['Crew']):                             # 0.9.6: four lines that all said the same
        st['Out'] = [ln for ln in st['Out'] if ln not in whole] + ['Nobody needs a hit die. It is good to sit down, all the same.']
    fresh_runs(st)
    st['Rested'] = True


def fresh_runs(st):
    for h in st['Crew']:
        if h.pop('RunsLeft', None) is not None:
            st['Out'].append("%s's programs are ready to run again." % h['Name'])


def long_rest(st):
    """RULINGS-P1 / rules.long_rest: hit points and hit dice full, Breach Points back, Strain down 2."""
    for h in st['Crew']:
        h['Hp'], h['Down'] = h['MaxHp'], False
        h['HitDice'] = hit_die(h)[2]
        h['BpLeft'] = h['Bp']
        for k in ('ChargesLeft', 'MedkitLeft', 'PurgesLeft', 'FieldsLeft', 'RunsLeft', 'Bled', 'Overdrawn'):      # 0.9.5: Jonah's three charges a day too, which came back at a new level only
            h.pop(k, None)
        h['Strain'] = max(0, h.get('Strain', 0) - 2)
    flaws.slept(st)
    st['Out'].append('A long rest: hit points, hit dice, Breach Points and whatever you can do a few times a day are back; Strain down 2.')


def downtime_options(st):
    """The Intermission: rest first (spend 1 / spend all / none), then each character picks ONE downtime check (DC 13), odds shown."""
    p = part(st)
    if not st.get('Rested'):
        if not any(worth_a_die(h) for h in st['Crew']):
            return [('Rest. (Nobody needs a hit die.)', 'rest:none')]
        return [('Rest: whoever is hurt spends one hit die.', 'rest:one'), ('Rest: whoever is hurt spends hit dice until they are well.', 'rest:all'),
                ('Rest without spending hit dice.', 'rest:none')]
    dt = p['Downtime']
    if st.get('Downed'):                                             # played: "any one d20 of yours", and here it could not be
        h, sk = hero(st, st['Downed'][0]), st['Downed'][1]
        return [('%s rolls it again. (Heroic Inspiration; %s %s%s)' % (h['Name'], sk, dice.signed(skill_bonus(h, sk)[0] + style_bonus(st)), twice(st, h, sk)), 'down:again'),
                ('Let it lie as it fell.', 'down:let')]
    taken = set(st['Downtime'].values())
    for h in st['Crew']:
        if h['Name'] in st['Downtime']:
            continue
        o = []
        for sk, w in dt['Skills'].items():
            if sk in taken:
                continue
            tail = '' if st['Style'] == 'master' else ' (%d%%)' % odds(st, h, sk, dt['Dc'])
            o.append(('%s: %s %s %s%s' % (h['Name'], w['Do'], sk, dice.signed(skill_bonus(h, sk)[0] + style_bonus(st)), twice(st, h, sk) + tail), 'down:%s|%s' % (h['Name'], sk)))
        return o or [('%s: sit with the others.' % h['Name'], 'down:%s|-' % h['Name'])]
    return [('Go on.', 'go:after')]


def downtime_act(st, verb, arg):
    p = part(st)
    if verb == 'rest':
        st['Out'].append(p['Scene'][0] if p.get('Scene') else '')
        return short_rest(st, arg)
    ok = False
    if arg == 'let':
        name, sk = st.pop('Downed')
    else:
        if arg == 'again':
            name, sk = st.pop('Downed')
            st['Out'].append('%s takes a breath, and tries it again. (%s)' % (name, flaws.spend(hero(st, name))))
        else:
            name, sk = arg.split('|')
            st['Downtime'][name] = sk
        if sk == '-':
            return
        h = hero(st, name)
        b = skill_bonus(h, sk)[0] + style_bonus(st)
        dc = p['Downtime']['Dc'] + (2 if st['Style'] == 'master' else 0)
        face = roll20(st, h, sk, b, dc, p['Downtime']['Skills'][sk]['Do'].rstrip('.:'))
        ok = face == 20 or (face != 1 and face + b >= dc)
        st['Out'].append('[ROLL] %s, %s: d20 %d %s = %d vs DC %d. %s.' % (name, sk, face, dice.signed(b), face + b, dc, 'PASS' if ok else 'MISS'))
        if not ok and arg != 'again' and flaws.left(h):
            st['Downed'] = [name, sk]
            return
    w = p['Downtime']['Skills'][sk]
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


def holder(st):
    """Who has the Prism: whoever picked it up (played: one had all three in their coat, and another looked through it)."""
    return next((h for h in st['Crew'] if h['Name'] == st.get('Holder')), None) or st['Crew'][0]


def relic_reactions(st):
    """PX-53 (Ch 7, Relic Reactions): each relic the first time it is handled: d6, fires on 3-6; then d6."""
    up = [h for h in st['Crew'] if h['Hp'] > 0] or st['Crew']
    for relic in ('the Annunaki Fire Relic', 'the Shard of Frozen Light', 'the Prism of the Forgotten'):
        h = flaws.anybody(up, 'Greed') or up[dice.d(len(up)) - 1]
        if relic.endswith('Forgotten'):
            st['Holder'] = h['Name']
        t = dice.d(6)
        if t <= 2:
            st['Out'].append('[ROLL] %s picks up %s: d6 %d. It lies in the hand like any stone.' % (h['Name'], relic, t))
            continue
        r = dice.d(6)
        kind = RELIC_REACT.get(r, 'Dormant')
        knows = next((x for x in up if paths.on(x, 'Relic Hunter')), None)
        if knows and kind in ('Overload', 'Takes in the breach'):      # 0.10.0: they know what a thing is when they pick it up
            st['Out'].append('[ROLL] %s picks up %s: d6 %d, it stirs; d6 %d: %s.' % (h['Name'], relic, t, r, kind.upper()))
            st['Out'].append('  %s: "Not like that. By the edge." It settles, and does nothing to anybody. (Relic Hunter)' % knows['Name'])
            continue
        st['Out'].append('[ROLL] %s picks up %s: d6 %d, it stirs; d6 %d: %s.' % (h['Name'], relic, t, r, kind.upper()))
        if kind == 'Overload':
            dmg, _ = dice.roll([2, 6, 0])
            for x in st['Crew']:
                b = x.get('Saves', {}).get('DEX', dice.mod(x['Abilities']['DEX']))
                face = roll20(st, x, 'DEX save', b, 13, 'against the relic', sore=True, lone=True)
                got = dmg // 2 if face + b >= 13 else dmg
                x['Hp'] = max(1, x['Hp'] - got)
                st['Out'].append('  %s: DEX save d20 %d %s = %d vs DC 13, %d breach damage.' % (x['Name'], face, dice.signed(b), face + b, got))
        elif kind == 'Wakes':
            h['BpLeft'] = h.get('BpLeft', 0) + 1
            st['Out'].append('  It knows %s. One Breach Point more, for now (gone at the next long rest).' % h['Name'])
        elif kind == 'Takes in the breach':
            strain_rise(st, h, 'a relic took in the breach')
        elif kind == 'Visions':
            st['Out'].append('  For a breath %s sees a stair going down under Deep 43, and a light at the bottom of it that is not a lamp.' % h['Name'])
            journal(st, '%s saw a stair under Deep 43, holding %s.' % (h['Name'], relic))
        else:
            st['Out'].append('  It stirs, and settles, and waits. Nothing yet.')


def part8(st, key):
    """PX-52 (P-2 table, Part 8): one Perception check with Help first; then the approach as a round each, auto-rolled with every die shown;
    then the alcove (the game never skips the rest); then the chamber."""
    p = part(st)
    oc = p['OneCheck']
    up = [h for h in st['Crew'] if not h['Down']] or st['Crew']
    best = sorted(up, key=lambda x: skill_bonus(x, oc['Skill'])[0] + 4 * lean(st, x, oc['Skill'])[0], reverse=True)
    h = best[0]
    st['Looked'] = h['Name']                                                         # PX-56: {looked} in the Bell cutscene
    b = skill_bonus(h, oc['Skill'])[0] + style_bonus(st)
    helps = bool(oc.get('Help')) and len(best) > 1
    way, why = lean(st, h, oc['Skill'], helps)
    two = way > 0
    die = lambda k: dice.mine(h['Name'], oc['Skill'], b, vs(st, oc['Dc']), '%s helps' % best[1]['Name'] if helps else why, k, 2 if two else 1, 'better')
    f1 = die(1)
    f2 = die(2) if two or dice.hand is None else 0              # the game's second die has always fallen here, used or not
    face = max(f1, f2) if two else f1
    ok = face == 20 or (face != 1 and face + b >= oc['Dc'])
    st['Out'].append('[ROLL] %s, %s%s: d20 %d %s = %d vs DC %d. %s.' % (h['Name'], oc['Skill'], (' (%s helps: %d and %d)' % (best[1]['Name'], f1, f2)) if helps else (' (advantage, %s: %d and %d)' % (why, f1, f2)) if two else '',
                     face, dice.signed(b), face + b, oc['Dc'], 'SUCCESS' if ok else 'FAILED'))
    st['Out'].append(oc['Pass'] if ok else oc['Miss'])
    ac = p['ApproachChecks'][key]
    n_ok, bait_failed = 0, False
    for i, h in enumerate(st['Crew']):
        c = ac['Bait'] if ('Bait' in ac and i == 0) else (ac['Rest'] if 'Rest' in ac else ac)
        b = skill_bonus(h, c['Skill'])[0] + style_bonus(st)
        face = roll20(st, h, c['Skill'], b, c['Dc'], 'the bait' if ('Bait' in ac and i == 0) else '', lone=True)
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
    got = level_up(st, p['LevelTo'])
    st['Out'] += ['LEVEL %d. %s' % (p['LevelTo'], p['Level'])] + got
    journal(st, p.get('EndJournal') or 'Day one, after midnight. Deep 42 is open behind us. We have the coordinates of Deep 43\'s shaft.')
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
        face = roll20(st, h, sk, b, mr['Dc'], 'to get clear', lone=True)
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


def older(st):
    """What a Prelude kept before 0.9.4 says in another way: a check called Arcana, and nobody's second blow."""
    if isinstance(st.get('Assign'), dict):
        st['Assign'] = {k: 'Breachlore' if v == 'Arcana' else v for k, v in st['Assign'].items()}
    for h in st.get('Crew') or []:
        lv = h.get('Level', 3) if isinstance(h, dict) else 0
        if lv >= 5 and 'Blows' not in h:
            key = h['Name'].split()[0].lower()
            a = own.sheet(h['Own'], lv)['attack'] if h.get('Own') else rules.sheet(key, lv)['attack'] if key in rules.ICONICS else {}
            h['Blows'] = a.get('attacks', 1)
    return st


def load(path):
    """The state from a file. Raises ValueError when it is not one; the caller's running game is never touched."""
    with open(path, encoding='utf-8') as h:
        st = json.load(h)
    if not isinstance(st, dict) or not isinstance(st.get('Screen'), str):
        raise ValueError('That save could not be read: it is not a Prelude.')
    if 'Grow' not in st:                                          # 0.10.0: level 4 came and nobody was asked
        for h in st.get('Crew') or []:
            if h.get('Level', 3) >= 4 and (h.get('Own') or h['Name'].split()[0].lower() in rules.ICONICS):
                h['owed'] = [4]
    for k, v in blank(st.get('Seed', 1)).items():                 # GEM-532: a part an older version did not have yet
        st.setdefault(k, v)
    for h in st.get('Crew') or []:                                # 0.9.6: what the breach gave before this version did nothing; its choices are asked at the next hinge
        gifts.settle(h)
    return older(st)
