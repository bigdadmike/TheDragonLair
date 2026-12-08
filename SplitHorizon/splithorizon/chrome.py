"""chrome.py - attributes, the neural processor, sockets and chips (owner 2026-11-26 00:14-00:22).

  "Add chipped skills... one-time use boosts, or they could have charges; better quality chips work for longer."
  "To use chips or plugins you have to have a neural processor; how good it is sets how many sockets, and it gives
   inherent decking bonuses. Decks too: the better they are, the more sockets. Like the gem system in WoW."
  "They all, including the PC, need ability stats... track both base and with bonuses on their character sheets."
  "All things like skills should be base/modified."   "Switch it all to d20... DC checks."

ATTRIBUTES: nine scores, 3-18, 10 average (MAGIC is a mage's own). The modifier is (score - 10) // 2, the d20 way.
  base      the class template (the runner: 10s) + the life path's leanings + points from levelling (one every 4
            levels, spent with "chrome raise <attribute>")
  modified  base + implants + the neural processor + attribute boosters socketed + the processor's socket bonus
SKILLS: base is your ranks (journal.py); modified adds the skill chips socketed (while they have charges).
THE NEURAL PROCESSOR: an implant in four marks (1-4 sockets, coloured blue / yellow / red / prism). A chip fits a
  socket of its colour (a prism socket takes any). Fill every socket with its own colour: the socket bonus.
DECK SOCKETS: by chassis (street 1, pro 2, top 3). Plugins fit them, the same way, and are permanent.
CHIPS: skill chips (+1/+2/+3 ranks by quality, 3/6/12 charges; a charge burns each job you take with it socketed)
  and attribute boosters (permanent, dear).
run_mods() is what a run gets from all this (and from the skills' promised effects). Numbers: data/chrome.json."""
import json
import os

DATA = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'data', 'chrome.json')
ATTRS = ('BODY', 'REFLEX', 'LOGIC', 'INTUITION', 'NERVE', 'PRESENCE', 'TECH', 'EDGE', 'MAGIC')


def rules(content):
    if 'Chrome' not in content:
        try:
            with open(DATA, encoding='utf-8') as handle:
                content['Chrome'] = json.load(handle)
        except (OSError, ValueError):
            content['Chrome'] = {}
    return content['Chrome']


def mod(score):
    return (int(score) - 10) // 2


def ensure(state, content):
    c = state.setdefault('Chrome', {})
    if 'Attr' not in c:
        base = dict((rules(content).get('Classes') or {}).get('Runner', {a: 10 for a in ATTRS}))
        from . import perks
        bg = perks.background(state, content) or {}
        for k, v in (bg.get('Attr') or {}).items():
            base[k] = int(base.get(k, 10)) + int(v)
        c['Attr'] = {a: int(base.get(a, 10 if a != 'MAGIC' else 0)) for a in ATTRS}
    c.setdefault('Processor', '')
    c.setdefault('Chips', [])          # [{'Id', 'Charges', 'Socket'}]  Socket: index in the processor, or -1 (in the drawer)
    c.setdefault('Plugins', [])        # [{'Id', 'Socket'}] deck sockets
    c.setdefault('PointsSpent', 0)
    return c


# ---------------------------------------------------------------- catalogue

def processors(content):
    return rules(content).get('Processors', [])


def processor(state, content):
    return next((p for p in processors(content) if p['Id'] == ensure(state, content)['Processor']), None)


def skill_chips(content):
    """Every skill chip in every quality: id chip-<skill>-<quality>."""
    out = []
    skills = {s['Id']: s for s in content.get('Skills', [])}
    for q_id, q_name, ranks, charges, factor in rules(content).get('Qualities', []):
        for c in rules(content).get('SkillChips', []):
            name = skills.get(c['Skill'], {}).get('Name', c['Skill'])
            out.append({'Id': 'chip-%s-%s' % (c['Skill'], q_id), 'Name': '%s chip (%s)' % (name, q_name), 'Colour': c['Colour'], 'Skill': c['Skill'],
                        'Ranks': int(ranks), 'Charges': int(charges), 'Price': int(int(c['Base']) * float(factor)), 'Kind': 'skill',
                        'What': '+%d %s while socketed; %d charges (a charge burns each job you take).' % (int(ranks), name, int(charges))})
    for b in rules(content).get('Boosters', []):
        out.append(dict(b, Kind='booster', Charges=0, What=', '.join('%s %+d' % kv for kv in b['Attr'].items()) + ' while socketed. Permanent.'))
    from . import gear                                  # SH2-17: the dealers' skill chips, with their own Ids (sold by gear.buy, not here)
    return out + gear.chip_records(content)


