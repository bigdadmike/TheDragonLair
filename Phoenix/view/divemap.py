"""divemap.py - Dexter, 12-14 (asked for by NetRunner, RIFT-00 step 3): the Metasphere dive's node map, in the Rift's neon.

The dive (phoenix\\metasphere.py) is a walk through a site: nodes joined by data streams on three layers. This draws what the
divers KNOW of it: the nodes they have been to (by kind), the streams out of those, the far ends of streams not yet followed as
unknown points, where they are now, what is done, the alarm. With the site mapped (the engine's d['mapped']) every node shows.
It draws only; it changes nothing in the dive. POP-STYLE: deep black, hot light, cold cyan for the net, Rift violet for the
Fractured layer and anything older than the net, red for danger, amber for 'close'; NO green (green is the Breach). The
Riftnet's own finish: bloom and scanlines.

    hits = divemap.draw(surface, rect, dive, t)      # t: seconds, for the streams' flow and the pulse. Returns [(Rect, node id)].
    cmd = divemap.click(dive, hits, pos)             # 'go n7' if that node can be walked to from here, else None
    python view\\divemap.py [seed] [--steps N] [--shot FILE]     a look at one (the engine's careful bot walks N steps first)
"""
import math
import os
import random
import sys

import pygame

BLACK, GLASS = (2, 3, 7), (14, 30, 46)
CYAN, WHITE, VIOLET, RED, AMBER, DIM = (70, 225, 255), (235, 248, 255), (165, 95, 255), (255, 60, 70), (255, 180, 70), (130, 136, 154)
LAYERS = (('surface', 'THE SURFACE'), ('deep', 'THE DEEP'), ('fractured', 'THE FRACTURED'))
KIND_COLOUR = {'plaza': CYAN, 'firewall': CYAN, 'sentry': RED, 'archive': CYAN, 'conduit': CYAN,
               'storm': AMBER, 'virus': RED, 'echo': VIOLET, 'mirror': WHITE, 'gate': VIOLET}
R = 16                                                             # a node's radius


def k(c, f):
    return tuple(max(0, min(255, int(v * f))) for v in c)


def layout(site, rect):
    """Where each node sits: its layer's band top to bottom, the site's own order left to right, a small seeded sway so no two
    sites look ruled. The same site and rect always give the same places."""
    x0, y0, w, h = rect
    r = random.Random('divemap:%s' % site.get('seed'))
    order = site.get('order') or sorted(site['nodes'])
    bands = [[n for n in order if site['nodes'][n]['layer'] == name] for name, _ in LAYERS]
    used = [b for b in bands if b]
    bh = h / float(max(1, len(used)))
    pos, row = {}, 0
    for b in bands:
        if not b:
            continue
        top = y0 + bh * row
        line = b if row % 2 == 0 else b[::-1]                      # the walk snakes: left to right, then back, so streams run short
        for i, n in enumerate(line):
            cx = x0 + w * (i + 1) / float(len(line) + 1)
            cy = top + bh * 0.50 + (r.uniform(-0.10, 0.10) + (0.13 if i % 2 else -0.13)) * bh
            cy = max(top + R + 24, min(top + bh - R - 24, cy))      # room for the layer's name above and the node's name under it
            pos[n] = (int(cx + r.uniform(-0.10, 0.10) * w / (len(line) + 1)), int(cy))
        row += 1
    return pos


def known(d):
    """What the divers know: (seen nodes, {stub node: the node its stream was seen from}, streams as (a, b, solid))."""
    nodes = d['site']['nodes']
    if d.get('mapped'):
        seen = set(nodes)
    else:
        seen = set(d.get('visited', [])) | {d['at']}
    stubs, streams, done = {}, [], set()
    for a in sorted(seen):
        for b in nodes[a]['exits'] + [h for h in nodes[a].get('hidden', []) if h in d.get('found', [])]:
            key = frozenset((a, b))
            if key in done:
                continue
            done.add(key)
            if b in seen:
                streams.append((a, b, True))
            else:
                stubs.setdefault(b, a)
                streams.append((a, b, False))
    return seen, stubs, streams


