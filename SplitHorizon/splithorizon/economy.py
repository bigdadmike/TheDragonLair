"""economy.py - money that matters (owner 2026-11-25: "if money is not felt needed, everything becomes kinda pointless";
Jones in the Fast Lane and the Game of Life). The numbers and words are data/economy.json.

  billing day (every 7th day): rent for where you live, the week's living, the deck loan, retainers, a Fate card
  paydata: data copied off a node is goods for Kessel the fence, priced by the day's mood and how fresh it is
  clean work pays a bonus, noisy work is docked; day work at the repair counter is the safe way to make rent
  breakers and stealth go stale as ICE is patched; patch them in the shop

Like every system since the mages: no draws from the random stream. Moods, Fate cards and the rest are a hash of
seed, day and a name, so a seeded campaign plays the same way every time.
"""
import zlib

from . import journal


def data(content):
    return content.get('Economy') or {}


def ensure(state):
    econ = state.setdefault('Econ', {})
    econ.setdefault('Home', 'capsule')
    econ.setdefault('Life', 'decent')
    econ.setdefault('Loan', None)
    econ.setdefault('Paydata', [])
    econ.setdefault('Patched', {})
    econ.setdefault('FateDue', False)
    econ.setdefault('FateSeen', [])
    econ.setdefault('Harsh', False)
    econ.setdefault('Goods', [])
    econ.setdefault('Satisfaction', None)
    econ.setdefault('Shark', {'Owed': 0, 'Missed': 0, 'PaidSince': True})
    econ.setdefault('Tickets', [])
    econ.setdefault('Shelf', [])
    return econ


def _hash(state, *parts):
    return zlib.crc32((':'.join([str(state['Rng']['Seed'])] + [str(p) for p in parts])).encode('utf-8'))


def start(state, content):
    """A new runner: the deck loan."""
    econ = ensure(state)
    loan = data(content).get('Loan') or {}
    if loan and econ['Loan'] is None:
        econ['Loan'] = {'Owed': int(loan['Owed']), 'Weekly': int(loan['Weekly']), 'Missed': 0}


def home(content, state):
    homes = data(content).get('Homes') or {}
    return homes.get(ensure(state)['Home']) or next(iter(homes.values()), {'Rent': 40, 'Name': 'Capsule'})


def rent(content, state):
    from . import life as life_module                    # a deed you own: no rent there (owner, approved 15:08)
    if ensure(state)['Home'] in (life_module.asset_effect(state, content, 'RentFree') or []):
        return 0
    from . import perks
    from . import difficulty
    return difficulty.pct(state, perks.pct(int(home(content, state).get('Rent', 40)) + int(data(content).get('RentPerAct', 20)) * int(state['Act']),
                                           perks.value(state, 'RentPct', content=content)), 'CostPct', content)


def life(content, state):
    return (data(content).get('Life') or {}).get(ensure(state)['Life']) or {'Cost': 0, 'Humanity': 0, 'Heat': 0, 'Name': 'Decent'}


def roster_size(state):
    return len((state.get('Crew') or {}).get('Roster', []))


def upkeep(content, state):
    """The rig: a base by act, more for every crew member (more gear, more power)."""
    return int((data(content).get('Upkeep') or {}).get('PerAct', 0)) * int(state['Act']) + int((data(content).get('Crew') or {}).get('RigPerMember', 0)) * roster_size(state)


def crew_food(content, state):
    """Feeding the team for a week, at the way you live; without a working fridge some of it spoils (Jones)."""
    from . import life as life_module
    base = int(((data(content).get('Crew') or {}).get('Food') or {}).get(ensure(state)['Life'], 0)) * roster_size(state)
    return base * (100 + life_module.food_spoil_pct(state, content)) // 100 if base else 0


def beds(content, state):
    return int(home(content, state).get('Beds', 1))


def prep_days(content, job):
    days = (data(content).get('Prep') or {}).get('Days') or []
    tier = int(job.get('Tier', 1))
    return int(days[tier]) if 0 <= tier < len(days) else 0


def weekly_out(content, state):
    """What a week costs before you earn anything: rent, living, the loan payment."""
    loan = ensure(state)['Loan'] or {}
    return rent(content, state) + int(life(content, state).get('Cost', 0)) + upkeep(content, state) + crew_food(content, state) + min(int(loan.get('Owed', 0)), int(loan.get('Weekly', 0)))


# ---------------------------------------------------------------- billing day

def charge(state, amount, kind, text):
    """Takes a bill. What the credits cannot cover goes on the debt (5 percent a week). Returns the shortfall."""
    amount = int(amount)
    paid = -journal.add_credits(state, -amount, kind, text)
    short = amount - paid
    if short > 0:
        journal.add_debt(state, short, '%s: could not pay' % text)
    return short


