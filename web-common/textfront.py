"""A window for a text game that speaks view()/command() (Doc, 12-08; owner 15:42 "make all of them playable via web like 9th").

The game's own engine runs unchanged; this only draws what view() returns and sends what the player taps.
Made for a tablet first: every choice is a big button, both columns scroll by drag, wheel or the arrow buttons,
and nothing needs a keyboard (number keys and Space still work where there is one).
"""
import pygame

W, H = 1024, 720
BG = (10, 12, 20)
PANEL = (18, 22, 34)
RULE = (60, 70, 100)
INK = (232, 236, 244)
DIM = (140, 150, 175)
HOT = (255, 190, 90)
ROLL = (110, 210, 255)
BTN = (30, 38, 60)
BTN_HOT = (60, 70, 110)


class TextFront(object):
    def __init__(self, screen, view, command, name, accent=(255, 190, 90), keeper=None):
        self.screen, self.view_fn, self.command_fn, self.name = screen, view, command, name
        self.keeper = keeper                      # websave.Keeper: saves after every move, and the Save/Load/New bar
        self.accent = accent
        self.font = pygame.font.Font(None, 25)
        self.small = pygame.font.Font(None, 21)
        self.big = pygame.font.Font(None, 34)
        self.v = view()
        self.text_scroll = 0          # lines up from the bottom
        self.opt_scroll = 0           # pixels down
        self.buttons = []
        self.drag = None
        self.text_rect = pygame.Rect(14, 66, 600, H - 80)
        self.opt_rect = pygame.Rect(626, 66, W - 640, H - 80)

    # ---------------------------------------------------------- input
    def do(self, cmd):
        r = self.command_fn(cmd)
        self.v = r if isinstance(r, dict) and 'Options' in r else self.view_fn()
        self.text_scroll, self.opt_scroll = (10 ** 6 if self.v.get('Top') else 0), 0
        if self.keeper:
            self.keeper.moved()

    def refresh(self):
        self.v = self.view_fn()
        self.text_scroll, self.opt_scroll = (10 ** 6 if self.v.get('Top') else 0), 0

    def key(self, ev):
        opts = self.v.get('Options') or []
        hot = (self.v.get('Keys') or {}).get(getattr(ev, 'unicode', '').lower())
        if hot:                                   # a view's own keys: C for the sheet, I for the pack (Ashfall)
            return self.do(hot)
        if ev.key in (pygame.K_SPACE, pygame.K_RETURN, pygame.K_KP_ENTER) and len(opts) == 1:
            return self.do(opts[0]['Cmd'])
        if pygame.K_1 <= ev.key <= pygame.K_9:
            n = ev.key - pygame.K_1
            if n < len(opts):
                self.do(opts[n]['Cmd'])
        elif ev.key == pygame.K_PAGEUP:
            self.text_scroll += 10
        elif ev.key == pygame.K_PAGEDOWN:
            self.text_scroll = max(0, self.text_scroll - 10)

    def down(self, pos):
        self.drag = (pos, self.text_scroll, self.opt_scroll, False)

    def motion(self, pos):
        if not self.drag:
            return
        start, ts, os_, moved = self.drag
        dy = pos[1] - start[1]
        if abs(dy) > 8:
            moved = True
        if self.text_rect.collidepoint(start):
            self.text_scroll = max(0, ts + dy // 22)
        elif self.opt_rect.collidepoint(start):
            self.opt_scroll = max(0, os_ - dy)
        self.drag = (start, ts, os_, moved)

    def up(self, pos):
        moved = self.drag and self.drag[3]
        self.drag = None
        if moved:
            return
        if self.keeper and self.keeper.click(pos):
            return
        for r, cmd in self.buttons:
            if r.collidepoint(pos):
                if cmd == '__tup':
                    self.text_scroll += 8
                elif cmd == '__tdown':
                    self.text_scroll = max(0, self.text_scroll - 8)
                elif cmd == '__oup':
                    self.opt_scroll = max(0, self.opt_scroll - 200)
                elif cmd == '__odown':
                    self.opt_scroll += 200
                else:
                    self.do(cmd)
                return

    def wheel(self, pos, dy):
        if self.text_rect.collidepoint(pos):
            self.text_scroll = max(0, self.text_scroll + dy * 3)
        else:
            self.opt_scroll = max(0, self.opt_scroll - dy * 60)

    # ---------------------------------------------------------- drawing
    def wrap(self, text, font, width):
        out, line = [], ''
        for w in str(text).split(' '):
            t = (line + ' ' + w) if line else w
            if font.size(t)[0] > width and line:
                out.append(line)
                line = w
            else:
                line = t
        out.append(line)
        return out

    def draw(self):
        s, v = self.screen, self.v
        s.fill(BG)
        self.buttons = []
        s.blit(self.big.render(self.name.upper(), True, self.accent), (14, 10))
        title = v.get('Title') or ''
        tx = 16 + self.big.size(self.name.upper())[0] + 16
        while title and self.font.size(title)[0] > W - tx - 330:
            title = title[:-2]
        s.blit(self.font.render(title, True, INK), (tx, 16))
        rib = v.get('Ribbon') or []
        x = 16
        for k, val in rib:
            t = '%s %s' % (k, val)
            s.blit(self.small.render(t, True, DIM), (x, 44))
            x += self.small.size(t)[0] + 18
        # the text, newest at the bottom
        r = self.text_rect
        pygame.draw.rect(s, PANEL, r, border_radius=8)
        pygame.draw.rect(s, RULE, r, 1, border_radius=8)
        pic = v.get('Draw')                       # a view can draw a picture in the text panel instead (Ashfall's map, AF-01)
        if pic:
            clip0 = s.get_clip()
            s.set_clip(r)
            try:
                pic(s, r.inflate(-12, -12), self)
            except Exception as e:                # a picture never takes the game down
                s.blit(self.small.render('(the picture failed: %s)' % e, True, DIM), (r.x + 12, r.y + 12))
            s.set_clip(clip0)
        lines = [] if pic else None
        if lines is None:
            lines = []
        for raw in ([] if pic else (v.get('Text') or [])):
            col = ROLL if str(raw).startswith('[ROLL]') else (self.accent if str(raw).isupper() and len(str(raw)) > 3 else INK)
            for ln in (self.wrap(raw, self.small, r.w - 56) if raw else ['']):
                lines.append((ln, col))
        lh = self.small.get_height() + 3
        fit = (r.h - 20) // lh
        top = max(0, len(lines) - fit - self.text_scroll)
        self.text_scroll = min(self.text_scroll, max(0, len(lines) - fit))
        y = r.y + 10
        for ln, col in lines[top:top + fit]:
            s.blit(self.small.render(ln, True, col), (r.x + 12, y))
            y += lh
        if len(lines) > fit:
            for cmd, label, yy in (('__tup', 'Up', r.y + 6), ('__tdown', 'Down', r.bottom - 46)):
                b = pygame.Rect(r.right - 40, yy, 34, 40)
                pygame.draw.rect(s, BTN, b, border_radius=6)
                s.blit(self.small.render(label, True, DIM), (b.x + 3, b.y + 12))
                self.buttons.append((b, cmd))
        # the choices
        r = self.opt_rect
        pygame.draw.rect(s, PANEL, r, border_radius=8)
        clip = s.get_clip()
        s.set_clip(r)
        mouse = pygame.mouse.get_pos() if pygame.mouse.get_focused() else (-1, -1)
        y = r.y + 8 - self.opt_scroll
        total = 0
        for i, o in enumerate(v.get('Options') or []):
            ls = self.wrap('%d  %s' % (i + 1, o['Text']) if i < 9 else o['Text'], self.small, r.w - 28)
            hgt = 16 + len(ls) * (self.small.get_height() + 2)
            b = pygame.Rect(r.x + 6, y, r.w - 12, hgt)
            hot = b.collidepoint(mouse)
            pygame.draw.rect(s, BTN_HOT if hot else BTN, b, border_radius=8)
            pygame.draw.rect(s, self.accent if hot else RULE, b, 1, border_radius=8)
            yy = y + 8
            for ln in ls:
                s.blit(self.small.render(ln, True, INK), (b.x + 10, yy))
                yy += self.small.get_height() + 2
            if b.bottom > r.y and b.y < r.bottom:
                self.buttons.append((b.clip(r), o['Cmd']))
            y += hgt + 6
            total += hgt + 6
        s.set_clip(clip)
        self.opt_scroll = min(self.opt_scroll, max(0, total - r.h + 16))
        if self.keeper:
            self.keeper.tick()
            self.keeper.bar.draw(s)
        if total > r.h:
            for cmd, label, b in (('__oup', 'Up', pygame.Rect(r.right - 60, r.y - 30, 56, 26)), ('__odown', 'More', pygame.Rect(r.right - 120, r.y - 30, 56, 26))):
                pygame.draw.rect(s, BTN, b, border_radius=6)
                s.blit(self.small.render(label, True, INK), (b.x + 10, b.y + 5))
                self.buttons.append((b, cmd))
        pygame.display.flip()


def handle(front, ev):
    if ev.type == pygame.KEYDOWN:
        front.key(ev)
    elif ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
        front.down(ev.pos)
    elif ev.type == pygame.MOUSEMOTION:
        front.motion(ev.pos)
    elif ev.type == pygame.MOUSEBUTTONUP and ev.button == 1:
        front.up(ev.pos)
    elif ev.type == pygame.MOUSEWHEEL:
        front.wheel(pygame.mouse.get_pos(), ev.y)
