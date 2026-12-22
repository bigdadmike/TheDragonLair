"""game.py - the game: state, the story engine (modules of scenes and replies), and one command() for everything.

Modules live in data/modules/*.json. A scene has Text, optional Glow (each visit exposes the party), On (effects
the first time), and Choices. A choice has Text (the full line the player says or does), optional If (when it shows),
then exactly one of: Goto, Check {Skill, Dc, Who: best|you, Pass, Fail}, Fight {Foes, Win, Lose, Flee}, Puzzle {Item,
Then}, Shop, Rest; plus optional Do (effects: give, take, xp, flag, unflag, quest, recruit, heal, rads).
A target is 'scene' in the same module or 'module:scene'. The UI only calls view() and command()."""
import re
import json
import os
import zlib

from . import muts
from . import barter, bill, chargen, dice, fight, gm, pulse, puzzle, rng, rules, scrap, seams, sky, vault, wear

DATA = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'data')
XP = [0, 300, 1000, 2400, 4200, 6500, 9200, 12400, 16000, 20000, 24500, 29500, 35000, 41000, 47500, 54500, 62000, 70000, 78500, 87500]
ASI_LEVELS = (4, 8, 12, 16, 19)
_M = {}
VERSION = 1


def modules():
    if 'm' not in _M:
        _M['m'] = {}
        folder = os.path.join(DATA, 'modules')
        for name in sorted(os.listdir(folder)):
            if name.endswith('.json'):
                with open(os.path.join(folder, name), encoding='utf-8') as h:
                    m = json.load(h)
                _M['m'][m['Id']] = m
    return _M['m']


def new_game(ch, difficulty='normal', seed=None, tutor=True, start='tut:wake'):
    import time
    seed = int(seed if seed is not None else (int(time.time() * 1000) % 2147483646) + 1)
    if not rng.started():
        rng.init(seed)
    state = {'Version': VERSION, 'Seed': rng.state()['Seed'], 'Draws': rng.state()['Draws'], 'Difficulty': difficulty, 'Tutor': bool(tutor),
             'TutorSeen': [], 'Party': [ch], 'Flags': [], 'Quests': {}, 'Module': '', 'Scene': '', 'Day': 1, 'Fight': None, 'Puzzle': None,
             'Shop': None, 'Pending': [], 'Log': [], 'Driving': [], 'Moments': []}
    bill.book(state)                                  # the week's bill counts from day 1 (Gandor G5 section 1)
    lines = goto(state, start)
    state['Log'] += lines
    return state, lines


def you(state):
    return state['Party'][0]


def scene(state):
    if state['Module'] == gm.GM:
        return gm.scenes(state)[state['Scene']]
    return modules()[state['Module']]['Scenes'][state['Scene']]


def encounter_pools():
    """{'region': {mid: [creature ids]}, 'terrain': {terrain: [ids]}} - built from who the writers put where."""
    if 'enc' not in _M:
        path = os.path.join(DATA, 'encounters.json')
        _M['enc'] = {}
        if os.path.exists(path):
            with open(path, encoding='utf-8') as fh:
                _M['enc'] = json.load(fh)
    return _M['enc']


def region_of(target):
    mod = (target or '').split(':')[0]
    m = modules().get(mod) or {}
    return mod if m.get('Tier') is not None else None, int(m.get('Tier', 0) or 0)


def _target(state, t):
    if ':' in t:
        return t.split(':', 1)
    return state['Module'], t


TABLES = [('tamsin', 'At a corner table, Tamsin cleans a crossbow.', 'Tamsin sits with you, cleaning her crossbow and listening to everything.'),
          ('cog', 'Near the fire, a tall machine with one green eye is losing at cards to a child.', 'Near the fire, the child who beat Cog at cards is looking for somebody new to beat.')]


def fmt(state, text):
    for who, before, after in TABLES:                 # who is at the tavern's tables depends on who is with you (hand-play 12-01)
        if any(c['Id'] == who for c in state.get('Party', [])):
            text = text.replace(before, after)
    ch = you(state)
    b = state.get('Bounty') or {}
    two = ch.get('Role') == 'warden'              # the tutorial's first fight is sized to the role (Gandor G5 v1.1)
    return text.replace('{name}', ch['Name']).replace('{they}', ch.get('Pronoun', 'they')).replace(
        '{bounty_name}', b.get('Title', '')).replace('{bounty_text}', b.get('Look', '')).replace(
        '{whelps}', 'two rust-hound whelps' if two else 'a rust-hound whelp').replace('{whelp_them_was}', 'they were' if two else 'it was').replace('{whelp_comes}', 'come' if two else 'comes').replace('{whelp_they}', 'they' if two else 'it').replace('{whelps_cap}', 'The whelps' if two else 'The whelp').replace('{whelp_was_were}', 'were' if two else 'was').replace('{whelp_they_cap}', 'They' if two else 'It').replace('{whelp_s_verb}', '' if two else 's').replace('{whelp_is_are}', 'are' if two else 'is').replace('{whelp_them}', 'them' if two else 'it')


def knots():
    """AF-40: the Glowline Knots a Seam can open at (data\\knots.json; empty until authored)."""
    try:
        with open(os.path.join(DATA, 'knots.json'), encoding='utf-8') as f:
            return json.load(f).get('Knots', [])
    except (OSError, ValueError):
        return []


