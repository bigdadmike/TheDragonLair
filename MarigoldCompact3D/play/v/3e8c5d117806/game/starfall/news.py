"""news.py - THE PAPERS and THE TICKER (owner 18:03 "we need a galactic new channel and a ticker like SH2"; 18:05 "each port
should add its goods to the ticker when in port"; 18:06 "top prices for goods in ticker too, and what port"; Doc 18:08,
18:10, 18:11; Gandor RULINGS 18:15 items 2 and 3; Shakespeare's papers-and-port-cards.md part 1, 5d691984). Ported in
shape from SH2's news.py (Meridian's papers) and its ticker; NetRunner 2026-12-02. Words: data/papers.json.

THE PAPERS. Seven, by faction: the Charter Gazette, the Line Holds (Varn), the Barge (Halden), the Greyline Bulletin (the
Trust), the Vellum Record (Sarai), the Low Word (the lowlane and the havens) and the Bell (the Exchange). The same event is
headed in each paper's voice. v1 prints what the game already makes:
  a RAID (pirates fought at an arrival): the Gazette, the paper of the system's own flag, and the Low Word;
  a RIVAL CREW on a pair (the dock talk the rivals already make): the Low Word;
  THE BELL: the six houses' moves and dividends at each settlement (the exchange's own lines).
  The Gazette's last line is always "FLEET NOTICES: No further news."
THE TOP PRICES (Gandor 18:15 item 3, OPTION B): "ORE best: Slag 2,140 (day 14)" comes from the papers: two to five days
late, and one line in six off by up to 10% (a slanted paper). Prices she has SEEN herself come from the Ledger and are
marked "seen". The Broker's Network tech (s3, when it is built) makes the papers' prices fresh and true (NETWORK below).
THE TICKER is Doc's SF-53 line in the title row (ledger.ticker); this adds its items (ticker_items): in port, the port's
own goods first (buy, sell, stock); the best prices seen (Doc's), then the papers' for the goods not seen; the houses,
fuel, the rich pair nobody works, and the latest headline. Clicking it opens the papers.
THE EVENTS THAT MOVE A PRICE (Gandor 18:15 item 2: shortage, glut, boom, strike, plague, raid) are shocks.py; the Bell and
the port's own paper report each one, and the ticker carries those still running.
Everything is picked by a hash of the seed and the day; the dice stream is untouched."""
import zlib

from . import core, sector, trade

KEEP = 120
LATE = (2, 5)              # the papers' prices are two to five days old (18:15 3)
SLANT_IN, SLANT_PCT = 6, 10
NETWORK = 'network'        # the Broker's Network tech id, if the tree has it


def rules():
    try:
        return core.by_file('papers.json')
    except (OSError, ValueError):
        return {'Order': [], 'Papers': {}}


def _hash(state, *parts):
    return zlib.crc32((':'.join([str(state.get('Seed', 0))] + [str(p) for p in parts])).encode('utf-8'))


def stories(state):
    return state.setdefault('Papers', [])


def post(state, paper, head):
    if not head:
        return
    box = stories(state)
    box.append([int(state.get('Day', 0)), paper, str(head)])
    del box[:-KEEP]


def _fill(text, **kw):
    for k, v in kw.items():
        text = text.replace('{%s}' % k, str(v))
    return text


def paper_of(group):
    for pid, p in rules()['Papers'].items():
        if p.get('Group') and p['Group'] == group:
            return pid
    return None


def raid(state, where, who, n):
    """Pirates fought at an arrival: the Gazette, the system's own paper, and the Low Word."""
    ps = rules()['Papers']
    sys_ = sector.get(state, where) if isinstance(where, str) else where
    name = sys_['Name'] if sys_ else str(where)
    done = set()
    for pid in ['gazette', paper_of(sys_.get('Faction')) if sys_ else None, 'lowword']:
        if pid and pid not in done and pid in ps and ps[pid].get('Raid'):
            done.add(pid)
            post(state, pid, _fill(ps[pid]['Raid'], where=name if pid != 'line' else name.upper(), who=who, n=core.mk(n)))
    if sys_ and sys_.get('Pattern'):
        from . import shocks                              # Gandor 18:15 2: a raid on a port: stock -25%, prices +10%, 7 days
        shocks.start(state, sys_, 'raid', report=False)


def rival(state, who, where):
    p = rules()['Papers'].get('lowword') or {}
    if p.get('Rival'):
        post(state, 'lowword', _fill(p['Rival'], who=who, where=where))


def bell(state, lines):
    for line in lines:
        post(state, 'bell', line)


def latest(state):
    box = stories(state)
    return box[-1][2] if box else ''


