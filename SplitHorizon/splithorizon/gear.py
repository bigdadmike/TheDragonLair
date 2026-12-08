"""gear.py - the things you have installed or carry, and the dealers who sell them (NetRunner N11, 2026-11-30).

Dexter's 60 effect items (data/gear.json, his X7 table, kept as he filed it) under Gandor's ruling G6
(data/gear_ruled.json). One sentence governs it: a thing on the shelf promises only what the engine will keep.

A row of an item is one of:
  P  a perks.value key the game already asks for (StopPct, ClinicPct, ...): perks._sources has a third source, this
  R  a run number chrome.run_mods already sums from plugins (Breaker, Stealth, Integrity, Trace, Reveal, Auto, Scan)
  S  a skill chip in chrome's own shape: bought here, socketed with chrome socket, burns a charge a job
  U  a one-shot, used on the board between runs (gear use <id>): DeckIntegrity (the next run only), Heat, Xp
  G  crew gear (Hit, Guard): a crew Gun buys it from their own wallet, as they buy the rest of their gear
  H  waits for a hook that is not built; W waits for something SH2 does not have
An item is READY, and on a shelf, when every H row's hook is in gear_ruled.json HooksBuilt and it is not Held.
What counts, when:
  cyberware and wetware   from the day they are installed (one to a body slot; humanity is paid once)
  gadgets                 while you carry them
  a skill chip            its S row and its other rows while it sits in a processor socket with a charge left
  a consumable            when used; then it is gone
  weapons and armour      for a crew Gun who has bought one; for you only once the YouGear hook is in
state['Gear'] = {item id: how many}. Money moves through journal.add_credits, humanity through journal.add_humanity.
No dice anywhere in here."""
import json
import os

from . import factions, journal

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RUN_KEYS = ('Breaker', 'Stealth', 'Integrity', 'Trace', 'Reveal', 'Auto', 'Scan')
BODY = ('cyberware', 'wetware')
CARRIED = ('gadgets', 'consumables', 'weapons and armour')
BACK_ROOM = 60


def _read(name):
    try:
        with open(os.path.join(HERE, 'data', name), encoding='utf-8') as handle:
            got = json.load(handle)
        return got if isinstance(got, dict) else {}
    except (OSError, ValueError):
        return {}


def book(content):
    """The table and the ruling, read once. A missing file is an empty shop: nothing sold, nothing counted."""
    if 'Gear' not in content:
        table, ruled = _read('gear.json'), _read('gear_ruled.json')
        items = {}
        built = [str(h) for h in ruled.get('HooksBuilt', [])]
        for row in table.get('Items', []):
            if isinstance(row, dict) and row.get('Id'):
                drawback = (ruled.get('Drawback') or {}).get(row['Id'], row.get('Drawback', ''))
                for hook, words in (ruled.get('SaidOnlyWhenBuilt') or {}).items():      # a drawback the engine does not keep is not said (G6)
                    if hook not in built:
                        drawback = ' '.join(drawback.replace(words, '').split())
                items[str(row['Id'])] = dict(row, Reads=(ruled.get('Reads') or {}).get(row['Id'], row.get('Reads', '')), Drawback=drawback,
                                             Sh2=(ruled.get('Sh2Rows') or {}).get(row['Id'], row.get('Sh2', [])))   # SH2-29: a ruled row set
        content['Gear'] = {'Items': items, 'Dealers': {d['Id']: d for d in table.get('Dealers', []) if isinstance(d, dict) and d.get('Id')},
                           'Districts': list(table.get('Districts', [])), 'HooksBuilt': [str(h) for h in ruled.get('HooksBuilt', [])],
                           'SellHalfBuilt': ruled.get('SellHalfBuilt') is True, 'Held': [str(h) for h in ruled.get('Held', [])],
                           'RunUse': {str(k): dict(v) for k, v in (ruled.get('RunUse') or {}).items() if isinstance(v, dict)},
                           'DealerPct': {str(k): dict(v) for k, v in (ruled.get('DealerPct') or {}).items() if isinstance(v, dict)},
                           'DealerTrust': {str(k): dict(v) for k, v in (ruled.get('DealerTrust') or {}).items() if isinstance(v, dict)},
                           'RunPerk': {str(k): str(v) for k, v in (ruled.get('RunPerk') or {}).items()}}
    return content['Gear']


def item(content, item_id):
    return book(content)['Items'].get(str(item_id or '').strip().lower())


def find(content, text):
    """An item by id or by name (any case; the start of the name will do when only one item starts so)."""
    text = str(text or '').strip().lower()
    items = book(content)['Items']
    if text in items:
        return items[text]
    named = [i for i in items.values() if i['Name'].lower() == text] or [i for i in items.values() if text and i['Name'].lower().startswith(text)]
    return named[0] if len(named) == 1 else None


def live_rows(content, it):
    """The rows of an item the engine keeps today: not W, and an H row only when its hook is built."""
    built = book(content)['HooksBuilt']
    return [r for r in it.get('Sh2', []) if r.get('Kind') in ('P', 'R', 'S', 'U', 'G') or (r.get('Kind') == 'H' and r.get('Key') in built)]


