"""front.py: the pages in front of CLEARANCE's table (GEM-562): the title, the help, and the card after a campaign's last debrief.
Draws and hears keys for view/play.py's View; decides no rule. A page is open while view.page is 'title', 'help', 'after' or 'end'."""
import pygame

from clearance import after, rules, saves
from clearance.world import asides, data

# Words: plain stand-ins by Duet until Shakespeare has passed or changed them.
CREDIT = ('This work includes material from the System Reference Document 5.2.1 ("SRD 5.2.1") by Wizards of the Coast LLC, available at '
          'https://www.dndbeyond.com/srd. The SRD 5.2.1 is licensed under the Creative Commons Attribution 4.0 International License, '
          'available at https://creativecommons.org/licenses/by/4.0/legalcode. This game is unofficial and is not approved or endorsed by '
          'Wizards of the Coast. See CREDITS.txt.')      # Paralegal's sentence, word for word (GEM-723)
UNDER = 'Six missions for four helpful people, a kind machine, and a lift that sings.'
LAST_LINE = 'SUNNY: "Thank you, helper. That was all of it. Your file is closed, and it is a lovely file."'
AFTER_W, AFTER_H, AFTER_HEAD, AFTER_GAP = 1240, 770, 36, 22        # the pages of what became of everybody
GONE_LINE = 'SUNNY closes the file, warmly. Somebody new can always ring the bell on level 39.'

HELP = (
    ('A turn', (
        'Read what happened, at the left. Choose a card in the tray: a click, the arrows, or its number.',
        'The large card tells you who does it, what is rolled and what it costs. PLAY CARD, or Enter, plays it.',
        'A dimmed card cannot be played now, and says why.',
        'In a fight everybody holds two cards from their folder, and may play one of them in place of a blow.',
        'Between two missions a side story and an odd job are pinned by the door. You may take them or leave them.')),
    ('What the team carries', (
        'Stars, 1 to %d: how much Cheerwell trusts you.' % rules.STAR_MAX,
        'Smiles: SUNNY is pleased. One rolls a failed die again, two take a Frown away, and %d buy a Review, for a star.' % rules.REVIEW_SMILES,
        'Frowns: SUNNY noticed. At %d a visit is planned, and at %d you lose a star.' % (rules.FROWN_WELLNESS, rules.FROWN_MAX),
        'Spares, %d to begin with: at 0 hit points the next copy of you steps out of the tube. When they are gone, you retire.' % rules.SPARES,
        'Your Club and your Quirk help you once a mission. Point at anybody at the right to read their whole file.')),
    ('Dice', (
        'A check is a d20 and a number against the number on the card. The better roller of the team does it.',
        '"I\'ll go myself", or G, once a scene: you roll it instead, and a Smile if it works.',
        'If you chose your own dice, the card waits for yours: click a face or type it. S lets SUNNY roll.')),
    ('Keys', (
        'Up, Down or the wheel: the story, back and on.   Space: the next page of it.',
        'Page Up, Page Down: more cards.   + and -: larger and smaller words.   F11: the full screen.',
        'F5 keeps a save of your own, F9 goes back to it, Esc is the small menu.   F1: this page.',
        'The game saves itself after every card.')),
)


