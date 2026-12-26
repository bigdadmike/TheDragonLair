"""ui.py - Starfall's window. It knows nothing about the rules: it shows game.view(state) and sends back a Cmd.
Keys: 1-9 and 0 pick a reply, letters pick the rest, F11 fullscreen, F5 save, F9 load, R reader on/off, Esc leaves fullscreen."""
import os
import re
import sys
import tkinter as tk
from tkinter import messagebox

from . import VERSION, core, dice, form, game, glossary, icons, look, people, rulecards, scenes, sector, sound, speech

BG, PANEL, INK, DIM, GOLD, CYAN, RED, GREEN = '#0b1020', '#131a30', '#d7deee', '#7f8bab', '#f2c14e', '#6fd3ff', '#ff7a6b', '#8fe08f'
KEYS = '1234567890abcdefghijklmnopqrstuvwxyz'
SAVE = os.path.join(core.ROOT, 'saves', 'captain.json')       # the captain's own save: F5, and the game saves itself here as you go
SLOTS = 9                                                       # Doc's queue (owner): save slots and a manager, Ashfall 1.9.32's shape


def saves_dir():
    return os.path.dirname(SAVE)


def save_files():
    """Every save in the folder, newest first."""
    d = saves_dir()
    if not os.path.isdir(d):
        return []
    return sorted((os.path.join(d, f) for f in os.listdir(d) if is_save_name(f)),
                  key=os.path.getmtime, reverse=True)


def is_save_name(f):
    """GEM-500 (NetRunner): only the captains' files and the slots are saves; prefs.json and anything else in the folder are not."""
    return f.endswith('.json') and (f.startswith('slot-') or f == os.path.basename(SAVE) or f in BEFORE)


def before_path():
    return os.path.join(saves_dir(), BEFORE[0])


def landing_key(state):
    """Where and when she last put down: a new one means a landing that has not been saved yet (NetRunner)."""
    return (state.get('At'), state.get('LandDay'))


def should_autosave(state, last_key, cmd):
    """GEM-500 (review C16; NetRunner's rule): the game saves itself at every landing, once she stands in port with nothing
    open or is just down. The old rule (after an event or a 'done') still holds as well."""
    if state is None or state.get('Sub'):
        return False
    if state.get('Screen') == 'arrive':
        return landing_key(state) != last_key
    if state.get('Screen') != 'port':
        return False
    return landing_key(state) != last_key or str(cmd).startswith(('ev:', 'done'))


BEFORE = ['captain-before.json', 'captain-before-2.json', 'captain-before-3.json']     # GEM-500: the captains you had before pressing New


def _whose(path):
    """(name, seed) of the captain in a save, or None."""
    try:
        d = game.peek(path)
        return (d.get('Pc') or {}).get('Name'), d.get('Seed')
    except Exception:
        return None


def keep_the_last_captain():
    """GEM-500: a new captain's first landing writes over captain.json, so the captain in it is copied aside first (the last
    three are kept; the Saved captains window lists them). Returns True when one was kept."""
    import shutil
    if not os.path.exists(SAVE):
        return False
    now = _whose(SAVE)
    paths = [os.path.join(saves_dir(), n) for n in BEFORE]
    try:
        if not (os.path.exists(paths[0]) and _whose(paths[0]) == now):
            for a, b in ((paths[1], paths[2]), (paths[0], paths[1])):
                if os.path.exists(a):
                    os.replace(a, b)
        shutil.copy2(SAVE, paths[0])
        return True
    except OSError:
        return False


def slot_path(n):
    return os.path.join(saves_dir(), 'slot-%d.json' % n)


def one_save_only(state):
    """Gandor RULINGS 18:00 5: I am a master has one save (the captain's own, no slots)."""
    return (state or {}).get('Difficulty') == 'master'


def card_lines(d, path):
    """What a save card says: the captain, the ship, where and when."""
    import datetime
    pc, ship = d.get('Pc') or {}, d.get('Ship') or {}
    at = next((s['Name'] for s in (d.get('Sector') or {}).get('Systems', []) if s.get('Id') == d.get('At')), '?')
    kind = 'The captain\'s save (F5, and as you go)' if os.path.basename(path) == os.path.basename(SAVE) else \
        'The captain before this one (kept when you chose New)' if os.path.basename(path) == BEFORE[0] else \
        'An earlier captain (kept when you chose New)' if os.path.basename(path) in BEFORE else \
        'Slot %s' % os.path.basename(path)[5:-5] if os.path.basename(path).startswith('slot-') else 'Saved game'
    style = {'story': 'For the story', 'thick': 'In the thick of it', 'master': 'I am a master'}.get(d.get('Difficulty'), '')
    when = datetime.datetime.fromtimestamp(os.path.getmtime(path)).strftime('%d %b, %H:%M') if os.path.exists(path) else 'not on disk'
    return ['%s  -  level %s, the %s' % (pc.get('Name', '?'), pc.get('Level', '?'), ship.get('Name', '?')),
            'Day %s at %s.  %s mk.  %s owing.  %s' % (d.get('Day', '?'), at, '{:,}'.format(int(d.get('Marks', 0))), '{:,}'.format(int(ship.get('Balance', 0))), style),
            '%s  -  %s' % (kind, when)]
PREFS = os.path.join(core.ROOT, 'saves', 'prefs.json')
SOUNDS = os.path.join(core.ROOT, 'data', 'sound')
_ODDS = re.compile(r'\d+%')          # roll my own dice: a reply that shows its odds is a roll
LEVELS = (0, 30, 50, 70, 100)            # SF-15 (as Ashfall 1.9.46, owner 12-02): music and ambience levels
MUSIC_STEPS = LEVELS


