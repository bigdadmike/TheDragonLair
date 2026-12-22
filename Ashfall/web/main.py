# Ashfall - browser build (pygbag): the game's own engine under a tablet-first window (web/textfront.py).
# Doc 12-08: the page scales the canvas, and clicks landed on the wrong tile. The mouse is read from the page here,
# in the canvas's own pixels, and handed to the game as if pygame had said it.
import asyncio, os, sys, traceback
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, 'web'))
import pygame
import json, tempfile
import textfront
import websave
from ashfall import battle, chargen, dice, game, mapview, rng, rules

try:
    import platform
    WIN = platform.window
    WIN.eval("""(function(){
      function hook(){
        const c = document.querySelector('canvas');
        if (!c) { setTimeout(hook, 200); return; }
        function h(e){ const r = c.getBoundingClientRect();
          window.__nlm = [Math.round((e.clientX - r.left) * c.width / r.width), Math.round((e.clientY - r.top) * c.height / r.height)]; }
        ['mousedown','mousemove','mouseup'].forEach(function(t){ c.addEventListener(t, h, true); });
      }
      hook();
      window.__shift = false;
      ['keydown','keyup'].forEach(function(t){ window.addEventListener(t, function(e){ window.__shift = !!e.shiftKey; }, true); });
    })()""")
except Exception as e:                       # not in a browser: the game's own mouse
    WIN = None
    print('web mouse: off', e)

_get_pos = pygame.mouse.get_pos


def page_shift():
    try:
        return bool(WIN.__shift)
    except Exception:
        return False


def page_pos():
    try:
        p = WIN.__nlm
        return (int(p[0]), int(p[1]))
    except Exception:
        return None


def mouse_pos():
    return page_pos() or _get_pos()


pygame.mouse.get_pos = mouse_pos
SHOWN = [0]


PEND = []


def fix(ev):
    if WIN is not None and ev.type in (pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP, pygame.MOUSEMOTION):
        p = page_pos()
        if p:
            if ev.type == pygame.MOUSEBUTTONDOWN and SHOWN[0] < 5:
                SHOWN[0] += 1
                print('web mouse: pygame said %s, the page says %s' % (ev.pos, p))
            d = dict(ev.dict)
            d['pos'] = p
            return pygame.event.Event(ev.type, d)
    if ev.type == pygame.KEYDOWN and getattr(ev, 'unicode', '') and WIN is not None:
        ch = ev.unicode
        if ch.isalpha() and (getattr(ev, 'mod', 0) & pygame.KMOD_SHIFT or pygame.key.get_mods() & pygame.KMOD_SHIFT or page_shift()):
            ch = ch.upper()                              # the browser hands the letter over lower-case even with Shift held
        PEND.append(ch.lower())                          # Doc 12-08: a KEYDOWN that already has its letter; its TEXTINPUT twin is dropped
        del PEND[:-8]
        if ch != ev.unicode:
            d = dict(ev.dict); d['unicode'] = ch
            return pygame.event.Event(pygame.KEYDOWN, d)
        return ev
    if ev.type == pygame.TEXTINPUT and ev.text and ev.text[0].lower() in PEND:
        PEND.remove(ev.text[0].lower())
        return pygame.event.Event(pygame.NOEVENT)
    if ev.type == pygame.TEXTINPUT and ev.text:          # Doc 12-08 (owner 16:18 "did not accept key presses"): in the browser a letter
        ch = ev.text[0]                                  # comes as TEXTINPUT, and its KEYDOWN carries no character: the game reads KEYDOWN
        try:
            k = pygame.key.key_code(ch.lower()) if ch.isalnum() else ord(ch)
        except Exception:
            k = ord(ch)
        return pygame.event.Event(pygame.KEYDOWN, key=k, mod=0, unicode=ch, scancode=0)
    if ev.type == pygame.KEYDOWN and not getattr(ev, 'unicode', '') and 32 <= getattr(ev, 'key', 0) < 127 and WIN is not None:
        return pygame.event.Event(pygame.NOEVENT)        # its TEXTINPUT twin brings it, with the character
    return ev


STYLES = (('For the story', 'easy', 'You are here for the people, the places and the tale. The road is kinder.'),
          ('In the thick of it', 'normal', 'The fallen world as the rules write it. Hard, fair, every roll shown.'),
          ('I am a master', 'master', 'You have walked this road before. The ash does not forgive.'))


