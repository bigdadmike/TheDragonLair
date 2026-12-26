"""specialty.py - specialty lots (Doc SF-16; Dexter X6 / Gandor G3 v1.3 3c in data/trade.json Specialty; BACKLOG-Starfall #10).

Twelve goods that are not on the bulk exchange: medicine, luxuries, data, live cargo, arms, contraband, ship parts, rare
metals, salvage, relics, coffee and dreamleaf. Each is bought at its Source worlds at a flat price (StockPerVisit lots a visit), and sells for Buy + Percent at
the worlds named in SellWhere, or for Elsewhere percent at any other port that is not a Source (Elsewhere 0: nowhere
else). Each has its risk, as filed:
  data       half a lot; worthless 28 days after it was bought
  live cargo one lot lost each span without a steward aboard
  luxuries   one in six a port call at Scuttle, a lot is stolen
  arms       customs DC 15 where Halden holds the world (Admin or Deceive): seized and Halden -2
  contraband customs DC 18 at every landing (12 with a Haven stamp): seized and Charter -3
  rare metals the assay, Sensors DC 12 when you buy: failed, each lot one in four is short weight (sells 30% under)
  salvage    Mechanic DC 15 when you sell: a part worth 3,000 mk more
  relics     a Sarai seal (standing 3, or Admin DC 18) or customs DC 18 everywhere: seized and Sarai -3
  dreamleaf  customs DC 10 + law where law is 2 or more: seized and the holder -2
data's Sarai patrol question: Deceive or Admin DC 12 at a Sarai port, or Sarai -1 (Gandor 12-02 09:36). Lots live in state['Ship']['Spec'] as {'Id', 'Day', 'Paid', 'Short', 'Seal'}; they take hold room like any lot (data half).
"""
import math

from . import core, rng, sector, talents, trade


_TABLE = {}


def table():
    rows = trade.rules().get('Specialty', [])
    if _TABLE.get('rows') is not rows:                 # OPT-01 (NetRunner): built once per rules list, not on every call
        _TABLE.clear()
        _TABLE.update(rows=rows, map={g['Id']: g for g in rows})
    return _TABLE['map']


def good(gid):
    return table().get(gid)


def lots(state):
    return state['Ship'].setdefault('Spec', [])


def room_used(state):
    """Hold lots the specialty lots take (two data half-lots make one)."""
    return int(math.ceil(sum(float(good(l['Id'])['LotSize']) for l in lots(state) if good(l['Id']))))


_RAW = {}


def names(system):
    """A world's names: as shown, and as filed (sector.json; a world can be renamed for the player)."""
    if not _RAW:
        import json
        import os
        with open(os.path.join(core.ROOT, 'data', 'sector.json'), encoding='utf-8') as h:
            _RAW.update({x['Id']: x['Name'] for x in json.load(h)['Systems']})
    return {system['Name'], _RAW.get(system['Id'], system['Name'])}


def at_source(system, gid):
    return bool(names(system) & set(good(gid).get('Source', [])))


def never_here(system, gid):
    """s19: a good that is never shown or traded at these worlds (stillwort: the tutorial ports)."""
    return bool(names(system) & set((good(gid) or {}).get('Rules', {}).get('NeverAt', [])))


def _sell_by(system, gid):
    """s19's buyers by holder and kind of port (stillwort): the first rule that fits, or None."""
    for r in (good(gid) or {}).get('Rules', {}).get('SellBy', []):
        if r.get('Holder') and system.get('Faction') != r['Holder']:
            continue
        if r.get('Pattern') and system.get('Pattern') != r['Pattern']:
            continue
        if r.get('Systems') and not names(system) & set(r['Systems']):
            continue
        return r
    return None


def sell_by_words(g):
    """'Halden markets +40% (taxed 20%), Vellum and Lanternfall +60%, havens +80%'."""
    bits = []
    for r in g.get('Rules', {}).get('SellBy', []):
        who = ' and '.join(r['Systems']) if r.get('Systems') else '%s%ss' % (
            (core.group(r['Holder'])['Name'].replace('the ', '').split()[0] + ' ') if r.get('Holder') else '', r.get('Pattern', 'port'))
        bits.append('%s +%d%%%s' % (who, r['Percent'], (' (taxed %d%%)' % r['Tax']) if r.get('Tax') else ''))
    return ', '.join(bits)


