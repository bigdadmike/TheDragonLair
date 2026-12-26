"""captlog.py - THE CAPTAIN'S LOG and THE AUTOPILOT (Doc SF-39; owner 12-02 15:20 "I got all filled up but forgot where my
passengers need to go, no hints, we need a captain's log, also an auto-pilot, first tech level works up to two spans";
15:21 "cpt log can also have jobs and quests etc, linked to info about them"; 15:22 "basically our adventure/trading log").

The log is everything the captain owes or has promised, each with where it goes (open one for the facts and a course
there), the leads the story has given you so far, and a dated journal of the voyage. Nothing in it is new information:
it only writes down what the game already told you once.

The autopilot is a ship tech (Autopilot, tier 1: two spans; Long autopilot, tier 2: four). Set from the log or the chart,
she flies the course a span at a time, stopping at each port only to land; anything that needs the captain (an arrival
event, a fight, a scene) holds the course where it is, and the port then offers to resume it. Numbers: Doc's stand-ins
until Gandor rules them."""
from . import commissions, core, jobs, sector, tech
from . import ship as shipmod

JOURNAL_MAX = 60
AUTO_SPANS = {'autopilot': 4, 'autopilot2': 6}     # SF-43: every ship flies 2 by herself; research takes it further
BASE_SPANS = 2


# ---------------------------------------------------------------- the journal

def note(state, text):
    """One dated line in the voyage journal."""
    j = state.setdefault('Journal', [])
    if j and j[-1] == [state['Day'], text]:
        return
    j.append([state['Day'], text])
    del j[:-JOURNAL_MAX]


# ---------------------------------------------------------------- what the captain owes

def _name(state, sid):
    return sector.get(state, sid)['Name'] if sid else ''


