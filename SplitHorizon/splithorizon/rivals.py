"""rivals.py - rivals who mean something (owner 2026-11-26 00:08 "rivals should really mean something also"; 00:15 "your
rivals will be getting better also").

Every rival on the Commons board keeps a Grudge against you and grows on their own:
  - They get better. Each week a rival's skill follows their reputation (one point a 150 rep, up to 10), and the
    better ones upgrade their decks. In the net a better rival walks faster (rivalrun.py reads Skill).
  - The grudge rises when you cross them: beating them to an objective (+2), jamming their link (+1), being named
    their better in the papers; it falls slowly when you leave them be, and a drink at the bar can settle it.
  - The rival with the biggest grudge (3 or more) is your NEMESIS. A nemesis acts, by grudge:
      3+  texts you (taunts, threats, the odd grudging respect);
      5+  takes a job off your board before you get to it;
      7+  tips the Port Authority: heat +2, and the trade net's sniffers look harder for a week;
      9+  calls you out: a SHOWDOWN job appears on your board, their own system, ICE as strong as their skill.
    Win the showdown and they are finished: jailed, their stash is yours, your street rep jumps, the papers say so.
    Lose it, and they take a program off your deck. Either way the grudge is spent.
No dice: who acts and when is a hash of the seed, the day and the rival (the no-dice rule)."""
import zlib

from . import jobs, journal, phone

TAUNTS = {
    3: ['Saw your handle on the Commons board. Cute.', 'You took that one by luck. Do it twice.', 'Every job you take, I could have done faster.'],
    5: ['That job you were eyeing? Done. Paid. Mine.', 'Your board is my shopping list now.', 'I am going to keep doing this until you stop.'],
    7: ['A friend at the Port Authority asked about you. I told them everything.', 'Hope you like sniffers. I sent you some.'],
    9: ['Enough. My system, my ICE, tonight or never. It is on your board.', 'You want to be the best in Meridian? Come and take it.'],
}
RESPECT = ['Clean work on that last one. Do not let it go to your head.', 'Fine. You are good. I am still better.']


def _hash(state, *parts):
    return zlib.crc32(('|'.join([str(state['Rng']['Seed'])] + [str(p) for p in parts])).encode('utf-8'))


def live(state):
    return [r for r in state.get('Rivals', []) if r.get('Alive') is True and r.get('Jailed') is not True]


def nemesis(state):
    """The rival with the biggest grudge, if it is 3 or more."""
    found = sorted(live(state), key=lambda r: (-int(r.get('Grudge', 0)), r['Id']))
    return found[0] if found and int(found[0].get('Grudge', 0)) >= 3 else None


def grudge(state, rival_id, amount, why=''):
    for r in state.get('Rivals', []):
        if r['Id'] == rival_id:
            r['Grudge'] = max(0, min(12, int(r.get('Grudge', 0)) + int(amount)))
            r.setdefault('Why', [])
            if why:
                r['Why'] = (list(r['Why']) + ['day %d: %s' % (int(state['Day']), why)])[-6:]
            return r
    return None


