"""netrun.py - THE RUN in Altered Horizon: Split Horizon's hacking loop, as the take of a big job, on our d20 (owner
12-02 16:09 "keep the core game and story"; owner 12-07 15:52 "Altered needs to have a focus"; Doc 16:08 and 16:27: "run.py
is THE TAKE of a big job ... game.beat() is where a take resolves"; Gandor RULING H1 s10; NetRunner 2026-12-07). v1, on AH-3.

THE CORE GAME is Split Horizon's own: altered/run.py and altered/system.py are its files (one change, run.beats), and
data/ice.json and data/programs.json are its catalogues. This file is the bridge to the city; game.py wires it.

THE OFFER (H1 s10): ONE run a WEEK, by a fixer, from tier 2. It is last on the board of any district of tier 2 or more
  until she takes one that week. It takes THE WHOLE NIGHT (it must be taken at dusk) and pays 3 x the tier's pay (H4 6).
  The system is the district power's own, made from the city's seed, the district and the week (the same seed, the same
  system); making it does not touch the game's dice. Its ICE tier is the job's tier less one (Split Horizon has four).
THE JOB is three beats like any other. The WAY IN and the WAY OUT are ordinary beats. THE TAKE is the run.
THE WAY IN carries in (RULED, H4 2): a LOUD way in and the system is already awake: the alarm starts at 3. A HURT
  way in is already -1 on every check (H1 s4), in the run too.
THE DECK: 4 memory, deck 5, body 3, trace 40 ticks. She starts with RustKey (a breaker) and TideGauge (a scanner).
THE RUN (Split Horizon's rules, unchanged): move node to node; a Barrier blocks the way until it is broken; a Sentry
  raises the alarm, Attack ICE hits the deck, a Tracer jumps the trace, Black ICE hits her. Every action costs ticks,
  and more as the alarm rises. At user access she copies what a store holds. Jack out with the objective and the take is
  done. The trace running out, the deck failing, or a flatline ends it badly.
ON OUR D20 (RULED, Gandor H4 1): a program against ICE was a percent roll (50, +20 a point of strength, +/-20 for the
  protocol triangle). Here it is H1's check on TECH (her Tech, +2 trained, +2 for a splicer, Story +2, each hurt -1)
  against Split Horizon's bare-die DC (21 - percent/5) PLUS 4; +1 on Master, +1 for each 3 heat with the power. A trained
  splicer with Tech +3 is 15 points over Split Horizon's odds; a trained runner with Tech +1 who is no splicer is 5
  under. The odds are on the button (5 to 95). Her own die if she rolls her own.
WHAT IT HANDS BACK (RULED, H4 3): PASSED, out with the objective: the beat is clean, and the side data she copied sells
  with the job. SHORT, out without the objective but with side data: a miss, half the pay. BLOWN, anything else: the job
  is blown. TRACED is heat with the power as a LOUD miss; a failed deck is a hurt. A FLATLINE is a RESTORE (H2 s1): the
  job is blown, she wakes in a clinic (the night, 40 creds and a tenth of what is left, her hurts cleared), Restores +1.
A button that would finish the trace says so. The board says what has to be broken and her odds on it, and when her best
  breaker is weaker than the system's ICE. Programs are bought at the back of the board, and the deck's 4 memory is held to (shop.py, 0.1.11).
NOT BUILT: the handshake (Jedi's code-breaking puzzle: it needs typed digits in the window); parts for the deck; perks;
  the story's own systems."""
import heapq
import itertools
import json
import os
import zlib

from . import dice, rng, run as run_mod, system

DATA = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'data')
MEMORY, INTEGRITY, TRACE = 4, 5, 40
STARTER = ('brk-1', 'scn-1')
RUN_PAYS, RUN_FROM_TIER = 3, 2                             # H4 6 (amends H1 s10): 3 x the tier's pay, from tier 2
RUN_DC_MORE = 4                                            # H4 1: the DC is Split Horizon's bare-die DC + 4
DECKFAIL_HURT = 1
CLINIC_CUT, CLINIC_TENTH = 40, 10                          # H4 3 / H1 s15: a flatline is a restore: the clinic's cut
LOUD_ALARM = 3                                             # the way in was loud ([CHECK])
PLACES = ('Records Annex', 'Night Desk', 'Billing Host', 'Staging Cluster', 'Archive Shard', 'Payroll Mirror', 'Dispatch Hub',
          'Backup Vault', 'Transit Ledger', 'Clinic Intake')
BRIEFS = ('Copy the quarterly ledger.', 'Copy the access roster.', 'Copy the shipping manifest.', 'Copy the claims file.',
          'Copy the maintenance log. Yes, really.', 'Copy the vendor contracts.', 'Copy the change calendar.')
BY_HAND = 4                         # GEM-707: reading the ICE beside you with no scanner on the deck, twice TideGauge's ticks (Bollard and Stormwall leave no room for one)
MAX_SHOWN = 9                       # the window shows nine options: more than that goes behind "More"
_CACHE = {}


def _data(name):
    if name not in _CACHE:
        with open(os.path.join(DATA, name + '.json'), encoding='utf-8') as handle:
            _CACHE[name] = json.load(handle)
    return _CACHE[name]


def ice_catalog():
    return _data('ice')


def programs():
    return _data('programs')


def tier_of(st, district):
    """The job's tier is the district's (H1 s3; game.tier adds the too-quiet mood's one)."""
    from . import game
    return game.tier(st, district)


def ice_tier(tier):
    """Split Horizon's ICE has four tiers; a run is offered from job tier 2."""
    return max(1, min(4, int(tier) - 1))


