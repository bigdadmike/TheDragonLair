"""fightmat.py - the fight mat for H3, in pygame (Dexter, 12-07, on AH-3). It shows who stands where and the way taken;
no cover and no range in v1 (Gandor's H3 3). It is a picture of plain data, so the fight's code can feed it any way:

    fightmat.draw(surface, rect, people, threat, start, dealt, font, t)

    people  a list, your party first to last: {'Look': a look (figures.hero_look), 'Name': str, 'Hurt': n, 'HurtMax': 3,
            'Way': the key of the way they took this round or '', 'Result': 'pass', 'miss' or ''}
    threat  what is left of the threat; start: what it was when the fight began
    dealt   the three ways dealt this round: [(key, label), ...]; label is the game's word, drawn as given
    Returns the three rects of the dealt cards, for the caller's clicks.

The six ways have a small sign each, by key: force, shoot, jam, stare, think, talk (WAY_KEYS maps Gandor's names to
them). A key this file does not know draws as a plain diamond. No words are made here."""
import math

import pygame

import figures

WAY_KEYS = {'force': 'force', 'shoot or dodge': 'shoot', 'jam': 'jam', 'stare down': 'stare', 'out-think': 'think', 'talk down': 'talk'}
WAY_COL = {'force': (255, 120, 80), 'shoot': (255, 208, 96), 'jam': (90, 220, 255), 'stare': (200, 140, 255),
           'think': (120, 230, 170), 'talk': (255, 150, 200)}
GREEN, RED, DIMC = (90, 220, 150), (255, 80, 120), (70, 74, 100)


def _who(build, skin, hair, cut, wear, colour, hand, wrap='none'):
    return {'Build': build, 'Skin': skin, 'Hair': hair, 'HairCut': cut, 'Armor': wear, 'Color': colour, 'Cloak': wrap, 'Weapon': hand}


# Who comes at you (0.1.11). The words name them, so the mat shows them: altered/trouble.who gives the key. Until now every foe was the same
# man in a suit with nothing in his hand: the look asked for 'Hand' and 'broad', and figures knows 'Weapon' and 'sturdy'.
FOES = {'heavies': [_who('sturdy', 'tan', 'black', 'short', 'armour vest', 'red', 'baton'), _who('sturdy', 'brown', 'none', 'short', 'armour vest', 'red', 'baton'),
                    _who('sturdy', 'fair', 'brown', 'short', 'armour vest', 'red', 'long gun')],
        'pipes': [_who('sturdy', 'tan', 'white', 'short', 'street clothes', 'olive', 'pipe'), _who('sturdy', 'brown', 'none', 'short', 'jacket', 'red', 'pipe'),
                  _who('slim', 'fair', 'black', 'hood up', 'street clothes', 'blue', 'pipe')],
        'crew': [_who('slim', 'brown', 'black', 'hood up', 'street clothes', 'grey', 'blade'), _who('sturdy', 'tan', 'none', 'short', 'jacket', 'orange', 'pipe'),
                 _who('slim', 'olive', 'black', 'long', 'jacket', 'purple', 'blade')],
        'armour': [_who('sturdy', 'tan', 'none', 'short', 'plating', 'grey', 'long gun'), _who('sturdy', 'dark', 'black', 'short', 'plating', 'grey', 'baton')],
        'shields': [_who('sturdy', 'tan', 'black', 'short', 'plating', 'black', 'none')],
        'rival': [_who('slim', 'olive', 'white', 'tied back', 'long coat', 'teal', 'deck')],
        'drones': []}
ALONE = ('rival',)                                                # one person, however much threat they are


def way_key(name):
    return WAY_KEYS.get(name, name)


