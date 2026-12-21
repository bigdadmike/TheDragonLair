"""portdeck.py - THE PORT DECK (owner 18:05 "in port random events or encounters have not occurred"; Gandor RULINGS 18:15
item 4, GB6's shape; Shakespeare's papers-and-port-cards.md part 2, 5d691984, "received and as ruled" 18:20 item 5;
NetRunner 2026-12-02). v1.

WHEN: once on landing at a port (1 in 6), and each day spent in port (1 in 4; a week waited draws at most one card). The
  wait buttons say the odds.
THE MIX, by the port's danger and law (weights out of 12):
  SAFE (danger 0-1, law 4+): friend 3, stranger with a job 3, deal 2, customs 2, rival 1, fare 1.
  MIDDLING (danger 2-3): stranger 2, deal 2, rival 2, fare 2, brawl 1, pickpocket 1, customs 1, friend 1.
  ROUGH (danger 4-5, or law 0-2): pickpocket 3, press gang 2, brawl 2, fare 2, rival 2, deal 1.
No card twice until every card in the deck has been seen (then the deck is shuffled again).
THE NINE CARDS. The first four (12-02) had plain outcomes; the other five are Gandor's RULING G12 (12-07 16:15).
  P1 THE PICKPOCKET: 5% of her cash, unless she catches them (Streetwise EASY, 8). Or call the watch [LAWFUL]: at law 4+
     the purse comes back by evening.
  P2 THE PRESS GANG: one of her crew in their net. Pay them off (500), talk them off (Leadership 15), or let the hand go.
  P7 A FRIEND FROM YOUR CAREER: a drink (a true tip: where something sells well within reach), or not tonight.
  P8 A RIVAL'S CAPTAIN: the rival with the most feeling toward her sits down. Talk (Persuade 12: attitude +1), or leave.
  A DEAL (G12 1): a dockhand has one or two lots of this port's export at 30% under the board. READ IT first if she
     likes (Broker 12): a pass and she knows which lots are honest. One lot in four is SHORT: it is worth half the board
     price, and the dealer here takes it off her for that. Buy blind, buy knowing, or walk.
  A STRANGER'S JOB (G12 2): one job from the board's generator, not on the board, at +25% of its pay. Take it now or it
     is gone. Streetwise 12 first, if she likes: a pass shows its danger and who is behind it.
  A BRAWL (G12 3): somebody swings at her or a hand. END IT (Melee 12): a pass is +1 standing with the port's flag; a
     miss is 200 in damages and one hand hurt for 3 days. Or PAY 200 and walk. Or LEAVE before it starts (Streetwise 8,
     no cost; a miss and it starts anyway).
  CUSTOMS (G12 4): a spot check on the pad. Carrying something customs care about: the Customs table's own check, as on
     landing. A clean hold: Admin 8. A pass is nothing, and "papers in order": +1 on her next haggle here. A miss is
     half a day and 100.
  A FARE (G12 5): somebody needs passage now to a named port within two spans (and within her drive). 1,800 (the cabin
     fare x 1.5); Persuade 12 makes it 2,400, and a miss loses nothing. She must lift for that port within 2 days, and it
     takes a cabin.
Every button has its odds and its price. A card that cannot be played where she stands (no free cabin for a fare, no
hold for a deal, three jobs held already) draws nothing that time."""
import zlib

from . import core, dice, rng, sector, talents, trade

