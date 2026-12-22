"""underworld.py - the money side of Meridian after dark (owner 2026-11-25): Rook the loan shark and his goons, the
Undertow gambling den, Delta Pawn and Loan (Mr. Dacey) buying and selling, the money profile that makes every
campaign different, and the voices of every fixture NPC (data/npcs.json).

No dice: every bet, line and shelf is a hash of seed, day and a counter. Numbers are data/economy.json.
"""
import zlib

from . import economy, journal


# ---------------------------------------------------------------- the ledger and the money profile

def ledger(state):
    econ = economy.ensure(state)
    book = econ.setdefault('Ledger', {})
    for key in ('borrowed', 'missed', 'bets', 'staked', 'won', 'lost', 'luxury', 'pawned', 'paidweeks', 'savedweeks', 'fenced'):
        book.setdefault(key, 0)
    econ.setdefault('Shark', {'Owed': 0, 'Missed': 0, 'PaidSince': True})
    econ.setdefault('Tickets', [])
    econ.setdefault('Shelf', [])
    return book


def count(state, key, amount=1):
    book = ledger(state)
    book[key] = int(book.get(key, 0)) + int(amount)


def tags(state, content):
    """Every profile tag that fits, in the data's order."""
    book = ledger(state)
    out = []
    for tag in (economy.data(content).get('Profile') or {}).get('Tags', []):
        if all(int(book.get(k, 0)) >= int(v) for k, v in tag.get('When', {}).items()):
            out.append(tag)
    return out


def known_as(state, content):
    found = tags(state, content)
    return found[0]['Name'] if found else ''


def has(state, content, tag_id):
    return any(t['Id'] == tag_id for t in tags(state, content))


def week_end(state, content):
    """Billing day bookkeeping for the profile and the shark. Returns lines."""
    book = ledger(state)
    econ = economy.ensure(state)
    loan = econ.get('Loan') or {}
    if loan and int(loan.get('Missed', 0)) == 0 and (int(loan.get('Owed', 0)) > 0 or 'deck-paid' not in book):
        book['paidweeks'] = int(book['paidweeks']) + 1
    if loan and int(loan.get('Owed', 1)) <= 0:
        book['deck-paid'] = 1
    if int(state['Credits']) >= 3000 and int(state['Debt']) == 0:
        book['savedweeks'] = int(book['savedweeks']) + 1
    return shark_week(state, content)


# ---------------------------------------------------------------- voices

def _hash(state, *parts):
    return zlib.crc32((':'.join([str(state['Rng']['Seed'])] + [str(p) for p in parts])).encode('utf-8'))


def npc(content, npc_id):
    return next((n for n in content.get('Npcs', []) if n['Id'] == npc_id), None)


def say(state, content, npc_id, situation, *fill):
    """One line in the NPC's voice: a money-profile variant first, then broke/rich, then the plain situation."""
    record = npc(content, npc_id)
    if record is None:
        return ''
    pools = record.get('Lines', {})
    keys = ['%s_%s' % (situation, t['Id']) for t in tags(state, content)]
    if int(state['Credits']) < 100:
        keys.append(situation + '_broke')
    elif int(state['Credits']) >= 5000:
        keys.append(situation + '_rich')
    keys.append(situation)
    pool = next((pools[k] for k in keys if pools.get(k)), None)
    if not pool:
        return ''
    turn = int(ledger(state).get('said', 0))
    ledger(state)['said'] = turn + 1
    text = pool[_hash(state, state['Day'], npc_id, situation, turn) % len(pool)]
    wanted = text.count('%d') + text.count('%s')         # a line may use fewer of the values than it is given
    try:
        text = text % tuple(fill[:wanted]) if wanted else text
    except (TypeError, ValueError):
        pass
    return '%s> %s' % (record.get('Tag', record['Name'].upper()), text)


def _with(line, lines):
    return ([line] if line else []) + lines


# ---------------------------------------------------------------- Rook the loan shark

def shark_rules(content):
    return economy.data(content).get('Shark') or {}


def limit(state, content):
    rules = shark_rules(content)
    base = int(rules.get('Limit', 400)) + int(rules.get('PerAct', 400)) * int(state['Act'])
    if has(state, content, 'deadbeat'):
        base = base * int(rules.get('DeadbeatPct', 50)) // 100
    elif has(state, content, 'goodpayer'):
        base = base * int(rules.get('GoodPayerPct', 150)) // 100
    return base