def sign(s, key, cx, cy, r, col=None):
    """The sign of a way, about 2r across, at (cx, cy)."""
    key = way_key(key)
    c = col or WAY_COL.get(key, (200, 204, 220))
    if key == 'force':                                            # a fist: a block and four knuckles
        pygame.draw.rect(s, c, (cx - r * 0.7, cy - r * 0.3, r * 1.4, r * 0.9))
        for i in range(4):
            pygame.draw.rect(s, c, (cx - r * 0.7 + i * r * 0.36, cy - r * 0.7, r * 0.3, r * 0.5))
    elif key == 'shoot':                                          # cross hairs
        pygame.draw.circle(s, c, (cx, cy), int(r * 0.7), 2)
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            pygame.draw.line(s, c, (cx + dx * r * 0.35, cy + dy * r * 0.35), (cx + dx * r, cy + dy * r), 2)
    elif key == 'jam':                                            # a broken wave
        pts = [(cx - r + i * r / 4.0, cy + (r * 0.6 if i % 2 else -r * 0.6)) for i in range(9)]
        pygame.draw.lines(s, c, False, pts[:4], 2)
        pygame.draw.lines(s, c, False, pts[5:], 2)
    elif key == 'stare':                                          # an eye
        pygame.draw.ellipse(s, c, (cx - r, cy - r * 0.55, 2 * r, r * 1.1), 2)
        pygame.draw.circle(s, c, (cx, cy), max(2, int(r * 0.3)))
    elif key == 'think':                                          # three joined points
        p = [(cx - r * 0.8, cy + r * 0.6), (cx, cy - r * 0.8), (cx + r * 0.8, cy + r * 0.6)]
        pygame.draw.lines(s, c, True, p, 2)
        for q in p:
            pygame.draw.circle(s, c, (int(q[0]), int(q[1])), max(2, int(r * 0.22)))
    elif key == 'talk':                                           # a speech mark
        pygame.draw.rect(s, c, (cx - r, cy - r * 0.7, 2 * r, r * 1.1), 2)
        pygame.draw.polygon(s, c, [(cx - r * 0.5, cy + r * 0.4), (cx - r * 0.1, cy + r * 0.4), (cx - r * 0.6, cy + r)])
    else:
        pygame.draw.polygon(s, c, [(cx, cy - r), (cx + r, cy), (cx, cy + r), (cx - r, cy)], 2)


def spots(rect, n, foes=False):
    """Where n figures stand: a slanting file of three, then a second behind it; yours on the left facing right, theirs on the right."""
    out = []
    for i in range(n):
        col, row = i // 3, i % 3
        x = rect.x + rect.w * (0.34 - 0.12 * col) - row * 40 if not foes else rect.x + rect.w * (0.66 + 0.11 * col) + row * 40
        y = rect.y + rect.h * (0.50 + 0.14 * row) - (8 if col % 2 else 0)
        out.append((int(x), int(y)))
    return out


def _floor(s, rect, t):
    pygame.draw.rect(s, (14, 14, 28), rect)
    hz = rect.y + int(rect.h * 0.34)
    for i in range(7):                                            # far wall: dark blocks with a few lit windows
        w = rect.w // 7
        h = 30 + (i * 37) % 44
        pygame.draw.rect(s, (22, 22, 42), (rect.x + i * w, hz - h, w - 3, h))
        for k in range(3):
            if (i * 5 + k * 3) % 4 == 0:
                pygame.draw.rect(s, (255, 150, 200) if (i + k) % 2 else (90, 220, 255), (rect.x + i * w + 8 + k * 14, hz - h + 8 + (k * 9) % 14, 5, 4))
    pygame.draw.rect(s, (20, 20, 38), (rect.x, hz, rect.w, rect.bottom - hz))
    cx = rect.centerx
    for i in range(-10, 11):                                      # floor lines running to a point
        pygame.draw.line(s, (40, 36, 78), (cx + i * 18, hz), (cx + i * 90, rect.bottom), 1)
    for k in range(1, 7):
        y = hz + int((rect.bottom - hz) * (k / 6.0) ** 1.7)
        pygame.draw.line(s, (40, 36, 78), (rect.x, y), (rect.right, y), 1)
    pygame.draw.line(s, (255, 60, 160), (rect.x, hz), (rect.right, hz), 1)
    pygame.draw.rect(s, (40, 44, 70), rect, 1)


