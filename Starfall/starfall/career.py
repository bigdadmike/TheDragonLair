"""career.py - making a captain: abilities, homeworld, then a career served in four-year terms (RULINGS-G3 section 1).
Each term: two skills, an event, getting through it, a promotion board, and from the fourth term the years.
Creation can scar you but it cannot kill you. Everybody leaves with the Marigold and her paper."""
from . import core, dice, rng

PHYSICAL = ('STR', 'DEX', 'END')
SCARS = ['a burn down one arm', 'a limp that comes with the cold', 'a plate in the skull', 'two fingers that do not close', 'a cough from bad air',
         'a scar across the jaw']


def rules():
    return core.data()['Creation']


def begin(state):
    from . import talents
    state['Screen'] = 'create'
    state['Create'] = {'Step': 'welcome', 'Rerolls': 2, 'Cash': 0}     # SF-45 (owner 17:02): how you like to play, first
    state['Pc'] = {'Name': '', 'Abilities': {}, 'Skills': {}, 'Level': 1, 'Xp': 0, 'Age': 18, 'Terms': [], 'Rank': 0, 'Career': '', 'Home': '',
                   'Contacts': 0, 'Enemies': 0, 'Scars': [], 'Gear': [], 'Friends': [], 'Allies': []}
    talents.init_pc(state['Pc'])
    state['Marks'] = 0
    state['Shares'] = 0
    _roll_abilities(state)


def _roll_abilities(state):
    state['Pc']['Abilities'] = {a: core.d(2) for a in core.data()['Abilities']}


def ability_line(pc):
    return '  '.join('%s %d (%+d)' % (a, v, core.mod(v)) for a, v in pc['Abilities'].items())


def skills_line(pc):
    return ', '.join('%s %d' % kv for kv in sorted(pc['Skills'].items())) or 'none yet'


def _pct(pc, pair, state=None):
    return dice.odds([(core.mod(pc['Abilities'][pair[0]]), pair[0])] + core.style_parts(state), pair[1])


STYLES = {   # SF-45 (owner 17:02 "a friendly dialogue at beginning ... story heavy, in the thick of it, a master"); Doc's stand-ins, Gandor rules
    'story':  ('For the story', +2, 'You are here for the people, the places and the tale. Every check you make gets +2, shown on the roll.'),
    'thick':  ('In the thick of it', 0, 'The Tailings as the rules write them. Hard, fair, every roll shown.'),
    'master': ('I am a master', 0, 'You have flown this before. Foes come a step tougher, the Trust gives no grace, and you keep one save.'),   # Gandor 18:00 5 / 19:00 (4)
}


DICE = {   # SF-45's second question (owner 17:02 "we then also ask if they want to roll their own dice"; Doc 17:08: port Ashfall's)
    'own': ('I roll my own dice', 'Every roll that is yours waits in the tray until you click the die (or press Space).'),
    'game': ('The game rolls them', 'The game rolls for you. Every roll is still shown.'),
}


def set_style(state, key):
    state['Difficulty'] = key if key in STYLES else 'thick'
    state['Create']['Step'] = 'dice'


def set_dice(state, key):
    state['OwnDice'] = key == 'own'
    state['Create']['Step'] = 'name'