def billing(state, content):
    """Every 7th day, after insurance and interest: rent, living, the loan, retainers, satisfaction. Then a Fate
    card is due."""
    econ = ensure(state)
    lines, short = [], 0
    due = rent(content, state)
    short += charge(state, due, 'rent', 'the %s, a week' % home(content, state).get('Name', 'capsule').lower())
    lines.append('Rent %d.' % due)
    way = life(content, state)
    if int(way.get('Cost', 0)):
        short += charge(state, int(way['Cost']), 'living', '%s living, a week' % way.get('Name', '').lower())
        lines.append('Living (%s) %d.' % (way.get('Name', '').lower(), int(way['Cost'])))
    if int(way.get('Humanity', 0)):
        journal.add_humanity(state, int(way['Humanity']), '%s living' % way.get('Name', '').lower())
    if int(way.get('Heat', 0)):
        journal.add_heat(state, int(way['Heat']), '%s living' % way.get('Name', '').lower())
    food = crew_food(content, state)
    if food:
        short += charge(state, food, 'food', 'feeding the crew, a week')
        lines.append('Feeding the crew (%d) %d.' % (roster_size(state), food))
    from . import crewlife, trade
    lines.extend(trade.week(state, content))            # the warehouse: rent, spoilage, break-ins
    lines.extend(crewlife.week(state, content))         # the crew pay their own way and buy their own gear
    from . import rivals
    lines.extend(rivals.week(state, content))           # the rivals get better too (owner 00:15)
    rig = upkeep(content, state)
    if rig:
        short += charge(state, rig, 'upkeep', 'the rig: power, cooling, licences')
        lines.append('Rig upkeep %d.' % rig)
    if short:
        from . import underworld
        lines.append('You were %d short. It went on your debt.' % short)
        lines.append(underworld.say(state, content, 'landlord', 'short'))
    lines.extend(_loan_day(state, content))
    lines.extend(_retainers(state, content))
    lines.extend(settle_satisfaction(state, content))
    from . import underworld
    lines.extend(underworld.week_end(state, content))
    from . import studio
    lines.extend(studio.week_sales(state, content))
    from . import life as life_module
    lines.extend(life_module.week(state, content))
    lines.extend(flat_week(state, content))
    if data(content).get('Fate'):
        econ['FateDue'] = True
    return lines


def _loan_day(state, content):
    econ, rules = ensure(state), data(content).get('Loan') or {}
    loan = econ['Loan']
    if not loan or int(loan['Owed']) <= 0:
        return []
    payment = min(int(loan['Owed']), int(loan['Weekly']))
    if int(state['Credits']) >= payment:
        journal.add_credits(state, -payment, 'loan', 'the deck, a week')
        loan['Owed'] = int(loan['Owed']) - payment
        loan['Missed'] = 0
        from . import underworld
        if loan['Owed'] <= 0:
            return [rules.get('Clear', 'The deck is paid off.')]
        return [underworld.say(state, content, 'marrow-money', 'paid', payment, loan['Owed']) or rules.get('Paid', 'Loan payment %d. You owe %d.') % (payment, loan['Owed'])]
    loan['Missed'] = int(loan['Missed']) + 1
    journal.add_standing(state, 'washline', int(rules.get('MissStanding', -3)), 'a missed deck payment')
    if econ['Harsh'] and loan['Missed'] >= int(rules.get('RepoAfter', 3)):
        return [rules.get('Repo', 'The collector strips the deck.')] + repossess(state)
    loan['Owed'] = int(loan['Owed']) - payment
    journal.add_debt(state, payment, 'a missed deck payment')
    from . import underworld
    return [rules.get('Missed', 'Missed the deck payment (%d).') % payment, underworld.say(state, content, 'marrow-money', 'missed')]


def repossess(state):
    """Hardcore only: every part out of the deck, every program not loaded gone, the loan cleared."""
    deck = state['Deck']
    parts = list(deck.get('Parts', []))
    for part in parts:
        deck['Parts'] = [p for p in deck['Parts'] if p != part]
    from .world import STARTER_PROGRAMS                 # GEM-552: a starter program is free, and the shop never sells it again
    lost = [p for p in deck['Owned'] if p not in deck['Loaded'] and p not in STARTER_PROGRAMS]
    deck['Owned'] = [p for p in deck['Owned'] if p not in lost]
    ensure(state)['Loan'] = {'Owed': 0, 'Weekly': 0, 'Missed': 0}
    return ['Gone: %s.' % ', '.join(parts + lost) if parts or lost else 'There was nothing left to take.']