def new_day(state):
    """AF-40: the ONE place a day turns. Every seventh day the Seams take their week (S17, Gandor G1); their news is
    shown with the command's lines (state['DayNews'], emptied by command())."""
    state['Day'] += 1
    if state['Day'] % 7 == 0 and rules.tune('Seams', 'On', False):   # AF-40: OFF until the shops, pay and Comer places read seams.effects() (steps 3-5)
        lv = max(c['Level'] for c in state['Party']) if state.get('Party') else 1
        state.setdefault('DayNews', []).extend(seams.week_tick(state, state['Day'] // 7, lv, knots()))


def goto(state, target):
    if target == 'road':
        return travel_day(state)
    if target == 'back':
        back = state.pop('ReturnTo', None) or 'hollow:square'
        return ['You make your way back.'] + goto(state, back)
    mod, sc = _target(state, target)
    if mod == gm.GM and state.get('Module') and state['Module'] != gm.GM:
        gm.store(state)['Where'] = (modules().get(state['Module']) or {}).get('Title', '') if state['Module'] != 'road' else 'On the road'
    if mod == gm.GM:
        if sc not in gm.scenes(state):
            return ['The trail goes cold.'] + goto(state, 'road:day' if state.get('Travel') else (state.pop('ReturnTo', None) or 'hollow:square'))
    elif mod not in modules() or sc not in modules()[mod]['Scenes']:
        raise KeyError('no scene %s:%s' % (mod, sc))
    if mod != 'road' and state.get('Travel') and not (mod == gm.GM and sc.startswith('e-')):
        state['Travel'] = None
    moved = mod != state['Module']
    state['Module'], state['Scene'] = mod, sc
    s = scene(state)
    lines = ['']
    if s.get('Act') and (moved or ('seen:%s:%s' % (mod, sc)) not in state['Flags']):
        lines.append('== %s ==' % s['Act'])
    done = s.get('Done')                              # 1.9.42: a room you have finished reads as finished (my 1.9.5 playtest:
    text = done['Text'] if done and done.get('Flag') in state['Flags'] else s.get('Text', [])   # "a case still waits inside")
    lines += [fmt(state, t) for t in text]
    key = 'seen:%s:%s' % (mod, sc)
    if (mod, sc) == ('rain', 'the-end') and key not in state['Flags']:
        lines[1:1] = seams.ending(state)              # AF-40 step 6 (Dexter): the end reads the Seams (S17 4), before "Well done"
    again = key in state['Flags']
    if key not in state['Flags']:
        state['Flags'].append(key)
        if s.get('On'):
            lines += effects(state, s['On'])
    if s.get('Glow') and not (mod == gm.GM and again):
        for c in alive(state):
            lines += rules.expose(state, c, s['Glow'])
        _moment(state, 'rads')
    if s.get('Moment'):
        _moment(state, s['Moment'])
    v = state.get('Vault')
    if v and not (mod == gm.GM and sc.startswith(v['Prefix'])):
        lines += vault.debrief(state)                 # out of the site: what it cost beside what it gave (G5 section 2)
    if at_settlement(state):                          # the week's bill is paid at the gate (Gandor G5 section 1)
        lines += vault.mend(state)
        lines += bill.at_gate(state, roster(state))
    return lines


def at_settlement(state):
    """In a town, on its square or hub: where the bill is paid and the board hangs."""
    return state['Module'] != gm.GM and (state['Scene'].endswith('-hub') or (state['Module'], state['Scene']) == ('hollow', 'square'))


def make_companion(state, r):
    mods = [{'voice': 'speaker'}.get(m, m) for m in (r.get('Modules') or [])]
    mate = chargen.quick(r['Origin'], r['Role'], r['Background'], r['Name'], ident=r['Id'], stock=r.get('Stock', ''), modules=mods or None)
    mate['Level'] = max(1, you(state)['Level'] - 1) if r.get('Region') else you(state)['Level']
    mate['Xp'] = XP[mate['Level'] - 1]
    mate['Hp'] = {'cur': rules.hp_max(mate), 'max': rules.hp_max(mate), 'temp': 0}
    mate['Bot'] = True
    if r.get('Weapon'):                               # the weapon the story gives them (hand-play 12-01: Tamsin's crossbow was a machete)
        chargen.add_item(mate, r['Weapon'], 1)
        mate['Equipped']['weapon'] = r['Weapon']
    if r.get('Bio'):
        mate['Bio'] = r['Bio']
    return mate


def companions():
    if 'c' not in _M:
        path = os.path.join(DATA, 'companions.json')
        _M['c'] = []
        if os.path.exists(path):
            with open(path, encoding='utf-8') as fh:
                _M['c'] = json.load(fh)
    return _M['c']


def roster(state):
    """Companions you have won over who are not in the party now: {id: character}. Region friends appear once their flag is set."""
    ro = state.setdefault('Roster', {})
    inparty = {c['Id'] for c in state['Party']}
    for r in companions():
        if r.get('Flag') in state['Flags'] and r['Id'] not in ro and r['Id'] not in inparty:
            ro[r['Id']] = make_companion(state, r)
    return ro


def make_bounty(state):
    """A repeatable hunt: a quarry fit for the party's level, somewhere a few days out, paid in goods."""
    lv = max(c['Level'] for c in (alive(state) or state['Party']))   # never empty (soak 12-01: a bounty taken with nobody standing)
    cr = [c for c in rules.content()['Creatures'] if c.get('Xp', 0) <= 120 * lv + 100 and c.get('Xp', 0) >= 25 * lv]
    cr = sorted(cr, key=lambda c: -c['Xp'])[:20] or rules.content()['Creatures'][:5]
    q = cr[rng.randint(0, len(cr) - 1)]
    n = max(1, min(4, (60 * lv) // max(25, q['Xp']) or 1))
    terr = sorted(weather()['Terrain'])
    terrain = terr[rng.randint(0, len(terr) - 1)]
    days = rng.randint(1, 3)
    pay = max(10, (q['Xp'] * n) // 8)
    _moment(state, 'bounty')
    state['Bounty'] = {'Foes': [[q['Id'], n]], 'Title': 'WANTED: %s%s, out %s' % ('' if n == 1 else '%d x ' % n, q['Name'], where(terrain)),
                       'Look': q.get('Text', ''), 'Pay': pay, 'Xp': 40 * lv, 'Terrain': terrain}
    lines = ['You pull a notice off the board. %s. Pay: %d scrap, plus a bonus.' % (state['Bounty']['Title'], pay)]
    state['Travel'] = {'To': 'bounty:found', 'Left': days, 'Terrain': terrain, 'Seen': []}
    _moment(state, 'first-travel')
    return lines + travel_day(state)


def weather():
    if 'w' not in _M:
        with open(os.path.join(DATA, 'weather.json'), encoding='utf-8') as h:
            _M['w'] = json.load(h)
    return _M['w']


def where(terrain):
    return {'glass hills': 'through the glass hills', 'rail line': 'along the old rail line', 'river': 'down by the river',
            'ruins': 'through the ruins'}.get(terrain, 'through the ' + terrain)


def travel_day(state):
    """One day on the road: weather, water, maybe an encounter. Arrive when the days run out."""
    tv = state.get('Travel')
    if not tv:
        return goto(state, 'hollow:square')
    if tv['Left'] <= 0:
        state['Travel'] = None
        return ['You arrive.'] + goto(state, tv['To'])
    tv['Left'] -= 1
    new_day(state)
    w = weather()
    sky.apply_next(state)
    lines = ['', '== Day %d on the road ==' % state['Day']]
    l2, need, glow, delta = sky.travel_effects(state, tv['Terrain'])
    lines += l2
    if delta < 0 and tv['Left'] > 0:
        tv['Left'] -= 1
    elif delta > 0:
        tv['Left'] += delta
    _moment(state, 'weather')
    lines += sky.phenomenon(state, tv['Terrain'])
    glow += w['Terrain'].get(tv['Terrain'], {}).get('Glow', 0)
    if glow:
        for c in alive(state):
            lines += rules.expose(state, c, glow)
        _moment(state, 'rads')
    # water: one a day each (more in heat); machines drink none
    for c in alive(state):
        if c['Origin'] == 'machine':
            continue
        have = sum(m['Inventory'].get('Water', 0) for m in alive(state))
        if have >= need:
            effects(state, {'take': {'Water': need}})
        else:
            if have:
                effects(state, {'take': {'Water': have}})
            d, shown = rules.roll_dice('1d4')
            c['Hp']['cur'] = max(1, c['Hp']['cur'] - d)
            lines.append('%s has no water and suffers: %d (%s). HP %d.' % (c['Name'], d, shown, c['Hp']['cur']))
    lines.append('Water left: %d. %s' % (sum(m['Inventory'].get('Water', 0) for m in alive(state)),
                                          'You arrive in the morning.' if tv['Left'] == 0 else '%d more day%s on the road.' % (tv['Left'], '' if tv['Left'] == 1 else 's')))
    # the encounter check (a d20 by terrain), then the night watch
    region, tier = region_of(tv['To'])
    if region is None and tv['To'].startswith('gm:'):
        region, tier = state.get('GM', {}).get('Region'), gm.tier(state)
    gm.set_tier(state, tier)
    store = gm.store(state)
    store['Region'] = region
    hit, l2 = gm.check(state, tv['Terrain'], region)
    lines += l2
    if hit:
        roads = modules().get('road', {}).get('Scenes', {})
        wx = (state.get('Sky') or {}).get('Kind')
        wpool = [k for k, v in roads.items() if wx and v.get('Weather') == wx and k not in state.get('RoadSeen', [])]
        if wpool and rng.randint(1, 3) <= 2:
            k = wpool[rng.randint(0, len(wpool) - 1)]
            tv.setdefault('Seen', []).append(k)
            state.setdefault('RoadSeen', []).append(k)
            return lines + goto(state, 'road:' + k)
        pool = [k for k, v in roads.items() if v.get('Terrain') == tv['Terrain'] and k not in tv.get('Seen', [])]
        if pool and rng.randint(1, 2) == 1:
            k = pool[rng.randint(0, len(pool) - 1)]
            tv.setdefault('Seen', []).append(k)
            state.setdefault('RoadSeen', []).append(k)
            return lines + goto(state, 'road:' + k)
        _moment(state, 'gm-encounter')
        return lines + goto(state, 'gm:' + gm.encounter(state, tv['Terrain'], region, 'road:day'))
    hit, l2 = gm.check(state, tv['Terrain'], region, night=True)
    lines += l2
    if hit:
        _moment(state, 'gm-encounter')
        return lines + goto(state, 'gm:' + gm.encounter(state, tv['Terrain'], region, 'road:day', night=True))
    return lines + goto(state, 'road:day')


def factions():
    if 'f' not in _M:
        path = os.path.join(DATA, 'factions.json')
        _M['f'] = {}
        if os.path.exists(path):
            with open(path, encoding='utf-8') as h:
                _M['f'] = json.load(h)
    return _M['f']


def rep(state, faction):
    return int(state.setdefault('Rep', {}).get(faction, 0))


def rep_name(n):
    return 'Hated' if n <= -3 else ('Disliked' if n < 0 else ('Neutral' if n < 3 else ('Liked' if n < 6 else 'Honored')))


def alive(state):
    return [c for c in state['Party'] if not c.get('Dead')]


def _moment(state, m):
    if m not in state['Moments']:
        state['Moments'].append(m)


def shows(state, choice):
    cond = choice.get('If') or {}
    if 'flag' in cond and cond['flag'] not in state['Flags']:
        return False
    if 'flag2' in cond and cond['flag2'] not in state['Flags']:
        return False
    if 'noflag' in cond and cond['noflag'] in state['Flags']:
        return False
    if any(f in state['Flags'] for f in cond.get('noflags', [])):
        return False
    if 'item' in cond and sum(c['Inventory'].get(cond['item'], 0) for c in alive(state)) < max(1, int(cond.get('count', 1))):
        return False                              # 'count': the party must carry that many between them (default: one)
    if 'role' in cond and not any(c['Role'] == cond['role'] for c in alive(state)):
        return False
    if 'origin' in cond and not any(c['Origin'] == cond['origin'] for c in alive(state)):
        return False
    if 'quest' in cond and state['Quests'].get(cond['quest'], '') != cond.get('state', 'open'):
        return False
    if 'noquest' in cond and state['Quests'].get(cond['noquest']) == 'done':
        return False
    if 'rep' in cond and rep(state, cond['rep']) < int(cond.get('min', 3)):
        return False
    if 'mutation' in cond and not mut_who(state, cond['mutation']):
        return False                              # somebody carries one of these mutations (Doc 1.9.6: replies of the Changed's own)
    if 'settled' in cond and (state.get('JoinedDay') or {}).get(cond['settled'], 0) >= state['Day']:
        return False                              # a companion's own story waits a day after they join (hand-play 12-01)
    if 'rads' in cond and not any(int(c.get('Rads', 0)) > 0 for c in alive(state)):
        return False                              # somebody in the party carries rads
    if 'bv' in cond and barter.wealth(state) < int(cond['bv']):
        return False                              # the party can pay that much in goods
    if 'nobv' in cond and barter.wealth(state) >= int(cond['nobv']):
        return False
    if 'dead' in cond and not any(c.get('Dead') for c in state['Party']):
        return False
    if 'partyless' in cond and len(state['Party']) >= int(cond['partyless']):
        return False
    if 'partymin' in cond and len(alive(state)) < int(cond['partymin']):
        return False
    return True


_QN = {}


def quest_title(q):
    """A quest's name as a person writes it: the module's own title when one matches ("Kessler's Door", not "Kesslers Door")."""
    if '_qnames' not in _QN:
        try:
            with open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'data', 'quest_names.json'), encoding='utf-8') as h:
                _QN['_qnames'] = json.load(h)
        except (OSError, ValueError):
            _QN['_qnames'] = {}
    if q in _QN['_qnames']:
        return _QN['_qnames'][q]
    if q.startswith('adv-'):                          # an adventure: its module's title ("Voices in the Static"), else the words
        words = q[4:].split('-')
        for m in modules().values():
            t = re.sub(r'^(Side quest|Adventure): ', '', m.get('Title', ''))
            if t and all(w in t.lower() for w in words):
                return t
        return q[4:].replace('-', ' ').title().replace("'S", "'s")
    if q.endswith('-deep') and q[:-5] in modules():
        town = modules()[q[:-5]].get('Town') or modules()[q[:-5]].get('Title', '')
        return 'The Deep Place at %s' % town
    base = q[:-len('-main')] if q.endswith('-main') else ''
    if base and base in modules():                    # a region's own story is called by its module's title ("The Drowned Mall")
        return modules()[base].get('Title', q)
    key = re.sub('[^a-z]', '', q.lower())
    for m in modules().values():
        t = re.sub(r'^(Side quest|Adventure): ', '', m.get('Title', ''))
        if t and re.sub('[^a-z]', '', t.lower()) == key:
            return t
    return q.replace('-', ' ').title()


def mut_who(state, ids):
    """(the member, the mutation's name) for the first one standing who carries one of these mutation ids, else None."""
    ids = [ids] if isinstance(ids, str) else ids
    for c in alive(state):
        for m in c.get('Mutations', []):
            if m in ids:
                x = rules.get('Mutations', m)
                return c, x['Name'] if x else m
    return None


def took_line(what, asked, taken):
    """The log's line for something handed over: what really left the packs (Dexter 2026-11-30: the toll said ten
    water and the log said '- Water')."""
    if taken >= asked:
        return '- %s%s' % (what, '' if asked == 1 else ' x%d' % asked)
    if taken == 0:
        return '- %s: you had none to give%s.' % (what, '' if asked == 1 else ' (%d asked)' % asked)
    return '- %s x%d: all you had (%d asked).' % (what, taken, asked)


def _scrap_start(state, what):
    """1.9.56: a game of Scrap Pile. what: {'stake': n} against the dice player (one game a day), or {'companion': True}."""
    if what.get('companion'):
        mates = [c for c in alive(state) if c is not you(state)]
        if not mates:
            return ['Nobody with you to play. The dice player at the bar raises an eyebrow.']
        who = mates[0]
        st = state.setdefault('Stats', {}).setdefault('ScrapWith', {})
        st[who['Name']] = st.get(who['Name'], 0) + 1                      # time together (G9)
        state['Scrap'] = scrap.new_game(0, who['Name'])
    else:
        if state.get('ScrapDay') == state['Day']:
            return ['The dice player has had enough of you for one day. "Tomorrow."']
        state['ScrapDay'] = state['Day']
        state['Scrap'] = scrap.new_game(int(what.get('stake', 1)), 'the dice player at the bar')
    return scrap.board(state['Scrap'])


# ---------------------------------------------------------------- a story reward is paid once (1.9.66, GEM-508)
GAINS = ('xp', 'give', 'artifact')
BY_CHANCE = ('ruins', 'life', 'road', 'season', 'bounty')       # whole modules drawn at random, a day at a time
HAD = '(You have already had what there was to have here.)'


def leads(choice):
    """The scenes a reply can lead to."""
    ck, fg = choice.get('Check') or {}, choice.get('Fight') or {}
    pz = choice.get('Puzzle') or {}
    return [t for t in (choice.get('Goto'), ck.get('Pass'), ck.get('Fail'), fg.get('Win'), fg.get('Flee'), fg.get('Talk'), pz.get('Then')) if t]


def _walked():
    """The '-ev-' scenes you can simply walk to from a town's own replies, with no luck and no day in it."""
    if 'walked' not in _M:
        found = set()
        for mid, m in modules().items():
            todo = [t for sid, s in m['Scenes'].items() if '-ev-' not in sid for c in s.get('Choices', []) for t in leads(c)]
            while todo:
                t = todo.pop()
                mod, sid = t.split(':', 1) if ':' in t else (mid, t)
                if '-ev-' not in sid or (mod, sid) in found or sid not in (modules().get(mod) or {}).get('Scenes', {}):
                    continue
                found.add((mod, sid))
                todo += ['%s:%s' % (mod, x) if ':' not in x else x for c in modules()[mod]['Scenes'][sid].get('Choices', []) for x in leads(c)]
        _M['walked'] = found
    return _M['walked']


def by_chance(module, scene_id):
    """A scene that comes up by the luck of the day, and costs the day: it may pay again on another day."""
    return module in BY_CHANCE or ('-ev-' in scene_id and (module, scene_id) not in _walked())


def pays(do):
    """Does this give the party something it could come back for?"""
    return bool(do) and (any(do.get(k) for k in GAINS) or any(int(n) > 0 for n in (do.get('rep') or {}).values()))


def first_time(state, module, scene_id, choice, part, do):
    """What a reply does, less what it has already paid. A reward in the story is paid once a save; one that comes by chance,
    once a day; the rest of the reply (flags, quests, a wound, the way on) works every time.
    part: 'Do', 'PassDo', 'FailDo' or 'WinDo'. A trade (take and give) that is done is not done again: nothing is taken."""
    if not pays(do):
        return do
    if module == gm.GM:                                         # a made-up place: it lives in the save, so its reply carries the mark
        if do.get('take'):
            return do                                           # a town's standing trade: scrap for water, scrap for a charged cell
        had = choice.setdefault('Had', {})
    else:
        had = state.setdefault('Had', {}).setdefault('%s:%s' % (module, scene_id), {})
    prize = json.dumps({k: do[k] for k in GAINS + ('rep',) if do.get(k)}, sort_keys=True)     # two replies of one scene with one prize
    key = '%s-%08x' % (part, zlib.crc32(prize.encode('utf-8')))                                # are one reward told two ways
    if key not in had or (by_chance(module, scene_id) and had[key] != state['Day']):
        had[key] = state['Day']
        return do
    return dict({k: v for k, v in do.items() if k not in GAINS + ('rep', 'take', 'take_half')}, had=1)


def effects(state, do):
    lines = []
    ch = you(state)
    if do.get('scrap'):
        lines += _scrap_start(state, do['scrap'])
    if do.get('had'):
        lines.append(HAD)
    vault.took(state, do.get('give'))
    for k, q in (do.get('give') or {}).items():
        chargen.add_item(ch, k, q)
        lines.append('+ %s%s' % (k, '' if q == 1 else ' x%d' % q))
        if rules.item(k) and rules.item(k)['Kind'] == 'unknown':
            _moment(state, 'unknown-tech')
        _moment(state, 'first-loot')
    if do.get('take_half'):                      # a price of half of what the party carries, rounded up (Gandor G5: the toll)
        have = sum(c['Inventory'].get(do['take_half'], 0) for c in alive(state))
        do = dict(do, take=dict(do.get('take') or {}, **{do['take_half']: (have + 1) // 2}))
    for k, q in (do.get('take') or {}).items():
        asked = q
        for c in alive(state):
            n = min(q, c['Inventory'].get(k, 0))
            if n:
                c['Inventory'][k] -= n
                q -= n
                if c['Inventory'][k] <= 0:
                    del c['Inventory'][k]
        lines.append(took_line(k, asked, asked - q))
    if do.get('xp'):
        for c in alive(state):
            c['Xp'] = c.get('Xp', 0) + int(do['xp'])
        lines.append(('+%d XP each.' if len(alive(state)) > 1 else '+%d XP.') % int(do['xp']))
    for f in ([do['flag']] if isinstance(do.get('flag'), str) else do.get('flag') or []):
        if f not in state['Flags']:
            state['Flags'].append(f)
            if f.endswith('-joined'):
                state.setdefault('JoinedDay', {})[f[:-len('-joined')]] = state['Day']
    for f in ([do['unflag']] if isinstance(do.get('unflag'), str) else do.get('unflag') or []):
        if f in state['Flags']:
            state['Flags'].remove(f)
    for q, st in (do.get('quest') or {}).items():
        old = state['Quests'].get(q)
        state['Quests'][q] = st
        lines.append('QUEST %s: %s' % ('NEW' if old is None else st.upper(), quest_title(q)))
        if st == 'done' and old != 'done':
            pulse.quest_done(state, q)
    if do.get('recruit'):
        r = do['recruit']
        if not any(c['Id'] == r['Id'] for c in state['Party']) and r['Id'] not in state.get('Roster', {}):
            mate = make_companion(state, r)
            if len(state['Party']) < 3:
                state['Party'].append(mate)
                lines.append('%s joins the party. (%s)' % (mate['Name'], chargen.summary(mate)))
            else:
                state.setdefault('Roster', {})[mate['Id']] = mate
                lines.append('%s will travel with you, but your party is full: they wait for you in the Hollow (Companions, Ctrl+P).' % mate['Name'])
            _moment(state, 'party')
    for f, n in (do.get('rep') or {}).items():
        old = rep_name(rep(state, f))
        state['Rep'][f] = rep(state, f) + int(n)
        new = rep_name(state['Rep'][f])
        lines.append('Your standing with %s goes %s%s.' % (re.sub('^The ', 'the ', factions().get(f, {}).get('Name', f)), 'up' if n > 0 else 'down', (': now %s' % new) if new != old else ''))   # one form for "the League" and "the Seed-Keepers" alike
        _moment(state, 'faction')
    if do.get('bountypay') and state.get('Bounty'):
        b = state.pop('Bounty')
        b['Pay'] = seams.pay(state, b['Pay'])                # AF-40 step 3 (G1): the Comers' places cut work pay
        chargen.add_item(ch, 'Scrap', b['Pay'])
        for c in alive(state):
            c['Xp'] = c.get('Xp', 0) + b['Xp']
        state['BountiesDone'] = state.get('BountiesDone', 0) + 1
        lines.append('The board-keeper counts out %d scrap and %d XP each. Bounties done: %d.' % (b['Pay'], b['Xp'], state['BountiesDone']))
        if rng.randint(1, 4) == 1:
            do = dict(do, artifact=1)
            lines.append('Tucked in with the pay: something nobody else could work out.')
    if do.get('notoriety'):
        state['Notoriety'] = state.get('Notoriety', 0) + int(do['notoriety'])
        lines.append('Word of this will get around. (Notoriety %d: travellers and towns will be warier of you.)' % state['Notoriety'])
    if do.get('bountydrop'):
        state.pop('Bounty', None)
    if do.get('artifact'):
        pool = [it['Id'] for it in rules.content()['Items'] if it['Kind'] == 'unknown']
        for _ in range(int(do['artifact'])):
            k = pool[rng.randint(0, len(pool) - 1)]
            chargen.add_item(ch, k, 1)
            vault.took(state, {k: 1})             # the debrief counts the devices too (hand-play 12-01)
            lines.append('+ %s (an Old World device: work out what it is from the replies, or at a rest)' % k)
        _moment(state, 'unknown-tech')
    if do.get('hp'):
        n = int(do['hp'])
        for c in alive(state):
            if n < 0:
                c['Hp']['cur'] = max(1, c['Hp']['cur'] + n)
            else:
                c['Hp']['cur'] = min(c['Hp']['max'], c['Hp']['cur'] + n)
        who = alive(state)
        if len(who) == 1:                         # one alone is not "everyone ... each" (hand-play 12-01, as the +XP line in 1.9.3)
            lines.append('%s %s %d HP.' % (who[0]['Name'], 'loses' if n < 0 else 'gains', abs(n)))
        else:
            lines.append('%s %d HP each.' % ('Everyone loses' if n < 0 else 'Everyone gains', abs(n)))
    if do.get('pay'):                             # G5 3: a price in bv, paid from goods, cheapest first, water last
        taken = barter._pay(state, int(do['pay']))
        lines.append('(Paid: %s.)' % (', '.join('%d %s' % (q, k) for k, q in taken.items()) or 'nothing'))
    if do.get('revive'):
        dead = [c for c in state['Party'] if c.get('Dead')]
        if dead and barter.wealth(state) >= int(do['revive']):
            taken = barter._pay(state, int(do['revive']))
            c = dead[0]
            c.pop('Dead', None)
            c['DeathSaves'] = {'s': 0, 'f': 0}
            c['Hp']['cur'] = c['Hp']['max']
            lines.append('%s opens their eyes. (Paid: %s.)' % (c['Name'], ', '.join('%d %s' % (q, k) for k, q in taken.items())))
        elif dead:
            lines.append('"Twenty in goods," says the Doc. "I\'m kind, not free." You don\'t have enough.')
    if do.get('heal'):
        for c in alive(state):
            c['Hp']['cur'] = c['Hp']['max']
    if do.get('rads'):
        for c in alive(state):
            rules.rads_down(c, -int(do['rads']) if int(do['rads']) < 0 else 0)
    lines += level_check(state)
    return lines


def level_check(state):
    lines = []
    for c in alive(state):
        while c['Level'] < 20 and c.get('Xp', 0) >= XP[c['Level']]:
            old_max = c['Hp']['max']
            c['Level'] += 1
            c['Hp']['max'] = rules.hp_max(c)
            c['Hp']['cur'] += c['Hp']['max'] - old_max
            lines.append('LEVEL UP: %s is level %d (HP %d).' % (c['Name'], c['Level'], c['Hp']['max']))
            _moment(state, 'level-up')
            if c['Level'] in ASI_LEVELS:
                if c.get('Bot'):
                    key = rules.get('Roles', c['Role'])['Key'][0]
                    c.setdefault('AbilBonus', {})[key] = c['AbilBonus'].get(key, 0) + 2
                    lines.append('%s: +2 %s.' % (c['Name'], key))
                else:
                    state['Pending'].append({'Kind': 'asi', 'Who': c['Id']})
    for cid in state.pop('PendingMutation', []) if state.get('PendingMutation') else []:
        state['Pending'].append({'Kind': 'mutate', 'Who': cid})
    return lines


def rest(state, long=True):
    lines = []
    for c in state['Party']:
        if c.get('Dead'):
            continue
        c['Hp']['cur'] = c['Hp']['max'] if long else min(c['Hp']['max'], c['Hp']['cur'] + c['Hp']['max'] // 2)
        c['Uses'] = {}
        c.pop('WindUsed', None)
        c.pop('Stable', None)
        c['DeathSaves'] = {'s': 0, 'f': 0}
        if c['Role'] == 'psion':
            c['Psi'] = c['Level'] + rules.amod(c, 'WIS')
        if c['Origin'] == 'machine' and long:
            if c['Inventory'].get('Power cell', 0) > 0:
                c['Inventory']['Power cell'] -= 1
                c.pop('NoCell', None)
            else:
                c['NoCell'] = True
                lines.append('%s has no power cell: Sick 1 until one is found.' % c['Name'])
    if long:
        new_day(state)
        lines.insert(0, 'You rest through the night. Day %d. HP and powers restored.' % state['Day'])
        _moment(state, 'save')
    else:
        lines.insert(0, 'A short rest: half your HP back, powers restored.')
    return lines


# ---------------------------------------------------------------- what the player sees and can do

def mode(state):
    if state['Pending']:
        return state['Pending'][0]['Kind']
    if state.get('Fight') and state['Fight']['Status'] == 'on':
        return 'fight'
    if state.get('Puzzle') and state['Puzzle']['Status'] == 'on':
        return 'puzzle'
    if state.get('Shop'):
        return 'shop'
    if state.get('Scrap'):
        return 'scrap'                                # 1.9.56: a game of Scrap Pile at the tavern
    return 'story'


def options(state):
    """[(label, command)] - the reply list."""
    m = mode(state)
    if m == 'asi':
        c = _member(state, state['Pending'][0]['Who'])
        key = rules.get('Roles', c['Role'])['Key']
        return [('+2 %s (your role\'s key ability)' % k, 'asi %s' % k) for k in key] + [('+1 CON and +1 %s' % key[0], 'asi CON+%s' % key[0]), ('Roll a new mutation instead', 'asi mutate')]
    if m == 'mutate':
        return [('Feel the change take hold (roll a mutation)', 'mutate')]
    if m == 'fight':
        who = fight.member(state, fight.current(state))
        if who is not None and who.get('Bot') and who['Id'] not in state['Driving']:
            return [('(%s is acting...)' % who['Name'], 'bot')]
        return fight.options(state)
    if m == 'puzzle':
        p = state['Puzzle']                       # every move is a numbered reply, so it plays by key and by ear (Gandor Ashfall 3)
        picks = p.get('Picks') or []
        if len(picks) < puzzle.LENGTH:
            out = [('%s (place %d)' % (s, len(picks) + 1), 'pick %s' % s) for s in puzzle.SYMBOLS]
            out += [('Take back the %s' % picks[-1], 'unpick')] if picks else [('Hear the board again', 'board')]
        else:
            out = [('Try it: %s' % ', '.join(picks), 'try'), ('Take back the %s' % picks[-1], 'unpick'), ('Clear the pick and start again', 'clear'),
                   ('Hear the board again', 'board')]
        if puzzle.can_study(p):
            out.append(('Study it first (Tech or Lore, DC %d): may reveal a symbol' % puzzle.study_dc(p), 'hint') if not puzzle.study_costs_an_hour(p) else
                       ('Study it again: %s (Tech or Lore, DC %d)' % (hour_price(state, _member(state, p['Who'])), puzzle.study_dc(p)), 'hint'))
        out.append(('Give up for now', 'giveup'))
        return out
    if m == 'scrap':
        return scrap.options(state['Scrap'])
    if m == 'shop':
        sh = barter.shops()[state['Shop']['Id']]
        out = []
        for k in sh['Stock']:
            out.append(('Buy %s (%d bv)' % (k, barter.price_buy(state, k)), 'buy %s' % k.replace(' ', '_')))
        for k, q in sorted(you(state)['Inventory'].items()):
            it = rules.item(k)
            if it and it['Kind'] not in ('goods',) and k not in [w for w in you(state)['Equipped'].values()]:
                out.append(('Sell %s (%d scrap)' % (k, barter.price_sell(state, k)), 'sell %s' % k.replace(' ', '_')))
        out.append(('Done trading', 'leave'))
        return out
    s = scene(state)
    if s.get('VaultCost'):                            # the threshold of an Old World site: the door's price is the only reply (G5 section 2)
        return vault.options(state, s['VaultCost']['Era']) + ([('Not today. Turn back and leave it.', 'vault leave')] if s['VaultCost'].get('Out') else [])
    out = []
    kept = not (state['Scene'].endswith('-hub') and seams.comer_holds(state, state['Module'], knots()))   # AF-40: no keeper in a Comer's place
    for i, c in enumerate(s.get('Choices', [])):
        if not shows(state, c) or (c.get('Shop') and not kept):
            continue
        label = fmt(state, c['Text'])
        cond = c.get('If') or {}
        for key, field in (('role', 'Role'), ('origin', 'Origin')):
            if cond.get(key) and you(state).get(field) != cond[key]:    # a reply a companion opens says whose it is (hand-play 12-01)
                mate = next((m for m in alive(state) if m.get(field) == cond[key]), None)
                if mate:
                    label += '  (%s)' % mate['Name']
            elif cond.get(key):                       # and a role's or an origin's own reply says so, like a mutation's (1.9.7)
                kind = 'Origins' if key == 'origin' else 'Roles'
                label += '  (%s: %s)' % (you(state)['Name'], (rules.get(kind, cond[key]) or {}).get('Name', cond[key].capitalize()))
        if (c.get('If') or {}).get('mutation'):
            mw = mut_who(state, c['If']['mutation'])
            label += '  (%s: %s)' % (mw[0]['Name'], mw[1])
        nq = (c.get('If') or {}).get('noquest')
        if nq and state['Quests'].get(nq) == 'open':
            label += '  (pick it up again)'
        if c.get('Check'):
            ck = c['Check']
            who = _checker(state, ck, c.get('If'))
            parts = rules.skill_parts(who, ck['Skill']) if ck['Skill'] not in rules.ABIL else [(rules.amod(who, ck['Skill']), ck['Skill'])]
            adv = ck['Skill'] not in rules.ABIL and rules.has_adv(who, ck['Skill'])
            label += '  [%s %s DC %d, %d%%%s]' % (who['Name'], ck['Skill'], int(ck['Dc']) + rules.difficulty_dc(state),
                                               dice.odds_adv(parts, int(ck['Dc']) + rules.difficulty_dc(state), 1 if adv else 0),
                                               (', advantage: ' + ' and '.join(rules.adv_from(who, ck['Skill']))) if adv else '')
        if c.get('Fight'):
            extra = []
            if c['Fight'].get('Allies') and not rng.is_pushed():      # built on a side stream: looking at a button never moves the dice
                rng.push(4242)
                try:
                    extra = [make_companion(state, r) for r in c['Fight']['Allies'] if not any(m['Id'] == r['Id'] for m in state['Party'])]
                finally:
                    rng.pop()
            state['Party'] += extra                   # the odds count a story ally who will fight beside you
            try:
                words, odds = fight.preview(state, _fight_foes(state, c['Fight']), ambush=bool(c['Fight'].get('Ambush')))
            finally:
                state['Party'] = [m for m in state['Party'] if m not in extra]
            label += '  [FIGHT] ' + words + fight.VERDICT_WORDS[odds] if words else '  [FIGHT]'
            if c['Fight'].get('Allies'):
                label += ' %s fights beside you.' % ' and '.join(r['Name'] for r in c['Fight']['Allies'])
        said = _glow_ahead(state, c)
        if said:
            label += '  ' + said
        if c.get('Search'):
            label += '  [SEARCH: DC 10 / 13 / 16 / 19, %+d for the state of the place]' % int(c['Search'].get('Mod', 0))
        out.append((label, 'choose %d' % i))
    out += _mutation_reply(state, s)
    out = _roads_first(state, out)
    if not out:
        # safety net: never leave the player with nothing to do
        out.append(('Move on.', 'fallback'))
    if (state['Module'], state['Scene']) == ('road', 'day') and state.get('Travel') and ('forage-day-%d' % state['Day']) not in state['Flags']:
        out.append(('Hunt before you sleep (Survival: meat and maybe water, but the hunted bite back)', 'gm forage hunt'))
        out.append(('Gather plants and look for water (Survival: safer, less food)', 'gm forage gather'))
    if (state['Module'], state['Scene']) == ('road', 'day') and state.get('Travel') and ('sky-day-%d' % state['Day']) not in state['Flags']:
        out.append(('Read the sky for tomorrow\'s weather (Survival)', 'gm sky'))
    if (state['Module'], state['Scene']) == ('road', 'day') and state.get('Travel') and 'weather-key' in state['Flags'] and ('call-day-%d' % state['Day']) not in state['Flags']:
        for k in sky.CALLABLE:
            out.append(('Call tomorrow\'s weather on the weather-mind band: %s' % sky.WEATHER[k]['Name'], 'gm call %s' % k))
    if at_settlement(state):                          # an open bill: the player may name a thing to pay with (Gandor G5 section 1)
        for item_id, value, c in bill.can_pay_with(state)[:4]:
            out.append(('Pay the bill with %s (%s bv against %s owed; no change given)' % (item_id, bill._bv(value), bill._bv(bill.book(state)['Owed'])), 'paybill %s' % item_id.replace(' ', '_')))
    if state['Module'] != gm.GM and (state['Scene'].endswith('-hub') or (state['Module'], state['Scene']) == ('hollow', 'square')):
        tn = pulse.towns().get('hollow' if state['Module'] == 'hollow' else state['Module'])
        flag = ''
        if tn:
            t = pulse.tick(state, 'hollow' if state['Module'] == 'hollow' else state['Module'])
            flag = '  (CRISIS: the town needs help)' if t.get('Crisis') else ('  (warning signs)' if pulse.warning(t) else '')
        leads = sum(1 for j in gm.store(state)['Jobs'].values() if state['Quests'].get(j['Quest']) == 'open' and j.get('Source'))
        for l, c in seams.replies(state, state['Module'], knots(), barter.wealth(state)):   # AF-40 step 4 (Dexter): the three closings, stand-in words; shown even when the bill shuts the board (hand-play 12-09)
            if c.startswith('seam price'):                 # say what it takes: no change is given (hand-play 12-09)
                l += '  (It would take %s.)' % ', '.join('%d %s' % (q, k) for k, q in sorted(barter.would_take(state, seams.COMER_PRICE_BV).items()))
            out.append((l, c))
        comer = seams.comer_holds(state, state['Module'], knots())
        if comer:                                        # AF-40 (Dexter, S17 2 at 6): a Comer's place has no board and no keeper
            out.append(('(No board here now. A Comer holds %s, and nobody keeps it.)' % comer, 'seam comer'))
        elif bill.board_shut(state):
            out.append(('(The town\'s board is shut to you until the bill is paid: %s bv.)' % bill._bv(bill.book(state)['Owed']), 'bill'))
        else:
            out.append(('AROUND TOWN: the day\'s talk, odd jobs, how the town is doing, ruins nearby%s%s' % (flag, ('  (%d rumour%s to follow up)' % (leads, '' if leads == 1 else 's')) if leads else ''), 'gm around'))
    devs = []
    for c in alive(state):
        for k in sorted(x for x, q in c['Inventory'].items() if q > 0 and (rules.item(x) or {}).get('Kind') == 'unknown'):
            if c['Inventory'].get(k) and not s.get('Choices') is None and puzzle.can_open(state, k):
                devs.append(('Work out the %s (%s carries it)' % (k.lower(), c['Name']), 'puzzle %s %s' % (k.replace(' ', '_'), c['Id'])))
    quiet = state['Module'] in (gm.GM, 'road') or state['Scene'].endswith('-hub') or (state['Module'], state['Scene']) == ('hollow', 'square')
    keep = 2 if quiet else (1 if state['Module'] == 'tut' else 0)   # 1.9.12: six device lines buried the replies; two in town, camp, road
    # (and 1.9.38: one in the tutorial, which teaches the device where you find it)
    # 1.9.38 (Dexter E1 #5, BACKLOG-Ashfall): none inside a story scene at all - "Work out the humming cylinder" read as a road
    # between the highway and the back roads. Devices wait for a quiet place: a town, the road, camp.
    out.extend(devs[:keep])
    if keep and len(devs) > keep:
        out[-1] = (out[-1][0] + '  (%d more device%s after this)' % (len(devs) - keep, '' if len(devs) - keep == 1 else 's'), out[-1][1])
    return out


_ROAD = re.compile(r'Recommended levels (\d+)-(\d+)')


def _roads_first(state, out):
    """The gate board leads with roads you can live on (Dexter, E1): nearest to the party's level first, and a plain word on the ones
    that are far beyond it. Only the road lines move, and only among their own places on the list."""
    spots = [i for i, (label, _) in enumerate(out) if _ROAD.search(label)]
    if len(spots) < 2:
        return out
    level = max(c['Level'] for c in alive(state)) if alive(state) else 1

    def key(item):
        lo, hi = (int(x) for x in _ROAD.search(item[0]).groups())
        return (0 if lo <= level <= hi else 1, abs(lo - level), lo)
    roads = sorted((out[i] for i in spots), key=key)
    for i, (label, cmd) in zip(spots, roads):
        lo = int(_ROAD.search(label).group(1))
        out[i] = (label + ('  FAR BEYOND YOU.' if lo > level + 2 else ''), cmd)
    return out


def _member(state, ident):
    return next((c for c in state['Party'] if c['Id'] == ident), None)


TALK_SAID = ('Persuade', 'Intimidate')   # AF-60: the talk skills whose pass may lead into a scene a fight also reaches
SAID = {   # skill -> (what a success feels like, what a failure feels like), for checks whose pass and fail go to the same scene
    'Tech': ('You see how it was done, and how to use that.', 'Whatever it was telling you, you missed it.'),
    'Perception': ('You catch it: the detail everyone else walked past.', 'You look, and look, and it does not give itself up.'),
    'Lore': ('Something you once heard clicks into place.', 'It means something. You just do not know what.'),
    'Persuade': ('They hear you. It shows in their shoulders.', 'They hear you out, and believe about half of it.'),
    'Intimidate': ('They step back before they decide to.', 'They do not scare. They remember your face instead.'),
    'Stealth': ('Nobody saw you. You are almost sure of it.', 'Somebody saw something. Not you, quite. Not yet.'),
    'Athletics': ('Your body does exactly what you asked of it.', 'It costs more effort than it should, and you feel it.'),
    'Survival': ('The land tells you what it knows.', 'The land keeps its secrets this time.'),
    'Scavenge': ('Your hands find the good stuff first.', 'Junk, mostly. The good stuff is somewhere you did not look.'),
    'Beastcraft': ('The animal decides you are all right.', 'The animal does not like you. It is not personal.'),
    'Medicine': ('Your hands know what to do.', 'You do what you can. It is less than you hoped.'),
    'Driving': ('The wheels go where you point them.', 'You get there, but the machine fought you the whole way.'),
}


def _mutation_reply(state, s):
    """One reply of a mutation's own on a scene that asks for a skill check (muts.py)."""
    if any((c.get('If') or {}).get('mutation') and shows(state, c) for c in s.get('Choices', [])):
        return []                                     # the scene already has a written reply of a mutation's own
    for i, c in enumerate(s.get('Choices', [])):
        ck = c.get('Check')
        if not ck or not shows(state, c) or c.get('If', {}).get('mutation') or ck['Skill'] in rules.ABIL:
            continue
        w = muts.way(state, ck['Skill'], alive(state), c['Text'] + ' ' + ck.get('What', ''), ' '.join(s.get('Text', [])))
        if not w:
            continue
        who, name, text = w
        text = _it_or_them(state, c['Text'], text)
        best = _checker(state, ck, c.get('If'))
        base_dc = int(ck['Dc']) + rules.difficulty_dc(state)
        if dice.odds_adv(rules.skill_parts(best, ck['Skill']), base_dc, 1 if rules.has_adv(best, ck['Skill']) else 0) >= 85:
            continue                                  # nothing to gain on a roll that already nearly always works (keeps the screen short)
        dc = int(ck['Dc']) - muts.EASIER + rules.difficulty_dc(state)
        parts = rules.skill_parts(who, ck['Skill'])
        adv = rules.has_adv(who, ck['Skill'])
        return [('%s.  (%s: %s)  [%s %s DC %d, %d%%]' % (text, who['Name'], name, who['Name'], ck['Skill'], dc, dice.odds_adv(parts, dc, 1 if adv else 0)),
                 'choose %d mut' % i)]
    return []


def _checker(state, ck, cond=None):
    """Who rolls: the best at the skill, but on a reply only a Psion (or a beast, or a mutation) opens, one of them
    (hand-play 12-01: "Listen to their thoughts" was rolled by Cog the machine)."""
    if ck.get('Who') == 'you':
        return you(state)
    if ck.get('Who'):
        named = next((c for c in alive(state) if c['Id'] == ck['Who']), None)
        if named:
            return named
    cond = cond or {}
    pool = [c for c in alive(state) if (not cond.get('role') or c.get('Role') == cond['role']) and (not cond.get('origin') or c.get('Origin') == cond['origin'])
            and (not cond.get('mutation') or any(m in ([cond['mutation']] if isinstance(cond['mutation'], str) else cond['mutation']) for m in c.get('Mutations', [])))]
    best, score = (pool or [you(state)])[0], -99
    for c in pool or alive(state):
        if c['Hp']['cur'] <= 0:
            continue
        parts = rules.skill_parts(c, ck['Skill']) if ck['Skill'] not in rules.ABIL else [(rules.amod(c, ck['Skill']), ck['Skill'])]
        t = dice.total(0, parts)
        if t > score:
            best, score = c, t
    return best


def _it_or_them(state, reply, text):
    """1.9.52 (Dexter 10:24): a mutation's or an origin's way says "it"; when the reply it stands in for is about more than
    one ("Toss them your jerky"), it says "them"."""
    import re as _re
    if _re.search(r'\bthem\b', fmt(state, reply)):
        text = _re.sub(r'\bits\b', 'their', _re.sub(r'\bit\b', 'them', text))
    return text


def command(state, cmd):
    lines = _command(state, cmd)
    if state.get('Party') and not alive(state) and not state.get('Fight') and mode(state) != 'fight':
        # nobody standing outside a fight (a lead who died with a companion beside them, and the companion gone):
        # the Hollow's clinic brings the lead back, as it does a party that falls together (soak 12-01)
        lead = state['Party'][0]
        lead.pop('Dead', None)
        lead['DeathSaves'] = {'s': 0, 'f': 0}
        lead['Hp']['cur'] = max(1, lead['Hp']['cur'])
        lines += ['', 'Somebody finds you, and somebody carries you, and you wake in the Hollow\'s clinic with Doc Sallow frowning down.'] + goto(state, 'hollow:clinic')
    pulse.settle(state)
    lines += gm.connections(state)
    lines += state.pop('DayNews', [])                   # AF-40: a Seam's week, when a day turned in this command
    state['Log'] += lines
    state['Log'] = state['Log'][-600:]
    st = rng.state()
    state['Seed'], state['Draws'] = st['Seed'], st['Draws']
    return lines


def _command(state, cmd):
    w = cmd.split()
    if not w:
        return []
    verb = w[0]
    m = mode(state)
    if m == 'asi' and verb == 'asi':
        pend = state['Pending'].pop(0)
        c = _member(state, pend['Who'])
        if w[1] == 'mutate':
            state['Pending'].insert(0, {'Kind': 'mutate', 'Who': c['Id']})
            return ['%s reaches for the Glow instead.' % c['Name']]
        b = c.setdefault('AbilBonus', {})
        if '+' in w[1]:
            for k in w[1].split('+'):
                b[k] = b.get(k, 0) + 1
        else:
            b[w[1]] = b.get(w[1], 0) + 2
        c['Hp']['max'] = rules.hp_max(c)
        return ['%s grows stronger: %s.' % (c['Name'], w[1].replace('+', ' +1, ') + (' +2' if '+' not in w[1] else ' +1'))]
    if m == 'mutate' and verb == 'mutate':
        pend = state['Pending'].pop(0)
        c = _member(state, pend['Who'])
        kind = 'physical' if rng.randint(1, 2) == 1 else 'mental'
        mm, r = chargen._roll_one(kind, c['Mutations'])
        c['Mutations'].append(mm['Id'])
        c['Hp']['max'] = rules.hp_max(c)
        _moment(state, 'mutate')
        return ['[ROLL] New %s mutation: d40 %d = %s.' % (kind, r, mm['Name']), 'POWER: %s' % mm['Power'], 'QUIRK: %s' % mm['Quirk']]
    if m == 'fight':
        return _fight_cmd(state, cmd)
    if m == 'puzzle':
        p = state['Puzzle']
        c = _member(state, p['Who'])
        if verb == 'hint':
            hour = _an_hour(state, 'bent over the %s' % p['Item'].lower(), c) if puzzle.can_study(p) and puzzle.study_costs_an_hour(p) else []
            return hour + puzzle.hint(state, c)
        if verb == 'giveup':
            return puzzle.put_away(state) + _puzzle_done(state)
        if verb == 'pick' and len(w) > 1:
            return puzzle.pick(state, w[1])
        if verb in ('unpick', 'clear'):
            return puzzle.unpick(state, every=verb == 'clear')
        if verb == 'board':
            return puzzle.board(p)
        if verb in ('guess', 'try'):
            out = puzzle.guess(state, c, w[1:] if verb == 'guess' else list(p.get('Picks') or []))
            if p['Status'] != 'on':
                out += level_check(state) + _puzzle_done(state)
            elif len(p['Guesses']) and not out[0].startswith('Pick '):
                out += puzzle.board(p, intro=False)[:-1]       # the tries so far and what is known; the guesses left were just said
            return out
        return ['? pick four marks (pick Gear), then try']
    if m == 'scrap' and verb == 'scrap':
        g = state['Scrap']
        if w[1] == 'roll':
            return scrap.reroll(g, int(w[2]))
        out = scrap.show(g)
        n = scrap.won(g)
        if n > 0:
            chargen.add_item(you(state), 'Scrap', n)
        elif n < 0:
            barter._pay(state, -n)
        word = {'double': 'On the target: you win double', 'win': 'You win', 'push': 'A push', 'lose': 'You lose',
                'lose-double': 'They are on the target: you lose double'}[g['Over']]
        out.append('%s%s.' % (word, (', %d bv' % abs(n)) if n else ''))
        if not g['Stake']:
            out.append('%s scoops up the dice. "Again tomorrow."' % g['With'])
        state['Scrap'] = None
        return out
    if m == 'shop':
        if verb == 'buy':
            return barter.buy(state, you(state), w[1].replace('_', ' '))
        if verb == 'sell':
            return barter.sell(state, you(state), w[1].replace('_', ' '))
        if verb == 'leave':
            state['Shop'] = None
            return ['You leave the trader.']
        return []
    if verb == 'recharge' and m == 'story':
        c = _member(state, w[2])
        k = w[1].replace('_', ' ')
        if c and c['Inventory'].get('Power cell', 0) > 0 and rules.item(k):
            c['Inventory']['Power cell'] -= 1
            if c['Inventory']['Power cell'] <= 0:
                del c['Inventory']['Power cell']
            c.setdefault('Charges', {})[k] = rules.charge_max(c, k)
            return ['%s clicks a power cell into the %s. It hums awake: %d charges.' % (c['Name'], k, rules.charge_max(c, k))]
        return ['No power cell.']
    if verb == 'join' and m == 'story':
        ro = roster(state)
        c = ro.get(w[1])
        if c is None:
            return ['They are not waiting for you.']
        if len(state['Party']) >= 3:
            return ['Your party is full (three at most). Ask someone to wait first.']
        del ro[w[1]]
        lv = you(state)['Level']
        while c['Level'] < lv - 1:
            c['Level'] += 1
        c['Hp']['max'] = rules.hp_max(c)
        c['Hp']['cur'] = c['Hp']['max']
        state['Party'].append(c)
        return ['%s shoulders a pack and falls in beside you.' % c['Name']]
    if verb == 'leave' and m == 'story':
        c = _member(state, w[1])
        if c is None or c is you(state):
            return ['Nobody to send away.']
        state['Party'].remove(c)
        state['Driving'] = [d for d in state['Driving'] if d != c['Id']]
        if c.get('Dead'):
            return ['You leave %s to rest where they fell.' % c['Name']]
        roster(state)[c['Id']] = c
        return ['%s will wait for you in the Hollow. (Companions, Ctrl+P, to call them back.)' % c['Name']]
    if verb in ('use', 'equip', 'give', 'mend') and m == 'story':
        return pack(state, verb, w[1].replace('_', ' '), *w[2:])
    if verb == 'puzzle':
        c = _member(state, w[2])
        if not puzzle.can_open(state, w[1].replace('_', ' ')):
            return ['The %s is still warm from the misfire. Try it again after a night\'s rest.' % w[1].replace('_', ' ').lower()]
        p = puzzle.new_puzzle(state, c, w[1].replace('_', ' '))
        _moment(state, 'first-puzzle')
        state['PuzzleBack'] = state['Scene']
        return ['%s turns the %s over. Six marks on its side: %s. It wants a code of four.' % (c['Name'], w[1].replace('_', ' ').lower(), ', '.join(puzzle.SYMBOLS))] + \
            (['It is as you left it.'] if p.get('Back') else []) + puzzle.board(p)[1:]
    if verb == 'vault' and m == 'story' and scene(state).get('VaultCost'):
        vc = scene(state)['VaultCost']
        if w[1:] == ['leave'] and vc.get('Out'):          # the price was said at the door; the player may still say no (hand-play 12-01)
            return ['You leave the door to its quiet.'] + goto(state, vc['Out'])
        paid, cost = vault.pay(state, vc['Era'], w[1:])
        if paid is None:
            return ['That is not one of the ways through this door.']
        state['Vault'] = {'Prefix': vc['Prefix'], 'Cost': cost, 'Took': {}}
        return paid + goto(state, vc['Then'])
    if verb == 'paybill' and m == 'story' and at_settlement(state) and len(w) > 1:
        return bill.pay_with(state, w[1].replace('_', ' '))
    if verb == 'seam' and m == 'story' and len(w) == 2 and w[1] == 'comer':
        return ['Nobody here will take work, or give it. The Comer does not want anything from you yet.']
    if verb == 'seam' and m == 'story' and len(w) > 2:        # AF-40 step 4 (Dexter): close a Seam (S17 3, G1)
        if not any(x['Id'] == w[2] for x in seams.here(state, state['Module'], knots())):
            return ['No Seam there now.']
        if w[1] == 'short':
            return ['The Comer waits. It wants %d bv, and you carry %d.' % (seams.COMER_PRICE_BV, barter.wealth(state))]
        if w[1] == 'price' and barter.wealth(state) < seams.COMER_PRICE_BV:
            return ['You do not carry enough.']
        cost, out = seams.close(state, w[2], {'line': 'line', 'price': 'price', 'hold': 'hold'}.get(w[1], 'hold'))
        if cost:
            took = barter._pay(state, cost)
            out = ['You hand over %s.' % ', '.join('%d %s' % (q, k) for k, q in sorted(took.items()))] + out
        return out
    if verb == 'bill':
        return [bill.status(state)[0].upper() + bill.status(state)[1:] + '.']
    if verb == 'choose':
        return _choose(state, int(w[1]), mut=len(w) > 2 and w[2] == 'mut')
    if verb == 'gm' and m == 'story' and w[1] == 'call':
        state['Flags'].append('call-day-%d' % state['Day'])
        return sky.call_weather(state, w[2])
    if verb == 'gm' and m == 'story' and w[1] == 'sky':
        state['Flags'].append('sky-day-%d' % state['Day'])
        return sky.forecast(state, (state.get('Travel') or {}).get('Terrain', 'ruins'))
    if verb == 'gm' and m == 'story' and w[1] == 'forage':
        state['Flags'].append('forage-day-%d' % state['Day'])
        _moment(state, 'forage')
        return gm.forage(state, (state.get('Travel') or {}).get('Terrain', 'ruins'), w[2])
    if verb == 'gm' and m == 'story':
        here = '%s:%s' % (state['Module'], state['Scene'])
        town = state['Module'] if state['Module'] != 'hollow' else 'hollow'
        if state['Module'] == gm.GM:
            # a reply inside Around Town: act for the town you came from, and come back to its hub
            ctx = gm.store(state).get('Around') or {}
            town, here = ctx.get('Town', 'hollow'), ctx.get('Home', 'hollow:square')
        region, tier = region_of(here)
        gm.set_tier(state, tier)
        gm.store(state)['Region'] = region
        if w[1] == 'board':
            _moment(state, 'gm-board')
            return goto(state, 'gm:' + gm.board(state, town, region, here))
        if w[1] == 'around':
            return goto(state, 'gm:' + gm.around(state, town, pulse.towns().get(town, town), here))
        if w[1] == 'pulse':
            _moment(state, 'gm-pulse')
            return goto(state, 'gm:' + pulse.scene(state, town, pulse.towns().get(town, town), here))
        if w[1] == 'talk':
            si = sky.season(state['Day'])[0]
            pre = 'season-%s-' % ['thaw', 'sun', 'ash', 'dark'][si]
            pool = [k for k in modules().get('season', {}).get('Scenes', {}) if k.startswith(pre) and ('seen:season:' + k) not in state['Flags']]
            if pool and ('talk-%s-%d' % (town, state['Day'])) not in state['Flags'] and rng.randint(1, 2) == 1:
                state['Flags'].append('talk-%s-%d' % (town, state['Day']))
                state['ReturnTo'] = here
                return goto(state, 'season:' + pool[rng.randint(0, len(pool) - 1)])
            state['Flags'].append('talk-%s-%d' % (town, state['Day']))
            return goto(state, 'gm:' + gm.town_event(state, town, region, here))
        if w[1] == 'explore':
            new_day(state)
            effects(state, {'take': {'Water': 1}})
            terr = (modules().get(state['Module']) or {}).get('Terrain', 'ruins')
            _moment(state, 'scavenge')
            return ['Day %d. You walk out to an old building you have been meaning to look at.' % state['Day']] + goto(state, 'gm:' + gm.explore(state, town, region, terr, here))
        if w[1] == 'job':
            j = gm.store(state)['Jobs'].get(w[2])
            if j:
                return goto(state, 'gm:' + gm.job_scenes(state, j, here))
        return []
    if verb == 'fallback':
        hub = '%s-hub' % state['Module']
        if state['Module'] == gm.GM or hub not in modules().get(state['Module'], {}).get('Scenes', {}):
            return goto(state, 'road:day' if state.get('Travel') else (state.pop('ReturnTo', None) or 'hollow:square'))
        return goto(state, hub)
    if verb == 'rest':
        return rest(state, long=(len(w) < 2 or w[1] != 'short'))
    return ['? %s' % cmd]


def pack_actions(state, c):
    """[(label, command)] for one member's pack, out of a fight: use, equip, give."""
    out = []
    for k, q in sorted(c['Inventory'].items()):
        it = rules.item(k)
        if not it or q <= 0:
            continue
        kid = k.replace(' ', '_')
        if it['Kind'] == 'heal' and (not it.get('Charges') or c.get('Charges', {}).get(k, it['Charges']) > 0):
            for m in alive(state):
                if m['Hp']['cur'] < m['Hp']['max'] and m['Origin'] != 'machine':
                    out.append(('Use %s on %s' % (k, m['Name']), 'use %s %s %s' % (kid, c['Id'], m['Id'])))
        if it['Kind'] == 'rad' and c.get('Rads', 0) > 0:
            out.append(('Take %s (-%d rads)' % (k, -it['Rads']), 'use %s %s %s' % (kid, c['Id'], c['Id'])))
        if k == 'Power cell':
            for m in alive(state):
                if m['Origin'] == 'machine' and m.get('NoCell'):
                    out.append(('Fit a power cell in %s' % m['Name'], 'use %s %s %s' % (kid, c['Id'], m['Id'])))
        if it.get('Charges') and c['Inventory'].get('Power cell', 0) > 0 and c.get('Charges', {}).get(k, it['Charges']) < rules.charge_max(c, k):
            out.append(('Recharge the %s with a power cell (%d/%d)' % (k, c.get('Charges', {}).get(k, 0), rules.charge_max(c, k)), 'recharge %s %s' % (kid, c['Id'])))
        if it['Kind'] in ('weapon', 'armor') and wear.can_mend(state, c, k):        # s13.2: mend it (NetRunner)
            who, sk, pct = wear.odds(state, c, k)
            out.append(('Mend the %s%s (%s %s, DC %d, %d scrap, %d%%)' % (k, wear.tag(c, k), who['Name'], sk, wear.STANDARD + rules.difficulty_dc(state), wear.SCRAP, pct),
                        'mend %s %s' % (kid, c['Id'])))
        if it['Kind'] in ('weapon', 'armor', 'ring'):
            slot = {'weapon': 'weapon', 'armor': 'armor', 'ring': 'ring'}[it['Kind']]
            if c['Equipped'].get(slot) != k:
                out.append(('%s: %s (now: %s)' % ('Wield' if slot == 'weapon' else 'Wear', k, c['Equipped'].get(slot) or 'nothing'), 'equip %s %s' % (kid, c['Id'])))
        if True:
            for m in alive(state):
                if m['Id'] != c['Id'] and k not in c['Equipped'].values():
                    out.append(('Give one %s to %s' % (k, m['Name']), 'give %s %s %s' % (kid, c['Id'], m['Id'])))
    return out


def pack(state, verb, item_id, who, target=None):
    c = _member(state, who)
    if c is None or c['Inventory'].get(item_id, 0) <= 0:
        return ['Nobody has that.']
    it = rules.item(item_id)
    t = _member(state, target) if target else c
    if verb == 'mend':
        return wear.mend(state, c, item_id)
    if verb == 'equip':
        slot = it['Kind']
        if slot not in ('weapon', 'armor', 'ring'):
            return ['You cannot wear that.']
        c['Equipped'][slot] = item_id
        ac, _ = rules.armor_class(c)
        return ['%s now %s the %s. AC %d.' % (c['Name'], 'wields' if slot == 'weapon' else 'wears', item_id, ac)]
    if verb == 'give':
        c['Inventory'][item_id] -= 1
        if c['Inventory'][item_id] <= 0:
            del c['Inventory'][item_id]
        chargen.add_item(t, item_id, 1)
        return ['%s gives %s one %s.' % (c['Name'], t['Name'], item_id)]
    # use
    lines = []
    if it['Kind'] == 'heal':
        h, shown = rules.roll_dice(it['Heal'])
        if it.get('Charges'):
            c.setdefault('Charges', {})[item_id] = c['Charges'].get(item_id, it['Charges']) - 1
        else:
            c['Inventory'][item_id] -= 1
        before = t['Hp']['cur']
        t['Hp']['cur'] = min(t['Hp']['max'], t['Hp']['cur'] + h)
        lines.append('%s: %s = %d. %s HP %d -> %d.' % (item_id, shown, h, t['Name'], before, t['Hp']['cur']))
    elif it['Kind'] == 'rad':
        c['Inventory'][item_id] -= 1
        rules.rads_down(t, -it['Rads'])
        lines.append('%s drinks the %s. Rads now %d.' % (t['Name'], item_id, t['Rads']))
    elif item_id == 'Power cell':
        c['Inventory'][item_id] -= 1
        t.pop('NoCell', None)
        lines.append('%s clicks a fresh cell into place. The hum steadies.' % t['Name'])
    else:
        return ['That is not something you use.']
    if c['Inventory'].get(item_id, 1) <= 0:
        del c['Inventory'][item_id]
    return lines


def hour_price(state, who=None):
    """What the next hour here will cost, in words for a button: the price is said before it is paid."""
    who = who or you(state)
    if int(scene(state).get('Glow', 0) or 0):
        return 'an hour in the Glow'
    if who['Origin'] == 'machine':
        return 'an hour'
    if sum(c['Inventory'].get('Water', 0) for c in alive(state)) > 0:
        return 'an hour and one water'
    return 'an hour, and 1 HP for want of water' if who['Hp']['cur'] > 1 else 'an hour'


def _an_hour(state, doing, who=None):
    """An hour spent on the spot. Ashfall keeps no clock, so Gandor ruled what an hour costs (G5 v1.1 section 8):
    in a Glow zone, one more exposure for everyone, as RULES-FACTS has it; anywhere else ONE WATER from the pack
    (thirst is the only clock the game has), and with no water 1 HP from the one who spent the hour (who; you when
    not said). As with thirst on the road, it never takes the last hit point, and a machine drinks nothing."""
    lines = ['An hour goes by, %s.' % doing]
    glow = int(scene(state).get('Glow', 0) or 0)
    if glow:
        for c in alive(state):
            lines += rules.expose(state, c, glow)
        _moment(state, 'rads')
        return lines
    who = who or you(state)
    if who['Origin'] == 'machine':
        return lines
    if sum(c['Inventory'].get('Water', 0) for c in alive(state)) > 0:
        return lines + effects(state, {'take': {'Water': 1}})
    if who['Hp']['cur'] > 1:
        who['Hp']['cur'] -= 1
        lines.append('There is no water to drink over it. %s goes without: 1 HP. HP %d.' % (who['Name'], who['Hp']['cur']))
    else:
        lines.append('There is no water to drink over it, and %s has nothing left to give.' % who['Name'])
    return lines


def _fight_foes(state, fg):
    """Who a Fight block puts in front of you: the bounty's, the role's (one whelp, two for a Warden), or its own.
    The choice's button and the fight both ask here, so the odds on the button are the fight's."""
    foes = fg.get('Foes')
    if fg.get('Bounty'):
        foes = state['Bounty']['Foes'] if state.get('Bounty') else [['rusthound', 2]]
    if fg.get('FoesByRole'):
        foes = fg['FoesByRole'].get(you(state)['Role'], foes)
    return foes or []


def _glow_ahead(state, choice):
    """'[Glow 3 there: the save is DC 14. Hob has 8 rads.]' on a choice that walks into a Glow zone, said before
    the step (Gandor G5 section 3). Seen by a Rover in the party, or by anyone whose Survival would make DC 10
    without luck (10 + their bonus). '' when the way is clean, not a plain Goto, or nobody would spot it."""
    if choice.get('Fight'):
        return ''
    ck = choice.get('Check') or {}
    targets = [ck.get('Pass'), ck.get('Fail')] if ck else [choice.get('Goto')]      # a check's way in is shown too (hand-play 12-01)
    glow = 0
    for target in targets:
        if not target or target in ('road', 'back'):
            continue
        try:
            mod, sc = _target(state, target)
            there = (gm.scenes(state) if mod == gm.GM else modules()[mod]['Scenes'])[sc]
        except (KeyError, TypeError):
            continue
        glow = max(glow, int(there.get('Glow', 0) or 0))
    party = alive(state)
    if glow <= 0 or not party:
        return ''
    if not any(c['Role'] == 'rover' for c in party) and max(dice.total(10, rules.skill_parts(c, 'Survival')) for c in party) < 10:
        return ''
    who = ', '.join('%s has %d rads' % (c['Name'], int(c.get('Rads', 0))) for c in party if not rules.has(c, 'rad_immune'))
    return '[Glow %d there: the save is DC %d.%s]' % (glow, 8 + 2 * glow, ' ' + who + '.' if who else '')


def _puzzle_done(state):
    then = state.pop('PuzzleThen', None)
    if then:
        return goto(state, then)
    return []


def _choose(state, index, mut=False):
    s = scene(state)
    if s.get('VaultCost'):
        return ['The door wants its price first.']
    choices = s.get('Choices', [])
    if index < 0 or index >= len(choices) or not shows(state, choices[index]):
        return ['That reply is not open right now.']
    c = choices[index]
    if mut:                                           # the same check, done a mutation's way (muts.py)
        w = c.get('Check') and muts.way(state, c['Check']['Skill'], alive(state), c['Text'] + ' ' + c['Check'].get('What', ''), ' '.join(s.get('Text', [])))
        if not w:
            return ['That reply is not open right now.']
        who, name, text = w
        text = _it_or_them(state, c['Text'], text)
        c = dict(c, Text='%s. (%s)' % (text, name), Check=dict(c['Check'], Dc=int(c['Check']['Dc']) - muts.EASIER, Who=who['Id'],
                                                         What=(c['Check'].get('What') or 'it') + ', by ' + name))
    lines = ['> ' + fmt(state, c['Text'])]
    here = (state['Module'], state['Scene'], choices[index])  # the reply itself, not a mutation's copy of it
    _moment(state, 'first-reply')
    if c.get('Do'):
        lines += effects(state, first_time(state, *here, 'Do', c['Do']))
    if c.get('Check'):
        ck = c['Check']
        who = _checker(state, ck, c.get('If'))
        ok, l2 = rules.check(state, who, ck['Skill'], ck['Dc'], adv=int(ck.get('Adv', 0)), what=ck.get('What', ''))
        lines += l2
        _moment(state, 'first-check')
        if ck.get('PassText' if ok else 'FailText'):      # what the roll found, when pass and fail lead to the same scene (Doc 1.9.6)
            lines += [fmt(state, t) for t in ck['PassText' if ok else 'FailText']]
        elif ck.get('Pass') == ck.get('Fail') and ck['Skill'] in SAID:
            said = SAID[ck['Skill']][0 if ok else 1]
            if ck['Skill'] == 'Perception' and re.search(r'listen|hear|hum|sound', (ck.get('What', '') + c['Text']).lower()):
                said = 'You hear it: the note under the other notes.' if ok else 'You listen, and listen, and it does not give itself up.'
            lines.append(said)   # a word for a roll that would otherwise change nothing you can see (Doc 1.9.7)
        elif ok and ck.get('Pass') != ck.get('Fail') and ck['Skill'] in TALK_SAID:
            lines.append(SAID[ck['Skill']][0])   # AF-60 (Shakespeare, AF-52's sweep): a talked-down foe must not read as beaten
        if ok and ck.get('PassDo'):
            lines += effects(state, first_time(state, *here, 'PassDo', ck['PassDo']))
        if not ok and ck.get('FailDo'):
            lines += effects(state, first_time(state, *here, 'FailDo', ck['FailDo']))
        return lines + goto(state, ck['Pass'] if ok else ck['Fail'])
    if c.get('Fight'):
        fg = dict(c['Fight'])
        fg['Foes'] = _fight_foes(state, fg)
        state['FightNext'] = {'WinDo': fg.get('WinDo'), 'From': [state['Module'], state['Scene'], index], 'Win': fg['Win'], 'Lose': fg.get('Lose', 'hollow:clinic'), 'Flee': fg.get('Flee') or fg['Win'], 'Talk': fg.get('Talk') or fg['Win']}
        for r in fg.get('Allies') or []:              # someone the story says is at your side fights at your side (1.9.7: Nessa at the ladder)
            if not any(m['Id'] == r['Id'] for m in state['Party']):
                mate = make_companion(state, r)
                mate['Temp'] = True
                state['Party'].append(mate)
                lines.append('%s fights beside you.' % mate['Name'])
        fight.new_fight(state, fg['Foes'], flee_ok=bool(fg.get('Flee')), glow=s.get('Glow', 0))
        if fg.get('Ambush'):
            for x in state['Fight']['Foes']:
                x['Hp'] = max(1, x['Hp'] * 3 // 4)
            f = state['Fight']                    # and the party goes first (hand-play 12-01: the "ambushed" whelp attacked before you)
            mine = [i for i in f['Order'] if any(c['Id'] == i for c in state['Party'])]
            f['Order'] = mine + [i for i in f['Order'] if i not in mine]
            state['Fight']['Log'].append('AMBUSH: you strike before they are ready. You go first, and every foe starts a quarter down.')
        if fg.get('TheyFirst'):                   # 1.9.50 (Gandor 12-02 10:00): the jerky refused, the whelp goes first
            f = state['Fight']
            theirs = [i for i in f['Order'] if not any(c['Id'] == i for c in state['Party'])]
            f['Order'] = theirs + [i for i in f['Order'] if i not in theirs]
        _moment(state, 'first-fight')
        lines += state['Fight']['Log']
        lines += fight.start_turns(state)
        return lines + _fight_end(state)
    if c.get('Puzzle'):
        pz = c['Puzzle']
        carrier = next((m for m in alive(state) if m['Inventory'].get(pz['Item'])), None)
        if carrier is None:
            chargen.add_item(you(state), pz['Item'], 1)
            carrier = you(state)
        best = max(alive(state), key=lambda m: dice.total(0, rules.skill_parts(m, 'Tech')))
        if carrier is not best:
            carrier['Inventory'][pz['Item']] -= 1
            if carrier['Inventory'][pz['Item']] <= 0:
                del carrier['Inventory'][pz['Item']]
            chargen.add_item(best, pz['Item'], 1)
        p = puzzle.new_puzzle(state, best, pz['Item'])
        state['PuzzleThen'] = pz['Then']
        _moment(state, 'first-puzzle')
        return lines + ['%s takes the %s. Six marks: %s. It wants a code of four.' % (best['Name'], pz['Item'].lower(), ', '.join(puzzle.SYMBOLS))] + \
            (['It is as you left it.'] if p.get('Back') else []) + puzzle.board(p)[1:]
    if c.get('Shop'):
        _moment(state, 'barter')
        return lines + barter.open_shop(state, c['Shop'])
    if c.get('Bounty'):
        return lines + make_bounty(state)
    if c.get('Cmd'):
        return lines + _command(state, c['Cmd'])
    if c.get('Job'):
        job = gm.store(state)['Jobs'].get(str(c['Job']))
        if job:
            lines += effects(state, {'quest': {job['Quest']: 'open'}})
            return lines + goto(state, 'gm:' + gm.job_scenes(state, job, job.get('Home') or 'hollow:square'))
        return lines + ['That job is gone.']
    if c.get('Search'):
        _moment(state, 'scavenge')
        return lines + gm.search(state, c['Search'])
    if c.get('Random'):
        rd = c['Random']
        pool = [k for k in modules().get(rd['Module'], {}).get('Scenes', {}) if k.startswith(rd.get('Prefix', '')) and k not in rd.get('Skip', [])]
        fresh = [k for k in pool if ('seen:%s:%s' % (rd['Module'], k)) not in state['Flags']] or pool
        if pool:
            state['ReturnTo'] = '%s:%s' % (state['Module'], state['Scene'])
            if rd['Module'] == 'ruins':
                _moment(state, 'scavenge')
            new_day(state)
            effects(state, {'take': {'Water': 1}})
            return lines + ['Day %d in the Hollow.' % state['Day']] + goto(state, '%s:%s' % (rd['Module'], fresh[rng.randint(0, len(fresh) - 1)]))
    if c.get('Travel'):
        tv = c['Travel']
        if 'Route' not in tv and int(tv.get('Days', 2)) >= 2 and state['Module'] != gm.GM:
            return lines + goto(state, 'gm:' + gm.route(state, tv, '%s:%s' % (state['Module'], state['Scene'])))
        state['Travel'] = {'To': tv['To'], 'Left': int(tv.get('Days', 2)), 'Days': int(tv.get('Days', 2)), 'Terrain': tv.get('Terrain', 'ruins'), 'Seen': [], 'Route': tv.get('Route', 'road')}
        _moment(state, 'first-travel')
        return lines + ['You set out: %d day%s on the road, %s.' % (state['Travel']['Left'], '' if state['Travel']['Left'] == 1 else 's', where(state['Travel']['Terrain']))] + travel_day(state)
    if c.get('Rest'):
        lines += rest(state, long=c['Rest'] != 'short')
    if c.get('Goto'):
        lines += goto(state, c['Goto'])
    return lines


def _fight_cmd(state, cmd):
    f = state['Fight']
    who = fight.member(state, fight.current(state))
    if cmd == 'bot':
        cmd = fight.bot_command(state)
    elif who is not None and who.get('Bot') and who['Id'] not in state['Driving']:
        cmd = fight.bot_command(state)
    lines = fight.act(state, cmd)
    if who is not None and who['Hp']['cur'] <= 0 and not who.get('Dead'):
        _moment(state, 'first-down')
    return lines + _fight_end(state)


def _won(state, nxt):
    """The prize for a fight won, once (first_time). A fight begun before 1.9.66 does not say where it came from: it pays."""
    try:
        module, scene_id, index = nxt['From']
        s = gm.scenes(state)[scene_id] if module == gm.GM else modules()[module]['Scenes'][scene_id]
        return first_time(state, module, scene_id, s['Choices'][index], 'WinDo', nxt['WinDo'])
    except (KeyError, IndexError, TypeError):
        return nxt['WinDo']


def _fight_end(state):
    res = fight.over(state)
    if not res:
        return []
    nxt = state.pop('FightNext', {})
    f = state['Fight']
    f['Status'] = res
    lines = []
    if res == 'won':
        xp, each = fight.rewards(state)
        lines.append('THE FIGHT IS WON. %d XP%s.' % (xp, '' if each == xp else ' (%d each)' % each))
        if nxt.get('WinDo'):
            lines += effects(state, _won(state, nxt))
    for c in state['Party']:
        if c['Hp']['cur'] <= 0 and not c.get('Dead') and res != 'lost':
            c['Hp']['cur'] = 1
            c.pop('Stable', None)                     # 1.9.66 (GEM-507)
            lines.append('%s comes round with 1 HP.' % c['Name'])
    lines += wear.after_fight(state)                  # s13.2 (NetRunner): a fight wears what was used in it
    state['Fight'] = None
    if any(m.get('Temp') for m in state['Party']):
        state['Party'] = [m for m in state['Party'] if not m.get('Temp')]
        state['Driving'] = [d for d in state.get('Driving', []) if any(m['Id'] == d for m in state['Party'])]
    lines += level_check(state)
    state['LostRun'] = state.get('LostRun', 0) + 1 if res == 'lost' else 0
    if res == 'lost':
        for c in state['Party']:
            if not c.get('Dead'):
                c['Hp']['cur'] = 1
        lines.append('Everything goes dark.')
        if state['LostRun'] >= 2:                 # owner 12-02 (yes to the nudge): a level-1 Rover lost the same fight six times
            lines += lost_again(state)            # running, walking back in at 1 HP each time
        lose = nxt.get('Lose', 'hollow:clinic')
        here = modules().get(state.get('Module', '')) or {}
        if lose == 'hollow:clinic' and here.get('Town') and '%s-inn' % here['Id'] in here.get('Scenes', {}):
            # beaten far from home: you wake in this town, not in the Hollow days away (hand-play 12-01, Rivermouth)
            lines += ['', 'Somebody drags you out of it. You wake in %s, on a cot at the inn, patched up and sore, and a little poorer for the bandages.' % here['Town']]
            barter._pay(state, min(4, barter.wealth(state)))
            return lines + goto(state, '%s:%s-inn' % (here['Id'], here['Id']))
        return lines + goto(state, lose)
    key = {'won': 'Win', 'fled': 'Flee', 'talked': 'Talk'}[res]
    return lines + goto(state, nxt.get(key, nxt.get('Win')))


def lost_again(state):
    """1.9.41: after two beatings in a row, the game says so once, plainly, before you walk back in."""
    lv = max(int(c.get('Level', 1)) for c in state['Party'] if not c.get('Dead')) if any(not c.get('Dead') for c in state['Party']) else 1
    n = state['LostRun']
    return ['', '(%s beatings in a row. Rest first: you wake at 1 HP, and walking back in like that ends the same way. Heal at the '
            'inn or with a short rest, take a level, bring a friend - or take a road for your level (you are level %d): every '
            'road on the gate board says the levels it is for.)' % ({2: 'Two', 3: 'Three', 4: 'Four', 5: 'Five'}.get(n, str(n).capitalize() if n < 10 else 'Too many'), lv)]


def view(state):
    """What the window shows."""
    if state.get('Module'):
        terr = (state.get('Travel') or {}).get('Terrain') or (modules().get(state['Module']) or {}).get('Terrain') or (state.get('Sky') or {}).get('Terrain') or 'ruins'
        sky.today(state, terr)
    return {'Mode': mode(state), 'Options': options(state), 'Title': (scene(state).get('Act') or (modules().get(state['Module']) or {}).get('Title') or (state.get('GM') or {}).get('Where') or 'Out in the world') if state['Module'] else ''}


# ---------------------------------------------------------------- save and load

def save(state, path):
    st = rng.state()
    state['Seed'], state['Draws'] = st['Seed'], st['Draws']
    tmp = path + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as h:
        json.dump(state, h)
    os.replace(tmp, path)


def load(path):
    with open(path, encoding='utf-8') as h:
        state = json.load(h)
    rng.init(state['Seed'], state['Draws'])
    return migrate(state)


RENAMED = {'Rad-Away': 'Purge tab'}


def migrate(state):
    """Older saves: renamed items, keys added since."""
    for c in state['Party']:
        for old, new in RENAMED.items():
            if old in c['Inventory']:
                c['Inventory'][new] = c['Inventory'].get(new, 0) + c['Inventory'].pop(old)
            for slot, v in list(c.get('Equipped', {}).items()):
                if v == old:
                    c['Equipped'][slot] = new
    state.setdefault('Rep', {})
    state.setdefault('Travel', None)
    for p in [state.get('Puzzle')] + list((state.get('PuzzleKept') or {}).values()):
        if p:                                     # JSON saved the shown places as "0".."3": the window and the solver want numbers
            p['Shown'] = {int(k): v for k, v in (p.get('Shown') or {}).items()}
    for c in state['Party'] + list((state.get('Roster') or {}).values()):
        if fight.up(c):                           # 1.9.66 (GEM-507): on their feet and still marked "stable", they never got a turn
            c.pop('Stable', None)
    f = state.get('Fight')
    if f and f.get('Status') == 'on' and f.get('Order') and not fight.over(state):
        for step in range(len(f['Order'])):       # a save made inside a stuck fight: the turn goes to the next who can take it
            who = fight.member(state, f['Order'][(f['Turn'] + step) % len(f['Order'])])
            if who is not None and not who.get('Dead') and not who.get('Stable'):
                f['Turn'] += step
                break
    return state
