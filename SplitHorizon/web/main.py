# Split Horizon 2 - browser build (pygbag): the game's own engine under a tablet-first window (web/textfront.py).
# Doc 12-08: the page scales the canvas, and clicks landed on the wrong tile. The mouse is read from the page here,
# in the canvas's own pixels, and handed to the game as if pygame had said it.
import asyncio, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, 'web'))
import pygame
import json, tempfile
import textfront
import websave
import runmap
from splithorizon import console, dossier, finance, life, moves, news, party, phone, pulse, state as state_module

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


RIBBON = (('RUN', (('Board', 'board'), ('Jack in', 'screen:jackin'), ('Scan', 'scan'), ('Copy', 'copy'), ('Jack out', 'jackout'))),
          ('DECK', (('Programs', 'screen:programs'), ('Parts', 'screen:parts'), ('Deck', 'screen:deck'), ('Studio', 'screen:studio'))),
          ('CITY', (('Shop', 'screen:shop'), ('Stores', 'screen:stores'), ('Dealers', 'screen:dealers'), ('Pawn', 'screen:pawn'), ('Fence', 'screen:fence'), ('Undertow', 'screen:den'),
                    ('Noodles', 'screen:bar'), ('Clinic', 'screen:clinic'), ('Market', 'screen:market'), ('Trade', 'screen:trade'), ('Contracts', 'screen:contracts'), ('Stash', 'screen:stash'),
                    ('Modules', 'screen:modules'))),
          ('RUNNER', (('Chrome', 'screen:chrome'), ('Sheet', 'screen:sheet'), ('Skills', 'screen:skills'), ('Implants', 'screen:implants'), ('Standing', 'screen:standing'),
                      ('Journal', 'screen:journal'), ('Insure', 'screen:insure'), ('Crew', 'screen:crew'), ('Home', 'screen:home'), ('Bank', 'screen:bank'), ('School', 'screen:school'))),
          ('SYSTEM', (('Recap', 'recap'), ('Help', 'help'), ('Rest', 'rest'))))
SCREEN_VERBS = {'jackin': 'board', 'programs': 'deck', 'parts': 'parts', 'deck': 'deck', 'shop': 'shop', 'clinic': 'pay', 'market': 'market',
                'feed': 'feed', 'modules': 'modules', 'dealers': 'dealers', 'sheet': 'sheet', 'skills': 'skills', 'implants': 'implants', 'standing': 'standing',
                'journal': 'journal', 'insure': 'insure', 'crew': 'crew', 'bar': 'bar',
                'home': 'home', 'fence': 'fence', 'stores': 'stores', 'pawn': 'pawn', 'den': 'den', 'studio': 'studio', 'bank': 'bank', 'school': 'school', 'trade': 'goods', 'chrome': 'chrome', 'contracts': 'terms', 'stash': 'stash'}
STYLES = (('For the story', 'easy', 'The city is kinder: you are here for the people and the tale.'),
          ('In the thick of it', 'normal', 'The city as the rules write it. Every roll shown.'),
          ('Hard', 'hard', 'The city plays rough.'),
          ('Master', 'master', 'You have run this grid before.'))
ROLES = (('decker', 'Decker: you run the net.'), ('gun', 'Gun: you hold the door.'), ('mage', 'Mage: the city has a second, older grid.'),
         ('face', 'Face: you talk the job into being.'), ('rigger', 'Rigger: drones and wheels.'))