LAND_IN, DAY_IN = 6, 4
MIX = {
    'safe': {'friend': 3, 'stranger': 3, 'deal': 2, 'customs': 2, 'rival': 1, 'fare': 1},
    'middling': {'stranger': 2, 'deal': 2, 'rival': 2, 'fare': 2, 'brawl': 1, 'pickpocket': 1, 'customs': 1, 'friend': 1},
    'rough': {'pickpocket': 3, 'press': 2, 'brawl': 2, 'fare': 2, 'rival': 2, 'deal': 1},
}
BUILT = ('pickpocket', 'press', 'friend', 'rival', 'deal', 'stranger', 'brawl', 'customs', 'fare')
PURSE_PCT, SPOT_DC, WATCH_LAW = 5, 8, 4
PRESS_PAY, PRESS_DC = 500, 15
TALK_DC = 12
# Gandor RULING G12 (12-07 16:15)
DEAL_UNDER, DEAL_READ_DC, DEAL_SHORT_IN, DEAL_SHORT_WORTH = 30, 12, 4, 50
JOB_MORE, JOB_READ_DC = 25, 12
BRAWL_DC, BRAWL_COST, BRAWL_HURT_DAYS, BRAWL_LEAVE_DC = 12, 200, 3, 8
CUSTOMS_DC, CUSTOMS_COST = 8, 100
FARE_TIMES, FARE_DC, FARE_MORE, FARE_DAYS, FARE_SPANS = 1.5, 12, 2400, 2, 2


def mix_of(system):
    d, law = int(system.get('Danger', 0)), int(system.get('Law', 0))
    if d >= 4 or law <= 2:
        return 'rough'
    if d <= 1 and law >= 4:
        return 'safe'
    return 'middling'


def _seen(state):
    return state.setdefault('PortSeen', [])


