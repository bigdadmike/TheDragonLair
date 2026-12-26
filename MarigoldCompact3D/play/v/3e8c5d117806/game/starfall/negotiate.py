"""negotiate.py - NEGOTIATION, terms on the table (owner 17:48 via Doc 17:52; Gandor RULINGS 18:00 item 2; Shakespeare's
negotiation-lines.md part 1, e729aa64; NetRunner 2026-12-02). v1: COMMISSIONS. Jobs, freight and fares are not built yet.

THE TERMS on the table (each shown, each a button with its odds):
  PAY (+10% a step), ADVANCE (paid up front, 0-50% of the pay, +25% of the pay a step), SALVAGE SHARE (+10 points a
  step), SUPPORT (repairs at the client's yard), DEADLINE (+25% of the days a step), HIRING ALLOWANCE (the client pays one
  hand's wage for the job, at signing).
TRIES: three a commission. Each is Broker or Persuade (her better) against DC 12, +2 for each try after the first.
  PASS: the term moves one step. FAIL: nothing moves. FAIL BY 5: the client cools, one try fewer.
  NATURAL 1: that term WORSENS a step and the client is wary; 1 in 3 the client walks (the commission leaves the board).
DIFFICULTIES: each commission states one or two (on time; no losses: her hull at half or better at the end; cargo whole,
  for a courier). Each one met pays +15% of the pay. (This replaces the old flat 25% bonus for "on time".)
The commission board is at every port with a board (Gandor: s9), not only hubs and Charter ports.
The old clause sliders (pay for salvage, salvage for pay, support for pay) are replaced by these terms."""
import zlib

from . import core, dice, rng, talents

DC, STEP_DC = 12, 2
TRIES = 3
COOL_BY = 5
WALK_IN = 3
PAY_STEP, ADVANCE_STEP, ADVANCE_MAX, SALVAGE_STEP, DEADLINE_STEP = 10, 25, 50, 10, 25
HARD_BONUS = 15
WAGE = 1200                       # one hand's wage a cycle (a pilot or an engineer at the hiring hall)
HARD = {'time': 'on time', 'losses': 'no losses (her hull at half or better)', 'cargo': 'the cargo whole'}
TERMS = ['pay', 'advance', 'salvage', 'support', 'deadline', 'allowance']


def ensure(t):
    """The negotiation's own fields on a commission offer; the difficulties are drawn by a hash (the dice are untouched)."""
    if 'Tries' in t:
        return t
    t.update({'Tries': TRIES, 'Pushes': 0, 'Advance': 0, 'Allowance': False, 'Wary': False, 'Base': int(t['Pay'])})
    h = zlib.crc32(('%s|%s|%s|%s' % (t.get('Kind'), t.get('Target'), t.get('By'), t.get('Pay'))).encode())
    pool = ['time', 'losses'] if t.get('Kind') != 'courier' else ['time', 'cargo']
    first = pool[h % 2]
    t['Hard'] = [first] + ([p for p in pool if p != first] if (h >> 3) % 2 else [])
    return t


def skill(state):
    pc = state['Pc']
    return 'Broker' if core.rank(pc, 'Broker') >= core.rank(pc, 'Persuade') else 'Persuade'


def dc(t):
    return DC + STEP_DC * int(t.get('Pushes', 0))


def _parts(state):
    parts = core.skill_parts(state['Pc'], skill(state)) + talents.diplomacy_parts(state)
    d = {'story': 2}.get(state.get('Difficulty'), 0)
    if d:
        parts.append((d, 'story setting' if d > 0 else 'master setting'))
    return parts


def odds(state, t):
    return dice.odds(_parts(state), dc(t))


def can(t, term):
    if term == 'advance':
        return t['Advance'] < ADVANCE_MAX
    if term == 'salvage':
        return t['Salvage'] < 100
    if term == 'support':
        return not t['Support']
    if term == 'allowance':
        return not t['Allowance']
    return True


def step_words(t, term):
    return {'pay': 'the pay +%d%%' % PAY_STEP, 'advance': '%d%% of it up front' % min(ADVANCE_MAX, t['Advance'] + ADVANCE_STEP),
            'salvage': 'salvage %d%%' % min(100, t['Salvage'] + SALVAGE_STEP), 'support': 'repairs at their yard',
            'deadline': '%d%% more days' % DEADLINE_STEP, 'allowance': 'one hand\'s wage paid by them'}[term]


LINES = {   # Shakespeare's negotiation-lines.md part 1: what you say, and the patron's answers (pass, fail, natural 1)
    'pay': ('"More money."', '"Fine," the agent says, and changes the figure.', '"That\'s the figure," the agent says. It stays.',
            '"Now I\'m offended," the agent says, and takes a tenth off.'),
    'advance': ('"Some of it up front."', '"{pct} percent now," the agent agrees. "Don\'t make me regret it."', '"On delivery. Same as everyone."',
                '"You need money that badly? Then the advance is off, and so is the trust."'),
    'salvage': ('"We keep what we find."', '"{pct} percent of it. No more."', '"Mine. All of it."', '"You\'ll hand over your own spares if you lose any of mine."'),
    'support': ('"Repairs at your yard, on your account."', '"Our yard, our account. Don\'t wreck her on purpose."', '"You fix your own ship."',
                '"You fix your own ship. And mind the paint."'),
    'deadline': ('"More days."', '"A quarter again. No more."', '"The date is the date."', '"Now I want it sooner."'),
    'allowance': ('"Pay for one more hand."', '"One hand\'s wage, for the job. Pick well."', '"Crew is your business."', '"Crew is your business. Yours alone."'),
}


