"""trade.py - the port exchange (RULINGS-G3 section 3; Dexter's trade.json).
price = Base x (1 + the pattern's percent) x the move. Every lot you buy moves that good's price at that port up 4 percent;
every lot you sell moves it down 4 percent. Stock comes back at 10 percent of the cap a day. A lot bought and sold back on the
same dock comes out even: a port never pays more for a good than it sells it for."""
from . import core, dice, freight, rng, sector, talents


def rules():
    return core.by_file('trade.json')


def goods():
    return rules()['Bulk']


GOODS = tuple(g['Id'] for g in core.by_file('trade.json')['Bulk'])       # Gandor s18.1: eight bulk goods, read from the data


def good(gid):
    for g in goods():
        if g['Id'] == gid:
            return g
    return None


def name(gid):
    return good(gid)['Name']


def _at(base, pct, move, size='small'):
    per = core.data()['Trade']['MoveBySize'].get(size or 'small', 0.04)
    return int(round(base * (1 + pct / 100.0) * (1 + per * move)))


def sells(system, gid):
    return sector.sells_good(system, gid)


def buys(system, gid):
    return sector.buys_good(system, gid)


def edge(state, gid, way=None):
    """The haggled percent for a good. A haggle is for one deal (G3 3d): once you have bought with it, it does not also
    raise what you sell for, and the other way round (SF-5 fix, Doc's hand play 2026-12-02: with both, buying one lot and
    selling it back at the same market made money every time, forever)."""
    used = state.get('HaggleWay', {}).get(gid)
    if way and used and used != way:
        return 0
    return state.get('Haggle', {}).get(gid, 0)


SHOAL_BUYS = {'provisions': 20, 'machinery': 15, 'arms': 25}     # Gandor G8: on secret-out, ports within a span of the Shoal


def shoal_pct(state, system, gid):
    """SF-30: percent the price moves at a port near the Shoal once the secret is out (0 elsewhere)."""
    if 'secret-out' not in state.get('Flags', []) or gid not in SHOAL_BUYS:
        return 0
    near = state.get('ShoalNear')
    if near is None:
        near = set()
        for x in state['Sector']['Systems']:
            if x['Id'] == 'S40':
                near |= set(i for n in ('1', '2', '3') for i in x['Reach'].get(n, []))
            elif 'S40' in x['Reach'].get('1', []) + x['Reach'].get('2', []) + x['Reach'].get('3', []):
                near.add(x['Id'])
        state['ShoalNear'] = near = sorted(near)
    return SHOAL_BUYS[gid] if system['Id'] in near else 0


def _trim_ready(state, system):
    return (isinstance(state, dict) and bool(state.get('Pc')) and talents.has_talent(state, 'trim-the-margin')
            and state.get('TrimVisit') != [system['Id'], int(state.get('Day', 1))])


def _trim_nth(state, system, i):
    return (0 if i < 2 else i - 1) if _trim_ready(state, system) else i