def tax_pct(system, gid):
    r = _sell_by(system, gid)
    return int(r.get('Tax', 0)) if r else 0


def _fever(system, gid):
    k = (system or {}).get('Shock') or {}
    return k.get('Kind') == 'plague' and k.get('Good', 'medicine') == gid


def sell_pct(system, gid):
    """Percent over Buy this world pays, or None when it does not buy."""
    g = good(gid)
    if _fever(system, gid) and system.get('Pattern') and not at_source(system, gid) and not never_here(system, gid):
        return int(g['Elsewhere'])                            # M-11: a fever port buys medicine, whatever it does the rest of the year
    if not system.get('Pattern') or at_source(system, gid) or never_here(system, gid) or secondary(system, gid):
        return None
    if names(system) & set(g.get('Rules', {}).get('Refuse', [])):
        return None
    if g.get('Rules', {}).get('SellBy'):
        r = _sell_by(system, gid)
        return int(r['Percent']) if r else None
    hit = next((w['Percent'] for w in g.get('SellWhere', []) if w['System'] in names(system)), None)
    if hit is not None:
        return int(hit)
    return int(g['Elsewhere']) if int(g.get('Elsewhere', 0)) > 0 else None


def price_sell(system, lot, state=None):
    pct = sell_pct(system, lot['Id'])
    if pct is None:
        return None
    p = good(lot['Id'])['Buy'] * (100 + pct) // 100
    if state is not None:                                 # SF-30: the Shoal is buying (arms +25 near it, once the secret is out)
        from . import trade
        p = p * (100 + trade.shoal_pct(state, system, lot['Id'])) // 100
    if lot.get('Short'):
        p = p * 70 // 100
    from . import shocks                                  # Gandor 18:15 2: a plague doubles medicine; a boom or a raid lifts everything
    p = int(p * shocks.factor(system, lot['Id']))
    tax = tax_pct(system, lot['Id'])
    if tax:                                               # s19: the Free Worlds license it and take their 20% at the sale
        p = p * (100 - tax) // 100
    return p


def _visit(state, system):
    v = state.setdefault('SpecVisit', {})
    call = state.get('CallDay')                               # M-17: a new landing is a new visit, even straight back to the same dock
    if v.get('At') != system['Id'] or v.get('Call', call) != call:
        v.clear()
        v['At'] = system['Id']
    v['Call'] = call
    return v


# SF-54 (owner 19:42 "still not seeing ops to really buy specials"): besides the named source worlds, every port of a
# fitting kind carries a lot a visit of the everyday specialty goods, at 5% over the source price. Not the story goods
# (arms, contraband, data, dreamleaf, relics, stillwort): those stay where Gandor put them.
SECONDARY = {'yard': ('shipparts', 'salvage'), 'foundry': ('shipparts',), 'mine': ('raremetals',), 'farm': ('coffee', 'livecargo'),
             'market': ('luxuries', 'medicine'), 'hub': ('medicine', 'luxuries'), 'depot': ('coffee', 'medicine')}
SECONDARY_PCT = 5


def secondary(system, gid):
    g = good(gid)
    if g is None or _fever(system, gid) or at_source(system, gid) or never_here(system, gid) or gid not in SECONDARY.get(system.get('Pattern') or '', ()):
        return False
    if any(w['System'] in names(system) for w in g.get('SellWhere', [])) or _sell_by(system, gid):
        return False                                          # a world named as a buyer stays a buyer
    return True


def buy_price(system, gid):
    g = good(gid)
    return g['Buy'] if at_source(system, gid) else g['Buy'] * (100 + SECONDARY_PCT) // 100


