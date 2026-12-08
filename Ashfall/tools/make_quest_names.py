"""make_quest_names.py - data/quest_names.json: a readable name for every quest whose id is a number ("cross-quest-3").
The name is taken from the line that sends you to the quest (a job-board note, a person's plea), cut at its first stop.
Doc 1.9.6, after hand-play showed "QUEST NEW: Hollow Quest 8". Re-run after adding quests; edit the file by hand freely
(a name already in the file is kept)."""
import glob, json, os, re
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'data', 'quest_names.json')


def short(t):
    t = re.sub(r'\s*\((side quest|the main story)[^)]*\)', '', t).strip().strip('"').strip()
    t = re.split(r'(?<=[a-z0-9!?])[:.!?]\s', t + ' ')[0].strip().rstrip('.:!?')
    if len(t) > 34 and ', ' in t[12:]:
        t = t[:12] + t[12:].split(', ')[0]
    if len(t) > 48:
        t = t[:48].rsplit(' ', 1)[0] + '...'
    return t[:1].upper() + t[1:]


mods = {}
for p in glob.glob(os.path.join(ROOT, 'data', 'modules', '*.json')):
    m = json.load(open(p, encoding='utf-8'))
    mods[m['Id']] = m
where, into = {}, {}
for mid, m in mods.items():
    for sid, s in m['Scenes'].items():
        for c in s.get('Choices', []):
            for q in ((c.get('Do') or {}).get('quest') or {}):
                where.setdefault(q, (mid, sid, c))
            for t in [c.get('Goto')] + [(c.get('Check') or {}).get('Pass')]:
                if t:
                    tm, _, ts = t.partition(':') if ':' in t else (mid, '', t)
                    into.setdefault((tm, ts), []).append(c['Text'])
names = json.load(open(OUT, encoding='utf-8')) if os.path.exists(OUT) else {}
for q, (mid, sid, c) in sorted(where.items()):
    if q in names or not re.search(r'\d', q):
        continue
    src = into.get((mid, sid)) or [' '.join(mods[mid]['Scenes'][sid].get('Text', [])[:1])]
    src = sorted(src, key=len, reverse=True)[0]
    names[q] = short(src)
json.dump(dict(sorted(names.items())), open(OUT, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
print(len(names), 'names')
