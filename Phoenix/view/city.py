"""Children of the Rift: Elysium Drift and the dive, in a window (NetRunner 12-14, RIFT-00). A FIRST SCREEN: it draws what
phoenix/city.py and phoenix/metasphere.py say and listens; no rule lives here. It is not the campaign (view/play.py is).

Run:  python view/city.py [--seed 7] [--load]   click a choice or press its key (1-9, 0, then a-z), or Up, Down and Enter
                                          Page Up or the wheel reads back; it saves itself after every move; F5, F9, Esc (door.py)
      python view/city.py --shots DIR     (no window: plays a few days by itself and saves a picture of each kind of screen)
A dive job from the wall opens the dive here; what the dive comes to is what the job comes to.
Dexter's plates are used when they are in art/ (look_<name>.png); until a district has its own, it borrows the nearest look.
Dexter 12-14 (RIFT-12): a district's own day or night card (art/look_d_<district>_<day|night>.png) is its plate when it is there;
Tab swaps the words for the city's map (view/citymap.py); a click on a district you can walk to walks there.
NOT here yet: saving inside a dive, the crew's sheets, buying, a hunt or street trouble as a fight (the engine raises them; this prints them).
"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
if '--shots' in sys.argv:
    os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
    os.environ.setdefault('SDL_AUDIODRIVER', 'dummy')

import pygame  # noqa: E402

from phoenix import city, metasphere, needs, rules, saves  # noqa: E402
sys.path.insert(0, HERE)
import divemap  # noqa: E402  Dexter's node map of the dive
import citymap  # noqa: E402  Dexter's map of the city (RIFT-09): Tab shows it
import door  # noqa: E402  GEM-532: the first screen, the saves and the way out

W, H = 1024, 720
SIDE = 250
INK, DIM, NEON, CYAN, AMBER, GREEN = (236, 240, 245), (130, 136, 154), (255, 70, 170), (70, 210, 255), (255, 170, 70), (110, 255, 165)
BG, PANEL, RULE, RED = (10, 10, 18), (11, 11, 16), (60, 58, 78), (255, 90, 90)      # Dexter's ART-DIRECTION_v1; green is the Breach only
KEYS = '1234567890abcdefghijklmnopqrstuvwxyz'
FIXED = ('sleep', 'story', 'out')    # the choices that always sit on key 0
TOP_DIVE = (0, 0, 0, 250)           # where the dive's map sits (x, y, -, height)
LOOK = {'the-melted-circuit': 'circuit', 'the-underveil': 'underveil', 'the-outer-districts': 'drift', 'the-upper-spires': 'tower',
        'the-forgotten-plaza': 'plaza', 'the-blacklight-shipping-yards': 'yards', 'the-riftnet': 'net'}  # Dexter's plates (art/look_<name>.png)
SQ_LOOK = {'q41': 'q41_block9', 'q42': 'q42_crate', 'q43': 'q43_wall',
           'q44': 'q44_landing', 'q45': 'q45_shoes', 'q46': 'q46_auction'}   # Dexter RIFT-23: side-quest plates before the choice
TINT = {'circuit': ((20, 8, 30), (120, 30, 110)), 'underveil': ((18, 8, 24), (110, 40, 90)), 'drift': ((10, 14, 30), (30, 40, 70)), 'plaza': ((10, 14, 30), (30, 40, 70)),
        'tower': ((14, 10, 30), (90, 40, 120)), 'yards': ((6, 12, 20), (20, 80, 110)), 'net': ((4, 10, 24), (40, 120, 200))}   # when a plate is missing
BAND_INK = {'Hunted': RED, 'Hostile': RED, 'Wary': AMBER, 'Neutral': DIM, 'Known': INK, 'Trusted': CYAN, 'Sworn': CYAN}


# Dexter RIFT-21: a story day is read as pages, with the day's picture above the words (RIFT-20, RIFT-14, CS-A1). A line that opens a
# part names it ("KEY-1. THE PRICE OF GOING DOWN"); the descent's three looks and its camp are found by their own words.
STORY_LOOK = {'KEY-1': 'key1_chair', 'KEY-2': 'vault43_engine', 'VOICE-1': 'voice1_cellar', 'VOICE-2': 'voice2_mast',
              'REASON-1': 'reason1_table', 'REASON-2': 'reason2_thin', 'VOICE-0': 'voice1_cellar', 'REASON-0': 'guard1_mark',
              'THE DESCENT': 'vault43_shaft', 'CS-A1': 'a1_roof',
              'RES-1': 'res1_rollcall', 'GUARD-1': 'guard1_mark', 'SYN-1': 'syn1_collection', 'ZION-1': 'zion1_file'}   # RIFT-16's missions (Dexter RIFT-20 looks)
DESCENT_LOOKS = ('vault43_shaft', 'vault43_flooded', 'vault43_tide')
CUT_A1 = {'1': 'a1_roof', '2': 'a1_spire_lit', '3': 'a1_key', '4': 'a1_spire_out', '5': None, '6': 'a1_spire_lit'}   # CS-A1's shots (Dexter's pictures)
PAGE_PIC = 300                       # the picture's band at the top of a story page


def story_sections(lines, first):
    """[(look, [lines])]: a new section wherever a line opens a part, the descent, a descent round or the camp."""
    try:
        D = needs.W()['Parts']['DESCENT']
        looks = [r['Look'] for r in D['Rounds']]
        camp = D.get('Camp', '')
    except Exception:
        looks, camp = [], ''
    out = [(STORY_LOOK.get(first, 'key1_chair'), [])]
    for ln in lines:
        if ln.startswith('-- Day'):                                   # play note: the new day belongs to the city's log, not the story's page
            break
        head = ln.split('.')[0].strip()
        pic = None
        if head in STORY_LOOK and (ln.startswith(head + '.') or ln == head):
            pic = STORY_LOOK[head]
        elif ln in looks:
            pic = DESCENT_LOOKS[looks.index(ln) % 3]
        elif camp and ln == camp:
            pic = 'vault43_engine'
        if pic and out[-1][1] and pic != out[-1][0]:
            out.append((pic, []))
        elif pic:
            out[-1] = (pic, out[-1][1])
        out[-1][1].append(ln)
    return [x for x in out if x[1]]


SAVE = os.path.join(HERE, '..', 'saves', 'city.json')     # RIFT-23: F5 saves the city, F9 loads it


def warn_first(label):
    """GEM-531: what cannot be undone is said first, so it is read before the press however long the choice is."""
    if 'ACT ENDS TONIGHT' in label:
        label = 'THE ACT ENDS TONIGHT. ' + label.replace(', and the ACT ENDS TONIGHT', '').replace('; the ACT ENDS TONIGHT', '')
    return label


class View(object):
    kind = 'city'
    NOT_YET = 'Come out of the dive first: the city saves, the net does not.'
    LEAVE = 'Your game is kept as it stands. Go on opens it here again.'
    LEAVE_NOW = 'Come out of the dive first if you want to keep it. The city is kept as it was before you went under, and the dive starts over.'

    def __init__(self, screen, seed=7, c=None):
        self.screen = screen
        self.font, self.small, self.big = pygame.font.Font(None, 25), pygame.font.Font(None, 21), pygame.font.Font(None, 38)
        self.c = c if c is not None else city.new_city(seed=seed, credits=city.COLD_CREDITS)   # R15 addendum 5: New Game straight into act 1 is the cold start; RIFT-23: or the prelude's crew
        self.d = None                      # the dive, while the crew is under
        self.said = list(self.c['log'])    # what the last thing done printed
        self.buttons, self.pics = [], {}
        self.hits, self.t = [], 0.0        # the dive map's nodes, for a click; seconds, for its flow
        self.map_on, self.map_hits = False, []   # Dexter RIFT-12: the city's map in place of the words (Tab)
        self.pages, self.page_at = [], 0         # Dexter RIFT-21: a story day's pages, and the one being read
        self.part_read = None                    # the story part the pages are of (kept with the game)
        self.keep, self.ask, self.note = None, None, None      # GEM-532: door.Keeper, a question, a word
        self.at = None                     # GEM-531: the choice under the arrow keys or the pointer, by its place in options()
        self.pointer = None                # where the pointer was: it chooses only once it moves
        self.big_map, self.cut_off, self.tall_rows, self.tall_fit = False, False, [], 10
        self.back_up = None                # reading back: the first line on the tall page, or None

    # -------------------------------------------------------------- what can be done, and doing it
    def options(self):
        if self.d:
            return metasphere.options(self.d)
        return [o for o in city.options(self.c)]

    def do(self, cmd):
        if cmd is None:
            return
        if cmd == 'log:up':
            return self.read_back(-1)
        self.at, self.back_up = None, None
        self.really(cmd)
        if self.keep and not self.d:                                   # after every move; not under the net (the dive is one sitting)
            self.keep.moved(self)

    # -------------------------------------------------------------- GEM-532: what the keeper asks of this window
    def now(self):
        if self.d:
            return None                                                # the city as it was before the dive stays on the shelf
        return saves.city_state(self.c, self.said, (self.part_read, self.page_at) if self.pages else None), saves.city_place(self.c)

    def back(self, c, state):
        self.c, self.d, self.pages, self.page_at = c, None, [], 0
        self.said = list(state.get('Said') or []) or list(c['log'][-3:])
        self.at, self.back_up, self.map_on = None, None, False
        if state.get('Page'):                                          # in the middle of a story day: at the same page
            self.part_read = state['Page'][0]
            self.pages = self.paginate(story_sections(self.said, self.part_read))
            self.page_at = min(int(state['Page'][1]), len(self.pages) - 1)

    def tell(self, words):
        door.note(self, words)

    def shut(self):
        """Esc closes what is open over the city first."""
        if self.pages:
            self.pages, self.page_at = [], 0
            if self.keep:
                self.keep.moved(self)
        elif self.back_up is not None:
            self.back_up = None
        elif self.map_on:
            self.map_on = False
        else:
            return False
        return True

    def read_back(self, n):
        """GEM-531: the words of the day on a tall page of their own, from the first line. n: pages on (1) or back (-1)."""
        if self.back_up is None:
            if n < 0 and self.cut_off:
                self.back_up = 0
            return
        self.back_up = max(0, self.back_up + n * (self.tall_fit - 2))
        if n > 0 and self.back_up >= len(self.tall_rows):
            self.back_up = None

    def really(self, cmd):
        if self.d:
            self.said = metasphere.act(self.d, cmd)
            if self.d['over']:
                if self.d.get('loose_page_used'):
                    city.use_thing(self.c, 'q46')
                city.sync_things(self.c)
                result, seen = city.dive_result(self.d)
                tail = ['', 'THE DIVE IS OVER: %s.' % {'out': 'you came out', 'through': 'you went through the Gate', 'dumped': 'all of you were dumped'}.get(self.d['over'], self.d['over'])]
                self.d = None
                self.said = self.said + tail + city.act(self.c, 'job dive', result=result)
            return
        if cmd in ('job dive', 'job dive chair'):
            j = self.c['job']['dive']
            use_chair = (cmd == 'job dive chair') or city.pop_armed_thing(self.c, 'q45')
            if cmd == 'job dive chair':
                city.use_thing(self.c, 'q45')
            elif not use_chair and city.has_thing(self.c, 'q45') and any(
                    h.get('integrity') is not None and h['integrity'] < rules.integrity_max(h['hp_max'], rules.prof(h['level']), h.get('net_native', False))
                    for h in self.c['crew']):
                use_chair = city.use_thing(self.c, 'q45')
            self.d = metasphere.start(metasphere.generate(j['seed'], j['depth'], j['owner']), self.c['crew'], seed=j['seed'],
                                      chair=use_chair, loose_page=city.has_thing(self.c, 'q46'), thimble=city.has_thimble(self.c))
            self.said = list(self.d['log'])
            return
        self.said = city.act(self.c, cmd)
        if cmd.startswith(('need ', 'mission ')) and self.said:       # Dexter RIFT-21: the day is read as pages (missions too, NetRunner 19:12)
            self.part_read = cmd.split()[1]
            self.pages = self.paginate(story_sections(self.said, self.part_read))
            self.page_at = 0

    def paginate(self, sections):
        """[(look, [wrapped lines])]: each section cut into pages that fit under the picture. The act's end (CS-A1) is a cut, not a
        page of stage directions: one page a shot, its picture only, the cards in white on black (play note)."""
        mw = W
        fh = self.font.get_height() + 3
        room = max(4, (H - PAGE_PIC - 70) // fh)
        pages = []
        for look, lines in sections:
            if look == 'a1_roof':
                said = []
                for raw in lines:
                    t = raw.strip()
                    shot = t[:2] if len(t) > 2 and t[0].isdigit() and t[1] == '.' else None
                    if shot:
                        pic = CUT_A1.get(t[0])
                        pages.append((pic, [], 'shot'))
                    elif t.startswith('- Card:'):
                        pages.append((None, [(t[len('- Card:'):].strip().strip('"'), INK)], 'card'))
                    elif t:
                        said.append(raw)
                for raw in said:                                      # the title line and the flags carried: one plain page after the cut
                    wrapped = [(l, self.ink(raw)) for l in self.wrap(raw, self.font, mw - 60)]
                    if pages and pages[-1][2] == 'after':
                        pages[-1][1].extend(wrapped)
                    else:
                        pages.append(('a1_spire_lit', wrapped, 'after'))
                continue
            cur = []
            for raw in lines:                                         # a paragraph is never cut between two pages unless it alone is too long
                para = [(l, self.ink(raw)) for l in (self.wrap(raw, self.font, mw - 60) if raw else [''])]
                if cur and len(cur) + len(para) > room:
                    pages.append((look, cur, 'page')); cur = []
                while len(para) > room:
                    pages.append((look, para[:room], 'page')); para = para[room:]
                cur += para
            if cur:
                pages.append((look, cur, 'page'))
        return pages

    def read_on(self):
        self.page_at += 1
        if self.page_at >= len(self.pages):
            self.pages, self.page_at = [], 0
        if self.keep:
            self.keep.moved(self)

    def key(self, ev):
        k5 = getattr(ev, 'key', None)
        if self.back_up is not None and not self.pages:    # the tall page: Page Up and Down turn it, anything else puts it away
            if k5 in (pygame.K_PAGEUP, pygame.K_UP):
                return self.read_back(-1)
            if k5 in (pygame.K_PAGEDOWN, pygame.K_DOWN, pygame.K_SPACE):
                return self.read_back(1)
            self.back_up = None
            return
        if self.pages:                     # Dexter RIFT-21: Space, Enter, PgDn or any key reads on; PgUp goes back; Esc closes the day
            k = getattr(ev, 'key', None)
            if k == pygame.K_ESCAPE:
                self.pages, self.page_at = [], 0
            elif k in (pygame.K_PAGEUP, pygame.K_UP, pygame.K_LEFT, pygame.K_BACKSPACE):
                self.page_at = max(0, self.page_at - 1)
            else:
                self.read_on()
            return
        if getattr(ev, 'key', None) == pygame.K_TAB:   # Dexter RIFT-12: the city's map, up and away
            self.map_on, self.at = not self.map_on, None
            return
        if k5 == pygame.K_PAGEUP:                          # GEM-531: the words that did not fit
            return self.read_back(-1)
        if k5 in (pygame.K_UP, pygame.K_DOWN, pygame.K_RETURN, pygame.K_KP_ENTER) and not self.big_map:
            o = self.options()                             # GEM-531: Up and Down go from choice to choice, and each is shown whole
            live = [i for i, x in enumerate(o) if x['cmd'] is not None]
            if not live:
                return
            if k5 in (pygame.K_RETURN, pygame.K_KP_ENTER):
                return self.do(o[self.at]['cmd']) if self.at in live else None
            step = 1 if k5 == pygame.K_DOWN else -1
            self.at = live[(live.index(self.at) + step) % len(live)] if self.at in live else live[0 if step == 1 else -1]
            return
        if self.big_map:                                   # the map has the whole of the lower screen: no choice is on it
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
        if self.pages:                     # Dexter RIFT-21: a click reads on
            return self.read_on()
        if self.back_up is not None:
            return self.read_back(1)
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
    def clip_choice(self, x, max_w):
        """Clip a multi-line option label to a single line <= max_w px while keeping any '(... DC XX ...)' tag and '[odds]' tail intact."""
        tail = ''
        if x.get('odds'):
            tail = '   [%d%% Full, %d%% Half, %d%% Fewer]' % (x['odds']['Full'], x['odds']['Half'], x['odds']['Fewer'])
        elif x.get('pct') is not None:
            tail = '   [%d%%]' % x['pct']
        raw_head = warn_first(x['label'].strip()).replace('STORY (it takes the day): ', 'STORY: ').replace(' (it takes the day)', '')
        if self.small.size(raw_head + tail)[0] <= max_w:
            return raw_head + tail
        m_dc = re.search(r'\((?:[^()]*\bDC \d+[^()]*)\)', raw_head)
        if m_dc:
            dc_tag = ' ' + m_dc.group(0)
            if max_w - self.small.size(' ...' + dc_tag + tail)[0] < 140:
                m_num = re.search(r'\bDC \d+\b', dc_tag)
                dc_tag = (' (check round, %s)' % m_num.group(0)) if ('check round' in dc_tag and m_num) else ((' (%s)' % m_num.group(0)) if m_num else '')
            head = (raw_head[:m_dc.start()].rstrip() + ' ' + raw_head[m_dc.end():].lstrip()).strip()
            while head and self.small.size(head.rstrip(' ,.;:') + ' ...' + dc_tag + tail)[0] > max_w:
                head = head[:-1]
            return head.rstrip(' ,.;:') + ' ...' + dc_tag + tail
        head = raw_head
        while head and self.small.size(head.rstrip(' ,.;:') + ' ...' + tail)[0] > max_w:
            head = head[:-1]
        return head.rstrip(' ,.;:') + ' ...' + tail

    def whole(self, x):
        """A choice with none of its words cut, and its odds."""
        tail = ''
        if x.get('odds'):
            tail = '   [%d%% Full, %d%% Half, %d%% Fewer]' % (x['odds']['Full'], x['odds']['Half'], x['odds']['Fewer'])
        elif x.get('pct') is not None:
            tail = '   [%d%%]' % x['pct']
        return warn_first(x['label'].strip()) + tail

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

    def draw_page(self):
        """Dexter RIFT-21: one page of a story day: the day's picture in a band across the top, the words under it, the side as ever."""
        s = self.screen
        s.fill(BG)
        mw = W                             # the page has the whole window: it is read, not played
        look, lines, kind = self.pages[self.page_at]
        if kind in ('shot', 'card'):                                  # the cut: the whole window is the shot; a card is white words on black
            s.fill((0, 0, 0))
            if look:
                self.plate(look, (0, 0, W, H))
            for i, (ln, col) in enumerate(lines):
                t = self.big.render(ln, True, (255, 255, 255))
                s.blit(t, ((W - t.get_width()) // 2, H // 2 - 20 + i * 44))
            hint = 'Space' if self.page_at + 1 < len(self.pages) else 'Space: back to the city'
            s.blit(self.small.render(hint, True, DIM), (W - 24 - self.small.size(hint)[0], H - 30))
            self.buttons = []
            return
        self.plate(look, (0, 0, mw, PAGE_PIC))
        pygame.draw.line(s, RULE, (0, PAGE_PIC), (mw, PAGE_PIC), 2)
        fh = self.font.get_height() + 3
        y = PAGE_PIC + 18
        for ln, col in lines:
            s.blit(self.font.render(ln, True, col), (30, y))
            y += fh
        hint = ('Space: read on   PgUp: back   (%d of %d)' % (self.page_at + 1, len(self.pages))) if self.page_at + 1 < len(self.pages) else ('PgUp: back   Space: back to the city' if self.page_at else 'Space: back to the city')
        s.blit(self.small.render(hint, True, AMBER), (mw - 24 - self.small.size(hint)[0], H - 30))
        self.buttons = []

    def draw(self):
        self.big_map = False
        if self.pages:                     # Dexter RIFT-21: a story day being read
            self.draw_page()
        else:
            self.draw_city()
        door.toast(self.screen, self, W - SIDE, 6)
        if self.ask:
            self.ask.draw(self.screen, over=True)

    def draw_city(self):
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
            sq_open = next((q for q in city.quests_here(c) if q['Id'] in c['heard'] and SQ_LOOK.get(q['Id'])), None)
            if sq_open and os.path.exists(os.path.join(HERE, '..', 'art', 'look_%s.png' % SQ_LOOK[sq_open['Id']])):
                look = SQ_LOOK[sq_open['Id']]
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
            hint = ('F5 save   F9 go back   Esc leave   ' if self.keep else '') + ('Tab: the words' if self.map_on else 'Tab: the map')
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
            label = warn_first(x['label'].strip())
            if x.get('odds'):
                label += '   [%d%% Full, %d%% Half, %d%% Fewer]' % (x['odds']['Full'], x['odds']['Half'], x['odds']['Fewer'])
            elif x.get('pct') is not None:
                label += '   [%d%%]' % x['pct']
            wr = self.wrap(label, self.small, mw - 70)
            lines.append((key, x, wr))
        lh = self.small.get_height() + 2
        need = sum(len(wr) * lh + 4 for _, _, wr in lines)
        self.shown_whole = None
        need_cut, hover_full = False, None
        most = int((H - 10 - (top + 10)) * 0.62)                 # RIFT-30 (Dexter 14:06): the choices keep to the lower part, so what just happened stays readable
        if need > most:                                          # too many: each choice on one line, cut with '...', its odds kept at the end
            short = []
            for key, x, wr in lines:
                if len(wr) > 1:
                    wr = [self.clip_choice(x, mw - 70)]
                short.append((key, x, wr))
            lines = short
            need_cut = True
            need = sum(len(wr) * lh + 4 for _, _, wr in lines)
        y = H - 10 - need
        top_of_choices = y
        room = top_of_choices - 14 - (top + 10)
        tall = self.back_up is not None and not self.map_on
        self.big_map = self.map_on and not d and room < citymap.MIN_H    # GEM-531: 26 choices left the map no room at all, and the window closed
        if self.big_map or tall:
            lines, top_of_choices = [], H - 4
            room = top_of_choices - 14 - (top + 10)
            y = H
        mouse = pygame.mouse.get_pos()
        moved, self.pointer = self.pointer is not None and mouse != self.pointer, mouse
        for i, (key, x, wr) in enumerate(lines):
            hgt = len(wr) * lh + 4
            rect = pygame.Rect(10, y, mw - 20, hgt)
            live = x['cmd'] is not None
            if moved and rect.collidepoint(mouse):
                self.at = i
            if i == self.at:
                pygame.draw.rect(s, (40, 30, 62), rect)
                if need_cut and wr[0] != self.whole(x):
                    hover_full = self.shown_whole = self.whole(x)                       # RIFT-27: a cut choice shows whole above while it is the one chosen
            sub_choice = x['label'].startswith('  ')
            s.blit(self.small.render(key + '.', True, AMBER if live else DIM), (16 + (14 if sub_choice else 0), y + 2))
            for k, ln in enumerate(wr):
                col = (RED if ln.startswith('THE ACT ENDS') else GREEN if 'Breach Point' in x['label'] else INK) if live else DIM
                s.blit(self.small.render(ln, True, col), (44 + (14 if sub_choice else 0), y + 2 + k * lh))
            if live:
                self.buttons.append((rect, x['cmd']))
            y += hgt
        if moved and self.at is not None and not (lines and pygame.Rect(10, top_of_choices, mw - 20, H).collidepoint(mouse)):
            self.at = None                                           # the pointer has left the choices
        pygame.draw.line(s, RULE, (10, top_of_choices - 6), (mw - 10, top_of_choices - 6))
        # what just happened: the newest lines that fit between the plate and the choices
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
        fit = max(0, room // fh)
        self.cut_off = False
        if tall:                           # GEM-531: the whole of the day's words, from the first line, on a page as tall as the window
            self.tall_rows, self.tall_fit = out, fit - 1
            self.back_up = min(self.back_up, max(0, len(out) - self.tall_fit))
            more = len(out) - self.back_up - self.tall_fit
            out = out[self.back_up:self.back_up + self.tall_fit]
            hint = 'Page Down: read on (%d more line%s)' % (more, '' if more == 1 else 's') if more > 0 else 'Space: back to the choices'
            s.blit(self.small.render(hint, True, AMBER), (mw - 20 - self.small.size(hint)[0], H - 24))
        elif len(out) > fit:               # RIFT-30 (Dexter 14:06): out[-0:] is the WHOLE list, so a full choice list drew every line over it
            self.cut_off = True
            self.tall_rows, self.tall_fit = out, max(4, (H - 28 - (top + 10)) // fh - 1)
            above = len(out) - max(0, fit - 1)
            out = ([('... %d lines above: Page Up, the wheel, or press here' % above, AMBER)] + (out[-(fit - 1):] if fit > 1 else [])) if fit else []
            if fit:
                self.buttons.append((pygame.Rect(16, top + 8, mw - 40, fh), 'log:up'))
        yy = top + 10
        for ln, col in out:
            s.blit(self.font.render(ln, True, col), (20, yy))
            yy += fh
        if not d and not tall and not self.map_on and top_of_choices - 14 - (yy + 10) >= 250:     # Dexter RIFT-12 play note: few words leave the
            self.map_hits = citymap.draw(s, (10, yy + 10, mw - 20, top_of_choices - 14 - (yy + 10)), c, self.t, self.font, self.small)   # middle empty: the map fills it
        if hover_full:                     # RIFT-27, GEM-531: the whole of the choice under the pointer or the arrow keys, just above the
            full = self.wrap(hover_full, self.font, mw - 60)                            # choices, however little room the words have
            box = pygame.Rect(10, top_of_choices - 12 - len(full) * fh - 10, mw - 20, len(full) * fh + 10)
            pygame.draw.rect(s, (24, 18, 34), box, border_radius=6)
            pygame.draw.rect(s, AMBER, box, 1, border_radius=6)
            for i, ln in enumerate(full):
                s.blit(self.font.render(ln, True, INK), (box.x + 10, box.y + 6 + i * fh))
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
        unused_things = sum(1 for t in c.get('things', []) if not t.get('used'))
        if (c['shards'] or unused_things) and y <= H - 28:
            y += 10
            bits = []
            if c['shards']:
                bits.append('Shards: %d' % len(c['shards']))
            if unused_things:
                bits.append('Things: %d' % unused_things)
            s.blit(self.small.render('   '.join(bits), True, DIM), (x0, y))
            y += 20
        if need_cut and lines and y <= H - 70:                       # GEM-531: how to read a choice that is cut, with or without a mouse
            s.blit(self.small.render('Up, Down: a choice, whole', True, DIM), (x0, H - 48))
            s.blit(self.small.render('Enter: take it', True, DIM), (x0, H - 28))


def main(seed=None, load=False):
    door.run('city', seed=seed, load=load)


def loop(screen, v, keep):
    """The city's window, until the player leaves. Returns where to: 'quit', 'front' or 'open:<save>' (view/door.py)."""
    pygame.display.set_caption('Children of the Rift: Elysium Drift')
    v.keep = keep
    if keep.fresh:                                                     # a new city is kept from its first morning
        keep.moved(v)
    clock = pygame.time.Clock()
    while True:
        for ev in pygame.event.get():
            left = door.event(v, ev)
            if left is None:
                handle(v, ev)
            elif not left:
                return keep.leave
        v.t += clock.get_time() / 1000.0
        v.draw()
        pygame.display.flip()
        clock.tick(30)


def handle(v, ev):
    if ev.type == pygame.KEYDOWN:
        v.key(ev)
    elif ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
        v.click(ev.pos)
    elif ev.type == pygame.MOUSEWHEEL and v.pages:                     # Dexter RIFT-21: the wheel turns the story's pages
        if ev.y > 0:
            v.page_at = max(0, v.page_at - 1)
        elif ev.y < 0:
            v.read_on()
    elif ev.type == pygame.MOUSEWHEEL:                                 # GEM-531: and the day's words
        v.read_back(-1 if ev.y > 0 else 1)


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
    seed = int(sys.argv[sys.argv.index('--seed') + 1]) if '--seed' in sys.argv else None      # GEM-532: a new city is a new one
    if '--shots' in sys.argv:
        print('shots:', shots(sys.argv[sys.argv.index('--shots') + 1], 7 if seed is None else seed))
    else:
        main(seed, load='--load' in sys.argv)
