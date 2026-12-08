"""Build region modules and extra content from Scribe's unit files (out2/*.md) and wire them into the world.

usage: python -m tools.build_modules <out2-folder>

For each region module (mall, orchard, psalm, salt, north, cross): units a-d are converted and merged into
data/modules/<id>.json, then wired: hub quest links show until the quest is done; the hub gets a way home;
Cinder Hollow's 'roads' scene gets a journey there; the map gets the place. Also builds life (Hollow daily events),
road2 (more road encounters, merged into road), inter1 and inter2 (campaign interludes)."""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from tools import scribe2json as s2j  # noqa: E402

MODS = os.path.join(ROOT, 'data', 'modules')
REGIONS = {
    # id: (title, town, days from the Hollow, terrain, tier (foe strength), map x, y, recommended levels)
    'cross': ('Tallow Cross', 'Tallow Cross', 3, 'rail line', 0, 620, 300, '2-5'),
    'mall': ('The Drowned Mall', 'Rivermouth', 3, 'lake shore', 1, 340, 470, '3-5'),
    'orchard': ('The Bone Orchard', 'Greenhollow', 4, 'deep woods', 2, 90, 145, '4-6'),
    'psalm': ('The Iron Psalm', 'Signal Hill', 4, 'hill country', 3, 720, 95, '5-7'),
    'salt': ('The Salt Kings', 'the White Pan', 6, 'salt flats', 4, 800, 440, '6-8'),
    'north': ('Northlight', 'Cold Reach', 7, 'snowfields', 5, 430, 45, '7-10'),
    'seams': ('The Seams', 'Hinge', 6, 'hill country', 5, 860, 340, '8-12'),
    'gvault': ('The Green Vault', 'the Green Vault', 3, 'deep woods', 1, 175, 250, '3-7'),
    'harrow': ('Limewash Gate', 'Limewash Gate', 4, 'hill country', 2, 640, 170, '4-8'),
}


def load(path):
    with open(path, encoding='utf-8') as h:
        return json.load(h)


def dump(obj, path):
    with open(path, 'w', encoding='utf-8') as h:
        json.dump(obj, h, indent=1, ensure_ascii=False)


def convert_units(src, mid, title, units):
    scenes = {}
    for u in units:
        p = os.path.join(src, u + '.md')
        if not os.path.exists(p):
            continue
        mod, added = s2j.convert(p, mid, title)
        clash = set(scenes) & set(mod['Scenes'])
        if clash:
            print('  WARNING %s: scene ids already used: %s' % (u, sorted(clash)[:5]))
        scenes.update(mod['Scenes'])
        print('  %s: %d scenes, new foes %s' % (u, len(mod['Scenes']), added))
    return scenes


def first_quest(scenes, sid):
    s = scenes.get(sid)
    if not s:
        return None
    for c in s['Choices']:
        for d in (c.get('Do') or {}, (c.get('Check') or {}).get('PassDo') or {}):
            for q, st in (d.get('quest') or {}).items():
                if st == 'open':
                    return q
    return None


def wire_region(mid, scenes):
    title, town, days, terrain, tier, x, y, lv = REGIONS[mid]
    hub = '%s-hub' % mid
    missing = set()
    for sid, s in scenes.items():
        for c in s['Choices']:
            tg = [c.get('Goto')] + ([c['Check']['Pass'], c['Check']['Fail']] if c.get('Check') else []) + \
                 ([c['Fight'].get(k) for k in ('Win', 'Lose', 'Flee')] if c.get('Fight') else []) + ([c['Puzzle']['Then']] if c.get('Puzzle') else [])
            for t in tg:
                if t and ':' not in t and t != 'road' and t not in scenes:
                    missing.add(t)
    for t in sorted(missing):
        # a link to something no writer delivered: a short bridge scene back to the hub, so play never breaks
        scenes[t] = {'Text': ['That trail goes cold for now. Maybe another day.'], 'Choices': [{'Text': 'Back to %s.' % town, 'Goto': hub}]}
        print('  bridged missing scene %s' % t)
    for bs in [k for k in scenes if k == hub or 'board' in k or k.startswith(hub)]:
        for c in scenes.get(bs, {}).get('Choices', []):
            q = first_quest(scenes, c.get('Goto', ''))
            if q:
                c.setdefault('If', {})['noquest'] = q
    if hub in scenes:
        scenes[hub]['Choices'].append({'Text': 'Head home to Cinder Hollow.  (%d days)' % days, 'Travel': {'To': 'hollow:square', 'Days': days, 'Terrain': terrain}})
    return scenes