class App(object):
    def __init__(self, root):
        self.root = root
        self.state = None
        self.job = None
        self.prefs = {'Reader': False, 'Voice': '', 'Rate': 0, 'Size': 13, 'Full': False, 'Sound': True, 'Music': 50, 'MusicWas': 50, 'Ambience': 70,
                      'Style': 'soft', 'Pictures': True, 'Cuts': True, 'Ticker': True}
        self.tab = 'GAME'
        self.rolls = []            # the dice tray's last five
        self.screen = 'title'
        self._hp_seen = None
        self._load_prefs()
        for k in ('Music', 'MusicWas', 'Ambience'):            # SF-15: an old saved level moves to the nearest new one
            v = int(self.prefs.get(k) or 0)
            self.prefs[k] = min(LEVELS, key=lambda lv: (abs(lv - v), lv)) if v else (0 if k != 'MusicWas' else 50)
        sound.STYLE = 'chip' if self.prefs.get('Style') == 'chip' else 'soft'
        self._watchdog(root)
        root.title('The Marigold Compact: A Space Trading Game  (%s)' % VERSION)
        try:                                              # SF-14 (owner 12-02 08:35): the falling star, not the batch-file gears
            here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            self._icon = tk.PhotoImage(file=os.path.join(here, 'data', 'starfall_icon.png'))
            root.iconphoto(True, self._icon)
            if os.name == 'nt':
                root.iconbitmap(default=os.path.join(here, 'marigold-compact.ico'))
        except Exception:
            pass
        root.configure(bg=BG)
        sw, sh = root.winfo_screenwidth(), root.winfo_screenheight()
        root.geometry('%dx%d' % (min(1280, max(900, sw - 40)), min(800, max(600, sh - 80))))
        root.minsize(900, 600)
        try:
            root.state('zoomed')              # Windows: start maximised
        except tk.TclError:
            pass
        self._build()
        for key, fn in (('<F11>', self.fullscreen), ('<Escape>', lambda e: self._full(False)), ('<F5>', lambda e: self.save()), ('<F9>', lambda e: self.load_window()),
                        ('<Control-plus>', lambda e: self._size(1)), ('<Control-equal>', lambda e: self._size(1)), ('<Control-minus>', lambda e: self._size(-1)), ('<Control-m>', lambda e: self.open_chart())):
            root.bind(key, fn)
        root.bind('<Key>', self._key)
        root.protocol('WM_DELETE_WINDOW', self.quit)
        if self.prefs['Full']:
            self._full(True)
        self.title_screen()
        self.root.after(300, lambda: self.play_cut(['title']))

    def _watchdog(self, root):
        """SF-15 (from Ashfall 1.9.47, owner 12-02 08:59): when the window stops
        answering for 8 seconds, what it was doing is written to hang-log.txt beside the game, so the next one can be fixed."""
        import threading
        import time as _t
        self._beat, self._last_cmd = _t.time(), ''

        def beat():
            self._beat = _t.time()
            try:
                root.after(500, beat)
            except tk.TclError:
                pass
        root.after(500, beat)
        main = threading.main_thread().ident

        def watch():
            logged = 0.0
            while True:
                _t.sleep(2)
                stalled = _t.time() - self._beat
                if 8 < stalled < 600 and self._beat != logged:          # W-30: longer than that is the lid closed, not a hang
                    logged = self._beat
                    try:
                        import traceback
                        frames = sys._current_frames()
                        with open(os.path.join(core.ROOT, 'hang-log.txt'), 'a', encoding='utf-8') as h:
                            h.write('\n=== %s  The Marigold Compact %s, Python %s: the window has not answered for %d s. Last command: %s\n' % (
                                _t.strftime('%Y-%m-%d %H:%M:%S'), VERSION, sys.version.split()[0], stalled, self._last_cmd))
                            h.write(''.join(traceback.format_stack(frames.get(main))) if main in frames else '(no stack)\n')
                            for ident, fr in frames.items():
                                if ident != main:
                                    h.write('--- thread %s\n%s' % (ident, ''.join(traceback.format_stack(fr)[-4:])))
                    except Exception:
                        pass
        threading.Thread(target=watch, daemon=True).start()

    def _one(self, key, **kw):
        """GEM-503: one window of each kind; asking for it again closes the older one instead of piling them up."""
        wins = self.__dict__.setdefault('_wins', {})
        old = wins.pop(key, None)
        try:
            if old is not None and old.winfo_exists():
                old.destroy()
        except tk.TclError:
            pass
        wins[key] = w = tk.Toplevel(self.root, **kw)
        return w

    # ------------------------------------------------------------ building
    def _build(self):
        r = self.root
        top = tk.Frame(r, bg=PANEL)
        top.pack(fill='x')
        self.title = tk.Label(top, text='THE MARIGOLD COMPACT', bg=PANEL, fg=GOLD, font=('Consolas', 16, 'bold'), anchor='w', padx=12, pady=6)
        self.title.pack(side='left')
        self.ticker = tk.Label(top, text='', bg=PANEL, fg=GREEN, font=('Consolas', 10), anchor='w', padx=12)   # SF-53 (owner 18:03/19:17): the ticker
        self.ticker.pack(side='left', fill='x', expand=True)
        self.ticker.configure(cursor='hand2')
        self.ticker.bind('<Button-1>', lambda e: self.papers())       # NetRunner (owner 18:03): click the ticker for the papers
        self._tick_text, self._tick_i = '', 0
        self.root.after(900, self._tick)
        self.rib = tk.Frame(r, bg=PANEL)                       # SF-17 (owner 12-02 09:18): the ribbon, as Ashfall's, with a mark on every button
        self.rib.pack(fill='x')
        self._opt_labels()
        self.ribbon = tk.Frame(r, bg=BG)
        self.ribbon.pack(fill='x', padx=10, pady=(6, 0))
        self.replies = tk.Frame(r, bg=BG)
        self.replies.pack(side='bottom', fill='x', padx=10, pady=(0, 10))
        self.whobox = tk.Canvas(r, bg=BG, height=76, highlightthickness=0)     # owner 17:52: who you are dealing with, Gold Box style
        self.who_on = False
        self.tray = tk.Canvas(r, bg=BG, height=66, highlightthickness=0)        # the dice tray, above the replies
        self.tray_on = False
        self.entry_row = tk.Frame(r, bg=BG)
        self.banner = tk.Canvas(r, bg='#05070f', height=176, highlightthickness=1, highlightbackground=PANEL)   # SF-5: the port, your hold
        self.banner.bind('<Configure>', lambda e=None: self._redraw_banner())
        self.road = tk.Canvas(r, bg='#05070f', height=30, highlightthickness=1, highlightbackground=PANEL)     # the road of making a captain, shown (Dexter 12-07)
        self.road.bind('<Configure>', lambda e=None: self._draw_road())
        mid = tk.Frame(r, bg=BG)
        mid.pack(fill='both', expand=True, padx=10, pady=6)
        self.mid = mid
        self.battle = tk.Canvas(mid, bg='#05070f', height=230, highlightthickness=1, highlightbackground=PANEL)   # the ship fight, seen (GEM-503: over the story, or beside it in a short window)
        self.battle.bind('<Configure>', lambda e=None: self._redraw_fight())
        self.map = tk.Canvas(mid, bg='#070b16', width=500, highlightthickness=1, highlightbackground=PANEL)
        self.map.bind('<Configure>', lambda e=None: self.draw_map())
        self.map.bind('<Button-1>', self.open_chart)                    # SF-17: the whole chart
        self.map.configure(cursor='hand2')
        self.map.bind('<Motion>', lambda e: self._chart_hover(self.map, e))
        self.map.bind('<Leave>', lambda e: self.map.delete('hover'))
        sb = tk.Scrollbar(mid)
        self._sb = sb
        sb.pack(side='right', fill='y')
        self.text = tk.Text(mid, bg=BG, fg=INK, wrap='word', relief='flat', padx=14, pady=10, yscrollcommand=sb.set, cursor='arrow', spacing1=2, spacing3=4,
                            insertwidth=0, highlightthickness=0)
        self.text.pack(side='left', fill='both', expand=True)
        sb.config(command=self.text.yview)
        self.entry = tk.Entry(self.entry_row, bg=PANEL, fg=INK, insertbackground=INK, relief='flat', width=28)
        self.entry.pack(side='left', padx=(14, 6), ipady=4)
        self.entry.bind('<Return>', lambda e: self._typed())
        tk.Button(self.entry_row, text='Use the name I typed', command=self._typed, bg=PANEL, fg=GOLD, relief='flat', font=('Consolas', 11)).pack(side='left')
        self._fonts()

    def _fonts(self):
        n = self.prefs['Size']
        self._small = False
        self.font = ('Consolas', n)
        self.text.configure(font=self.font)
        self.entry.configure(font=self.font)
        self.text.tag_configure('roll', foreground=CYAN)
        self.text.tag_configure('said', foreground=GOLD)
        self.text.tag_configure('head', foreground=GOLD, font=('Consolas', n, 'bold'))
        self.text.tag_configure('board', font=('Consolas', max(8, n - 1)))   # SF-11: the captains' board, a size smaller
        self.text.tag_configure('cold', foreground=RED)
        self.text.tag_configure('warm', foreground=GREEN)
        self.text.tag_configure('good', foreground=GREEN)
        self.text.tag_configure('bad', foreground=RED)
        self.text.tag_configure('dim', foreground=DIM)
        self.text.tag_configure('link', underline=True)
        self.text.tag_raise('link')
        if not getattr(self, '_links_bound', False):
            self._links_bound = True
            self.text.tag_bind('link', '<Enter>', lambda e: self._hover_link(e), add='+')
            self.text.tag_bind('link', '<Leave>', lambda e: self._card_off(), add='+')
            self.text.tag_bind('link', '<Button-1>', lambda e: self._hover_link(e, pin=True), add='+')
            self.text.tag_bind('link', '<Motion>', lambda e: self._hover_link(e), add='+')

    # ------------------------------------------------------------ showing
    def show(self, view, fresh=False):
        self.view = view
        if view.get('Cut') and view['Text']:                 # W-07: a tab or a setting redraws the screen; the scene has played
            self.after_cut = view['Cut']
            self.root.after(50, lambda n=view['Cut']: self.play_cut(n))
        for key in ('<Right>', '<Left>', '<Tab>'):           # W-18: these turn the tabs only while there are tabs
            self.root.unbind(key)
        self._card_off(force=True)
        self._opt_labels()
        self.title.configure(text='THE MARIGOLD COMPACT   %s' % view['Title'])
        for w in self.ribbon.winfo_children():
            w.destroy()
        if self.prefs['Pictures'] and self.state is not None and self.state.get('Pc', {}).get('Name'):
            try:
                img = look.form_image(form.captain(self.state['Pc']), 64)
                lb = tk.Label(self.ribbon, image=img, bg=BG, bd=0)
                lb.image = img
                self._ribbon_face = lb
                lb.pack(side='left', padx=(0, 8))
            except Exception:
                pass
        for name, value in view['Ribbon']:
            mk = icons.mark(icons.STATUS_FOR.get(name, ''), 2) if self.prefs.get('Pictures', True) else None
            if mk is not None:                                           # SF-17: a mark before each word of the status line
                tk.Label(self.ribbon, image=mk, bg=BG, bd=0).pack(side='left', padx=(6, 0))
            shown, tip = value, ''
            if name == 'Paper due' and self.state and self.state.get('Ship') and self.state['Ship'].get('Balance', 0) > 0 and value != 'paid':
                sh = self.state['Ship']
                shown = '%s due %s' % (core.mk(sh['Payment']), value.replace('day ', 'Day '))
                tip = 'Paid every 28 days on the %s Trust note' % core.mk(sh['Balance'])
            l_name = tk.Label(self.ribbon, text=name.upper(), bg=BG, fg=DIM, font=('Consolas', 9))
            l_name.pack(side='left', padx=(3 if mk else 6, 2))
            l_val = tk.Label(self.ribbon, text=shown, bg=BG, fg=self._status_colour(name, value), font=('Consolas', 11, 'bold'))
            l_val.pack(side='left', padx=(0, 10))
            if tip:
                for lw in (l_name, l_val):
                    lw.bind('<Enter>', lambda e, t=tip: self._tip(t), add='+')
                    lw.bind('<Leave>', lambda e: self._tip(''), add='+')
        t = self.text
        t.configure(state='normal')
        if fresh:
            t.delete('1.0', 'end')
        elif not view['Text']:
            pass                                              # GEM-503: nothing new was said, so the story stays as it is
        elif t.index('end-1c') != '1.0':
            n = int(t.index('end-1c').split('.')[0])          # GEM-504: a long voyage's text is kept to its last 400 lines
            if n > 600:
                t.delete('1.0', '%d.0' % (n - 400))
            t.insert('end', '\n' + '-' * 60 + '\n\n', 'dim')
        small = view.get('Mode') == 'fight' and (self.root.winfo_height() or 900) < 900      # GEM-503: the whole last round on one screen
        if small != getattr(self, '_small', False):
            self._small = small
            n = self.prefs['Size'] - (2 if small else 0)
            t.configure(font=('Consolas', max(9, n)))
            t.tag_configure('head', font=('Consolas', max(9, n), 'bold'))
        mark = t.index('end-1c')
        for line in view['Text']:
            at = t.index('end-1c')
            who = self._face_of_line(line) if self.prefs.get('Pictures', True) else None
            board = None if who else self._board_row(line)
            if board:                                                    # SF-11: the captains' board as short rows,
                who, line = board                                        # each with its captain's face
                who = who if self.prefs.get('Pictures', True) else None
            if who:                                                      # SF-7: faces beside the captains and the crew
                self._text_icons = getattr(self, '_text_icons', [])
                im = look.form_image(who, 20 if board else 32)
                t.image_create('end', image=im, padx=0 if board else 3)
                self._text_icons = (self._text_icons + [im])[-200:]
                at = t.index('end-1c')
            good = self._good_of_line(line) if self.prefs.get('Pictures', True) else None
            if good:                                                     # SF-5: the exchange shows each good's icon
                self._text_icons = getattr(self, '_text_icons', [])
                im = scenes.cargo_icon(good, 2)
                t.image_create('end', image=im, padx=4)
                self._text_icons = (self._text_icons + [im])[-200:]
                at = t.index('end-1c')
            if board and line.endswith((' cold', ' warm')):
                t.insert('end', line[:-4], 'board')
                t.insert('end', line[-4:] + '\n', ('board', line[-4:]))
            else:
                t.insert('end', line + '\n', 'board' if board else self._tag(line))
            if self.prefs.get('Links', True):
                for a, b, name in glossary.links(line):             # SF-5: names you can hover for their card
                    t.tag_add('link', '%s+%dc' % (at, a), '%s+%dc' % (at, b))
        t.configure(state='disabled')
        for w in self.replies.winfo_children():
            w.destroy()
        opts = view['Options']
        row0 = 0
        cats = self._opt_cats(opts)                                       # SF-48 (owner 18:00): category tabs, not a wall of buttons
        port_menu = (getattr(self, 'state', None) or {}).get('Screen') == 'port' and not (self.state or {}).get('Sub')
        short_fight = view.get('Mode') == 'fight' and len(opts) > 6 and (self.root.winfo_height() or 900) < 900
        if (len(opts) > 12 and len(cats) > 2) or (short_fight and len(cats) > 2) or (port_menu and len(opts) > 8 and len(cats) > 1):
            names = [c for c in cats if c != 'Back']
            tab = getattr(self, '_opt_tab', None)
            if tab not in names:
                tab = names[0]
            self._opt_tab = tab
            bar = tk.Frame(self.replies, bg=BG)
            bar.grid(row=0, column=0, columnspan=4, sticky='w', pady=(0, 4))
            for n in names:
                on = n == tab
                lab = tk.Label(bar, text=' %s (%d) ' % (n, len(cats[n])), font=('Consolas', 10, 'bold'), fg=GOLD if on else INK,
                               bg='#26335c' if on else PANEL, padx=10, pady=3, cursor='hand2', relief='flat',
                               highlightthickness=1, highlightbackground='#33416e')
                lab.pack(side='left', padx=(0, 4))
                lab.bind('<Button-1>', lambda e, n=n: self._pick_opt_tab(n))
            opts = cats[tab] + cats.get('Back', [])
            row0 = 1
            step = lambda d, names=names, tab=tab: self._pick_opt_tab(names[(names.index(tab) + d) % len(names)])
            self.root.bind('<Right>', lambda e: step(1))           # SF-49: the arrow keys turn the picker
            self.root.bind('<Left>', lambda e: step(-1))
            self.root.bind('<Tab>', lambda e: (step(1), 'break')[1])
        self._shown_opts, self._opt_boxes = opts, []
        short = (self.root.winfo_height() or 900) < 900                 # GEM-503: 1280x800 and a laptop: seven or more go in two columns
        cols = 1 if len(opts) <= (6 if short else 10) else (2 if len(opts) <= 16 else (3 if len(opts) <= 24 else 4))   # SF-47: eight goods
        for i, o in enumerate(opts):
            key = KEYS[i] if i < len(KEYS) else ' '
            box = tk.Frame(self.replies, bg='#33416e')                 # SF-40 (owner 15:49): every choice a boxed button, as in Ashfall
            self._opt_boxes.append(box)
            b = tk.Button(box, text='%s  %s' % (key.upper(), o['Text']), anchor='w', command=lambda c=o['Cmd']: self.do(c), bg='#18213d', fg=INK,
                          activebackground='#26335c', activeforeground=GOLD, relief='flat', bd=0, highlightthickness=0, font=self.font if cols < 3 else (self.font[0], max(8, self.font[1] - 2)), padx=12, pady=2 if (self.root.winfo_height() or 900) < 800 else 4 if cols < 3 else 1, takefocus=0, wraplength=max(260, (self.root.winfo_width() or 1280) // cols - 54),
                          justify='left', cursor='hand2')
            b.pack(fill='both', expand=True, padx=1, pady=1)
            b.bind('<Enter>', lambda e, b=b: b.configure(bg='#212c50'), add='+')
            b.bind('<Leave>', lambda e, b=b: b.configure(bg='#18213d'), add='+')
            good = next((p for p in o['Cmd'].split(':')[1:] if p in scenes.CARGO), None) if self.prefs.get('Pictures', True) else None
            if good:
                b.configure(image=scenes.cargo_icon(good, 2), compound='left')
            b.bind('<Enter>', lambda e, w=o['Text'], b=b, c=o['Cmd']: self._hover_reply(b, w, c), add='+')
            b.bind('<Leave>', lambda e: self._card_off(), add='+')
            box.grid(row=row0 + i // cols, column=i % cols, sticky='ew', padx=3, pady=2)
        for c in range(4):
            self.replies.grid_columnconfigure(c, weight=1 if c < cols else 0)
        self._light(0 if self.state is None or self.state.get('Screen') == 'create' else None)      # 0.15.8 (Oracle 19:53): Enter takes the lit reply
        if view.get('Map') and not self._tight() and view.get('Mode') not in ('fight', 'boarding'):      # GEM-503: no star chart in a fight
            top = self.prefs.get('ChartTop', True)                         # owner 15:20: the chart across the top, the text framed below
            if not self.map.winfo_ismapped() or getattr(self, '_map_top', None) != top:
                self.map.pack_forget()
                if top:
                    self.map.configure(height=max(140, min(220, (self.root.winfo_height() or 900) // 5)))
                    self.map.pack(side='top', fill='x', pady=(0, 6), before=self._sb)
                else:
                    self.map.configure(width=500)
                    self.map.pack(side='right', fill='y', padx=(8, 0), before=self.text)
                self._map_top = top
            self.draw_map()
        else:
            self.map.pack_forget()
        if view.get('Input'):
            self.entry_row.pack(side='bottom', fill='x', after=self.replies, pady=(0, 6))
            self.entry.delete(0, 'end')
        else:
            self.entry_row.pack_forget()
            self.root.focus_set()
        self._encounter(view)
        self._pictures(view)
        self._sound(view)
        self._fit(view)
        self.root.update_idletasks()
        if view['Text']:
            t.yview(mark)
            self.read_aloud(view)

    STORY_LEAST = 150                    # px of story a screen always keeps (GEM-503)

    def _fit(self, view):
        """GEM-503: the story pane keeps at least a few lines. In a short window the pictures give way first: the chart strip,
        then the port's picture, then the frame round the person speaking. Each comes back on a screen with room for it."""
        r = self.root
        if self.state is None:
            return
        try:
            for w, off in ((self.map, None), (self.banner, None), (self.whobox, 'who_on')):
                r.update_idletasks()
                top = getattr(self, '_map_top', True)
                h = self.text.winfo_height()
                if h >= self.STORY_LEAST or h <= 1:
                    return
                if w is self.map and not top:
                    continue                                  # the chart is down the side: it takes no height
                if w.winfo_ismapped():
                    w.pack_forget()
                    if off:
                        setattr(self, off, False)
            r.update_idletasks()
        except tk.TclError:
            pass

    TONE = {'good': GREEN, 'warn': GOLD, 'bad': RED, 'plain': DIM}

    def _encounter(self, view):
        """Owner 17:52 (SSI Gold Box look; Gandor GB8): the person you are dealing with, framed above your replies: their
        portrait in a double gold frame, their name, what they are to you, and how they feel about you."""
        cv = self.whobox
        who = None
        if self.prefs.get('Pictures', True) and self.state is not None and not self._tight() and view.get('Mode') in ('scene', 'port', 'arrive', 'shark'):
            try:
                who = people.who(self.state, view.get('Text', []))
            except Exception:
                who = None
        if not who:
            if self.who_on:
                cv.pack_forget()
                self.who_on = False
            return
        if not self.who_on:
            cv.pack(side='bottom', fill='x', padx=10, pady=(2, 4), after=self.replies)
            self.who_on = True
        cv.delete('all')
        cv.update_idletasks()
        W = max(400, int(cv.winfo_width() or 1200))
        cv.create_rectangle(2, 2, W - 3, 73, outline=GOLD, width=2)
        cv.create_rectangle(6, 6, W - 7, 69, outline='#6b5420', width=1)
        try:
            img = look.form_image(form.stranger(who['Name']), 64)
            self._who_img = img
            cv.create_rectangle(9, 4, 77, 72, fill='#05070f', outline=GOLD, width=2)
            cv.create_image(43, 38, image=img)
        except Exception:
            pass
        cv.create_text(92, 20, anchor='w', text=who['Name'].upper(), fill=GOLD, font=('Consolas', 13, 'bold'))
        if who.get('Role'):
            cv.create_text(92, 41, anchor='w', text=who['Role'][0].upper() + who['Role'][1:], fill=INK, font=('Segoe UI', 10))
        if who.get('Mood'):
            cv.create_text(92, 59, anchor='w', text=who['Mood'][0].upper() + who['Mood'][1:], fill=self.TONE.get(who.get('Tone'), DIM), font=('Segoe UI', 10, 'italic'))
        cv.create_text(W - 16, 20, anchor='e', text='SPEAKING WITH', fill=DIM, font=('Consolas', 9, 'bold'))

    _CREW = re.compile(r'^\s{2,}([A-Z][a-z]+(?: [A-Z][a-z]+)+)\s{2,}(Engineer|Steward|Pilot|Gunner|Medic|Marine)\b')

    def _face_of_line(self, line):
        m = self._CREW.match(line)          # (the captains' board has its own small faces: _board_face, SF-11)
        return form.stranger(m.group(1)) if m else None

    _BOARD = re.compile(r'^  ([ \d]\d)\. (Captain )?(\S.*?)\s{2,}(\S.*?)\s{2,}(\S+)\s+([\d,]+ mk)((?:  (?:cold|warm) to you)?)$')

    def _board_row(self, line):
        """SF-11 (backlog #13): a row of the captains' board is five columns, 66 characters - wider than the story pane,
        so every row wrapped. In the window it reads as one short line, '9. Niall Kasimir, Clean Slate (merc)  27,335 mk',
        with the captain's face (yours on your row). The game's own text, read aloud, is unchanged."""
        m = self._BOARD.match(line)
        if not m:
            return None
        n, title, cap, ship, style, worth, mood = m.groups()
        pc = (self.state or {}).get('Pc') or {}
        face = form.captain(pc) if style == 'you' else form.stranger(cap)
        mood = mood.replace(' to you', '')                     # 'cold' or 'warm': to you, as the board's own text says
        return face, '%s. %s%s, %s (%s)  %s%s' % (n.strip(), title or '', cap, ship, style, worth, mood)

    _GOODS = {}

    def _good_of_line(self, line):
        if not self._GOODS:
            t = core.by_file('trade.json')
            for g in t.get('Bulk', []) + t.get('Specialty', []):
                self._GOODS[g['Name']] = g['Id']
        head = line.split(':', 1)[0].strip() if ':' in line else ''
        return self._GOODS.get(head) if head and not line.startswith(' ') else None

    # ------------------------------------------------------------ hover cards (Doc SF-5)
    def _hover_link(self, e, pin=False):
        t = self.text
        idx = t.index('@%d,%d' % (e.x, e.y))
        rng = t.tag_prevrange('link', idx + '+1c')
        if not rng:
            return
        name = t.get(*rng)
        if getattr(self, '_card_name', None) == name and not pin:
            return
        self._card_soon(name, e.x_root + 14, e.y_root + 18, pin)

    def _hover_reply(self, button, text, cmd=''):
        if rulecards.describe(cmd) and self.prefs.get('Links', True):     # GB4: the rule on the button, first
            return self._card_soon('rule:' + cmd, button.winfo_rootx() + 40, button.winfo_rooty() - 10, False, above=True)
        found = glossary.links(text)
        if found and self.prefs.get('Links', True):
            self._card_soon(found[0][2], button.winfo_rootx() + 40, button.winfo_rooty() - 10, False, above=True)

    def _card_soon(self, name, x, y, pin=False, above=False):
        self._card_off(force=pin)
        self._card_name = name
        if pin:
            return self._card(name, x, y, True, above)
        self._card_job = self.root.after(300, lambda: self._card(name, x, y, False, above))

    def _card_off(self, force=False):
        job = getattr(self, '_card_job', None)
        if job:
            try:
                self.root.after_cancel(job)
            except Exception:
                pass
            self._card_job = None
        w = getattr(self, '_card_win', None)
        if w is not None and (force or not getattr(self, '_card_pinned', False)):
            try:
                w.destroy()
            except Exception:
                pass
            self._card_win = None
            self._card_name = None

    def _card(self, name, x, y, pin, above=False):
        got = rulecards.describe(name[5:]) if str(name).startswith('rule:') else glossary.describe(name)
        if not got:
            return
        kind, title, lines = got
        self._card_off(force=True)
        w = tk.Toplevel(self.root)
        w.overrideredirect(True)
        w.configure(bg=GOLD if pin else CYAN)
        box = tk.Frame(w, bg=PANEL, padx=10, pady=8)
        box.pack(padx=1, pady=1)
        tk.Label(box, text=kind.upper(), bg=PANEL, fg=DIM, font=('Consolas', 8)).pack(anchor='w')
        tk.Label(box, text=title, bg=PANEL, fg=GOLD, font=('Consolas', 12, 'bold')).pack(anchor='w')
        for l in lines:
            if l:
                tk.Label(box, text=l, bg=PANEL, fg=INK, font=('Consolas', 10), wraplength=360, justify='left').pack(anchor='w')
        if pin:
            tk.Label(box, text='(click to close)', bg=PANEL, fg=DIM, font=('Consolas', 8)).pack(anchor='e')
            for wd in (w, box):
                wd.bind('<Button-1>', lambda e: self._card_off(force=True))
        w.update_idletasks()
        if above:
            y -= w.winfo_reqheight()
        x = min(x, self.root.winfo_screenwidth() - w.winfo_reqwidth() - 8)
        w.geometry('+%d+%d' % (max(0, x), max(0, y)))
        self._card_win, self._card_pinned, self._card_name = w, pin, name

    # ------------------------------------------------------------ pictures and sound (Doc SF-4)
    def _tick(self):
        """SF-53: the best price you have seen for each good, and where, scrolling in the title row."""
        try:
            from . import ledger
            items = ledger.ticker(self.state) if self.state and self.state.get('Ship') else []
            text = ('   *   '.join(items) + '   *   ') if items else ''      # NetRunner: the items say what they are (news.ticker_items)
            if text != self._tick_text:
                self._tick_text, self._tick_i = text, 0
            if text and self.prefs.get('Ticker', True):
                w = max(40, (self.ticker.winfo_width() or 800) // 8)
                loop = text * (1 + w // max(1, len(text)) + 1)
                self.ticker.configure(text=loop[self._tick_i:self._tick_i + w])
                self._tick_i = (self._tick_i + 1) % len(text)
            else:
                self.ticker.configure(text='')
        except Exception:
            pass
        self.root.after(180, self._tick)

    def _tight(self):
        """SF-50 (NetRunner's AAA pass, 1280x800): on a port sub-screen in a short window, the picture, the chart strip and
        the face give way, so the story pane keeps its lines (the hiring hall and the yard showed only buttons)."""
        try:
            h = self.root.winfo_height() or 900
        except Exception:
            h = 900
        return bool(self.state and self.state.get('Sub')) and h < 900

    def _pictures(self, view):
        mode = view.get('Mode', 'title')
        if self.state is not None and self.state.get('Screen') == 'create':      # the road is shown on every creation screen, pictures or not
            if not self.road.winfo_ismapped():
                self.road.pack(side='top', fill='x', padx=10, pady=(6, 0), before=self.mid)
            self._draw_road()
        else:
            self.road.pack_forget()
        pics = self.prefs['Pictures']
        if pics and mode == 'fight' and self.state is not None and self.state.get('Fight'):
            side = (self.root.winfo_height() or 900) < 900            # GEM-503: beside the story, so the last round's hits can be read
            if not self.battle.winfo_ismapped() or getattr(self, '_battle_side', None) != side:
                self.battle.pack_forget()
                if side:
                    self.battle.configure(width=max(440, int((self.root.winfo_width() or 1280) * 0.45)), height=230)
                    self.battle.pack(side='right', fill='y', padx=(8, 0), before=self.text)
                else:
                    self.battle.configure(height=230)
                    self.battle.pack(side='top', fill='x', pady=(0, 6), before=self._sb)
                self._battle_side = side
                self.root.update_idletasks()
            self._last_lines = view['Text']
            self._redraw_fight(animate=True)
        else:
            self.battle.pack_forget()
        if pics and self.state is None:                              # SF-7: the title, animated
            if not self.banner.winfo_ismapped():
                self.banner.pack(side='top', fill='x', padx=10, pady=(6, 0), before=self.mid)
            self.banner.update_idletasks()
            scenes.title(self.banner, self.root, self, max(600, self.banner.winfo_width()), int(self.banner['height']))
            return
        self._title_gen = getattr(self, '_title_gen', 0) + 1           # (stops the title's animation)
        want = pics and self.state is not None and not self._tight() and (mode in ('port', 'arrive') or (mode == 'create' and self.state['Pc'].get('Name')))      # Dexter: the sheet as you choose starts at your name
        if want:
            if not self.banner.winfo_ismapped():
                self.banner.pack(side='top', fill='x', padx=10, pady=(6, 0), before=self.mid)
            self._redraw_banner(jump=(mode == 'arrive' and self.screen != 'arrive'), force=True)
        else:
            self.banner.pack_forget()
        rolls = look.faces(view['Text'], (self.state or {}).get('Pc', {}).get('Name', '')) if pics else []
        if rolls:
            if not self.tray_on:
                self.tray.pack(side='bottom', fill='x', padx=10, after=self.replies)
                self.tray_on = True
            self.tray.update_idletasks()
            self.tray.configure(width=max(300, self.root.winfo_width() - 20))
            look.tray(self.tray, self.root, rolls, form.captain(self.state['Pc']) if self.state else {}, self.rolls)
        elif not pics or mode != 'fight':
            if self.tray_on:
                self.tray.pack_forget()
                self.tray_on = False
            if mode != 'fight':
                self.rolls = []

    def _redraw_banner(self, jump=False, force=False):
        cv = self.banner
        if self.state is None or not (cv.winfo_ismapped() or jump or force):
            return
        if force:
            cv.update_idletasks()               # just packed again (after a fight): know its width before drawing
        self._jump = getattr(self, '_jump', 0) + 1          # a jump still running stops here
        if getattr(self, '_static', None):                  # SF-58: the picture's lights stop with the picture
            self._static.stop()
            self._static = None
        cv.delete('all')
        for w in getattr(self, '_banner_widgets', []):
            w.destroy()
        self._banner_widgets = []
        W, H = max(600, cv.winfo_width()), int(cv['height'])
        if self.state['Screen'] == 'create':
            return self._look_maker(cv, W, H)
        try:
            here = sector.here(self.state)
        except Exception:
            return
        zoom = 4
        if self.state['Screen'] == 'arrive':                         # SF-9: the Long, before the port (Ashfall's camp)
            return self._long_room(cv, W, H, here, jump)
        pw = max(60, (W - 360) // zoom)
        # SF-58 (owner 12-07 15:57, Dexter): a static picture for this KIND of port, with the lights and movers on top.
        # A kind with no picture yet keeps the letter-grid picture.
        png = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'data', 'art', 'port_%s.png' % here.get('Pattern'))
        done = False
        if self.prefs.get('StaticArt', True) and os.path.exists(png) and os.path.exists(png[:-4] + '.overlay.json'):
            try:
                from . import static_overlay
                self._static = static_overlay.StaticScene(cv, png, png[:-4] + '.overlay.json', 2, 2, view_w=pw * zoom, rain=False)
                cv.create_rectangle(pw * zoom + 2, 0, W + 4, H + 4, fill=cv.cget('bg'), outline='')        # the picture is wider than its window
                x0, py, x1, _ = self._static.pad()
                ship = self.state['Ship']
                sim = look.ship_image(ship.get('Hull', 'tern') if isinstance(ship.get('Hull'), str) else 'tern', '#8aa4c0', zoom=3)
                cv.create_image((x0 + x1) // 2, py, anchor='s', image=sim)                                 # her ship, standing on the pad
                cv._port_ship = sim
                self._static.start()
                done = True
            except Exception:
                self._static = None
        if not done:
            img = scenes.port_image(here['Name'], here.get('Pattern'), here.get('Faction', '-'), pw, (H - 4) // zoom, zoom)
            cv.create_image(2, 2, anchor='nw', image=img)
            cv._port_img = img
        cv.create_text(12, 12, anchor='nw', text=here['Name'].upper(), fill='#f2c14e', font=('Consolas', 13, 'bold'))
        cv.create_text(12, 32, anchor='nw', text='%s port' % (here.get('Pattern') or 'no').title(), fill='#d7deee', font=('Consolas', 9))
        scenes.hold(cv, pw * zoom + 16, 8, self.state['Ship'], self._hold_hover, self.state.get('Paid'), self.state)
        if jump:
            scenes.jump(cv, self.root, self, pw * zoom, H)

    def _long_room(self, cv, W, H, here, jump):
        """Seven days in the Long: the galley at night, the captain and the crew round the table, the stars stretched past the
        porthole; where she is bound and what the plot did. Then the port, once she is down."""
        ship, pc = self.state['Ship'], self.state['Pc']
        faces = [look.form_image(form.captain(pc), 64)] + [look.form_image(form.stranger(m['Name']), 64) for m in ship.get('Crew', [])]
        zoom = 4
        pw = max(60, (W - 360) // zoom)
        cv._long_faces = faces
        # Dexter 12-07 (owner 15:57, static pictures): the ship in the Long, her galley in the middle, the crew on its Seats.
        png = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'data', 'art', 'ship_long.png')
        done = False
        if self.prefs.get('StaticArt', True) and os.path.exists(png) and os.path.exists(png[:-4] + '.overlay.json'):
            try:
                from . import static_overlay
                self._static = static_overlay.StaticScene(cv, png, png[:-4] + '.overlay.json', 2, 2, view_w=pw * zoom, rain=False)
                cv.create_rectangle(pw * zoom + 2, 0, W + 4, H + 4, fill=cv.cget('bg'), outline='')        # the picture is wider than its window
                for f, (sx, sy) in zip(faces, self._static.seats()):
                    if 34 <= sx <= pw * zoom - 30:                                                         # a seat off the window's edge stays empty
                        cv.create_image(sx, sy, anchor='s', image=f)
                self._static.start()
                done = True
            except Exception:
                self._static = None
        if not done:
            scenes.galley(cv, 2, 2, ship['Name'], pw, (H - 4) // zoom, zoom, faces)
        cv.create_text(12, 10, anchor='nw', text='IN THE LONG  -  bound for %s' % here['Name'], fill='#f2c14e', font=('Consolas', 12, 'bold'))
        cv.create_text(12, 30, anchor='nw', text='seven days, %d aboard' % (1 + len(ship.get('Crew', []))), fill='#d7deee', font=('Consolas', 9))
        scenes.hold(cv, pw * zoom + 16, 8, ship, self._hold_hover, self.state.get('Paid'), self.state)
        if jump:
            scenes.jump(cv, self.root, self, pw * zoom, H)

    def _hold_hover(self, name, e):
        if name is None:
            return self._card_off()
        self._card_soon(name, e.x_root + 12, e.y_root + 12)

    def _look_maker(self, cv, W, H):
        """The captain's look, at creation (SF-5; owner 23:22 for Ashfall: 'customize their form, which is dictated by role
        and origin'): your career dresses you, the rest is yours. Click a part to move it on."""
        pc = self.state['Pc']
        f = form.captain(pc)
        img = look.form_image(f, 128)
        cv.create_image(16, H // 2, anchor='w', image=img)
        cv._face = img
        cv.create_text(160, 10, anchor='nw', text='YOUR LOOK  (your career picks the kit; the rest is yours)', fill='#f2c14e', font=('Consolas', 10, 'bold'))
        keys = [k for k, _ in form.parts('pure', f.get('Role', 'speaker'))] + ['Dice', 'Crit']
        names = dict(form.WORDS, Dice='Dice', Crit='Natural 20')
        for i, k in enumerate(keys):
            b = tk.Button(cv, text='%s: %s' % (names.get(k, k), f.get(k, '-')), command=lambda k=k: self._tweak_look(k), bg=PANEL, fg=INK,
                          activebackground='#1d2747', activeforeground=GOLD, relief='flat', bd=0, font=('Consolas', 9), padx=6, takefocus=0, anchor='w')
            cv.create_window(160 + (i % 3) * 210, 34 + (i // 3) * 26, anchor='nw', window=b, width=200)
            self._banner_widgets.append(b)
        sx = 160 + 3 * 210 + 16                                  # the sheet as you choose, to the right of the look (Dexter 12-07)
        if W - sx > 220:
            cv.create_line(sx - 10, 8, sx - 10, H - 8, fill='#26304f')
            yy = 10
            for text, col in self.sheet_lines():
                t = cv.create_text(sx, yy, anchor='nw', text=text, fill=col, font=('Consolas', 9, 'bold' if col == GOLD else 'normal'), width=W - sx - 12)
                yy = cv.bbox(t)[3] + 3
        b = tk.Button(cv, text='Random look', command=lambda: self._tweak_look(None), bg=PANEL, fg=GOLD, relief='flat', bd=0, font=('Consolas', 9), takefocus=0)
        cv.create_window(160, 34 + ((len(keys) + 2) // 3) * 26, anchor='nw', window=b)
        self._banner_widgets.append(b)

    ROAD = (('welcome', 'Welcome'), ('dice', 'The dice'), ('name', 'Name'), ('abilities', 'Abilities'), ('home', 'Home'), ('career', 'Career'),
            ('terms', 'Terms'), ('payoff', 'Paying off'), ('ship', 'Ship'), ('tail', 'The Tail'))

    def road_steps(self):
        """[(label, 'done' | 'now' | 'to come')] for the creation road. The terms (skill, event, after) are one stop."""
        step = (self.state.get('Create') or {}).get('Step', '')
        step = 'terms' if step in ('skill', 'event', 'after') else step
        keys = [k for k, _ in self.ROAD]
        at = keys.index(step) if step in keys else -1
        out = []
        for i, (k, label) in enumerate(self.ROAD):
            if k == 'terms' and self.state['Pc'].get('Terms'):
                label = '%s (%d)' % (label, len(self.state['Pc']['Terms']))
            out.append((label, 'done' if i < at else ('now' if i == at else 'to come')))
        return out

    def _draw_road(self):
        cv = self.road
        if self.state is None or self.state.get('Screen') != 'create':
            return
        cv.delete('all')
        steps = self.road_steps()
        W = max(600, cv.winfo_width())
        gap = (W - 40) / float(len(steps))
        end = None                                              # where the last label stopped: the joining line starts after it
        for i, (label, how) in enumerate(steps):
            x = 20 + i * gap
            col = GOLD if how == 'now' else ('#6fd39a' if how == 'done' else '#5a6480')
            if end is not None and x - 8 > end + 6:
                cv.create_line(end + 6, 15, x - 8, 15, fill='#6fd39a' if how != 'to come' else '#2a3350', width=2)
            if how == 'done':                                   # a tick
                cv.create_line(x - 2, 15, x + 2, 19, x + 8, 10, fill=col, width=2)
            else:
                cv.create_oval(x - 2, 10, x + 8, 20, outline=col, width=2, fill=col if how == 'now' else '')
            t = cv.create_text(x + 14, 15, anchor='w', text=label, fill=col, font=('Consolas', 9, 'bold' if how == 'now' else 'normal'))
            end = cv.bbox(t)[2]

    def sheet_lines(self):
        """The sheet as you choose (creation): only what is already chosen, then what of the look is still as it came."""
        pc = self.state['Pc']
        out = [(pc.get('Name', ''), GOLD)]
        if pc.get('Abilities'):
            best = sorted(pc['Abilities'].items(), key=lambda kv: -kv[1])[:2]
            out.append(('Best: ' + ', '.join('%s %d' % kv for kv in best), INK))
        if pc.get('Home'):
            out.append(('Home: %s' % pc['Home'], INK))
        if pc.get('Career'):
            out.append(('Career: %s, %d term%s, age %s' % (pc['Career'], len(pc.get('Terms') or []), '' if len(pc.get('Terms') or []) == 1 else 's', pc.get('Age', '-')), INK))
        sk = sorted((pc.get('Skills') or {}).items(), key=lambda kv: (-kv[1], kv[0]))[:5]
        if sk:
            out.append(('Skills: ' + ', '.join('%s %d' % kv for kv in sk), INK))
        f = form.captain(pc)
        names = dict(form.WORDS, Dice='Dice', Crit='Natural 20')
        keys = [k for k, _ in form.parts('pure', f.get('Role', 'speaker'))] + ['Dice', 'Crit']
        still = [names.get(k, k) for k in keys if k not in getattr(self, '_look_touched', set())]
        if still:
            out.append(('Still as it came: ' + ', '.join(still), '#8a94b0'))
        return out

    def _tweak_look(self, key):
        pc = self.state['Pc']
        f = dict(form.captain(pc))
        self._look_touched = getattr(self, '_look_touched', set()) | ({key} if key else set(k for k, _ in form.parts('pure', f.get('Role', 'speaker'))))
        if key is None:
            import random as _r
            f = form.randomise(f, _r.randrange(1 << 30))
        else:
            opts = list(form.DICE) if key == 'Dice' else (list(form.CRITS) if key == 'Crit' else dict(form.parts('pure', f.get('Role', 'speaker')))[key])
            f[key] = opts[(opts.index(f[key]) + 1) % len(opts)] if f.get(key) in opts else opts[0]
        pc['Form'] = f
        self._opt_labels()
        try:
            img = look.form_image(f, 64)
            self._ribbon_face.configure(image=img)
            self._ribbon_face.image = img
        except Exception:
            pass
        self._redraw_banner()

    # ------------------------------------------------------------ the sheet (SF-5): you, your ship, your crew
    def crew_window(self):
        """SF-46 (owner 17:44-17:45): a card for every berth. A filled berth shows the hand's sheet - face, role, skill and level
        (hover a word for its card), pay - with Pay off and Swap; an empty berth says Available and lists who is looking
        for a berth here, with Hire. Hiring and paying off happen at a port; elsewhere the cards are to read."""
        if self.state is None or self.state['Screen'] == 'create' or not self.state.get('Ship'):
            return self._note('The crew opens once you have a ship.')
        st, ship = self.state, self.state['Ship']
        old = getattr(self, '_crew_win', None)
        if old is not None and old.winfo_exists():
            old.destroy()
        w = tk.Toplevel(self.root)
        self._crew_win = w
        w.title('The Marigold Compact - the crew of the %s' % ship['Name'])
        w.configure(bg=GOLD)
        w.transient(self.root)
        w.geometry('1080x%d' % max(560, min(860, w.winfo_screenheight() - 120)))
        w.bind('<Escape>', lambda e: w.destroy())
        box = tk.Frame(w, bg='#070b16', padx=14, pady=10)
        box.pack(padx=2, pady=2, fill='both', expand=True)
        here = game.sector.here(st)
        at_port = st['Screen'] == 'port' and bool(here.get('Pattern'))
        rec = game.shipmod.recruits(st, here) if at_port else []
        tk.Label(box, text='THE CREW OF THE %s: %d berths (one cabin is yours)' % (ship['Name'].upper(), ship['Cabins'] - 1), bg='#070b16', fg=GOLD,
                 font=('Consolas', 12, 'bold')).pack(anchor='w')
        tk.Label(box, text=('At %s: hire, swap or pay off below.' % here['Name']) if at_port else 'Hiring and paying off happen at a port.',
                 bg='#070b16', fg=DIM, font=('Consolas', 9)).pack(anchor='w', pady=(0, 6))
        tk.Button(box, text='Close', command=w.destroy, bg='#18213d', fg=INK, relief='flat', padx=12).pack(side='bottom', anchor='e', pady=(8, 0))
        hold = tk.Frame(box, bg='#070b16')                       # GEM-503: a big crew scrolls; Close is always in reach
        hold.pack(fill='both', expand=True)
        cv = tk.Canvas(hold, bg='#070b16', highlightthickness=0)
        bar = tk.Scrollbar(hold, command=cv.yview)
        bar.pack(side='right', fill='y')
        cv.pack(side='left', fill='both', expand=True)
        cv.configure(yscrollcommand=bar.set)
        grid = tk.Frame(cv, bg='#070b16')
        inside = cv.create_window((0, 0), window=grid, anchor='nw')
        cv.bind('<Configure>', lambda e: cv.itemconfigure(inside, width=max(400, cv.winfo_width())))
        grid.bind('<Configure>', lambda e: cv.configure(scrollregion=(0, 0, grid.winfo_reqwidth(), grid.winfo_reqheight())))
        w.bind('<MouseWheel>', lambda e: cv.yview_scroll(-1 if e.delta > 0 else 1, 'units'))
        w.bind('<Button-4>', lambda e: cv.yview_scroll(-1, 'units'))
        w.bind('<Button-5>', lambda e: cv.yview_scroll(1, 'units'))
        w._imgs = []
        berths, booked = max(0, ship['Cabins'] - 1), game.cabins_booked(st) if at_port else 0

        def act(cmd):
            if st['Screen'] != 'port':
                return
            if st.get('Sub') != 'crew':
                self.do('sub:crew' if not st.get('Sub') else 'sub:')
                if st.get('Sub') != 'crew':
                    self.do('sub:crew')
            self.do(cmd)
            self.root.after(50, self.crew_window)

        def skill_label(parent, text, bg):
            lab = tk.Label(parent, text=text, bg=bg, fg=CYAN, font=('Consolas', 10, 'underline'), cursor='hand2')
            word = text.split(' ')[0]
            lab.bind('<Enter>', lambda e, n=word, l=lab: self._card_soon(n, l.winfo_rootx() + 20, l.winfo_rooty() + 20) if glossary.describe(n) else None)
            lab.bind('<Leave>', lambda e: self._card_off())
            return lab

        def card(i, c):
            f = tk.Frame(grid, bg=PANEL, highlightthickness=1, highlightbackground='#33416e', padx=8, pady=6)
            f.grid_columnconfigure(1, weight=1)
            f.grid(row=i // 2, column=i % 2, sticky='nsew', padx=4, pady=4)
            if c:
                img = look.form_image(form.stranger(c['Name']), 64) if self.prefs.get('Pictures', True) else None
                if img is not None:
                    w._imgs.append(img)
                    tk.Label(f, image=img, bg=PANEL).grid(row=0, column=0, rowspan=4, padx=(0, 8))
                tk.Label(f, text=c['Name'], bg=PANEL, fg=GOLD, font=('Consolas', 11, 'bold')).grid(row=0, column=1, sticky='w')
                rl = skill_label(f, c['Role'], PANEL)
                rl.grid(row=1, column=1, sticky='w')
                sl = skill_label(f, '%s %d' % (c['Skill'], c.get('Level', 1)), PANEL)
                sl.grid(row=2, column=1, sticky='w')
                tk.Label(f, text='%s a cycle' % core.mk(c.get('Pay', 0)), bg=PANEL, fg=INK, font=('Consolas', 9)).grid(row=3, column=1, sticky='w')
                btns = tk.Frame(f, bg=PANEL)
                btns.grid(row=4, column=0, columnspan=2, sticky='w', pady=(6, 0))
                if at_port:
                    tk.Button(btns, text='Pay off', command=lambda j=i: act('fire:%d' % j), bg='#18213d', fg=INK, relief='flat', padx=8).pack(side='left', padx=2)
                    for k, rr in enumerate(rec):
                        if rr['Role'] == c['Role']:
                            better = rr['Level'] - c.get('Level', 1)
                            tk.Button(f, text='Swap for %s, %s %d (%s, %s a cycle)' % (rr['Name'], rr['Skill'], rr['Level'],
                                      'better' if better > 0 else ('worse' if better < 0 else 'the same'), core.mk(rr['Pay'])),
                                      command=lambda k=k, j=i: act('swap:%d:%d' % (k, j)), bg='#18213d', fg=INK, relief='flat', padx=8,
                                      anchor='w').grid(row=5 + k, column=0, columnspan=2, sticky='ew', pady=1)
            else:
                tk.Label(f, text='AVAILABLE' if i < berths - booked else 'BOOKED FOR A PASSENGER', bg=PANEL, fg=GREEN, font=('Consolas', 11, 'bold')).grid(row=0, column=0, sticky='w')
                if not rec:
                    tk.Label(f, text='An empty berth. Hire at a port\'s hiring hall.' if not at_port else 'Nobody here is looking for a berth today.',
                             bg=PANEL, fg=DIM, font=('Consolas', 9)).grid(row=1, column=0, sticky='w')
                elif i > len(ship['Crew']):                       # GEM-503: who is looking for a berth is listed once
                    tk.Label(f, text='See who is looking for a berth on the first empty card.', bg=PANEL, fg=DIM, font=('Consolas', 9)).grid(row=1, column=0, sticky='w')
                for k, rr in enumerate(rec if i <= len(ship['Crew']) else []):
                    row = tk.Frame(f, bg=PANEL)
                    row.grid(row=1 + k, column=0, sticky='w', pady=1)
                    tk.Label(row, text='%-16s' % rr['Name'], bg=PANEL, fg=INK, font=('Consolas', 9)).pack(side='left')
                    skill_label(row, '%s %d' % (rr['Skill'], rr['Level']), PANEL).pack(side='left', padx=4)
                    tk.Label(row, text=' %s a cycle ' % core.mk(rr['Pay']), bg=PANEL, fg=DIM, font=('Consolas', 9)).pack(side='left')
                    tk.Button(row, text='Hire', command=lambda k=k: act('hire:%d' % k), state='normal' if i < berths - booked else 'disabled', bg='#18213d', fg=INK, relief='flat', padx=8).pack(side='left')
        for i in range(berths):
            card(i, ship['Crew'][i] if i < len(ship['Crew']) else None)
        for c in range(2):
            grid.grid_columnconfigure(c, weight=1, uniform='c')
        return w

    CAT_OF = {'buy': 'Buy', 'sell': 'Sell', 'haggle': 'Haggle', 'spec': 'Specialty', 'sbuy': 'Buy', 'ssell': 'Sell',   # SF-54 (owner 19:42): specialty lots beside the bulk goods
              'hire': 'Crew', 'fire': 'Crew', 'swap': 'Crew', 'go': 'Go Long', 'auto': 'Autopilot', 'job': 'Jobs', 'freight': 'Freight',
              'gbuy': 'Buy', 'gsell': 'Sell', 'tech': 'Research', 'logsee': 'Log'}

    # SF-49 (owner 18:08 "a category wheel or some kind of picker, then the options that apply in that area"): the port's
    # own menu by area, in this order
    PORT_ORDER = ('Trade', 'Work', 'Story & Quests', 'Ship & Crew', 'Travel', 'Leisure', 'Captain')
    PORT_CAT = {'sub:trade': 'Trade', 'sub:exchange': 'Trade', 'sub:ledger': 'Trade', 'skim': 'Ship & Crew',
                'sub:jobs': 'Work', 'sub:hall': 'Work', 'scene:shipper': 'Work', 'scene:post': 'Work', 'sub:freight': 'Work',
                'letter': 'Story & Quests', 'sub:log': 'Story & Quests', 'logsee': 'Story & Quests', 'auto:resume': 'Travel', 'auto:off': 'Travel',
                'sub:yard': 'Ship & Crew', 'sub:crew': 'Ship & Crew', 'sub:outfit': 'Ship & Crew', 'sub:tech': 'Ship & Crew',
                'sub:claim': 'Ship & Crew', 'sub:outpost': 'Ship & Crew', 'op': 'Ship & Crew',
                'sub:chart': 'Travel', 'go': 'Travel', 'auto': 'Travel',
                'sub:journal': 'Story & Quests',
                'sub:papers': 'Trade', 'refi': 'Ship & Crew', 'mine': 'Work', 'permit': 'Work', 'salvage': 'Work', 'wreck': 'Work',      # NetRunner: the papers (owner 18:03), the Trust's refinance (18:00 3)
                'sub:cards': 'Leisure', 'sub:news': 'Leisure', 'sub:dens': 'Leisure', 'sub:den': 'Leisure', 'den': 'Leisure',
                'sub:sheet': 'Captain', 'sub:train': 'Captain', 'wait': 'Captain'}

    FIGHT_CAT = {'set:aim': 'Guns', 'set:sand': 'Guns', 'set:power': 'Engineer', 'set:fix': 'Engineer', 'set:sensors': 'Sensors',
                 'set:tactics': 'Captain', 'set:seat': 'Captain'}

    def _port_cat(self, cmd):
        for key in (cmd, ':'.join(cmd.split(':')[:2]), cmd.split(':')[0]):
            if key in self.PORT_CAT:
                return self.PORT_CAT[key]
        return 'Story & Quests' if cmd.startswith(('scene:', 'pick')) else 'Captain'

    def _opt_cats(self, opts):
        """SF-48/49: the replies by kind, in a fixed order; Back always shown. The port's own menu goes by area."""
        st = getattr(self, 'state', None) or {}
        port_menu = st.get('Screen') == 'port' and not st.get('Sub')
        cats = {}
        if st.get('Screen') == 'fight':                              # GEM-503: in a short window the fight's 17 replies go on tabs
            if (self.root.winfo_height() or 900) >= 900:
                return {'The move': opts}
            for o in opts:
                cats.setdefault(self.FIGHT_CAT.get(':'.join(o['Cmd'].split(':')[:2]), 'The move'), []).append(o)
            return {k: cats[k] for k in ('The move', 'Guns', 'Engineer', 'Sensors', 'Captain') if k in cats}
        for o in opts:
            c = o['Cmd']
            if c == 'sub:' or o['Text'].startswith('Back'):
                k = 'Back'
            elif port_menu:
                k = self._port_cat(c)
            elif c.startswith('sub:qty:'):                           # SF-52: the how-many pickers sit in Buy / Sell
                k = self.CAT_OF.get(c.split(':')[2], 'More')
            elif c == 'sub:market':
                k = 'Market'
            else:
                k = self.CAT_OF.get(c.split(':')[0], 'More')
            cats.setdefault(k, []).append(o)
        if port_menu:
            cats = {k: cats[k] for k in self.PORT_ORDER + ('Back',) if k in cats}
        return cats

    def _pick_opt_tab(self, name):
        self._opt_tab = name
        if getattr(self, 'view', None):
            self.show(dict(self.view, Text=[]))

    def manifest(self):
        """SF-41 (owner 16:05 "maybe a ribbon for ship"): the hold in words, from anywhere."""
        if self.state is None or self.state['Screen'] == 'create' or not self.state.get('Ship'):
            return self._note('The manifest opens once you have a ship.')
        from . import trade
        w = self._one('manifest')
        w.title('The Marigold Compact - the manifest')
        w.configure(bg=GOLD)
        w.transient(self.root)
        w.geometry('860x560')
        w.bind('<Escape>', lambda e: w.destroy())
        box = tk.Frame(w, bg='#070b16', padx=16, pady=12)
        box.pack(padx=2, pady=2, fill='both', expand=True)
        t = tk.Text(box, bg='#070b16', fg=INK, font=self.font, wrap='word', bd=0, highlightthickness=0, padx=6)
        t.pack(fill='both', expand=True)
        t.tag_configure('head', foreground=GOLD, font=(self.font[0], self.font[1], 'bold'))
        t.tag_configure('dim', foreground=DIM)
        for line in trade.manifest(self.state):
            t.insert('end', line + '\n', 'head' if line.isupper() or line.endswith(':') and not line.startswith(' ') else ('dim' if line.startswith('      ') else ''))
        t.configure(state='disabled')

    def _style_name(self):
        from . import career
        st = getattr(self, 'state', None) or {}
        return career.STYLES.get(st.get('Difficulty') or 'thick', career.STYLES['thick'])[0]

    def cycle_style(self):
        """SF-45 (owner 17:02): change your mind about the difficulty at any time."""
        if not getattr(self, 'state', None):
            return
        order = ['story', 'thick', 'master']
        cur = self.state.get('Difficulty') or 'thick'
        self.state['Difficulty'] = order[(order.index(cur) + 1) % 3] if cur in order else 'thick'
        self._opt_labels()
        self._note('Play: %s.' % self._style_name())

    def life_window(self):
        """A life so far, drawn (Doc 17:59 for every game; NetRunner's life.py holds the lines; Dexter 12-07 the page): her
        face, who she is, and her days down a line, oldest at the top, today at the foot."""
        if self.state is None or self.state['Screen'] == 'create' or not self.state.get('Ship'):
            return self._note('A life so far opens once you have a ship.')
        from . import life
        st = self.state
        head, _ = life.page(st)
        rows = [(int(d), t) for d, t in life._list(st)]
        w = self._one('life_window')
        w.title('The Marigold Compact - a life so far')
        w.configure(bg=GOLD)
        w.transient(self.root)
        w.geometry('900x640')
        w.bind('<Escape>', lambda e: w.destroy())
        box = tk.Frame(w, bg='#070b16')
        box.pack(padx=2, pady=2, fill='both', expand=True)
        sb = tk.Scrollbar(box)
        sb.pack(side='right', fill='y')
        cv = tk.Canvas(box, bg='#070b16', highlightthickness=0, yscrollcommand=sb.set)
        cv.pack(fill='both', expand=True)
        sb.config(command=cv.yview)
        W = 860
        try:
            img = look.form_image(form.captain(st['Pc']), 128)
            cv.create_image(20, 16, anchor='nw', image=img)
            cv._face = img
            cv.create_rectangle(20, 16, 148, 144, outline=GOLD)
        except Exception:
            pass
        cv.create_text(168, 18, anchor='nw', text='A LIFE SO FAR', fill=GOLD, font=('Consolas', 15, 'bold'))
        y = 50
        for h in head:
            t = cv.create_text(168, y, anchor='nw', text=h, fill=INK, font=('Consolas', 10), width=W - 190)
            y = cv.bbox(t)[3] + 4
        y = max(y, 150) + 18
        lx, top = 96, y                                          # the line of her days
        for i, (d, text) in enumerate(rows):
            cv.create_text(lx - 14, y, anchor='ne', text='Day %d' % d, fill='#8a94b0', font=('Consolas', 9))
            t = cv.create_text(lx + 16, y - 2, anchor='nw', text=text, fill=INK, font=('Consolas', 10), width=W - lx - 40)
            cv.create_oval(lx - 4, y + 2, lx + 4, y + 10, fill='#6fd39a', outline='')
            y = cv.bbox(t)[3] + 12
        cv.tag_lower(cv.create_line(lx, top + 6, lx, y + 6, fill='#2a3a5a', width=2))
        cv.create_oval(lx - 6, y, lx + 6, y + 12, fill=GOLD, outline='')              # today
        cv.create_text(lx - 14, y, anchor='ne', text='Day %d' % int(st.get('Day', 1)), fill=GOLD, font=('Consolas', 9, 'bold'))
        cv.configure(scrollregion=(0, 0, W, y + 40))
        cv.bind('<MouseWheel>', lambda e: cv.yview_scroll(-1 if e.delta > 0 else 1, 'units'))
        cv.yview_moveto(1.0)                                     # open at today
        self._life_win = w
        return w

    def captains_log(self):
        """SF-40 (owner 15:49 "under Captain there should be a look at captains log"): the whole log in its own window,
        every page open, from anywhere (in port, in the Long, in a scene)."""
        if self.state is None or self.state['Screen'] == 'create' or not self.state.get('Ship'):
            return self._note('The log opens once you have a ship.')
        from . import captlog
        st = self.state
        w = self._one('captains_log')
        w.title("The Marigold Compact - the captain's log")
        w.configure(bg=GOLD)
        w.transient(self.root)
        w.geometry('900x640')
        w.bind('<Escape>', lambda e: w.destroy())
        box = tk.Frame(w, bg='#070b16', padx=16, pady=12)
        box.pack(padx=2, pady=2, fill='both', expand=True)
        sb = tk.Scrollbar(box)
        sb.pack(side='right', fill='y')
        t = tk.Text(box, bg='#070b16', fg=INK, font=self.font, wrap='word', bd=0, highlightthickness=0, yscrollcommand=sb.set, padx=6)
        t.pack(fill='both', expand=True)
        sb.config(command=t.yview)
        t.tag_configure('head', foreground=GOLD, font=(self.font[0], self.font[1], 'bold'))
        t.tag_configure('dim', foreground=DIM)
        t.tag_configure('where', foreground=CYAN)
        t.insert('end', "THE CAPTAIN'S LOG. Day %d, at %s.\n" % (st['Day'], game.sector.here(st)['Name']), 'head')
        sec = None
        e = captlog.entries(st)
        if not e:
            t.insert('end', '\nNothing owed, nothing promised. A rare thing.\n')
        for i, (section, title, where, detail) in enumerate(e):
            if section != sec:
                t.insert('end', '\n' + section + '\n', 'head')
                sec = section
            t.insert('end', '  %d. %s' % (i + 1, title))
            t.insert('end', captlog._away(st, where) + '\n', 'where')
            t.insert('end', '      ' + detail + '\n', 'dim')
        j = st.get('Journal', [])
        if j:
            t.insert('end', '\nTHE JOURNAL\n', 'head')
            for d, line in reversed(j):
                t.insert('end', '  Day %3d  %s\n' % (d, line))
        a = st.get('Auto')
        if a:
            t.insert('end', '\nAUTOPILOT: course for %s.\n' % game.sector.get(st, a['To'])['Name'], 'where')
        t.insert('end', "\n(In port, 'Read the captain's log' opens each page with a course there.)\n", 'dim')
        t.configure(state='disabled')

    def sheet(self):
        if self.state is None or self.state['Screen'] == 'create':
            return self._note('The sheet opens once you have a ship.')
        from . import boarding, talents
        talents.ensure(self.state)
        pc, ship = self.state['Pc'], self.state['Ship']
        w = self._one('sheet')
        w.title('The Marigold Compact - %s' % pc['Name'])
        w.configure(bg=GOLD)
        w.transient(self.root)
        box = tk.Frame(w, bg='#070b16', padx=16, pady=12)
        box.pack(padx=2, pady=2, fill='both', expand=True)
        w.bind('<Escape>', lambda e: w.destroy())
        top = tk.Frame(box, bg='#070b16')
        top.pack(fill='x')
        img = look.form_image(form.captain(pc), 128)
        lb = tk.Label(top, image=img, bg='#070b16')
        lb.image = img
        lb.pack(side='left', padx=(0, 14))
        info = tk.Frame(top, bg='#070b16')
        info.pack(side='left', fill='y')
        car = next((c for c in core.data()['Careers'] if c['Id'] == pc.get('Career')), {})
        rank = (car.get('Ranks') or [''])[min(len(car.get('Ranks') or ['']) - 1, int(pc.get('Rank', 0)))]
        tk.Label(info, text=pc['Name'].upper(), bg='#070b16', fg=GOLD, font=('Consolas', 18, 'bold')).pack(anchor='w')
        tk.Label(info, text='%s, %s.  Age %d.  Level %d.  Personal HP %d.' % (
            car.get('Name', pc.get('Career', '')), rank, pc.get('Age', 18), pc.get('Level', 1), boarding.captain_hp(pc)),
            bg='#070b16', fg=INK, font=('Consolas', 11)).pack(anchor='w')
        row = tk.Frame(info, bg='#070b16')
        row.pack(anchor='w', pady=8)
        for a, v in pc['Abilities'].items():
            cell = tk.Frame(row, bg=PANEL, padx=8, pady=4)
            cell.pack(side='left', padx=(0, 6))
            tk.Label(cell, text=a, bg=PANEL, fg=DIM, font=('Consolas', 8)).pack()
            tk.Label(cell, text=str(v), bg=PANEL, fg=INK, font=('Consolas', 16, 'bold')).pack()
            tk.Label(cell, text='%+d' % core.mod(v), bg=PANEL, fg=CYAN, font=('Consolas', 10)).pack()
        tk.Label(box, text='SKILLS', bg='#070b16', fg=DIM, font=('Consolas', 9)).pack(anchor='w', pady=(8, 0))
        sk = tk.Frame(box, bg='#070b16')
        sk.pack(anchor='w')
        for i, (name, rank) in enumerate(sorted(pc['Skills'].items(), key=lambda kv: (-kv[1], kv[0]))):
            l = tk.Label(sk, text='%s %d' % (name, rank), bg=PANEL, fg=GOLD if rank >= 2 else INK, font=('Consolas', 10), padx=6, pady=2)
            l.grid(row=i // 5, column=i % 5, sticky='w', padx=2, pady=2)
            l.bind('<Enter>', lambda e, n=name: self._card_soon(n, e.x_root + 12, e.y_root + 12), add='+')
            l.bind('<Leave>', lambda e: self._card_off(), add='+')
        badges = ([talents.talent_by_id(t)['Name'] for t in (pc.get('Talents') or []) if talents.talent_by_id(t)]
                  + [talents.milestone_info(m)['Name'] for m in (pc.get('Milestones') or []) if talents.milestone_info(m)])
        if badges:
            tk.Label(box, text='TALENTS & MILESTONES', bg='#070b16', fg=DIM, font=('Consolas', 9)).pack(anchor='w', pady=(8, 0))
            tf = tk.Frame(box, bg='#070b16')
            tf.pack(anchor='w')
            for i, bname in enumerate(badges):
                bl = tk.Label(tf, text=bname, bg=PANEL, fg=CYAN, font=('Consolas', 10), padx=6, pady=2)
                bl.grid(row=i // 4, column=i % 4, sticky='w', padx=2, pady=2)
                bl.bind('<Enter>', lambda e, n=bname: self._card_soon(n, e.x_root + 12, e.y_root + 12), add='+')
                bl.bind('<Leave>', lambda e: self._card_off(), add='+')
        tk.Label(box, text='THE SHIP', bg='#070b16', fg=DIM, font=('Consolas', 9)).pack(anchor='w', pady=(10, 0))
        cv = tk.Canvas(box, bg='#05070f', width=760, height=172, highlightthickness=0)
        cv.pack(anchor='w')
        look.stars(cv, 760, 172, seed=9, n=50)
        sim = look.ship_image(ship.get('Hull', 'tern') if isinstance(ship.get('Hull'), str) else 'tern', '#8aa4c0', zoom=4)
        cv.create_image(80, 60, image=sim)
        cv._ship = sim
        cv.create_text(10, 112, anchor='nw', text='%s, %s' % (ship['Name'], ship.get('Class', '')), fill=GOLD, font=('Consolas', 10, 'bold'))
        cv.create_text(10, 130, anchor='nw', text='%d tons  turrets %d  shield soaks %d  agility %d  span %d' % (ship.get('Tons', 0), ship.get('Turrets', 0),
                       ship.get('Soak', 0), ship.get('Agility', 0), ship.get('Span', 1)), fill=INK, font=('Consolas', 9))
        scenes.hold(cv, 410, 8, ship, self._hold_hover, self.state.get('Paid'), self.state)
        crew = ship.get('Crew', [])
        if crew:
            tk.Label(box, text='CREW', bg='#070b16', fg=DIM, font=('Consolas', 9)).pack(anchor='w', pady=(10, 0))
            cr = tk.Frame(box, bg='#070b16')
            cr.pack(anchor='w')
            for i, m in enumerate(crew[:8]):
                cell = tk.Frame(cr, bg=PANEL, padx=6, pady=4)
                cell.grid(row=i // 4, column=i % 4, padx=3, pady=3, sticky='w')
                fi = look.form_image(form.stranger(m['Name']), 64)
                fl = tk.Label(cell, image=fi, bg=PANEL)
                fl.image = fi
                fl.pack(side='left')
                tk.Label(cell, text='%s\n%s %d\n%s mk a cycle' % (m['Name'], m.get('Role', ''), m.get('Level', 1), format(m.get('Pay', 0), ',')),
                         bg=PANEL, fg=INK, font=('Consolas', 9), justify='left').pack(side='left', padx=6)
        tk.Button(box, text='Close  [Esc]', command=w.destroy, bg=PANEL, fg=GOLD, relief='flat', font=('Consolas', 10)).pack(anchor='e', pady=(10, 0))
        self._place(w)
        self._sheet_win = w

    # ------------------------------------------------------------ after a fight, a new level (SF-5)
    def _popup(self, title, colour):
        w = self._one('_popup')
        w.title(title)
        w.configure(bg=colour)
        w.transient(self.root)
        box = tk.Frame(w, bg='#070b16', padx=18, pady=14)
        box.pack(padx=2, pady=2, fill='both', expand=True)
        tk.Label(box, text=title, bg='#070b16', fg=colour, font=('Consolas', 22, 'bold')).pack()

        def close(e=None):
            try:
                w.destroy()
            except Exception:
                pass
        for key in ('<Return>', '<space>', '<Escape>'):
            w.bind(key, close)
        self._popup_win = w
        return w, box, close

    def _place(self, w):
        w.update_idletasks()
        x = self.root.winfo_rootx() + (self.root.winfo_width() - w.winfo_reqwidth()) // 2
        y = self.root.winfo_rooty() + (self.root.winfo_height() - w.winfo_reqheight()) // 3
        w.geometry('+%d+%d' % (max(0, x), max(0, y)))
        try:
            w.focus_force()
        except Exception:
            pass

    def _victory(self, fight, lines, level=False):
        """VICTORY: the ships you beat, struck through, and what it paid."""
        w, box, close = self._popup('VICTORY', GOLD)
        cv = tk.Canvas(box, bg='#05070f', width=520, height=110, highlightthickness=0)
        cv.pack(pady=8)
        look.stars(cv, 520, 110, seed=3, n=60)
        foes = fight.get('Foes', [])[:4]
        imgs = []
        for i, e in enumerate(foes):
            x = 520 * (i + 1) // (len(foes) + 1)
            im = look.ship_image('wasp' if 'wasp' in str(e.get('Kind', '')) else 'raider', '#5a5a66', flip=True, zoom=3)
            imgs.append(im)
            cv.create_image(x, 48, image=im)
            cv.create_line(x - 40, 34, x + 40, 62, fill=RED, width=3)
            cv.create_text(x, 92, text=e.get('Ship', ''), fill=INK, font=('Consolas', 9))
        cv._imgs = imgs
        for l in lines:
            if l.startswith(('Salvage', '+', '***')) or 'XP' in l or 'xp' in l:
                tk.Label(box, text=l, bg='#070b16', fg=GREEN if not l.startswith('***') else GOLD, font=('Consolas', 11), wraplength=520,
                         justify='left').pack(anchor='w')
        tk.Button(box, text='Carry on  [Enter]', command=close, bg=PANEL, fg=GOLD, relief='flat', font=('Consolas', 11)).pack(pady=(10, 0))
        self._place(w)
        if level:                                            # W-20: a win that also gives a level shows both cards
            w.bind('<Destroy>', lambda e: self.root.after(50, self._levelup) if e.widget is w else None)

    def _levelup(self):
        from . import boarding, talents
        pc = self.state['Pc']
        row = talents.level_row(pc.get('Level', 1))
        w, box, close = self._popup('LEVEL %d' % pc.get('Level', 1), CYAN)
        img = look.form_image(form.captain(pc), 128)
        lb = tk.Label(box, image=img, bg='#070b16')
        lb.image = img
        lb.pack(pady=6)
        tk.Label(box, text=pc.get('Name', ''), bg='#070b16', fg=GOLD, font=('Consolas', 14, 'bold')).pack()
        tk.Label(box, text='Personal HP %d  |  %s\nMilestone: %s\nOpen Train at the next port.' % (
            boarding.captain_hp(pc), row['Window'], row['Reward']), bg='#070b16', fg=INK,
            font=('Consolas', 11), justify='center', wraplength=480).pack(pady=6)
        tk.Button(box, text='Carry on  [Enter]', command=close, bg=PANEL, fg=GOLD, relief='flat', font=('Consolas', 11)).pack(pady=(6, 0))
        self._place(w)

    def _redraw_fight(self, animate=False):
        if self.state is None or not self.state.get('Fight') or not self.battle.winfo_ismapped() and not animate:
            return
        look.fight(self.battle, self.root, self.state, getattr(self, '_last_lines', []) if animate else [], self._hp_seen if animate else None)

    def _sound(self, view):
        mode = view.get('Mode', 'title') if self.state is not None else 'title'
        on = self.prefs['Sound']
        for i, name in enumerate(sound.cues(self.screen, mode, view['Text'])):
            if i == 0:
                sound.effect(SOUNDS, name, on)
            else:                                             # W-27: Windows plays one at a time, so the second waits for the first
                self.root.after(420, lambda n=name: sound.effect(SOUNDS, n, on))
        sound.loop(SOUNDS, sound.bed(mode), on, self.prefs['Ambience'] if on else 0, sound.tune(mode), self.prefs['Music'] if on else 0)
        self.screen = mode

    def _groups(self):
        p = self.prefs
        dice_name = form.captain(self.state['Pc']).get('Dice', 'Glass') if getattr(self, 'state', None) and self.state.get('Pc') else 'Glass'
        has_pc = bool(getattr(self, 'state', None) and self.state.get('Pc', {}).get('Name'))
        pct = lambda v: ('%d%%' % v) if v else 'off'
        return [
            ('GAME', [('New', self.new, 'A new captain.', True), ('Save', self.save, 'Save (F5).', has_pc), ('Load', self.load_window, 'Your saved captains, newest first (F9).', True),
                      ('Save as', self.save_as, 'Save to a slot of its own, to come back to (not for I am a master).', has_pc),
                      ('Quit', self.quit, 'Close the game.', True)]),
            ('SHIP', [('Manifest', self.manifest, 'What is in the hold, in words: how many, what you paid, and who buys it (owner 16:05).', has_pc),
                      ('Crew', self.crew_window, 'Every berth as a card: who holds it, their sheet, and hire, swap or pay off at a port (owner 17:45).', has_pc),
                      ('Ship & crew', self.sheet, 'The ship, her hold and her crew.', has_pc),
                      ("Captain's log", self.captains_log, 'Everything owed and promised, and where each one goes.', has_pc)]),
            ('CAPTAIN', [('Sheet', self.sheet, 'Your captain, your ship and your crew.', has_pc),
                         ("Captain's log", self.captains_log, 'Everything owed and promised, where each one goes, the leads, and the journal (owner 15:49).', has_pc),
                         ('A life so far', self.life_window, 'What your captain has done, day by day, down one line.', has_pc),
                         ('Play: %s' % self._style_name(), self.cycle_style, 'How hard the game is: for the story (+2 to checks), in the thick of it (as written), or a master (foes a step tougher, no grace from the Trust).', has_pc),
                         ('Dice: %s' % dice_name, self.cycle_dice, 'The colour of your dice (a natural 20 is always gold).', has_pc),
                         ('Roll: %s' % ('my own dice' if (getattr(self, 'state', None) or {}).get('OwnDice') else 'the game rolls'), self.toggle_own_dice,
                          'Roll my own dice: each check of yours waits in the tray until you click the die, or press Space (Esc puts it down).', has_pc),
                         ('Journal', self.journal_window, 'The adventure journal: a numbered entry for each of the ten places, in your own hand (Gold Box GB1).', has_pc),
                         ('Achievements', self.achievements, 'What this captain has done: thirty to earn.', has_pc)]),
            ('VIEW', [('Pictures: %s' % ('on' if p['Pictures'] else 'off'), self.toggle_pictures, 'The port, the ship, the fights and the faces drawn.', True),
                      ('Chart: %s' % ('top' if p.get('ChartTop', True) else 'side'), self.toggle_chart_place, 'The small chart across the top of the window, or down the right side.', True),
                      ('Ticker: %s' % ('on' if p.get('Ticker', True) else 'off'), self.toggle_ticker, 'This port\'s goods, the best prices (seen, and the papers\'), the houses, fuel, the rich pair and the latest headline, scrolling beside the title. Click it for the papers.', True),
                      ('Cut scenes: %s' % ('on' if p.get('Cuts', True) else 'off'), self.toggle_cuts, 'The short scenes in light and dots: the title, your first lift, the Long, the boat.', True),
                      ('Text +', lambda: self._size(1), 'Bigger text (Ctrl +).', True), ('Text -', lambda: self._size(-1), 'Smaller text (Ctrl -).', True),
                      ('Full screen', self.fullscreen, 'Full screen on and off (F11; Esc leaves).', True),
                      ('Chart', self.open_chart, 'The whole chart of the Tailings in its own window, every world named (Ctrl+M).', self.state is not None)]),
            ('SOUND', [('All sound: %s' % ('on' if p['Sound'] else 'off'), self.toggle_sound, 'Every sound in the game on or off.', True),
                       ('Music: %s' % pct(p['Music']), self.cycle_music, 'The tunes: off, 30, 50, 70 or 100% of your system volume.', True),
                       ('Music off' if p['Music'] else 'Music on', self.toggle_music, 'Music off in one click; again for the level it had.', True),
                       ('Ambience: %s' % pct(p['Ambience']), self.cycle_ambience, 'A station\'s murmur in port, the hull in the Long: off, 30, 50, 70 or 100%.', True),
                       ('Style: %s' % p.get('Style', 'soft'), self.toggle_style, 'Soft (the new, smoother sound) or chip (the first, 8-bit one): try both.', True)]),
            ('READER', [('Reader: %s' % ('on' if p['Reader'] else 'off'), self.toggle_reader, 'Read the story aloud (R).', True),
                        ('Read again', lambda: self.read_aloud(self.view) if getattr(self, 'view', None) else None, 'Read the last part again.', p['Reader']),
                        ('Stop', lambda: speech.stop(self.job), 'Stop reading.', p['Reader'])]),
            ('HELP', [('Keys', self.keys_window, 'Every key.', True), ('About', self.about, 'Who made this.', True)]),
        ]

    def _opt_labels(self):
        """SF-17: the ribbon - tabs, then big buttons with a mark each (Ashfall's look; owner 12-02 09:18)."""
        rib = getattr(self, 'rib', None)
        if rib is None:
            return
        for w in rib.winfo_children():
            w.destroy()
        groups = self._groups()
        if self.tab not in dict(groups):
            self.tab = 'GAME'
        tabs = tk.Frame(rib, bg=PANEL)
        tabs.pack(fill='x', padx=8, pady=(2, 0))
        for name, _ in groups:
            on = name == self.tab
            t = tk.Label(tabs, text=name, font=('Consolas', 9, 'bold'), fg=GOLD if on else DIM, bg=BG if on else PANEL, padx=12, pady=3, cursor='hand2')
            t.pack(side='left', padx=(0, 2))
            t.bind('<Button-1>', lambda e, n=name: self._set_tab(n))
        plates = tk.Frame(rib, bg=BG)
        plates.pack(fill='x', padx=8, pady=(0, 6))
        for label, cmd, tip, ok in dict(groups)[self.tab]:
            ico = icons.ribbon_icon(label) if self.prefs['Pictures'] else None
            b = tk.Button(plates, text=label, command=cmd, bg='#1c2440', fg=INK if ok else '#7f8bab', activebackground='#2a3458', activeforeground=GOLD,
                          relief='flat', bd=0, highlightthickness=1, highlightbackground='#2a3458', font=('Consolas', 10, 'bold'), padx=10, pady=6,
                          cursor='hand2' if ok else 'arrow', state='normal' if ok else 'disabled', disabledforeground='#7f8bab', takefocus=0,
                          **({'image': ico, 'compound': 'left'} if ico else {}))
            b.pack(side='left', padx=3, pady=5)
            b.bind('<Enter>', lambda e, t=tip: self._tip(t), add='+')
        tk.Label(plates, text='1-9 replies  F5 save  F9 load  F11 full screen', font=('Consolas', 9), fg=DIM, bg=BG).pack(side='right', padx=8)

    def _set_tab(self, name):
        self.tab = name
        self._opt_labels()

    def _tip(self, text):
        try:
            self.title.configure(text='THE MARIGOLD COMPACT   ' + text)
            if getattr(self, '_tip_job', None):
                self.root.after_cancel(self._tip_job)
            back = 'THE MARIGOLD COMPACT   %s' % (getattr(self, 'view', None) or {}).get('Title', '')
            self._tip_job = self.root.after(2500, lambda: self.title.configure(text=back))      # W-17: the port's name comes back
        except tk.TclError:
            pass

    def toggle_sound(self):
        self.prefs['Sound'] = not self.prefs['Sound']
        if not self.prefs['Sound']:
            sound.stop()
        self._after_pref()

    def cycle_music(self):
        m = self.prefs['Music']
        self.prefs['Music'] = LEVELS[(LEVELS.index(m) + 1) % len(LEVELS)] if m in LEVELS else 50
        if self.prefs['Music']:
            self.prefs['MusicWas'] = self.prefs['Music']
        self._sound_now()

    def toggle_music(self):
        self.prefs['Music'] = 0 if self.prefs['Music'] else int(self.prefs.get('MusicWas') or 50)
        self._sound_now()

    def cycle_ambience(self):
        a = self.prefs['Ambience']
        self.prefs['Ambience'] = LEVELS[(LEVELS.index(a) + 1) % len(LEVELS)] if a in LEVELS else 70
        self._sound_now()

    def toggle_style(self):
        self.prefs['Style'] = 'soft' if self.prefs.get('Style') == 'chip' else 'chip'
        sound.STYLE = self.prefs['Style']
        self._sound_now()
        sound.effect(SOUNDS, 'quest', self.prefs['Sound'])

    def _sound_now(self):
        """A sound setting changed: the loop starts again at the new levels (the mix is made off the window's thread)."""
        sound.stop()
        self._opt_labels()
        self._save_prefs()
        if getattr(self, 'view', None):
            mode = self.view.get('Mode', 'title') if self.state is not None else 'title'
            on = self.prefs['Sound']
            sound.loop(SOUNDS, sound.bed(mode), on, self.prefs['Ambience'] if on else 0, sound.tune(mode), self.prefs['Music'] if on else 0)

    def keys_window(self):
        w = self._one('keys_window', bg=BG)
        w.title('Keys')
        for k, v in (('1-9, 0, a-z', 'Pick a reply'), ('F5', 'Save'), ('F9', 'Load'), ('F11', 'Full screen'), ('Esc', 'Leave full screen'),
                     ('Ctrl + / Ctrl -', 'Bigger / smaller text'), ('Ctrl+M', 'The whole chart'), ('R', 'Reader on/off (where the replies do not use it)')):
            row = tk.Frame(w, bg=BG)
            row.pack(fill='x', padx=16, pady=2)
            tk.Label(row, text=k, width=16, anchor='w', bg=BG, fg=GOLD, font=('Consolas', 10, 'bold')).pack(side='left')
            tk.Label(row, text=v, bg=BG, fg=INK, font=('Consolas', 10)).pack(side='left')
        tk.Button(w, text='Close', command=w.destroy, bg=PANEL, fg=INK, relief='flat').pack(pady=10)

    def achievements(self):
        """SF-19: the thirty, earned first with the day; the rest dim; the few not counted yet say so."""
        if self.state is None:
            return
        from . import achieve
        rows = achieve.board(self.state)
        w = self._one('achievements', bg=BG)
        w.title('The Marigold Compact - achievements')
        got = sum(1 for r in rows if r[2] is not None)
        tk.Label(w, text='ACHIEVEMENTS  %d of %d' % (got, len(rows)), bg=BG, fg=GOLD, font=('Consolas', 13, 'bold')).pack(anchor='w', padx=14, pady=(10, 4))
        grid = tk.Frame(w, bg=BG)
        grid.pack(fill='both', expand=True, padx=10, pady=4)
        on, off = icons.mark('trophy', 3), None
        for i, (name, text, day, live) in enumerate(rows):
            cell = tk.Frame(grid, bg=PANEL if day is not None else BG, highlightthickness=1, highlightbackground=GOLD if day is not None else PANEL)
            cell.grid(row=i // 3, column=i % 3, sticky='nsew', padx=3, pady=3)
            if day is not None and on is not None:
                tk.Label(cell, image=on, bg=PANEL, bd=0).pack(side='left', padx=6)
            else:
                tk.Label(cell, text='  -  ', bg=cell['bg'], fg=DIM, font=('Consolas', 10)).pack(side='left', padx=6)
            box = tk.Frame(cell, bg=cell['bg'])
            box.pack(side='left', fill='x', expand=True, pady=3)
            tk.Label(box, text=name + (('   day %d' % day) if day is not None else ''), bg=cell['bg'], fg=GOLD if day is not None else INK,
                     font=('Consolas', 10, 'bold'), anchor='w').pack(anchor='w')
            tk.Label(box, text=text + ('' if live or day is not None else '   (not counted yet)'), bg=cell['bg'], fg=INK if day is not None else DIM,
                     font=('Consolas', 9), anchor='w', wraplength=300, justify='left').pack(anchor='w')
        for col in range(3):
            grid.columnconfigure(col, weight=1)
        tk.Button(w, text='Close', command=w.destroy, bg=PANEL, fg=INK, relief='flat').pack(pady=8)
        w.bind('<Escape>', lambda e: w.destroy())
        self._ach_win = w

    def about(self):
        messagebox.showinfo('About The Marigold Compact', 'THE MARIGOLD COMPACT %s\nA Space Trading Game\n\nDesign and direction: Michael Knight, Knight Infotech Studios / Simulacrum Studios.\n'
                            'Built by the Knight Shift.' % VERSION)

    def toggle_own_dice(self):
        """The welcome's second question (owner 17:02), changed at any time: roll my own dice, or the game rolls them."""
        if not getattr(self, 'state', None):
            return
        self.state['OwnDice'] = not self.state.get('OwnDice')
        self._opt_labels()
        self._note('Roll: %s.' % ('my own dice: click the die when it waits in the tray' if self.state['OwnDice'] else 'the game rolls them'))

    # ------------------------------------------------------------ roll my own dice (Ashfall 1.9.25's, ported for Starfall)
    NO_ROLL = ('bswap:', 'pc:', 'sub:', 'buy:', 'sell:', 'sbuy:', 'ssell:', 'gbuy:', 'gsell:', 'refi', 'tech:', 'set:', 'hire:', 'swap:', 'talent:', 'diff:', 'op:')

    def rolls_for_me(self, cmd):
        """A button whose label shows its odds is a roll of yours."""
        if cmd.startswith(self.NO_ROLL):                          # GEM-503: a percentage on these is not a die in your hand
            return False
        if cmd.startswith('go:') and self.state is not None and self.state.get('Ship'):   # the plot is yours only when nobody aboard does it better
            from . import travel
            return travel.plot_odds(self.state, cmd[3:])[1]
        label = next((o['Text'] for o in (getattr(self, 'view', None) or {}).get('Options', []) if o['Cmd'] == cmd), '')
        return bool(_ODDS.search(label))

    def await_roll(self, cmd):
        """The captain's die sits in the tray until it is clicked (or Space is pressed). Esc puts it down."""
        cv = self.tray
        if not self.tray_on:
            self.tray.pack(side='bottom', fill='x', padx=10, after=self.replies)
            self.tray_on = True
        cv.update_idletasks()
        W = max(300, int(cv.winfo_width() or 470))
        body, ink, crit = form.dice_of(form.captain(self.state['Pc']))
        self._pending_roll = cmd
        cv._gen = getattr(cv, '_gen', 0) + 1                  # any dice still tumbling stop
        cv.delete('all')
        look.draw_d20(cv, W - 34, 30, 22, 20, body, ink, crit, glow=True, tag='die')
        cv.create_text(W - 70, 22, anchor='e', text='%s: click the die to roll' % self.state['Pc'].get('Name', 'Captain'), fill='#f2c14e', font=('Segoe UI', 10, 'bold'))
        cv.create_text(W - 70, 42, anchor='e', text='(Space rolls, Esc puts it down)', fill='#7f8bab', font=('Segoe UI', 8))
        cv.tag_bind('die', '<Button-1>', lambda e: self.roll_now())
        cv.config(cursor='hand2')

        def pulse(k=0):
            if getattr(self, '_pending_roll', None) != cmd or not cv.winfo_exists():
                return
            cv.move('die', 0, -2 if k % 2 == 0 else 2)
            self.root.after(260, lambda: pulse(k + 1))
        pulse()

    def roll_now(self):
        cmd, self._pending_roll = getattr(self, '_pending_roll', None), None
        self.tray.config(cursor='')
        if cmd:
            self._rolling = True
            try:
                self.do(cmd)
            finally:
                self._rolling = False

    def roll_cancel(self):
        self._pending_roll = None
        self.tray.config(cursor='')
        self.tray.delete('all')

    def cycle_dice(self):
        """The captain's dice: click for the next colour (a natural 20 always shows in gold, ringed)."""
        if self.state is None:
            return
        f = dict(form.captain(self.state['Pc']))
        names = list(form.DICE)
        f['Dice'] = names[(names.index(f['Dice']) + 1) % len(names)] if f.get('Dice') in names else 'Glass'
        self.state['Pc']['Form'] = f
        self._after_pref()

    def toggle_ticker(self):
        self.prefs['Ticker'] = not self.prefs.get('Ticker', True)
        self._after_pref()

    def toggle_chart_place(self):
        self.prefs['ChartTop'] = not self.prefs.get('ChartTop', True)
        self._after_pref()

    def journal_window(self):
        """GB1: the adventure journal, read again (and read aloud, if the reader is on)."""
        if not self.state or not self.state.get('Ship'):
            return self._note('The journal opens once you have a ship.')
        from . import journal
        w = self._one('journal_window')
        w.title('The Marigold Compact - the adventure journal')
        w.configure(bg=GOLD)
        w.transient(self.root)
        w.geometry('820x600')
        w.bind('<Escape>', lambda e: w.destroy())
        box = tk.Frame(w, bg='#0b0905', padx=18, pady=14)
        box.pack(padx=2, pady=2, fill='both', expand=True)
        sb = tk.Scrollbar(box)
        sb.pack(side='right', fill='y')
        t = tk.Text(box, bg='#0b0905', fg='#e8dcc0', font=self.font, wrap='word', bd=0, highlightthickness=0, padx=8, yscrollcommand=sb.set,
                    spacing1=2, spacing3=6)
        sb.configure(command=t.yview)
        t.pack(fill='both', expand=True)
        t.tag_configure('head', foreground=GOLD, font=(self.font[0], self.font[1], 'bold'))
        t.tag_configure('dim', foreground=DIM)
        lines = journal.lines(self.state)
        for line in lines:
            t.insert('end', line + '\n', 'head' if line.startswith(('JOURNAL ', 'THE ADVENTURE')) else ('dim' if line.startswith('The rest') else ''))
        t.configure(state='disabled')
        if self.prefs.get('Reader'):
            try:
                self.read_aloud({'Title': 'The journal', 'Text': lines, 'Options': []})
            except Exception:
                pass
        return w

    def papers(self):
        """The ticker, clicked: the papers (owner 18:03), in their own window."""
        if not self.state or not self.state.get('Sector'):
            return None
        from . import news
        w = self._one('papers')
        w.title('The Marigold Compact - the papers of the Tail')
        w.configure(bg=GOLD)
        w.transient(self.root)
        w.geometry('900x620')
        w.bind('<Escape>', lambda e: w.destroy())
        box = tk.Frame(w, bg='#070b16', padx=16, pady=12)
        box.pack(padx=2, pady=2, fill='both', expand=True)
        sb = tk.Scrollbar(box)
        sb.pack(side='right', fill='y')
        t = tk.Text(box, bg='#070b16', fg=INK, font=self.font, wrap='word', bd=0, highlightthickness=0, padx=6, yscrollcommand=sb.set)
        sb.configure(command=t.yview)
        t.pack(fill='both', expand=True)
        t.tag_configure('head', foreground=GOLD, font=(self.font[0], self.font[1], 'bold'))
        t.tag_configure('dim', foreground=DIM)
        for line in news.paper_lines(self.state):
            t.insert('end', line + '\n', 'head' if line[:1].isupper() and ' - ' in line or line.startswith('THE PAPERS') else ('dim' if 'FLEET NOTICES' in line or '(nothing' in line else ''))
        t.configure(state='disabled')
        return w

    def toggle_cuts(self):
        self.prefs['Cuts'] = not self.prefs.get('Cuts', True)
        self._after_pref()

    def play_cut(self, names):
        """Dexter's ANSI cut scenes (owner 13:48), over the whole window; a click or any key skips one."""
        if not (self.prefs.get('Cuts', True) and self.prefs.get('Pictures', True)) or getattr(self, '_cut', None):
            return
        try:
            from . import cutscene
            ship = (self.state or {}).get('Ship', {}).get('Name', 'Marigold') if self.state else 'Marigold'
            holder = tk.Frame(self.root, bg='#020308')
            holder.place(relx=0, rely=0, relwidth=1, relheight=1)
            self._cut = holder

            def done():
                self._cut = None
                holder.destroy()
            c = cutscene.CutScene(holder, names, on_done=done, ship=ship)
            c.place(relx=0.5, rely=0.5, anchor='center')
            holder.bind('<Button-1>', c.skip)
            c.focus_set()
        except Exception:
            self._cut = None

    def toggle_pictures(self):
        self.prefs['Pictures'] = not self.prefs['Pictures']
        self._after_pref()

    def _after_pref(self):
        self._opt_labels()
        self._save_prefs()
        if getattr(self, 'view', None):
            self.show(dict(self.view, Text=[]))

    FLAGS = {'CH': '#9fb4d9', 'VA': '#e07a5f', 'HA': '#f2c14e', 'SA': '#b392f0', 'OS': '#6fd3ff', 'DO': '#c9a26b', 'CV': '#7bdcb5', 'RW': '#ff5d5d',
             'LL': '#ff944d', 'FH': '#b8e986', '-': '#8b93a8'}
    FLAG_NAMES = {'CH': 'Charter', 'VA': 'Varn', 'HA': 'Halden', 'SA': 'Sarai', 'OS': 'Ostrel', 'DO': 'Combine', 'CV': 'C&V', 'RW': 'Red Wake', 'LL': 'lowlane',
                  'FH': 'Free Hands', '-': 'nobody'}

    def _trip_start(self, a, b):
        """SF-10: the fall drawn on the chart - your ship's mark runs the lane from where she was to where she is going."""
        import time as _t
        self._trip = (a, b, _t.time())
        self._trip_gen = gen = getattr(self, '_trip_gen', 0) + 1

        def tick():
            if getattr(self, '_trip_gen', 0) != gen or not self.map.winfo_exists():
                return
            self.draw_map()
            if self._trip and _t.time() - self._trip[2] < 1.6:
                self.root.after(40, tick)
            else:
                self._trip = None
                self.draw_map()
        tick()

    def draw_map(self):
        m = (getattr(self, 'view', None) or {}).get('Map')
        self._draw_chart(self.map, m, big=False)
        cw = getattr(self, '_chart_win', None)
        if cw is not None and cw[0].winfo_exists():
            self._draw_chart(cw[1], m, big=True)

    def open_chart(self, event=None):
        """SF-17: the whole chart in its own window, every name in its place (the side chart only names what is near)."""
        cw = getattr(self, '_chart_win', None)
        if cw is not None and cw[0].winfo_exists():
            cw[0].lift()
            return
        w = self._one('open_chart')
        w.title('The Marigold Compact - the chart of the Tailings')
        w.configure(bg='#070b16')
        w.geometry('1100x720')
        c = tk.Canvas(w, bg='#070b16', highlightthickness=0)
        c.pack(fill='both', expand=True)
        self._chart_win = (w, c)
        c.bind('<Configure>', lambda e=None: self._draw_chart(c, (getattr(self, 'view', None) or {}).get('Map'), big=True))
        c.bind('<Motion>', lambda e: self._chart_hover(c, e))
        w.bind('<Escape>', lambda e: w.destroy())

    def _chart_hover(self, c, e):
        hits = getattr(c, '_hits', [])
        best = min(hits, key=lambda h: (h[0] - e.x) ** 2 + (h[1] - e.y) ** 2) if hits else None
        c.delete('hover')
        if best is None or (best[0] - e.x) ** 2 + (best[1] - e.y) ** 2 > 400:
            return
        x, y, s = best
        g = glossary.describe(s['Name'])
        lines = [s['Name']] + (g[2] if g else [])
        if s['Rivals']:
            lines.append('Rival crews here: %d.' % len(s['Rivals']))
        tw = max(self._measure(l, 9, i == 0) for i, l in enumerate(lines)) + 16
        bx = x + 14 if x + 14 + tw < c.winfo_width() else x - 14 - tw
        by = max(4, min(y - 10, c.winfo_height() - 16 * len(lines) - 12))
        c.create_rectangle(bx, by, bx + tw, by + 16 * len(lines) + 8, fill='#10172b', outline=GOLD, tags='hover')
        for i, l in enumerate(lines):
            c.create_text(bx + 8, by + 6 + i * 16, anchor='nw', text=l, fill=GOLD if i == 0 else INK, font=('Consolas', 9, 'bold' if i == 0 else 'normal'), tags='hover')

    def _status_colour(self, name, value):
        """SF-17: the status words go red when low and amber when close (fuel, hull, the hold, the paper's day)."""
        try:
            if name in ('Fuel', 'Hull') and '/' in value:
                a, b = (int(x) for x in value.split('/'))
                return RED if a * 4 <= b else ('#e6ad4f' if a * 2 <= b else INK)
            if name == 'Hold' and '/' in value:
                a, b = (int(x) for x in value.split('/'))
                return '#e6ad4f' if a >= b else INK
            if name == 'Paper due' and value.startswith('day ') and self.state is not None:
                left = int(value.split()[1]) - int(self.state['Day'])
                return RED if left < 0 else ('#e6ad4f' if left <= 7 else INK)
        except (ValueError, KeyError, TypeError):
            pass
        return INK

    def _measure(self, text, size, bold=False):
        import tkinter.font as tkfont
        fonts = self.__dict__.setdefault('_measure_fonts', {})
        key = (size, bool(bold))
        if key not in fonts:
            fonts[key] = tkfont.Font(family='Consolas', size=size, weight='bold' if bold else 'normal')
        return fonts[key].measure(text)

    @staticmethod
    def _label_spot(x, y, tw, th, taken, nodes, w, h, foot=64):
        """Where a name fits: below, above, right, left, then the corners; None when every place is taken."""
        for dx, dy in ((0, 14), (0, -14), (tw / 2 + 11, 0), (-tw / 2 - 11, 0), (tw / 2 + 8, 12), (-tw / 2 - 8, 12), (tw / 2 + 8, -12), (-tw / 2 - 8, -12)):
            cx, cy = x + dx, y + dy
            box = (cx - tw / 2 - 1, cy - th / 2, cx + tw / 2 + 1, cy + th / 2)
            if box[0] < 2 or box[2] > w - 2 or box[1] < 22 or box[3] > h - foot:
                continue
            if any(not (box[2] < b[0] or box[0] > b[2] or box[3] < b[1] or box[1] > b[3]) for b in taken):
                continue
            if any(box[0] - 4 < nx < box[2] + 4 and box[1] - 4 < ny < box[3] + 4 for nx, ny in nodes if (nx, ny) != (x, y)):
                continue
            return cx, cy, box
        return None

    def _draw_chart(self, c, m, big=False):
        c.delete('all')
        if not m:
            return
        w, h = max(200, c.winfo_width()), max(120, c.winfo_height())
        strip = not big and w > 2 * h                                   # owner 15:20: the chart as a strip across the top
        pad = 50 if big else 35
        x0 = float(m.get('X0', 0.0))
        if strip:
            key_w = 300                                                 # the legend sits in a column at the right
            sx, sy = (w - key_w - 2 * pad) / float(m['W'] - 1), (h - 44) / float(m['H'] - 1)
            at = {s['Id']: (pad + (s['X'] - x0) * sx, 30 + s['Y'] * sy) for s in m['Systems']}
        else:
            sx, sy = (w - 2 * pad) / float(m['W'] - 1), (h - 100 - (40 if big else 30)) / float(m['H'] - 1)
            at = {s['Id']: (pad + (s['X'] - x0) * sx, (60 if big else 44) + s['Y'] * sy) for s in m['Systems']}
        by = {s['Id']: s for s in m['Systems']}
        if self.prefs.get('Pictures', True):
            look.stars(c, w, h, seed=11, n=int(w * h / 900))                # the dark between the lanes (SF-4)
            if self.prefs.get('StaticArt', True):                           # Dexter 12-07: dust and far stars under the lanes
                try:
                    if not getattr(self, '_chart_back', None):
                        self._chart_back = tk.PhotoImage(file=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'data', 'art', 'chart_backdrop.png'))
                    c.create_image(0, 0, anchor='nw', image=self._chart_back)
                except Exception:
                    self._chart_back = None
        c.create_text(10, 12, text='THE TAILINGS' + ('' if big else '   (click for the whole chart)'), fill=GOLD, anchor='w',
                      font=('Consolas', 14 if big else 10, 'bold'))
        for a, b in m['Lanes']:
            hot = (by[a]['Here'] and by[b]['Reach'] == 1) or (by[b]['Here'] and by[a]['Reach'] == 1)
            c.create_line(at[a][0], at[a][1], at[b][0], at[b][1], fill='#26304f' if not hot else GOLD, width=2 if hot else 1)
        k = 1.4 if big else 1.0
        rt = m.get('Route') or []                                # SF-39: the autopilot's course, dashed
        for a, b in zip(rt, rt[1:]):
            if a in at and b in at:
                c.create_line(at[a][0], at[a][1], at[b][0], at[b][1], fill='#6fd3e0', width=2, dash=(5, 3))
        for s in m['Systems']:
            x, y = at[s['Id']]
            col = self.FLAGS.get(s['Faction'], INK)
            r = (7 if s['Seat'] else 5) * k
            if s['Here']:
                c.create_oval(x - 13 * k, y - 13 * k, x + 13 * k, y + 13 * k, outline=GOLD, width=2)
            if s['Target']:
                c.create_rectangle(x - 11 * k, y - 11 * k, x + 11 * k, y + 11 * k, outline=GREEN, width=2)
            elif s.get('Log') and not s['Here']:                 # SF-39: somewhere the captain's log points
                c.create_polygon(x, y - 11 * k, x + 11 * k, y, x, y + 11 * k, x - 11 * k, y, outline='#6fd3e0', fill='', width=1)
            if s['Pattern'] == 'haven':
                c.create_polygon(x, y - 8 * k, x + 8 * k, y + 6 * k, x - 8 * k, y + 6 * k, fill=col, outline='')
            else:
                c.create_oval(x - r, y - r, x + r, y + r, fill=col if s['Pattern'] else '', outline=col, dash=() if s['Pattern'] else (2, 2))
                if s['Pattern'] and self.prefs.get('Pictures', True):
                    c.create_arc(x - r + 1, y - r + 1, x + r - 1, y + r - 1, start=200, extent=140, style='arc', outline='#05070f', width=2)   # the night side
            if s['Rivals']:
                c.create_text(x + 9 * k, y - 6 * k, text='x%d' % len(s['Rivals']), fill=RED, anchor='w', font=('Consolas', 8 if not big else 9, 'bold'))
        # SF-17 (owner 12-02 09:17, graphics): names placed so none sits on another. The side chart names, in order, where you
        # are, your commission, what is one span away, the seats, then the rest while there is room; the big chart all of them.
        taken = [(at[s['Id']][0] + 8 * k, at[s['Id']][1] - 6 * k - 6, at[s['Id']][0] + 8 * k + 18, at[s['Id']][1] - 6 * k + 6) for s in m['Systems'] if s['Rivals']]
        order = sorted(m['Systems'], key=lambda s: (not s['Here'], not s['Target'], not s.get('Log'), s['Reach'] != 1, not s['Seat'], not s['Reach'], s['Name']))
        nodes = list(at.values())
        fsize = 9 if big else 7
        for s in order:
            x, y = at[s['Id']]
            near = s['Here'] or s['Target'] or s.get('Log') or s['Reach'] == 1
            if not big and not (near or s['Seat']) and len(taken) >= 14:
                continue
            bold = s['Here'] or s['Target']
            tw, th = self._measure(s['Name'], fsize, bold) + 4, fsize + 6
            spot = self._label_spot(x, y, tw, th, taken, nodes, (w - 300) if strip else w, h, 4 if strip else 64)      # W-16: the strip's legend is at its side
            if spot is None:
                continue
            cx, cy, box = spot
            taken.append(box)
            c.create_rectangle(*box, fill='#070b16', outline='', stipple='gray50' if not near else '')
            c.create_text(cx, cy, text=s['Name'], fill=GOLD if s['Here'] else (INK if near or s['Reach'] else DIM),
                          font=('Consolas', fsize, 'bold' if bold else 'normal'))
        c._hits = [(at[s['Id']][0], at[s['Id']][1], s) for s in m['Systems']]
        trip = getattr(self, '_trip', None)
        if trip and trip[0] in at and trip[1] in at:                    # SF-10: her mark on the lane, mid-fall
            import time as _t
            q = min(1.0, (_t.time() - trip[2]) / 1.4)
            (x0, y0), (x1, y1) = at[trip[0]], at[trip[1]]
            x, y = x0 + (x1 - x0) * q, y0 + (y1 - y0) * q
            c.create_line(x0, y0, x, y, fill=GOLD, width=3)
            c.create_polygon(x + 7, y, x - 5, y - 5, x - 3, y, x - 5, y + 5, fill=CYAN, outline='')
        used = []
        for s in m['Systems']:
            if s['Faction'] not in used:
                used.append(s['Faction'])
        if strip:
            kx = w - 290
            for j, line in enumerate(('ring: you    gold: one span away', 'box: commission    diamond: your log', 'triangle: haven    hollow: no port', 'x: rival crews there')):
                c.create_text(kx, 30 + j * 13, anchor='w', fill=DIM, font=('Consolas', 8), text=line)
            for i, f in enumerate(used):
                x, y = kx + (i % 3) * 96, 92 + (i // 3) * 13
                c.create_rectangle(x, y - 4, x + 8, y + 4, fill=self.FLAGS.get(f, INK), outline='')
                c.create_text(x + 11, y, anchor='w', fill=DIM, font=('Consolas', 8), text=self.FLAG_NAMES.get(f, f))
            return
        c.create_text(10, h - 58, anchor='w', fill=DIM, font=('Consolas', 8), text='ring: you    gold: one span away    box: your commission    diamond: in your log' + ('    hover a world for its card' if big else ''))
        c.create_text(10, h - 44, anchor='w', fill=DIM, font=('Consolas', 8), text='triangle: haven    hollow: no port    x: rival crews there')
        for i, f in enumerate(used):
            x, y = 10 + (i % 6) * (130 if big else 88), h - 28 + (i // 6) * 13
            c.create_rectangle(x, y - 4, x + 8, y + 4, fill=self.FLAGS.get(f, INK), outline='')
            c.create_text(x + 11, y, anchor='w', fill=DIM, font=('Consolas', 7 if not big else 9), text=self.FLAG_NAMES.get(f, f))

    def _tag(self, line):
        s = line.strip()
        if dice.is_roll(line):
            return 'roll'
        if s.startswith('***') or s.startswith('---'):
            return 'head'
        if s.startswith('+') or s.startswith('Sold') or 'COMMISSION DONE' in s:
            return 'good'
        if s.startswith('COMMISSION BROKEN') or s.startswith('You take') or 'cannot make the payment' in s:
            return 'bad'
        if s.isupper() or (s.endswith('.') and s.split('.')[0].isupper() and len(s.split('.')[0]) > 3):
            return 'head'
        if speech._SPEAKER.match(s) or s.startswith('"'):
            return 'said'
        return ''

    # ------------------------------------------------------------ doing
    def do(self, cmd):
        if cmd == 'restart':
            return self.new()
        if cmd == 'menu:new':
            return self.new()
        if cmd == 'menu:load':
            saved = save_files()
            return self.load(saved[0] if saved else None)
        if cmd == 'menu:saves':
            return self.load_window()
        if cmd == 'menu:quit':
            return self.quit()
        if self.state is None:
            return
        if self.state.get('OwnDice') and not getattr(self, '_rolling', False) and self.rolls_for_me(cmd):
            return self.await_roll(cmd)                    # owner 17:02: roll my own dice; the button waits for the die
        self._pending_roll = None
        self._hp_seen = self.state['Ship']['Hp'] if self.state.get('Ship') else None
        import copy
        fight_before = copy.deepcopy(self.state.get('Fight'))
        at_before = self.state.get('At')
        level_before = self.state['Pc'].get('Level', 1)
        self._last_cmd = cmd
        view = game.command(self.state, cmd)
        if cmd.startswith('set:'):
            self._opt_tab = 'The move'                           # an order is given: back to the move
        self.show(view)
        if self.prefs['Pictures'] and at_before and self.state.get('At') and self.state.get('At') != at_before:
            self._trip_start(at_before, self.state['At'])
        if self.prefs['Pictures'] and fight_before and not self.state.get('Fight') and self.state.get('LastFight') == 'won':
            self._victory(fight_before, self.view['Text'], self.state['Pc'].get('Level', 1) > level_before)
        elif self.prefs['Pictures'] and self.state['Pc'].get('Level', 1) > level_before and self.state['Screen'] != 'create':
            self._levelup()
        if should_autosave(self.state, getattr(self, '_saved_landing', None), cmd):
            self._saved_landing = landing_key(self.state)        # GEM-500: once for every landing
            self.save(quiet=True)

    def _typed(self):
        name = self.entry.get().strip()
        if name and self.view.get('Input'):
            self.do(self.view['Input'] + name)

    def _light(self, i):
        """0.15.8 (Oracle, Dec 22: every first screen takes keys): the lit reply, a gold edge. Up and Down move it, Enter takes it.
        The first one is lit from the title to the end of making a captain; in play nothing is lit until you press Up or Down."""
        boxes = getattr(self, '_opt_boxes', [])
        self._lit = None if i is None or not boxes else i % len(boxes)
        for k, b in enumerate(boxes):
            try:
                b.configure(bg=GOLD if k == self._lit else '#33416e')
            except tk.TclError:
                pass

    def _key(self, event):
        if getattr(self, '_cut', None):                     # a cut scene is playing: a key skips it, and chooses nothing
            return
        if self.root.focus_get() is self.entry:
            return
        if getattr(self, '_pending_roll', None):          # the die is waiting: Space rolls it, Esc puts it down
            if event.keysym == 'space':
                return self.roll_now()
            if event.keysym == 'Escape':
                return self.roll_cancel()
        lit = getattr(self, '_lit', None)
        if event.keysym in ('Up', 'Down'):
            return self._light((0 if event.keysym == 'Down' else -1) if lit is None else lit + (1 if event.keysym == 'Down' else -1))
        if event.keysym in ('Return', 'KP_Enter'):
            shown = getattr(self, '_shown_opts', None) or []
            return self.do(shown[lit]['Cmd']) if lit is not None and lit < len(shown) else None
        ch = (event.char or '').lower()
        if ch == 'r' and len(self.view['Options']) <= 10 + KEYS.index('r') - 9:
            return self.toggle_reader()
        if ch and ch in KEYS:
            i = KEYS.index(ch)
            shown = getattr(self, '_shown_opts', None) or self.view['Options']
            if i < len(shown):
                self.do(shown[i]['Cmd'])

    def title_screen(self):
        self.state = None
        saved = save_files()
        opts = [('A new captain.', 'menu:new')] + ([('Carry on with the last captain saved.', 'menu:load')] if saved else []) + \
            ([('Choose a saved captain... (%d saves)' % len(saved), 'menu:saves')] if len(saved) > 1 else []) + [('Quit.', 'menu:quit')]
        self.show({'Title': '', 'Ribbon': [], 'Input': None, 'Text': [
            'THE MARIGOLD COMPACT', 'A Space Trading Game', '', 'The Charter chartered the frontier a century ago. Now it is pulling back, one garrison at a time.',
            'What it leaves behind is the Tailings: forty systems, ten flags, and a great many people who would like to know what you are carrying.', '',
            'You have a ship. The Greyline Trust has the paper. Eight thousand marks fall due every twenty-eight days; the first three are half, the Trust\'s grace for a new captain.', '',
            'Trade. Take commissions. Stay ahead of the Trust. Every roll is shown.'],
            'Options': [{'Key': str(i + 1), 'Text': t, 'Cmd': c} for i, (t, c) in enumerate(opts)]}, fresh=True)

    def new(self):
        name = None
        if self.state is not None and self.state.get('Screen') not in ('create', 'over'):
            self.save(quiet=True)                                # GEM-500: the captain you leave is saved, and then kept aside
            name = (self.state.get('Pc') or {}).get('Name')
        held = keep_the_last_captain()
        self._pending_roll, self._saved_landing = None, None     # W-21: no die waits over into another game
        self.state = game.new_game()
        self.show(game.view(self.state), fresh=True)
        if name and held:
            self._note('%s is saved. Go back to them from Saved captains (F9): "The captain before this one".' % name)

    def save(self, quiet=False):
        if self.state is None or self.state['Screen'] in ('create', 'over'):
            if not quiet and self.state is not None:
                self._note('A captain is saved once they have a ship.' if self.state['Screen'] == 'create' else 'This captain\'s log is closed.')
            return
        os.makedirs(os.path.dirname(SAVE), exist_ok=True)
        game.save(self.state, SAVE)
        if not quiet:
            self._note('Saved.')

    def save_as(self):
        """A slot of its own: the first free of SLOTS, else the oldest is written over (and it says so)."""
        if self.state is None or self.state['Screen'] in ('create', 'over'):
            return self._note('A captain is saved once they have a ship.') if self.state is not None else None
        if one_save_only(self.state):
            return self._note('I am a master: one save, the captain\'s own (F5). No slots.')
        os.makedirs(saves_dir(), exist_ok=True)
        free = [n for n in range(1, SLOTS + 1) if not os.path.exists(slot_path(n))]
        n = free[0] if free else min(range(1, SLOTS + 1), key=lambda k: os.path.getmtime(slot_path(k)))
        game.save(self.state, slot_path(n))
        self._note('Saved to slot %d%s.' % (n, '' if free else ', over the oldest'))

    def load_window(self):
        """The saved captains as cards, newest first (Ashfall 1.9.32's shape): face, captain, ship, day, port, money, the
        style, and when. Load, or double-click a card."""
        files = save_files()
        w = self._one('load_window')
        w.title('The Marigold Compact - saved captains')
        w.configure(bg=GOLD)
        w.transient(self.root)
        w.geometry('820x620')
        w.bind('<Escape>', lambda e: w.destroy())
        box = tk.Frame(w, bg='#070b16', padx=14, pady=10)
        box.pack(padx=2, pady=2, fill='both', expand=True)
        tk.Label(box, text='SAVED CAPTAINS', bg='#070b16', fg=GOLD, font=('Consolas', 14, 'bold')).pack(anchor='w', pady=(0, 6))
        outer = tk.Frame(box, bg='#070b16')
        outer.pack(fill='both', expand=True)
        cv = tk.Canvas(outer, bg='#070b16', highlightthickness=0)
        sb = tk.Scrollbar(outer, command=cv.yview)
        cv.configure(yscrollcommand=sb.set)
        sb.pack(side='right', fill='y')
        cv.pack(side='left', fill='both', expand=True)
        inner = tk.Frame(cv, bg='#070b16')
        cv.create_window((0, 0), window=inner, anchor='nw', width=760)
        inner.bind('<Configure>', lambda e: cv.configure(scrollregion=cv.bbox('all')))
        w._imgs, w._cards = [], []

        def go(p):
            w.destroy()
            self.load(p)
        for p in files:
            try:
                d = game.peek(p)                              # GEM-505: read only; load() would start that save's dice in this game
            except Exception:
                continue
            if not d.get('Pc') or not d.get('Ship'):
                continue
            card = tk.Frame(inner, bg=PANEL, highlightthickness=1, highlightbackground='#6b5420', cursor='hand2')
            card.pack(fill='x', pady=4)
            try:
                img = look.form_image(form.captain(d['Pc']), 64) if self.prefs.get('Pictures', True) else None
            except Exception:
                img = None
            if img is not None:
                w._imgs.append(img)
                tk.Label(card, image=img, bg=PANEL).pack(side='left', padx=8, pady=8)
            info = tk.Frame(card, bg=PANEL)
            info.pack(side='left', fill='x', expand=True, padx=6, pady=6)
            for i, line in enumerate(card_lines(d, p)):
                tk.Label(info, text=line, bg=PANEL, fg=(GOLD, INK, DIM)[i], anchor='w', justify='left',
                         font=('Consolas', 12, 'bold') if i == 0 else ('Segoe UI', 10)).pack(anchor='w')
            tk.Button(card, text='Load', command=lambda p=p: go(p), bg='#1c2440', fg=GOLD if not w._cards else INK, activebackground='#2a3458',
                      activeforeground=GOLD, relief='flat', padx=14).pack(side='right', padx=10)
            for wdg in [card, info] + list(info.winfo_children()):
                wdg.bind('<Double-Button-1>', lambda e, p=p: go(p))
            w._cards.append(p)
        if not w._cards:
            tk.Label(inner, text='No saved captains yet. F5 saves; the game also saves itself as you go.', bg='#070b16', fg=DIM,
                     font=('Segoe UI', 11)).pack(anchor='w', pady=20)
        row = tk.Frame(box, bg='#070b16')
        row.pack(fill='x', pady=(8, 0))
        tk.Button(row, text='Close', command=w.destroy, bg='#1c2440', fg=INK, relief='flat', padx=14).pack(side='right')
        return w

    def load(self, path=None):
        path = path or SAVE
        if not os.path.exists(path):
            return self._note('There is no saved captain yet.')
        try:
            self.state = game.load(path)
        except Exception as err:
            return messagebox.showerror('The Marigold Compact', 'That save would not open:\n%s' % err)
        if os.path.basename(path) in BEFORE and os.path.dirname(os.path.abspath(path)) == os.path.abspath(saves_dir()):
            os.remove(path)                                      # opened, so they are the captain again: the one in captain.json waits in their place
            keep_the_last_captain()
            game.save(self.state, SAVE)
        self._pending_roll, self._saved_landing = None, landing_key(self.state)
        self.state['Out'] = ['(Loaded. Day %d.)' % self.state['Day']]
        self.show(game.view(self.state), fresh=True)

    def _note(self, text):
        t = self.text
        t.configure(state='normal')
        t.insert('end', '(%s)\n' % text, 'dim')
        t.configure(state='disabled')
        t.see('end')

    # ------------------------------------------------------------ reader, size, fullscreen
    def toggle_reader(self):
        self.prefs['Reader'] = not self.prefs['Reader']
        speech.stop(self.job)
        self._opt_labels()
        self._save_prefs()
        if self.prefs['Reader']:
            self.read_aloud(self.view)

    def read_aloud(self, view):
        speech.stop(self.job)
        if not self.prefs['Reader']:
            return
        try:
            said = speech.spoken([l for l in view['Text'] if not l.startswith('  ') or dice.is_roll(l)])
            said += ' ' + speech.spoken_choices([o['Text'] for o in (getattr(self, '_shown_opts', None) or view['Options'])[:10]])      # W-13: the replies the keys really pick
            self.job = speech.speak(said, self.prefs.get('Voice', ''), self.prefs.get('Rate', 0))
        except Exception:
            self.job = None

    def _size(self, step):
        self.prefs['Size'] = max(9, min(26, self.prefs['Size'] + step))
        self._fonts()
        self._save_prefs()
        self.show(dict(self.view, Text=[]))

    def fullscreen(self, event=None):
        self._full(not self.prefs['Full'])

    def _full(self, on):
        self.prefs['Full'] = bool(on)
        self.root.attributes('-fullscreen', bool(on))
        self._save_prefs()

    def _load_prefs(self):
        try:
            import json
            with open(PREFS, encoding='utf-8') as h:
                self.prefs.update(json.load(h))
        except Exception:
            pass

    def _save_prefs(self):
        try:
            import json
            os.makedirs(os.path.dirname(PREFS), exist_ok=True)
            with open(PREFS, 'w', encoding='utf-8') as h:
                json.dump(self.prefs, h)
        except Exception:
            pass

    def quit(self):
        speech.stop(self.job)
        sound.stop()
        if self.state is not None:
            self.save(quiet=True)
        self.root.destroy()


def crash_note(root=None):
    """W-28: from the desktop icon a crash was silent. It is written to crash-log.txt beside the game."""
    import datetime
    import traceback
    text = traceback.format_exc()
    path = os.path.join(core.ROOT, 'crash-log.txt')
    try:
        with open(path, 'a', encoding='utf-8') as h:
            h.write('\n=== %s  The Marigold Compact %s, Python %s\n%s' % (datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S'), VERSION, sys.version.split()[0], text))
    except Exception:
        pass
    sys.stderr.write(text)
    if root is None:                                          # it never opened: say so, or the icon seems to do nothing
        try:
            messagebox.showerror('The Marigold Compact', 'The Marigold Compact could not open its window. The reason is written down in crash-log.txt, in the game\'s folder.\n\n%s' % text.strip().split('\n')[-1])
        except Exception:
            pass


def bring_saves(folder=None, old=None):
    """0.15.8: the game had another name and another folder. The first time this one starts with no captain of its own, the captains and
    settings in the old folder beside it (Starfall/saves) are copied over. Copied, never moved, and nothing that is not a save."""
    folder = folder or saves_dir()
    old = old or os.path.join(os.path.dirname(core.ROOT), 'Starfall', 'saves')
    try:
        if not os.path.isdir(old) or os.path.realpath(old) == os.path.realpath(folder) or (os.path.isdir(folder) and any(is_save_name(f) for f in os.listdir(folder))):
            return []
        have = sorted(f for f in os.listdir(old) if is_save_name(f) and os.path.isfile(os.path.join(old, f)))
        if have:
            import shutil
            os.makedirs(folder, exist_ok=True)
            for f in have + ([os.path.basename(PREFS)] if os.path.isfile(os.path.join(old, os.path.basename(PREFS))) and not os.path.exists(os.path.join(folder, os.path.basename(PREFS))) else []):
                shutil.copy2(os.path.join(old, f), os.path.join(folder, f))
        return have
    except OSError:
        return []


def main():
    bring_saves()
    try:
        root = tk.Tk()
        root.report_callback_exception = lambda *a: crash_note(root)
        App(root)
    except Exception:
        crash_note()
        raise SystemExit(1)
    root.mainloop()
