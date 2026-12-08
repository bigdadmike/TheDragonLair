"""selwood.py - THE SHARK'S BAILOUT (owner 17:48 via Doc 17:52; Gandor RULINGS 18:00 item 4 and item 5; Shakespeare's
negotiation-lines.md part 4, e729aa64; NetRunner 2026-12-02). Starfall's own: the shared den.py is not touched.

THE FIRST TIME the Trust would take the ship (three missed payments, and not the 24,000 to pay them off), Mister Selwood is
at the Trust's counter. He clears it: he pays the Trust's crew their 24,000 against the balance, and the misses are gone.
HIS PRICE:
  a CUT of her earnings for 6 settlements (168 days, one every 28 days from the deal): base 20%, +10 points if her net
  worth is under 20,000 (Gandor 19:00 dropped the "+10 if he clears more than half her cash": it always applied);
  a STAKE of 50% of her net value now, taken out of the ship when she is traded in (or lost).
  EARNINGS (NetRunner's reading, for Gandor): trade PROFIT (what a lot sold for over what it cost), job, commission and
  freight PAY. Not the gross of a sale: 20% of the gross would take more than most loops make.
  NET VALUE: marks, cargo at base price, and her equity in the ship (used price less the paper).
BARGAIN: Persuade STANDARD (12), two tries; each pass takes 5 points off the cut OR 10 off the stake (her choice); a
natural 1 adds 5 to the cut. The odds are on the buttons.
MISS HIS CUT (not the money on the day it falls): the first time, his people meet her in the Long (a hull with no
transponder at the next arrival: a fight); the second time he sells the debt to the Red Wake (Wake standing -3, the
deal ends, and the Wake keep the stake).
ONCE A GAME (Gandor 18:00 4); the second time the Trust takes her. FOR THE STORY (18:00 5): he always comes. RECKLESS (G9).
State: state['Selwood'] = {'Cut', 'Stake', 'Left', 'Next', 'Missed', 'Since', 'Done'}; state['SharkOffer'] while he
waits for her answer (Screen 'shark')."""
from . import core, rng

BASE_CUT, POOR_CUT = 20, 10
POOR = 20000
STAKE = 50
SETTLEMENTS, EVERY = 6, 28
TRIES, DC = 2, 12
CUT_STEP, STAKE_STEP, NAT1_CUT = 5, 10, 5


def net_value(state):
    from . import ship as shipmod, trade
    ship = state['Ship']
    cargo = sum(n * trade.good(g)['Base'] for g, n in ship['Cargo'].items() if trade.good(g))
    return int(state['Marks'] + cargo + max(0, shipmod.price_used(ship['Hull']) - ship['Balance']))


def will_come(state):
    """Once a game; always For the story."""
    return state.get('Difficulty') == 'story' or 'selwood-bailout' not in state.get('Flags', [])


def offer(state, clears):
    """Called where the Trust would take the ship. Opens his offer (Screen 'shark') and returns True, or False."""
    if not will_come(state) or (state.get('Selwood') and not state['Selwood'].get('Done')):
        return False
    net = net_value(state)
    cut = BASE_CUT + (POOR_CUT if net < POOR else 0)        # Gandor 19:00: the "+10 if he clears more than half her cash" is dropped
    state['SharkOffer'] = {'Clears': int(clears), 'Cut': cut, 'StakePct': STAKE, 'Net': max(0, net), 'Tries': TRIES}
    state['SharkBack'] = state['Screen']
    state['Screen'] = 'shark'
    return True


def stake_of(o):
    return o['Net'] * o['StakePct'] // 100


def body(state):
    o = state['SharkOffer']
    return ['THE GREYLINE TRUST, THE COUNTER.', '',
            'The Trust\'s notice is on the board. At the counter, beside the clerk with the papers, stands Mister Selwood in his '
            'good grey coat, alone, polite.',
            'Mister Selwood> "Captain. I understand the Trust is about to take your ship. I\'d hate to see that. I can make the '
            'Trust go away tonight. In return I want %d%% of what you earn for %d settlements, and a lien on %s, half of what '
            'you\'re worth. The less you have, the more I\'ll want. That\'s not cruelty. That\'s arithmetic."' % (
                o['Cut'], SETTLEMENTS, core.mk(stake_of(o))), '',
            'HIS TERMS: he pays the Trust %s and your misses are cleared. You pay him %d%% of your earnings (trade profit, job and '
            'freight pay) at each settlement, every %d days, %d times; and he takes %s (%d%% of your net worth, %s) out of the '
            'ship when she is sold or lost. Miss a cut once and his people meet you in the Long; twice, and he sells the debt '
            'to the Red Wake.' % (core.mk(o['Clears']), o['Cut'], EVERY, SETTLEMENTS, core.mk(stake_of(o)), o['StakePct'],
                                  core.mk(o['Net'])),
            'Refuse him, and the Trust takes the ship.']