def leads(state):
    """The story's threads the captain has been TOLD about, and where they point (only what a scene already said)."""
    f, day, out = state['Flags'], state['Day'], []
    if 'ending' in f:                                    # GEM-505: the story is told; no more threads to follow
        return out
    if 'boat-survivor-aboard' in f and 'survivor-known' not in f:
        out.append(('The survivor from the lifeboat', None, 'She sleeps in your berth and nobody knows who she is. A doctor '
                    '(Pale or Kindling) or a seat world might; or give it a month.'))
    told = any(x in f for x in ('told-remnant', 'told-sarai', 'told-trust', 'told-nobody'))
    if told and 'orrery-seen' not in f:
        out.append(('Somebody keeps the old instruments', 'S37', 'The Orrery has been asking after ships like yours. From day 84.'))
    # Shakespeare 12-07 18:10 (AAA pass, fifth sitting, BAD 1 and 2: "the log has no leads"): two leads from the tutorial's
    # own scenes, each only what a scene already said. The Shoal is named only if she asked Brandis which corner.
    if any(x in f for x in ('brandis-copied', 'brandis-waiting', 'heard-shoal')) and 'orrery-seen' not in f and 'chart-book-read' not in f:
        out.append(("Somebody corrected the %s's charts by hand, for years" % state['Ship']['Name'], 'S37',
                    'One corner of the Tail%s. Brandis the chart-maker would know more. The Orrery sells the only accurate chart.' % (
                        ': the Shoal' if 'heard-shoal' in f else '')))
    if 'chart-book-read' in f and 'heard-mate' not in f:     # Shakespeare 14:18 BAD 13; Gandor 14:54: the mate leads to Purser Lorne at Anchorhold
        out.append(('The mate who copied the charts, forty-one years ago', _by_name(state, 'Anchorhold'),
                    "A mail packet's mate, in the Orrery's book, with the %s's own registry number. An old Home Fleet purser at Anchorhold "
                    "kept the pay books in those years." % state['Ship']['Name']))     # Doc stand-in for the second sentence: Shakespeare to replace
    if 'heard-mate' in f and 'boat-seen' not in f:           # Gandor 14:54: closes when the Lifeboat comes in
        out.append(('Purser Lorne served with the mate. Listen for a Home Fleet call sign.', None,
                    'A Home Fleet hull, crew of nine, sealed orders, gone forty-one years. Her book is still open at Anchorhold.'))
    if 'old-lien-known' in f and 'lien-seen' not in f and 'lien-to-charter' not in f:
        why = ''                                            # Shakespeare 19:21 BAD 10: the scene fires at a hub from day 84; the lead says why not yet
        if day < 84:
            why = (' The counting hall will not open a closed book for a captain with nothing due. Come back with a payment on the counter.'
                   if sector.here(state)['Name'] == 'Anchorhold' else ' The old books come out when a payment is on the counter, and not before.')
        out.append(('The %s found an old claim on herself that the Trust never wrote down' % state['Ship']['Name'], _by_name(state, 'Anchorhold'),
                    "A Trust office with old books might have it: Anchorhold's counting hall." + why))
    if 'lien-to-charter' in f and 'charter-knows-marigold' not in f:
        out.append(("The %s's old lien" % state['Ship']['Name'], _by_name(state, 'Anchorhold'), "Take the lien papers to the Charter's counter at Anchorhold."))
    if ('has-the-book' in f or 'knows-the-date' in f) and 'turn-seen' not in f:
        out.append(('The date', _by_name(state, 'Anchorhold'), 'Something is due about day 300. Anchorhold will know more from day 150.'))
    # SF-50 (Gandor desk 12-09; Shakespeare's SF-42 journal 18): the two patron chains that send you somewhere put it in the log,
    # only what their opener said (words: Shakespeare, 12-09).
    if 'chain-varn' in f and 'pat-v2' not in f:
        out.append(('Something answering at Redoubt', _by_name(state, 'Redoubt'),
                    "The Varn want a civilian hull to listen in Redoubt's yard: something there answers on the old fleet band. Six weeks, salvage at half."))
    if 'chain-sarai' in f and 'pat-s2' not in f:
        out.append(('A count at Sorrow', _by_name(state, 'Sorrow'),
                    "The readers under Vellum: Sorrow was emptied forty-one years ago so nobody would count the ships going Long. Its lane has been kept closed since. Go and count what is still there."))
    if 'orrery-seen' in f and 'lastlight-seen' not in f and day >= 84:
        from . import game
        far = '' if game.spans_to(state, 'S39') else ' No lane of one reach goes there: she needs a two-span drive for it.'     # C17
        out.append(('A light at the edge', 'S39', 'They spoke of Lastlight at the Orrery: a keeper, and a long way out.' + far))
    out += _patron_steps(state)
    return out


def _patron_steps(state):
    """GEM-505 (review C12): the four patrons' stories went quiet in the log half way through. One lead for every step that
    is waiting, each only what the last scene said (words: Duet's stand-ins, for Quill and Shakespeare to replace)."""
    f, day, out = state['Flags'], state['Day'], []
    ship = state['Ship']['Name']
    hub = _by_name(state, 'Anchorhold')
    if 'counted-sorrow' in f and 'pat-s3' not in f:
        out.append(('The count of Sorrow', _by_name(state, 'Vellum'), 'You have the roll of the fleets that mustered there. The readers under Vellum are waiting for it.'))
    if 'letters-list' in f and 'letters-first' not in f:
        out.append(('Forty-one years of mail', _by_name(state, 'Kettle'), 'The families\' list is aboard, and so are the letters. The first address is a house on Kettle, with a grain tower behind it.'))
    if 'letters-first' in f and 'letters-delivered' not in f:
        out.append(('The last address on the list', _by_name(state, 'Tidewater'), 'One letter is left. A granddaughter on Tidewater, on the stilts.'))
    if 'chain-trust' in f and 'pat-t2' not in f:
        out.append(('A case with the Trust\'s mark on it', _nearest_of(state, ('LL', 'FH')), 'Two old hulls to serve with papers, somewhere the Lowlane or the Free Hands keep a port. They will find you once you are down.'))
    if 'pat-t2' in f and 'trust-t3-skipped' not in f and 'pat-t3' not in f:
        out.append(('The second notice', None, 'The next hull is an escort, and she is moving. Fly your own trade; she will be at a berth beside yours within the week or two.'))
    if ('pat-t3' in f or 'trust-t3-skipped' in f) and 'pat-t4' not in f:
        out.append(('The clerk behind the brass door', _nearest_hub(state) or hub, 'The Trust will want to hear how the papers were served. Any Trust office, at any hub.'))
    if 'chain-wake' in f and 'pat-w2' not in f:
        out.append(('Commander Tresham\'s price', _by_name(state, 'Blacktide'), 'He asked for the mail in the %s\'s forward hold, and he asked you to come and see Blacktide first.' % ship))
    if 'wake-3' in f and 'pat-w4' not in f:
        out.append(('The sacks in the forward hold', _by_name(state, 'Blacktide'), 'Tresham will tell you when and where the fleets come out, for the mail. He is at Blacktide, or at Scuttle. Not today: give it a day at least.'))
    return out


