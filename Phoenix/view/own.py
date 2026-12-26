"""The pages of making your own crew (GEM-715, 0.8.2). Draws st['Own'] from phoenix/own.py for view/play.py's window, and listens.

One thing on a page, Back on every page, 'Suggest for me', and a last page that says who you are (after GRINDLINE's nine pages).
A press sends the same commands that own.options(st) lists. What is only this window's (the open box, the score in hand) stays here.
A portrait art/own_<class>.png is used when it is there; until then a figure in the chair's colour, with the sign of its trade.
"""
import math
import os

import pygame

import typeface
from phoenix import dice, flaws, game, moves, own, paths

INK, DIM, CYAN, AMBER, GREEN = (236, 240, 245), (150, 156, 174), (70, 210, 255), (255, 170, 70), (110, 255, 165)
PANEL, RULE, ON, HOT = (15, 14, 24), (74, 70, 98), (52, 34, 12), (44, 26, 56)
HERE = os.path.dirname(os.path.abspath(__file__))
W, H, SIDE = 1024, 720, 250
MARKED = (110, 66, 10)
ROOM = {'where': 'window', 'changed': 'window', 'taught': 'safehouse', 'scores': 'terminal', 'owe': 'terminal', 'skills': 'terminal', 'programs': 'terminal', 'path': 'safehouse', 'flaws': 'window', 'here': 'window', 'last': 'spire'}    # what stands behind a page, dimmed
SHEET = ('where', 'changed', 'taught', 'scores', 'owe', 'skills', 'programs', 'path', 'flaws', 'pockets', 'beside')