def options(state, t, i):
    """The buttons on one commission: sign, the terms that can still move, walk away."""
    ensure(t)
    o = [('Sign it.', 'sign:%d' % i)]
    if talents.cold_calc_ready(state):
        o.append(('Cold Calculation: force +10% pay. (once a cycle, no roll)', 'coldcalc:%d:pay' % i))
        o.append(('Cold Calculation: bank +1 Favor. (once a cycle, no roll)', 'coldcalc:%d:favor' % i))
    if t['Tries'] > 0:
        pct = odds(state, t)
        for term in TERMS:
            if can(t, term):
                o.append(('Push for %s. (%s %d%%; %d tr%s left; a natural 1 sours it)' % (
                    step_words(t, term), skill(state), pct, t['Tries'], 'y' if t['Tries'] == 1 else 'ies'), 'push:%d:%s' % (i, term)))
    return o


def lines(state, t):
    """What is on the table, for the commission's screen."""
    ensure(t)
    from . import commissions
    adv = t['Pay'] * t['Advance'] // 100
    out = ['THE TERMS:',
           '  Pay %s%s.' % (core.mk(t['Pay']), (', %s of it up front' % core.mk(adv)) if adv else ''),
           '  Salvage %d%%. %s' % (t['Salvage'], 'Repairs at their yard, on their account.' if t['Support'] else 'Repairs are yours.'),
           '  Due day %d.%s' % (t['By'], ' They pay one hand\'s wage for the job (%s).' % core.mk(allowance(t)) if t['Allowance'] else ''),
           '  THE HARD PART, +%d%% of the pay each: %s.' % (HARD_BONUS, '; '.join(HARD[h] for h in t['Hard'])),
           '  %d tr%s at the terms left%s.' % (t['Tries'], 'y' if t['Tries'] == 1 else 'ies', '; the agent is wary of you' if t['Wary'] else '')]
    return out


def allowance(t):
    return WAGE * max(1, (int(t['Weeks']) + 3) // 4)


def push(state, offers, t, term):
    """One try at one term. Returns nothing; the result is in Out (and the offer may be gone)."""
    ensure(t)
    out = state['Out']
    if t['Tries'] <= 0 or term not in TERMS or not can(t, term):
        return
    say, ok_line, no_line, one_line = LINES[term]
    out.append('You: %s' % say)
    d, parts = dc(t), _parts(state)
    roll = rng.randint(1, 20)
    out.extend(dice.check_lines('%s, the %s' % (state['Pc']['Name'], term), roll, parts, d))
    t['Tries'] -= 1
    t['Pushes'] += 1
    total = roll + sum(a for a, _ in parts)
    if roll == 1:
        _worse(t, term)
        t['Wary'] = True
        out.append(one_line)
        if rng.randint(1, WALK_IN) == 1:
            out.append('The agent gathers the papers. "I\'ll find a captain who wants work."')
            if t in offers:
                offers.remove(t)
            state['Sub'] = 'hall'
        return
    if dice.passed(roll, parts, d):
        _better(t, term)
        out.append(ok_line.replace('{pct}', str(t['Advance'] if term == 'advance' else t['Salvage'])))
        return
    out.append(no_line)
    if total <= d - COOL_BY and t['Tries'] > 0:
        t['Tries'] -= 1
        out.append('The agent sits back. "One more try, Captain, and then I\'ll take it or leave it."' if t['Tries'] else
                   'The agent sits back. "Take it or leave it."')


def _better(t, term):
    if term == 'pay':
        t['Pay'] = int(t['Pay'] * (100 + PAY_STEP) / 100.0)
    elif term == 'advance':
        t['Advance'] = min(ADVANCE_MAX, t['Advance'] + ADVANCE_STEP)
    elif term == 'salvage':
        t['Salvage'] = min(100, t['Salvage'] + SALVAGE_STEP)
    elif term == 'support':
        t['Support'] = True
    elif term == 'deadline':
        t['By'] = int(t['By']) + max(1, 7 * int(t['Weeks']) * DEADLINE_STEP // 100)
    elif term == 'allowance':
        t['Allowance'] = True


def _worse(t, term):
    """A natural 1: that term a step worse (or the pay, when the term has nowhere to fall)."""
    if term == 'advance' and t['Advance'] > 0:
        t['Advance'] = 0
    elif term == 'salvage' and t['Salvage'] > 0:
        t['Salvage'] = max(0, t['Salvage'] - SALVAGE_STEP)
    elif term == 'deadline':
        t['By'] = int(t['By']) - max(1, 7 * int(t['Weeks']) * DEADLINE_STEP // 100)
    else:
        t['Pay'] = int(t['Pay'] * (100 - PAY_STEP) / 100.0)


def on_sign(state, t):
    """At signing: the advance and the hiring allowance are paid now. Returns the lines."""
    ensure(t)
    out = []
    adv = t['Pay'] * t['Advance'] // 100
    t['Paid'] = adv
    if adv:
        state['Marks'] += adv
        out.append('The advance: %s, in your hand now. The rest on completion.' % core.mk(adv))
    if t['Allowance']:
        state['Marks'] += allowance(t)
        out.append('The hiring allowance: %s for one more hand, paid now.' % core.mk(allowance(t)))
    if adv or t['Allowance']:
        from . import selwood
        selwood.earned(state, adv + (allowance(t) if t['Allowance'] else 0))
    t['HullAtStart'] = state['Ship']['MaxHp']
    return out


def hard_met(state, t, late):
    """Which of the commission's difficulties were met (at its close)."""
    ensure(t)
    ship = state['Ship']
    met = []
    for h in t['Hard']:
        if h == 'time' and not late:
            met.append(h)
        elif h == 'losses' and ship['Hp'] * 2 >= ship['MaxHp']:
            met.append(h)
        elif h == 'cargo' and not t.get('CargoLost'):
            met.append(h)
    return met