def shark_text(state, content):
    shark = ledger(state) and economy.ensure(state)['Shark']
    lines = [say(state, content, 'rook', 'greet')]
    if int(shark['Owed']) > 0:
        lines.append('You owe Rook %d. Ten percent a week goes on top on billing day. Pay something every week.' % int(shark['Owed']))
    left = max(0, limit(state, content) - int(shark['Owed']))
    lines.append('Rook will lend you up to %d more. borrow <amount>, pay rook <amount|all>.' % left)
    return [l for l in lines if l]


def borrow(state, content, amount_text):
    shark = ledger(state) and economy.ensure(state)['Shark']
    try:
        amount = int(amount_text)
    except (TypeError, ValueError):
        return shark_text(state, content)
    if amount <= 0:
        return ['? borrow how much']
    if int(shark['Owed']) + amount > limit(state, content):
        return [say(state, content, 'rook', 'refuse'), 'Rook will go to %d in all. You owe %d.' % (limit(state, content), int(shark['Owed']))]
    shark['Owed'] = int(shark['Owed']) + amount
    shark['PaidSince'] = True                     # a fresh loan is not a missed week
    journal.add_credits(state, amount, 'shark', 'borrowed from Rook')
    count(state, 'borrowed', amount)
    return [say(state, content, 'rook', 'lend', amount)]


def pay_rook(state, content, amount_text):
    shark = ledger(state) and economy.ensure(state)['Shark']
    if int(shark['Owed']) <= 0:
        return [say(state, content, 'rook', 'nothing')]
    try:
        amount = int(shark['Owed']) if amount_text in ('', 'all') else int(amount_text)
    except ValueError:
        return ['? pay rook <amount> or pay rook all']
    amount = max(0, min(amount, int(shark['Owed']), int(state['Credits'])))
    if amount == 0:
        return ['! no credits to pay Rook with']
    journal.add_credits(state, -amount, 'shark', 'paid Rook')
    shark['Owed'] = int(shark['Owed']) - amount
    shark['PaidSince'] = True
    shark['Missed'] = 0
    if shark['Owed'] <= 0:
        return [say(state, content, 'rook', 'clear')]
    return [say(state, content, 'rook', 'paid', amount, int(shark['Owed']))]