class Pages(object):
    def __init__(self, v):
        self.v = v
        self.box = None                                              # what is being typed, while the box is open
        self.marked = False                                          # what stands in the box was suggested or picked: the first letter takes its place
        self.hand = None                                             # the score that waits to be changed over
        self.dice = ''                                               # your own dice, a set at a time
        self.was = None
        self.over = None                                             # the class the pointer is on
        self.tiny = typeface.font(19)
        self.mid = typeface.font(24)
        self.keys = []                                               # what 1, 2, 3 ... press on this page

    # ------------------------------------------------------------------ listening
    def cmd(self, cmd):
        """A press. True when it was only this window's."""
        o = self.v.st.get('Own')
        what, _, arg = cmd.partition(':')
        if cmd == 'own:array':
            self.dice = ''                                           # 0.9.4: the die typed before stayed on the table under the array
        if what != 'ownv':
            if self.box is not None and not cmd.startswith('own:text'):
                self.close(cmd not in ('own:back', 'own:suggest', 'own:all', 'own:name'))
                if cmd == 'own:next' and o and not own.done(o):      # what was typed is not enough, or is somebody's name
                    return True
            return False
        if arg == 'box':
            self.open()
        elif arg.startswith('score|'):
            k = arg[6:]
            if self.hand is None:
                self.hand = k
            else:
                a, self.hand = self.hand, None
                if a != k:
                    self.v.do('own:swap|%s|%s' % (a, k))
        elif arg.startswith('die|'):
            self.die(arg[4:])
        elif arg == 'undie':
            self.undie()
        return True

    def open(self):
        if self.box is None:
            o = self.v.st['Own']
            self.box = self.said()
            self.marked = self.box in own.picks(o) or (o['Page'] == 'here' and self.box in own.words()['names'])

    def close(self, keep=True):
        """The box is shut; what was in it is said, unless it was given up."""
        t, self.box = self.box, None
        o = self.v.st.get('Own')
        if keep and t is not None and o and o['Page'] in own.TEXTS and own.clean(t):
            self.v.really('own:text|%s|%s' % (own.TEXTS[o['Page']], t))

    def said(self):
        o = self.v.st['Own']
        r = own.person(o)
        return (o['Why'] if o['Page'] == 'last' else (r or {}).get(own.TEXTS.get(o['Page'], ''), '')) or ''

    def die(self, n):
        o = self.v.st['Own']
        if len(own.person(o).get('Dice') or []) < 6:
            self.dice += n
            if len(self.dice) == 4:
                t, self.dice = self.dice, ''
                self.v.do('own:typed|' + t)

    def undie(self):
        """One die back; and when the hand is empty, the last set comes back to it without its last die."""
        r = own.person(self.v.st['Own'])
        if self.dice:
            self.dice = self.dice[:-1]
        elif r.get('Dice'):
            t = ''.join(str(n) for n in r['Dice'][-1][:3])
            self.v.do('own:untyped')
            self.dice = t

    def key(self, ev):
        """True when the key was for this page."""
        st, v = self.v.st, self.v
        if st['Screen'] == 'crew':
            if ev.key == pygame.K_BACKSPACE:
                v.do('go:dice')
                return True
            return False
        o = st['Own']
        if self.box is not None:
            if ev.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_TAB):
                self.close()
            elif ev.key == pygame.K_BACKSPACE:
                self.box, self.marked = '' if self.marked else self.box[:-1], False
            elif ev.unicode and ev.unicode.isprintable() and (self.marked or len(self.box) < own.LONG.get(own.TEXTS.get(o['Page']), 70)):
                self.box, self.marked = ('' if self.marked else self.box) + ev.unicode, False
            return True
        if ev.key == pygame.K_TAB and o['Page'] in own.TEXTS:
            self.open()
        elif o['Page'] == 'here' and not own.person(o)['Name'] and ev.unicode and ev.unicode.isalpha():      # 0.9.4: the box is lit and waits for a name. A letter is its first letter
            self.open()
            self.box, self.marked = ev.unicode, False
        elif ev.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
            if own.done(o):
                v.do('own:next')
        elif ev.key == pygame.K_BACKSPACE:
            if o['Page'] == 'scores' and st['OwnDice'] and (self.dice or own.person(o).get('Dice')):
                self.undie()
            else:
                v.do('own:back')
        elif ev.key == pygame.K_s:
            v.do('own:suggest')
        elif ev.key == pygame.K_r and own.person(o) and o['Page'] != 'here':
            v.do('own:all')
        elif o['Page'] == 'scores' and st['OwnDice'] and ev.unicode and ev.unicode in '123456':
            self.die(ev.unicode)
        elif ev.unicode and ev.unicode in '1234567890':
            n = (int(ev.unicode) - 1) % 10
            if n < len(self.keys):
                v.do(self.keys[n])
        else:
            return ev.key in (pygame.K_l,)                           # there is no log here yet
        return True

    # ------------------------------------------------------------------ drawing
    def wrap(self, t, f, w):
        return self.v.wrap(t, f, w)

    def words(self, t, f, col, x, y, w, gap=2):
        for ln in self.wrap(t, f, w):
            self.v.screen.blit(f.render(ln, True, col), (x, y))
            y += f.get_height() + gap
        return y

    def card(self, r, title, lines, cmd, on=False, shut=False, n=None, f=None, gap=1):
        """lines: [(words, colour)]. A card is chosen when its edge is amber and it has its mark: never by colour alone."""
        s, v = self.v.screen, self.v
        r = pygame.Rect(r)
        hot = not shut and r.collidepoint(self.mouse)
        pygame.draw.rect(s, ON if on else HOT if hot else PANEL, r, border_radius=8)
        pygame.draw.rect(s, AMBER if on else INK if hot else RULE, r, 2 if on else 1, border_radius=8)
        x = r.x + 10
        if n is not None and not shut:
            s.blit(self.tiny.render(str(n), True, DIM), (r.right - 14, r.y + 5))
        if on:
            c = (r.right - 28 if n is not None else r.right - 16, r.y + 13)
            pygame.draw.lines(s, AMBER, False, [(c[0] - 6, c[1]), (c[0] - 2, c[1] + 4), (c[0] + 5, c[1] - 5)], 3)
        y = r.y + 8
        if title:
            s.blit(self.mid.render(title, True, DIM if shut else INK), (x, y))
            y += 22
        for t, col in lines:
            y = self.words(t, f or self.tiny, DIM if shut else col, x, y, r.w - 20, 1) + 2 * gap
        if not shut:
            v.buttons.append((r, cmd))
        return hot

    def small_card(self, r, t, cmd, on=False, shut=False, f=None, mid=False):
        s = self.v.screen
        r = pygame.Rect(r)
        f = f or self.v.small
        if f.size(t)[0] > r.w - 18:
            f = self.tiny
        ls = self.wrap(t, f, r.w - 18)
        hot = not shut and r.collidepoint(self.mouse)
        pygame.draw.rect(s, ON if on else HOT if hot else PANEL, r, border_radius=6)
        pygame.draw.rect(s, AMBER if on else INK if hot else RULE, r, 2 if on else 1, border_radius=6)
        y = r.centery - len(ls) * f.get_height() // 2 - (len(ls) > 1)
        for ln in ls:
            p = f.render(ln, True, DIM if shut else INK)
            s.blit(p, (r.centerx - p.get_width() // 2 if mid else r.x + 9, y))
            y += f.get_height()
        if not shut:
            self.v.buttons.append((r, cmd))

    def typed(self, x, y, w, prompt, name, value, picks, cols, rows=28):
        """The question, a box to type in, and the sentences to pick from."""
        s, W_ = self.v.screen, own.words()
        s.blit(self.v.small.render(prompt, True, AMBER), (x, y))
        s.blit(self.tiny.render(W_['on_every_page']['type_or'], True, DIM), (x + self.v.small.size(prompt)[0] + 14, y + 1))
        r = pygame.Rect(x, y + 20, w, 30)
        pygame.draw.rect(s, (8, 8, 14), r, border_radius=5)
        pygame.draw.rect(s, AMBER if self.box is not None else RULE, r, 2 if self.box is not None else 1, border_radius=5)
        t = self.box if self.box is not None else value
        p = self.mid.render(t + ('_' if self.box is not None and int(self.v.t * 2) % 2 == 0 else ''), True, INK)
        s.set_clip(r.inflate(-12, 0))
        if self.box and self.marked:
            pygame.draw.rect(s, MARKED, (r.x + 6, r.y + 5, self.mid.size(t)[0] + 6, r.h - 10))
        s.blit(p, (min(r.x + 9, r.right - 14 - p.get_width()), r.y + 7))
        s.set_clip(None)
        self.v.buttons.append((r, 'ownv:box'))
        y += 56
        cw = (w - 8 * (cols - 1)) // cols
        for i, q in enumerate(picks):
            self.small_card((x + (i % cols) * (cw + 8), y + (i // cols) * (rows + 5), cw, rows), q, 'own:text|%s|%s' % (name, q), on=value == q)
        return y + -(-len(picks) // cols) * (rows + 5)

    def draw(self):
        v, s, st = self.v, self.v.screen, self.v.st
        self.mouse = pygame.mouse.get_pos() if pygame.mouse.get_focused() else (-1, -1)
        W_ = own.words()
        o = st.get('Own')
        page = 'doors' if st['Screen'] == 'crew' else o['Page']
        main = W - SIDE
        body = pygame.Rect(16, 64, main - 32, 582)
        pygame.draw.rect(s, (11, 11, 16), body, border_radius=8)
        pic = v.look_pic(ROOM.get(page, 'safehouse'), body.size) or v.look_pic('spire', body.size)
        if pic is not None:
            d = pic.copy()
            d.set_alpha(46)
            s.blit(d, body.topleft)
        pygame.draw.rect(s, RULE, body, 1, border_radius=8)
        x, y, w = body.x + 16, body.y + 12, body.w - 32
        me = (page, o['Who'] if o else 0)
        if me != self.was:
            self.was, self.box, self.hand, self.dice = me, None, None, ''
        self.keys = []
        r = own.person(o) if o else None
        six = W_['six'][own.SIX[page]] if page in own.SIX else None
        D = W_['two_doors']
        title = {'doors': D['title'], 'many': D['how_many']['title'], 'chairs': D['which_chair'], 'scores': W_['scores']['title'],
                 'skills': W_['More']['skills']['title'], 'programs': W_['More']['programs']['title'], 'path': W_['More']['path']['title'], 'flaws': W_['More']['flaws']['title'], 'here': W_['here_you_are']['title'], 'last': W_['last']['title']}.get(page) or six['title']
        s.blit(v.big.render(title, True, INK), (x, y))
        if page in own.PAGES:                                        # how far along
            mine = own.pages(r) if page in own.pages(r) else own.PAGES
            i = mine.index(page)
            for k in range(len(mine)):
                c = (body.right - 20 - (len(mine) - 1 - k) * 15, y + 14)
                pygame.draw.circle(s, AMBER if k <= i else RULE, c, 5, 0 if k <= i else 1)
            if o['N'] > 1:
                t = v.small.render(W_['on_every_page']['who'].format(k=o['Who'] + 1, n=o['N']), True, AMBER)
                s.blit(t, (body.right - 24 - len(mine) * 15 - t.get_width(), y + 7))
        y += 36
        ask = {'many': D['how_many']['text'], 'scores': W_['scores']['text'], 'skills': W_['More']['skills']['ask'], 'programs': W_['More']['programs']['ask'], 'path': W_['More']['path']['ask'], 'flaws': W_['More']['flaws']['ask'], 'doors': W_['More']['doors_ask'],
               'chairs': W_['More']['chair_text'], 'last': W_['last']['ask'], 'here': ''}.get(page)
        ask = six['ask'].replace('{other}', self.other(o)) if six else ask
        if ask:
            y = self.words(ask, self.v.font, INK, x, y, w) + 8
        getattr(self, 'p_' + page)(x, y, w, o, r, W_)
        self.nav(o, page, W_, six)
        self.side(o)

    def other(self, o):
        return own.beside(o) or own.words()['More']['someone']

    def nav(self, o, page, W_, six):
        """Back, the two suggestions, and the way on. The way on says where it goes, or what it still waits for."""
        s, E = self.v.screen, W_['on_every_page']
        y, h = 656, 44
        self.small_card((16, y, 84, h), E['back'], 'go:dice' if page == 'doors' else 'own:back', mid=True)
        if page == 'doors':
            return
        if page != 'here':
            self.small_card((108, y, 128, h), E['suggest'], 'own:suggest', mid=True)
        if page in own.PAGES[:-1]:
            self.small_card((244, y, 138, h), E['suggest_all'], 'own:all', mid=True)
        ok = own.done(o)
        if self.box is not None and own.clean(self.box) and page in own.TEXTS:     # 0.9.4: what stands in the box counts for the button too: a press says it
            k, t = own.TEXTS[page], own.clean(self.box)
            ok = own.done(dict(o, Why=t) if page == 'last' else dict(o, People=dict(o['People'], **{str(o['Who']): dict(own.person(o), **{k: t})})))
        i = own.PAGES.index(page) if page in own.PAGES else None
        if page == 'last':
            t = W_['last']['button']
        elif page == 'here':
            t = W_['here_you_are']['next_one'] if own.onward(o) is not None else 'Next: ' + W_['last']['title'].lower()
        elif i is None:
            t = 'Next'
        elif o['Fix'] and all(own.done(o, x) for x in own.PAGES[:-1]):
            t = 'Next: here you are'
        else:
            t = {'taught': 'Next: what you are made of', 'scores': 'Next: what you owe', 'owe': 'Next: what you are good at', 'skills': W_['More']['programs']['before'] if 'programs' in own.pages(own.person(o)) else W_['More']['path']['before'],
                 'programs': W_['More']['path']['before'], 'path': W_['More']['flaws']['before'], 'flaws': W_['More']['skills']['next']}.get(page) or six['next']
        r = pygame.Rect(W - SIDE - 16 - 300, y, 300, h)
        if ok:
            hot = r.collidepoint(self.mouse)
            pygame.draw.rect(s, AMBER if not hot else (255, 200, 120), r, border_radius=8)
            p = self.mid.render(t, True, (20, 14, 6))
            s.blit(p, (r.centerx - p.get_width() // 2, r.centery - p.get_height() // 2))
            self.v.buttons.append((r, 'own:next'))
        else:
            pygame.draw.rect(s, RULE, r, 1, border_radius=8)
            p = self.v.small.render(self.waits(o, page, W_), True, INK)
            s.blit(p, (r.centerx - p.get_width() // 2, r.centery - p.get_height() // 2))

    def waits(self, o, page, W_):
        """What the page still wants, in its own words where it has two questions."""
        r = own.person(o)
        if page == 'chairs':
            return W_['More']['chair_left'].format(n=o['N'] - len(o['Chairs']))
        if page == 'here':
            return W_['here_you_are']['name']['prompt']
        if page == 'skills':
            a, b = own.needs(r)
            return '%d more' % (a + b) if a + b else 'One of the three below'
        if page == 'programs':
            return '%d more' % (moves.known(3) - len(r.get('Programs') or ()))
        if page == 'scores' and self.v.st['OwnDice'] and r.get('Dice'):
            return '%d of 6 rolled' % len(r['Dice'])
        two = {'where': ('Origin', 'saw'), 'changed': ('Affinity', 'feels'), 'taught': ('Class', 'teacher'), 'owe': ('Power', 'owe')}.get(page)
        if two and r.get(two[0]):
            six = W_['six'][own.SIX[page]]
            if page == 'taught' and r.get('Teacher'):
                return 'Alive, dead or missing?'
            return six[two[1]]['prompt'] if self.v.small.size(six[two[1]]['prompt'])[0] < 280 else 'One more, below'
        return W_['on_every_page']['why_closed']

    # ------------------------------------------------------------------ the pages
    def p_doors(self, x, y, w, o, r, W_):
        D = W_['two_doors']
        half = (w - 14) // 2
        a, b = pygame.Rect(x, y + 6, half, 400), pygame.Rect(x + half + 14, y + 6, half, 400)
        self.keys = ['crew:iconic', 'crew:own']
        self.card(a, D['ready']['name'], [(D['ready']['text'], INK)], 'crew:iconic', n=1)
        for i, h in enumerate(game.data('iconics')['Crew']):
            yy = a.y + 88 + i * 76
            self.v.screen.blit(self.v.portrait(h, 66), (a.x + 12, yy))
            self.v.screen.blit(self.v.small.render(h['Name'], True, self.v.CREW_KEY[h['Name']]), (a.x + 88, yy + 4))
            self.words(h['Line'].split(' (')[0].rstrip('0123456789 ') + '. ' + h['Line'].split('). ')[1], self.tiny, INK, a.x + 88, yy + 24, a.w - 98)
        self.card(b, D['own']['name'], [(D['own']['text'], INK)], 'crew:own', n=2)
        for i, (c, who, hue) in enumerate((('Riftwalker', 'Synthetic', 'violet'), ('Null-Tech', 'Vaultborn', 'gold'), ('Technowarlock', 'Riftborn', 'coral'), ('Breach Medic', 'Lazarus-born', 'sky'))):
            yy = b.y + 88 + i * 76
            self.v.screen.blit(face({'Origin': who, 'Hue': hue}, 66), (b.x + 12, yy))
            self.v.screen.blit(self.v.small.render(c, True, INK), (b.x + 88, yy + 4))
            self.words(W_['six'][2]['classes'][c], self.tiny, INK, b.x + 88, yy + 24, b.w - 98)

    def p_many(self, x, y, w, o, r, W_):
        cw = (w - 3 * 12) // 4
        for i, b in enumerate(W_['two_doors']['how_many']['buttons']):
            c = pygame.Rect(x + i * (cw + 12), y + 10, cw, 190)
            self.keys.append('own:n|%d' % (i + 1))
            self.card(c, b, [], self.keys[-1], on=o['N'] == i + 1, n=i + 1)
            for k in range(4):
                mine = k <= i
                p = face({'Hue': own.SEAT[k]}, 58) if mine else self.v.portrait(game.data('iconics')['Crew'][k], 58)
                self.v.screen.blit(p, (c.x + 20 + (k % 2) * 68, c.y + 42 + (k // 2) * 68))
                if mine:
                    pygame.draw.rect(self.v.screen, AMBER, (c.x + 19 + (k % 2) * 68, c.y + 41 + (k // 2) * 68, 60, 60), 2)

    def p_chairs(self, x, y, w, o, r, W_):
        cw = (w - 3 * 12) // 4
        for i, h in enumerate(game.data('iconics')['Crew']):
            c = pygame.Rect(x + i * (cw + 12), y + 10, cw, 262)
            self.keys.append('own:chair|%d' % i)
            on = i in o['Chairs']
            self.card(c, h['Name'].split()[0], [], self.keys[-1], on=on, n=i + 1, shut=not on and o['N'] > 1 and len(o['Chairs']) >= o['N'])
            p = self.v.portrait(h, 132)
            if on:
                p = p.copy()
                p.set_alpha(60)
            self.v.screen.blit(p, (c.x + (c.w - 132) // 2, c.y + 34))
            self.words(h['Line'].split(' (')[0].rstrip('0123456789 ') + '.', self.tiny, INK, c.x + 12, c.y + 176, c.w - 24)
            if on:
                self.words('Yours', self.mid, AMBER, c.x + 12, c.y + 216, c.w - 24)

    def p_where(self, x, y, w, o, r, W_):
        six, gives = W_['six'][0], W_['More']['origin_gives']
        cw, ch = (w - 2 * 10) // 3, 122
        for i, k in enumerate(own.ORIGINS):
            self.keys.append('own:pick|Origin|' + k)
            self.card((x + (i % 3) * (cw + 10), y + (i // 3) * (ch + 8), cw, ch), own.shown(k), [(six['origins'][k], INK), (gives[k], CYAN)], self.keys[-1], on=r.get('Origin') == k, n=i + 1)
        self.typed(x, y + 2 * (ch + 8) + 6, w, six['saw']['prompt'], 'Saw', r.get('Saw') or '', six['saw']['picks'], 2, 30)

    def p_changed(self, x, y, w, o, r, W_):
        six, gives = W_['six'][1], W_['More']['affinity_gives']
        cw = (w - 2 * 10) // 3
        for i, k in enumerate(own.AFFINITY):
            can = k in own.CAN[r['Origin']]
            self.keys.append('own:pick|Affinity|' + k if can else 'noop')
            self.card((x + i * (cw + 10), y, cw, 100), k, [(six['affinity'][k], INK), (gives[k], CYAN)] if can else [(six['shut'].format(origin=article(own.shown(r['Origin']))), INK)],
                      self.keys[-1], on=r.get('Affinity') == k, shut=not can, n=i + 1)
        y = self.typed(x, y + 122, w, six['feels']['prompt'], 'Feels', r.get('Feels') or '', six['feels']['picks'], 2, 34)
        self.words(W_['More']['breach_points'], self.v.small, INK, x, y + 14, w)

    def p_taught(self, x, y, w, o, r, W_):
        six = W_['six'][2]
        cw, ch = (w - 3 * 8) // 4, 92
        show = r.get('Class')
        for i, k in enumerate(own.CLASSES):
            self.keys.append('own:pick|Class|' + k)
            if self.card((x + (i % 4) * (cw + 8), y + (i // 4) * (ch + 7), cw, ch), k, [(six['classes'][k], INK)], self.keys[-1], on=r.get('Class') == k, n=i + 1):
                show = k
        y += 2 * (ch + 7) + 2
        if show:
            c = own.CLASSES[show]
            t = '%s. %s' % (show, W_['More']['facts'].format(key=' or '.join(own.AB_NAME[k] for k in c['key']), die=c['die']))
            self.words(t, self.v.small, AMBER, x, y, w)
            self.words(W_['More']['fight'][show], self.v.small, INK, x, y + 19, w)
        y = self.typed(x, y + 58, w, six['teacher']['prompt'], 'Teacher', r.get('Teacher') or '', six['teacher']['picks'], 3, 27) + 4
        for i, k in enumerate(six['teacher']['fate']):
            self.small_card((x + i * 104, y, 96, 30), k, 'own:pick|Fate|' + k, on=r.get('Fate') == k, mid=True)
        if r.get('Fate'):
            self.words(six['teacher']['fate_after'][r['Fate']], self.v.small, INK, x + 326, y + 8, w - 326)

    def p_scores(self, x, y, w, o, r, W_):
        S, M, st, s = W_['scores'], W_['More'], self.v.st, self.v.screen
        half = (w - 12) // 2
        rolls = r.get('Dice') or []
        mine = st['OwnDice'] and len(rolls) < 6
        self.keys = ['own:array']
        self.card((x, y, half, 78), S['array']['name'], [(S['array']['text'], INK)], 'own:array', on=r.get('How') == 'array' and bool(r.get('Scores')), n=None if mine else 1)     # 0.9.4: while you type your dice, 1 is a die
        c = pygame.Rect(x + half + 12, y, half, 78)
        if mine:
            self.card(c, S['roll']['name'], [(S['own_dice'], INK)], 'noop')
        else:
            self.keys.append('own:mine' if rolls else 'own:roll')
            self.card(c, S['roll']['name'], [(S['roll']['text'], INK)], self.keys[-1], on=r.get('How') == 'roll' and bool(r.get('Scores')), n=2)
        y += 86
        if rolls or mine:                                            # every die is shown, and the one that went
            cw = (w - 5 * 8) // 6
            for i in range(6):
                q = pygame.Rect(x + i * (cw + 8), y, cw, 58)
                pygame.draw.rect(s, PANEL, q, border_radius=6)
                pygame.draw.rect(s, AMBER if mine and i == len(rolls) else RULE, q, 1, border_radius=6)
                four = rolls[i] if i < len(rolls) else [int(ch) for ch in self.dice] if i == len(rolls) else []
                low = four.index(min(four)) if len(four) == 4 else -1
                for k in range(4):
                    b = pygame.Rect(q.x + 7 + k * 25, q.y + 6, 22, 22)
                    pygame.draw.rect(s, RULE if k == low else INK if k < len(four) else (40, 38, 54), b, 0 if k < len(four) and k != low else 1, border_radius=4)
                    if k < len(four):
                        t = self.v.small.render(str(four[k]), True, DIM if k == low else (14, 12, 20))
                        s.blit(t, (b.centerx - t.get_width() // 2, b.centery - t.get_height() // 2 + 1))
                if len(four) == 4:
                    s.blit(self.mid.render(str(own.rolled(four)), True, INK), (q.x + 8, q.y + 34))
            y += 66
        if mine:
            for n in range(1, 7):
                self.small_card((x + (n - 1) * 54, y, 46, 40), str(n), 'ownv:die|%d' % n, mid=True, f=self.v.font)
        if st['OwnDice'] and (self.dice or rolls):
            self.small_card((x + (6 * 54 + 8 if mine else 0), y, 124, 40 if mine else 26), 'Take one back', 'ownv:undie', mid=True)
        if mine or (st['OwnDice'] and rolls):
            y += 52 if mine else 36
        if not r.get('Scores'):
            return
        ab, _ = own.abilities(r)
        cl = own.CLASSES[r['Class']]
        s.blit(self.v.small.render(M['swap'], True, AMBER), (x, y))
        t = self.v.small.render('%s works by %s.' % (article(r['Class'], True), ' or '.join(own.AB_NAME[k] for k in cl['key'])), True, INK)
        s.blit(t, (x + w - t.get_width(), y))
        y += 22
        cw = (w - 5 * 8) // 6
        for i, k in enumerate(own.AB):
            q = pygame.Rect(x + i * (cw + 8), y, cw, 104)
            on = self.hand == k
            hot = q.collidepoint(self.mouse)
            pygame.draw.rect(s, ON if on else HOT if hot else PANEL, q, border_radius=8)
            pygame.draw.rect(s, AMBER if on else INK if hot else RULE, q, 2 if on else 1, border_radius=8)
            s.blit(self.tiny.render(own.AB_NAME[k], True, AMBER if k in cl['key'] else INK), (q.x + 9, q.y + 8))
            t = self.v.huge.render(str(ab[k]), True, INK)
            s.blit(t, (q.x + 9, q.y + 28))
            s.blit(self.v.font.render(dice.signed(dice.mod(ab[k])), True, CYAN), (q.x + 18 + t.get_width(), q.y + 40))
            up = 2 if r['Plus2'] == k else 1 if r['Plus1'] == k else 0
            if up:
                s.blit(self.tiny.render('%d and %d more' % (r['Scores'][k], up), True, INK), (q.x + 9, q.y + 80))
            self.v.buttons.append((q, 'ownv:score|' + k))
        y += 114
        y = self.words(M['shape'], self.v.small, INK, x, y, w) + 4
        for n, me in (('2', 'Plus2'), ('1', 'Plus1')):
            for i, k in enumerate(own.AB):
                self.small_card((x + i * (cw + 8), y, cw, 26), '%s more' % n, 'own:plus|%s|%s' % (n, k), on=r[me] == k, mid=True, f=self.tiny)
            y += 31

    def p_owe(self, x, y, w, o, r, W_):
        six = W_['six'][3]
        cw, ch = (w - 2 * 10) // 3, 100
        for i, k in enumerate(own.POWERS):
            self.keys.append('own:pick|Power|' + k)
            self.card((x + (i % 3) * (cw + 10), y + (i // 3) * (ch + 8), cw, ch), k, [(six['powers'][k], INK), (W_['More']['power_gives'].format(skill=own.POWERS[k]), CYAN)],
                      self.keys[-1], on=r.get('Power') == k, n=i + 1)
        self.typed(x, y + 2 * (ch + 8) + 8, w, six['owe']['prompt'], 'Owe', r.get('Owe') or '', six['owe']['picks'], 2, 34)

    def p_skills(self, x, y, w, o, r, W_):
        M, s = W_['More']['skills'], self.v.screen
        cl = own.CLASSES[r['Class']]
        have = own.granted(r)
        n, any_ = own.needs(r)
        t = M['text'].format(n=n + len(r['Skills']), **{'class': r['Class']})
        if r['Origin'] in own.FREE:
            t = t.rstrip('.') + M['edge'] + ' ' + M['free'].format(origin={'Human': 'you are quick to learn', 'Lazarus-born': "your original's"}[r['Origin']])
        if r['Class'] == 'Vaultbreaker':
            t += ' ' + M['first']
        y = self.words(t, self.v.small, AMBER, x, y - 2, w) + 6
        full = own.sheet(dict(r, Name=r['Name'] or 'x', Skills=list(r['Skills'])))
        groups = [('Body', ('Athletics', 'Acrobatics', 'Sleight of Hand', 'Stealth')), ('Head', ('Breachlore', 'History', 'Investigation', 'Metasphere', 'Nature', 'Religion', 'Tech', 'Vaultlore')),
                  ('Eye', ('Animal Handling', 'Insight', 'Medicine', 'Perception', 'Survival')), ('Voice', ('Deception', 'Intimidation', 'Performance', 'Persuasion'))]
        cw = (w - 3 * 10) // 4
        ab, _ = own.abilities(r)
        look = r['Skills'][-1] if r['Skills'] else None              # 0.9.4: what a skill is for, in this game. The one under the mouse, or the one just picked
        for g, (name, sks) in enumerate(groups):
            gx = x + g * (cw + 10)
            s.blit(self.v.small.render(name, True, DIM), (gx + 2, y))
            for i, k in enumerate(sks):
                q = pygame.Rect(gx, y + 20 + i * 36, cw, 32)
                picked, got, can = k in r['Skills'] or k == r.get('Free'), k in have, own.can_skill(r, k)
                best = r['Class'] == 'Vaultbreaker' and r['Skills'][:1] == [k]
                hot = can and q.collidepoint(self.mouse)
                look = k if q.collidepoint(self.mouse) else look
                pygame.draw.rect(s, ON if picked else HOT if hot else PANEL, q, border_radius=6)
                pygame.draw.rect(s, AMBER if picked else CYAN if got else INK if hot else RULE, q, 2 if picked else 1, border_radius=6)
                if r['Origin'] in own.FREE and k in cl['skills'] and not got:       # 0.9.4: with one of any kind to pick, nothing said which were the class's
                    pygame.draw.line(s, AMBER, (q.x + 1, q.y + 7), (q.x + 1, q.bottom - 8), 3)
                b = full['skills'].get(k, dice.mod(ab[own.SKILLS[k]]))
                lit = picked or got or can
                s.blit(self.v.small.render(k, True, INK if lit else DIM), (q.x + 8, q.y + 9))
                p = self.v.small.render(dice.signed(b), True, (AMBER if picked else CYAN if got else INK) if lit else DIM)
                s.blit(p, (q.right - 9 - p.get_width(), q.y + 9))
                if best:
                    s.blit(self.tiny.render('best', True, AMBER), (q.right - 62, q.y + 10))
                if can:
                    self.v.buttons.append((q, 'own:skill|' + k))
        if have:
            t = '%s: %s.' % (M['have'], ', '.join(have))
            self.words(t, self.v.small, CYAN, x + cw + 10, y + 316, w - cw - 10)
        yy = y + (446 if r['Origin'] == 'Human' else 352)
        if look:
            what, often = M['what'][look]
            s.blit(self.v.small.render(look + '.', True, AMBER), (x, yy))
            self.words('%s %s' % (what, M['often'][often]), self.v.small, INK, x + self.v.small.size(look + '.')[0] + 8, yy, w - self.v.small.size(look + '.')[0] - 8)
        else:
            s.blit(self.v.small.render(M['point'], True, DIM), (x, yy))
        if r['Origin'] == 'Human':
            y += 344
            s.blit(self.v.small.render(M['trait'], True, AMBER), (x, y))
            tw = (w - 2 * 10) // 3
            for i, k in enumerate(own.TRAITS):
                say, gives = W_['More']['traits'][k]
                self.card((x + i * (tw + 10), y + 20, tw, 78), k, [(say, INK), (gives, CYAN)], 'own:pick|Trait|' + k, on=r.get('Trait') == k)

    def p_programs(self, x, y, w, o, r, W_):
        """0.9.5: a Technomancer's first three."""
        P, had = W_['More']['programs'], r.get('Programs') or []
        y = self.words(P['text'], self.v.small, AMBER, x, y - 2, w) + 8
        cw, ch = (w - 3 * 10) // 4, 176
        full = own.done(o)
        for i, k in enumerate(moves.PROGRAMS):
            self.keys.append('own:prog|' + k)
            say, does = P['what'][k]
            self.card((x + (i % 4) * (cw + 10), y + (i // 4) * (ch + 10), cw, ch), k, [(say, INK), (does, CYAN)], self.keys[-1], on=k in had, shut=full and k not in had, n=i + 1)

    def p_path(self, x, y, w, o, r, W_):
        """0.10.0: one of two, for good. What it does now is lit; what it will do says from which level."""
        P, c = W_['More']['path'], r['Class']
        y = self.words(P['text'], self.v.small, AMBER, x, y - 2, w) + 8
        cw = (w - 14) // 2
        for i, k in enumerate(paths.PATHS[c]):
            self.keys.append('own:pick|Path|' + k)
            what = paths.WORDS[c, k]
            self.card((x + i * (cw + 14), y, cw, 236), k, [(what[0], INK), ('Now: ' + what[1], CYAN), ('At level 6: ' + what[2], INK), ('At level 10: ' + what[3], INK)], self.keys[-1], on=r.get('Path') == k, n=i + 1, f=self.v.small, gap=5)
        self.words(P['seven'].format(name=paths.SEVEN[c][0], what=paths.SEVEN[c][1]), self.v.small, INK, x, y + 248, w)

    def p_flaws(self, x, y, w, o, r, W_):
        """0.10.0: one, two or none. Ten cards and a way to say no."""
        P, had = W_['More']['flaws'], r.get('Flaws')
        y = self.words(P['text'], self.v.small, AMBER, x, y - 2, w) + 8
        ch = (598 - y) // 5 - 6
        cw = (w - 10) // 2
        for i, k in enumerate(flaws.FLAWS):
            self.keys.append('own:flaw|' + k)
            say, costs = flaws.FLAWS[k]
            if self.v.st.get('Style') == 'master':
                costs = dice.plain(costs)                              # DCs are never shown
            self.card((x + (i % 2) * (cw + 10), y + (i // 2) * (ch + 6), cw, ch), k, [(say, INK), (costs, CYAN)], self.keys[-1], on=k in (had or ()), n=(i + 1) % 10)
        self.keys.append('own:flaw|none')
        self.small_card((x, y + 5 * (ch + 6), w, 34), P['none'], 'own:flaw|none', on=had == [], mid=True)

    def p_pockets(self, x, y, w, o, r, W_):
        six = W_['six'][4]
        self.typed(x, y + 6, w, six['thing']['prompt'], 'Thing', r.get('Thing') or '', six['thing']['picks'], 2, 44)

    def p_beside(self, x, y, w, o, r, W_):
        six = W_['six'][5]
        k = (o['Chairs'][o['Who']] + 1) % 4
        self.v.screen.blit(self.chair_pic(o, k, 150), (x, y + 6))
        pygame.draw.rect(self.v.screen, RULE, (x, y + 6, 150, 150), 1)
        self.words(self.other(o), self.v.small, INK, x, y + 164, 150)
        self.typed(x + 170, y, w - 170, six['bond']['prompt'], 'Bond', r.get('Bond') or '', own.picks(o), 1, 34)

    def p_here(self, x, y, w, o, r, W_):
        Hh, s, v = W_['here_you_are'], self.v.screen, self.v
        s.blit(face(r, 190), (x, y))
        pygame.draw.rect(s, own.HUES[own.hue(r)], (x, y, 190, 190), 2)
        rx, rw = x + 208, w - 208
        q = pygame.Rect(rx, y + 20, rw - 132, 34)
        s.blit(v.small.render(Hh['name']['prompt'], True, AMBER), (rx, y))
        pygame.draw.rect(s, (8, 8, 14), q, border_radius=5)
        pygame.draw.rect(s, AMBER if self.box is not None or not r['Name'] else RULE, q, 2 if self.box is not None else 1, border_radius=5)
        t = self.box if self.box is not None else r['Name']
        if self.box and self.marked:
            pygame.draw.rect(s, MARKED, (q.x + 7, q.y + 5, v.font.size(t)[0] + 6, q.h - 10))
        s.blit(v.font.render(t + ('_' if self.box is not None and int(v.t * 2) % 2 == 0 else ''), True, INK), (q.x + 10, q.y + 8))
        v.buttons.append((q, 'ownv:box'))
        self.small_card((q.right + 8, q.y, 124, 34), Hh['name']['roll'], 'own:name', mid=True)
        yy = q.bottom + 8
        if own.clash(o, dict(r, Name=own.clean(t))):
            yy = self.words(W_['clash'].format(name=own.first(own.clean(t))), v.small, AMBER, rx, yy, rw) + 4
        yy = self.words(own.line(dict(r, Name=own.clean(t) or r['Name'])), v.font, INK, rx, yy, rw, 3)
        h = own.hero(dict(r, Name=r['Name'] or 'x'))
        yy = max(yy + 6, y + 142)                                    # Dexter: their colour at the table. One that somebody else has is not to be had
        s.blit(v.small.render(W_['More']['colour'], True, AMBER), (rx, yy))
        gone = own.hues_taken(o, r)
        for i, (k, c) in enumerate(own.HUES.items()):
            q = pygame.Rect(rx + i * 40, yy + 18, 32, 32)
            self.keys.append('own:hue|' + k)
            if k in gone:
                pygame.draw.circle(s, tuple(z // 4 for z in c), q.center, 12)
                pygame.draw.line(s, DIM, (q.x + 8, q.y + 24), (q.x + 24, q.y + 8), 2)
                continue
            pygame.draw.circle(s, c, q.center, 12)
            if k == own.hue(r):
                pygame.draw.circle(s, INK, q.center, 16, 2)
            v.buttons.append((q, self.keys[-1]))
        y = max(y + 200, yy + 58)
        dark = pygame.Surface((w + 16, 642 - y), pygame.SRCALPHA)       # Dexter, 17:17: the city's lit windows stood between these words
        dark.fill((8, 8, 14, 190))
        s.blit(dark, (x - 8, y - 4))
        a = h['Attack']
        t = 'Hit points %d.  Armour %d.  Breach Points %d.  %s %s, %s.' % (h['Hp'], h['Ac'], h['Bp'], a['Name'][0].upper() + a['Name'][1:], dice.signed(a['Bonus']), dice.spec_words(a['Dmg']))
        y = self.words(t, v.small, CYAN, x, y, w) + 1
        y = self.words(', '.join('%s %s' % (k, dice.signed(b)) for k, b in sorted(h['Skills'].items(), key=lambda z: -z[1])) + '.', v.small, CYAN, x, y, w) + 8
        ab = h['Abilities']
        rows = [('where', '%s. "%s"' % (own.shown(r['Origin']), r['Saw'])), ('changed', '%s. "%s"' % (own.affinity(r), r['Feels'])), ('taught', '%s. %s, %s' % (r['Class'], r['Teacher'], Hh['fate_word'][r['Fate']])),
                ('scores', '  '.join('%s %d' % (k.capitalize(), ab[k]) for k in own.AB)), ('owe', '%s. "%s"' % (r['Power'], r['Owe'])),
                ('skills', ', '.join(own.trained(r)) + ('. ' + r['Trait'] if r.get('Trait') else ''))] + [('programs', 'Runs ' + ', '.join(r.get('Programs') or []))] * ('programs' in own.pages(r)) + [('path', '%s. %s' % (r['Path'], paths.WORDS[r['Class'], r['Path']][0])), ('flaws', ', '.join(r.get('Flaws') or []) or 'Nothing wrong, or nothing you will say')] + [('pockets', r['Thing']), ('beside', 'To %s: "%s"' % (self.other(o), r['Bond']))]
        step = min(33, (636 - y) // len(rows))
        for k, t in rows:
            self.small_card((x + w - 78, y, 78, step - 4), Hh['change'], 'own:fix|' + k, mid=True, f=self.tiny)
            f = v.small if v.small.size(t)[0] < w - 90 else self.tiny
            while f.size(t)[0] > w - 90 and len(t) > 10:
                t = t[:-4].rstrip(' ,."') + '...'
            s.blit(f.render(t, True, INK), (x, y + (step - 4 - f.get_height()) // 2 + 1))
            pygame.draw.line(s, (40, 38, 54), (x, y + step - 2), (x + w - 86, y + step - 2))
            y += step

    def p_last(self, x, y, w, o, r, W_):
        for i in range(4):
            q = pygame.Rect(x + i * 178, y + 4, 168, 206)
            self.v.screen.blit(self.chair_pic(o, i, 130), (q.x + 18, q.y))
            if i in o['Chairs']:
                pygame.draw.rect(self.v.screen, own.HUES[own.hue(o['People'][str(o['Chairs'].index(i))])], (q.x + 18, q.y, 130, 130), 2)
                me = o['Chairs'].index(i)
                if own.made(o, me):                                  # 0.9.4: their face is the way back to them
                    b = q.move(10, -6).inflate(-14, 0)
                    if b.collidepoint(self.mouse):
                        pygame.draw.rect(self.v.screen, INK, (q.x + 15, q.y - 3, 136, 136), 1, border_radius=3)
                    self.v.buttons.append((b, 'own:see|%d' % me))
            yy = self.words(own.chair_name(o, i), self.v.small, INK, q.x + 18, q.y + 138, 146)
            self.words(self.chair_line(o, i), self.tiny, INK, q.x + 18, yy, 146)
        yy = self.typed(x, y + 218, w, W_['last']['prompt'], 'Why', o['Why'], W_['last']['picks'], 2, 36)
        self.v.screen.blit(self.tiny.render(W_['More']['see'], True, DIM), (x + 18, y + 198))
        up = [own.first(game.data('iconics')['Crew'][k]['Name']) for k in range(4) if k in o['Chairs']]
        yy = self.words(W_['More']['aside_one' if len(up) == 1 else 'aside'].format(names=', '.join(up[:-1]) + ' and ' + up[-1] if len(up) > 1 else up[0]), self.v.small, INK, x, yy + 12, w)
        if own.nobody_in_front(o):
            say, small = own.nobody_in_front(o)
            yy = self.words(small, self.v.small, INK, x, self.words(say, self.v.font, AMBER, x, yy + 6, w), w)
        if own.nobody_knows(o):
            self.words(own.nobody_knows(o), self.v.small, INK, x, yy + 6, w)

    # ------------------------------------------------------------------ who is at the table
    def chair_pic(self, o, k, size):
        if o and k in o['Chairs']:
            p = o['People'].get(str(o['Chairs'].index(k))) or {}
            return face(p or {'Hue': own.SEAT[k]}, size)
        return self.v.portrait(game.data('iconics')['Crew'][k], size)

    def chair_line(self, o, k):
        if o and k in o['Chairs']:
            p = o['People'].get(str(o['Chairs'].index(k))) or {}
            return ' '.join(x for x in (own.shown(p.get('Origin')), p.get('Class')) if x) or 'Yours'
        return game.data('iconics')['Crew'][k]['Line'].split(' (')[0].rstrip('0123456789 ')

    def side(self, o):
        s, x0 = self.v.screen, W - SIDE
        pygame.draw.rect(s, (16, 12, 26), (x0, 0, SIDE, H))
        pygame.draw.line(s, RULE, (x0, 0), (x0, H), 2)
        if not o or o['Page'] == 'many':
            self.words('Your crew will stand here.', self.v.small, INK, x0 + 16, 20, SIDE - 32)
            return
        if o['Page'] in SHEET:
            return self.sheet(o, own.person(o), x0)
        for k in range(4):
            y = 16 + k * 172
            mine = k in o['Chairs']
            s.blit(self.chair_pic(o, k, 72), (x0 + 12, y))
            name = own.chair_name(o, k) or ('Yours' if not o['People'].get(str(o['Chairs'].index(k)), {}).get('Origin') else 'No name yet')
            yy = self.words(name, self.mid, INK, x0 + 92, y + 2, SIDE - 100)
            if self.chair_line(o, k) != name:
                self.words(self.chair_line(o, k), self.tiny, INK, x0 + 92, yy + 2, SIDE - 100)
            if mine and o['Page'] in ('here', 'last') and own.made(o, o['Chairs'].index(k)) and not (o['Page'] == 'here' and (o['Chairs'].index(k) == o['Who'] or not own.done(o))):
                b = pygame.Rect(x0 + 6, y - 6, SIDE - 12, 98)
                if b.collidepoint(self.mouse):
                    pygame.draw.rect(s, INK, b, 1, border_radius=6)
                v = self.v
                v.buttons.append((b, 'own:see|%d' % o['Chairs'].index(k)))
            if mine and o['Page'] in own.PAGES and o['Chairs'].index(k) == o['Who']:
                pygame.draw.rect(s, AMBER, (x0 + 6, y - 6, SIDE - 12, 98), 2, border_radius=6)


    def sheet(self, o, r, x0):
        """Dexter, 15:31: your sheet, filling in as you answer. It is why six questions feel like making somebody."""
        s, Hh = self.v.screen, own.words()['here_you_are']
        for k in range(4):                                           # the table, small: whose chair this is
            q = pygame.Rect(x0 + 14 + k * 57, 14, 50, 50)
            s.blit(self.chair_pic(o, k, 50), q.topleft)
            if k == r['Chair']:
                pygame.draw.rect(s, AMBER, q.inflate(6, 6), 2, border_radius=4)
        y = 78
        ab = own.abilities(r)[0] if r.get('Scores') and r.get('Plus2') and r.get('Plus1') and r.get('Class') else {}
        teacher = r.get('Teacher') and r['Teacher'] + (', ' + Hh['fate_word'][r['Fate']] if r.get('Fate') else '')
        rows = [('Origin', own.shown(r.get('Origin')), r.get('Saw')), ('The breach', r.get('Affinity') and own.affinity(r), r.get('Feels')), ('Class', r.get('Class') and ', '.join([r['Class']] + [p for p in [r.get('Path')] if p]), None), ('Taught by', teacher, None),
                ('Scores', '   '.join('%s %d' % (k.capitalize(), ab[k]) for k in own.AB[:3]) if ab else None, '   '.join('%s %d' % (k.capitalize(), ab[k]) for k in own.AB[3:]) if ab else None),
                ('Owes', r.get('Power'), r.get('Owe')), ('Good at', ', '.join(own.trained(r)) if r.get('Class') and r.get('Skills') else None, r.get('Trait'))] + [('Runs', ', '.join(r.get('Programs') or []), None)] * bool(r.get('Programs')) + [("What is wrong", None if r.get('Flaws') is None else ', '.join(r['Flaws']) or 'Nothing', None), ('Would go back for', r.get('Thing'), None),
                ('To ' + self.other(o), r.get('Bond'), None)]
        for label, a, b in rows:
            s.blit(self.tiny.render(label, True, AMBER if a else DIM), (x0 + 16, y))
            y += 14
            y = self.words(a, self.v.small, INK, x0 + 16, y, SIDE - 30, 1) if a else y + 2
            if b:
                y = self.words(b, self.tiny, INK, x0 + 16, y, SIDE - 30, 1)
            y += 6
        return y


def article(word, big=False):
    a = 'An ' if word[0] in 'AEIOU' else 'A '
    return (a if big else a) + word


_FACES = {}


def face(r, size):
    """Dexter's thirty: five origins in six colours. Before there is an origin, a figure against the light."""
    hue = r.get('Hue') or own.SEAT[r.get('Chair', 0)]
    key = (r.get('Origin'), hue, size)
    if key not in _FACES:
        path = os.path.join(HERE, '..', 'art', 'made_%s_%s.png' % ((r.get('Origin') or 'nobody').lower().split('-')[0], hue))
        if os.path.exists(path):
            _FACES[key] = pygame.transform.smoothscale(pygame.image.load(path), (size, size))
            return _FACES[key]
        n = 200
        p = pygame.Surface((n, n), pygame.SRCALPHA)
        c = own.HUES[hue]
        for i in range(n):                                           # the light behind
            k = 1 - abs(i - 70) / 170.0
            pygame.draw.line(p, tuple(int(12 + (a - 12) * .55 * max(0, k)) for a in c), (0, i), (n, i))
        dark, rim = (14, 12, 22), tuple(min(255, int(a * 1.05) + 10) for a in c)
        for col, g in ((rim, 3), (dark, 0)):
            pygame.draw.ellipse(p, col, (66 - g, 34 - g, 68 + 2 * g, 84 + 2 * g))
            pygame.draw.rect(p, col, (84 - g, 100, 32 + 2 * g, 40))
            pygame.draw.polygon(p, col, [(18 - g, 200), (30 - g, 152 - g), (84, 128 - g), (116, 128 - g), (170 + g, 152 - g), (182 + g, 200)])
        _FACES[key] = pygame.transform.smoothscale(p, (size, size))
    return _FACES[key]