def _retainers(state, content):
    rules = data(content).get('Retainer') or {}
    if not rules:
        return []
    names = {str(f['Id']): str(f['Name']) for f in content.get('Factions', [])}
    lines = []
    for faction, standing in sorted(state['Standing'].items()):
        if int(standing) >= int(rules.get('Standing', 30)):
            journal.add_credits(state, int(rules['Weekly']), 'retainer', names.get(faction, faction))
            lines.append(rules.get('Text', 'Retainer from %s: %d.') % (names.get(faction, faction), int(rules['Weekly'])))
    return lines


def pay_loan(state, content, amount_text):
    loan = ensure(state)['Loan']
    if not loan or int(loan['Owed']) <= 0:
        return ['The deck is paid for.']
    try:
        amount = int(loan['Owed']) if amount_text in ('all', '') else int(amount_text)
    except ValueError:
        return ['? pay loan <amount> or pay loan all']
    amount = max(0, min(amount, int(loan['Owed']), int(state['Credits'])))
    if amount == 0:
        return ['! no credits to pay with']
    journal.add_credits(state, -amount, 'loan', 'paid down the deck')
    loan['Owed'] = int(loan['Owed']) - amount
    if loan['Owed'] <= 0:
        return [(data(content).get('Loan') or {}).get('Clear', 'The deck is paid off.')]
    return ['Paid %d on the deck. You owe %d.' % (amount, loan['Owed'])]


# ---------------------------------------------------------------- Fate cards

def fate_condition(state, content, cond):
    from . import world
    if cond.startswith('money:'):
        from . import underworld
        return underworld.has(state, content, cond[6:])
    if cond.startswith('hired:'):
        return cond[6:] in ensure_roster(state)
    return world.event_condition(state, cond)


def ensure_roster(state):
    return list((state.get('Crew') or {}).get('Roster', []))


def fate_card(state, content):
    """The card for this billing day, or None: a hash of seed and day over the cards that fit, none twice until the
    deck runs dry."""
    econ = ensure(state)
    if not econ['FateDue']:
        return None
    econ['FateDue'] = False
    cards = [c for c in data(content).get('Fate', []) if c['Id'] not in econ['FateSeen'] and fate_condition(state, content, str(c.get('Cond', '')))]
    if not cards:
        econ['FateSeen'] = []
        cards = [c for c in data(content).get('Fate', []) if fate_condition(state, content, str(c.get('Cond', '')))]
    if not cards:
        return None
    card = cards[_hash(state, state['Day'], 'fate') % len(cards)]
    econ['FateSeen'] = list(econ['FateSeen']) + [card['Id']]
    return card


def fate_events(content):
    """The Fate cards as event records (so the event choice code resolves them); Fate: True keeps them out of the
    random events."""
    return [dict(card, Weight=0, Fate=True) for card in data(content).get('Fate', [])]


# ---------------------------------------------------------------- paydata and the fence

def bag(state, content, job, value):
    """Data copied off a node goes in the bag, not the bank."""
    if int(value) <= 0:
        return []
    econ = ensure(state)
    econ['Paydata'] = list(econ['Paydata']) + [{'Faction': str(job.get('Faction', '') or 'commons'), 'Value': int(value),
                                                'Day': int(state['Day']), 'From': str(job.get('Name', 'a job'))}]
    return ['Data in the bag: about %d at the fence. Kessel buys it (City > Fence).' % int(value)]


def mood(state, content, faction):
    rules = data(content).get('Fence') or {}
    low, high = int(rules.get('MoodLow', 70)), int(rules.get('MoodHigh', 135))
    return low + _hash(state, state['Day'], faction, 'mood') % (high - low + 1)


def price(state, content, lot):
    rules = data(content).get('Fence') or {}
    fresh = max(int(rules.get('FadeFloor', 40)), 100 - int(rules.get('FadePerDay', 8)) * (int(state['Day']) - int(lot['Day'])))
    cut = int(rules.get('FixerCut', 85)) if 'odile' in ensure_roster(state) else int(rules.get('Cut', 70))
    from . import pulse
    bonus = 100 + pulse.today_pct(state, 'FenceBonus')
    return int(lot['Value']) * mood(state, content, lot['Faction']) * fresh * cut // 1000000 * bonus // 100 * 100 // standing_factor(state, content, 'fence')


def faction_name(content, faction):
    return next((str(f['Name']) for f in content.get('Factions', []) if str(f['Id']) == faction), faction)


def fence_text(state, content):
    from . import underworld
    rules = data(content).get('Fence') or {}
    lots = ensure(state)['Paydata']
    lines = [rules.get('Open', 'The fence.')]
    if not lots:
        return lines + [underworld.say(state, content, 'kessel', 'empty') or 'Your bag is empty.']
    lines.append(underworld.say(state, content, 'kessel', 'greet'))
    for n, lot in enumerate(lots, 1):
        lines.append('  %d. %s data from %s, day %d: %d cr today' % (n, faction_name(content, lot['Faction']), lot['From'], lot['Day'], price(state, content, lot)))
    best = max(lots, key=lambda l: mood(state, content, l['Faction']))
    worst = min(lots, key=lambda l: mood(state, content, l['Faction']))
    if mood(state, content, best['Faction']) >= 115:
        lines.append(underworld.say(state, content, 'kessel', 'hot', faction_name(content, best['Faction'])))
    if mood(state, content, worst['Faction']) <= 85:
        lines.append(underworld.say(state, content, 'kessel', 'cold', faction_name(content, worst['Faction'])))
    lines.append('Sell with: fence all, or fence <number>. Data loses value every day you hold it.')
    return lines


