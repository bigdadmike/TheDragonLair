"""door.py - the way in and the way out of both windows (Duet, GEM-532, 0.7.4).

run(first)     what Play-ChildrenOfTheRift and Play-ElysiumDrift start: the first screen when something is kept, then the Prelude or
               the city, and from one to the other
Page           a screen of words with choices under them: the first screen, the welcome to a new city, and every question
Keeper         keeps a window's game after every move, F5 and F9, and asks before a kept game is put away
The rules of saving are in phoenix/saves.py. The browser copy has its own (web/websave.py) and never comes through here.
"""
import os

import pygame
try:
    import rift_0105_helpers as _R0105
except Exception:
    _R0105 = None


import letters
import typeface
from phoenix import city, game, saves

W, H = 1024, 720
INK, DIM, AMBER, CYAN = (236, 240, 245), (150, 156, 174), (255, 170, 70), (70, 210, 255)
BG, PANEL, RULE, HOT = (10, 10, 18), (11, 11, 16), (60, 58, 78), (60, 24, 70)
KEYS = '1234567890'
SAVES = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'saves')
TITLES = {'prelude': 'the Prelude', 'city': 'Elysium Drift'}


def wrap(text, font, width):
    out, line = [], ''
    for w in text.split(' '):
        t = (line + ' ' + w).strip()
        if font.size(t)[0] > width and line:
            out.append(line)
            line = w
        else:
            line = t
    return out + ([line] if line else [])


CREDIT = ('This work includes material from the System Reference Document 5.2.1 ("SRD 5.2.1") by Wizards of the Coast LLC, available at '
          'https://www.dndbeyond.com/srd. The SRD 5.2.1 is licensed under the Creative Commons Attribution 4.0 International License, '
          'available at https://creativecommons.org/licenses/by/4.0/legalcode. This game is unofficial and is not approved or endorsed by '
          'Wizards of the Coast. See CREDITS.txt.')      # Paralegal's sentence, word for word (GEM-723)
UNDER = 'Six missions for four helpful people, a kind machine, and a lift that sings.'
LAST_LINE = 'SUNNY: "Thank you, helper. That was all of it. Your file is closed, and it is a lovely file."'
GONE_LINE = 'SUNNY closes the file, warmly. Somebody new can always ring the bell on level 39.'


