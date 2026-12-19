r"""CLR-03: build clearance/data/book.json from the book (Fun\Clearance\book, Gandor's and Shakespeare's .md). Run after the book changes.
Nothing is typed in here: classes, Quirks, Clubs and skills come from Gandor's CLR_classes-quirks-clubs-skills file."""
import json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
BOOK = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, '..', '..', 'book')
OUT = os.path.join(HERE, '..', 'clearance', 'data', 'book.json')


def read(name):
    p = [f for f in os.listdir(BOOK) if f.startswith(name)]
    return open(os.path.join(BOOK, sorted(p)[-1]), encoding='utf-8').read()


def strip(t):
    return re.sub(r'\*\*', '', t).strip()


def classes(s):
    out = []
    for m in re.finditer(r'^### (.+?) \(\w* ?hit die (d\d+)|^### (.+?) \((d\d+); saves ([^)]+)\)', s, re.M):
        pass
    parts = re.split(r'^### ', s, flags=re.M)[1:]
    for p in parts:
        head, body = p.split('\n', 1)
        body = body.split('\n## ')[0]
        m = re.match(r'(.+?) \((?:hit die )?(d\d+); (?:saves )?(\w+), (\w+)\)', head)
        if not m:
            continue
        name, hd, s1, s2 = m.groups()
        sk = re.search(r'Skills: two of (.+?)\. (.*)', body)
        skills = [re.sub(r' \(.*?\)', '', x).strip() for x in sk.group(1).split(',')] if sk else []
        skills = [x.replace('and ', '').strip() for x in skills]
        gear = sk.group(2).strip() if sk else ''
        feats = {}
        for f in re.finditer(r'^(\d)\. (.+)$', body, re.M):
            feats[f.group(1)] = strip(f.group(2))
        out.append({'Name': name, 'HitDie': int(hd[1:]), 'Saves': [s1, s2], 'Skills': skills, 'Gear': gear, 'Features': feats})
    return out


def quirks(s):
    sec = s.split('## The twelve Quirks', 1)[1].split('## ', 1)[0]
    return [{'N': int(m.group(1)), 'Name': m.group(2), 'Rule': m.group(3).strip()} for m in re.finditer(r'^(\d+)\. \*\*(.+?):\*\* (.+)$', sec, re.M)]


def clubs(s):
    sec = s.split('## The eight Clubs', 1)[1]
    out = []
    for line in sec.splitlines():
        c = [x.strip() for x in line.strip().strip('|').split('|')]
        if len(c) == 5 and c[0].startswith('the '):
            out.append({'Name': c[0], 'Hobby': c[1], 'Benefit': c[2], 'Asks': c[3], 'FoundBy': c[4]})
    return out


def skills(s):
    sec = s.split('## Skills', 1)[1].split('## ', 1)[0]
    extra = [{'Name': m.group(1), 'Ability': m.group(2), 'Text': m.group(3).strip()} for m in re.finditer(r'^- \*\*(\w+)\*\* \((\w+)\): (.+)$', sec, re.M)]
    srd = {'Athletics': 'Str', 'Acrobatics': 'Dex', 'Sleight of Hand': 'Dex', 'Stealth': 'Dex', 'Arcana': 'Int', 'History': 'Int',
           'Investigation': 'Int', 'Nature': 'Int', 'Religion': 'Int', 'Animal Handling': 'Wis', 'Insight': 'Wis', 'Medicine': 'Wis',
           'Perception': 'Wis', 'Survival': 'Wis', 'Deception': 'Cha', 'Intimidation': 'Cha', 'Performance': 'Cha', 'Persuasion': 'Cha'}
    ab = {'Strength': 'Str', 'Dexterity': 'Dex', 'Constitution': 'Con', 'Intelligence': 'Int', 'Wisdom': 'Wis', 'Charisma': 'Cha'}
    for e in extra:
        srd[e['Name']] = ab.get(e['Ability'], e['Ability'])
    return srd, extra


s = read('CLR_classes-quirks-clubs-skills_GAN')
sk, extra = skills(s)
book = {'_about': 'Built by tools/build_book.py from the book (Gandor v0.1). Do not edit by hand.', 'Classes': classes(s), 'Quirks': quirks(s),
        'Clubs': clubs(s), 'Skills': sk, 'GladhavenSkills': extra}
os.makedirs(os.path.dirname(OUT), exist_ok=True)
json.dump(book, open(OUT, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
print('classes', len(book['Classes']), [c['Name'] for c in book['Classes']], 'quirks', len(book['Quirks']), 'clubs', len(book['Clubs']), 'skills', len(sk))