def draw(state, system, chance):
    """Roll the 1 in N; on a hit, pick a card from the mix (no repeats until all seen). Returns the card id or None."""
    if not system.get('Pattern') or state.get('Screen') != 'port' or state.get('PortCard'):
        return None
    if rng.randint(1, chance) != 1:
        return None
    mix = MIX[mix_of(system)]
    seen = _seen(state)
    pool = [(k, w) for k, w in sorted(mix.items()) if k not in seen] or sorted(mix.items())
    if len(pool) == len(mix):
        del seen[:]
    total = sum(w for _, w in pool)
    pick = rng.randint(1, total)
    for k, w in pool:
        pick -= w
        if pick <= 0:
            break
    seen.append(k)
    if k not in BUILT or not _ready(state, k):
        return None
    state['PortCard'] = {'Id': k, 'Purse': max(0, state['Marks']) * PURSE_PCT // 100}
    if k == 'press':
        crew = state['Ship']['Crew']
        state['PortCard']['Who'] = crew[rng.randint(1, len(crew)) - 1]['Name']
    if k == 'rival':
        r = max(state['Rivals'], key=lambda r: (abs(int(r.get('Attitude', 0))), r['Id']))
        state['PortCard']['Rival'] = r['Id']
    state['PortCard'].update(_deal(state, system, k))
    state['PortBack'] = state['Screen']
    state['Screen'] = 'portcard'
    return k


def export(system):
    """This port's export: the bulk good its pattern sells cheapest (G11's rule for the uncle's cargo)."""
    sold = [g for g in trade.GOODS if trade.sells(system, g)]
    return min(sold, key=lambda g: sector.pattern(system['Pattern'])['Sells'][g]) if sold else None


def fare_ports(state):
    """Ports a fare may ask for: within two spans of here, and within one lift of her drive."""
    reach = sector.reach(state, min(FARE_SPANS, int(state['Ship'].get('Span', 1))))
    return sorted(i for i in reach if sector.get(state, i).get('Pattern'))


def free_cabins(state):
    ship = state['Ship']
    return max(0, int(ship['Cabins']) - 1 - len(ship['Crew']) - int(state.get('Booked', 0) or 0) - (1 if state.get('PortFare') else 0))


def _ready(state, k):
    here = sector.here(state)
    if k == 'press':
        return bool(state['Ship']['Crew'])
    if k == 'rival':
        return bool(state.get('Rivals'))
    if k == 'pickpocket':
        return state['Marks'] > 0
    if k == 'deal':
        g = export(here)
        return bool(g) and trade.free_holds(state) >= 1 and state['Marks'] >= deal_price(state, here, g) and not _shut(here)
    if k == 'stranger':
        from . import jobs
        return len(state.get('Gigs', [])) < jobs.MAX_HELD and _job(state, here) is not None
    if k == 'fare':
        return free_cabins(state) >= 1 and bool(fare_ports(state))
    return True


def _shut(system):
    from . import shocks
    return shocks.shut(system)


def deal_price(state, system, gid):
    """One lot at 30% under the board."""
    return trade.buy_price(state, system, gid) * (100 - DEAL_UNDER) // 100


def _job(state, system):
    """The stranger's job: one from the board's generator that is not on the board, at +25%."""
    from . import jobs
    on = {j['Key'] for j in jobs.board(state, system)} | {g['Key'] for g in state.get('Gigs', [])}
    for k in range(40, 60):
        j = jobs._make(state, system, int(state['Day']), k)
        if j and j['Key'] not in on and (j['Verb'] == 'fetch' or j['Lots'] <= trade.free_holds(state)):
            j['Pay'] = (j['Pay'] * (100 + JOB_MORE) // 100 // 50) * 50
            j['Stranger'] = True
            return j
    return None


def _deal(state, system, k):
    """What a card needs settled when it is dealt (so a look at the buttons never rolls)."""
    if k == 'deal':
        n = min(rng.randint(1, 2), int(trade.free_holds(state)))
        return {'Good': export(system), 'Lots': n, 'Short': [rng.randint(1, DEAL_SHORT_IN) == 1 for _ in range(n)], 'Known': False,
                'Price': deal_price(state, system, export(system))}
    if k == 'stranger':
        return {'Job': _job(state, system), 'Known': False}
    if k == 'brawl':
        crew = state['Ship']['Crew']
        return {'Who': crew[rng.randint(1, len(crew)) - 1]['Name'] if crew else None}
    if k == 'fare':
        ports = fare_ports(state)
        fare = int(trade.rules()['Fares']['cabin_passenger_per_transit'] * FARE_TIMES)
        return {'To': ports[rng.randint(1, len(ports)) - 1], 'Pay': fare, 'Asked': False}
    return {}


def _odds(state, skill, dc, who=None, extra=(), adv=0):
    parts = core.skill_parts(who or state['Pc'], skill) + list(extra)
    if state.get('Difficulty') == 'story':
        parts.append((2, 'story setting'))
    return dice.odds_adv(parts, dc, adv) if adv else dice.odds(parts, dc)


def body(state):
    c = state['PortCard']
    here = sector.here(state)
    k = c['Id']
    if k == 'pickpocket':
        return ['THE DOCK AT %s.' % here['Name'].upper(), '', 'Your purse is lighter on the dock. %s gone, and a small back disappearing between the crates.' % core.mk(c['Purse'])]
    if k == 'press':
        return ['THE DOCK AT %s.' % here['Name'].upper(), '', 'Men with clubs are taking spacers off the dock for a picket. %s is in their net.' % c['Who']]
    if k == 'friend':
        return ['A BAR AT %s.' % here['Name'].upper(), '', 'Someone you served with, on the same dock, and buying.']
    if k == 'rival':
        from . import rivals
        r = rivals.by_id(state, c['Rival'])
        d = rivals.info(r)
        from . import life
        life.once(state, 'met:' + r['Id'], 'Met Captain %s of the %s, in a bar at %s.' % (d['Captain'], d['Ship'], here['Name']))
        said = d['Words'].get('Bar') or rivals.hail(r) or 'Captain.'   # Shakespeare 12-07 18:09: their bar line (rivals-text.json "Bar"); the hail if there is none
        return ['A BAR AT %s.' % here['Name'].upper(), '', 'Captain %s of the %s sits down at your table without asking.' % (d['Captain'], d['Ship'])] + (
            [d['Line']] if d.get('Line') else []) + ['%s> "%s"' % (d['Captain'], said)]
    if k == 'deal':
        g, n = trade.name(c['Good']).lower(), c['Lots']
        lines = ['THE DOCK AT %s.' % here['Name'].upper(), '', 'A dockhand, a tarpaulin, and %s of %s under it. "Fell off the manifest. %s a lot. The board says %s."' % (
            'a lot' if n == 1 else 'two lots', g, core.mk(c['Price']), core.mk(trade.buy_price(state, here, c['Good'])))]
        if c['Known']:
            short = sum(c['Short'])
            lines.append('You have read it: %s.' % ('every lot is honest' if not short else ('the lot is short' if n == 1 else ('both lots are short' if short == 2 else 'one of the two is short'))))
        return lines
    if k == 'stranger':
        from . import jobs
        j = c['Job']
        lines = ['A BAR AT %s.' % here['Name'].upper(), '', 'A stranger with a job that is not on the board, and a reason it is not.', jobs.describe(state, j)]
        if c['Known']:
            dest = sector.get(state, j['Place'])
            lines.append('You have asked around: %s is behind it; %s is danger %d%s.' % (j['Giver'], dest['Name'], int(dest.get('Danger', 0)),
                                                                                     ('. ' + j['CompLine']) if j.get('CompLine') and not j.get('Shown') else ''))
        return lines
    if k == 'brawl':
        return ['A BAR AT %s.' % here['Name'].upper(), '', 'A chair goes over. Somebody is squaring up to %s.' % (c['Who'] or 'you')]
    if k == 'customs':
        return ['THE PAD AT %s.' % here['Name'].upper(), '', 'Two customs officers and a clipboard at the foot of the ramp. A spot check.']
    if k == 'fare':
        return ['THE DOCK AT %s.' % here['Name'].upper(), '', 'Somebody with one bag and no time. "%s. Now. I will pay over the rate."' % sector.get(state, c['To'])['Name']]
    return []


def options(state):
    c = state['PortCard']
    k = c['Id']
    here = sector.here(state)
    if k == 'pickpocket':
        who = trade.best(state, 'Streetwise')
        o = [('Catch them. (Streetwise %d%%: the purse back)' % _odds(state, 'Streetwise', SPOT_DC, who), 'pc:catch')]
        o.append(('Call the watch. (%s. LAWFUL)' % ('law %d: it comes back by evening' % here['Law'] if here['Law'] >= WATCH_LAW else 'law %d: the watch will not bother' % here['Law']), 'pc:watch'))
        return o + [('Let it go. (%s lost)' % core.mk(c['Purse']), 'pc:no')]
    if k == 'press':
        o = []
        if state['Marks'] >= PRESS_PAY:
            o.append(('Pay them off. (%s)' % core.mk(PRESS_PAY), 'pc:pay'))
        o.append(('Talk them off. (Leadership %d%%)' % _odds(state, 'Leadership', PRESS_DC, adv=talents.panic_adv(state)), 'pc:talk'))
        return o + [('Let them take %s. (the hand is gone)' % c['Who'], 'pc:no')]
    if k == 'friend':
        return [('A drink, for old times. (they know where something sells well)', 'pc:drink'), ('Not tonight.', 'pc:no')]
    if k == 'rival':
        return [('Talk. (Persuade %d%%: they think better of you)' % _odds(state, 'Persuade', TALK_DC, extra=talents.diplomacy_parts(state)), 'pc:talk'),
                ('Finish your drink and leave.', 'pc:no')]
    if k == 'deal':
        n = c['Lots'] - (sum(c['Short']) if c['Known'] else 0)      # buying knowing: only the honest lots
        cost = c['Price'] * n
        o = []
        if not c['Known'] and not c.get('Read'):
            o.append(('Read it first. (Broker %d%%: you will know which lots are honest)' % _odds(state, 'Broker', DEAL_READ_DC, trade.best(state, 'Broker')), 'pc:read'))
        if n and state['Marks'] >= cost:
            if c['Known']:
                o.append(('Buy the honest lot%s. (%s, %d%% under the board)' % ('' if n == 1 else 's', core.mk(cost), DEAL_UNDER), 'pc:buy'))
            else:
                o.append(('Buy %s blind. (%s, %d%% under the board; one lot in %d is short, worth half)' % (
                    'the lot' if n == 1 else 'both lots', core.mk(cost), DEAL_UNDER, DEAL_SHORT_IN), 'pc:buy'))
        return o + [('Walk away.', 'pc:no')]
    if k == 'stranger':
        j = c['Job']
        o = []
        if not c['Known'] and not c.get('Read'):
            if talents.has_talent(state, 'ear-to-the-dock'):
                o.append(('Ask around first. (Ear to the Dock: automatic, no roll)', 'pc:read'))
            else:
                o.append(('Ask around first. (Streetwise %d%%: its danger, and who is behind it)' % _odds(state, 'Streetwise', JOB_READ_DC, trade.best(state, 'Streetwise')), 'pc:read'))
        return o + [('Take it. (%s, %d%% over the board\'s pay; now or never)' % (core.mk(j['Pay']), JOB_MORE), 'pc:take'), ('Not tonight.', 'pc:no')]
    if k == 'brawl':
        who = trade.best(state, 'Melee')
        adv = talents.panic_adv(state)
        o = [('End it. (%s, Melee %d%%: +1 standing here. A miss: %s damages%s)' % (who['Name'], _odds(state, 'Melee', BRAWL_DC, who, adv=adv), core.mk(BRAWL_COST),
                                                                                   ', and %s is hurt %d days' % (c['Who'], BRAWL_HURT_DAYS) if c['Who'] else ''), 'pc:fight')]
        if state['Marks'] >= BRAWL_COST:
            o.append(('Pay for the chair and walk. (%s)' % core.mk(BRAWL_COST), 'pc:pay'))
        if not c.get('Started'):
            o.append(('Leave before it starts. (Streetwise %d%%: no cost. A miss: it starts)' % _odds(state, 'Streetwise', BRAWL_LEAVE_DC, trade.best(state, 'Streetwise'), adv=adv), 'pc:leave'))
        return o
    if k == 'customs':
        if _dirty(state, here):
            return [('Open the hold. (the customs check on what you carry, as on landing)', 'pc:open')]
        return [('Show your papers. (Admin %d%%: +1 on your next haggle here. A miss: half a day and %s)' % (
            _odds(state, 'Admin', CUSTOMS_DC, adv=talents.customs_adv(state, False)), core.mk(CUSTOMS_COST)), 'pc:open')]
    if k == 'fare':
        to = sector.get(state, c['To'])['Name']
        o = []
        if not c['Asked']:
            o.append(('Ask for more. (Persuade %d%%: %s. A miss loses nothing)' % (_odds(state, 'Persuade', FARE_DC, extra=talents.diplomacy_parts(state)), core.mk(FARE_MORE)), 'pc:more'))
        return o + [('Take the fare to %s. (%s on arrival; a cabin; you must lift for %s within %d days)' % (to, core.mk(c['Pay']), to, FARE_DAYS), 'pc:take'),
                    ('No room, no time.', 'pc:no')]
    return [('Go on.', 'pc:no')]


def _dirty(state, here):
    """Is there anything aboard the customs here would check (a specialty good with a customs rule, a grey bulk good)?"""
    from . import specialty
    if any(specialty.customs_for(state, here, l['Id']) for l in specialty.lots(state)):
        return True
    for gid in trade.GOODS:
        grey = trade.bulk_rules(gid).get('Grey')
        if state['Ship']['Cargo'].get(gid) and grey and int(here.get('Law', 0)) >= int(grey['AtLaw']):
            return True
    return False


def act(state, cmd):
    c, out = state.get('PortCard'), state['Out']
    if not c:
        state['Screen'] = state.pop('PortBack', 'port') or 'port'
        return
    v, k = cmd.split(':')[1], c['Id']
    if _stays(state, c, k, v):                           # G12: a look before the choice keeps the card on the table
        return
    state.pop('PortCard', None)
    state['Screen'] = state.pop('PortBack', 'port') or 'port'
    if k == 'pickpocket':
        lost = c['Purse']
        if v == 'catch' and core.check(state, 'Streetwise', SPOT_DC, 'after the pickpocket', who=trade.best(state, 'Streetwise')):
            out.append('You catch a thin wrist at the end of the crates. A hungry kid. The purse comes back; you let the kid go.')
            return
        if v == 'watch' and sector.here(state)['Law'] >= WATCH_LAW:
            out.append('The watch takes your name. By evening a constable brings the purse to the ramp, a little lighter for the trouble. (law and order)')
            return
        state['Marks'] -= lost
        out.append('Gone. %s lighter, and a lesson about the dock.' % core.mk(lost))
    elif k == 'press':
        if v == 'pay' and state['Marks'] >= PRESS_PAY:
            state['Marks'] -= PRESS_PAY
            out.append('%s changes hands, and so does %s. The club men count it twice.' % (core.mk(PRESS_PAY), c['Who']))
            return
        if v == 'talk' and core.check(state, 'Leadership', PRESS_DC, 'talking the press gang down', adv=talents.panic_adv(state)):
            out.append('You put your hand on %s\'s shoulder and talk until the club men find someone easier.' % c['Who'])
            return
        crew = state['Ship']['Crew']
        gone = next((x for x in crew if x['Name'] == c['Who']), None)
        if gone:
            crew.remove(gone)
        out.append('They take %s down the dock in the net. You will not see them again this side of a picket.' % c['Who'])
    elif k == 'friend':
        if v == 'drink':
            out.append('An old friend, a slow drink. "%s"' % tip(state))
    elif k in ('deal', 'stranger', 'brawl', 'customs', 'fare'):
        _g12(state, c, k, v)
    elif k == 'rival':
        if v == 'talk':
            from . import rivals
            r = rivals.by_id(state, c['Rival'])
            d = rivals.info(r) if r else None
            w = d['Words'] if d else {}
            if r and core.check(state, 'Persuade', TALK_DC, 'talking shop', extra=talents.diplomacy_parts(state)):
                line = rivals.feel(state, r, 1, 'you talked shop in a bar')
                if w.get('BarWarm'):                       # Shakespeare 12-07 18:09: how the talk ended, in their voice
                    out.append('%s> "%s"' % (d['Captain'], w['BarWarm']))
                out.append(line or 'They leave thinking better of you.')
            else:
                if w.get('BarCold'):
                    out.append('%s> "%s"' % (d['Captain'], w['BarCold']))
                out.append('Talk goes nowhere. They finish their drink and go.')


def _stays(state, c, k, v):
    """The steps that do not end a card: reading a deal, asking around about a job, asking a fare for more, failing to
    leave a brawl. True if the card stays up."""
    out, here = state['Out'], sector.here(state)
    if k == 'deal' and v == 'read' and not c.get('Read'):
        c['Read'] = True
        if core.check(state, 'Broker', DEAL_READ_DC, 'reading the dockhand\'s lots', who=trade.best(state, 'Broker')):
            c['Known'] = True
            short = sum(c['Short'])
            out.append('You heft a corner of the tarpaulin. %s' % ('It is all there.' if not short else 'Light. %s short.' % ('It is' if c['Lots'] == 1 else ('Both are' if short == 2 else 'One of them is'))))
        else:
            out.append('You cannot tell, and he is not going to help you.')
        return True
    if k == 'stranger' and v == 'read' and not c.get('Read'):
        c['Read'] = True
        if talents.has_talent(state, 'ear-to-the-dock'):
            c['Known'] = True
            out.append('Ear to the Dock: one quiet word at the bar tells you who is paying and where it goes.')
        elif core.check(state, 'Streetwise', JOB_READ_DC, 'asking around about the stranger', who=trade.best(state, 'Streetwise')):
            c['Known'] = True
            out.append('A word with the barkeep, and you know who is paying and where it goes.')
        else:
            out.append('Nobody knows the stranger. Or nobody says.')
        return True
    if k == 'fare' and v == 'more' and not c['Asked']:
        c['Asked'] = True
        if core.check(state, 'Persuade', FARE_DC, 'naming a higher fare', extra=talents.diplomacy_parts(state)):
            c['Pay'] = FARE_MORE
            out.append('"%s. Fine. Just go."' % core.mk(FARE_MORE))
        else:
            out.append('"The rate and a half. That is the offer." It stays %s.' % core.mk(c['Pay']))
        return True
    if k == 'brawl' and v == 'leave' and not c.get('Started'):
        if core.check(state, 'Streetwise', BRAWL_LEAVE_DC, 'reading the room', who=trade.best(state, 'Streetwise'), adv=talents.panic_adv(state)):
            return False                                 # she is out of the door: the card ends, no cost (act says so)
        c['Started'] = True
        out.append('Too slow. Somebody is between you and the door.')
        return True
    return False


def _g12(state, c, k, v):
    """The five cards of G12, once the choice is made."""
    out, here = state['Out'], sector.here(state)
    if k == 'deal':
        good, n, short = c['Good'], c['Lots'], sum(c['Short'])
        if c['Known']:                                   # buying knowing: she takes only the honest lots
            n, short = n - short, 0
        if v != 'buy' or not n or state['Marks'] < c['Price'] * n:
            out.append('You leave him to his tarpaulin.')
            return
        state['Marks'] -= c['Price'] * n
        honest = n - short
        if honest:
            held = state['Ship']['Cargo'].get(good, 0)
            state['Paid'][good] = (state['Paid'].get(good, 0) * held + c['Price'] * honest) // (held + honest)
            state['Ship']['Cargo'][good] = held + honest
            state.setdefault('BoughtAt', {})[good] = here['Id']
        back = trade.buy_price(state, here, good) * DEAL_SHORT_WORTH // 100 * short
        state['Marks'] += back
        out.append('%s changes hands. %s' % (core.mk(c['Price'] * n), ('%d honest lot%s of %s in the hold.' % (honest, '' if honest == 1 else 's', trade.name(good).lower())) if honest else ''))
        if short:
            out.append('%s short: half a lot when you weigh %s. A dealer on the dock gives you %s for what is there.' % (
                'One lot is' if short == 1 else 'Both lots are', 'it' if short == 1 else 'each', core.mk(back)))
    elif k == 'stranger':
        if v != 'take':
            out.append('The stranger shrugs and takes the job to the next table.')
            return
        from . import jobs
        j = c['Job']
        state.setdefault('Gigs', []).append(j)
        if j['Verb'] != 'fetch':
            state['Ship']['Sealed'] = state['Ship'].get('Sealed', 0) + j['Lots']
        out.append('You take it: %s' % jobs.describe(state, j))
    elif k == 'brawl':
        if v == 'leave' and not c.get('Started'):
            out.append('You are out of the door before the first glass lands.')
        elif v == 'pay' and state['Marks'] >= BRAWL_COST:
            state['Marks'] -= BRAWL_COST
            out.append('%s on the bar for the chair. Nobody follows you out.' % core.mk(BRAWL_COST))
        else:
            who = trade.best(state, 'Melee')
            if core.check(state, 'Melee', BRAWL_DC, 'ending the brawl', who=who, adv=talents.panic_adv(state)):
                fac = here.get('Faction')
                if fac and fac != '-' and fac in state['Rep']:
                    state['Rep'][fac] = state['Rep'].get(fac, 0) + 1
                    out.append('%s puts the big one on the floor, gently. The bar buys the next round. (%s standing +1)' % (who['Name'], core.group(fac)['Name']))
                else:
                    out.append('%s puts the big one on the floor, gently. The bar buys the next round.' % who['Name'])
            else:
                state['Marks'] -= min(BRAWL_COST, max(0, state['Marks']))
                out.append('It goes badly, and the barkeep counts the damage: %s.' % core.mk(BRAWL_COST))
                hand = next((x for x in state['Ship']['Crew'] if x['Name'] == c['Who']), None)
                if hand:
                    hand['Hurt'] = hand.get('Hurt', 0) + 1
                    hand['Level'] = hand.get('Level', 0) - 1
                    state.setdefault('Bruised', []).append([hand['Name'], int(state['Day']) + BRAWL_HURT_DAYS])
                    out.append('%s is hurt: a level down for %d days.' % (hand['Name'], BRAWL_HURT_DAYS))
    elif k == 'customs':
        if _dirty(state, here):
            from . import specialty
            specialty.customs(state, here)
            trade.customs(state, here)
        elif core.check(state, 'Admin', CUSTOMS_DC, 'a spot check on the pad', adv=talents.customs_adv(state, False)):
            state['PapersInOrder'] = here['Id']
            out.append('"Papers in order." The dealers here will hear of it: +1 on your next haggle at %s.' % here['Name'])
        else:
            state['Marks'] -= min(CUSTOMS_COST, max(0, state['Marks']))
            out.append('A form is missing a stamp. Half a day on the pad and %s to put it right.' % core.mk(CUSTOMS_COST))
    elif k == 'fare':
        if v != 'take':
            out.append('They are already asking the next ship.')
            return
        state['PortFare'] = {'From': here['Id'], 'To': c['To'], 'Pay': int(c['Pay']), 'By': int(state['Day']) + FARE_DAYS}
        out.append('A bag goes up the ramp. %s when you set them down at %s. Lift for it by day %d.' % (
            core.mk(c['Pay']), sector.get(state, c['To'])['Name'], state['PortFare']['By']))


def heal(state):
    """A hand bruised in a brawl is whole again after three days (called as the days pass)."""
    left = []
    for name, until in state.get('Bruised', []):
        if int(state['Day']) < int(until):
            left.append([name, until])
            continue
        hand = next((x for x in state['Ship']['Crew'] if x['Name'] == name), None)
        if hand and hand.get('Hurt', 0) > 0:
            hand['Hurt'] -= 1
            hand['Level'] = hand.get('Level', 0) + 1
            if not hand['Hurt']:
                del hand['Hurt']
    if 'Bruised' in state:
        state['Bruised'] = left


def fare_aboard(state, origin, target_id, room):
    """At the lift (travel.py): the port card's fare boards if she lifts for their port, from where she met them, in
    time, with a cabin free. Returns (pay or 0, the line to say)."""
    pf = state.pop('PortFare', None)
    if not pf:
        return 0, ''
    name = sector.get(state, pf['To'])['Name']
    if origin['Id'] != pf['From'] or target_id != pf['To']:
        return 0, 'Your fare wanted %s. They watch you lift without them.' % name
    if int(state['Day']) > int(pf['By']):
        return 0, 'Your fare for %s gave up waiting and found another ship.' % name
    if room < 1:
        return 0, 'There is no cabin free for your fare to %s after all.' % name
    return int(pf['Pay']), ''


def tip(state):
    """The friend's true tip (Shakespeare 12-07 17:17: "sells cheap here" read wrong at a dear port): the best margin
    one link away on a good this port sells, with both prices said, so it is true whatever the port."""
    here = sector.here(state)
    best = None
    for i in here.get('Links', []):
        s = sector.get(state, i)
        for gid in trade.GOODS:
            if trade.buys(s, gid) and trade.sells(here, gid):
                gain = trade.sell_price({}, s, gid) - trade.buy_price({}, here, gid)
                if gain > 0 and (best is None or gain > best[0]):
                    best = (gain, gid, s)
    if not best:
        return 'Keep your cabins full. Passengers are the margin on a packet.'
    gain, gid, s = best
    return '%s. It is %s a lot on this dock and they are paying %s at %s.' % (
        trade.name(gid), core.mk(trade.buy_price({}, here, gid)), core.mk(trade.sell_price({}, s, gid)), s['Name'])


def wait_odds(n):
    """'1 in 4 a port card' words for the wait buttons."""
    return '1 in %d a day, something happens in port' % DAY_IN