def week_of(st):
    return (int(st['Night']) - 1) // 7


def generated_system(tier, power, catalog):
    """Split Horizon's generated contract (jobs.generated_system), with the district's power as the owner: entry, 2 to
    2+tier junctions in a chain (with shortcuts), the objective store at the end, 1 or 2 side stores with data to sell."""
    of_tier = {}
    for ice in catalog:
        if int(ice['Tier']) == tier:
            of_tier[str(ice['Type'])] = str(ice['Id'])
    pick = lambda kind: of_tier.get(kind, '')                                               # noqa: E731
    nodes = [{'Id': 'n1', 'Kind': 'Gateway', 'IceId': pick('Sentry') if tier >= 2 else '', 'Loot': 0, 'Objective': False}]
    links = []
    previous, index = 'n1', 1
    for j in range(rng.randint(2, 2 + tier)):
        index += 1
        node_id = 'n%d' % index
        kinds = ['Barrier', 'Barrier', 'Sentry', 'Tracer'] + (['Black'] if tier >= 3 else [])
        ice_id = pick(rng.choice(kinds)) if rng.chance(55 + 10 * tier) else ''
        nodes.append({'Id': node_id, 'Kind': 'Security' if ice_id.startswith('sen-') else 'Junction', 'IceId': ice_id, 'Loot': 0, 'Objective': False})
        links.append({'A': previous, 'B': node_id})
        if j > 0 and rng.chance(40):
            links.append({'A': 'n1', 'B': node_id})
        previous = node_id
    index += 1
    objective = 'n%d' % index
    nodes.append({'Id': objective, 'Kind': 'DataStore', 'IceId': pick(rng.choice(['Attack', 'Black'] if tier >= 3 else ['Attack', 'Sentry'])), 'Loot': 0, 'Objective': True})
    links.append({'A': previous, 'B': objective})
    for _ in range(rng.randint(1, 2)):
        index += 1
        node_id = 'n%d' % index
        start = rng.choice([n for n in nodes if n['Kind'] != 'DataStore'])['Id']
        nodes.append({'Id': node_id, 'Kind': 'DataStore', 'IceId': pick('Sentry') if rng.chance(50) else '',
                      'Loot': 40 * tier + 10 * rng.randint(1, 6), 'Objective': False})
        links.append({'A': str(start), 'B': node_id})
    name = power[4:] if power.lower().startswith('the ') else power
    return {'Id': 'gen-%d' % rng.randint(1000, 9999), 'Name': '%s %s' % (name, rng.choice(PLACES)), 'Tier': tier, 'Faction': power,
            'Payout': 250 * tier * tier + 50 * rng.randint(0, 6), 'Brief': rng.choice(BRIEFS), 'Entry': 'n1', 'Nodes': nodes, 'Links': links,
            'Generated': True}


def key_for(st):
    return 'run:week%d' % week_of(st)


def spent(st, d=None):
    """True where a run would be on this board (tier 2 up) had she not taken this week's."""
    d = d or st['City']['Districts'][st['At']]
    return key_for(st) in st['Done'] and tier_of(st, d) >= RUN_FROM_TIER


def next_run_night(st):
    """The first night of next week, when the boards have a run again."""
    return (week_of(st) + 1) * 7 + 1


def offer(st, d=None):
    """This week's run, as this district's fixer offers it: {'Key', 'Tier', 'System' (a template)}; None if she has
    taken one this week or the district is tier 1. (The pay is the board's: 4 x the tier's pay there.)"""
    d = d or st['City']['Districts'][st['At']]
    key, tier = key_for(st), tier_of(st, d)
    if key in st['Done'] or tier < RUN_FROM_TIER:
        return None
    seed = zlib.crc32(('netrun|%s|%s|%s' % (st['City']['Seed'], d['Id'], week_of(st))).encode('utf-8'))
    rng.push(seed)                                       # its own stream: the game's dice are not touched
    try:
        template = generated_system(ice_tier(tier), d['Power'], ice_catalog())
    finally:
        rng.pop()
    return {'Key': key, 'Tier': tier, 'System': template}


def owned(st):
    return st.setdefault('Programs', list(STARTER))


def loaded(st):
    """The ids on the deck: her last choice (0.1.11). A life from before that has what it always had, up to the deck's memory."""
    if 'Loaded' not in st:
        room, st['Loaded'] = MEMORY, []
        for p in programs():
            if p['Id'] in owned(st) and int(p['MemoryCost']) <= room:
                st['Loaded'].append(p['Id'])
                room -= int(p['MemoryCost'])
    return st['Loaded']


def loadout(st):
    have = loaded(st)
    return [dict(p) for p in programs() if p['Id'] in have]


def long_odds(st, o):
    """The board's line about a run (Gandor, a-reason-to-leave-home s4): what has to be broken and her odds on it, the Black ICE,
    and ' Your best breaker is strength 3 and its ICE is strength 6: long odds.' when it is."""
    from . import shop
    t = o['System']
    hardest = max([int(i['Strength']) for i in ice_catalog() if int(i['Tier']) == int(t['Tier'])] or [0])
    mine = best_breaker(st)
    say = shop.words('run_line')
    if not has_to_break(o, st):
        said = say['no_barrier']
    else:
        breaker, n = board_odds(st, o)
        said = say['barrier'].format(n=n, program=breaker['Name']) if breaker else say['barrier_no_breaker']
    if any(n['Ice'] and n['Ice']['Type'] == 'Black' for n in as_run(o)['Nodes']):
        said += say['black_ice']
    ticks = plan_ticks(st, o)
    if ticks:
        said += say['time'].format(ticks=ticks, have=TRACE)
    # nothing to break, nothing to say about breakers (Gandor, 18:41 Dec 22, for 0.1.16)
    return said + ('' if mine >= hardest or not mine or not has_to_break(o, st) else ' Your best breaker is strength %d and its ICE is strength %d: long odds.' % (mine, hardest))


