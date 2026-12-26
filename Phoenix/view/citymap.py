"""citymap.py - Dexter, 12-14 (card RIFT-09): the living city's map, in the Rift's neon, for the city's screen.

The city (phoenix\\city.py) is districts joined by walks. This draws it as the city stands, top to bottom: the Spires at
the top, the Plaza, the Outer Districts and the Yards, the Underveil under them, and the Riftnet at the bottom. Each district
is a plate with its name; its rim is its holder's colour; a bar shows its Fluctuation, and the breachlight on it grows
with the band (green is the Breach, and Fluctuation is the Breach); a district the green tide has closed is flooded.
Where the crew is breathes white. It reads the city and changes nothing.

    hits = citymap.draw(surface, rect, city, t)      # returns [(Rect, district id)]
    cmd = citymap.click(city, hits, pos)             # 'go <district>' when the engine offers that walk, else None
    python view\\citymap.py [seed] [--days N] [--shot FILE]
"""
import math
import os
import sys

import pygame

import typeface

BLACK, GLASS = (2, 3, 7), (14, 30, 46)
CYAN, WHITE, VIOLET, RED, AMBER, DIM, GREEN, COLD = (70, 225, 255), (235, 248, 255), (165, 95, 255), (255, 60, 70), (255, 180, 70), (130, 136, 154), (90, 255, 160), (220, 230, 255)
HOLDER = {'Alliance': (120, 170, 255), 'GridCorp': CYAN, 'Syndicate': AMBER, 'Resistance': COLD, 'Riftguard': VIOLET, 'Zion': (255, 96, 160)}
PLACE = {'the-upper-spires': (0.47, 0.06), 'the-forgotten-plaza': (0.54, 0.35), 'the-underveil': (0.47, 0.65), 'the-riftnet': (0.54, 0.94),      # three columns:
         'the-melted-circuit': (0.0, 0.50), 'the-blacklight-shipping-yards': (1.0, 0.20), 'the-outer-districts': (1.0, 0.52),
         'the-obelisk-ridge': (0.5, 0.0), 'the-terrace': (0.5, 0.29), 'the-dust-gate': (0.5, 0.71), 'the-karnak-field': (0.5, 1.0),             # New Jerusalem, 0.8.0
         'the-old-city-archive': (0.0, 0.63), 'the-uplink-wards': (1.0, 0.36), 'the-circuit': (1.0, 0.65), 'the-scarab-yards': (1.0, 0.94),
         'the-queens-hull': (0.5, 0.0), 'the-long-quay': (0.5, 0.36), 'the-below-water': (0.5, 0.68), 'the-gate-watch': (0.5, 1.0),           # Havnholm, 0.9.0
         'the-founders-garden': (0.0, 0.20), 'the-works': (0.0, 0.74), 'the-loft': (1.0, 0.30), 'the-outer-moorings': (1.0, 0.76)}                   # plates never meet
PW, PH = 214, 46                                                     # a district's plate, at full width


def plate_w(w):
    """A plate narrows with the picture, so the map also fits beside a side panel."""
    return max(150, min(PW, int(w * 0.25)))


def k(c, f):
    return tuple(max(0, min(255, int(v * f))) for v in c)


