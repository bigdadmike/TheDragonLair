"""freight.py - G10 3 and 4 (Gandor, RULINGS-G10 v1.2): freight by the lot and the Charter mail contract.
NetRunner, 2026-12-02 (Doc's N2 of 14:00). Shakespeare's scenes G1 (the shipper) and G2 (the postmaster) are
data/modules/shipper.json and post.json.

FREIGHT: at every port, shipments for each port one span away: small port 1-2 lots, medium 1-3, large 2-5 (by the
  port you are in). 200 mk a lot a span, paid when it lands. Whole shipments only. A span that comes out late pays half;
  a lot lost (a fight, a robbery, a tow) is owed back at its pay x2. The offers are fixed for the port call (a hash of
  the voyage, the day you landed and the two ports), so waiting a day does not deal a new board and no dice are drawn.
MAIL: a contract at a Charter post office (a port the Charter holds), from LAW +3, with a gunner aboard. One lot of hold
  is kept for it while it runs. Each span flown under contract pays 1,500 mk, paid as you land at a post office.
  NOT built: private mail (G10 3: a letter for a named person); law standing itself is N3 (state['Law'], 0 until then)."""
import zlib

from . import core, sector

PER_LOT_SPAN = 200
LOTS = {'small': (1, 2), 'medium': (1, 3), 'large': (2, 5)}
MAIL_PER_SPAN = 1500
MAIL_LAW = 3


def _roll(state, key, lo, hi):
    """A fixed number from lo to hi for this voyage and key: the board does not change while you stand at it."""
    h = zlib.crc32(('%s|%s' % (state.get('Seed', 0), key)).encode('utf-8'))
    return lo + h % (hi - lo + 1)


def call_day(state):
    return int(state.get('CallDay', state['Day']))


def offers(state, here=None):
    """[(dest id, lots, pay)] on the shipper's board here, this port call; a shipment taken is gone from it."""
    from . import law
    here = here or sector.here(state)
    if not here.get('Pattern') or law.charter_shut(state, here) or law.shut(state, here):
        return []
    lo, hi = LOTS.get(here.get('Size'), LOTS['medium'])
    taken = {tuple(t) for t in state.get('FreightTaken', [])}
    out = []
    for dest_id in sorted(sector.reach(state, state['Ship']['Span'])):
        dest = sector.get(state, dest_id)
        if not dest.get('Pattern') or (call_day(state), dest_id) in taken:
            continue
        n = _roll(state, '%d|%s|%s' % (call_day(state), here['Id'], dest_id), lo, hi)
        out.append((dest_id, n, n * PER_LOT_SPAN))
    if out and law.law(state) >= 6:                         # G10 4: at +6, one more freight lot at every port
        d, n, _ = out[0]
        out[0] = (d, n + 1, (n + 1) * PER_LOT_SPAN)
    return out


def room(state):
    """Hold taken by freight and the mail lot."""
    return sum(f['Lots'] for f in state['Ship'].get('Freight', [])) + (1 if state.get('MailContract') else 0)


def take(state, i):
    from . import trade
    out = state['Out']
    board = offers(state)
    if not 0 <= i < len(board):
        return
    dest_id, n, pay = board[i]
    if trade.free_holds(state) < n:
        out.append('"Whole lots only," says the shipper. You have room for %d.' % max(0, trade.free_holds(state)))
        return
    state['Ship'].setdefault('Freight', []).append({'To': dest_id, 'Lots': n, 'Pay': pay, 'From': state['At'], 'Late': False})
    state.setdefault('FreightTaken', []).append([call_day(state), dest_id])
    out.append('%d lot%s of freight for %s: %s when it lands.' % (n, '' if n == 1 else 's', sector.get(state, dest_id)['Name'], core.mk(pay)))


def post_office(system):
    return bool(system.get('Pattern')) and system.get('Faction') == 'CH'


def has_gunner(state):
    return any(c.get('Role') == 'Gunner' for c in state['Ship']['Crew'])


def law(state):
    from . import law as lawmod
    return lawmod.law(state)


def can_sign(state):
    from . import law as lawmod
    here = sector.here(state)
    return post_office(here) and law(state) >= MAIL_LAW and has_gunner(state) and not state.get('MailContract') and not lawmod.charter_shut(state, here)


def sign(state):
    from . import trade
    if not can_sign(state):
        return
    if trade.free_holds(state) < 1:
        state['Out'].append('"One lot," she says. "Clear one and come back."')
        return
    state['MailContract'] = {'Since': state['Day'], 'Spans': 0}
    state['Out'].append('  Charter mail contract: one lot kept, %s a span, paid at any post office.' % core.mk(MAIL_PER_SPAN))


