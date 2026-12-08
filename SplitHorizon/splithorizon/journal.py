"""The journal and the doors.

RULE: every number of the runner changes in exactly one function of THIS module, and that function writes a
journal entry saying what really moved (after the limits), the new value, and why. No other module assigns
Credits, Debt, Heat, Humanity, Xp, Level, SkillPoints, a Standing, a Skill rank or a deck base. A test reads the
source of the package and fails if one does (tests/test_journal.py).

An entry: {'Day', 'Stat', 'Amount', 'Value', 'Kind', 'Text', 'Balance'}.
  Stat    credits | debt | heat | humanity | xp | level | skillpoints | standing:<faction> | skill:<id> |
          deck:<memory|integrity|trace|cooling>
  Amount  what moved          Value   what it is now
  Kind    for credits: buy, job, rent, ... ; otherwise the stat's own word
  Text    the reason          Balance the credits at that moment
The newest 400 are kept.
"""
from . import factions

KEEP = 400
HEAT_MAX = 20
LEVEL_MAX = 20                         # the level cap (owner 2026-11-26 00:55)
RANK_TITLES = ['Weefle', 'Script Kid', 'Runner', 'Operator', 'Journeyman', 'Ghost', 'Legend', 'Myth']

_skills = []     # the skill catalog (data/skills.json), set by content.load_content


def set_skill_catalog(skills):
    global _skills
    _skills = list(skills or [])


def skill_catalog():
    return list(_skills)


def _entry(state, stat, amount, value, kind, text):
    journal = state.setdefault('Journal', [])
    journal.append({'Day': int(state.get('Day', 0)), 'Stat': stat, 'Amount': int(amount), 'Value': int(value),
                    'Kind': kind, 'Text': text if text else 'no reason given', 'Balance': int(state.get('Credits', 0))})
    if len(journal) > KEEP:
        del journal[:len(journal) - KEEP]


def _clamped(before, amount, low, high):
    return max(low, min(high, before + int(amount)))


# ---------------------------------------------------------------- money

def add_credits(state, amount, kind, text):
    """Credits never go below 0. Returns what really moved."""
    before = int(state['Credits'])
    after = max(0, before + int(amount))
    state['Credits'] = after
    if after != before:
        _entry(state, 'credits', after - before, after, kind, text)
    return after - before


def add_debt(state, amount, why=''):
    """The clinic's account. Never below 0. Returns what really moved."""
    before = int(state['Debt'])
    after = max(0, before + int(amount))
    state['Debt'] = after
    if after != before:
        _entry(state, 'debt', after - before, after, 'debt', why)
    return after - before


# ---------------------------------------------------------------- heat, humanity

def add_heat(state, amount, why=''):
    before = int(state['Heat'])
    after = _clamped(before, amount, 0, HEAT_MAX)
    state['Heat'] = after
    if after != before:
        _entry(state, 'heat', after - before, after, 'heat', why)
    return after - before


def add_humanity(state, amount, why=''):
    before = int(state['Humanity'])
    after = _clamped(before, amount, 0, 100)
    state['Humanity'] = after
    if after != before:
        _entry(state, 'humanity', after - before, after, 'humanity', why)
    return after - before


# ---------------------------------------------------------------- standing

def add_standing_direct(state, faction, amount, why=''):
    """Standing without the F2 rival cost: for the client of a job, whose rival (the target) already paid for it
    (owner 2026-11-25 14:19). Returns what really moved."""
    standing = state['Standing']
    if faction not in standing:
        return 0
    before = int(standing[faction])
    standing[faction] = _clamped(before, amount, -100, 100)
    moved = int(standing[faction]) - before
    if moved:
        _entry(state, 'standing:' + faction, moved, standing[faction], 'standing', why)
    return moved


def add_standing(state, faction, amount, why=''):
    """-100..100. F2: a gain costs half as much (rounded down) with the faction's rival, taken from what really
    moved; a loss costs nothing more; the rival's loss moves nobody else. Returns what really moved."""
    standing = state['Standing']
    if faction not in standing:
        return 0
    before = int(standing[faction])
    after = _clamped(before, amount, -100, 100)
    standing[faction] = after
    moved = after - before
    if moved != 0:
        _entry(state, 'standing:' + faction, moved, after, 'standing', why)
    cost = moved // 2 if moved > 0 else 0
    rival = factions.rival_of(faction)
    if cost > 0 and rival and rival in standing:
        was = int(standing[rival])
        standing[rival] = max(-100, was - cost)
        if standing[rival] != was:
            _entry(state, 'standing:' + rival, standing[rival] - was, standing[rival], 'standing',
                   'their rival gained: ' + (why if why else faction))
    return moved


# ---------------------------------------------------------------- the deck itself

_DECK_BASE = {'memory': ('BaseMemory', 'MemoryMax'), 'integrity': ('BaseIntegrity', 'Integrity')}


