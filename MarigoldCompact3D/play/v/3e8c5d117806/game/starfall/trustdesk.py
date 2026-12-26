"""trustdesk.py - REFINANCING AT THE TRUST (owner 17:48 via Doc 17:52; Gandor RULINGS 18:00 item 3; Shakespeare's
negotiation-lines.md part 3, e729aa64; NetRunner 2026-12-02).

At a Trust office (a hub: "Pay at any Trust office (a hub)"), the Trust lends against the ship:
  THE DRAW: up to 15% of her UNMORTGAGED value (her used price less what is owed on the paper). Admin STANDARD (12) for the
  full 15%; a miss, 10%. The odds are on the button.
  THE FEE: 5% of the draw, kept by the Trust. THE PAPER: the draw is added to the balance, and the payment rises by
  draw / 50 (the paper's own count of payments).
  WHEN: once every 168 days, never while a payment is missed, and only while something is still owed and there is value
  to lend against.
state['Refi'] = the day of the last refinance."""
from . import core, dice, rng, ship as shipmod, talents

FULL, SHORT = 15, 10
FEE = 5
DC = 12
EVERY = 168


def unmortgaged(state):
    ship = state['Ship']
    return max(0, shipmod.price_used(ship['Hull']) - int(ship['Balance'])) + talents.collateral_bonus(state)


def office(here):
    return here.get('Pattern') == 'hub'


def why_not(state, here):
    ship = state['Ship']
    if not office(here):
        return 'the Trust lends only at a Trust office (a hub)'
    if int(ship.get('Missed', 0)) > 0:
        return 'not while a payment is missed'
    last = state.get('Refi')
    if last is not None and int(state['Day']) - int(last) < EVERY:
        return 'once every %d days; the next on day %d' % (EVERY, int(last) + EVERY)
    if unmortgaged(state) * SHORT // 100 <= 0:
        return 'nothing of her is the Trust\'s to lend against'
    return ''


def _parts(state):
    parts = core.skill_parts(state['Pc'], 'Admin')
    d = {'story': 2}.get(state.get('Difficulty'), 0)
    if d:
        parts.append((d, 'story setting' if d > 0 else 'master setting'))
    return parts


def options(state, here):
    if why_not(state, here):
        return []
    u = unmortgaged(state)
    full, short = u * FULL // 100, u * SHORT // 100
    return [('Refinance at the Trust\'s brass door. (Admin %d%%: %s, %d%% of what she is worth over the paper; a miss, %s; '
             'a %d%% fee; the payment rises by a fiftieth of the draw)' % (dice.odds(_parts(state), DC), core.mk(full), FULL, core.mk(short), FEE),
             'refi')]


def act(state, here):
    out, ship = state['Out'], state['Ship']
    no = why_not(state, here)
    if no:
        out.append('The clerk shakes her head: %s.' % no)
        return
    u = unmortgaged(state)
    out.append('The clerk: "Refinancing, Captain? The Trust will lend you up to %d%% of the ship\'s unmortgaged value. Sign here, '
               'and here, and here."' % FULL)
    roll = rng.randint(1, 20)
    parts = _parts(state)
    out.extend(dice.check_lines('%s, the Trust\'s forms' % state['Pc']['Name'], roll, parts, DC))
    pct = FULL if dice.passed(roll, parts, DC) else SHORT
    draw = u * pct // 100
    fee = draw * FEE // 100
    rise = draw // core.data()['Paper']['Payments']
    if int(ship['Balance']) <= 0:                         # M-10: she was paid for, so the old payment does not come back with the new paper
        ship['Payment'] = 0
        from . import ship as _s
        _s.idle_paper(state)
    ship['Balance'] = int(ship['Balance']) + draw
    ship['Payment'] = int(ship['Payment']) + rise
    state['Marks'] += draw - fee
    state['Refi'] = int(state['Day'])
    out.append('%d%%: %s drawn against her, %s to the Trust as its fee, %s in your hand. The payment is %s now.' % (
        pct, core.mk(draw), core.mk(fee), core.mk(draw - fee), core.mk(ship['Payment'])))
    out.append('The clerk stamps it. The brass door closes behind you a little louder than before.')
    out.append('%s> The log has the paper at %s.' % (ship['Name'], core.mk(ship['Balance'])))
    from . import captlog
    captlog.note(state, 'Refinanced at %s: %s drawn (%d%%), the payment %s.' % (here['Name'], core.mk(draw), pct, core.mk(ship['Payment'])))