def _nearest_of(state, factions):
    from . import game
    far = sorted((game.spans_to(state, s['Id']) or 99, s['Name'], s['Id']) for s in state['Sector']['Systems']
                 if s.get('Pattern') and s['Faction'] in factions and s['Id'] != state['At'])
    return far[0][2] if far else None


def _nearest_hub(state):
    from . import game
    here = sector.here(state)
    if here.get('Pattern') == 'hub':
        return here['Id']
    far = sorted((game.spans_to(state, s['Id']) or 99, s['Name'], s['Id']) for s in state['Sector']['Systems'] if s.get('Pattern') == 'hub')
    return far[0][2] if far else None


def _by_name(state, name):
    return next((s['Id'] for s in state['Sector']['Systems'] if s['Name'] == name), None)


def entries(state):
    """[(section, title, where id or None, detail)]: everything open, in the order a captain needs it."""
    from . import game, outposts
    ship, out = state['Ship'], []
    if ship.get('Balance', 0) > 0:
        out.append(('THE PAPER', 'The Trust: %s due on day %d' % (shipmod.pay_words(state), state['Due']), None,
                    '%s still owing on the ship. The Trust takes it on the day it falls due, wherever you are, if the marks are aboard.' % core.mk(ship['Balance'])))
    bf = state.get('BookedFor')
    if state.get('Booked') or state.get('BookedIce'):
        who = ', '.join(x for x in ('%d in cabins' % state['Booked'] if state.get('Booked') else '',
                                    '%d on ice' % state['BookedIce'] if state.get('BookedIce') else '') if x)
        out.append(('ABOARD', 'Passengers booked: %s%s' % (who, (' for %s' % _name(state, bf)) if bf else ''), bf,
                    'They board when you lift%s and pay their fares on landing.' % ((' and want %s' % _name(state, bf)) if bf else '')))
    if state.get('Mail'):
        m = state['Mail']
        out.append(('ABOARD', 'Charter mail for %s: %s' % (_name(state, m['To']), core.mk(m['Pay'])), m['To'], 'Paid as you land there. The Charter always pays.'))
    if state.get('MailContract'):
        out.append(('ABOARD', 'The Charter mail contract', None, 'One lot kept for the mail; paid at any post office (%d span%s since the last).'
                    % (state['MailContract']['Spans'], '' if state['MailContract']['Spans'] == 1 else 's')))
    for f in ship.get('Freight', []):
        out.append(('ABOARD', 'Freight: %d lot%s for %s, %s' % (f['Lots'], '' if f['Lots'] == 1 else 's', _name(state, f['To']), core.mk(f['Pay'])), f['To'],
                    "Shipped from %s. Paid on delivery%s." % (_name(state, f.get('From')), '; it is running late' if f.get('Late') else '')))
    if state.get('Letter'):
        lt = state['Letter']
        out.append(('ABOARD', 'A letter for %s: %s' % (_name(state, lt['To']), core.mk(lt['Pay'])), lt['To'], 'Paid on arrival. Somebody wanted it carried by this ship.'))
    for g in state.get('Gigs', []):
        where = g['Place'] if g.get('Phase') != 'back' else g.get('From', g['Place'])
        out.append(('JOBS', jobs.describe(state, g), where, 'Due day %d (%d days from now).%s' % (
            g['Due'], g['Due'] - state['Day'], ' Collected: now take it back to %s.' % _name(state, where) if g.get('Phase') == 'back' else '')))
    if state.get('Job'):
        t = state['Job']
        out.append(('JOBS', 'Commission: %s at %s, due day %d' % (commissions.KINDS[t['Kind']].lower(), _name(state, t['Target']), t['By']), t['Target'],
                    'For %s. Broken, it costs standing with them and the Hands.' % core.group(t['Client'])['Name'] if t.get('Client') else 'A commission.'))
    for title, where, detail in leads(state):
        out.append(('LEADS', title, where, detail))
    from . import uncle
    out += uncle.log(state)                                         # Gandor 12-07 18:39: OWED, a letter to your uncle; then his answer
    tb = state.get('Tech') or {}
    if tb.get('Project'):
        out.append(('YOUR AFFAIRS', 'Research: %s, ready on day %d' % (tech.node(tb['Project']['Id'])['Name'], tb['Project']['Ready']), None, tech.node(tb['Project']['Id'])['Does']))
    for nid in tb.get('Fit', []):
        out.append(('YOUR AFFAIRS', 'To fit: %s' % tech.node(nid)['Name'], None, 'Researched; fitted free at the next yard or hub.'))
    op = outposts.mine(state)
    if op:
        out.append(('YOUR AFFAIRS', 'Your outpost: %s' % op.get('Rock') or _name(state, op.get('At')), op.get('At'), 'Look in on it when you are there.'))
    for i, wid, pay, line in game.letters(state) if sector.here(state).get('Pattern') else []:
        out.append(('ON OFFER HERE', 'A letter for %s, %s' % (_name(state, wid), core.mk(pay)), wid, 'Take it from the port.'))
    return out


