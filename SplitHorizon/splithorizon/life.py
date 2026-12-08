"""life.py - what we took from Jones in the Fast Lane and made our own (owner 2026-11-25 15:05-15:08, approved all):
goals and a rival chasing them, a bank (and the mugging that cash invites), school, a day-job career with promotions
and clothes, things that break, travel time across Meridian, weekend outings. Data: data/life.json.
No dice anywhere: hashes of seed, day and a name."""
import json
import os
import zlib

from . import economy, journal, phone

DATA = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'data', 'life.json')


def rules(content):
    if 'Life' not in content:
        try:
            with open(DATA, encoding='utf-8') as handle:
                content['Life'] = json.load(handle)
        except (OSError, ValueError):
            content['Life'] = {}
    return content['Life']


def _hash(state, *parts):
    return zlib.crc32((':'.join([str(state['Rng']['Seed'])] + [str(p) for p in parts])).encode('utf-8'))


def ensure(state, content=None):
    life = state.setdefault('Life', {})
    if content is not None and 'Goals' not in life:
        life['Goals'] = dict(((rules(content).get('Goals') or {}).get('Default')) or {'Wealth': 10000, 'Happiness': 75, 'Skill': 20, 'Street': 150})
    life.setdefault('Goals', {'Wealth': 10000, 'Happiness': 75, 'Skill': 20, 'Street': 150})
    life.setdefault('Rival', {'Wealth': 400, 'Happiness': 45, 'Skill': 3, 'Street': 0})
    life.setdefault('Bank', 0)
    life.setdefault('Degrees', [])
    life.setdefault('Career', {'Rung': 0, 'Shifts': 0})
    life.setdefault('Clothes', {'Level': 'street', 'Since': int(state.get('Day', 1))})
    life.setdefault('Broken', [])
    life.setdefault('DeckBroken', False)
    life.setdefault('Won', False)
    return life


# ---------------------------------------------------------------- goals and the rival

def standing_now(state, content):
    """Where you stand on the four goals: {Wealth, Happiness, Skill, Street}."""
    from . import finance
    return {'Wealth': int(finance.summary(state, content)['Net']), 'Happiness': economy.satisfaction(state, content),
            'Skill': sum(int(v) for v in state.get('Skills', {}).values()), 'Street': int(state['Rep']['Street'])}


def set_goals(state, content, words):
    life = ensure(state, content)
    if len(words) == 4 and all(w.isdigit() for w in words):
        life['Goals'] = {'Wealth': int(words[0]), 'Happiness': min(100, int(words[1])), 'Skill': int(words[2]), 'Street': int(words[3])}
        return ['Your goals: wealth %d, happiness %d, skill %d, street %d. Reach all four and the city is yours.' % tuple(life['Goals'][k] for k in ('Wealth', 'Happiness', 'Skill', 'Street'))]
    return goals_text(state, content)


