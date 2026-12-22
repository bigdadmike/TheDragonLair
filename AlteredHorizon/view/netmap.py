"""netmap.py - the run, seen (Dexter, 12-22, for 0.1.11). While she is jacked in, the map's place shows the system: the four clocks along the
top, then every node she knows of and the links between them. What is hidden stays hidden: a node she has not found is not drawn, and a
guard she has not read is a question mark.

    hot = netmap.draw(surface, rect, run, font, small, t)        run: st['Run']. Returns [(pygame.Rect, node id)] for the clicks.
    netmap.plain(messages)                                       the messages without the lines this picture replaces.

Shapes: a gateway is a door, a junction a ring, a security node a diamond, a data store a stack of discs. The one she came for has a star."""
import math
import re

import pygame

BACK, GRID, LINK, DARK = (10, 14, 24), (18, 26, 42), (70, 96, 140), (24, 30, 50)
NEON, GOLD, RED, GREEN, INK, DIM = (70, 220, 230), (255, 208, 96), (255, 86, 110), (90, 224, 150), (232, 236, 244), (146, 152, 176)
COVER = {}                          # how much each node's words had to lie over something else: the test reads it
LINE = re.compile(r'^(> |  )?n\d+ (Gateway|Junction|Security|DataStore)\b.*Links: |.* TRACE \d+ of \d+ +ALARM \d+ of ')
KIND = {'Gateway': 'gateway', 'Junction': 'junction', 'Security': 'security', 'DataStore': 'data store'}


def plain(messages):
    return [m for m in messages if not LINE.match(m)]


def near(live, nid):
    return [l['B'] if l['A'] == nid else l['A'] for l in live['Links'] if nid in (l['A'], l['B'])]


def places(live, area):
    """{node id: (x, y)}: a column for each step from the way in. The whole system is laid out, so nothing jumps when a node is found."""
    ids = [n['Id'] for n in live['Nodes']]
    deep, edge = {ids[0]: 0}, [ids[0]]
    while edge:
        now = edge.pop(0)
        for other in near(live, now):
            if other not in deep:
                deep[other] = deep[now] + 1
                edge.append(other)
    cols = {}
    for i in ids:
        cols.setdefault(deep.get(i, 0), []).append(i)
    wide, out = max(cols) or 1, {}
    for c, members in cols.items():
        step = area.h / float(len(members))
        for k, i in enumerate(members):
            lean = 0 if len(members) < 3 else (22 if k % 2 else -22)          # a tall column leans, so its own links stay in sight
            drop = (-24 if c % 2 else 24) if len(members) < 3 else 0           # neighbours in a row stand higher and lower: room for the words
            out[i] = (int(area.x + 56 + (area.w - 112) * c / float(wide)) + lean, int(area.y + step * (k + .5)) + drop)
    return out


def _clock(surface, small, x, y, w, name, value, most, colour, pips=False):
    surface.blit(small.render('%s %d of %d' % (name, value, most), True, colour), (x, y))
    y += 19
    if pips:
        for i in range(most):
            box = pygame.Rect(x + i * 17, y, 13, 9)
            pygame.draw.rect(surface, colour if i < value else DARK, box)
        return
    pygame.draw.rect(surface, DARK, (x, y, w, 9))
    pygame.draw.rect(surface, colour, (x, y, int(w * min(1.0, value / float(most))), 9))


def _shape(surface, kind, x, y, colour, wash):
    if kind == 'DataStore':
        for dy in (10, 0, -10):
            box = pygame.Rect(x - 20, y + dy - 8, 40, 16)
            pygame.draw.ellipse(surface, wash, box)
            pygame.draw.ellipse(surface, colour, box, 2)
    elif kind == 'Security':
        pts = [(x, y - 23), (x + 23, y), (x, y + 23), (x - 23, y)]
        pygame.draw.polygon(surface, wash, pts)
        pygame.draw.polygon(surface, colour, pts, 2)
    elif kind == 'Gateway':
        box = pygame.Rect(x - 15, y - 21, 30, 42)
        pygame.draw.rect(surface, wash, box)
        pygame.draw.rect(surface, colour, box, 2)
        pygame.draw.circle(surface, colour, (x + 8, y + 2), 2)
    else:
        pygame.draw.circle(surface, wash, (x, y), 18)
        pygame.draw.circle(surface, colour, (x, y), 18, 2)