def targets(c):
    """(holder dict, key) pairs for every place a choice can lead."""
    out = []
    if c.get('Goto'):
        out.append((c, 'Goto'))
    if c.get('Check'):
        out += [(c['Check'], 'Pass'), (c['Check'], 'Fail')]
    if c.get('Fight'):
        out += [(c['Fight'], k) for k in ('Win', 'Lose', 'Flee') if c['Fight'].get(k)]
    if c.get('Puzzle'):
        out.append((c['Puzzle'], 'Then'))
    if c.get('Travel'):
        out.append((c['Travel'], 'To'))
    return out


def splice(scenes, from_ids, old, new):
    """Re-point links old -> new inside the given scenes (a new chapter slots in). Idempotent."""
    n = 0
    for sid in from_ids:
        for c in scenes.get(sid, {}).get('Choices', []):
            for h, k in targets(c):
                if h[k] == old:
                    h[k] = new
                    n += 1
    return n


def chapter(src, unit, mid, title, start, from_ids_fn, old):
    p = os.path.join(src, unit + '.md')
    path = os.path.join(MODS, mid + '.json')
    if not os.path.exists(p) or not os.path.exists(path):
        return
    m = load(path)
    ch, _ = s2j.convert(p, mid, title)
    m['Scenes'].update(ch['Scenes'])
    if start in m['Scenes']:
        n = splice(m['Scenes'], from_ids_fn(m['Scenes']), old, start)
        print('%s: %d scenes spliced into %s (%d links)' % (unit, len(ch['Scenes']), mid, n))
    dump(m, path)


def no_dead_ends(mod_id, scenes, home):
    """A scene whose replies are all gated gets one ungated way on."""
    n = 0
    for sid, sc in scenes.items():
        if sc['Choices'] and all(c.get('If') for c in sc['Choices']):
            sc['Choices'].append({'Text': 'Move on.', 'Goto': home})
            n += 1
    return n


def role_gate_fallback(scenes):
    """If every reply in a scene needs a particular role or origin, anyone else gets a harder general way through."""
    n = 0
    for sid, sc in scenes.items():
        ch = sc['Choices']
        if not ch or not all(c.get('If') and set(c['If']) <= {'role', 'origin'} for c in ch):
            continue
        first = ch[0]
        dest = first.get('Goto') or (first.get('Check') or {}).get('Pass') or (first.get('Fight') or {}).get('Win')
        if not dest:
            continue
        ch.append({'Text': 'Find another way, the hard way.', 'Check': {'Skill': 'Survival', 'Dc': 14, 'Pass': dest, 'Fail': dest, 'What': 'find another way', 'FailDo': {'hp': -3}}})
        n += 1
    return n


ADV_TITLES = {'buried-train': 'The Buried Train. Scavengers who go into the old wreck do not come back',
              'six-crates': 'Six Identical Crates. Escort a tinker and her prototype through a market farce',
              'cold-station': 'The Cold Station Job. A quick, bloodless job in the snowfields, or so they say',
              'lantern-sweets': 'Lantern-Night Sweets. Something is wrong at the old candy works before the festival',
              'the-ledge': 'The Ledge. A cart has gone over the edge, and its cargo is worse than its crew',
              'gatekeeper': 'The Gatekeeper. A polite professional means to keep you out until sundown',
              'voices-static': 'Voices in the Static. A voice only you can hear gives you small, strange orders',
              'stone-hound': 'The Stone Hound. Everyone wants a little stone dog, and one of them is very old',
              'war-hall': 'The War Hall. The dead machines of the last war are waking',
              'dust-murders': 'The Dust-Storm Murders. Bodies, suspects and an election in the Green Vault',
              'mad-weather': 'The Mad Weather-Mind. Hail of frogs, green lightning and a bunker in the woods',
              'dark-room': 'The Dark Room. A panicked voice from a speaker leads to a dead farming town',
              'staged-siege': 'The Staged Siege. Masked raiders, hostages, and a show put on for the crowd',
              'escaped-pack': 'The Escaped Pack. Something bred in an old lab is hunting in Tallow Cross'}


