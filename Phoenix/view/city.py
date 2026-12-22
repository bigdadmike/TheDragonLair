"""Children of the Rift: Elysium Drift and the dive, in a window (NetRunner 12-14, RIFT-00). A FIRST SCREEN: it draws what
phoenix/city.py and phoenix/metasphere.py say and listens; no rule lives here. It is not the campaign (view/play.py is).

Run:  python view/city.py [--seed 7] [--load]   click a choice or press its key (1-9, 0, then a-z), or Up, Down and Enter
                                          Page Up or the wheel reads back; it saves itself after every move; F5, F9, Esc (door.py)
      python view/city.py --shots DIR     (no window: plays a few days by itself and saves a picture of each kind of screen)
A dive job from the wall opens the dive here; what the dive comes to is what the job comes to.
Dexter's plates are used when they are in art/ (look_<name>.png); until a district has its own, it borrows the nearest look.
Dexter 12-14 (RIFT-12): a district's own day or night card (art/look_d_<district>_<day|night>.png) is its plate when it is there;
Tab swaps the words for the city's map (view/citymap.py); a click on a district you can walk to walks there.
NOT here yet: saving inside a dive, the crew's sheets, buying.
"""
import copy
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
if '--shots' in sys.argv:
    os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
    os.environ.setdefault('SDL_AUDIODRIVER', 'dummy')

import pygame  # noqa: E402

from phoenix import act2, city, metasphere, missions2, needs, nights, rules, saves  # noqa: E402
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
           'q44': 'q44_landing', 'q45': 'q45_shoes', 'q46': 'q46_auction',
           'nj1': 'nj41_correction', 'nj2': 'nj42_ninety', 'nj3': 'nj43_course', 'nj4': 'nj44_door', 'nj5': 'nj45_seven', 'nj6': 'nj46_measure'}   # Dexter RIFT-23: side-quest plates before the choice
TINT = {'circuit': ((20, 8, 30), (120, 30, 110)), 'underveil': ((18, 8, 24), (110, 40, 90)), 'drift': ((10, 14, 30), (30, 40, 70)), 'plaza': ((10, 14, 30), (30, 40, 70)),
        'tower': ((14, 10, 30), (90, 40, 120)), 'yards': ((6, 12, 20), (20, 80, 110)), 'net': ((4, 10, 24), (40, 120, 200))}   # when a plate is missing
BAND_INK = {'Hunted': RED, 'Hostile': RED, 'Wary': AMBER, 'Neutral': DIM, 'Known': INK, 'Trusted': CYAN, 'Sworn': CYAN}


# Dexter RIFT-21: a story day is read as pages, with the day's picture above the words (RIFT-20, RIFT-14, CS-A1). A line that opens a
# part names it ("KEY-1. THE PRICE OF GOING DOWN"); the descent's three looks and its camp are found by their own words.
STORY_LOOK = {'KEY-1': 'key1_chair', 'KEY-2': 'vault43_engine', 'VOICE-1': 'voice1_cellar', 'VOICE-2': 'voice2_mast',
              'REASON-1': 'reason1_table', 'REASON-2': 'reason2_thin', 'VOICE-0': 'voice1_cellar', 'REASON-0': 'guard1_mark',
              'THE DESCENT': 'vault43_shaft', 'CS-A1': 'a1_roof',
              'RES-1': 'res1_rollcall', 'GUARD-1': 'guard1_mark', 'SYN-1': 'syn1_collection', 'ZION-1': 'zion1_file',   # RIFT-16's missions (Dexter RIFT-20 looks)
              'RES-2': 'res2_deadair', 'GUARD-2': 'guard2_tower', 'SYN-2': 'syn2_clearing', 'ZION-2': 'zion2_counting',   # 0.8.0: the oaths, and Act 2 by Dexter's plates of its places
              'RES-3': 'd_terrace_day', 'RES-4': 'd_karnak-field_day', 'ZION-3': 'd_old-city-archive_day', 'ZION-4': 'd_terrace_night',
              'GUARD-3': 'd_dust-gate_night', 'GUARD-4': 'a2_stair_top', 'SYN-3': 'd_terrace_day', 'SYN-4': 'd_karnak-field_night',
              'A2-1': 'd_terrace_day', 'A2-2': 'd_uplink-wards_night', 'A2-3': 'd_uplink-wards_day', 'A2-4': 'd_karnak-field_day',
              'A2-5': 'a2_stair_top', 'A2-6': 'd_terrace_night', 'leave': 'd_upper-spires_night'}