def body(state):
    c, pc = state['Create'], state['Pc']
    step = c['Step']
    if step == 'welcome':
        return ['WELCOME ABOARD.', '',
                'Before we make your captain, one question, so the game fits the way you like to play.',
                'Some come for the story. Some want to be in the thick of it. Some have done this before and want it hard.',
                'You can change your mind later from the CAPTAIN tab.', ''] + [
            '  %s: %s' % (v[0], v[2]) for v in STYLES.values()] + [
            '', 'Every roll is shown, whichever you choose.']
    if step == 'dice':
        return ['ONE MORE QUESTION.', '',
                'Do you want to roll your own dice, or shall the game roll them for you?',
                'A check that is yours waits for you to click the die. You can change your mind later from the CAPTAIN tab.', ''] + [
            '  %s: %s' % v for v in DICE.values()]
    if step == 'name':
        return ['WHO ARE YOU?', '', 'Every captain in the Tailings started as somebody.',
                'Pick a name and build a life term by term, or type your own name in the box.', 'Or take one of three captains who are ready to fly:', ''] + [
            '  %s: %s' % (r['Name'], r['Line']) for r in core.data()['Ready']]
    if step == 'abilities':
        return ['%s, age 18.' % pc['Name'], '', 'Six numbers say what you are made of. Seven is ordinary. Each is two six-sided dice.', '', '  ' + ability_line(pc), '',
                'STR is strength, DEX is quick hands, END is staying power, INT is wits, EDU is schooling, SOC is standing.',
                'You may roll again %d more time%s.' % (c['Rerolls'], '' if c['Rerolls'] == 1 else 's')]
    if step == 'home':
        voice = core.by_file('bridge-lines.json')['Homeworlds']
        return ['WHERE DID YOU GROW UP?', ''] + ['%s: %s %s (%s)' % (h['Name'], h['Pitch'], voice.get(h['Id'], {}).get('Voice', ''), ', '.join(h['Skills']))
                                              for h in core.data()['Homeworlds']]
    if step == 'career':
        lines = ['WHAT DID YOU DO WITH YOUR YOUTH?', '', 'A career runs in four-year terms. Each term you learn two things, something happens, and you have to get through it.',
                 'Fail that and you carry a scar, and choose: pay off, or serve on with the odds a little worse. Nobody dies here.', '']
        for k in core.data()['Careers']:
            lines.append('%s: %s  (you get through a term %d%% of the time)' % (k['Name'], k['Pitch'], _pct(pc, k['Survive'], state)))
        return lines
    if step == 'skill':
        if c.get('Bonus'):                     # the promotion's extra skill, still in the term just served (Doc's hand play:
            return ['PROMOTED. %s in the %s, age %d.' % (core.by_id('Careers', pc['Career'])['Ranks'][pc['Rank']],   # it said TERM 2)
                                                         core.by_id('Careers', pc['Career'])['Name'], pc['Age']), '',
                    'One more skill for the promotion. 1 to pick.', '  Skills: ' + skills_line(pc)]
        return ['TERM %d in the %s. Age %d.' % (len(pc['Terms']) + 1, core.by_id('Careers', pc['Career'])['Name'], pc['Age']), '',
                'Choose what you worked at. %d to pick.' % c['Picks'], '  Skills: ' + skills_line(pc)]
    if step == 'event':
        ev = events(pc['Career'])[c['Event']]
        return [ev['Title'].upper() + '.', ''] + ev['Text']
    if step == 'after':
        k = core.by_id('Careers', pc['Career'])
        return ['You are %d, %s in the %s, with %d term%s behind you.' % (pc['Age'], k['Ranks'][pc['Rank']], k['Name'], len(pc['Terms']),
                                                                       '' if len(pc['Terms']) == 1 else 's'), '',
                '  ' + ability_line(pc), '  Skills: ' + skills_line(pc), '',
                'Stay in for another term, or pay off and go your own way? Longer service means more skills and a bigger pay-off,',
                'but from the fourth term on, the years start to tell.']
    if step == 'payoff':
        left = _cash_left(state)
        return ['PAYING OFF.', '', 'You have %d roll%s left. Before each, choose cash or a benefit. (%d cash roll%s left.)' % (
            c['Rolls'], '' if c['Rolls'] == 1 else 's', left, '' if left == 1 else 's'),
            'So far: %s and %d ship share%s. Each share takes %s off the paper on your ship.' % (
                core.mk(state['Marks']), state['Shares'], '' if state['Shares'] == 1 else 's', core.mk(core.data()['Paper']['PerShare']))]
    if step == 'tail':
        return ['THE TAIL.', '', 'Forty worlds past the edge of the old charts. Fly the one the story was written on, or a new one: the',
                'ports the story needs stay where they are, and every other world, holder and lane is somewhere new. A seed',
                'is a Tail: give the same number to a friend and they fly the same map. (Type a seed to fly that one.)']
    if step == 'ship':
        return ['YOUR SHIP.', '', 'She is a Tern-class packet, 200 tons, forty years old, and mostly the Greyline Trust\'s.',
                'The last owner called her the Marigold. Keep the name or give her another.']
    return []


def _cash_left(state):
    r, pc = rules(), state['Pc']
    return r['MaxCashFor'].get(pc['Career'], r['MaxCash']) - state['Create']['Cash']