def buy_price(state, system, gid, nth=0):
    """What the next lot costs you (nth = lots further on)."""
    pat = sector.pattern(system['Pattern'])
    p = _at(good(gid)['Base'], pat['Sells'][gid], system['Port'][gid]['Move'] + nth, system['Size'])
    from . import shocks                                  # Gandor 18:15 2: an event at the port moves the price
    val = int(p * (100 - edge(state, gid, 'buy')) / 100.0 * (100 + shoal_pct(state, system, gid)) / 100.0 * shocks.factor(system, gid))
    if isinstance(state, dict) and state.get('Pc') and talents.has_decree(state, 'merchant-compact'):
        val = max(1, val * 95 // 100)
    if isinstance(state, dict) and state.get('HaggleWay', {}).get(gid) == 'sell':     # GEM-502: you sold here on a haggle, so a lot costs at least that to take back
        val = int(val * (100 + state.get('Haggle', {}).get(gid, 0)) / 100.0) + 1
    return val


def sell_price(state, system, gid, nth=0):
    """What the port pays for your next lot."""
    pat = sector.pattern(system['Pattern'])
    p = _at(good(gid)['Base'], pat['Buys'][gid], system['Port'][gid]['Move'] - 1 - nth, system['Size'])
    compact = isinstance(state, dict) and bool(state.get('Pc')) and talents.has_decree(state, 'merchant-compact')
    if compact:
        p = p * 105 // 100
    if pat['Sells'].get(gid) is not None:                 # never more than it sells the same lot for (before a sell haggle)
        same = _at(good(gid)['Base'], pat['Sells'][gid], system['Port'][gid]['Move'] - 1 - nth, system['Size'])
        if compact:
            same = max(1, same * 95 // 100)
        if state.get('HaggleWay', {}).get(gid) == 'buy':  # ...for you: you bought it here with a haggle, so not more than that
            same = int(same * (100 - state.get('Haggle', {}).get(gid, 0)) / 100.0) - 1
        p = min(p, same)
    from . import shocks                                  # Gandor 18:15 2 (the same factor both ways: she never sells above the buy price)
    return int(p * (100 + edge(state, gid, 'sell')) / 100.0 * (100 + shoal_pct(state, system, gid)) / 100.0 * shocks.factor(system, gid))


def used_holds(state):
    """Lots taken: bulk, sealed commission lots and specialty lots (SF-16, rounded up as the hold counts them)."""
    from . import specialty
    return sum(state['Ship']['Cargo'].values()) + state['Ship'].get('Sealed', 0) + specialty.room_used(state) + \
        (state['Ship'].get('Settlers', 0) + 9) // 10 + \
        (1 if 'boat-survivor-aboard' in state.get('Flags', []) and 'survivor-known' not in state.get('Flags', []) else 0) + \
        freight.room(state)                                     # G10 3/4: freight lots and the mail lot (NetRunner)


def free_holds(state):
    from . import specialty                             # SF-16: specialty lots take room too
    return state['Ship']['Holds'] - used_holds(state)


def cost_of(state, system, gid, n):
    return sum(buy_price(state, system, gid, _trim_nth(state, system, i)) for i in range(n))


def take_of(state, system, gid, n):
    return sum(sell_price(state, system, gid, _trim_nth(state, system, i)) for i in range(n))


def can_buy(state, system, gid):
    """How many lots you could buy right now."""
    from . import shocks
    if not sells(system, gid) or gid in state.get('Refused', {}) or shocks.shut(system):     # 18:15 2: a strike shuts the exchange
        return 0
    n, spent = 0, 0
    top = min(system['Port'][gid]['Stock'], free_holds(state))
    while n < top and spent + buy_price(state, system, gid, _trim_nth(state, system, n)) <= state['Marks']:
        spent += buy_price(state, system, gid, _trim_nth(state, system, n))
        n += 1
    return n


def can_sell(state, system, gid):
    from . import shocks
    if not buys(system, gid) or gid in state.get('Refused', {}) or shocks.shut(system) or shocks.wont_buy(system, gid):   # 18:15 2: strike, glut
        return 0
    return min(system['Port'][gid]['Room'], state['Ship']['Cargo'].get(gid, 0))


def buy(state, system, gid, n):
    n = max(0, min(int(n), can_buy(state, system, gid)))
    if n <= 0:
        return 0
    trimmed = _trim_ready(state, system)
    cost = cost_of(state, system, gid, n)
    p = system['Port'][gid]
    held = state['Ship']['Cargo'].get(gid, 0)
    state['Paid'][gid] = (state['Paid'].get(gid, 0) * held + cost) // (held + n)
    state['Marks'] -= cost
    if edge(state, gid):
        state.setdefault('HaggleWay', {}).setdefault(gid, 'buy')
    p['Stock'] -= n
    p['Move'] += (0 if n < 2 else n - 1) if trimmed else n
    if trimmed:
        state['TrimVisit'] = [system['Id'], int(state.get('Day', 1))]
    state.setdefault('BoughtAt', {})[gid] = system['Id']        # G10 2: the pair you work (rivals.py)
    state['Ship']['Cargo'][gid] = held + n
    from . import ledger                                  # SF-31: the Captain's Ledger
    ledger.on_buy(state, system, gid, n)
    state['Out'].append('Bought %d lot%s of %s for %s (%s a lot on average).%s' % (
        n, '' if n == 1 else 's', name(gid).lower(), core.mk(cost), core.mk(cost // n),
        ' Trim the Margin held the first two lots steady.' if trimmed and n >= 2 else ' The price here has gone up.'))
    return n


def sell(state, system, gid, n):
    n = max(0, min(int(n), can_sell(state, system, gid)))
    if n <= 0:
        return 0
    trimmed = _trim_ready(state, system)
    got = take_of(state, system, gid, n)
    p = system['Port'][gid]
    state['Marks'] += got
    if edge(state, gid):
        state.setdefault('HaggleWay', {}).setdefault(gid, 'sell')
    p['Room'] -= n
    p['Move'] -= (0 if n < 2 else n - 1) if trimmed else n
    if trimmed:
        state['TrimVisit'] = [system['Id'], int(state.get('Day', 1))]
    state['Ship']['Cargo'][gid] -= n
    if not state['Ship']['Cargo'][gid]:
        del state['Ship']['Cargo'][gid]
    gain = got - state['Paid'].get(gid, 0) * n
    state['Out'].append('Sold %d lot%s of %s for %s.%s' % (n, '' if n == 1 else 's', name(gid).lower(), core.mk(got),
                                                          (' Profit %s.' % core.mk(gain)) if gain > 0 else (' A loss of %s.' % core.mk(-gain)) if gain < 0 else ''))
    src = state.get('BoughtAt', {}).get(gid)
    if src and src != system['Id']:
        from . import rivals                     # G10 2: a pair you keep working draws rival traders
        rivals.worked(state, src, system['Id'], gid)
    state['Stats']['Trade'] = state['Stats'].get('Trade', 0) + gain
    from . import selwood                         # 18:00 4: his cut is of earnings
    selwood.earned(state, gain)
    from . import commissions                     # s6.4: the Trade Rating counts profit on cargo sold
    commissions.trade_profit(state, gain)
    from . import ledger                                  # SF-31: the pair and what it earned
    ledger.on_sell(state, system, gid, n, gain)
    if gain > 0:
        state['Stats']['Profits'] = state['Stats'].get('Profits', 0) + 1                 # SF-19: In the Black
    if gid == 'machinery' and system.get('Pattern') == 'mine':
        state['Stats']['MineMachinery'] = state['Stats'].get('MineMachinery', 0) + 1     # SF-19: Three Spans Deep
    return n


def haggle_dc(system):
    h = rules()['Haggle']
    return h['DC_at'].get(system['Pattern'], h['DC_at'].get(system['Name'], h['DC']))


def haggle_parts(state, system):
    """GEM-505: what a haggle adds to its d20, for the roll and the button."""
    steward = [(rules()['Haggle']['steward_bonus'], 'steward')] if any(c['Role'] == 'Steward' for c in state['Ship']['Crew']) else []
    papers = [(1, 'papers in order')] if state.get('PapersInOrder') == system['Id'] else []
    return core.skill_parts(best(state, 'Broker'), 'Broker') + steward + papers + core.style_parts(state)


def haggle_odds(state, system):
    return dice.odds(haggle_parts(state, system), haggle_dc(system))


def haggle(state, system, gid):
    """One offer and counter per good per visit (G3 3d)."""
    if gid in state.setdefault('Haggle', {}) or gid in state.setdefault('Refused', {}):
        return
    h = rules()['Haggle']
    who = best(state, 'Broker')
    parts = haggle_parts(state, system)
    if state.get('PapersInOrder') == system['Id']:          # Gandor G12 4: a clean spot check here: +1 on the next haggle
        state.pop('PapersInOrder')
    dc = haggle_dc(system)
    roll = rng.randint(1, 20)
    state['Out'] += dice.check_lines('%s, haggling over %s' % (who['Name'], name(gid).lower()), roll, parts, dc)
    total = dice.total(roll, parts)
    if roll == 20:
        state['Haggle'][gid] = 20
        state['Out'].append('The clerk laughs out loud and gives you twenty percent. Then, quieter: "%s"' % rumour(state))
    elif dice.passed(roll, parts, dc):
        pct = min(int(h['most'] * 100), 5 * (1 + (total - dc) // 3))
        state['Haggle'][gid] = pct
        state['Out'].append('The clerk sighs and moves %d percent your way.' % pct)
    elif total <= dc - 5:
        state['Refused'][gid] = state['Day'] + h['fail_by_5_refused_days']
        state['Out'].append('You push too hard. The clerk closes the book: no %s for you at this port for three days.' % name(gid).lower())
    else:
        state['Haggle'][gid] = 0
        state['Out'].append('The clerk has heard it all before. The price stands.')


def rumour(state):
    """A true tip: where something sells well within reach."""
    here = sector.here(state)
    tips = []
    for i in here['Links']:
        s = sector.get(state, i)
        from . import shocks
        if shocks.shut(s):                                   # M-23: a true tip never sends her to a port on strike
            continue
        for gid in GOODS:
            if shocks.wont_buy(s, gid):
                continue
            if buys(s, gid) and sells(here, gid) and sell_price({}, s, gid) > buy_price({}, here, gid) * 1.1:
                tips.append('They are paying %s a lot for %s at %s, and it sells cheap here.' % (core.mk(sell_price({}, s, gid)), name(gid).lower(), s['Name']))
    return rng.choice(tips) if tips else 'Keep your cabins full. Passengers are the margin on a packet.'


def best(state, skill):
    """Whoever aboard is best at this: you or a hand."""
    pc = state['Pc']
    top, score = pc, sum(a for a, _ in core.skill_parts(pc, skill))
    for c in state['Ship']['Crew']:
        if c['Skill'] == skill:
            as_pc = hand(c)
            sc = sum(a for a, _ in core.skill_parts(as_pc, skill))
            if sc > score:
                top, score = as_pc, sc
    return top


def crew_abilities(c):
    """Gandor 12-08 14:15 STATIONS 2: a named crewmate rolls her own characteristics (2d6 each), the same every time
    for the same name, kept on her once rolled. Unnamed hands stay at a flat 8."""
    if not c.get('Name'):
        return {a: 8 for a in core.data()['Abilities']}
    if not c.get('Abilities'):
        import random as _r
        R = _r.Random('crew:' + c['Name'])
        c['Abilities'] = {a: R.randint(1, 6) + R.randint(1, 6) for a in core.data()['Abilities']}
    return c['Abilities']


def hand(c):
    """A crew member dressed as a person for a check."""
    return {'Name': c['Name'], 'Skills': {c['Skill']: c['Level']}, 'Abilities': dict(crew_abilities(c)), 'Level': 1}


def tick(state, days):
    """Stock comes back, and the price drifts home with it (10 percent of the cap a day)."""
    for s in state['Sector']['Systems']:
        if not s.get('Pattern'):
            continue
        for gid, p in s['Port'].items():
            back = max(1, int(p['Cap'] * rules()['Price']['refill_share_of_cap_per_day'] * days))
            if sells(s, gid):
                p['Stock'] = min(p['Cap'], p['Stock'] + back)
            if buys(s, gid):
                p['Room'] = min(p['Cap'], p['Room'] + back)
            p['Move'] = max(0, p['Move'] - back) if p['Move'] > 0 else min(0, p['Move'] + back)
    for gid, until in list(state.get('Refused', {}).items()):
        if state['Day'] >= until:
            del state['Refused'][gid]
    from . import portdeck                                  # Gandor G12 3: a hand bruised in a brawl mends in three days
    portdeck.heal(state)
    from . import shocks                                    # Gandor 18:15 2: the events that move a price
    for head in shocks.tick(state, days):
        state.setdefault('Out', []).append('NEWS: ' + head)
    from . import exchange                                  # s22: the houses settle on the paper's clock (NetRunner)
    lines = exchange.settle(state)
    from . import news                                      # owner 18:03: the Bell rings them
    news.bell(state, lines)
    if lines and any((state.get('Exchange') or {}).get('Held', {}).values()):
        state.setdefault('Out', []).extend(lines)


def wake_lines(state, system):
    """The exchange's chalk: each rival's latest move here in the last week, and when two ships have worked this port
    this cycle, Shakespeare's two-rival line (push-G10-scenes.md 3)."""
    lines, latest, cycle = [], {}, []
    for day, ship, n, gid, way in system.get('Wake', []):
        ago = state['Day'] - day
        if ago <= 28 and ship not in cycle:
            cycle.append(ship)
        if ago <= 7:
            latest[ship] = (day, n, gid, way)
    for ship, (day, n, gid, way) in sorted(latest.items(), key=lambda kv: -kv[1][0]):
        ago = state['Day'] - day
        lines.append('The %s %s %d lots of %s here %s.' % (ship, way, n, name(gid).lower(),
                                                          'today' if ago == 0 else 'yesterday' if ago == 1 else '%d days ago' % ago))
    if len(cycle) >= 2:
        lines.append('The %s and the %s have both worked this pair this cycle. The board says so in chalk.' % (cycle[-2], cycle[-1]))
    from . import rivals
    crews = len(rivals.crews_at(state, system['Id'])) if state.get('Rivals') else 0
    if crews > rivals.PORT_MAX:                     # Gandor 14:43 1: the game tells her
        lines.append('%s crews are working %s this cycle.' % (NUMBER_WORDS.get(crews, str(crews)), system['Name']))
    return lines


NUMBER_WORDS = {3: 'Three', 4: 'Four', 5: 'Five', 6: 'Six'}


def bulk_rules(gid):
    return (good(gid) or {}).get('Rules') or {}


def spans_from_here(state):
    """{system id: spans from here} at the ship's own span, for every system she can reach."""
    span, start = int(state['Ship'].get('Span', 1)), state['At']
    seen, edge, n = {start: 0}, [start], 0
    while edge:
        n += 1
        nxt = []
        for i in edge:
            for k in range(1, span + 1):
                for j in sector.get(state, i)['Reach'].get(str(k), []):
                    if j not in seen:
                        seen[j] = n
                        nxt.append(j)
        edge = nxt
    return seen


def nearest(state, test, far=None):
    """'Slag, 1 span': the nearest system (not here) that passes test, by spans; '' if none."""
    far = far if far is not None else spans_from_here(state)
    best = sorted((n, s['Name']) for s in state['Sector']['Systems'] if s['Id'] != state['At'] and s['Id'] in far and test(s)
                  for n in [far[s['Id']]])
    return ('%s, %d span%s' % (best[0][1], best[0][0], '' if best[0][0] == 1 else 's')) if best else ''


def board(state, system):
    """Gandor s18.0: every exchange lists EVERY good: sold here, bought here, or not here and where it is sold."""
    lines = []
    lines.extend(wake_lines(state, system))       # G10 2: "the exchange names who was there" (Shakespeare's lines)
    far = spans_from_here(state)
    for gid in GOODS:
        p = system['Port'][gid]
        have = state['Ship']['Cargo'].get(gid, 0)
        bits = []
        if sells(system, gid):
            bits.append('the port sells at %s (%d lots on the dock)' % (core.mk(buy_price(state, system, gid)), p['Stock']))
        if buys(system, gid):
            bits.append('pays %s (wants %d)' % (core.mk(sell_price(state, system, gid)), p['Room']))
        if not bits:
            src = nearest(state, lambda s, g=gid: sells(s, g), far)
            bits.append(('not here: sold at %s' % src) if src else 'not here, and not sold within your reach')
        lines.append('%s: %s.' % (name(gid), '; '.join(bits)))
        if have:
            paid = state['Paid'].get(gid, 0)
            lines.append('    You carry %d, %s.' % (have, ('bought at %s a lot' % core.mk(paid)) if paid else 'left aboard by the last captain'))
    return lines


def specialty_not_here(state, system):
    """Gandor s18.0: the specialties sit on the same board: each one not sold here, and where it is."""
    from . import specialty
    far, out = spans_from_here(state), []
    for gid, g in sorted(specialty.table().items(), key=lambda kv: kv[1]['Name']):
        if specialty.at_source(system, gid) or specialty.secondary(system, gid) or specialty.never_here(system, gid):   # Doc 12-08: a market's second lots are here too
            continue
        src = nearest(state, lambda s, i=gid: bool(s.get('Pattern')) and specialty.at_source(s, i), far)
        out.append('  %s: not here: sold at %s.' % (g['Name'], src) if src else '  %s: not sold within your reach.' % g['Name'])
    return (['SPECIALTY GOODS not sold here:'] + out) if out else []


def warn(state, system):
    """What landing there does to the bulk in the hold (Gandor 12-02 09:36: say it before the choice): a thief, a grey
    good's customs, chemicals' papers."""
    bits, cargo = [], state['Ship']['Cargo']
    from . import specialty
    for gid in GOODS:
        if not cargo.get(gid):
            continue
        r = bulk_rules(gid)
        th = r.get('Theft')
        if th and specialty.names(system) & set(th.get('At', [])):
            bits.append('one lot of %s in %d walks off the dock' % (name(gid).lower(), 6 // int(th.get('ChanceIn6', 1))))
        grey = r.get('Grey')
        if grey and system.get('Pattern') and int(system.get('Law', 0)) >= int(grey.get('SeizedAtLaw', 99)):
            bits.append('the %s will be seized: Law %d' % (name(gid).lower(), int(system.get('Law', 0))))
        elif grey and system.get('Pattern') and int(system.get('Law', 0)) >= int(grey['AtLaw']):
            bits.append('customs look at the %s (DC %d)' % (name(gid).lower(), specialty._customs_dc(state, system, {'Dc': grey['Dc']})))
    return '; '.join(bits)


def on_land(state, here):
    """Gandor s18.1, as the port takes the ship: a thief at Scuttle walks off with a lot of electronics (1 in 6), and a
    grey good (munitions) meets customs at Law 4 or more (DC 14, by the crew's best talker; seized on a fail)."""
    if not here.get('Pattern'):
        return
    out, cargo = state['Out'], state['Ship']['Cargo']
    from . import specialty
    for gid in GOODS:
        th = bulk_rules(gid).get('Theft')
        if cargo.get(gid) and th and specialty.names(here) & set(th.get('At', [])) and rng.randint(1, 6) <= int(th.get('ChanceIn6', 1)):
            cargo[gid] -= 1
            if not cargo[gid]:
                del cargo[gid]
            out.append('At %s a lot of %s walks off the pad while you are signing the berth papers.' % (here['Name'], name(gid).lower()))
    customs(state, here)


def customs(state, here):
    """The customs check on grey bulk goods (munitions), lifted out of on_land unchanged so a spot check on the pad
    (Gandor G12 4) is the same check."""
    out, cargo = state['Out'], state['Ship']['Cargo']
    from . import specialty
    for gid in GOODS:
        grey = bulk_rules(gid).get('Grey')
        if not cargo.get(gid) or not grey or int(here.get('Law', 0)) < int(grey['AtLaw']):
            continue
        outright = int(here.get('Law', 0)) >= int(grey.get('SeizedAtLaw', 99))       # Gandor 16:54: seized at Law 4+, no roll
        skill = specialty._talker(state)
        dc = specialty._customs_dc(state, here, {'Dc': grey['Dc']})
        has_cb = any(l['Id'] == 'contraband' for l in state['Ship'].get('Spec', []))
        adv = talents.customs_adv(state, has_cb) if skill == 'Admin' or talents.has_milestone(state, 'hardened-crew') else 0
        if not outright and core.check(state, skill, dc, 'customs on the %s' % name(gid).lower(), who=best(state, skill), adv=adv):
            out.append('Customs at %s look at the %s and look away.' % (here['Name'], name(gid).lower()))
            continue
        n = cargo.pop(gid)
        out.append('CUSTOMS at %s: %d lot%s of %s seized. Law %d does not let it through.' % (here['Name'], n, '' if n == 1 else 's',
                                                                                         name(gid).lower(), int(here.get('Law', 0))))


def papers_dc(state, system):
    """Gandor s18.1: chemicals want their papers: +2 on a customs boat's check at Law 4 or more."""
    add = 0
    for gid in GOODS:
        r = bulk_rules(gid).get('PapersDcAtLaw')
        if r and state['Ship']['Cargo'].get(gid) and int(system.get('Law', 0)) >= int(r[0]):
            add = max(add, int(r[1]))
    return add


def why_not(state, system):
    """SF-40 (owner 15:46 at Kettle, hold full, one button: "so how do I buy, or why cant I? or how do I sell, and why
    cant I?"): every good you cannot buy or sell here, and why, in plain words, with where to go instead."""
    from . import game
    out, ship = [], state['Ship']
    full = free_holds(state) == 0
    from . import shocks
    if shocks.shut(system):                               # Gandor 18:15 2: a strike
        return ['WHY NOT: ' + shocks.port_lines(state, system)[0] + '. Nothing is bought or sold here until it ends.']
    for g in GOODS:
        held = ship['Cargo'].get(g, 0)
        nm = name(g)
        if held and not can_sell(state, system, g):
            if shocks.wont_buy(system, g):
                out.append('  %s: you carry %d, but there is a glut of it here: nobody is buying it until day %d.' % (nm, held, int(shocks.at(system)['Until'])))
            elif g in state.get('Refused', {}):
                out.append('  %s: you carry %d, but the dealers here will not deal in it with you for a few days (a haggle went badly).' % (nm, held))
            elif not buys(system, g):
                where = sorted((n, s['Pattern'] != 'market', s['Name'], s['Pattern']) for s in state['Sector']['Systems']
                               if s['Id'] != system['Id'] and buys(s, g) for n in [game.spans_to(state, s['Id'])] if n)
                near = ', '.join('%s (%s, %d span%s)' % (w, pat, n, '' if n == 1 else 's') for n, _, w, pat in where[:4])
                out.append('  %s: you carry %d, but %s does not buy %s%s. Sell at %s.' % (
                    nm, held, system['Name'], nm.lower(), ': it makes them' if sells(system, g) else '', near or 'a port that wants it'))
            else:
                out.append('  %s: you carry %d, but the dock has no room for more today.' % (nm, held))
        if sells(system, g) and not can_buy(state, system, g) and g not in state.get('Refused', {}):
            if full:
                why = 'your hold is full (%d of %d lots: %s)' % (used_holds(state), ship['Holds'], hold_parts(state))
            elif system['Port'][g]['Stock'] == 0:
                why = 'the dock has none left today'
            else:
                why = 'one lot costs %s and you have %s' % (core.mk(buy_price(state, system, g, 0)), core.mk(state['Marks']))
            out.append('  %s: for sale here, but %s.' % (nm, why))
    if out:
        out = ['WHY NOT:'] + out
        if full:
            out.append('  A full hold buys nothing: sell first, or carry it where it pays.')
    return out


def manifest(state):
    """SF-41 (owner 16:05): the hold in words. What is aboard, how many lots, what you paid a lot, what it fetches HERE
    (when this port buys it), and the nearest ports that buy it."""
    from . import game, scenes
    ship, here = state['Ship'], sector.here(state)
    out = ['THE MANIFEST: %s, %d of %d lots full, %s in hand.' % (ship['Name'], used_holds(state), ship['Holds'], core.mk(state['Marks'])), '']
    cargo = {g: n for g, n in (ship.get('Cargo') or {}).items() if n}
    if not cargo:
        out.append('  No bulk cargo aboard.')
    for g, n in sorted(cargo.items()):
        paid = state.get('Paid', {}).get(g)
        out.append('%d LOT%s OF %s' % (n, '' if n == 1 else 'S', name(g).upper()) + ('  (paid %s a lot, %s in all)' % (core.mk(paid), core.mk(paid * n)) if paid else '  (cost you nothing)'))
        if here.get('Pattern') and can_sell(state, here, g):
            k = can_sell(state, here, g)
            out.append('      Sells here at %s for %d: %s.' % (here['Name'], k, core.mk(take_of(state, here, g, k))))
        else:
            out.append('      %s does not buy it.' % here['Name'] if here.get('Pattern') else '      No port here.')
        where = sorted((n2, s['Name'], s['Pattern']) for s in state['Sector']['Systems']
                       if s['Id'] != here['Id'] and buys(s, g) for n2 in [game.spans_to(state, s['Id'])] if n2)
        if where:
            out.append('      Wanted at: ' + ', '.join('%s (%s, %d span%s)' % (w, p, k, '' if k == 1 else 's') for k, w, p in where[:5]) + '.')
        out.append('')
    spec = ship.get('Spec') or []
    if spec or ship.get('Sealed'):
        out.append('SPECIALTY AND SEALED:')
        for l in spec:
            out.append('  %s' % scenes.good_name(l['Id']))
        if ship.get('Sealed'):
            out.append('  %d sealed lot%s for a job (not yours to sell)' % (ship['Sealed'], '' if ship['Sealed'] == 1 else 's'))
        out.append('')
    for f in ship.get('Freight', []):
        out.append('FREIGHT: %d lot%s for %s, %s on delivery.' % (f['Lots'], '' if f['Lots'] == 1 else 's', sector.get(state, f['To'])['Name'], core.mk(f['Pay'])))
    if state.get('Booked') or state.get('BookedIce'):
        out.append('PASSENGERS BOOKED: %d in cabins, %d on ice%s.' % (state.get('Booked', 0), state.get('BookedIce', 0),
                   (' for ' + sector.get(state, state['BookedFor'])['Name']) if state.get('BookedFor') else ''))
    return out


def hold_parts(state):
    """SF-48 (owner 18:00): what is taking the hold, in words - so a full hold never looks half empty."""
    from . import freight as _fr, specialty
    ship, parts = state['Ship'], []
    for g, n in sorted((ship.get('Cargo') or {}).items()):
        if n:
            parts.append('%d %s' % (n, name(g).lower()))
    fl = sum(int(f.get('Lots', 0)) for f in ship.get('Freight', []))
    if fl:
        parts.append('%d freight for the shipper' % fl)
    if state.get('MailContract'):
        parts.append('1 Charter mail')
    if ship.get('Sealed'):
        parts.append('%d sealed for a job' % ship['Sealed'])
    if specialty.room_used(state):
        parts.append('%d specialty' % specialty.room_used(state))
    if ship.get('Settlers'):
        parts.append('%d for settlers' % ((ship['Settlers'] + 9) // 10))
    if 'boat-survivor-aboard' in state.get('Flags', []) and 'survivor-known' not in state.get('Flags', []):
        parts.append('1 for the sleeper\'s berth')
    return ', '.join(parts) or 'nothing'