DESCENT_LOOKS = ('vault43_shaft', 'vault43_flooded', 'vault43_tide')
CUT_A1 = {'1': 'a1_roof', '2': 'a1_spire_lit', '3': 'a1_key', '4': 'a1_spire_out', '5': None, '6': 'a1_spire_lit'}   # CS-A1's shots (Dexter's pictures)
CUT_LOOK = {'CS-A2': 'a2_scar', 'CS-A3': 'a3_given'}                  # Act 2's cuts, and the plate the words after them are read under


CUT_LINE = re.compile(r'CS-A\d\. |  \d\. |  - Card: ')


def turns():
    """0.8.0: {the start of a line: the plate it is read under}, where a day of Act 2 goes on to another place."""
    d = act2.W('A2-5')
    return {act2.T('Door', 'first_sight')[0]: 'd_dust-gate_day', d['Fight']['start']: 'a2_frame', 'Ramses, alone, on a screen': 'a2_roof', 'Bay Seven': 'd_scarab-yards_day',
            missions2.W('GUARD-4')['Rooms'][1]['Look']: 'a2_dust_red', missions2.W('GUARD-4')['Rooms'][2]['Look']: 'a2_frame'}


PAGE_PIC = 300                       # the picture's band at the top of a story page


def cut_picture(cid, lines):
    """The pictures of a cut of Act 2, one for each of its shots. CS-A3 has one for each way it can go."""
    P = act2.words('act2_cuts')[cid]
    shots = [x.strip() for x in lines if x.strip()[:1].isdigit()]
    if 'Ways' in P:
        way = next((w for w, x in P['Ways'].items() if shots and x[0].strip() == shots[0]), 'GIVEN')
        return [P['Pictures'][way]] * max(1, len(shots))
    return [P['Pictures'].get(x[0]) for x in shots]


def story_sections(lines, first):
    """[(look, [lines])]: a new section wherever a line opens a part, the descent, a descent round or the camp."""
    try:
        D = needs.W()['Parts']['DESCENT']
        looks = [r['Look'] for r in D['Rounds']]
        camp = D.get('Camp', '')
    except Exception:
        looks, camp = [], ''
    out = [(STORY_LOOK.get(first, 'key1_chair'), [])]
    move = turns() if first in STORY_LOOK and (first[0] == 'A' or first == 'leave' or first[-1] in '34') else {}
    cut = None
    for ln in lines:
        if ln.startswith('-- Day'):                                   # play note: the new day belongs to the city's log, not the story's page
            break
        head = ln.split('.')[0].strip()
        pic = None
        if head in CUT_LOOK:                                          # a cut of Act 2: its shots and cards are pages of their own, and it ends with them
            cut = head
            out.append((cut, [ln]))
            continue
        if cut:
            t = ln.strip()
            if ln.startswith('  ') and (t[:1].isdigit() or t.startswith('- Card:')):
                out[-1][1].append(ln)
                continue
            out.append((cut_picture(cut, out[-1][1])[-1] or CUT_LOOK[cut], []))
            cut = None
        if head in STORY_LOOK and (ln.startswith(head + '.') or ln == head):
            pic = STORY_LOOK[head]
        elif ln in looks:
            pic = DESCENT_LOOKS[looks.index(ln) % 3]
        elif camp and ln == camp:
            pic = 'vault43_engine'
        else:
            pic = next((v for k, v in move.items() if ln.startswith(k)), None)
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


def told_so_far(tb):
    """0.8.1 (Oracle): what a choice had said before it stopped for the player's die. Every function that tells keeps its words in a list
    called out; they are read from the outermost one in."""
    out, seen = [], set()
    while tb:
        mine = tb.tb_frame.f_locals.get('out')
        if isinstance(mine, list) and id(mine) not in seen:
            seen.add(id(mine))
            out += [x for x in mine if isinstance(x, str) and x]
        tb = tb.tb_next
    return out