def main(src):
    print('foes registered up front: %d' % s2j.preregister(src))
    core = load(os.path.join(ROOT, 'data', 'core.json'))
    hollow = load(os.path.join(MODS, 'hollow.json'))
    mp = load(os.path.join(ROOT, 'data', 'map.json'))
    roads = {'Text': ['At the Hollow\'s gate, a painted board shows the roads beyond, with notes in a dozen hands: who went, who came back.'],
             'Choices': []}
    for mid, (title, town, days, terrain, tier, x, y, lv) in REGIONS.items():
        print(mid)
        scenes = convert_units(src, mid, title, ['%s-%s' % (mid, k) for k in 'abcdefghij'] + ['%s-ev2' % mid])
        extra = sorted([k for k in scenes if k.endswith('-start') and k.startswith('%s-q' % mid) and int(k.split('-q')[1].split('-')[0]) >= 7],
                       key=lambda k: int(k.split('-q')[1].split('-')[0]))
        if extra and '%s-hub' % mid in scenes:
            board = {'Text': ['More people in %s have troubles than the ones everyone talks about. Ask around, and you hear them.' % town], 'Choices': []}
            for k in extra:
                first = (scenes[k]['Text'] or [''])[0]
                teaser = first.split('. ')[0][:110].rstrip('.') + '.'
                board['Choices'].append({'Text': teaser, 'Goto': k})
            board['Choices'].append({'Text': 'Enough for now.', 'Goto': '%s-hub' % mid})
            scenes['%s-board' % mid] = board
            scenes['%s-hub' % mid]['Choices'].insert(0, {'Text': 'Ask around for anyone else who needs help (%d more troubles).' % len(extra), 'Goto': '%s-board' % mid})
        if not scenes:
            continue
        if '%s-mid-start' % mid in scenes:
            n = splice(scenes, [k for k in scenes if k.startswith('%s-main-' % mid)], '%s-act3-start' % mid, '%s-mid-start' % mid)
            print('  middle chapter spliced (%d links)' % n)
        if '%s-hub' % mid in scenes and os.path.exists(os.path.join(src, 'ruins-a.md')):
            scenes['%s-hub' % mid]['Choices'].insert(1, {'Text': 'Go scavenging in the ruins around %s (a day out).' % town, 'Random': {'Module': 'ruins', 'Prefix': 'ruin-'}})
            if mid in ('cross', 'mall', 'psalm', 'seams', 'harrow'):
                scenes['%s-hub' % mid]['Choices'].insert(2, {'Text': 'Visit the relic trader (Old World devices, no questions answered).', 'Shop': 'relics'})
        if '%s-hub' % mid in scenes and any(k.startswith('%s-ev-' % mid) and k != '%s-ev-start' % mid for k in scenes):
            scenes['%s-hub' % mid]['Choices'].insert(1, {'Text': 'Wander %s for a day and see what happens (one day passes).' % town,
                                                         'Random': {'Module': mid, 'Prefix': '%s-ev-' % mid, 'Skip': ['%s-ev-start' % mid]}})
        if '%s-deep-start' % mid in scenes and '%s-hub' % mid in scenes:
            scenes['%s-hub' % mid]['Choices'].insert(1, {'Text': 'Ask about the Deep Place everyone warns you away from (a long, dangerous delve).', 'Goto': '%s-deep-start' % mid})
        hubid = '%s-hub' % mid
        if '%s-main-start' % mid in scenes and hubid in scenes and not any(c.get('Goto') == '%s-main-start' % mid for c in scenes[hubid]['Choices']):
            scenes[hubid]['Choices'].insert(1, {'Text': 'Take up the trouble at the heart of %s (the main story here).' % town, 'Goto': '%s-main-start' % mid})
            print('  main story linked from the hub')
        scenes = wire_region(mid, scenes)
        arrive = '%s-arrive' % mid if '%s-arrive' % mid in scenes else '%s-hub' % mid
        # the big finishes pay out in Old World devices too
        for sc in scenes.values():
            for c in sc['Choices']:
                for d in (c.get('Do'), (c.get('Check') or {}).get('PassDo'), (c.get('Fight') or {}).get('WinDo')):
                    q = (d or {}).get('quest') or {}
                    if q.get('%s-deep' % mid) == 'done' or q.get('%s-main' % mid) == 'done':
                        d['artifact'] = 2 if q.get('%s-deep' % mid) == 'done' else 1
        no_dead_ends(mid, scenes, '%s-hub' % mid)
        dump({'Id': mid, 'Title': title, 'Town': town, 'Tier': tier, 'Terrain': terrain, 'Levels': lv, 'Scenes': scenes}, os.path.join(MODS, mid + '.json'))
        roads['Choices'].append({'Text': 'Travel to %s (%s). Recommended levels %s.  (%d days)' % (town, title, lv, days), 'If': {'noflag': 'seen:%s:%s' % (mid, arrive)},
                                 'Travel': {'To': '%s:%s' % (mid, arrive), 'Days': days, 'Terrain': terrain}})
        roads['Choices'].append({'Text': 'Travel back to %s (%s).  (%d days)' % (town, title, days), 'If': {'flag': 'seen:%s:%s' % (mid, arrive)},
                                 'Travel': {'To': '%s:%s-hub' % (mid, mid), 'Days': days, 'Terrain': terrain}})
        mp['Places'] = [p for p in mp['Places'] if p['Id'] != mid]
        mp['Places'].append({'Id': mid, 'Name': town, 'X': x, 'Y': y, 'Seen': 'ember:crossroads' if mid == 'cross' else '%s:%s' % (mid, arrive),
                             'Rumor': 'seen:hollow:roads', 'Town': True})
        mp['Roads'] = [r for r in mp['Roads'] if mid not in r] + [['hollow' if mid != 'cross' else 'rail', mid]]
        print('  -> %d scenes' % len(scenes))
    roads['Choices'].append({'Text': 'Not today. Back to the square.', 'Goto': 'square'})
    roads['Moment'] = 'seen-roads'
    hollow['Scenes']['roads'] = roads
    sq = hollow['Scenes']['square']['Choices']
    if not any(c.get('Goto') == 'roads' for c in sq):
        sq.insert(3, {'Text': 'Go to the gate and look at the roads beyond (the wider world).', 'Goto': 'roads'})
    # living world: daily life
    p = os.path.join(src, 'hollow-ev.md')
    if os.path.exists(p):
        life, _ = s2j.convert(p, 'life', 'A day in the Hollow')
        for extra in ('life2.md', 'life3.md'):
            p2 = os.path.join(src, extra)
            if os.path.exists(p2):
                l2, _ = s2j.convert(p2, 'life', 'A day in the Hollow')
                life['Scenes'].update(l2['Scenes'])
        dump(life, os.path.join(MODS, 'life.json'))
        if not any(c.get('Random') for c in sq):
            sq.insert(4, {'Text': 'Spend a day around the Hollow and see what happens (one day passes).', 'Random': {'Module': 'life', 'Prefix': 'life-', 'Skip': ['life-start']}})
        print('life: %d scenes' % len(life['Scenes']))
    # more Hollow side quests, on the job board
    p = os.path.join(src, 'hollow-q.md')
    if os.path.exists(p):
        hq, _ = s2j.convert(p, 'hollow', 'Cinder Hollow')
        hollow['Scenes'].update(hq['Scenes'])
        board = hollow['Scenes']['board']['Choices']
        for k in ('hq7-start', 'hq8-start', 'hq9-start'):
            if k in hq['Scenes'] and not any(c.get('Goto') == k for c in board):
                teaser = (hq['Scenes'][k]['Text'] or [''])[0].split('. ')[0][:110].rstrip('.') + '. (side quest)'
                c = {'Text': teaser, 'Goto': k}
                q = first_quest(hq['Scenes'], k)
                if q:
                    c['If'] = {'noquest': q}
                board.insert(len(board) - 1, c)
        print('hollow quests: %d scenes' % len(hq['Scenes']))
    # repeatable bounties on the Hollow job board
    board = hollow['Scenes']['board']['Choices']
    if not any(c.get('Bounty') for c in board):
        board.insert(0, {'Text': 'Take a bounty from the WANTED notices (repeatable: a hunt a few days out, paid in scrap).', 'Bounty': True})
    # scavenging the ruins
    ruins = {'Id': 'ruins', 'Title': 'The ruins', 'Scenes': {}}
    for unit in ('ruins-a', 'ruins-b', 'ruins-c'):
        p = os.path.join(src, unit + '.md')
        if os.path.exists(p):
            r, _ = s2j.convert(p, 'ruins', 'The ruins')
            ruins['Scenes'].update(r['Scenes'])
    if ruins['Scenes']:
        dump(ruins, os.path.join(MODS, 'ruins.json'))
        if not any(c.get('Random', {}).get('Module') == 'ruins' for c in sq):
            sq.insert(5, {'Text': 'Go scavenging in the ruins (a day out; Old World devices, danger, the Glow).', 'Random': {'Module': 'ruins', 'Prefix': 'ruin-'}})
        print('ruins: %d scenes, %d sites' % (len(ruins['Scenes']), sum(1 for k in ruins['Scenes'] if k.startswith('ruin-'))))
    # more road encounters
    road = load(os.path.join(MODS, 'road.json'))
    for extra in ('road2.md', 'road3.md', 'road4a.md', 'road4b.md'):
        p = os.path.join(src, extra)
        if os.path.exists(p):
            r2, _ = s2j.convert(p, 'road', 'On the road')
            road['Scenes'].update(r2['Scenes'])
            print('%s: %d encounters' % (extra, len(r2['Scenes'])))
    import zlib
    for k, sc in road['Scenes'].items():
        if zlib.crc32(k.encode()) % 5 == 0:
            for c in sc['Choices']:
                for d in (c.get('Do'), (c.get('Check') or {}).get('PassDo')):
                    if d and d.get('give'):
                        d['artifact'] = 1
                        break
    dump(road, os.path.join(MODS, 'road.json'))
    # season happenings: any town, by season (the day's talk draws on them)
    p = os.path.join(src, 'seasons.md')
    if os.path.exists(p):
        sm, _ = s2j.convert(p, 'season', 'The season')
        dump({'Id': 'season', 'Title': 'The season', 'Scenes': sm['Scenes']}, os.path.join(MODS, 'season.json'))
        print('seasons: %d happenings' % len(sm['Scenes']))
    # companion quests (in the Hollow; offered at the Last Lamp once that companion travels with you)
    for unit, start, q, flag, who in (('comp-tamsin', 'tam-start', 'tamsins-pack', 'tamsin-joined', 'Tamsin'), ('comp-cog', 'cog-start', 'cogs-memory', 'cog-joined', 'Cog')):
        p = os.path.join(src, unit + '.md')
        if os.path.exists(p):
            cq, _ = s2j.convert(p, 'hollow', 'Cinder Hollow')
            hollow['Scenes'].update(cq['Scenes'])
            tv = hollow['Scenes']['tavern']['Choices']
            if start in cq['Scenes'] and not any(c.get('Goto') == start for c in tv):
                tv.insert(0, {'Text': '%s has been quiet all evening. Ask what is wrong (%s\'s story).' % (who, who), 'If': {'flag': flag, 'noquest': q}, 'Goto': start})
            print('%s: %d scenes' % (unit, len(cq['Scenes'])))
    # second-tier faction errands: offered by the messengers once a faction honors you
    p = os.path.join(src, 'faction2.md')
    if os.path.exists(p):
        f2, _ = s2j.convert(p, 'faction', 'Faction errands')
        fm = load(os.path.join(MODS, 'faction.json'))
        fm['Scenes'].update(f2['Scenes'])
        dump(fm, os.path.join(MODS, 'faction.json'))
        msg = hollow['Scenes']['messengers']['Choices']
        for pre, fac, who in (('seed2', 'seed-keepers', 'The Seed-Keepers'), ('church2', 'machine-cult', 'The Church of the Last Signal'),
                              ('clan2', 'raider-clans', 'The Ember Clans'), ('clean2', 'pure-human-enclave', 'The Clean Line'), ('hand2', 'free-traders-league', 'The Open Hand League')):
            k = pre + '-start'
            if k in f2['Scenes'] and not any(c.get('Goto') == 'faction:' + k for c in msg):
                q = first_quest(f2['Scenes'], k)
                c = {'Text': '%s honor you, and they have a bigger task (faction errand, second tier).' % who, 'If': {'rep': fac, 'min': 6}, 'Goto': 'faction:' + k}
                if q:
                    c['If']['noquest'] = q
                msg.insert(len(msg) - 1, c)
        print('faction2: %d scenes' % len(f2['Scenes']))
    # campaign interludes
    for unit, mid, title, before, after in (('camp-12', 'inter1', 'Gathering Strength', 'ember', 'spire'), ('camp-23', 'inter2', 'Clouds in the East', 'spire', 'rain')):
        p = os.path.join(src, unit + '.md')
        if os.path.exists(p):
            m, _ = s2j.convert(p, mid, title)
            dump(m, os.path.join(MODS, mid + '.json'))
            print('%s: %d scenes' % (mid, len(m['Scenes'])))
    # wave 4: campaign chapters spliced into the acts
    chapter(src, 'camp-a', 'ember', 'The Ember Road', 'emb2-start', lambda sc: ['crossroads-inn'], 'act1-end')
    chapter(src, 'camp-b', 'spire', 'The Spire', 'spr2-start', lambda sc: ['spire-start'], 'plain-1')
    chapter(src, 'camp-c', 'spire', 'The Spire', 'spr3-start', lambda sc: ['end-seeds', 'end-woken', 'end-deal'], 'act2-end')
    chapter(src, 'camp-d', 'rain', 'The Long Rain', 'rain2-start', lambda sc: [k for k in sc if k.split('-')[0] in ('seeds', 'woken', 'vane')], 'hollow-siege')
    # wave 5
    chapter(src, 'c5-emb3', 'ember', 'The Ember Road', 'emb3-start', lambda sc: [k for k in sc if k.startswith('emb2-')], 'act1-end')
    chapter(src, 'c5-spr0', 'spire', 'The Spire', 'spr0-start', lambda sc: [], 'none')
    chapter(src, 'c5-spr4', 'spire', 'The Spire', 'spr4-start', lambda sc: [k for k in sc if k.startswith('plain-')], 'spire-base')
    chapter(src, 'c5-rain0', 'rain', 'The Long Rain', 'rain0-start', lambda sc: [], 'none')
    chapter(src, 'c5-rain3', 'rain', 'The Long Rain', 'rain3-start', lambda sc: [k for k in sc if k.startswith('rain2-')], 'hollow-siege')
    chapter(src, 'c5-rain4', 'rain', 'The Long Rain', 'rain4-start', lambda sc: ['gate-fight'], 'storm-eye')
    # chapters entered from another module: the interludes now lead into them
    for mod_id, scene_ids, old, new, need in (('inter1', ['inter1-end'], 'spire:spire-start', 'spire:spr0-start', ('spire', 'spr0-start')),
                                              ('inter2', ['inter2-end'], 'rain:rain-start', 'rain:rain0-start', ('rain', 'rain0-start'))):
        path = os.path.join(MODS, mod_id + '.json')
        if os.path.exists(path) and need[1] in load(os.path.join(MODS, need[0] + '.json'))['Scenes']:
            m = load(path)
            print('%s -> %s: %d links' % (mod_id, new, splice(m['Scenes'], scene_ids, old, new)))
            dump(m, path)
            if mod_id == 'inter1':
                splice(hollow['Scenes'], ['square'], old, new)
    p = os.path.join(src, 'camp-e.md')
    if os.path.exists(p):
        pm, _ = s2j.convert(p, 'post', 'The Next Season')
        dump(pm, os.path.join(MODS, 'post.json'))
        if not any(c.get('Goto') == 'post:post-start' for c in sq):
            sq.insert(1, {'Text': 'A new season in the Hollow, and new trouble (the story after the story).', 'If': {'flag': 'campaign-complete', 'noquest': 'the-next-season'}, 'Goto': 'post:post-start'})
        print('post: %d scenes' % len(pm['Scenes']))
    # three more factions (their own errands at the gate)
    p = os.path.join(src, 'factions3.md')
    if os.path.exists(p):
        import re as _re
        txt = open(p, encoding='utf-8').read()
        head, _, body = txt.partition('# SCENES')
        facs = load(os.path.join(ROOT, 'data', 'factions.json'))
        for block in head.split('\n## ')[1:]:
            ls = block.strip().splitlines()
            fid = ls[0].strip()
            d = {'Id': fid}
            for l in ls[1:]:
                mm = _re.match(r'^(\w+):\s*(.+)$', l.strip())
                if mm:
                    d[mm.group(1)] = mm.group(2).strip().strip('"')
            if d.get('Name'):
                facs[fid] = d
        dump(facs, os.path.join(ROOT, 'data', 'factions.json'))
        tmp = os.path.join(MODS, '_f3.md')
        with open(tmp, 'w', encoding='utf-8') as h:
            h.write(body)
        f3, _ = s2j.convert(tmp, 'faction', 'Faction errands')
        os.remove(tmp)
        fm = load(os.path.join(MODS, 'faction.json'))
        fm['Scenes'].update(f3['Scenes'])
        dump(fm, os.path.join(MODS, 'faction.json'))
        msg = hollow['Scenes']['messengers']['Choices']
        for pre, fac in (('unw', 'unwound'), ('cnt', 'long-count'), ('grn', 'greenblood')):
            name = facs.get(fac, {}).get('Name', fac)
            for tier in (1, 2):
                k = '%s%d-start' % (pre, tier)
                if k in f3['Scenes'] and not any(c.get('Goto') == 'faction:' + k for c in msg):
                    q = first_quest(f3['Scenes'], k)
                    cond = {'flag': 'ember-act1-done'} if tier == 1 else {'rep': fac, 'min': 3}
                    if q:
                        cond['noquest'] = q
                    msg.insert(len(msg) - 1, {'Text': ('Someone from %s wants a word.' if tier == 1 else '%s trust you now, and have a bigger task.') % name,
                                              'If': cond, 'Goto': 'faction:' + k})
        print('factions3: %d scenes, factions now %d' % (len(f3['Scenes']), len(facs)))
    # route the campaign through the interludes once they exist (the old direct routes stay for saves past them)
    for c in list(sq):
        if c.get('Travel', {}).get('To') == 'spire:spire-start' and os.path.exists(os.path.join(MODS, 'inter1.json')):
            c['If'] = {'flag': 'ember-act1-done', 'noquest': 'the-spire', 'flag2': 'inter1-done'}
            if not any(x.get('Goto') == 'inter1:inter1-start' for x in sq):
                sq.insert(sq.index(c), {'Text': 'Mayor Brannoch wants to see you: the Hollow must get ready before anyone goes east again (the main story).',
                                        'If': {'flag': 'ember-act1-done', 'noflag': 'inter1-done', 'noquest': 'the-spire'}, 'Goto': 'inter1:inter1-start'})
        if c.get('Goto') == 'rain:rain-start' and os.path.exists(os.path.join(MODS, 'inter2.json')):
            c['If'] = {'flag': 'ember-act2-done', 'noquest': 'the-long-rain', 'flag2': 'inter2-done'}
            if not any(x.get('Goto') == 'inter2:inter2-start' for x in sq):
                sq.insert(sq.index(c), {'Text': 'Green clouds in the east, and strangers at the gate. Something is coming (the main story).',
                                        'If': {'flag': 'ember-act2-done', 'noflag': 'inter2-done'}, 'Goto': 'inter2:inter2-start'})
    total = 0
    for name in sorted(os.listdir(MODS)):
        if name.endswith('.json'):
            path = os.path.join(MODS, name)
            m = hollow if name == 'hollow.json' else load(path)
            k = role_gate_fallback(m['Scenes'])
            if k and name != 'hollow.json':
                dump(m, path)
            total += k
    print('role-gated scenes given a general way through: %d' % total)
    # creatures that glow bite with the Glow
    import re as _re
    corep = os.path.join(ROOT, 'data', 'core.json')
    core2 = load(corep)
    hot = 0
    for c in core2['Creatures']:
        if 'Rads' not in c and _re.search(r'\b(glow\w*|radian\w*|irradiat\w*|green fire|hums? with heat|ticks like a counter)', c.get('Text', ''), _re.I):
            c['Rads'] = 2 if c.get('Xp', 0) >= 250 else 1
            hot += 1
    dump(core2, corep)
    print('glowing creatures given a radiation bite: %d' % hot)
    for w in sorted(set(s2j.WARN)):
        print('  warn:', w)
    # adventures modelled on classic d20 adventure structures, each living in one town
    advp = os.path.join(src, '..', 'ADVENTURES.json')
    if os.path.exists(advp):
        for slug, mid, town, terr, lv, _pat, _src, premise in load(advp):
            p = os.path.join(src, 'adv-%s.md' % slug)
            if not os.path.exists(p):
                continue
            m = hollow if mid == 'hollow' else load(os.path.join(MODS, mid + '.json'))
            am, _ = s2j.convert(p, mid, m.get('Title', town))
            hub = 'square' if mid == 'hollow' else '%s-hub' % mid
            sc = am['Scenes']
            for sid, x in sc.items():
                for c in x['Choices']:
                    for key in ('Goto',):
                        if c.get(key) in ('hollow-hub', '%s:%s' % (mid, hub)):
                            c[key] = hub
            missing = set()
            for x in sc.values():
                for c in x['Choices']:
                    tg = [c.get('Goto')] + ([c['Check']['Pass'], c['Check']['Fail']] if c.get('Check') else []) + \
                         ([c['Fight'].get(k) for k in ('Win', 'Lose', 'Flee')] if c.get('Fight') else [])
                    for t in tg:
                        if t and ':' not in t and t not in ('road', 'back') and t not in sc and t not in m['Scenes']:
                            missing.add(t)
            for t in missing:
                sc[t] = {'Text': ['That way is closed for now.'], 'Choices': [{'Text': 'Back to %s.' % town, 'Goto': hub}]}
            m['Scenes'].update(sc)
            start = 'adv-%s-start' % slug
            if start in sc:
                hook = ADV_TITLES.get(slug, slug.replace('-', ' ').title())
                m['Scenes'][hub]['Choices'].insert(1, {'Text': 'ADVENTURE: %s (levels %s)' % (hook, lv), 'If': {'noquest': 'adv-%s' % slug}, 'Goto': start})
            role_gate_fallback(m['Scenes'])
            if mid != 'hollow':
                dump(m, os.path.join(MODS, mid + '.json'))
            print('adventure %s -> %s: %d scenes%s' % (slug, mid, len(sc), (', bridged %d' % len(missing)) if missing else ''))
    dump(hollow, os.path.join(MODS, 'hollow.json'))
    dump(mp, os.path.join(ROOT, 'data', 'map.json'))
    # encounter tables for the Game Master in the box: who the writers put in each region, and on each kind of road
    enc = {'region': {}, 'terrain': {}}
    known = {c['Id'] for c in core2['Creatures']}
    for name in sorted(os.listdir(MODS)):
        if not name.endswith('.json'):
            continue
        m = hollow if name == 'hollow.json' else load(os.path.join(MODS, name))
        for sid, sc in m['Scenes'].items():
            for c in sc.get('Choices', []):
                for cid, n in (c.get('Fight') or {}).get('Foes', []):
                    if cid not in known or cid in ('vaultwarden', 'stormcrawler'):
                        continue
                    if m['Id'] in REGIONS:
                        enc['region'].setdefault(m['Id'], [])
                        if cid not in enc['region'][m['Id']]:
                            enc['region'][m['Id']].append(cid)
                    if m['Id'] == 'road' and sc.get('Terrain'):
                        enc['terrain'].setdefault(sc['Terrain'], [])
                        if cid not in enc['terrain'][sc['Terrain']]:
                            enc['terrain'][sc['Terrain']].append(cid)
    dump(enc, os.path.join(ROOT, 'data', 'encounters.json'))
    print('encounter tables: %d regions, %d terrains' % (len(enc['region']), len(enc['terrain'])))


if __name__ == '__main__':
    main(sys.argv[1])