def options(state):
    o = state['SharkOffer']
    from . import dice
    pct = dice.odds(_parts(state), DC)
    out = [('Shake his hand. (%d%% cut, %s stake. RECKLESS)' % (o['Cut'], core.mk(stake_of(o))), 'shark:yes')]
    if o['Tries'] > 0:
        if o['Cut'] > CUT_STEP:
            out.append(('Bargain the cut down. (Persuade %d%%: -%d points; a natural 1, +%d. %d tr%s left)' % (
                pct, CUT_STEP, NAT1_CUT, o['Tries'], 'y' if o['Tries'] == 1 else 'ies'), 'shark:cut'))
        if o['StakePct'] > STAKE_STEP:
            out.append(('Bargain the stake down. (Persuade %d%%: -%d points of your worth; a natural 1, +%d on the cut. %d tr%s left)' % (
                pct, STAKE_STEP, NAT1_CUT, o['Tries'], 'y' if o['Tries'] == 1 else 'ies'), 'shark:stake'))
    out.append(('Refuse him. (The Trust takes the ship.)', 'shark:no'))
    return out


def act(state, cmd):
    o, out = state['SharkOffer'], state['Out']
    verb = cmd.split(':')[1]
    if verb in ('cut', 'stake') and o['Tries'] > 0:
        o['Tries'] -= 1
        roll, ok = _roll(state)
        if roll == 1:
            o['Cut'] += NAT1_CUT
            out.append('Mister Selwood> "Now you\'ve wasted my evening." (The cut goes up to %d%%.)' % o['Cut'])
        elif ok:
            if verb == 'cut':
                o['Cut'] = max(CUT_STEP, o['Cut'] - CUT_STEP)
                better = '%d%% of what you earn' % o['Cut']
            else:
                o['StakePct'] = max(0, o['StakePct'] - STAKE_STEP)
                better = 'a lien on %s' % core.mk(stake_of(o))
            out.append('He smiles, a little. "You\'re better at this than you look. %s, then."' % (better[0].upper() + better[1:]))
        else:
            out.append('Mister Selwood> "Those are my terms."')
        return
    if verb == 'yes':
        _accept(state)
        return
    if verb == 'no':
        state.pop('SharkOffer', None)
        state.pop('SharkBack', None)
        out.append('"Then I\'ll wish you luck with the Trust," he says, and means it, and leaves.')
        out.append('The Trust\'s crew take the keys.')
        state['Screen'] = 'over'
        state['Over'] = 'The Greyline Trust took the ship. Mister Selwood offered; you said no.'


def _parts(state):
    parts = core.skill_parts(state['Pc'], 'Persuade')
    d = {'story': 2}.get(state.get('Difficulty'), 0)        # the style, as core.check adds it
    if d:
        parts.append((d, 'story setting' if d > 0 else 'master setting'))
    return parts


def _roll(state):
    """(the d20, passed): core.check's roll, kept so a natural 1 can be seen."""
    from . import dice
    parts = _parts(state)
    roll = rng.randint(1, 20)
    state['Out'].extend(dice.check_lines('%s, bargaining with Mister Selwood' % state['Pc']['Name'], roll, parts, DC))
    return roll, dice.passed(roll, parts, DC)