class Web(object):
    """The welcome (how you like to play, who you are), then the console game with the window's own move list."""
    def __init__(self):
        self.game, self.step, self.diff, self.role, self.screen, self.log, self.menu = None, 'welcome', 'normal', 'decker', '', [], None
        self.page = None                                  # the window's side screens (owner 16:47): dossier, phone, news, life

    def view(self):
        if self.step == 'welcome':
            return {'Title': 'Welcome', 'Text': ['SPLIT HORIZON', '', 'Before you jack in, two questions so the city fits the way you like to play.',
                                                 'Every roll is shown. (In the browser the game rolls the dice.)', '', 'How do you like to play?'],
                    'Options': [{'Text': '%s: %s' % (t, w), 'Cmd': 'diff:' + d} for t, d, w in STYLES]}
        if self.step == 'role':
            return {'Title': 'Who are you?', 'Text': ['WHO ARE YOU IN THIS CITY?', '', 'Your primary role. A crew fills the others later.'],
                    'Options': [{'Text': w, 'Cmd': 'role:' + r} for r, w in ROLES]}
        g, st = self.game, self.game['State']
        rib = [('Day', str(st['Day'])), ('Credits', str(st['Credits'])), ('Heat', str(st['Heat'])), ('Level', str(st['Level']))]
        if self.page:
            v = self.page_view()
            v['Ribbon'] = rib
            return v
        if self.menu:
            plates = dict(RIBBON)[self.menu]
            return {'Title': self.menu, 'Text': self.log[-300:], 'Ribbon': rib,
                    'Options': [{'Text': n, 'Cmd': c} for n, c in plates] + [{'Text': 'Back', 'Cmd': 'menu:'}]}
        m = moves.moves(g, self.screen)
        opts = [{'Text': mv['Label'], 'Cmd': mv['Command']} for mv in m['Moves'] if str(mv['Command']) != 'open:matrix']
        if g['Run'] is None and not st['Pending'] and not st['PendingEvent'] and not g.get('Fight') and not g.get('Desk'):
            opts += [{'Text': 'Menu: %s' % name.title(), 'Cmd': 'menu:' + name} for name, _ in RIBBON if name != 'RUN']
        out = {'Title': '%s   %s' % (console.prompt(g), m.get('Title') or ''), 'Text': self.log[-300:], 'Ribbon': rib, 'Options': opts,
               'Keys': {'d': 'open:dossier', 'p': 'open:phone', 'n': 'open:news', 'l': 'open:life'}}
        run = g['Run']
        if run is not None and run.get('Status') == 'active' and run.get('Puzzle') is None and not g.get('Fight') and not g.get('Desk'):
            out['Draw'] = runmap.draw(pygame, g, self.log)    # SH-02: the run drawn, the last roll as a die; the newest lines under it
        return out

    # ---------------------------------------------------------- the PC window's side screens, in words
    def page_view(self):
        g, st, ct = self.game, self.game['State'], self.game['Content']
        name = self.page
        back = [{'Text': 'Back to the game', 'Cmd': 'page:back'}]
        if name.startswith('dossier'):
            tab = name.split(':')[1] if ':' in name else 'runner'
            d = dossier.dossier_model(g)
            t = []
            if tab == 'runner':
                t = ['%s - %s, level %d (%s)' % (d['Handle'].upper(), d['Role'], d['Level'], d['Rank']),
                     'XP %d (next level at %d)   Skill points %d' % (d['Xp'], d['XpTo'], d['SkillPoints']),
                     'Day %d, act %d.   Difficulty: %s.   Rating: %s.' % (d['Day'], d['Act'], d['Difficulty'], d['Rating'])]
                if d['Background']:
                    t += ['Before the deck: %s. %s' % (d['Background'], d['BackgroundLine'])]
                t += ['', 'Heat %d   Humanity %d   Satisfaction %s   Credits %d   Outfit: %s' % (d['Heat'], d['Humanity'], d['Satisfaction'], d['Credits'], d['Outfit']),
                      'Reputation: ' + (', '.join('%s %s' % kv for kv in sorted(d['Rep'].items())) or 'none yet'), '', 'SKILLS']
                for sk in d['Skills']:
                    t.append('%-22s %s %s' % (sk['Name'], '#' * sk['Rank'] + '.' * max(0, 5 - sk['Rank']), ('- ' + sk['Changes']) if sk['Changes'] else ''))
                t += ['', 'IMPLANTS'] + (['%s (humanity -%d): %s' % (i['Name'], i['Humanity'], i['What']) for i in d['ImplantRows']] or ['none'])
            elif tab == 'deck':
                dk = d['Deck']
                t = ['THE DECK: %s' % (dk['Chassis'] or 'your deck'), 'Memory %d of %d   Integrity %d   Trace %d   Cooling %d' % (dk['Memory'], dk['MemoryMax'], dk['Integrity'], dk['Trace'], dk['Cooling']), '', 'PROGRAMS']
                for c in sorted(d['Programs'], key=lambda c: (not c['Loaded'], c['Category'], c['Name'])):
                    t.append('%s %s (%s) strength %d, %d ticks, memory %d%s' % ('[loaded] ' if c['Loaded'] else '[stored] ', c['Name'], c['Category'], c['Strength'], c['Ticks'], c['Memory'],
                                                                              (', protocol ' + c['Protocol']) if c['Protocol'] else ''))
                    if c['What']:
                        t.append('    ' + c['What'])
            elif tab == 'crew':
                t = ['THE CREW']
                for m in d['Crew']:
                    t += ['%s - %s%s, wage %d. Loyalty %d, burnout %d.%s%s' % (m['Name'], m['Class'], (' (%s)' % m['School']) if m['School'] else '', m['Wage'], m['Loyalty'], m['Burnout'],
                                                                         ' Seated for the next job.' if m['Seated'] else '', ' OUT for now.' if m['Out'] else '')]
                    if m['Line']:
                        t.append('    "%s"' % m['Line'])
                if not d['Crew']:
                    t.append('No crew yet.')
            elif tab == 'standing':
                t = ['STANDING WITH THE FACTIONS (-100 to 100)']
                for f in d['Standing']:
                    t.append('%-28s %+4d  %s' % (f['Name'], f['Value'], f['Rank']))
            opts = [{'Text': 'Dossier: %s' % x.title(), 'Cmd': 'page:dossier:' + x} for x in ('runner', 'deck', 'crew', 'standing') if x != tab]
            return {'Title': 'DOSSIER: %s' % tab.upper(), 'Text': t, 'Top': True, 'Options': opts + back}
        if name.startswith('phone'):
            who = name.split(':', 1)[1] if ':' in name else ''
            if who:
                box = phone.thread(st, who)
                t = ['PHONE: %s' % who.upper(), '']
                for m in box:
                    kind = m.get('Kind', 'text')
                    t += ['#%d  day %d%s' % (int(m['N']), int(m['Day']), ('  ' + kind.upper()) if kind != 'text' else ''), m['Text'], '']
                opts = []
                for o, record in pulse.offers_open(st, ct):
                    if record.get('From') == who:
                        t += ['OFFER %d: %s' % (int(o['N']), record.get('Text', 'An offer.')), '']
                        opts += [{'Text': 'Offer %d: yes' % int(o['N']), 'Cmd': 'answer:%d:yes' % int(o['N'])}, {'Text': 'Offer %d: no' % int(o['N']), 'Cmd': 'answer:%d:no' % int(o['N'])}]
                return {'Title': 'Phone: %s' % who, 'Text': t, 'Options': opts + [{'Text': 'All messages', 'Cmd': 'page:phone'}] + back}
            found = phone.threads(st)
            t = ['PHONE: %d unread.' % phone.unread(st), ''] + ['%s%s: %s' % (s, ' (%d new)' % n if n else '', last['Text'][:120]) for s, n, last in found]
            if not found:
                t.append('No messages.')
            return {'Title': 'Phone', 'Text': t, 'Top': True,
                    'Options': [{'Text': 'Read %s%s' % (s, ' (%d new)' % n if n else ''), 'Cmd': 'page:phone:' + s} for s, n, _ in found] + back}
        if name.startswith('news'):
            which = name.split(':', 1)[1] if ':' in name else ''
            outlets = news.rules(ct).get('Outlets') or {}
            if which == 'feed':
                t = ['THE FEED: every line the city put out.', ''] + list(reversed(st.get('Feed', [])))[:200]
            else:
                t = news.paper_text(st, ct, which, days=14)
            opts = [{'Text': o['Name'], 'Cmd': 'page:news:' + k} for k, o in outlets.items() if k != which] + ([{'Text': 'The feed', 'Cmd': 'page:news:feed'}] if which != 'feed' else [])
            return {'Title': 'The papers, day %d' % int(st['Day']), 'Text': t, 'Top': True, 'Options': opts + back}
        if name.startswith('life'):
            t = list(life.goals_text(st, ct)) + ['', 'Jones (the rival) chases the same four goals. Reach yours first.', '']
            t += list(life.career_text(st, ct)) + [''] + list(life.school_text(st, ct)) + [''] + list(life.bank_text(st, ct)) + ['']
            money = finance.summary(st, ct)
            t.append('MONEY: net worth %d. This week: earned %d, spent %d.' % (money['Net'], money['Earned'], -money['Spent']))
            for heading, items in money['Sections']:
                if heading.startswith('What you hold'):
                    continue
                t.append(heading.upper())
                for label, value in items:
                    t.append('  %s %s' % (label, ('%+d' % value) if isinstance(value, int) and value else ('' if isinstance(value, int) else value)))
            more = [{'Text': l, 'Cmd': c} for l, c in (('Stores', 'screen:stores'), ('Home', 'screen:home'), ('Pawn', 'screen:pawn'), ('Undertow', 'screen:den'), ('Markets', 'screen:market'))]
            return {'Title': 'Life', 'Text': t, 'Top': True, 'Options': more + back}
        self.page = None
        return self.view()

    def send(self, line):
        self.log.append('> ' + line)
        self.log += [str(x) for x in console.command(self.game, line)]
        self.log = self.log[-1500:]

    def command(self, cmd):
        if cmd.startswith('diff:'):
            self.diff, self.step = cmd[5:], 'role'
        elif cmd.startswith('role:'):
            self.role = cmd[5:]
            self.game, lines = console.start('runner', int.from_bytes(os.urandom(3), 'big'), '', difficulty_level=self.diff, tutorial=True, role=self.role)
            self.log = [str(x) for x in lines]
            self.step = 'game'
        elif cmd.startswith('menu:'):
            self.menu = cmd[5:] or None
        elif cmd.startswith('open:') or cmd.startswith('page:'):
            name = cmd.split(':', 1)[1]
            if name in ('matrix', 'back', ''):
                self.page = None
            else:
                self.page, self.menu = name, None
        elif cmd.startswith('answer:'):
            _, n, word = cmd.split(':')
            self.send('reply %s %s' % (n, word))
        else:
            self.menu, self.page = None, None
            if cmd.startswith('screen:job:') or (cmd.count(':') == 2 and cmd.startswith('screen:')):
                self.screen = cmd[7:]
            elif cmd.startswith('screen:'):
                name = cmd[7:]
                self.screen = '' if name == 'jackin' else name
                self.send(SCREEN_VERBS.get(name, 'board'))
            else:
                if cmd.split()[:1] in (['board'], ['jobs'], ['rest']) or self.screen.startswith('job:'):
                    self.screen = ''
                was_run = self.game['Run'] is not None
                self.send(cmd)
                st = self.game['State']
                if was_run != (self.game['Run'] is not None) or st['Pending'] or st['PendingEvent']:
                    self.screen = ''
        return self.view()


