"""studio.py - build your own programs and apps (owner 2026-11-25 14:43: a crafting system, Game Dev Tycoon style).

A project takes three days, one choice a day: Design, Code, Test. Each day earns points from your deckcraft, a hash
of the day (never the random stream) and the gear you own (a real-wood desk, a synth...). The choice puts the day's
points on an axis. At the end: a program you can load (and list on the Grid), or a phone app that only sells; the
reviewers score it; it sells every billing week, less each week. Factions commission work too: theirs, not yours.
"""
import json
import os
import zlib

from . import journal

DATA = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'data', 'studio.json')


def rules(content):
    if 'Studio' not in content:
        try:
            with open(DATA, encoding='utf-8') as handle:
                content['Studio'] = json.load(handle)
        except (OSError, ValueError):
            content['Studio'] = {}
    return content['Studio']


def table(section):
    return {k: v for k, v in (section or {}).items() if not k.startswith('_')}


def ensure(state):
    s = state.setdefault('Studio', {})
    s.setdefault('Project', None)
    s.setdefault('Released', [])
    s.setdefault('Programs', [])
    s.setdefault('Commissions', {'Week': -1, 'Offers': []})
    s.setdefault('Made', 0)
    return s


def _hash(state, *parts):
    return zlib.crc32((':'.join([str(state['Rng']['Seed'])] + [str(p) for p in parts])).encode('utf-8'))


def merge(state, content):
    """Your own programs join the program list (on start, on load, and when one is made)."""
    have = {p['Id'] for p in content['Programs']}
    for record in ensure(state)['Programs']:
        if record['Id'] not in have:
            content['Programs'].append(dict(record))


def week(state):
    return (int(state['Day']) - 1) // 7 + 1


# ---------------------------------------------------------------- commissions