def options(state):
    c, pc = state['Create'], state['Pc']
    step = c['Step']
    if step == 'welcome':
        return [('%s. (%s)' % (v[0], ('%+d to your checks' % v[1]) if v[1] else ('foes a step tougher, no grace from the Trust' if k == 'master' else 'the rules as written')), 'style:' + k) for k, v in STYLES.items()]
    if step == 'dice':
        return [('%s.' % v[0], 'dice:' + k) for k, v in DICE.items()]
    if step == 'name':
        return [('Fly as %s, a ready captain.' % r['Name'], 'ready:%d' % i) for i, r in enumerate(core.data()['Ready'])] + [
            ('Build a life as %s.' % n, 'name:' + n) for n in core.data()['Names'][:5]]
    if step == 'abilities':
        return [('Keep these.', 'keep')] + ([('Roll again.', 'reroll')] if c['Rerolls'] > 0 else [])
    if step == 'home':
        return [(h['Name'], 'home:' + h['Id']) for h in core.data()['Homeworlds']]
    if step == 'career':
        return [(k['Name'], 'career:' + k['Id']) for k in core.data()['Careers']] + [('Quick Captain (skip to the will)', 'quick_captain')]
    if step == 'skill':
        return [('%s: %s' % (s, core.skill_use(s)), 'skill:' + s) for s in core.by_id('Careers', pc['Career'])['Skills']]
    if step == 'event':
        return [(ch['Text'], 'event:%d' % i) for i, ch in enumerate(events(pc['Career'])[c['Event']]['Choices'])]
    if step == 'after':
        o = []
        if len(pc['Terms']) < rules()['MaxTerms'] and not c.get('Out'):
            o.append(('Serve another term.', 'term'))
        return o + [('Pay off. Time to fly my own ship.', 'payoff')]
    if step == 'payoff':
        return ([('Take cash.', 'cash')] if _cash_left(state) > 0 else []) + [('Take a benefit.', 'benefit')]
    if step == 'ship':
        return [(n, 'ship:' + n) for n in core.data()['ShipNames'][:6]]
    if step == 'tail':                                    # owner 13:40: a seeded Tail, or the charted one
        return [('Fly a new Tail, seed %d. The story\'s ports stay where they are; the rest is new.' % c['TailSeed'], 'tail:%d' % c['TailSeed']),
                ('Roll another seed.', 'reseed'), ('Fly the Charter\'s chart (seed 0), the map the story was written on.', 'tail:charted')]
    return []