def lines(state):
    out = ["THE CAPTAIN'S LOG. Day %d, at %s." % (state['Day'], sector.here(state)['Name'])]
    e = entries(state)
    if not e:
        out += ['', '  Nothing owed, nothing promised. A rare thing.']
    sec = None
    for i, (s, title, where, _) in enumerate(e):
        if s != sec:
            out += ['', s + ':']
            sec = s
        out.append('  %2d. %s%s' % (i + 1, title, _away(state, where)))
    j = state.get('Journal', [])
    if j:
        out += ['', 'THE JOURNAL (the last ten):'] + ['  Day %3d  %s' % (d, t) for d, t in j[-10:]]
    a = state.get('Auto')
    if a:
        out += ['', 'AUTOPILOT: course for %s, %s.' % (_name(state, a['To']), 'held here: resume it from the port' if a.get('Held') else 'engaged')]
    return out


def _away(state, where):
    if not where:
        return ''
    if where == state['At']:
        return '   [here]'
    from . import game
    n = game.spans_to(state, where)
    return '   [%s]' % ('%d span%s' % (n, '' if n == 1 else 's') if n is not None else 'beyond your span')


def options(state):
    o = []
    for i, (s, title, where, _) in enumerate(entries(state)):
        o.append(('Open %d: %s' % (i + 1, title[:60]), 'logsee:%d' % i))
    return o + [('Back to the ship.', 'sub:')]


def item_lines(state):
    e = entries(state)
    i = state.get('LogSee', 0)
    if not 0 <= i < len(e):
        return ["THE CAPTAIN'S LOG.", '', '  That page is closed now.']
    s, title, where, detail = e[i]
    out = ["THE CAPTAIN'S LOG: %s." % s.lower(), '', '  ' + title + '.', '  ' + detail]
    if where:
        w = sector.get(state, where)
        out += ['', '  %s: %s, %s. Law %d, danger %d.%s' % (w['Name'], core.group(w['Faction'])['Name'],
                                                          ('%s port' % w['Pattern']) if w['Pattern'] else 'no port', w['Law'], w['Danger'],
                                                          '' if where in state['Seen'] else ' You have not been there.'),
                '  You are here.' if where == state['At'] else '  ' + (_away(state, where).strip(' []') or 'here').capitalize() + ' from here.']
    return out


