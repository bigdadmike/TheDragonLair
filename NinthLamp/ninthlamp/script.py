"""script.py - reads a chapter written in Scribe shape (Shakespeare's .md) into scenes the game can play (Doc, NL 0.1).

### Scene N: Name / narration paragraphs / Replies: / - reply text / Leads to: what happens.
What a "Leads to" line can hold, read in this order:
  Check: Skill, DC n. Success: ... Failure: ...     the party's best at the skill rolls (5.2); one of the two is said
  Do: EFFECT[; EFFECT]                              FLAG x, JOURNAL-LINE "text", GIVE item, DARK-ON, FIGHT id, CAMP,
                                                    LEVEL-UP n, BURN-CHOSEN n, THREAD-PROMISE-NOTE (the rest are shown,
                                                    marked, and kept for later builds)
  Scene N / Then Scene N / straight to Scene N      where it goes next
  END OF CHAPTER                                    the chapter ends
  FIGHT id                                          the grid fight (NOT IN THIS BUILD: it is won as "driven off")
Anything else in it is said (the words before "Then").
Nothing here invents words: every line shown is the chapter's own.
"""
import re

SCENE = re.compile(r'^### Scene (\d+[a-z]?): (.+)$')        # NL 0.4.0: 9a, 9b... (the lamp house insert)
REPLY = re.compile(r'^- (.+?)\s*$')
QUOTED = re.compile(r'"([^"]+)"')


def sid_of(chapter, n):
    """'ch01:s09' for 9, 'ch01:s09a' for '9a'."""
    m = re.match(r'(\d+)([a-z]?)$', str(n))
    return '%s:s%02d%s' % (chapter, int(m.group(1)), m.group(2))


def normalise(reply):
    """The lamp house insert writes a check in the reply's own line ("Look closely. Check: Investigation, DC 12") and its
    two ends as "pass, ... Fail, ...". Turn that into the chapter's shape. Returns the reply, changed in place."""
    m = re.search(r'\s*Check: ([A-Za-z ]+), DC (\d+)\s*(\([^)]*\))?\s*$', reply['Text'])
    if m and not reply['Leads'].startswith('Check:'):
        reply['Text'] = reply['Text'][:m.start()].strip()
        t = reply['Leads']
        ok, _, bad = t.partition(' Fail, ')
        ok = re.sub(r'^pass, ', '', ok)
        reply['Leads'] = 'Check: %s, DC %s. Success: %s%s' % (m.group(1).strip(), m.group(2), ok[:1].upper() + ok[1:],
                                                          (' Failure: ' + bad[:1].upper() + bad[1:]) if bad else '')
    return reply


def parse(text, chapter='ch01'):
    """{scene id: {'Id', 'N', 'Name', 'Text': [paragraphs], 'Replies': [{'Text', 'Leads'}]}} in the file's order."""
    scenes, cur, mode, last = {}, None, None, None
    for raw in text.splitlines():
        line = raw.rstrip()
        m = SCENE.match(line)
        if m:
            sid = sid_of(chapter, m.group(1))
            cur = {'Id': sid, 'N': m.group(1), 'Name': m.group(2).strip(), 'Text': [], 'Replies': [], 'OnOpen': []}
            scenes[sid] = cur
            mode, last = 'text', None
            continue
        if line.startswith('## ') or line.startswith('### '):       # any other heading ends the scene (NL 0.4.0)
            cur, mode = None, None
            continue
        if cur is None:
            continue
        s = line.strip()
        if s == 'Replies:':
            mode = 'replies'
            continue
        r = REPLY.match(s)
        if r and (mode == 'replies' or s.startswith('- ')) and not s.startswith('- -'):
            mode = 'replies'
            last = {'Text': r.group(1).strip(), 'Leads': ''}
            cur['Replies'].append(last)
            continue
        if s.startswith('Leads to:') and last is not None:
            last['Leads'] = s[len('Leads to:'):].strip()
            continue
        if s.startswith('All ') and re.search(r'\bGIVE (?:the )?([a-z-]+)', s):
            cur['AllDo'] = cur.get('AllDo', []) + ['GIVE ' + re.search(r'\bGIVE (?:the )?([a-z-]+)', s).group(1)]   # "All three replies GIVE the hand-lamp"
            continue
        if mode == 'text' and s.startswith('Do: '):                 # NL 0.4.0: a scene's own effects, once, when it first opens
            cur['OnOpen'] += [x.strip().rstrip('.') for x in s[4:].split(';') if x.strip()]
            continue
        if mode == 'text' and s.startswith('Do ('):                 # "Do (on taking the can): ..." is a note for the reply below
            continue
        if mode == 'text' and s:
            cur['Text'].append(s)
        elif mode == 'replies' and s and last is not None and last['Leads'] and not s.startswith(('All ', 'If ')):
            last['Leads'] += ' ' + s
    for sc in scenes.values():
        for r in sc['Replies']:
            normalise(r)
    return scenes


