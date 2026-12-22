"""The runner's days: the new day (billing, debt, rent, the world's turn), insurance, the clinic, random events,
achievements, and skills rising by use. Every one of the runner's numbers changes through journal.py.
"""
from . import journal, rng, worldlog

COVER = {'basic': 60, 'standard': 150, 'platinum': 400}
STARTER_PROGRAMS = ('brk-1', 'stl-1', 'scn-1')


def milestones(state, content):
    """The achievements earned by where you stand rather than by one move (the systems of 2026-11-26: the puzzles, the
    traps, the tutorial, the contract rating, the level cap). Lines for the ones newly earned."""
    out = []
    kinds = set(state.get('PuzzleKinds') or [])
    if {'circuit', 'breach', 'wave', 'mines', 'code'} <= kinds:
        out += unlock_achievement(state, content, 'puzzle-box')
    if 'disarm' in kinds:
        out += unlock_achievement(state, content, 'defuser')
    if 'tut' in (state.get('ModulesDone') or []):
        out += unlock_achievement(state, content, 'first-light')
    if int(state.get('Level', 1)) >= 20:
        out += unlock_achievement(state, content, 'top-of-the-board')
    try:
        from . import contracts
        if contracts.rating(state)[1] >= 4:
            out += unlock_achievement(state, content, 'legendary')
    except Exception:
        pass
    return out


def unlock_achievement(state, content, achievement_id):
    """Returns the line to print the first time, nothing after."""
    if achievement_id in state['Achievements']:
        return []
    state['Achievements'].append(achievement_id)
    name = achievement_id
    for record in content.get('Achievements', []):
        if record['Id'] == achievement_id:
            name = '%s: %s' % (record['Name'], record['Text'])
    return ['ACHIEVEMENT  %s' % name]


# ---------------------------------------------------------------- insurance and the clinic

def premium(state, tier=''):
    """Weekly premium: base by tier of cover, plus heat and claims. 0 for no cover."""
    base = COVER.get(tier or str(state['Insurance']), 0)
    if base == 0:
        return 0
    total = base + int(state['Heat']) * 5 + int(state['Flatlines']) * 25 + int(state['Premium'])
    if 'brightwater-file' in ((state.get('Life') or {}).get('Assets') or []):
        total = total // 2                                # you bought your file back (owner, approved 15:08)
    return total


def set_insurance(state, tier):
    if tier != 'none' and tier not in COVER:
        return 'No such cover. Tiers: none, basic, standard, platinum.'
    state['Insurance'] = tier
    if tier == 'none':
        return 'Cover cancelled. Brightwater thanks you for your custom and reminds you that tomorrow is not guaranteed.'
    return 'Cover set to %s. Premium %d credits a week, taken every 7th day.' % (tier, premium(state))