def quiet(state, pid):
    """A paper with no news this fortnight prints one of its six standing items (Shakespeare's papers-quiet-columns.md):
    the next in its own order each fortnight, so none repeats until all six are seen. {port} is a port its power holds."""
    items = (rules().get('Quiet') or {}).get(pid) or []
    if not items:
        return ''
    text = items[(int(state.get('Day', 0)) // 14 + _hash(state, 'quiet', pid)) % len(items)]
    if '{port}' in text:
        group = rules()['Papers'].get(pid, {}).get('Group')
        mine = [s['Name'] for s in (state.get('Sector') or {}).get('Systems', []) if s.get('Pattern') and (s.get('Faction') == group or not group)]
        mine = mine or [s['Name'] for s in (state.get('Sector') or {}).get('Systems', []) if s.get('Pattern')] or ['the port']
        text = text.replace('{port}', mine[_hash(state, 'quietport', pid, int(state.get('Day', 0)) // 14) % len(mine)])
    return text


def paper_lines(state, days=14):
    """Every paper: its name and masthead, then its heads from the last days, newest first."""
    r = rules()
    today = int(state.get('Day', 0))
    out = ['THE PAPERS OF THE TAIL. Day %d.' % today, '']
    for pid in r.get('Order', []):
        p = r['Papers'][pid]
        out.append(p['Name'].upper() + (' - ' + p['Masthead'] if p.get('Masthead') else ' - (no masthead: it is folded and passed on)'))
        got = [s for s in stories(state) if s[1] == pid and int(s[0]) > today - days]
        for d, _, head in reversed(got[-8:]):
            out.append('  day %d  %s' % (int(d), head))
        if pid == 'bell':
            out += ['  ' + t for t in top_prices(state)]
        if not got:                                            # Shakespeare 12-07: a paper is never blank
            item = quiet(state, pid)
            if item:
                out.append('  ' + item)
            elif pid != 'bell':
                out.append('  (nothing this fortnight)')
        if p.get('Last'):
            out.append('  ' + p['Last'])
        out.append('')
    return out


def _network(state):
    try:
        from . import tech
        return tech.has(state, NETWORK)
    except Exception:
        return False


def top_prices(state):
    """For each bulk good, the best price paid for it in the Tail and where: from the papers (two to five days late, one
    line in six slanted by up to 10%) or, if she saw it herself, from her ledger ("seen")."""
    if not state.get('Sector'):
        return []
    today = int(state.get('Day', 0))
    seen = {}
    try:
        from . import ledger
        for sid, rec in ledger.book(state)['Ports'].items():
            for gid, (_, pays, _) in rec['Goods'].items():
                if pays and (gid not in seen or pays > seen[gid][0]):
                    seen[gid] = (pays, sid, int(rec['Day']))
    except Exception:
        pass
    out = []
    fresh = _network(state)
    for gid in trade.GOODS:
        best = None
        for s in state['Sector']['Systems']:
            if s.get('Pattern') and s.get('Port') and gid in s['Port'] and trade.buys(s, gid):
                p = trade.sell_price({}, s, gid)
                if best is None or p > best[0]:
                    best = (p, s)
        if best is None:
            continue
        price, s = best
        late = 0 if fresh else LATE[0] + _hash(state, 'late', gid, today) % (LATE[1] - LATE[0] + 1)
        if not fresh and _hash(state, 'slant', gid, today) % SLANT_IN == 0:
            off = 1 + _hash(state, 'off', gid, today) % SLANT_PCT
            price = price * (100 + off if _hash(state, 'side', gid, today) % 2 else 100 - off) // 100
        line = '%s best: %s %s (day %d)' % (trade.name(gid).upper(), s['Name'], core.mk(price), max(1, today - late))
        if gid in seen and seen[gid][0] >= price:
            p, sid, d = seen[gid]
            line = '%s best: %s %s (seen, day %d)' % (trade.name(gid).upper(), sector.get(state, sid)['Name'], core.mk(p), d)
        out.append(line)
    return out


def ticker_items(state, seen=None):
    """The ticker's items for Doc's SF-53 ticker (ledger.ticker calls this): in port, this port's goods first (owner
    18:05); then the best prices she has SEEN (Doc's, from the ledger); then the papers' best prices for the goods she
    has not seen (Gandor 18:15 3, option B); the houses, fuel, the rich pair nobody works, and the latest headline."""
    if not state or not state.get('Ship') or not state.get('Sector'):
        return list(seen or [])
    parts = []
    here = sector.here(state)
    if state.get('Screen') == 'port' and here.get('Pattern') and here.get('Port'):
        for gid in trade.GOODS:
            p = here['Port'].get(gid)
            if not p:
                continue
            bits = []
            if trade.sells(here, gid):
                bits.append('buy %s' % '{:,}'.format(trade.buy_price(state, here, gid)))
            if trade.buys(here, gid):
                bits.append('sell %s' % '{:,}'.format(trade.sell_price(state, here, gid)))
            if bits:
                parts.append('%s HERE %s stock %d' % (trade.name(gid).upper(), ' '.join(bits), int(p.get('Stock', 0))))
    try:
        from . import shocks                              # Gandor 18:15 2: the events that are moving prices now
        parts += shocks.ticker_items(state)
    except Exception:
        pass
    seen = list(seen or [])
    parts += seen
    have = {l.split(' ', 1)[0] for l in seen}
    parts += [l for l in top_prices(state) if l.split(' ', 1)[0] not in have and '(seen' not in l]
    try:
        from . import exchange
        ex = exchange.ensure(state)
        for h in exchange.houses():
            last = ex['Last'].get(h['Id'])
            parts.append('%s %.1f%s' % (h['Name'].upper(), ex['Prices'][h['Id']], '' if not last else (' %+.1f%%' % last[1])))
    except Exception:
        pass
    from . import ship as shipmod
    parts.append('FUEL %s a span' % '{:,}'.format(shipmod.span_fuel_cost(state['Ship'])))
    try:
        from . import rivals
        pair = rivals.open_pair(state)
        if pair:
            parts.append('%s - %s: rich, no crew on it' % pair)
    except Exception:
        pass
    head = latest(state)
    if head:
        parts.append(head)
    return parts


def ticker(state):
    """The whole line, as one string (for tests and the papers window)."""
    from . import ledger
    return '     |     '.join(ledger.ticker(state))
