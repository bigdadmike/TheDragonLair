"""finance.py - where your money stands (owner 2026-11-25 14:38: a financial pop-out: what you have invested in, the
loan shark, lottery tickets, this week's earnings and spending...). Reads only."""
from . import city, economy


KINDS = {'job': 'jobs', 'fence': 'data sold to Kessel', 'work': 'day work at Fen\'s', 'retainer': 'retainers', 'den': 'the Undertow', 'numbers': 'the Numbers',
         'callit': 'CALLIT', 'pawn': 'Delta Pawn', 'goods': 'things for your place', 'home': 'moving (deposit)', 'rent': 'rent', 'living': 'living',
         'upkeep': 'rig upkeep', 'loan': 'Marrow (the deck)', 'shark': 'Rook', 'patch': 'program patches', 'buy': 'the shop', 'insurance': 'Brightwater cover',
         'story': 'choices and Fate cards', 'raid': 'the raid', 'repair': 'deck repairs', 'crew': 'crew wages', 'debt': 'debt',
         'sales': 'sales on the Grid', 'commission': 'commissions', 'food': 'feeding the crew',
         'bank': 'the bank', 'mugged': 'mugged', 'school': 'the Poly', 'clothes': 'clothes', 'offer': 'offers by text'}


def week_entries(state):
    """This billing week's credit movements from the journal: (kind, amount, text)."""
    week = city.week_of(state['Day'])
    first = (week - 1) * 7 + 1
    return [(e['Kind'], int(e['Amount']), e['Text']) for e in state.get('Journal', []) if e['Stat'] == 'credits' and int(e['Day']) >= first]


def summary(state, content):
    """{'Sections': [(heading, [(label, amount or text)])], 'Net': int}"""
    econ = city.ensure(state)
    sections = []
    cash = int(state['Credits'])
    owed = []
    loan = econ.get('Loan') or {}
    if int(loan.get('Owed', 0)) > 0:
        owed.append(('Marrow, the deck (%d a week)' % int(loan['Weekly']), -int(loan['Owed'])))
    shark = econ.get('Shark') or {}
    if int(shark.get('Owed', 0)) > 0:
        owed.append(('Rook, 10%% a week%s' % (', %d week(s) missed' % int(shark['Missed']) if int(shark.get('Missed', 0)) else ''), -int(shark['Owed'])))
    if int(state['Debt']) > 0:
        owed.append(('Debt: clinic and bills (5% a week)', -int(state['Debt'])))
    held = []
    from . import exchange
    for ticker, name, n, each, value, cost in exchange.portfolio(state, content)[0]:
        held.append(('%s x%d at %d (paid %d)' % (ticker, n, each, cost), value))
    for h in econ['Callit']['Holdings']:
        held.append(('CALLIT %s %s x%d (paid %d)' % (h['Text'], h['Side'].upper(), int(h['Shares']), int(h['Paid'])), '%d if it lands' % (100 * int(h['Shares']))))
    for t in econ['Numbers']:
        held.append(('Numbers: %d on %s %s' % (int(t['Stake']), t['Stat'], city.pick_words(t)), 'ticket'))
    for t in econ.get('Tickets', []):
        held.append(('Pawn ticket: %s, redeem by day %d' % (t['Name'], int(t['Until'])), -int(t['Redeem'])))
    bag = sum(economy.price(state, content, lot) for lot in econ.get('Paydata', []))
    if bag:
        held.append(('Data in the bag (%d lot(s), Kessel today)' % len(econ['Paydata']), bag))
    goods = economy.owned_goods(state, content)
    if goods:
        held.append(('Goods you own (%d), resale' % len(goods), sum(int(g['Price']) * 35 // 100 for g in goods)))
    earned, spent, borrowed = {}, {}, 0
    for kind, amount, _ in week_entries(state):
        if kind == 'shark' and amount > 0:
            borrowed += amount                           # a loan is not earnings
            continue
        name = KINDS.get(kind, kind)
        (earned if amount > 0 else spent)[name] = (earned if amount > 0 else spent).get(name, 0) + amount
    week = city.week_of(state['Day'])
    from . import life
    bank = int(life.ensure(state, content)['Bank'])
    sections.append(('Cash', [('Credits (in your pocket)', cash)] + ([('In the bank (%s)' % (life.rules(content).get('Bank') or {}).get('Name', 'the bank'), bank)] if bank else [])))
    sections.append(('What you owe', owed or [('Nothing. Enjoy it.', 0)]))
    sections.append(('What you hold', held or [('Nothing invested, nothing on the table.', 0)]))
    sections.append(('This week (week %d, billing day %d): earned' % (week, week * 7), sorted(earned.items(), key=lambda kv: -kv[1]) or [('nothing yet', 0)]))
    sections.append(('This week: spent', sorted(spent.items(), key=lambda kv: kv[1]) or [('nothing yet', 0)]))
    if borrowed:
        sections.append(('This week: borrowed', [('from Rook', borrowed)]))
    sections.append(('Next billing day', [('rent, living, feeding the crew, the rig and the deck payment', -economy.weekly_out(content, state))]))
    worth = cash + bank + sum(v for _, v in owed) + sum(v for _, v in held if isinstance(v, int) and v > 0)
    return {'Sections': sections, 'Net': worth, 'Earned': sum(earned.values()), 'Spent': sum(spent.values())}


def text(state, content):
    model = summary(state, content)
    lines = ['MONEY. Net worth %d. This week: earned %d, spent %d.' % (model['Net'], model['Earned'], -model['Spent'])]
    for heading, rows in model['Sections']:
        lines.append(heading.upper())
        for label, value in rows:
            lines.append('  %-58s %s' % (label, ('%+d' % value) if isinstance(value, int) and value else (value if not isinstance(value, int) else '')))
    return lines