def add_deck_base(state, stat, amount, why=''):
    """A change to the deck itself (a level, the clinic, a story gift), not to what is fitted. The worked-out
    total moves by the same amount; deck.py (step 5) works the total out from the base and the parts."""
    base_key, total_key = _DECK_BASE[stat]
    deck = state['Deck']
    amount = int(amount)
    if amount == 0:
        return 0
    deck[base_key] = int(deck[base_key]) + amount
    deck[total_key] = int(deck[total_key]) + amount
    _entry(state, 'deck:' + stat, amount, deck[total_key], 'deck', why)
    return amount


_DECK_TOTAL = {'memory': 'MemoryMax', 'integrity': 'Integrity', 'trace': 'TraceBonus', 'cooling': 'Cooling'}


def set_deck_total(state, stat, total, why=''):
    """The worked-out deck number (base plus what is fitted) is written here and nowhere else; deck.py works it
    out. A change is a journal entry, so fitting or losing a part shows in the journal like everything else."""
    key = _DECK_TOTAL[stat]
    before, total = int(state['Deck'][key]), int(total)
    if total == before:
        return 0
    state['Deck'][key] = total
    _entry(state, 'deck:' + stat, total - before, total, 'deck', why)
    return total - before


# ---------------------------------------------------------------- experience and level

def level_for_xp(xp):
    """Level n needs 100 * n * (n - 1) / 2 total experience: 0, 100, 300, 600, 1000 ..."""
    level = 1
    while level < LEVEL_MAX and xp >= 100 * (level + 1) * level // 2:
        level += 1
    return level


def rank_title(level):
    return RANK_TITLES[min(7, (int(level) - 1) * 8 // LEVEL_MAX)]      # eight titles over twenty levels


def add_xp(state, amount, why=''):
    """Returns the lines to print (one per level gained). A level: deck integrity +1, memory +1 every third,
    one skill point."""
    lines = []
    amount = int(amount)
    if amount <= 0:
        return lines
    state['Xp'] = int(state['Xp']) + amount
    _entry(state, 'xp', amount, state['Xp'], 'xp', why)
    new_level = level_for_xp(state['Xp'])
    while int(state['Level']) < new_level:
        state['Level'] = int(state['Level']) + 1
        level = state['Level']
        _entry(state, 'level', 1, level, 'level', 'experience %d' % state['Xp'])
        add_deck_base(state, 'integrity', 1, 'level %d' % level)
        third = (level % 3 == 0)
        if third:
            add_deck_base(state, 'memory', 1, 'level %d' % level)
        state['SkillPoints'] = int(state['SkillPoints']) + 1
        _entry(state, 'skillpoints', 1, state['SkillPoints'], 'skillpoints', 'level %d' % level)
        lines.append('LEVEL %d: %s. Deck integrity +1%s. A skill point.' % (level, rank_title(level), ', memory +1' if third else ''))
    return lines


# ---------------------------------------------------------------- skills

def skill_rank(state, skill):
    return int(state.get('Skills', {}).get(skill, 0))


def _skill_record(skill):
    for record in _skills:
        if record['Id'] == skill:
            return record
    return None


def add_skill(state, skill, amount, why=''):
    """0..10. A skill that is not on the list does nothing. Returns the lines to print."""
    record = _skill_record(skill)
    if record is None:
        return []
    before = skill_rank(state, skill)
    after = _clamped(before, amount, 0, 10)
    if after == before:
        return []
    state['Skills'][skill] = after
    _entry(state, 'skill:' + skill, after - before, after, 'skill', why)
    return ['%s is now rank %d.' % (record['Name'], after)]


def spend_skill_point(state, skill):
    """train: one point for one rank, to rank 6. Returns the lines to print."""
    record = None
    for candidate in _skills:
        if skill in (candidate['Id'], candidate['Name']):
            record = candidate
    if record is None:
        return ['? no such skill. Type skills.']
    if int(state['SkillPoints']) < 1:
        return ['You have no skill point. A level brings one.']
    if skill_rank(state, record['Id']) >= 6:
        return ['%s is at rank 6 or more. Past that you need a trainer.' % record['Name']]
    state['SkillPoints'] = int(state['SkillPoints']) - 1
    _entry(state, 'skillpoints', -1, state['SkillPoints'], 'skillpoints', 'spent on %s' % record['Name'])
    return add_skill(state, record['Id'], 1, 'a skill point')


# ---------------------------------------------------------------- reading it

def text(state, count=10, what=''):
    """The lines of `journal [what] [n]`: the newest n, oldest of them first. what: money, standing, heat,
    humanity, xp, skill, deck - or '' for all."""
    want = what.lower()
    if want == 'money':
        want = 'credits'
    entries = list(state.get('Journal', []))
    if want:
        entries = [e for e in entries if e['Stat'] == want or e['Stat'].startswith(want + ':')]
    if not entries:
        return ['The journal is empty. Nothing has moved yet.' if not want else 'Nothing of that kind in the journal.']
    lines = []
    for e in entries[-max(1, int(count)):]:
        label = e['Kind'] if e['Stat'] == 'credits' else e['Stat']
        lines.append('  day %3d  %-20s %7s  = %6d   %s' % (e['Day'], label, '%+d' % e['Amount'], e['Value'], e['Text']))
    return lines