def item_options(state):
    e = entries(state)
    i = state.get('LogSee', 0)
    o = []
    if 0 <= i < len(e) and e[i][2] and e[i][2] != state['At']:
        o += course_options(state, e[i][2])
    return o + [('Back to the log.', 'sub:log'), ('Back to the ship.', 'sub:')]


# ---------------------------------------------------------------- the autopilot

def reach_spans(state):
    """How many spans the autopilot will fly, 0 without one."""
    return max([n for k, n in AUTO_SPANS.items() if tech.has(state, k)] or [BASE_SPANS])


def route(state, target):
    """The shortest course to target at the ship's span, preferring stops with a port: [hop ids] or None."""
    span, start = int(state['Ship']['Span']), state['At']
    if target == start:
        return []
    prev, edge = {start: None}, [start]
    while edge and target not in prev:
        nxt = []
        for i in edge:
            near = []
            for k in range(1, span + 1):
                near += sector.get(state, i)['Reach'].get(str(k), [])
            for j in sorted(set(near), key=lambda j: (not sector.get(state, j)['Pattern'], j)):
                if j not in prev:
                    prev[j] = i
                    nxt.append(j)
        edge = nxt
    if target not in prev:
        return None
    path = [target]
    while prev[path[-1]] != start:
        path.append(prev[path[-1]])
    return list(reversed(path))


def course_options(state, target):
    """From the log or the chart: a span now, or the autopilot, or why not."""
    from . import travel
    r = route(state, target)
    name = _name(state, target)
    if r is None:
        return [('(%s is beyond your span from here.)' % name, 'sub:log')]
    if len(r) == 1:
        return [('Go Long for %s.' % name, 'go:' + target)]
    cap = reach_spans(state)
    if not cap:
        return [('(%s is %d spans: plan it on the chart a span at a time, or research an autopilot.)' % (name, len(r)), 'sub:chart')]
    if len(r) > cap:
        return [('Autopilot %d spans toward %s (it is %d; she stops at %s).' % (cap, name, len(r), _name(state, r[cap - 1])), 'auto:' + target)]
    return [('Autopilot to %s: %d spans, by %s. (%d fuel)' % (name, len(r), ', '.join(_name(state, h) for h in r[:-1]), len(r)), 'auto:' + target)]


def engage(state, target):
    from . import travel
    r = route(state, target)
    if not r or not reach_spans(state):
        return
    r = r[:reach_spans(state)]
    if state['Ship']['Fuel'] < len(r):
        state['Out'].append('%s> Not enough in the tanks for %d spans. Fuel first, Captain.' % (state['Ship']['Name'], len(r)))
        return
    state['Auto'] = {'To': r[-1], 'Route': r}
    state['Out'].append('%s> Course laid in for %s: %s. I will wake you if anything needs you.' % (
        state['Ship']['Name'], _name(state, r[-1]), ' > '.join(_name(state, h) for h in r)))
    note(state, 'Autopilot set for %s.' % _name(state, r[-1]))
    _hop(state)


def _hop(state):
    from . import travel
    a = state['Auto']
    nxt = a['Route'].pop(0)
    state['Sub'] = ''
    travel.depart(state, nxt)


def after(state):
    """Called after every command: if she is on a course and sits calm in port, she lifts for the next stop."""
    a = state.get('Auto')
    if not a:
        return
    if state['Screen'] in ('scene', 'over'):
        a['Held'] = True                       # a scene is the captain's: the course waits for her word
        return
    if state['Screen'] != 'port':
        return                                 # an arrival event or a fight: she answers it, then the course goes on
    if state['At'] == a['To'] or not a['Route']:
        state['Auto'] = None
        state['Out'].append('%s> Autopilot: we are at %s. She is yours, Captain.' % (state['Ship']['Name'], sector.here(state)['Name']))
        return
    if a.get('Held') or state.get('Sub') or state.get('Pending'):
        return
    from . import travel
    why = travel.can_go(state, a['Route'][0])
    if why:
        a['Held'] = True
        state['Out'].append('%s> Autopilot holds here: %s' % (state['Ship']['Name'], why))
        return
    state['Out'].append('')
    state['Out'].append('%s> Autopilot: on to %s.' % (state['Ship']['Name'], _name(state, a['Route'][0])))
    _hop(state)


