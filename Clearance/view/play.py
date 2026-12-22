r"""CLEARANCE in its own 1080p tabletop card window (CLR-03 + GEM-32 readable cards).
Draws clearance.world.World (shared rules module with play_text.py); decides zero game rules.
Controls:
  - Hover lights a miniature card. A click (or Left/Right/Tab, or 1-9/a-z) chooses it & shows it full size
  - Click 'PLAY CARD [Enter]' on the full-size card (or press Enter, or press the same number key again): play card
  - Dimmed unplayable cards can be highlighted and read in full, showing why they cannot currently be played
  - Type name + Enter on Box 1, or click 'Suggest a name'; type or click a d20 (1-20) in Own-Dice mode
  - Up/Down or Wheel scrolls transcript
  - The game saves itself after every card. F5 keeps a save of your own, F9 goes back to it, Esc opens a small menu
CLI:
  python view/play.py                  interactive 1920x1080 window (auto-fits smaller displays)
  python view/play.py --shots DIR      headless dummy-driver campaign & GEM-32 showcase 1920x1080 PNG renders"""
import json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..'))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

if '--shots' in sys.argv or '--headless' in sys.argv:
    os.environ['SDL_VIDEODRIVER'] = 'dummy'
os.environ.setdefault('PYGAME_HIDE_SUPPORT_PROMPT', '1')

import pygame
from clearance.world import World
from clearance import rules, saves

ART = os.path.join(ROOT, '..', 'art')
if not os.path.isdir(ART):
    ART = os.path.join(ROOT, 'art')
SAVE = os.path.join(ROOT, 'saves', 'clearance.json')            # the one file of 0.4.2; the PC window keeps its saves on v.shelf now
SAVE_PILL = 'F5 Save · F9 Load · Esc Menu'               # the browser copy sets its own (web/main.py)
AUTO = os.path.join(ROOT, 'saves', 'clearance_autosave.json')

W, H = 1920, 1080
KEYS = '123456789abcdefghijklmnopqrstuvwxyz'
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
    'Debrief': (232, 194, 96),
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


