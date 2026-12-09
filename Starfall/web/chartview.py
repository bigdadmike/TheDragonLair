"""SF-08 (Gandor 2026-12-08; owner 16:36 "did not simplify them right?"): the star chart, drawn, in the browser copy.

The PC draws the chart in ui.py (_draw_chart, tkinter). The browser copy had it in words only. This draws the same
view()['Map'] with pygame, tablet first: a CHART button (or M) opens it over the whole window; tap a world to read it;
if the game offers a Go Long for that world right now, the panel offers it as a big button (two taps, never one, so a
stray tap never sends the ship). On a port with the travel board shut, the panel opens it for you first.
Nothing here changes a rule: every move is a command the game already offers.
"""
import pygame

from textfront import TextFront, W, H, BG, PANEL, RULE, INK, DIM, BTN, BTN_HOT

GOLD = (255, 190, 90)
GREEN = (120, 220, 140)
CYAN = (111, 211, 224)
RED = (255, 93, 93)
LANE = (38, 48, 79)
# ui.py's FLAGS, the same colours as the PC chart
FLAGS = {'CH': (159, 180, 217), 'VA': (224, 122, 95), 'HA': (242, 193, 78), 'SA': (179, 146, 240), 'OS': (111, 211, 255), 'DO': (201, 162, 107),
         'CV': (123, 220, 181), 'RW': (255, 93, 93), 'LL': (255, 148, 77), 'FH': (184, 233, 134), '-': (139, 147, 168)}
FLAG_NAMES = {'CH': 'Charter', 'VA': 'Varn', 'HA': 'Halden', 'SA': 'Sarai', 'OS': 'Ostrel', 'DO': 'Combine', 'CV': 'C&V', 'RW': 'Red Wake',
              'LL': 'lowlane', 'FH': 'Free Hands', '-': 'nobody'}
MAP = pygame.Rect(14, 66, W - 28, H - 66 - 150)          # the chart; the panel for the picked world sits under it
PANE = pygame.Rect(14, H - 142, W - 28, 128)