def can_buy(state, system, gid):
    g = good(gid)
    if not at_source(system, gid) and not secondary(system, gid):
        return 0
    stock = int(g.get('Rules', {}).get('StockPerVisit', g.get('Rules', {}).get('StockPerCycle', 1))) if at_source(system, gid) else 1
    left = stock - int(_visit(state, system).get(gid, 0))
    size = float(g['LotSize'])
    room = trade.free_holds(state) + room_used(state)     # NetRunner (SF-too-hard): freight, mail and settlers take room too; this missed them
    used = sum(float(good(l['Id'])['LotSize']) for l in lots(state) if good(l['Id']))
    fits = room - used >= size - 1e-9
    return max(0, left) if fits and state['Marks'] >= buy_price(system, gid) else 0


def buy(state, system, gid):
    g, out = good(gid), state['Out']
    if not can_buy(state, system, gid):
        out.append('No %s for you here now.' % g['Name'].lower())
        return False
    price = buy_price(system, gid)
    state['Marks'] -= price
    lot = {'Id': gid, 'Day': int(state['Day']), 'Paid': price, 'Short': False}
    at = g.get('Rules', {}).get('AtBuy')
    if at and not core.check(state, at['Skill'], at['Dc'], 'the assay', who=trade.best(state, at['Skill'])):
        if rng.randint(1, 4) <= int(at['OnFail'].get('ShortWeightChanceIn4', 1)):
            lot['Short'] = True                              # you will find out when you sell it
    seal = g.get('Rules', {}).get('Seal')
    if seal:                                                  # relics: a Sarai seal by standing, or by talking the clerk round
        if state['Rep'].get(seal['Group'], 0) >= int(seal.get('StandingAtLeast', 3)) or \
                core.check(state, seal['OrSkill'], seal['OrDc'], 'a Sarai seal', who=trade.best(state, seal['OrSkill'])):
            lot['Seal'] = True
            out.append('The Sarai clerk seals the crate: it will pass any customs house.')
        else:
            out.append('No Sarai seal on this one: every customs house will want to look.')
    lots(state).append(lot)
    v = _visit(state, system)
    v[gid] = v.get(gid, 0) + 1
    where = ', '.join(w['System'] for w in g.get('SellWhere', [])[:4]) or sell_by_words(g)
    out.append('Bought a lot of %s for %s. It sells best at %s%s.' % (g['Name'].lower(), core.mk(price), where or 'the right buyer',
               (', and for %d%% over %s at most other ports' % (g['Elsewhere'], core.mk(g['Buy']))) if g.get('Elsewhere') else ''))
    return True


def sell(state, system, gid):
    out = state['Out']
    mine = [l for l in lots(state) if l['Id'] == gid]
    if not mine or price_sell(system, mine[0], state) is None:
        return False
    lot = mine[0]
    p = price_sell(system, lot, state)
    at = good(gid).get('Rules', {}).get('AtSell')
    found = 0
    if at and core.check(state, at['Skill'], at['Dc'], 'going through the salvage', who=trade.best(state, at['Skill'])):
        found = int(at['OnPass'].get('BonusMk', 0))           # salvage: a part worth more than the lot
    lots(state).remove(lot)
    state['Marks'] += p + found
    from . import achieve
    achieve.note_sold_specialty(state, gid)
    line = 'Sold a lot of %s for %s (%s over what you paid).' % (good(gid)['Name'].lower(), core.mk(p + found), core.mk(p + found - lot['Paid']))
    if found:
        line += ' In the bottom of the crate, a part nobody listed: %s more.' % core.mk(found)
    if lot.get('Short'):
        line += ' The buyer weighs it twice: short weight, 30% off.'
    out.append(line)
    return True