def _branch(t):
    """The words said, the effects and the scene named, in one piece of a Leads line."""
    t = t.strip()
    dos = []
    if re.match(r'^(GIVE|FLAG|DARK-TAKE) ', t):                    # NL 0.4.0: a bare effect ("GIVE lamp-oil.")
        return '', [t.strip().rstrip('.')]
    for d in re.findall(r'Do: (.*?)(?= Then | Failure: | Scene \d|$)', t):
        dos += [x.strip().rstrip('.') for x in d.split(';') if x.strip()]
    dos += re.findall(r'with ([A-Z][A-Z-]+)', t)                    # "Then Scene 5, with DARK-ON."
    say = re.split(r'(?:^|(?<=[.!?"] ))(?:Then (?=Scene |the fight|the first reply|END |FIGHT |CAMP|interlude |chapter )|Do: |Scene \d+[a-z]?|Either way|END OF CHAPTER|FIGHT |CAMP|Check: |After: )', t)[0].strip()   # NL-106: "Then it is his again." is prose, not a way on
    if re.match(r'^(Scene \d+|Do: |Then |CAMP|FIGHT |END)', t):
        say = ''
    return say, dos


def outcome(leads):
    """What a reply does, read from its Leads line: {'Say', 'Check', 'Do': [...], 'Goto': n or None, 'End', 'Fight'}.
    A check's Success and Failure each have their own words and effects; the scene it goes to is shared."""
    t = leads.strip()
    t = re.sub(r'Tags: [A-Z][A-Z, -]*\.\s*', '', t)                              # NL-116 (Gandor's hand-play 12-14): the scribe's tags are not words
    t = re.sub(r'Advantage With (?:FLAG|ITEM) [a-z0-9-]+\.\s*', '', t)           # the world reads this from the raw line; the player never does
    out = {'Say': '', 'Check': None, 'Do': [], 'Goto': None, 'End': 'END OF CHAPTER' in t, 'Fight': None}
    m = re.match(r'Check: ([A-Za-z ]+), DC (\d+)\. (.*)$', t)
    if m:
        rest = m.group(3)
        succ, _, fail = rest.partition('Failure:')
        succ = succ.replace('Success:', '', 1)
        ssay, sdo = _branch(succ)
        fsay, fdo = _branch(fail) if fail else ('', [])
        out['Check'] = {'Skill': m.group(1).strip(), 'Dc': int(m.group(2)), 'Success': ssay, 'SuccessDo': sdo,
                        'Failure': fsay, 'FailureDo': fdo}
        common = re.findall(r'with ([A-Z][A-Z-]+)', t)
        out['Do'] = [d for d in common if d not in sdo or d not in fdo]
    else:
        out['Say'], out['Do'] = _branch(t)
    first = re.match(r'^Scene (\d+[a-z]?)\b', t)
    g = re.findall(r'Scene (\d+[a-z]?)\b', t)
    num = lambda v: int(v) if v.isdigit() else v
    if first:
        out['Goto'] = num(first.group(1))
    elif g:
        out['Goto'] = num(g[-1])
    f = re.search(r'FIGHT ([a-z0-9-]+)', t)
    if f:
        out['Fight'] = f.group(1)
        if out['Check'] and 'FIGHT' not in t.partition('Failure:')[0]:
            out['FightOn'] = 'fail'                               # only a failed check starts it (the man in the cellar)
        ds = re.findall(r'After: .*?Do: ([^.]*)', t)
        if ds:
            out['AfterFight'] = [x.strip() for x in ds[0].split(';')]
    elif 'the fight' in t:
        out['Fight'] = 'same'                                     # "Then the fight, as above."
    lv = re.search(r'LEVEL-UP to (\d+)', t)
    if lv:
        out['Do'] = [d for d in out['Do'] if not d.startswith('LEVEL-UP')] + ['LEVEL-UP %s' % lv.group(1)]
    if t.startswith('CAMP') and 'CAMP' not in out['Do']:
        out['Do'].insert(0, 'CAMP')
    return out


def effect(word):
    """('FLAG', 'horse-sent-home'), ('JOURNAL-LINE', 'text'), ('GIVE', 'hand-lamp'), ('DARK-ON', ''), ...
    A word that is not an effect in capitals (a note in the chapter, "it is shown, then gone") is ('NOTE', text)."""
    w = word.strip().rstrip('.')
    if 'the same JOURNAL-LINE' in w:
        return ('JOURNAL-SAME', '')
    m = re.match(r'([A-Z][A-Z-]{2,})\b\s*(.*)$', w)
    if not m:
        return ('NOTE', w)
    name, arg = m.group(1), m.group(2).strip()
    q = QUOTED.search(arg)
    if q:
        return (name, q.group(1))
    a = re.match(r'([^\s.,;(]+)', arg)
    return (name, a.group(1) if a else '')