def week(state, content):
    """Billing day: every rival grows with their reputation; grudges cool a little if left alone. Returns lines."""
    lines = []
    for r in live(state):
        target = max(int(r['Skill']), min(10, 1 + int(r['Rep']) // 150))
        if target > int(r['Skill']):
            r['Skill'] = target
            r['Deck'] = int(r.get('Deck', 1)) + 1
            if int(r.get('Grudge', 0)) >= 1:            # the feed is the world log's; the board gossips by text
                phone.text(state, 'The Commons board', '%s upgraded their deck. Skill %d now.' % (r['Name'], target))
            if int(r.get('Grudge', 0)) >= 3:
                lines.append('%s is getting better. Skill %d now, a new deck.' % (r['Name'], target))
        if int(r.get('Grudge', 0)) > 0 and int(r.get('LastCrossed', 0)) < int(state['Day']) - 7:
            r['Grudge'] = int(r['Grudge']) - 1
    return lines


def day(state, content):
    """The nemesis acts, by grudge (see the module doc). Returns lines for the night card."""
    foe = nemesis(state)
    if foe is None:
        return []
    g = int(foe['Grudge'])
    today = int(state['Day'])
    roll = _hash(state, 'nemesis', foe['Id'], today) % 100
    lines = []
    if g >= 9 and not any(s['Job'].get('Showdown') for s in state.get('Specials', [])) and roll < 40:
        job = showdown_job(state, content, foe)
        state['Specials'] = state.get('Specials', []) + [{'Job': job, 'Due': today + 4}]
        phone.text(state, foe['Name'], TAUNTS[9][roll % 2] + ' (%s, until day %d.)' % (job['Name'], today + 4), 'job', {'Job': job['Id'], 'Due': today + 4})
        return ['%s has called you out. A SHOWDOWN is on your board.' % foe['Name']]
    if g >= 7 and roll < 20:
        journal.add_heat(state, 2, '%s tipped the Port Authority' % foe['Name'])
        state.setdefault('Flags', [])
        state['TipOffUntil'] = today + 7
        phone.text(state, foe['Name'], TAUNTS[7][roll % 2])
        return ['%s tipped off the Port Authority about you. Heat +2; the sniffers are looking.' % foe['Name']]
    if g >= 5 and roll < 30:
        state['Sniped'] = today
        phone.text(state, foe['Name'], TAUNTS[5][roll % 3])
        return ['%s took a job off your board before you got to it.' % foe['Name']]
    if roll < 35:
        phone.text(state, foe['Name'], TAUNTS[3][roll % 3])
    return lines


def snipe(game, open_jobs):
    """The board after a nemesis took a contract off it today (the newest generated one)."""
    state = game['State']
    if int(state.get('Sniped', -1)) != int(state['Day']):
        return open_jobs
    generated = [j for j in open_jobs if j.get('Generated') and not j.get('Special')]
    if not generated:
        return open_jobs
    gone = generated[-1]
    return [j for j in open_jobs if j is not gone]


def showdown_job(state, content, foe):
    """Their own system: tier 3, ICE as strong as their skill, Black ICE at the end, their stash in the vault."""
    from . import rng
    corps = [f for f in content['Factions'] if f.get('Kind') == 'corp']
    rng.push(rng.day_seed(int(state['Rng']['Seed']) + 1313, int(state['Day'])))
    try:
        job = jobs.generated_system(3, corps[0], content['Ice'])
    finally:
        rng.pop()
    job['Id'] = 'showdown-%s-%d' % (foe['Id'], int(state['Day']))
    job['Name'] = '%s\'s own rig' % foe['Name']
    job['Brief'] = 'SHOWDOWN: break into %s\'s rig and take their stash. Their ICE is as good as they are (skill %d).' % (foe['Name'], int(foe['Skill']))
    job['Payout'] = 600 + 250 * int(foe['Skill'])
    job['Faction'] = ''
    job['Showdown'] = foe['Id']
    job['Special'] = {'From': foe['Name'], 'Due': int(state['Day']) + 4, 'Needs': ''}
    job['IceBonus'] = max(0, int(foe['Skill']) // 3)
    return job


def settle(state, content, job, won):
    """After a showdown run. Returns lines."""
    foe_id = job.get('Showdown')
    foe = next((r for r in state.get('Rivals', []) if r['Id'] == foe_id), None)
    if foe is None:
        return []
    if won:
        foe['Jailed'] = True
        foe['Grudge'] = 0
        stash = 300 + 150 * int(foe['Skill'])
        journal.add_credits(state, stash, 'rival', '%s\'s stash' % foe['Name'])
        state['Rep']['Street'] = int(state['Rep'].get('Street', 0)) + 10
        phone.text(state, 'The Commons board', '%s is finished. Their rig was emptied and their handle burned. Everyone knows who did it.' % foe['Name'])
        return ['SHOWDOWN WON. %s is finished: their stash, %d, is yours. Street rep +10.' % (foe['Name'], stash)]
    foe['Grudge'] = 2
    foe['Rep'] = int(foe['Rep']) + 100
    from .world import STARTER_PROGRAMS
    lost = next((p for p in state['Deck']['Loaded'] if p not in STARTER_PROGRAMS), '')
    phone.text(state, 'The Commons board', '%s beat you in their own rig. The board is laughing.' % foe['Name'])
    out = ['SHOWDOWN LOST. %s laughs at you on every board in Meridian.' % foe['Name']]
    if lost:
        state['Deck']['Loaded'] = [p for p in state['Deck']['Loaded'] if p != lost]
        state['Deck']['Owned'] = [p for p in state['Deck']['Owned'] if p != lost]
        out.append('They kept a copy of your %s, and wiped yours.' % lost)
    return out


def crossed(state, rival_id, amount, why):
    """You crossed a rival in the net (rivalrun.py calls this). Returns lines."""
    r = grudge(state, rival_id, amount, why)
    if r is None:
        return []
    r['LastCrossed'] = int(state['Day'])
    return []


def respected(state, rival_id):
    r = next((x for x in state.get('Rivals', []) if x['Id'] == rival_id), None)
    if r is not None and int(r.get('Grudge', 0)) >= 3:
        phone.text(state, r['Name'], RESPECT[_hash(state, 'respect', rival_id, state['Day']) % len(RESPECT)])


def model(state):
    """For the dossier: every rival with skill, rep, grudge, status, and the nemesis marked."""
    foe = nemesis(state)
    return [{'Id': r['Id'], 'Name': r['Name'], 'Style': r.get('Style', ''), 'Skill': int(r['Skill']), 'Rep': int(r['Rep']), 'Grudge': int(r.get('Grudge', 0)),
             'Status': 'finished' if r.get('Jailed') else ('dead' if not r.get('Alive') else 'active'), 'Nemesis': foe is not None and foe['Id'] == r['Id'],
             'Why': list(r.get('Why', [])), 'Faction': r.get('Faction', '')} for r in state.get('Rivals', [])]
