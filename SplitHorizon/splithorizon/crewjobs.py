"""crewjobs.py - SH2 crew jobs (owner 2026-11-26 13:36: "jobs that even require them to play each role for something, or
one or two roles - The non focused characters are played by our bots").

A fixer texts a crew job: a generated system with PARTS, in order. Each part is a role's:
  talk   the Face talks the crew past the front desk (desk.py: tries until through, bribed, or called in)
  ward   the Mage anchors a ward at the crossing (ritual.py: the node she picks sets how much quieter, how long the hunter is held)
  fight  the Gun clears the floor (a floor fight; lost: the alarm goes up)
  run    the Decker runs the net
Every part needs someone in its role on the next job (you, or a seated, fit crew member). You play your own role's
part; the crew's bots play theirs (the window's autopilot), and a click on a face takes one over.
Numbers and words: data/crewjobs.json. The offer is made on the day's own stream (the board's rule)."""
import json
import os

from . import crew, party, rng

PART_ROLE = {'talk': 'face', 'ward': 'mage', 'fight': 'gun', 'run': 'decker', 'scout': 'rigger', 'getaway': 'rigger'}
PART_WORDS = {'talk': 'the Face talks', 'ward': 'the Mage wards', 'fight': 'the Gun takes the floor', 'run': 'the Decker runs the net',
              'scout': 'the Rigger flies the drone', 'getaway': 'the Rigger drives'}


def rules(content):
    if 'CrewJobs' not in content:
        path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'data', 'crewjobs.json')
        try:
            with open(path, encoding='utf-8') as handle:
                content['CrewJobs'] = json.load(handle)
        except (OSError, ValueError):
            content['CrewJobs'] = {}
    return content['CrewJobs']


def roles_needed(job):
    return [PART_ROLE[p] for p in job.get('Parts', []) if p in PART_ROLE]


def missing(state, content, job):
    """The roles this crew job needs that nobody fills on the next job: [role]."""
    return [r for r in dict.fromkeys(roles_needed(job)) if party.holder(state, content, r) is None]


def plan_text(state, content, job):
    """'Face talks (you) > Gun on the floor (Brask, bot) > ...' for the board and the job card."""
    out = []
    for p in job.get('Parts', []):
        who = party.holder(state, content, PART_ROLE[p])
        name = 'nobody' if who is None else ('you' if who['You'] else who['Name'])
        out.append('%s (%s)' % (PART_WORDS[p], name))
    return ' > '.join(out)


def finales(content):
    """data/finales.json (Shakespeare, SH2 voice batch 3): {act: finale}. A missing or broken file is no finales, and
    the heist comes as it always did."""
    if 'Finales' not in content:
        path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'data', 'finales.json')
        try:
            with open(path, encoding='utf-8') as handle:
                rows = json.load(handle).get('Finales', [])
            content['Finales'] = {int(row['Act']): row for row in rows if isinstance(row, dict) and 'Act' in row}
        except (OSError, ValueError, TypeError, AttributeError):
            content['Finales'] = {}
    return content['Finales']


def finale_for(state, content, ignore_when=False):
    """(the act's finale, the crew-job record it uses), or (None, None): no finale for this act, its record is not in
    crewjobs.json, or its When has not come. When is a story trigger ("flag:a1-first-win-seen"); a finale without
    one comes on the first day of its act, as the heist does. ignore_when: the title screen's demo, which has no story."""
    finale = finales(content).get(int(state['Act']))
    if finale is None:
        return None, None
    record = next((j for j in rules(content).get('Jobs', []) if j['Id'] == finale.get('UsesJob')), None)
    if record is None:
        return None, None
    if finale.get('When') and not ignore_when:
        from . import story
        if not story.trigger(state, finale['When']):
            return None, None
    return finale, record