def options(state, system):
    """Replies for the exchange: sell what this world buys, buy what it is a source of."""
    o = []
    for gid in sorted({l['Id'] for l in lots(state)}):
        lot = next(l for l in lots(state) if l['Id'] == gid)
        p = price_sell(system, lot, state)
        if p is not None:
            n = sum(1 for l in lots(state) if l['Id'] == gid)
            o.append(('Sell a lot of %s. (%s; %d aboard)' % (good(gid)['Name'].lower(), core.mk(p), n), 'ssell:' + gid))
    for gid, g in sorted(table().items()):
        if can_buy(state, system, gid):
            o.append(('Buy a lot of %s. (%s; %s)' % (g['Name'].lower(), core.mk(buy_price(system, gid)), g.get('Risk', 'no risk') if g.get('Risk') != 'none' else 'no risk'),
                      'sbuy:' + gid))
    return o


def board(state, system):
    """Lines for the exchange board: what this world deals in, and what you carry."""
    out = []
    src = [g for gid, g in sorted(table().items()) if at_source(system, gid) or secondary(system, gid)]
    if src:
        out.append('SPECIALTY LOTS here (a lot each a visit, unless it says):')
        for g in src:
            where = ', '.join('%s +%d%%' % (w['System'], w['Percent']) for w in g.get('SellWhere', [])[:4]) or sell_by_words(g)
            out.append('  %s: %s a lot. Sells at %s%s. Risk: %s.' % (g['Name'], core.mk(buy_price(system, g['Id'])), where,
                                                                      (', anywhere else +%d%%' % g['Elsewhere']) if g.get('Elsewhere') else '', g.get('Risk', 'none')))
    else:
        out.append('SPECIALTY LOTS: none on this dock. Yards and foundries carry ship parts, mines rare metals, farms coffee and live cargo, markets and hubs luxuries and medicine.')
    if lots(state):
        kinds = {}
        for l in lots(state):
            kinds.setdefault(l['Id'], []).append(l)
        bits = []
        for gid, ls in sorted(kinds.items()):
            pct = sell_pct(system, gid)
            r = good(gid).get('Rules', {})
            refused = names(system) & set(r.get('Refuse', []))
            bits.append('%s x%d (%s)' % (good(gid)['Name'], len(ls), ('sells here +%d%%' % pct) if pct is not None else
                                         r.get('RefuseLine', 'no buyer here') if refused else 'no buyer here'))
        out.append('Your specialty lots: ' + '; '.join(bits) + '.')
    return out