def commissions(state, content):
    s = ensure(state)
    book = s['Commissions']
    if book['Week'] != week(state):
        r = rules(content)
        c = r.get('Commissions') or {}
        corps = [f for f in content['Factions'] if f.get('Kind') == 'corp']
        offers = []
        for k in range(int(c.get('PerWeek', 2))):
            h = _hash(state, 'commission', week(state), k)
            faction = corps[h % len(corps)]
            if h % 2:
                kinds = sorted(table(r.get('Programs')))
                what = {'Kind': 'program', 'Category': kinds[(h // 7) % len(kinds)]}
            else:
                genres = sorted(table(r.get('Apps')))
                what = {'Kind': 'app', 'Category': genres[(h // 7) % len(genres)]}
            low, high = (c.get('MinScore') or [5, 7])[:2]
            tier = min(3, int(state['Act']))
            offers.append(dict(what, Id='w%d-%d' % (week(state), k), Faction=faction['Id'], FactionName=faction['Name'], Tier=tier,
                               MinScore=int(low) + (h // 11) % (int(high) - int(low) + 1), Pay=int(c.get('Pay', 450)) * tier, Taken=False))
        book['Week'], book['Offers'] = week(state), offers
    return book['Offers']


# ---------------------------------------------------------------- a project

def start(state, content, words):
    """craft program <category> [protocol] | craft app <genre> | craft for <commission number>"""
    s = ensure(state)
    if s['Project'] is not None:
        return ['? you are already building %s. Finish it or scrap it.' % s['Project']['Title']]
    r = rules(content)
    words = [w.lower() for w in words]
    target = None
    if words[:1] == ['for'] and len(words) > 1 and words[1].isdigit():
        offers = commissions(state, content)
        n = int(words[1])
        if not 1 <= n <= len(offers) or offers[n - 1]['Taken']:
            return ['? no open commission %s' % words[1]]
        target = offers[n - 1]
        words = [target['Kind'], target['Category'].lower()]
    if len(words) < 2 or words[0] not in ('program', 'app'):
        return studio_text(state, content)
    kind = words[0]
    pool = table(r.get('Programs') if kind == 'program' else r.get('Apps'))
    category = next((k for k in pool if k.lower() == words[1]), None)
    if category is None:
        return ['? a %s can be: %s' % (kind, ', '.join(pool))]
    protocol = ''
    if kind == 'program':
        protocols = pool[category].get('Protocols') or ['']
        protocol = next((p for p in protocols if len(words) > 2 and p == words[2]), protocols[_hash(state, 'proto', state['Day']) % len(protocols)])
    title = ('%s %s%s' % (('a %s' % protocol) if protocol else 'a', category.lower(), ' program' if kind == 'program' else ' app')).replace('a a', 'an a')
    costs = r.get('Costs') or {}                         # crafting has costs (owner 00:33)
    tier = max(1, min(3, int(state.get('Act', 1))))
    setup = 0 if target is not None else (int(pool[category].get('Price', 400)) * tier * int(costs.get('ProgramPct', 25)) // 100 if kind == 'program' else int(costs.get('App', 150)))
    if int(state['Credits']) < setup + day_cost(state, content):
        return ['! setting up %s costs %d, and each day %d. You have %d.' % (title, setup, day_cost(state, content), int(state['Credits']))]
    if setup:
        journal.add_credits(state, -setup, 'studio', 'start-up for ' + title)
    if target is not None:
        target['Taken'] = True
        title += ' for %s' % target['FactionName']
    s['Project'] = {'Kind': kind, 'Category': category, 'Protocol': protocol, 'Phase': 0, 'Axes': {}, 'Bugs': 3, 'Title': title,
                    'For': dict(target) if target else None, 'Started': int(state['Day'])}
    return ['You start %s%s. Three days: Design, Code, Test, %d a day. One choice each day.' % (title, ' (start-up %d)' % setup if setup else ' (the client pays the start-up)',
                                                                                                    day_cost(state, content)), phase_text(state, content)]


def day_cost(state, content):
    costs = rules(content).get('Costs') or {}
    return int(costs.get('Day', 30)) + int(costs.get('DayPerAct', 10)) * int(state.get('Act', 1))


def phase(content, project):
    phases = rules(content).get('Phases') or []
    return phases[project['Phase']] if project and project['Phase'] < len(phases) else None


def phase_text(state, content):
    project = ensure(state)['Project']
    p = phase(content, project)
    if p is None:
        return ''
    return '%s day: %s' % (p['Name'], ' / '.join('%s (develop %s)' % (c['Label'], c['Id']) for c in p['Choices']))


def points(state, content, gear_ids):
    r = rules(content)
    rank = journal.skill_rank(state, 'deckcraft')
    luck = _hash(state, 'dev', state['Day'], ensure(state)['Made']) % (int(r.get('Luck', 2)) + 1)
    gear = sum(1 for g in r.get('Gear', []) if g in gear_ids)
    return int(r.get('Base', 2)) + rank // 2 + luck + gear


def develop(state, content, choice_id):
    """A day of work on the project. Returns lines; the last phase releases it."""
    from . import economy, world
    s = ensure(state)
    project = s['Project']
    if project is None:
        return ['? no project. craft program <kind> or craft app <genre>.']
    p = phase(content, project)
    choice = next((c for c in p['Choices'] if c['Id'] == choice_id), None)
    if choice is None:
        return ['? %s: %s' % (p['Name'], ', '.join(c['Id'] for c in p['Choices']))]
    cost = day_cost(state, content)
    if int(state['Credits']) < cost:
        return ['! a day in the studio costs %d (cloud time and coffee); you have %d' % (cost, int(state['Credits']))]
    journal.add_credits(state, -cost, 'studio', 'a day on ' + str(project['Title']))
    earned = points(state, content, economy.ensure(state)['Goods']) + int(project.get('Fans', 0))
    axis = choice['Axis']
    if axis == 'clean':
        project['Bugs'] = max(0, int(project['Bugs']) - 2)
    elif axis == 'polish':
        project['Bugs'] = max(0, int(project['Bugs']) - 2)
        project['Axes']['polish'] = int(project['Axes'].get('polish', 0)) + earned
    elif axis == 'ship':
        project['Bugs'] = int(project['Bugs']) + 1
    else:
        project['Axes'][axis] = int(project['Axes'].get(axis, 0)) + earned
    project['Points'] = int(project.get('Points', 0)) + earned
    project['Phase'] = int(project['Phase']) + 1
    lines = ['%s: %s. %d points today (deckcraft, luck and your gear). The day cost %d.' % (p['Name'], choice['Label'], earned, cost)]
    lines.extend(world.use_skill(state, content, 'deckcraft', 'a day in the studio'))
    if phase(content, project) is None:
        lines.extend(finish_update(state, content) if project.get('Update') else release(state, content))
    else:
        lines.append(phase_text(state, content))
    lines.extend(world.new_day(state, content))
    return lines


def scrap(state):
    s = ensure(state)
    if s['Project'] is None:
        return ['Nothing to scrap.']
    title = s['Project']['Title']
    s['Project'] = None
    return ['You scrap %s. Some ideas are better as ideas.' % title]


def score(state, content, project):
    """The review average (1-10): points against the tier's bar, less the bugs; a little different per reviewer."""
    bar = 6 + 3 * min(3, int(state['Act']))            # a novice with no gear scores about 5; skill and gear lift it
    raw = 10.0 * float(project.get('Points', 0)) / (bar * 3 / 2.0) - 1.2 * int(project['Bugs']) + int(project['Axes'].get('polish', 0)) / 3.0
    return max(1, min(10, int(round(raw))))


def release(state, content):
    from . import phone
    s = ensure(state)
    r = rules(content)
    project = s['Project']
    s['Project'] = None
    s['Made'] = int(s['Made']) + 1
    avg = score(state, content, project)
    top = int((r.get('Sequels') or {}).get('StrengthMax', 9))
    reviews = [max(1, min(10, avg + (_hash(state, 'review', s['Made'], name) % 3) - 1)) for name in r.get('Reviews', [])]
    tier = min(3, int(state['Act']))
    name = ('%s %s' % (project['Sequel'], ['II', 'III', 'IV', 'V'][min(3, int(project.get('Generation', 2)) - 2)])) if project.get('Sequel') else _name(state, project)
    lines = ['RELEASED: %s, %s. Reviews: %s (average %d).' % (name, project['Title'], ', '.join('%s %d' % (n, v) for n, v in zip(r.get('Reviews', []), reviews)), avg)]
    record = None
    if project['Kind'] == 'program':
        base = table(r.get('Programs'))[project['Category']]
        ax = project['Axes']
        record = {'Id': 'my-%d-%d' % (int(state['Rng']['Seed']) % 100000, s['Made']), 'Name': name, 'Category': project['Category'], 'Version': 1,
                  'Strength': min(top, int(base['Strength']) + 2 * (tier - 1) + int(ax.get('power', 0)) // 3),        # Gandor 2026-12-22: nothing above the shop's best
                  'MemoryCost': max(1, int(base['MemoryCost']) - int(ax.get('light', 0)) // 4),
                  'Ticks': max(1, int(base['Ticks']) - int(ax.get('fast', 0)) // 4),
                  'Cooldown': 1, 'Noise': max(0, int(base['Noise']) - int(ax.get('quiet', 0)) // 4) + (1 if int(project['Bugs']) >= 3 else 0),
                  'Legal': True, 'Price': int(base['Price']) * tier * avg // 7, 'Tier': tier, 'Protocol': project['Protocol'],
                  'Description': 'Your own work. %s.' % ('Reviewers liked it' if avg >= 7 else ('It has bugs' if project['Bugs'] >= 3 else 'It does the job')), 'Crafted': True}
        lines.append('%s: strength %d, memory %d, ticks %d, noise %d%s.' % (name, record['Strength'], record['MemoryCost'], record['Ticks'], record['Noise'],
                                                                          ', %s' % record['Protocol'] if record['Protocol'] else ''))
    target = project.get('For')
    if target:
        met = avg >= int(target['MinScore'])
        pay = int(target['Pay']) if met else int(target['Pay']) // 2
        journal.add_credits(state, pay, 'commission', '%s for %s' % (name, target['FactionName']))
        moved = journal.add_standing_direct(state, target['Faction'], int((r.get('Commissions') or {}).get('Standing', 6)) if met else 1, 'commissioned work: ' + name)
        lines.append('%s takes it%s. They pay %d; standing %+d. It is theirs now: not yours to load or sell.' % (
            target['FactionName'], '' if met else ' (they wanted %d and say so)' % int(target['MinScore']), pay, moved))
        phone.text(state, target['FactionName'], 'Received: %s. %s' % (name, 'Good work. We will remember.' if met else 'Not what we asked for. Half, as agreed.'))
        return lines
    if record is not None:
        s['Programs'] = list(s['Programs']) + [record]
        merge(state, content)
        state['Deck']['Owned'] = list(state['Deck']['Owned']) + [record['Id']]
        from . import economy
        economy.bought(state, record['Id'])
        lines.append('It is yours: load it from the deck. It is also on %s.' % (r.get('Store') or {}).get('Name', 'the Grid'))
    store = r.get('Store') or {}
    near = [x for x in s['Released'] if x['Kind'] == project['Kind'] and x['Category'] == project['Category']
            and week(state) - int(x['Week']) < int(store.get('SameGenreWeeks', 4))]
    crowd = int(store.get('SameGenrePct', 50)) if near else 100      # Gandor C9: the Grid is small
    if near:
        grid = str(store.get('Name', 'the Grid'))
        lines.append('%s already has your %s %s from %s. The Grid is small: this one sells to %d%% of the market.' % (
            grid[:1].upper() + grid[1:], project['Category'].lower(), project['Kind'], near[-1]['Name'], crowd))
    s['Released'] = list(s['Released']) + [{'Name': name, 'Kind': project['Kind'], 'Category': project['Category'], 'Score': avg, 'Fans': int(project.get('FanSales', 100)),
                                             'MarketPct': crowd,
                                             'Cracked': False, 'Generation': int(project.get('Generation', 1)),
                                             'Week': week(state), 'Price': (record or {}).get('Price') or int(table(r.get('Apps')).get(project['Category'], {}).get('Price', 4)),
                                             'Sold': 0, 'Earned': 0}]
    phone.text(state, (r.get('Store') or {}).get('Name', 'the Grid').title(), '%s is live. Average review %d.' % (name, avg))
    from . import news
    news.release(state, content, name, '%s %s' % (project['Category'].lower(), project['Kind']), avg)
    return lines


def _name(state, project):
    first = ['Night', 'Salt', 'Rain', 'Glass', 'Tide', 'Wire', 'Ghost', 'Harbor', 'Neon', 'Static', 'Ferry', 'Ash']
    second = {'Breaker': ['Pry', 'Key', 'Hammer', 'Wedge'], 'Stealth': ['Veil', 'Fog', 'Step', 'Drift'], 'Scanner': ['Eye', 'Sounder', 'Lamp', 'Gauge'],
              'Decoy': ['Puppet', 'Echo', 'Lure', 'Double']}.get(project['Category'], ['Chat', 'Pal', 'Go', 'Link', 'Pocket', 'Pulse'])
    h = _hash(state, 'name', ensure(state)['Made'], project['Category'])
    return first[h % len(first)] + second[(h // 13) % len(second)]


# ---------------------------------------------------------------- sales (billing day)

def demand(state, category, wk):
    return 60 + _hash(state, 'demand', wk, category) % 81


def week_sales(state, content):
    """Billing day: every release sells a week's copies on the Grid, fewer each week. Returns lines."""
    from . import phone
    s = ensure(state)
    r = rules(content)
    store = r.get('Store') or {}
    cut, decay = int(store.get('Cut', 30)), int(store.get('Decay', 50))
    apps = table(r.get('Apps'))
    lines, total = [], 0
    for item in s['Released']:
        age = week(state) - int(item['Week'])
        if age < 0:
            continue
        market = int(apps.get(item['Category'], {}).get('Market', 0)) if item['Kind'] == 'app' else int(store.get('ProgramMarket', 12))
        copies = market * demand(state, item['Category'], week(state)) // 100 * int(item['Score']) ** 2 // 100
        for _ in range(age):
            copies = copies * decay // 100
        copies = copies * int(item.get('Fans', 100)) // 100 * int(item.get('MarketPct', 100)) // 100 * int(item.get('UpdatePct', 100)) // 100
        seq = r.get('Sequels') or {}
        if not item.get('Cracked') and age >= 2:          # piracy (owner, approved 15:08)
            chance = int(seq.get('CrackChance', 15)) + (int(seq.get('HitCrack', 10)) if int(item['Score']) >= 7 else 0)
            if _hash(state, 'crack', week(state), item['Name']) % 100 < chance:
                item['Cracked'] = True
                phone.text(state, 'The Grid', '%s has been cracked on the Undernet. Sales will suffer until you ship an update (update %s).' % (item['Name'], item['Name']))
                from . import news
                news.post(state, 'journal', 'PIRACY: a cracked build of %s is all over the Undernet. The dev has some work to do.' % item['Name'])
        if item.get('Cracked'):
            copies = copies * int(seq.get('CrackedPct', 40)) // 100
        if copies <= 0:
            continue
        money = copies * int(item['Price']) * (100 - cut) // 100
        item['Sold'] = int(item['Sold']) + copies
        item['Earned'] = int(item['Earned']) + money
        total += money
        lines.append('%s sold %d this week: %d.' % (item['Name'], copies, money))
    if total:
        journal.add_credits(state, total, 'sales', 'a week of sales on %s' % store.get('Name', 'the Grid'))
        phone.text(state, store.get('Name', 'the Grid').title(), 'Weekly payout: %d. %s' % (total, ' '.join(lines)))
        return ['Sales on %s: %d.' % (store.get('Name', 'the Grid'), total)]
    return []


def studio_text(state, content):
    s = ensure(state)
    r = rules(content)
    lines = ['THE STUDIO. Your desk, your deck, three days a project.']
    if s['Project']:
        p = s['Project']
        lines.append('Building %s: %d points so far, bugs %d. %s' % (p['Title'], int(p.get('Points', 0)), int(p['Bugs']), phase_text(state, content)))
    else:
        lines.append('craft program <%s> [brute|logic|phantom]   craft app <%s>' % ('|'.join(table(r.get('Programs'))).lower(), '|'.join(table(r.get('Apps'))).lower()))
    r_luck = int(r.get('Luck', 2))
    low = points(state, content, state.get('Econ', {}).get('Goods', [])) - (_hash(state, 'dev', state['Day'], s['Made']) % (r_luck + 1))
    lines.append('Points a day: %d to %d (deckcraft rank %d, and the gear you own). Gear that helps: a real-wood desk, a synth, a coffee machine, a console, a model kit.' % (
        low, low + r_luck, journal.skill_rank(state, 'deckcraft')))
    lines.append('Hot on the Grid this week: %s.' % ', '.join(sorted(table(r.get('Apps')), key=lambda g: -demand(state, g, week(state)))[:3]))
    for n, o in enumerate(commissions(state, content), 1):
        lines.append('  commission %d: %s wants %s %s, reviews %d or better, pays %d%s (craft for %d)' % (
            n, o['FactionName'], 'a' if o['Kind'] == 'program' else 'an', '%s %s' % (o['Category'].lower(), o['Kind']), o['MinScore'], o['Pay'], ' TAKEN' if o['Taken'] else '', n))
    for item in s['Released']:
        lines.append('  released: %s (%s %s, reviews %d): %d sold, %d earned' % (item['Name'], item['Category'].lower(), item['Kind'], item['Score'], item['Sold'], item['Earned']))
    return lines


# ---------------------------------------------------------------- sequels and updates (owner, approved 15:08)

def find_release(state, text):
    want = str(text).strip().lower()
    return next((r for r in ensure(state)['Released'] if want and (r['Name'].lower() == want or r['Name'].lower().startswith(want))), None)


def sequel(state, content, text):
    s = ensure(state)
    if s['Project'] is not None:
        return ['? finish %s first.' % s['Project']['Title']]
    original = find_release(state, text)
    if original is None:
        return ['? a sequel to what: %s' % (', '.join(r['Name'] for r in s['Released']) or 'nothing released yet')]
    seq = rules(content).get('Sequels') or {}
    hit = int(original['Score']) >= 7
    kind = original['Kind']
    pool = table(rules(content).get('Programs') if kind == 'program' else rules(content).get('Apps'))
    protocol = ''
    if kind == 'program':
        old = next((p for p in s['Programs'] if p['Name'] == original['Name']), None)
        protocol = (old or {}).get('Protocol', '') or ((pool.get(original['Category']) or {}).get('Protocols') or [''])[0]
    base = original['Name'].split(' ')[0]
    s['Project'] = {'Kind': kind, 'Category': original['Category'], 'Protocol': protocol, 'Phase': 0, 'Axes': {}, 'Bugs': 3,
                    'Title': 'the sequel to %s' % original['Name'], 'For': None, 'Started': int(state['Day']), 'Sequel': base,
                    'Generation': int(original.get('Generation', 1)) + 1, 'Fans': int(seq.get('FanPoints', 2)) if hit else 0,
                    'FanSales': int(seq.get('FanSales', 130)) if hit else 100}
    return ['You start the sequel to %s.%s' % (original['Name'], ' Its fans are waiting: +%d points a day.' % int(seq.get('FanPoints', 2)) if hit else ''), phase_text(state, content)]


def update(state, content, text):
    s = ensure(state)
    if s['Project'] is not None:
        return ['? finish %s first.' % s['Project']['Title']]
    original = find_release(state, text)
    if original is None:
        return ['? update what: %s' % (', '.join(r['Name'] for r in s['Released']) or 'nothing released yet')]
    s['Project'] = {'Kind': original['Kind'], 'Category': original['Category'], 'Protocol': '', 'Phase': 1, 'Axes': {}, 'Bugs': 1,
                    'Title': 'an update to %s' % original['Name'], 'For': None, 'Started': int(state['Day']), 'Update': original['Name']}
    return ['You open %s up again: two days, Code and Test.' % original['Name'], phase_text(state, content)]


def finish_update(state, content):
    from . import phone
    s = ensure(state)
    project = s['Project']
    s['Project'] = None
    item = find_release(state, project['Update'])
    if item is None:
        return ['The update has nothing to update.']
    item['Score'] = min(10, int(item['Score']) + (1 if int(project['Bugs']) <= 1 else 0))
    item['Week'] = week(state)
    item['Cracked'] = False
    seq = rules(content).get('Sequels') or {}
    words = rules(content)['Words']
    record = next((p for p in s['Programs'] if p['Name'] == item['Name']), None)
    done = int(item.get('Updates', int(record.get('Version', 1)) - 1 if record is not None else 0))      # an older save counted versions only
    item['Updates'] = done + 1
    item['UpdatePct'] = max(1, int(item.get('UpdatePct', 100)) * int(seq.get('UpdateSalesPct', 50)) // 100)     # half as many people as the one before
    lines = ['UPDATED: %s. Reviews now %d; sales start fresh; the crack is closed.' % (item['Name'], int(item['Score']))]
    lines.append(words['fewer_buyers'])
    if record is not None:
        stronger = done < int(seq.get('UpdateStrengthTimes', 2)) and int(record['Strength']) < int(seq.get('StrengthMax', 9))
        record['Strength'] = int(record['Strength']) + (1 if stronger else 0)
        record['Version'] = int(record.get('Version', 1)) + 1
        for p in content['Programs']:
            if p['Id'] == record['Id']:
                p.update(record)
        lines.append(words['first_two'].format(name=item['Name']) if stronger else words['later'])
        lines.append('%s is version %d: strength %d.' % (item['Name'], int(record['Version']), int(record['Strength'])))
    phone.text(state, 'The Grid', '%s update is live. Users noticed.' % item['Name'])
    return lines
