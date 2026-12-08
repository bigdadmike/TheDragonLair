"""deck.py - where the deck's numbers come from. Port of the reference's deck functions (SH.World.ps1) and of the
board's parts, implants, unfit and pay commands.

A deck number is worked out, never set by hand: the base (journal.add_deck_base is its door) plus what is fitted.
A broken part counts 0. An implant of kind Jack gives 1 memory, and so does dealers' gear that says so. Cooling is 1 at most.
"""
from . import journal

STATS = ('memory', 'integrity', 'trace', 'cooling')
_BASE = {'memory': 'BaseMemory', 'integrity': 'BaseIntegrity', 'trace': 'BaseTrace', 'cooling': 'BaseCooling'}
_KIND = {'memory': 'Memory', 'integrity': 'Integrity', 'trace': 'Trace', 'cooling': 'Cooling'}
_NAMES = {'memory': 'memory', 'integrity': 'integrity', 'trace': 'trace clock bonus', 'cooling': 'cooling'}


def sources(state, content, stat):
    """[{'Source', 'Value', 'Broken'}]: the base first, then each fitted part of that kind, then (memory) a jack and your gear."""
    deck = state['Deck']
    out = [{'Source': '%s chassis, your level and what has happened to it' % deck['Chassis'], 'Value': int(deck[_BASE[stat]]), 'Broken': False}]
    broken = list(deck.get('Broken', []))
    for part_id in deck['Parts']:
        for part in content['Parts']:
            if part['Id'] == part_id and part['Kind'] == _KIND[stat]:
                is_broken = part_id in broken
                out.append({'Source': str(part['Name']), 'Value': 0 if is_broken else int(part['Value']), 'Broken': is_broken})
    if stat == 'memory':
        for implant_id in state['Implants']:
            for implant in content['Implants']:
                if implant['Id'] == implant_id and implant['Kind'] == 'Jack':
                    out.append({'Source': str(implant['Name']), 'Value': 1, 'Broken': False})
        from . import gear                                 # the dealers' gear that adds memory (the DeckMemory hook, N17)
        out.extend(gear.memory_sources(state, content))
    return out


def stat(state, content, name):
    total = sum(int(source['Value']) for source in sources(state, content, name))
    return min(1, total) if name == 'cooling' else total


def update(state, content, why='the deck was worked out again'):
    """Writes the worked-out numbers into the deck, through the journal's door."""
    for name in STATS:
        journal.set_deck_total(state, name, stat(state, content, name), why)


def text(state, content):
    """The board's `deck` command: each number and where it comes from."""
    lines = []
    for name in STATS:
        lines.append('%s: %d' % (_NAMES[name], stat(state, content, name)))
        for source in sources(state, content, name):
            if int(source['Value']) == 0 and not source['Broken']:
                continue
            lines.append('    %3s  %s%s' % ('%+d' % source['Value'], source['Source'], '  (BROKEN - counts nothing)' if source['Broken'] else ''))
    return lines


def _find(records, wanted):
    return next((r for r in records if wanted in (r['Name'], r['Id'])), None)


def buy_part(state, content, wanted):
    """Returns the lines to print, or None when nothing of that name is a part."""
    part = _find(content['Parts'], wanted)
    if part is None:
        return None
    if part['Id'] in state['Deck']['Parts']:
        return ['! already fitted']
    from . import perks
    if not perks.vendor_open(state, part, content):
        return ['! only sold to those %s trusts' % part['Faction']]
    if int(state['Credits']) < int(part['Price']):
        return ['! not enough credits']
    journal.add_credits(state, -int(part['Price']), 'buy', 'part ' + str(part['Name']))
    state['Deck']['Parts'] = list(state['Deck']['Parts']) + [part['Id']]
    update(state, content, 'fitted ' + str(part['Name']))
    return ['Fitted %s. Credits left: %d' % (part['Name'], state['Credits'])]


def buy_implant(state, content, wanted):
    """Returns (lines, installed) or (None, False) when nothing of that name is an implant. The caller lets a day pass."""
    implant = _find(content['Implants'], wanted)
    if implant is None:
        return None, False
    if implant['Id'] in state['Implants']:
        return ['! already installed'], False
    from . import gear
    if gear.implant_held(state, content, implant['Id']):     # wetware already gives this perk: one body has one (N18)
        return ['! you have this already, from your wetware. It would do nothing more.'], False
    from . import perks
    price = perks.pct(int(implant['Price']), perks.value(state, 'ImplantPct', content=content))       # Brightwater's friends
    cost = max(1, int(implant['Humanity']) + perks.value(state, 'ImplantHumanity', content=content))
    if int(state['Credits']) < price:
        return ['! not enough credits'], False
    if int(state['Humanity']) <= cost + 10:
        return ['! the ripperdoc looks at your chart and shakes her head. Not with that humanity.'], False
    journal.add_credits(state, -price, 'buy', 'implant ' + str(implant['Name']))
    state['Implants'] = list(state['Implants']) + [implant['Id']]
    journal.add_humanity(state, -cost, 'implant ' + str(implant['Name']))
    update(state, content, 'installed ' + str(implant['Name']))
    return ['Installed %s. Humanity %d/100. You lose a day on the table.' % (implant['Name'], state['Humanity'])], True


def unfit(state, content, wanted, used_memory):
    """Takes a fitted part out. Refused when the loadout would no longer fit. Returns the lines to print."""
    deck = state['Deck']
    for part in content['Parts']:
        if wanted not in (part['Name'], part['Id']) or part['Id'] not in deck['Parts']:
            continue
        without = int(deck['MemoryMax']) - int(part['Value'])
        if part['Kind'] == 'Memory' and used_memory > without and part['Id'] not in deck.get('Broken', []):
            return ['! your loadout needs %d memory; without %s the deck has %d. Load less first.' % (used_memory, part['Name'], without)]
        deck['Parts'] = [p for p in deck['Parts'] if p != part['Id']]
        deck['Broken'] = [p for p in deck.get('Broken', []) if p != part['Id']]
        update(state, content, 'took out ' + str(part['Name']))
        return ['Took out %s. It is not worth selling. Memory %d, integrity %d.' % (part['Name'], deck['MemoryMax'], deck['Integrity'])]
    return ['? no such part fitted. Type deck.']


def pay_debt(state, amount):
    """The board's `pay <amount>`: never more than is owed or than the runner has. Returns the lines to print."""
    amount = min(int(amount), int(state['Debt']), int(state['Credits']))
    if amount <= 0:
        return ['Debt %d. Type pay <amount>.' % state['Debt']]
    journal.add_debt(state, -amount, 'paid down')
    journal.add_credits(state, -amount, 'debt', 'paid down the clinic debt')
    return ['Paid %d. Debt %d, credits %d.' % (amount, state['Debt'], state['Credits'])]