class Page(object):
    """Words and choices. options: [(label, answer)]. esc: the answer Esc gives (None: Esc does nothing here)."""

    def __init__(self, title, lines, options, esc=None, look=True):
        self.title, self.lines, self.options, self.esc, self.look = title, lines, options, esc, look
        self.at, self.buttons, self.rects, self.moved = 0, [], [], None
        self.font, self.small, self.huge = typeface.font(26), typeface.font(23), typeface.font(56)
        self.pic = None
        self.foot = ''                                               # small words under the box, where there is room for all of them

    def handle(self, ev):
        """The answer, or None while there is none."""
        if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
            return next((a for r, a in self.buttons if r.collidepoint(ev.pos)), None)
        if ev.type != pygame.KEYDOWN:
            return None
        if ev.key == pygame.K_ESCAPE:
            return self.esc
        if ev.key in (pygame.K_DOWN, pygame.K_TAB):
            self.at = (self.at + 1) % len(self.options)
        elif ev.key == pygame.K_UP:
            self.at = (self.at - 1) % len(self.options)
        elif ev.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
            return self.options[self.at][1]
        else:
            ch = getattr(ev, 'unicode', '') or ''
            if ch and ch in KEYS and KEYS.index(ch) < len(self.options):
                return self.options[KEYS.index(ch)][1]
        return None

    def draw(self, s, over=False):
        """over: a question on top of a running game; the game stays behind it."""
        wd = 700 if over else W - 160
        rows = [wrap('%s   %s' % (KEYS[i], label), self.small, wd - 44) for i, (label, _) in enumerate(self.options)]
        said = [(ln, col) for text, col in self.lines for ln in (wrap(text, self.font, wd - 24) or [''])]
        high = 78 + len(said) * 25 + 18 + sum(16 + 21 * len(r) for r in rows) + 8
        if over:
            dark = pygame.Surface((W, H), pygame.SRCALPHA)
            dark.fill((0, 0, 0, 150))
            s.blit(dark, (0, 0))
            box = pygame.Rect((W - wd - 40) // 2, max(10, (H - high) // 2), wd + 40, min(H - 20, high))
        else:
            s.fill(BG)
            if self.look and self.pic is None:
                p = os.path.join(SAVES, '..', 'art', 'look_spire.png')
                self.pic = pygame.transform.smoothscale(pygame.image.load(p).convert(), (W, H)) if os.path.exists(p) else False
                if self.pic:
                    self.pic.set_alpha(60)
            if self.pic:
                s.blit(self.pic, (0, 0))
            box = pygame.Rect(60, max(10, (H - high) // 2), wd + 40, min(H - 20, high))
        pygame.draw.rect(s, PANEL, box, border_radius=8)
        pygame.draw.rect(s, RULE, box, 1, border_radius=8)
        x, y = box.x + 20, box.y + 18
        s.blit((self.huge if not over else self.font).render(self.title, True, INK if not over else AMBER), (x, y))
        y += 60 if not over else 36
        for ln, col in said:
            s.blit(self.font.render(ln, True, col), (x, y))
            y += 25
        y += 12
        if self.foot:
            draw_foot(s, self.foot, 60, box.bottom + 8, H - 8, W - 120)
        self.buttons = []
        mouse = pygame.mouse.get_pos()
        if mouse != self.moved:                                  # the pointer chooses only once it moves
            if self.moved is not None:
                self.at = next((i for i, r in enumerate(self.rects) if r.collidepoint(mouse)), self.at)
            self.moved = mouse
        self.rects = []
        for i, lines in enumerate(rows):
            r = pygame.Rect(x, y, wd, 10 + 21 * len(lines))
            pygame.draw.rect(s, HOT if i == self.at else PANEL, r, border_radius=6)
            pygame.draw.rect(s, INK if i == self.at else RULE, r, 1, border_radius=6)
            for k, ln in enumerate(lines):
                s.blit(self.small.render(ln, True, INK), (x + 12 + (0 if k == 0 else 20), y + 7 + 21 * k))
            self.rects.append(r)
            self.buttons.append((r, self.options[i][1]))
            y += 16 + 21 * len(lines)


def draw_foot(s, words, x, top, bottom, wd):
    """Small words along the bottom, or none when they do not fit. Returns the room they take."""
    face = typeface.font(18)
    rows = wrap(words, face, wd)
    y = bottom - 15 * len(rows)
    if y >= top:
        for ln in rows:
            s.blit(face.render(ln, True, DIM), (x, y))
            y += 15
    return 15 * len(rows)


def ask(title, lines, options, esc):
    return Page(title, [(t, INK) for t in lines], options, esc=esc)


# ------------------------------------------------------------------ a running window's keeper

class Keeper(object):
    """v.keep. The window hands it v.kind, v.now() -> (state, label) or None when there is nothing to keep yet, and v.back(game, state)."""

    def __init__(self, shelf, fresh=False):
        self.shelf, self.fresh, self.told = shelf, fresh, False    # fresh: a new game; the kept one is put away at this one's first save
        self.leave = None                                          # 'quit' or 'front' once the player has said so

    def _put(self, v, own):
        got = v.now()
        if got is None:
            return False
        if self.fresh:
            self.shelf.clear(v.kind)
            self.fresh = False
        self.shelf.keep(v.kind, got[0], got[1], own=own)
        return True

    def moved(self, v):
        """After every move. A save that fails says so once, and the game goes on."""
        try:
            self._put(v, False)
            self.told = False
        except saves.SaveRefused as no:
            if not self.told:
                v.tell(str(no))
            self.told = True

    def f5(self, v):
        try:
            v.tell('Saved. F9 comes back to this moment.' if self._put(v, True) else v.NOT_YET)
        except saves.SaveRefused as no:
            v.tell(str(no))

    def f9(self, v):
        """The game keeps itself after every move, so going back gives up what came since: it asks."""
        if self.fresh or not self.shelf.there(v.kind):
            return v.tell('No save of your own yet. F5 makes one.')
        try:
            _, state, _ = self.shelf.open(v.kind, v.kind)
        except saves.SaveRefused as no:
            return v.tell('%s Your game goes on as it was.' % no)
        v.ask = ask('GO BACK TO YOUR F5 SAVE?', ['It is at %s. What you have done since then is given up.' % saves.label_of(v.kind, saves.built(v.kind, state))],
                    [('Stay here.', 'stay'), ('Go back.', 'f9')], 'stay')

    def go_back(self, v):
        try:
            g, state, why = self.shelf.open(v.kind, v.kind)
        except saves.SaveRefused as no:
            return v.tell('%s Your game goes on as it was.' % no)
        v.back(g, state)
        v.tell(why or 'Back at your F5 save.')
        self.moved(v)

    # -------------------------------------------------------------- questions
    def ask_leave(self, v):
        lines = [getattr(v, 'LEAVE_ROLL', None) if getattr(v, 'roll', None) else v.LEAVE if v.now() is not None else v.LEAVE_NOW]
        v.ask = ask('LEAVE THE GAME?', lines, [('Go on playing.', 'stay'), ('Leave.', 'quit'), ('Go to the first screen.', 'front')], 'stay')

    def ask_again(self, v):
        """Play again, at the end of the Prelude."""
        v.ask = ask('PLAY THE PRELUDE AGAIN?', [put_away('prelude', saves.prelude_place(v.st))],
                    [('No. Stay here.', 'stay'), ('Yes. Start the Prelude again.', 'again')], 'stay')

    def ask_city(self, v):
        """The Prelude's crew go on to the city, and a city is kept already."""
        old = next((k for k in self.shelf.look()[0] if k.kind == 'city'), None)
        if old is None:
            return False
        v.ask = ask('A CITY IS KEPT ALREADY', [put_away('city', old.label)],
                    [('Not yet. Stay here.', 'stay'), ('Go on to Elysium Drift with this crew. Put the old city away.', 'tocity'),
                     ('Open the city I have: %s.' % old.label, 'open:%s' % old.slot)], 'stay')
        return True

    def answer(self, v, a):
        """What the player said to v.ask."""
        v.ask = None
        if a in ('quit', 'front'):
            try:
                self._put(v, False)
            except saves.SaveRefused as no:
                v.ask = ask('IT COULD NOT BE SAVED', [str(no)], [('Stay.', 'stay'), ('Leave all the same.', 'lost')], 'stay')
                return
            self.leave = a
        elif a == 'lost':
            self.leave = 'quit'
        elif a == 'again':
            self.fresh = True
            v.really('restart')
        elif a and a.startswith('pocket:'):                        # 0.9.2: something for the next crew, and then the first screen
            saves.put_in_pocket(self.shelf.folder, v.pocket_things()[int(a[7:])] if a[7:].isdigit() else None)
            self.leave = 'front'
        elif a == 'f9':
            self.go_back(v)
        elif a == 'tocity':
            v.really('tocity')
        elif a and a.startswith('open:'):
            self.leave = a

    def closed(self, v):
        """The window's own cross: keep it and go. Only a save that fails asks, once."""
        if v.ask and any(x == 'lost' for _, x in v.ask.options):
            self.leave = 'quit'
        else:
            self.answer(v, 'quit')


def left_by_the_last(shelf, c):
    """0.9.2: a new city's crew find what the last one put in a pocket, once."""
    thing = saves.pocket(shelf.folder)
    city.find_in_a_pocket(c, thing, seen=bool(saves.endings(shelf.folder)))
    if thing:
        saves.put_in_pocket(shelf.folder, None)


def put_away(kind, label):
    return 'There is one kept: %s, %s. A new one takes its place, and its F5 save goes with it. The files are not deleted: they move to saves\\_Delete.' % (
        TITLES[kind], label)


def toast(s, v, width, y):
    """v.note: (words, when they go). A line in a small box, over everything, for as long as it takes to read."""
    if not v.note or v.t > v.note[1]:
        return
    font = typeface.font(23)
    lines = wrap(v.note[0], font, width - 60)
    wd = max(font.size(x)[0] for x in lines) + 28
    box = pygame.Rect((width - wd) // 2, y, wd, 12 + 20 * len(lines))
    pygame.draw.rect(s, (24, 18, 34), box, border_radius=6)
    pygame.draw.rect(s, AMBER, box, 1, border_radius=6)
    for i, ln in enumerate(lines):
        s.blit(font.render(ln, True, INK), (box.x + 14, box.y + 7 + 20 * i))


def note(v, words):
    v.note = (words, v.t + 3.0 + len(words) / 18.0)


def event(v, ev):
    """One event, for a window with a keeper. False when the player leaves."""
    k = v.keep
    if _R0105 and _R0105.handle_fullscreen_key(ev, pygame):
        return True
    if ev.type == pygame.QUIT:
        k.closed(v)
    elif v.ask:
        a = v.ask.handle(ev)
        if a:
            k.answer(v, a)
    elif ev.type == pygame.KEYDOWN and ev.key == pygame.K_ESCAPE:
        if not v.shut():                                           # a page, the log or the map closes first
            k.ask_leave(v)
    elif ev.type == pygame.KEYDOWN and ev.key == pygame.K_F5:
        k.f5(v)
    elif ev.type == pygame.KEYDOWN and ev.key == pygame.K_F9:
        k.f9(v)
    else:
        return None
    return k.leave is None


# ------------------------------------------------------------------ the first screen

def front(first, shelf, bad=()):
    """The Page of what is kept, the icon's own game first; or None when nothing is (a new game starts at once, as before)."""
    good, worse = shelf.look()
    bad = list(bad) + worse
    if not good and not bad:
        return None
    order = [first] + [k for k in saves.KINDS if k != first]
    over = any(k.kind == 'prelude' and k.label == 'finished' for k in good)
    if over and any(k.kind == 'city' for k in good):               # 0.9.1 (Dexter): a finished Prelude is no longer what one goes on with
        order = ['city', 'prelude']
    opts, seen = [], {}
    for kind in order:
        for k in [k for k in good if k.kind == kind]:
            what = {'prelude': 'the Prelude', 'city': 'your crew'}[kind]
            if kind == 'prelude' and k.label == 'finished' and kind not in seen:
                opts.append(('Read the last page of the finished Prelude again. (%s)' % k.when if 'city' in seen else 'The Prelude is finished. Go on from its last page to Elysium Drift. (%s)' % k.when, 'open:%s' % k.slot))
            elif kind not in seen:
                opts.append(('Read a crew\'s last page again: %s. (%s)' % (k.label.replace('the end, ', '', 1), k.when) if k.label.startswith('the end') else 'Go on with %s: %s. (%s)' % (what, k.label, k.when), 'open:%s' % k.slot))
            elif k.at < seen[kind].at and k.own:                   # the F5 save, when the game has gone on since
                opts.append(('Go back to your F5 save of %s: %s. (%s)' % (what, k.label, k.when), 'open:%s' % k.slot))
            seen.setdefault(kind, k)
    opts.append(({'prelude': 'Start a new Prelude.', 'city': 'Start a new city.'}[first], 'new:' + first))
    lines = [(b, AMBER) for b in bad] + ([('Your game was kept.', INK)] if good else [])
    lines.append(('It saves itself after every move. F5 keeps a moment of your own, and F9 goes back to it.', DIM))
    lines += [(t, CYAN) for t in endings_seen(shelf.folder)]
    p = Page('CHILDREN OF THE RIFT', lines, opts + [('Leave.', 'quit')], esc='quit')
    p.kept = dict((k.slot, k) for k in good)
    p.newest, p.foot = seen, CREDIT
    return p


def endings_seen(folder):
    """0.9.0: the endings this player has come to, by name; nothing until there is one. It never says that one was lost."""
    from phoenix import act3
    got = saves.endings(folder)
    if not got:
        return []
    X = act3.T('Title')
    return ['%s: %s.%s' % (X['title_page'].format(n=len(got)), ', '.join(act3.T('Endings', e, 'Name') for e in got), '' if len(got) == len(act3.ENDINGS) else ' The others: %s.' % X['blank'])]


def welcome_city():
    """A new city asks what the Prelude asks: this page, and then who_rolls()."""
    w = game.data('cutscenes').get('Welcome', {})
    lines = [('New to Elysium Drift? Play Children of the Rift (the 3-day Prelude) first, or start here on Day 4 with a ready Level 6 crew.', CYAN)] + \
            [(t, INK) for t in (w.get('Text') or [])[:3]] + [(w.get('Difficulty', {}).get('Ask', 'How do you want tonight to feel?'), AMBER)]
    lines.append(('It saves itself after every move. F5 keeps a moment of your own, and F9 goes back to it.', DIM))
    p = Page('ELYSIUM DRIFT', lines, [('%s. (%s)' % (n, say.strip()), 'style:' + k) for k, n, say in game.styles()], esc='quit')
    p.foot = CREDIT
    return p


def who_rolls():
    """The second question at the city's door (GEM-703). A crew from the Prelude has answered it already."""
    w = game.data('cutscenes').get('Welcome', {}).get('Dice', {})
    return Page('ELYSIUM DRIFT', [(w.get('Ask', 'Who rolls the dice?'), AMBER), (w.get('After', ''), INK),
                                  ('Your own dice are for what your crew try. Fights in the city, and the city itself, roll in sight.', DIM)],
                [('%s (%s)' % (x['Text'], x['Say']), 'dice:' + {'mine': 'own'}.get(x['Id'], x['Id'])) for x in w['Choices']], esc='back')


def show(screen, page):
    """A page until it is answered."""
    clock = pygame.time.Clock()
    while True:
        for ev in letters.events():
            if _R0105 and _R0105.handle_fullscreen_key(ev, pygame):
                continue
            if ev.type == pygame.QUIT:
                return 'quit'
            a = page.handle(ev)
            if a:
                return a
        page.draw(screen)
        pygame.display.flip()
        clock.tick(30)


def new_seed():
    return int.from_bytes(os.urandom(4), 'big')


def run(first, seed=None, load=False, folder=None):
    """first: 'prelude' or 'city', by the icon. load: straight to the city that is kept (Play-ElysiumDrift --load)."""
    import city as cityview                                        # view/city.py and view/play.py: each asks for this file too
    import play
    if _R0105:
        _R0105.enable_windows_dpi_awareness()
    pygame.init()
    pygame.display.set_caption('Children of the Rift')
    import winicon                              # view/winicon.py: our icon, not the snake
    winicon.put_on('elysiumdrift.ico' if first == 'city' else 'rift.ico')
    screen = _R0105.open_scaled_window(pygame, (W, H), 'Children of the Rift') if _R0105 else pygame.display.set_mode((W, H), pygame.SCALED | pygame.RESIZABLE)
    shelf = saves.Shelf(folder or SAVES)
    bad = shelf.take_in_old()
    go = 'front'
    while go != 'quit':
        if go == 'front':
            page = front(first, shelf, bad)
            bad = []
            if page is None:
                go = 'new:' + first
            elif load and page.newest.get('city'):
                go = 'open:' + page.newest['city'].slot
            else:
                go = show(screen, page)
            load = False
        elif go.startswith('new:'):
            kind = go[4:]
            old = next((k for k in shelf.look()[0] if k.kind == kind), None)
            if old and show(screen, Page('START AGAIN?', [(put_away(kind, old.label), INK)],
                                         [('No. Keep the one I have.', 'no'), ('Yes. Start a new one.', 'yes')], esc='no')) != 'yes':
                go = 'front'
                continue
            if kind == 'prelude':
                go = play.loop(screen, play.View(screen, game.new_game(seed)), Keeper(shelf, fresh=True))
                continue
            who = 'back'
            while who == 'back':                                       # Esc at the second question: the first one again
                style = show(screen, welcome_city())
                who = show(screen, who_rolls()) if style != 'quit' else 'quit'
            if who == 'quit':
                go = 'quit'
                continue
            c = city.new_city(seed=seed if seed is not None else new_seed(), credits=city.COLD_CREDITS, difficulty=style.split(':')[1])
            c['own_dice'] = who == 'dice:own'
            city.ask_all(c)                                        # 0.10.0
            left_by_the_last(shelf, c)
            go = cityview.loop(screen, cityview.View(screen, c=c), Keeper(shelf, fresh=True))
        elif go.startswith('open:'):
            slot = go[5:]
            kind = 'city' if 'city' in slot else 'prelude'
            try:
                g, state, why = shelf.open(slot, kind)
            except saves.SaveRefused as no:
                bad, go = [str(no)], 'front'
                continue
            v = cityview.View(screen, c=g) if kind == 'city' else play.View(screen, g)
            v.back(g, state)
            v.tell(why or 'Welcome back.')
            go = (cityview if kind == 'city' else play).loop(screen, v, Keeper(shelf))
        elif go == 'carry':                                        # the Prelude is done: the same window opens the city with this crew
            c = city.from_prelude(play.CARRY.pop())
            left_by_the_last(shelf, c)
            go = cityview.loop(screen, cityview.View(screen, c=c), Keeper(shelf, fresh=True))
    pygame.quit()