def _glyph(s, kind, x, y, col, node):
    """The node's sign, drawn in light: one shape a kind, readable at a glance."""
    if kind == 'plaza':
        pygame.draw.circle(s, col, (x, y), 5)
    elif kind == 'firewall':
        pygame.draw.rect(s, col, (x - 7, y - 7, 14, 14), 2)
        if node.get('locked'):
            pygame.draw.line(s, col, (x - 7, y), (x + 7, y), 2)
    elif kind == 'sentry':
        pygame.draw.polygon(s, col, [(x - 8, y), (x, y - 5), (x + 8, y), (x, y + 5)], 2)
        pygame.draw.circle(s, col, (x, y), 2)
    elif kind == 'archive':
        for dy in (-5, 0, 5):
            pygame.draw.line(s, col, (x - 6, y + dy), (x + 6, y + dy), 2)
    elif kind == 'conduit':
        pygame.draw.line(s, col, (x, y - 7), (x, y + 6), 2)
        pygame.draw.polygon(s, col, [(x - 5, y + 2), (x + 5, y + 2), (x, y + 8)])
    elif kind == 'storm':
        pygame.draw.lines(s, col, False, [(x - 7, y - 5), (x + 2, y - 1), (x - 3, y + 2), (x + 7, y + 6)], 2)
    elif kind == 'virus':
        for a in range(0, 360, 60):
            pygame.draw.line(s, col, (x, y), (x + int(7 * math.cos(math.radians(a))), y + int(7 * math.sin(math.radians(a)))), 1)
        pygame.draw.circle(s, col, (x, y), 3)
    elif kind == 'echo':
        pygame.draw.circle(s, col, (x, y), 3)
        pygame.draw.circle(s, col, (x, y), 8, 1)
    elif kind == 'mirror':
        pygame.draw.line(s, col, (x, y - 8), (x, y + 8), 2)
        pygame.draw.line(s, k(col, .6), (x - 5, y - 4), (x - 5, y + 4), 1)
        pygame.draw.line(s, k(col, .6), (x + 5, y - 4), (x + 5, y + 4), 1)
    elif kind == 'gate':
        pygame.draw.rect(s, col, (x - 6, y - 8, 12, 16), 2)
        pygame.draw.line(s, col, (x, y - 8), (x, y + 8), 1)


_SCAN = {}


