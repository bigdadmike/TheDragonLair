"""contracts.py - MechWarrior-style contract terms and the merc rating (owner 2026-11-26 00:09: "the negotiation system in
Mechwarrior rocked for jobs and such, as well as the merc system and factions").

A board job (not the story's) has terms you can bargain over before you take it. You have NEGOTIATION POINTS to share
out between four lines, the way MechWarrior 2: Mercenaries did it:
  BASE      the pay: 60% + 8% a point (five points is the posted pay)
  BONUS     paid on a clean finish (alarm 2 or less): +12% of the pay a point
  SALVAGE   the tech you may keep: +10% of the data's value a point, and a better chance of tech loot (loot.py)
  ADVANCE   paid when you jack in: 10% of the pay a point, kept if the run goes wrong, taken off the payout if not
Points: 5, + your merc RATING (0 to 3), + Negotiation over 3, + Presence (if positive), + the client's regard
(Liked +1, Trusted +2, Hostile -2), + what you won by pushing.
A Fixer on the crew adds a point (more as their haggling grows). PUSH: once a job a day (twice for the Fixer's apprentice), d20 + Negotiation + Presence against DC 12 + 2 x tier. Win: a point more. Lose: a point less,
and the client thinks a little less of you (standing -1).
RATING, like a merc unit's: Green, Regular, Veteran, Elite, Legendary, from your wins and your reliability. It adds
points and the board says it.
Terms are kept for the day (the board changes every day). Console: terms, terms <job> [standard|clean|salvage|advance],
terms <job> base 4 bonus 2 salvage 1 advance 0, terms <job> push. CITY > Contracts on the window."""
import zlib

RATINGS = (('Green', 0, 0), ('Regular', 3, 0), ('Veteran', 8, 10), ('Elite', 15, 25), ('Legendary', 25, 40))
LINES = ('Base', 'Bonus', 'Salvage', 'Advance')
PRESETS = {'standard': 'every point on the pay', 'clean': 'three points on a clean-run bonus',
           'salvage': 'three points on salvage', 'advance': 'two points paid up front'}


def rating(state):
    """(name, index): Green to Legendary from wins and reliability."""
    wins = int(state.get('Wins', 0)) + int(state.get('Runs', 0)) // 4
    reliable = int((state.get('Rep') or {}).get('Reliability', 0))
    found = 0
    for i, (_name, need_wins, need_rel) in enumerate(RATINGS):
        if wins >= need_wins and reliable >= need_rel:
            found = i
    return RATINGS[found][0], found


def negotiable(job):
    return bool(job.get('Generated')) and int(job.get('Payout', 0)) > 0 and 'Encounter' not in job


def _book(state):
    book = state.setdefault('Contracts', {})
    if int(book.get('Day', -1)) != int(state['Day']):
        book.clear()
        book['Day'] = int(state['Day'])
    return book


def _key(job):
    return str(job.get('Id', job.get('Name', '')))


