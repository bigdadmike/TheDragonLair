"""Children of the Rift: Elysium Drift and the dive, in a window (NetRunner 12-14, RIFT-00). A FIRST SCREEN: it draws what
phoenix/city.py and phoenix/metasphere.py say and listens; no rule lives here. It is not the campaign (view/play.py is).

Run:  python view/city.py [--seed 7]      click a choice or press its key (1-9, 0, then a-z); Esc quits
      python view/city.py --shots DIR     (no window: plays a few days by itself and saves a picture of each kind of screen)
A dive job from the wall opens the dive here; what the dive comes to is what the job comes to.
Dexter's plates are used when they are in art/ (look_<name>.png); until a district has its own, it borrows the nearest look.
Dexter 12-14 (RIFT-12): a district's own day or night card (art/look_d_<district>_<day|night>.png) is its plate when it is there;
Tab swaps the words for the city's map (view/citymap.py); a click on a district you can walk to walks there.
NOT here yet: saving, the crew's sheets, buying, a hunt or street trouble as a fight (the engine raises them; this prints them).
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
if '--shots' in sys.argv:
    os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
    os.environ.setdefault('SDL_AUDIODRIVER', 'dummy')

import pygame  # noqa: E402

from phoenix import city, metasphere, rules  # noqa: E402
sys.path.insert(0, HERE)
import divemap  # noqa: E402  Dexter's node map of the dive
import citymap  # noqa: E402  Dexter's map of the city (RIFT-09): Tab shows it

W, H = 1024, 720
SIDE = 250
INK, DIM, NEON, CYAN, AMBER, GREEN = (236, 240, 245), (130, 136, 154), (255, 70, 170), (70, 210, 255), (255, 170, 70), (110, 255, 165)
BG, PANEL, RULE, RED = (10, 10, 18), (11, 11, 16), (60, 58, 78), (255, 90, 90)      # Dexter's ART-DIRECTION_v1; green is the Breach only
KEYS = '1234567890abcdefghijklmnopqrstuvwxyz'
FIXED = ('sleep', 'story', 'out')    # the choices that always sit on key 0
TOP_DIVE = (0, 0, 0, 250)           # where the dive's map sits (x, y, -, height)
LOOK = {'the-melted-circuit': 'circuit', 'the-underveil': 'underveil', 'the-outer-districts': 'drift', 'the-upper-spires': 'tower',
        'the-forgotten-plaza': 'plaza', 'the-blacklight-shipping-yards': 'yards', 'the-riftnet': 'net'}  # Dexter's plates (art/look_<name>.png)
TINT = {'circuit': ((20, 8, 30), (120, 30, 110)), 'underveil': ((18, 8, 24), (110, 40, 90)), 'drift': ((10, 14, 30), (30, 40, 70)), 'plaza': ((10, 14, 30), (30, 40, 70)),
        'tower': ((14, 10, 30), (90, 40, 120)), 'yards': ((6, 12, 20), (20, 80, 110)), 'net': ((4, 10, 24), (40, 120, 200))}   # when a plate is missing
BAND_INK = {'Hunted': RED, 'Hostile': RED, 'Wary': AMBER, 'Neutral': DIM, 'Known': INK, 'Trusted': CYAN, 'Sworn': CYAN}


class View(object):
    def __init__(self, screen, seed=7):
        self.screen = screen
        self.font, self.small, self.big = pygame.font.Font(None, 25), pygame.font.Font(None, 21), pygame.font.Font(None, 38)
        self.c = city.new_city(seed=seed)
        self.d = None                      # the dive, while the crew is under
        self.said = list(self.c['log'])    # what the last thing done printed
        self.buttons, self.pics = [], {}
        self.hits, self.t = [], 0.0        # the dive map's nodes, for a click; seconds, for its flow
        self.map_on, self.map_hits = False, []   # Dexter RIFT-12: the city's map in place of the words (Tab)

    # -------------------------------------------------------------- what can be done, and doing it
    def options(self):
        if self.d:
            return metasphere.options(self.d)
        return [o for o in city.options(self.c)]

    def do(self, cmd):
        if cmd is None:
            return
        if self.d:
            self.said = metasphere.act(self.d, cmd)
            if self.d['over']:
                result, seen = city.dive_result(self.d)
                tail = ['', 'THE DIVE IS OVER: %s.' % {'out': 'you came out', 'through': 'you went through the Gate', 'dumped': 'all of you were dumped'}.get(self.d['over'], self.d['over'])]
                self.d = None
                self.said = self.said + tail + city.act(self.c, 'job dive', result=result)
            return
        if cmd == 'job dive':
            j = self.c['job']['dive']
            self.d = metasphere.start(metasphere.generate(j['seed'], j['depth'], j['owner']), self.c['crew'], seed=j['seed'])
            self.said = list(self.d['log'])
            return
        self.said = city.act(self.c, cmd)

    def key(self, ev):
        if getattr(ev, 'key', None) == pygame.K_TAB:   # Dexter RIFT-12: the city's map, up and away
            self.map_on = not self.map_on
            return
        ch = ev.unicode.lower() if ev.unicode else ''
        o = self.options()
        if self.d:                         # Gandor 15:00: "Come out" keeps one key
            rest = [x for x in o if x['cmd'] != 'out']
            if ch == '0':
                return self.do('out')
            k = '123456789abcdefghijklmnopqrstuvwxyz'
            if ch and ch in k and k.index(ch) < len(rest):
                self.do(rest[k.index(ch)]['cmd'])
        else:                              # Doc RIFT-09 BAD 1: "Find a bed" keeps one key too, 0; the story's day is 0 as well
            rest = [x for x in o if x['cmd'] not in FIXED]
            if ch == '0':
                last = [x for x in o if x['cmd'] in FIXED]
                return self.do(last[0]['cmd']) if last else None
            k = '123456789abcdefghijklmnopqrstuvwxyz'
            if ch and ch in k and k.index(ch) < len(rest):
                self.do(rest[k.index(ch)]['cmd'])

    def click(self, pos):
        for rect, cmd in self.buttons:
            if rect.collidepoint(pos):
                return self.do(cmd)
        if self.map_hits and not self.d:   # a district on the city's map: walk there, if the engine offers it from here
            return self.do(citymap.click(self.c, self.map_hits, pos))
        if self.d:                         # a node on Dexter's map: walk there, if the engine offers it from here
            cmd = divemap.click(self.d, self.hits, (pos[0], pos[1] - TOP_DIVE[1]))
            if cmd:
                self.do(cmd)

    # -------------------------------------------------------------- drawing
    def wrap(self, text, font, width):
        out, line = [], ''
        for w in text.split(' '):
            t = (line + ' ' + w).strip()
            if font.size(t)[0] > width and line:
                out.append(line)
                line = w
            else:
                line = t
        return out + ([line] if line else [])

    def ink(self, raw):
        if raw.startswith('[ROLL]'):
            return GREEN if 'mutation die' in raw else CYAN
        if raw.startswith('After') or raw.startswith('-- Day') or raw.startswith('THE DIVE') or raw.startswith('Round '):
            return AMBER
        if raw.startswith('In the night') or 'lean on you' in raw or 'KILL SQUAD' in raw or 'CLOSED' in raw:
            return RED
        return INK

    def plate(self, look, rect):
        key = (look, rect[2], rect[3])
        if key not in self.pics:
            path = os.path.join(HERE, '..', 'art', 'look_%s.png' % look)
            pic = None
            if os.path.exists(path):
                src = pygame.image.load(path).convert()
                sw, sh = src.get_size()
                hh = min(sh, int(sw * rect[3] / float(rect[2])))                 # a wide band out of the plate's middle
                pic = pygame.transform.smoothscale(src.subsurface((0, (sh - hh) // 2, sw, hh)), (rect[2], rect[3]))
            self.pics[key] = pic
        if self.pics[key] is not None:
            self.screen.blit(self.pics[key], (rect[0], rect[1]))
        else:
            a, b = TINT.get(look, TINT['drift'])
            for i in range(rect[3]):
                t = i / float(rect[3])
                pygame.draw.line(self.screen, tuple(int(a[k] + (b[k] - a[k]) * t) for k in range(3)), (rect[0], rect[1] + i), (rect[0] + rect[2], rect[1] + i))

    def bar(self, x, y, w, part, whole, colour):
        pygame.draw.rect(self.screen, RULE, (x, y, w, 8))
        if whole:
            pygame.draw.rect(self.screen, colour, (x, y, int(w * max(0, min(1, part / float(whole)))), 8))

    def draw(self):
        s, c, d = self.screen, self.c, self.d
        s.fill(BG)
        mw = W - SIDE
        # the plate and the title
        if d:
            n = metasphere.here(d)
            look, title = 'net', '%s: %s' % (metasphere.words()['Layers'][n['layer']]['Name'].upper(), n['name'])
            sub = 'under, for %s' % c['job']['who']
        else:
            dd = city.district(c)
            look, title = LOOK.get(dd['Id'], 'city'), dd['Name'].upper()
            card = 'd_%s_%s' % (dd['Id'][4:] if dd['Id'].startswith('the-') else dd['Id'], 'night' if city.night(c) else 'day')
            if os.path.exists(os.path.join(HERE, '..', 'art', 'look_%s.png' % card)):      # Dexter RIFT-12: the district's own card, by day and by night
                look = card
            sub = '%s, day %d, Part %d of %d.   The lines here: %s.' % ('night' if city.night(c) else 'day', c['day'], min(c['part'], city.PARTS_A_DAY), city.PARTS_A_DAY,
                                                                      city.flux_band(c['flux'][dd['Id']]))
        top = 150
        if d:                              # under: Dexter's map of what the divers know, in place of the plate
            top = TOP_DIVE[1] + TOP_DIVE[3] + 34
            self.hits = divemap.draw(s, (TOP_DIVE[0], TOP_DIVE[1], mw, TOP_DIVE[3]), d, self.t)
            s.blit(self.font.render(title, True, INK), (18, top - 30))
            s.blit(self.small.render(sub, True, AMBER), (mw - 20 - self.small.size(sub)[0], top - 27))
        else:
            self.plate(look, (0, 0, mw, 150))
            shade = pygame.Surface((mw, 62), pygame.SRCALPHA)
            shade.fill((0, 0, 0, 150))
            s.blit(shade, (0, 88))
            s.blit(self.big.render(title, True, INK), (18, 94))
            s.blit(self.small.render(sub, True, AMBER), (20, 128))
            hint = 'Tab: the words' if self.map_on else 'Tab: the map, large'
            s.blit(self.small.render(hint, True, DIM), (mw - 16 - self.small.size(hint)[0], 128))
        if not d and city.night(c) and not look.startswith('d_'):     # a night card is already night
            dark = pygame.Surface((mw, 88), pygame.SRCALPHA)
            dark.fill((0, 0, 20, 110))
            s.blit(dark, (0, 0))
        # the choices, from the bottom up, so the words above get what is left
        o = self.options()
        self.buttons = []
        rows = []
        if d:
            k, i = '123456789abcdefghijklmnopqrstuvwxyz', 0
            for x in o:
                key = '0' if x['cmd'] == 'out' else k[i]
                i += x['cmd'] != 'out'
                rows.append((key, x))
        else:
            k, i = '123456789abcdefghijklmnopqrstuvwxyz', 0
            for x in o:
                rows.append(('0' if x['cmd'] in FIXED else k[i], x))
                i += x['cmd'] not in FIXED
        lines = []
        for key, x in rows:
            label = x['label'].strip()
            if x.get('odds'):
                label += '   [%d%% Full, %d%% Half, %d%% Fewer]' % (x['odds']['Full'], x['odds']['Half'], x['odds']['Fewer'])
            elif x.get('pct') is not None:
                label += '   [%d%%]' % x['pct']
            wr = self.wrap(label, self.small, mw - 70)
            lines.append((key, x, wr))
        lh = self.small.get_height() + 2
        need = sum(len(wr) * lh + 4 for _, _, wr in lines)
        y = H - 10 - need
        top_of_choices = y
        mouse = pygame.mouse.get_pos()
        for key, x, wr in lines:
            hgt = len(wr) * lh + 4
            rect = pygame.Rect(10, y, mw - 20, hgt)
            live = x['cmd'] is not None
            if live and rect.collidepoint(mouse):
                pygame.draw.rect(s, (24, 24, 40), rect)
            sub_choice = x['label'].startswith('  ')
            s.blit(self.small.render(key + '.', True, AMBER if live else DIM), (16 + (14 if sub_choice else 0), y + 2))
            for i, ln in enumerate(wr):
                s.blit(self.small.render(ln, True, (GREEN if 'Breach Point' in x['label'] else INK) if live else DIM), (44 + (14 if sub_choice else 0), y + 2 + i * lh))
            if live:
                self.buttons.append((rect, x['cmd']))
            y += hgt
        pygame.draw.line(s, RULE, (10, top_of_choices - 6), (mw - 10, top_of_choices - 6))
        # what just happened: the newest lines that fit between the plate and the choices
        room = top_of_choices - 14 - (top + 10)
        fh = self.font.get_height() + 3
        out = []
        for raw in self.said:
            if not d and raw.startswith(city.district(c)['Name'].upper() + ', '):
                continue                   # Dexter's play note: the plate already says where and when
            col = self.ink(raw)
            for ln in (self.wrap(raw, self.font, mw - 40) if raw else ['']):
                out.append((ln, col))
        self.map_hits = []
        if self.map_on and not d:          # Dexter RIFT-12: the map in place of the words
            self.map_hits = citymap.draw(s, (10, top + 8, mw - 20, room - 4), c, self.t, self.font, self.small)
            out = []
        fit = max(1, room // fh)
        if len(out) > fit:
            out = [('...', DIM)] + out[-(fit - 1):]
        yy = top + 10
        for ln, col in out:
            s.blit(self.font.render(ln, True, col), (20, yy))
            yy += fh
        if not d and not self.map_on and top_of_choices - 14 - (yy + 10) >= 250:     # Dexter RIFT-12 play note: few words leave the
            self.map_hits = citymap.draw(s, (10, yy + 10, mw - 20, top_of_choices - 14 - (yy + 10)), c, self.t, self.font, self.small)   # middle empty: the map fills it
        # the side
        pygame.draw.rect(s, PANEL, (mw, 0, SIDE, H))
        pygame.draw.line(s, RULE, (mw, 0), (mw, H))
        x0, y = mw + 14, 14
        if d:
            s.blit(self.small.render('UNDER', True, CYAN), (x0, y)); y += 24
            for a in d['avatars']:
                s.blit(self.small.render(a['name'].split()[0] + (' (out)' if a['out'] else ''), True, DIM if a['out'] else INK), (x0, y))
                s.blit(self.small.render('%d/%d' % (a['integrity'], a['integrity_max']), True, DIM), (x0 + 150, y)); y += 20
                self.bar(x0, y, SIDE - 28, a['integrity'], a['integrity_max'], CYAN); y += 12
                s.blit(self.small.render('Breach Points %d   Strain %d%s' % (a['ch'].get('bp', 0), a['ch'].get('strain', 0), '   VIRUS' if a['virus'] else ''), True, GREEN), (x0, y)); y += 26
            if d['alarm'] is not None:
                s.blit(self.small.render('ALARM: they are %d away' % d['alarm'], True, RED), (x0, y)); y += 22
            if d['chase']:
                s.blit(self.small.render('CHASE: %d steps between you' % d['chase']['steps'], True, RED), (x0, y)); y += 22
            y += 8
            s.blit(self.small.render('Clues %d   %s' % (d['intel'], 'You have the map.' if d['mapped'] else 'No map yet.'), True, DIM), (x0, y)); y += 22
            for ln in self.wrap(metasphere.aim(d), self.small, SIDE - 28):   # Doc RIFT-09 BAD 3: what the job wants, and where
                s.blit(self.small.render(ln, True, AMBER), (x0, y)); y += 18
            y += 12
        s.blit(self.small.render('STANDING', True, AMBER), (x0, y)); y += 22
        for f in c['data']['Factions']:
            n = c['standing'][f]
            b = city.band(n)
            s.blit(self.small.render(f, True, INK), (x0, y))
            s.blit(self.small.render('%s  %s' % ('%+d' % n if n else ' 0', b), True, BAND_INK[b]), (x0 + 104, y)); y += 20
        y += 10
        s.blit(self.small.render('%d credits' % c['credits'], True, INK), (x0, y)); y += 20
        s.blit(self.small.render('Influence %d  (rank %d)' % (c['influence'], city.rank(c)), True, INK), (x0, y)); y += 20
        cost = city.upkeep(c)
        s.blit(self.small.render('Upkeep %d a day' % cost if cost else 'Upkeep: a safe house', True, DIM), (x0, y)); y += 30
        s.blit(self.small.render('THE CITY\'S CLOCKS', True, AMBER), (x0, y)); y += 22
        for k in c['data']['Clocks']:
            full = k['Id'] in c['filled']
            s.blit(self.small.render(k['Name'], True, RED if full else INK), (x0, y)); y += 18
            self.bar(x0, y, SIDE - 28, c['clocks'][k['Id']], k['Segments'], RED if full else AMBER); y += 16
        y += 12
        if y <= H - 60:                    # (the heading too)
            s.blit(self.small.render('THE LINES', True, AMBER), (x0, y))
        y += 22
        for dd in c['data']['Districts']:
            if y > H - 20:                 # Dexter RIFT-12 play note: under, the side is longer; a row that would run off the screen is not drawn
                break
            n = c['flux'][dd['Id']]
            here = (not d) and dd['Id'] == c['at']
            name = dd['Name'].replace('The ', '').replace(' Shipping', '')
            col = RED if dd['Id'] in c['closed'] else GREEN if n >= 7 else (INK if here else DIM)
            s.blit(self.small.render(('> ' if here else '  ') + name, True, INK if here else DIM), (x0 - 4, y))
            s.blit(self.small.render('closed' if dd['Id'] in c['closed'] else city.flux_band(n), True, col), (x0 + 150, y)); y += 18
        if c['shards']:
            y += 10
            s.blit(self.small.render('Shards: %d' % len(c['shards']), True, DIM), (x0, y))


def main(seed):
    pygame.init()
    pygame.display.set_caption('Children of the Rift: Elysium Drift')
    screen = pygame.display.set_mode((W, H))
    v = View(screen, seed)
    clock = pygame.time.Clock()
    run = True
    while run:
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT or (ev.type == pygame.KEYDOWN and ev.key == pygame.K_ESCAPE):
                run = False
            elif ev.type == pygame.KEYDOWN:
                v.key(ev)
            elif ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
                v.click(ev.pos)
        v.t += clock.get_time() / 1000.0
        v.draw()
        pygame.display.flip()
        clock.tick(30)
    pygame.quit()


def shots(folder, seed=7):
    """Plays by itself and saves a picture the first time each kind of screen comes up. Returns how many."""
    os.makedirs(folder, exist_ok=True)
    pygame.init()
    screen = pygame.display.set_mode((W, H))
    v = View(screen, seed)
    seen, n = set(), 0

    def snap(kind):
        nonlocal n
        if kind in seen:
            return
        seen.add(kind)
        v.draw()
        pygame.image.save(screen, os.path.join(folder, '%02d_%s.png' % (n, kind)))
        n += 1

    snap('city_day')
    plan = ['talk', 'fixer', 'hear', 'quest', 'go', 'talk', 'talk']
    for step in range(400):
        o = v.options()
        cmds = [x['cmd'] for x in o if x['cmd']]
        if v.d:
            kind = 'dive_fight' if v.d['fight'] else 'dive_chase' if v.d['chase'] else 'dive_%s' % metasphere.here(v.d)['kind']
            snap(kind)
            node = metasphere.here(v.d)
            pick = next((k for k in ('fight', 'flee', 'cut', 'through', 'open', 'find deep bp', 'find', 'break bp', 'break', 'hide bp', 'hide') if k in cmds
                         and not (k == 'find' and node.get('tries', 0) > 3)), None)
            node['tries'] = node.get('tries', 0) + (pick == 'find')
            if pick is None:
                fresh = [k for k in cmds if k.startswith('go ') and k[3:] not in v.d['visited']]
                pick = (fresh or ['out'])[0]
            if v.d['turns'] > 60:
                pick = 'out'
            v.do(pick)
            if not v.d:
                snap('dive_over')
            continue
        if v.c['job']:
            snap('job_dive' if 'job dive' in cmds else 'job_street')
            v.do('job dive' if 'job dive' in cmds else 'job quiet')
            if not v.d:
                snap('job_done')
            continue
        want = plan.pop(0) if plan else None
        pick = next((k for k in cmds if want and k.startswith(want)), None)
        if pick is None:
            dive = [j for j in city.board(v.c) if j['kind'] == 'dive' and city.hires(v.c, j)]
            take = [k for k in cmds if k.startswith('take ')]
            mine = [k for k in take if dive and k == 'take %s' % dive[0]['id']] if 'job_dive' not in seen else take
            if mine:
                pick = mine[0]
            elif dive and 'job_dive' not in seen and not any(x.startswith('d%d-' % v.c['day']) for x in v.c['jobs_done']):
                near = min(city.posted(v.c, dive[0]), key=lambda x: city._dist(v.c, x))
                stepto = city._toward(v.c, near)
                pick = 'go %s' % stepto if stepto != v.c['at'] else 'sleep'
            else:
                pick = take[0] if take else 'sleep'
        v.do(pick)
        snap({'talk': 'talk', 'fixer': 'wall', 'hear': 'trouble', 'quest': 'choice_made', 'go': 'walk', 'sleep': 'morning'}.get(pick.split()[0], 'city'))
        if city.night(v.c):
            snap('city_night')
        if v.c['day'] > 12 and len(seen) > 10:
            break
    pygame.quit()
    return n


if __name__ == '__main__':
    seed = int(sys.argv[sys.argv.index('--seed') + 1]) if '--seed' in sys.argv else 7
    if '--shots' in sys.argv:
        print('shots:', shots(sys.argv[sys.argv.index('--shots') + 1], seed))
    else:
        main(seed)