class Front(object):
    """Mixed into play.View."""
    titled = False                       # the PC window sets it: the game opens on the title, and comes back to it
    page = ''                            # '', 'title', 'help' or 'end'
    back_to = ''                         # where Help goes back to
    files_out = True                     # the kept files stand as cards on the first screen
    page_at = 0
    page_rects = ()
    ending = None

    # ---------------------------------------------------------------- opening them
    def open_title(self):
        self.page, self.page_at, self.menu = 'title', 0, False

    def open_help(self):
        if self.page != 'help':
            self.back_to, self.page, self.page_at, self.menu = self.page, 'help', 0, False

    def close_page(self):
        self.page, self.back_to, self.page_at = self.back_to if self.page == 'help' else '', '', 0

    def open_end(self, w):
        """After the last debrief, or when nobody is left: what the team had, before the title."""
        me = [dict((k, v.get(k, 0)) for k in ('name', 'class', 'level', 'stars', 'smiles', 'frowns', 'spares', 'well', 'sat')) for v in w.team]
        for a, v in zip(me, w.team):
            a['retired'] = bool(v.get('retired'))
        self.ending = {'Team': me, 'Gone': bool(w.gone), 'Missions': w.mi + (0 if w.gone else 1), 'Of': len(w.missions),
                       'Favours': [A['Title'] for i, A in sorted(asides().items()) if i[0] == 'S' and i in w.ever],
                       'Did': w.did(), 'People': after.people(w), 'Four': after.four(w)}
        self.page, self.page_at, self.after_at = 'after', 0, 0

    def after_pages(self):
        """0.4.15: [(heading, [(who, [line, ...])])]: the people you met, as many as go on a page, and then the four of you."""
        if self.ending.get('Pages'):
            return self.ending['Pages']
        A, f, out = data('after'), self.story[1], []
        for head, rows in ((A['Title'], self.ending['People']), (A['Four'], self.ending['Four'])):
            page, y = [], 0
            for who, text in rows:
                lines = self.wrap(text, f, AFTER_W)
                tall = AFTER_HEAD + len(lines) * (f.get_height() + 4) + AFTER_GAP
                if page and y + tall > AFTER_H:
                    out.append((head, page))
                    page, y = [], 0
                page.append((who, lines))
                y += tall
            out.append((head, page))
        self.ending['Pages'] = out
        return out

    def after_turn(self, by=1):
        self.after_at += by
        self.page_at = 0
        if self.after_at < 0:
            self.after_at = 0
        elif self.after_at >= len(self.after_pages()):
            self.page = 'end'

    def after_again(self):
        self.page, self.page_at, self.after_at = 'after', 0, len(self.after_pages()) - 1

    # ---------------------------------------------------------------- what can be chosen
    def page_items(self):
        """[(words, a smaller word, what it does)]"""
        if self.page == 'title':
            out = []
            if self.kept:
                campaign, name, when = self.kept[0]
                out.append(('Continue', '%s. Saved %s.' % (name, when), lambda: self.title_carry(campaign)))
            out.append(('New game', 'A new Volunteer, at the desk on level 39', self.title_new))
            if len(self.kept) > 1:
                out.append(('Open an older file', '%d are kept here' % len(self.kept), self.title_files))
            return out + [('Help', 'How a card is played, and what the numbers are', self.open_help), ('Quit', '', self.title_quit)]
        if self.page == 'end':
            return [('To the title', '', self.end_done), ('Read it again', '', self.after_again)]
        if self.page == 'after':
            return [('Next page', '', self.after_turn)] + ([('The page before', '', lambda: self.after_turn(-1))] if self.after_at else [])
        return [('Close', '', self.close_page)]

    def title_carry(self, campaign):
        self.carry_on(campaign)
        if self.w.screen != 'welcome':                           # it could be opened
            self.page = ''

    def title_new(self):
        self.page, self.files_out = '', False
        self.said, self.home, self.note = self.first_words(), '', ''        # 0.4.14 (by hand): a new Volunteer sat under "CHEERWELL CAMPAIGN COMPLETE"
        self._last_state_sig = None

    def title_files(self):
        self.page, self.files_out = '', True
        self._last_state_sig = None

    def title_quit(self):
        self.running = False

    def end_done(self):
        self.ending = None
        self.open_title()

    # ---------------------------------------------------------------- keys and clicks
    def page_key(self, e):
        items = self.page_items()
        ch = (getattr(e, 'unicode', '') or '').lower()
        if e.key in (pygame.K_DOWN, pygame.K_TAB, pygame.K_RIGHT):
            self.page_at = (self.page_at + 1) % len(items)
        elif e.key in (pygame.K_UP, pygame.K_LEFT):
            self.page_at = (self.page_at - 1) % len(items)
        elif e.key in (pygame.K_RETURN, pygame.K_KP_ENTER) or (e.key == pygame.K_SPACE and self.page != 'title'):
            items[min(self.page_at, len(items) - 1)][2]()
        elif e.key == pygame.K_ESCAPE:
            if self.page == 'title':
                self.page_at = len(items) - 1                    # Quit is lit; Enter does it. No key ends the game by itself
            else:
                items[0][2]()
        elif ch and ch in '123456789' and int(ch) <= len(items) and self.page == 'title':
            items[int(ch) - 1][2]()

    def page_click(self, at):
        hit = next((fn for r, fn in self.page_rects if r.collidepoint(at)), None)
        if hit:
            hit()

    # ---------------------------------------------------------------- drawing
    def draw_page(self):
        {'title': self._draw_title, 'help': self._draw_help, 'end': self._draw_end, 'after': self._draw_after}[self.page]()

    def _sun(self, cx, cy, sizes, col):
        for r in sizes:
            pygame.draw.circle(self.s, col, (cx, cy), r, 3)

    def _backdrop(self):
        from play import BG, H, W
        self.s.fill(BG)
        if self.title_img:
            self.s.blit(pygame.transform.smoothscale(self.title_img, (W, H)), (0, 0))
            veil = pygame.Surface((W, H), pygame.SRCALPHA)
            veil.fill((14, 18, 26, 150))
            self.s.blit(veil, (0, 0))
            return
        for x in range(0, W, 60):
            pygame.draw.line(self.s, (24, 29, 40), (x, 0), (x, H))
        for y in range(0, H, 60):
            pygame.draw.line(self.s, (24, 29, 40), (0, y), (W, y))
        self._sun(W - 330, H + 40, (640, 520, 400, 280, 160), (44, 50, 62))

    def _center(self, text, font, col, y):
        from play import W
        t = font.render(text, True, col)
        self.s.blit(t, ((W - t.get_width()) // 2, y))
        return y + t.get_height()

    def _buttons(self, items, y, wide=860, tall=74, gap=14):
        from play import CARD_BG, CARD_SEL_BG, DIM, INK, RULE, SUN, W
        at, self.page_rects = self._logical_mouse(), []
        for i, (words, small, fn) in enumerate(items):
            r = pygame.Rect((W - wide) // 2, y, wide, tall)
            lit = i == self.page_at or r.collidepoint(at)
            pygame.draw.rect(self.s, CARD_SEL_BG if lit else CARD_BG, r, border_radius=10)
            pygame.draw.rect(self.s, SUN if lit else RULE, r, width=3 if i == self.page_at else 2, border_radius=10)
            t = self.font_big.render(words, True, SUN if lit else INK)
            if small:
                self.s.blit(t, (r.x + 28, r.y + 6))
                self.s.blit(self.font_sm.render(self.ellipsize(small, self.font_sm, wide - 56), True, DIM if not lit else INK), (r.x + 28, r.bottom - 30))
            else:
                self.s.blit(t, (r.x + 28, r.centery - t.get_height() // 2))
            self.page_rects.append((r, fn))
            y += tall + gap
        return y

    def _draw_title(self):
        from play import DIM, H, INK, SUN
        self._backdrop()
        self._center('CHEERWELL MUNICIPAL INTAKE', self.font_hdr, DIM, 132)
        self._center('CLEARANCE', self.font_huge, SUN, 168)
        self._center(UNDER, self.font_title_i, INK, 312)
        y = self._buttons(self.page_items(), 408)
        if self.note:
            self._center(self.note, self.font_body, SUN, y + 14)
        self._center('Up, Down and Enter, a number, or a click.   F11: full screen.   + and -: larger and smaller words.', self.font_sm, DIM, H - 164)
        y = H - 112
        for ln in self.wrap(CREDIT, self.font_xs, 1500):
            self._center(ln, self.font_xs, DIM, y)
            y += self.font_xs.get_height() + 3
        self.credit_low = y

    def _draw_help(self):
        from play import INK, PANEL, RULE_BRIGHT, SUN, W
        self._backdrop()
        box = pygame.Rect(260, 60, W - 520, 860)
        pygame.draw.rect(self.s, PANEL, box, border_radius=12)
        pygame.draw.rect(self.s, RULE_BRIGHT, box, width=2, border_radius=12)
        y = box.y + 26
        self._center('HOW TO PLAY', self.font_title, SUN, y)
        y += 62
        for head, rows in HELP:
            self.s.blit(self.font_card_title.render(head, True, SUN), (box.x + 50, y))
            y += 40
            for row in rows:
                for ln in self.wrap(row, self.story[1], box.w - 116):
                    self.s.blit(self.story[1].render(ln, True, INK), (box.x + 76, y))
                    y += self.story[1].get_height() + 3
            y += 12
        self.help_low = y
        self._buttons(self.page_items(), 940, wide=420)

    def _row(self, items, y, wide=420, tall=74, gap=24):
        """The buttons side by side, where there is no room for one under the other."""
        from play import CARD_BG, CARD_SEL_BG, INK, RULE, SUN, W
        at, self.page_rects = self._logical_mouse(), []
        x = (W - len(items) * wide - (len(items) - 1) * gap) // 2
        for i, (words, _, fn) in enumerate(items):
            r = pygame.Rect(x, y, wide, tall)
            lit = i == self.page_at or r.collidepoint(at)
            pygame.draw.rect(self.s, CARD_SEL_BG if lit else CARD_BG, r, border_radius=10)
            pygame.draw.rect(self.s, SUN if lit else RULE, r, width=3 if i == self.page_at else 2, border_radius=10)
            t = self.font_big.render(words, True, SUN if lit else INK)
            self.s.blit(t, (r.centerx - t.get_width() // 2, r.centery - t.get_height() // 2))
            self.page_rects.append((r, fn))
            x += wide + gap

    def _draw_after(self):
        from play import DIM, INK, PANEL, RULE_BRIGHT, SUN, W
        self._backdrop()
        pages = self.after_pages()
        head, rows = pages[min(self.after_at, len(pages) - 1)]
        box = pygame.Rect((W - AFTER_W - 120) // 2, 60, AFTER_W + 120, 860)
        pygame.draw.rect(self.s, PANEL, box, border_radius=12)
        pygame.draw.rect(self.s, RULE_BRIGHT, box, width=2, border_radius=12)
        y = self._center(head, self.font_title, SUN, box.y + 22) + 18
        f = self.story[1]
        for who, lines in rows:
            self.s.blit(self.font_card_title.render(who, True, SUN), (box.x + 60, y))
            y += AFTER_HEAD
            for ln in lines:
                self.s.blit(f.render(ln, True, INK), (box.x + 60, y))
                y += f.get_height() + 4
            y += AFTER_GAP
        self.after_low = y
        t = self.font_sm.render('%d of %d' % (self.after_at + 1, len(pages) + 1), True, DIM)
        self.s.blit(t, (box.right - 30 - t.get_width(), box.bottom - 34))
        self._row(self.page_items(), 940)

    def _draw_end(self):
        from play import DIM, FROWN, INK, PANEL, RULE, RULE_BRIGHT, SMILE, SUN, W, WELL
        self._backdrop()
        e = self.ending
        self._center('THE FILE IS CLOSED' if e['Gone'] else 'CHEERWELL CAMPAIGN COMPLETE', self.font_hdr, DIM, 86)
        self._center('CLEARANCE', self.font_huge, SUN, 116)
        self._center('%d of %d missions' % (e['Missions'], e['Of']), self.font_title, INK, 258)
        if e['Favours']:
            self._center('Side stories: ' + ', '.join(e['Favours']), self.font_sm, DIM, 298)
        n = max(1, len(e['Team']))
        wide, gap = 400, 26
        x = (W - n * wide - (n - 1) * gap) // 2
        for v in e['Team']:
            r = pygame.Rect(x, 330, wide, 400)
            pygame.draw.rect(self.s, PANEL, r, border_radius=12)
            pygame.draw.rect(self.s, RULE if v['retired'] else RULE_BRIGHT, r, width=2, border_radius=12)
            self._draw_avatar(r.centerx - 22, r.y + 20, v['class'], down=v['retired'])
            for text, font, col, yy in ((v['name'], self.font_card_title, INK, 88), ('Level %d %s' % (v['level'], v['class']), self.font_sm, DIM, 124)):
                t = font.render(self.ellipsize(text, font, wide - 30), True, col)
                self.s.blit(t, (r.centerx - t.get_width() // 2, r.y + yy))
            had = ' · '.join('%d %s' % (v[k], one if v[k] == 1 else more) for k, one, more in (('well', 'thing done well', 'things done well'), ('sat', 'foe sat down', 'foes sat down')) if v.get(k))
            t = self.font_xs.render(had, True, DIM)              # 0.4.11: what each of the four did, and not only what they have
            self.s.blit(t, (r.centerx - t.get_width() // 2, r.y + 147))
            for i in range(rules.STAR_MAX):                      # the stars, lit and not
                self._star(r.x + 48 + i * 38, r.y + 190, 14, SUN if i < v['stars'] else (58, 64, 78))
            for i, (what, num, col) in enumerate((('Stars', '%d of %d' % (v['stars'], rules.STAR_MAX), SUN), ('Smiles', v['smiles'], SMILE), ('Frowns', v['frowns'], FROWN),
                                                  ('Spares left', 'retired' if v['retired'] else v['spares'], WELL))):
                yy = r.y + 222 + i * 42
                self.s.blit(self.font_body.render(what, True, INK), (r.x + 36, yy))
                t = self.font_hdr.render(str(num), True, col)
                self.s.blit(t, (r.right - 36 - t.get_width(), yy))
            x += wide + gap
        y = 762
        for ln in self.wrap(GONE_LINE if e['Gone'] else LAST_LINE, self.font_title_i, 1300):
            y = self._center(ln, self.font_title_i, SUN, y) + 4
        did = list(e.get('Did') or [])
        while did:                                               # 0.4.9 (by hand): six missions, and the last page said nothing of them
            lines = self.wrap('It also mentions %s.' % (', '.join(did[:-1]) + ', and ' + did[-1] if len(did) > 1 else did[0]), self.font_body, 1560)
            if len(lines) <= 3:
                for ln in lines:
                    y = self._center(ln, self.font_body, INK, y + 4)
                break
            did.pop(len(did) // 2)
        self._row(self.page_items(), 916)

    def _star(self, cx, cy, r, col):
        import math
        pts = [(cx + (r if i % 2 == 0 else r * .45) * math.sin(math.pi * i / 5), cy - (r if i % 2 == 0 else r * .45) * math.cos(math.pi * i / 5)) for i in range(10)]
        pygame.draw.polygon(self.s, col, pts)
