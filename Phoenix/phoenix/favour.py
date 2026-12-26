"""The favour owed to the man in the chair (0.10.2). By hand and by reading: KEY-1 has a button "Owe him the favour. They will name it later, and you will not
like when", and nobody ever named it. Gandor ruled it on 2026-12-14 (R15 addendum 5, 2) and Shakespeare wrote its words the same evening; it was never built.

Three days after KEY-1 the holder's next job on Zen's wall is the favour: no pay, and it takes the day. Refused, or left past day 16: the holder -2, and the
debt goes on into the next act. It stands on the wall there three days after the crew has come, and nothing more is lost by leaving it. Read as (Duet, to be
looked at by Gandor): it is square when the job works, at a cost or not; when it does not, he asks again. What he asks is against whoever thinks best of the
crew, because he said they would not like it. Words marked STAND-IN are Duet's.

State, inside c['needs']: 'favour': {'asked': [city Ids], 'refused': bool, 'job': {city Id: job}, 'tries': n}, made when it is first wanted."""
import random

from . import needs, rules

DAYS = 3
ASKS = {                                                                                             # STAND-IN
    'new-jerusalem': 'A man in a borrowed clerk\'s robe sits down at your breakfast. "He is asking," he says. "He says a shaft has two ends, and you will remember which one he sits at." There is a petition on Hesham\'s desk with no fee written on it.',
    'havnholm': 'There is a wet envelope under the lamp, and nobody saw who left it. One line: "He is asking." Aslaug has a line on her slate this morning with no price beside it. She does not like it there.'}
PAID = 'The word goes back to Elysium Drift the way such words go. The answer is waiting for you by night, on a slip the size of a stamp. "Square."'      # STAND-IN
AGAIN = 'It did not work, so it does not count. "Then I am still asking," is all the answer you get.'                                               # STAND-IN
TAKE = 'You take it, and nobody says a price. '                                                                  # STAND-IN
END = ' And a man in a chair at the head of a shaft still has your names in his book.'                                                               # STAND-IN


def _city():
    from . import city
    return city


def where(c):
    return c['data']['Id'].replace('_', '-')


def owed(c):
    """Whether the favour is still owed. Only reads."""
    f = (c.get('needs') or {}).get('flags') or []
    return 'FAVOUR-OWED' in f and 'FAVOUR-PAID' not in f


def state(c):
    return needs.start(c).setdefault('favour', {'asked': [], 'refused': False, 'job': {}, 'tries': 0})


def due(c):
    """The day he asks, in this city."""
    from . import act2, act3
    if act3.here(c):
        return c['act3']['arrived'] + DAYS
    if act2.here(c):
        return c['act2']['arrived'] + DAYS
    if not _first(c):
        return c['day']
    return needs.start(c)['day'].get('KEY', c['day']) + DAYS


def _first(c):
    """In Elysium Drift, before the skyrail. A crew that has come home again is somewhere else."""
    from . import act2, act3
    return not c.get('act2') and not act2.here(c) and not act3.here(c)


def asking(c):
    """Whether it is on the wall today. Only reads, so an old game's page never writes it."""
    if not owed(c) or c['day'] < due(c):
        return False
    return not (_first(c) and (needs.start(c).get('favour') or {}).get('refused'))


def job(c):
    """The favour, as a job for the wall. The same one all the time it hangs there; another when it has gone wrong once."""
    city, n = _city(), needs.start(c)
    s = n.get('favour') or {}
    key = '%s-%d' % (where(c), s.get('tries', 0))
    if key in s.get('job', {}):
        return s['job'][key]
    D, who = c['data'], n['holder']
    others = [f for f in D['Factions'] if f != who]
    hit = max(others, key=lambda f: (c['standing'].get(f, 0), f == D['Rivals'].get(who)))
    r = random.Random('favour|%s|%s|%s' % (D['Id'], c['seed'], key))
    W = (D.get('Lines', {}).get('Jobs') or {}).get('street') or city.JOB_WORDS['street']
    did = c.get('did_words') or []
    t = r.choice([w for w in W if w not in did] or W)
    held = [d['Id'] for d in D['Districts'] if d['Holder'] == hit and not d['Dive'] and not d.get('NoJobs')]
    places = [d['Id'] for d in D['Districts'] if not d['Dive'] and not d.get('NoJobs')]
    rk = max(1, c['level'] - 1)
    return {'id': 'favour-%s' % key, 'day': c['day'], 'who': who, 'hit': hit, 'kind': 'street', 'major': False, 'rank': rk, 'pay': 0, 'at': r.choice(held or places),
            'text': t.format(who=city._the(who), hit=hit, owner="%s's" % city._the(hit).replace('The ', 'the ')), '_t': t, 'favour': True,
            'dc': rules.round_dc(rules.DC_BY_SCENE['obstacle'], c['level'])}


def on_wall(c):
    """The board's extra card: [] or [the favour]."""
    return [job(c)] if asking(c) else []


def dawn(c, out):
    """The morning he asks, and the morning after the sixteenth day."""
    if not owed(c):
        return
    s, here = state(c), where(c)
    if asking(c) and here not in s['asked'] and not (_first(c) and c['day'] > needs.DEADLINE):
        s['asked'].append(here)
        s['job']['%s-%d' % (here, s['tries'])] = job(c)
        out.append(needs.W()['Parts']['ACT']['favour_asks'].replace('a Syndicate scarf', 'a Syndicate scarf' if c['needs']['holder'] == 'Syndicate' else 'a mask made out of a scarf') if here not in ASKS else ASKS[here])
    elif _first(c) and c['day'] > needs.DEADLINE and here in s['asked'] and not s['refused']:
        refuse(c, out)


def note(c):
    """The journal's line for it, or None. Only reads."""
    if not owed(c):
        return None
    who = _city()._the(c['needs']['holder']).replace('The ', 'the ')
    if asking(c):
        return 'Owed: one job for %s, without pay. It hangs with the other jobs now, and it takes the day.' % who
    if _first(c) and (c['needs'].get('favour') or {}).get('refused'):
        return 'Owed: one job for %s, without pay. You said no to it here. It will be asked for again somewhere else.' % who
    return 'Owed: one job for %s, without pay. Somebody will come and ask for it.' % who


def can_refuse(c):
    return _first(c)


def refuse(c, out):
    s = state(c)
    s['refused'] = True
    needs.flag(c, 'FAVOUR-REFUSED')
    out.append(needs.W()['Parts']['ACT']['favour_refused'])
    out += _city().move(c, needs.start(c)['holder'], -2, 'the favour refused', board_job=False)


def leaving(c, out):
    """The crew leaves the first city with the favour asked for and not done."""
    if owed(c) and _first(c) and asking(c) and where(c) in state(c)['asked']:
        refuse(c, out)


def settled(c, j, result):
    """After the job: square, or not."""
    s = state(c)
    if result == 'Fewer':
        s['tries'] += 1
        s['job']['%s-%d' % (where(c), s['tries'])] = job(c)
        return [AGAIN]
    needs.flag(c, 'FAVOUR-PAID')
    return [needs.W()['Parts']['ACT']['favour_paid'] if where(c) not in ASKS else PAID]