def fence(state, content, what):
    econ = ensure(state)
    lots = list(econ['Paydata'])
    if not what or what == 'list':
        return fence_text(state, content)
    if not lots:
        return ['Your bag is empty.']
    if what == 'all':
        picked = list(range(len(lots)))
    else:
        try:
            picked = [int(what) - 1]
        except ValueError:
            return ['? fence all, or fence <number>']
        if not 0 <= picked[0] < len(lots):
            return ['? there is no lot %s in the bag' % what]
    rules = data(content).get('Fence') or {}
    lines, total = [], 0
    for index in picked:
        lot = lots[index]
        paid = price(state, content, lot)
        total += paid
        lines.append(rules.get('Sold', 'Sold for %d: %s.') % (paid, '%s data from %s' % (faction_name(content, lot['Faction']), lot['From'])))
    journal.add_credits(state, total, 'fence', 'Kessel bought %d lot(s)' % len(picked))
    econ['Paydata'] = [lot for n, lot in enumerate(lots) if n not in picked]
    from . import underworld
    underworld.count(state, 'fenced', total)
    said = underworld.say(state, content, 'kessel', 'sold', total)
    return lines + ([said] if said else [])


# ---------------------------------------------------------------- clean work

def clean_adjust(state, content, payout, alarm):
    """A bonus for a quiet job, a docking for a loud one. Returns (credits, line)."""
    rules = data(content).get('Clean') or {}
    if not rules or payout <= 0:
        return 0, ''
    if int(alarm) == 0:
        bonus = payout * int(rules.get('BonusPct', 15)) // 100
        return bonus, rules.get('Bonus', 'Clean work: +%d.') % bonus
    if int(alarm) >= int(rules.get('DirtyAlarm', 5)):
        docked = payout * int(rules.get('DirtyPct', 15)) // 100
        return -docked, rules.get('Dirty', 'Docked %d.') % docked
    return 0, ''


# ---------------------------------------------------------------- homes, living, day work

def move(state, content, where):
    homes = data(content).get('Homes') or {}
    key = next((k for k, h in homes.items() if where.lower() in (k, str(h.get('Name', '')).lower())), None)
    if key is None:
        return ['? move where: %s' % ', '.join(homes)]
    econ = ensure(state)
    if key == econ['Home']:
        return ['You already live there.']
    deposit = int(homes[key].get('Deposit', 0))
    if int(state['Credits']) < deposit:
        return ['! the deposit is %d. You have %d.' % (deposit, int(state['Credits']))]
    if deposit:
        journal.add_credits(state, -deposit, 'home', 'deposit on the %s' % homes[key]['Name'].lower())
    econ['Home'] = key
    from . import underworld
    return [underworld.say(state, content, 'landlord', 'move', homes[key]['Name'].lower()), 'You move into the %s. %s Rent from now on: %d a week.' % (homes[key]['Name'].lower(), homes[key].get('Text', ''), rent(content, state))]


def live(state, content, how):
    ways = data(content).get('Life') or {}
    key = next((k for k, w in ways.items() if how.lower() in (k, str(w.get('Name', '')).lower())), None)
    if key is None:
        return ['? live how: %s' % ', '.join(ways)]
    ensure(state)['Life'] = key
    return ['From now on you live %s: %d a week. %s' % (ways[key]['Name'].lower(), int(ways[key]['Cost']), ways[key].get('Text', ''))]


def rest_bonus(state, content):
    """Resting at home: a better home rests better, and what you own does something with your day (the Sims: the
    guitar, the heavy bag, the chess set). Returns lines."""
    lines = []
    from . import world
    for good in owned_goods(state, content):
        rest = good.get('Rest') or {}
        if int(rest.get('Humanity', 0)):
            journal.add_humanity(state, int(rest['Humanity']), 'a day with the %s' % good['Name'].lower())
        if int(rest.get('Heat', 0)):
            journal.add_heat(state, int(rest['Heat']), 'a day with the %s' % good['Name'].lower())
        if rest.get('Skill'):
            lines.extend(world.use_skill(state, content, str(rest['Skill']), 'a day with the %s' % good['Name'].lower()))
    if owned_goods(state, content):
        lines.append('At home: %s.' % ', '.join(g['Name'].lower() for g in owned_goods(state, content) if g.get('Rest')) if any(g.get('Rest') for g in owned_goods(state, content)) else '')
    _rest_home(state, content)
    flat_rest(state, content)
    return [l for l in lines if l]