TMP = os.path.join(tempfile.gettempdir(), 'splithorizon_web.json')


async def main():
    pygame.init()
    pygame.display.set_caption('Split Horizon')
    screen = pygame.display.set_mode((textfront.W, textfront.H))
    w = Web()

    def snapshot():
        if w.game is None or w.game['Run'] is not None or w.game.get('Fight') or w.game.get('Desk'):
            return None                                   # mid-run or mid-fight: the last calm moment stays the save
        state_module.save(w.game['State'], TMP)
        with open(TMP, encoding='utf-8') as h:
            return {'State': json.load(h), 'Log': w.log[-200:], 'Diff': w.diff, 'Role': w.role}

    def restore(obj):
        with open(TMP, 'w', encoding='utf-8') as h:
            json.dump(obj['State'], h)
        state = state_module.load(TMP)
        w.game = console.new_game(state, console.load_content(), '')
        w.log = list(obj.get('Log') or []) + ['', 'Welcome back, %s. Day %d.' % (state.get('Handle', 'runner'), int(state.get('Day', 1)))]
        w.diff, w.role, w.step, w.screen, w.menu, w.page = obj.get('Diff', 'normal'), obj.get('Role', 'decker'), 'game', '', None, None
        front.refresh()

    bar = websave.Bar(pygame, textfront.W, keys=(('Dossier', pygame.K_d), ('Phone', pygame.K_p), ('News', pygame.K_n)))
    keeper = websave.Keeper('splithorizon', 'SplitHorizon-save.json', snapshot, restore, bar)
    front = textfront.TextFront(screen, w.view, w.command, 'Split Horizon', accent=(90, 220, 255), keeper=keeper)
    keeper.start()
    clock = pygame.time.Clock()
    while True:
        for ev in pygame.event.get():
            textfront.handle(front, fix(ev))
        front.draw()
        clock.tick(30)
        await asyncio.sleep(0)


asyncio.run(main())