def page_words(line):
    """The game names the PC's keys; a page has buttons (GEM-511)."""
    line = str(line)
    for pc, page in (('Companions, Ctrl+P, to call', 'Use the Camp button to call'), ('Ctrl+G after the fight', 'the Pack button, after the fight'),
                     (', or have it read aloud (Ctrl+R)', ''), (' (Ctrl+F)', '')):
        line = line.replace(pc, page)
    return line


class Web(object):
    """The welcome (how you like to play), a ready wanderer, then the game's own view()/command()."""
    def __init__(self):
        self.st, self.diff, self.step = None, 'normal', 'welcome'
        if not rng.started():
            rng.init(int.from_bytes(os.urandom(3), 'big') + 1)
        self.who = [(p, chargen.finish(chargen.premade_draft(p), 'preview')) for p in chargen.PREMADES]
        self.page, self.idx, self.said = None, 0, []      # the sheet and the pack, over the game (owner 16:47 "yes")

    def view(self):
        if self.step == 'welcome':
            return {'Title': 'Welcome, wanderer', 'Text': ['WELCOME, WANDERER.', '', 'Before we meet your character, one question, so the game fits the way you like to play.',
                                                           'Every roll is shown, whichever you choose. (In the browser the game rolls the dice.)'],
                    'Options': [{'Text': '%s: %s' % (t, line), 'Cmd': 'diff:' + d} for t, d, line in STYLES]}
        if self.step == 'who':
            text = ['PICK A WANDERER', '', 'One ready-made character for each role, or make your own (the last button).', '']
            opts = []
            for i, (p, ch) in enumerate(self.who):
                text += [chargen.summary(ch), '  ' + p['Plays'], '']
                opts.append({'Text': 'Play %s, the %s.' % (p['Name'], p['Role']), 'Cmd': 'who:%d' % i})
            opts.append({'Text': 'Make your own wanderer, step by step', 'Cmd': 'mk:start'})      # AF-03
            return {'Title': 'Quick play', 'Text': text, 'Options': opts}
        if self.step == 'make':
            return self.maker.view()
        if self.page == 'sheet':
            return self.sheet_view()
        if self.page == 'pack':
            return self.pack_view()
        if self.page == 'camp':
            return self.camp_view()
        if self.page == 'map':
            return self.map_view()
        v = game.view(self.st)
        lead = self.st['Party'][0]
        rib = [('Day', str(self.st['Day']))] + [(m['Name'], 'HP %d/%d' % (m['Hp']['cur'], m['Hp']['max'])) for m in self.st['Party']]
        out = {'Title': v['Title'], 'Text': [page_words(t) for t in list(self.st.get('Log') or [])[-300:]], 'Ribbon': rib,
               'Options': self.street_options([(l, c) for l, c in v['Options'] if c != 'bot']),
               'Keys': {'c': 'web:sheet', 'i': 'web:pack', 'm': 'web:map', 'r': 'web:camp'}}
        if game.mode(self.st) == 'fight':                 # AF-02: the fight drawn, as the PC's fight board; the newest lines under it
            import fightboard
            out['Draw'] = fightboard.draw(pygame, self.st, list(self.st.get('Log') or []))
        return out

    def street_options(self, opts):
        """In a town's square, the replies stand in street order with the place's name in front (the PC draws the street;
        AF-01). Anywhere else they stay as the game gives them."""
        st = self.st
        if game.mode(st) != 'story' or not battle.is_town_hub(st.get('Module'), st.get('Scene')):
            return [{'Text': l, 'Cmd': c} for l, c in opts]
        out, used = [], set()
        for kind, label, items in battle.street(opts):
            for l, c in items:
                if c not in used:
                    used.add(c)
                    out.append({'Text': '%s:  %s' % (label.upper(), l), 'Cmd': c})
        return out + [{'Text': l, 'Cmd': c} for l, c in opts if c not in used]

    # ---------------------------------------------------------- the world map (the PC's drawn map, AF-01)
    def map_view(self):
        st = self.st
        mp = mapview.load()
        kn = mapview.known(st, mp)
        me = mapview.here(st, mp, kn)
        tv = st.get('Travel')
        text = ['THE WORLD AS YOU KNOW IT']
        return {'Title': 'The map: day %d' % st.get('Day', 1), 'Text': text, 'Draw': self.draw_map,
                'Options': [{'Text': 'Back to the game', 'Cmd': 'web:back'}], 'Keys': {'m': 'web:back'}}

    def draw_map(self, surf, rect, front):
        import pygame
        st = self.st
        mp = mapview.load()
        kn = mapview.known(st, mp)
        me = mapview.here(st, mp, kn)
        quests = mapview.quest_places(st, mp)
        grid = mapview.terrain_grid(st)
        sc = min(rect.w / float(mapview.W), (rect.h - 90) / float(mapview.H))
        ox, oy = rect.x, rect.y + 22
        tw = mapview.TILE * sc

        def col(h):
            h = h.lstrip('#')
            return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))

        def P(x, y):
            return int(ox + x * sc), int(oy + y * sc)
        pygame.draw.rect(surf, col(mapview.INK['fog']), (ox, oy, int(mapview.W * sc), int(mapview.H * sc)))
        for j, row in enumerate(grid):
            for i, (kind, how) in enumerate(row):
                if how is None:
                    continue
                base, speck = mapview.TERRAIN.get(kind, mapview.TERRAIN['ash'])
                c = col(base)
                if how == 'rumor':
                    c = tuple(int(v * 0.55) for v in c)
                pygame.draw.rect(surf, c, (int(ox + i * tw), int(oy + j * tw), int(tw) + 1, int(tw) + 1))
                if (i * 7 + j * 3) % 5 == 0:
                    pygame.draw.rect(surf, col(speck), (int(ox + i * tw + tw / 3), int(oy + j * tw + tw / 3), max(1, int(tw / 4)), max(1, int(tw / 4))))
        small = front.small
        for p in mp['Places']:
            how = kn.get(p['Id'])
            if not how:
                continue
            x, y = P(p['X'], p['Y'])
            rr = int((9 if p.get('Town') else 6))
            c = col(mapview.INK['green'] if p.get('Glow') else (mapview.INK['amber'] if p.get('Town') else mapview.INK['rust'])) if how == 'seen' else col(mapview.INK['dim'])
            if how == 'seen':
                pygame.draw.circle(surf, c, (x, y), rr)
            pygame.draw.circle(surf, c, (x, y), rr, 2)
            name = small.render(p['Name'] + ('' if how == 'seen' else ' ?'), True, col(mapview.INK['text'] if how == 'seen' else mapview.INK['dim']))
            plate = pygame.Rect(0, 0, name.get_width() + 6, name.get_height() + 2)
            plate.midtop = (x, y + rr + 2)
            pygame.draw.rect(surf, col(mapview.INK['paper']), plate)
            surf.blit(name, (plate.x + 3, plate.y + 1))
            if p['Id'] in quests:
                surf.blit(front.font.render('!', True, col(mapview.INK['amber'])), (x + rr + 2, y - rr - 12))
        if me:
            x, y = P(me['X'], me['Y'])
            pygame.draw.circle(surf, col(mapview.INK['amber']), (x, y), 16, 2)
            t = front.small.render('YOU SET OUT FROM HERE' if st.get('Travel') else 'YOU ARE HERE', True, col(mapview.INK['amber']))
            surf.blit(t, (x - t.get_width() // 2, y - 34))
        tv = st.get('Travel')
        if tv and me:
            to = str(tv.get('To', '')).split(':')[0]
            dest = next((p for p in mp['Places'] if (p['Id'] == to or p['Seen'].split(':')[0] == to) and p['Id'] != me['Id']), None)
            if dest:
                a, b = P(me['X'], me['Y']), P(dest['X'], dest['Y'])
                pygame.draw.line(surf, col(mapview.INK['amber']), a, b, 2)
                total = max(int(tv.get('Days', 0) or 0), int(tv.get('Left', 0)) + 1)
                f = 1 - (int(tv.get('Left', 0)) + 0.5) / float(total + 0.5)
                pygame.draw.circle(surf, col(mapview.INK['amber']), (int(a[0] + (b[0] - a[0]) * f), int(a[1] + (b[1] - a[1]) * f)), 5)
        surf.blit(front.font.render('THE WORLD AS YOU KNOW IT', True, col(mapview.INK['amber'])), (rect.x, rect.y))
        y = oy + int(mapview.H * sc) + 8
        lines = ['Filled: places you have been.  Hollow, with ?: only heard of.  Green: the Glow.  !: an open quest.  Dark: not yet known.']
        try:
            from ashfall import sky
            lines.append('Day %d.  %s' % (st.get('Day', 1), sky.describe(st)))
        except Exception:
            pass
        if tv:
            lines.append('On the road: %s, %d more day%s.' % (game.where(tv['Terrain']), tv['Left'], '' if tv['Left'] == 1 else 's'))
        for ln in lines:
            for part in front.wrap(ln, front.small, rect.w):
                surf.blit(front.small.render(part, True, (200, 190, 170)), (rect.x, y))
                y += front.small.get_height() + 2

    # ---------------------------------------------------------- the sheet and the pack (the PC's sheet window, in words)
    def tabs(self, page):
        out = []
        for i, m in enumerate(self.st['Party']):
            if i != self.idx:
                out.append({'Text': '%s: %s' % ('Sheet' if page == 'sheet' else 'Pack', m['Name']), 'Cmd': 'web:%s:%d' % (page, i)})
        return out

    def sheet_view(self):
        c = self.st['Party'][self.idx]
        o, r, b = rules.get('Origins', c['Origin']), rules.get('Roles', c['Role']), rules.get('Backgrounds', c['Background'])
        a = rules.abilities(c)
        ac, how = rules.armor_class(c)
        t = [c['Name'].upper(),
             '%s%s %s %d, %s. %s' % (o['Name'], (' (%s)' % c['Stock']) if c.get('Stock') else '', r['Name'], c['Level'], b['Name'], c.get('Look', '')), '',
             'HP %d/%d   AC %d (%s)   Speed %d ft   Proficiency +%d' % (c['Hp']['cur'], c['Hp']['max'], ac, how, rules.speed(c), rules.prof(c['Level'])),
             'XP %d (next level at %d)   Rads %d%s' % (c.get('Xp', 0), game.XP[min(19, c['Level'])], c.get('Rads', 0), ('   SICK %d' % rules.sickness(c)) if rules.sickness(c) else ''),
             'Saves: %s.' % ', '.join(r['Saves']), '',
             'ABILITIES', '   '.join('%s %d (%s)' % (k, a[k], rules.sg(rules.mod(a[k]))) for k in rules.ABIL), '',
             'WORN AND WIELDED']
        for slot, word in (('weapon', 'Weapon'), ('armor', 'Armour'), ('ring', 'Ring')):
            t.append('%s: %s' % (word, c['Equipped'].get(slot) or '(nothing)'))
        t += ['', 'ATTACKS']
        for at in rules.attacks(c):
            t.append('%s: %s to hit, %s %s damage' % (at['Name'], rules.sg(dice.total(0, at['Parts'])), at['Dice'], rules.sg(rules.amod(c, at['Abil']))))
        t += ['', 'SKILLS   (* = trained)']
        for sk in sorted(rules.content()['Skills']):
            parts = rules.skill_parts(c, sk)
            t.append('%s%s %s   (%s)' % ('* ' if sk in c['Skills'] else '   ', sk, rules.sg(dice.total(0, parts)), dice.bonus_text(parts) or '+0'))
        t += ['', 'ORIGIN AND ROLE'] + ['- ' + x for x in o['Traits']] + ['- ' + r['Feature']]
        for m in c.get('Modules', []):
            md = rules.get('Modules', m)
            t.append('- Module: %s: %s' % (md['Name'], md['Text']))
        if c['Mutations']:
            t += ['', 'MUTATIONS']
            for m in c['Mutations']:
                mm = rules.get('Mutations', m)
                t += ['%s (%s)' % (mm['Name'], mm['Kind']), '  Power: %s' % mm['Power'].replace('Power: ', '', 1), '  Quirk: %s' % mm['Quirk']]
        t += ['', 'PACK', rules.pack_line(c), ', '.join('%s x%d' % kv for kv in sorted(c['Inventory'].items()) if kv[1] > 0) or '(empty)']
        opts = [{'Text': 'Open the pack', 'Cmd': 'web:pack:%d' % self.idx}] + self.tabs('sheet') + [{'Text': 'Back to the game', 'Cmd': 'web:back'}]
        return {'Title': 'Character sheet: %s' % c['Name'], 'Text': t, 'Options': opts, 'Top': True,
                'Keys': {'c': 'web:back', 'i': 'web:pack:%d' % self.idx}}

    def pack_view(self):
        c = self.st['Party'][self.idx]
        t = ['%s\'S PACK' % c['Name'].upper(), rules.pack_line(c), '']
        held = [(k, q) for k, q in sorted(c['Inventory'].items()) if q > 0]
        for k, q in held:
            it = rules.item(k) or {}
            worn = ' (in use)' if k in c['Equipped'].values() else ''
            t.append('%s x%d%s' % (k, q, worn) + (' - %s' % it['Text'] if it.get('Text') else ''))
        if not held:
            t.append('(empty)')
        if self.said:
            t += [''] + self.said
        fighting = game.mode(self.st) != 'story'
        if fighting:
            t += ['', 'Using, wearing and handing things over waits until you are out of this. In a fight, the fight\'s own buttons use items.']
            acts = []
        else:
            acts = [{'Text': l, 'Cmd': 'web:do:' + cmd} for l, cmd in game.pack_actions(self.st, c)]
        opts = acts + [{'Text': 'Character sheet', 'Cmd': 'web:sheet:%d' % self.idx}] + self.tabs('pack') + [{'Text': 'Back to the game', 'Cmd': 'web:back'}]
        return {'Title': 'Pack: %s' % c['Name'], 'Text': t, 'Options': opts, 'Top': True,
                'Keys': {'c': 'web:sheet:%d' % self.idx, 'i': 'web:back'}}

    def camp_view(self):
        """GEM-511: the PC's rest buttons and its Companions window, as one page."""
        st = self.st
        free, ro = game.mode(st) == 'story', game.roster(st)
        t = ['CAMP', '', 'Day %d.' % st.get('Day', 1), '', 'TRAVELING WITH YOU (%d of 3)' % len(st['Party'])]
        for m in st['Party']:
            t.append('%s   HP %d/%d%s' % (m['Name'], m['Hp']['cur'], m['Hp']['max'], '   (fallen)' if m.get('Dead') else ''))
        t += ['', 'WAITING FOR YOU (%d)' % len(ro)]
        for _i, c in sorted(ro.items()):
            t += [chargen.summary(c)] + (['  ' + c['Bio']] if c.get('Bio') else [])
        if not ro:
            t.append('Nobody yet. People you help in the regions may ask to travel with you.')
        if self.said:
            t += [''] + [page_words(x) for x in self.said]
        opts = []
        if not free:
            t += ['', 'Resting and changing companions wait until you are out of this.']
        else:
            t += ['', 'A short rest gives half your HP back, and your powers. A long rest gives all of it, and a day passes.']
            opts = [{'Text': 'Short rest', 'Cmd': 'web:do:rest short'}, {'Text': 'Long rest: sleep, and a day passes', 'Cmd': 'web:do:rest long'}]
            if len(st['Party']) < 3:
                opts += [{'Text': 'Ask %s to join you' % c['Name'], 'Cmd': 'web:do:join %s' % i} for i, c in sorted(ro.items())]
            elif ro:
                t.append('Your party is full (three at most). Ask someone to wait first.')
            opts += [{'Text': ('Leave %s to rest' if c.get('Dead') else 'Ask %s to wait') % c['Name'], 'Cmd': 'web:do:leave %s' % c['Id']} for c in st['Party'][1:]]
        return {'Title': 'Camp', 'Text': t, 'Options': opts + [{'Text': 'Back to the game', 'Cmd': 'web:back'}], 'Top': True, 'Keys': {'r': 'web:back'}}

    def web_cmd(self, cmd):
        w = cmd.split(':', 2)
        if w[1] == 'back':
            self.page, self.said = None, []
        elif w[1] == 'do':
            self.said = game.command(self.st, w[2])
        else:
            self.page, self.said = w[1], []
            if len(w) > 2:
                self.idx = int(w[2])
            self.idx = min(self.idx, len(self.st['Party']) - 1)

    def command(self, cmd):
        if cmd.startswith('diff:'):
            self.diff, self.step = cmd[5:], 'who'
        elif cmd.startswith('who:'):
            ch = chargen.finish(chargen.premade_draft(chargen.PREMADES[int(cmd[4:])]))
            self.st, lines = game.new_game(ch, self.diff, seed=rng.seed(), tutor=True)
            self.st['Log'] = list(lines)
            self.step = 'game'
        elif cmd == 'mk:start':                           # AF-03: make your own, chargen's steps
            import makeyour
            self.maker, self.step = makeyour.Maker(), 'make'
        elif cmd == 'mk:quit':
            self.step = 'who'
        elif cmd.startswith('mk:') and self.step == 'make':
            if self.maker.command(cmd) == 'done':
                ch = chargen.finish(self.maker.d)
                self.st, lines = game.new_game(ch, self.diff, seed=rng.seed(), tutor=True)
                self.st['Log'] = list(lines)
                self.step = 'game'
        elif cmd.startswith('web:'):
            if self.st is not None:
                self.web_cmd(cmd)
        else:
            game.command(self.st, cmd)
        self.companions()
        return self.view()

    def companions(self):
        """A companion's turn in a fight is the game's 'bot' move (the PC window runs it by itself). Run it here too, or the
        fight would stop with no buttons (found in Doc's AF-01 soak, 12-08)."""
        for _ in range(40):
            if self.st is None:
                return
            opts = game.view(self.st)['Options']
            if not opts or any(c != 'bot' for _, c in opts):
                return
            game.command(self.st, 'bot')


TMP = os.path.join(tempfile.gettempdir(), 'ashfall_web.json')


async def main():
    pygame.init()
    pygame.display.set_caption('Ashfall')
    screen = pygame.display.set_mode((textfront.W, textfront.H))
    w = Web()

    def snapshot():
        """The PC's own save file, plus how you like to play: "Save file" makes one the PC can open (GEM-511)."""
        if w.st is None:
            return None
        game.save(w.st, TMP)
        with open(TMP, encoding='utf-8') as h:
            return dict(json.load(h), WebDiff=w.diff)

    def restore(obj):
        """Takes this page's saves, old and new, and the PC's. It goes in only if the game can show it; if not, nothing changes."""
        old = obj.get('State') if isinstance(obj, dict) else None
        state = old if isinstance(old, dict) else obj
        if not (isinstance(state, dict) and isinstance(state.get('Party'), list) and state['Party'] and 'Scene' in state and 'Seed' in state):
            raise ValueError('not an Ashfall save')
        kept = (w.st, w.diff, w.step, w.page, w.idx, w.said)
        dice_then = rng.state() if rng.started() else None
        try:
            with open(TMP, 'w', encoding='utf-8') as h:
                json.dump(dict((k, x) for k, x in state.items() if k != 'WebDiff'), h)
            w.st = game.load(TMP)
            w.diff, w.step, w.idx, w.said = state.get('WebDiff') or obj.get('Diff') or 'normal', 'game', 0, []
            for w.page in ('sheet', 'pack', 'camp', None):
                w.view()
            w.companions()
        except Exception:
            w.st, w.diff, w.step, w.page, w.idx, w.said = kept
            if dice_then is not None:
                rng.init(int(dice_then['Seed']), int(dice_then['Draws']))
            raise
        w.st['Log'] = list(w.st.get('Log') or [])[-300:] + ['', 'Welcome back, wanderer. Day %d.' % w.st.get('Day', 1)]
        front.refresh()

    bar = websave.Bar(pygame, textfront.W, keys=(('Map', pygame.K_m), ('Sheet', pygame.K_c), ('Pack', pygame.K_i), ('Camp', pygame.K_r)))
    keeper = websave.Keeper('ashfall', 'Ashfall-save.json', snapshot, restore, bar)
    front = textfront.TextFront(screen, w.view, w.command, 'Ashfall', accent=(230, 120, 70), keeper=keeper)
    keeper.start()
    clock = pygame.time.Clock()
    good, trips = snapshot(), 0                               # the last game that could be shown
    while True:
        try:
            events = pygame.event.get()
            for ev in events:
                textfront.handle(front, fix(ev))
            front.draw()
            if any(ev.type in (pygame.KEYDOWN, pygame.MOUSEBUTTONUP, pygame.MOUSEBUTTONDOWN) for ev in events):
                good = snapshot()
            trips = 0
        except Exception:                                     # GEM-511: a step that cannot be shown does not stop the page
            traceback.print_exc()
            trips += 1
            keeper.dirty = False
            try:
                if good is None or trips > 2:
                    raise ValueError('nothing good to go back to')
                restore(good)
                websave.put(keeper.key, good)
                bar.say('That step did not work. Your game is back where it was.')
            except Exception:
                if good is not None:
                    websave.put(keeper.key + ':bad', good)
                websave.clear(keeper.key)
                w.__init__()
                front.refresh()
                good, trips = None, 0
                bar.say('That game could not go on. A copy is kept; here is a new one.')
        clock.tick(30)
        await asyncio.sleep(0)


asyncio.run(main())