def as_run(o):
    """The system of an offer as the run will find it, the Black ICE put in as start() puts it."""
    live = system.new_instance(o['System'], ice_catalog())
    black_on_the_path(live, int(o.get('Tier', 2)))
    return live


def plan_ticks(st, o):
    """About how many ticks the job takes her, for the board (Gandor, 0.1.15): the way has_to_break() counts, and for each ICE on it as many
    tries as her odds ask for. None when she has no way in and out at all, or nothing to break it with."""
    ice, lot, ticks = _way(o, st)
    breakers = [p for p in loadout(st) if p['Category'] == 'Breaker']
    if not ticks or (lot and not breakers):
        return None
    for wall in lot:
        best, n = _odds_on(st, wall, breakers)
        ticks += (100.0 / max(5, n) - 1) * int(best['Ticks'])
    return int(ticks + 0.5)


def has_to_break(o, st=None):
    """The ICE she cannot do the job without breaking, or None when there is a way in, the copy, and a way out with it, all on what her
    deck and she can take, inside the trace (NetRunner, 0.1.12: the first count stopped at the objective, and it often stands on Attack ICE
    that hits the deck once as she walks in and once more as she leaves). When breaking one is enough it is the one that is easiest for
    her, the objective's own first; when it takes more than one, the hardest of the easiest lot."""
    return _way(o, st)[0]


def _way(o, st=None):
    """(the ICE has_to_break() names, all the ICE that has to be broken that way, the ticks it takes when each breaks at the first try)."""
    live = as_run(o)
    deck = loadout(st) if st is not None else []
    key = (json.dumps(live, sort_keys=True), tuple(p['Id'] for p in deck))
    if key not in _BREAKS:
        if len(_BREAKS) > 200:
            _BREAKS.clear()
        _BREAKS[key] = _lot(live, deck)
    return _BREAKS[key]


_BREAKS = {}


def _lot(live, deck):
    way = paid_way_out(live, deck)
    if way:
        return None, [], way
    mine = [p for p in deck if p['Category'] == 'Breaker']
    stands = [n for n in live['Nodes'] if n['Ice'] and n['Ice']['Type'] in ('Barrier', 'Attack', 'Black')]

    def hard(n):
        odds = max([run_mod.match_chance(p, n['Ice']) for p in mine] or [0])
        return (-odds, int(n['Ice']['Strength']), not n['Objective'])
    for size in (1, 2, 3):
        lots = [sorted(lot, key=hard) for lot in itertools.combinations(stands, size) if paid_way_out(live, deck, [n['Id'] for n in lot])]
        if lots:
            lot = min(lots, key=lambda lot: [hard(n) for n in reversed(lot)])
            return lot[-1]['Ice'], [n['Ice'] for n in lot], paid_way_out(live, deck, [n['Id'] for n in lot])
    return (max(stands, key=hard)['Ice'] if stands else None), [], False


