"""dens.py - Starfall's dens (Gandor GM-DESIGN s23; NetRunner 2026-12-02): gambling in ports, the loan shark and the
pawn shop, on the shared den engine (den.py, the same file in Ashfall) and Starfall's data/den.json.

WHERE (23.1): the Free Exchange at Scuttle (Maud Pennal), any Lowlane port, Lowlane itself among them (Teg Marrack), and
  any other haven (Dunstan Halse).
THE BETS (23.2): dice and the wheel, every bet's odds on its button. BUOYS AGAINST THE HOUSE is NOT BUILT yet.
CHEATING (23.3): the crew's best at Deceive or Streetwise, DC 15, before one bet. Caught: twice the stake, out for 28 days,
  the keeper's standing back to nothing, and law -1 where the den reports you (the Lowlane's does; a haven never does;
  the Free Exchange's own justice is a Villainy card, not built yet).
THE SHARK (23.4): Mister Selwood, at any den. The first missed period sends his goons: the next arrival is a boarding by
  raiders. The second sells the debt to the Red Wake: every landing in Wake space while it is unpaid costs law -1.
THE PAWN SHOP (23.5): Cotter's, at any den: the captain's things (gear.json) at half, back at 60% inside 28 days.
STANDING: Gandor's limits by standing; until s8's people carry one, the standing is the nights you have spent at that
  den (data StandingAtNights, NetRunner v0)."""
from . import captlog, core, den, gear, sector, specialty, trade

LEVELS = ['a new face', 'Easy', 'Close', 'Bound']


def rules():
    return core.by_file('den.json')


def den_at(system):
    """'free', 'haven', 'lowlane' or None."""
    if not system or not system.get('Pattern'):
        return None
    if 'Scuttle' in specialty.names(system):
        return 'free'
    if system.get('Faction') == 'LL':
        return 'lowlane'
    if system['Pattern'] == 'haven':
        return 'haven'
    return None


def keeper(did):
    return rules()['Dens'][did]


def level(state, did):
    nights = int(den.ensure(state)['Nights'].get(did, 0))
    return max(i for i, n in enumerate(rules()['StandingAtNights']) if nights >= n)


def limit(state, did):
    return den.house_limit(rules(), level(state, did))


def cheat_skill(state):
    """Deceive or Streetwise, whoever aboard is best at either."""
    best = max(('Deceive', 'Streetwise'), key=lambda sk: (sum(a for a, _ in core.skill_parts(trade.best(state, sk), sk)), sk == 'Deceive'))
    return best, trade.best(state, best)


def port_option(state, here):
    did = den_at(here)
    if not did:
        return []
    if den.is_out(state, did, state['Day']):
        return [('(%s will not have you at the table until day %d.)' % (keeper(did)['Keeper'], den.ensure(state)['Out'][did]), 'sub:den')]
    return [("Go down to the den. (%s's tables)" % keeper(did)['Keeper'], 'sub:den')]


def enter(state, here):
    """A night at the den: once a day, it counts for the standing."""
    did = den_at(here)
    d = den.ensure(state)
    last = d.setdefault('Last', {})
    if did and last.get(did) != int(state['Day']):
        last[did] = int(state['Day'])
        den.night(state, did)