def _rest_home(state, content):
    place = home(content, state)
    if int(place.get('RestHeat', 0)):
        journal.add_heat(state, -int(place['RestHeat']), 'rest at the %s' % place['Name'].lower())
    if int(place.get('RestHumanity', 0)):
        journal.add_humanity(state, int(place['RestHumanity']), 'rest at the %s' % place['Name'].lower())


def raid_less(state, content):
    return int(home(content, state).get('RaidLess', 0))


def raid_safe(state, content):
    return bool(home(content, state).get('Safe'))


def work(state, content):
    rules = data(content).get('Work') or {}
    from . import briefing, life as life_module          # the city's work: City rep, no faction (owner 14:19); a career (Jones)
    pay = int(rules.get('Base', 50)) + int(rules.get('PerAct', 15)) * int(state['Act']) + min(50, int(state['Rep'].get('City', 0)) // 2)
    pay = life_module.career_pay(state, content, pay)
    from . import pulse
    pay = pay * (100 + pulse.today_pct(state, 'WorkBonus')) // 100
    journal.add_credits(state, pay, 'work', 'a day at the repair counter')
    city = briefing.city_rep(state, int(rules.get('CityRep', 2)), 'a day at the repair counter')
    from . import underworld
    lines = [rules.get('Text', 'A day of work: %d.') % pay, underworld.say(state, content, 'fen', 'work', pay),
             'City rep +%d (now %d): the city knows you do honest work. Fen pays a little more for it.' % (int(rules.get('CityRep', 2)), city)]
    lines.extend(life_module.shift(state, content))
    lines.extend(journal.add_xp(state, int(rules.get('Xp', 5)), 'a day at the repair counter'))
    return lines


def home_text(state, content):
    econ = ensure(state)
    place, way = home(content, state), life(content, state)
    loan = econ['Loan'] or {}
    from . import underworld
    lines = [underworld.say(state, content, 'landlord', 'greet'), 'HOME AND MONEY',
             'You live in the %s (%d a week) and live %s (%d a week). %s' % (place['Name'].lower(), rent(content, state), way.get('Name', '').lower(), int(way.get('Cost', 0)), place.get('Text', '')),
             'Deck loan: %s.' % ('paid off' if int(loan.get('Owed', 0)) <= 0 else 'you owe %d, %d a week%s' % (int(loan['Owed']), int(loan['Weekly']), ', %d payment(s) missed' % int(loan['Missed']) if int(loan.get('Missed', 0)) else '')),
             'A week costs %d before you earn anything. Billing day is every 7th day (day %d next).' % (weekly_out(content, state), (int(state['Day']) // 7 + 1) * 7)]
    rules = data(content).get('Retainer') or {}
    retained = [faction_name(content, f) for f, s in sorted(state['Standing'].items()) if int(s) >= int(rules.get('Standing', 999))]
    if retained:
        lines.append('On retainer with: %s (%d a week each).' % (', '.join(retained), int(rules['Weekly'])))
    if econ['Paydata']:
        lines.append('Data in the bag: %d lot(s). Kessel the fence buys it.' % len(econ['Paydata']))
    if econ['Harsh']:
        lines.append('HARDCORE: miss three deck payments and the collector strips the deck.')
    known = __import__('splithorizon.underworld', fromlist=['x']).known_as(state, content)
    if known:
        lines.append('The city knows you as %s.' % known)
    lines.append('Commands: move <capsule|walkup|loft>, live <cheap|decent|good>, pay loan <amount|all>, work (a day at the repair counter), fence, stores, pawn, den, shark.')
    return [l for l in lines if l]


# ---------------------------------------------------------------- stale programs

def stale(state, content, program):
    rules = data(content).get('Patch') or {}
    if program.get('Category') not in rules.get('Categories', []):
        return False
    patched = ensure(state)['Patched']
    pid = str(program['Id'])
    if pid not in patched:
        patched[pid] = int(state['Day'])
    return int(state['Day']) - int(patched[pid]) >= int(rules.get('StaleDays', 14))


def as_run(state, content, program):
    """The program as it runs: stale ICE patches cost a point of strength."""
    if not program or not stale(state, content, program):
        return program
    out = dict(program)
    out['Strength'] = max(1, int(program['Strength']) - 1)
    out['Name'] = program['Name'] + ' (stale)'
    return out


def patch_cost(state, content, program):
    rules = data(content).get('Patch') or {}
    return max(int(rules.get('PatchMin', 25)), int(program.get('Price', 0)) * int(rules.get('PatchPct', 25)) // 100)


def patchable(state, content, programs):
    return [p for p in programs if p and str(p['Id']) in state['Deck']['Owned'] and stale(state, content, p)]


def patch(state, content, program):
    if program is None:
        return ['? patch which program']
    if str(program['Id']) not in state['Deck']['Owned']:
        return ['! you do not own %s' % program['Name']]
    if not stale(state, content, program):
        return ['%s is up to date with the ICE it meets.' % program['Name']]
    cost = patch_cost(state, content, program)
    if int(state['Credits']) < cost:
        return ['! a patch for %s costs %d. You have %d.' % (program['Name'], cost, int(state['Credits']))]
    journal.add_credits(state, -cost, 'patch', 'patched %s' % program['Name'])
    ensure(state)['Patched'][str(program['Id'])] = int(state['Day'])
    return ['%s is patched against this month\'s ICE. %d credits.' % (program['Name'], cost)]


def bought(state, program_id):
    ensure(state)['Patched'][str(program_id)] = int(state['Day'])


# ---------------------------------------------------------------- satisfaction and goods (Jones in the Fast Lane)

def satisfaction(state, content):
    econ = ensure(state)
    if econ['Satisfaction'] is None:
        econ['Satisfaction'] = int((data(content).get('Satisfaction') or {}).get('Start', 45))
    return int(econ['Satisfaction'])


def goods_catalog(content):
    return list((data(content).get('Goods') or {}).get('Items', []))


def owned_goods(state, content):
    mine = ensure(state)['Goods']
    return [g for g in goods_catalog(content) if g['Id'] in mine]


def target(state, content):
    rules = data(content).get('Satisfaction') or {}
    econ = ensure(state)
    value = int(rules.get('Base', 35)) + int((rules.get('Life') or {}).get(econ['Life'], 0)) + int((rules.get('Home') or {}).get(econ['Home'], 0))
    from . import life as life_module
    value += sum(int(g.get('Sat', 0)) for g in owned_goods(state, content) if g['Id'] not in life_module.broken(state))
    value += int(life_module.asset_effect(state, content, 'Satisfaction') or 0)
    return max(0, min(100, value))


def settle_satisfaction(state, content):
    """Billing day: satisfaction moves halfway toward what your life supports. Says so when the tier changes."""
    if not data(content).get('Satisfaction'):
        return []
    before = satisfaction(state, content)
    goal = target(state, content)
    after = before + (goal - before) // 2 if goal >= before else before - (before - goal + 1) // 2
    ensure(state)['Satisfaction'] = max(0, min(100, after))
    return _tier_change(state, content, before)


def _tier_change(state, content, before):
    old, new = tier(content, before), tier(content, satisfaction(state, content))
    if old.get('Name') != new.get('Name'):
        return ['Satisfaction %d: %s. %s' % (satisfaction(state, content), new['Name'], new.get('Text', ''))]
    return []


def tier(content, value):
    tiers = sorted((data(content).get('Satisfaction') or {}).get('Tiers', []), key=lambda t: int(t['From']))
    return ([t for t in tiers if int(value) >= int(t['From'])] or tiers or [{'Name': '', 'PayPct': 0, 'Trace': 0}])[-1]


def performance(state, content):
    """(pay percent, trace) from how satisfied you are."""
    if not data(content).get('Satisfaction'):
        return 0, 0
    t = tier(content, satisfaction(state, content))
    return int(t.get('PayPct', 0)), int(t.get('Trace', 0))


def perform_pay(state, content, payout):
    pct = performance(state, content)[0]
    return int(payout) + int(payout) * pct // 100


def find_good(content, text):
    wanted = str(text).lower().strip()
    return next((g for g in goods_catalog(content) if wanted in (g['Id'].lower(), g['Name'].lower())), None) or \
        next((g for g in goods_catalog(content) if wanted and wanted in g['Name'].lower()), None)


def _room(state, content, good):
    order = list((data(content).get('Homes') or {}).keys())
    need = str(good.get('Needs', '') or '')
    if not need or need not in order:
        return True
    return order.index(ensure(state)['Home']) >= order.index(need)


def buy_good(state, content, good):
    econ = ensure(state)
    if good['Kind'] != 'consumable' and good['Id'] in econ['Goods']:
        return ['You already own a %s.' % good['Name'].lower()]
    if not _room(state, content, good):
        homes = data(content).get('Homes') or {}
        return ['! no room for that in the %s. It needs a %s.' % (home(content, state)['Name'].lower(), homes[good['Needs']]['Name'].lower())]
    cost = good_price(state, content, good)
    if int(state['Credits']) < cost:
        return ['! %s costs %d. You have %d.' % (good['Name'], cost, int(state['Credits']))]
    journal.add_credits(state, -cost, 'goods', good['Name'])
    before = satisfaction(state, content)
    if good['Kind'] == 'consumable':
        econ['Satisfaction'] = min(100, before + int(good.get('Boost', 0)))
        lines = ['%s. %s Satisfaction %d.' % (good['Name'], good.get('Text', ''), satisfaction(state, content))]
    else:
        econ['Goods'] = list(econ['Goods']) + [good['Id']]
        if good['Kind'] == 'luxury':
            from . import underworld
            underworld.count(state, 'luxury')
        from . import underworld
        lines = [underworld.say(state, content, 'pell', 'buy'), 'Bought: %s. %s It lifts your week from now on.' % (good['Name'].lower(), good.get('Text', ''))]
    return lines + _tier_change(state, content, before)


def goods_text(state, content):
    mine = ensure(state)['Goods']
    homes = data(content).get('Homes') or {}
    from . import underworld
    lines = [underworld.say(state, content, 'pell', 'greet'), 'STORES. Satisfaction %d of 100 (%s); your life supports %d.' % (satisfaction(state, content), tier(content, satisfaction(state, content)).get('Name', ''), target(state, content))]
    category = None
    for g in sorted(goods_catalog(content), key=lambda g: (str(g.get('Category', 'Other')), int(g['Price']))):
        if g.get('Category', 'Other') != category:
            category = g.get('Category', 'Other')
            lines.append(category.upper())
        if g['Id'] in mine:
            note = '  (yours)'
        elif not _room(state, content, g):
            note = '  (needs a %s)' % homes[g['Needs']]['Name'].lower()
        else:
            note = ''
        gain = ('+%d now' % int(g['Boost'])) if g['Kind'] == 'consumable' else ('+%d a week' % int(g['Sat']))
        does = rest_words(g)
        lines.append('  %-34s %5d cr  %-11s %s%s%s' % (g['Name'], int(g['Price']), gain, g.get('Text', ''), (' At home: %s.' % does) if does else '', note))
    lines.append('Buy with: buy <name>. Satisfaction sets your pay and your focus on a run (sheet shows how).')
    return lines


def steal_luxury(state, content):
    """A raid without a safe takes one luxury. Returns its name or ''."""
    if raid_safe(state, content):
        return ''
    econ = ensure(state)
    lux = [g for g in owned_goods(state, content) if g['Kind'] == 'luxury']
    if not lux:
        return ''
    gone = lux[_hash(state, state['Day'], 'loot') % len(lux)]
    econ['Goods'] = [g for g in econ['Goods'] if g != gone['Id']]
    return gone['Name'].lower()


def satisfaction_parts(state, content):
    """Where satisfaction comes from, for the Life window: [(source, points)] summing to the target."""
    rules = data(content).get('Satisfaction') or {}
    econ = ensure(state)
    parts = [('Being alive in Meridian', int(rules.get('Base', 35))),
             ('Living %s' % life(content, state).get('Name', '').lower(), int((rules.get('Life') or {}).get(econ['Life'], 0))),
             ('Your %s' % home(content, state).get('Name', '').lower(), int((rules.get('Home') or {}).get(econ['Home'], 0)))]
    parts += [(g['Name'], int(g.get('Sat', 0))) for g in owned_goods(state, content)]
    return parts


def rest_words(good):
    """What a good does on a day of rest at home, in words."""
    rest = good.get('Rest') or {}
    out = []
    if int(rest.get('Humanity', 0)):
        out.append('humanity %+d' % int(rest['Humanity']))
    if int(rest.get('Heat', 0)):
        out.append('heat %+d' % int(rest['Heat']))
    if rest.get('Skill'):
        out.append('practise %s' % rest['Skill'])
    return ', '.join(out)


# ---------------------------------------------------------------- the crew at your flat (owner 14:47: "your team uses the flat")

def flat_room(state, content):
    """Room for the crew: a bed for you and each of them (a capsule has one)."""
    return beds(content, state) >= 1 + roster_size(state)


def flat_favourites(state, content, member_id):
    """The things at your place this crew member likes, by name."""
    likes = ((data(content).get('Flat') or {}).get('Likes') or {}).get(member_id, [])
    return [g['Name'].lower() for g in owned_goods(state, content) if g['Id'] in likes]


def flat_rest(state, content):
    """A day of rest: mages who rest at your place (room for them) lose a little more burnout."""
    from . import crew
    rules = data(content).get('Flat') or {}
    if not rules or not flat_room(state, content):
        return []
    from . import party
    for member_id in list(crew.ensure(state)['Roster']) + (['you'] if party.primary(state) == 'mage' else []):
        record = crew.member_record(content, member_id) or {}
        cond = crew.condition(state, member_id)
        if (record.get('School') or member_id == 'you') and int(cond['Burnout']) > 0:
            cond['Burnout'] = max(0, int(cond['Burnout']) - int(rules.get('RestBurnout', 1)))
    return []


def flat_week(state, content):
    """Billing day: the crew had the run of your place. Loyalty for what they like; grumbling in a capsule."""
    from . import crew
    rules = data(content).get('Flat') or {}
    if not rules:
        return []
    lines = []
    for member_id in crew.ensure(state)['Roster']:
        record = crew.member_record(content, member_id) or {}
        cond = crew.condition(state, member_id)
        liked = flat_favourites(state, content, member_id)
        if liked and flat_room(state, content):
            cond['Loyalty'] = min(10, int(cond['Loyalty']) + int(rules.get('Loyalty', 1)))
            says = (rules.get('Says') or {}).get(member_id) or ('%s enjoyed the %%s.' % record.get('Name', member_id))
            lines.append(says % liked[0] if '%s' in says else says)
        elif not flat_room(state, content):
            cond['Loyalty'] = max(0, int(cond['Loyalty']) + int(rules.get('Cramped', -1)))
            lines.append(rules.get('CrampedText', '%s is cramped.') % record.get('Name', member_id))
            if int(cond['Loyalty']) == 0:
                lines.extend(crew.leave(state, content, member_id))
    return lines


def good_price(state, content, good):
    """Pell's price today: a sale by text takes it down; your standing with the Commons moves it (owner 14:52)."""
    from . import pulse
    sale = pulse.today_pct(state, 'StoreSale')
    return int(good['Price']) * (100 - sale) // 100 * standing_factor(state, content, 'stores') // 100


def standing_factor(state, content, where):
    """Percent of the list price at a place, by your standing with the faction that runs it (the ranks' own promise:
    distrusted, prices doubled; liked, a better deal). StandingPrices in economy.json."""
    rules = data(content).get('StandingPrices') or {}
    faction = (rules.get('Places') or {}).get(where)
    if not faction:
        return 100
    value = int(state['Standing'].get(faction, 0))
    steps = sorted(((int(k), int(v)) for k, v in (rules.get('Factor') or {}).items()), key=lambda kv: kv[0])
    out = 100
    for start, pct in steps:
        if value >= start:
            out = pct
    if where in ('fence', 'pawn'):                       # your life path and your friends: they pay you more (perks.py)
        from . import perks
        out = out * 100 // max(10, 100 + perks.value(state, 'FencePct', content=content))
    return out


# ---------------------------------------------------------------- the black market (owner, approved 15:08)

def black_market(content):
    return (data(content).get('BlackMarket') or {}).get('Items', [])


def black_text(state, content):
    lines = ['KESSEL\'S OTHER SHELF. Cheap, or not sold anywhere else. Every buy is noticed: heat.']
    for b in black_market(content):
        lines.append('  %-30s %5d cr  heat +%d  %s' % (b['Name'], int(b['Price']) * standing_factor(state, content, 'fence') // 100, int(b.get('Heat', 0)), b.get('Text', '')))
    lines.append('blackmarket buy <name>')
    return lines


def black_buy(state, content, text):
    from . import crew
    want = str(text).strip().lower()
    b = next((x for x in black_market(content) if want and (want == x['Id'] or want in x['Name'].lower())), None)
    if b is None:
        return black_text(state, content)
    price = int(b['Price']) * standing_factor(state, content, 'fence') // 100
    if int(state['Credits']) < price:
        return ['! %s is %d. You have %d.' % (b['Name'], price, int(state['Credits']))]
    journal.add_credits(state, -price, 'blackmarket', b['Name'])
    if int(b.get('Heat', 0)):
        journal.add_heat(state, int(b['Heat']), 'the black market')
    e = b.get('Effects', {})
    lines = ['Kessel wraps it in newspaper: %s.' % b['Name'].lower()]
    if e.get('Item'):
        crew.items(state).append(str(e['Item']))
        lines.append('You carry it now (items).')
    if e.get('HeatDown'):
        journal.add_heat(state, -int(e['HeatDown']), 'a clean ID chip')
        lines.append('Heat is now %d.' % int(state['Heat']))
    if e.get('Humanity'):
        journal.add_humanity(state, int(e['Humanity']), b['Name'])
    if e.get('Boost'):
        ensure(state)['Satisfaction'] = min(100, satisfaction(state, content) + int(e['Boost']))
        lines.append('Satisfaction %d.' % satisfaction(state, content))
    if e.get('Burnout'):
        for member_id in crew.ensure(state)['Roster']:
            cond = crew.condition(state, member_id)
            cond['Burnout'] = max(0, int(cond['Burnout']) + int(e['Burnout']))
    if e.get('Integrity'):
        journal.add_deck_base(state, 'integrity', int(e['Integrity']), b['Name'])
        lines.append('Deck integrity is now %d.' % int(state['Deck']['Integrity']))
    return lines