def clinic(state, content):
    """The runner flatlined. Applies the bill, the cover, the marks. Returns the lines to print."""
    lines = []
    state['Flatlines'] = int(state['Flatlines']) + 1
    state['LastFlatlineDay'] = int(state['Day'])
    from . import perks
    bill = perks.pct(900 + 200 * int(state['Act']), perks.value(state, 'ClinicPct', content=content))     # your life path, Brightwater
    tier = str(state['Insurance'])
    covered = {'basic': bill // 2, 'standard': bill * 85 // 100, 'platinum': bill}.get(tier, 0)
    owed = bill - covered
    lines.append('')
    lines.append('WHITE LIGHT. A CEILING. The sound of a cheap monitor.')
    lines.append('BRIGHTWATER> Welcome back. Neural interruption resolved. Bill: %d. Your %s cover paid %d.' % (bill, 'absent' if tier == 'none' else tier, covered))
    if owed > 0:
        if int(state['Credits']) >= owed:
            journal.add_credits(state, -owed, 'clinic', 'clinic bill')
            lines.append('You pay %d on the way out.' % owed)
        else:
            short = owed - int(state['Credits'])
            journal.add_credits(state, -int(state['Credits']), 'clinic', 'clinic bill, all you had; the rest is debt')
            journal.add_debt(state, short, 'the part of the clinic bill you could not pay')
            lines.append('You pay what you have. %d goes on the account. Debt: %d. Interest is 5 percent a week.' % (short, state['Debt']))
    if tier in ('none', 'basic'):
        # A dead sector takes one loaded program, never a free starter one, so the runner can always work again.
        fried = next((p for p in state['Deck']['Loaded'] if p not in STARTER_PROGRAMS), '')
        if fried:
            state['Deck']['Loaded'] = [p for p in state['Deck']['Loaded'] if p != fried]
            state['Deck']['Owned'] = [p for p in state['Deck']['Owned'] if p != fried]
            lines.append('The deck came back with a dead sector. %s is gone.' % fried)
    if int(state['Flatlines']) >= 3:
        if int(state['Deck']['Integrity']) > 3:
            journal.add_deck_base(state, 'integrity', -1, 'a third flatline, or one after it')
        lines.append('Something did not come back whole. Deck integrity -1, permanently.')
    from . import gear
    week = int(state['Day']) // 7
    if gear.flatline_spared(state, content) and int(state.get('GearShuntWeek', -1)) != week:     # the FlatlineNoHumanity hook (N23)
        state['GearShuntWeek'] = week
        lines.append('The black-box shunt held. This flatline costs you no humanity. (Once a week.)')
    else:
        journal.add_humanity(state, -4, 'a flatline')
    lines.append('Two days gone. The rent did not stop.')
    lines.extend(unlock_achievement(state, content, 'flatline'))
    for _ in range(2):                                    # GEM-552: they are days like any other, so a billing day in them bills
        lines.extend(new_day(state, content))
    return lines


# ---------------------------------------------------------------- the day

def new_day(state, content):
    """Advances one day: billing, debt interest and rent on every 7th day, then the world's turn. Returns lines."""
    lines = []
    state['Day'] = int(state['Day']) + 1
    if int(state['Day']) % 7 == 0:
        due = premium(state)
        if due > 0 and int(state.get('GearPremiumWeeks', 0) or 0) > 0:      # a Premium voucher (the PremiumWeek hook, N21)
            state['GearPremiumWeeks'] = int(state['GearPremiumWeeks']) - 1
            lines.append('Billing day. A Premium voucher pays this week\'s %d for your %s cover.' % (due, state['Insurance']))
        elif due > 0:
            if int(state['Credits']) >= due:
                journal.add_credits(state, -due, 'insurance', 'weekly premium, %s cover' % state['Insurance'])
                lines.append('Billing day. Brightwater took %d for your %s cover.' % (due, state['Insurance']))
            else:
                state['Insurance'] = 'none'
                lines.append('Billing day. You could not pay the premium. COVER LAPSED. Clause 19 applies to your continuity assets.')
                journal.add_humanity(state, -2, 'the cover lapsed')
        if int(state['Debt']) > 0:
            interest = -(-int(state['Debt']) * 5 // 100)          # 5 percent, rounded up
            journal.add_debt(state, interest, 'a week of interest, 5 percent')
            lines.append('Debt interest %d. You owe %d. Type pay <amount> to pay it down.' % (interest, state['Debt']))
            if int(state['Debt']) > 3000:
                journal.add_standing(state, 'washline', -5, 'your debt was sold to a collector')
                lines.append('Your debt has been sold to a Washline collector. The Washline is not pleased to own it.')
        if int(state['Heat']) > 0:
            from . import perks
            journal.add_heat(state, -max(0, 2 + perks.value(state, 'HeatDecay', content=content)), 'a week went by')
        from . import economy                             # the economy pass: rent, living, the loan, retainers, satisfaction
        lines.extend(economy.billing(state, content))
    from . import underworld                              # pawn tickets run out (the economy pass)
    lines.extend(underworld.forfeit_day(state, content))
    from . import life                                    # cash carried home invites trouble (Jones)
    lines.extend(life.night(state, content))
    from . import teamlife                                # the crew have lives of their own (owner 14:57)
    lines.extend(teamlife.day(state, content))
    from . import pulse                                   # the world keeps moving; the phone brings it (owner 14:55)
    lines.extend(pulse.day(state, content))
    from . import exchange                                # the Meridian 25 (owner 14:52: Bulls and Bears)
    lines.extend(exchange.day(state, content))
    from . import news                                    # the morning papers (owner 15:03)
    lines.extend(news.day(state, content))
    from . import city, phone                             # the Numbers and CALLIT settle; the city texts you (owner 14:36)
    lines.extend(city.settle(state, content))
    phone.day_texts(state, content)
    from . import rivals                                  # the nemesis acts (owner 00:08: rivals should mean something)
    lines.extend(rivals.day(state, content))
    from . import crew                                    # heat with teeth (the diehard pass): a raid on the capsule
    lines.extend(crew.raid(state, content))
    # The world takes its turn and writes what happened to the world log; the feed is built FROM the log.
    for record in worldlog.world_day(state, content):
        text = worldlog.feed_line(record, content['Feed'])
        if text != '':
            worldlog.add_feed(state, text)
    if int(state['Day']) - int(state['LastFlatlineDay']) >= 10 and int(state['Runs']) >= 5:
        lines.extend(unlock_achievement(state, content, 'uptime'))
    if int(state['Credits']) >= 10000:
        lines.extend(unlock_achievement(state, content, 'rich'))
    return lines


# ---------------------------------------------------------------- random events

def event_condition(state, cond):
    if cond == '':
        return True
    if cond == 'insured':
        return str(state['Insurance']) != 'none'
    if cond == 'day%7==5':
        return int(state['Day']) % 7 == 5
    if cond.startswith('flag:'):
        return cond[5:] in state['Flags']
    for word, key in (('heat>=', 'Heat'), ('credits>=', 'Credits'), ('act>=', 'Act')):
        if cond.startswith(word):
            return int(state[key]) >= int(cond[len(word):])
    return False


def select_event(state, events):
    """At most one look a day; one event in about three days, from those whose condition holds and that have not
    fired since the list last ran dry. None when there is none."""
    if int(state['EventDay']) == int(state['Day']):
        return None
    state['EventDay'] = int(state['Day'])
    if not rng.chance(35):
        return None
    choices = [e for e in events if not e.get('Fate') and e['Id'] not in state['Events'] and event_condition(state, str(e.get('Cond', '') or ''))]
    if not choices:
        state['Events'] = []
        return None
    picked = rng.weighted(choices, 'Weight')
    state['Events'].append(picked['Id'])
    return picked


# ---------------------------------------------------------------- skills rise by use

def use_skill(state, content, skill, why=''):
    """The skill was used today. At most once a day per skill it may go up by one (Gandor's ruling 2026-11-23:
    the roll happens only on a day of use; the odds are data, content['SkillUse']: below rank 5, from 5 until 8 is
    reached, and for the last two ranks). Never moves the main random
    sequence. Returns the lines to print."""
    ids = [record['Id'] for record in content.get('Skills', [])]
    if skill not in ids:
        return []
    if state['SkillUsed'].get(skill) == int(state['Day']):
        return []
    state['SkillUsed'][skill] = int(state['Day'])
    rank = journal.skill_rank(state, skill)
    if rank >= 10:
        return []
    odds = content.get('SkillUse', {})
    percent = int(odds.get('BelowRank5', 0)) if rank < 5 else int(odds.get('Rank5To8', 0)) if rank < 8 else int(odds.get('AboveRank8', 0))
    if rng.is_pushed():
        return []
    rng.push(rng.day_seed(int(state['Rng']['Seed']) + 101 * (ids.index(skill) + 1), int(state['Day'])))
    try:
        roll = rng.randint(1, 20) if 0 < percent < 100 else (20 if percent >= 100 else 1)     # the d20 (owner 00:22)
        from . import dice
        dc = dice.dc_from_percent(percent)
        up = percent > 0 and dice.passed(roll, [], dc)
    finally:
        rng.pop()
    from . import dice
    name = next((str(r.get('Name', skill)) for r in content.get('Skills', []) if r['Id'] == skill), skill)
    shown = dice.check_lines('%s rises by use (rank %d)' % (name, rank), roll, [], dc, 'DC', 'UP A RANK', 'not today')
    return (shown + journal.add_skill(state, skill, 1, 'by use: ' + why)) if up else []      # shown when it rises, not every quiet day