def end_contract(state):
    if state.get('MailContract') and post_office(sector.here(state)):
        _pay_mail(state)
        state['MailContract'] = None
        state['Out'].append('  The mail contract is closed. The lot is yours again.')


def _pay_mail(state):
    mc = state.get('MailContract')
    if mc and mc['Spans']:
        pay = mc['Spans'] * MAIL_PER_SPAN
        state['Marks'] += pay
        from . import selwood
        selwood.earned(state, pay)
        from . import law, commissions
        law.delivered_on_time(state)                        # G10 4: a mail delivery counts toward the law standing
        commissions.trade_add(state, 2, 'the Charter mail arrives when you say.')
        state['Out'].append('Charter mail, %d span%s: %s.' % (mc['Spans'], '' if mc['Spans'] == 1 else 's', core.mk(pay)))
        mc['Spans'] = 0


def on_depart(state, late):
    """travel.depart: every shipment aboard is on this span; a late span makes it late."""
    for f in state['Ship'].get('Freight', []):
        if late:
            f['Late'] = True
    if state.get('MailContract'):
        state['MailContract']['Spans'] += 1


def on_land(state, here):
    """travel.land, at a port: the board is new, freight for here is paid, and a post office pays the mail."""
    state['CallDay'] = state['Day']
    state['FreightTaken'] = [t for t in state.get('FreightTaken', []) if t[0] == state['Day']]
    keep = []
    for f in state['Ship'].get('Freight', []):
        if f['To'] != here['Id']:
            keep.append(f)
            continue
        pay = f['Pay'] // 2 if f['Late'] else f['Pay']
        state['Marks'] += pay
        from . import selwood
        selwood.earned(state, pay)
        state['Stats']['Freight'] = state['Stats'].get('Freight', 0) + 1
        from . import commissions                       # s6.4: +2 a contract on time, -3 late
        commissions.trade_add(state, -3 if f['Late'] else 2, 'freight on time, every time.')
        if not f['Late']:
            from . import law
            law.delivered_on_time(state)
        state['Out'].append('Freight delivered: %d lot%s, %s.%s' % (f['Lots'], '' if f['Lots'] == 1 else 's', core.mk(pay),
                                                                     ' Late, so half.' if f['Late'] else ''))
    state['Ship']['Freight'] = keep
    if post_office(here):
        _pay_mail(state)


def lose(state):
    """The cargo is gone (a fight, a robbery, a tow): freight aboard is owed back at its pay x2."""
    lost = state['Ship'].get('Freight', [])
    if not lost:
        return
    owed = sum(2 * f['Pay'] for f in lost)
    state['Marks'] -= owed
    state['Ship']['Freight'] = []
    state['Out'].append('The freight went with it. The shippers will want %s for it, and they get it.' % core.mk(owed))


def lines(state):
    """The shipper's board and what you carry, for the freight screen."""
    here = sector.here(state)
    out = ["THE SHIPPER'S BOARD at %s. %s a lot a span, paid when it lands. Late, half. Lose it, double." % (here['Name'], core.mk(PER_LOT_SPAN))]
    for dest_id, n, pay in offers(state):
        out.append('  %s: %d lot%s, %s.' % (sector.get(state, dest_id)['Name'], n, '' if n == 1 else 's', core.mk(pay)))
    if not offers(state):
        out.append('  Nothing on the board for a port in one span.')
    for f in state['Ship'].get('Freight', []):
        out.append('  Aboard: %d lot%s for %s, %s.%s' % (f['Lots'], '' if f['Lots'] == 1 else 's', sector.get(state, f['To'])['Name'], core.mk(f['Pay']),
                                                        ' Late: half.' if f['Late'] else ''))
    if state.get('MailContract'):
        out.append('  Charter mail: one lot kept, %d span%s flown since the last post office.' % (state['MailContract']['Spans'], '' if state['MailContract']['Spans'] == 1 else 's'))
    return out


def options(state):
    from . import trade
    o = [('Take the %d lot%s for %s. (%s)' % (n, '' if n == 1 else 's', sector.get(state, d)['Name'], core.mk(pay)), 'freight:%d' % i)
         for i, (d, n, pay) in enumerate(offers(state)) if trade.free_holds(state) >= n]
    if state.get('MailContract') and post_office(sector.here(state)):
        o.append(('Close the mail contract.', 'mailend'))
    return o + [('Back to the ship.', 'sub:')]