def offer(state, content, demo=False):
    """Maybe a fixer texts a crew job today. Returns the job or None. Once an act the act's finale comes first: the
    one data/finales.json gives for this act (its own words, on an existing crew-job record), or, with none, the
    heist from act 3 as before. demo=True (the title screen's heist to watch, Doc 2026-11-30 19:59): the finale
    does not wait for its When."""
    r = rules(content)
    pool = [j for j in r.get('Jobs', []) if int(state['Act']) >= int(j.get('Act', 1))]
    flag = 'heist-offered-%d' % int(state['Act'])
    if flag not in state['Flags']:
        if int(state['Act']) in finales(content):
            finale, record = finale_for(state, content, ignore_when=demo)
            if finale is not None:
                state['Flags'] = list(state['Flags']) + [flag]
                return _make(state, content, r, record, min(3, int(state['Act'])), finale)
        else:
            heist = next((j for j in pool if j['Id'] == 'heist'), None)
            if heist is not None:
                state['Flags'] = list(state['Flags']) + [flag]
                return _make(state, content, r, heist, min(3, int(state['Act'])))
    if not pool:
        return None
    from . import jobs
    day = int(state['Day'])
    rng.push(rng.day_seed(int(state['Rng']['Seed']) + 919, day))
    try:
        if rng.randint(1, 100) > int(r.get('Chance', 30)):
            return None
        record = rng.choice(pool)
        tier = rng.randint(1, min(3, int(state['Act'])))
    finally:
        rng.pop()
    return _make(state, content, r, record, tier)


def brief_lines(state, content, job):
    """A finale's Brief, when the job is taken: its lines as a scene prints them ([if role:x] lines for that role only;
    the companion's lines only while it can speak). [] for any other job."""
    finale = finales(content).get(int((job.get('Finale') or {}).get('Act', 0)))
    if finale is None:
        return []
    return ['', '---- FINALE: %s ----' % finale.get('Title', job['Name'])] + _said(state, finale.get('Brief', []))


def after_lines(state, content, job, won):
    """A finale's Won or Blown lines, after the debrief. [] for any other job."""
    finale = finales(content).get(int((job.get('Finale') or {}).get('Act', 0)))
    if finale is None:
        return []
    return _said(state, finale.get('Won' if won else 'Blown', []))


def _said(state, texts):
    from . import story, synergy
    out = []
    for text in texts:
        text = str(text)
        found = story._IF.match(text)
        if found:
            if not story.trigger(state, found.group(1)):
                continue
            text = found.group(2)
        if synergy.is_companion_line(text) and not synergy.can_speak(state):
            continue
        out.append(text)
    return out


def _make(state, content, r, record, tier, finale=None):
    """The crew job itself: a generated system on the day's own stream, texted, on the board. A finale lends the
    record its From and its Line; the parts, the bonus and the days are the record's."""
    if finale is not None:
        record = dict(record, From=finale.get('From', record.get('From', 'a fixer')), Line=finale.get('Line', record['Line']))
    from . import jobs
    day = int(state['Day'])
    rng.push(rng.day_seed(int(state['Rng']['Seed']) + 929 + tier, day))
    try:
        corps = [x for x in content['Factions'] if x.get('Kind') == 'corp']
        job = jobs.generated_system(tier, rng.choice(corps), content['Ice'])
    finally:
        rng.pop()
    due = day + int(r.get('Days', 3)) + (4 if record['Id'] == 'heist' else 0)
    job['Payout'] = int(job['Payout']) * (100 + int(record.get('Bonus', 60))) // 100
    job['Id'] = 'crew-%d-%s' % (day, job['Id'])
    job['Parts'] = list(record['Parts'])
    job['CrewJob'] = record['Id']
    if record.get('Spotlight'):
        job['Spotlight'] = record['Spotlight']
    if finale is not None:
        job['Finale'] = {'Act': int(finale['Act']), 'Title': str(finale.get('Title', ''))}
    job['Special'] = {'From': record.get('From', 'a fixer'), 'Due': due, 'Needs': ''}
    job['Brief'] = '%s (crew job from %s: %s)' % (job['Brief'], record.get('From', 'a fixer'), ', '.join(party.ROLE_NAMES[PART_ROLE[p]] for p in job['Parts']))
    state['Specials'] = [s for s in state.get('Specials', []) if int(s['Due']) >= day] + [{'Job': job, 'Due': due}]
    from . import phone
    phone.text(state, record.get('From', 'a fixer'), (record['Line'] % {'name': job['Name'], 'tier': tier, 'pay': int(job['Payout']), 'due': due}) +
               ' It is on your board now.', 'job', {'Job': job['Id'], 'Due': due})
    return job


def _her(content, who):
    return 'his' if (crew.member_record(content, who['Id']) or {}).get('Gender') == 'm' else 'her'
