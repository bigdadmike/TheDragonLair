r"""CLEARANCE in its own 1080p tabletop card window (CLR-03 + GEM-32 readable cards).
Draws clearance.world.World (shared rules module with play_text.py); decides zero game rules.
Controls:
  - Hover lights a miniature card. A click (or Left/Right/Tab, or 1-9/a-z) chooses it & shows it full size
  - Click 'PLAY CARD [Enter]' on the full-size card (or press Enter, or press the same number key again): play card
  - Dimmed unplayable cards can be highlighted and read in full, showing why they cannot currently be played
  - Type name + Enter on Box 1, or click 'Suggest a name'; type or click a d20 (1-20) in Own-Dice mode
  - New text opens at its first line; Space turns to the next page, Up/Down or the wheel move it; + and - make the words larger or smaller
  - F1 help, F11 full screen
  - The game saves itself after every card. F5 keeps a save of your own, F9 goes back to it, Esc opens a small menu
CLI:
  python view/play.py                  interactive 1920x1080 window (auto-fits smaller displays)
  python view/play.py --shots DIR      headless dummy-driver campaign & GEM-32 showcase 1920x1080 PNG renders"""
import json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..'))
for d in (HERE, ROOT):
    if d not in sys.path:
        sys.path.insert(0, d)

if '--shots' in sys.argv or '--headless' in sys.argv:
    os.environ['SDL_VIDEODRIVER'] = 'dummy'
os.environ.setdefault('PYGAME_HIDE_SUPPORT_PROMPT', '1')

import pygame
from clearance.world import ALWAYS_ON, World, data, does, quirk_rule
from clearance import rules, saves, sheet
from front import Front
import letters

ART = os.path.join(ROOT, '..', 'art')
if not os.path.isdir(ART):
    ART = os.path.join(ROOT, 'art')
SAVE = os.path.join(ROOT, 'saves', 'clearance.json')            # the one file of 0.4.2; the PC window keeps its saves on v.shelf now
SAVE_PILL = 'F1 Help · F5 Save · F9 Load · Esc Menu'               # the browser copy sets its own (web/main.py)
AUTO = os.path.join(ROOT, 'saves', 'clearance_autosave.json')

W, H = 1920, 1080
KEYS = '123456789abcdefghijklmnopqrstuvwxyz'
BY_LETTER = {'\r': pygame.K_RETURN, '\n': pygame.K_RETURN, '\x1b': pygame.K_ESCAPE, '\x08': pygame.K_BACKSPACE, '\t': pygame.K_TAB}
TRAY_PAGE_SIZE = 5
TWICE = 333                                              # GEM-561: a second click on PLAY CARD this soon (ms) is the same click
WELCOME_BACK = 'SUNNY: "Welcome back, helper. Your file is right where we left it."'
NAMES = ('Dora Quill', 'Hester Pym', 'Pippa Marl', 'Tobias Fenn', 'Winifred Oake', 'Rufus Tansy',
         'Mabel Crisp', 'Edwin Thrupp', 'Olive Peckham', 'Barnaby Loom', 'Nell Hatherley', 'Percy Duffel')

HEADER_RECT = pygame.Rect(16, 14, 1428, 114)
LOG_RECT = pygame.Rect(16, 140, 876, 594)
READER_RECT = pygame.Rect(904, 140, 540, 594)
TRAY_RECT = pygame.Rect(16, 746, 1428, 320)
SIDE_RECT = pygame.Rect(1456, 14, 448, 1052)


def palette():
    try:
        with open(os.path.join(ART, 'palette.json'), encoding='utf-8') as f:
            return {k: tuple(v) for k, v in json.load(f).items() if isinstance(v, list) and len(v) == 3}
    except Exception:
        return {}


P = palette()
BG = P.get('Bg', (18, 22, 30))
PANEL = P.get('Panel', (30, 35, 46))
PANEL_HI = (40, 47, 62)
PANEL_INSET = (23, 27, 36)
CARD_BG = (38, 44, 58)
CARD_SEL_BG = (48, 55, 72)
CARD_DIM_BG = (25, 28, 36)
RULE = P.get('Rule', (86, 94, 112))
RULE_BRIGHT = (138, 148, 170)
INK = P.get('Text', (236, 230, 214))
DIM = P.get('Dim', (156, 152, 142))
DIM_DARK = (108, 106, 102)
SUN = P.get('Sunny', (246, 198, 88))
FROWN = P.get('Frown', (224, 114, 92))
SMILE = P.get('Smile', (246, 212, 112))
WELL = P.get('Wellness', (126, 204, 158))
BAD_ROLL = FROWN[:2] + (FROWN[2] ^ 1,)                            # the frown's colour, and yet its own: story rows are told apart by it
SHIELD_COL = (110, 188, 232)

KIND_ACCENT = {
    'Intake': (218, 176, 84),
    'Choice': (112, 158, 210),
    'Check': (234, 182, 82),
    'Check Round': (214, 152, 76),
    'Attack': (218, 102, 88),
    'Talk': (122, 196, 162),
    'Action': (136, 174, 216),
    'Feature': (96, 192, 150),
    'Quirk': (178, 132, 208),
    'Secret Order': (112, 196, 186),
    'Side Story': (226, 146, 160),
    'Odd Job': (170, 190, 120),
    'Debrief': (232, 194, 96),
    'Deck': (146, 178, 214),
    'Commendation': (236, 186, 86),
}

CLASS_BAND = {
    'Courier': (82, 168, 176),
    'Technician': (88, 142, 214),
    'Morale Officer': (228, 182, 78),
    'Hygienist': (102, 192, 148),
    'Archivist': (184, 166, 134),
    'Caterer': (204, 132, 84),
    'Lift Attendant': (164, 116, 186),
    'Safety Steward': (216, 94, 84),
}


def img(*parts, scale=None):
    p = os.path.join(ART, *parts)
    if not os.path.exists(p):
        return None
    s = pygame.image.load(p)
    return pygame.transform.smoothscale(s, scale) if scale else s


