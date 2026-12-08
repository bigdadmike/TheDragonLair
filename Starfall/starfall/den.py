"""den.py - SHARED: this file is the same in Starfall and Ashfall (SISTERS; Gandor GM-DESIGN s23.6: "ONE den engine,
NetRunner ports SH2's underworld.py once, under both games' tests"). tests/test_shared_den.py pins its md5. Change it in
both games, then DEN_MD5 in both copies of the test. NetRunner, 2026-12-02.

The shape is SH2's underworld.py (the den's bets and its ledger, the loan shark, the pawn shop). Every number comes from
the game's own data: each game passes its rules dict (Starfall data/den.json). Nothing here knows a game's money, places
or words: the game's dens.py does the screens, the money and the lines. The rules, as a table plays them (s23):

THE BET. Your d20 against the house's number, shown before you bet.
  DICE: even money; 12 or more wins, 11 is a tie and a second d20 settles it (11 or more you win), so you win 47.5%.
  THE WHEEL: 5 to 1; 18 or more wins (15%).
CHEATING, before a bet: Deceive or Streetwise against DC 15. Pass: +5 on that bet's d20 (25 points of odds). Miss by 1-4:
  nothing. Miss by 5 or more: CAUGHT: the stake is lost twice over and you are out of that den for 28 days.
THE HOUSE LIMIT, by your standing with the den: 500, 2,000, 5,000, then none.
THE SHARK: borrow up to 25,000; every 28 days he adds 10% of what you owe. A period in which you paid him nothing is
  MISSED: the first miss sends the goons, the second sells the debt on.
THE PAWN SHOP: a thing pawned pays half its value; it is bought back at 60% inside 28 days; after that it goes on the
  den's shelf at full value, for anyone.

state['Den'] = {'Ledger': {'Bets', 'Won', 'Lost'}, 'Out': {den: day back}, 'Nights': {den: nights}, 'Shark': {...} or
None, 'Pawn': [slips], 'Shelf': {den: [things]}}."""
from . import dice, rng


def ensure(state):
    d = state.setdefault('Den', {})
    d.setdefault('Ledger', {'Bets': 0, 'Won': 0, 'Lost': 0})
    d.setdefault('Out', {})
    d.setdefault('Nights', {})
    d.setdefault('Shark', None)
    d.setdefault('Pawn', [])
    d.setdefault('Shelf', {})
    return d


# ---------------------------------------------------------------- the bets
def win_chance(rules, game, cheat=False):
    """Percent you win the bet (dice: a tie counts by its second roll)."""
    g = rules['Games'][game]
    add = int(rules['Cheat']['Add']) if cheat else 0
    need = max(1, int(g['Need']) - add)
    faces = max(0, 21 - need) if need <= 20 else 0
    pct = faces * 5.0
    tie = g.get('Tie')
    if tie is not None:
        tie = int(tie) - add
        if 1 <= tie <= 20:
            pct += 5.0 * max(0, 21 - max(1, int(g['TieNeed']) - add)) / 20.0
    return min(100.0, pct)


def house_limit(rules, level):
    """The most you may stake on one bet; None for no limit."""
    lim = rules['Limits']
    return lim[max(0, min(len(lim) - 1, int(level)))]


def is_out(state, den, day):
    return int(ensure(state)['Out'].get(den, 0)) > int(day)


def cheat(state, rules, who, parts, dc=None):
    """The roll before the bet. Returns ('clean'|'none'|'caught', lines)."""
    dc = int(dc if dc is not None else rules['Cheat']['Dc'])
    roll = rng.randint(1, 20)
    lines = dice.check_lines('%s, palming the odds' % who, roll, parts, dc)
    if dice.passed(roll, parts, dc):
        return 'clean', lines
    by = dc - dice.total(roll, parts)
    return ('caught' if by >= int(rules['Cheat']['CaughtBy']) else 'none'), lines


def bet(state, rules, game, stake, edge=0):
    """One bet. edge: +5 if the cheat was clean. Returns (delta, lines): delta is what the stake did to your money."""
    d, g = ensure(state), rules['Games'][game]
    stake = int(stake)
    roll = rng.randint(1, 20)
    parts = [(edge, 'a palmed edge')] if edge else []
    tot = dice.total(roll, parts)
    lines = dice.check_lines('The %s' % g['Name'], roll, parts, int(g['Need']), against='the house', win='WIN', lose='LOSS')
    won = tot >= int(g['Need'])
    if not won and g.get('Tie') is not None and tot == int(g['Tie']):
        roll2 = rng.randint(1, 20)
        lines += dice.check_lines('A tie: the second roll', roll2, parts, int(g['TieNeed']), against='the house', win='WIN', lose='LOSS')
        won = dice.total(roll2, parts) >= int(g['TieNeed'])
    delta = stake * int(g['Pays']) if won else -stake
    d['Ledger']['Bets'] += 1
    if won:
        d['Ledger']['Won'] += delta
    else:
        d['Ledger']['Lost'] += stake
    return delta, lines