class ChartFront(TextFront):
    def __init__(self, *a, **kw):
        TextFront.__init__(self, *a, **kw)
        self.chart = False
        self.pick = None                                   # the world tapped on the chart
        self.chart_buttons = []
        self.tiny = pygame.font.Font(None, 19)

    # ---------------------------------------------------------- the button and the key
    def chart_button(self):
        x = W - 8
        if self.keeper is not None and self.keeper.bar.rects:
            x = self.keeper.bar.rects[0][0].x - 6
        return pygame.Rect(x - 92, 6, 92, 24)

    def key(self, ev):
        if getattr(ev, 'unicode', '').lower() == 'm' and (self.v.get('Map') or self.chart):
            self.chart, self.pick = not self.chart, None
            return
        if self.chart:
            if ev.key == pygame.K_ESCAPE:
                self.chart = False
            return
        return TextFront.key(self, ev)

    def up(self, pos):
        moved = self.drag and self.drag[3]
        if self.chart:
            self.drag = None
            if not moved:
                self.chart_tap(pos)
            return
        if not moved and self.v.get('Map') and self.chart_button().collidepoint(pos):
            self.drag = None
            self.chart, self.pick = True, None
            return
        return TextFront.up(self, pos)

    def motion(self, pos):
        if not self.chart:
            TextFront.motion(self, pos)

    def wheel(self, pos, dy):
        if not self.chart:
            TextFront.wheel(self, pos, dy)

    # ---------------------------------------------------------- the chart
    def places(self, m):
        pad = 40
        sx = (MAP.w - 2 * pad) / float(max(1, m['W'] - 1))
        sy = (MAP.h - 2 * pad) / float(max(1, m['H'] - 1))
        return {s['Id']: (int(MAP.x + pad + s['X'] * sx), int(MAP.y + pad + s['Y'] * sy)) for s in m['Systems']}

    def go_cmd(self, sid):
        return next((o['Cmd'] for o in (self.v.get('Options') or []) if o['Cmd'] == 'go:' + sid), None)

    def board_cmd(self):
        return next((o['Cmd'] for o in (self.v.get('Options') or []) if o['Cmd'] == 'sub:chart'), None)

    def chart_tap(self, pos):
        for r, cmd in self.chart_buttons:
            if r.collidepoint(pos):
                if cmd == '__close':
                    self.chart = False
                elif cmd == '__board':
                    self.do(self.board_cmd())                   # the travel board, and the chart stays open over it
                else:
                    self.chart, self.pick = False, None
                    self.do(cmd)
                return
        m = self.v.get('Map')
        if not m:
            return
        at = self.places(m)
        best = min(m['Systems'], key=lambda s: (at[s['Id']][0] - pos[0]) ** 2 + (at[s['Id']][1] - pos[1]) ** 2)
        x, y = at[best['Id']]
        if (x - pos[0]) ** 2 + (y - pos[1]) ** 2 <= 34 ** 2:   # a finger, not a pin
            self.pick = best['Id']

    def draw_chart(self):
        s, m = self.screen, self.v.get('Map')
        s.fill(BG)
        self.chart_buttons = []
        s.blit(self.big.render('THE TAILINGS', True, GOLD), (14, 10))
        s.blit(self.small.render('Tap a world to read it. M or Close to go back.', True, DIM), (16, 44))
        close = pygame.Rect(W - 110, 8, 96, 34)
        pygame.draw.rect(s, BTN, close, border_radius=8)
        pygame.draw.rect(s, RULE, close, 1, border_radius=8)
        s.blit(self.font.render('Close', True, INK), (close.x + 24, close.y + 9))
        self.chart_buttons.append((close, '__close'))
        pygame.draw.rect(s, PANEL, MAP, border_radius=8)
        pygame.draw.rect(s, RULE, MAP, 1, border_radius=8)
        if not m:
            s.blit(self.font.render('No chart yet: the captain is still being made.', True, DIM), (MAP.x + 20, MAP.y + 20))
            pygame.display.flip()
            return
        at = self.places(m)
        by = dict((x['Id'], x) for x in m['Systems'])
        for a, b in m['Lanes']:
            hot = (by[a]['Here'] and by[b]['Reach'] == 1) or (by[b]['Here'] and by[a]['Reach'] == 1)
            pygame.draw.line(s, GOLD if hot else LANE, at[a], at[b], 2 if hot else 1)
        rt = m.get('Route') or []                                 # the autopilot's course (SF-39)
        for a, b in zip(rt, rt[1:]):
            if a in at and b in at:
                pygame.draw.line(s, CYAN, at[a], at[b], 3)
        for x in m['Systems']:
            px, py = at[x['Id']]
            col = FLAGS.get(x['Faction'], INK)
            r = 8 if x['Seat'] else 6
            if x['Here']:
                pygame.draw.circle(s, GOLD, (px, py), 15, 2)
            if x['Target']:
                pygame.draw.rect(s, GREEN, (px - 13, py - 13, 26, 26), 2)
            elif x.get('Log') and not x['Here']:
                pygame.draw.polygon(s, CYAN, [(px, py - 13), (px + 13, py), (px, py + 13), (px - 13, py)], 1)
            if x['Pattern'] == 'haven':
                pygame.draw.polygon(s, col, [(px, py - 9), (px + 9, py + 7), (px - 9, py + 7)])
            elif x['Pattern']:
                pygame.draw.circle(s, col, (px, py), r)
            else:
                pygame.draw.circle(s, col, (px, py), r, 1)        # no port: an empty ring
            if x['Rivals']:
                tag = self.tiny.render('x%d' % len(x['Rivals']), True, RED)
                s.blit(tag, (px - tag.get_width() // 2, py - 26))      # above the world, clear of its name
            if x['Id'] == self.pick:
                pygame.draw.circle(s, INK, (px, py), 19, 2)
        # names: here, the commission, the log, one span away, the seats, then the rest where they fit
        taken = []
        order = sorted(m['Systems'], key=lambda x: (not x['Here'], not x['Target'], not x.get('Log'), x['Reach'] != 1, not x['Seat'], x['Name']))
        for x in order:
            px, py = at[x['Id']]
            near = x['Here'] or x['Target'] or x.get('Log') or x['Reach'] == 1 or x['Id'] == self.pick
            img = self.tiny.render(x['Name'], True, INK if near else DIM)
            for dx, dy in ((10, -6), (10, 6), (-10 - img.get_width(), -6), (-img.get_width() // 2, 12)):
                box = pygame.Rect(px + dx, py + dy - 8, img.get_width(), img.get_height())
                if MAP.contains(box) and not any(box.colliderect(t) for t in taken):
                    s.blit(img, box.topleft)
                    taken.append(box)
                    break
        self.draw_pane(m, by)
        pygame.display.flip()

    def draw_pane(self, m, by):
        s = self.screen
        pygame.draw.rect(s, PANEL, PANE, border_radius=8)
        pygame.draw.rect(s, RULE, PANE, 1, border_radius=8)
        here = next((x for x in m['Systems'] if x['Here']), None)
        x = by.get(self.pick)
        if x is None:
            key = 'Gold ring: you are here%s. Gold lanes: one span. Green square: your commission. Diamond: your log points there. Empty ring: no port.' % (
                (' (%s)' % here['Name']) if here else '')
            for i, ln in enumerate(self.wrap(key, self.small, PANE.w - 24)[:4]):
                s.blit(self.small.render(ln, True, DIM), (PANE.x + 12, PANE.y + 12 + i * 22))
            return
        s.blit(self.font.render(x['Name'], True, GOLD if x['Here'] else INK), (PANE.x + 12, PANE.y + 10))
        bits = ['%s space' % FLAG_NAMES.get(x['Faction'], x['Faction']), (x['Pattern'] or 'no port'), 'danger %d' % x.get('Danger', 0)]
        if x['Here']:
            bits.append('you are here')
        elif x['Reach']:
            bits.append('%d span%s away' % (x['Reach'], '' if x['Reach'] == 1 else 's'))
        else:
            bits.append('out of reach')
        if x['Target']:
            bits.append('your commission')
        if x['Rivals']:
            bits.append('rivals: ' + ', '.join(x['Rivals']))
        s.blit(self.small.render(' . '.join(bits), True, DIM), (PANE.x + 12, PANE.y + 42))
        go = self.go_cmd(x['Id'])
        if go:
            label = next(o['Text'] for o in self.v['Options'] if o['Cmd'] == go)
            self.pane_button(label, go)
        elif not x['Here'] and x['Reach'] and self.board_cmd():
            self.pane_button('Open the travel board (the Go Long buttons for every world in reach).', '__board')
        elif not x['Here']:
            s.blit(self.small.render('No Go Long for it from this screen.' if x['Reach'] else 'Too far for one jump from here.', True, DIM),
                   (PANE.x + 12, PANE.y + 74))

    def pane_button(self, label, cmd):
        s = self.screen
        ls = self.wrap(label, self.small, PANE.w - 48)[:2]
        b = pygame.Rect(PANE.x + 10, PANE.y + 66, PANE.w - 20, 16 + 22 * len(ls))
        mouse = pygame.mouse.get_pos() if pygame.mouse.get_focused() else (-1, -1)
        pygame.draw.rect(s, BTN_HOT if b.collidepoint(mouse) else BTN, b, border_radius=8)
        pygame.draw.rect(s, GOLD, b, 1, border_radius=8)
        for i, ln in enumerate(ls):
            s.blit(self.small.render(ln, True, INK), (b.x + 12, b.y + 8 + i * 22))
        self.chart_buttons.append((b, cmd))

    # ---------------------------------------------------------- the window
    def draw(self):
        if self.chart:
            return self.draw_chart()
        flip = pygame.display.flip
        pygame.display.flip = lambda *a: None             # draw the text window, then the CHART button over it, then flip once
        try:
            TextFront.draw(self)
        finally:
            pygame.display.flip = flip
        if self.v.get('Map'):
            b = self.chart_button()
            pygame.draw.rect(self.screen, (20, 22, 34), b, border_radius=6)
            pygame.draw.rect(self.screen, GOLD, b, 1, border_radius=6)
            self.screen.blit(self.small.render('Chart (M)', True, GOLD), (b.x + 12, b.y + 5))
        pygame.display.flip()