def draw_framed_panel(surf, rect, title=None, right_text=None, accent=RULE, fill=PANEL, font_hdr=None, font_meta=None):
    shadow = pygame.Rect(rect.x + 4, rect.y + 4, rect.w, rect.h)
    sh_surf = pygame.Surface((shadow.w, shadow.h), pygame.SRCALPHA)
    pygame.draw.rect(sh_surf, (0, 0, 0, 110), sh_surf.get_rect(), border_radius=8)
    surf.blit(sh_surf, shadow.topleft)

    pygame.draw.rect(surf, fill, rect, border_radius=8)
    pygame.draw.rect(surf, accent, rect, width=2, border_radius=8)
    inner = rect.inflate(-8, -8)
    pygame.draw.rect(surf, (56, 63, 78), inner, width=1, border_radius=5)

    for cx, cy in ((inner.left + 5, inner.top + 5), (inner.right - 5, inner.top + 5),
                   (inner.left + 5, inner.bottom - 5), (inner.right - 5, inner.bottom - 5)):
        pygame.draw.circle(surf, accent, (cx, cy), 2)

    if title and font_hdr:
        hbar = pygame.Rect(rect.x + 6, rect.y + 6, rect.w - 12, 38)
        pygame.draw.rect(surf, (24, 29, 39), hbar, border_radius=5)
        pygame.draw.line(surf, accent, (hbar.left + 4, hbar.bottom), (hbar.right - 4, hbar.bottom), 1)
        t_surf = font_hdr.render(title, True, SUN)
        surf.blit(t_surf, (hbar.x + 12, hbar.y + (hbar.h - t_surf.get_height()) // 2))
        if right_text and font_meta:
            r_surf = font_meta.render(right_text, True, DIM)
            surf.blit(r_surf, (hbar.right - 12 - r_surf.get_width(), hbar.y + (hbar.h - r_surf.get_height()) // 2))


def draw_pill(surf, x, y, text, font, fg=INK, bg=(46, 53, 68), border=RULE, pad_x=10, pad_y=3):
    ts = font.render(text, True, fg)
    r = pygame.Rect(x, y, ts.get_width() + pad_x * 2, ts.get_height() + pad_y * 2)
    pygame.draw.rect(surf, bg, r, border_radius=6)
    if border:
        pygame.draw.rect(surf, border, r, width=1, border_radius=6)
    surf.blit(ts, (r.x + pad_x, r.y + pad_y))
    return r


METER_INK = (12, 14, 20)
FOE_BAR = (208, 98, 86)


def draw_meter(surf, rect, cur, maximum, fill_col, label_text, font, temp_val=0):
    pygame.draw.rect(surf, (18, 21, 28), rect, border_radius=5)
    if maximum > 0 and cur > 0:
        fw = max(6, int((rect.w - 4) * min(1.0, float(cur) / float(maximum))))
        pygame.draw.rect(surf, fill_col, pygame.Rect(rect.x + 2, rect.y + 2, fw, rect.h - 4), border_radius=4)
    if temp_val > 0 and maximum > 0:
        tw = max(6, min(rect.w - 4, int((rect.w - 4) * min(0.45, float(temp_val) / float(maximum)))))
        pygame.draw.rect(surf, SHIELD_COL, pygame.Rect(rect.right - 2 - tw, rect.y + 2, tw, rect.h - 4), border_radius=4)
    pygame.draw.rect(surf, RULE, rect, width=1, border_radius=5)
    # Webz (clearance_0.4.2_window_WBZ.patch): pale words on the dark track, dark words on the colored bar, split where the bar ends.
    at = (rect.x + 8, rect.y + (rect.h - font.get_height()) // 2)
    surf.blit(font.render(label_text, True, INK), at)
    lit = []
    if maximum > 0 and cur > 0:
        lit.append(pygame.Rect(rect.x + 2, rect.y + 2, fw, rect.h - 4))
    if temp_val > 0 and maximum > 0:
        lit.append(pygame.Rect(rect.right - 2 - tw, rect.y + 2, tw, rect.h - 4))
    ts = font.render(label_text, True, METER_INK)
    for bar in lit:
        part = bar.clip(ts.get_rect(topleft=at))
        if part.w > 0 and part.h > 0:
            col = surf.get_at((bar.x + bar.w // 2, bar.y + 1))
            pygame.draw.rect(surf, col, part)
            surf.blit(ts, part.topleft, part.move(-at[0], -at[1]))


SIZES = ('normal', 'large', 'largest')                    # GEM-562: the words of the story and of the cards


class View(Front):
    def __init__(self, screen, w=None, display_surface=None):
        self.s = screen
        self.display_surface = display_surface or screen
        self.w = w or World(int.from_bytes(os.urandom(2), 'big'))
        # GEM-32 strict >= 18px typography floor at 1920x1080 (zero fonts < 18px)
        self.font_xs = letters.font(18)
        self.font_xs_b = letters.font(18, bold=True)
        self.font_xs_i = letters.font(18, italic=True)
        self.font_sm = letters.font(20)
        self.font_sm_b = letters.font(20, bold=True)
        self.font_body = letters.font(22)
        self.font_hdr = letters.font(22, bold=True)
        self.font_card_title = letters.font(26, bold=True)
        self.font_title = letters.font(32, bold=True)
        self.font_title_i = letters.font(28, italic=True)
        self.font_big = letters.font(28, bold=True)
        self.font_huge = letters.font(110, bold=True)
        self.story = [letters.font(n) for n in (22, 26, 31)]                 # the story, in three sizes
        self.xs = [letters.font(n) for n in (18, 20, 22)]                    # the small print of a card
        self.xs_i = [letters.font(n, italic=True) for n in (18, 20, 22)]
        self.mini = [letters.font(n, bold=True) for n in (20, 23, 24)]       # a card's title in the tray
        self.mini_xs = [letters.font(n) for n in (18, 19, 20)]
        self.mini_xs_b = [letters.font(n, bold=True) for n in (18, 19, 20)]
        self.side_xs, self.side_xs_b, self.side_xs_i = (letters.font(20, bold=b, italic=i) for b, i in ((False, False), (True, False), (False, True)))
        self.size = 0                     # which of SIZES
        self.on_size = None               # main() keeps the player's choice
        self.win = None                   # window.Window, on the PC

        self.said = self._start_words(w)
        self.shelf = None                 # GEM-560: the saves on this PC (saves.Shelf, over the studio's savekit), set by main(); None on a page
        self.kept = []                    # the campaigns kept there, newest first: the Continue cards on the first screen
        self.home = ''                    # what the first screen is called after "Go home"
        self.menu, self.menu_at = False, 0  # Esc's small menu, and its lit line
        self.menu_rects = []
        self.running = True
        self.hover = None                 # the card under the mouse: lit, never chosen
        self.side_rects, self.side_at = [], None      # 0.4.9: the files at the right, and the one you point at
        self.key_sel = None               # the card a number key showed last: only the same key again plays it
        self.last_play = -10 ** 6         # when a click last played a card
        self.name_btn_rect = None
        self.names = 0
        self.die_rects = []
        self.die_back_rect = self.die_sunny_rect = None
        self.typed = ''
        self.pending = None
        self.note = ''
        self.sel_idx = 0
        self.tray_page = 0
        self.top = None                   # GEM-562: the row of the story at the top of its panel; None: the first new one
        self.new_at = 0                   # the first of self.said that has come with the last card
        self.more = 0                     # rows of it below the panel
        self.more_rect = None
        self._last_state_sig = None

        self.mini_rects = []
        self.play_btn_rect = self.go_rect = None
        self.page_prev_rect = None
        self.page_next_rect = None

        t = img('title_gladhaven.png')
        self.head = pygame.transform.smoothscale(t, (HEADER_RECT.w, HEADER_RECT.h)) if t else None
        self.ui = {
            k: img('ui', 'ui_%s.png' % k, scale=(20, 20))
            for k in ('star_lit', 'star_dim', 'frown_on', 'frown_off', 'smile', 'spare_on', 'spare_off')
        }
        self.fig = {
            k: img('figures', 'fig_%s_0.png' % k, scale=(40, 56))
            for k in ('volunteer', 'wellness', 'clerk', 'sunny', 'hygiene_unit', 'press_arm')
        }
        self.fig['press'] = img('figures', 'fig_press_0.png', scale=(52, 42))
        self.plates = {}
        self.title_img = img('title_screen.png')

    @staticmethod
    def first_words():
        return [
            'CHEERWELL MUNICIPAL INTAKE — LEVEL 39 DESK',
            'Click a miniature form card in the bottom tray to read its full text on the right, then press PLAY CARD [Enter].',
        ]

    @classmethod
    def _start_words(cls, w):
        if w is not None and w.screen == 'debrief':
            return [
                'MISSION %d DEBRIEF — LEVEL 38' % (w.mi + 1),
                'Click a miniature form card in the bottom tray to read its full text on the right, then press Enter.',
            ]
        return cls.first_words()

    # ---------------------------------------------------------------- saves (GEM-560)
    def look_for_saves(self):
        """The first screen: a Continue card for every campaign kept here, the newest first."""
        self.kept = []
        if self.shelf is None:
            return
        try:
            self.kept = self.shelf.campaigns()
        except (saves.SaveRefused, OSError):
            self.note = 'The saves folder could not be read.'
        if self.shelf.unread:
            n = self.shelf.unread
            self.said.append('(%s in the saves folder could not be read. Nothing was deleted.)' % ('One file' if n == 1 else '%d files' % n))
        self._last_state_sig = None

    def cards(self):
        cards = self.w.card_options()
        if self.w.screen != 'welcome' or not self.kept or not self.files_out:
            return cards
        front = []
        for i, (campaign, name, when) in enumerate(self.kept):
            who, _, at = name.partition('. ')
            c = dict(self.w._make_card(
                'carry %s' % campaign, 'Continue. %s' % name, 'FILE-%02d' % (i + 1), 'Intake',
                'Continue: %s' % who if i == 0 else 'Open an older file: %s' % who, who, when,
                '%s. Saved %s.' % (at, when), 'Goes on exactly where you left it.'))
            front.append(c)
        return front + [dict(c, title='New volunteer: ' + c['title']) for c in cards]

    def said_to_keep(self):
        return [x for x in self.said if x != WELCOME_BACK]

    def autosave(self):
        """After every card. The game's own file; F5's is never written over."""
        if self.shelf is None or not saves.can_keep(self.w):
            return True
        try:
            self.shelf.autokeep(self.w, self.said_to_keep())
            return True
        except saves.SaveRefused as no:
            self.note = str(no)
            return False

    def take(self, w, said, note):
        """A loaded game takes the place of this one, once it has been drawn. If it cannot be drawn, nothing changes."""
        was = dict(self.__dict__)
        try:
            self.w, self.said, self.note = w, list(said) + [WELCOME_BACK], note
            self.pending, self.typed, self.home, self.menu = None, '', '', False
            self.to_end()                                       # you know the story: its last page
            self.hover = self.key_sel = None
            self.sel_idx = self.tray_page = 0
            self._last_state_sig = None
            self.draw()
        except Exception as e:
            self.__dict__.clear()
            self.__dict__.update(was)
            raise saves.SaveRefused('That save could not be read: it cannot be shown (%s).' % e.__class__.__name__)

    def carry_on(self, campaign):
        try:
            w, said, info = self.shelf.carry_on(campaign)
            self.take(w, said, info.why or 'Welcome back.')
        except saves.SaveRefused as no:
            self.note = str(no)

    def save_now(self):
        if self.shelf is None:
            self.w.save(SAVE)
            self.note = 'Saved.'
            return
        if not saves.can_keep(self.w):
            self.note = 'Nothing to save yet. Put a name on the form first.'
            return
        try:
            self.shelf.keep(self.w, self.said_to_keep())
            self.note = 'Saved. F9 comes back to this card.'
        except saves.SaveRefused as no:
            self.note = str(no)

    def load_now(self):
        try:
            if self.shelf is None:
                if os.path.exists(SAVE):
                    w = World.load(SAVE)
                    self.take(w, w.log or saves.story(w), 'Loaded.')
                return
            got = self.shelf.open_kept(self.w)
            if got is None:
                self.note = 'Choose a Continue card to open a file.' if self.kept and self.w.screen == 'welcome' else 'No save to go back to yet. F5 makes one.'
                return
            w, said, info = got
            self.take(w, said, info.why or 'Loaded your F5 save.')
            self.autosave()                                     # Continue opens what is on the table now, not the branch just left
        except (saves.SaveRefused, OSError, ValueError) as no:
            self.note = str(no) if isinstance(no, saves.SaveRefused) else 'That save could not be read.'

    def first_screen(self, home='', words=()):
        """Back to the desk on level 39, with the campaign kept."""
        self.w = World(int.from_bytes(os.urandom(2), 'big'))
        self.said = self.first_words() + list(words)
        self.pending, self.typed, self.home, self.menu, self.note = None, '', home, False, ''
        self.top, self.new_at, self.files_out = None, 0, True
        self.hover = self.key_sel = None
        self.look_for_saves()
        if self.titled:
            self.open_title()
            self.note = ' '.join(words)

    def go_home(self):
        """The Go home card: the debrief is kept as it stands, and Continue opens it again."""
        if not self.autosave():
            return                                                # it could not be kept, so nobody is sent home
        was, who, last = self.w, saves.who(self.w), self.w.mi + 1 >= len(self.w.missions)
        self.first_screen('Cheerwell campaign complete' if last else 'Home for today',
                          ["%s's file is kept. Continue opens it at the same debrief." % who])
        if last and self.titled:
            self.open_end(was)

    def larger(self, step=1):
        """The words of the story and the cards, one size up or down. The page of the story stays where it is."""
        self.size = max(0, min(len(SIZES) - 1, self.size + step))
        self.note = 'Words: %s.' % SIZES[self.size]
        self.hold = self.at_top                               # the line at the top of the panel stays there
        if self.on_size:
            self.on_size(self.size)

    def ask_to_leave(self):
        """The window's own X: the menu first, so that no mission ends by a slip. With the menu up, it closes."""
        if self.menu or self.page or self.shelf is None or self.w.screen in saves.BEFORE_NAME:
            self.running = False
        else:
            self.menu, self.menu_at = True, 0

    # ---------------------------------------------------------------- the small menu
    def menu_items(self):
        out = [('Carry on', 'Esc', self.menu_close)]
        if saves.can_keep(self.w):
            out += [('Save here', 'F5', self.menu_save), ('Back to the first screen', '3', self.menu_home)]
        if self.titled:
            out += [('Help', 'F1', self.open_help), ('Words: %s. Make them %s' % (SIZES[self.size], SIZES[(self.size + 1) % len(SIZES)]), '+  -', self.menu_words)]
        return out + [('Leave the game', str(len(out) + 1), self.menu_leave)]

    def menu_words(self):
        self.larger(1 if self.size + 1 < len(SIZES) else -self.size)

    def menu_close(self):
        self.menu = False

    def menu_save(self):
        self.menu = False
        self.save_now()

    def menu_home(self):
        if self.autosave():
            self.first_screen('', ["%s's file is kept. Continue opens it at the same card." % saves.who(self.w)])
        self.menu = False

    def menu_leave(self):
        if self.autosave():
            self.running = False
        self.menu = False

    def menu_key(self, e):
        n = len(self.menu_items())
        if e.key == pygame.K_ESCAPE:
            self.menu_close()
        elif e.key in (pygame.K_RETURN, pygame.K_KP_ENTER):          # 0.4.16 (by hand): the arrows did nothing here, and Enter always carried on
            self.menu_items()[min(self.menu_at, n - 1)][2]()
        elif e.key in (pygame.K_UP, pygame.K_DOWN):
            self.menu_at = (self.menu_at + (1 if e.key == pygame.K_DOWN else -1)) % n
        elif e.key == pygame.K_F5:
            self.menu_save()
        elif e.unicode and e.unicode in '123456':
            items = self.menu_items()
            if int(e.unicode) <= len(items):
                items[int(e.unicode) - 1][2]()

    def _draw_menu(self):
        s, items = self.s, self.menu_items()
        veil = pygame.Surface((W, H), pygame.SRCALPHA)
        veil.fill((8, 10, 16, 170))
        s.blit(veil, (0, 0))
        box = pygame.Rect(0, 0, 620, 150 + 62 * len(items))
        box.center = (W // 2, H // 2)
        draw_framed_panel(s, box, title='A SHORT PAUSE', accent=SUN, fill=PANEL, font_hdr=self.font_hdr, font_meta=self.font_xs)
        kept = saves.can_keep(self.w)
        s.blit(self.font_body.render('Your file is saved after every card.' if kept else 'No file has been started yet.', True, INK), (box.x + 30, box.y + 60))
        self.menu_rects, mouse, y = [], self._logical_mouse(), box.y + 104
        for i, (words, key, fn) in enumerate(items):
            r = pygame.Rect(box.x + 28, y, box.w - 56, 50)
            lit = r.collidepoint(mouse) or i == self.menu_at
            pygame.draw.rect(s, CARD_SEL_BG if lit else CARD_BG, r, border_radius=8)
            pygame.draw.rect(s, SUN if lit else RULE, r, width=2, border_radius=8)
            s.blit(self.font_sm_b.render('%d   %s' % (i + 1, words), True, INK), (r.x + 18, r.y + 12))
            if not key.isdigit():                                # a key of its own
                k = self.font_xs.render(key, True, DIM)
                s.blit(k, (r.right - 18 - k.get_width(), r.y + 14))
            self.menu_rects.append((r, fn))
            y += 62

    def fonts_all(self):
        return (
            self.font_xs, self.font_xs_b, self.font_xs_i,
            self.font_sm, self.font_sm_b,
            self.font_body, self.font_hdr,
            self.font_card_title, self.font_title,
        )

    def wrap(self, text, font, width):
        if not text:
            return ['']
        out, line = [], ''
        for word in text.split(' '):
            t = (line + ' ' + word).strip()
            if font.size(t)[0] > width and line:
                out.append(line)
                line = word
            else:
                line = t
        if line or not out:
            out.append(line)
        return out

    def ellipsize(self, text, font, max_w):
        if font.size(text)[0] <= max_w:
            return text
        t = text
        while len(t) > 3 and font.size(t + '...')[0] > max_w:
            t = t[:-1]
        return t.rstrip() + '...'

    def _state_sig(self, cards):
        return (self.w.screen, self.w.mi, self.w.scene, self.w.deck_view, len(cards), tuple(c['cmd'] for c in cards if c['playable']))

    def _sync_selection(self, cards):
        sig = self._state_sig(cards)
        if sig != self._last_state_sig:
            self._last_state_sig = sig
            first_play = next((i for i, c in enumerate(cards) if c['playable']), 0)
            self.sel_idx = first_play
            self.key_sel = self.hover = None
            self.tray_page = self.sel_idx // TRAY_PAGE_SIZE
        if not cards:
            self.sel_idx = 0
            self.tray_page = 0
            return
        self.sel_idx = max(0, min(self.sel_idx, len(cards) - 1))
        max_page = max(0, (len(cards) - 1) // TRAY_PAGE_SIZE)
        self.tray_page = max(0, min(self.tray_page, max_page))

    def select_card(self, idx, cards):
        if not cards:
            return
        self._last_state_sig = self._state_sig(cards)
        self.sel_idx = max(0, min(idx, len(cards) - 1))
        self.key_sel = None
        self.tray_page = self.sel_idx // TRAY_PAGE_SIZE

    def choose(self, cmd, label=''):
        self.key_sel = None
        if cmd.startswith('carry '):
            self.carry_on(cmd.split(' ', 1)[1])
            return
        if cmd == 'end' and self.w.gone:                        # nobody is left to send home
            was = self.w
            if self.shelf is None:
                self.first_screen('The file is closed')
            else:
                self.first_screen('The file is closed', ["%s's file is still here. Continue opens it where the last card was played." % saves.who(self.w)])
            if self.titled:
                self.open_end(was)
            return
        if cmd == 'end' and self.shelf is not None:
            self.go_home()
            return
        self.w.asks_smiles = True
        want = self.w.wants(cmd)
        if want:                                                # GEM-563: every d20 of yours is asked for by name, and only when there is one
            self.pending, self.typed = (cmd, label, [], want), ''
            return
        self.do(cmd)

    def go_myself(self):
        """0.4.13: your own hand up, and the card played, in one press."""
        cards = self.cards()
        self._sync_selection(cards)
        card = cards[self.sel_idx] if cards else {}
        if self.pending or not card.get('go') or not card['playable']:
            return
        self.do('hand up')
        self.choose(card['cmd'], card['label'])

    def activate_selected(self):
        cards = self.cards()
        self._sync_selection(cards)
        if not cards:
            return False
        if self.w.screen == 'name':
            if self.typed.strip():
                nm = self.typed.strip()
                self.typed = self.note = ''                      # 0.4.21 (played): 'Type a Volunteer name first' stood over the next page
                self.do('name ' + nm)
                return True
            self.note = 'Type a Volunteer name first, then press Enter.'
            return False
        card = cards[self.sel_idx]
        if not card['playable']:
            self.note = 'Cannot play: ' + card['reason']
            return False
        self.note = ''
        self.choose(card['cmd'], card['label'])
        return True

    def do(self, cmd, given=()):
        before = self.w.screen
        self.w.asks_smiles = True                               # 0.4.8: you are here to be asked
        new = self.w.act_with(cmd, given) if given else self.w.act(cmd)
        self.said = (self.said + new)[-240:]
        if new:                                                 # 0.4.19 (by hand): a card with no answer of its own (a score in its box) threw the story back to its first line
            self.new_at = max(0, len(self.said) - len(new))
            self.top = None
        self.home = ''
        if self.autosave() and self.shelf is not None and self.w.screen == 'debrief' and before != 'debrief':
            self.note = 'Autosaved.'

    def title(self):
        w = self.w
        if w.gone:
            return 'The file is closed'
        if w.screen == 'over' and w.mi + 1 < len(w.missions):
            return 'Home for today'
        if w.screen == 'welcome' and self.home:
            return self.home
        if w.screen in ('scene', 'fight') and w.scene:
            return w.here()['Title']
        return {
            'welcome': 'The intake desk, level 39',
            'style': 'The intake desk: campaign style',
            'dice': 'The intake desk: dice protocol',
            'name': 'Form 1-A · Box 1: volunteer name',
            'class': 'Form 1-A · Box 2: public class',
            'scores': 'Form 1-A · Box 3: six abilities',
            'skills': 'Form 1-A · Box 4: class proficiencies',
            'sign': 'Form 1-A · Box 7: signature',
            'envelope': 'A plain unmarked envelope',
            'orders': 'A folded secret order slip',
            'debrief': 'The debriefing room, level 38',
            'over': 'Cheerwell campaign complete',
        }.get(w.screen, 'Cheerwell')

    def _zone_badge_text(self):
        w = self.w
        if w.screen == 'fight' and w.fight:
            return 'MISSION %d · ENCOUNTER ROUND %d' % (w.mi + 1, w.fight['round'])
        if w.aside():
            return '%s · %s' % ({'S': 'SIDE STORY', 'V': 'MISSION %d' % (w.mi + 1)}.get(w.aside()['Id'][0], 'ODD JOB'), w.aside()['Title'].upper())
        if w.screen == 'scene':
            return 'MISSION %d · %s · DAY %d' % (w.mi + 1, w.mission.get('Title', 'CHEERWELL').upper(), w.day)
        if w.screen == 'debrief':
            return 'MISSION %d DEBRIEF · LEVEL 38' % (w.mi + 1)
        return 'CHEERWELL VOLUNTEER INTAKE · LEVEL 39'

    def _draw_header(self):
        s, w = self.s, self.w
        draw_framed_panel(s, HEADER_RECT, accent=RULE_BRIGHT, fill=(26, 31, 42))
        clip_r = HEADER_RECT.inflate(-12, -12)

        key = w.plate_key()
        if key and key not in self.plates:
            p_im = img('plates', 'plate_%s.png' % key)
            self.plates[key] = pygame.transform.smoothscale(p_im, (clip_r.w, clip_r.h)) if p_im else None

        if w.screen == 'welcome' and self.title_img:
            bg = pygame.transform.smoothscale(self.title_img, (clip_r.w, clip_r.h))
            s.blit(bg, clip_r.topleft)
        elif key and self.plates.get(key):
            s.blit(self.plates[key], clip_r.topleft)
        elif self.head:
            s.blit(self.head, clip_r.topleft, pygame.Rect(0, 0, clip_r.w, clip_r.h))
        else:
            # Procedural Cheerwell sunburst & municipal grid banner
            banner = pygame.Surface((clip_r.w, clip_r.h))
            banner.fill((25, 31, 43))
            for gx in range(0, clip_r.w, 48):
                pygame.draw.line(banner, (33, 40, 54), (gx, 0), (gx, clip_r.h), 1)
            cx, cy = clip_r.w - 190, clip_r.h + 10
            for rad in (150, 112, 76, 42):
                pygame.draw.circle(banner, (44, 50, 62), (cx, cy), rad, 2)
            s.blit(banner, clip_r.topleft)

        shade = pygame.Surface((clip_r.w, clip_r.h), pygame.SRCALPHA)
        shade.fill((14, 18, 26, 178))
        s.blit(shade, clip_r.topleft)

        draw_pill(s, clip_r.x + 12, clip_r.y + 8, self._zone_badge_text(), self.font_xs_b,
                  fg=SUN, bg=(38, 44, 58), border=SUN)

        rx = clip_r.right - 12
        for txt, fg_c in (
            (SAVE_PILL, DIM),
            ('Own d20' if w.own_dice else 'SUNNY Rolls', WELL if not w.own_dice else SUN),
            (rules.STYLE_NAME.get(w.style, 'In the Thick of It'), INK),
        ):
            tw = self.font_xs_b.size(txt)[0] + 20
            rx -= tw
            draw_pill(s, rx, clip_r.y + 8, txt, self.font_xs_b, fg=fg_c, bg=(32, 38, 50), border=RULE)
            rx -= 8

        t_str = self.ellipsize(self.title().upper(), self.font_title, clip_r.w - 280)
        s.blit(self.font_title.render(t_str, True, INK), (clip_r.x + 14, clip_r.y + 50))

        if self.note:
            note = self.ellipsize(self.note, self.font_xs_b, clip_r.w - 60)
            nw = self.font_xs_b.size(note)[0] + 24
            draw_pill(s, clip_r.right - 12 - nw, clip_r.y + 54, note, self.font_xs_b,
                      fg=SUN, bg=(48, 40, 30), border=SUN)

    # ---------------------------------------------------------------- the story, a page at a time (GEM-562)
    hold = at_top = None                                       # which of self.said stands at the top of the panel

    @property
    def scroll(self):
        """The browser copy sets this to 0 for "show the newest"."""
        return max(0, self.lowest - (self.top or 0))

    @scroll.setter
    def scroll(self, n):
        self.to_end()

    def _went_badly(self, raw):
        """0.4.11 (by hand): your own miss, a foe's hit and a Review that was not granted were green as well."""
        end = raw.rstrip('.')
        if end.endswith((' HIT', ' MISS')):
            return end.endswith(' MISS') == any(raw.startswith('[ROLL] %s ' % v['name']) for v in self.w.team)
        return end.endswith(('FAILED', ' SEEN', 'Still short', 'resisted', 'slips free')) or 'PRONE' in end or 'SLIPS' in end or 'will remember having done so' in end

    def story_rows(self, width):
        """[(row, color, is it the player's own line)], and which row is the first new one."""
        font, rows, first, self.starts = self.story[self.size], [], 0, []
        for n, raw in enumerate(self.said):
            self.starts.append(len(rows))
            if n == self.new_at:
                first = len(rows)
            if not raw:
                rows.append(('', INK, False))
                continue
            is_cmd = raw.startswith('> ')
            col = (
                SUN if (raw.startswith(('SUNNY', '"')) or (raw.isupper() and len(raw) > 3))
                else INK if raw.startswith('[ROLL]') and ' votes: d20 ' in raw                # 0.4.19 (by hand): a hand up against you was as green as a hit
                else BAD_ROLL if raw.startswith('[ROLL]') and self._went_badly(raw)      # 0.4.8: a failure was as green as a success
                else WELL if raw.startswith('[ROLL]')
                else FROWN if ('frowns at' in raw or 'loses a star' in raw or 'out of the fight' in raw)
                else SMILE if ('smiles at' in raw or 'Act Commendation' in raw)
                else (216, 226, 242) if is_cmd
                else INK
            )
            rows += [(ln, col, is_cmd) for ln in self.wrap(raw, font, width - 14)]
        while first < len(rows) - 1 and not rows[first][0]:       # an empty row is no first line
            first += 1
        return rows, first

    def round_start(self, rows, fit):
        """In a fight a card's answer is a line or two, and who did what before it still matters: the round so far stays above it while all of it fits."""
        if self.w.screen == 'fight':
            said = self.said[:self.new_at]
            was = max([n for n, m in enumerate(said) if m.startswith(('ROUND ', 'A FIGHT:'))] or [len(said)])
            for n in range(was, self.new_at):
                if said[n] and rows - self.starts[n] <= fit:
                    return self.starts[n]
        return rows

    def turn_story(self, rows):
        """Up and down the story. None of it moves past its end."""
        self.top = max(0, min((self.top or 0) + rows, self.lowest))

    def next_page(self):
        """Space: the next page, while there is one."""
        if self.more:
            self.turn_story(self.fit - 1)                        # the last row read stays, at the top

    def to_end(self):
        self.top, self.new_at = 10 ** 6, -1                    # nothing is new: the last page, whole

    lowest = fit = 0

    def _desk_note(self):
        """[(row, font, color, height)] under the story, while a class or a skill is being chosen."""
        cards = self.cards() if self.w.screen in ('class', 'skills') else []
        L = self.w.desk_note(cards[self.sel_idx]['cmd']) if 0 <= self.sel_idx < len(cards) else []
        f = self.font_sm
        return [(L[0], self.font_card_title, SUN, self.font_card_title.get_height() + 6)] + [
            (ln, f, INK, f.get_height() + 3) for row in L[1:] for ln in self.wrap(row, f, LOG_RECT.w - 48)] if L else []

    def _draw_log(self):
        s, font = self.s, self.story[self.size]
        body_r = pygame.Rect(LOG_RECT.x + 18, LOG_RECT.y + 52, LOG_RECT.w - 36, LOG_RECT.h - 66 - 34)
        fh = font.get_height() + (5 if self.size == 0 else 4)
        note = self._desk_note()
        body_r.h -= sum(h for _, _, _, h in note) + (20 if note else 0)
        lines, first = self.story_rows(body_r.w)
        fit = self.fit = max(1, body_r.h // fh)
        self.lowest = max(first, len(lines) - fit, 0)            # a short answer still begins at the top; the story before it is one page up
        if self.top is None:
            self.top = min(first, self.round_start(len(lines), fit))
        self.top = max(0, min(self.top, self.lowest))
        if self.hold is not None and self.hold < len(self.starts):
            self.top = min(self.starts[self.hold], self.lowest)
        self.hold = None
        self.at_top = max([n for n, at in enumerate(self.starts) if at <= self.top] or [0])
        self.more = max(0, len(lines) - fit - self.top)
        draw_framed_panel(s, LOG_RECT, title='DISPATCH & TRANSCRIPT', right_text='Up, Down or the wheel: earlier' if self.top else 'The beginning',
                          accent=RULE, fill=PANEL, font_hdr=self.font_hdr, font_meta=self.font_xs)

        if note:                                                 # 0.4.11: more about the card you are reading, at the desk
            yy = body_r.bottom + 14
            pygame.draw.line(s, RULE, (body_r.x, yy - 8), (body_r.right, yy - 8))
            for ln, f, col, h in note:
                s.blit(f.render(ln, True, col), (body_r.x + 4, yy))
                yy += h
        yy = body_r.y
        for n, (ln, col, is_cmd) in enumerate(lines[self.top:self.top + fit], self.top):
            if n < first and self.w.screen == 'fight':
                col = tuple((c + g) // 2 for c, g in zip(col, PANEL))              # said before this card: still there to read, and quieter
            if ln:
                if lines[n][1] in (WELL, BAD_ROLL):      # the second row of a long roll too
                    bg_r = pygame.Rect(body_r.x, yy - 1, body_r.w, fh - 2)
                    pygame.draw.rect(s, (44, 32, 32) if lines[n][1] == BAD_ROLL else (24, 38, 34), bg_r, border_radius=4)
                elif is_cmd:
                    pygame.draw.line(s, SUN, (body_r.x + 2, yy + 3), (body_r.x + 2, yy + fh - 5), 3)
                s.blit(font.render(ln, True, col), (body_r.x + (10 if is_cmd else 4), yy))
            yy += fh
        self.more_rect = None
        if self.more:
            r = self.more_rect = pygame.Rect(LOG_RECT.x + 12, LOG_RECT.bottom - 44, LOG_RECT.w - 24, 34)
            pygame.draw.rect(s, (58, 48, 28) if r.collidepoint(self._logical_mouse()) else (46, 38, 24), r, border_radius=6)
            pygame.draw.rect(s, SUN, r, width=2, border_radius=6)
            t = self.font_xs_b.render('More below   [Space]', True, SUN)
            s.blit(t, (r.centerx - t.get_width() // 2, r.centery - t.get_height() // 2))

    def best_fit(self, text, fonts, width, height, most):
        """The largest of these fonts, up to the size chosen, in which the words stand in their place whole; and their rows."""
        for f in reversed(fonts[:self.size + 1]):
            rows = self.wrap(text, f, width)
            if len(rows) * (f.get_height() + 2) <= height and max(f.size(r)[0] for r in rows) <= width:
                return f, rows
        return fonts[0], self.wrap(text, fonts[0], width)[:most]

    def _draw_full_card_reader(self, cards):
        s, w = self.s, self.w
        count_txt = ('Card %d of %d' % (self.sel_idx + 1, len(cards))) if cards else 'No Active Cards'
        draw_framed_panel(s, READER_RECT, title='FULL-SIZE CARD READER', right_text=count_txt,
                          accent=RULE_BRIGHT, fill=PANEL, font_hdr=self.font_hdr, font_meta=self.font_xs)
        self.play_btn_rect = self.go_rect = self.name_btn_rect = self.die_back_rect = self.die_sunny_rect = None
        self.die_rects = []
        if not cards:
            msg = self.font_body.render('No cards remain on the desk.', True, DIM)
            s.blit(msg, (READER_RECT.x + 24, READER_RECT.y + 72))
            return

        card = cards[self.sel_idx]
        playable = card['playable']
        accent = KIND_ACCENT.get(card['kind'], SUN) if playable else (112, 108, 114)
        key_ch = KEYS[self.sel_idx].upper() if self.sel_idx < len(KEYS) else '-'

        c_rect = pygame.Rect(READER_RECT.x + 16, READER_RECT.y + 52, READER_RECT.w - 32, READER_RECT.h - 68)
        pygame.draw.rect(s, CARD_SEL_BG if playable else CARD_DIM_BG, c_rect, border_radius=10)
        pygame.draw.rect(s, accent, c_rect, width=3 if playable else 2, border_radius=10)

        # Top Cheerwell Form stamp band
        band_r = pygame.Rect(c_rect.x + 4, c_rect.y + 4, c_rect.w - 8, 48)
        band_bg = (
            min(255, accent[0] // 3 + 18),
            min(255, accent[1] // 3 + 20),
            min(255, accent[2] // 3 + 26),
        )
        pygame.draw.rect(s, band_bg, band_r, border_radius=7)
        k_pill = draw_pill(s, band_r.x + 10, band_r.y + 8, '[%s]' % key_ch, self.font_sm_b,
                           fg=(20, 22, 28) if playable else DIM, bg=accent if playable else (52, 54, 62), border=None)

        if playable:
            kind_txt = card['kind'].upper()
        elif card['kind'].upper() == 'COMMENDATION':
            kind_txt = 'OWNED' if card.get('reason', '').startswith('Already swapped') else 'LOCKED - COMM.'
        else:
            kind_txt = 'DIMMED · ' + card['kind'].upper()
        kw = self.font_xs_b.size(kind_txt)[0] + 20
        right_edge = band_r.right - 10 - kw
        draw_pill(s, right_edge, band_r.y + 9, kind_txt, self.font_xs_b,
                  fg=accent if playable else FROWN, bg=(24, 28, 36), border=accent)
        if card.get('lost'):
            lost_txt = '(L) LOST'
            lw = self.font_xs_b.size(lost_txt)[0] + 16
            right_edge -= (lw + 6)
            draw_pill(s, right_edge, band_r.y + 9, lost_txt, self.font_xs_b,
                      fg=(255, 220, 212), bg=(92, 32, 34), border=FROWN, pad_x=8, pad_y=3)
        code_max_w = max(40, right_edge - k_pill.right - 18)
        f_txt = self.ellipsize(card['form_code'], self.font_sm_b, code_max_w)
        f_surf = self.font_sm_b.render(f_txt, True, INK if playable else DIM)
        s.blit(f_surf, (k_pill.right + 10, band_r.y + (band_r.h - f_surf.get_height()) // 2))

        # Card Title (26px bold, up to 2 lines)
        yy = band_r.bottom + 12
        title_lines = self.wrap(card['title'], self.font_card_title, c_rect.w - 32)[:2]
        for ln in title_lines:
            s.blit(self.font_card_title.render(ln, True, INK if playable else DIM), (c_rect.x + 16, yy))
            yy += self.font_card_title.get_height() + 2

        # Framed Actor & Mechanics Box
        is_exp_card = bool(card.get('top_text') and card.get('bottom_text')) and not self.pending
        f, rows = self.best_fit(card['detail'], self.xs, c_rect.w - 52, 80, 3)
        long = len(rows) < len(self.wrap(card['detail'], f, c_rect.w - 52))            # 0.4.16 (by hand, then by count): what a miss costs was the line that did not fit
        if long:
            f, rows = self.best_fit(card['detail'], self.xs, c_rect.w - 52, 132, 6)
        yy = yy + 4 if (long or is_exp_card) else max(yy + 4, band_r.bottom + 82)
        mech_min = 76 if is_exp_card else 120
        mech_r = pygame.Rect(c_rect.x + 14, yy, c_rect.w - 28, max(mech_min, 46 + len(rows) * (f.get_height() + 2)))
        pygame.draw.rect(s, PANEL_INSET, mech_r, border_radius=6)
        pygame.draw.rect(s, RULE if playable else (68, 66, 74), mech_r, width=1, border_radius=6)

        actor_line = self.ellipsize('Actor: %s' % card['who'], self.font_sm_b, mech_r.w - 190)
        s.blit(self.font_sm_b.render(actor_line, True, SUN if playable else DIM), (mech_r.x + 12, mech_r.y + 8))
        bw = self.font_xs_b.size(card['badge'])[0] + 20
        draw_pill(s, mech_r.right - 10 - bw, mech_r.y + 7, card['badge'], self.font_xs_b,
                  fg=WELL if playable else DIM, bg=(30, 38, 46), border=accent)

        det_y = mech_r.y + 38
        for ln in rows:
            s.blit(f.render(ln, True, INK if playable else DIM), (mech_r.x + 12, det_y))
            det_y += f.get_height() + 2

        # Perforation tear line
        perf_y = mech_r.bottom + 12
        for px in range(c_rect.x + 16, c_rect.right - 20, 16):
            pygame.draw.line(s, RULE, (px, perf_y), (px + 9, perf_y), 1)

        # Full Card Body (22px, up to 4 lines; or TOP/BOTTOM halves for expansion deck cards)
        body_y = perf_y + 10
        if self.pending:                                    # GEM-561: a die can be put in with the mouse, too
            cw = (c_rect.w - 28 - 9 * 4) // 10
            for n in range(1, 21):
                r = pygame.Rect(c_rect.x + 14 + (n - 1) % 10 * (cw + 4), body_y + (n - 1) // 10 * 42, cw, 38)
                on = self.typed == str(n)
                pygame.draw.rect(s, SUN if on else (CARD_BG if not r.collidepoint(self._logical_mouse()) else PANEL_HI), r, border_radius=6)
                pygame.draw.rect(s, SUN if on else RULE, r, width=1, border_radius=6)
                ns = self.font_sm_b.render(str(n), True, (20, 22, 28) if on else INK)
                s.blit(ns, (r.centerx - ns.get_width() // 2, r.centery - ns.get_height() // 2))
                self.die_rects.append((r, n))
            px = c_rect.x + 14
            if not self.pending[2]:                         # with a die on the table the card is down
                self.die_back_rect = draw_pill(s, px, body_y + 86, 'Put the card back  [Esc]', self.font_xs_b, fg=INK, bg=CARD_BG, border=RULE)
                px = self.die_back_rect.right + 12
            self.die_sunny_rect = draw_pill(s, px, body_y + 86, 'SUNNY, you roll it  [S]', self.font_xs_b, fg=INK, bg=CARD_BG, border=RULE)
            put = [str(n) for n in self.pending[2] if n]
            if put:                                         # what is already on the table
                s.blit(self.font_xs_b.render('In so far: ' + ' and '.join(put[-3:]), True, SUN), (self.die_sunny_rect.right + 12, self.die_sunny_rect.y + 3))
        has_halves = bool(card.get('top_text') and card.get('bottom_text')) and not self.pending
        noted = playable and not self.pending and not card.get('go') and w.screen != 'name'
        if has_halves:
            avail_h = c_rect.bottom - 130 - body_y
            lbl_h = self.font_xs_b.get_height() + 2
            share = 0.52 if card.get('here') else 0.65
            top_h = max(72, int((avail_h - 2 * lbl_h - 14) * share))
            bot_h = max(36, avail_h - 2 * lbl_h - 14 - top_h)
            top_t, bot_t = (card['here'], 'Top: %s Bottom: %s' % (card['top_text'], card['bottom_text'])) if card.get('here') else (card['top_text'], card['bottom_text'])
            ft, r_top = self.best_fit(top_t, self.xs, c_rect.w - 32, top_h, 4)
            fb, r_bot = self.best_fit(bot_t, self.xs, c_rect.w - 32, bot_h, 3)
            if noted and (len(r_top) < len(self.wrap(top_t, ft, c_rect.w - 32)) or len(r_bot) < len(self.wrap(bot_t, fb, c_rect.w - 32))):
                avail_h = c_rect.bottom - 66 - body_y
                top_h = max(84, int((avail_h - 2 * lbl_h - 14) * share))
                bot_h = max(44, avail_h - 2 * lbl_h - 14 - top_h)
                ft, r_top = self.best_fit(top_t, self.xs, c_rect.w - 32, top_h, 6)
                fb, r_bot = self.best_fit(bot_t, self.xs, c_rect.w - 32, bot_h, 4)
                noted = False
            s.blit(self.font_xs_b.render('IN A FIGHT HERE' if card.get('here') else 'TOP', True, SUN if playable else DIM), (c_rect.x + 16, body_y))
            body_y += lbl_h
            for ln in r_top:
                s.blit(ft.render(ln, True, INK if playable else DIM), (c_rect.x + 16, body_y))
                body_y += ft.get_height() + 2
            body_y += 6
            pygame.draw.line(s, RULE, (c_rect.x + 16, body_y), (c_rect.right - 16, body_y), 1)
            body_y += 6
            s.blit(self.font_xs_b.render('AT THE TABLE' if card.get('here') else 'BOTTOM', True, WELL if playable else DIM), (c_rect.x + 16, body_y))
            body_y += lbl_h
            for ln in r_bot:
                s.blit(fb.render(ln, True, INK if playable else DIM), (c_rect.x + 16, body_y))
                body_y += fb.get_height() + 2
        else:
            f, rows = self.best_fit(card['body'], self.story, c_rect.w - 32, c_rect.bottom - 130 - body_y - (44 if w.screen == 'name' else 0), 4)
            if noted and len(rows) < len(self.wrap(card['body'], f, c_rect.w - 32)):       # 0.4.16 (by hand): the Courier's gift stopped at "whoever needs it: foes". It takes the note's place
                f, rows = self.best_fit(card['body'], self.xs + self.story, c_rect.w - 32, c_rect.bottom - 66 - body_y, 7)
                noted = False
            said_above = card['body'].strip().rstrip('.') == card['title'].strip().rstrip('.')   # 0.4.10: the title says it already
            for ln in [] if self.pending or said_above else rows:
                s.blit(f.render(ln, True, INK if playable else DIM), (c_rect.x + 16, body_y))
                body_y += f.get_height() + 3
            if said_above and playable and card.get('go') and not self.pending:       # 0.4.19 (by hand): "I'll go" sat where the note goes, and the card between them was empty
                f, rows = self.best_fit(card['sunny_note'], self.xs_i, c_rect.w - 32, 80, 3)
                for ln in rows:
                    s.blit(f.render(ln, True, DIM), (c_rect.x + 16, body_y))
                    body_y += f.get_height() + 2

        # Input box (Box 1 name or Own-Dice d20 prompt) OR Unplayable Reason Banner OR SUNNY Footer Note
        foot_y = c_rect.bottom - 122
        self._last_card_gap = foot_y - body_y
        if self.pending:
            p_box = pygame.Rect(c_rect.x + 14, foot_y - 4, c_rect.w - 28, 52)
            pygame.draw.rect(s, (46, 38, 24), p_box, border_radius=6)
            pygame.draw.rect(s, SUN, p_box, width=2, border_radius=6)
            tail = ':  %s_' % self.typed
            who = self.ellipsize(self.pending[3], self.font_sm_b, p_box.w - 20 - self.font_sm_b.size(tail + 'M')[0])
            s.blit(self.font_sm_b.render(who + tail, True, SUN), (p_box.x + 10, p_box.y + 12))
        elif w.screen == 'name':
            n_box = pygame.Rect(c_rect.x + 14, foot_y - 4, c_rect.w - 28, 52)
            pygame.draw.rect(s, (26, 34, 46), n_box, border_radius=6)
            pygame.draw.rect(s, SUN, n_box, width=2, border_radius=6)
            ntxt = 'Type Name:  %s_' % self.typed
            s.blit(self.font_body.render(self.ellipsize(ntxt, self.font_body, n_box.w - 20), True, SUN),
                   (n_box.x + 12, n_box.y + 11))
            lbl = 'Suggest a name' if not self.names else 'Suggest another'
            self.name_btn_rect = draw_pill(s, n_box.x, n_box.y - 44, lbl, self.font_sm_b, fg=SUN, bg=CARD_BG, border=SUN)
        elif not playable:
            r_box = pygame.Rect(c_rect.x + 14, foot_y - 6, c_rect.w - 28, 54)
            pygame.draw.rect(s, (52, 28, 30), r_box, border_radius=6)
            pygame.draw.rect(s, FROWN, r_box, width=2, border_radius=6)
            r_txt = self.ellipsize('Why dimmed: ' + card['reason'], self.font_xs_b, r_box.w - 20)
            s.blit(self.font_xs_b.render(r_txt, True, (248, 196, 184)),
                   (r_box.x + 10, r_box.y + (r_box.h - self.font_xs_b.get_height()) // 2))
        elif card.get('go'):                                     # 0.4.13, Gandor 12-23 09:22: somebody else would roll this one, unless you say so
            g = self.go_rect = pygame.Rect(c_rect.x + 14, foot_y - 6, c_rect.w - 28, 60)
            on = g.collidepoint(self._logical_mouse())
            pygame.draw.rect(s, PANEL_HI if on else CARD_BG, g, border_radius=8)
            pygame.draw.rect(s, SUN, g, width=2 if on else 1, border_radius=8)
            s.blit(self.font_sm_b.render("I'LL GO MYSELF  [G]", True, SUN), (g.x + 12, g.y + 7))
            once = self.font_xs_b.render('Once a scene', True, DIM)
            s.blit(once, (g.right - 12 - once.get_width(), g.y + 9))
            s.blit(self.font_xs_b.render(self.ellipsize(('%s. +1 Smile if it works.' if card.get('go_smile') else '%s.') % card['go'], self.font_xs_b, g.w - 24), True, INK), (g.x + 12, g.y + 33))
        elif noted:
            ny = foot_y - 2
            f, rows = self.best_fit(card['sunny_note'], self.xs_i, c_rect.w - 32, 58, 2)
            for ln in rows:
                s.blit(f.render(ln, True, DIM), (c_rect.x + 16, ny))
                ny += f.get_height() + 2

        # Bottom Action CTA Button (Play Card [Enter] or Dimmed Reason)
        btn_r = pygame.Rect(c_rect.x + 14, c_rect.bottom - 58, c_rect.w - 28, 46)
        self.play_btn_rect = btn_r
        mouse = self._logical_mouse()
        hovered = btn_r.collidepoint(mouse)

        if self.pending:
            ok = self.die_ok()
            pygame.draw.rect(s, ((226, 176, 66) if hovered else (198, 150, 52)) if ok else (48, 52, 62), btn_r, border_radius=8)
            pygame.draw.rect(s, INK if ok else RULE, btn_r, width=2, border_radius=8)
            b_lbl = 'CONFIRM d20 ROLL  [Enter]' if ok else 'ROLL A d20, AND PUT IT IN: 1 TO 20'
            bs = (self.font_hdr if ok else self.font_sm_b).render(b_lbl, True, (20, 22, 28) if ok else INK)
            s.blit(bs, (btn_r.centerx - bs.get_width() // 2, btn_r.centery - bs.get_height() // 2))
        elif w.screen == 'name':
            ok_nm = bool(self.typed.strip())
            pygame.draw.rect(s, (78, 176, 126) if ok_nm else (48, 52, 62), btn_r, border_radius=8)
            pygame.draw.rect(s, WELL if ok_nm else RULE, btn_r, width=2, border_radius=8)
            b_lbl = 'FILE VOLUNTEER NAME  [Enter]' if ok_nm else 'TYPE YOUR NAME ABOVE'
            bs = self.font_sm_b.render(b_lbl, True, (16, 22, 20) if ok_nm else DIM)
            s.blit(bs, (btn_r.centerx - bs.get_width() // 2, btn_r.centery - bs.get_height() // 2))
        elif playable:
            bg_c = (78, 176, 126) if hovered else (58, 146, 102)
            pygame.draw.rect(s, bg_c, btn_r, border_radius=8)
            pygame.draw.rect(s, (186, 242, 208), btn_r, width=2, border_radius=8)
            cmd = card.get('cmd', '')
            if cmd.startswith('cards show '):
                b_lbl = 'LOG CARD & CLOSE  [Enter]'
            elif cmd in ('cards close', 'commend skip'):
                b_lbl = 'CLOSE FOLDER  [Enter]'
            elif cmd.startswith('commend pick '):
                b_lbl = 'SWAP IN CARD  [Enter]'
            elif cmd.startswith('commend give '):
                b_lbl = 'GIVE THIS ONE  [Enter]'
            else:
                b_lbl = 'PLAY CARD  [Enter]'
            bs = self.font_hdr.render(b_lbl, True, (16, 22, 20))
            s.blit(bs, (btn_r.centerx - bs.get_width() // 2, btn_r.centery - bs.get_height() // 2))
        else:
            pygame.draw.rect(s, (42, 36, 42), btn_r, border_radius=8)
            pygame.draw.rect(s, FROWN, btn_r, width=1, border_radius=8)
            b_lbl = self.ellipsize('UNPLAYABLE — ' + card['reason'], self.font_xs_b, btn_r.w - 20)
            bs = self.font_xs_b.render(b_lbl, True, FROWN)
            s.blit(bs, (btn_r.centerx - bs.get_width() // 2, btn_r.centery - bs.get_height() // 2))

    def _draw_tray(self, cards):
        s = self.s
        n_play = sum(1 for c in cards if c['playable'])
        n_dim = len(cards) - n_play
        total_pages = max(1, (len(cards) + TRAY_PAGE_SIZE - 1) // TRAY_PAGE_SIZE)
        hand = [k for k, c in enumerate(cards) if c['playable'] and c['form_code'].startswith('CARD ')]      # 0.4.21 (Oracle): with three foes the second card of the hand was on page 2, and nothing said that there was one
        on = sorted({k // TRAY_PAGE_SIZE + 1 for k in hand})
        hdr_title = 'MINIATURE CARD TRAY  (%d Playable%s%s)' % (
            n_play, (', %d Dimmed' % n_dim) if n_dim else '', (' · %d in Hand%s' % (len(hand), '' if on == [self.tray_page + 1] else ', Page ' + ' and '.join(map(str, on)))) if hand else '')
        if self.w.deck_view == 'cards':
            hint = 'Click/Arrows: Browse · Enter: Log / Close'
        elif (self.w.deck_view or '').startswith(('commend', 'give')):
            hint = 'Click/Arrows: Choose · Enter: Swap / Close'
        else:
            hint = 'Click/Arrows: Choose · Enter: Play' if total_pages > 1 else 'Click or Arrows: Choose  ·  Play Card [Enter]: Act'
        draw_framed_panel(s, TRAY_RECT, title=hdr_title, right_text=hint,
                          accent=RULE_BRIGHT, fill=PANEL, font_hdr=self.font_hdr, font_meta=self.font_xs)

        self.mini_rects = []
        self.page_prev_rect = None
        self.page_next_rect = None
        if not cards:
            return

        if total_pages > 1:
            # Pagination controls placed cleanly right of tray header title
            px = max(TRAY_RECT.x + 510, TRAY_RECT.x + 36 + self.font_hdr.size(hdr_title)[0])
            py = TRAY_RECT.y + 10
            prev_r = draw_pill(s, px, py, '< Prev [PgUp]', self.font_xs_b,
                               fg=SUN if self.tray_page > 0 else DIM_DARK,
                               bg=(36, 42, 56), border=RULE)
            pg_lbl = 'Page %d/%d' % (self.tray_page + 1, total_pages)
            pg_s = self.font_xs_b.render(pg_lbl, True, INK)
            s.blit(pg_s, (prev_r.right + 10, py + 3))
            next_r = draw_pill(s, prev_r.right + 20 + pg_s.get_width(), py, 'Next [PgDn] >', self.font_xs_b,
                               fg=SUN if self.tray_page + 1 < total_pages else DIM_DARK,
                               bg=(36, 42, 56), border=RULE)
            self.page_prev_rect = prev_r
            self.page_next_rect = next_r

        start = self.tray_page * TRAY_PAGE_SIZE
        vis = cards[start: start + TRAY_PAGE_SIZE]

        pad_x = 16
        gap = 12
        avail_w = TRAY_RECT.w - pad_x * 2
        card_w = (avail_w - gap * (TRAY_PAGE_SIZE - 1)) // TRAY_PAGE_SIZE
        base_y = TRAY_RECT.y + 56
        card_h = TRAY_RECT.h - 70
        mouse = self._logical_mouse()
        mini, small, small_b = self.mini[self.size], self.mini_xs[self.size], self.mini_xs_b[self.size]

        for slot, card in enumerate(vis):
            idx = start + slot
            selected = (idx == self.sel_idx)
            playable = card['playable']
            accent = KIND_ACCENT.get(card['kind'], SUN) if playable else (92, 88, 96)

            cx = TRAY_RECT.x + pad_x + slot * (card_w + gap)
            cy = base_y - (6 if selected else 0)
            r = pygame.Rect(cx, cy, card_w, card_h)
            self.mini_rects.append((r, idx))

            if selected:
                glow = r.inflate(6, 6)
                pygame.draw.rect(s, SUN if playable else FROWN, glow, width=2, border_radius=10)

            hovered = r.collidepoint(mouse) and not self.menu
            bg = (CARD_SEL_BG if (selected or hovered) else CARD_BG) if playable else (
                (32, 34, 44) if (selected or hovered) else CARD_DIM_BG)
            pygame.draw.rect(s, bg, r, border_radius=8)
            pygame.draw.rect(s, SUN if (selected and playable) else (FROWN if (selected and not playable) else accent),
                             r, width=3 if selected else 2, border_radius=8)

            # Top miniature header strip
            top_r = pygame.Rect(r.x + 3, r.y + 3, r.w - 6, 34)
            t_bg = (
                min(255, accent[0] // 3 + 16),
                min(255, accent[1] // 3 + 18),
                min(255, accent[2] // 3 + 24),
            ) if playable else (36, 36, 44)
            pygame.draw.rect(s, t_bg, top_r, border_radius=6)

            key_ch = KEYS[idx].upper() if idx < len(KEYS) else '-'
            kp = draw_pill(s, top_r.x + 6, top_r.y + 4, key_ch, self.font_xs_b,
                           fg=(18, 20, 26) if playable else DIM,
                           bg=accent if playable else (58, 58, 66), border=None, pad_x=8, pad_y=1)
            code_txt = self.ellipsize(card['form_code'], self.font_xs_b, top_r.w - kp.w - 20)
            s.blit(self.font_xs_b.render(code_txt, True, INK if playable else DIM_DARK),
                   (kp.right + 8, top_r.y + (top_r.h - self.font_xs_b.get_height()) // 2))

            # Miniature Card Title (20px bold, up to 3 lines)
            ty = top_r.bottom + 8
            t_lines = self.wrap(card['title'], mini, r.w - 20)[:3]
            for li, ln in enumerate(t_lines):
                if li == 2 and len(self.wrap(card['title'], mini, r.w - 20)) > 3:
                    ln = self.ellipsize(ln + '...', mini, r.w - 20)
                s.blit(mini.render(ln, True, INK if playable else DIM), (r.x + 10, ty))
                ty += mini.get_height() + 2

            # Middle cost / roll badge pill (18px bold)
            badge_y = r.bottom - 94
            b_rect = pygame.Rect(r.x + 10, badge_y, r.w - 20, 32)
            pygame.draw.rect(s, PANEL_INSET, b_rect, border_radius=5)
            pygame.draw.rect(s, accent if playable else (64, 62, 70), b_rect, width=1, border_radius=5)
            b_str = self.ellipsize(card['badge'], small_b, b_rect.w - 14)
            bs = small_b.render(b_str, True, WELL if playable else DIM_DARK)
            s.blit(bs, (b_rect.x + 7, b_rect.y + (b_rect.h - bs.get_height()) // 2))

            # Bottom status or dimmed-reason strip (18px)
            foot_r = pygame.Rect(r.x + 8, r.bottom - 56, r.w - 16, 48)
            if playable:
                who_str = self.ellipsize(card['who'], small, foot_r.w - 8)
                s.blit(small.render(who_str, True, DIM), (foot_r.x + 4, foot_r.y + 2))
                cmd = card.get('cmd', '')
                if selected:
                    if cmd.startswith('cards show '):
                        st_txt = 'Enter logs & closes'
                    elif cmd in ('cards close', 'commend skip'):
                        st_txt = 'Enter closes it'
                    elif cmd.startswith('commend pick '):
                        st_txt = 'Enter swaps it'
                    elif cmd.startswith('commend give '):
                        st_txt = 'Enter gives it'
                    else:
                        st_txt = 'SELECTED — Enter to Play'
                        if small_b.size(st_txt)[0] > foot_r.w - 8:
                            st_txt = 'Enter plays it'
                else:
                    st_txt = 'Click to read'
                st_col = SUN if selected else (122, 162, 138)
                s.blit(small_b.render(self.ellipsize(st_txt, small_b, foot_r.w - 8), True, st_col),
                       (foot_r.x + 4, foot_r.y + 23))
            else:
                pygame.draw.rect(s, (46, 26, 28), foot_r, border_radius=5)
                pygame.draw.rect(s, (132, 72, 68), foot_r, width=1, border_radius=5)
                r_lines = self.wrap(card['reason'], small_b, foot_r.w - 12)[:2]
                ry = foot_r.y + (foot_r.h - len(r_lines) * (small_b.get_height())) // 2
                for ln in r_lines:
                    s.blit(small_b.render(self.ellipsize(ln, small_b, foot_r.w - 12), True, FROWN),
                           (foot_r.x + 6, ry))
                    ry += small_b.get_height()

    def _draw_avatar(self, x, y, cls_name, down=False):
        s = self.s
        ck = 'class_' + cls_name.lower().replace(' ', '_')
        if ck not in self.fig:
            self.fig[ck] = img('figures', 'fig_%s_0.png' % ck, scale=(40, 56))
        f = self.fig.get(ck) or self.fig.get('volunteer')
        box = pygame.Rect(x, y, 44, 58)
        band = CLASS_BAND.get(cls_name, RULE) if not down else (72, 72, 78)
        pygame.draw.rect(s, (22, 26, 34), box, border_radius=6)
        pygame.draw.rect(s, band, box, width=2, border_radius=6)
        if f:
            s.blit(f, (x + 2, y + 1))
        else:
            initials = ''.join(w[0] for w in cls_name.split()[:2]).upper()
            pygame.draw.circle(s, band, (box.centerx, box.y + 21), 15)
            ts = self.font_xs_b.render(initials, True, (18, 20, 26))
            s.blit(ts, (box.centerx - ts.get_width() // 2, box.y + 21 - ts.get_height() // 2))
            pygame.draw.rect(s, band, pygame.Rect(box.x + 10, box.y + 39, 24, 13), border_radius=4)

    def _draw_sidebar(self):
        s, w = self.s, self.w
        xs, xs_b, xs_i = (self.font_xs, self.font_xs_b, self.font_xs_i) if self.size == 0 else (self.side_xs, self.side_xs_b, self.side_xs_i)
        draw_framed_panel(s, SIDE_RECT, title='THE VOLUNTEER TEAM', right_text='Day %d' % w.day,
                          accent=RULE_BRIGHT, fill=PANEL, font_hdr=self.font_hdr, font_meta=xs_b)

        x0 = SIDE_RECT.x + 12
        cw = SIDE_RECT.w - 24
        y = SIDE_RECT.y + 54
        self.side_rects = []

        if not w.team:
            empty_r = pygame.Rect(x0, y, cw, 250)
            pygame.draw.rect(s, PANEL_INSET, empty_r, border_radius=8)
            pygame.draw.rect(s, RULE, empty_r, width=1, border_radius=8)
            s.blit(self.font_sm_b.render('Intake Form In Progress', True, SUN), (x0 + 16, y + 16))
            yy = y + 48
            preview = [
                'Name: %s' % (w.form.get('name') or '(pending Box 1)'),
                'Class: %s' % (w.form.get('class') or '(pending Box 2)'),
                'Abilities: %s' % (', '.join('%s %d' % (a, w.form['placed'][a]) for a in rules.ABILITIES if a in w.form.get('placed', {})) or '(pending Box 3)'),
                'Skills: %s' % (', '.join(w.form.get('skills', [])) or '(pending Box 4)'),
                'Team: 3 Lv 1 Volunteers issued on signature.',
            ]
            for ln in [x for p in preview for x in self.wrap(p, xs, cw - 32)]:
                s.blit(xs.render(ln, True, INK), (x0 + 16, yy))
                yy += 28
            return

        acting_hero = w._hero() if (w.screen == 'fight' and w.fight) else None
        for idx, v in enumerate(w.team):
            is_acting = (acting_hero is v)
            v_rect = pygame.Rect(x0, y, cw, 140)
            self.side_rects.append((v_rect, idx))
            v_border = SUN if is_acting else (CLASS_BAND.get(v['class'], RULE) if not v['down'] else DIM_DARK)
            pygame.draw.rect(s, PANEL_HI if is_acting else PANEL_INSET, v_rect, border_radius=8)
            pygame.draw.rect(s, v_border, v_rect, width=2 if is_acting else 1, border_radius=8)

            self._draw_avatar(v_rect.x + 10, v_rect.y + 10, v['class'], down=v['down'])

            nx = v_rect.x + 64
            nm_txt = self.ellipsize(v['name'], self.font_sm_b, 200)
            s.blit(self.font_sm_b.render(nm_txt, True, INK if not v['down'] else DIM), (nx, v_rect.y + 8))

            tag_txt = 'ACTING' if is_acting else ('YOU' if idx == 0 else ('DOWN' if v['down'] else ''))
            if tag_txt:
                tw = xs_b.size(tag_txt)[0] + 16
                draw_pill(s, v_rect.right - 10 - tw, v_rect.y + 7, tag_txt, xs_b,
                          fg=(18, 20, 26) if is_acting else (FROWN if v['down'] else SUN),
                          bg=SUN if is_acting else (36, 40, 52), border=v_border, pad_x=8, pad_y=1)

            meta = 'Lv %d %s · AC %d%s' % (v['level'], v['class'], v['ac'], ' · Sealed item' if w.fight and w.fight.get('signed') == idx else '')
            s.blit(xs.render(self.ellipsize(meta, xs, v_rect.w - 76), True, DIM), (nx, v_rect.y + 33))

            # HP Meter bar (>=18px label)
            hp_ratio = (float(v['hp']) / float(max(1, v['max_hp'])))
            hp_col = WELL if hp_ratio > 0.5 else (SUN if hp_ratio > 0.25 else FROWN)
            thp = v.get('temp_hp', 0)
            hp_lbl = 'HP %d/%d%s' % (v['hp'], v['max_hp'], (' +%d' % thp) if thp else '')
            draw_meter(s, pygame.Rect(nx, v_rect.y + 58, v_rect.w - 76, 24),
                       v['hp'], v['max_hp'], hp_col, hp_lbl, xs_b, temp_val=thp)

            # Row 3: Stars, Spares, Smiles
            r3_y = v_rect.y + 87
            if self.ui.get('star_lit'):
                s.blit(self.ui['star_lit'], (v_rect.x + 12, r3_y + 2))
                sx = v_rect.x + 36
            else:
                sx = v_rect.x + 12
            st_s = xs_b.render('Stars %d/%d' % (v['stars'], rules.STAR_MAX), True, SUN)
            s.blit(st_s, (sx, r3_y))

            sp_s = xs_b.render('Spares %d/%d' % (v['spares'], max(rules.SPARES, v['spares'])), True, WELL if v['spares'] > 1 else FROWN)
            s.blit(sp_s, (v_rect.x + 150, r3_y))

            sm_s = xs_b.render('Smiles %d' % v['smiles'], True, SMILE)
            s.blit(sm_s, (v_rect.right - 12 - sm_s.get_width(), r3_y))

            # Row 4: Frowns + Quirk status
            r4_y = v_rect.y + 112
            fr_col = FROWN if v['frowns'] >= rules.FROWN_WELLNESS else DIM
            s.blit(xs.render('Frowns %d/%d' % (v['frowns'], rules.FROWN_MAX), True, fr_col), (v_rect.x + 12, r4_y))
            if v.get('quirk'):
                q_state = 'On' if v.get('quirk') in ALWAYS_ON else 'Free' if v.get('quirk_uses', 0) == 0 else 'Used'
                q_str = self.ellipsize('%s [%s]' % (v['quirk'], q_state), xs, 250)
                qs = xs.render(q_str, True, (196, 168, 224) if q_state != 'Used' else DIM_DARK)
                s.blit(qs, (v_rect.right - 12 - qs.get_width(), r4_y))

            y += 148

        # Lower Sub-Panel: Active Encounter Foe Meters OR Mission Dossier
        sub_r = pygame.Rect(x0, y + 2, cw, SIDE_RECT.bottom - y - 14)
        if w.fight:
            f = w.fight
            draw_framed_panel(s, sub_r, title='ENCOUNTER · ROUND %d' % f['round'],
                              right_text='%d Up' % sum(1 for x in f['foes'] if not x['down']),
                              accent=FROWN, fill=(26, 28, 38), font_hdr=self.font_hdr, font_meta=xs_b)
            fy = sub_r.y + 50
            avail_h = sub_r.h - 60
            row_h = min(82, max(62, avail_h // max(1, len(f['foes']))))
            for foe in f['foes']:
                fr = pygame.Rect(sub_r.x + 10, fy, sub_r.w - 20, row_h - 6)
                pygame.draw.rect(s, (32, 34, 44) if not foe['down'] else (22, 24, 30), fr, border_radius=6)
                pygame.draw.rect(s, FROWN if not foe['down'] else DIM_DARK, fr, width=1, border_radius=6)

                cone = 20 if f.get('hazard') == f['foes'].index(foe) else 0       # 0.4.12: the Steward's yellow cone
                if cone:
                    pygame.draw.polygon(s, SUN, [(fr.x + 10, fr.y + 23), (fr.x + 17, fr.y + 7), (fr.x + 24, fr.y + 23)])
                rk_s = xs.render('Rk %d · AC %d' % (foe['rank'], foe['ac'] - foe.get('easy', 0)), True, DIM)
                fn = self.ellipsize(_cap_first(foe['name']), xs_b, fr.w - 30 - rk_s.get_width() - cone)      # 0.4.20 (by hand): "The second Wellness officerRk 2"
                s.blit(xs_b.render(fn, True, INK if not foe['down'] else DIM_DARK), (fr.x + 10 + cone, fr.y + 5))
                s.blit(rk_s, (fr.right - 10 - rk_s.get_width(), fr.y + 5))

                m_rect = pygame.Rect(fr.x + 10, fr.bottom - 28, fr.w - 20, 22)
                lbl = 'DOWN (0/%d)' % foe['max'] if foe['down'] else 'HP %d/%d%s' % (foe['hp'], foe['max'], ' · loses a turn' if foe.get('skip') else ' · off balance' if foe.get('worse') or foe.get('off') or foe.get('clip') else '')
                draw_meter(s, m_rect, foe['hp'], foe['max'], FOE_BAR, lbl, xs_b)
                fy += row_h
        else:
            draw_framed_panel(s, sub_r, title='MISSION DOSSIER',
                              right_text='M%d of %d' % (w.mi + 1, len(w.missions)),
                              accent=RULE, fill=(25, 30, 40), font_hdr=self.font_hdr, font_meta=xs_b)
            dy = sub_r.y + 52
            me = w.team[0]
            self.side_rects.append((sub_r, 'dossier'))
            m_title = 'Mission %d: %s' % (w.mi + 1, w.mission.get('Title', 'Cheerwell'))
            s.blit(self.font_sm_b.render(self.ellipsize(m_title, self.font_sm_b, sub_r.w - 28), True, SUN),
                   (sub_r.x + 14, dy))
            dy += 30
            if me.get('club'):
                c_line = 'Club: %s' % me['club']
                s.blit(xs_b.render(self.ellipsize(c_line, xs_b, sub_r.w - 28), True, WELL),
                       (sub_r.x + 14, dy))
                dy += 26
            order_txt = 'Secret Order: "%s"' % (me.get('order') or 'Pending plain envelope.')
            foot_y = sub_r.bottom - 58
            rows = [(ln, xs_i, INK) for ln in self.wrap(order_txt, xs_i, sub_r.w - 28)[:5]]
            rows += [(ln, xs_b, SUN) for ln in ([w.order_says()] if w.order_says() else [])]
            if w.asks_says():                                    # 0.4.10
                rows[0:0] = [({'There is a card for it here.': 'It asks for something. Here.', 'Not yet. Keep an eye open.': 'It asks for something. Not yet.', 'Done this mission.': 'It asked, and you did it.',
                               'Not this mission.': 'It asked. It did not come off.'}.get(w.asks_says(), 'It asked. The chance has gone by.'), xs, WELL)]
            if w.gift_says():
                rows[0:0] = [(w.gift_says(), xs, WELL)]
            if me.get('quirk'):                                  # 0.4.7: what it does, for as long as you have it
                q = [(ln, xs, DIM) for ln in self.wrap('%s: %s' % (me['quirk'], quirk_rule(me['quirk'])), xs, sub_r.w - 28)]
                if dy + 23 * (len(rows) + len(q)) > foot_y - 6:   # 0.4.16 (by hand): "You can read a form", and there it ended. The whole of it is on the file you point at
                    q = [('Quirk: %s. %s' % (me['quirk'], 'Always on.' if me['quirk'] in ALWAYS_ON else 'Used.' if me.get('quirk_uses') else 'Free once.'), xs, DIM)]
                rows += q
            for ln, f, col in rows:
                if dy + 23 > foot_y - 6:
                    break
                s.blit(f.render(ln, True, col), (sub_r.x + 14, dy))
                dy += 23
            pygame.draw.line(s, RULE, (sub_r.x + 14, foot_y - 6), (sub_r.right - 14, foot_y - 6), 1)
            s.blit(xs.render('1-9 / Arrows: Select Card', True, DIM), (sub_r.x + 14, foot_y))
            s.blit(xs.render('Point at a file here to read it', True, DIM), (sub_r.x + 14, foot_y + 23))

    # ---- 0.4.9: point at a file and read it
    def file_lines(self, at):
        """(title, [(line, how)]) for the Volunteer or the dossier you point at. how: head, plain, dim."""
        w, B, S = self.w, sheet.book(), sheet_words()
        W = S['File']
        if at == 'dossier':
            me = w.team[0]
            c = next((x for x in B['Clubs'] if x['Name'] == me.get('club')), None)
            o = [('Your secret order', 'head'), (me.get('order') or 'Still in its envelope.', 'plain')]
            if w.order_says():
                o.append((w.order_says(), 'dim'))
            if c:
                o += [('Your Club: %s (%s)' % (c['Name'], c['Hobby']), 'head'), (_cap_first(w._gift(c['Name']).get('Gives', c['Benefit'])) + '.', 'plain')]
                o += [(w.gift_says(), 'dim')] if w.gift_says() else []
                o += [('Once a mission it asks you to %s. Then you have a Smile, and its gift works twice.' % c['Asks'], 'plain')] + ([(w.asks_says(), 'dim')] if w.asks_says() else [])
                o += [('What would give you away: %s.' % c['FoundBy'], 'plain')]
            if me.get('quirk'):
                o += [('Your Quirk: %s' % me['quirk'], 'head'), (_cap_first(quirk_rule(me['quirk'])), 'plain'), (W['Always' if me['quirk'] in ALWAYS_ON else 'Used' if me.get('quirk_uses') else 'Free'], 'dim')]
            return 'What only you know', o
        v = w.team[at]
        o = [('Level %d %s. Armour class %d, %s, %s.' % (v['level'], v['class'], v['ac'], v['armour'], v['weapon']['name']), 'plain')]
        if at:
            o.append((W['Mate'], 'dim'))
        o += [('Abilities', 'head'), ('   '.join('%s %d (%+d)' % (a, v['scores'][a], rules.mod(v['scores'][a])) for a in rules.ABILITIES), 'plain')]
        o.append(('Best at', 'head'))
        for sk in sorted(B['Skills'], key=lambda s: (-sheet.skill_bonus(v, s), s))[:4]:
            o.append(('%s %+d%s. %s' % (sheet.shown(sk), sheet.skill_bonus(v, sk), ' (trained)' if sk in v['skills'] else '', S['Skills'].get(sk, '')), 'plain'))
        o.append(('What the class can do', 'head'))
        o += [(does(v['class'], lv), 'plain') for lv in range(1, v['level'] + 1) if does(v['class'], lv)]
        if w.fight and w.fight.get('hands'):                    # 0.4.20
            H = [w._name_of(c) for c in w.hand_of(v)]
            o += [('Cards in hand', 'head'), (' and '.join(H) + '. One of them in this fight.' if len(H) > 1 else H[0] + '.' if H else 'None that can still be played in this fight.', 'plain')]
        if v.get('cards_down'):
            o.append(('Shredded, until the tea break: %s.' % ', '.join(w._name_of(c) for c in v['cards_down']), 'dim'))
        if v.get('quirk'):
            o += [('Quirk: %s' % v['quirk'], 'head'), (_cap_first(quirk_rule(v['quirk'])), 'plain'),
                  (W['Always' if v['quirk'] in ALWAYS_ON else 'Free' if not v.get('quirk_uses') else 'UsedMate' if at else 'Used'], 'dim')]
        o.append(('On the file', 'head'))
        o += [(W[x].format(n=v[x.lower()]), 'plain') for x in ('Stars', 'Spares', 'Smiles', 'Frowns')]
        return v['name'], o

    def _draw_file(self, at):
        if at != 'dossier' and at >= len(self.w.team):
            return
        s = self.s
        plain, bold = (self.font_xs, self.font_xs_b) if self.size == 0 else (self.side_xs, self.side_xs_b)
        title, lines = self.file_lines(at)
        width, step, rows = 620, plain.get_linesize() + 1, []
        for text, how in lines:
            if how == 'head':
                rows.append((None, None, None))
            f, col = (bold, SUN) if how == 'head' else (plain, INK if how == 'plain' else WELL)
            rows += [(ln, f, col) for ln in self.wrap(text, f, width - 36)]
        h = 58 + sum(step if ln is not None else 8 for ln, _, _ in rows) + 12
        near = next((r for r, k in self.side_rects if k == at), SIDE_RECT)
        r = pygame.Rect(SIDE_RECT.x - width - 8, max(14, min(near.y, H - 14 - h)), width, min(h, H - 28))
        draw_framed_panel(s, r, title=title, accent=SUN, fill=(24, 28, 38), font_hdr=self.font_hdr, font_meta=bold)
        y = r.y + 52
        for ln, f, col in rows:
            if ln is None:
                y += 8
                continue
            if y + step > r.bottom - 6:
                break
            s.blit(f.render(ln, True, col), (r.x + 18, y))
            y += step

    def _logical_mouse(self):
        if self.win is not None:
            return self.win.to_game(pygame.mouse.get_pos())
        mx, my = pygame.mouse.get_pos()
        dw, dh = self.display_surface.get_size()
        if (dw, dh) == (W, H) or dw <= 0 or dh <= 0:
            return (mx, my)
        return (int(mx * W / dw), int(my * H / dh))

    def draw(self):
        if self.page:
            self.draw_page()
            return
        self.s.fill(BG)
        cards = self.cards()
        self._sync_selection(cards)
        self._draw_header()
        self._draw_log()
        self._draw_full_card_reader(cards)
        self._draw_tray(cards)
        self._draw_sidebar()
        if self.side_at is not None and not self.menu:
            self._draw_file(self.side_at)
        if self.menu:
            self._draw_menu()

    def present(self):
        if self.win is not None:
            self.win.show()
            return
        if self.display_surface is not self.s:
            dw, dh = self.display_surface.get_size()
            if (dw, dh) == (W, H):
                self.display_surface.blit(self.s, (0, 0))
            else:
                pygame.transform.smoothscale(self.s, (dw, dh), self.display_surface)
        pygame.display.flip()

    def motion(self, pos):
        """GEM-561: the mouse lights the card under it and chooses nothing. On the way to PLAY CARD it crosses other cards."""
        at = self._to_logical(pos)
        self.hover = None if self.page else next((idx for r, idx in self.mini_rects if r.collidepoint(at)), None)
        self.side_at = None if self.page or self.menu else next((k for r, k in self.side_rects if r.collidepoint(at)), None)
        if self.page:
            self.page_at = next((i for i, (r, fn) in enumerate(self.page_rects) if r.collidepoint(at)), self.page_at)

    def _to_logical(self, pos):
        dw, dh = self.display_surface.get_size()
        if (dw, dh) == (W, H) or dw <= 0 or dh <= 0:
            return pos
        return (int(pos[0] * W / dw), int(pos[1] * H / dh))

    @staticmethod
    def plain(e):
        """Some keyboards, and programs that press keys for you, send the letter and no key: Enter then comes as '\\r' with key 0. Give it its key."""
        ch = getattr(e, 'unicode', '') or ''
        if ch in BY_LETTER and e.key in (0, None):
            return pygame.event.Event(e.type, dict(e.dict, key=BY_LETTER[ch]))
        return e

    def key(self, e):
        e = self.plain(e)
        w = self.w
        typing = w.screen == 'name' and not self.page and not self.menu
        if getattr(e, 'unicode', '') in ('+', '=', '-') and e.unicode and not typing:
            self.larger(-1 if e.unicode == '-' else 1)
            return
        if e.key == pygame.K_F1:
            self.close_page() if self.page == 'help' else self.open_help()
            return
        if self.page:
            self.page_key(e)
            return
        cards = self.cards()
        self._sync_selection(cards)

        if self.menu:
            self.menu_key(e)
            return
        if e.key == pygame.K_F5:
            self.save_now()
            return
        if e.key == pygame.K_F9:
            self.load_now()
            return
        if e.key == pygame.K_ESCAPE and not self.pending:
            self.menu, self.menu_at = self.shelf is not None, 0  # a page has no menu: it keeps the game itself, and cannot be left
            return

        if self.pending:
            if e.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                self.roll_pending()
            elif e.key == pygame.K_BACKSPACE:
                self.typed = self.typed[:-1]
            elif e.key == pygame.K_ESCAPE:
                if self.pending[2]:
                    self.note = 'Your first die is in, so this card is played.'
                else:
                    self.pending, self.typed = None, ''
            elif e.unicode and e.unicode in 'sS':
                self.sunny_rolls()
            elif e.unicode and e.unicode in '0123456789' and len(self.typed) < 2:
                self.typed += e.unicode
            return

        if w.screen == 'name':
            if e.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                self.activate_selected()
            elif e.key == pygame.K_BACKSPACE:
                self.typed = self.typed[:-1]
            elif e.unicode and e.unicode.isprintable() and len(self.typed) < 24:
                self.typed += e.unicode
            return

        if e.key == pygame.K_LEFT and cards:
            self.select_card((self.sel_idx - 1) % len(cards), cards)
            return
        if e.key in (pygame.K_RIGHT, pygame.K_TAB) and cards:
            step = -1 if (e.key == pygame.K_TAB and (pygame.key.get_mods() & pygame.KMOD_SHIFT)) else 1
            self.select_card((self.sel_idx + step) % len(cards), cards)
            return
        if e.key == pygame.K_PAGEUP and cards:
            self.tray_page = max(0, self.tray_page - 1)
            self.sel_idx = self.tray_page * TRAY_PAGE_SIZE
            return
        if e.key == pygame.K_PAGEDOWN and cards:
            max_p = max(0, (len(cards) - 1) // TRAY_PAGE_SIZE)
            self.tray_page = min(max_p, self.tray_page + 1)
            self.sel_idx = min(len(cards) - 1, self.tray_page * TRAY_PAGE_SIZE)
            return
        if e.key == pygame.K_UP:
            self.turn_story(-3)
            return
        if e.key == pygame.K_DOWN:
            self.turn_story(3)
            return
        if e.key == pygame.K_SPACE:
            self.next_page()
            return
        if e.key == pygame.K_HOME:
            self.top = 0
            return
        if e.key == pygame.K_END:
            self.top = self.lowest
            return
        if e.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
            self.activate_selected()
            return
        if e.key == pygame.K_g and self.go_rect:
            self.go_myself()
            return

        ch = e.unicode.lower() if e.unicode else ''
        if ch and ch in KEYS:
            idx = KEYS.index(ch)
            if idx < len(cards):
                if self.key_sel == idx == self.sel_idx:
                    self.activate_selected()                # the same key a second time
                else:
                    self.select_card(idx, cards)            # the first press only ever shows, card 1 like the rest
                    self.key_sel = idx

    def die_ok(self):
        return self.typed.isdigit() and 1 <= int(self.typed) <= 20

    def sunny_rolls(self):
        self.put_in(None)

    def roll_pending(self):
        """Only 1 to 20 goes in, and the box stays open until then."""
        if self.die_ok():
            self.put_in(int(self.typed))
        else:
            self.note = 'A d20 says 1 to 20.' if self.typed else 'Type the number on your die, or press S and SUNNY rolls it.'
            self.typed = ''

    def put_in(self, n):
        cmd, label, given, what = self.pending
        given, self.typed, self.note = given + [n], '', ''
        want = self.w.wants(cmd, given)
        if want:                                                # a second die, or a second try: asked for by name as well
            self.pending = (cmd, label, given, want)
            return
        self.pending = None
        self.do(cmd, given)

    def click(self, pos):
        lx, ly = self._to_logical(pos)
        if self.page:
            self.page_click((lx, ly))
            self.last_play = pygame.time.get_ticks()             # the second half of a double click plays nothing on the table behind
            return
        cards = self.cards()
        self._sync_selection(cards)
        now = pygame.time.get_ticks()

        if self.menu:
            hit = next((fn for r, fn in self.menu_rects if r.collidepoint((lx, ly))), None)
            if hit:
                self.last_play = now
                hit()
            return

        if self.more_rect and self.more_rect.collidepoint((lx, ly)):
            self.next_page()
            return
        if self.go_rect and self.go_rect.collidepoint((lx, ly)):
            if now - self.last_play >= TWICE:
                self.last_play = now
                self.go_myself()
            return
        if self.play_btn_rect and self.play_btn_rect.collidepoint((lx, ly)):
            if now - self.last_play < TWICE:
                return                                      # the second half of a double click plays nothing
            self.last_play = now
            if self.pending:
                self.roll_pending()
            else:
                self.activate_selected()
            return

        if self.pending:
            for r, n in self.die_rects:
                if r.collidepoint((lx, ly)):
                    self.typed = str(n)
            if self.die_back_rect and self.die_back_rect.collidepoint((lx, ly)):
                self.pending, self.typed = None, ''
            elif self.die_sunny_rect and self.die_sunny_rect.collidepoint((lx, ly)):
                self.sunny_rolls()
            return
        if self.w.screen == 'name' and self.name_btn_rect and self.name_btn_rect.collidepoint((lx, ly)):
            self.typed = NAMES[self.names % len(NAMES)]
            self.names += 1
            return

        if self.page_prev_rect and self.page_prev_rect.collidepoint((lx, ly)) and self.tray_page > 0:
            self.tray_page -= 1
            self.sel_idx = self.tray_page * TRAY_PAGE_SIZE
            return
        if self.page_next_rect and self.page_next_rect.collidepoint((lx, ly)):
            max_p = max(0, (len(cards) - 1) // TRAY_PAGE_SIZE)
            if self.tray_page < max_p:
                self.tray_page += 1
                self.sel_idx = min(len(cards) - 1, self.tray_page * TRAY_PAGE_SIZE)
            return

        # Owner card rule: clicking a miniature card only selects & displays it big; Play Card button plays it.
        for r, idx in self.mini_rects:
            if r.collidepoint((lx, ly)):
                self.select_card(idx, cards)
                self.last_play = -10 ** 6                   # a card was chosen on purpose: the next PLAY CARD is meant
                return

    def wheel(self, dy, pos):
        lx, ly = self._to_logical(pos)
        cards = self.cards()
        if self.menu or self.page or not dy:
            return
        if TRAY_RECT.collidepoint((lx, ly)) and cards:
            max_p = max(0, (len(cards) - 1) // TRAY_PAGE_SIZE)
            self.tray_page = max(0, min(max_p, self.tray_page - (1 if dy > 0 else -1)))      # turns the page; chooses nothing
        else:
            self.turn_story(-2 if dy > 0 else 2)


_WORDS = {}


def sheet_words():
    if not _WORDS:
        _WORDS.update(data('skills'))
    return _WORDS


def _cap_first(s):
    return (s[0].upper() + s[1:]) if s else s


def main():
    import window                               # view/window.py: opens to fit, keeps its shape, F11
    zoom = window.sharp()                       # 0.4.19: before pygame, or Windows has made up its mind
    pygame.init()
    if '--shots' in sys.argv:
        screen = pygame.display.set_mode((W, H))
        v = View(screen, display_surface=screen)
        out_dir = sys.argv[sys.argv.index('--shots') + 1]
        shots(v, out_dir)
        pygame.quit()
        return

    import winicon                              # view/winicon.py: our icon, not the snake
    winicon.put_on('clearance.ico')
    win = window.Window((W, H), zoom=zoom)
    pygame.display.set_caption('CLEARANCE')

    v = View(win.canvas)
    v.win, v.titled = win, True
    v.shelf = saves.Shelf(os.path.dirname(os.path.abspath(SAVE)))
    v.size, v.on_size = read_size(win), keep_size
    v.look_for_saves()                                    # GEM-560: Continue, when a campaign is kept here
    v.open_title()
    clock = pygame.time.Clock()
    while v.running:
        for e in pygame.event.get():
            e = win.event(e)
            if e.type == pygame.QUIT:
                v.ask_to_leave()
            elif e.type == pygame.KEYDOWN and (e.key == pygame.K_F11 or (e.key == pygame.K_RETURN and getattr(e, 'mod', 0) & pygame.KMOD_ALT)):
                win.toggle()
            elif e.type == pygame.MOUSEMOTION:
                v.motion(e.pos)
            elif e.type == pygame.KEYDOWN:
                v.key(e)
            elif e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
                v.click(e.pos)
            elif e.type == pygame.MOUSEWHEEL:
                v.wheel(e.y, win.to_game(pygame.mouse.get_pos()))
        v.draw()
        v.present()
        clock.tick(30)
    pygame.quit()


SIZE_FILE = os.path.join(ROOT, 'saves', 'words.txt')


def read_size(win):
    """The size of the words the player chose, or the one that suits this screen: larger where the table is drawn small."""
    try:
        with open(SIZE_FILE, encoding='utf-8') as f:
            return SIZES.index(f.read().strip())
    except (OSError, ValueError):
        k = win.real.get_width() / float(W) / getattr(win, 'zoom', 1.0)      # as large as it looks: a sharp screen has more dots, not more room
        return 0 if k > .8 else 1 if k > .62 else 2


def keep_size(n):
    try:
        os.makedirs(os.path.dirname(SIZE_FILE), exist_ok=True)
        with open(SIZE_FILE, 'w', encoding='utf-8') as f:
            f.write(SIZES[n])
    except OSError:
        pass                                              # a folder that cannot be written keeps no choice


def _save_gem32_showcase(d):
    """Render targeted 1920x1080 GEM-32 verification shots covering playable, selected, and dimmed cards."""
    os.makedirs(d, exist_ok=True)
    saved = []

    def snap(v, fname):
        v.draw()
        p = os.path.join(d, fname)
        pygame.image.save(v.s, p)
        saved.append(fname)

    surf = pygame.Surface((W, H))

    # 1. Welcome desk (readable cards from day one)
    v = View(surf, World(11))
    snap(v, 'gem32_01_welcome_1080p.png')

    # 2. Class selection tray (page 1 of 2, Morale Officer highlighted)
    for cmd in ('ring', 'style thick', 'dice sunny'):
        v.do(cmd)
    v.typed = 'Dora Quill'
    v.activate_selected()
    v.select_card(3, v.w.card_options())  # Hygienist
    snap(v, 'gem32_02_intake_class_cards.png')

    # 3. Skills Box 4 with dimmed already-selected skill
    v.do('class Hygienist')
    v.do('score auto')
    v.do('skill Athletics')
    cards = v.w.card_options()
    dim_i = next((i for i, c in enumerate(cards) if not c['playable']), 0)
    v.select_card(dim_i, cards)
    snap(v, 'gem32_03_intake_skills_dimmed.png')

    # 4. Mission 1 Briefing scene (playable Check card selected with Play Card [Enter])
    for cmd in ('skill Perception', 'sign', 'envelope', 'begin'):
        v.do(cmd)
    v.select_card(0, v.w.card_options())
    snap(v, 'gem32_04_scene_tray_and_reader.png')

    # 5. Scene with dimmed completed Once choice + dimmed gated choice (M1 s3 stamp queue)
    v.do('pick read')
    cards = v.w.card_options()
    dim_i = next((i for i, c in enumerate(cards) if not c['playable']), 0)
    v.select_card(dim_i, cards)
    snap(v, 'gem32_05_scene_dimmed_completed.png')

    v.do('pick go')
    v.do('pick stair')
    cards_s3 = v.w.card_options()
    gated_i = next((i for i, c in enumerate(cards_s3) if not c['playable']), 0)
    v.select_card(gated_i, cards_s3)
    snap(v, 'gem32_06_scene_dimmed_gated_reason.png')

    # 6. Combat cards & HP meters (M1 s4 Hygiene Units: playable attack + dimmed downed foe & spent feature)
    v.do('pick join')
    v.do('pick gentle')
    v.select_card(0, v.w.card_options())
    snap(v, 'gem32_07_fight_cards_and_meters.png')

    # Down one unit and spend a feature/quirk so combat tray shows dimmed cards with reasons
    v.w.fight['foes'][1]['hp'] = 0
    v.w.fight['foes'][1]['down'] = True
    v.w.team[0]['quirk_uses'] = 1
    v._last_state_sig = None
    cards_f = v.w.card_options()
    down_i = next((i for i, c in enumerate(cards_f) if not c['playable']), 0)
    v.select_card(down_i, cards_f)
    snap(v, 'gem32_08_fight_dimmed_down_and_spent.png')

    # 7. Debrief with dimmed Star Review (<5 Smiles reason) AND playable Star Review (>=6 Smiles)
    v2 = View(surf, World(42))
    for cmd in ('ring', 'style thick', 'dice sunny', 'name Hester', 'class Archivist', 'score auto',
                'skill Forms', 'skill Investigation', 'sign', 'envelope', 'begin'):
        v2.do(cmd)
    v2.said += v2.w.goto('end')
    v2.w.team[0]['smiles'] = 2
    v2.do('order not')
    cards_d = v2.w.card_options()
    rev_dim_i = next((i for i, c in enumerate(cards_d) if not c['playable']), 0)
    v2.select_card(rev_dim_i, cards_d)
    snap(v2, 'gem32_09_debrief_dimmed_review_reason.png')

    v2.w.team[0]['smiles'] = 6
    v2._last_state_sig = None
    cards_d2 = v2.w.card_options()
    v2.select_card(0, cards_d2)
    snap(v2, 'gem32_10_debrief_playable_review.png')

    # 8. Own-dice tabletop d20 entry prompt on full-size card
    v3 = View(surf, World(7))
    for cmd in ('ring', 'style thick', 'dice own', 'name Pippa', 'class Technician', 'score auto',
                'skill Forms', 'skill Investigation', 'sign', 'envelope', 'begin'):
        v3.do(cmd)
    v3.select_card(0, v3.w.card_options())
    v3.activate_selected()
    v3.typed = '17'
    snap(v3, 'gem32_11_own_dice_prompt.png')

    return saved


def shots(v, d):
    import random
    os.makedirs(d, exist_ok=True)
    v.w = World(11)
    v._last_state_sig = None
    seen, n, r = set(), 0, random.Random(4)
    plan = ['ring', 'style thick', 'dice sunny', 'name Dora Quill', 'class Hygienist', 'score auto',
            'skill Athletics', 'skill Perception', 'sign', 'envelope', 'begin']
    while v.w.screen != 'over' and n < 600:
        key = v.w.screen + (':M%d_%s' % (v.w.mi + 1, v.w.scene) if v.w.scene and v.w.screen in ('scene', 'fight') else '')
        v.draw()
        if key not in seen:
            seen.add(key)
            pygame.image.save(v.s, os.path.join(d, '%02d_%s.png' % (len(seen), key.replace(':', '_'))))
        o = v.w.options()
        if not o:
            break
        cmd = plan.pop(0) if plan else next(
            (c for want in ('next', 'fight hit', 'pick truth', 'pick go', 'pick granny', 'pick door',
                            'pick close', 'pick gentle', 'pick give')
             for _, c in o if c.startswith(want)),
            r.choice(o)[1]
        )
        if cmd == 'name ?':
            cmd = 'name Dora Quill'
        v.do(cmd)
        n += 1
    v.draw()
    pygame.image.save(v.s, os.path.join(d, '%02d_end.png' % (len(seen) + 1)))
    extra = _save_gem32_showcase(d)
    print('shots:', len(seen) + 1, 'gem32_showcase:', len(extra))


if __name__ == '__main__':
    main()
