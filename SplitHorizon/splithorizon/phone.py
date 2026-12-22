"""phone.py - your phone (owner 2026-11-25 14:36: a text messages interface in its own window). People text you:
Marrow, Rook, Kessel, Mrs. Varga, Mother Tally, CALLIT, your crew. Messages are kept on the runner (state Phone),
newest last; the window shows them by sender. Nothing here changes the game but the read marks."""

KEEP = 300


def messages(state):
    return state.setdefault('Phone', [])


def _number(state):
    state['PhoneSeq'] = int(state.get('PhoneSeq', 0)) + 1
    return state['PhoneSeq']


def text(state, sender, words, kind='text', data=None):
    """A message. kind: text, job (a special contract from a fixer), offer, trade (the daily report), quest."""
    box = messages(state)
    box.append({'Day': int(state['Day']), 'From': str(sender), 'Text': str(words), 'Read': False, 'N': _number(state), 'Kind': str(kind),
                'Data': data or {}})
    if len(box) > KEEP:
        del box[:len(box) - KEEP]


def number_all(state):
    """Old saves: give every message a number so it can be deleted."""
    for m in messages(state):
        if 'N' not in m:
            m['N'] = _number(state)
            m.setdefault('Kind', 'text')
            m.setdefault('Data', {})


def delete(state, what):
    """phone delete <n> | <sender> | read | all (owner 23:59: get rid of messages they don't need). Returns lines."""
    number_all(state)
    box = messages(state)
    what = str(what or '').strip().lower()
    before = len(box)
    if what.isdigit():
        keep = [m for m in box if int(m['N']) != int(what)]
    elif what == 'read':
        keep = [m for m in box if not m['Read']]
    elif what == 'all':
        keep = []
    elif what:
        keep = [m for m in box if not m['From'].lower().startswith(what)]
    else:
        return ['phone delete <number> | <name> | read | all']
    state['Phone'] = keep
    gone = before - len(keep)
    return ['Deleted %d message%s.' % (gone, '' if gone == 1 else 's')] if gone else ['! nothing to delete']


def unread(state):
    return sum(1 for m in messages(state) if not m['Read'])


def threads(state):
    """[(sender, unread, last message)] newest thread first."""
    order, seen = [], {}
    for m in messages(state):
        seen.setdefault(m['From'], []).append(m)
    for sender, box in seen.items():
        order.append((sender, sum(1 for m in box if not m['Read']), box[-1]))
    order.sort(key=lambda t: -messages(state).index(t[2]))
    return order


def thread(state, sender, mark=True):
    box = [m for m in messages(state) if m['From'] == sender]
    if mark:
        for m in box:
            m['Read'] = True
    return box


def phone_text(state, sender=''):
    """The phone in the console: 'phone' lists threads, 'phone <name>' reads one."""
    if sender:
        match = next((s for s, _, _ in threads(state) if s.lower().startswith(sender.lower())), None)
        if match is None:
            return ['? no messages from %s' % sender]
        number_all(state)
        return ['PHONE: %s' % match] + ['  #%d  day %d  %s' % (int(m['N']), m['Day'], m['Text']) for m in thread(state, match)] + ['phone delete <number> removes one.']
    found = threads(state)
    if not found:
        return ['PHONE: no messages.']
    return ['PHONE: %d unread.' % unread(state)] + ['  %-16s %s%s' % (s, '(%d new) ' % n if n else '', last['Text'][:70]) for s, n, last in found] + \
        ['phone <name> reads a thread. phone delete <name> | read | all clears them out.']


def trade_report(state, content):
    """The trade net's morning report (owner 23:59: "your trade summary should be listed every day in your messages"):
    what yesterday's trading made, what you hold and what it would fetch at the best market now, today's market news,
    your side jobs due, and where your storage stands. Sent only once you trade."""
    from . import trade
    t = trade.ensure(state)
    day = int(state['Day'])
    made = [e for e in state.get('Journal', []) if int(e['Day']) == day - 1 and e['Stat'] == 'credits' and e['Kind'] in ('trade', 'intel', 'bribe', 'fine', 'warehouse')]
    if not (t['Cargo'] or t['Intel'] or t['Quests'] or made or t['Warehouse'] != 'none'):
        return
    goods = trade.goods(content)
    parts = []
    net = sum(int(e['Amount']) for e in made)
    parts.append('Yesterday: %s%d across %d trade%s.' % ('+' if net >= 0 else '', net, len(made), '' if len(made) == 1 else 's') if made else 'Yesterday: no trades.')
    if t['Cargo']:
        held, worth = [], 0
        for gid, stack in sorted(t['Cargo'].items()):
            g = goods.get(gid)
            if g is None:
                continue
            best = max(trade.sites(content), key=lambda s: trade.price(state, content, s, gid) if (s['Black'] or not g.get('Illegal')) else 0)
            each = trade.sell_price(state, content, best, g)
            worth += each * int(stack['Qty'])
            held.append('%d %s (best %d at %s)' % (int(stack['Qty']), g['Name'].lower(), each, best['Name']))
        paid = sum(int(s['Paid']) for s in t['Cargo'].values())
        parts.append('Holding: %s. Worth %d at the best prices, %+d on what you paid.' % ('; '.join(held), worth, worth - paid))
    ev = trade.event(state, content)
    if ev:
        parts.append('Market: %s' % ev['Text'])
    for q in t['Quests']:
        parts.append('Due by day %d: %s for %s at %s.' % (int(q['Due']), q['What'], q['Who'], q['SiteName']))
    if t['Intel']:
        parts.append('%d intel file%s to sell (%s).' % (len(t['Intel']), '' if len(t['Intel']) == 1 else 's', ', '.join(sorted({i['Rarity'] for i in t['Intel']}))))
    parts.append('Storage %d of %d, rent %d a week.' % (trade.used(state, content), trade.space(state, content), trade.weekly(state, content)))
    text(state, 'TradeNet', ' '.join(parts), 'trade', {'Net': net})


def day_texts(state, content):
    """The city texts you on a new day: reminders and tips that follow from where you stand."""
    from . import economy, underworld
    trade_report(state, content)
    from . import jobs
    jobs.special_offer(state, content)
    from . import crewjobs
    crewjobs.offer(state, content)                      # SH2: a crew job, a part for every role (owner 13:36)
    econ = economy.ensure(state)
    day = int(state['Day'])
    if day % 7 == 6:
        text(state, 'Mrs. Varga', 'Rent is tomorrow, dear. %d this week.' % economy.rent(content, state))
        shark = econ.get('Shark') or {}
        if int(shark.get('Owed', 0)) > 0 and not shark.get('PaidSince'):
            line = underworld.say(state, content, 'rook', 'greet')
            text(state, 'Rook', 'You owe me %d. Something before tomorrow keeps us friends. %s' % (int(shark['Owed']), line[len('ROOK> '):] if line else ''))
        loan = econ.get('Loan') or {}
        if int(loan.get('Owed', 0)) > 0:
            text(state, 'Marrow', 'Deck payment tomorrow: %d. Have it.' % min(int(loan['Owed']), int(loan['Weekly'])))
    lots = econ.get('Paydata') or []
    if lots:
        best = max(lots, key=lambda l: economy.mood(state, content, l['Faction']))
        if economy.mood(state, content, best['Faction']) >= 115:
            text(state, 'Kessel', '%s data is running today. You have some. Bring it.' % economy.faction_name(content, best['Faction']))