def goals_text(state, content):
    life = ensure(state, content)
    g = rules(content).get('Goals') or {}
    now = standing_now(state, content)
    rival = (g.get('Rival') or {}).get('Name', 'Your rival')
    lines = ['GOALS (goals <wealth> <happiness> <skill> <street> to set your own). Reach all four and the city is yours.']
    for key in ('Wealth', 'Happiness', 'Skill', 'Street'):
        goal = int(life['Goals'][key])
        lines.append('  %-10s you %6d / %-6d %3d%%   %s %6d   (%s)' % (key, now[key], goal, min(100, 100 * now[key] // max(1, goal)), rival.split("'")[1] if "'" in rival else rival,
                                                                    int(life['Rival'][key]), g.get(key, '')))
    if life['Won']:
        lines.append('You have WON the city. The story goes on if you want it.')
    return lines


def _check_won(state, content):
    life = ensure(state, content)
    if life['Won']:
        return []
    now = standing_now(state, content)
    if all(now[k] >= int(life['Goals'][k]) for k in life['Goals']):
        life['Won'] = True
        state['Flags'] = list(state['Flags']) + ['won-city']
        phone.text(state, 'Marrow', 'Wealth, the good life, the skills, the name. You did all of it. Meridian is yours, as much as it is anyone\'s.')
        return ['YOU HAVE WON THE CITY: every goal reached. The story goes on if you want it.']
    rival = life['Rival']
    if all(int(rival[k]) >= int(life['Goals'][k]) for k in life['Goals']) and 'rival-won' not in state['Flags']:
        state['Flags'] = list(state['Flags']) + ['rival-won']
        name = ((rules(content).get('Goals') or {}).get('Rival') or {}).get('Name', 'Your rival')
        return ['%s reached every goal first. The city noticed. You can still finish; it will not be first.' % name]
    return []


def _rival_week(state, content):
    g = (rules(content).get('Goals') or {}).get('Rival') or {}
    life = ensure(state, content)
    week = int(state['Day']) // 7
    spread = int(g.get('Spread', 40))
    for key, base in (g.get('Weekly') or {}).items():
        wobble = 100 - spread + _hash(state, 'rival', week, key) % (2 * spread + 1)
        life['Rival'][key] = int(life['Rival'].get(key, 0)) + int(base) * wobble // 100
    life['Rival']['Happiness'] = min(100, int(life['Rival']['Happiness']))
    says = g.get('Says') or []
    if says and _hash(state, 'rival-says', week) % 2 == 0:
        phone.text(state, g.get('Name', 'Jones'), says[_hash(state, 'rival-line', week) % len(says)].split('> ', 1)[-1])


# ---------------------------------------------------------------- the bank and the mugging

def bank_text(state, content):
    b = rules(content).get('Bank') or {}
    life = ensure(state, content)
    return ['%s. In the bank: %d (%d%% a week, safe from raids and goons). In your pocket: %d.' % (b.get('Name', 'The bank'), int(life['Bank']), int(b.get('Interest', 1)), int(state['Credits'])),
            'deposit <amount|all>, withdraw <amount|all>. Cash over %d may be mugged on the way home.' % int(b.get('MugFrom', 800))]


def move_money(state, content, verb, words):
    life = ensure(state, content)
    have = int(state['Credits']) if verb == 'deposit' else int(life['Bank'])
    text = words[0] if words else ''
    amount = have if text in ('all', '') else (int(text) if text.isdigit() else -1)
    if amount <= 0 or amount > have:
        return ['? %s <amount|all> (you have %d %s)' % (verb, have, 'in your pocket' if verb == 'deposit' else 'in the bank')]
    if verb == 'deposit':
        journal.add_credits(state, -amount, 'bank', 'deposited')
        life['Bank'] = int(life['Bank']) + amount
    else:
        life['Bank'] = int(life['Bank']) - amount
        journal.add_credits(state, amount, 'bank', 'withdrew')
    return ['%s %d. Bank %d, pocket %d.' % ('Deposited' if verb == 'deposit' else 'Withdrew', amount, int(life['Bank']), int(state['Credits']))]


def night(state, content):
    """A new day: cash you carried home may have been mugged off you."""
    b = rules(content).get('Bank') or {}
    life = ensure(state, content)
    was_out, life['Out'] = bool(life.get('Out')), False
    if not b or not was_out or int(state['Credits']) <= int(b.get('MugFrom', 800)):
        return []                                         # only cash carried across the city yesterday is at risk
    chance = int(b.get('MugChance', 8))
    from . import crew
    gun = any((crew.member_record(content, m) or {}).get('Class') == 'Gun' for m in crew.ensure(state)['Roster'])
    if gun or economy.ensure(state)['Home'] != 'capsule':
        chance //= 2
    from . import dice
    roll = _hash(state, 'mug', state['Day']) % 20 + 1           # the mugger's d20 against your guard (owner 00:22)
    dc = dice.dc_from_percent(chance)
    if not dice.passed(roll, [], dc):
        return []
    taken = int(state['Credits']) * int(b.get('MugPct', 30)) // 100
    journal.add_credits(state, -taken, 'mugged', 'on the way home')
    return dice.check_lines('A mugger on the ferry', roll, [], dc, 'your guard DC', 'THEY GOT YOU', 'missed',
                            note=' (higher with a Gun on the crew or a safer home)') + [
        'Somebody followed you home from the ferry. They took %d. The bank would not have let them.' % taken]


# ---------------------------------------------------------------- school

def school_text(state, content):
    s = rules(content).get('School') or {}
    life = ensure(state, content)
    lines = ['%s. Night classes: money and days; a skill rank and maybe a degree.' % s.get('Name', 'The Poly')]
    for c in s.get('Courses', []):
        lines.append('  %-36s %5d cr  %d day(s)  %s +%d%s' % (c['Name'], int(c['Price']), int(c['Days']), c['Skill'], int(c['Ranks']),
                                                          ('  degree: %s%s' % (c['Degree'], ' (yours)' if c['Degree'] in life['Degrees'] else '')) if c['Degree'] else ''))
    lines.append('enroll <course>. Your degrees: %s.' % (', '.join(life['Degrees']) or 'none yet'))
    return lines


def enroll(state, content, text):
    from . import world
    s = rules(content).get('School') or {}
    course = next((c for c in s.get('Courses', []) if text and (text.lower() in (c['Id'], c['Name'].lower()) or text.lower() in c['Name'].lower())), None)
    if course is None:
        return school_text(state, content)
    from . import perks
    fee = perks.pct(int(course['Price']), perks.value(state, 'SchoolPct', content=content))
    if int(state['Credits']) < fee:
        return ['! %s costs %d. You have %d.' % (course['Name'], fee, int(state['Credits']))]
    journal.add_credits(state, -fee, 'school', course['Name'])
    lines = ['You sit through %s: %d night(s) at %s.' % (course['Name'], int(course['Days']), s.get('Name', 'the Poly'))]
    for _ in range(int(course['Days'])):
        lines.extend(world.new_day(state, content))
    lines.extend(journal.add_skill(state, course['Skill'], int(course['Ranks']), 'a course: ' + course['Name']))
    life = ensure(state, content)
    if course['Degree'] and course['Degree'] not in life['Degrees']:
        life['Degrees'] = list(life['Degrees']) + [course['Degree']]
        lines.append('A certificate: %s. Some employers ask for it.' % course['Degree'])
    return lines


# ---------------------------------------------------------------- careers and clothes

def ladder(content):
    return (rules(content).get('Careers') or {}).get('Ladder') or []


def clothes_rank(content, level):
    levels = (rules(content).get('Clothes') or {}).get('Levels') or ['street', 'smart', 'corp']
    return levels.index(level) if level in levels else 0


def career_pay(state, content, fen_pay):
    rung = ladder(content)[ensure(state, content)['Career']['Rung']] if ladder(content) else {'Pay': 0}
    return int(rung.get('Pay', 0)) or int(fen_pay)


def shift(state, content):
    """A day's work done: count it, and see whether a promotion is due. Returns lines."""
    life = ensure(state, content)
    career = life['Career']
    career['Shifts'] = int(career['Shifts']) + 1
    steps = ladder(content)
    if int(career['Rung']) + 1 >= len(steps):
        return []
    nxt = steps[int(career['Rung']) + 1]
    missing = []
    if int(career['Shifts']) < int(nxt.get('Shifts', 0)):
        return []
    if nxt.get('Degree') and nxt['Degree'] not in life['Degrees']:
        missing.append('a %s certificate (the Poly)' % nxt['Degree'])
    if clothes_rank(content, life['Clothes']['Level']) < clothes_rank(content, nxt.get('Clothes', 'street')):
        missing.append('%s clothes' % nxt.get('Clothes'))
    if missing:
        if int(career['Shifts']) == int(nxt.get('Shifts', 0)):
            phone.text(state, 'Auntie Fen', 'You are good enough for %s. They will want %s first.' % (nxt['Name'], ' and '.join(missing)))
        return []
    career['Rung'], career['Shifts'] = int(career['Rung']) + 1, 0
    phone.text(state, nxt['Name'].split(', ')[-1], 'Welcome aboard. You start tomorrow as %s: %d a day.' % (nxt['Name'].split(',')[0].lower(), int(nxt['Pay'])))
    return ['PROMOTED: %s, %d a day.' % (nxt['Name'], int(nxt['Pay']))]


def career_text(state, content):
    life = ensure(state, content)
    steps = ladder(content)
    rung = int(life['Career']['Rung'])
    lines = ['CAREER: %s (%d shift(s) at this rung). Clothes: %s.' % (steps[rung]['Name'] if steps else 'Fen\'s', int(life['Career']['Shifts']), life['Clothes']['Level'])]
    for n, step in enumerate(steps):
        mark = 'you' if n == rung else ('    ' if n > rung else 'done')
        lines.append('  %-4s %-36s %s  after %d shifts%s, %s clothes' % (mark, step['Name'], ('%d a day' % int(step['Pay'])) if int(step['Pay']) else 'Fen\'s rate',
                                                                       int(step['Shifts']), (', ' + step['Degree']) if step['Degree'] else '', step['Clothes']))
    c = rules(content).get('Clothes') or {}
    lines.append('clothes smart (%d) or clothes corp (%d): they wear out in %d days.' % (int((c.get('Price') or {}).get('smart', 260)), int((c.get('Price') or {}).get('corp', 900)), int(c.get('Wear', 28))))
    return lines


def buy_clothes(state, content, level):
    c = rules(content).get('Clothes') or {}
    price = (c.get('Price') or {}).get(level)
    if price is None:
        return career_text(state, content)
    from . import economy as eco
    cost = int(price) * eco.standing_factor(state, content, 'stores') // 100
    if int(state['Credits']) < cost:
        return ['! %s clothes cost %d. You have %d.' % (level, cost, int(state['Credits']))]
    journal.add_credits(state, -cost, 'clothes', '%s clothes' % level)
    ensure(state, content)['Clothes'] = {'Level': level, 'Since': int(state['Day'])}
    return ['You buy %s clothes at Pell\'s: %d. They will last about %d days.' % (level, cost, int(c.get('Wear', 28)))]


# ---------------------------------------------------------------- breakdowns, food, the week

def week(state, content):
    """Billing day: interest, the rival's week, breakdowns, worn clothes, and whether anyone has won."""
    life = ensure(state, content)
    lines = []
    b = rules(content).get('Bank') or {}
    if int(life['Bank']) > 0:
        interest = int(life['Bank']) * int(b.get('Interest', 1)) // 100
        life['Bank'] = int(life['Bank']) + interest
        if interest:
            lines.append('%s pays %d interest. In the bank: %d.' % (b.get('Name', 'The bank'), interest, int(life['Bank'])))
    br = rules(content).get('Breakdowns') or {}
    for good in economy.owned_goods(state, content):
        if good['Id'] not in life['Broken'] and _hash(state, 'break', state['Day'], good['Id']) % 100 < int(br.get('Chance', 6)):
            life['Broken'] = list(life['Broken']) + [good['Id']]
            lines.append('Your %s broke. It does nothing for you until you repair it (repair %s).' % (good['Name'].lower(), good['Id']))
    if not life['DeckBroken'] and _hash(state, 'deck-break', state['Day']) % 100 < int(br.get('DeckChance', 5)):
        life['DeckBroken'] = True
        journal.add_deck_base(state, 'integrity', -1, 'a part in the deck gave out')
        lines.append('A part in your deck gave out: integrity -1 until you repair it (repair deck, %d).' % int(br.get('DeckRepair', 180)))
    c = rules(content).get('Clothes') or {}
    if life['Clothes']['Level'] != 'street' and int(state['Day']) - int(life['Clothes']['Since']) >= int(c.get('Wear', 28)):
        levels = c.get('Levels') or ['street', 'smart', 'corp']
        life['Clothes'] = {'Level': levels[max(0, levels.index(life['Clothes']['Level']) - 1)], 'Since': int(state['Day'])}
        lines.append('Your good clothes are worn out. You are back to %s.' % life['Clothes']['Level'])
    lines.extend(assets_week(state, content))
    _rival_week(state, content)
    lines.extend(_check_won(state, content))
    return lines


def repair(state, content, what):
    br = rules(content).get('Breakdowns') or {}
    life = ensure(state, content)
    if what == 'deck':
        if not life['DeckBroken']:
            return ['The deck is fine.']
        from . import perks
        cost = perks.pct(int(br.get('DeckRepair', 180)), perks.value(state, 'RepairPct', content=content))
        if int(state['Credits']) < cost:
            return ['! the repair is %d. You have %d.' % (cost, int(state['Credits']))]
        journal.add_credits(state, -cost, 'repair', 'the deck, at Fen\'s')
        journal.add_deck_base(state, 'integrity', 1, 'the deck repaired')
        life['DeckBroken'] = False
        return ['Fen fixes the deck: %d. Integrity back.' % cost]
    good = economy.find_good(content, what) if what else None
    if good is None or good['Id'] not in life['Broken']:
        broken = [g['Name'].lower() for g in economy.owned_goods(state, content) if g['Id'] in life['Broken']]
        return ['Broken: %s.%s' % (', '.join(broken) or 'nothing', ' The deck too.' if life['DeckBroken'] else '')]
    from . import perks
    cost = perks.pct(int(good['Price']) * int(br.get('RepairPct', 25)) // 100, perks.value(state, 'RepairPct', content=content))
    if int(state['Credits']) < cost:
        return ['! the repair is %d. You have %d.' % (cost, int(state['Credits']))]
    journal.add_credits(state, -cost, 'repair', good['Name'])
    life['Broken'] = [g for g in life['Broken'] if g != good['Id']]
    return ['Your %s works again: %d.' % (good['Name'].lower(), cost)]


def broken(state):
    return list((state.get('Life') or {}).get('Broken', []))


def food_spoil_pct(state, content):
    br = rules(content).get('Breakdowns') or {}
    fridge = set(br.get('Fridge') or [])
    owned = {g for g in economy.ensure(state)['Goods'] if g not in broken(state)}
    return 0 if fridge & owned else int(br.get('Spoil', 15))


# ---------------------------------------------------------------- travel and weekends

def travel_hours(state, content, verb):
    t = rules(content).get('Travel') or {}
    place = (t.get('Places') or {}).get(verb)
    home = (t.get('Home') or {}).get(economy.ensure(state)['Home'])
    if not place or not home or place == home or asset_effect(state, content, 'NoTravel'):
        return 0
    ensure(state, content)['Out'] = True                  # you crossed the city today, with whatever is in your pocket
    return int(t.get('Hours', 1))


def weekend_offer(state, content):
    """Saturdays and Sundays: an outing by text."""
    from . import pulse
    outings = (rules(content).get('Weekends') or {}).get('Outings') or []
    if not outings or int(state['Day']) % 7 not in (6, 0):
        return
    o = outings[_hash(state, 'outing', state['Day']) % len(outings)]
    p = pulse.ensure(state)
    n = int(p['Next'])
    p['Next'] = n + 1
    p['Offers'] = p['Offers'] + [{'N': n, 'Id': 'outing:%s' % o['Id'], 'Day': int(state['Day'])}]
    pulse.queue(state, 10, 'Weekend', '%s %d cr.  [offer %d: reply %d yes, or reply %d no]' % (o['Text'], int(o['Price']), n, n, n))


def outing_record(content, offer_id):
    oid = offer_id.split(':', 1)[1]
    o = next((x for x in (rules(content).get('Weekends') or {}).get('Outings', []) if x['Id'] == oid), None)
    if o is None:
        return None
    return {'Id': offer_id, 'From': 'Weekend', 'Text': o['Text'], 'Yes': 'Have a good one.', 'No': 'Next weekend, then.', 'Effects': {'Credits': -int(o['Price']), 'Lift': int(o['Lift'])}}


# ---------------------------------------------------------------- big purchases (owner, approved 15:08)

def assets_catalog(content):
    return (rules(content).get('Assets') or {}).get('Items', [])


def owned_assets(state, content):
    mine = ensure(state, content).setdefault('Assets', [])
    return [a for a in assets_catalog(content) if a['Id'] in mine]


def asset_effect(state, content, key):
    """The sum (or the truth) of an effect across what you own."""
    values = [a['Effects'].get(key) for a in owned_assets(state, content) if key in a.get('Effects', {})]
    if not values:
        return 0
    if all(isinstance(v, bool) for v in values):
        return any(values)
    if all(isinstance(v, str) for v in values):
        return values
    return sum(int(v) for v in values)


def assets_text(state, content):
    mine = ensure(state, content).setdefault('Assets', [])
    lines = ['BIG PURCHASES: things that change your game for good. acquire <name>.']
    for a in assets_catalog(content):
        status = 'yours' if a['Id'] in mine else ('from act %d' % int(a['Act']) if int(state['Act']) < int(a['Act']) else '%d cr' % int(a['Price']))
        lines.append('  %-32s %-12s %s' % (a['Name'], status, a['Text']))
    return lines


def acquire(state, content, text):
    want = str(text).strip().lower()
    a = next((x for x in assets_catalog(content) if want and (want == x['Id'] or want in x['Name'].lower())), None)
    if a is None:
        return assets_text(state, content)
    life = ensure(state, content)
    mine = life.setdefault('Assets', [])
    if a['Id'] in mine:
        return ['It is already yours.']
    if int(state['Act']) < int(a['Act']):
        return ['! not yet: from act %d.' % int(a['Act'])]
    if int(state['Credits']) < int(a['Price']):
        return ['! %s is %d. You have %d (the bank can help: withdraw).' % (a['Name'], int(a['Price']), int(state['Credits']))]
    journal.add_credits(state, -int(a['Price']), 'asset', a['Name'])
    life['Assets'] = list(mine) + [a['Id']]
    lines = ['Yours: %s. %s' % (a['Name'], a['Text'])]
    e = a.get('Effects', {})
    if e.get('DeckPaid'):
        loan = economy.ensure(state).get('Loan') or {}
        if int(loan.get('Owed', 0)) > 0:
            loan['Owed'] = 0
            lines.append('Marrow tears up the deck note. MARROW> Partners do not owe each other for furniture.')
    for faction, amount in (e.get('Standing') or {}).items():
        journal.add_standing_direct(state, faction, int(amount), a['Name'])
    from . import news
    news.post(state, 'underground', 'Word is a runner just bought %s. Money like that gets noticed.' % a['Name'].lower())
    return lines


def assets_week(state, content):
    weekly = asset_effect(state, content, 'Weekly')
    if weekly:
        journal.add_credits(state, int(weekly), 'asset', 'what you own pays')
        return ['What you own pays %d this week.' % int(weekly)]
    return []