def _star(surface, x, y, r, colour):
    pts = [(x + (r if i % 2 == 0 else r * .44) * math.sin(i * math.pi / 5), y - (r if i % 2 == 0 else r * .44) * math.cos(i * math.pi / 5)) for i in range(10)]
    pygame.draw.polygon(surface, colour, pts)


def _tick(surface, x, y, colour):
    pygame.draw.lines(surface, colour, False, [(x - 6, y), (x - 1, y + 5), (x + 7, y - 6)], 3)


def guard(run, n):
    """(words, colour) for what guards a node: only what the list of nodes would have said."""
    ice = n['Ice']
    if not ice:
        return 'no ICE', DIM
    if ice['Broken'] or ice['Bypassed']:
        return '%s, %s' % (ice['Name'], 'broken' if ice['Broken'] else 'slipped past'), GREEN
    if n['Visited'] or n['Id'] in run['Scanned']:
        return '%s\n%s %d%s' % (ice['Name'], ice['Type'], int(ice['Strength']), ', ' + ice['Protocol'] if ice['Protocol'] else ''), RED
    return 'guarded', RED


def _words(rect, at, hot, todo, face, step):
    """{node: (box, lines drawn, how much it lies over something)}: under the node, or wherever there is room beside it."""
    taken, out = [r.inflate(-8, -6) for r, _ in hot], {}
    for i, rows in sorted(todo, key=lambda k: -len(k[1])):
        ink = [face.render(w, True, c) for w, c in rows]
        x, y = at[i]
        w, h = max(k.get_width() for k in ink), step * len(ink)
        best = None
        for px, py in ((x - w // 2, y + 26), (x - w // 2, y - 28 - h), (x + 32, y - h // 2), (x - 32 - w, y - h // 2), (x - w + 24, y + 26),
                       (x - 24, y + 26), (x - w + 24, y - 28 - h), (x - 24, y - 28 - h),
                       (x + 32, y + 4), (x - 32 - w, y + 4), (x + 32, y - 4 - h), (x - 32 - w, y - 4 - h), (x - w // 2, y + 40), (x - w // 2, y - 42 - h)):
            box = pygame.Rect(max(rect.x + 4, min(rect.right - 4 - w, px)), max(rect.y + 70, min(rect.bottom - 3 - h, py)), w, h)
            over = sum(box.clip(o).w * box.clip(o).h for o in taken)
            if best is None or over < best[2]:
                best = (box, ink, over)
            if not over:
                break
        taken.append(best[0])
        out[i] = best
    return out


def draw(surface, rect, run, font, small, t=0.0, tiny=None):
    rect = pygame.Rect(rect)
    live = run['System']
    clip = surface.get_clip()
    surface.set_clip(rect)
    pygame.draw.rect(surface, BACK, rect)
    for x in range(rect.x, rect.right, 30):
        pygame.draw.line(surface, GRID, (x, rect.y), (x, rect.bottom))
    for y in range(rect.y, rect.bottom, 30):
        pygame.draw.line(surface, GRID, (rect.x, y), (rect.right, y))
    # the clocks: what ends a run, always in sight
    pygame.draw.rect(surface, (8, 10, 18), (rect.x, rect.y, rect.w, 68))
    surface.blit(small.render(live['Name'], True, NEON), (rect.x + 12, rect.y + 6))
    left = run['TraceMax'] - run['Ticks']
    pulse = math.sin(t * 7) > -.3
    hue = lambda k: RED if k > .75 and pulse else GOLD if k > .5 else NEON                                              # noqa: E731
    cy = rect.y + 28
    _clock(surface, small, rect.x + 12, cy, 230, 'TRACE', run['Ticks'], run['TraceMax'], hue(run['Ticks'] / float(run['TraceMax'])))
    _clock(surface, small, rect.x + 262, cy, 130, 'ALARM', run['Alarm'], run['AlarmMax'], hue(run['Alarm'] / float(run['AlarmMax'])))
    _clock(surface, small, rect.x + 412, cy, 0, 'DECK', run['Integrity'], run['IntegrityMax'], GREEN if run['Integrity'] > 2 else RED, True)
    _clock(surface, small, rect.x + 532, cy, 0, 'YOU', run['Health'], 3, GREEN if run['Health'] > 1 else RED, True)
    side = '%d tick%s left' % (left, '' if left == 1 else 's')
    if run['ShieldPoints']:
        side += '   shield %d' % run['ShieldPoints']
    word = small.render(side, True, GOLD if left <= run['TraceMax'] // 2 else DIM)
    surface.blit(word, (rect.right - 12 - word.get_width(), rect.y + 6))
    area = pygame.Rect(rect.x + 8, rect.y + 84, rect.w - 16, rect.h - 100)
    at = places(live, area)
    known = {n['Id']: n for n in live['Nodes'] if n['Revealed']}
    here = run['Position']
    for l in live['Links']:
        if l['A'] in known and l['B'] in known:
            mine = here in (l['A'], l['B'])
            pygame.draw.line(surface, NEON if mine else LINK, at[l['A']], at[l['B']], 3 if mine else 2)
            if mine:                                                         # a light runs out along each way she can go
                a, b = at[here], at[l['B'] if l['A'] == here else l['A']]
                k = (t * .6) % 1.0
                pygame.draw.circle(surface, INK, (int(a[0] + (b[0] - a[0]) * k), int(a[1] + (b[1] - a[1]) * k)), 3)
    hot, todo = [], []
    for i, n in known.items():
        x, y = at[i]
        words, tone = guard(run, n)
        live_ice = n['Ice'] and not (n['Ice']['Broken'] or n['Ice']['Bypassed'])
        colour = NEON if i == here else RED if live_ice else GREEN if n['Access'] >= 2 else (150, 176, 214)
        if i == here:
            pygame.draw.circle(surface, (30, 96, 110), (x, y), 34 + int(3 * math.sin(t * 5)), 3)
        _shape(surface, n['Kind'], x, y, colour, (44, 20, 32) if live_ice else DARK)
        if live_ice and not (n['Visited'] or i in run['Scanned']):
            q = font.render('?', True, RED)
            surface.blit(q, (x - q.get_width() // 2, y - q.get_height() // 2))
        if n['Looted']:
            _tick(surface, x + 24, y - 16, GREEN)
        elif n['Objective']:
            _star(surface, x + 25, y - 18, 11, GOLD)
        rows = [('%s  %s' % (i, 'you' if i == here else KIND.get(n['Kind'], n['Kind'])), NEON if i == here else INK)]
        rows += [(w, tone) for w in words.split('\n')]
        if not n['Objective'] and int(n['Loot']) > 0 and (n['Visited'] or i in run['Scanned']):
            rows.append(('data %d%s' % (int(n['Loot']), ', copied' if n['Looted'] else ''), GREEN if n['Looted'] else GOLD))
        elif n['Objective']:
            rows.append(('copied: get out' if n['Looted'] else 'you came for this', GREEN if n['Looted'] else GOLD))
        todo.append((i, rows))
        hot.append((pygame.Rect(x - 30, y - 28, 60, 56), i))
    tries = [_words(rect, at, hot, todo, small, 16)]
    if tiny is not None and any(over for _, _, over in tries[0].values()):   # a crowded system: smaller words before words on words
        tries.append(_words(rect, at, hot, todo, tiny, 14))
    laid = min(tries, key=lambda d: sum(over for _, _, over in d.values()))
    COVER.clear()
    for i, (box, ink, over) in laid.items():
        COVER[i] = over
        step = box.h // len(ink)
        for k, pic in enumerate(ink):
            px = box.x + (box.w - pic.get_width()) // 2
            pygame.draw.rect(surface, BACK, (px - 2, box.y + step * k, pic.get_width() + 4, step))
            surface.blit(pic, (px, box.y + step * k))
    pygame.draw.rect(surface, (40, 44, 70), rect, 1)
    surface.set_clip(clip)
    return hot