def act(state, cmd):
    c, pc, out = state['Create'], state['Pc'], state['Out']
    step = c['Step']
    verb, _, arg = cmd.partition(':')
    if step == 'welcome':
        set_style(state, arg if verb == 'style' else 'thick')
        out.append('%s: %s' % (STYLES[state['Difficulty']][0], STYLES[state['Difficulty']][2]))
        return
    if step == 'dice':
        set_dice(state, arg if verb == 'dice' else 'game')
        out.append('%s. %s' % DICE['own' if state['OwnDice'] else 'game'])
        return
    if step == 'name' and verb == 'ready' and arg.isdigit() and int(arg) < len(core.data()['Ready']):
        r = core.data()['Ready'][int(arg)]
        pc.update({'Name': r['Name'], 'Abilities': dict(r['Abilities']), 'Skills': dict(r['Skills']), 'Age': r['Age'], 'Rank': r['Rank'], 'Career': r['Career'],
                   'Home': r['Home'], 'Terms': [{'Career': r['Career'], 'Ok': True}] * r['Terms'], 'Contacts': 1})
        state['Marks'], state['Shares'] = rules()['ReadyCash'], 1
        out.append('%s. %s' % (r['Name'], r['Line']))
        out.append('In hand: %s and one ship share.' % core.mk(rules()['ReadyCash']))
        c['Step'] = 'ship'
    elif step == 'name' and verb == 'name' and arg.strip():
        pc['Name'] = arg.strip()[:24]
        c['Step'] = 'abilities'
    elif step == 'abilities' and verb == 'reroll' and c['Rerolls'] > 0:
        c['Rerolls'] -= 1
        _roll_abilities(state)
    elif step == 'abilities' and verb == 'keep':
        c['Step'] = 'home'
    elif step == 'home' and verb == 'home' and core.by_id('Homeworlds', arg):
        pc['Home'] = arg
        for s in core.by_id('Homeworlds', arg)['Skills']:
            pc['Skills'].setdefault(s, 0)
            out.append('  + %s 0 (trained)' % s)
        c['Step'] = 'career'
    elif step == 'career' and verb == 'quick_captain':
        r = core.data()['Ready'][0]
        for s, v in r['Skills'].items():
            pc['Skills'][s] = max(pc['Skills'].get(s, -1), v)
        pc.update({'Age': r['Age'], 'Rank': r['Rank'], 'Career': r['Career'],
                   'Terms': [{'Career': r['Career'], 'Ok': True}] * r['Terms'], 'Contacts': max(pc.get('Contacts', 0), 1)})
        state['Marks'], state['Shares'] = rules()['ReadyCash'], 1
        out.append('Quick Captain: %s skips straight to the will with %s and one ship share.' % (pc['Name'], core.mk(rules()['ReadyCash'])))
        c['Step'] = 'ship'
    elif step == 'career' and verb == 'career' and core.by_id('Careers', arg):
        pc['Career'] = arg
        out.append('You sign the papers.')
        _start_term(state)
    elif step == 'skill' and verb == 'skill' and arg in core.by_id('Careers', pc['Career'])['Skills']:
        core.learn(pc, arg, out, cap=rules()['SkillCap'])
        c['Picks'] -= 1
        if c['Picks'] <= 0:
            if c.pop('Bonus', False):
                c['Step'] = 'after'
            else:
                _event_start(state)
    elif step == 'event' and verb == 'event' and arg.isdigit() and int(arg) < len(events(pc['Career'])[c['Event']]['Choices']):
        ch = events(pc['Career'])[c['Event']]['Choices'][int(arg)]
        if ch['Result']:
            out.append(ch['Result'])
        _apply(state, ch['Codes'])
        _finish_term(state)
    elif step == 'after' and verb == 'term' and len(pc['Terms']) < rules()['MaxTerms'] and not c.get('Out'):
        _start_term(state)
    elif step == 'after' and verb == 'payoff':
        c['Rolls'] = len(pc['Terms']) + pc['Rank'] // 2
        c['Step'] = 'payoff'
    elif step == 'payoff' and verb in ('cash', 'benefit'):
        if verb == 'cash' and _cash_left(state) <= 0:
            return
        _payout(state, verb)
        c['Rolls'] -= 1
        if c['Rolls'] <= 0:
            c['Step'] = 'ship'
    elif step == 'ship' and verb == 'ship' and arg.strip():
        c['ShipName'] = arg.strip()[:24]
        c['TailSeed'] = rng.randint(1000, 999999)
        c['Step'] = 'tail'
    elif step == 'tail' and verb == 'reseed':
        c['TailSeed'] = rng.randint(1000, 999999)
    elif step == 'tail' and verb == 'tail' and arg:
        from . import game
        game.launch(state, c['ShipName'], None if arg in ('charted', '0') or not arg.strip().isdigit() or int(arg) == 0 else int(arg))


def _start_term(state):
    state['Create'].update({'Step': 'skill', 'Picks': 2})


def events(career_id):
    return core.by_file('events.json')[career_id]


def _event_start(state):
    """One of the career's six scenes, none twice."""
    c, pc = state['Create'], state['Pc']
    pool = [i for i in range(len(events(pc['Career']))) if [pc['Career'], i] not in c.setdefault('Seen', [])]
    if not pool:
        return _finish_term(state)
    i = rng.choice(pool)
    c['Seen'].append([pc['Career'], i])
    c.update({'Step': 'event', 'Event': i})


CODE_HINT = {'G-SKILL': '+ %s', 'G-CASH': '+ %s mk', 'G-CONTACT': 'a friend', 'G-RANK': 'the board will notice', 'G-STANDING': 'standing with %s',
             'G-SECRET': 'you learn something', 'G-KIT': 'something to keep', 'G-ALLY': 'a hand for later', 'G-ABILITY': '%s +1', 'G-SHARE': 'a ship share',
             'C-STANDING': 'it costs you with %s', 'C-RANK': 'it will cost you with the board', 'C-RECORD': 'a Charter record', 'C-DEBT': 'a debt of %s mk',
             'C-SCAR': 'it will hurt', 'C-ENEMY': 'an enemy', 'C-TERM': 'it ends this career', 'C-TIME': 'four more years', 'C-NOTHING': 'nothing changes'}