class View(object):
    def __init__(self, screen, w=None, display_surface=None):
        self.s = screen
        self.display_surface = display_surface or screen
        self.w = w or World(int.from_bytes(os.urandom(2), 'big'))
        # GEM-32 strict >= 18px typography floor at 1920x1080 (zero fonts < 18px)
        faces = 'segoeui,dejavusans,arial'
        self.font_xs = pygame.font.SysFont(faces, 18)
        self.font_xs_b = pygame.font.SysFont(faces, 18, bold=True)
        self.font_xs_i = pygame.font.SysFont(faces, 18, italic=True)
        self.font_sm = pygame.font.SysFont(faces, 20)
        self.font_sm_b = pygame.font.SysFont(faces, 20, bold=True)
        self.font_body = pygame.font.SysFont(faces, 22)
        self.font_hdr = pygame.font.SysFont(faces, 22, bold=True)
        self.font_card_title = pygame.font.SysFont(faces, 26, bold=True)
        self.font_title = pygame.font.SysFont(faces, 32, bold=True)

        self.said = self.first_words()
        self.shelf = None                 # GEM-560: the saves on this PC (saves.Shelf, over the studio's savekit), set by main(); None on a page
        self.kept = []                    # the campaigns kept there, newest first: the Continue cards on the first screen
        self.home = ''                    # what the first screen is called after "Go home"
        self.menu = False                 # Esc's small menu
        self.menu_rects = []
        self.running = True
        self.hover = None                 # the card under the mouse: lit, never chosen
        self.key_sel = None               # the card a number key showed last: only the same key again plays it
        self.last_play = -10 ** 6         # when a click last played a card
        self.name_btn_rect = None
        self.names = 0
        self.die_rects = []
        self.die_back_rect = None
        self.typed = ''
        self.pending = None
        self.note = ''
        self.sel_idx = 0
        self.tray_page = 0
        self.scroll = 0
        self._last_state_sig = None

        self.mini_rects = []
        self.play_btn_rect = None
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
            'GLADHAVEN MUNICIPAL INTAKE — LEVEL 39 DESK',
            'Click a miniature form card in the bottom tray to read its full text on the right, then press PLAY CARD [Enter].',
        ]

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
        if self.w.screen != 'welcome' or not self.kept:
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
            self.pending, self.typed, self.scroll, self.home, self.menu = None, '', 0, '', False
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
        self.pending, self.typed, self.scroll, self.home, self.menu, self.note = None, '', 0, home, False, ''
        self.hover = self.key_sel = None
        self.look_for_saves()

    def go_home(self):
        """The Go home card: the debrief is kept as it stands, and Continue opens it again."""
        if not self.autosave():
            return                                                # it could not be kept, so nobody is sent home
        who, last = saves.who(self.w), self.w.mi + 1 >= len(self.w.missions)
        self.first_screen('Gladhaven campaign complete' if last else 'Home for today',
                          ["%s's file is kept. Continue opens it at the same debrief." % who])

    def ask_to_leave(self):
        """The window's own X: the menu first, so that no mission ends by a slip. With the menu up, it closes."""
        if self.menu or self.shelf is None or self.w.screen in saves.BEFORE_NAME:
            self.running = False
        else:
            self.menu = True

    # ---------------------------------------------------------------- the small menu
    def menu_items(self):
        out = [('Carry on', 'Esc', self.menu_close)]
        if saves.can_keep(self.w):
            out += [('Save here', 'F5', self.menu_save), ('Back to the first screen', '3', self.menu_home)]
        return out + [('Leave the game', str(len(out) + 1), self.menu_leave)]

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
        if e.key in (pygame.K_ESCAPE, pygame.K_RETURN, pygame.K_KP_ENTER):
            self.menu_close()
        elif e.key == pygame.K_F5:
            self.menu_save()
        elif e.unicode and e.unicode in '1234':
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
            pygame.draw.rect(s, CARD_SEL_BG if r.collidepoint(mouse) else CARD_BG, r, border_radius=8)
            pygame.draw.rect(s, SUN if r.collidepoint(mouse) else RULE, r, width=2, border_radius=8)
            s.blit(self.font_sm_b.render('%d   %s' % (i + 1, words), True, INK), (r.x + 18, r.y + 12))
            if not key.isdigit():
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
        return (self.w.screen, self.w.mi, self.w.scene, len(cards), tuple(c['cmd'] for c in cards if c['playable']))

    def _sync_selection(self, cards):
        sig = self._state_sig(cards)
        if sig != self._last_state_sig:
            self._last_state_sig = sig
            first_play = next((i for i, c in enumerate(cards) if c['playable']), 0)
            self.sel_idx = first_play
            self.key_sel = self.hover = None
            self.tray_page = self.sel_idx // TRAY_PAGE_SIZE
            self.scroll = 0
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

    def rolls(self, cmd, label):
        return cmd.startswith(('fight hit', 'fight talk', 'fight act')) or (cmd.startswith('pick ') and '[' in label)

    def choose(self, cmd, label=''):
        self.key_sel = None
        if cmd.startswith('carry '):
            self.carry_on(cmd.split(' ', 1)[1])
            return
        if cmd == 'end' and self.shelf is not None:
            self.go_home()
            return
        if self.w.own_dice and self.rolls(cmd, label):
            self.pending, self.typed = (cmd, label), ''
            return
        self.do(cmd)

    def activate_selected(self):
        cards = self.cards()
        self._sync_selection(cards)
        if not cards:
            return False
        if self.w.screen == 'name':
            if self.typed.strip():
                nm = self.typed.strip()
                self.typed = ''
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

    def do(self, cmd):
        before = self.w.screen
        self.said += self.w.act(cmd)
        self.said = self.said[-240:]
        self.scroll = 0
        self.home = ''
        if self.autosave() and self.shelf is not None and self.w.screen == 'debrief' and before != 'debrief':
            self.note = 'Autosaved.'

    def title(self):
        w = self.w
        if w.screen == 'over' and w.mi + 1 < len(w.missions):
            return 'Home for today'
        if w.screen == 'welcome' and self.home:
            return self.home
        if w.screen in ('scene', 'fight') and w.scene:
            return w.mission['Scenes'][w.scene]['Title']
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
            'over': 'Gladhaven campaign complete',
        }.get(w.screen, 'Gladhaven')

    def _zone_badge_text(self):
        w = self.w
        if w.screen == 'fight' and w.fight:
            return 'MISSION %d · ENCOUNTER ROUND %d' % (w.mi + 1, w.fight['round'])
        if w.screen == 'scene':
            return 'MISSION %d · %s · DAY %d' % (w.mi + 1, w.mission.get('Title', 'GLADHAVEN').upper(), w.day)
        if w.screen == 'debrief':
            return 'MISSION %d DEBRIEF · LEVEL 38' % (w.mi + 1)
        return 'GLADHAVEN VOLUNTEER INTAKE · LEVEL 39'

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
            # Procedural Gladhaven sunburst & municipal grid banner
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

    def _draw_log(self):
        s = self.s
        scroll_hint = ('Scrolled +%d (Down/End for latest)' % self.scroll) if self.scroll > 0 else 'Up/Down or Wheel: Scroll'
        draw_framed_panel(s, LOG_RECT, title='DISPATCH & TRANSCRIPT', right_text=scroll_hint,
                          accent=RULE, fill=PANEL, font_hdr=self.font_hdr, font_meta=self.font_xs)

        body_r = pygame.Rect(LOG_RECT.x + 18, LOG_RECT.y + 52, LOG_RECT.w - 36, LOG_RECT.h - 66)
        fh = self.font_body.get_height() + 5
        lines = []
        for raw in self.said:
            if not raw:
                lines.append(('', INK, False))
                continue
            is_cmd = raw.startswith('> ')
            col = (
                SUN if (raw.startswith(('SUNNY', '"')) or (raw.isupper() and len(raw) > 3))
                else WELL if raw.startswith('[ROLL]')
                else FROWN if ('frowns at' in raw or 'loses a star' in raw or 'out of the fight' in raw)
                else SMILE if ('smiles at' in raw or 'Act Commendation' in raw)
                else (216, 226, 242) if is_cmd
                else INK
            )
            for ln in self.wrap(raw, self.font_body, body_r.w - 14):
                lines.append((ln, col, is_cmd))

        fit = max(1, body_r.h // fh)
        max_scroll = max(0, len(lines) - fit)
        self.scroll = max(0, min(self.scroll, max_scroll))
        if self.scroll > 0:
            vis = lines[max(0, len(lines) - fit - self.scroll): len(lines) - self.scroll]
        else:
            vis = lines[-fit:]

        yy = body_r.y
        for ln, col, is_cmd in vis:
            if ln:
                if ln.startswith('[ROLL]'):
                    bg_r = pygame.Rect(body_r.x, yy - 1, body_r.w, fh - 2)
                    pygame.draw.rect(s, (24, 38, 34), bg_r, border_radius=4)
                elif is_cmd:
                    pygame.draw.line(s, SUN, (body_r.x + 2, yy + 3), (body_r.x + 2, yy + fh - 5), 3)
                s.blit(self.font_body.render(ln, True, col), (body_r.x + (10 if is_cmd else 4), yy))
            yy += fh

    def _draw_full_card_reader(self, cards):
        s, w = self.s, self.w
        count_txt = ('Card %d of %d' % (self.sel_idx + 1, len(cards))) if cards else 'No Active Cards'
        draw_framed_panel(s, READER_RECT, title='FULL-SIZE CARD READER', right_text=count_txt,
                          accent=RULE_BRIGHT, fill=PANEL, font_hdr=self.font_hdr, font_meta=self.font_xs)
        self.play_btn_rect = self.name_btn_rect = self.die_back_rect = None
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

        # Top Gladhaven Form stamp band
        band_r = pygame.Rect(c_rect.x + 4, c_rect.y + 4, c_rect.w - 8, 48)
        band_bg = (
            min(255, accent[0] // 3 + 18),
            min(255, accent[1] // 3 + 20),
            min(255, accent[2] // 3 + 26),
        )
        pygame.draw.rect(s, band_bg, band_r, border_radius=7)
        k_pill = draw_pill(s, band_r.x + 10, band_r.y + 8, '[%s]' % key_ch, self.font_sm_b,
                           fg=(20, 22, 28) if playable else DIM, bg=accent if playable else (52, 54, 62), border=None)
        f_surf = self.font_sm_b.render(card['form_code'], True, INK if playable else DIM)
        s.blit(f_surf, (k_pill.right + 10, band_r.y + (band_r.h - f_surf.get_height()) // 2))

        kind_txt = card['kind'].upper() if playable else ('DIMMED · ' + card['kind'].upper())
        kw = self.font_xs_b.size(kind_txt)[0] + 20
        draw_pill(s, band_r.right - 10 - kw, band_r.y + 9, kind_txt, self.font_xs_b,
                  fg=accent if playable else FROWN, bg=(24, 28, 36), border=accent)

        # Card Title (26px bold, up to 2 lines)
        yy = band_r.bottom + 12
        title_lines = self.wrap(card['title'], self.font_card_title, c_rect.w - 32)[:2]
        for ln in title_lines:
            s.blit(self.font_card_title.render(ln, True, INK if playable else DIM), (c_rect.x + 16, yy))
            yy += self.font_card_title.get_height() + 2

        # Framed Actor & Mechanics Box
        yy = max(yy + 4, band_r.bottom + 82)
        mech_r = pygame.Rect(c_rect.x + 14, yy, c_rect.w - 28, 120)
        pygame.draw.rect(s, PANEL_INSET, mech_r, border_radius=6)
        pygame.draw.rect(s, RULE if playable else (68, 66, 74), mech_r, width=1, border_radius=6)

        actor_line = self.ellipsize('Actor: %s' % card['who'], self.font_sm_b, mech_r.w - 190)
        s.blit(self.font_sm_b.render(actor_line, True, SUN if playable else DIM), (mech_r.x + 12, mech_r.y + 8))
        bw = self.font_xs_b.size(card['badge'])[0] + 20
        draw_pill(s, mech_r.right - 10 - bw, mech_r.y + 7, card['badge'], self.font_xs_b,
                  fg=WELL if playable else DIM, bg=(30, 38, 46), border=accent)

        det_y = mech_r.y + 38
        for ln in self.wrap(card['detail'], self.font_xs, mech_r.w - 24)[:3]:
            s.blit(self.font_xs.render(ln, True, INK if playable else DIM), (mech_r.x + 12, det_y))
            det_y += self.font_xs.get_height() + 2

        # Perforation tear line
        perf_y = mech_r.bottom + 12
        for px in range(c_rect.x + 16, c_rect.right - 20, 16):
            pygame.draw.line(s, RULE, (px, perf_y), (px + 9, perf_y), 1)

        # Full Card Body (22px, up to 4 lines)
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
            self.die_back_rect = draw_pill(s, c_rect.x + 14, body_y + 86, 'Put the card back  [Esc]', self.font_xs_b, fg=DIM, bg=CARD_BG, border=RULE)
        for ln in [] if self.pending else self.wrap(card['body'], self.font_body, c_rect.w - 32)[:4]:
            s.blit(self.font_body.render(ln, True, INK if playable else DIM), (c_rect.x + 16, body_y))
            body_y += self.font_body.get_height() + 3

        # Input box (Box 1 name or Own-Dice d20 prompt) OR Unplayable Reason Banner OR SUNNY Footer Note
        foot_y = c_rect.bottom - 122
        if self.pending:
            p_box = pygame.Rect(c_rect.x + 14, foot_y - 4, c_rect.w - 28, 52)
            pygame.draw.rect(s, (46, 38, 24), p_box, border_radius=6)
            pygame.draw.rect(s, SUN, p_box, width=2, border_radius=6)
            prompt = 'Own d20 (1-20, or Enter for SUNNY):  %s_' % self.typed
            s.blit(self.font_sm_b.render(self.ellipsize(prompt, self.font_sm_b, p_box.w - 20), True, SUN),
                   (p_box.x + 10, p_box.y + 12))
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
        else:
            ny = foot_y - 2
            for ln in self.wrap(card['sunny_note'], self.font_xs_i, c_rect.w - 32)[:2]:
                s.blit(self.font_xs_i.render(ln, True, DIM), (c_rect.x + 16, ny))
                ny += self.font_xs_i.get_height() + 2

        # Bottom Action CTA Button (Play Card [Enter] or Dimmed Reason)
        btn_r = pygame.Rect(c_rect.x + 14, c_rect.bottom - 58, c_rect.w - 28, 46)
        self.play_btn_rect = btn_r
        mouse = self._logical_mouse()
        hovered = btn_r.collidepoint(mouse)

        if self.pending:
            pygame.draw.rect(s, (226, 176, 66) if hovered else (198, 150, 52), btn_r, border_radius=8)
            pygame.draw.rect(s, INK, btn_r, width=2, border_radius=8)
            b_lbl = 'CONFIRM d20 ROLL  [Enter]' if self.typed else 'LET SUNNY ROLL  [Enter]'
            bs = self.font_hdr.render(b_lbl, True, (20, 22, 28))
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
        hdr_title = 'MINIATURE CARD TRAY  (%d Playable%s)' % (
            n_play, (', %d Dimmed' % n_dim) if n_dim else '')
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
            t_lines = self.wrap(card['title'], self.font_sm_b, r.w - 20)[:3]
            for li, ln in enumerate(t_lines):
                if li == 2 and len(self.wrap(card['title'], self.font_sm_b, r.w - 20)) > 3:
                    ln = self.ellipsize(ln + '...', self.font_sm_b, r.w - 20)
                s.blit(self.font_sm_b.render(ln, True, INK if playable else DIM), (r.x + 10, ty))
                ty += self.font_sm_b.get_height() + 2

            # Middle cost / roll badge pill (18px bold)
            badge_y = r.bottom - 94
            b_rect = pygame.Rect(r.x + 10, badge_y, r.w - 20, 32)
            pygame.draw.rect(s, PANEL_INSET, b_rect, border_radius=5)
            pygame.draw.rect(s, accent if playable else (64, 62, 70), b_rect, width=1, border_radius=5)
            b_str = self.ellipsize(card['badge'], self.font_xs_b, b_rect.w - 14)
            bs = self.font_xs_b.render(b_str, True, WELL if playable else DIM_DARK)
            s.blit(bs, (b_rect.x + 7, b_rect.y + (b_rect.h - bs.get_height()) // 2))

            # Bottom status or dimmed-reason strip (18px)
            foot_r = pygame.Rect(r.x + 8, r.bottom - 56, r.w - 16, 48)
            if playable:
                who_str = self.ellipsize(card['who'], self.font_xs, foot_r.w - 8)
                s.blit(self.font_xs.render(who_str, True, DIM), (foot_r.x + 4, foot_r.y + 2))
                st_txt = 'SELECTED — Enter to Play' if selected else 'Click to read'
                st_col = SUN if selected else (122, 162, 138)
                s.blit(self.font_xs_b.render(self.ellipsize(st_txt, self.font_xs_b, foot_r.w - 8), True, st_col),
                       (foot_r.x + 4, foot_r.y + 23))
            else:
                pygame.draw.rect(s, (46, 26, 28), foot_r, border_radius=5)
                pygame.draw.rect(s, (132, 72, 68), foot_r, width=1, border_radius=5)
                r_lines = self.wrap(card['reason'], self.font_xs_b, foot_r.w - 12)[:2]
                ry = foot_r.y + (foot_r.h - len(r_lines) * (self.font_xs_b.get_height())) // 2
                for ln in r_lines:
                    s.blit(self.font_xs_b.render(self.ellipsize(ln, self.font_xs_b, foot_r.w - 12), True, FROWN),
                           (foot_r.x + 6, ry))
                    ry += self.font_xs_b.get_height()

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
        draw_framed_panel(s, SIDE_RECT, title='THE VOLUNTEER TEAM', right_text='Day %d' % w.day,
                          accent=RULE_BRIGHT, fill=PANEL, font_hdr=self.font_hdr, font_meta=self.font_xs_b)

        x0 = SIDE_RECT.x + 12
        cw = SIDE_RECT.w - 24
        y = SIDE_RECT.y + 54

        if not w.team:
            empty_r = pygame.Rect(x0, y, cw, 190)
            pygame.draw.rect(s, PANEL_INSET, empty_r, border_radius=8)
            pygame.draw.rect(s, RULE, empty_r, width=1, border_radius=8)
            s.blit(self.font_sm_b.render('Intake Form In Progress', True, SUN), (x0 + 16, y + 16))
            yy = y + 48
            preview = [
                'Name: %s' % (w.form.get('name') or '(pending Box 1)'),
                'Class: %s' % (w.form.get('class') or '(pending Box 2)'),
                'Skills: %s' % (', '.join(w.form.get('skills', [])) or '(pending Box 4)'),
                'Team: 3 Lv 1 Volunteers issued on signature.',
            ]
            for ln in preview:
                s.blit(self.font_xs.render(self.ellipsize(ln, self.font_xs, cw - 32), True, INK), (x0 + 16, yy))
                yy += 28
            return

        acting_hero = w._hero() if (w.screen == 'fight' and w.fight) else None
        for idx, v in enumerate(w.team):
            is_acting = (acting_hero is v)
            v_rect = pygame.Rect(x0, y, cw, 140)
            v_border = SUN if is_acting else (CLASS_BAND.get(v['class'], RULE) if not v['down'] else DIM_DARK)
            pygame.draw.rect(s, PANEL_HI if is_acting else PANEL_INSET, v_rect, border_radius=8)
            pygame.draw.rect(s, v_border, v_rect, width=2 if is_acting else 1, border_radius=8)

            self._draw_avatar(v_rect.x + 10, v_rect.y + 10, v['class'], down=v['down'])

            nx = v_rect.x + 64
            nm_txt = self.ellipsize(v['name'], self.font_sm_b, 200)
            s.blit(self.font_sm_b.render(nm_txt, True, INK if not v['down'] else DIM), (nx, v_rect.y + 8))

            tag_txt = 'ACTING' if is_acting else ('YOU' if idx == 0 else ('DOWN' if v['down'] else ''))
            if tag_txt:
                tw = self.font_xs_b.size(tag_txt)[0] + 16
                draw_pill(s, v_rect.right - 10 - tw, v_rect.y + 7, tag_txt, self.font_xs_b,
                          fg=(18, 20, 26) if is_acting else (FROWN if v['down'] else SUN),
                          bg=SUN if is_acting else (36, 40, 52), border=v_border, pad_x=8, pad_y=1)

            meta = 'Lv %d %s · AC %d' % (v['level'], v['class'], v['ac'])
            s.blit(self.font_xs.render(meta, True, DIM), (nx, v_rect.y + 33))

            # HP Meter bar (>=18px label)
            hp_ratio = (float(v['hp']) / float(max(1, v['max_hp'])))
            hp_col = WELL if hp_ratio > 0.5 else (SUN if hp_ratio > 0.25 else FROWN)
            thp = v.get('temp_hp', 0)
            hp_lbl = 'HP %d/%d%s' % (v['hp'], v['max_hp'], (' +%d' % thp) if thp else '')
            draw_meter(s, pygame.Rect(nx, v_rect.y + 58, v_rect.w - 76, 24),
                       v['hp'], v['max_hp'], hp_col, hp_lbl, self.font_xs_b, temp_val=thp)

            # Row 3: Stars, Spares, Smiles
            r3_y = v_rect.y + 87
            if self.ui.get('star_lit'):
                s.blit(self.ui['star_lit'], (v_rect.x + 12, r3_y + 2))
                sx = v_rect.x + 36
            else:
                sx = v_rect.x + 12
            st_s = self.font_xs_b.render('Stars %d/%d' % (v['stars'], rules.STAR_MAX), True, SUN)
            s.blit(st_s, (sx, r3_y))

            sp_s = self.font_xs_b.render('Spares %d/%d' % (v['spares'], rules.SPARES), True, WELL if v['spares'] > 1 else FROWN)
            s.blit(sp_s, (v_rect.x + 150, r3_y))

            sm_s = self.font_xs_b.render('Smiles %d' % v['smiles'], True, SMILE)
            s.blit(sm_s, (v_rect.right - 12 - sm_s.get_width(), r3_y))

            # Row 4: Frowns + Quirk status
            r4_y = v_rect.y + 112
            fr_col = FROWN if v['frowns'] >= rules.FROWN_WELLNESS else DIM
            s.blit(self.font_xs.render('Frowns %d/%d' % (v['frowns'], rules.FROWN_MAX), True, fr_col), (v_rect.x + 12, r4_y))
            if v.get('quirk'):
                q_state = 'Free' if v.get('quirk_uses', 0) == 0 else 'Used'
                q_str = self.ellipsize('%s [%s]' % (v['quirk'], q_state), self.font_xs, 250)
                qs = self.font_xs.render(q_str, True, (196, 168, 224) if q_state == 'Free' else DIM_DARK)
                s.blit(qs, (v_rect.right - 12 - qs.get_width(), r4_y))

            y += 148

        # Lower Sub-Panel: Active Encounter Foe Meters OR Mission Dossier
        sub_r = pygame.Rect(x0, y + 2, cw, SIDE_RECT.bottom - y - 14)
        if w.fight:
            f = w.fight
            draw_framed_panel(s, sub_r, title='ENCOUNTER · ROUND %d' % f['round'],
                              right_text='%d Up' % sum(1 for x in f['foes'] if not x['down']),
                              accent=FROWN, fill=(26, 28, 38), font_hdr=self.font_hdr, font_meta=self.font_xs_b)
            fy = sub_r.y + 50
            avail_h = sub_r.h - 60
            row_h = min(82, max(62, avail_h // max(1, len(f['foes']))))
            for foe in f['foes']:
                fr = pygame.Rect(sub_r.x + 10, fy, sub_r.w - 20, row_h - 6)
                pygame.draw.rect(s, (32, 34, 44) if not foe['down'] else (22, 24, 30), fr, border_radius=6)
                pygame.draw.rect(s, FROWN if not foe['down'] else DIM_DARK, fr, width=1, border_radius=6)

                fn = self.ellipsize(_cap_first(foe['name']), self.font_xs_b, fr.w - 130)
                s.blit(self.font_xs_b.render(fn, True, INK if not foe['down'] else DIM_DARK), (fr.x + 10, fr.y + 5))
                rk_s = self.font_xs.render('Rk %d · AC %d' % (foe['rank'], foe['ac']), True, DIM)
                s.blit(rk_s, (fr.right - 10 - rk_s.get_width(), fr.y + 5))

                m_rect = pygame.Rect(fr.x + 10, fr.bottom - 28, fr.w - 20, 22)
                lbl = 'DOWN (0/%d)' % foe['max'] if foe['down'] else 'HP %d/%d' % (foe['hp'], foe['max'])
                draw_meter(s, m_rect, foe['hp'], foe['max'], FOE_BAR, lbl, self.font_xs_b)
                fy += row_h
        else:
            draw_framed_panel(s, sub_r, title='MISSION DOSSIER',
                              right_text='M%d of %d' % (w.mi + 1, len(w.missions)),
                              accent=RULE, fill=(25, 30, 40), font_hdr=self.font_hdr, font_meta=self.font_xs_b)
            dy = sub_r.y + 52
            me = w.team[0]
            m_title = 'Mission %d: %s' % (w.mi + 1, w.mission.get('Title', 'Gladhaven'))
            s.blit(self.font_sm_b.render(self.ellipsize(m_title, self.font_sm_b, sub_r.w - 28), True, SUN),
                   (sub_r.x + 14, dy))
            dy += 30
            if me.get('club'):
                c_line = 'Club: %s' % me['club']
                s.blit(self.font_xs_b.render(self.ellipsize(c_line, self.font_xs_b, sub_r.w - 28), True, WELL),
                       (sub_r.x + 14, dy))
                dy += 26
            order_txt = 'Secret Order: "%s"' % (me.get('order') or 'Pending plain envelope.')
            for ln in self.wrap(order_txt, self.font_xs_i, sub_r.w - 28)[:5]:
                s.blit(self.font_xs_i.render(ln, True, INK), (sub_r.x + 14, dy))
                dy += 23
            foot_y = sub_r.bottom - 58
            pygame.draw.line(s, RULE, (sub_r.x + 14, foot_y - 6), (sub_r.right - 14, foot_y - 6), 1)
            s.blit(self.font_xs.render('1-9 / Arrows: Select Card', True, DIM), (sub_r.x + 14, foot_y))
            s.blit(self.font_xs.render('Play Card [Enter]: Execute Action', True, DIM), (sub_r.x + 14, foot_y + 23))

    def _logical_mouse(self):
        mx, my = pygame.mouse.get_pos()
        dw, dh = self.display_surface.get_size()
        if (dw, dh) == (W, H) or dw <= 0 or dh <= 0:
            return (mx, my)
        return (int(mx * W / dw), int(my * H / dh))

    def draw(self):
        self.s.fill(BG)
        cards = self.cards()
        self._sync_selection(cards)
        self._draw_header()
        self._draw_log()
        self._draw_full_card_reader(cards)
        self._draw_tray(cards)
        self._draw_sidebar()
        if self.menu:
            self._draw_menu()

    def present(self):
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
        self.hover = next((idx for r, idx in self.mini_rects if r.collidepoint(at)), None)

    def _to_logical(self, pos):
        dw, dh = self.display_surface.get_size()
        if (dw, dh) == (W, H) or dw <= 0 or dh <= 0:
            return pos
        return (int(pos[0] * W / dw), int(pos[1] * H / dh))

    def key(self, e):
        w = self.w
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
            self.menu = self.shelf is not None              # a page has no menu: it keeps the game itself, and cannot be left
            return

        if self.pending:
            if e.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                self.roll_pending()
            elif e.key == pygame.K_BACKSPACE:
                self.typed = self.typed[:-1]
            elif e.key == pygame.K_ESCAPE:
                self.pending, self.typed = None, ''
            elif e.unicode and e.unicode.isdigit() and len(self.typed) < 2:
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
            self.scroll += 3
            return
        if e.key == pygame.K_DOWN:
            self.scroll = max(0, self.scroll - 3)
            return
        if e.key == pygame.K_END:
            self.scroll = 0
            return
        if e.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
            self.activate_selected()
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

    def roll_pending(self):
        cmd = self.pending[0]
        if self.typed.isdigit() and 1 <= int(self.typed) <= 20:
            self.w.dice.forced = [int(self.typed)]
            self.said.append('(You roll %s.)' % self.typed)
        self.pending, self.typed = None, ''
        self.do(cmd)

    def click(self, pos):
        lx, ly = self._to_logical(pos)
        cards = self.cards()
        self._sync_selection(cards)
        now = pygame.time.get_ticks()

        if self.menu:
            hit = next((fn for r, fn in self.menu_rects if r.collidepoint((lx, ly))), None)
            if hit:
                self.last_play = now
                hit()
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
        if self.menu or not dy:
            return
        if TRAY_RECT.collidepoint((lx, ly)) and cards:
            max_p = max(0, (len(cards) - 1) // TRAY_PAGE_SIZE)
            self.tray_page = max(0, min(max_p, self.tray_page - (1 if dy > 0 else -1)))      # turns the page; chooses nothing
        else:
            self.scroll = max(0, self.scroll + (2 if dy > 0 else -2))


def _cap_first(s):
    return (s[0].upper() + s[1:]) if s else s


def main():
    pygame.init()
    if '--shots' in sys.argv:
        screen = pygame.display.set_mode((W, H))
        v = View(screen, display_surface=screen)
        out_dir = sys.argv[sys.argv.index('--shots') + 1]
        shots(v, out_dir)
        pygame.quit()
        return

    info = pygame.display.Info()
    win_w, win_h = W, H
    if info.current_w and info.current_h and (info.current_w < W or info.current_h < H):
        scale = min((info.current_w - 60) / float(W), (info.current_h - 80) / float(H))
        scale = max(0.6, min(1.0, scale))
        win_w, win_h = int(W * scale), int(H * scale)
    disp = pygame.display.set_mode((win_w, win_h), pygame.RESIZABLE)
    canvas = disp if (win_w, win_h) == (W, H) else pygame.Surface((W, H))
    pygame.display.set_caption('CLEARANCE')
    ico = img('clearance_icon_32.png')
    if ico:
        pygame.display.set_icon(ico)

    v = View(canvas, display_surface=disp)
    v.shelf = saves.Shelf(os.path.dirname(os.path.abspath(SAVE)))
    v.look_for_saves()                                    # GEM-560: Continue, when a campaign is kept here
    clock = pygame.time.Clock()
    while v.running:
        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                v.ask_to_leave()
            elif e.type == pygame.VIDEORESIZE:
                disp = pygame.display.set_mode((max(960, e.w), max(540, e.h)), pygame.RESIZABLE)
                v.display_surface = disp
                if disp.get_size() == (W, H):
                    v.s = disp
                elif v.s is disp:
                    v.s = pygame.Surface((W, H))
            elif e.type == pygame.MOUSEMOTION:
                v.motion(e.pos)
            elif e.type == pygame.KEYDOWN:
                v.key(e)
            elif e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
                v.click(e.pos)
            elif e.type == pygame.MOUSEWHEEL:
                v.wheel(e.y, pygame.mouse.get_pos())
        v.draw()
        v.present()
        clock.tick(30)
    pygame.quit()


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