def chip(content, chip_id):
    return next((c for c in skill_chips(content) if c['Id'] == chip_id), None)


def plugins(content):
    return rules(content).get('Plugins', [])


def deck_sockets(state, content):
    return list((rules(content).get('DeckSockets') or {}).get(str(state['Deck'].get('Chassis', 'street')), ['blue']))


def proc_sockets(state, content, own=False):
    """The processor's sockets, and after them one prism socket for each that your gear adds (the ChipSocket hook,
    N22: the Second jack). own=True: the processor's own, which is what the socket bonus is judged on."""
    p = processor(state, content)
    if not p:
        return []
    from . import gear
    return list(p['Sockets']) + ([] if own else ['prism'] * gear.extra_sockets(state, content))


def fits(socket, colour):
    return socket == 'prism' or socket == colour or colour == 'prism'


# ---------------------------------------------------------------- what is socketed

def socketed_chips(state, content):
    """[(chip record, state entry)] in the processor, with charges left (boosters have no charges)."""
    out = []
    for entry in ensure(state, content)['Chips']:
        rec = chip(content, entry['Id'])
        if rec is None or int(entry.get('Socket', -1)) < 0:
            continue
        if rec['Kind'] == 'skill' and int(entry.get('Charges', 0)) <= 0:
            continue
        out.append((rec, entry))
    return out


def socketed_plugins(state, content):
    recs = {p['Id']: p for p in plugins(content)}
    return [(recs[e['Id']], e) for e in ensure(state, content)['Plugins'] if e['Id'] in recs and int(e.get('Socket', -1)) >= 0]


def _matched(sockets, placed):
    """True when every socket holds something of its own colour."""
    if not sockets:
        return False
    by = {int(e['Socket']): rec['Colour'] for rec, e in placed}
    return all(i in by and (s == 'prism' or by[i] == s) for i, s in enumerate(sockets))


def proc_bonus_on(state, content):
    return _matched(proc_sockets(state, content, own=True), [(r, e) for r, e in socketed_chips(state, content) if int(e['Socket']) < len(proc_sockets(state, content, own=True))])


def deck_bonus_on(state, content):
    return _matched(deck_sockets(state, content), socketed_plugins(state, content))


# ---------------------------------------------------------------- attributes and skills, base and modified

def attr_parts(state, content, attr):
    """[(amount, source)] on top of the base score."""
    out = []
    r = rules(content)
    for imp in state.get('Implants', []):
        v = (r.get('Implants') or {}).get(imp, {}).get(attr, 0)
        if v:
            name = next((i['Name'] for i in content.get('Implants', []) if i['Id'] == imp), imp)
            out.append((int(v), name))
    p = processor(state, content)
    if p and p.get('Attr', {}).get(attr):
        out.append((int(p['Attr'][attr]), p['Name']))
    for rec, _ in socketed_chips(state, content):
        if rec['Kind'] == 'booster' and rec['Attr'].get(attr):
            out.append((int(rec['Attr'][attr]), rec['Name']))
    if proc_bonus_on(state, content) and (r.get('SocketBonus') or {}).get('Processor', {}).get(attr):
        out.append((int(r['SocketBonus']['Processor'][attr]), 'socket bonus'))
    return out


def attr_base(state, content, attr):
    return int(ensure(state, content)['Attr'].get(attr, 10))


def attr(state, content, attr_id):
    """The modified score."""
    return max(1, attr_base(state, content, attr_id) + sum(a for a, _ in attr_parts(state, content, attr_id)))