class View(object):
    kind = 'city'
    NOT_YET = 'Come out of the dive first: the city saves, the net does not.'
    LEAVE = 'Your game is kept as it stands. Go on opens it here again.'
    LEAVE_ROLL = 'You are in the middle of a roll. Go on opens the game just before this choice, with nothing rolled.'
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
        self.roll, self.typed = None, ''   # GEM-703: {'cmd', 'typed', 'ask', 'said', 'told', 'read', 'reading'} while the player's own die is asked for; the digits so far
        self.hold = False                  # 0.8.1 (Oracle): the last die has fallen; no number chooses anything before the player goes on

    # -------------------------------------------------------------- what can be done, and doing it
    def options(self):
        if self.d:
            return city.shown(self.c, metasphere.options(self.d))
        return [o for o in city.options(self.c)]

    def do(self, cmd):
        if cmd is None or self.roll:
            return
        self.hold = False
        if cmd == 'log:up':
            return self.read_back(-1)
        self.at, self.back_up = None, None
        self.really(cmd)
        if self.keep and not self.d and not self.roll:                 # after every move; not under the net (the dive is one sitting)
            self.keep.moved(self)

    # -------------------------------------------------------------- GEM-532: what the keeper asks of this window
    def now(self):
        if self.d:
            return None                                                # the city as it was before the dive stays on the shelf
        return saves.city_state(self.c, self.said, (self.part_read, self.page_at) if self.pages and not self.roll else None), saves.city_place(self.c)

    def back(self, c, state):
        self.c, self.d, self.pages, self.page_at = c, None, [], 0
        self.said = list(state.get('Said') or []) or list(c['log'][-3:])
        self.at, self.back_up, self.map_on, self.roll, self.typed, self.hold = None, None, False, None, '', False
        if state.get('Page'):                                          # in the middle of a story day: at the same page
            self.part_read = state['Page'][0]
            self.pages = self.paginate(story_sections(self.said, self.part_read))
            self.page_at = min(int(state['Page'][1]), len(self.pages) - 1)

    def tell(self, words):
        door.note(self, words)

    def shut(self):
        """Esc closes what is open over the city first."""
        if self.roll:
            if self.roll['reading']:
                self.roll['reading'] = False                       # the page is read: the die
                return True
            if self.roll['typed']:
                return False
            self.roll, self.typed, self.pages, self.page_at = None, '', [], 0      # nothing is rolled yet: back to the choices
        elif self.hold and not self.pages:
            self.hold = False
        elif self.pages:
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

    def really(self, cmd, typed=()):
        """The choice, done. When the player rolls their own (GEM-703) it is played on a copy with the dice typed so far. If one more is
        needed the copy is dropped and the die is asked for; when none is, the copy is the game. The game's own dice fall the same each time.
        0.8.1 (Oracle): what the copy told before it stopped is read first, and then the die is asked for."""
        if not self.c.get('own_dice'):
            return self.carry_out(cmd)
        read, last = (self.roll['read'] if self.roll else 0), self.roll['told'] if self.roll else []
        part, look = self.story_part(cmd) if not self.d else None, self.look_for(cmd)
        self.pages, self.page_at = [], 0
        was = (self.c, self.d, self.said, self.part_read, self.pages, self.page_at)
        data, hand = self.c['data'], rules.Hand(typed)
        self.c, self.d = copy.deepcopy((self.c, self.d), {id(data): data})
        dice = [x['dice'] for x in (self.c, self.d) if x]
        for x in dice:
            x.hand = hand
        try:
            self.carry_out(cmd)
            self.roll, self.hold = None, bool(typed)
            if self.pages and typed:                                   # the page goes on from where the dice stopped it
                self.page_at = self.fresh_page(self.paginate(story_sections(last[:read], self.part_read)) if read else [])
        except rules.YourRoll as need:
            told = city.told(self.c, told_so_far(need.__traceback__))
            self.c, self.d, self.said, self.part_read, self.pages, self.page_at = was
            self.roll = {'cmd': cmd, 'typed': list(typed), 'ask': need.ask, 'said': hand.said, 'told': told, 'read': len(told), 'reading': False, 'words': []}
            cut = (lambda x: self.paginate(story_sections(x, part))) if part else (lambda x: self.paginate([(look, x)]))
            new = [x for x in told[read:] if not x.lstrip().startswith('[ROLL]')]
            room = sum(len(self.wrap(x, self.small, 660)) for x in new)
            few = not part and room <= 5
            if new and (few or (typed and room <= 2)):                 # a line between two dice ("It is enough.") is said on the box: no page to turn for it
                self.roll['words'] = [x.strip() for x in new]
                if part:
                    self.pages = cut(told)
                    self.page_at = max(0, len(self.pages) - 1)
            elif new:
                self.pages = cut(told)
                self.page_at = self.fresh_page(cut(told[:read]) if read else [])
                self.roll['reading'] = True
            elif part or read:
                self.pages = cut(told) if told and (part or last) and not few else []
                self.page_at = max(0, len(self.pages) - 1)
        finally:
            for x in dice:
                x.hand = None
        self.typed = ''

    def fresh_page(self, old):
        """The first of self.pages with something on it that was not on the old ones."""
        n = next((i for i, x in enumerate(self.pages) if i >= len(old) or x != old[i]), len(self.pages) - 1)
        return max(0, n)

    def look_for(self, cmd):
        """The picture a page of the city's own is read under: the trouble's, or the district's."""
        v = (cmd or '').split()
        if v[:1] == ['hear'] and SQ_LOOK.get(v[1]) and self.has_art(SQ_LOOK[v[1]]):
            return SQ_LOOK[v[1]]
        return self.city_look()[0] if not self.d else 'net'

    def rolled(self, n):
        """The player's die shows n."""
        if self.roll and 1 <= n <= 20:
            self.really(self.roll['cmd'], self.roll['typed'] + [n])
            if self.keep and not self.d and not self.roll:
                self.keep.moved(self)

    def roll_key(self, ev):
        ch = getattr(ev, 'unicode', '') or ''
        if ch and ch in '0123456789':
            if 1 <= int(self.typed + ch) <= 20:                        # nothing a d20 cannot show
                self.typed += ch
        elif ev.key == pygame.K_PAGEUP and self.pages:                 # read it once more
            self.roll['reading'] = True
        elif ev.key == pygame.K_BACKSPACE:
            self.typed = self.typed[:-1]
        elif ev.key in (pygame.K_RETURN, pygame.K_KP_ENTER) and self.typed:
            self.rolled(int(self.typed))

    def draw_roll(self):
        """The die that is asked for, over the city: whose it is, what for, the rolls before it, and a d20 to type or to press."""
        s, a, wd = self.screen, self.roll['ask'], 700
        head = '%s, %s %+d' % (a['who'], a['skill'], a['bonus']) + (('' if city.hidden(self.c) else ' vs DC %d' % a['dc']) if 'dc' in a else ', against %s' % a['against'])
        if a.get('second'):
            line = 'The Breach Point gives you a second d20. The better of the two is kept.'
        elif a['of'] == 2:
            line = ('Two d20s, and the %s is kept. ' % a['keep']) + ('The first one:' if a['which'] == 1 else 'You rolled %d. The second one:' % self.roll['typed'][-1])
        else:
            line = 'Roll your d20.'
        if a.get('dice'):                                              # which of the round's dice this is (Oracle)
            line += '   Die %d of %d.' % (a['die'], a['dice'])
        goal = next((x for x in reversed(self.roll['told']) if x.startswith('Your goal')), '') or (self.c['job'] or {}).get('text', '') * self.roll['cmd'].startswith('job ')
        top = [(x, INK) for raw in self.roll['words'] + [goal] * (goal not in self.roll['words']) if raw for x in self.wrap(raw, self.small, wd - 40)][:7]
        said = [(x, None) for raw in city.told(self.c, self.roll['said'][-5:]) for x in self.wrap(raw, self.small, wd - 40)][-7:]
        why = self.wrap((a['why'][0].upper() + a['why'][1:] if a['why'].startswith('if ') else '%s: %s' % (a['skill'], a['why'])) + '.', self.small, wd - 40)[:2] if a.get('why') else []
        said = top + [('', None)] * bool(top and said) + said
        high = 224 + 20 * len(said) + (10 if said else 0) + 20 * len(why)
        dark = pygame.Surface((W, H), pygame.SRCALPHA)
        dark.fill((0, 0, 0, 150))
        s.blit(dark, (0, 0))
        box = pygame.Rect((W - wd) // 2, (H - high) // 2, wd, high)
        pygame.draw.rect(s, PANEL, box, border_radius=8)
        pygame.draw.rect(s, AMBER, box, 1, border_radius=8)
        x, y = box.x + 20, box.y + 16
        for ln, col in said:
            s.blit(self.small.render(ln, True, col or (GREEN if ln.endswith('SUCCESS') else DIM)), (x, y))
            y += 20
        y += 10 if said else 0
        s.blit(self.big.render(head, True, INK), (x, y)) if self.big.size(head)[0] <= wd - 40 else s.blit(self.font.render(head, True, INK), (x, y + 6))
        for ln in why:                                                 # what the hero is doing, in Shakespeare's words
            s.blit(self.small.render(ln, True, INK), (x, y + 36))
            y += 20
        s.blit(self.font.render(line, True, AMBER), (x, y + 40))
        self.buttons = []
        w, mouse = (wd - 40) // 10, pygame.mouse.get_pos()
        for n in range(1, 21):
            r = pygame.Rect(x + w * ((n - 1) % 10), y + 74 + 40 * ((n - 1) // 10), w - 6, 34)
            hot = r.collidepoint(mouse) or self.typed == str(n)
            pygame.draw.rect(s, (60, 24, 70) if hot else BG, r, border_radius=5)
            pygame.draw.rect(s, INK if hot else RULE, r, 1, border_radius=5)
            t = self.font.render(str(n), True, INK)
            s.blit(t, (r.centerx - t.get_width() // 2, r.centery - t.get_height() // 2))
            self.buttons.append((r, n))
        hint = 'Type it and press Enter: %s_      or press the number.' % self.typed + ('      Esc: not yet' if not self.roll['typed'] else '') + ('      Page Up: the page' if self.pages else '')
        s.blit(self.small.render(hint, True, DIM), (x, y + 164))

    def carry_out(self, cmd):
        if self.d:
            self.said = city.told(self.c, metasphere.act(self.d, cmd))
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
            self.d = metasphere.start(metasphere.generate(j['seed'], j['depth'], j['owner'], difficulty=city.table(self.c)), self.c['crew'], seed=j['seed'],
                                      chair=use_chair, loose_page=city.has_thing(self.c, 'q46'), thimble=city.has_thimble(self.c))
            self.said = city.told(self.c, list(self.d['log']))
            return
        part = self.story_part(cmd)
        self.said = city.act(self.c, cmd)
        if part and self.said:                                        # Dexter RIFT-21: the day is read as pages (missions too, NetRunner 19:12)
            self.part_read = part
            self.pages = self.paginate(story_sections(self.said, self.part_read))
            self.page_at = 0

    def story_part(self, cmd):
        """The story part this choice goes on with, or None: it is the city's."""
        v = cmd.split()
        if v[0] in ('need', 'mission'):
            return v[1]
        if v[0] == 'delve':                                           # 0.8.0: a stair goes on
            return self.c['delve']['id']
        if v[0] == 'act2':
            if v[1] == 'stand':                                       # 0.8.1: the great fight goes on
                return self.c['great']['then']
            return {'leave': 'leave', 'means': 'A2-6', 'answer': self.c['act2']['ask'] if v[1] == 'answer' else None}.get(v[1], v[1] if v[1].startswith('A2-') else None)
        return None

    def paginate(self, sections):
        """[(look, [wrapped lines])]: each section cut into pages that fit under the picture. The act's end (CS-A1) is a cut, not a
        page of stage directions: one page a shot, its picture only, the cards in white on black (play note)."""
        mw = W
        fh = self.font.get_height() + 3
        room = max(4, (H - PAGE_PIC - 70) // fh)
        pages = []
        for look, lines in sections:
            if look in CUT_LOOK:                                      # 0.8.0: its title, its shots, its cards
                pics = cut_picture(look, lines)
                for raw in lines:
                    t = raw.strip()
                    if t.startswith('- Card:'):
                        pages.append((None, [(t[len('- Card:'):].strip().strip('"'), INK)], 'card'))
                    elif raw.startswith('  '):
                        pages.append((pics.pop(0), [], 'shot'))
                    else:
                        pages.append((None, [(raw.split('. ', 1)[-1], INK)], 'card'))
                continue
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
        if self.roll:                                                  # 0.8.1: the page was read before a die
            if self.page_at + 1 < len(self.pages):
                self.page_at += 1
            else:
                self.roll['reading'] = False
            return
        self.hold = False
        self.page_at += 1
        if self.page_at >= len(self.pages):
            self.pages, self.page_at = [], 0
        if self.keep:
            self.keep.moved(self)

    def key(self, ev):
        k5 = getattr(ev, 'key', None)
        if self.roll and not self.roll['reading']:
            return self.roll_key(ev)
        if (self.roll or self.hold) and (getattr(ev, 'unicode', '') or ' ') in '0123456789':
            return                                                     # a die too many, or too early: it starts nothing (Oracle)
        if self.hold and not self.pages and self.back_up is None and k5 not in (pygame.K_PAGEUP, pygame.K_TAB):
            self.hold = False                                          # Space, or anything that is not a number, goes on
            return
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
        if self.roll and not self.roll['reading']:
            n = next((n for r, n in self.buttons if r.collidepoint(pos)), None)
            return self.rolled(n) if n else None
        if self.hold and not self.pages:
            self.hold = False
            return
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
        raw_head = re.sub(r' ?\([^()]*it takes the day[^()]*\)', '', warn_first(x['label'].strip()))      # 0.8.1 (Dexter): a mission's name is not what gets cut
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
        if raw.startswith('After') or raw.startswith('THE FIGHT') or raw.startswith('-- Day') or raw.startswith('THE DIVE') or raw.startswith('Round '):
            return AMBER
        if raw.startswith('In the night') or 'lean on you' in raw or 'kill squad' in raw or 'CLOSED' in raw:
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
                ww = min(sw, int(round(sh * rect[2] / float(rect[3]))))          # and for a whole window, its middle: a round door stays round
                pic = pygame.transform.smoothscale(src.subsurface(((sw - ww) // 2, (sh - hh) // 2, ww, hh)), (rect[2], rect[3]))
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
            hint = 'Space' if self.page_at + 1 < len(self.pages) else 'Space: your roll' if self.roll else 'Space: go on'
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
        hint = ('Space: read on   PgUp: back   (%d of %d)' % (self.page_at + 1, len(self.pages))) if self.page_at + 1 < len(self.pages) else ('PgUp: back   ' if self.page_at else '') + ('Space: your roll' if self.roll else 'Space: go on')
        s.blit(self.small.render(hint, True, AMBER), (mw - 24 - self.small.size(hint)[0], H - 30))
        self.buttons = []

    def draw(self):
        self.big_map = False
        if self.pages:                     # Dexter RIFT-21: a story day being read
            self.draw_page()
        else:
            self.draw_city()
        if self.roll and not self.roll['reading']:
            self.draw_roll()
        door.toast(self.screen, self, W - SIDE, 6)
        if self.ask:
            self.ask.draw(self.screen, over=True)

    def has_art(self, look):
        return os.path.exists(os.path.join(HERE, '..', 'art', 'look_%s.png' % look))

    def waiting(self):
        """(the plate, the title) of the scene that waits for the crew's answer, or None: the city is theirs."""
        c = self.c
        if c.get('great'):
            return ('a2_frame', 'THE KARNAK STAIR') if c['great']['where'] == 'karnak' else ('d_dust-gate_night', 'THE SKYRAIL')
        if c.get('delve'):
            return 'a2_stair_top', 'THE KARNAK STAIR'
        if needs.start(c).get('descent'):
            return 'vault43_shaft', 'VAULT 43'
        ask = c.get('act2', {}).get('ask')
        return (STORY_LOOK[ask], act2.W(ask)['Name'].upper()) if ask else None

    def city_look(self):
        """(the plate over the city's screen, its title)."""
        c = self.c
        if self.waiting():                                             # 0.8.1 (Dexter): a scene waits for an answer: its own place, not the street above it
            return self.waiting()
        dd = city.district(c)
        look, title = LOOK.get(dd['Id'], 'city'), dd['Name'].upper()
        card = 'd_%s_%s' % (dd['Id'][4:] if dd['Id'].startswith('the-') else dd['Id'], 'night' if city.night(c) else 'day')
        if self.has_art(card):                                         # Dexter RIFT-12: the district's own card, by day and by night
            look = card
        sq_open = next((q for q in city.quests_here(c) if q['Id'] in c['heard'] and SQ_LOOK.get(q['Id'])), None)
        if sq_open and self.has_art(SQ_LOOK[sq_open['Id']]):
            look = SQ_LOOK[sq_open['Id']]
        return look, title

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
            look, title = self.city_look()
            sub = 'Day %d.' % c['day'] if self.waiting() else '%s %d, Part %d of %d.   The lines here: %s.' % ('Night of day' if city.night(c) else 'Day', c['day'], min(c['part'], city.PARTS_A_DAY), city.PARTS_A_DAY,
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
            shade.fill((0, 0, 0, 205))
            s.blit(shade, (0, 88))
            s.blit(self.big.render(title, True, INK), (18, 94))
            s.blit(self.small.render(sub, True, AMBER), (20, 128))
            if c.get('act2_over') and c['part'] == 1:                       # 0.7.6: once a day where the story stops, beside the name of the place, if there is room
                rest = act2.T('Rests', 'beside_the_place_once_a_day')
                x = mw - 16 - self.small.size(rest)[0]
                if x > 18 + self.big.size(title)[0] + 24:
                    s.blit(self.small.render(rest, True, INK), (x, 104))
            hint = ('your dice   ' if c.get('own_dice') else '') + ('F5 save   F9 go back   Esc leave   ' if self.keep else '') + ('Tab: the words' if self.map_on else 'Tab: the map')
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
        if self.hold and lines:            # 0.8.1 (Oracle): the dice are in, and no number chooses anything before the player goes on
            veil = pygame.Surface((mw - 4, H - top_of_choices + 4), pygame.SRCALPHA)
            veil.fill(BG + (215,))
            s.blit(veil, (0, top_of_choices - 4))
            box = pygame.Rect(10, top_of_choices + 4, mw - 20, 34)
            pygame.draw.rect(s, (24, 18, 34), box, border_radius=6)
            pygame.draw.rect(s, AMBER, box, 1, border_radius=6)
            s.blit(self.font.render('That was your last die. Space: go on.', True, INK), (20, top_of_choices + 12))
        # what just happened: the newest lines that fit between the plate and the choices
        fh = self.font.get_height() + 3
        out = []
        for raw in self.said:
            if not d and raw.startswith(city.district(c)['Name'].upper() + ', '):
                continue                   # Dexter's play note: the plate already says where and when
            if not d and CUT_LINE.match(raw):
                continue                   # 0.8.0: a cut has been seen; its shot list is not read again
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
        if not d and not tall and not self.map_on and not self.waiting() and top_of_choices - 14 - (yy + 10) >= 250:     # Dexter RIFT-12 play note: few words leave the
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
        if c['data'].get('Heat'):          # 0.8.0: New Jerusalem's Notice of the crew, 0 to 5
            n = c.get('notice', 0)
            s.blit(self.small.render('NOTICE OF YOU: %d of 5' % n, True, RED if n >= 4 else AMBER if n >= 2 else INK), (x0, y + 4)); y += 22
            self.bar(x0, y, SIDE - 28, n, 5, RED if n >= 4 else AMBER); y += 14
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
    v.keep = keep
    shown_city = None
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
        if v.c['data']['Name'] != shown_city:
            shown_city = v.c['data']['Name']
            pygame.display.set_caption('Children of the Rift: %s' % shown_city)
        v.draw()
        pygame.display.flip()
        clock.tick(30)


def handle(v, ev):
    if ev.type == pygame.KEYDOWN:
        v.key(ev)
    elif ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
        v.click(ev.pos)
    elif v.roll and not v.roll['reading']:
        return                                                         # GEM-703: only a die answers a roll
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
        if nights.now(v.c) and not v.d:                                # 0.8.0: somebody is there tonight
            snap('night')
            v.do(nights.bot_pick(v.c))
            continue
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
