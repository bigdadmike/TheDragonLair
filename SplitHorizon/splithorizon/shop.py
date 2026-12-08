"""shop.py - the program shop and the loadout. Port of the reference's SH.Shop.ps1 (stock, purchase, loadout).

Money moves only through journal.add_credits. Every answer is (ok, reason): reason is '' when ok.
"""
from . import journal


class ShopError(Exception):
    pass


def _record(programs, program_id):
    return next((p for p in programs if p['Id'] == program_id), None)


def stock(state, programs):
    """What is for sale to this runner: priced, not owned; cheapest first, then by id. Price is not compared with credits."""
    from . import perks
    owned = set(state['Deck']['Owned'])
    return sorted((p for p in programs if int(p['Price']) > 0 and p['Id'] not in owned and perks.vendor_open(state, p)), key=lambda p: (int(p['Price']), p['Id']))


def purchase(state, programs, program_id):
    record = _record(programs, program_id)
    if record is None:
        return False, 'unknown program'
    if program_id in state['Deck']['Owned']:
        return False, 'already owned'
    price = int(record['Price'])
    if price <= 0:
        return False, 'not for sale'
    from . import perks
    if not perks.vendor_open(state, record):
        return False, 'only sold to those %s trusts' % record['Faction']
    if int(state['Credits']) < price:
        return False, 'not enough credits'
    journal.add_credits(state, -price, 'buy', 'program ' + str(record['Id']))
    state['Deck']['Owned'] = list(state['Deck']['Owned']) + [program_id]
    return True, ''


def loadout_memory(programs, program_ids):
    """The memory a list of programs takes. An id that is not a program is an error."""
    total = 0
    for program_id in program_ids:
        record = _record(programs, program_id)
        if record is None:
            raise ShopError('Unknown program: %s' % program_id)
        total += int(record['MemoryCost'])
    return total


def set_loadout(state, programs, program_ids):
    """Loads exactly these programs, in this order. Refused whole (Loaded unchanged) if one is not owned, is listed
    twice, or the list is over the deck's memory. An empty list is allowed."""
    ids = list(program_ids)
    for program_id in ids:
        if program_id not in state['Deck']['Owned'] or _record(programs, program_id) is None:
            return False, 'not owned: %s' % program_id
    for program_id in ids:
        if ids.count(program_id) > 1:
            return False, 'duplicate: %s' % program_id
    used, limit = loadout_memory(programs, ids), int(state['Deck']['MemoryMax'])
    if used > limit:
        return False, 'over memory: %d of %d' % (used, limit)
    state['Deck']['Loaded'] = ids
    return True, ''