def ready(content, it):
    """On a shelf: not held, something in it works, and (unless half-built things are sold) no row waits on a hook."""
    b = book(content)
    if it['Id'] in b['Held'] or not live_rows(content, it):
        return False
    waiting = [r for r in it.get('Sh2', []) if r.get('Kind') == 'H' and r.get('Key') not in b['HooksBuilt']]
    return not waiting or b['SellHalfBuilt']


def for_you(content, it):
    """Sold to the player: ready, and not a weapon or armour until the player's own gear counts (YouGear)."""
    if not ready(content, it):
        return False
    only_g = all(r.get('Kind') == 'G' for r in live_rows(content, it))
    return not only_g or 'YouGear' in book(content)['HooksBuilt']


# ---------------------------------------------------------------- what you have

def have(state):
    return state.setdefault('Gear', {})


def count(state, item_id):
    return int(have(state).get(item_id, 0))


def _chip_live(state, content, item_id):
    from . import chrome
    return any(rec['Id'] == item_id for rec, _ in chrome.socketed_chips(state, content))


def counting(state, content):
    """The items whose rows count right now."""
    out = []
    for item_id, n in sorted(have(state).items()):
        it = item(content, item_id)
        if it is None or int(n) <= 0 or it['Kind'] == 'consumables':
            continue
        out.append(it)
    from . import chrome
    for rec, _ in chrome.socketed_chips(state, content):
        it = item(content, rec['Id'])
        if it is not None:
            out.append(it)
    return out


def perk_rows(state, content):
    """{perks key: total} from the P rows of what counts now: the third source perks adds up."""
    total = {}
    for it in counting(state, content):
        for r in live_rows(content, it):
            if r['Kind'] == 'P':
                total[r['Key']] = total.get(r['Key'], 0) + int(r['Value'])
    return total


def is_hot(it):
    """Hot gear: the thirteen rows whose drawback says it (gear.json's own words; gear_ruled SaidOnlyWhenBuilt HotScan)."""
    words = ((_read('gear_ruled.json').get('SaidOnlyWhenBuilt') or {}).get('HotScan') or 'Hot: counts against you when scanned.')
    return words in str(it.get('Drawback', ''))


def hot_count(state, content):
    """SH2-29, the HotScan hook (Gandor 11-30 21:13): (hot items you carry, how many of them your gear hides)."""
    hot = 0
    for item_id, n in have(state).items():
        it = item(content, item_id)
        if it is not None and is_hot(it) and int(n) > 0:
            hot += int(n)
    hidden = sum(int(r['Value']) for it in counting(state, content) for r in live_rows(content, it) if r['Kind'] == 'H' and r['Key'] == 'HotHide')
    return hot, hidden


def run_rows(state, content):
    """{run key: total} from the R rows of what counts now, for chrome.run_mods; and a patch used for the next run."""
    total = {k: int(v) for k, v in (state.get('GearNext') or {}).items() if k in RUN_KEYS}
    for it in counting(state, content):
        for r in live_rows(content, it):
            if r['Kind'] == 'R' and r['Key'] in RUN_KEYS:
                total[r['Key']] = total.get(r['Key'], 0) + int(r['Value'])
    return total


def _perks_of(content, it):
    return [str(r['Value']) for r in live_rows(content, it) if r['Kind'] == 'H' and r['Key'] == 'RunPerk']


def run_perks(state, content):
    """The run perks your gear gives (the RunPerk hook): names the run already knows ('reflex', 'buffer')."""
    out = []
    for it in counting(state, content):
        out += [p for p in _perks_of(content, it) if p not in out]
    return out


def perk_held(state, content, it):
    """True when this thing would give a run perk the body already has, from an implant or from other gear. One
    body has one reflex (Gandor 2026-12-01): it is not sold a second time."""
    mine = run_perks(state, content) if not count(state, it['Id']) else []
    implants = book(content).get('RunPerk') or {}
    return any(p in mine or implants.get(p) in state.get('Implants', []) for p in _perks_of(content, it))


def implant_held(state, content, implant_id):
    """The same from the ripperdoc's side: True when your gear already gives the perk this implant gives."""
    perk = next((p for p, i in (book(content).get('RunPerk') or {}).items() if i == implant_id), None)
    return perk is not None and perk in run_perks(state, content)


def memory_sources(state, content):
    """deck.sources' rows for the memory your gear adds (the DeckMemory hook): one for each thing that counts now."""
    out = []
    for it in counting(state, content):
        n = sum(int(r['Value']) for r in live_rows(content, it) if r['Kind'] == 'H' and r['Key'] == 'DeckMemory')
        if n:
            out.append({'Source': str(it['Name']), 'Value': n, 'Broken': False})
    return out


def _ticks(n):
    return '%d tick%s' % (n, '' if n == 1 else 's')


def _spend(state, it):
    """One of a thing is used up."""
    have(state)[it['Id']] = count(state, it['Id']) - 1
    if have(state)[it['Id']] <= 0:
        del have(state)[it['Id']]


def extra_sockets(state, content):
    """Processor sockets your gear adds (the ChipSocket hook): the Second jack's prism socket."""
    return sum(int(r['Value']) for it in counting(state, content) for r in live_rows(content, it) if r['Kind'] == 'H' and r['Key'] == 'ChipSocket')