def caught(state, rules, den, stake, day):
    """Caught cheating: the stake twice over (returned as a negative delta), out for the days the rules say."""
    d = ensure(state)
    d['Out'][den] = int(day) + int(rules['Cheat']['OutDays'])
    d['Ledger']['Bets'] += 1
    d['Ledger']['Lost'] += 2 * int(stake)
    return -2 * int(stake)


def night(state, den):
    d = ensure(state)
    d['Nights'][den] = int(d['Nights'].get(den, 0)) + 1
    return d['Nights'][den]


# ---------------------------------------------------------------- the shark
def shark(state):
    return ensure(state)['Shark']


def can_borrow(state, rules):
    s = shark(state)
    return max(0, int(rules['Shark']['Max']) - (int(s['Owed']) if s else 0))


def borrow(state, rules, amount, day):
    """Returns what was lent (no more than the shark's ceiling)."""
    d = ensure(state)
    amount = max(0, min(int(amount), can_borrow(state, rules)))
    if not amount:
        return 0
    if not d['Shark']:
        d['Shark'] = {'Owed': 0, 'Next': int(day) + int(rules['Shark']['Period']), 'Paid': 0, 'Missed': 0, 'Sold': False, 'Goons': False}
    d['Shark']['Owed'] += amount
    return amount


def pay(state, amount):
    """Returns what was paid. A debt paid to nothing closes the account."""
    d = ensure(state)
    s = d['Shark']
    if not s:
        return 0
    amount = max(0, min(int(amount), int(s['Owed'])))
    s['Owed'] -= amount
    s['Paid'] += amount
    if s['Owed'] <= 0:
        d['Shark'] = None
    return amount


def shark_days(state, rules, day):
    """Run the shark's calendar to this day. Returns the events: 'interest:N', 'missed:1' (the goons), 'missed:2' (sold)."""
    s, out = shark(state), []
    while s and int(day) >= int(s['Next']):
        add = int(round(int(s['Owed']) * float(rules['Shark']['Rate']) / 100.0))
        s['Owed'] += add
        out.append('interest:%d' % add)
        if not s['Paid']:
            s['Missed'] += 1
            out.append('missed:%d' % s['Missed'])
            if s['Missed'] == 1:
                s['Goons'] = True
            elif s['Missed'] >= 2:
                s['Sold'] = True
        s['Paid'] = 0
        s['Next'] = int(s['Next']) + int(rules['Shark']['Period'])
    return out


# ---------------------------------------------------------------- the pawn shop
def pawn(state, rules, thing, value, den, day):
    """A slip for the thing; returns what the shop pays."""
    d = ensure(state)
    pays = int(value) * int(rules['Pawn']['Pays']) // 100
    d['Pawn'].append({'Thing': thing, 'Value': int(value), 'Den': den, 'Due': int(day) + int(rules['Pawn']['Days'])})
    return pays


def redeem_price(rules, slip):
    return int(slip['Value']) * int(rules['Pawn']['Back']) // 100


def redeem(state, rules, index, day):
    """Buy a slip's thing back. Returns (thing, price) or (None, 0) when the slip has run out."""
    d = ensure(state)
    if not 0 <= index < len(d['Pawn']):
        return None, 0
    t = d['Pawn'][index]
    if int(day) > int(t['Due']):
        return None, 0
    d['Pawn'].pop(index)
    return t['Thing'], redeem_price(rules, t)


def forfeit(state, day):
    """Slips past their day go on their den's shelf at full value. Returns the things forfeited."""
    d, gone = ensure(state), []
    for t in list(d['Pawn']):
        if int(day) > int(t['Due']):
            d['Pawn'].remove(t)
            d['Shelf'].setdefault(t['Den'], []).append({'Thing': t['Thing'], 'Value': t['Value']})
            gone.append(t['Thing'])
    return gone


def buy_off_shelf(state, den, index):
    """Take a thing off the den's shelf. Returns (thing, price) or (None, 0)."""
    sh = ensure(state)['Shelf'].get(den, [])
    if not 0 <= index < len(sh):
        return None, 0
    t = sh.pop(index)
    return t['Thing'], int(t['Value'])