def _stand(s, look, x, y, zoom, flip, frame, down=False, pale=False):
    f = figures.figure(look, pale=pale, frame=frame)
    f = pygame.transform.scale(f, (16 * zoom, 24 * zoom))
    if flip:
        f = pygame.transform.flip(f, True, False)
    if down:
        f = pygame.transform.rotate(f, 90 if flip else -90)
        f.set_alpha(110)
        s.blit(f, (x - f.get_width() // 2, y - f.get_height()))
        return
    pygame.draw.ellipse(s, (8, 8, 16), (x - 8 * zoom, y - 3, 16 * zoom, 7))
    s.blit(f, (x - 8 * zoom, y - 24 * zoom))


def _pipe(s, x, y, zoom, flip):
    """A length of pipe, held up over the shoulder."""
    d = -1 if flip else 1
    a = (x + d * 5 * zoom, y - 9 * zoom)
    b = (x + d * 9 * zoom, y - 20 * zoom)
    pygame.draw.line(s, (24, 26, 34), a, b, 7)
    pygame.draw.line(s, (168, 176, 190), a, b, 4)
    pygame.draw.circle(s, (206, 212, 224), b, 4)


def _shield(s, x, y, zoom, flip):
    """A riot shield, waist to brow, with a slot to look through."""
    d = -1 if flip else 1
    box = pygame.Rect(0, 0, 9 * zoom, 17 * zoom)
    box.center = (x + d * 4 * zoom, y - 10 * zoom)
    glass = pygame.Surface(box.size, pygame.SRCALPHA)
    glass.fill((120, 160, 200, 120))
    s.blit(glass, box)
    pygame.draw.rect(s, (176, 200, 226), box, 2)
    pygame.draw.rect(s, (24, 28, 40), (box.x + 4, box.y + 6, box.w - 8, 6))
    pygame.draw.rect(s, (40, 46, 62), (box.x + 3, box.centery, box.w - 6, 9))


def _drone(s, x, y, i, t, down):
    """A drone at roof height with its lamp on you; one that is out of it lies on the street and smokes."""
    if down:
        pygame.draw.ellipse(s, (8, 8, 16), (x - 24, y - 4, 48, 8))
        pygame.draw.polygon(s, (44, 48, 62), [(x - 18, y - 4), (x - 8, y - 14), (x + 12, y - 11), (x + 18, y - 3)])
        pygame.draw.line(s, (70, 76, 96), (x - 24, y - 12), (x - 6, y - 8), 3)
        for k in range(3):
            up = (t * 14 + k * 14) % 42
            pygame.draw.circle(s, (54, 56, 74), (int(x + 4 * math.sin(t + k)), int(y - 16 - up)), 3 + int(up / 9), 1)
        return
    hy = y - 74 + int(5 * math.sin(t * 2.4 + i * 1.9))
    lamp = pygame.Surface((90, 84), pygame.SRCALPHA)
    pygame.draw.polygon(lamp, (255, 90, 110, 38), [(58, 0), (66, 0), (46, 84), (0, 84)])
    s.blit(lamp, (x - 62, hy + 8))
    pygame.draw.ellipse(s, (8, 8, 16), (x - 16, y - 4, 32, 7))
    for side in (-1, 1):                                          # two arms, and the blur of a rotor over each
        pygame.draw.line(s, (70, 76, 96), (x, hy), (x + side * 24, hy - 7), 4)
        w = 20 + int(8 * abs(math.sin(t * 21 + i + side)))
        pygame.draw.ellipse(s, (150, 160, 186), (x + side * 24 - w // 2, hy - 13, w, 5), 1)
    pygame.draw.ellipse(s, (54, 60, 78), (x - 17, hy - 9, 34, 19))
    pygame.draw.ellipse(s, (104, 112, 138), (x - 17, hy - 9, 34, 19), 2)
    pygame.draw.circle(s, (255, 70, 96) if math.sin(t * 6 + i) > -.6 else (120, 40, 60), (x - 8, hy + 2), 4)


def foe_figure(s, foe, i, x, y, zoom, frame, down, t):
    """One of them, facing left."""
    if foe == 'drones':
        return _drone(s, x, y, i, t, down)
    looks_ = FOES.get(foe) or FOES['heavies']
    look = dict(looks_[i % len(looks_)])
    pipe = look['Weapon'] == 'pipe'
    if pipe:
        look['Weapon'] = 'nothing'
    _stand(s, look, x, y, zoom, True, frame, down=down)
    if not down and pipe:
        _pipe(s, x, y, zoom, True)
    if not down and foe == 'shields':
        _shield(s, x, y, zoom, True)


def draw(surface, rect, people, threat, start, dealt, font, t=0.0, picked=None, foe='heavies'):
    rect = pygame.Rect(rect)
    clip = surface.get_clip()
    surface.set_clip(rect)
    _floor(surface, rect, t)
    zoom = 3
    step = int(t * 2.5) % 2
    foes = spots(rect, max(start, threat), foes=True)             # the threat: one figure for each point of it
    if foe in ALONE:                                              # but a rival is one person: the pips say how much is left of them
        foes = [spots(rect, 2, foes=True)[1]] * len(foes)
    order = sorted(range(len(foes)), key=lambda i: foes[i][1])
    for i in (order[:1] if foe in ALONE else order):
        x, y = foes[i]
        up = threat > 0 if foe in ALONE else i < threat
        foe_figure(surface, foe, i, x, y, zoom, (step + i) % 2 if up else 0, not up, t)
    mine = spots(rect, len(people))
    for i in sorted(range(len(people)), key=lambda i: mine[i][1]):
        p = people[i]
        x, y = mine[i]
        out = p.get('Hurt', 0) >= p.get('HurtMax', 3)
        _stand(surface, p['Look'], x, y, zoom, False, (step + i) % 2, down=out)
    for i, p in enumerate(people):                                # names, hurts and ways go on last, over every figure
        x, y = mine[i]
        res = p.get('Result', '')
        ring = GREEN if res == 'pass' else (RED if res == 'miss' else (255, 208, 96))
        lab = font.render(p.get('Name', ''), True, (230, 232, 244))
        w = max(lab.get_width(), 10 * p.get('HurtMax', 3)) + (34 if p.get('Way') else 8)
        tag = pygame.Rect(x - w // 2, y - 24 * zoom - 40, w, 34)  # a tag over the head: the way's sign, the name, the hurts
        pygame.draw.rect(surface, (10, 12, 24), tag)
        pygame.draw.rect(surface, ring if p.get('Way') else DIMC, tag, 1)
        tx0 = tag.x + (30 if p.get('Way') else 4)
        surface.blit(lab, (tx0, tag.y + 3))
        for k in range(p.get('HurtMax', 3)):
            pygame.draw.circle(surface, RED if k < p.get('Hurt', 0) else DIMC, (tx0 + 4 + k * 10, tag.y + 25), 3, 0 if k < p.get('Hurt', 0) else 1)
        if p.get('Way'):                                          # the way taken, and where it went
            sign(surface, p['Way'], tag.x + 15, tag.centery, 9)
            if foes:
                tx, ty = foes[min(len(foes) - 1, threat if res == 'pass' else max(0, threat - 1 - i % max(1, threat)))]   # a pass points at the one it put down
                ty -= 12 * zoom
                x0, y0 = x + 18, y - 14 * zoom
                if res == 'miss':                                 # a miss comes back at you: red, from them to you
                    pygame.draw.line(surface, RED, (tx - 18, ty), (x0, y0), 2)
                    pygame.draw.polygon(surface, RED, [(x0, y0), (x0 + 9, y0 - 5), (x0 + 9, y0 + 5)])
                else:
                    n = 9
                    for k in range(n):                            # a dashed line that runs toward them
                        if (k + int(t * 8)) % 2 == 0:
                            a, b = k / float(n), (k + 1) / float(n)
                            pygame.draw.line(surface, ring, (x0 + (tx - x0) * a, y0 + (ty - y0) * a), (x0 + (tx - x0) * b, y0 + (ty - y0) * b), 2)
                    if res == 'pass':
                        pygame.draw.circle(surface, GREEN, (tx, ty), 9, 2)
    for i in range(start):                                        # the threat as pips along the top right
        pygame.draw.rect(surface, RED if i < threat else DIMC, (rect.right - 16 - (start - i) * 14, rect.y + 10, 10, 10), 0 if i < threat else 1)
    cards = []
    n = max(1, len(dealt))
    w = min(206, (rect.w - 24 - (n - 1) * 8) // n)
    x0 = rect.centerx - (n * w + (n - 1) * 8) // 2
    for i, (key, label) in enumerate(dealt):                      # the ways dealt this round: the way on one line, its odds under it
        r = pygame.Rect(x0 + i * (w + 8), rect.bottom - 48, w, 42)
        c = WAY_COL.get(way_key(key), (200, 204, 220))
        pygame.draw.rect(surface, (10, 12, 24), r)
        pygame.draw.rect(surface, c, r, 3 if picked == key else 1)
        sign(surface, key, r.x + 18, r.centery, 9)
        if ': ' in label:                                         # "Stare down: Nerve 65%" -> "Stare down" / "Nerve 65%"
            head, _, tail = label.partition(': ')
        else:
            head, _, tail = label.rpartition(' ')                 # "Stare down 65%" -> "Stare down" / "65%"; one word stays whole
            if not head or not tail[:1].isdigit():
                head, tail = label, ''
        while head and font.size('%d  %s' % (i + 1, head))[0] > w - 40:    # never past the card's edge
            head = head[:-1]
        surface.blit(font.render('%d  %s' % (i + 1, head), True, c), (r.x + 36, r.y + 5))
        if tail:
            surface.blit(font.render(tail, True, (230, 232, 244)), (r.x + 36 + font.size('%d  ' % (i + 1))[0], r.y + 22))
        cards.append(r)
    surface.set_clip(clip)
    return cards