def flatline_spared(state, content):
    """True when something you have installed lets a flatline cost no humanity (the FlatlineNoHumanity hook)."""
    return any(r['Kind'] == 'H' and r['Key'] == 'FlatlineNoHumanity' for it in counting(state, content) for r in live_rows(content, it))


def humanity_weekly(state, content):
    """Humanity your installed gear gives back each day you run a job (the HumanityWeekly hook; Gandor 12-02 09:54: "+1
    humanity EACH DAY YOU RUN while it is installed, never above 100. Rest heals the days off; the marrow heals the
    working days.")."""
    return sum(int(r['Value']) for it in counting(state, content) for r in live_rows(content, it) if r['Kind'] == 'H' and r['Key'] == 'HumanityWeekly')


def getaway_retries(state, content):
    """How many missed getaway legs your gear lets you drive again (the GetawayRetry hook): the Drone leash's one."""
    return sum(int(r['Value']) for it in counting(state, content) for r in live_rows(content, it) if r['Kind'] == 'H' and r['Key'] == 'GetawayRetry')


def run_day(state, content):
    """A job was run today: the marrow's humanity, once a day. Returns lines."""
    back = humanity_weekly(state, content)
    if not back or int(state.get('GearMarrowDay', -1)) == int(state['Day']) or int(state['Humanity']) >= 100:
        return []
    state['GearMarrowDay'] = int(state['Day'])
    from . import journal
    got = journal.add_humanity(state, back, 'the marrow, a working day')
    return ['The marrow takes the edge off the work. Humanity +%d: %d of 100.' % (got, int(state['Humanity']))]


def does_nothing_for(state, content, it):
    """True for a thing that would do nothing for this runner, so it is not on their shelf (Gandor 12-02 09:54, N27): the
    fan, until you own a program with a cooldown of 1 or more. Once you have it, it stays yours."""
    if count(state, it['Id']) or not any(r['Kind'] == 'H' and r['Key'] == 'Cooldown' for r in live_rows(content, it)):
        return False
    owned = set(state['Deck']['Owned'])
    return not any(int(p.get('Cooldown', 0)) >= 1 for p in content['Programs'] if p['Id'] in owned)


def fan_ticks(state, content):
    """The cooldown your gear takes off one chosen program (the Cooldown hook): the fan's -1, or 0."""
    return sum(int(r['Value']) for it in counting(state, content) for r in live_rows(content, it) if r['Kind'] == 'H' and r['Key'] == 'Cooldown')


def tune(state, content, text):
    """`gear tune <program>`: which one program the fan cools. Between runs only (the board's command)."""
    if not fan_ticks(state, content):
        return ['! nothing you have can be tuned to a program.']
    from . import console
    program = console.find_program(content['Programs'], text) if text else None
    if program is None or program['Id'] not in state['Deck']['Owned']:
        return ['? tune it to which of your programs? gear tune <program>']
    state['GearTuned'] = program['Id']
    return ['The fan is tuned to %s: its cooldown %d tick shorter on every run (never below 0).' % (program['Name'], -fan_ticks(state, content))]


def tuned_name(state, content):
    record = next((p for p in content['Programs'] if p['Id'] == state.get('GearTuned')), None)
    return record['Name'] if record else ''


def first_ticks(state, content):
    """What the first action of your next run costs more or less (the FirstTicks hook): what you have installed or
    carry that says so, and a one-shot taken for the next run."""
    total = int((state.get('GearNext') or {}).get('FirstTicks', 0) or 0)
    for it in counting(state, content):
        for r in live_rows(content, it):
            if r['Kind'] == 'H' and r['Key'] == 'FirstTicks':
                total += int(r['Value'])
    return total


def chip_records(content):
    """The ready skill chips, in chrome.skill_chips' own shape, marked Dealer so the Chip Den does not list them."""
    skills = {s['Id']: s for s in content.get('Skills', [])}
    out = []
    for it in book(content)['Items'].values():
        row = next((r for r in it.get('Sh2', []) if r.get('Kind') == 'S'), None)
        if row is None or not ready(content, it):
            continue
        name = skills.get(row['Key'], {}).get('Name', row['Key'])
        out.append({'Id': it['Id'], 'Name': it['Name'], 'Colour': row.get('Colour', ''), 'Skill': row['Key'], 'Ranks': int(row['Value']), 'Charges': int(row.get('Charges', 0)),
                    'Price': int(it['Price']), 'Kind': 'skill', 'Dealer': True,
                    'What': '+%d %s while socketed; %d charges (a charge burns each job you take).' % (int(row['Value']), name, int(row.get('Charges', 0)))})
    return out


def crew_gear(content, cls):
    """Weapons and armour as crew gear for a Gun (Hit, Guard), in crewlife's own shape, after the gear the class has."""
    if cls != 'Gun':
        return []
    out = []
    for it in sorted(book(content)['Items'].values(), key=lambda i: (int(i['Price']), i['Id'])):
        rows = [r for r in live_rows(content, it) if r['Kind'] == 'G']
        if not rows or not ready(content, it):
            continue
        rec = {'Id': it['Id'], 'Name': it['Name'], 'Price': int(it['Price']), 'What': _said(it)}
        for r in rows:
            rec[r['Key']] = rec.get(r['Key'], 0) + int(r['Value'])
        out.append(rec)
    return out


