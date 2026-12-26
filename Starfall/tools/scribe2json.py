"""Turn Scribe's scene markdown into a module JSON (and new foes into data/core.json).

usage: python -m tools.scribe2json <in.md> <module-id> "<title>" [--road]

Format (from Doc's brief to Scribe):
## scene-id
[GLOW 2]                      optional
Terrain: rail line            optional (road encounters)
Narration: text...            (or plain paragraphs)
- "Reply." -> scene-id {give Water 3} {xp 50} {flag x} {quest q open} {rep faction 1}
- "Reply." [Athletics DC 13] pass -> a {xp 25} / fail -> b {take Water 1}
- "Fight!" [FIGHT: 2 rust-hound] win -> a / lose -> hollow:clinic
- (Tinker only) "Reply." -> x       role / origin gates
## new-foes
- id: look. threat (weak, even or tough).
"""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CORE = os.path.join(ROOT, 'data', 'core.json')
ROLES = {'tinker', 'psion', 'warden', 'speaker', 'rover'}
ORIGINS = {'machine': 'machine', 'beast-kin': 'beast', 'beastkin': 'beast', 'beast': 'beast', 'pure': 'pure', 'pure-strain': 'pure',
           'changed': 'changed', 'root': 'root', 'rootfolk': 'root', 'root-folk': 'root'}
SKILLS = ['Athletics', 'Stealth', 'Driving', 'Survival', 'Perception', 'Beastcraft', 'Medicine', 'Scavenge', 'Tech', 'Lore',
          'Persuade', 'Intimidate', 'STR', 'DEX', 'CON', 'INT', 'WIS', 'CHA']
THREAT = {'weak': dict(Hp=9, Ac=11, Atk=3, Dmg='1d6', Dex=1, Xp=50),
          'even': dict(Hp=18, Ac=13, Atk=4, Dmg='1d8+2', Dex=1, Xp=100),
          'tough': dict(Hp=32, Ac=14, Atk=5, Dmg='2d6+2', Dex=0, Xp=250),
          'deadly': dict(Hp=48, Ac=15, Atk=6, Dmg='2d8+3', Dex=1, Xp=500),
          'boss': dict(Hp=80, Ac=16, Atk=7, Dmg='2d10+4', Dex=0, Xp=1200)}


def slug(s):
    return re.sub(r'[^a-z0-9]+', '', s.lower())


def foe_id(name, creatures):
    k = slug(name)
    k2 = k[:-1] if k.endswith('s') else k
    for c in creatures:
        for cand in (slug(c['Id']), slug(c['Name'])):
            if cand in (k, k2) or cand.startswith(k2) or k2.startswith(cand):
                return c['Id']
    WARN.append('unknown foe %r -> ashwolf' % name)
    return 'ashwolf'


ALIAS = {'rad-away': 'Purge tab', 'radaway': 'Purge tab', 'rad-purge tab': 'Purge tab'}


WARN = []


def item_name(name, items):
    name = ALIAS.get(name.lower().strip(), name)
    if not any(it['Id'].lower() in (name.lower(), name.lower().rstrip('s')) for it in items):
        WARN.append('unknown item %r -> Scrap' % name)
        return 'Scrap'
    for it in items:
        if it['Id'].lower() == name.lower() or it['Id'].lower() == name.lower().rstrip('s'):
            return it['Id']
    raise ValueError('unknown item: %s' % name)


