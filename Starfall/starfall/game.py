"""game.py - Starfall's state and its one way in: command(state, cmd). The window never touches the rules;
it shows view(state) and sends back the Cmd of whatever was picked."""
import glob
import json
import re
import os

from . import VERSION, achieve, boarding, buoys, captlog, career, commissions, core, dens, exchange, freight, gear, journal, loads, jobs, law, ledger, mining, outposts, quirks, tech, rivals, negotiate, news, portdeck, rng, shocks, salvage, sector, selwood, ship as shipmod, talents, trustdesk, shipfight, specialty, systems, trade, travel, uncle, life

_MODULES = {}


def modules():
    if not _MODULES:
        for path in sorted(glob.glob(os.path.join(core.ROOT, 'data', 'modules', '*.json'))):
            with open(path, encoding='utf-8') as h:
                m = json.load(h)
            _MODULES[m['Id']] = m
    return _MODULES


def new_game(seed=None):
    rng.init(seed if seed is not None else int.from_bytes(os.urandom(4), 'big') % 2000000000 + 1)
    state = {'Version': VERSION, 'Seed': rng.seed(), 'Day': 1, 'Out': [], 'Flags': [], 'Rep': {}, 'Stats': {}, 'Paid': {}, 'Haggle': {}, 'Seen': [],
             'Screen': 'create', 'Sub': '', 'Job': None, 'Fight': None, 'Unit': 0, 'Event': '', 'Scene': None, 'Refused': {}}
    career.begin(state)
    return state