def board(state, here):
    did = den_at(here)
    if not did:
        return ['There is no den here.']
    k, d, r = keeper(did), den.ensure(state), rules()
    if den.is_out(state, did, state['Day']):
        return ['%s: the door is shut to you until day %d.' % (k['Where'].capitalize(), d['Out'][did])]
    first = int(d['Nights'].get(did, 0)) <= 1
    lim = limit(state, did)
    lines = ['%s, %s.' % (k['Where'].upper(), k['Keeper']),
             '%s> "%s"' % (k['Keeper'], k['Hello'] if first else k['Again']), '',
             'THE ODDS ON THE WALL: dice, even money, %d%% to win; the wheel, 5 to 1, %d%% to win.' % (
                 den.win_chance(r, 'dice'), den.win_chance(r, 'wheel')),
             'Your standing here: %s. The house limit: %s a bet.' % (LEVELS[level(state, did)], core.mk(lim) if lim else 'none'),
             'The ledger: %d bets, %s won, %s lost.' % (d['Ledger']['Bets'], core.mk(d['Ledger']['Won']), core.mk(d['Ledger']['Lost']))]
    if d.get('Palm'):
        lines.append('You mean to palm the odds on the next bet.')
    s = den.shark(state)
    lines.append('')
    if s:
        lines.append('MISTER SELWOOD: you owe %s. He adds %d%% on day %d.%s' % (core.mk(s['Owed']), r['Shark']['Rate'], s['Next'],
                                                                              ' Nothing paid him this period yet.' if not s['Paid'] else ''))
    else:
        lines.append('MISTER SELWOOD sits at the end of the bar. "%s"' % r['Selwood']['Offer'])
    if d['Pawn']:
        lines.append("COTTER'S SLIPS: " + '; '.join('%s (back for %s until day %d)' % (t['Thing'], core.mk(den.redeem_price(r, t)), t['Due']) for t in d['Pawn']))
    shelf = d['Shelf'].get(did, [])
    if shelf:
        lines.append("COTTER'S SHELF: %s" % '; '.join('%s, %s' % (t['Thing'], core.mk(t['Value'])) for t in shelf))
    return lines