def parse_effects(text, items):
    do = {}
    for e in re.findall(r'\{([^}]*)\}', text):
        w = e.split()
        if not w:
            continue
        k = w[0].lower()
        if k in ('give', 'take'):
            n = int(w[-1]) if re.match(r'^-?\d+$', w[-1]) else 1
            nm = item_name(' '.join(w[1:-1] if re.match(r'^-?\d+$', w[-1]) else w[1:]), items)
            if k == 'give' and n < 0:
                k, n = 'take', -n
            do.setdefault(k, {})[nm] = do.get(k, {}).get(nm, 0) + n
        elif k == 'xp':
            do['xp'] = do.get('xp', 0) + int(w[1])
        elif k in ('flag', 'unflag'):
            do.setdefault(k, []).append(w[1])
        elif k == 'quest':
            do.setdefault('quest', {})[w[1]] = w[2] if len(w) > 2 else 'open'
        elif k == 'rep':
            do.setdefault('rep', {})[w[1]] = int(w[2]) if len(w) > 2 else 1
        elif k == 'heal':
            do['heal'] = True
        elif k in ('artifact', 'artifacts'):
            do['artifact'] = do.get('artifact', 0) + (int(w[1]) if len(w) > 1 and w[1].isdigit() else 1)
        elif k == 'rads':
            do['rads'] = int(w[1])
        elif k in ('hp', 'damage', 'dmg', 'hurt'):
            n = int(w[1]) if len(w) > 1 and re.match(r'^-?\d+$', w[1]) else -2
            do['hp'] = do.get('hp', 0) + (-abs(n) if k != 'hp' else n)
        else:
            WARN.append('skipped effect {%s}' % e)
    return do


def target(t):
    t = t.strip().rstrip('.').strip()
    return t


def what(text):
    t = re.sub(r"^(I|I'll|We)\s+", '', text.strip().rstrip('.!?'))
    t = re.sub(r'\b(my|me)\b', lambda m: {'my': 'your', 'me': 'you'}[m.group(1)], t)
    if len(t) > 38:
        t = t[:38].rsplit(' ', 1)[0]
    for _ in range(3):
        t = re.sub(r'[,;:]?\s+(and|or|the|to|a|an|of|with|at|in|on|for|then)$', '', t).rstrip(',;: ')
    return t[0].lower() + t[1:] if t else t


def parse_reply(line, creatures, items):
    line = line[1:].strip()
    cond = {}
    m = re.match(r'^\((.+?) only\)\s*', line, re.I)
    if m:
        who = m.group(1).strip().lower()
        if who.startswith('flag '):
            cond['flag'] = who.split()[1]
        elif who.startswith('liked by '):
            cond['rep'], cond['min'] = who.split()[2], 3
        elif who in ROLES:
            cond['role'] = who
        elif who in ORIGINS:
            cond['origin'] = ORIGINS[who]
        else:
            raise ValueError('unknown gate: %s' % who)
        line = line[m.end():]
    line = re.sub(r'^Reply( with a (check|fight))?:\s*', '', line, flags=re.I)
    m = re.match(r'^"(.+?)"\s*(.*)$', line) or re.match(r'^“(.+?)”\s*(.*)$', line)
    if m:
        text, rest = m.group(1), m.group(2)
    else:
        i = min([x for x in (line.find(' ['), line.find(' ->')) if x >= 0] or [len(line)])
        text, rest = line[:i], line[i:]
    ch = {'Text': text.strip()}
    if cond:
        ch['If'] = cond
    fm = re.match(r'^\[FIGHT:\s*(.+?)\]\s*(.*)$', rest.strip(), re.I)
    cm = re.match(r'^\[(\w+)\s+DC\s*(\d+)\]\s*(.*)$', rest.strip(), re.I)
    rs = re.match(r'^\[REST\]\s*->\s*([\w:-]+)(.*)$', rest.strip(), re.I)
    if rs:
        ch['Rest'] = 'long'
        ch['Goto'] = target(rs.group(1))
        do = parse_effects(rs.group(2), items)
        if do:
            ch['Do'] = do
        return ch
    pz = re.match(r'^\[PUZZLE:\s*(.+?)\]\s*(.*)$', rest.strip(), re.I)
    if pz:
        tm = re.search(r'->\s*([\w:-]+)', pz.group(2))
        ch['Puzzle'] = {'Item': item_name(pz.group(1).strip(), items), 'Then': target(tm.group(1))}
        do = parse_effects(pz.group(2), items)
        if do:
            ch['Do'] = do
    elif fm:
        foes = []
        for part in re.split(r',| and ', fm.group(1)):
            part = part.strip()
            if not part:
                continue
            mm = re.match(r'^(\d+)\s+(.+)$', part)
            n, nm = (int(mm.group(1)), mm.group(2)) if mm else (1, part)
            foes.append([foe_id(nm, creatures), n])
        outs = dict((k.lower(), v) for k, v in re.findall(r'(win|lose|flee)\s*->\s*([\w:-]+)', fm.group(2), re.I))
        ch['Fight'] = {'Foes': foes, 'Win': outs['win'], 'Lose': outs.get('lose', 'hollow:clinic')}
        if 'flee' in outs:
            ch['Fight']['Flee'] = outs['flee']
        wm = re.search(r'win\s*->\s*[\w:-]+(.*?)(?:/|$)', fm.group(2), re.I)
        do = parse_effects(wm.group(1) if wm else '', items)
        if do:
            ch['Fight']['WinDo'] = do
    elif cm:
        skill = next((s for s in SKILLS if s.lower() == cm.group(1).lower()), None)
        if not skill:
            raise ValueError('unknown skill %s' % cm.group(1))
        tail = cm.group(3)
        pm = re.search(r'pass\s*->\s*([\w:-]+)(.*?)(?:/\s*fail|$)', tail, re.I)
        fm2 = re.search(r'fail\s*->\s*([\w:-]+)(.*)$', tail, re.I)
        ck = {'Skill': skill, 'Dc': int(cm.group(2)), 'Pass': target(pm.group(1)), 'Fail': target(fm2.group(1)), 'What': what(text)}
        pd, fd = parse_effects(pm.group(2), items), parse_effects(fm2.group(2), items)
        if pd:
            ck['PassDo'] = pd
        if fd:
            ck['FailDo'] = fd
        ch['Check'] = ck
    else:
        gm = re.search(r'->\s*([\w:-]+)', rest)
        if not gm:
            raise ValueError('reply with no target: %s' % line)
        ch['Goto'] = target(gm.group(1))
        do = parse_effects(rest, items)
        if do:
            ch['Do'] = do
    return ch