def attr_mod(state, content, attr_id):
    return mod(attr(state, content, attr_id)) if attr(state, content, attr_id) > 0 else 0


def skill_parts(state, content, skill):
    return [(int(rec['Ranks']), rec['Name']) for rec, _ in socketed_chips(state, content) if rec['Kind'] == 'skill' and rec['Skill'] == skill]


def skill(state, content, skill_id):
    """The modified rank: your ranks plus the chips socketed."""
    from . import journal
    return journal.skill_rank(state, skill_id) + sum(a for a, _ in skill_parts(state, content, skill_id))


# ---------------------------------------------------------------- point buy (owner 2026-11-26 12:36: "all start at 8 and you get
# 27 points, and once they hit 15 it takes two points to move them")

BUY_START, BUY_POINTS, BUY_TWO_FROM, BUY_MAX = 8, 27, 15, 18
BUY_ATTRS = tuple(a for a in ATTRS if a != 'MAGIC')


def step_cost(score):
    """What raising a score by one costs from where it stands: 1, or 2 once it has reached 15."""
    return 2 if int(score) >= BUY_TWO_FROM else 1


def buy_cost(score):
    """Points a score costs from 8."""
    return sum(step_cost(s) for s in range(BUY_START, int(score)))


def buy_spent(scores):
    return sum(buy_cost(scores.get(a, BUY_START)) for a in BUY_ATTRS)


def buy_left(scores):
    return BUY_POINTS - buy_spent(scores)


def buy_default():
    """A ready spread for a runner who does not want to choose: 11 in everything, 12 in Logic, Intuition and Tech (27)."""
    out = {a: 11 for a in BUY_ATTRS}
    for a in ('LOGIC', 'INTUITION', 'TECH'):
        out[a] = 12
    return out


def buy_valid(scores):
    return all(BUY_START <= int(scores.get(a, BUY_START)) <= BUY_MAX for a in BUY_ATTRS) and buy_spent(scores) <= BUY_POINTS


def apply_buy(state, content, scores):
    """The bought scores become the runner's base attributes; the life path's bonus goes on top, as a race's would."""
    if not buy_valid(scores):
        raise ValueError('attribute buy over %d points or out of %d-%d' % (BUY_POINTS, BUY_START, BUY_MAX))
    c = ensure(state, content)
    from . import perks
    bg = perks.background(state, content) or {}
    for a in BUY_ATTRS:
        c['Attr'][a] = int(scores.get(a, BUY_START)) + int((bg.get('Attr') or {}).get(a, 0))
    state['PointBuy'] = {a: int(scores.get(a, BUY_START)) for a in BUY_ATTRS}
    return c['Attr']


