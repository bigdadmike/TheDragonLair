"""bar.py - a place to sit with people (the diehard pass, 2026-11-25): the noodle stand on Neon Row, where Marrow pays
in cash. Between jobs you can buy a rumour (the regulars know how the city's systems behave) or buy a rival runner a
drink: a rival you have drunk with will not race you in the net. Rumours rotate by a hash of seed and day. The words
are in data/crew.json Bar.
"""
import zlib

from . import journal


def rules(content):
    return (content.get('Crew') or {}).get('Bar') or {}


def rumours_today(state, content):
    r = rules(content)
    pool = [x for x in r.get('Rumours', []) if int(x.get('Act', 1)) <= int(state['Act'])]
    if not pool:
        return []
    roll = zlib.crc32(('%s:%s:bar' % (state['Rng']['Seed'], state['Day'])).encode('utf-8'))
    first = roll % len(pool)
    return [pool[(first + k) % len(pool)] for k in range(min(2, len(pool)))]


def rivals_here(state):
    alive = [x for x in state.get('Rivals', []) if x.get('Alive') and not x.get('Jailed')]
    roll = zlib.crc32(('%s:%s:barrivals' % (state['Rng']['Seed'], state['Day'])).encode('utf-8'))
    return [alive[(roll + k) % len(alive)] for k in range(min(2, len(alive)))] if alive else []


def heard(state):
    return state.setdefault('Rumours', [])


def text(state, content):
    r = rules(content)
    lines = [r.get('Open', 'The noodle stand on Neon Row.')]
    for rival in rivals_here(state):
        friendly = ('drank-%s' % rival['Id']) in state['Flags']
        lines.append('  %s is at the counter%s.' % (rival['Name'], ', and nods at you' if friendly else ''))
    fresh = [x for x in rumours_today(state, content) if x['Id'] not in heard(state)]
    lines.append('  The regulars are talking about something.' if fresh else '  Nothing new tonight.')
    return lines


def rumour(state, content):
    r = rules(content)
    fresh = [x for x in rumours_today(state, content) if x['Id'] not in heard(state)]
    if not fresh:
        return ['Nothing new tonight. Come back tomorrow.']
    price = int(r.get('RoundPrice', 20))
    if int(state['Credits']) < price:
        return ['! a round costs %d.' % price]
    journal.add_credits(state, -price, 'bar', 'a round at the noodle stand')
    heard(state).append(fresh[0]['Id'])
    return ['You buy a round (%d cr). Someone leans in.' % price] + list(fresh[0]['Text'])


def drink(state, content, text):
    r = rules(content)
    rival = next((x for x in rivals_here(state) if str(text).strip().lower() in (x['Id'].lower(), x['Name'].lower())), None)
    if rival is None:
        return ['? nobody of that name at the counter tonight.']
    flag = 'drank-%s' % rival['Id']
    if flag in state['Flags']:
        return ['%s raises a glass. You are square.' % rival['Name']]
    price = int(r.get('DrinkPrice', 40))
    if int(state['Credits']) < price:
        return ['! a drink for %s costs %d.' % (rival['Name'], price)]
    journal.add_credits(state, -price, 'bar', 'a drink for %s' % rival['Name'])
    journal.add_standing(state, 'commons', int(r.get('DrinkCommons', 2)), 'drank with %s' % rival['Name'])
    state['Flags'] = list(state['Flags']) + [flag]
    return [r.get('Drink', 'You buy %s a drink. They will not race you in the net.') % rival['Name']]


def moves(state, content):
    """[(label, command)] for the bar screen."""
    r = rules(content)
    out = []
    fresh = [x for x in rumours_today(state, content) if x['Id'] not in heard(state)]
    if fresh and int(state['Credits']) >= int(r.get('RoundPrice', 20)):
        out.append(('Buy a round and listen (%d cr)' % int(r.get('RoundPrice', 20)), 'rumour'))
    for rival in rivals_here(state):
        if ('drank-%s' % rival['Id']) not in state['Flags'] and int(state['Credits']) >= int(r.get('DrinkPrice', 40)):
            out.append(('Buy %s a drink (%d cr; they will not race you)' % (rival['Name'], int(r.get('DrinkPrice', 40))), 'drink %s' % rival['Id']))
    return out