def preregister(folder):
    """Register every new foe from every file first, so a writer can use a foe another writer invented."""
    import glob
    core = json.load(open(CORE, encoding='utf-8'))
    have = {c['Id'] for c in core['Creatures']}
    added = 0
    for path in sorted(glob.glob(os.path.join(folder, '*.md'))):
        in_foes = False
        for raw in open(path, encoding='utf-8').read().splitlines():
            line = raw.strip()
            if line.startswith('## '):
                in_foes = line[3:].strip().split()[0].lower() in ('new-foes', 'new-foes:') if line[3:].strip() else False
                continue
            if in_foes:
                m = re.match(r'^-\s*\**([\w -]+?)\**\s*:\s*(.+)$', line)
                if m and slug(m.group(1).strip()) not in have:
                    name, desc = m.group(1).strip(), m.group(2).strip()
                    threat = next((t for t in ('boss', 'deadly', 'tough', 'even', 'weak') if re.search(r'\b%s\b' % t, desc.lower())), 'even')
                    look = re.sub(r'\b(weak|even|tough|deadly|boss)\b\.?', '', desc, flags=re.I).strip().rstrip('.,;: -') + '.'
                    core['Creatures'].append(dict(Id=slug(name), Name=name.replace('-', ' ').strip().capitalize(), Text=look, **THREAT[threat]))
                    have.add(slug(name))
                    added += 1
    with open(CORE, 'w', encoding='utf-8') as h:
        json.dump(core, h, indent=1, ensure_ascii=False)
    return added