def port_options(state):
    a = state.get('Auto')
    if not a or not a.get('Held'):
        return []
    return [('Resume the autopilot for %s.' % _name(state, a['To']), 'auto:resume'), ('Take her off the autopilot.', 'auto:off')]


def act(state, arg):
    if arg == 'off':
        state['Auto'] = None
        state['Out'].append('%s> Autopilot off. Your ship, Captain.' % state['Ship']['Name'])
    elif arg == 'resume' and state.get('Auto'):
        a = state['Auto']
        a['Held'] = False
        r = route(state, a['To'])
        if not r:
            state['Auto'] = None
            return
        a['Route'] = r
        _hop(state)
    else:
        engage(state, arg)


# ---------------------------------------------------------------- where to go (SF-43, owner 16:20: "recommendations to go
# certain places based on my hold and cabins")

def _known_pay(state, sid, g):
    """What a port pays for a lot of g, if the captain has seen it (the Ledger), else None."""
    from . import ledger
    p = ledger.book(state)['Ports'].get(sid)
    if p and p['Goods'].get(g) and p['Goods'][g][1]:
        return p['Goods'][g][1], p['Day'], bool(p.get('Sheet'))   # SF-80: a broker's sheet is not a board you saw
    return None


def advice(state, far=4):
    """Plain advice from what the game already knows: sell here first, the best known buyer of each good you carry,
    the places your log points to, and what cabins earn. [(line, target id or None)]."""
    from . import game, trade
    here, ship, out = sector.here(state), state['Ship'], []
    for g, n in sorted((ship.get('Cargo') or {}).items()):
        if not n:
            continue
        nm = trade.name(g).lower()
        if here.get('Pattern') and trade.can_sell(state, here, g):
            k = trade.can_sell(state, here, g)
            take, cost = trade.take_of(state, here, g, k), state.get('Paid', {}).get(g, 0) * k
            if take > cost:
                out.append(('Sell your %s HERE: %s buys it now, %d lot%s for %s, %s more than you paid.' % (
                    nm, here['Name'], k, '' if k == 1 else 's', core.mk(take), core.mk(take - cost)), None))
                continue
            out.append(('%s: %s would buy it back for %s, %s LESS than you paid. Carry it to a port that wants it:' % (
                trade.name(g), here['Name'], core.mk(take), core.mk(cost - take)), None))     # SF-48 (owner 18:02): no false loop
        best = []
        for s2 in state['Sector']['Systems']:
            if s2['Id'] == here['Id'] or not trade.buys(s2, g):
                continue
            n2 = game.spans_to(state, s2['Id'])
            if not n2 or n2 > far:
                continue
            seen = _known_pay(state, s2['Id'], g)
            best.append((-(seen[0] if seen else 0), n2, s2['Pattern'] != 'market', s2['Name'], s2['Id'], seen, s2['Pattern']))
        best.sort()
        for _, n2, _, name, sid, seen, pat in best[:2]:
            out.append(('%d %s: %s (%s, %d span%s)%s.' % (n, nm, name, pat, n2, '' if n2 == 1 else 's',
                        ((', paid %s a lot on a broker\'s sheet you read on day %d' if seen[2] else ', paid %s a lot when you saw it on day %d')
                         % (core.mk(seen[0]), seen[1])) if seen else ', price not yet seen'), sid))
    free = max(0, ship['Cabins'] - 1 - len(ship.get('Crew', [])))
    if free:
        out.append(('Cabins: %d free. Fares are paid at your next landing, wherever it is; ports with a higher Law book more '
                    'passengers (here: Law %d).' % (free, here.get('Law', 0)), None))
    seen_w = set()
    for sec, title, w, _ in entries(state):
        if w and w != state['At'] and w not in seen_w and sec in ('ABOARD', 'JOBS', 'LEADS'):
            seen_w.add(w)
            out.append(('Your log: %s%s.' % (title, _away(state, w)), w))
    return out
