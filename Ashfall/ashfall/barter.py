"""barter.py - no coins, only goods. Every item has a barter value (bv). The trader's stock and prices come from
data/shops.json. A Speaker in the party haggles once per visit (Persuade, DC 12): every 5 points over moves prices 10%
your way (up to 30%); a Speaker also always gets 10%. You pay in goods: the game takes the cheapest goods first (ammo
and water last), then
asks for the rest in what you choose."""
import json
import os

from . import dice, rules

DATA = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'data', 'shops.json')
_S = {}


def shops():
    if 's' not in _S:
        with open(DATA, encoding='utf-8') as h:
            _S['s'] = json.load(h)
    return _S['s']


def open_shop(state, shop_id):
    sh = shops()[shop_id]
    deal = int(sh.get('Deal', 0))
    lines = ['%s. %s' % (sh['Name'], sh['Text'])]
    if deal:
        lines.append('As a friend of theirs, you get prices %d%% better.' % deal)
    speaker = next((c for c in state['Party'] if c['Role'] == 'speaker' and not c.get('Dead')), None)
    memo = state.setdefault('Haggled', {}).get(shop_id)
    if speaker and memo and memo[0] == state.get('Day', 1):
        deal = memo[1]
        lines.append('The trader remembers %s from earlier today: prices stay %d%% better.' % (speaker['Name'], deal))
    elif speaker:
        deal += 10
        parts = rules.skill_parts(speaker, 'Persuade')
        dc = 12 + rules.difficulty_dc(state)
        roll, note = rules.d20(1 if rules.has_adv(speaker, 'Persuade') else 0)
        lines += dice.check_lines('%s: Persuade (haggle)' % speaker['Name'], roll, parts, dc, note=note)
        if dice.passed(roll, parts, dc):
            deal += min(30, 10 * (max(0, dice.total(roll, parts) - dc) // 5))
        deal = min(45, deal)
        lines.append('%s works the trader: prices %d%% better.' % (speaker['Name'], deal))
        state['Haggled'][shop_id] = [state.get('Day', 1), deal]
    state['Shop'] = {'Id': shop_id, 'Deal': deal}
    if kind_line(state):
        lines.append(kind_line(state))                       # s18.1: what this town makes and wants
    return lines


MAKES, WANTS = 0.6, 1.5          # Gandor s18.1 (Ashfall): what a town makes it sells cheap; what it wants it pays well for


def _shop(state):
    return shops().get((state.get('Shop') or {}).get('Id'), {})


def makes(state, item_id):
    return item_id in _shop(state).get('Makes', [])


def wants(state, item_id):
    """How much more this town pays for the thing: 1.0, WANTS, or the tech town's x2 for an Old World thing."""
    sh = _shop(state)
    if item_id in sh.get('Wants', []):
        return WANTS
    if sh.get('WantsOldWorld') and (rules.item(item_id) or {}).get('Tech') in ('Old World', 'Wonder'):
        return float(sh['WantsOldWorld'])
    return 1.0


def price_buy(state, item_id):
    bv = float(rules.item(item_id)['Bv']) * (MAKES if makes(state, item_id) else 1.0)
    return max(1, int(round(bv * 1.25 * (100 - state['Shop']['Deal']) / 100.0)))


def price_sell(state, item_id):
    bv = float(rules.item(item_id)['Bv']) * wants(state, item_id)
    if state.get('Seams'):                                    # AF-40 step 3: a store on a dark Glowline makes a quarter less (S17 2 at 4)
        from . import game, seams
        bv = bv * seams.store_pct(state, state.get('Module'), game.knots()) / 100.0
    p = int(bv * 0.5 * (100 + state['Shop']['Deal']) / 100.0)
    if item_id in _shop(state).get('Stock', []):              # 1.9.66 (GEM-508): never as much as it asks for the same thing
        p = min(p, max(0, price_buy(state, item_id) - 1))
    return p


def kind_line(state):
    """The shop's one line on what the town makes and wants (s18.1), or ''."""
    sh = _shop(state)
    if not sh.get('Kind'):
        return ''
    return '%s %s town. It makes %s (cheap here); it wants %s (it pays half again)%s.' % (
        'An' if sh['Kind'][0] in 'aeiou' else 'A', sh['Kind'], ', '.join(x.lower() for x in sh['Makes']), ', '.join(x.lower() for x in sh['Wants']),
        '; and it pays double for anything from the Old World' if sh.get('WantsOldWorld') else '')


def wealth(state):
    """Total barter value the party carries in goods (what can pay)."""
    total = 0.0
    for c in state['Party']:
        for k, q in c['Inventory'].items():
            it = rules.item(k)
            if it and it['Kind'] == 'goods':
                total += float(it['Bv']) * q
    return int(total)


def would_take(state, amount):
    """AF-40 step 4 (Dexter hand-play 12-09: a 40 bv price took a 120 bv globe, no change): what _pay would take, touching nothing."""
    import copy
    return _pay({'Party': copy.deepcopy(state['Party'])}, amount)


def _pay(state, amount):
    """Take goods worth at least amount, cheapest kinds first; ammo and power cells and then water last (you need them:
    owner 12-02, 1.9.41 - ammo is a fight resource, kept like water; 1.9.45 cells too, they recharge devices). Returns what was taken."""
    need = float(amount)
    taken = {}
    pool = []
    for c in state['Party']:
        for k, q in list(c['Inventory'].items()):
            it = rules.item(k)
            if it and it['Kind'] == 'goods' and q > 0:
                pool.append((2 if k == 'Water' else (1 if k in ('Ammo', 'Power cell') else 0), float(it['Bv']), k, c))   # 1.9.45: cells kept like ammo
    pool.sort(key=lambda p: (p[0], p[1], p[2]))
    for _, bv, k, c in pool:
        while need > 0 and c['Inventory'].get(k, 0) > 0 and bv > 0:
            c['Inventory'][k] -= 1
            taken[k] = taken.get(k, 0) + 1
            need -= bv
        if c['Inventory'].get(k, 0) <= 0:
            c['Inventory'].pop(k, None)
    return taken


def buy(state, buyer, item_id):
    p = price_buy(state, item_id)
    if wealth(state) < p:
        return ['You don\'t have %d bv in goods.' % p]
    taken = _pay(state, p)
    from .chargen import add_item
    add_item(buyer, item_id, 1)
    (buyer.get('Wear') or {}).pop(item_id, None)              # 1.9.66 (GEM-508): a new one is not as worn as the old one
    return ['Bought %s for %d bv (paid: %s).' % (item_id, p, ', '.join('%d %s' % (q, k) for k, q in taken.items()))]


def sell(state, seller, item_id):
    if seller['Inventory'].get(item_id, 0) <= 0:
        return ['You have no %s.' % item_id]
    p = price_sell(state, item_id)
    seller['Inventory'][item_id] -= 1
    if seller['Inventory'][item_id] <= 0:
        del seller['Inventory'][item_id]
    seller['Inventory']['Scrap'] = seller['Inventory'].get('Scrap', 0) + p
    return ['Sold %s for %d scrap.' % (item_id, p)]