def warn(state, system):
    """Gandor 12-02 09:36: the odds on the screen before the choice. What landing there risks for the lots aboard."""
    bits = []
    ids = sorted({l['Id'] for l in lots(state)})
    for gid in ids:
        r = (good(gid) or {}).get('Rules', {})
        th = r.get('Theft')
        if th and names(system) & set(th.get('At', [])):
            bits.append('one lot of %s in %d walks off the dock' % (good(gid)['Name'].lower(), 6 // int(th.get('ChanceIn6', 1))))
        cu = customs_for(state, system, gid)
        if cu:
            bits.append('customs look at the %s (DC %d)' % (good(gid)['Name'].lower(), _customs_dc(state, system, cu)))
        if gid == 'data' and system.get('Faction') == 'SA' and system.get('Pattern'):
            bits.append('a Sarai patrol asks about the data (DC 12)')
    return (' (' + '; '.join(bits) + ')') if bits else ''


def customs_rules(gid):
    """A good's customs: one rule (Customs) or several (CustomsAll, s19's stillwort); the first that applies here counts."""
    r = (good(gid) or {}).get('Rules', {})
    return r.get('CustomsAll') or ([r['Customs']] if r.get('Customs') else [])


def customs_for(state, here, gid):
    return next((cu for cu in customs_rules(gid) if _customs_here(state, here, gid, cu)), None)


def cold_berths(state):
    """s19: an ice berth nobody sleeps in keeps one warm-spoiling lot cold."""
    return max(0, int(state['Ship'].get('Ice', 0)) - int(state.get('BookedIce', 0) or 0))


def _spoil_warm(state):
    """s19 (stillwort): each lot has one chance in four to go grey a span, unless a climate hold keeps it: the cold store
    (tech 'cold') keeps them all, an empty ice berth keeps one."""
    from . import tech
    warm = [l for l in lots(state) if (good(l['Id']) or {}).get('Rules', {}).get('SpoilsIn4')]
    if not warm or tech.done(state, 'cold'):
        return
    gone = []
    for l in warm[cold_berths(state):]:
        if rng.randint(1, 4) <= int(good(l['Id'])['Rules']['SpoilsIn4']):
            gone.append(l)
    for l in gone:
        lots(state).remove(l)
    if gone:
        state['Out'].append('%d lot%s of %s went grey in the warm of the hold. Nobody will pay for grey.' % (
            len(gone), '' if len(gone) == 1 else 's', good(gone[0]['Id'])['Name'].lower()))


def _customs_here(state, here, gid, cu):
    when = str(cu.get('When', 'always'))
    if not here.get('Pattern'):
        return False
    if here.get('Faction') in cu.get('NotHolders', []):
        return False
    if when.startswith('holder:') and here['Faction'] != when.split(':')[1]:
        return False
    if when.startswith('law>=') and int(here.get('Law', 0)) < int(when.split('>=')[1]):
        return False
    if cu.get('UnlessSeal') and all(l.get('Seal') for l in lots(state) if l['Id'] == gid):
        return False
    return True


def _customs_dc(state, here, cu):
    dc = int(here.get('Law', 0)) + 10 if str(cu['Dc']) == '10+law' else int(cu['Dc'])
    if cu.get('DcWithHavenStamp') and 'haven-stamp' in state['Flags']:
        dc = int(cu['DcWithHavenStamp'])
    from . import quirks, law
    if quirks.has(state, 'false-bulkhead'):
        dc -= 4
    if talents.has_decree(state, 'free-port-charter'):
        dc -= 2
    return dc + law.customs_mod(state, here)                # G10 4: the law standing moves every customs DC


def _talker(state):
    """Deceive or Admin, whichever the best hand aboard is better at (NetRunner 09:54: by the crew, not the captain alone)."""
    def best(sk):
        return core.rank(trade.best(state, sk), sk)
    return 'Deceive' if best('Deceive') >= best('Admin') else 'Admin'


def on_land(state):
    """Arrival: stale data, spoiled live cargo, a thief at Scuttle, customs on arms and contraband. Returns nothing; prints."""
    out, here = state['Out'], sector.here(state)
    keep = []
    for l in lots(state):
        g = good(l['Id']) or {}
        days = g.get('Rules', {}).get('ExpiresDays')
        if days and int(state['Day']) - int(l['Day']) > int(days):
            out.append('The %s you bought on day %d has gone stale: nobody will pay for it now.' % (g['Name'].lower(), l['Day']))
            continue
        keep.append(l)
    state['Ship']['Spec'] = keep
    live = [l for l in lots(state) if (good(l['Id']) or {}).get('Rules', {}).get('Spoils')]
    if live and not any(c['Role'] == 'Steward' for c in state['Ship']['Crew']):
        lots(state).remove(live[0])
        out.append('One lot of live cargo did not survive the span. A steward would have kept it alive.')
    _spoil_warm(state)
    if not here.get('Pattern'):
        return
    if here.get('Faction') == 'SA' and any(l['Id'] == 'data' for l in lots(state)):
        skill = _talker(state)
        if core.check(state, skill, 12, 'a Sarai patrol asking where the data came from', who=trade.best(state, skill), adv=talents.panic_adv(state)):
            out.append('The Sarai patrol logs your answer and lets the data by.')
        else:
            state['Rep']['SA'] = state['Rep'].get('SA', 0) - 1
            out.append('The Sarai patrol does not like your answer. Nothing is taken (data is legal), but the Sarai will remember: Sarai standing -1.')
    for l in list(lots(state)):
        th = (good(l['Id']) or {}).get('Rules', {}).get('Theft')
        if th and names(here) & set(th.get('At', [])) and rng.randint(1, 6) <= int(th.get('ChanceIn6', 1)):
            lots(state).remove(l)
            out.append('At %s a lot of %s walks off the pad while you are signing the berth papers.' % (here['Name'], good(l['Id'])['Name'].lower()))
            break
    customs(state, here)


def customs(state, here):
    """The customs check on every specialty good aboard that this port checks (lifted out of on_land unchanged, so a
    spot check on the pad, Gandor G12 4, is the same check)."""
    out = state['Out']
    hidden_left = talents.shadow_hidden_lots(state)
    has_cb = any(l['Id'] == 'contraband' for l in lots(state))
    for gid in sorted({l['Id'] for l in lots(state)}):
        cu = customs_for(state, here, gid)                   # s19: the first of a good's customs rules that applies here
        if not cu:
            continue
        dc = _customs_dc(state, here, cu)                      # SF-18: a false bulkhead takes 4 off
        skill = _talker(state)
        shadow_applies = gid in ('contraband', 'arms', 'dreamleaf') and talents.has_talent(state, 'shadow-bulkhead')
        adv = 1 if shadow_applies else (talents.customs_adv(state, has_cb) if skill == 'Admin' or talents.has_milestone(state, 'hardened-crew') else 0)
        if gid == 'contraband' and not talents.shadow_covers_all(state):   # G10 4: -1 a lot carried through a customs roll, unless hidden in Shadow Bulkhead
            from . import law
            exposed = max(0, sum(1 for l in lots(state) if l['Id'] == gid) - hidden_left)
            if exposed:
                law.move(state, -exposed, 'contraband carried into a customs house')
        if core.check(state, skill, dc, 'customs on the %s' % good(gid)['Name'].lower(), who=trade.best(state, skill), adv=adv):
            out.append('Customs at %s look at the %s and look away.' % (here['Name'], good(gid)['Name'].lower()))
            if shadow_applies:
                hidden_left = max(0, hidden_left - sum(1 for l in lots(state) if l['Id'] == gid))
            continue
        keep_hidden = min(hidden_left, sum(1 for l in lots(state) if l['Id'] == gid and not l.get('Seal'))) if shadow_applies else 0
        hidden_left = max(0, hidden_left - keep_hidden)
        kept_list, seized_n = [], 0
        kept_shadow = 0
        for l in lots(state):
            if l['Id'] != gid or l.get('Seal'):
                kept_list.append(l)
            elif kept_shadow < keep_hidden:
                kept_list.append(l)
                kept_shadow += 1
            else:
                seized_n += 1
        state['Ship']['Spec'] = kept_list
        if seized_n == 0:
            out.append('Shadow Bulkhead: customs search the hold at %s and miss %d hidden lot%s of %s.' % (
                here['Name'], kept_shadow, '' if kept_shadow == 1 else 's', good(gid)['Name'].lower()))
            continue
        n = seized_n
        if gid == 'contraband' and talents.shadow_covers_all(state):
            from . import law
            law.move(state, -n, 'contraband found by customs')
        fac, delta = cu['OnFail'].get('Standing', [None, 0])
        if fac == 'holder':
            fac = here['Faction'] if here['Faction'] != '-' else None
        if fac:
            state['Rep'][fac] = state['Rep'].get(fac, 0) + int(delta)
        out.append('CUSTOMS at %s: %d lot%s of %s seized%s%s.' % (
            here['Name'], n, '' if n == 1 else 's', good(gid)['Name'].lower(),
            (' (%d hidden in the shadow bulkhead)' % kept_shadow) if kept_shadow else '',
            (', and %s standing %+d' % (core.group(fac)['Name'], delta)) if fac else ''))
        held = int(cu['OnFail'].get('HeldDays', 0))
        if held:                                              # s19: the Compact holds the ship while it files the seizure
            state['Day'] += held
            out.append('The Compact holds the ship %d days while it files the seizure. Day %d.' % (held, state['Day']))
        wanted = cu['OnFail'].get('WantedOn')
        if wanted:
            key = 'caught-' + gid
            state['Stats'][key] = state['Stats'].get(key, 0) + 1
            if state['Stats'][key] == int(wanted):
                from . import law
                law.move(state, -3, 'caught twice with %s in Compact space: wanted' % good(gid)['Name'].lower())