def shark_week(state, content):
    """Billing day: interest on what you owe Rook, and the goons if nothing was paid this week."""
    econ = economy.ensure(state)
    shark = econ['Shark']
    if int(shark['Owed']) <= 0:
        shark['Missed'], shark['PaidSince'] = 0, False
        return []
    rules = shark_rules(content)
    from . import perks
    interest = -(-int(shark['Owed']) * max(1, int(rules.get('Weekly', 10)) + perks.value(state, 'LoanPct', content=content)) // 100)
    shark['Owed'] = int(shark['Owed']) + interest
    lines = ['Rook\'s ten percent: %d. You owe him %d.' % (interest, int(shark['Owed']))]
    if shark.get('PaidSince'):
        shark['PaidSince'] = False
        return lines
    shark['Missed'] = int(shark['Missed']) + 1
    count(state, 'missed')
    from . import crew
    gun = next((crew.member_record(content, m) for m in crew.ensure(state)['Roster'] if (crew.member_record(content, m) or {}).get('Class') == 'Gun'), None)
    if gun is not None:
        return lines + [say(state, content, 'goons', 'gun'), '%s stood in the doorway. They left.' % gun['Name']]
    goons = rules.get('Goons') or []
    if not goons:
        return lines
    visit = min(int(shark['Missed']), len(goons))
    rule = goons[visit - 1]
    lines.append(say(state, content, 'goons', 'visit%d' % visit))
    if int(rule.get('Humanity', 0)):
        journal.add_humanity(state, int(rule['Humanity']), 'Rook\'s goons')
    if int(rule.get('TakePct', 0)):
        taken = min(int(shark['Owed']), int(state['Credits']) * int(rule['TakePct']) // 100)
        if taken:
            journal.add_credits(state, -taken, 'shark', 'Rook\'s goons took it')
            shark['Owed'] = int(shark['Owed']) - taken
            lines.append('They take %d toward what you owe.' % taken)
    if int(rule.get('Standing', 0)):
        journal.add_standing(state, 'washline', int(rule['Standing']), 'you do not pay Rook')
    if rule.get('Break'):
        broken = _break_something(state, content)
        if broken:
            lines.append('They break your %s.' % broken)
    return lines


def _break_something(state, content):
    econ = economy.ensure(state)
    mine = economy.owned_goods(state, content)
    if mine:
        gone = mine[_hash(state, state['Day'], 'break') % len(mine)]
        econ['Goods'] = [g for g in econ['Goods'] if g != gone['Id']]
        return gone['Name'].lower()
    from .world import STARTER_PROGRAMS
    spare = [p for p in state['Deck']['Owned'] if p not in state['Deck']['Loaded'] and p not in STARTER_PROGRAMS]
    if spare:
        gone = spare[_hash(state, state['Day'], 'break') % len(spare)]
        state['Deck']['Owned'] = [p for p in state['Deck']['Owned'] if p != gone]
        return gone
    return ''


# ---------------------------------------------------------------- the Undertow

def den_rules(content):
    return economy.data(content).get('Den') or {}


def max_bet(state, content):
    rules = den_rules(content)
    return int(rules.get('MaxBase', 200)) + int(rules.get('MaxPerAct', 300)) * int(state['Act'])


def den_text(state, content):
    rules = den_rules(content)
    lines = [say(state, content, 'dealer', 'greet')]
    for key, game in rules.get('Games', {}).items():
        lines.append('  %-6s %-16s wins %d in 100, pays %d to 1' % (key, game['Name'], int(game['Win']), int(game['Pays'])))
    book = ledger(state)
    lines.append('House limit %d a bet. You have bet %d times: won %d, lost %d.' % (max_bet(state, content), int(book['bets']), int(book['won']), int(book['lost'])))
    lines.append('Bet with: bet <amount> <dice|cards|wheel>. Rook is at the back table (shark).')
    return [l for l in lines if l]


def bet(state, content, words):
    rules = den_rules(content)
    games = rules.get('Games', {})
    amount_text = next((w for w in words if w.isdigit()), '')
    key = next((w for w in words if w in games), 'dice')
    if not amount_text:
        return den_text(state, content)
    stake = int(amount_text)
    if stake <= 0:
        return ['? bet how much']
    if stake > max_bet(state, content):
        return [say(state, content, 'dealer', 'limit', max_bet(state, content))]
    if stake > int(state['Credits']):
        return ['! you have %d.' % int(state['Credits'])]
    game = games[key]
    book = ledger(state)
    roll = _hash(state, state['Day'], 'bet', book['bets']) % 20 + 1      # your d20 against the house (owner 00:22)
    book['bets'] = int(book['bets']) + 1
    book['staked'] = int(book['staked']) + stake
    econ = economy.ensure(state)
    before = economy.satisfaction(state, content)
    from . import dice
    dc = dice.dc_from_percent(int(game['Win']))
    shown = dice.check_lines('%s, %d on the table' % (game['Name'], stake), roll, [], dc, 'the house DC', 'YOU WIN', 'THE HOUSE WINS',
                             note=', pays %d to 1' % int(game['Pays']))
    if dice.passed(roll, [], dc):
        winnings = stake * (int(game['Pays']) - 1)
        journal.add_credits(state, winnings, 'den', '%s at the Undertow' % game['Name'])
        book['won'] = int(book['won']) + winnings
        econ['Satisfaction'] = min(100, before + int(rules.get('WinSat', 2)))
        lines = [say(state, content, 'dealer', 'win', winnings + stake)]
    else:
        journal.add_credits(state, -stake, 'den', '%s at the Undertow' % game['Name'])
        book['lost'] = int(book['lost']) + stake
        econ['Satisfaction'] = max(0, before + int(rules.get('LoseSat', -1)))
        lines = [say(state, content, 'dealer', 'lose', stake)]
    return shown + [l for l in lines if l] + ['Credits %d.' % int(state['Credits'])]


# ---------------------------------------------------------------- Delta Pawn and Loan

def pawn_rules(content):
    return economy.data(content).get('Pawn') or {}


def _sellables(state, content):
    """What Dacey will take: goods you own, items you carry, programs you own and have not loaded. (kind, id, name, price)"""
    out = []
    for g in economy.owned_goods(state, content):
        out.append(('good', g['Id'], g['Name'], int(g['Price'])))
    from . import crew
    for item in state.get('Items', []):
        record = crew.item_record(content, item) or {}
        out.append(('item', item, str(record.get('Name', item)), int(record.get('Price', record.get('Sell', 150)) or 150)))
    for p in content['Programs']:
        if p['Id'] in state['Deck']['Owned'] and p['Id'] not in state['Deck']['Loaded'] and int(p.get('Price', 0)) > 0:
            out.append(('program', p['Id'], p['Name'], int(p['Price'])))
    return out


def _find_sellable(state, content, text):
    wanted = text.lower().strip()
    things = _sellables(state, content)
    return next((t for t in things if wanted in (t[1].lower(), t[2].lower())), None) or next((t for t in things if wanted and wanted in t[2].lower()), None)


def _remove(state, content, thing):
    kind, thing_id = thing[0], thing[1]
    if kind == 'good':
        economy.ensure(state)['Goods'] = [g for g in economy.ensure(state)['Goods'] if g != thing_id]
    elif kind == 'item':
        items = list(state.get('Items', []))
        items.remove(thing_id)
        state['Items'] = items
    else:
        state['Deck']['Owned'] = [p for p in state['Deck']['Owned'] if p != thing_id]


def _give_back(state, thing):
    kind, thing_id = thing[0], thing[1]
    if kind == 'good':
        economy.ensure(state)['Goods'] = list(economy.ensure(state)['Goods']) + [thing_id]
    elif kind == 'item':
        state['Items'] = list(state.get('Items', [])) + [thing_id]
    else:
        state['Deck']['Owned'] = list(state['Deck']['Owned']) + [thing_id]
        economy.bought(state, thing_id)


def shelf(state, content):
    """Dacey's shelf: forfeited things plus a few goods that turn over weekly (a hash of the week)."""
    ledger(state)
    econ = economy.ensure(state)
    rules = pawn_rules(content)
    week = int(state['Day']) // 7
    stock = [tuple(t) for t in econ['Shelf']]
    goods = [g for g in economy.goods_catalog(content) if g['Kind'] != 'consumable' and g['Id'] not in econ['Goods']]
    for k in range(int(rules.get('ShelfWeekly', 3))):
        if goods:
            g = goods[_hash(state, week, 'shelf', k) % len(goods)]
            if ('good', g['Id'], g['Name'], int(g['Price'])) not in stock:
                stock.append(('good', g['Id'], g['Name'], int(g['Price'])))
    return stock


def pawn_text(state, content):
    rules = pawn_rules(content)
    lines = [say(state, content, 'dacey', 'greet')]
    things = _sellables(state, content)
    if things:
        lines.append('He will buy (sell <name>, %d%%) or lend against (pawn <name>, %d%% now, %d days to redeem at %d%%):' % (int(rules['SellPct']), int(rules['PawnPct']), int(rules['Days']), int(rules['RedeemPct'])))
        for kind, thing_id, name, worth in things:
            lines.append('  %-28s %-8s sells %5d   pawns %5d' % (name, kind, worth * int(rules['SellPct']) // 100, worth * int(rules['PawnPct']) // 100))
    else:
        lines.append('You have nothing he wants. Goods from the stores, finds from jobs, programs you are not running.')
    tickets = economy.ensure(state)['Tickets']
    for ticket in tickets:
        lines.append('  ticket: %s, redeem for %d by day %d (redeem %s)' % (ticket['Name'], ticket['Redeem'], ticket['Until'], ticket['Name'].lower()))
    stock = shelf(state, content)
    if stock:
        lines.append('On the shelf, second-hand (buy secondhand <name>):')
        for kind, thing_id, name, worth in stock:
            lines.append('  %-28s %-8s %5d' % (name, kind, worth * int(rules['ShelfPct']) // 100))
    return [l for l in lines if l]


def sell(state, content, text):
    thing = _find_sellable(state, content, text)
    if thing is None:
        return ['? Dacey does not see a %s on you.' % text]
    paid = thing[3] * int(pawn_rules(content)['SellPct']) // 100 * 100 // economy.standing_factor(state, content, 'pawn')
    _remove(state, content, thing)
    journal.add_credits(state, paid, 'pawn', 'sold %s to Dacey' % thing[2])
    economy.ensure(state)['Shelf'] = list(economy.ensure(state)['Shelf']) + [list(thing)]
    count(state, 'pawned')
    return [say(state, content, 'dacey', 'sell', paid)]


def pawn(state, content, text):
    thing = _find_sellable(state, content, text)
    if thing is None:
        return ['? Dacey does not see a %s on you.' % text]
    rules = pawn_rules(content)
    paid = thing[3] * int(rules['PawnPct']) // 100
    _remove(state, content, thing)
    journal.add_credits(state, paid, 'pawn', 'pawned %s' % thing[2])
    econ = economy.ensure(state)
    econ['Tickets'] = list(econ['Tickets']) + [{'Thing': list(thing), 'Name': thing[2], 'Redeem': thing[3] * int(rules['RedeemPct']) // 100,
                                               'Until': int(state['Day']) + int(rules['Days'])}]
    count(state, 'pawned')
    return [say(state, content, 'dacey', 'pawn', paid)]


def redeem(state, content, text):
    econ = economy.ensure(state)
    wanted = text.lower().strip()
    ticket = next((t for t in econ['Tickets'] if wanted and wanted in t['Name'].lower()), None)
    if ticket is None:
        return ['? no ticket for %s' % text]
    if int(state['Credits']) < int(ticket['Redeem']):
        return ['! redeeming %s costs %d. You have %d.' % (ticket['Name'], int(ticket['Redeem']), int(state['Credits']))]
    journal.add_credits(state, -int(ticket['Redeem']), 'pawn', 'redeemed %s' % ticket['Name'])
    econ['Tickets'] = [t for t in econ['Tickets'] if t is not ticket]
    _give_back(state, tuple(ticket['Thing']))
    return [say(state, content, 'dacey', 'redeem', int(ticket['Redeem']))]


def forfeit_day(state, content):
    """A new day: tickets past their day go to Dacey's shelf."""
    econ = economy.ensure(state)
    lines = []
    keep = []
    for ticket in econ.get('Tickets', []):
        if int(state['Day']) > int(ticket['Until']):
            econ['Shelf'] = list(econ.get('Shelf', [])) + [list(ticket['Thing'])]
            lines.append('Your pawn ticket for %s ran out. It is on Mr. Dacey\'s shelf now.' % ticket['Name'])
        else:
            keep.append(ticket)
    econ['Tickets'] = keep
    return lines


def buy_secondhand(state, content, text):
    wanted = text.lower().strip()
    stock = shelf(state, content)
    thing = next((t for t in stock if wanted and wanted in t[2].lower()), None)
    if thing is None:
        return ['? nothing on the shelf called %s' % text]
    price = thing[3] * int(pawn_rules(content)['ShelfPct']) // 100 * economy.standing_factor(state, content, 'pawn') // 100
    if int(state['Credits']) < price:
        return ['! %s is %d on the shelf. You have %d.' % (thing[2], price, int(state['Credits']))]
    if thing[0] == 'good':
        good = next(g for g in economy.goods_catalog(content) if g['Id'] == thing[1])
        if not economy._room(state, content, good):
            return ['! no room for that where you live.']
    journal.add_credits(state, -price, 'pawn', 'second-hand %s' % thing[2])
    econ = economy.ensure(state)
    econ['Shelf'] = [t for t in econ['Shelf'] if tuple(t) != tuple(thing)]
    _give_back(state, thing)
    if thing[0] == 'program':                       # second-hand code is already behind on its patches
        econ['Patched'][thing[1]] = int(state['Day']) - int((economy.data(content).get('Patch') or {}).get('StaleDays', 14))
    if thing[0] == 'good' and next(g for g in economy.goods_catalog(content) if g['Id'] == thing[1])['Kind'] == 'luxury':
        count(state, 'luxury')
    return [say(state, content, 'dacey', 'buy'), 'Yours: %s, %d.' % (thing[2], price)]