def _accept(state):
    o, out, ship = state.pop('SharkOffer'), state['Out'], state['Ship']
    state['Screen'] = state.pop('SharkBack', 'port') or 'port'
    if state['Screen'] in ('shark', 'over'):
        state['Screen'] = 'port'
    ship['Balance'] = max(0, ship['Balance'] - o['Clears'])
    ship['Missed'] = 0
    if 'selwood-bailout' not in state['Flags']:
        state['Flags'].append('selwood-bailout')
    state['Selwood'] = {'Cut': o['Cut'], 'Stake': stake_of(o), 'Left': SETTLEMENTS, 'Next': int(state['Day']) + EVERY, 'Missed': 0,
                        'Since': 0, 'Done': False}
    out.append('He shakes your hand. His hand is cold and dry. "I\'ll see the Trust tonight. I\'ll see you every week."')
    out.append('The Trust\'s notice is gone in the morning. Mister Selwood paid them %s; %s still owing on the paper.' % (
        core.mk(o['Clears']), core.mk(ship['Balance'])))
    crew = ' '.join(c['Name'] for c in ship['Crew'])
    if 'Halloran' in crew:
        out.append('Halloran> "We\'re alive. We\'ll pay. I\'ve seen worse men than him, though not many."')
    if 'Prew' in crew:
        out.append('Prew> "Better him than losing her."')
    out.append('%s> The log has a second paper, Captain. The log does not have his name on it.' % ship['Name'])
    from . import captlog
    captlog.note(state, 'Mister Selwood cleared the Trust: %d%% of earnings for %d settlements, and %s out of the ship when she goes.' % (
        o['Cut'], SETTLEMENTS, core.mk(stake_of(o))))
    from . import life
    life.add(state, 'The Trust came for the ship. Mister Selwood paid them off, and the ship answers to him now.')      # Shakespeare 19:15


def earned(state, amount):
    """Earnings he takes his cut of: trade profit and pay. Called by trade, jobs, commissions and freight."""
    s = state.get('Selwood')
    if s and not s.get('Done') and amount > 0:
        s['Since'] = int(s.get('Since', 0)) + int(amount)


def settle(state):
    """On landing at a port: each settlement that has fallen. Returns nothing; writes to Out."""
    s, out = state.get('Selwood'), state['Out']
    if not s or s.get('Done'):
        return
    while not s['Done'] and int(state['Day']) >= int(s['Next']):
        due = int(s['Since']) * int(s['Cut']) // 100
        s['Since'] = 0
        s['Next'] = int(s['Next']) + EVERY
        s['Left'] -= 1
        if due <= 0 or state['Marks'] >= due:
            state['Marks'] -= max(0, due)
            out.append('A note under the hatch, in a neat hand: "%s, as agreed. -S."' % core.mk(max(0, due)))
            if s['Left'] <= 0:
                s['Done'] = True
                out.append('The last note says only: "Square. A pleasure, Captain." (His stake, %s, stays on the ship until she goes.)' % core.mk(s['Stake']))
        else:
            s['Missed'] += 1
            if s['Missed'] >= 2:
                s['Done'] = True
                state['Rep']['RW'] = state['Rep'].get('RW', 0) - 3
                out.append('A last note: "I have sold your debt to the Red Wake. I am sorry. I liked you." (Red Wake standing -3.)')
            else:
                state['SelwoodGoons'] = True
                out.append('No money for Mister Selwood\'s %s. There is no note under the hatch this time.' % core.mk(due))
            if s['Left'] <= 0 and not s['Done']:
                s['Done'] = True


def goons(state):
    """At the next arrival after a missed cut: his people, a boarding (the den's shark does the same, s23.4). True if so."""
    if not state.pop('SelwoodGoons', None):
        return False
    from . import boarding
    state['Out'].append('A hull with no transponder at the exit point. A polite voice: "Mister Selwood is disappointed."')
    boarding.start(state, 'raiders', why='shark')
    return True


def stake_owed(state):
    s = state.get('Selwood')
    return int(s['Stake']) if s and int(s.get('Stake', 0)) > 0 and not s.get('Sold') else 0


def take_stake(state):
    """The ship is traded in: his stake comes out of her. Returns what he took."""
    s = state.get('Selwood')
    n = stake_owed(state)
    if n:
        s['Stake'] = 0
        state['Out'].append('Mister Selwood\'s lien comes off the old ship as she changes hands: %s of her went to him.' % core.mk(n))
    return n


def sheet_line(state):
    s = state.get('Selwood')
    if not s:
        return ''
    if s.get('Done'):
        return '  Mister Selwood: square on the cut.%s' % (' His stake, %s, comes out of the ship when she goes.' % core.mk(s['Stake']) if s.get('Stake') else '')
    return '  Mister Selwood: %d%% of your earnings at each settlement, %d left, the next on day %d (%s earned since the last). Stake %s.' % (
        s['Cut'], s['Left'], s['Next'], core.mk(s['Since']), core.mk(s['Stake']))
