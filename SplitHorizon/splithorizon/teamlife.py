"""teamlife.py - your crew have lives of their own (owner 2026-11-25 14:57: the team is a variable in everything; they
can be casualties, get sick, win the lottery and quit, be fired, and they message you). Numbers and words:
data/economy.json Team. No dice: a hash of seed, day and member."""
import zlib

from . import crew, economy, journal, phone


def rules(content):
    return economy.data(content).get('Team') or {}


def _hash(state, *parts):
    return zlib.crc32((':'.join([str(state['Rng']['Seed'])] + [str(p) for p in parts])).encode('utf-8'))


def _name(content, member_id):
    return (crew.member_record(content, member_id) or {}).get('Name', member_id)


def day(state, content):
    """A new day for each crew member. Returns lines."""
    r = rules(content)
    if not r:
        return []
    lines = []
    today = int(state['Day'])
    for member_id in list(crew.ensure(state)['Roster']):
        name = _name(content, member_id)
        roll = _hash(state, 'team', today, member_id) % 1000
        cond = crew.condition(state, member_id)
        if roll < int(r.get('Lottery', 3)):
            phone.text(state, name, r.get('lottery', 'I won. I quit.'))
            crew.leave(state, content, member_id)
            lines.append('%s won the Numbers and quit the crew.' % name)
            from . import news
            news.event(state, content, 'lottery')
            continue
        if roll < int(r.get('Lottery', 3)) + int(r.get('Sick', 25)) and int(cond.get('OutUntil', 0)) <= today:
            days = int(r.get('SickDays', 3))
            cond['OutUntil'] = today + days
            economy.charge(state, int(r.get('SickBill', 90)), 'crew', '%s at the clinic, sick' % name)
            phone.text(state, name, r.get('sick', 'Sick, %d days.') % days)
            lines.append('%s is sick: out until day %d. The clinic bills you %d.' % (name, today + days, int(r.get('SickBill', 90))))
            continue
        if _hash(state, 'team-text', today, member_id) % 100 < int(r.get('TextChance', 30)):
            mood = 'high' if int(cond.get('Loyalty', 5)) >= 7 else ('low' if int(cond.get('Loyalty', 5)) <= 3 else '')
            pool = ((r.get('Texts') or {}).get(mood) or {}).get(member_id) or []
            if pool:
                phone.text(state, name, pool[_hash(state, 'team-line', today, member_id) % len(pool)])
    return lines


def casualties(state, content, run, job_name):
    """A run that ended badly with crew along may cost a life. Returns lines."""
    r = rules(content)
    riders = [x['Id'] for x in run.get('Crew', []) if x['Id'] != 'you' and x.get('Class') != 'Decker']   # SH2: the decker in the net is not on the street
    if not r or not riders or run.get('Status') not in ('traced', 'flatline', 'deckfail') and not run.get('Flatline'):
        return []
    from . import dice
    roll = _hash(state, 'casualty', state['Day'], job_name) % 20 + 1
    dc = dice.dc_from_percent(int(r.get('CasualtyChance', 12)))
    if not dice.passed(roll, [], dc):
        return []
    lost = riders[_hash(state, 'casualty-who', state['Day']) % len(riders)]
    name = _name(content, lost)
    shown = dice.check_lines('The run went bad with %s along' % name, roll, [], dc, 'DC', 'LOST', 'safe')
    crew.leave(state, content, lost)
    state['Flags'] = list(state['Flags']) + ['%s-dead' % lost]
    journal.add_humanity(state, int(r.get('CasualtyHumanity', -6)), '%s died on %s' % (name, job_name))
    from . import city
    city.note(state, 'traced')                            # the city counts its snuff-outs
    text = (r.get('dead') or '%s did not come back from %s.') % (name, job_name)
    from . import news
    news.event(state, content, 'casualty', job=job_name)
    for other in crew.ensure(state)['Roster']:
        phone.text(state, _name(content, other), 'I heard about %s. I am still in. Do not make it twice.' % name)
    return shown + [text]


def fire(state, content, who):
    r = rules(content)
    roster = crew.ensure(state)['Roster']
    member_id = next((m for m in roster if who and (m == who.lower() or _name(content, m).lower() == who.lower())), None)
    if member_id is None:
        return ['? fire whom: %s' % (', '.join(_name(content, m) for m in roster) or 'your crew is empty')]
    name = _name(content, member_id)
    severance = int(r.get('Severance', 100))
    economy.charge(state, severance, 'crew', 'severance for %s' % name)
    crew.leave(state, content, member_id)
    for other in crew.ensure(state)['Roster']:
        cond = crew.condition(state, other)
        cond['Loyalty'] = max(0, int(cond['Loyalty']) + int(r.get('FireLoyalty', -1)))
    words = (r.get('firedwords') or {}).get(member_id, 'Fine.')
    phone.text(state, name, words)
    return [(r.get('fired') or '%s is gone: %s') % (name, words), 'Severance %d. The rest of the crew noticed.' % severance]