def options(state, here):
    did = den_at(here)
    back = [('Back up to the port.', 'sub:')]
    if not did or den.is_out(state, did, state['Day']):
        return back
    r, d, o = rules(), den.ensure(state), []
    lim = limit(state, did)
    cheat = d.get('Palm')
    for game in ('dice', 'wheel'):
        g = r['Games'][game]
        for stake in r['Stakes']:
            if (lim is None or stake <= lim) and stake <= state['Marks'] and (not cheat or 2 * stake <= state['Marks']):
                pct = ('%d%% to win if the palm works, %d%% if not' % (den.win_chance(r, game, True), den.win_chance(r, game))) if cheat else \
                    '%d%% to win' % den.win_chance(r, game)
                o.append(('Bet %s on the %s. (%s; %s)' % (core.mk(stake), game, pct,
                                                                   'even money' if g['Pays'] == 1 else 'pays %d to 1' % g['Pays']), 'den:%s:%d' % (game, stake)))
    sk, who = cheat_skill(state)
    if not cheat:
        o.append(('Palm the odds on the next bet. (%s, %s %d%%: +5 on the die; miss by 5 and you are caught: twice the stake, out 28 days)' % (
            who['Name'], sk, core.odds_for(state, sk, r['Cheat']['Dc'], who)), 'den:palm'))
    else:
        o.append(('Play the next one straight.', 'den:straight'))
    s = den.shark(state)
    room = den.can_borrow(state, r)
    for amt in (5000, 10000, room):
        if 0 < amt <= room and ('den:borrow:%d' % amt) not in [c for _, c in o]:
            o.append(('Borrow %s from Mister Selwood. (%d%% every 28 days; miss a period and he sends someone)' % (core.mk(amt), r['Shark']['Rate']), 'den:borrow:%d' % amt))
    if s:
        for amt in sorted({min(5000, s['Owed']), s['Owed']}):
            if 0 < amt <= state['Marks']:
                o.append(('Pay Mister Selwood %s.%s' % (core.mk(amt), ' (all of it)' if amt == s['Owed'] else ''), 'den:pay:%d' % amt))
    for i, gid in enumerate(state['Pc'].get('Items', [])):
        g = gear.item(gid)
        if g:
            o.append(("Pawn the %s at Cotter's. (%s; back for %s inside 28 days)" % (
                gid, core.mk(int(g['Price']) * r['Pawn']['Pays'] // 100), core.mk(int(g['Price']) * r['Pawn']['Back'] // 100)), 'den:pawn:%d' % i))
    for i, t in enumerate(d['Pawn']):
        if t['Den'] == did and den.redeem_price(r, t) <= state['Marks']:
            o.append(('Redeem the %s. (%s)' % (t['Thing'], core.mk(den.redeem_price(r, t))), 'den:redeem:%d' % i))
    for i, t in enumerate(d['Shelf'].get(did, [])):
        if t['Value'] <= state['Marks']:
            o.append(("Buy the %s off Cotter's shelf. (%s)" % (t['Thing'], core.mk(t['Value'])), 'den:shelf:%d' % i))
    return o + back


def act(state, here, parts):
    did = den_at(here)
    out, r, d = state['Out'], rules(), den.ensure(state)
    if not did or den.is_out(state, did, state['Day']):
        out.append('The door stays shut.')
        return
    k = keeper(did)
    verb = parts[1]
    if verb in ('dice', 'wheel'):
        stake = int(parts[2])
        lim = limit(state, did)
        if lim is not None and stake > lim:
            out.append('%s> "%s"' % (k['Keeper'], r['Dealer']['limit']))
            return
        if stake > state['Marks'] or (d.get('Palm') and 2 * stake > state['Marks']):
            out.append('You do not have the stake.')
            return
        edge = 0
        if d.pop('Palm', None):
            sk, who = cheat_skill(state)
            how, lines = den.cheat(state, r, who['Name'], core.check_parts(state, sk, who))
            out += lines
            if how == 'caught':
                state['Marks'] += den.caught(state, r, did, stake, state['Day'])
                d['Nights'][did] = 0
                out.append('%s> "%s"' % (k['Keeper'], k['Caught']))
                out.append('Caught: %s gone, and the door shut to you until day %d.' % (core.mk(2 * stake), d['Out'][did]))
                if k['Reports']:
                    from . import law
                    law.move(state, -1, 'caught cheating at a lowlane table')
                captlog.note(state, 'Caught cheating at %s, %s. Out until day %d.' % (here['Name'], k['Where'], d['Out'][did]))
                return
            edge = int(r['Cheat']['Add']) if how == 'clean' else 0
        delta, lines = den.bet(state, r, verb, stake, edge)
        state['Marks'] += delta
        out += lines
        out.append(r['Dealer'][verb][0 if delta > 0 else 1])
        out.append(('You win %s.' % core.mk(delta)) if delta > 0 else ('You lose %s.' % core.mk(-delta)))
        if abs(delta) >= 2000:
            out.append('%s> "%s"' % (k['Keeper'], k['Win'] if delta > 0 else k['Loss']))
        captlog.note(state, 'A night at %s, %s: %s on the %s.' % (here['Name'], k['Where'], ('won %s' % core.mk(delta)) if delta > 0 else ('lost %s' % core.mk(-delta)), verb))
    elif verb == 'palm':
        d['Palm'] = True
        out.append('You watch the dealer\'s hands for a while, and then the rail, and decide how.')
    elif verb == 'straight':
        d.pop('Palm', None)
        out.append('Straight, then.')
    elif verb == 'borrow':
        got = den.borrow(state, r, int(parts[2]), state['Day'])
        if got:
            state['Marks'] += got
            s = den.shark(state)
            out.append('Mister Selwood> "%s"' % r['Selwood']['Took'].replace('{due}', str(s['Next'])))
            if state['Ship'].get('Balance', 0) > 0:
                out.append('Mister Selwood> "%s"' % r['Selwood']['Trust'])
            out.append('Borrowed: %s. You owe Mister Selwood %s.' % (core.mk(got), core.mk(s['Owed'])))
            captlog.note(state, 'Borrowed %s from Mister Selwood at %s. He adds %d%% every 28 days.' % (core.mk(got), here['Name'], r['Shark']['Rate']))
    elif verb == 'pay':
        amt = min(int(parts[2]), state['Marks'])
        paid = den.pay(state, amt)
        state['Marks'] -= paid
        if paid:
            out.append('Mister Selwood> "%s"' % (r['Selwood']['Square'] if not den.shark(state) else r['Selwood']['Paid']))
            out.append('Paid Mister Selwood %s.%s' % (core.mk(paid), (' You owe %s.' % core.mk(den.shark(state)['Owed'])) if den.shark(state) else ' Square.'))
    elif verb == 'pawn':
        items = state['Pc'].get('Items', [])
        i = int(parts[2])
        if 0 <= i < len(items) and gear.item(items[i]):
            gid = items.pop(i)
            got = den.pawn(state, r, gid, gear.item(gid)['Price'], did, state['Day'])
            state['Marks'] += got
            out.append("Cotter writes the slip: the %s, %s, back for %s until day %d." % (
                gid, core.mk(got), core.mk(den.redeem_price(r, d['Pawn'][-1])), d['Pawn'][-1]['Due']))
    elif verb == 'redeem':
        i = int(parts[2])
        if 0 <= i < len(d['Pawn']) and d['Pawn'][i]['Den'] == did and den.redeem_price(r, d['Pawn'][i]) <= state['Marks']:
            thing, price = den.redeem(state, r, i, state['Day'])
            if thing:
                state['Marks'] -= price
                state['Pc'].setdefault('Items', []).append(thing)
                out.append('Cotter> "%s"' % r['Cotter']['Redeem'])
    elif verb == 'shelf':
        sh = d['Shelf'].get(did, [])
        i = int(parts[2])
        if 0 <= i < len(sh) and sh[i]['Value'] <= state['Marks']:
            thing, price = den.buy_off_shelf(state, did, i)
            state['Marks'] -= price
            state['Pc'].setdefault('Items', []).append(thing)
            out.append('Cotter> "%s" The %s is yours, %s.' % (r['Cotter']['Shelf'], thing, core.mk(price)))


def on_land(state, here):
    """The shark's calendar and Cotter's slips run on as you land; a debt sold to the Wake follows you into its space."""
    tick(state)
    s = den.shark(state)
    if s and s.get('Sold') and here.get('Faction') == 'RW' and here.get('Pattern'):
        from . import law
        law.move(state, -1, 'a debt to the Red Wake, unpaid in its space')


def tick(state):
    """The shark's calendar and Cotter's slips, run to today: on landing, on waiting in port, and at the exit of the Long."""
    r, out = rules(), state['Out']
    for ev in den.shark_days(state, r, state['Day']):
        kind, n = ev.split(':')
        if kind == 'interest':
            out.append('Mister Selwood adds his %d%%: %s. You owe %s.' % (r['Shark']['Rate'], core.mk(int(n)), core.mk(den.shark(state)['Owed'])))
        elif n == '1':
            out.append('A message waits at the port office, unsigned: "%s"' % r['Selwood']['Missed'])
            captlog.note(state, 'Missed a period with Mister Selwood. He says it must not happen twice.')
        else:
            out.append('Mister Selwood has sold your debt to the Red Wake. Fly in Wake space unpaid and the Wake will see it is known.')
            captlog.note(state, "Mister Selwood sold the debt to the Red Wake.")
    for thing in den.forfeit(state, state['Day']):
        out.append("Cotter's slip on the %s has run out. It is on the shelf now." % thing)


def goons(state, dest):
    """s23.4: the first missed period sends the goons. The next arrival is theirs: a boarding by raiders. True if it was."""
    tick(state)
    s = den.shark(state)
    if not s or not s.get('Goons'):
        return False
    s['Goons'] = False
    from . import boarding
    state['Out'].append(rules()['Selwood']['Goons'])
    boarding.start(state, 'raiders', why='shark')
    return True
