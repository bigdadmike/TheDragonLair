"""shop.py - somebody sells programs, and the deck holds four (GEM-695, 0.1.11; Gandor's a-reason-to-leave-home, s3). Rules only.

WHERE: the back of the board, in any district of danger 2 or more. Danger 2: tier 1 programs; 3: tier 2 as well; 4: tier 3 too.
THE PRICES are Gandor's (about a third of the catalogue's, which were made for a longer game). LogRake and Pager are not sold:
they say they do things that nothing here does yet. Buying takes no watch. Nothing is sold back.
THE DECK holds netrun.MEMORY (4). st['Programs'] is what she owns, st['Loaded'] what is on the deck; the last choice is kept.
A life from before 0.1.11 has no 'Loaded': her two starters are on the deck, as they were."""
import json
import os

from . import netrun

FROM_DANGER = 2
PRICES = {'brk-2': 200, 'brk-3': 600, 'brk-4': 600, 'brk-5': 1600, 'stl-1': 50, 'stl-2': 250, 'stl-3': 700, 'scn-2': 150, 'scn-3': 450,
          'dcy-1': 150, 'dcy-2': 500, 'msk-1': 150, 'msk-2': 400, 'shd-1': 150, 'shd-2': 400, 'utl-1': 100}
MORE = {                                                 # Duet's, plain, for what Shakespeare's file does not cover
    'fits': '{program} goes straight on the deck. {room}', 'no_room': 'The deck has no room for {program} as it is loaded. Choose what goes in before you jack in.',
    'door': 'THE BACK OF THE BOARD: {door} (no time)', 'and': ' And {district} {mood}.',
    'gate': 'You could leave. The Gate is in {district}, and a ticket on the Line is {ticket} creds. Nobody here would ask where you went.'}
_WORDS = {}


def words(part, key=None):
    """Shakespeare's words for this build (AH_moods-seller-runline_words_SHK_v1.json, taken whole as data/leave_home.json)."""
    if not _WORDS:
        with open(os.path.join(netrun.DATA, 'leave_home.json'), encoding='utf-8') as h:
            _WORDS.update(json.load(h))
    return _WORDS[part] if key is None else _WORDS[part][key]


def by_id(pid):
    return next(p for p in netrun.programs() if p['Id'] == pid)


def stock(st, d):
    """What is on the table in this district that she does not own yet, breakers first, the cheapest of each kind first."""
    if d['Danger'] < FROM_DANGER:
        return []
    have = netrun.owned(st)
    return [p for p in netrun.programs() if p['Id'] in PRICES and int(p['Tier']) <= d['Danger'] - 1 and p['Id'] not in have]


def facts(p):
    """'ChainSnapper (breaker, strength 5)'"""
    return '%s (%s, strength %d)' % (p['Name'], p['Category'].lower(), int(p['Strength']))


def door(st, d):
    if d['Danger'] < FROM_DANGER:
        return [(words('seller', 'door_no'), 'no')]
    return [(MORE['door'].format(door=words('seller', 'door')), 'shop')]


def arrive(st, d):
    """What she says as you come up to the table."""
    if not stock(st, d):
        return [words('seller', 'own_all')]
    return [words('seller', 'arrive')[str(min(4, d['Danger']))], words('seller', 'note')]


def room_line(st):
    return words('load', 'room').format(used=used(st))


def deck_door(st):
    """The way to the deck's page, once she owns more than she started with."""
    if len(netrun.owned(st)) <= len(netrun.STARTER):
        return []
    on = netrun.loadout(st)
    return [('THE DECK holds %s (%d of %d memory). Choose what it holds. (no time)' % (
        ' and '.join([', '.join(p['Name'] for p in on[:-1])] * (len(on) > 1) + [on[-1]['Name']]) if on else 'nothing', used(st), netrun.MEMORY), 'deck')]


def used(st):
    return sum(int(p['MemoryCost']) for p in netrun.loadout(st))


def shop_options(st, d):
    look = next((p for p in stock(st, d) if p['Id'] == st.get('ShopLook')), None)
    if look:                                             # one program in her hand: buy it or leave it
        price = PRICES[look['Id']]
        o = (words('seller', 'buy').format(program=look['Name'], creds=price, left=st['Creds'] - price), 'buy:%s' % look['Id']) if st['Creds'] >= price else (
            words('seller', 'poor').format(program=look['Name'], creds=price, have=st['Creds']), 'no')
        return [o, (words('seller', 'leave'), 'back')]
    many = [(words('seller', 'row').format(program=facts(p), creds=PRICES[p['Id']], memory=int(p['MemoryCost']), description=p['Description']), 'look:%s' % p['Id'])
            for p in stock(st, d)]
    return netrun._page(st, many, deck_door(st) + [('Back to the board.', 'back')], more='page:more')


def deck_options(st):
    many, on, room = [], netrun.loaded(st), netrun.MEMORY - used(st)
    for p in netrun.programs():
        if p['Id'] not in netrun.owned(st):
            continue
        need = int(p['MemoryCost'])
        text = '%s, takes %d. %s' % (facts(p), need, p['Description'])
        if p['Id'] in on:
            many.append(('ON THE DECK: %s Take it off.' % text, 'load:%s' % p['Id']))
        elif need <= room:
            many.append(('%s Load it.' % text, 'load:%s' % p['Id']))
        else:
            many.append(('%s. %s' % (facts(p), words('load', 'full').format(memory=need, free=room)), 'no'))
    last = []
    if not any(p['Category'] == 'Breaker' for p in netrun.loadout(st)):
        last.append((words('load', 'no_breaker'), 'no'))
    elif not any(p['Category'] == 'Scanner' for p in netrun.loadout(st)):          # GEM-707: a breaker is aimed only at ICE she has read
        last.append((words('load', 'no_scanner'), 'no'))
    if st['Job']:                                        # opened just before a run
        last.append(('%s (%s)' % (words('load', 'go'), room_line(st).rstrip('.')), 'run:start'))
    return netrun._page(st, many, last + [('Done. %s' % room_line(st), 'back')], more='page:more')


def buy(st, d, pid, out):
    """True when it is hers. No watch passes."""
    p = next((x for x in stock(st, d) if x['Id'] == pid), None)
    if p is None or st['Creds'] < PRICES[pid]:
        return False
    st['Creds'] -= PRICES[pid]
    fits = int(p['MemoryCost']) <= netrun.MEMORY - used(st)
    on = netrun.loaded(st)
    netrun.owned(st).append(pid)
    out.append(words('seller', 'bought'))
    if fits:
        on.append(pid)
    out.append(MORE['fits' if fits else 'no_room'].format(program=p['Name'], room=room_line(st)))
    return True


def load(st, pid):
    """On the deck, or off it. False when it is not hers or there is no room."""
    on = netrun.loaded(st)
    if pid in on:
        on.remove(pid)
        return True
    if pid not in netrun.owned(st) or int(by_id(pid)['MemoryCost']) > netrun.MEMORY - used(st):
        return False
    on.append(pid)
    return True