def you_gear(state, content, what):
    """The player's own weapon and armour in a fight: the best Hit and the best Guard carried, not the sum. 0 until
    the YouGear hook is built (gear_ruled.json HooksBuilt): the fight's numbers are Doc's."""
    if 'YouGear' not in book(content)['HooksBuilt']:
        return 0
    key = {'hit': 'Hit', 'guard': 'Guard'}.get(what)
    values = [int(r['Value']) for it in counting(state, content) for r in live_rows(content, it) if r['Kind'] == 'G' and r['Key'] == key]
    if not values:
        return 0
    return max(values) if key == 'Hit' else min(values)


# ---------------------------------------------------------------- the dealers

def trust(state, faction):
    return int((state.get('Standing') or {}).get(faction, 0))


def trust_gear(state, content, dealer_id):
    """What your gear adds to one dealer's trust in you (the DealerTrust hook): a thing carried that works in that
    dealer's district, and what a one-shot gave you with that dealer for good."""
    dealer = book(content)['Dealers'].get(dealer_id)
    if dealer is None:
        return 0                                             # a quartermaster goes by rank; a gift to a dealer is not rank
    total = int((state.get('GearTrust') or {}).get(dealer_id, 0) or 0)
    ruled = book(content).get('DealerTrust') or {}
    for mine in counting(state, content):
        for r in live_rows(content, mine):
            if r['Kind'] == 'H' and r['Key'] == 'DealerTrust' and ruled.get(mine['Id'], {}).get('District') == dealer['District']:
                total += int(r['Value'])
    return total


def dealer_pct(state, content, faction, dealer_id=''):
    """The percent your gear takes off (or puts on) a price at a seller of this faction (the DealerPct hook): the
    rows of what counts now, each only where its ruled words let it (a row may need the seller's trust)."""
    total = 0
    seen = set()
    for mine in counting(state, content):
        if mine['Id'] in seen:                                # one Ear is one Ear: an item never stacks with itself (Gandor 12-02 09:54, N27)
            continue
        seen.add(mine['Id'])
        for r in live_rows(content, mine):
            if r['Kind'] == 'H' and r['Key'] == 'DealerPct':
                need = (book(content).get('DealerPct') or {}).get(mine['Id'], {}).get('TrustAtLeast')
                if need is None or trust(state, faction) + trust_gear(state, content, dealer_id) >= int(need):
                    total += int(r['Value'])
    return total