def points_open(state, content):
    every = int(rules(content).get('AttrPointEvery', 4))
    return max(0, (int(state['Level']) - 1) // every - int(ensure(state, content)['PointsSpent']))


def raise_attr(state, content, attr_id):
    attr_id = str(attr_id or '').upper()
    if attr_id not in ATTRS or attr_id == 'MAGIC':
        return ['! raise one of: %s' % ', '.join(a for a in ATTRS if a != 'MAGIC')]
    if points_open(state, content) <= 0:
        return ['! no attribute point to spend (one every %d levels)' % int(rules(content).get('AttrPointEvery', 4))]
    c = ensure(state, content)
    if int(c['Attr'][attr_id]) >= 18:
        return ['! %s is already 18' % attr_id]
    c['Attr'][attr_id] = int(c['Attr'][attr_id]) + 1
    c['PointsSpent'] = int(c['PointsSpent']) + 1
    return ['%s %d (modifier %+d).' % (attr_id, attr(state, content, attr_id), attr_mod(state, content, attr_id))]


# ---------------------------------------------------------------- buying and socketing

def buy(state, content, item_id):
    from . import journal, perks
    c = ensure(state, content)
    item_id = str(item_id or '').strip().lower()
    proc = next((p for p in processors(content) if p['Id'] == item_id), None)
    if proc is not None:
        if not perks.vendor_open(state, proc, content):
            return ['! only sold to those %s trusts' % proc['Faction']]
        if c['Processor'] == proc['Id']:
            return ['! already installed']
        if int(state['Credits']) < int(proc['Price']):
            return ['! %s costs %d' % (proc['Name'], int(proc['Price']))]
        if int(state['Humanity']) <= int(proc['Humanity']) + 10:
            return ['! the ripperdoc will not: not with that humanity']
        journal.add_credits(state, -int(proc['Price']), 'buy', proc['Name'])
        journal.add_humanity(state, -int(proc['Humanity']), proc['Name'])
        c['Processor'] = proc['Id']
        from . import gear
        gear_extra = gear.extra_sockets(state, content)
        for e in c['Chips']:
            if int(e.get('Socket', -1)) >= len(proc['Sockets']) + gear_extra:
                e['Socket'] = -1
        return ['Installed %s: %d socket%s (%s). Humanity -%d.' % (proc['Name'], len(proc['Sockets']), '' if len(proc['Sockets']) == 1 else 's',
                                                                  ', '.join(proc['Sockets']), int(proc['Humanity']))]
    rec = chip(content, item_id)
    if rec is not None and rec.get('Dealer'):
        return ['! the Chip Den does not stock that. A dealer does: dealers']
    if rec is not None:
        if int(state['Credits']) < int(rec['Price']):
            return ['! %s costs %d' % (rec['Name'], int(rec['Price']))]
        journal.add_credits(state, -int(rec['Price']), 'buy', rec['Name'])
        c['Chips'] = list(c['Chips']) + [{'Id': rec['Id'], 'Charges': int(rec['Charges']), 'Socket': -1}]
        return ['Bought %s. %s Socket it: chrome socket %s' % (rec['Name'], rec['What'], rec['Id'])]
    plug = next((p for p in plugins(content) if p['Id'] == item_id), None)
    if plug is not None:
        if int(state['Credits']) < int(plug['Price']):
            return ['! %s costs %d' % (plug['Name'], int(plug['Price']))]
        journal.add_credits(state, -int(plug['Price']), 'buy', plug['Name'])
        c['Plugins'] = list(c['Plugins']) + [{'Id': plug['Id'], 'Socket': -1}]
        return ['Bought %s (%s). Socket it in the deck: chrome socket %s' % (plug['Name'], plug['What'], plug['Id'])]
    return ['! no such chrome (chrome shop lists it)']


def socket(state, content, item_id):
    """Puts a chip in the first free processor socket it fits, or a plugin in the first free deck socket."""
    c = ensure(state, content)
    item_id = str(item_id or '').strip().lower()
    for kind, entries, sockets, records in (('chip', c['Chips'], proc_sockets(state, content), {x['Id']: x for x in skill_chips(content)}),
                                            ('plugin', c['Plugins'], deck_sockets(state, content), {x['Id']: x for x in plugins(content)})):
        entry = next((e for e in entries if e['Id'] == item_id and int(e.get('Socket', -1)) < 0 and (kind != 'chip' or records[e['Id']]['Kind'] != 'skill' or int(e.get('Charges', 0)) > 0)), None)
        if entry is None:
            continue
        if not sockets:
            return ['! no %s to socket it in%s' % ('neural processor' if kind == 'chip' else 'deck socket', ' (the clinic fits one: chrome shop)' if kind == 'chip' else '')]
        used = {int(e['Socket']) for e in entries if int(e.get('Socket', -1)) >= 0}
        colour = records[item_id]['Colour']
        free = [i for i, s in enumerate(sockets) if i not in used and fits(s, colour)]
        if not free:
            return ['! no free %s socket for a %s %s' % ('processor' if kind == 'chip' else 'deck', colour, kind)]
        exact = [i for i in free if sockets[i] == colour]
        entry['Socket'] = (exact or free)[0]
        return ['%s socketed (%s socket %d).' % (records[item_id]['Name'], sockets[entry['Socket']], entry['Socket'] + 1)]
    return ['! nothing of that name waiting in the drawer']


def unsocket(state, content, item_id):
    c = ensure(state, content)
    item_id = str(item_id or '').strip().lower()
    for entries in (c['Chips'], c['Plugins']):
        for e in entries:
            if e['Id'] == item_id and int(e.get('Socket', -1)) >= 0:
                e['Socket'] = -1
                return ['Taken out. It is in the drawer.']
    return ['! nothing of that name is socketed']


def burn_charges(state, content):
    """A job taken: each skill chip socketed burns a charge. Spent chips drop out. Returns lines."""
    lines = []
    c = ensure(state, content)
    keep = []
    for e in c['Chips']:
        rec = chip(content, e['Id'])
        if rec and rec['Kind'] == 'skill' and int(e.get('Socket', -1)) >= 0:
            e['Charges'] = int(e.get('Charges', 0)) - 1
            if e['Charges'] <= 0:
                lines.append('Your %s is spent. It crumbles out of the socket.' % rec['Name'])
                continue
        keep.append(e)
    c['Chips'] = keep
    return lines


# ---------------------------------------------------------------- what a run gets

def run_mods(state, content):
    """Everything a run takes from your attributes, skills (modified), chrome and plugins."""
    r = rules(content)
    sk = lambda s: skill(state, content, s)               # noqa: E731
    plug = {}
    for rec, _ in socketed_plugins(state, content):
        for k in ('Breaker', 'Stealth', 'Integrity', 'Trace', 'Reveal', 'Auto', 'Scan'):
            plug[k] = plug.get(k, 0) + int(rec.get(k, 0))
    from . import gear                                  # SH2-17: the run rows of your gear, summed as a plugin's are
    for k, v in gear.run_rows(state, content).items():
        plug[k] = plug.get(k, 0) + int(v)
    trace = sk('tracecraft') + plug.get('Trace', 0) + int((processor(state, content) or {}).get('Trace', 0))
    if deck_bonus_on(state, content):
        trace += int((r.get('SocketBonus') or {}).get('Deck', {}).get('Trace', 0))
    edge = attr_mod(state, content, 'EDGE')
    return {'Logic': attr_mod(state, content, 'LOGIC'), 'Intuition': attr_mod(state, content, 'INTUITION'), 'Nerve': attr_mod(state, content, 'NERVE'),
            'BreakerPlus': sk('icebreaking') // 2 + plug.get('Breaker', 0), 'StealthPlus': plug.get('Stealth', 0),
            'AlarmCut': sk('intrusion') // 2, 'Trace': trace, 'Guesses': sk('lockwork') // 3 + max(0, attr_mod(state, content, 'LOGIC')) // 2,
            'IntegrityCut': sk('deckcraft') // 3, 'Integrity': plug.get('Integrity', 0), 'Rerolls': max(0, min(2, edge)),
            'Health': 1 if attr_mod(state, content, 'BODY') >= 1 else 0, 'Quick': 1 if attr_mod(state, content, 'REFLEX') >= 2 or sk('reflexes') >= 3 else 0,
            'Reveal': plug.get('Reveal', 0) + int((processor(state, content) or {}).get('Reveal', 0)) + (1 if attr_mod(state, content, 'INTUITION') >= 2 else 0)
                      + int((r.get('DeckReveal') or {}).get(str(state['Deck'].get('Chassis', 'street')), 0)),
            'Auto': (sk('icebreaking') + sk('intrusion')) // 4 + plug.get('Auto', 0) + int((processor(state, content) or {}).get('Auto', 0)),   # owner 00:27
            'Surveil': sk('surveillance') + plug.get('Scan', 0)}


def sheet_rows(state, content):
    """For the dossier: attributes and skills, base and modified, with where the difference comes from."""
    attrs = [{'Id': a['Id'], 'Name': a['Name'], 'What': a['What'], 'Base': attr_base(state, content, a['Id']), 'Score': attr(state, content, a['Id']),
              'Mod': attr_mod(state, content, a['Id']), 'Parts': attr_parts(state, content, a['Id'])}
             for a in rules(content).get('Attributes', []) if a['Id'] != 'MAGIC']
    from . import journal
    skills = [{'Id': s['Id'], 'Name': s['Name'], 'Family': s.get('Family', ''), 'Base': journal.skill_rank(state, s['Id']), 'Rank': skill(state, content, s['Id']),
               'Parts': skill_parts(state, content, s['Id']), 'What': s.get('Changes', ''), 'Trained': s.get('Trained', '')} for s in content.get('Skills', [])]
    return attrs, skills


# ---------------------------------------------------------------- the console and the screen

def text(state, content):
    c = ensure(state, content)
    lines = ['---- CHROME ----']
    attrs, skills = sheet_rows(state, content)
    lines.append('Attributes (base > modified, modifier): ' + '  '.join('%s %d>%d (%+d)' % (a['Id'], a['Base'], a['Score'], a['Mod']) for a in attrs))
    if points_open(state, content):
        lines.append('%d attribute point(s) to spend: chrome raise <attribute>' % points_open(state, content))
    p = processor(state, content)
    if p:
        placed = {int(e['Socket']): (rec, e) for rec, e in socketed_chips(state, content)}
        lines.append('%s: %s' % (p['Name'], '  '.join('[%s: %s]' % (s, ('%s%s' % (placed[i][0]['Name'], (' %d charges' % int(placed[i][1]['Charges'])) if placed[i][0]['Kind'] == 'skill' else ''))
                                                                     if i in placed else 'empty') for i, s in enumerate(proc_sockets(state, content)))))
        if proc_bonus_on(state, content):
            lines.append('  Socket bonus on: %s' % (rules(content).get('SocketBonus') or {}).get('ProcessorText', ''))
    else:
        lines.append('No neural processor: chips need one (the clinic fits them).')
    deck = deck_sockets(state, content)
    placed = {int(e['Socket']): rec for rec, e in socketed_plugins(state, content)}
    lines.append('Deck sockets (%s chassis): %s' % (state['Deck'].get('Chassis', 'street'), '  '.join('[%s: %s]' % (s, placed[i]['Name'] if i in placed else 'empty') for i, s in enumerate(deck))))
    drawer = [e for e in c['Chips'] if int(e.get('Socket', -1)) < 0] + [e for e in c['Plugins'] if int(e.get('Socket', -1)) < 0]
    if drawer:
        lines.append('In the drawer: ' + ', '.join(e['Id'] for e in drawer))
    lines.append('chrome shop lists what is for sale; chrome buy <id>; chrome socket <id>; chrome unsocket <id>.')
    return lines


def shop_text(state, content):
    from . import perks
    lines = ['THE CHIP DEN (Clinic Row). Processors, chips, deck plugins:']
    for p in processors(content):
        if perks.vendor_open(state, p, content):
            lines.append('  %-8s %-36s %5d cr  humanity -%d  %s' % (p['Id'], p['Name'], int(p['Price']), int(p['Humanity']), p['What']))
    for chip_ in (c for c in skill_chips(content) if not c.get('Dealer')):
        lines.append('  %-26s %-36s %5d cr  %s socket  %s' % (chip_['Id'], chip_['Name'], int(chip_['Price']), chip_['Colour'], chip_['What']))
    for plug in plugins(content):
        lines.append('  %-10s %-36s %5d cr  %s socket  %s' % (plug['Id'], plug['Name'], int(plug['Price']), plug['Colour'], plug['What']))
    return lines


def command(state, content, words):
    if not words:
        return text(state, content)
    verb, rest = words[0].lower(), ' '.join(words[1:])
    if verb == 'shop':
        return shop_text(state, content)
    if verb == 'buy':
        return buy(state, content, rest)
    if verb == 'socket':
        return socket(state, content, rest)
    if verb in ('unsocket', 'pull'):
        return unsocket(state, content, rest)
    if verb == 'raise':
        return raise_attr(state, content, rest)
    return ['! chrome: shop, buy <id>, socket <id>, unsocket <id>, raise <attribute>']