def _finish(surface, rect, light):
    """Bloom the light layer back over the base (wide and tight), then the Riftnet's scanlines."""
    w, h = light.get_size()
    for div, times in ((8, 2), (3, 1)):
        small = pygame.transform.smoothscale(light, (max(1, w // div), max(1, h // div)))
        glow = pygame.transform.smoothscale(small, (w, h))
        for _ in range(times):
            surface.blit(glow, rect[:2], special_flags=pygame.BLEND_RGB_ADD)
    surface.blit(light, rect[:2], special_flags=pygame.BLEND_RGB_ADD)                 # the hot core, sharp, on top
    if (w, h) not in _SCAN:
        sc = pygame.Surface((w, h), pygame.SRCALPHA)
        for y in range(0, h, 3):
            pygame.draw.line(sc, (0, 0, 0, 56), (0, y), (w, y))
        _SCAN[(w, h)] = sc
    surface.blit(_SCAN[(w, h)], rect[:2])


def draw(surface, rect, d, t=0.0, font=None, small=None):
    """Draw the dive's map into rect (x, y, w, h). Returns the nodes' hit boxes: [(pygame.Rect, node id)], known nodes and stubs."""
    rect = pygame.Rect(rect)
    font = font or pygame.font.Font(None, 22)
    small = small or pygame.font.Font(None, 18)
    site, nodes = d['site'], d['site']['nodes']
    inner = (0, 26, rect.w, rect.h - 30)
    pos = layout(site, inner)
    seen, stubs, streams = known(d)
    alarm = d.get('alarm') is not None
    base = pygame.Surface(rect.size)
    base.fill(BLACK)
    light = pygame.Surface(rect.size)
    light.fill((0, 0, 0))
    used = [(name, label) for name, label in LAYERS if any(n['layer'] == name for n in nodes.values())]
    bh = inner[3] / float(max(1, len(used)))
    for i, (name, label) in enumerate(used):                                           # the three layers: a pane of dark glass each
        y = int(inner[1] + bh * i)
        tint = VIOLET if name == 'fractured' else CYAN
        pygame.draw.rect(base, k(GLASS, 1.0 - 0.22 * i), (6, y + 4, rect.w - 12, int(bh) - 8))
        pygame.draw.line(light, k(tint, .30), (6, y + 4), (rect.w - 7, y + 4), 1)      # its lit top edge
        base.blit(small.render(label, True, k(tint, .55)), (14, y + 9))
        if name == 'fractured':                                                        # the cracked net: the pane is split
            r = random.Random('crack:%s' % site.get('seed'))
            for _ in range(5):
                x = r.randint(40, rect.w - 40)
                pts, yy = [(x, y + 5)], y + 5
                while yy < y + bh - 8:
                    yy += r.randint(10, 22); x += r.randint(-14, 14)
                    pts.append((x, int(min(yy, y + bh - 6))))
                pygame.draw.lines(base, BLACK, False, pts, 2)
                pygame.draw.lines(light, k(VIOLET, .16), False, pts, 1)
    for a, b, solid in streams:                                                        # the streams: light that runs
        (x1, y1), (x2, y2) = pos[a], pos[b]
        L = max(1.0, math.hypot(x2 - x1, y2 - y1))
        col = CYAN if nodes[a]['layer'] != 'fractured' and nodes[b]['layer'] != 'fractured' else VIOLET
        hidden = b in nodes[a].get('hidden', []) or a in nodes[b].get('hidden', [])
        if solid:
            pygame.draw.line(light, k(col, .42 if not hidden else .28), (x1, y1), (x2, y2), 2)
        n = int(L // 16)
        for i in range(n + 1):                                                         # packets flowing along it (to a stub: only these)
            f = ((i * 16 + (t * 40) % 16) / L)
            if 0.0 < f < 1.0:
                px, py = x1 + (x2 - x1) * f, y1 + (y2 - y1) * f
                pygame.draw.circle(light, k(col, .95 if solid else .45), (int(px), int(py)), 2 if solid else 1)
    hits = []
    here = d['at']
    for n, src in stubs.items():                                                       # a stream's far end, not yet walked: a point, no kind
        x, y = pos[n]
        pygame.draw.circle(base, BLACK, (x, y), 8)
        pygame.draw.circle(light, k(DIM, .75), (x, y), 8, 1)
        q = small.render('?', True, k(DIM, 1.2))
        light.blit(q, (x - q.get_width() // 2, y - q.get_height() // 2))
        hits.append((pygame.Rect(x - 12, y - 12, 24, 24), n))
    for n in sorted(seen):
        node = nodes[n]
        x, y = pos[n]
        col = KIND_COLOUR.get(node['kind'], CYAN)
        if node['kind'] == 'sentry' and not (alarm or d.get('fight') or d.get('chase')) and node.get('done'):
            col = DIM
        quiet = node.get('done') and n != here
        pygame.draw.circle(base, k(GLASS, 1.6), (x, y), R)
        pygame.draw.circle(light, k(col, .35 if quiet else .9), (x, y), R, 2)
        _glyph(light, node['kind'], x, y, k(col, .45 if quiet else 1.0), node)
        if n == site.get('goal') and (d.get('mapped') or n in d.get('visited', [])):   # what they came for: a second ring
            pygame.draw.circle(light, k(WHITE, .8), (x, y), R + 5, 1)
        if n == here:                                                                  # where you are: white-hot, breathing
            p = 0.5 + 0.5 * math.sin(t * 4.0)
            pygame.draw.circle(light, WHITE, (x, y), R + 3, 2)
            pygame.draw.circle(light, k(WHITE, .25 + .35 * p), (x, y), int(R + 8 + 5 * p), 1)
        name = node['name'] if len(node['name']) <= 26 else node['name'][:24] + '..'
        lab = small.render(name, True, WHITE if n == here else k(DIM, 1.25 if not quiet else .9))
        lx = max(8, min(rect.w - lab.get_width() - 8, x - lab.get_width() // 2))
        plate = pygame.Surface((lab.get_width() + 8, lab.get_height() + 2), pygame.SRCALPHA)
        plate.fill((2, 3, 7, 170))
        base.blit(plate, (lx - 4, y + R + 4))
        base.blit(lab, (lx, y + R + 5))
        hits.append((pygame.Rect(x - R - 4, y - R - 4, 2 * R + 8, 2 * R + 8), n))
    head = '%s NET   %s' % ('A POWER\'S' if site.get('owner') == 'power' else 'A COMPANY\'S', 'the Gate' if site.get('want') == 'gate' else 'the file')
    base.blit(font.render(head, True, WHITE), (12, 4))
    if alarm:                                                                          # the alarm: the frame goes red and counts
        p = 0.5 + 0.5 * math.sin(t * 9.0)
        pygame.draw.rect(light, k(RED, .45 + .5 * p), (1, 1, rect.w - 2, rect.h - 2), 2)
        a = font.render('ALARM  %s' % d['alarm'], True, RED)
        base.blit(a, (rect.w - a.get_width() - 12, 4))
    surface.blit(base, rect.topleft)
    _finish(surface, rect, light)
    return [(r.move(rect.topleft), n) for r, n in hits]


def click(d, hits, pos):
    """The command for a click: 'go <node>' when the node under pos is one the engine offers from here, else None."""
    from phoenix import metasphere
    offered = {o['cmd'] for o in metasphere.options(d)}
    for r, n in hits:
        if r.collidepoint(pos) and ('go %s' % n) in offered:
            return 'go %s' % n
    return None


if __name__ == '__main__':
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
    from phoenix import metasphere as M, rules as RU
    a = sys.argv[1:]
    seed = int(a[0]) if a and a[0].isdigit() else 11
    steps = int(a[a.index('--steps') + 1]) if '--steps' in a else 0
    shot = a[a.index('--shot') + 1] if '--shot' in a else None
    if shot:
        os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
    pygame.init()
    scr = pygame.display.set_mode((1024, 720))
    dv = M.start(M.generate(seed, 'fractured', 'power', 'thick'), RU.new_crew(), seed=seed)
    if steps:
        M.bot(dv, 'careful', limit=steps)
    clock, tt, run = pygame.time.Clock(), 0.0, True
    while run:
        scr.fill((10, 10, 18))
        draw(scr, (24, 24, 976, 470), dv, tt)
        pygame.display.flip()
        if shot:
            pygame.image.save(scr, shot)
            break
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT or (ev.type == pygame.KEYDOWN and ev.key == pygame.K_ESCAPE):
                run = False
        tt += clock.tick(30) / 1000.0