def points(state, content, job):
    """The points to share out, and where they came from: (total, [(n, why)])."""
    from . import briefing, chrome, journal, perks
    parts = [(5, 'the posted terms')]
    name, index = rating(state)
    if index:
        parts.append((index if index < 4 else 3, 'your rating: %s' % name))
    nego = journal.skill_rank(state, 'negotiation')
    try:
        nego = chrome.skill(state, content, 'negotiation')
    except Exception:
        pass
    if nego > 3:
        parts.append(((nego - 3 + 1) // 2, 'Negotiation %d' % nego))
    presence = chrome.attr_mod(state, content, 'PRESENCE')
    if presence > 0:
        parts.append((presence, 'Presence'))
    client = briefing.client_of(job)
    regard = perks.tier(state, client, content) if client else ''
    if regard:
        parts.append(({'Liked': 1, 'Trusted': 2, 'Hostile': -2}[regard], 'the client: %s' % regard))
    from . import crew, crewlife
    fixer = crew._seated(state, content, 'Fixer')
    if fixer:                                            # a Fixer on the crew does the talking (the crew pass)
        parts.append((1 + crewlife.bonus(state, content, fixer['Id'], 'help') // 4, 'your Fixer, %s' % fixer['Name']))
    pushed = int((_book(state).get(_key(job)) or {}).get('Pushed', 0))
    if pushed:
        parts.append((pushed, 'you pushed'))
    return max(3, sum(n for n, _ in parts)), parts


def terms(state, content, job):
    """The terms set for this job (the standard ones when none were set)."""
    total, _ = points(state, content, job)
    saved = _book(state).get(_key(job))
    t = {'Base': total, 'Bonus': 0, 'Salvage': 0, 'Advance': 0}
    if saved and saved.get('Lines'):
        t = dict(saved['Lines'])
        spare = total - sum(int(t[k]) for k in LINES)
        t['Base'] = max(0, int(t['Base']) + spare)          # points won or lost later land on the pay
    return t


def base_pct(t):
    return 60 + 8 * int(t['Base'])


def pay(state, content, job, posted):
    """What the base line pays, from the posted pay."""
    if not negotiable(job):
        return int(posted)
    return int(posted) * base_pct(terms(state, content, job)) // 100


def advance(state, content, job, posted):
    return int(posted) * 10 * int(terms(state, content, job)['Advance']) // 100 if negotiable(job) else 0


def describe(state, content, job):
    t = terms(state, content, job)
    total, parts = points(state, content, job)
    posted = int(job.get('Payout', 0))
    return ['%s: %d points (%s).' % (job['Name'], total, ', '.join('%+d %s' % (n, why) if i else '%d %s' % (n, why) for i, (n, why) in enumerate(parts))),
            '  BASE %d -> pay %d (%d%%)   BONUS %d -> +%d on a clean run   SALVAGE %d -> +%d%% of the data, better tech loot   ADVANCE %d -> %d now'
            % (t['Base'], posted * base_pct(t) // 100, base_pct(t), t['Bonus'], posted * 12 * int(t['Bonus']) // 100, t['Salvage'], 10 * int(t['Salvage']),
               t['Advance'], posted * 10 * int(t['Advance']) // 100)]


def set_terms(state, content, job, words):
    total, _ = points(state, content, job)
    book = _book(state)
    entry = book.setdefault(_key(job), {})
    if words and words[0] in PRESETS:
        lines = {'standard': {'Base': total, 'Bonus': 0, 'Salvage': 0, 'Advance': 0},
                 'clean': {'Base': total - 3, 'Bonus': 3, 'Salvage': 0, 'Advance': 0},
                 'salvage': {'Base': total - 3, 'Bonus': 0, 'Salvage': 3, 'Advance': 0},
                 'advance': {'Base': total - 2, 'Bonus': 0, 'Salvage': 0, 'Advance': 2}}[words[0]]
    else:
        lines = {'Base': 0, 'Bonus': 0, 'Salvage': 0, 'Advance': 0}
        pairs = list(zip(words[0::2], words[1::2]))
        for key, value in pairs:
            name = key.title()
            if name not in LINES or not value.lstrip('-').isdigit():
                return ['? terms <job> base <n> bonus <n> salvage <n> advance <n> (or standard, clean, salvage, advance, push)']
            lines[name] = max(0, int(value))
        if sum(lines.values()) > total:
            return ['! that is %d points; you have %d' % (sum(lines.values()), total)]
        lines['Base'] += total - sum(lines.values())
    if lines['Base'] < 1:
        return ['! keep at least a point on the pay']
    entry['Lines'] = lines
    return ['Terms agreed.'] + describe(state, content, job)


def push(state, content, job):
    """One push a job a day: d20 + Negotiation + Presence vs DC 12 + 2 x tier."""
    from . import briefing, chrome, dice, journal
    from . import perks
    entry = _book(state).setdefault(_key(job), {})
    rounds = 1 + perks.value(state, 'HaggleRounds', content=content)          # the Fixer's apprentice haggles one round more
    if int(entry.get('PushDone', 0)) >= rounds:
        return ['! you pushed on this one as far as you can today']
    entry['PushDone'] = int(entry.get('PushDone', 0)) + 1
    parts = []
    nego = chrome.skill(state, content, 'negotiation')
    if nego:
        parts.append((nego, 'Negotiation'))
    if chrome.attr_mod(state, content, 'PRESENCE'):
        parts.append((chrome.attr_mod(state, content, 'PRESENCE'), 'Presence'))
    dc = 12 + 2 * int(job.get('Tier', 1))
    roll = 1 + zlib.crc32(('%s:%s:%s:push:%d' % (state['Rng']['Seed'], _key(job), state['Day'], int(entry['PushDone']))).encode('utf-8')) % 20
    lines = dice.check_lines('Push %s for more' % job['Name'], roll, parts, dc, 'DC', 'A POINT MORE', 'THEY DIG IN')
    if dice.passed(roll, parts, dc):
        entry['Pushed'] = int(entry.get('Pushed', 0)) + 1
        lines.append('The client sighs and gives a point.')
    else:
        entry['Pushed'] = int(entry.get('Pushed', 0)) - 1
        client = briefing.client_of(job)
        if client:
            journal.add_standing(state, client, -1, 'you pushed too hard on ' + str(job['Name']))
        lines.append('The client takes a point back for asking.')
    return lines + describe(state, content, job)


def taken(state, content, job):
    """At jack-in: the advance. Returns lines."""
    if not negotiable(job):
        return []
    money = advance(state, content, job, int(job['Payout']))
    if money <= 0:
        return []
    from . import journal
    journal.add_credits(state, money, 'job', 'advance on ' + str(job['Name']))
    entry = _book(state).setdefault(_key(job), {})
    entry['Advanced'] = money
    state['AdvanceOn'] = {'Job': _key(job), 'Paid': money, 'Lines': dict(terms(state, content, job))}
    return ['ADVANCE: %d now, on the terms.' % money]


def settle(state, content, job, payout, alarm, success):
    """At the end: (payout, lines). The bonus on a clean run; the advance comes off a success."""
    if not negotiable(job):
        return payout, []
    held = state.pop('AdvanceOn', None) or {}
    t = held.get('Lines') or terms(state, content, job)
    lines = []
    if success and int(t.get('Bonus', 0)) and int(alarm) <= 2:
        extra = int(job['Payout']) * 12 * int(t['Bonus']) // 100
        payout += extra
        lines.append('CLEAN-RUN BONUS +%d (the terms).' % extra)
    paid = int(held.get('Paid', 0)) if held.get('Job') == _key(job) else 0
    if success and paid:
        payout = max(0, payout - paid)
        lines.append('The advance (%d) comes off the payout.' % paid)
    return payout, lines


def salvage(state, content, job):
    """The salvage points on the job just run (for the data's value and the loot)."""
    if not negotiable(job):
        return 0
    held = state.get('AdvanceOn') or {}
    return int((held.get('Lines') or terms(state, content, job)).get('Salvage', 0))


def command(state, content, game, words):
    from . import jobs
    board = jobs.board(game)
    name, _ = rating(state)
    if not words:
        lines = ['CONTRACTS   your rating: %s   (terms <job> to see one; standard, clean, salvage, advance, push)' % name]
        for n, job in enumerate(board, 1):
            if negotiable(job):
                t = terms(state, content, job)
                lines.append('  %d. %-34s pays %5d   base %d  bonus %d  salvage %d  advance %d' % (
                    n, job['Name'][:34], pay(state, content, job, int(job['Payout'])), t['Base'], t['Bonus'], t['Salvage'], t['Advance']))
        return lines
    if not words[0].isdigit() or not 1 <= int(words[0]) <= len(board):
        return ['? terms <job number>']
    job = board[int(words[0]) - 1]
    if not negotiable(job):
        return ['! the story pays what it pays: no terms on this one']
    if len(words) == 1:
        return describe(state, content, job)
    if words[1] == 'push':
        return push(state, content, job)
    return set_terms(state, content, job, words[1:])