def convert(path, mod_id, title, road=False):
    core = json.load(open(CORE, encoding='utf-8'))
    with open(path, encoding='utf-8') as h:
        lines = h.read().splitlines()
    scenes, cur, sid, new_foes, in_foes = {}, None, None, [], False
    for raw in lines:
        line = raw.strip()
        if line.startswith('## '):
            sid = line[3:].strip().split()[0].lower()
            in_foes = sid in ('new-foes', 'new-foes:')
            if not in_foes:
                cur = scenes.setdefault(sid, {'Text': [], 'Choices': []})
            continue
        if in_foes:
            m = re.match(r'^-\s*\**([\w -]+?)\**\s*:\s*(.+)$', line)
            if m:
                new_foes.append((m.group(1).strip(), m.group(2).strip()))
            continue
        if cur is None or not line or line.startswith('#') or line == '---':
            continue
        gm = re.match(r'^\[GLOW\s*(\d)\]$', line, re.I)
        if gm:
            cur['Glow'] = int(gm.group(1))
            continue
        tm = re.match(r'^Terrain:\s*(.+)$', line, re.I)
        if tm:
            cur['Terrain'] = tm.group(1).strip().lower()
            continue
        wm = re.match(r'^Weather:\s*(.+)$', line, re.I)
        if wm:
            cur['Weather'] = wm.group(1).strip().lower().split()[0]
            continue
        if line.startswith('- '):
            cur['Choices'].append(line)
            continue
        if re.match(r'^Replies:?$', line, re.I):
            continue
        line = re.sub(r'^Narration:\s*', '', line, flags=re.I)
        if re.search(r'\{[a-z]+ [^}]*\}|\{xp \d+\}', line):
            # an effect written into the narration: it happens when you first arrive, and the braces leave the text
            cur.setdefault('OnRaw', []).append(line)
            line = re.sub(r'\s*\{[^}]*\}', '', line).strip()
        cur['Text'].append(line)
    # new foes first, so fights can name them
    added = []
    for name, desc in new_foes:
        fid = slug(name)
        if any(c['Id'] == fid for c in core['Creatures']):
            continue
        threat = next((t for t in ('boss', 'deadly', 'tough', 'even', 'weak') if re.search(r'\b%s\b' % t, desc.lower())), 'even')
        look = re.sub(r'\b(weak|even|tough|deadly|boss)\b\.?', '', desc, flags=re.I).strip().rstrip('.,;: -') + '.'
        c = dict(Id=fid, Name=name.replace('-', ' ').strip().capitalize(), Text=look, **THREAT[threat])
        core['Creatures'].append(c)
        added.append(fid)
    for s in scenes.values():
        s['Choices'] = [parse_reply(x, core['Creatures'], core['Items']) for x in s['Choices']]
        if s.get('OnRaw'):
            on = parse_effects(' '.join(s.pop('OnRaw')), core['Items'])
            if on:
                s['On'] = on
    if added:
        with open(CORE, 'w', encoding='utf-8') as h:
            json.dump(core, h, indent=1, ensure_ascii=False)
    for sc in scenes.values():
        sc['Text'] = [re.sub(r'\bwasteland(s?)\b', r'ashland\1', re.sub(r'Rad-?Away|RadAway|rad-purge tab', 'Purge tab', t, flags=re.I), flags=re.I) for t in sc['Text']]
        for c in sc['Choices']:
            c['Text'] = re.sub(r'\bwasteland(s?)\b', r'ashland\1', re.sub(r'Rad-?Away|RadAway', 'Purge tab', c['Text'], flags=re.I), flags=re.I)
    mod = {'Id': mod_id, 'Title': title, 'Scenes': scenes}
    return mod, added


if __name__ == '__main__':
    src, mid, title = sys.argv[1], sys.argv[2], sys.argv[3]
    out = os.path.join(ROOT, 'data', 'modules', mid + '.json')
    mod, added = convert(src, mid, title)
    if '--merge' in sys.argv and os.path.exists(out):
        old = json.load(open(out, encoding='utf-8'))
        old['Scenes'].update(mod['Scenes'])
        mod = old
    with open(out, 'w', encoding='utf-8') as h:
        json.dump(mod, h, indent=1, ensure_ascii=False)
    print('%s: %d scenes, new foes %s' % (out, len(mod['Scenes']), added))
