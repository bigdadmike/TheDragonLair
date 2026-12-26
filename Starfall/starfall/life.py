"""life.py - A LIFE SO FAR for Starfall's captain (owner 12-07 17:56 through Doc 18:00; Doc 18:45: "NOT in: a life so far
for the captain"; NetRunner). The engine side: the list and what writes to it. Dexter draws the page from page(state).

What a life records is Gandor's Life table (12-07 18:19, ruled for the Ninth Lamp; read across here, NOT ruled for
Starfall): what changed the captain or her road. In words:
- Taking the ship on the Trust's paper.
- PORTS (Gandor's Life table for Starfall, 12-07 19:12, G11 s12): the first three ports made each write a line. After
  that, one line at each fifth new port, with the count: "Ten ports made now. The last of them Culver."
- The first payment met; every payment missed (a failure is never hidden); the last payment.
- A captain met by name: each rival, once.
- FIGHTS LOST (the same ruling): the first one writes its own line. After that they fold by the payment month (28
  days): one line a month, with the count. Colours struck is always its own line. The FIRST fight won; not the rest.
- The old claim on the ship, and the hand-corrected charts, when a scene tells her of them (Shakespeare 19:15).
- No 'he' or 'she' for the captain: the player chose who the captain is.
- The first job done; every job lost.
- Mister Selwood clearing the Trust's paper.
- Writing to the uncle, and his answer.
- The Trust taking the ship.
It does not record routine checks, hits, trades or marks.

state['Life'] is a list of [day, text], oldest first. add() never writes the same line twice running.
"""
from . import core


def _list(state):
    life = state.setdefault('Life', [])
    if not life and state.get('Ship'):
        life.append([1, "Took the %s on the Greyline Trust's paper, %s owing." % (state['Ship']['Name'], core.mk(state['Ship'].get('Balance', 0)))])
    return life


def add(state, text):
    life = _list(state)
    if life and life[-1][1] == text:
        return
    life.append([int(state.get('Day', 1)), text])


def once(state, key, text):
    """A line that is written the first time only (the first fight won, the first job done, each rival met)."""
    seen = state.setdefault('LifeOnce', [])
    if key in seen:
        return
    seen.append(key)
    add(state, text)


COUNT_WORDS = {5: 'Five', 10: 'Ten', 15: 'Fifteen', 20: 'Twenty', 25: 'Twenty-five', 30: 'Thirty', 35: 'Thirty-five', 40: 'Forty',
               45: 'Forty-five', 50: 'Fifty'}
SMALL = ['no', 'one', 'two', 'three', 'four', 'five', 'six', 'seven', 'eight', 'nine', 'ten']
MONTH = 28


def port(state, here):
    """A place first seen. The first three each write a line; then one line at each fifth new one, with the count."""
    n = state['LifePorts'] = int(state.get('LifePorts', 0)) + 1
    if n <= 3:
        add(state, ('First made port at %s.' if here.get('Pattern') else 'First held station at %s.') % here['Name'])
    elif n % 5 == 0:
        add(state, '%s ports made now. The last of them %s.' % (COUNT_WORDS.get(n, str(n)), here['Name']))      # Shakespeare 19:15 (a)


def fight_lost(state, who):
    """The first lost fight is its own line. After it, one line a payment month, rewritten in place as the count grows."""
    life = _list(state)
    seen = state.setdefault('LifeOnce', [])
    if 'first-loss' not in seen:
        seen.append('first-loss')
        life.append([int(state['Day']), 'Lost a ship fight to %s, and was left drifting.' % who])
        return
    month = (int(state['Day']) - 1) // MONTH
    fold = state.get('LifeLost') or {}
    if fold.get('Month') == month and fold.get('At', -1) < len(life) and life[fold['At']][1] == fold.get('Text'):
        fold['N'] += 1
        text = 'Lost %s ship fights in the month, the last to %s.' % (SMALL[fold['N']] if fold['N'] < len(SMALL) else fold['N'], who)
        life[fold['At']][1] = fold['Text'] = text
    else:
        text = 'Lost a ship fight to %s.' % who
        life.append([int(state['Day']), text])
        fold = {'Month': month, 'N': 1, 'At': len(life) - 1, 'Text': text}
    state['LifeLost'] = fold


def lines(state):
    """The lines as the page prints them: 'Day 58. Met the first payment to the Trust.'"""
    return ['Day %d. %s' % (d, t) for d, t in _list(state)]


def rows(state):
    """[(day, text)], oldest first, for a page that draws the day and the words apart (Dexter 19:21)."""
    return [(d, t) for d, t in _list(state)]


def page(state):
    """(head, lines) for the page: who she is in three lines, then what she has done, oldest first."""
    pc, ship, st = state['Pc'], state['Ship'], state.get('Stats') or {}
    head = ['CAPTAIN %s of the %s. Day %d.' % (pc['Name'].upper(), ship['Name'], state['Day']),
            'Ports made: %d. Ship fights won: %d. Payments met: %d.' % (len(state.get('Seen', [])), st.get('Wins', 0), st.get('Payments', 0))]
    return head, lines(state)


def text(state):
    """The page as plain text, for the port's own screen (the window draws page())."""
    head, body = page(state)
    return ['A LIFE SO FAR.', ''] + head + [''] + ['  ' + l for l in body]
