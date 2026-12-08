"""loot.py - tech loot (owner 2026-11-25 23:47: "enhance the loot system and types of loot you might get... fence goods,
sell information, or other tech loot including deck parts, implants etc").

A job done can leave something behind besides the data: a deck part, an implant still in its sterile wrap, a program
copy, a skill chip or a deck plugin. The chance is 12% + 5% a tier + 8% a point of SALVAGE in the contract terms
(contracts.py); the rarity climbs with the tier: common, uncommon, rare, epic, by the catalog price of the thing.
Drawn by a hash of the seed, the day and the job, so it never moves the dice.
It goes in your STASH (stash): use it (stash use <n>: a part is fitted, a program is yours, a chip or plugin goes to
chrome, an implant is fitted at the clinic for a fee of a fifth of its value and its humanity), or sell it (stash sell
<n>): Kessel pays half its value, a grey board on the trade net 70% (when you are connected to one)."""
import zlib

RARITY = (('common', 0, 700), ('uncommon', 700, 1500), ('rare', 1500, 3000), ('epic', 3000, 99999))


def _h(*parts):
    return zlib.crc32(':'.join(str(p) for p in parts).encode('utf-8'))


def catalog(content):
    """Everything that can drop: [(kind, id, name, price)]."""
    from . import chrome
    out = [('part', p['Id'], p['Name'], int(p['Price'])) for p in content.get('Parts', []) if int(p.get('Price', 0)) > 0 and not p.get('Faction')]
    out += [('implant', i['Id'], i['Name'], int(i['Price'])) for i in content.get('Implants', []) if int(i.get('Price', 0)) > 0]
    out += [('program', p['Id'], p['Name'], int(p['Price'])) for p in content.get('Programs', []) if int(p.get('Price', 0)) > 0 and not p.get('Faction')]
    try:
        out += [('chip', c['Id'], c['Name'], int(c['Price'])) for c in chrome.skill_chips(content) if c.get('Kind') == 'skill']
        out += [('plugin', p['Id'], p['Name'], int(p['Price'])) for p in chrome.plugins(content)]
    except Exception:
        pass
    return out


def drop(state, content, job, salvage=0):
    """After a job done: maybe a thing in the stash. Returns the lines."""
    tier = int(job.get('Tier', 1))
    key = (state['Rng']['Seed'], state['Day'], job.get('Id', job.get('Name', '')))
    chance = 12 + 5 * tier + 8 * int(salvage)
    if _h(*(key + ('drop',))) % 100 >= chance:
        return []
    roll = _h(*(key + ('rarity',))) % 100 + 6 * (tier - 1) + 4 * int(salvage)
    rarity = 'epic' if roll >= 104 else 'rare' if roll >= 88 else 'uncommon' if roll >= 60 else 'common'
    low, high = next((lo, hi) for name, lo, hi in RARITY if name == rarity)
    pool = [c for c in catalog(content) if low <= c[3] < high] or catalog(content)
    if not pool:
        return []
    kind, item_id, name, price = pool[_h(*(key + ('item',))) % len(pool)]
    stash = state.setdefault('Stash', [])
    stash.append({'Kind': kind, 'Id': item_id, 'Name': name, 'Value': price, 'Rarity': rarity, 'Day': int(state['Day'])})
    del stash[:-30]
    return ['LOOT (%s): %s, a %s worth about %d. It is in your stash (stash).' % (rarity.upper(), name, kind, price)]


def text(state):
    stash = state.get('Stash') or []
    if not stash:
        return ['STASH: empty. Jobs leave tech behind now and then; SALVAGE in the contract terms makes it likelier.']
    lines = ['STASH (stash use <n>, stash sell <n>):']
    for n, item in enumerate(stash, 1):
        lines.append('  %2d. %-34s %-8s %-9s worth %d' % (n, item['Name'][:34], item['Kind'], item['Rarity'], int(item['Value'])))
    return lines


def _pick(state, words):
    stash = state.get('Stash') or []
    if not words or not words[0].isdigit() or not 1 <= int(words[0]) <= len(stash):
        return None
    return int(words[0]) - 1


def sell(state, content, words):
    from . import journal, trade
    i = _pick(state, words)
    if i is None:
        return ['? stash sell <number>']
    item = state['Stash'][i]
    here = trade.ensure(state).get('Site', '')
    grey = bool(here) and bool((trade.site(content, here) or {}).get('Black'))
    pct = 70 if grey else 50
    money = int(item['Value']) * pct // 100
    state['Stash'].pop(i)
    journal.add_credits(state, money, 'fence', 'sold %s' % item['Name'])
    return ['Sold %s for %d (%s, %d%% of its value).' % (item['Name'], money, 'a grey board' if grey else 'Kessel', pct)]


def use(state, content, words):
    from . import chrome, deck, journal
    i = _pick(state, words)
    if i is None:
        return ['? stash use <number>']
    item = state['Stash'][i]
    kind = item['Kind']
    if kind == 'part':
        if item['Id'] in state['Deck']['Parts']:
            return ['! that part is fitted already: sell this one']
        state['Deck']['Parts'] = list(state['Deck']['Parts']) + [item['Id']]
        deck.update(state, content, 'fitted %s from the stash' % item['Name'])
        line = 'Fitted %s.' % item['Name']
    elif kind == 'program':
        if item['Id'] in state['Deck']['Owned']:
            return ['! you own that program: sell this copy']
        state['Deck']['Owned'] = list(state['Deck']['Owned']) + [item['Id']]
        line = '%s is yours. Load it to run it.' % item['Name']
    elif kind == 'chip':
        rec = chrome.chip(content, item['Id'])
        c = chrome.ensure(state, content)
        c['Chips'] = list(c['Chips']) + [{'Id': item['Id'], 'Charges': int((rec or {}).get('Charges', 3)), 'Socket': -1}]
        line = '%s is in your chrome. Socket it: chrome socket %s' % (item['Name'], item['Id'])
    elif kind == 'plugin':
        c = chrome.ensure(state, content)
        c['Plugins'] = list(c['Plugins']) + [{'Id': item['Id'], 'Socket': -1}]
        line = '%s is in your chrome. Socket it in the deck: chrome socket %s' % (item['Name'], item['Id'])
    else:
        implant = next((x for x in content.get('Implants', []) if x['Id'] == item['Id']), None)
        if implant is None or implant['Id'] in state['Implants']:
            return ['! the ripperdoc will not fit a second one: sell it']
        fee = int(item['Value']) // 5
        cost = int(implant.get('Humanity', 5))
        if int(state['Credits']) < fee:
            return ['! the ripperdoc wants %d to fit it' % fee]
        if int(state['Humanity']) <= cost + 10:
            return ['! not with that humanity']
        journal.add_credits(state, -fee, 'clinic', 'fitting %s' % item['Name'])
        journal.add_humanity(state, -cost, 'implant %s' % item['Name'])
        state['Implants'] = list(state['Implants']) + [implant['Id']]
        deck.update(state, content, 'installed %s from the stash' % item['Name'])
        line = 'The ripperdoc fits %s for %d. Humanity %d.' % (item['Name'], fee, int(state['Humanity']))
    state['Stash'].pop(i)
    return [line]


def command(state, content, words):
    if words and words[0] == 'sell':
        return sell(state, content, words[1:])
    if words and words[0] == 'use':
        return use(state, content, words[1:])
    return text(state)