def launch(state, ship_name, tail=None):
    """Creation is done: the Tailings (charted, or a new Tail from a seed), the Marigold and her paper (G3 2b)."""
    paper = core.data()['Paper']
    state['Sector'] = sector.generate(tail)
    state['At'] = state['Sector']['Home']
    state['Seen'] = [state['At']]
    shares = state.pop('Shares', 0)
    spare = max(0, shares - paper['Balance'] // paper['PerShare'])
    balance = max(0, paper['Balance'] - paper['PerShare'] * shares) + state.pop('Debt', 0)
    state['Marks'] += spare * paper['PerShare'] // 2
    state['Ship'] = shipmod.new_ship('tern', ship_name, balance, paper['Payment'])
    state['Ship']['Cargo'] = {'ore': 4}                      # the last owner's, still in the hold (G3 1c)
    quirks.marigold(state['Ship'])                           # SF-18: her own three
    state['Ship']['Fuel'] = 2                                # S3 scene 5: fuel for two spans is the first bill
    state['Paid'] = {'ore': 0}
    # SF-55 (owner 20:08): a rich uncle - 10,000 mk more, and the rest of the hold full of electronics. The tutorial's four lots
    # of ore stay as they were.
    uncle = dict(core.data().get('Uncle', {'Marks': 10000}))
    # Gandor G11 (12-07): his cargo is the HOME PORT'S OWN EXPORT (the good its pattern sells cheapest), paid at the
    # home price on day 1 - so the first act is a haul to a port that wants it, not a sale across the counter.
    home0 = sector.here(state)
    sold = [g for g in trade.GOODS if trade.sells(home0, g) and g != 'ore']
    uncle['Good'] = min(sold, key=lambda g: sector.pattern(home0['Pattern'])['Sells'][g]) if sold else 'electronics'
    room = state['Ship']['Holds'] - sum(state['Ship']['Cargo'].values())
    if room > 0:
        state['Ship']['Cargo'][uncle['Good']] = state['Ship']['Cargo'].get(uncle['Good'], 0) + room
        state['Paid'][uncle['Good']] = trade.buy_price(state, home0, uncle['Good']) if trade.sells(home0, uncle['Good']) else 0
    state['Marks'] += uncle['Marks']
    # SF-55 (owner 20:09): start knowing the price boards of the 20 nearest ports, so the analyzer and the ticker work on day one
    home = sector.here(state)
    near = sorted((sector.distance(state, home['Id'], x['Id']), x['Name'], x['Id']) for x in state['Sector']['Systems']
                  if x.get('Pattern') and x.get('Port'))
    # owner 20:11: "a random amount modified by skills or maybe INT": 2d6 + 8, + 2 a point of INT modifier, + 2 a level of Broker
    pc = state['Pc']
    d1, d2 = rng.randint(1, 6), rng.randint(1, 6)
    imod, brk = core.mod(pc['Abilities'].get('INT', 7)), int(pc.get('Skills', {}).get('Broker', 0) or 0)
    known = max(6, min(len(near), 8 + d1 + d2 + 2 * imod + 2 * brk))
    for _, _, sid in near[:known]:
        ledger.note_port(state, sector.get(state, sid))
        ledger.book(state)['Ports'][sid]['Sheet'] = True          # SF-47: a month-old sheet, not a board you saw today
    letter = []                                              # Shakespeare's BAD 1: the will first, then the letter (after the counter)
    letter.append('[ROLL] The broker\'s sheets: 2d6 %d+%d +8 %+d INT x2 %+d Broker x2 = %d of the nearest ports known.' % (d1, d2, 2 * imod, 2 * brk, known))
    best = ledger.analyze(state, home, uncle['Good'], state['Paid'].get(uncle['Good']) or None, top=1)
    if best:
        letter.append('Pinned to the sheets, in the broker\'s hand, for the %s:' % trade.name(uncle['Good']).lower())
        letter.append(best[0])
    # Shakespeare's letter (scribe\\uncle-letter.md, 12-07), and the broker's pin: one known port that pays for it (G11 2)
    lots, gname = max(0, room), trade.name(uncle['Good']).lower()
    letter.extend([
        'Averill slides one more thing across. "Also this. It came by Charter post, paid at the far end, which is rare."',
        '"So you have a ship. Your mother would have said it was a mistake, and she was right about most things, and I am sending money anyway. '
        'Every captain starts broke. I did. I would rather you started only nearly broke."',
        '"Enclosed, %s. In your hold, %d lots of %s, bought here where it is cheap. Sell them where it is not. That is the whole trade. '
        'Everyone will tell you it is harder than that. It is, but not by much."' % (core.mk(uncle['Marks']), lots, gname),
        '"My broker has copied out his price sheets for the ports nearest you. They are a month old. Prices are like fish: trust them fresh, '
        'check them after. Do not write to thank me. Write when you have made your first payment. I want to know which of us was right. Your uncle."'])
    k = next((i for i, l in enumerate(letter) if l.startswith('Averill slides')), 0)
    letter = letter[k:] + letter[:k]                         # the letter first; then the sheets it speaks of, and the broker's pin
    state['UncleGood'] = uncle['Good']
    state['Due'] = paper['FirstDue']
    state['Cycle'] = paper['Every']
    state['CycleStart'] = state['Marks']
    for g in core.data()['Groups']:
        state['Rep'].setdefault(g['Id'], 0)
    state['Rep']['LL'] -= 1
    rivals.begin(state)
    state.pop('Create', None)
    state['Screen'] = 'port'
    first = core.by_file('bridge-lines.json')['Homeworlds'].get(state['Pc']['Home'], {}).get('FirstDay')
    state['FirstDay'] = first or ''
    if 'tut' in modules():
        state['UncleLines'] = letter                         # said as the counter scene ends, before the pad
        scene_start(state, 'tut:counter')
    else:
        state.setdefault('Out', []).extend(letter)


# ---------------------------------------------------------------- scenes (the same JSON shape as Ashfall's modules)

def title_of(state):
    """The ship calls you Acting-Captain until the first payment is made (Shakespeare, S3)."""
    return 'Captain' if 'first-payment' in state['Flags'] else 'Acting-Captain'


def _odds_tag(state, choice):
    """Gandor's rule, odds on every button (Dexter's SF-36 hand play): a reply that rolls says its chance first."""
    ck = choice.get('Check')
    if not ck or '%)' in choice.get('Text', ''):
        return ''
    try:
        extra = talents.diplomacy_parts(state) if ck['Skill'] in ('Persuade', 'Leadership') else None
        return ' (%s %d%%)' % (ck['Skill'], core.odds_for(state, ck['Skill'], int(ck['Dc']), extra=extra))      # GEM-505: the captain rolls it, so the captain's odds
    except Exception:
        return ''


def _nearest(state, pattern):
    """The nearest port of a pattern from here, in spans at the ship's drive: (name, spans, holder's name)."""
    best = None
    for s in state['Sector']['Systems']:
        if s['Pattern'] == pattern and s['Id'] != state['At']:
            n = spans_to(state, s['Id'])
            if n and (best is None or n < best[1]):
                best = (s['Name'], n, core.group(s['Faction'])['Name'])
    return best


def _small(n):
    """Halloran counts in words: 'Six lots free.' (Doc 12-08 hand play)."""
    w = ['no', 'one', 'two', 'three', 'four', 'five', 'six', 'seven', 'eight', 'nine', 'ten']
    return w[n] if 0 <= n < len(w) else str(n)


def fmt(state, text):
    here = sector.here(state)
    ship = state['Ship']
    text = text.replace('{firstday}', state.get('FirstDay', ''))
    if '{foundry}' in text and state.get('Sector'):            # Dexter's SF-36 hand play: the chart says where, not the script
        f = _nearest(state, 'foundry')
        text = text.replace('{foundry}', ('%s, %s into %s space' % (f[0], '%d span%s' % (f[1], '' if f[1] == 1 else 's'), f[2].replace('the ', '')))
                            if f else 'a long way off')
    if '{uncle-' in text and state.get('UncleGood'):            # Gandor 12-07 16:35: the uncle's lots at Kettle (Shakespeare's line)
        g = state['UncleGood']
        lots = int(ship.get('Cargo', {}).get(g, 0))
        home, there = int(state.get('Paid', {}).get(g) or 0), trade.sell_price(state, here, g)
        take = trade.take_of(state, here, g, lots) if lots else 0          # the whole sale, with each lot moving the price
        take = take[0] if isinstance(take, tuple) else take
        for k, v in (('{uncle-lots}', str(lots)), ('{uncle-good}', trade.name(g).lower()), ('{uncle-home}', core.mk(home)),
                     ('{uncle-here}', core.mk(there)), ('{uncle-profit}', core.mk(int(take) - home * lots))):
            text = text.replace(k, v)
    for kind, gid in re.findall(r'\{(buy|sell):([a-z-]+)\}', text):       # live prices in a scene: {buy:provisions}, {sell:provisions}
        price = trade.buy_price(state, here, gid) if kind == 'buy' else trade.sell_price(state, here, gid)
        text = text.replace('{%s:%s}' % (kind, gid), core.mk(price))
    for key, value in (('{name}', state['Pc']['Name']), ('{ship}', ship['Name']), ('{port}', here['Name']), ('{faction}', core.group(here['Faction'])['Name']),
                       ('{title}', title_of(state)), ('{owed}', core.mk(ship['Balance'])), ('{marks}', core.mk(state['Marks'])), ('{due}', str(state['Due'])),
                       ('{firstday}', state.get('FirstDay', '')), ('{firstpay}', core.mk(shipmod.payment_due(state, 0))), ('{payplan}', shipmod.plan_words(state)), ('{graceline}', shipmod.grace_line(state)), ('{free}', str(max(0, trade.free_holds(state)))), ('{Free-word}', _small(max(0, trade.free_holds(state))).capitalize()), ('{free-less}', _small(max(0, trade.free_holds(state) - 1)).capitalize()), ('{lawword}', law.word(law.law(state))), ('{reopens}', law.reopens(state))) + _rival_keys(state):
        text = text.replace(key, value)
    return text


def scene_start(state, target):
    mod, _, sid = target.partition(':')
    if not sid:
        mod, sid = (state['Scene'] or {}).get('Module'), mod
    if sid == 'end' or mod not in modules() or sid not in modules()[mod]['Scenes']:
        state['Scene'] = None
        state['Screen'] = 'port'
        if state.pop('EndVoyage', None):                    # SF-42 slice 4: "End the voyage here." is the over screen
            state['Screen'] = 'over'
            return
        if state.pop('LandAfter', None):
            travel.land(state)
        elif state.get('GoAfter'):
            travel.depart(state, state.pop('GoAfter'), overpressure=bool(state.pop('GoAfterOver', False)))
        return
    if mod == 'tut' and sid == 'pad' and state.get('UncleLines'):     # the letter, after the will (Shakespeare's BAD 1)
        state.setdefault('Out', []).extend(state.pop('UncleLines'))
    if mod == 'tut' and sid == 'uncle-lots':                # skip it when the uncle's lots are gone, or this port will not buy them
        g = state.get('UncleGood')
        if not g or not state['Ship'].get('Cargo', {}).get(g) or not trade.buys(sector.here(state), g):
            sid = 'farm'
    state['Scene'] = {'Module': mod, 'Id': sid}
    state['Screen'] = 'scene'
    sc = modules()[mod]['Scenes'][sid]
    effects(state, sc.get('On') or {})


def scene(state):
    s = state['Scene']
    return modules()[s['Module']]['Scenes'][s['Id']]


def _lines(state, text):
    """SF-12: a scene's line can be {"Text": ..., "If": {...}} (the same conditions as a choice), so a scene can say
    one thing when your hold is full and another when it is empty. Plain strings are shown as always."""
    return [t['Text'] if isinstance(t, dict) else t for t in text if not isinstance(t, dict) or shows(state, t)]


def shows(state, choice):
    cond = choice.get('If') or {}
    if 'flag' in cond and cond['flag'] not in state['Flags']:
        return False
    if 'noflag' in cond and cond['noflag'] in state['Flags']:
        return False
    if 'room' in cond and trade.free_holds(state) < int(cond['room']):                 # SF-37: a choice that needs hold room
        return False
    if 'noroom' in cond and trade.free_holds(state) >= int(cond['noroom']):
        return False
    if 'anyflag' in cond and not any(x in state['Flags'] for x in cond['anyflag']):
        return False
    if 'noanyflag' in cond and any(x in state['Flags'] for x in cond['noanyflag']):      # SF-15: none of these flags
        return False
    if 'skill' in cond and state['Pc']['Skills'].get(cond['skill']) is None:
        return False
    if 'marks' in cond and state['Marks'] < int(cond['marks']):
        return False
    if 'crew' in cond and not any(cond['crew'] in c['Name'] for c in state['Ship']['Crew']):
        return False
    if 'refused' in cond and cond['refused'] not in state.get('Refused', {}):           # SF-71: the book is shut for this good here
        return False
    if 'norefused' in cond and cond['norefused'] in state.get('Refused', {}):
        return False
    if 'holds' in cond and not state['Ship']['Cargo'].get(cond['holds']):
        return False
    if 'noholds' in cond and state['Ship']['Cargo'].get(cond['noholds']):
        return False
    if 'renamed' in cond and state['Ship']['Name'] == 'Marigold':                         # SF-73: she has a name of her own now
        return False
    if 'career' in cond and state['Pc']['Career'] != cond['career']:
        return False
    if 'rep' in cond and state['Rep'].get(cond['rep'], 0) < int(cond.get('min', 10)):
        return False
    if 'law' in cond and freight.law(state) < int(cond['law']):           # G10 4 (NetRunner): the law standing
        return False
    if 'lawbelow' in cond and freight.law(state) >= int(cond['lawbelow']):
        return False
    if cond.get('gunner') and not freight.has_gunner(state):
        return False
    if cond.get('nomail') and state.get('MailContract'):
        return False
    return True


ENDING_NAME = {'ending-paid-off': 'PAID OFF', 'ending-signed-on': 'SIGNED ON', 'ending-paper-called': 'THE PAPER CALLED', 'ending-sent-long': 'SENT LONG'}


def voyage_page(state):
    """SF-42 slice 4 (RULINGS-SF40 3): the captain's ledger and life on one page, after the epilogue cards."""
    pc, ship, st = state['Pc'], state['Ship'], state['Stats']
    end = next((v for k, v in ENDING_NAME.items() if k in state['Flags']), None)
    paper = 'cleared' if ship['Balance'] <= 0 else '%s, due day %d' % (core.mk(ship['Balance']), state['Due'])
    return ["THE CAPTAIN'S LEDGER AND LIFE. Day %d." % state['Day'], '',
            '%s, captain of the %s. Level %d.%s' % (pc['Name'], ship['Name'], pc['Level'], (' The ending: %s.' % end) if end else ''),
            'Days flown: %d. Spans: %d. Fights won: %d. Commissions done: %d. Trade profit: %s.' % (
                state['Day'], st.get('Spans', 0), st.get('Wins', 0), st.get('Jobs', 0), core.mk(st.get('Trade', 0))),
            'Marks: %s. Paper on the %s: %s.' % (core.mk(state['Marks']), ship['Name'], paper),
            'Unit Rating %s. Trade Rating %s.' % (commissions.rating(state), commissions.trade_rating(state)), '']


def effects(state, do):
    out = state['Out']
    if do.get('endvoyage'):                               # SF-42 slice 4: the log closes; the over screen follows the scene
        state['EndVoyage'] = True
        ship = state['Ship']['Name'] if state.get('Ship') else 'The ship'
        end = next((v for k, v in ENDING_NAME.items() if k in state['Flags']), None)
        state['Over'] = '%s> Log closed, day %d. Thank you for flying her.%s Unit Rating %s.' % (
            ship, state['Day'], (' The ending: %s.' % end) if end else '', commissions.rating(state))
    for line in do.get('say') or []:                      # SF-22: what a reply leads to, said before its effects
        line = str(line).replace('{ship}', state['Ship']['Name'] if state.get('Ship') else 'The ship')
        for key, value in _rival_keys(state):             # G3: the rival's name in what a reply leads to
            line = line.replace(key, value)
        out.append(line)
    for f in ([do['flag']] if isinstance(do.get('flag'), str) else do.get('flag') or []):
        if f == 'heard-mate':                                      # Shakespeare 12-08, Purser Lorne's life line
            life.once(state, 'heard-mate', 'Sat with Purser Lorne at Anchorhold. Learned there is a ship to listen for.')
        if f == 'old-lien-known':                                  # a life so far: what a scene told her (Shakespeare 19:15 s3)
            life.once(state, 'old-claim', 'Found an old claim on the %s that the Trust never wrote down.' % state['Ship']['Name'])
        elif f in ('brandis-copied', 'brandis-waiting', 'heard-shoal'):
            life.once(state, 'charts', "Learned that somebody corrected the %s's charts by hand, for years." % state['Ship']['Name'])
        if f not in state['Flags']:
            state['Flags'].append(f)
    if do.get('mk'):
        state['Marks'] += int(do['mk'])
        out.append('  %s%s' % ('+' if do['mk'] > 0 else '-', core.mk(abs(do['mk']))))
    if do.get('xp'):
        core.gain_xp(state, int(do['xp']))
    if do.get('learn'):
        core.learn(state['Pc'], do['learn'], out)
    if do.get('rep'):                                     # SF-30: one [group, n] or a list of them
        for g, n in ([do['rep']] if isinstance(do['rep'][0], str) else do['rep']):
            state['Rep'][g] = state['Rep'].get(g, 0) + int(n)
            out.append('  %s: standing %+d.' % (core.group(g)['Name'], int(n)))
    if do.get('hull'):                                    # SF-30: damage to the ship in a scene
        state['Ship']['Hp'] = max(1, state['Ship']['Hp'] - int(do['hull']))
        out.append('  Hull -%d (%d/%d).' % (int(do['hull']), state['Ship']['Hp'], state['Ship']['MaxHp']))
    if do.get('signedon'):                                # SF-44 (Gandor RULINGS-SF40 2b): the power that takes the fleets pays half the paper
        f = state['Flags']
        power = 'SA' if ('told-sarai' in f or 'sarai-chain-done' in f) else ('VA' if ('varn-have-the-cruiser' in f or 'chain-varn' in f) else 'CH')
        half = state['Ship']['Balance'] // 2
        state['Ship']['Balance'] -= half
        out.append('  %s pays %s off your paper as a bounty. %s still owing.' % (commissions.cap(core.group(power)['Name']), core.mk(half), core.mk(state['Ship']['Balance'])))
        for g in ('CH', 'VA', 'HA', 'SA'):
            n = 5 if g == power else -2
            state['Rep'][g] = state['Rep'].get(g, 0) + n
            out.append('  %s: standing %+d.' % (core.group(g)['Name'], n))
    if do.get('paper'):                                   # SF-30: someone pays the Trust on your paper
        cut = min(int(do['paper']), state['Ship']['Balance'])
        state['Ship']['Balance'] -= cut
        out.append('  The Trust takes %s off your paper. %s still owing.' % (core.mk(cut), core.mk(state['Ship']['Balance'])))
    if do.get('dumpone') and state['Ship']['Cargo']:          # SF-37: one lot over the side to make room
        gid = max(state['Ship']['Cargo'], key=state['Ship']['Cargo'].get)
        state['Ship']['Cargo'][gid] -= 1
        if not state['Ship']['Cargo'][gid]:
            del state['Ship']['Cargo'][gid]
        out.append('  One lot of %s goes over the side to make room.' % trade.name(gid).lower())
    if do.get('mark'):                                    # SF-30: remember today, e.g. BerthDay
        state[do['mark']] = state['Day']
    if do.get('fuel'):
        state['Ship']['Fuel'] = min(state['Ship']['MaxFuel'], state['Ship']['Fuel'] + int(do['fuel']))
    here = sector.here(state)
    if do.get('dayto') and int(do['dayto']) > state['Day']:       # SF-15: act III keeps its date (day 300) however early she set out
        do = dict(do, days=int(do['dayto']) - state['Day'])
    if do.get('days'):
        state['Day'] += int(do['days'])
        trade.tick(state, int(do['days']))
        out.append('  %d day%s spent.' % (do['days'], '' if do['days'] == 1 else 's'))
    if do.get('contact'):
        state['Pc']['Contacts'] += 1
        out.append('  %s is a contact.' % do['contact'])
    if do.get('haggle'):
        state['Haggle'][do['haggle'][0]] = int(do['haggle'][1])
    if do.get('hagglefor'):
        trade.haggle(state, here, do['hagglefor'])
    if do.get('lose'):
        gid, n = do['lose'][0], int(do['lose'][1])
        n = min(n, state['Ship']['Cargo'].get(gid, 0))
        if n:
            state['Ship']['Cargo'][gid] -= n
            if not state['Ship']['Cargo'][gid]:
                del state['Ship']['Cargo'][gid]
            out.append('  %d lot%s of %s gone.' % (n, '' if n == 1 else 's', trade.name(gid).lower()))
    if do.get('sell'):
        trade.sell(state, here, do['sell'][0], int(do['sell'][1]))
    if do.get('sell-uncle') and state.get('UncleGood'):        # the uncle's lots, all of them, at this port's price
        g = state['UncleGood']
        n = int(state['Ship'].get('Cargo', {}).get(g, 0))
        if do['sell-uncle'] == 'half':                    # Shakespeare 12-08: "Sell half, and see what Saltmere says to the rest."
            n = max(1, n // 2) if n else 0
        if n:
            trade.sell(state, here, g, n)
    if do.get('sell-hold'):                                 # Doc 12-08 hand play: back at Kettle with a full hold of something else
        for g, n in list((state['Ship'].get('Cargo') or {}).items()):
            if n and trade.can_sell(state, here, g):
                trade.sell(state, here, g, int(n))
    if do.get('buy'):
        want = {'free': max(0, trade.free_holds(state)), 'free-1': max(0, trade.free_holds(state) - 1),
                'free-2': max(0, trade.free_holds(state) - 2)}.get(do['buy'][1]) \
            if isinstance(do['buy'][1], str) else int(do['buy'][1])                       # "Fill her." fills what is free
        got = trade.buy(state, here, do['buy'][0], want)
        if got < want:                                    # Dexter's SF-36 hand play: say why it was fewer
            why = 'that is all the hold has room for' if trade.free_holds(state) == 0 else (
                'that is all the dock has' if here['Port'][do['buy'][0]]['Stock'] == 0 else 'that is all the marks will stretch to')
            out.append('  Only %d, not %d: %s.' % (got, want, why))
    for h in do.get('hire') or []:
        wage = core.data()['Upkeep']['Wages'][h['Role']]
        crew = core.data()['Crew']
        state['Ship']['Crew'].append({'Name': h['Name'], 'Role': h['Role'], 'Skill': crew['Roles'][h['Role']], 'Level': h.get('Level', 2), 'Pay': wage})
        out.append('  %s signs on: %s, %s a cycle.' % (h['Name'], h['Role'].lower(), core.mk(wage)))
    if do.get('mail'):
        target = [x for x in state['Sector']['Systems'] if x['Name'] == do['mail'][0]][0]
        state['Mail'] = {'To': target['Id'], 'Pay': int(do['mail'][1])}
        out.append('  Charter mail aboard for %s: %s on delivery.' % (target['Name'], core.mk(do['mail'][1])))
    if do.get('freight'):                                 # G10 3: the shipper's board
        state['Sub'] = 'freight'
    if do.get('mailsign'):                                # G10 4: the Charter mail contract
        freight.sign(state)
    if do.get('fencesell'):                               # G10 4: the fence, the watch, caught (NetRunner; Shakespeare's G4, G6)
        law.fence_sell(state)
    if do.get('watch'):
        law.watch(state)
        out.append('  "Second bell," she says. "It is always second bell." You can try the warehouse here this cycle.')
    if do.get('caught'):
        law.caught(state)
    if do.get('racing'):                                  # Gandor 13:45 5, Shakespeare's G3 (NetRunner)
        rivals.racing(state)
    if do.get('drink'):
        rivals.drink(state)
    if do.get('passenger'):
        state['Booked'] = int(do['passenger'])
        state.pop('BookedAboard', None)                   # booked here: they wait on the dock
        if do.get('for'):                                 # SF-39 (owner 15:20): the log remembers where they are going
            state['BookedFor'] = next((x['Id'] for x in state['Sector']['Systems'] if x['Name'] == do['for']), None)
        n = int(do['passenger'])                          # Doc 12-08 hand play: the booking said nothing
        out.append('  %s aboard%s.' % ('One cabin passenger' if n == 1 else '%d cabin passengers' % n,
                                       ', booked for %s' % do['for'] if do.get('for') else ''))      # Shakespeare SF-66 line 3
    if do.get('ice'):
        state['BookedIce'] = int(do['ice'])
        out.append('  %s in the cold boxes%s.' % ('One sleeper' if int(do['ice']) == 1 else '%d sleepers' % int(do['ice']),   # Shakespeare SF-66 line 4
                                                 ', booked for %s' % do['for'] if do.get('for') else ''))
    if do.get('fight'):
        ft = do['fight']
        shipfight.start(state, [shipfight.make_foe(ft['Foe'], ft.get('Faction', 'LL'), ft.get('Name'))], why='tutorial', band=ft.get('Band', 'long'),
                        can_hail=False, then={'Guard': True, 'Scene': ft['Then'], 'Flag': ft.get('Flag')}, text=[fmt(state, t) for t in ft.get('Text', [])])
        state['Back'] = 'arrive'
    if do.get('go'):
        state['GoAfter'] = [x for x in state['Sector']['Systems'] if x['Name'] == do['go']][0]['Id']


def _rival_keys(state):
    """{rivalcaptain}, {rivalship}, {ago}, {rivalhail}: the rival you met (scene G3)."""
    r = rivals.by_id(state, state.get('Met')) if state.get('Rivals') else None
    if r is None:
        return ()
    d = rivals.info(r)
    h = rivals.hail(r)
    return (('{rivalcaptain}', d['Captain']), ('{rivalship}', d['Ship']), ('{ago}', state.get('MetAgo', 'lately')),
            ('{rivalhail}', '%s> "%s"' % (d['Captain'], h) if h else ''))


def _scene_act(state, cmd):
    sc = scene(state)
    live = [c for c in sc.get('Choices', []) if shows(state, c)]
    try:
        ch = live[int(cmd.split(':')[1])]
    except (IndexError, ValueError):
        return
    effects(state, ch.get('Do') or {})
    if state['Screen'] == 'fight':
        return
    if ch.get('Check'):
        ck = ch['Check']
        extra = talents.diplomacy_parts(state) if ck['Skill'] in ('Persuade', 'Leadership') else None
        ok = core.check(state, ck['Skill'], int(ck['Dc']), ck.get('What', ''), extra=extra)
        scene_start(state, ck['Pass'] if ok else ck['Fail'])
    else:
        scene_start(state, ch.get('Goto', 'end'))


# ---------------------------------------------------------------- the port

PORT_LINES = {
    'mine': 'Grey dust on everything. The ore sheds run day and night and the canteen sells one kind of soup.',
    'farm': 'Green as far as you can see, and the smell of real soil, which half your passengers have never met.',
    'foundry': 'The sky glows orange over the mills. Everything here is hot, loud, and for sale by the lot.',
    'depot': 'Stacks of containers higher than your ship. Somebody, somewhere, knows what is in them.',
    'market': 'Every accent in the Tail, all shouting prices. Keep a hand on your wallet.',
    'yard': 'Hulls on the slips, sparks falling like slow rain, and the best coffee for six reaches.',
    'haven': 'No flag, no customs shed, and nobody asks your name. Somebody is already looking at your ship.',
    'hub': 'A big port: clean pads, long queues, and a form for everything.',
}

LOW_LAW_LINES = {   # SF-80 Shakespeare: law 0-1 ports (Causeway) are not the forms-and-queues kind
    'hub': 'A big port that runs on handshakes: crowded pads, no queues, and the forms are in the bin by the door.',
}


def _head(state):
    here = sector.here(state)
    kind = ('%s port' % here['Pattern'].capitalize()) if here['Pattern'] else 'No port'
    head = ['%s. %s, %s. Law %d, danger %d. Day %d.' % (here['Name'].upper(), kind, core.group(here['Faction'])['Name'], here['Law'], here['Danger'], state['Day'])]
    if state.get('Owed'):                                     # Gandor 09:57: on the port screen until it is paid
        cycle, pay = shipmod.owed(state)
        bits = (['the Trust expects %s' % core.mk(pay)] if pay else []) + (['the crew\'s cycle is %s' % core.mk(cycle)] if cycle else [])
        if bits:
            head.append('Before you lift: %s. You have %s.' % ('; '.join(bits), core.mk(state['Marks'])))
    return head


def _port_body(state):
    here = sector.here(state)
    sub = state.get('Sub', '')
    ship = state['Ship']
    head = _head(state)
    ledger.note_port(state, here)                                   # SF-53: the dock's price board is seen on every call, for the ticker
    if sub == 'outfit':
        return head + [''] + gear.board(state, here)
    if sub == 'den':
        return head + [''] + dens.board(state, here)              # s23 (NetRunner)
    if sub == 'exchange':
        return head + [''] + exchange.board(state)                # s22 (NetRunner)
    if sub == 'cards':
        h = state.get('Buoys')
        if h and not h['Over']:
            return head + [''] + buoys.board(h)
        return head + ['', 'BUOYS. Twenty-one cards, three cargo suits, 1 to 7. Two turned up and added, plus 7, make the buoy.',
                       'Three cards each; you may swap one for the top of the deck, twice. Closest to the buoy wins; exactly on it wins',
                       'double; equal is a push. Your crew plays for nothing, once a span, if there is a deck of cards aboard;',
                       'a passenger at the berth plays for 50 to 500 mk, one game a port call.']
    if sub.startswith('qty:'):                                      # SF-52
        _, kind, g = sub.split(':')
        n = trade.can_buy(state, here, g) if kind == 'buy' else trade.can_sell(state, here, g)
        if not n:
            return head + ['', 'No %s to %s here now.' % (g, kind)]
        why = ('the dock has %d, your hold has room for %d, and your marks cover the rest' % (here['Port'][g]['Stock'], trade.free_holds(state))) if kind == 'buy' \
            else 'you carry %d and the dock will take %d' % (ship['Cargo'].get(g, 0), here['Port'][g]['Room'])
        return head + ['', 'HOW MANY LOTS OF %s TO %s? You have %s.' % (g.upper(), kind.upper(), core.mk(state['Marks'])),
                       'Each lot moves the price a little, so the total is not the first price times the count. Up to %d: %s.' % (n, why)] + (
                       (['', 'MARKET ANALYZER: who has paid for %s, against %s a lot here (prices you have seen; old ones move):' % (g, core.mk(trade.buy_price(state, here, g)))]
                        + (ledger.analyze(state, here, g, trade.buy_price(state, here, g)) or ['  No port you have seen pays for %s yet. Port talk, the paper and the chart can tell you where.' % g]))
                       if kind == 'buy' and trade.sells(here, g) else [])
    if sub == 'market':                                             # SF-53 (owner 19:17): the market analyzer
        out = head + ['', 'MARKET ANALYZER. For each good on this dock: where you have seen it paid for, and the margin a lot. Prices you have seen; old ones move.']
        for g in trade.GOODS:
            if trade.sells(here, g):
                at = trade.buy_price(state, here, g)
                out += ['', '%s - %s a lot here:' % (trade.name(g).upper(), core.mk(at))] + (ledger.analyze(state, here, g, at, top=3) or ['  no port you have seen pays for it yet'])
        held = [g for g, n in ship['Cargo'].items() if n and not trade.buys(here, g)]
        for g in held:
            out += ['', 'IN YOUR HOLD, %s (this dock does not buy it):' % trade.name(g).upper()] + (ledger.analyze(state, here, g, state.get('Paid', {}).get(g) or None, top=3) or ['  no port you have seen pays for it yet'])
        for gid in sorted({l['Id'] for l in specialty.lots(state)}):    # SF-54: the specialty lots you carry, and who buys them
            sg = specialty.good(gid)
            best = sorted(((specialty.price_sell(x, {'Id': gid}, state) or 0, x['Name'], sector.distance(state, here['Id'], x['Id']))
                           for x in state['Sector']['Systems'] if x.get('Pattern') and specialty.sell_pct(x, gid) is not None), reverse=True)[:3]
            out += ['', 'IN YOUR HOLD, %s (specialty, %d aboard):' % (sg['Name'].upper(), sum(1 for l in specialty.lots(state) if l['Id'] == gid))] + (
                ['  %-14s pays %8s  %d reach%s away' % (n, core.mk(p_), d, '' if d == 1 else 'es') for p_, n, d in best] or ['  no buyer in the Tail'])
        return out
    if sub == 'trade':
        ledger.note_port(state, here)                     # SF-31: what you saw, for the ledger
        lines_ = head + ['', 'THE EXCHANGE. A lot is ten tons. At a port this size every lot you buy pushes the price up %d percent, and every lot you sell pushes it down.' % (
                           {'small': 4, 'medium': 3, 'large': 2}.get(here['Size'] or 'small', 4)),
                       'You have %d of %d lots free and %s.' % (trade.free_holds(state), ship['Holds'], core.mk(state['Marks'])),
                       'A haggle that fails badly shuts this port to that good, buying and selling, for 3 days.', '']
        why = trade.why_not(state, here)                  # SF-40 (owner 15:46): say why a button is not there, first
        spec = specialty.board(state, here) + trade.specialty_not_here(state, here)      # Gandor s18.0: every good on one board
        return lines_ + (why + [''] if why else []) + trade.board(state, here) + ([''] + spec if spec else [])
    if sub == 'hall':
        lines = head + ['', 'THE COMMISSION BOARD. Unit Rating %s.' % commissions.rating(state), '']
        if state.get('Job'):
            lines += ['You have a commission open:'] + commissions.describe(state, state['Job']) + ['']
        for o in commissions.offers(state, here):
            lines += commissions.describe(state, o) + ['']
        return lines + rivals.board(state)
    if sub.startswith('job:'):
        t = commissions.offers(state, here)[int(sub[4:])]
        return head + [''] + commissions.describe(state, t) + [''] + negotiate.lines(state, t) + [
            '', 'The agent slides the terms across. "That\'s the offer. You can sign it, or you can tell me what\'s wrong with it."']
    if sub == 'yard':
        return head + ['', 'THE YARD.' if here['Yard'] else 'THE SERVICE DOCK. (Hulls and fighters are sold at a yard or a hub.)', ''] + shipmod.sheet(state)
    if sub == 'hulls':
        paper = core.data()['Paper']
        lines = head + ['', 'USED HULLS ON THE SLIP. Half the new price. Half of that down, less what you already own of this ship. The rest on new paper, fifty payments.', '']
        for h in shipmod.hulls():
            if h['Id'] == ship['Hull']:
                continue
            used = shipmod.price_used(h['Id'])
            down, bal = _down(state, h['Id'])
            lines.append('  %s, %s: %d tons, %d lots, %d cabins, a %d-span drive, %d turret%s, %d fighters, hull %d, shield soaks %d.' % (
                h['Name'], h['Role'].split(' (')[0], h['Tons'], h['CargoLots'], h['Cabins'], h['SpanStock'], h['Hardpoints'], '' if h['Hardpoints'] == 1 else 's',
                h['Fighters'], h['HullPoints'], shipmod.soak_of(h['ShieldMax'])))
            lines.append('      %s used. %s down%s, then %s every 28 days.%s' % (core.mk(used), core.mk(down), ' after your share in this ship' if down < used // 2 else '',
                                                                              core.mk(bal // paper['Payments']), '' if state['Marks'] >= down else ' Out of reach today.'))
        return lines
    if sub == 'crew':
        lines = head + ['', 'THE HIRING HALL.', ''] + shipmod.sheet(state)[5:] + ['', 'Looking for a berth:']
        for r in shipmod.recruits(state, here):
            mine = [c for c in ship['Crew'] if c['Role'] == r['Role']]
            vs = (' (yours: %s %d)' % (mine[0]['Name'], mine[0].get('Level', 1))) if mine else ' (you have no %s)' % r['Role'].lower()
            lines.append('    %-18s %-10s %s %d   %s a cycle%s' % (r['Name'], r['Role'], r['Skill'], r['Level'], core.mk(r['Pay']), vs))
        if len(ship['Crew']) >= ship['Cabins'] - 1:
            lines.append('Every cabin is taken: hire someone in place of a hand in the same role, or pay someone off first.')
        elif len(ship['Crew']) >= ship['Cabins'] - 1 - cabins_booked(state):
            lines.append('WHY NOT: your last free cabin is booked for a passenger to %s. Set them down first, or hire someone in place of a hand in the same role.' % sector.get(state, state.get('BookedFor') or here['Id'])['Name'])
        return lines
    if sub == 'journal':                                  # GB1: the adventure journal (NetRunner)
        return head + [''] + journal.lines(state)
    if sub == 'papers':                                   # owner 18:03: the papers of the Tail (NetRunner)
        return head + [''] + news.paper_lines(state)
    if sub == 'news':
        lines = head + ['', 'PORT TALK.', '']
        lines += ['  Day %d: %s' % (d, t) for d, t in reversed(state['News'])] or ['  Nothing worth repeating.']
        for r in rivals.here(state):
            d = rivals.info(r)
            lines += ['', 'The %s is on the next pad. %s' % (d['Ship'], d['Line'])]
        return lines
    if sub == 'chart':
        lines = head + ['']
        if ship['Fuel'] < 1:                             # SF-43 (owner 16:20 at Kettle, tanks dry, five Go Long buttons)
            fcost = shipmod.span_fuel_cost(ship, state)
            lines += ['WHY NOT GO: the tanks are dry. A span of fuel is %s at the dock; you have %s.' % (
                core.mk(fcost), core.mk(state['Marks'])) + (' Sell cargo first if you are short.' if state['Marks'] < fcost else ''), '']
        adv = captlog.advice(state)
        if adv:
            lines += ['WHERE TO GO (from your hold, your cabins and your log):'] + ['  ' + a for a, _ in adv] + ['']
        lines += ['THE CHART. One span reaches these systems:', '']
        for i, n in sorted(sector.reach(state, ship['Span']).items(), key=lambda kv: (kv[1], sector.get(state, kv[0])['Name'].lower().replace('the ', ''))):
            s = sector.get(state, i)
            if s['Pattern']:
                sells = ', '.join(g for g in trade.GOODS if trade.sells(s, g)) or 'nothing'
                pays = ', '.join(g for g in trade.GOODS if trade.buys(s, g)) or 'nothing'
                what = '%s port. Sells %s; buys %s.' % (s['Pattern'].capitalize(), sells, pays)
            else:
                what = 'No port.'
            lines.append('  %s (%s): %s Law %d, danger %d.%s' % (s['Name'], core.group(s['Faction'])['Short'], what, s['Law'], s['Danger'],
                                                             '' if i in state['Seen'] else ' Not yet charted by you.'))
        return lines
    if sub == 'autopick':                                 # SF-43
        return head + ['', 'THE AUTOPILOT. She flies a course of up to %d spans by herself, landing at each stop; an arrival '
                       'event or a fight still comes to you, and a story scene holds the course until you resume it. '
                       'Each span burns a span of fuel: you have %d.' % (captlog.reach_spans(state), ship['Fuel']),
                       '(Research takes her further: Autopilot II, four spans; Autopilot III, six.)']
    if sub == 'jobs':                                     # SF-37: the endless board (Gandor GM-DESIGN s9)
        return head + [''] + jobs.lines(state, here)
    if sub == 'log':                                      # SF-39: the captain's log (owner 15:20-15:22)
        return head + [''] + captlog.lines(state)
    if sub == 'logitem':
        return head + [''] + captlog.item_lines(state)
    if sub == 'tech':                                     # SF-36: the tech tree (Gandor GM-DESIGN s3)
        return head + [''] + tech.lines(state, here)
    if sub in ('claim', 'outpost', 'claimname', 'firstland', 'tribute'):     # SF-32: outposts
        return head + [''] + outposts.lines(state, sub) if sub == 'claim' or outposts.mine(state) else head
    if sub == 'freight':                                  # G10 3/4 (NetRunner)
        return head + [''] + freight.lines(state)
    if sub == 'ledger':                                   # SF-31: the Captain's Ledger (TradeWars' notebook, built in)
        return ledger.lines(state)
    if sub == 'life':                                     # a life so far (owner 12-07 17:56; NetRunner: the engine side)
        return life.text(state)
    if sub == 'levels':
        return head + [''] + talents.table_lines(state)
    if sub == 'sheet':
        pc = state['Pc']
        k = core.by_id('Careers', pc['Career'])
        lines = ['CAPTAIN %s. Age %d. Level %d (%d of %d XP).' % (pc['Name'].upper(), pc['Age'] + state['Day'] // 365, pc['Level'], pc['Xp'], core.need_xp(pc['Level'])),
                 '  %s, %d term%s, paid off as %s.' % (k['Name'], len(pc['Terms']), '' if len(pc['Terms']) == 1 else 's', k['Ranks'][pc['Rank']]),
                 '  ' + career.ability_line(pc), '  Skills: ' + career.skills_line(pc)] + talents.sheet_lines(state) + [law.sheet_line(state)] + [x for x in [selwood.sheet_line(state)] if x] + ['  Unit Rating %s.   Trade Rating %s (%d points).' % (commissions.rating(state), commissions.trade_rating(state), commissions.trade_points(state)), systems.lines(ship),
                 '  Contacts %d   Enemies %d%s%s' % (pc['Contacts'], pc['Enemies'], ('   Scars: ' + '; '.join(pc['Scars'])) if pc['Scars'] else '',
                                                   ('   Kit: ' + '; '.join(pc['Gear'])) if pc['Gear'] else ''),
                 '  Carries: ' + ('; '.join('%s (%s)' % (g['Id'], gear.what(g)) for g in gear.items(pc)) or 'nothing worth listing') + '.',
                 '', 'STANDING:']
        lines += ['  %-26s %+d' % (g['Name'], state['Rep'].get(g['Id'], 0)) for g in core.data()['Groups']]
        return lines + [''] + shipmod.sheet(state)
    if sub == 'train':
        return talents.train_body(state)
    lines = head + ['', here.get('Line') or '', here.get('Note') or '', (here['Law'] <= 1 and LOW_LAW_LINES.get(here['Pattern'])) or PORT_LINES.get(here['Pattern'], 'Nothing here but a star, some rock, and whatever else came looking for quiet.'), '']
    lines.append('%s: hull %d/%d, fuel for %d span%s, %d of %d lots full. You have %s.' % (
        ship['Name'], ship['Hp'], ship['MaxHp'], ship['Fuel'], '' if ship['Fuel'] == 1 else 's', trade.used_holds(state), ship['Holds'], core.mk(state['Marks'])))
    if ship['Balance'] > 0:
        lines.append('The paper: %s due on day %d. %s still owing.' % (shipmod.pay_words(state), state['Due'], core.mk(ship['Balance'])))
    if state.get('BookedAboard') and state.get('Booked') and state.get('BookedFor') and state['BookedFor'] != here['Id']:   # Gandor G11 s13 2
        lines.append('%s booked for %s. No fare here.' % (_booked_who(state), sector.get(state, state['BookedFor'])['Name']))
    elif state.get('Booked') or state.get('BookedIce'):         # SF-39 (owner 15:20): no more forgetting where they go
        lines.append('Booked: %s%s. They board when you lift.' % (', '.join(x for x in (
            '%d cabin passenger%s' % (state['Booked'], '' if state['Booked'] == 1 else 's') if state.get('Booked') else '',
            '%d on ice' % state['BookedIce'] if state.get('BookedIce') else '') if x),
            (' for ' + sector.get(state, state['BookedFor'])['Name']) if state.get('BookedFor') else ''))
    n_open = len(captlog.entries(state))
    if n_open:
        lines.append("The captain's log has %d thing%s open." % (n_open, '' if n_open == 1 else 's'))
    if state.get('Job'):
        lines.append('Commission open: %s at %s, due day %d.' % (commissions.KINDS[state['Job']['Kind']].lower(), sector.get(state, state['Job']['Target'])['Name'],
                                                               state['Job']['By']))
    if state['Stats'].get('Spans', 0) == 0 and not state.get('Job'):
        lines.append('First run: take a nearby freight job, buy 2 spans of fuel, and open the Chart to plot your span.')
    return lines


def _down(state, hid):
    """(marks down now, new balance) to trade the present ship for a used hull."""
    ship = state['Ship']
    used = shipmod.price_used(hid)
    equity = shipmod.price_used(ship['Hull']) - ship['Balance'] - selwood.stake_owed(state)     # 18:00 4: his stake comes out of her
    down = int(used * core.data()['Paper']['Down'])
    raw_cash = max(0, down - max(0, equity))
    col = min(raw_cash, talents.collateral_bonus(state))
    return raw_cash - col, used - down + max(0, -equity) + col


def _buoy_offers(state, here):
    """Who will deal a hand: each of the crew (no stakes, once a span, with a deck of cards aboard) and one passenger at
    the berth (50 to 500 mk, one game a port call)."""
    o = []
    spans = state['Stats'].get('Spans', 0)
    if gear.CARDS in state['Pc'].get('Items', []):
        for i, c in enumerate(state['Ship']['Crew']):
            if state.get('BuoyCrew', {}).get(c['Name']) != spans:
                o.append(('Deal a hand with %s. (no stakes; time together)' % c['Name'], 'bdeal:crew:%d' % i))
    elif state['Ship']['Crew']:
        o.append(('(Buoys with the crew needs a deck of cards aboard: 20 mk at an outfitter.)', 'sub:cards'))
    if here['Pattern'] and state.get('BuoyCall') != [here['Id'], state['Day']]:
        for stake in (50, 200, 500):
            if state['Marks'] >= 2 * stake:
                o.append(('Play the passenger at the berth for %d mk.' % stake, 'bdeal:pass:%d' % stake))
    return o


def _buoy_act(state, verb, parts):
    here, out = sector.here(state), []
    if verb == 'bdeal':
        who, arg = parts[1], int(parts[2])
        if who == 'crew':
            c = state['Ship']['Crew'][arg]
            state.setdefault('BuoyCrew', {})[c['Name']] = state['Stats'].get('Spans', 0)
            state['Buoys'] = buoys.new_hand(0, c['Name'])
            st = state['Stats'].setdefault('CrewGames', {})
            st[c['Name']] = st.get(c['Name'], 0) + 1                  # time together (G9), for the camp talk to come
        else:
            state['BuoyCall'] = [here['Id'], state['Day']]
            state['Buoys'] = buoys.new_hand(arg, 'the passenger')
        out.append('The cards are cut. %s' % buoys.board(state['Buoys'])[0])
    elif verb == 'bswap' and state.get('Buoys'):
        out.append(buoys.swap(state['Buoys'], int(parts[1])))
    elif verb == 'bshow' and state.get('Buoys'):
        h = state['Buoys']
        lines, res = buoys.show(h)
        out += lines
        m = buoys.won(h)
        state['Marks'] += m
        word = {'double': 'On the buoy: you win double', 'win': 'You win', 'push': 'A push', 'lose': 'You lose', 'lose-double': 'They are on the buoy: you lose double'}[res]
        out.append('%s%s.' % (word, (', %s mk' % '{:,}'.format(abs(m))) if m else ''))
        if not h['Stake']:
            out.append('%s gathers the cards. "Again next span, Captain."' % h['With'])
        state['Buoys'] = None
    return [l for l in out if l]


def _booked_who(state):
    """'Your passenger is' / 'Your 2 passengers are' (no name is kept for a booked cabin; Shakespeare: 'Your passenger')."""
    n = int(state.get('Booked') or 0)
    return 'Your passenger is' if n == 1 else 'Your %d passengers are' % n


def _ashore_ok(state, here):
    return bool(here['Pattern'] and state.get('BookedAboard') and state.get('Booked') and state.get('BookedFor') and state['BookedFor'] != here['Id'])


def _port_options(state):
    here = sector.here(state)
    sub = state.get('Sub', '')
    ship, pc = state['Ship'], state['Pc']
    back = [('Back to the ship.', 'sub:')]
    if sub == 'outfit':
        return gear.options(state, here) + back
    if sub == 'life':
        return back
    if sub == 'log':
        return captlog.options(state)
    if sub == 'logitem':
        return captlog.item_options(state)
    if sub == 'jobs':
        return jobs.options(state, here)
    if sub == 'tech':
        return tech.options(state, here)
    if sub == 'claim':
        return outposts.claim_options(state)
    if sub == 'claimname':
        return outposts.name_options(state)
    if sub == 'firstland':
        return outposts.firstland_options(state)
    if sub == 'tribute':
        return outposts.tribute_options(state)
    if sub == 'outpost':
        o_ = outposts.mine(state)
        if o_ and sector.get(state, o_['At'])['Faction'] == 'LL' and not o_.get('TributeAsked') and o_.get('Landed'):
            state['Sub'] = 'tribute'                                    # Shakespeare O5: the Lowlane's visit, once
            return outposts.tribute_options(state)
        return outposts.options(state) if o_ else back
    if sub == 'den':
        return dens.options(state, here)                           # s23 (NetRunner)
    if sub == 'exchange':
        return exchange.options(state, here)                       # s22 (NetRunner)
    if sub == 'cards':
        h = state.get('Buoys')
        if h and not h['Over']:
            return buoys.options(h)
        return _buoy_offers(state, here) + back
    if sub == 'market':
        return [('Back to the exchange.', 'sub:trade')]
    if sub.startswith('qty:'):                                      # SF-52: how many lots
        _, kind, g = sub.split(':')
        n = trade.can_buy(state, here, g) if kind == 'buy' else trade.can_sell(state, here, g)
        paid = state.get('Paid', {}).get(g, 0)
        o = []
        for k in range(n, 0, -1):
            if kind == 'buy':
                o.append(('Buy %d lot%s of %s. (%s; leaves %s)' % (k, '' if k == 1 else 's', g, core.mk(trade.cost_of(state, here, g, k)),
                          core.mk(state['Marks'] - trade.cost_of(state, here, g, k))), 'buy:%s:%d' % (g, k)))
            else:
                take = trade.take_of(state, here, g, k)
                pl = ('; %s profit' % core.mk(take - paid * k)) if paid and take >= paid * k else (('; a LOSS of %s' % core.mk(paid * k - take)) if paid else '')
                o.append(('Sell %d lot%s of %s. (%s%s)' % (k, '' if k == 1 else 's', g, core.mk(take), pl), 'sell:%s:%d' % (g, k)))
        return o + [('Back to the exchange.', 'sub:trade')]
    if sub == 'trade':
        o = []
        for g in trade.GOODS:
            n = trade.can_sell(state, here, g)
            if n:
                take, cost = trade.take_of(state, here, g, n), state.get('Paid', {}).get(g, 0) * n
                pl = ('; %s profit' % core.mk(take - cost)) if cost and take >= cost else (('; a LOSS of %s' % core.mk(cost - take)) if cost else '')
                if n == 1:
                    o.append(('Sell 1 lot of %s. (%s%s)' % (g, core.mk(take), pl), 'sell:%s:1' % g))   # SF-48 (owner 18:02)
                else:                                                # SF-52 (owner 19:06): you choose how many
                    o.append(('Sell %s: choose how many, up to %d. (all: %s%s)' % (g, n, core.mk(take), pl), 'sub:qty:sell:%s' % g))
                pass
            n = trade.can_buy(state, here, g)
            if n:
                if n == 1:
                    o.append(('Buy 1 lot of %s. (%s)' % (g, core.mk(trade.cost_of(state, here, g, 1))), 'buy:%s:1' % g))
                else:                                                # SF-52 (owner 19:06): "I wanted 6, not 8" - you choose how many
                    o.append(('Buy %s: choose how many, up to %d. (from %s a lot)' % (g, n, core.mk(trade.buy_price(state, here, g))), 'sub:qty:buy:%s' % g))
            if g not in state['Haggle'] and g not in state['Refused'] and not shocks.shut(here) and (trade.sells(here, g) or (trade.buys(here, g) and ship['Cargo'].get(g))):
                o.append(('Haggle: %s. (Broker %d%%; a bad miss shuts it 3 days)' % (
                    g, trade.haggle_odds(state, here)), 'haggle:' + g))
        o.append(('Market analyzer: where you have seen each good paid for.', 'sub:market'))   # SF-53 (owner 19:17)
        if any(n and not trade.can_sell(state, here, g) for g, n in ship['Cargo'].items()):
            o.append(('Open the chart: who buys what you carry.', 'sub:chart'))   # SF-40 (owner 15:46)
        return o + ([] if shocks.shut(here) else specialty.options(state, here)) + back     # Gandor 18:15 2: a strike shuts the exchange
    if sub == 'hall':
        o = []
        if not state.get('Job'):
            o = [('Look at the %s commission at %s.' % (commissions.KINDS[t['Kind']].lower(), sector.get(state, t['Target'])['Name']), 'sub:job:%d' % i)
                 for i, t in enumerate(commissions.offers(state, here))]
        return o + back
    if sub.startswith('job:'):
        t = commissions.offers(state, here)[int(sub[4:])]
        return negotiate.options(state, t, int(sub[4:])) + [('Walk away. ("Someone will.")', 'sub:hall')]     # Gandor 18:00 2
    if sub == 'yard':
        o = []
        need = ship['MaxFuel'] - ship['Fuel']
        fcost = shipmod.span_fuel_cost(ship, state)
        if need and here['Pattern']:
            can = min(need, max(0, state['Marks']) // max(1, fcost))
            if can >= need:
                o.append(('Fill the tanks. (%d span%s of fuel, %s)' % (need, '' if need == 1 else 's', core.mk(need * fcost)), 'fuel'))
            elif can:                                  # SF-8: say it buys what you can pay for (Doc's hand play)
                o.append(('Fuel what you can afford. (%d of %d span%s, %s)' % (can, need, '' if need == 1 else 's', core.mk(can * fcost)), 'fuel'))
        if ship['Fuel'] < 1 and here['Pattern'] and state['Marks'] < fcost:
            o.append(('Ask the Trust\'s clerk to advance one span of fuel. (%s, twice the price, added to the paper)' % core.mk(2 * fcost),
                      'advance'))
        if need and here['Gas']:
            o.append(('Skim the gas giant. (free, Pilot %d%%; a miss costs a day)' % core.odds_for(state, 'Pilot', 10, trade.best(state, 'Pilot')), 'skim'))
        if talents.jury_rig_ready(state):
            o.append(('Jury-Rig: patch 1 hull point or clear a damaged drive, free. (once a span)', 'juryrig'))
        if here['Pattern'] and talents.name_hull_ready(state):
            o.append(('Invoke Name on the Hull: refund berthing and buy fuel at half-price cost. (once a cycle)', 'namehull'))
        dmg = ship['MaxHp'] - ship['Hp']
        if dmg and here['Pattern']:
            o.append(('Repair the hull. (%d point%s, %s)' % (dmg, '' if dmg == 1 else 's', core.mk(dmg * shipmod.repair_price(here, state))), 'repair'))
        o += loads.yard_options(state, here)                        # s21.2: turret loads (Gandor 16:54 item 3)
        bad = systems.broken(ship)                        # Gandor 18:00 1a: a mending system is the crew's, not the yard's
        if bad and here['Yard']:                          # s13.3: AT A YARD everything back to OK, a day a system (hand play 15:45: not every dock)
            o.append(('Repair the ship\'s systems: %s. (%d day%s, %s)' % (', '.join(systems.TITLE[n].lower() for n in bad), len(bad), '' if len(bad) == 1 else 's',
                                                                       core.mk(systems.yard_bill(ship))), 'sysrepair'))
        if systems.drive_down(ship) and not here['Yard'] and systems.nearest_yard(state):
            o.append(('Call a tug to %s. (five days, %s; the drive is down)' % (systems.nearest_yard(state)['Name'], core.mk(shipmod.price_used(ship['Hull']) * 5 // 100)), 'tow'))
        if not ship.get('Bench') and trade.free_holds(state) >= 1:
            o.append(('Give a lot of the hold to a workbench. (one lot of hold, for good)', 'bench'))
        if ship.get('Bench') and ship['Cargo'].get('machinery'):
            o.append(('At the workbench: six spares from a lot of machinery. (Mechanic %d%%, half a day)' % core.odds_for(state, 'Mechanic', systems.EASY, trade.best(state, 'Mechanic')), 'spares'))
        if systems.can_make_parts(state):
            o.append(('At the workbench: a lot of ship parts from salvage and machinery. (Mechanic %d%%, a day)' % core.odds_for(state, 'Mechanic', systems.STANDARD, trade.best(state, 'Mechanic')), 'parts'))
        if here['Pattern']:
            o.append(('Go to the hiring hall: hire, swap or pay off crew.', 'sub:crew'))   # SF-46 (owner 17:44, at the dock)
        if here['Yard']:
            if ship['Fighters'] < ship['Bays']:
                o.append(('Buy a Wasp for the wing. (%s)' % core.mk(core.data()['Fighters']['Wasp']), 'fighter'))
            o.append(('Look at the used hulls on the slip.', 'sub:hulls'))
        return o + back
    if sub == 'hulls':
        return [('Trade her in for the %s. (%s down%s)' % (h['Name'], core.mk(_down(state, h['Id'])[0]), '; not today: ' + hull_wont_fit(state, h) if hull_wont_fit(state, h) else ''), 'hull:' + h['Id'])
                for h in shipmod.hulls() if h['Id'] != ship['Hull'] and state['Marks'] >= _down(state, h['Id'])[0]] + [('Back to the yard.', 'sub:yard')]
    if sub == 'crew':
        o = []
        rec = shipmod.recruits(state, here)
        if len(ship['Crew']) < ship['Cabins'] - 1 - cabins_booked(state):
            o = [('Hire %s, %s %s %d. (%s a cycle)' % (r['Name'], r['Role'].lower(), r['Skill'], r['Level'], core.mk(r['Pay'])), 'hire:%d' % i)
                 for i, r in enumerate(rec)]
        else:                                             # SF-46 (owner 17:44 "hire and fire crew if I see better crew"): a swap
            for i, r in enumerate(rec):
                for j, c in enumerate(ship['Crew']):
                    if c['Role'] == r['Role']:
                        better = r['Level'] - c.get('Level', 1)
                        o.append(('Hire %s in place of %s: %s %d for %d%s. (%s a cycle, was %s)' % (
                            r['Name'], c['Name'], r['Skill'], r['Level'], c.get('Level', 1),
                            ', better' if better > 0 else (', worse' if better < 0 else ', the same'),
                            core.mk(r['Pay']), core.mk(c.get('Pay', 0))), 'swap:%d:%d' % (i, j)))
        o += [('Pay off %s.' % c['Name'], 'fire:%d' % i) for i, c in enumerate(ship['Crew'])]
        return o + back
    if sub == 'chart':
        if ship['Fuel'] < 1:                              # SF-43: no Go Long on dry tanks; the way to fuel instead
            o = [('Go to the %s for fuel.' % ('yard' if here['Yard'] else 'service dock'), 'sub:yard')] if here['Pattern'] else []
            if here['Pattern'] and any(trade.can_sell(state, here, g) for g in trade.GOODS):
                o.insert(0, ('Go to the exchange and sell first.', 'sub:trade'))
            return o + back
        # SF-43: each choice says why you might go
        def why(i):
            t = []
            def prem(sysm, g):
                pat = sysm.get('Pattern')
                return (sector.pattern(pat)['Buys'].get(g) or 0) if pat else 0
            for g, n in (ship.get('Cargo') or {}).items():
                if n and trade.buys(sector.get(state, i), g) and not trade.can_sell(state, here, g):
                    t.append('buys your %s' % trade.name(g).lower())
                elif n and trade.buys(sector.get(state, i), g) and prem(sector.get(state, i), g) > prem(here, g):
                    t.append('pays over the board for your %s' % trade.name(g).lower())   # Shakespeare SF-66 line 5   # Doc 12-08 hand play: a market buys everything, so say who pays better
            if any(w == i for _, _, w, _ in captlog.entries(state)):
                t.append('in your log')
            t.insert(0, 'a clean plot %d%%' % travel.plot_odds(state, i)[0])
            return '  (%s)' % '; '.join(t)
        o = [('Go Long for %s.%s%s' % (sector.get(state, i)['Name'], _land_warn(state, sector.get(state, i)), why(i)), 'go:' + i)
             for i, n in sorted(sector.reach(state, ship['Span']).items(), key=lambda kv: (kv[1], sector.get(state, kv[0])['Name'].lower().replace('the ', '')))]
        if talents.overpressure_ready(state):
            r1 = set(sector.reach(state, 1))
            r2 = sorted((i for i in sector.reach(state, 2) if i not in r1), key=lambda k: sector.get(state, k)['Name'].lower().replace('the ', ''))
            o += [('Overpressure Drive for %s. (2 reaches; Mechanic DC 14 on exit or 2 hull)%s%s' % (
                sector.get(state, i)['Name'], _land_warn(state, sector.get(state, i)), why(i)), 'goover:' + i) for i in r2]
        far = []                                          # SF-39: the log's far places, by autopilot
        for _, _, w, _ in captlog.entries(state):
            if w and w != state['At'] and w not in sector.reach(state, ship['Span']) and w not in far:
                far.append(w)
        for w in far[:3]:
            o += [x for x in captlog.course_options(state, w) if x[1].startswith('auto:')]
        o.append(('Set the autopilot for a port further out. (up to %d spans)' % captlog.reach_spans(state), 'sub:autopick'))
        return o + back
    if sub == 'autopick':                                 # SF-43 (owner 16:20 "still not seeing the auto pilot")
        cap = captlog.reach_spans(state)
        far = []
        for s2 in state['Sector']['Systems']:
            r = captlog.route(state, s2['Id']) if s2['Pattern'] else None
            if r and 2 <= len(r) <= cap:
                far.append((len(r), s2['Name'], s2['Id']))
        return [('Autopilot to %s: %d spans.' % (nm, n), 'auto:' + sid) for n, nm, sid in sorted(far)] + [('Back to the chart.', 'sub:chart')]
    if sub == 'train':
        return talents.train_options(state)
    if sub == 'freight':
        return freight.options(state)
    if sub == 'sheet':
        return [('Read the Level 1 to 20 table and talents.', 'sub:levels')] + back
    if sub == 'levels':
        return [('Look over yourself and the ship.', 'sub:sheet')] + back
    if sub == 'news':
        return back
    o = []
    if _ashore_ok(state, here):                                     # Gandor G11 s13 3 (Shakespeare's button)
        n = int(state['Booked'])
        o.append(('Put %s ashore here. (No fare. %s hears of it: one fewer on its next passenger list.)' % (
            'your passenger' if n == 1 else 'your %d passengers' % n, here['Name']), 'ashore'))
    if here['Pattern'] and law.shut(state, here):                   # shut, but never stranded: fuel and repairs still sell
        o.append(('Go to the service dock. (The port does not know you; the fuel barge sells to anyone.)', 'sub:yard'))
    if here['Pattern'] and not law.shut(state, here):               # G10 4: a port that caught you robbing it is shut 28 days
        o.append(('Go to the exchange.', 'sub:trade'))
        o.append(('Read the job board.', 'sub:jobs'))                    # SF-37: the endless board
        o.append(('Read the commission board.', 'sub:hall'))       # Gandor 18:00 2: at every board, not only hubs and Charter ports
        o += [('Go to the %s.' % ('yard' if here['Yard'] else 'service dock'), 'sub:yard'), ('Go to the hiring hall.', 'sub:crew')]
        if gear.shelf(state, here):
            o.append(('Visit the outfitter.', 'sub:outfit'))             # SF-20: what a person carries
        o.append(("Call at the shipper's office.", 'scene:shipper:g1'))     # G10 3 (NetRunner; Shakespeare's G1)
        if freight.post_office(here):
            o.append(('Call at the post office.', 'scene:post:g2'))       # G10 4 (Shakespeare's G2)
            o += uncle.options(state, here)                               # Gandor 12-07 18:39: the letter to the uncle
        if freight.post_office(here) and law.law(state) >= 3:
            o.append(('Talk to the Navy recruiter.', 'scene:recruiter:g5'))  # G10 4 (Shakespeare's G5)
        if law.fence_open(state, here):
            o.append(('Knock at the back room.', 'scene:fence:g4'))         # G10 4 (Shakespeare's G4)
        if law.can_rob(state, here):
            o.append(('Try the warehouse while the watch changes. (Streetwise %d%%; caught: a fine, seven days, the port shut)' % core.odds_for(
                state, 'Streetwise', law.rob_dc(here), trade.best(state, 'Streetwise')), 'rob'))
        if ship.get('Freight') or state.get('MailContract'):
            o.append(('Look over the freight and mail aboard.', 'sub:freight'))
        o.append(('Play Buoys.', 'sub:cards'))                            # SF-28: the card game for the Long (GM-E3)
        o += dens.port_option(state, here)                                # s23: the dens (NetRunner)
        if exchange.floor_here(here):
            o.append(('Visit the share floor (the six houses).', 'sub:exchange'))   # s22: the exchange of the Tail (NetRunner)
        o += trustdesk.options(state, here)                              # 18:00 3: refinancing at a Trust office (NetRunner)
        o.append(('Read the papers. (the Tail\'s seven, and the best prices)', 'sub:papers'))     # owner 18:03
        o.append(('Listen to the port talk.', 'sub:news'))
    elif here['Gas'] and ship['Fuel'] < ship['MaxFuel']:
        o.append(('Skim the gas giant for fuel. (Pilot %d%%; a miss costs a day)' % core.odds_for(state, 'Pilot', 10, trade.best(state, 'Pilot')), 'skim'))
    if not here['Pattern']:                                          # GEM-501: no port, and she cannot leave by herself: a way out
        why = systems.stranded(state)
        if why and talents.jury_rig_ready(state) and (ship['Hp'] < ship['MaxHp'] or systems.level(ship, 'drive') > systems.OK):
            o.append(('Jury-Rig: patch 1 hull point or clear a damaged drive, free. (once a span)', 'juryrig'))
        yard = systems.nearest_yard(state) if why else None
        if yard:
            o.insert(0, ('Send a distress call. (a tug to %s: five days, %s; %s)' % (yard['Name'], core.mk(shipmod.price_used(ship['Hull']) * 5 // 100),
                          'the drive is down' if why == 'drive' else 'the tanks are dry and there is nothing here to skim'), 'tow'))
    if here['Pattern']:
        o += [(line.replace('{pay}', core.mk(pay)).replace('{shipname}', ship['Name']), 'letter:%d' % i) for i, wid, pay, line in letters(state)]
    if tech.here_ok(state, here):
        o.append(('Visit the research office.', 'sub:tech'))             # SF-36: the tech tree
    elif (state.get('Tech') or {}).get('Done') or (state.get('Tech') or {}).get('Project'):
        o.append(('Look over your research.', 'sub:tech'))
    o += mining.options(state, here)                     # Gandor 18:20 1 / 19:00: a rock, a belt, a Charter permit (NetRunner)
    if journal.written(state):
        o.append(('Read the journal. (%d of %d written)' % (len(journal.written(state)), len(journal.data())), 'sub:journal'))     # GB1
    o = salvage.options(state) + o                       # Gandor 18:20 2: the wreck of a fight won
    o += outposts.port_options(state, here)              # SF-32: a claim, settlers, your outpost
    o = captlog.port_options(state) + o                 # SF-39: a held autopilot course, first
    o += [('Open the chart and plan a span.', 'sub:chart'), ("Read the captain's log. (%d open)" % len(captlog.entries(state)), 'sub:log'),
          ('Look over yourself and the ship.', 'sub:sheet'), ("Read the captain's ledger.", 'sub:ledger'),
          ('A life so far. (%d line%s)' % (len(life.lines(state)), '' if len(life.lines(state)) == 1 else 's'), 'sub:life')]
    if talents.pending_count(pc) > 0:
        o.append(('Train. (%d to spend)' % talents.pending_count(pc), 'sub:train'))
    o += talents.favor_port_options(state, here)
    if here['Pattern']:
        o.append(('Wait a day in port.%s' % (' (1 in %d, something happens in port)' % portdeck.DAY_IN if here.get('Pattern') else ''), 'wait:1'))   # Gandor 18:15 4: odds shown       # SF-8 (Doc's hand play): a day, so a lockout or a due date can be met
        o.append(('Wait a week in port.%s' % (' (1 in %d a day, something happens in port)' % portdeck.DAY_IN if here.get('Pattern') else ''), 'wait'))
    return o


def _port_act(state, cmd):
    here = sector.here(state)
    ship, out = state['Ship'], state['Out']
    parts = cmd.split(':')
    verb = parts[0]
    if verb == 'ashore':                                           # Gandor G11 s13 3; Shakespeare 12-07 20:02
        n, to = int(state.pop('Booked', 0) or 0), state.pop('BookedFor', None)
        state.pop('BookedLate', None)
        state.pop('BookedAboard', None)
        to_name = sector.get(state, to)['Name'] if to else 'their port'
        out.append(('Your passenger goes down the ramp with both bags and does not look back.' if n == 1 else
                    'Your %d passengers go down the ramp with their bags and do not look back.' % n) + ' Nobody pays anybody.')
        out.append('%s> Item. %s, landed short of %s. The log has no fare against %s.' % (
            ship['Name'], 'One passenger' if n == 1 else '%d passengers' % n, to_name, 'it' if n == 1 else 'them'))
        sl = state.setdefault('ShortList', {})
        sl[here['Id']] = sl.get(here['Id'], 0) + 1
        captlog.note(state, 'Put %s ashore at %s, short of %s. No fare.' % ('a passenger' if n == 1 else '%d passengers' % n, here['Name'], to_name))
        return
    if verb == 'refi':
        trustdesk.act(state, here)
        return
    if verb == 'mine':
        mining.mine(state, here)
        return
    if verb == 'salvage':
        salvage.cut(state)
        return
    if cmd == 'wreck:return':                                      # 20:05 4: a state's wreck, handed back
        salvage.give_back(state)
        return
    if verb == 'permit':
        mining.permit(state)
        return
    if verb == 'sub':
        state['Sub'] = ':'.join(parts[1:])
        if state['Sub'] == 'den':
            dens.enter(state, here)                                  # s23: a night at the den counts for the standing
    elif verb == 'buy' and parts[1] in trade.GOODS:
        trade.buy(state, here, parts[1], int(parts[2]))
        if ship['Fuel'] < 1 and state['Marks'] < shipmod.span_fuel_cost(ship):
            eng = next((c['Name'] for c in ship['Crew'] if c['Role'] == 'Engineer'), ship['Name'])
            out.append('%s> Captain. The tanks are dry and that leaves us less than a span\'s fuel money. We are not going anywhere on cargo.' % eng)
    elif verb == 'sell' and parts[1] in trade.GOODS:
        trade.sell(state, here, parts[1], int(parts[2]))
    if verb in ('buy', 'sell') and str(state.get('Sub', '')).startswith('qty:'):
        state['Sub'] = 'trade'                                      # SF-52: the picker closes after the trade
    elif verb == 'logsee':                                          # SF-39: open a page of the log
        state['LogSee'] = int(parts[1])
        state['Sub'] = 'logitem'
    elif verb == 'auto':                                            # SF-39: the autopilot
        state['Sub'] = ''
        captlog.act(state, parts[1])
    elif verb == 'job' and parts[1] == 'take':                      # SF-37: the endless board
        jobs.take(state, int(parts[2]))
    elif verb == 'tech' and parts[1] == 'start':                    # SF-36: research
        tech.start(state, parts[2], here)
    elif verb == 'rob':                                             # G10 4: the warehouse while the watch changes
        if law.rob(state) == 'caught:g6':
            scene_start(state, 'caught:g6')
    elif verb == 'scene' and parts[1] in ('shipper', 'post', 'fence', 'recruiter'):   # G10 3/4: the shipper, the postmaster (NetRunner N2), the fence, the recruiter (N3)
        scene_start(state, '%s:%s' % (parts[1], parts[2]))
    elif verb == 'freight':
        freight.take(state, int(parts[1]))
    elif verb == 'mailend':
        freight.end_contract(state)
    elif verb == 'uncle':                                           # Gandor 12-07 18:39: the letter to the uncle (the Post table)
        uncle.act(state, parts[1])
    elif verb == 'letter':                                          # GM-E6: the story finds the captain
        _letter_act(state, int(parts[1]))
    elif verb == 'ex':                                              # s22: the exchange (NetRunner)
        exchange.act(state, here, parts)
    elif verb == 'load':                                            # s21.2: turret loads (NetRunner)
        loads.act(state, here, parts)
    elif verb == 'den':                                             # s23: the dens (NetRunner)
        dens.act(state, here, parts)
    elif verb == 'op':                                              # SF-32: outposts
        outposts.act(state, parts)
    elif verb in ('bdeal', 'bswap', 'bshow'):                         # SF-28: Buoys
        out += _buoy_act(state, verb, parts)
    elif verb == 'gbuy':                                            # SF-20: the outfitter
        gear.buy(state, cmd.split(':', 1)[1])
    elif verb == 'gsell':
        gear.sell(state, cmd.split(':', 1)[1])
    elif verb == 'sbuy' and specialty.good(parts[1]):          # SF-16: specialty lots
        specialty.buy(state, here, parts[1])
    elif verb == 'ssell' and specialty.good(parts[1]):
        specialty.sell(state, here, parts[1])
    elif verb == 'haggle' and parts[1] in trade.GOODS:
        trade.haggle(state, here, parts[1])
    elif verb == 'sign' and not state.get('Job'):
        offers = commissions.offers(state, here)
        if int(parts[1]) < len(offers):
            commissions.sign(state, offers[int(parts[1])])
            state['Sub'] = 'hall'
    elif verb == 'push':                                            # Gandor 18:00 2: a term pushed
        offers = commissions.offers(state, here)
        if int(parts[1]) < len(offers):
            negotiate.push(state, offers, offers[int(parts[1])], parts[2])
    elif verb == 'coldcalc':
        offers = commissions.offers(state, here)
        if int(parts[1]) < len(offers):
            talents.use_cold_calc(state, offers[int(parts[1])], parts[2])
    elif verb == 'juryrig':
        talents.use_jury_rig(state)
    elif verb == 'namehull':
        talents.invoke_name_hull_port(state)
    elif verb == 'favor' and parts[1:] == ['port']:
        talents.spend_favor_port(state, here)
    elif verb == 'fuel':
        each = shipmod.span_fuel_cost(ship, state)
        n = min(ship['MaxFuel'] - ship['Fuel'], max(0, state['Marks']) // each)
        ship['Fuel'] += n
        state['Marks'] -= n * each
        out.append(('Fuel aboard for %d more span%s: %s.' % (n, '' if n == 1 else 's', core.mk(n * each))) if n else 'You cannot afford fuel.')
    elif verb == 'advance' and ship['Fuel'] < 1:
        each = shipmod.span_fuel_cost(ship, state)
        ship['Fuel'] += 1                     # G3 v1.3 X6: no port is a dead end
        ship['Balance'] += 2 * each
        out.append('The Trust keeps an office here too. The clerk signs for one span of fuel and writes %s onto your paper.' % core.mk(2 * each))
        out.append('"The Trust is patient," the clerk says, "the way a tide is patient." Owing now: %s.' % core.mk(ship['Balance']))
    elif verb == 'skim' and here['Gas'] and ship['Fuel'] < ship['MaxFuel'] and tech.has(state, 'scoops'):
        ship['Fuel'] = ship['MaxFuel']                              # SF-36 tech: fuel scoops, no roll
        state['Stats']['Skims'] = state['Stats'].get('Skims', 0) + 1
        out.append('The scoops take a long, smooth pass through the cloud tops, and the tanks are full for nothing.')
    elif verb == 'skim' and here['Gas'] and ship['Fuel'] < ship['MaxFuel']:
        who = trade.best(state, 'Pilot')
        roll = rng.randint(1, 20)
        prt = core.check_parts(state, 'Pilot', who)
        from . import dice
        out += dice.check_lines('%s, skimming the giant' % who['Name'], roll, prt, 10)
        if dice.passed(roll, prt, 10):
            ship['Fuel'] = ship['MaxFuel']
            state['Stats']['Skims'] = state['Stats'].get('Skims', 0) + 1
            out.append('A long, shuddering pass through the cloud tops, and the tanks are full for nothing.')
        else:
            state['Day'] += 1
            trade.tick(state, 1)
            out.append('The wind shear throws you out of the pass. A day lost, and a ship that is not speaking to you.')
            if dice.total(roll, prt) <= 5 and not core.check(state, 'Engineer', 12, 'nursing the drive', who=trade.best(state, 'Engineer')):
                ship['Hp'] = max(1, ship['Hp'] - 1)
                out.append('Something in the drive did not like that. 1 hull damage.')
    elif verb == 'sysrepair':                                      # s13 (NetRunner): systems, the bench, spares
        systems.yard(state)
    elif verb == 'bench':
        systems.give_bench(state)
    elif verb == 'tow':
        systems.tow(state)
    elif verb == 'spares':
        systems.make_spares(state)
    elif verb == 'parts':
        systems.make_parts(state)
    elif verb == 'repair':
        each = shipmod.repair_price(here, state)
        n = min(ship['MaxHp'] - ship['Hp'], max(0, state['Marks']) // each)
        ship['Hp'] += n
        state['Marks'] -= n * each
        out.append('The dock makes good %d hull for %s.' % (n, core.mk(n * each)))
    elif verb == 'fighter' and here['Yard'] and ship['Fighters'] < ship['Bays']:
        cost = core.data()['Fighters']['Wasp']
        if state['Marks'] < cost:
            out.append('A Wasp is %s, and you have %s. The yard master goes back to his coffee.' % (core.mk(cost), core.mk(state['Marks'])))
        else:
            ship['Fighters'] += 1
            state['Marks'] -= cost
            out.append('A Wasp: one seat, more engine than sense. She goes into the bay. %d in the wing.' % ship['Fighters'])
    elif verb == 'hull' and here['Yard'] and shipmod.hull(parts[1]):
        if _trade_hull(state, parts[1]):                             # GEM-502: a trade the yard refuses changes nothing
            tech.refit_hull(state)                                  # SF-36: research goes into the new hull
            tech.fit(state, here)
    elif verb == 'hire':
        rec = shipmod.recruits(state, here)
        if int(parts[1]) < len(rec) and len(ship['Crew']) < ship['Cabins'] - 1 - cabins_booked(state):
            ship['Crew'].append(rec[int(parts[1])])
            out.append('%s signs the articles and stows a kitbag. "Where do you want me, Captain?"' % rec[int(parts[1])]['Name'])
    elif verb == 'swap':                                            # SF-46: a better hand in the same berth
        rec = shipmod.recruits(state, here)
        i, j = int(parts[1]), int(parts[2])
        if i < len(rec) and j < len(ship['Crew']):
            gone = ship['Crew'].pop(j)
            ship['Crew'].insert(j, rec[i])
            out.append('%s takes their pay and a handshake. %s signs the articles in the same berth. "Where do you want me, Captain?"' % (
                gone['Name'], rec[i]['Name']))
    elif verb == 'fire' and int(parts[1]) < len(ship['Crew']):
        gone = ship['Crew'].pop(int(parts[1]))
        out.append('%s takes their pay and a handshake.' % gone['Name'])
    elif verb == 'go':
        state['Sub'] = ''
        travel.depart(state, parts[1])
    elif verb == 'goover':
        state['Sub'] = ''
        travel.depart(state, parts[1], overpressure=True)
    elif verb in ('ability', 'train', 'talent', 'ms'):
        talents.train_act(state, cmd)
    elif verb == 'wait' and parts[1:] == ['1']:
        state['Day'] += 1
        trade.tick(state, 1)
        fee = shipmod.berth_fee(here, state)
        state['Marks'] -= fee
        out.append('A day in port. Berthing %s. Day %d.' % (core.mk(fee), state['Day']))
        if here['Pattern'] and talents.has_talent(state, 'ear-to-the-dock'):
            out.append('Ear to the Dock: "%s"' % trade.rumour(state))
        dens.tick(state)                                      # s23: the shark's calendar, Cotter's slips
        shipmod.settle(state)
        if state['Screen'] == 'port':
            portdeck.draw(state, here, portdeck.DAY_IN)              # owner 18:05 / Gandor 18:15 4: a day in port, 1 in 4
    elif verb == 'wait':
        state['Day'] += 7
        trade.tick(state, 7)
        dens.tick(state)                                      # s23: the shark's calendar, Cotter's slips
        rivals.week(state)
        state['Haggle'] = {}
        state['HaggleWay'] = {}
        fee = shipmod.berth_fee(here, state) * 7
        state['Marks'] -= fee
        out.append('A week of port coffee and small repairs. Berthing %s. Day %d.' % (core.mk(fee), state['Day']))
        if here['Pattern'] and talents.has_talent(state, 'ear-to-the-dock'):
            out.append('Ear to the Dock: "%s"' % trade.rumour(state))
        shipmod.settle(state)
        for _d in range(7):                                           # a week: at most one card (the first day it comes up)
            if state['Screen'] != 'port' or portdeck.draw(state, here, portdeck.DAY_IN):
                break


CARRY_OVER = ('Spec', 'Freight', 'Settlers', 'Spares', 'FuelQ', 'Missiles', 'Canisters')      # GEM-502: what is aboard and is yours, not a part of the old hull


def cabins_booked(state):
    """Cabins promised to passengers who are waiting to board here: a new hand cannot have one of those."""
    return int(state.get('Booked') or 0)


def hull_holds(state, h):
    """The lots a hull will really have for you: hers, less the workbench you carry over, with your research fitted."""
    done = (state.get('Tech') or {}).get('Done', [])
    return h['CargoLots'] + (1 if 'racks' in done else 0) + (2 if 'racks2' in done else 0) - (1 if 'drill' in done else 0) \
        - (1 if state['Ship'].get('Bench') else 0)


def hull_wont_fit(state, h):
    """Why the yard will not make the trade today ('' when it will)."""
    used, room = trade.used_holds(state), hull_holds(state, h)
    if used > room:
        return 'your cargo will not fit in her: %d lots aboard (%s) and she holds %d' % (used, trade.hold_parts(state), max(0, room))
    crew, berths = len(state['Ship']['Crew']), max(0, h['Cabins'] - 1)
    if crew > berths:                                               # NetRunner's rule: nobody is left on the dock
        return 'she has berths for %d crew and you have %d' % (berths, crew)
    return ''


def _trade_hull(state, hid):
    """Trade her in. True when it was done. Everything aboard comes across, or the yard says what will not fit."""
    ship, out = state['Ship'], state['Out']
    h = shipmod.hull(hid)
    down, balance = _down(state, hid)
    why = hull_wont_fit(state, h)
    if why:
        out.append('The yard master shakes their head: %s. %s' % (why, 'Pay someone off at the hiring hall first.' if 'berths for' in why else 'Sell or deliver some first.'))
        return False
    if state['Marks'] < down:
        out.append('The yard wants %s down. You have %s.' % (core.mk(down), core.mk(state['Marks'])))
        return False
    shipmod.idle_paper(state)
    state['Marks'] -= down
    selwood.take_stake(state)                                       # 18:00 4: his lien comes off with the old ship
    new = shipmod.new_ship(hid, ship['Name'], balance, balance // core.data()['Paper']['Payments'])
    new.update({'Cargo': ship['Cargo'], 'Sealed': ship['Sealed'], 'Crew': ship['Crew'], 'Fighters': min(h['Fighters'], ship['Fighters'])})
    for k in CARRY_OVER:                                            # GEM-502: specialty lots, freight, settlers, spares, shot: all come across
        if ship.get(k):
            new[k] = ship[k]
    if ship.get('Bench'):
        new['Bench'] = True
        new['Holds'] = max(1, new['Holds'] - 1)
    if ship.get('Loads'):
        kinds = [x for x in ship['Loads'] if x != 'laser']
        new['Loads'] = (kinds + [x for x in ship['Loads'] if x == 'laser'])[:new['Turrets']]
        loads.ensure(new)
        new['Missiles'] = min(int(new.get('Missiles', 0)), loads.LOAD * loads.count(new, 'missile'))
        new['Canisters'] = min(int(new.get('Canisters', 0)), loads.CANISTERS * loads.count(new, 'sand'))
    new['Quirks'] = []
    got = quirks.used(new)                                    # SF-18: a used hull has one quirk
    state['Ship'] = new
    state['Traded'] = True
    out.append('You sign where the yard master points. The old ship goes to the breakers; the name plate comes with you.')
    moved = trade.hold_parts(state)
    if moved != 'nothing':
        out.append('The dock crew carry everything across: %s.' % moved)
    left = []
    if ship['Fighters'] > new['Fighters']:
        k = ship['Fighters'] - new['Fighters']
        left.append('%d Wasp%s: she has no bay for %s' % (k, '' if k == 1 else 's', 'it' if k == 1 else 'them'))
    lost = sorted(set(x for x in (ship.get('Loads') or []) if x != 'laser' and (ship['Loads'].count(x) > (new.get('Loads') or []).count(x))))
    if lost:
        left.append('%s: she has no turret for it' % ' and a '.join(loads.NAME[x] for x in lost))
    if left:
        out.append('Left on the dock. %s.' % '. '.join(x[:1].upper() + x[1:] for x in left))
    for q in got:
        out.append('The yard master caps her pen. "One thing about her, before you sign." %s (%s: %s)' % (q['Text'], q['Name'], q['Effect']))   # Shakespeare 12-02
    out.append('%s is now a %s. The paper: %s owing, %s every 28 days.' % (new['Name'], new['Class'], core.mk(new['Balance']), core.mk(new['Payment'])))
    return True


# ---------------------------------------------------------------- the one way in

def after_fight(state, how, then):
    if state['Screen'] in ('over', 'boarding'):
        return
    if then.get('Scene'):                    # a module's fight: back into the module, which lands the ship itself
        if then.get('Flag') and then['Flag'] not in state['Flags']:
            state['Flags'].append(then['Flag'])
        scene_start(state, then['Scene'])
        return
    if then.get('Job'):
        commissions.after_fight(state, how)
        state['Screen'] = 'port'
    elif state['Screen'] == 'arrive' or how == 'lost':
        travel.land(state)


def _lots_ok(state, cmd):
    p = cmd.split(':')
    if len(p) != 3 or p[0] not in ('buy', 'sell') or p[1] not in trade.GOODS or not p[2].isdigit():
        return False
    here = sector.here(state)
    most = trade.can_buy(state, here, p[1]) if p[0] == 'buy' else trade.can_sell(state, here, p[1])
    return 1 <= int(p[2]) <= most


def options(state):
    scr = state['Screen']
    if scr == 'create':
        return career.options(state)
    if scr == 'fight':
        return shipfight.options(state)
    if scr == 'boarding':
        return boarding.options(state)
    if scr == 'arrive':
        return travel.event_options(state)
    if scr == 'scene':
        return [(fmt(state, c['Text']) + _odds_tag(state, c), 'pick:%d' % i) for i, c in enumerate(c for c in scene(state).get('Choices', []) if shows(state, c))] or [('Go on.', 'pick:end')]
    if scr == 'over':
        return [('Start again.', 'restart')]
    if scr == 'shark':
        return selwood.options(state)
    if scr == 'portcard':
        return portdeck.options(state)
    return _port_options(state)


NOTHING_FREE = ('news', 'papers', 'journal', 'sheet', 'levels', 'ledger', 'log', 'logitem', 'chart', 'life')    # screens you read: Back is all they need


def why_nothing(state, sub):
    """SF-42 (owner 16:14 at the shipper's board with a full hold, one button: "missing something"): a door that leads
    nowhere says why, and what would open it. Called when a port screen offers nothing but the way back."""
    from . import freight, gear as _gear
    here, ship = sector.here(state), state['Ship']
    free = trade.free_holds(state)
    mk = state['Marks']
    if sub == 'freight':
        offers = freight.offers(state)
        if offers and free < min(n for _, n, _ in offers):
            return ['WHY NOT: your hold has %d free lot%s and the smallest shipment here is %d. Sell or deliver something first '
                    '(SHIP > Manifest says what is aboard and who buys it).' % (free, '' if free == 1 else 's', min(n for _, n, _ in offers))]
        if not offers:
            return ['WHY NOT: no shipments here today for a port your ship can reach in one span.']
    if sub == 'jobs':
        if len(state.get('Gigs', [])) >= jobs.MAX_HELD:
            return ['WHY NOT: you hold %d jobs, the most a captain can keep. Finish one (the captain\'s log lists them).' % jobs.MAX_HELD]
        b = jobs.board(state, here)
        if b and all(j['Lots'] > free for j in b):
            return ['WHY NOT: every job here needs hold room and you have %d free lot%s.' % (free, '' if free == 1 else 's')]
        if not b:
            return ['WHY NOT: the board is bare today. It changes every day.']
    if sub == 'hall':
        if state.get('Job'):
            return ['WHY NOT: you already hold a commission; one at a time. It is in the captain\'s log.']
        return ['WHY NOT: nothing here for a unit rated %s today. The board changes as the days go.' % commissions.rating(state)]
    if sub == 'yard':
        why = []
        if ship['Fuel'] >= ship['MaxFuel']:
            why.append('the tanks are full')
        elif mk < shipmod.span_fuel_cost(ship):
            why.append('a span of fuel is %s and you have %s' % (core.mk(shipmod.span_fuel_cost(ship)), core.mk(mk)))
        if ship['Hp'] >= ship['MaxHp']:
            why.append('the hull is sound')
        if not here['Yard']:
            why.append('hulls and fighters are sold at a yard or a hub')
        return ['WHY NOT: ' + '; '.join(why) + '.'] if why else []
    if sub == 'outfit':
        return ['WHY NOT: nothing on the shelf you can afford with %s, and nothing of yours they will buy.' % core.mk(mk)]
    if sub == 'tech':
        t = state.get('Tech') or {}
        if t.get('Project'):
            return ['WHY NOT: one project at a time, and one is under way.']
        if not tech.here_ok(state, here):
            return ['WHY NOT: research starts at a research world\'s office (Orrery, Pale, or the Sarai depot); here you can only look.']
        return ['WHY NOT: nothing you can start here: each costs more than your %s, or needs the tier below it first.' % core.mk(mk)]
    if sub == 'crew':
        return ['WHY NOT: every cabin is taken (%d cabins, one is yours).' % ship['Cabins']]
    if sub == 'cards':
        return ['WHY NOT: Buoys with the crew needs a deck of cards aboard (an outfitter sells one), and the passenger at the '
                'berth plays one game a port call, for a stake you can cover twice over.']
    if sub == 'hulls':
        return ['WHY NOT: no hull on the slip you can put the money down for yet (%s in hand).' % core.mk(mk)]
    return []


def body(state):
    scr = state['Screen']
    if scr == 'create':
        return career.body(state)
    if scr == 'fight':
        return shipfight.body(state)
    if scr == 'boarding':
        return boarding.body(state)
    if scr == 'arrive':
        return []
    if scr == 'scene':
        head = voyage_page(state) if state['Scene'].get('Id') == 'sf3-after' else []
        return head + [x for x in (fmt(state, t) for t in _lines(state, scene(state).get('Text', []))) if x.strip()]
    if scr == 'shark':
        return selwood.body(state)
    if scr == 'portcard':
        return portdeck.body(state)
    if scr == 'over':
        return ['THE END OF THIS CAPTAIN.', '', state.get('Over', ''), '', 'Days flown: %d. Spans: %d. Fights won: %d. Commissions done: %d. Trade profit: %s.' % (
            state['Day'], state['Stats'].get('Spans', 0), state['Stats'].get('Wins', 0), state['Stats'].get('Jobs', 0), core.mk(state['Stats'].get('Trade', 0)))]
    return _port_body(state)


def command(state, cmd):
    """Everything the player can do comes through here."""
    state['Out'] = []
    cmd = str(cmd)
    shipmod.idle_paper(state)                      # GEM-502: a paid-off ship's due day keeps up with the calendar
    if state['Screen'] == 'create' and state['Create'].get('Step') == 'welcome' and not cmd.startswith('style:'):
        career.set_style(state, 'thick')               # SF-45: a command from past the welcome takes the rules as written
    if state['Screen'] == 'create' and state['Create'].get('Step') == 'dice' and not cmd.startswith('dice:') and not cmd.startswith('style:'):
        career.set_dice(state, 'game')                 # and the game rolls (NetRunner, the second question)
    legal = [c for _, c in options(state)]
    scr = state['Screen']
    if scr == 'port' and state.get('Sub') == 'claimname' and cmd.startswith('op:name:'):
        _port_act(state, cmd)                 # SF-35: the outpost's name, typed (Shakespeare O1)
    elif scr == 'create' and cmd.startswith(('name:', 'ship:', 'tail:')) and state['Create']['Step'] in ('name', 'ship', 'tail'):
        career.act(state, cmd)                # a typed name
    elif scr == 'port' and state.get('Sub') == 'trade' and _lots_ok(state, cmd):
        _port_act(state, cmd)                 # any number of lots up to the most on offer
    elif cmd not in legal:
        state['Out'] = ['(That is not something you can do just now.)']
    elif scr == 'create':
        career.act(state, cmd)
    elif scr == 'fight':
        shipfight.act(state, cmd)
    elif scr == 'boarding':
        boarding.act(state, cmd)
    elif scr == 'arrive':
        travel.event_act(state, cmd)
    elif scr == 'scene':
        if cmd == 'pick:end':
            scene_start(state, 'end')
        else:
            _scene_act(state, cmd)
    elif scr == 'over':
        pass
    elif scr == 'shark':
        selwood.act(state, cmd)
    elif scr == 'portcard':
        portdeck.act(state, cmd)
    else:
        _port_act(state, cmd)
    if state.pop('PortDraw', None) and state['Screen'] == 'port' and not state.get('Pending') and state.get('Sector'):
        portdeck.draw(state, sector.here(state), portdeck.LAND_IN)   # Gandor 18:15 4: once on landing, 1 in 6
    if state.get('Pending') and state['Screen'] == 'port':
        scene_start(state, state.pop('Pending'))
    elif state['Screen'] == 'port' and state.get('Sector'):
        _tut_port(state)
    captlog.after(state)                      # SF-39: on a course, she lifts again from a calm port
    tech.tick(state)                          # SF-36: research finishes as the days go by
    if state['Screen'] == 'port' and state.get('Sector') and state.get('Ship'):
        tech.fit(state, sector.here(state))   # ...and a ship node goes in while she sits at a yard or hub
    outposts.tick(state)
    if state.get('Marks', 0) < 0 and state.get('Ship'):
        shipmod.arrears(state, state['Out'])  # SF-70 (Gandor 12:08 b): whatever charged it, the marks stop at zero
    hold_news(state)                          # SF-75 (Gandor 12:40): a NEWS line waits until the story scene ends
    achieve.check(state)                      # SF-19: anything just earned, said once
    return view(state)


def hold_news(state):
    """SF-75 (Gandor 12-09 12:40): a NEWS line does not print in the middle of a story scene. While the screen is a scene,
    NEWS lines are taken out of the output and kept; the first screen after the scene says them."""
    out = state.get('Out') or []
    if state.get('Screen') == 'scene':
        news = [l for l in out if str(l).startswith('NEWS: ')]
        if news:
            state['Out'] = [l for l in out if not str(l).startswith('NEWS: ')]
            state.setdefault('NewsHeld', []).extend(news)
    elif state.get('NewsHeld'):
        state['Out'] = out + state.pop('NewsHeld')


# the tutorial's later scenes fire where the ship is, once each (S3 Acts II and III): [port, flag needed, flag set, scene]
TUT_PORT = [('Kettle', None, 't7', 'customs'), ('Saltmere', 't7', 't11', 'saltmere'), ('Kettle', 't11', 't13', 'fullhold')]
TUT_ARRIVE = [('Saltmere', 't9-cabin', 't10', 'brandis'), ('Saltmere', 't13', 't14', 'lowlaners')]


def _tut_fire(state, table, name):
    if 'tut' not in modules() or 'first-payment' in state['Flags'] or 'first-missed' in state['Flags']:
        return None
    for port, need, mark, sid in table:
        if port == name and (need is None or need in state['Flags']) and mark not in state['Flags'] and sid in modules()['tut']['Scenes']:
            state['Flags'].append(mark)
            return 'tut:' + sid
    return None


def _tut_port(state):
    target = _tut_fire(state, TUT_PORT, sector.here(state)['Name'])
    if not target:
        target = _lien_fire(state)
    if not target:
        target = _story_port(state)
    if target:
        scene_start(state, target)


def story_over(state):
    """GEM-505: an ending has been reached. The Tail goes on, and the story does not start again: no boat, no patron, no letter."""
    return 'ending' in state.get('Flags', [])


def _lien_fire(state):
    """SF-22, Shakespeare's Act II beat 3 (act2-the-old-lien.md): at a hub (a Trust office) on day 84 or later, once,
    with the Marigold's old lien (quirk q20) or the tutorial's flag; the Charter's counter at Anchorhold after."""
    here, f = sector.here(state), state['Flags']
    if 'lien' not in modules() or story_over(state):
        return None
    if 'lien-seen' not in f and here.get('Pattern') == 'hub' and state['Day'] >= 84 and \
            ('q20' in state['Ship'].get('Quirks', []) or 'old-lien-known' in f):
        f.append('lien-seen')
        state['LienDay'] = state['Day']
        return 'lien:lien-1'
    if 'lien-to-charter' in f and 'charter-knows-marigold' not in f and here['Name'] == 'Anchorhold' and state['Day'] > state.get('LienDay', 0):
        return 'lien:lien-4'
    return None


DOCTORS = ('Pale', 'Kindling')
THE_DATE = 300                                            # Gandor G8: the next large arrival, about day 300


def _story_port(state):
    """SF-30, Shakespeare's act II beats 1, 4, 5 and 6 (RULINGS-G8): each once, where and when the scribe files say."""
    here, f, day = sector.here(state), state['Flags'], state['Day']
    mods = modules()
    if story_over(state):
        return None

    def once(mark, target):
        if target.split(':')[0] in mods and mark not in f:
            f.append(mark)
            return target
        return None
    known = 'boat-survivor-aboard' in f
    if known and 'survivor-known' not in f and (here.get('Seat') or here['Name'] in DOCTORS or day - state.get('BerthDay', day) >= 30):
        return once('won-seen', 'won:won-1')
    told = any(x in f for x in ('told-remnant', 'told-sarai', 'told-trust', 'told-nobody'))
    if here['Id'] == 'S37' and day >= 84 and (known or told):
        t = once('orrery-seen', 'orrery:orrery-1')
        if t:
            return t
    if here['Id'] == 'S37' and 'orrery-seen' not in f and 'chart-book-read' not in f and 'chartroom' in mods \
            and any(x in f for x in ('brandis-copied', 'brandis-waiting', 'heard-shoal')) and state.get('ChartroomDay') != day:
        state['ChartroomDay'] = day                     # Shakespeare 14:18 BAD 13: the charts lead has a counter to go to; each landing until read
        return 'chartroom:cr-1'
    if here['Name'] == 'Anchorhold' and 'chart-book-read' in f and 'heard-mate' not in f:       # Gandor 14:54: the mate leads to Purser Lorne, every captain
        t = once('lorne-seen', 'lorne:lorne-1')
        if t:
            return t
    if here['Id'] == 'S39' and day >= 84:
        t = once('lastlight-seen', 'lastlight:ll-1')
        if t:
            return t
    if day >= THE_DATE - 10 and 'starfall3' in mods and 'sf3-going' not in f and 'ending' not in f and \
            state.get('ShoalAsk') != here['Id']:                # SF-15 (Shakespeare): act III, day 290 at any port; 'Not yet' asks again at the next
        if day >= THE_DATE + 30 and 'sf3-missed' in modules()['starfall3']['Scenes']:     # SF-42 (RULINGS-SF40 1): too late: she hears it in a bar
            return 'starfall3:sf3-missed'
        state['ShoalAsk'] = here['Id']
        return 'starfall3:sf3-1'
    return _patron_port(state)                          # SF-14 (Gandor): the four patrons, after every other story beat


# SF-14 (Gandor 2026-12-08): Act II's four patrons, data\modules\patrons.json (Shakespeare's scribe\act2-patron-openers.md and
# act2-chain-*.md). Openers: G8 s3; who offers first: story\RULINGS-SF13 (the told patron first; T1 still waits for secret-out;
# told-remnant and told-nobody give no priority; W1 sure by day 250; the Varn never have priority).
PATRON_OPENERS = (('pat-s1', 'sarai', 'told-sarai'), ('pat-t1', 'trust', 'told-trust'), ('pat-v1', 'varn', None), ('pat-w1', 'wake', None))
WAKE_PORTS = ('S25', 'S26')


def _patron_after_boat(f):
    return any(x in f for x in ('boat-found', 'boat-survivor-aboard', 'boat-left'))


def _patron_opener(state, who):
    here, f, day = sector.here(state), state['Flags'], state['Day']
    if who == 'varn':
        return bool(_patron_after_boat(f) and here.get('Faction') == 'VA' and here.get('Pattern')), 'patrons:v1'
    if who == 'sarai':
        return bool(_patron_after_boat(f) and here['Id'] == 'S11'), 'patrons:s1'
    if who == 'trust':
        return bool('secret-out' in f and here.get('Pattern') == 'hub'), 'patrons:t1'
    if who == 'wake':
        due = 'told-nobody' in f and day >= 250                        # SF13 4: W1 is sure by day 250
        return bool(('secret-out' in f and here['Id'] in WAKE_PORTS) or due), 'patrons:w1'
    return False, None


def _patron_port(state):
    if 'patrons' not in modules() or story_over(state):
        return None
    here, f, day = sector.here(state), state['Flags'], state['Day']
    steps = (                                           # the chains, at their places, in order; each once; one scene a landing
        ('pat-s3', 'counted-sorrow' in f and here['Id'] == 'S11', 'patrons:s3'),
        ('pat-s4a', 'letters-list' in f and here['Name'] == 'Kettle', 'patrons:s4-first'),
        ('pat-s4b', 'letters-first' in f and here['Name'] == 'Tidewater', 'patrons:s4-last'),
        ('pat-t2', 'chain-trust' in f and here.get('Faction') in ('LL', 'FH') and bool(here.get('Pattern')), 'patrons:t2'),
        ('pat-t3', 'pat-t2' in f and 'trust-t3-skipped' not in f and 'TrustDay' in state and day >= state['TrustDay'] + 7, 'patrons:t3'),
        ('pat-t4', ('pat-t3' in f or 'trust-t3-skipped' in f) and here.get('Pattern') == 'hub' and day > state.get('TrustDay', day), 'patrons:t4'),
        ('pat-w2', 'chain-wake' in f and here['Id'] == 'S25', 'patrons:w2'),
        ('pat-w4', 'wake-3' in f and here['Id'] in WAKE_PORTS and day > state.get('WakeDay', day), 'patrons:w4'),
    )
    for mark, ok, target in steps:
        if ok and mark not in f:
            f.append(mark)
            if mark == 'pat-w2':
                state['WakeDay'] = day
            return target
    told = next((m for m, who, flag in PATRON_OPENERS if flag and flag in f and m not in f), None)
    for mark, who, flag in PATRON_OPENERS:              # the openers: the told patron first (SF13 1-2), then any that is due
        if mark in f or (told and mark != told):
            continue
        ok, target = _patron_opener(state, who)
        if ok:
            f.append(mark)
            return target
    return None


def _patron_arrive(state, dest):
    """SF-14: the two chain scenes that play on arrival: Redoubt's yard (V2) and Sorrow (S2, a world with no port)."""
    f = state['Flags']
    if 'patrons' not in modules() or story_over(state):
        return None
    if dest['Id'] == 'S10' and 'chain-varn' in f and 'pat-v2' not in f:
        f.append('pat-v2')
        return 'patrons:v2'
    if dest['Id'] == 'S13' and 'chain-sarai' in f and 'pat-s2' not in f:
        f.append('pat-s2')
        return 'patrons:s2'
    return None


def _turn_fire(state, dest):
    """SF-30, the midpoint (act2-the-second-arrival.md): in Anchorhold's dock queue, so on ARRIVAL there; day 150+ with
    the book or the date, or from day 200 regardless; once."""
    f, day = state['Flags'], state['Day']
    if 'turn' in modules() and 'turn-seen' not in f and not story_over(state) and dest['Name'] == 'Anchorhold' and \
            (day >= 200 or (day >= 150 and ('has-the-book' in f or 'knows-the-date' in f))):
        f.append('turn-seen')
        return 'turn:turn-1'
    return None


# GM-E6 (Gandor 13:45, from Dexter 13:30 "the better you trade, the less of the game you see"): THE STORY FINDS THE
# CAPTAIN. A beat whose day has come and that she has not seen comes to her at any port as a paid letter. The pay is a
# good trader's loop-day for every day of travel, there and back (Dexter 949 a day; 14:09 the way home), so going never costs her money.
LETTER_PER_DAY = 950                                      # [CHECK] Gandor: "about a loop's day of trade"
LETTERS = [                                               # (seen flag, where, when, the board line: Shakespeare push-G10-scenes.md s2)
    ('lien-seen', 'Anchorhold', lambda st, f: st['Day'] >= 84 and ('q20' in st['Ship'].get('Quirks', []) or 'old-lien-known' in f),
     'A letter on Trust paper, for the {shipname}\'s captain only. {pay} to collect it in person at the nearest Trust office.'),
    ('orrery-seen', 'Orrery', lambda st, f: st['Day'] >= 84 and any(x in f for x in ('boat-survivor-aboard', 'told-remnant', 'told-sarai', 'told-trust', 'told-nobody')),
     'A sealed chart tube, addressed to the captain of the {shipname}. {pay} to carry it to the Orrery and sign for it there.'),
    ('lastlight-seen', 'Lastlight', lambda st, f: st['Day'] >= 84 and ('orrery-seen' in f or 'boat-found' in f),
     'Coffee for Lastlight, two crates of the Redlamp blend, ordered nine years ago. {pay} to deliver. The keeper will sign.'),
    ('turn-seen', 'Anchorhold', lambda st, f: st['Day'] >= 200 or (st['Day'] >= 150 and ('has-the-book' in f or 'knows-the-date' in f)),
     'Charter dispatch: all available hulls to Anchorhold. {pay} for any captain who answers.'),
    # SF-21 (Gandor, from the SF-20 soak: 24 campaigns to an ending met no patron): Act II's four patrons find the captain too.
    # Who offers first (RULINGS-SF13) holds: a told patron's letter comes before the others'. Words: Gandor's, Shakespeare to replace.
    ('pat-s1', 'Vellum', lambda st, f: st['Day'] >= 120 and _patron_after_boat(f) and _patron_turn(f, 'pat-s1'),
     'A card in a good hand, unsigned: two readers at Vellum would like a word with the {shipname}\'s captain. {pay} for the trouble.'),
    ('pat-v1', 'Ironholt', lambda st, f: st['Day'] >= 120 and _patron_after_boat(f) and _patron_turn(f, 'pat-v1'),
     'Varn Compact, a commission on good paper: the captain of the {shipname} to report to Ironholt. {pay} for the passage.'),
    ('pat-t1', 'Anchorhold', lambda st, f: 'secret-out' in f and _patron_turn(f, 'pat-t1'),
     'A letter on Trust paper about the {shipname}\'s paper, and an offer. {pay} to collect it at Anchorhold.'),
    ('pat-w1', 'Blacktide', lambda st, f: ('secret-out' in f or ('told-nobody' in f and st['Day'] >= 250)) and _patron_turn(f, 'pat-w1'),
     'A red ribbon round a sealed note: a commander at Blacktide will buy the {shipname}\'s captain a drink. {pay} for the trip.'),
]


def _patron_turn(f, mark):
    """SF-21: a patron's letter waits while a told patron has not offered (RULINGS-SF13 1-2)."""
    told = next((m for m, who, flag in PATRON_OPENERS if flag and flag in f and m not in f), None)
    return not told or told == mark


def _land_warn(state, system):
    """' (...)': what landing there risks for the specialty lots and the bulk (Gandor s18.1's grey and stolen goods)."""
    sw = specialty.warn(state, system)
    bits = [x for x in (sw[2:-1] if sw else '', trade.warn(state, system)) if x]
    return (' (' + '; '.join(bits) + ')') if bits else ''


_SPANS = {}      # OPT-01 (NetRunner): the spans from here to everywhere, kept until the ship moves, her span changes or the sector does


def spans_to(state, target):
    """Spans of travel from here to a system, at the ship's own span (None if she cannot get there)."""
    span, start = int(state['Ship']['Span']), state['At']
    systems = state['Sector']['Systems']
    key = (id(systems), len(systems), start, span)
    if _SPANS.get('key') != key or _SPANS.get('list') is not systems:
        dist, edge, n = {start: 0}, [start], 0
        while edge:
            nxt = []
            for i in edge:
                for k in range(1, span + 1):
                    for j in sector.get(state, i)['Reach'].get(str(k), []):
                        if j not in dist:
                            dist[j] = n + 1
                            nxt.append(j)
            edge, n = nxt, n + 1
        _SPANS.clear()
        _SPANS.update(key=key, list=systems, dist=dist)
    return _SPANS['dist'].get(target)


def letters(state):
    """The paid letters on offer here: [(index, where id, pay, line)]."""
    f = state['Flags']
    out = []
    if state.get('Letter') or 'first-payment' not in f or story_over(state):
        return out
    for i, (seen, where, when, line) in enumerate(LETTERS):
        if seen in f or not when(state, f):
            continue
        wid = next((s['Id'] for s in state['Sector']['Systems'] if s['Name'] == where), None)
        if not wid or wid == state['At']:
            continue
        n = spans_to(state, wid)
        if n:
            out.append((i, wid, 2 * n * travel.DAYS * LETTER_PER_DAY, line))   # Dexter 14:09: there AND back to her loop
    return out[:1]                                        # one at a time, the earliest beat first


def _letter_act(state, i):
    for j, wid, pay, line in letters(state):
        if j == i:
            state['Letter'] = {'To': wid, 'Pay': pay, 'Beat': i}
            state['Out'] += ['  You take it: %s on arrival at %s.' % (core.mk(pay), sector.get(state, wid)['Name'])]


def letter_arrive(state, dest):
    lt = state.get('Letter')
    if lt and lt['To'] == dest['Id']:
        state['Marks'] += lt['Pay']
        state['Letter'] = None
        captlog.note(state, 'A letter delivered at %s: %s.' % (dest['Name'], core.mk(lt['Pay'])))
        state['Out'].append('  The letter is delivered, and it was meant for you: %s.' % core.mk(lt['Pay']))


def _boat_fire(state, dest):
    """SF-30, the act I hook (act1-the-lifeboat.md): a span arrival, day 60+, after the first payment, where nobody
    holds a port or the Lowlane do (or the Shoal). Logged and left, it waits for the next such arrival."""
    f = state['Flags']
    if 'boat' not in modules() or story_over(state) or 'first-payment' not in f or state['Day'] < 60 or 'boat-found' in f:
        return None
    if dest.get('Pattern') and dest.get('Faction') not in ('LL', '-') and ('boat-seen' in f or rng.randint(1, 6) != 1):
        return None                                       # GM-E6: anywhere, 1 in 6 a span, until she has heard it
    if 'boat-seen' not in f:
        f.append('boat-seen')
        state['Cut'] = ['boat']                           # Dexter's cut scene: the tumbling boat
        return 'boat:boat-1'
    if 'boat-left' in f and 'boat-again' not in f:
        f.append('boat-again')
        return 'boat:boat-2'
    return None


def tut_arrival(state, dest):
    """Called by travel as the ship comes out of the Long: True when a tutorial scene takes the arrival."""
    target = _tut_fire(state, TUT_ARRIVE, dest['Name']) or _boat_fire(state, dest) or _turn_fire(state, dest) or _patron_arrive(state, dest)
    if target:
        state['LandAfter'] = True
        scene_start(state, target)
    return bool(target)


def title(state):
    scr = state['Screen']
    if scr == 'create':
        return 'A new captain'
    if scr == 'fight':
        return 'Battle stations'
    if scr == 'boarding':
        return 'Repel boarders'
    if scr == 'over':
        return 'The Marigold Compact'
    if scr == 'shark':
        return 'The Trust\'s counter'
    if scr == 'portcard':
        return sector.here(state)['Name'] if state.get('Sector') else 'The Marigold Compact'
    if scr == 'scene':
        return modules()[state['Scene']['Module']].get('Title', 'The Marigold Compact')
    return sector.here(state)['Name'] if state.get('Sector') else 'The Marigold Compact'


def ribbon(state):
    if not state.get('Ship'):
        return []
    ship = state['Ship']
    return [('Day', str(state['Day'])), ('Marks', '{:,}'.format(state['Marks'])), ('Hull', '%d/%d' % (ship['Hp'], ship['MaxHp'])),
            ('Soak', str(ship['Soak'])), ('Fuel', '%d/%d' % (ship['Fuel'], ship['MaxFuel'])),
            ('Hold', '%d/%d' % (trade.used_holds(state), ship['Holds'])),
            ('Paper due', ('day %d' % state['Due']) if ship['Balance'] > 0 else 'paid'), ('Rating', commissions.rating(state)), ('Trade', commissions.trade_rating(state)), ('Level', str(state['Pc']['Level']))] + \
        ([('The date', 'day %d' % THE_DATE)] if 'knows-the-date' in state['Flags'] and not story_over(state) else [])     # SF-30: the Orrery's curve


def chart(state):
    """The Tailings as data, for a window that can draw."""
    if not state.get('Sector') or not state.get('Ship'):
        return None
    reach = sector.reach(state, state['Ship']['Span'])
    t = state.get('Job') or {}
    logged = {w for _, _, w, _ in captlog.entries(state) if w}            # SF-39: the log's places, marked on the chart
    route = [state['At']] + list((state.get('Auto') or {}).get('Route') or [])
    systems = [{'Id': s['Id'], 'Name': s['Name'], 'X': s['X'], 'Y': s['Y'], 'Faction': s['Faction'], 'Pattern': s['Pattern'] or '', 'Danger': s['Danger'],
                'Seat': bool(s.get('Seat')), 'Here': s['Id'] == state['At'], 'Reach': reach.get(s['Id']), 'Seen': s['Id'] in state['Seen'],
                'Target': s['Id'] == t.get('Target'), 'Log': s['Id'] in logged, 'Rivals': [rivals.info(r)['Ship'] for r in state['Rivals'] if r['At'] == s['Id']]}
               for s in state['Sector']['Systems']]
    lanes = sorted({tuple(sorted((s['Id'], j))) for s in state['Sector']['Systems'] for j in s['Links']})
    xs = [s['X'] for s in systems]
    x0 = min(xs) if xs else 0.0
    w_span = max(12.5, (max(xs) - x0) + 1.0) if xs else 13.5
    return {'Systems': systems, 'Lanes': [list(l) for l in lanes], 'X0': x0, 'W': w_span, 'H': 9, 'Route': route if len(route) > 1 else []}


def view(state):
    """What the window shows."""
    opts = options(state)
    said = list(state.get('Out') or [])
    text = said + ([''] if said and body(state) else []) + body(state)
    sub = state.get('Sub') or ''
    if state['Screen'] == 'port' and sub and sub not in NOTHING_FREE and \
            not [c for _, c in opts if c not in ('back', 'sub:', 'sub:log', 'sub:yard', 'sub:hall', 'sub:chart')]:
        text = text + [''] + why_nothing(state, sub)      # SF-42: a door that leads nowhere says why
    step = (state.get('Create') or {}).get('Step')
    return {'Mode': state['Screen'], 'Title': title(state), 'Text': text, 'Options': [{'Key': str(i + 1), 'Text': t, 'Cmd': c} for i, (t, c) in enumerate(opts)],
            'Ribbon': ribbon(state), 'Map': chart(state), 'Input': ({'name': 'name:', 'ship': 'ship:', 'tail': 'tail:'}.get(step) if state['Screen'] == 'create' else
                      ('op:name:' if state['Screen'] == 'port' and state.get('Sub') == 'claimname' else None)),
            'Cut': state.pop('Cut', None)}


def save(state, path):
    st = rng.state()
    state['Seed'], state['Draws'] = st['Seed'], st['Draws']
    tmp = path + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as h:
        json.dump(state, h)
    os.replace(tmp, path)


def peek(path):
    """GEM-505: what is in a save, read and nothing more: load() starts that save's dice, and a list of saves must not
    touch the dice of the game that is running."""
    with open(path, encoding='utf-8') as h:
        return json.load(h)


def load(path):
    with open(path, encoding='utf-8') as h:
        state = json.load(h)
    rng.init(state['Seed'], state['Draws'])
    quirks.ensure(state)                                      # SF-18: an older save's Marigold gets her quirks
    gear.ensure(state)                                        # SF-20: and a captain who took the kit, its things
    sector.refresh_words(state)                               # SF-27: the chart's words as they are now
    sector.migrate_hexes(state)                               # SF-97: align pre-0.15.5 chart X/Y & Hex to axial coordinates
    sector.ensure_ports(state)                                # Gandor s18.1: an older save's ports get the five new goods
    talents.ensure(state)                                     # SF-96: retroactive level 1-20 milestones & talents (0 RNG draws)
    return state