def layout(city, rect):
    """Where each district sits. Elysium Drift's are placed by hand (the city as it stands); any other city's go round a ring."""
    x0, y0, w, h = rect
    ds = [d['Id'] for d in city['data']['Districts']]
    pos = {}
    for i, d in enumerate(ds):
        if d in PLACE:
            fx, fy = PLACE[d]
        else:
            a = 2 * math.pi * i / max(1, len(ds))
            fx, fy = 0.5 + 0.36 * math.cos(a), 0.5 + 0.36 * math.sin(a)
        pw = plate_w(w)
        pos[d] = (int(x0 + pw // 2 + 8 + fx * (w - pw - 16)), int(y0 + PH // 2 + 4 + fy * (h - PH - 12)))
    return pos


def _band(n):
    from phoenix import city as C
    return C.flux_band(n), C.flux_word(n)                                # 0.9.0: the band lights the map; the word is the one the city's own lines use


MIN_H = 250          # GEM-531: with less than this the plates sit on each other, and with none the window closed with an error


def draw(surface, rect, c, t=0.0, font=None, small=None):
    """Draw the city into rect. Returns the districts' hit boxes."""
    from phoenix import city as C
    rect = pygame.Rect(rect)
    if rect.h < MIN_H or rect.w < MIN_H:
        return []
    font = font or typeface.font(22)
    small = small or typeface.font(18)
    night = C.night(c)
    data = c['data']
    inner = (0, 28, rect.w, rect.h - 30)
    pos = layout(c, inner)
    PW = plate_w(rect.w)
    base = pygame.Surface(rect.size)
    base.fill(BLACK)
    light = pygame.Surface(rect.size)
    light.fill((0, 0, 0))
    by = {d['Id']: d for d in data['Districts']}
    offered = {o['cmd'] for o in C.options(c)}
    done = set()
    for d in data['Districts']:                                          # the walks between districts
        for e in d['Links']:
            key = frozenset((d['Id'], e))
            if key in done or e not in pos:
                continue
            done.add(key)
            (x1, y1), (x2, y2) = pos[d['Id']], pos[e]
            open_ = c['at'] in key and ('go %s' % (e if c['at'] == d['Id'] else d['Id'])) in offered
            pygame.draw.line(light, k(COLD, .50 if open_ else .16), (x1, y1), (x2, y2), 2 if open_ else 1)
            if open_:                                                    # the ways you can go from here: lights walking along them
                L = max(1.0, math.hypot(x2 - x1, y2 - y1))
                a, b = ((x1, y1), (x2, y2)) if c['at'] == d['Id'] else ((x2, y2), (x1, y1))
                for i in range(int(L // 22) + 1):
                    f = (i * 22 + (t * 30) % 22) / L
                    if 0 < f < 1:
                        pygame.draw.circle(light, k(WHITE, .8), (int(a[0] + (b[0] - a[0]) * f), int(a[1] + (b[1] - a[1]) * f)), 2)
    hits = []
    for d in data['Districts']:                                          # a walk ends at a plate's edge, not across its name
        x, y = pos[d['Id']]
        pygame.draw.rect(light, (0, 0, 0), (x - PW // 2, y - PH // 2, PW, PH))
    for d in data['Districts']:
        did = d['Id']
        x, y = pos[did]
        r = pygame.Rect(x - PW // 2, y - PH // 2, PW, PH)
        flux = c['flux'].get(did, d.get('Flux', 0))
        band, word = _band(flux)
        closed = did in c.get('closed', {})
        rim = HOLDER.get(d.get('Holder'), DIM)
        pygame.draw.rect(base, k(GLASS, 0.8 if night else 1.15), r)
        if closed:                                                       # the green tide is in: the plate floods
            p = 0.5 + 0.5 * math.sin(t * 3.0)
            pygame.draw.rect(light, k(GREEN, .28 + .12 * p), r)
        pygame.draw.rect(light, k(rim, .85 if d.get('Holder') else .40), r, 2)
        pygame.draw.line(light, k(rim, 1.0 if d.get('Holder') else .5), r.topleft, r.topright, 2)
        g = {'calm': 0.0, 'restless': .30, 'loud': .55, 'breaking': .85}.get(band, 1.0)   # breachlight on the conduit, by the band
        if g:
            pygame.draw.line(light, k(GREEN, g * (0.8 + 0.2 * math.sin(t * 5 + x))), (r.left + 3, r.bottom - 3), (r.right - 3, r.bottom - 3), 2)
        for i in range(10):                                              # Fluctuation, ten ticks
            on = i < flux
            col = k(GREEN, .9) if on and i >= 6 else k(COLD, .7) if on else k(DIM, .35)
            pygame.draw.rect(light if on else base, col, (r.left + 8 + i * 9, r.bottom - 13, 6, 5))
        name = d['Name'][4:] if d['Name'].startswith('The ') else d['Name']
        while font.size(name)[0] > PW - 14 and ' ' in name:               # a long name loses its middle word before it leaves the plate
            parts = name.split(' ')
            name = ' '.join(parts[:-2] + parts[-1:]) if len(parts) > 2 else parts[0]
        base.blit(font.render(name, True, WHITE if did == c['at'] else k(COLD, .82)), (r.left + 8, r.top + 6))
        tag = 'CLOSED: the green tide' if closed else word if word != 'calm' else (d.get('Holder') or '')
        tg = small.render(tag, True, k(GREEN, .9) if (closed or word != 'calm') else k(rim, .9))
        base.blit(tg, (r.right - tg.get_width() - 8, r.bottom - 16))
        if did == c['at']:                                               # where the crew is
            p = 0.5 + 0.5 * math.sin(t * 4.0)
            pygame.draw.rect(light, WHITE, r.inflate(6, 6), 2)
            pygame.draw.rect(light, k(WHITE, .22 + .3 * p), r.inflate(int(16 + 8 * p), int(16 + 8 * p)), 1)
        hits.append((r.copy(), did))
    head = '%s   day %d, part %d   %s' % (data.get('Name', 'THE CITY').upper(), c['day'], c['part'], 'night' if night else 'day')
    base.blit(font.render(head, True, WHITE), (12, 5))
    x = rect.w - 12                                                      # the clocks, right to left, while there is room beside the heading
    for ck in reversed(data.get('Clocks', [])):
        if x - (int(ck.get('Size', ck.get('Segments', 6))) * 9 + small.size(ck.get('Name', ck['Id']))[0] + 24) < font.size(head)[0] + 30:
            break
        n, size = c['clocks'].get(ck['Id'], 0), int(ck.get('Size', ck.get('Segments', 6)))
        for i in reversed(range(size)):
            x -= 9
            pygame.draw.rect(light if i < n else base, k(AMBER, .9) if i < n else k(DIM, .4), (x, 9, 6, 8))
        nm = small.render(ck.get('Name', ck['Id']), True, k(DIM, 1.2))
        x -= nm.get_width() + 8
        base.blit(nm, (x, 7))
        x -= 16
    surface.blit(base, rect.topleft)
    w, h = light.get_size()                                              # bloom, then the hot core on top
    for div in (8, 3):
        glow = pygame.transform.smoothscale(pygame.transform.smoothscale(light, (max(1, w // div), max(1, h // div))), (w, h))
        surface.blit(glow, rect.topleft, special_flags=pygame.BLEND_RGB_ADD)
    surface.blit(light, rect.topleft, special_flags=pygame.BLEND_RGB_ADD)
    return [(r.move(rect.topleft), n) for r, n in hits]


def click(c, hits, pos):
    from phoenix import city as C
    offered = {o['cmd'] for o in C.options(c)}
    for r, n in hits:
        if r.collidepoint(pos) and ('go %s' % n) in offered:
            return 'go %s' % n
    return None


if __name__ == '__main__':
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
    from phoenix import city as CC
    a = sys.argv[1:]
    seed = int(a[0]) if a and a[0].isdigit() else 7
    days = int(a[a.index('--days') + 1]) if '--days' in a else 0
    shot = a[a.index('--shot') + 1] if '--shot' in a else None
    if shot:
        os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
    pygame.init()
    scr = pygame.display.set_mode((1024, 720))
    cc = CC.new_city(seed=seed)
    if days:
        CC.bot(cc, 'careful', days=days)
    clock, tt, run = pygame.time.Clock(), 0.0, True
    while run:
        scr.fill((10, 10, 18))
        draw(scr, (24, 24, 976, 470), cc, tt)
        pygame.display.flip()
        if shot:
            pygame.image.save(scr, shot)
            break
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT or (ev.type == pygame.KEYDOWN and ev.key == pygame.K_ESCAPE):
                run = False
        tt += clock.tick(30) / 1000.0