SECRETS = {   # GEM-505: say what it is she knows (the story scenes do not ask yet)
    'sorrow-was-a-muster': 'a world was cleared to make room for a fleet',
    'lastlight-listens-inward': 'the dish at Lastlight listens to the Shoal',
    'shoal-count-wrong': 'there are more hulls in the Shoal than the chart says',
    'shoal-cut-twice': 'whoever cut that chart cut the Shoal twice',
}


def _apply(state, codes):
    c, pc, out = state['Create'], state['Pc'], state['Out']
    names = core.data()['GroupNames']
    for code, arg in codes:
        if code == 'G-SKILL':
            core.learn(pc, arg, out, cap=rules()['SkillCap'])
        elif code == 'G-ABILITY':
            pc['Abilities'][arg] += 1
            out.append('  %s +1' % arg)
        elif code == 'G-CASH':
            n = int(arg.replace(',', ''))
            state['Marks'] += n
            out.append('  + %s' % core.mk(n))
        elif code == 'G-CONTACT':
            pc['Contacts'] += 1
            pc['Friends'].append(arg)
            out.append('  + a contact: %s' % arg)
        elif code == 'G-ALLY':
            pc['Allies'].append(arg)
            out.append('  + %s will sign on with you one day, cheap' % arg)
        elif code == 'G-RANK':
            c['Board'] = c.get('Board', 0) + 4
            out.append('  The promotion board will look kindly on this term.')
        elif code == 'C-RANK':
            c['Board'] = c.get('Board', 0) - 4
            out.append('  The promotion board will remember this term.')
        elif code == 'G-SHARE':
            state['Shares'] += 1
            out.append('  + one ship share')
        elif code in ('G-STANDING', 'C-STANDING'):
            name, betray = arg.split(',')[0].strip(), 'betrayal' in arg
            gid = names.get(name)
            n = 2 if code == 'G-STANDING' else (-4 if betray else -2)
            if gid:
                state.setdefault('Rep', {})[gid] = state.get('Rep', {}).get(gid, 0) + n
                out.append('  Standing with %s %+d' % (core.group(gid)['Name'], n))
        elif code == 'G-KIT':
            pc['Gear'].append(arg.replace(' from the gear list', ''))
            out.append('  + %s' % arg.replace(' from the gear list', ''))
        elif code == 'G-SECRET':
            state.setdefault('Flags', []).append(arg)
            out.append('  You know something now: %s.' % SECRETS.get(arg, 'what was done, and that it was hidden'))
        elif code == 'C-SCAR':
            a = arg if arg in PHYSICAL else rng.choice(PHYSICAL)
            pc['Abilities'][a] = max(rules()['Floor'], pc['Abilities'][a] - 1)
            pc['Scars'].append('a mark from %s' % events(pc['Career'])[c['Event']]['Title'].lower())
            out.append('  %s -1' % a)
        elif code == 'C-ENEMY':
            pc['Enemies'] += 1
            state.setdefault('Enemies', []).append(arg)
            out.append('  + an enemy, who will be out there with a ship')
        elif code == 'C-DEBT':
            n = int(arg.replace(',', ''))
            state['Debt'] = state.get('Debt', 0) + n
            out.append('  A debt of %s goes onto the Trust\'s books against your name.' % core.mk(n))
        elif code == 'C-RECORD':
            if 'record' not in state.setdefault('Flags', []):
                state['Flags'].append('record')
            out.append('  A Charter record. Customs will read it.')
        elif code == 'C-TERM':
            c['Out'] = True
            out.append('  This is your last term in the service.')
        elif code == 'C-TIME':
            pc['Age'] += 4
            out.append('  Four more years go by.')