def sellers(state, content, it):
    """Everyone who sells an item, as rows: {'Id', 'Name', 'District', 'Price', 'Open', 'Needs', 'BackRoom'}."""
    dealers = book(content)['Dealers']
    out = []
    for s in it.get('SoldBy', []):
        dealer = dealers.get(s['Dealer'])
        if 'RankAtLeast' in s:                               # a faction's quartermaster: by rank with that faction
            faction = str(s['Dealer'])[3:]
            need = factions.rank_index(name=s['RankAtLeast'])
            is_open = need >= 0 and factions.rank_index(standing=trust(state, faction)) >= need
            needs = '%s with %s' % (s['RankAtLeast'], faction)
        else:
            faction = (dealer or {}).get('Faction', '')
            need = int(s.get('TrustAtLeast', 0))
            # the open shelf (0) has no gate, except that a faction hunting you does not sell to you (ranks.json, Hunted)
            is_open = trust(state, faction) + trust_gear(state, content, s['Dealer']) >= need if need > 0 else factions.rank_index(standing=trust(state, faction)) > factions.rank_index(name='Hunted')
            needs = 'standing %d with %s' % (need, faction) if need > 0 else '%s is hunting you' % faction
        pct = dealer_pct(state, content, faction, s['Dealer'])
        out.append({'Id': s['Dealer'], 'Name': s['Name'], 'District': s['District'], 'Price': max(1, int(s['Price']) * (100 + pct) // 100), 'Open': is_open, 'Needs': needs,
                    'BackRoom': bool(s.get('BackRoom')), 'Faction': faction, 'List': int(s['Price']), 'Pct': pct})
    return out


def dealer_list(content):
    """Every seller in the table: the eight dealers, then the quartermasters named in the rows. [{'Id', 'Name', 'District', 'Faction', 'Hot'}]"""
    b = book(content)
    out = [{'Id': d['Id'], 'Name': d['Name'], 'District': d['District'], 'Faction': d.get('Faction', ''), 'Hot': bool(d.get('Hot'))} for d in b['Dealers'].values()]
    seen = {d['Id'] for d in out}
    for it in b['Items'].values():
        for s in it.get('SoldBy', []):
            if s['Dealer'] not in seen:
                seen.add(s['Dealer'])
                out.append({'Id': s['Dealer'], 'Name': s['Name'], 'District': s['District'], 'Faction': str(s['Dealer'])[3:], 'Hot': False})
    return out


def find_dealer(content, text):
    text = str(text or '').strip().lower()
    every = dealer_list(content)
    hit = [d for d in every if text in (d['Id'].lower(), d['Name'].lower(), d['Id'].lower().split('-', 1)[-1])]
    hit = hit or [d for d in every if text and (d['Name'].lower().startswith(text) or d['Name'].lower().replace('the ', '', 1).startswith(text))]
    return hit[0] if len(hit) == 1 else None


def shelf(state, content, dealer_id):
    """What one seller has for the player: [(item, seller row)] cheapest first; closed rows are in it, marked."""
    out = []
    for it in book(content)['Items'].values():
        if not for_you(content, it) or does_nothing_for(state, content, it):
            continue
        for s in sellers(state, content, it):
            if s['Id'] == dealer_id:
                out.append((it, s))
    return sorted(out, key=lambda pair: (pair[1]['BackRoom'], pair[1]['Price'], pair[0]['Id']))


def _said(it):
    return it['Reads'] + ('  ' + it['Drawback'] if it.get('Drawback') else '')


def dealers_text(state, content):
    lines = ['THE DEALERS. dealer <name> shows a shelf; dealer <name> buy <item> buys from it.']
    by_district = {}
    for d in dealer_list(content):
        by_district.setdefault(d['District'], []).append(d)
    for district in book(content)['Districts'] + sorted(k for k in by_district if k not in book(content)['Districts']):
        for d in by_district.get(district, []):
            stock = shelf(state, content, d['Id'])
            if not stock:
                continue
            open_now = len([1 for _, s in stock if s['Open']])
            more = trust_gear(state, content, d['Id'])
            lines.append('  %-16s %-15s %2d of %2d things open to you   (your standing with %s: %d%s)' % (d['Name'], district, open_now, len(stock), d['Faction'], trust(state, d['Faction']),
                                                                                                         ', your gear %+d here' % more if more else ''))
    if len(lines) == 1:
        return ['No dealer has anything on a shelf yet.']
    return lines


def shelf_text(state, content, dealer):
    stock = shelf(state, content, dealer['Id'])
    if not stock:
        return ['%s has nothing on a shelf yet.' % dealer['Name']]
    lines = ['%s, %s. Your standing with %s: %d.' % (dealer['Name'].upper() if not dealer['Name'].startswith('the ') else dealer['Name'][4:].upper(), dealer['District'], dealer['Faction'], trust(state, dealer['Faction']))]
    back = False
    for it, s in stock:
        if s['BackRoom'] and not back:
            back = True
            lines.append('THE BACK ROOM' + ('' if s['Open'] else ' is shut to you (%s).' % s['Needs']))
        if s['Open'] and perk_held(state, content, it):
            lines.append('  %-8s %-26s (you have this)' % (it['Id'], it['Name']))
            continue
        if not s['Open']:
            if not s['BackRoom']:
                lines.append('  %-8s %-26s (not for you yet: %s)' % (it['Id'], it['Name'], s['Needs']))
            continue
        lines.append('  %-8s %-26s %6d cr%s  %s' % (it['Id'], it['Name'], s['Price'], '  humanity -%d' % int(it['Humanity']) if int(it.get('Humanity', 0)) else '', _said(it)))
    more = trust_gear(state, content, dealer['Id'])
    if more:
        lines.append('Your gear counts for %+d with %s: %d here.' % (more, dealer['Name'], trust(state, dealer['Faction']) + more))
    pct = dealer_pct(state, content, dealer['Faction'], dealer['Id'])
    if pct:
        lines.append('Your gear takes %d%% off every price here.' % -pct if pct < 0 else 'Your gear puts %d%% on every price here.' % pct)
    lines.append('You have %d credits. dealer %s buy <id>' % (int(state['Credits']), dealer['Id'].split('-', 1)[-1]))
    return lines


def buy(state, content, dealer, text):
    it = find(content, text)
    row = None if it is None else next((s for i, s in shelf(state, content, dealer['Id']) if i['Id'] == it['Id']), None)
    if it is None or row is None:
        return ['! %s does not sell that. dealer %s shows the shelf.' % (dealer['Name'], dealer['Id'].split('-', 1)[-1])]
    if not row['Open']:
        return ['! %s will not sell you that yet: %s.' % (dealer['Name'], row['Needs'])]
    is_chip = any(r['Kind'] == 'S' for r in it['Sh2'])
    body = it['Kind'] in BODY
    if perk_held(state, content, it):
        return ['! you have this already: one body has one %s.' % _perks_of(content, it)[0]]
    if body:
        if count(state, it['Id']):
            return ['! you already have the %s.' % it['Name']]
        other = next((item(content, i) for i, n in have(state).items() if n and item(content, i) and item(content, i)['Kind'] in BODY and item(content, i)['Slot'] == it['Slot']), None)
        if other is not None:
            return ['! your %s already carries the %s. One to a slot.' % (it['Slot'], other['Name'])]
    elif it['Kind'] != 'consumables' and not is_chip and count(state, it['Id']):
        return ['! you already carry a %s. A second does nothing more.' % it['Name']]
    if int(state['Credits']) < row['Price']:
        return ['! %s is %d at %s. You have %d.' % (it['Name'], row['Price'], dealer['Name'], int(state['Credits']))]
    cost = int(it.get('Humanity', 0))
    if cost and int(state['Humanity']) <= cost + 10:
        return ['! not with that humanity: the %s costs %d and you have %d.' % (it['Name'], cost, int(state['Humanity']))]
    journal.add_credits(state, -row['Price'], 'buy', '%s, from %s' % (it['Name'], dealer['Name']))
    if cost:
        journal.add_humanity(state, -cost, it['Name'])
    lines = ['%s: %s, %d cr.%s' % (dealer['Name'], it['Name'], row['Price'], ' Humanity -%d.' % cost if cost else '')]
    if is_chip:
        from . import chrome
        chip = next(c for c in chip_records(content) if c['Id'] == it['Id'])
        c = chrome.ensure(state, content)
        c['Chips'] = list(c['Chips']) + [{'Id': chip['Id'], 'Charges': int(chip['Charges']), 'Socket': -1}]
        return lines + ['%s  %s It is in the drawer. Socket it: chrome socket %s' % (_said(it), chip['What'], it['Id'])]
    have(state)[it['Id']] = count(state, it['Id']) + 1
    if any(r['Kind'] == 'H' and r['Key'] == 'Cooldown' for r in live_rows(content, it)) and not state.get('GearTuned'):
        lines.append('Pick the program it cools: gear tune <program>.')
    if extra_sockets(state, content) and any(r['Key'] == 'ChipSocket' for r in live_rows(content, it) if r['Kind'] == 'H'):
        from . import chrome
        lines.append('One more socket on your processor: prism, any chip fits.' if chrome.processor(state, content) else
                     'It wants a neural processor to add a socket to. The clinic fits one: chrome shop.')
    if memory_sources(state, content):                    # a thing that adds deck memory: the deck is worked out again
        from . import deck
        before = int(state['Deck']['MemoryMax'])
        deck.update(state, content, 'bought %s' % it['Name'])
        if int(state['Deck']['MemoryMax']) != before:
            lines.append('Deck memory %+d: now %d.' % (int(state['Deck']['MemoryMax']) - before, int(state['Deck']['MemoryMax'])))
    if body:
        return lines + ['Installed. %s' % _said(it)]
    if it['Kind'] == 'consumables' and run_effect(content, it) is not None:
        return lines + ['%s  Use it inside a run: use %s' % (_said(it), it['Id'])]
    if it['Kind'] == 'consumables':
        return lines + ['%s  Use it between runs: gear use %s' % (_said(it), it['Id'])]
    return lines + ['You carry it now. %s' % _said(it)]


def use(state, content, text):
    it = find(content, text)
    if it is None or not count(state, it['Id']):
        return ['? you do not have that. gear lists what you carry.']
    rows = [r for r in live_rows(content, it) if r['Kind'] == 'U']
    weeks = sum(int(r['Value']) for r in live_rows(content, it) if r['Kind'] == 'H' and r['Key'] == 'PremiumWeek')
    if weeks:                                             # a week of Brightwater paid ahead (the PremiumWeek hook, N21)
        if str(state.get('Insurance', 'none')) == 'none':
            return ['! you have no Brightwater cover, so there is no premium for the %s to pay. Kept.' % it['Name']]
        state['GearPremiumWeeks'] = int(state.get('GearPremiumWeeks', 0) or 0) + weeks
        _spend(state, it)
        return ['You hand in the %s. It is gone.' % it['Name'], 'Brightwater will not take your premium on the next billing day%s.' % (
            '' if state['GearPremiumWeeks'] == 1 else ' or the %d after it' % (state['GearPremiumWeeks'] - 1))]
    gift = (book(content).get('DealerTrust') or {}).get(it['Id'], {}) if any(r['Kind'] == 'H' and r['Key'] == 'DealerTrust' for r in live_rows(content, it)) else {}
    if gift.get('Dealer'):                                # handed to one dealer, for good (DealerTrust)
        dealer = book(content)['Dealers'].get(gift['Dealer'], {'Name': gift['Dealer']})
        if gift.get('Once') and it['Id'] in state.get('GearGiven', []):
            return ['! %s has had one from you already. It only works once.' % dealer['Name']]
        n = sum(int(r['Value']) for r in live_rows(content, it) if r['Kind'] == 'H' and r['Key'] == 'DealerTrust')
        state.setdefault('GearTrust', {})[gift['Dealer']] = int(state.get('GearTrust', {}).get(gift['Dealer'], 0)) + n
        state['GearGiven'] = list(state.get('GearGiven', [])) + [it['Id']]
        have(state)[it['Id']] = count(state, it['Id']) - 1
        if have(state)[it['Id']] <= 0:
            del have(state)[it['Id']]
        return ['You use the %s. It is gone.' % it['Name'], '%s trusts you %+d from now on. Your standing with %s is as it was.' % (dealer['Name'], n, dealer.get('Faction', 'anyone'))]
    first = [r for r in live_rows(content, it) if r['Kind'] == 'H' and r['Key'] == 'FirstTicks'] if it['Kind'] == 'consumables' else []
    if first:                                             # taken now, for the first action of the next run (FirstTicks)
        if (state.get('GearNext') or {}).get('FirstTicks'):
            return ['! one of those is in you already. It lasts until your next run.']
        n = sum(int(r['Value']) for r in first)
        state.setdefault('GearNext', {})['FirstTicks'] = n
        have(state)[it['Id']] = count(state, it['Id']) - 1
        if have(state)[it['Id']] <= 0:
            del have(state)[it['Id']]
        return ['You use the %s. It is gone.' % it['Name'], 'The first action of your next run costs %s less (never less than 1).' % _ticks(-n)]
    if not rows and run_effect(content, it) is not None:
        return ['! the %s is used inside a run. Jack in, then: use %s' % (it['Name'], it['Id'])]
    if not rows:
        return ['! the %s is not a thing you use up. It works while you have it.' % it['Name']]
    if any(r['Key'] == 'DeckIntegrity' for r in rows) and (state.get('GearNext') or {}).get('Integrity'):
        return ['! one patch is on the deck already. It lasts the next run.']
    lines = []
    for r in rows:
        n = int(r['Value'])
        if r['Key'] == 'DeckIntegrity':                    # for the next run only: it is a patch, not a part
            state.setdefault('GearNext', {})['Integrity'] = n
            lines.append('Deck integrity %+d on your next run.' % n)
        elif r['Key'] == 'Heat':
            before = int(state['Heat'])
            journal.add_heat(state, n, it['Name'])
            lines.append('Heat %+d: now %d.' % (int(state['Heat']) - before, int(state['Heat'])))
        elif r['Key'] == 'Xp':
            journal.add_xp(state, n, it['Name'])
            lines.append('XP %+d.' % n)
    have(state)[it['Id']] = count(state, it['Id']) - 1
    if have(state)[it['Id']] <= 0:
        del have(state)[it['Id']]
    return ['You use the %s. It is gone.' % it['Name']] + lines


def job_taken(state, run=None, content=None):
    """A job is taken: what was used for the next run has been counted into it, and is spent. What a one-shot in
    the last run left for this one (a stay-awake's crash) lands on the run now, and so does what makes the first
    action cheaper. Returns lines."""
    lines = []
    fan = fan_ticks(state, content) if content is not None else 0
    if fan and run is not None and state.get('GearTuned'):     # the fan, on the one program it is tuned to (N26)
        run['GearFan'], run['GearTuned'] = fan, state['GearTuned']
    first = first_ticks(state, content) if content is not None else 0
    state.pop('GearNext', None)
    if first and run is not None:
        run['FirstCut'] = first
        lines.append('Your first action in here costs %s less (never less than 1).' % _ticks(-first))
    if run is not None and content is not None:          # SH2-30 (Doc acting for NetRunner): three more hooks ride into the run
        said = {'FirstNoise': 'Your first program in here makes %s alarm.', 'Guesses': 'Every handshake gives you %s free wrong guess.',
                'AutoJackOut': 'The dead-man relay is armed: at 1 integrity it pulls you out (%s).'}
        for key in ('FirstNoise', 'Guesses', 'AutoJackOut'):
            n = sum(int(r['Value']) for it in counting(state, content) for r in live_rows(content, it) if r['Kind'] == 'H' and r['Key'] == key)
            if n:
                run['Gear' + key] = n
                lines.append(said[key] % ({'FirstNoise': '%d less' % -n if n < 0 else '%d more' % n}.get(key) or str(n) if key != 'AutoJackOut' else 'once'))
    crash = int(state.pop('GearCrash', 0) or 0)
    if crash and run is not None:
        run['GearTicks'] = int(run.get('GearTicks', 0)) + crash
        lines.append('The stay-awake wants paying back: every action costs %d tick more this run.' % crash)
    return lines


# ---------------------------------------------------------------- one-shots used inside a run (the RunUse hook, N13)

def run_effect(content, it):
    """The numbers of an item used from inside a run, or None: it needs a live RunUse row and a ruled effect."""
    if not any(r.get('Kind') == 'H' and r.get('Key') == 'RunUse' for r in live_rows(content, it)):
        return None
    return book(content).get('RunUse', {}).get(it['Id'])


def run_item(state, content, text):
    """The run one-shot you carry that the words name, or None."""
    it = find(content, text)
    if it is None or not count(state, it['Id']) or run_effect(content, it) is None:
        return None
    return it


def _run_refusal(content, run, it):
    """Why this one-shot cannot be used now, or ''."""
    effect = run_effect(content, it)
    if effect.get('OncePerRun') and it['Id'] in run.get('GearUsed', []):
        return 'one %s a run. It is still working.' % it['Name'].lower()
    if int(effect.get('Integrity', 0)) and int(run['Integrity']) >= int(run['IntegrityMax']):
        return 'the deck is at full integrity; there is nothing to mend.'
    return ''


def use_in_run(state, content, run, it):
    """Uses up one of a run one-shot. Returns (result, lines): result is run.py's (Ok, Reason, Text, Ticks); the
    item is spent only when it was used."""
    from . import run as run_module
    why = _run_refusal(content, run, it)
    if why:
        return run_module._result(False, ''), ['! ' + why]
    effect = run_effect(content, it)
    result = run_module.use_gear(run, effect)
    run.setdefault('GearUsed', []).append(it['Id'])
    if int(effect.get('NextRunActionTicks', 0)):
        state['GearCrash'] = int(state.get('GearCrash', 0) or 0) + int(effect['NextRunActionTicks'])
    have(state)[it['Id']] = count(state, it['Id']) - 1
    if have(state)[it['Id']] <= 0:
        del have(state)[it['Id']]
    lines = ['You use the %s. It is gone.' % it['Name']]
    if int(effect.get('NextRunActionTicks', 0)):
        lines.append('Your next run pays for it: every action %+d tick.' % int(effect['NextRunActionTicks']))
    return result, lines


def run_moves(state, content, run):
    """[(label, command)] for the run one-shots you carry that can be used now."""
    out = []
    for item_id, n in sorted(have(state).items()):
        it = item(content, item_id)
        if it is None or int(n) <= 0 or run_effect(content, it) is None or _run_refusal(content, run, it):
            continue
        cost = int(run_effect(content, it).get('Ticks', 0))
        out.append(('Use %s (%s%s)' % (it['Name'], it['Reads'], ', trace +%d' % cost if cost else ''), 'use %s' % it['Id']))
    return out


def plain(key, value):
    """A perk row in words, not the engine's key (Gandor 12-01 08:16 finding 1: "Counting now: PuzzleHints +1, StopPct -3"
    showed a player our names). His two lines are used as he gave them; the rest read the key as words (SH2-22+, Doc)."""
    v = int(value)
    if key == 'PuzzleHints':
        return '%s symbol%s shown at every handshake' % ('one' if v == 1 else v, '' if v == 1 else 's')
    if key == 'StopPct':
        return 'stops %d percent %s' % (abs(v), 'fewer' if v < 0 else 'more')
    import re as _re
    words = _re.sub(r'(?<=[a-z])(?=[A-Z])', ' ', key).lower().replace(' pct', ' percent').replace('xp', 'experience')
    return '%s %+d' % (words, v)


def text(state, content):
    """`gear`: what you have installed and carry, and what each thing does, in the table's own words."""
    from . import chrome
    lines = []
    for item_id, n in sorted(have(state).items()):
        it = item(content, item_id)
        if it is None or int(n) <= 0:
            continue
        where = 'installed, %s' % it['Slot'] if it['Kind'] in BODY else (('x%d, in a run: use %s' if run_effect(content, it) is not None else 'x%d, gear use %s') % (n, it['Id']) if it['Kind'] == 'consumables' else 'carried')
        lines.append('  %-8s %-26s (%s)  %s' % (it['Id'], it['Name'], where, _said(it)))
    for entry in chrome.ensure(state, content)['Chips']:
        it = item(content, entry['Id'])
        if it is not None:
            where = 'socketed, %d charges' % int(entry.get('Charges', 0)) if int(entry.get('Socket', -1)) >= 0 else 'in the drawer, %d charges: chrome socket %s' % (int(entry.get('Charges', 0)), it['Id'])
            lines.append('  %-8s %-26s (%s)  %s' % (it['Id'], it['Name'], where, _said(it)))
    if not lines and not state.get('GearNext') and not state.get('GearCrash') and not state.get('GearPremiumWeeks'):
        return ['You have no gear. dealers lists who sells it.']
    total = perk_rows(state, content)
    runs = run_rows(state, content)
    both = [plain(k, v) for k, v in sorted(total.items()) if v] + ['in a run, ' + plain(k, v) for k, v in sorted(runs.items()) if v]
    if (state.get('GearNext') or {}).get('Integrity'):
        lines.append('  a patch is on the deck for your next run')
    if first_ticks(state, content):
        both.append('first action of a run -%s' % _ticks(-first_ticks(state, content)))
    if fan_ticks(state, content):
        lines.append('  the fan is tuned to %s' % tuned_name(state, content) if tuned_name(state, content) else
                     '  the fan is not tuned to a program yet: gear tune <program>')
    if state.get('GearPremiumWeeks'):
        lines.append('  premium vouchers handed in: %d billing day%s paid' % (int(state['GearPremiumWeeks']), '' if int(state['GearPremiumWeeks']) == 1 else 's'))
    if state.get('GearCrash'):
        lines.append('  the stay-awake crash is waiting: every action %+d tick on your next run' % int(state['GearCrash']))
    return ['YOUR GEAR'] + lines + (['Counting now: %s.' % ', '.join(both)] if both else [])


def command(state, content, words):
    if not words:
        return text(state, content)
    if words[0].lower() == 'use':
        return use(state, content, ' '.join(words[1:]))
    if words[0].lower() == 'tune':
        return tune(state, content, ' '.join(words[1:]))
    return ['! gear: gear (what you have), gear use <id>, gear tune <program>. dealers and dealer <name> for the shops.']


def dealer_command(state, content, words):
    if not words:
        return dealers_text(state, content)
    low = [w.lower() for w in words]
    at = low.index('buy') if 'buy' in low else len(words)
    dealer = find_dealer(content, ' '.join(words[:at]))
    if dealer is None:
        return ['? no such dealer. dealers lists them.']
    if at < len(words):
        return buy(state, content, dealer, ' '.join(words[at + 1:]))
    return shelf_text(state, content, dealer)