def paid_way_out(live, deck, broken=()):
    """The ticks it takes her to walk in, copy the objective and leave with it, breaking nothing but these, or False if she can't. run.py's own costs and hits, counted without
    dice: a decoy eats one hit on the way in (never the one on leaving), a shield soaks for the deck, a Utility halves the copy."""
    at = {n['Id']: n for n in live['Nodes']}
    ways = {i: system.neighbors(live, i) for i in at}
    tricks = [p for p in deck if p['Category'] in ('Decoy', 'Shield')]
    copy_ticks = 2 if any(p['Category'] == 'Utility' for p in deck) else 4
    breaker = min((p for p in deck if p['Category'] == 'Breaker'), key=lambda p: int(p['Ticks']), default=None)

    def cost(alarm, base):
        return max(1, base + alarm // 3)
    ticks = alarm = 0
    eyes = min((int(p['Ticks']) for p in deck if p['Category'] == 'Scanner'), default=BY_HAND)
    for nid in broken:                                                       # read it (GEM-707), then one try, and it holds
        ticks += cost(alarm, eyes) * (at[nid]['Ice']['Type'] != 'Barrier')         # a Barrier that shuts her way is read by her hand on it
        ticks += cost(alarm, int(breaker['Ticks'])) if breaker else 0
        alarm = min(10, alarm + (int(breaker['Noise']) if breaker else 0))
    # ticks first, so the quickest is looked at first: (ticks, alarm, node, copied, health, deck, shield, decoys, when each trick is ready)
    todo = [(ticks, alarm, live['Entry'], False, run_mod.FULL_HEALTH, INTEGRITY, 0, 0, (0,) * len(tricks))]
    seen = {}
    while todo:
        ticks, alarm, here, copied, health, whole, shield, decoys, ready = heapq.heappop(todo)
        key = (-ticks, -alarm, health, whole, shield, decoys) + tuple(-max(r - ticks, 0) for r in ready)
        old = seen.setdefault((here, copied), [])
        if any(all(x >= y for x, y in zip(k, key)) for k in old):
            continue
        old.append(key)
        ice = at[here]['Ice'] if here not in broken else None
        if copied:
            left = [health, whole + shield]
            if ice and ice['Type'] == 'Attack':
                left[1] -= int(ice['Damage'])
            if ice and ice['Type'] == 'Black':
                left[0] -= run_mod.black_hit({'Health': health}, ice['Damage'])
            if min(left) > 0:
                return ticks                                                 # the quickest first, so this is how long it takes (0.1.15)
        after = []
        if at[here]['Objective'] and not copied:
            t = ticks + cost(alarm, 3) * (int(at[here]['Access']) < 2)
            after.append((t + cost(alarm, copy_ticks), alarm, here, True, health, whole, shield, decoys, ready))
        for i, p in enumerate(tricks):
            if (decoys > 2 if p['Category'] == 'Decoy' else shield > 8):
                continue
            t = max(ticks, ready[i]) + cost(alarm, int(p['Ticks']))
            again = ready[:i] + (t + int(p['Cooldown']),) + ready[i + 1:]
            if p['Category'] == 'Decoy':
                after.append((t, min(10, alarm + int(p['Noise'])), here, copied, health, whole, shield, decoys + 1, again))
            else:
                after.append((t, alarm, here, copied, health, whole, shield + int(p['Strength']), decoys, again))
        for nid in ways[here]:
            ice = at[nid]['Ice'] if nid not in broken else None
            if ice and ice['Type'] == 'Barrier':
                continue
            t, a, h, w, sh, d = ticks + cost(alarm, 1), alarm, health, whole, shield, decoys
            if ice and d:
                d -= 1
            elif ice and ice['Type'] == 'Sentry':
                a = min(10, a + 3)
            elif ice and ice['Type'] == 'Tracer':
                t += 3
            elif ice and ice['Type'] == 'Attack':
                soaked = min(sh, int(ice['Damage']))
                sh, w = sh - soaked, w - (int(ice['Damage']) - soaked)
            elif ice and ice['Type'] == 'Black':
                h -= run_mod.black_hit({'Health': h}, ice['Damage'])
            after.append((t, a, nid, copied, h, w, sh, d, ready))
        for s in after:
            if s[0] < TRACE and s[4] > 0 and s[5] > 0:
                heapq.heappush(todo, s)
    return False


def board_odds(st, o):
    """(her best loaded breaker against that ICE, the percent a try), as the run's own button will show it (heat with the power
    not counted: it is "about"). (None, None) when nothing has to be broken, or there is no breaker on the deck."""
    wall = has_to_break(o, st)
    breakers = [p for p in loadout(st) if p['Category'] == 'Breaker']
    if not wall or not breakers:
        return None, None
    return _odds_on(st, wall, breakers)


def _odds_on(st, wall, breakers):
    best = max(breakers, key=lambda p: run_mod.match_chance(p, wall))
    from . import skills
    dc = dc_for(run_mod.match_chance(best, wall)) + RUN_DC_MORE + skills.push(st) + (1 if st['C']['Style'] == 'master' else 0)
    return best, dice.odds(_parts(st), dc)


def jack_in_words(st, job):
    t = job['Run']['System']
    loud = 'loud' in (job.get('Marks') or [])[:1]                            # Gandor by hand: the run was lost at the door, and the game did not say so
    return 'Jack in to the %s. (%d nodes; the trace is %d ticks; the rest of the night)%s' % (
        t['Name'], len(t['Nodes']), TRACE, ' They heard you come in. Everything in there takes longer tonight.' if loud else '')


def running(st):
    return bool(st.get('Run'))


def _parts(st):
    """H1 s4's check on Tech: the game's own parts (trained, line of work, Story, hurts, a beat that went badly)."""
    from . import game
    p = game.parts(st, 'Tech', 'run program')
    if st.get('Altered'):                                # H2 s1: past the horizon, checks in the Lattice +1
        p.append((1, 'altered'))
    return p


def dc_for(chance, st=None):
    """The d20 DC that is this percent on a bare die: 70% is 7 or better. With the game (H4 1): that DC + 4, because
    her Tech, training and line of work now count; Master +1, and +1 for each 3 heat with the power whose system it is."""
    dc = 21 - int(chance) // 5
    if st is not None:
        from . import skills
        dc += RUN_DC_MORE + skills.push(st) + (1 if st['C']['Style'] == 'master' else 0) + st['Heat'].get((st.get('RunJob') or {}).get('Power'), 0) // 3
    return dc


def _roll(st):
    if st.get('Own'):
        return max(1, min(20, int(st['Own'].pop(0))))
    return rng.randint(1, 20)


def _targets(run):
    live = run['System']
    return [run['Position']] + list(system.neighbors(live, run['Position']))


def is_read(run, n):
    """She knows what runs there: a scanner read it, she has stood on it, she missed it and it answered (Gandor, 2026-12-22 11:35), or it is
    a Barrier that shuts her way (Gandor, 12:58)."""
    return bool(n['Visited'] or n['Id'] in run['Scanned'] or _in_her_way(run, n))


def _in_her_way(run, n):
    return bool(n['Ice'] and n['Ice']['Type'] == 'Barrier' and run_mod.ice_active(n['Ice']) and n['Revealed'] and
                n['Id'] in system.neighbors(run['System'], run['Position']))


def _hand_on(run):
    """A Barrier next to her stays read when she walks on. Returns a line for each new one (Shakespeare's)."""
    out = []
    for nid in sorted(system.neighbors(run['System'], run['Position']), key=_number):
        n = system.node(run['System'], nid)
        if nid not in run['Scanned'] and not n['Visited'] and _in_her_way(run, n):
            run['Scanned'].append(nid)
            out.append('%s at %s: you have your hand on it. That is as good as reading it.' % (n['Ice']['Name'], nid))
    return out


def aimed(run, p):
    """(the nodes this Breaker or Stealth can be aimed at now, the ones next to her with something unread on them), in number order,
    the one she stands on last: it is seldom the one in her way."""
    can, dark = [], []
    for nid in sorted(_targets(run), key=lambda i: (i == run['Position'], _number(i))):
        n = system.node(run['System'], nid)
        if not run_mod.ice_active(n['Ice']) or not n['Revealed']:
            continue
        if not is_read(run, n):
            dark.append(nid)
        elif p['Category'] == 'Breaker' or n['Ice']['Type'] == 'Sentry':
            can.append(nid)
    return can, dark


def _dark(run):
    """The nodes within reach that run something she has not read."""
    at = [system.node(run['System'], nid) for nid in sorted(_targets(run), key=_number)]
    return [n['Id'] for n in at if n['Revealed'] and run_mod.ice_active(n['Ice']) and not is_read(run, n)]


def _and(ids):
    return ids[0] if len(ids) == 1 else ', '.join(ids[:-1]) + ' and ' + ids[-1]


def _number(nid):
    return (int(''.join(c for c in nid if c.isdigit()) or 0), nid)


def uses(st):
    """Every program she can run now: [(program, target node id or '', percent or None)]. A Breaker (and a Stealth) only on ICE she has read."""
    run = st['Run']
    out = []
    for p in run['Loadout']:
        cat = p['Category']
        if cat == 'Utility' or (p['Id'] in run['ReadyAt'] and run['Ticks'] < run['ReadyAt'][p['Id']]):
            continue
        if cat in ('Breaker', 'Stealth'):
            for nid in aimed(run, p)[0]:
                out.append((p, nid, run_mod.match_chance(p, system.node(run['System'], nid)['Ice'])))
        else:
            out.append((p, '', None))
    return out


def cooling(run):
    """[(program, ticks left)]: what is loaded and has just run (0.1.11: the programs she starts with never cool; the ones for sale do)."""
    left = [(p, int(run['ReadyAt'].get(p['Id'], 0)) - int(run['Ticks'])) for p in run['Loadout'] if p['Category'] != 'Utility']
    return [(p, n) for p, n in left if n > 0]


def _miss(run, p, ice):
    """What a miss costs, on the button (0.1.11): from tier 4 one miss against Black ICE is a flatline, and nothing said so."""
    if p['Category'] != 'Breaker' or ice['Type'] not in ('Attack', 'Black') or run['BufferLeft'] > 0 and ice['Type'] == 'Black':
        return ''
    hit = int(ice['Damage'])
    if ice['Type'] == 'Black':
        hit = run_mod.black_hit(run, hit)
        return '; a miss hits you for %d%s' % (hit, ', A FLATLINE' if hit >= run['Health'] else '')
    hit = max(0, hit - run['ShieldPoints'])
    return '; a miss hits the deck for %d%s' % (hit, ', AND THAT IS THE DECK' if hit >= run['Integrity'] else '') if hit else ''


def _step(run, ice, leaving=False):
    """What the ICE's own hit costs her, on the button, when she steps onto it or jacks out beside it. Only for ICE she has read."""
    if not ice or not run_mod.ice_active(ice) or ice['Type'] not in ('Attack', 'Black'):
        return ''
    hit = int(ice['Damage'])
    if run['DecoyCharges'] > 0 and not leaving:                  # run.py sends any ICE after a decoy, Black ICE too
        return ''
    if ice['Type'] == 'Black':
        hit = run_mod.black_hit(run, hit)
        return '' if run['BufferLeft'] > 0 else '; it hits you for %d%s' % (hit, ', A FLATLINE' if hit >= run['Health'] else '')
    hit = max(0, hit - run['ShieldPoints'])
    return '; it hits the deck for %d%s' % (hit, ', AND THAT IS THE DECK' if hit >= run['Integrity'] else '') if hit else ''


def _ticks(run, cost):
    """'4 ticks' for a button, and a plain warning when that many ticks finishes the trace."""
    left = run['TraceMax'] - run['Ticks']
    return '%d tick%s%s' % (cost, '' if cost == 1 else 's', '; THE TRACE HAS %d LEFT: THIS FINISHES IT' % left if cost >= left else '')


def best_breaker(st):
    return max([int(p['Strength']) for p in loadout(st) if p['Category'] == 'Breaker'] or [0])


def _ice_words(run, n):
    ice = n['Ice']
    if not ice:
        return 'no ICE'
    if ice['Broken']:
        return '%s, broken' % ice['Name']
    if ice['Bypassed']:
        return '%s, slipped past' % ice['Name']
    if is_read(run, n):
        return '%s (%s, %s, strength %d)' % (ice['Name'], ice['Type'], ice['Protocol'] or 'no protocol', int(ice['Strength']))
    return 'something is running there'


def lines(st):
    """The run as she sees it: the clocks, then every node she knows of."""
    run = st['Run']
    live = run['System']
    out = ['%s. TRACE %d of %d   ALARM %d of %d   DECK %d of %d   YOU %d of 3%s' % (
        live['Name'], run['Ticks'], run['TraceMax'], run['Alarm'], run['AlarmMax'], run['Integrity'], run['IntegrityMax'], run['Health'],
        ('   SHIELD %d' % run['ShieldPoints']) if run['ShieldPoints'] else '')]
    for n in live['Nodes']:
        if not n['Revealed']:
            continue
        bits = [_ice_words(run, n)]
        if n['Objective']:
            bits.append('THE OBJECTIVE' + (', copied' if n['Looted'] else ''))
        elif int(n['Loot']) > 0 and (n['Visited'] or n['Id'] in run['Scanned']):
            bits.append('data worth %d%s' % (int(n['Loot']), ', copied' if n['Looted'] else ''))
        if n['Access'] >= 2:
            bits.append('user access')
        here = '> ' if n['Id'] == run['Position'] else '  '
        out.append('%s%s %s: %s. Links: %s' % (here, n['Id'], n['Kind'], '; '.join(bits), ', '.join(system.neighbors(live, n['Id']))))
    return out


def leaving_words(st):
    """What jacking out now costs (Shakespeare, 0.1.13 r2): side data copied is half the pay, unless the way in was a miss already."""
    if int(st['Run'].get('Loot') or 0) <= 0:
        return 'Jack out, the job undone: no pay for it, and no other run this week.'
    if int((st.get('Job') or {}).get('Misses') or 0) == 0:
        return 'Jack out, the job undone: half the pay, for what you have copied. No other run this week.'
    return 'Jack out, the job undone. That is the second miss: no pay for it, and no other run this week.'


def options(st):
    """[(text, command)] while a run is on. Odds on every button that rolls."""
    run = st['Run']
    live = run['System']
    here = system.node(live, run['Position'])
    parts = _parts(st)
    sub = str(st.get('RunSub') or '')
    if sub == 'prog':
        return _program_rows(st)
    if sub.startswith('aim:'):
        p = run_mod.loaded_program(run, sub[4:])
        rows = [_use_row(st, p, nid, chance) for q, nid, chance in uses(st) if p and q['Id'] == p['Id']]
        return rows + [('Back.', 'run:back')] if rows else _program_rows(st)
    bite = (' (%s gets one more hit in%s)' % (here['Ice']['Name'], _step(run, here['Ice'], leaving=True))) if (
        run_mod.ice_active(here['Ice']) and here['Ice']['Type'] in ('Attack', 'Black')) else ''
    if sub == 'leave':              # Dexter, by hand on r2: 'Jack out' takes the number that 'Run a program' had one node back, and one key threw the week's run away
        return [('Stay in.', 'run:back'), (leaving_words(st) + bite, 'run:out')]
    # GEM-707: a key does the same thing all through a run. 1 is a program, 2 is the data here, 3 is the way out, and from 4 on they are doors.
    head = [('Run a program.', 'run:prog')]
    worth = here['Objective'] or int(here['Loot']) > 0
    if worth and not here['Looted'] and here['Access'] < 2:
        head.append(('Get user access here. (%s)' % _ticks(run, run_mod.action_cost(run, 3)), 'run:esc'))
    elif worth and not here['Looted']:
        base = 4 if here['Objective'] else 2 + int(here['Loot']) // 50
        if any(p['Category'] == 'Utility' for p in run['Loadout']):
            base = (base + 1) // 2
        head.append(('Copy %s. (%s)' % ('the objective' if here['Objective'] else 'the data here, worth %d' % int(here['Loot']), _ticks(run, run_mod.action_cost(run, base))), 'run:copy'))
    else:
        head.append(('You have copied what was here.' if worth else 'There is nothing to copy at %s.' % here['Id'], 'no'))
    head.append(('Jack out with the objective.%s' % bite, 'run:out') if run['ObjectiveDone'] else ('Jack out, the job undone. (it asks first)%s' % bite, 'run:leave'))
    doors = []
    for nid in sorted(system.neighbors(live, run['Position']), key=_number):         # by number, open or shut, so a door you break keeps its key
        n = system.node(live, nid)
        if not n['Revealed']:
            continue
        ice, known = n['Ice'], is_read(run, n)
        if run_mod.ice_active(ice) and ice['Type'] == 'Barrier':
            doors.append(('%s, %s is shut. WHY NOT: %s. Break it, or find a way round.' % (
                nid, n['Kind'], '%s is a Barrier' % ice['Name'] if known else 'a Barrier stands there'), 'no'))
            continue
        doors.append(('Move to %s, %s. (%s; %s)' % (nid, n['Kind'], _ice_words(run, n), _ticks(run, run_mod.action_cost(run, 1)) + (_step(run, ice) if known else '')), 'run:move:%s' % nid))
    return head + _page(st, doors, [], room=MAX_SHOWN - len(head))


def _use_row(st, p, nid, chance):
    """One button that runs a program, with its odds and its price."""
    run = st['Run']
    cost = run_mod.action_cost(run, int(p['Ticks']))
    if chance is None:
        return ('%s. (%s; %s)' % (p['Name'], p['Description'].rstrip('.'), _ticks(run, cost)), 'run:use:%s:' % p['Id'])
    ice = system.node(run['System'], nid)['Ice']
    return ('%s on %s at %s. (Tech %d%%; %s%s)' % (
        p['Name'], ice['Name'], nid, dice.odds(_parts(st), dc_for(chance, st)), _ticks(run, cost),
        (('; alarm +%d' % int(p['Noise'])) if int(p['Noise']) else '') + _miss(run, p, ice)), 'run:use:%s:%s' % (p['Id'], nid))


def _program_rows(st):
    """GEM-707: a row for each program on the deck, always the same row, all through the run; one that cannot run says why."""
    run = st['Run']
    ready, cool, rows = {}, dict((p['Id'], n) for p, n in cooling(run)), []
    for p, nid, chance in uses(st):
        ready.setdefault(p['Id'], []).append((nid, chance))
    mine = [p for p in run['Loadout'] if p['Category'] != 'Utility']
    for p in mine:
        can = ready.get(p['Id'], [])
        if p['Id'] in cool:
            rows.append(('%s. WHY NOT: it cools down in %d.' % (p['Name'], cool[p['Id']]), 'no'))
        elif len(can) == 1:
            rows.append(_use_row(st, p, *can[0]))
        elif can:
            rows.append(('%s: choose from %s.' % (p['Name'], ', '.join('%s at %s' % (system.node(run['System'], nid)['Ice']['Name'], nid) for nid, _ in can)), 'run:aim:%s' % p['Id']))
        else:
            rows.append((_no_aim(run, p), 'no'))
    if not any(p['Category'] == 'Scanner' for p in mine):
        dark = _dark(run)
        rows.append(('Read what is next to you by hand: %s. (%s)' % (_and(dark), _ticks(run, run_mod.action_cost(run, BY_HAND))), 'run:read') if dark else
                    ('Read by hand. WHY NOT: you know what runs next to you.', 'no'))
    if any(int(p['Cooldown']) for p in mine):
        rows.append(('Wait. %s. (%s)' % (', '.join('%s cools down in %d' % (p['Name'], n) for p, n in cooling(run)), _ticks(run, 1)), 'run:wait') if cool else
                    ('Wait. WHY NOT: nothing is cooling down.', 'no'))
    return rows + [('Back.', 'run:back')]


def _no_aim(run, p):
    """Why a Breaker or a Stealth has nothing to run on from here (Shakespeare's words for ICE she has not read)."""
    dark = aimed(run, p)[1]
    if not dark:
        return '%s. WHY NOT: there is no %s next to you.' % (p['Name'], 'ICE' if p['Category'] == 'Breaker' else 'Sentry')
    eyes = next((q for q in run['Loadout'] if q['Category'] == 'Scanner'), None)
    return "%s on something you haven't read at %s. WHY NOT: %s" % (
        p['Name'], _and(dark), '%s reads it first, for %s.' % (eyes['Name'], _ticks(run, run_mod.action_cost(run, int(eyes['Ticks'])))) if eyes else 'read it by hand first, for %s.' % _ticks(run, run_mod.action_cost(run, BY_HAND)))


def _page(st, many, last, more='run:more', room=0):
    """Never more than MAX_SHOWN: the long list is paged, the last ones are always there."""
    room = room or MAX_SHOWN - len(last)
    if len(many) <= room:
        return many + last
    room -= 1
    page = int(st.get('RunPage', 0))
    if page * room >= len(many):
        page = st['RunPage'] = 0
    return many[page * room:(page + 1) * room] + [('More.', more)] + last


def needs_roll(st, cmd):
    """The d20 a command will roll, for the own-dice prompt, or None."""
    if not running(st) or not cmd.startswith('run:use:'):
        return None
    _, _, pid, nid = cmd.split(':')
    hit = next(((p, n, c) for p, n, c in uses(st) if p['Id'] == pid and n == nid and c is not None), None)
    if not hit:
        return None
    ice = system.node(st['Run']['System'], nid)['Ice']
    return {'Who': st['C']['Name'], 'What': '%s on %s, Tech' % (hit[0]['Name'], ice['Name']), 'Parts': _parts(st), 'Dc': dc_for(hit[2], st)}


BLACK_FROM_TIER = 3          # AH-21 (Gandor AH-20 2): from this tier a run has Black ICE on the way to the objective (his fallback: 4)
BLACK_BY_TIER = {3: 'blk-1', 4: 'blk-2'}       # tier 5 and up: blk-3


def _path(live, start, goal):
    """The shortest way from start to goal (node ids, both ends), or []."""
    prev, todo = {start: None}, [start]
    while todo:
        here = todo.pop(0)
        if here == goal:
            out = []
            while here is not None:
                out.append(here)
                here = prev[here]
            return out[::-1]
        for nxt in system.neighbors(live, here):
            if nxt not in prev:
                prev[nxt] = here
                todo.append(nxt)
    return []


def black_on_the_path(live, tier):
    """AH-21: from BLACK_FROM_TIER, make sure one node on the shortest way to the objective carries Black ICE. The ICE
    closest to the objective (not a module's named ICE) turns Black; with no ICE on the way, the node before the objective
    gets it. Returns the node id changed, or ''."""
    if tier < BLACK_FROM_TIER:
        return ''
    goal = next((n['Id'] for n in live['Nodes'] if n['Objective']), None)
    way = _path(live, live['Entry'], goal) if goal else []
    steps = [system.node(live, nid) for nid in way[1:]]
    if not steps or any(n['Ice'] and n['Ice']['Type'] == 'Black' for n in steps):
        return ''
    iced = [n for n in steps if n['Ice'] and n['Ice']['Name'] == next((i['Name'] for i in ice_catalog() if i['Id'] == n['Ice']['Id']), n['Ice']['Name'])]
    target = iced[-1] if iced else (steps[-2] if len(steps) > 1 else steps[-1])
    rec = next(i for i in ice_catalog() if i['Id'] == BLACK_BY_TIER.get(tier, 'blk-3'))
    target['Ice'] = {'Id': rec['Id'], 'Name': rec['Name'], 'Type': rec['Type'], 'Strength': rec['Strength'], 'Damage': rec['Damage'],
                     'Protocol': str(rec.get('Protocol', '') or ''), 'Broken': False, 'Bypassed': False}
    return target['Id']


def start(st, job=None, way_in='clean'):
    """Jack in. job: an offer() (default: this district's, this week's). way_in: 'clean', 'loud' or 'hurt', what the
    job's first beat gave (H1 s10). Returns the lines to show; then options(st) and command(st, cmd) play it, and
    st['RunResult'] ('passed', 'short' or 'blown') and st['RunSummary'] are set when it ends."""
    o = job or offer(st)
    if not o or running(st):
        return []
    live = system.new_instance(o['System'], ice_catalog())
    black_on_the_path(live, int(o.get('Tier', 2)))
    st['Run'] = run_mod.new_run(live, loadout(st), trace_max=TRACE, integrity=INTEGRITY)
    st['RunJob'] = {'Key': o['Key'], 'Tier': int(o.get('Tier', 2)), 'Name': o['System']['Name'], 'Brief': o['System']['Brief'],
                    'Power': o['System'].get('Faction'), 'WayIn': way_in if way_in in ('clean', 'loud', 'hurt') else 'clean'}
    st['RunSub'], st['RunPage'] = '', 0
    st.pop('RunResult', None)
    st.pop('RunSummary', None)
    out = ['You find a quiet corner, a socket and a lie about why you are there. You jack in.',
           '%s. %s' % (o['System']['Name'], o['System']['Brief'])]
    if st['RunJob']['WayIn'] == 'loud':
        st['Run']['Alarm'] = LOUD_ALARM
        out.append('The way in was loud. The system is already awake: alarm %d.' % LOUD_ALARM)
    return out + _hand_on(st['Run']) + lines(st)


def command(st, cmd):
    """One step of a run. Returns the lines to show."""
    if not running(st):
        return []
    run = st['Run']
    bits = cmd.split(':')
    what = bits[1] if len(bits) > 1 else ''
    out = []
    if what == 'prog':
        st['RunSub'], st['RunPage'] = 'prog', 0
        return out
    if what == 'leave':
        st['RunSub'], st['RunPage'] = 'leave', 0
        return out
    if what == 'aim' and len(bits) == 3:
        st['RunSub'], st['RunPage'] = 'aim:' + bits[2], 0
        return out
    if what == 'use' and len(bits) == 4 and bits[3]:
        p, nid = run_mod.loaded_program(run, bits[2]), bits[3]
        if p and p['Category'] in ('Breaker', 'Stealth') and nid in aimed(run, p)[1]:
            return ['(%s)' % _no_aim(run, p)]           # never from a button: only ICE she has read has one
    if what == 'back':
        st['RunSub'], st['RunPage'] = 'prog' if str(st.get('RunSub') or '').startswith('aim:') else '', 0      # one step back: Esc uses this too
        return out
    if what == 'more':
        st['RunPage'] = int(st.get('RunPage', 0)) + 1
        return out
    st['RunPage'] = 0
    if what == 'move' and len(bits) == 3:
        res = run_mod.move(run, bits[2])
    elif what == 'use' and len(bits) == 4:
        st['RunSub'] = ''
        parts = _parts(st)

        up = []

        def shown(chance):                              # run.beats: a shown d20 on Tech in place of the percent roll
            dc = dc_for(chance, st)
            r = _roll(st)
            out.extend(dice.check_lines('%s, Tech' % st['C']['Name'], r, parts, dc))
            if st.get('Job'):
                st['Job']['Shaken'] = False             # GEM-541: "the next beat is at -2" is one roll, here as on the street
            if dice.passed(r, parts, dc):
                from . import skills, game
                game.tell(up, skills.used(st, 'run program'))
                return True
            return False
        keep, run_mod.beats = run_mod.beats, shown
        try:
            res = run_mod.run_program(run, bits[2], bits[3])
        finally:
            run_mod.beats = keep
    elif what == 'esc':
        res = run_mod.escalate(run)
    elif what == 'wait' and cooling(run):               # 0.1.11: Split Horizon's own wait. Without it one miss at a door ends the run
        res = run_mod.wait(run)
    elif what == 'read' and _dark(run) and not any(p['Category'] == 'Scanner' for p in run['Loadout']):
        st['RunSub'] = ''                                # as after TideGauge
        res = run_mod.read_by_hand(run, _dark(run), BY_HAND)
        res['Text'] = res['Text'] and 'You read %s by hand.' % _and(res['Read'])
    elif what == 'copy':
        res = run_mod.copy(run)
    elif what == 'out':
        res = run_mod.jack_out(run)
    else:
        return out
    if res['Text']:
        out.append(res['Text'])
    elif not res['Ok'] and res['Reason'] and res['Reason'] != 'traced':
        out.append('(%s)' % res['Reason'])
    out += up if what == 'use' and len(bits) == 4 else []
    if run['Status'] != 'active':
        return out + finish(st)
    return out + _hand_on(run) + lines(st)


def result(summary):
    """PASSED, SHORT or BLOWN (H1 s4), from Split Horizon's run summary."""
    if summary['Status'] == 'jackedout' and summary['ObjectiveDone']:
        return 'passed'
    if summary['Status'] == 'jackedout' and int(summary['Loot']) > 0:
        return 'short'
    return 'blown'


def finish(st):
    """The run is over. Sets st['RunResult'] and st['RunSummary'] and says how it ended; the game settles the job (the
    pay, the heat, the hurt and the night are game.run_take's and game.wrap's)."""
    run = st.pop('Run')
    st.pop('RunJob', None)
    st.pop('RunSub', None)
    st.pop('RunPage', None)
    s = st['RunSummary'] = run_mod.summary(run)
    res = st['RunResult'] = result(s)
    if res == 'passed':
        return ['PASSED. Out clean, with the objective%s.' % ((', and side data worth %d' % s['Loot']) if s['Loot'] else '')]
    if res == 'short':
        return ['Out, without what you went in for. The fixer takes the side data instead.']
    if s['Status'] == 'traced':
        return ['BLOWN: TRACED. They have a line on where you were sitting. You leave by the back, and what you copied stays behind.']
    if s['Status'] == 'deckfail':
        return ['BLOWN. %s' % ('FLATLINE. The jack is still warm when somebody finds you.' if s['Flatline'] else
                              'The deck dies in your hands and takes some of you with it.')]
    return ['BLOWN. You pull the jack with nothing to show for the night.']