def _finish_term(state):
    c, pc, out = state['Create'], state['Pc'], state['Out']
    k = core.by_id('Careers', pc['Career'])
    n = len(pc['Terms']) + 1
    do = {'advance': c.pop('Board', 0)}
    out.append('')
    ok = core.ability_check(state, k['Survive'][0], k['Survive'][1] + c.get('Harder', 0), 'getting through term %d' % n)
    pc['Age'] += 4
    pc['Terms'].append({'Career': pc['Career'], 'Ok': ok})
    c['Step'] = 'after'
    if not ok:
        a = rng.choice(PHYSICAL)
        pc['Abilities'][a] = max(rules()['Floor'], pc['Abilities'][a] - 1)
        scar = rng.choice(SCARS)
        pc['Scars'].append(scar)
        out.append('It goes badly. You come out of it alive, with %s (%s -1).' % (scar, a))
        out.append('The service will keep you if you want to stay, though you will never be quite as quick. Or you can pay off now.')
        c['Harder'] = c.get('Harder', 0) + 1
        return
    if pc['Rank'] < 6:
        roll = rng.randint(1, 20)
        dc = rules()['AdvanceDC'] + pc['Rank']
        parts = [(core.mod(pc['Abilities'][k['Advance']]), k['Advance']), (do.get('advance', 0), 'the event')]
        out += dice.check_lines('%s, promotion board' % pc['Name'], roll, parts, dc)
        if dice.passed(roll, parts, dc):
            pc['Rank'] += 1
            out.append('Promoted: %s. One more skill this term.' % k['Ranks'][pc['Rank']])
            c.update({'Step': 'skill', 'Picks': 1, 'Bonus': True})
    if n >= 4:
        dc = rules()['AgingDC'][str(n)]
        roll = rng.randint(1, 20)
        parts = [(core.mod(pc['Abilities']['END']), 'END')]
        out += dice.check_lines('%s, the years' % pc['Name'], roll, parts, dc)
        if not dice.passed(roll, parts, dc):
            hits = 2 if dice.total(roll, parts) <= dc - 5 else 1
            for a in rng.shuffled(list(PHYSICAL))[:hits]:
                pc['Abilities'][a] = max(rules()['Floor'], pc['Abilities'][a] - 1)
                out.append('The years take their bit: %s -1.' % a)


def _payout(state, kind):
    c, pc, out = state['Create'], state['Pc'], state['Out']
    r = rules()
    roll = rng.randint(1, 20)
    bonus = 2 if pc['Rank'] >= 5 and not c.get('Out') else 0
    if kind == 'cash':
        bonus += 1 if pc['Career'] == 'merchant' else 0
        c['Cash'] += 1
        got = core.table(r['Cash'], roll + bonus)
        state['Marks'] += got
        out += dice.note('Pay-off, cash: d20 %d%s = %d.' % (roll, (' %+d' % bonus) if bonus else '', roll + bonus))
        out.append('Cash: %s.' % core.mk(got))
        return
    bonus += 1 if pc['Career'] in ('scholar', 'agent') else 0
    b = core.table(r['Benefits'], roll + bonus)
    out += dice.note('Pay-off, benefit: d20 %d%s = %d.' % (roll, (' %+d' % bonus) if bonus else '', roll + bonus))
    k = core.by_id('Careers', pc['Career'])
    if b == 'kit':
        pc['Gear'].append(r['Kits'][pc['Career']])
        from . import gear
        got = gear.give_kit(pc)                                 # SF-20: the kit's things (Dexter's Kits)
        out.append('Benefit: you keep %s.%s' % (r['Kits'][pc['Career']], ('  In it: %s.' % ', '.join(got)) if got else ''))
    elif b == 'contact':
        pc['Contacts'] += 1
        out.append('Benefit: an old friend who owes you one favour. (+1 contact)')
    elif b == 'skill':
        core.learn(pc, rng.choice(k['Skills']), out, cap=r['SkillCap'])
    elif b == 'debt':
        state['Marks'] += r['Debt']
        out.append('Benefit: somebody finally pays you what they owe. %s.' % core.mk(r['Debt']))
    elif b == 'ability':
        a = rng.choice(['SOC', 'EDU', 'INT'])
        pc['Abilities'][a] += 1
        out.append('Benefit: %s +1.' % a)
    else:
        n = 2 if b == 'share2' else 1
        state['Shares'] += n
        out.append('Benefit: %d ship share%s.' % (n, '' if n == 1 else 's'))
