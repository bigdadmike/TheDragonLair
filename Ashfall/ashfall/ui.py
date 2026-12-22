"""ui.py - the Ashfall window (Tkinter). Rust and phosphor. Click, don't type: every choice is a full-line reply button
(the SH2 rule), every roll is shown, and F1 opens the help. The window only calls game.view()/game.command()."""
import json
import math
import os
import sys
import re
import traceback
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from . import sky, art, barter, battle, form, glossary, pixel, chargen, dice, fight, game, mapview, puzzle, rng, rules, saves, sound, speech, wear
from . import tutorial
from . import settings as settings_mod

TITLE = 'ASHFALL'
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SAVES = os.path.join(ROOT, 'saves')
SETTINGS = os.path.join(ROOT, 'settings.json')
DEFAULTS = settings_mod.DEFAULTS
SOUNDS = os.path.join(ROOT, 'data', 'sound')


def load_settings():
    return settings_mod.load(SETTINGS)


def save_settings(st):
    settings_mod.save(SETTINGS, st)


class Tip:
    """A small tooltip under the mouse (what a ribbon plate does)."""
    def __init__(self, widget, text):
        self.w, self.text, self.top = widget, text, None
        widget.bind('<Enter>', self.show, add='+')
        widget.bind('<Leave>', self.hide, add='+')

    def show(self, _=None):
        if self.top or not self.text:
            return
        x, y = self.w.winfo_rootx() + 10, self.w.winfo_rooty() + self.w.winfo_height() + 4
        self.top = tk.Toplevel(self.w)
        self.top.wm_overrideredirect(True)
        self.top.wm_geometry('+%d+%d' % (x, y))
        tk.Label(self.top, text=self.text, bg='#f3e6c4', fg='#231c15', font=('Segoe UI', 9), padx=6, pady=3, justify='left', wraplength=320).pack()

    def hide(self, _=None):
        if self.top:
            self.top.destroy()
            self.top = None
C = {'bg': '#17130f', 'panel': '#231c15', 'panel2': '#2d241b', 'line': '#4a3a2a', 'text': '#eadfc6', 'dim': '#a8987c',
     'rust': '#c9602f', 'rust2': '#e07b45', 'green': '#9fdc6a', 'amber': '#e6ad4f', 'cyan': '#7cc8d8', 'red': '#e05a4a', 'btn': '#352a1f', 'btnhi': '#4a3826'}
F = ('Segoe UI', 11)
FB = ('Segoe UI', 11, 'bold')
FH = ('Georgia', 15, 'bold')
FT = ('Georgia', 40, 'bold')
FM = ('Consolas', 10)


def ctext():
    try:
        with open(os.path.join(ROOT, 'data', 'chargen_text.json'), encoding='utf-8') as h:
            return json.load(h)
    except (OSError, ValueError):
        return {'Cards': {}, 'Steps': {}}


class App:
    def __init__(self, root):
        self._watchdog(root)
        self.root = root
        root.title('Ashfall')
        root.configure(bg=C['bg'])
        # fit the screen, then open maximised (F11 or Alt+Enter: true full screen)
        sw, sh = root.winfo_screenwidth(), root.winfo_screenheight()
        root.geometry('%dx%d' % (min(1500, max(1000, sw - 40)), min(900, max(640, sh - 90))))
        root.minsize(min(1000, sw - 40), min(640, sh - 90))
        try:
            root.state('zoomed')
        except tk.TclError:
            try:
                root.attributes('-zoomed', True)
            except tk.TclError:
                pass
        self.state = None
        self.settings = load_settings()
        sound.STYLE = 'chip' if self.settings.get('SoundStyle') == 'chip' else 'soft'     # 1.9.48
        dice.SHOW = bool(self.settings.get('Dice', True))
        if self.settings.get('FullScreen'):
            try:
                root.attributes('-fullscreen', True)
            except tk.TclError:
                pass
        self.bot_job = None
        self.flash = set()
        self.typing = None
        self.places = None
        self.picks = []
        self.voice = None
        self.last_said = ''
        self.tab = 'GAME'
        self.saved_at = ''
        self._menu()
        root.bind('<F1>', lambda e: self.help())
        root.bind('<F11>', lambda e: self.toggle_fullscreen())
        root.bind('<Alt-Return>', lambda e: self.toggle_fullscreen())
        root.bind('<Escape>', lambda e: self.hush())
        root.bind('<Control-r>', lambda e: self.toggle_reader())
        root.bind('<F6>', lambda e: self.read_again())
        root.bind('<Control-equal>', lambda e: self.text_size(1))
        root.bind('<Control-plus>', lambda e: self.text_size(1))
        root.bind('<Control-minus>', lambda e: self.text_size(-1))
        root.bind('<F5>', lambda e: self.quick_save())
        root.bind('<Control-comma>', self.settings_window)
        root.protocol('WM_DELETE_WINDOW', self.quit)
        self.ribbon = tk.Frame(root, bg=C['panel2'])
        self.ribbon.pack(fill='x')
        self.status = tk.Frame(root, bg=C['panel2'])
        self.status.pack(side='bottom', fill='x')
        self.status_l = tk.Label(self.status, text='', font=('Segoe UI', 10), fg=C['dim'], bg=C['panel2'], anchor='w', padx=10, pady=3)
        self.status_l.pack(side='left', fill='x', expand=True)
        self.status_r = tk.Label(self.status, text='', font=('Segoe UI', 10), fg=C['dim'], bg=C['panel2'], anchor='e', padx=10, pady=3)
        self.status_r.pack(side='right')
        self.body = tk.Frame(root, bg=C['bg'])
        self.body.pack(fill='both', expand=True)
        self.draw_ribbon()
        self.title_screen()

    # ------------------------------------------------------------ ribbon, status bar, reader, view
    def ribbon_groups(self):
        """The ribbon: one tab per menu, big plates for the things you do most. (label, command, tip, enabled?)"""
        ingame = self.state is not None
        story = ingame and game.mode(self.state) == 'story'
        cont = self.shelf().any()
        reader_on = self.settings.get('Reader')
        return [
            ('GAME', [('New game', self.title_screen, 'Start a new wanderer.', True),
                      ('Continue', self.continue_game, 'Go on from your newest save.', cont),
                      ('Save', self.save, 'Save your game (Ctrl+S).', ingame),
                      ('Quick save', self.quick_save, 'Save to the quick slot (F5).', ingame),
                      ('Load', self.load, 'Load a saved game.', True),
                      ('Settings', self.settings_window, 'Every setting in one place: game, display, sound, reader (Ctrl+,).', True),
                      ('Quit', self.quit, 'Save and quit.', True)]),
            ('CHARACTER', [('Sheet', lambda: self.sheet(0), 'Your character sheet: abilities, skills, mutations.', ingame),
                           ('Gear', self.gear, 'Use, wear and give gear (Ctrl+G).', story),
                           ('Companions', self.companions, 'Your party and the roster (Ctrl+P).', ingame),
                           ('Short rest', self.short_rest_window, 'Catch your breath: half your HP back, powers restored.', story),
                           ('Long rest', lambda: self.do('rest long'), 'Sleep: a day passes.', story)]),
            ('WORLD', [('Map', self.world_map, 'The world map (Ctrl+M).', ingame),
                       ('Quests', self.quest_log, 'Open and finished quests, odd jobs and adventures (Ctrl+J).', ingame),
                       ('Field guide', self.field_guide, 'Every creature you have met (Ctrl+F).', ingame),
                       ('Sky', self.sky_window, 'The season, the weather and what it does.', ingame),
                       ('Story so far', self.story_so_far, 'Everything that has happened, to scroll and search.', ingame)]),
            ('READER', [('Reader: %s' % ('ON' if reader_on else 'OFF'), self.toggle_reader, 'Read the story aloud (Ctrl+R).', True),
                        ('Read again', self.read_again, 'Read the last part again (F6).', True),
                        ('Stop', self.hush, 'Stop reading (Esc).', True),
                        ('Choices: %s' % ('read' if self.settings.get('ReadChoices') else 'quiet'), self.toggle_read_choices, 'Read your replies aloud after the scene.', True),
                        ('Rolls: %s' % ('read' if self.settings.get('ReadRolls') else 'quiet'), self.toggle_read_rolls, 'Read dice rolls aloud too.', True),
                        ('Speed: %s' % speech.speed_name(self.settings.get('Speed', 0)), self.cycle_speed, 'How fast the reader speaks.', True),
                        ('Voice', self.pick_voice, 'Choose the reader\'s voice.', True),
                        ('Settings', self.settings_window, 'Voice, speed, volume and when to ask (Ctrl+,).', True)]),
            ('VIEW', [('Text +', lambda: self.text_size(1), 'Bigger story text (Ctrl +).', True),
                      ('Text -', lambda: self.text_size(-1), 'Smaller story text (Ctrl -).', True),
                      ('Full screen', self.toggle_fullscreen, 'Full screen on and off (F11, Alt+Enter).', True),
                      ('Dice: %s' % ('shown' if dice.SHOW else 'hidden'), self.toggle_dice, 'Show or hide every die roll.', True),
                      ('Tips: %s' % ('on' if self.settings.get('Tutor', True) else 'off'), self.toggle_tips, 'Tutorial tips as you play.', True),
                      ('Type-out: %s' % ('on' if self.settings.get('TypeOut', True) else 'off'), self.toggle_typeout, 'Big moments type themselves out. Any key or click finishes the line.', True)]),
            ('SOUND', [
                       ('All sound: %s' % ('on' if self.settings.get('Sound', True) else 'OFF'), self.toggle_sound, 'Every sound in the game on or off (Ctrl+Shift+M): effects, ambience and music.', True),
                       ('Effects: %s' % ('on' if self.settings.get('Effects', True) else 'off'), self.toggle_effects, 'Dice, blows, the Geiger counter and the rest.', True),
                       ('Ambience: %s' % (('%d%%' % int(self.settings.get('Ambience', 50))) if int(self.settings.get('Ambience', 50)) else 'off'), self.cycle_ambience, 'Wind on the road, rain, the town, the deep places: off, 30, 50, 70 or 100% of your system volume.', True),
                       ('Music: %s' % (('%d%%' % int(self.settings.get('Music', 30))) if int(self.settings.get('Music', 30)) else 'off'), self.cycle_music, 'The tunes for each place and for fights: off, 30, 50, 70 or 100% of your system volume.', True),
                       ('Music off' if int(self.settings.get('Music', 30)) else 'Music on', self.toggle_music, 'Music off in one click (Ctrl+Shift+U); click again for the level it had.', True),
                       ('Style: %s' % ('chip' if self.settings.get('SoundStyle') == 'chip' else 'soft'), self.toggle_style, 'Soft (the new, smoother sound) or chip (the first, 8-bit one): try both.', True),
                       ('Settings', self.settings_window, 'Every sound setting in one place (Ctrl+,).', True)]),
            ('HELP', [('Help', self.help, 'The manual (F1).', True),
                      ('Start here', lambda: self.help('00_start-here.md'), 'New to Ashfall? Start here.', True),
                      ('Keys', self.keys_window, 'Every keyboard shortcut.', True),
                      ('About', self.about, 'Who made this.', True)]),
        ]

    def draw_ribbon(self):
        for w in self.ribbon.winfo_children():
            w.destroy()
        groups = self.ribbon_groups()
        tabs = tk.Frame(self.ribbon, bg=C['panel2'])
        tabs.pack(fill='x', padx=8, pady=(4, 0))
        for name, _ in groups:
            on = name == self.tab
            b = tk.Label(tabs, text=name, font=('Segoe UI', 9, 'bold'), fg=C['amber'] if on else C['dim'], bg=C['panel'] if on else C['panel2'], padx=14, pady=3, cursor='hand2')
            b.pack(side='left', padx=(0, 2))
            b.bind('<Button-1>', lambda e, n=name: self.set_tab(n))
        plates = tk.Frame(self.ribbon, bg=C['panel'])
        plates.pack(fill='x', padx=8, pady=(0, 6))
        for label, cmd, tip, ok in dict(groups)[self.tab]:
            ico = pixel.ribbon_icon(label) if self.settings.get('Pictures', True) else None      # 1.9.46: a mark on every button
            b = tk.Button(plates, text=label, command=cmd, bg=C['btn'], fg=C['text'] if ok else C['line'], activebackground=C['btnhi'], activeforeground=C['text'],
                          relief='flat', bd=0, font=('Segoe UI', 10, 'bold'), padx=12 if ico else 14, pady=8, cursor='hand2' if ok else 'arrow', state='normal' if ok else 'disabled',
                          disabledforeground=C['line'], **({'image': ico, 'compound': 'left'} if ico else {}))
            b.pack(side='left', padx=4, pady=6)
            Tip(b, tip)
        tk.Label(plates, text='F1 help   Ctrl+R reader   F11 full screen', font=('Segoe UI', 9), fg=C['dim'], bg=C['panel']).pack(side='right', padx=10)

    def set_tab(self, name):
        self.tab = name
        self.draw_ribbon()

    def update_status(self):
        st = self.state
        if not st:
            self.status_l.config(text='Ashfall   F1 for help.')
            self.status_r.config(text='Reader %s' % ('on' if self.settings.get('Reader') else 'off'))
            return
        where = game.view(st)['Title'] if st.get('Module') else ''
        w = sky.WEATHER.get((st.get('Sky') or {}).get('Kind'), {})
        party = '  '.join('%s %d/%d' % (c['Name'], c['Hp']['cur'], c['Hp']['max']) for c in st['Party'] if not c.get('Dead'))
        scrap = sum(c['Inventory'].get('Scrap', 0) for c in st['Party'])
        water = sum(c['Inventory'].get('Water', 0) for c in st['Party'])
        bits = [where, 'Day %d' % st['Day'], sky.season(st['Day'])[1][0].upper() + sky.season(st['Day'])[1][1:], w.get('Name', ''), party, 'Scrap %d' % scrap, 'Water %d' % water]
        if st.get('Notoriety'):
            bits.append('Notoriety %d' % st['Notoriety'])
        if st.get('Module'):
            from . import bill                        # the week's bill, from day 1 (Gandor G5 section 1)
            bits.append(bill.status(st) + ('  HUNGRY' if any(c.get('Hungry') for c in st['Party']) else ''))
        self.status_l.config(text='   |   '.join(b for b in bits if b))
        self.status_r.config(text='%sReader %s' % (('Saved %s   ' % self.saved_at) if self.saved_at else '', 'on' if self.settings.get('Reader') else 'off'))

    def save_settings(self):
        save_settings(self.settings)

    def toggle_reader(self):
        self.settings['Reader'] = not self.settings.get('Reader')
        if not self.settings['Reader']:
            self.hush()
        self.save_settings()
        self.draw_ribbon()
        self.update_status()

    def toggle_read_choices(self):
        self.settings['ReadChoices'] = not self.settings.get('ReadChoices')
        self.save_settings()
        self.draw_ribbon()

    def toggle_read_rolls(self):
        self.settings['ReadRolls'] = not self.settings.get('ReadRolls')
        self.save_settings()
        self.draw_ribbon()

    def cycle_speed(self):
        names = [v for _, v in speech.SPEEDS]
        cur = min(range(len(names)), key=lambda i: abs(names[i] - int(self.settings.get('Speed', 0))))
        self.settings['Speed'] = names[(cur + 1) % len(names)]
        self.save_settings()
        self.draw_ribbon()
        self.say('This is how fast I read now.')

    def pick_voice(self):
        w = tk.Toplevel(self.root, bg=C['bg'])
        w.title('The reader\'s voice')
        w.geometry('520x560')
        self.label(w, 'Pick a voice. Piper voices sound most natural.', FB, C['amber']).pack(anchor='w', padx=14, pady=10)
        box = tk.Frame(w, bg=C['bg'])
        box.pack(fill='both', expand=True, padx=14)
        def choose(v):
            self.apply_setting('Voice', v)
            self.say('Hello. I will read the story to you.')
        for shown, v in self.voice_choices():
            self.button(box, shown, lambda v=v: choose(v), wide=True).pack(fill='x', pady=2)
        self.more_voices_row(w)

        def more():
            for v in speech.windows_voices():
                self.root.after(0, lambda v=v: self.button(box, v, lambda v=v: choose(v), wide=True).pack(fill='x', pady=2))
        import threading
        threading.Thread(target=more, daemon=True).start()
        self.button(w, 'Close', w.destroy).pack(pady=8)

    def say(self, text):
        self.hush()
        if text:
            self.last_said = text
            self.voice = speech.speak(text, self.settings.get('Voice', ''), int(self.settings.get('Speed', 0)), int(self.settings.get('VoiceVolume', 100)))

    def hush(self):
        speech.stop(self.voice)
        self.voice = None

    def read_again(self):
        if self.last_said:
            self.say(self.last_said)

    def read_lines(self, lines):
        if not self.settings.get('Reader'):
            return
        keep = [l for l in lines if l is not None and (self.settings.get('ReadRolls') or not dice.is_roll(l))]
        text = speech.spoken(keep)
        if self.settings.get('ReadChoices') and self.state:
            opts = [l for l, c in game.view(self.state)['Options'] if c != 'bot'][:9]
            if opts and game.mode(self.state) == 'story':
                text = (text + '\n' if text else '') + speech.spoken_choices(opts)
        if text.strip():
            self.say(text)

    def toggle_fullscreen(self):
        on = not bool(self.root.attributes('-fullscreen'))
        self.root.attributes('-fullscreen', on)
        self.settings['FullScreen'] = on
        self.save_settings()

    def toggle_dice(self):
        dice.SHOW = not dice.SHOW
        self.settings['Dice'] = dice.SHOW
        self.v_dice.set(dice.SHOW)
        self.save_settings()
        self.draw_ribbon()

    def toggle_tips(self):
        self.settings['Tutor'] = not self.settings.get('Tutor', True)
        self.v_tutor.set(self.settings['Tutor'])
        if self.state:
            self.state['Tutor'] = self.settings['Tutor']
        self.save_settings()
        self.draw_ribbon()

    def text_size(self, d):
        self.settings['TextSize'] = max(9, min(22, int(self.settings.get('TextSize', 12)) + d))
        self.save_settings()
        if getattr(self, 'log', None) is not None and self.log.winfo_exists():
            self.log.config(font=('Georgia', self.settings['TextSize']))
            self.render()

    def quick_save(self):
        if not self.state:
            return
        if self.keep('quick'):
            self.saved_at = 'Day %d (quick)' % self.state['Day']
            self.show(['-- Quick saved.'])
            self.update_status()

    # 1.9.66 (GEM-506): every wanderer has saves of their own (saves.py)
    def shelf(self):
        if getattr(self, '_shelf', None) is None or self._shelf.folder != SAVES:
            self._shelf = saves.Shelf(SAVES)
        return self._shelf

    def keep(self, kind, quiet=False):
        """Write one of this wanderer's three saves. True when it is written; if not, the player is told why."""
        try:
            self.shelf().keep(self.state, kind)
            self._save_failed = False
            return True
        except saves.SaveRefused as no:
            if not (quiet and getattr(self, '_save_failed', False)):     # the game's own saves say it once, not on every move
                messagebox.showwarning('Not saved', str(no), parent=self.root)
            self._save_failed = True
            return False

    def leave_game(self, question):
        """Before a running game is put away: save it. If that fails, the player decides. True: go ahead."""
        if not self.state or self.autosave():
            return True
        return messagebox.askyesno('Not saved', '%s could not be saved.\n\n%s' % (self.state['Party'][0]['Name'], question), icon='warning', default='no', parent=self.root)

    def continue_game(self):
        if not self.leave_game('Go on from the newest save anyway?'):
            return
        try:
            st, info = self.shelf().carry_on()
        except saves.SaveRefused as no:
            messagebox.showwarning('No save opened', str(no), parent=self.root)
            return
        self.play_on(st, info.why)

    def quit(self):
        if not self.leave_game('Quit anyway?'):
            return
        self.hush()
        sound.stop()
        self.root.destroy()

    def sky_window(self, *_):
        if not self.state:
            return
        st = self.state
        w = tk.Toplevel(self.root, bg=C['bg'])
        w.title('The sky')
        w.geometry('620x520')
        t = tk.Text(w, bg=C['panel'], fg=C['text'], font=('Georgia', 12), wrap='word', bd=0, padx=16, pady=12)
        t.pack(fill='both', expand=True)
        si, sname, stext, left = sky.season(st['Day'])
        kind = (st.get('Sky') or {}).get('Kind')
        wx = sky.WEATHER.get(kind, {})
        t.insert('end', 'Day %d. %s, %d days left.\n' % (st['Day'], sname[0].upper() + sname[1:], left), 'h')
        t.insert('end', stext + '\n\n')
        if wx:
            t.insert('end', 'Today: %s\n' % wx['Name'], 'h')
            t.insert('end', wx['Text'] + '\n')
            eff = []
            for k, words in (('Water', 'water each a day'), ('Speed', 'days gained (+) or lost (-)'), ('Nav', 'Survival DC to keep your way'), ('Harm', 'damage (shelter halves it)'),
                             ('Cold', 'CON save DC against the cold'), ('Glow', 'Glow exposure'), ('Spot', 'to your watch'), ('Enc', 'to encounter odds'), ('Forage', 'to forage DCs')):
                if wx.get(k):
                    eff.append('%s: %s' % (words, wx[k]))
            t.insert('end', ('\n'.join(eff) if eff else 'No special effects.') + '\n\n')
        if (st.get('Sky') or {}).get('Next'):
            t.insert('end', 'Tomorrow (you read the sky): %s\n' % sky.WEATHER[st['Sky']['Next']]['Name'], 'h')
        t.insert('end', '\nThe seasons: the Thaw, High Sun, the Ashfall, the Long Dark (30 days each). Help page 16 tells the rest.')
        t.tag_config('h', font=FB, foreground=C['amber'])
        t.config(state='disabled')
        self.button(w, 'Close', w.destroy).pack(pady=8)

    def story_so_far(self, *_):
        if not self.state:
            return
        w = tk.Toplevel(self.root, bg=C['bg'])
        w.title('The story so far')
        w.geometry('900x700')
        top = tk.Frame(w, bg=C['bg'])
        top.pack(fill='x', padx=10, pady=6)
        q = tk.StringVar()
        tk.Entry(top, textvariable=q, font=F, bg=C['panel2'], fg=C['text'], insertbackground=C['text']).pack(side='left', fill='x', expand=True)
        t = tk.Text(w, bg=C['panel'], fg=C['text'], font=('Georgia', 11), wrap='word', bd=0, padx=14, pady=10)
        sb = tk.Scrollbar(w, command=t.yview)
        t.config(yscrollcommand=sb.set)
        sb.pack(side='right', fill='y')
        t.pack(fill='both', expand=True)
        for l in self.state.get('Log', []):
            if l is not None:
                t.insert('end', l + '\n')
        t.tag_config('hit', background=C['rust'])

        def find(*_):
            t.tag_remove('hit', '1.0', 'end')
            s = q.get().strip()
            if not s:
                return
            idx, first = '1.0', None
            while True:
                idx = t.search(s, idx, nocase=True, stopindex='end')
                if not idx:
                    break
                end = '%s+%dc' % (idx, len(s))
                t.tag_add('hit', idx, end)
                first = first or idx
                idx = end
            if first:
                t.see(first)
        self.button(top, 'Find', find).pack(side='left', padx=6)
        q.trace_add('write', lambda *a: find())
        t.see('end')
        t.config(state='disabled')

    def keys_window(self, *_):
        w = tk.Toplevel(self.root, bg=C['bg'])
        w.title('Keys')
        w.geometry('520x580')
        keys = [('1 - 9', 'Pick a reply'), ('F1', 'Help'), ('F5', 'Quick save'), ('Ctrl+S', 'Save'), ('F6', 'Read the last part again'), ('Ctrl+R', 'Reader on/off'),
                ('Esc', 'Stop reading'), ('F11 / Alt+Enter', 'Full screen'), ('Ctrl + / Ctrl -', 'Bigger / smaller text'), ('Ctrl+G', 'Gear'), ('Ctrl+M', 'World map'),
                ('Ctrl+J', 'Quest log'), ('Ctrl+F', 'Field guide'), ('Ctrl+P', 'Companions'), ('Ctrl+Shift+M', 'All sound on/off'), ('Ctrl+Shift+U', 'Music off/on')]
        for k, v in keys:
            row = tk.Frame(w, bg=C['bg'])
            row.pack(fill='x', padx=16, pady=2)
            self.label(row, k, FB, C['amber'], width=18).pack(side='left')
            self.label(row, v).pack(side='left')
        self.button(w, 'Close', w.destroy).pack(pady=12)

    def about(self, *_):
        messagebox.showinfo('About Ashfall', 'ASHFALL\n\nDesign and direction: Michael Knight, Knight Infotech Studios / Simulacrum Studios.\n'
                            'Story, quests, help and tips: Scribe.  Engine and rules: Doc.\n\nBuilt on what we learned making Split Horizon. Every name, place and creature is our own.')

    # ------------------------------------------------------------ chrome
    def _menu(self):
        m = tk.Menu(self.root)
        g = tk.Menu(m, tearoff=0)
        g.add_command(label='New game', command=self.title_screen)
        g.add_command(label='Save', command=self.save, accelerator='Ctrl+S')
        g.add_command(label='Load...', command=self.load)
        g.add_separator()
        g.add_command(label='Quit', command=self.root.destroy)
        g.entryconfigure(4, command=self.quit)
        g.insert_command(1, label='Continue (your newest save)', command=self.continue_game)
        g.insert_command(4, label='Quick save', command=self.quick_save, accelerator='F5')
        g.config(postcommand=lambda: self.set_tab('GAME'))
        m.add_cascade(label='Game', menu=g)
        c = tk.Menu(m, tearoff=0)
        c.add_command(label='Character sheet', command=lambda: self.sheet(0))
        c.add_command(label='Rest (short)', command=self.short_rest_window)
        c.add_command(label='World map', command=self.world_map, accelerator='Ctrl+M')
        c.add_command(label='Quest log', command=self.quest_log, accelerator='Ctrl+J')
        c.add_command(label='Field guide', command=self.field_guide, accelerator='Ctrl+F')
        c.add_command(label='Companions', command=self.companions, accelerator='Ctrl+P')
        c.config(postcommand=lambda: self.set_tab('CHARACTER'))
        m.add_cascade(label='Character', menu=c)
        wm = tk.Menu(m, tearoff=0, postcommand=lambda: self.set_tab('WORLD'))
        wm.add_command(label='World map', command=self.world_map, accelerator='Ctrl+M')
        wm.add_command(label='Quest log', command=self.quest_log, accelerator='Ctrl+J')
        wm.add_command(label='Field guide', command=self.field_guide, accelerator='Ctrl+F')
        wm.add_command(label='The sky', command=self.sky_window)
        wm.add_command(label='The story so far', command=self.story_so_far)
        m.add_cascade(label='World', menu=wm)
        rm = tk.Menu(m, tearoff=0, postcommand=lambda: self.set_tab('READER'))
        rm.add_command(label='Reader on / off', command=self.toggle_reader, accelerator='Ctrl+R')
        rm.add_command(label='Read again', command=self.read_again, accelerator='F6')
        rm.add_command(label='Stop reading', command=self.hush, accelerator='Esc')
        rm.add_command(label='Read the choices on / off', command=self.toggle_read_choices)
        rm.add_command(label='Read the dice rolls on / off', command=self.toggle_read_rolls)
        rm.add_command(label='Reading speed', command=self.cycle_speed)
        rm.add_command(label='Voice...', command=self.pick_voice)
        m.add_cascade(label='Reader', menu=rm)
        vm = tk.Menu(m, tearoff=0, postcommand=lambda: self.set_tab('VIEW'))
        vm.add_command(label='Bigger text', command=lambda: self.text_size(1), accelerator='Ctrl +')
        vm.add_command(label='Smaller text', command=lambda: self.text_size(-1), accelerator='Ctrl -')
        vm.add_command(label='Full screen', command=self.toggle_fullscreen, accelerator='F11')
        m.add_cascade(label='View', menu=vm)
        s = tk.Menu(m, tearoff=0)
        s.add_command(label='All settings...', command=self.settings_window, accelerator='Ctrl+,')
        s.add_separator()
        self.v_diff = tk.StringVar(value=self.settings.get('Difficulty', 'normal'))
        for d in ('easy', 'normal', 'hard', 'master'):
            s.add_radiobutton(label='Difficulty: ' + d.title(), variable=self.v_diff, value=d, command=self._set_diff)
        s.add_separator()
        self.v_tutor = tk.BooleanVar(value=self.settings.get('Tutor', True))
        s.add_checkbutton(label='Tutorial tips', variable=self.v_tutor, command=self._set_tutor)
        self.v_dice = tk.BooleanVar(value=self.settings.get('Dice', True))
        s.add_checkbutton(label='Show dice rolls', variable=self.v_dice, command=self._set_dice)
        s.add_separator()
        self.v_sound = tk.BooleanVar(value=self.settings.get('Sound', True))
        s.add_checkbutton(label='All sound (effects, ambience, music)', variable=self.v_sound, command=self.toggle_sound, accelerator='Ctrl+Shift+M')
        self.v_effects = tk.BooleanVar(value=self.settings.get('Effects', True))
        s.add_checkbutton(label='Sound effects', variable=self.v_effects, command=self.toggle_effects)
        self.v_amb = tk.IntVar(value=int(self.settings.get('Ambience', 50)))
        for vol in settings_mod.LEVELS:
            s.add_radiobutton(label='Ambience: %s' % ('off' if not vol else '%d%% of system volume' % vol), variable=self.v_amb, value=vol,
                              command=lambda v=vol: self.set_ambience(v))
        s.add_separator()
        self.v_mus = tk.IntVar(value=int(self.settings.get('Music', 30)))
        for vol in settings_mod.LEVELS:
            s.add_radiobutton(label='Music: %s' % ('off' if not vol else '%d%% of system volume' % vol), variable=self.v_mus, value=vol,
                              command=lambda v=vol: self.set_music(v), accelerator='Ctrl+Shift+U' if not vol else '')
        m.add_cascade(label='Settings', menu=s)
        h = tk.Menu(m, tearoff=0)
        h.add_command(label='Help topics', command=self.help, accelerator='F1')
        h.add_command(label='Start here', command=lambda: self.help('00_start-here.md'))
        h.add_command(label='Making a character', command=lambda: self.help('01_making-a-character.md'))
        h.add_command(label='Keys', command=self.keys_window)
        h.add_command(label='About', command=self.about)
        h.config(postcommand=lambda: self.set_tab('HELP'))
        m.add_cascade(label='Help', menu=h)
        self.root.config(menu=m)
        self.root.bind('<Control-s>', lambda e: self.save())
        self.root.bind('<Control-g>', self.gear)
        self.root.bind('<Control-m>', self.world_map)
        self.root.bind('<Control-M>', self.toggle_sound)
        self.root.bind('<Control-U>', self.toggle_music)        # 1.9.46: Ctrl+Shift+U, music off and on
        self.root.bind('<Control-j>', self.quest_log)
        self.root.bind('<Control-f>', self.field_guide)
        self.root.bind('<Control-p>', self.companions)

    def _set_diff(self):
        self.settings['Difficulty'] = self.v_diff.get()
        self.save_settings()
        if self.state:
            self.state['Difficulty'] = self.v_diff.get()
            self.render()

    def _set_tutor(self):
        self.settings['Tutor'] = self.v_tutor.get()
        self.save_settings()
        if self.state:
            self.state['Tutor'] = self.v_tutor.get()

    def _set_dice(self):
        dice.SHOW = self.v_dice.get()
        self.settings['Dice'] = dice.SHOW
        self.save_settings()

    def clear(self):
        if self.bot_job:
            self.root.after_cancel(self.bot_job)
            self.bot_job = None
        for w in self.body.winfo_children():
            w.destroy()

    def button(self, parent, text, cmd, wide=False, accent=False, **kw):
        b = tk.Button(parent, text=text, command=cmd, bg=C['rust'] if accent else C['btn'], fg=C['text'], activebackground=C['rust2'] if accent else C['btnhi'],
                      activeforeground=C['text'], relief='flat', bd=0, font=FB if accent else F, padx=12, pady=6, anchor='w' if wide else 'center',
                      justify='left', cursor='hand2', wraplength=kw.pop('wrap', 0) or 0, **kw)
        return b

    def label(self, parent, text, font=F, fg=None, **kw):
        return tk.Label(parent, text=text, font=font, fg=fg or C['text'], bg=kw.pop('bg', parent['bg']), justify='left', anchor='w', **kw)

    # ------------------------------------------------------------ title
    def title_screen(self):
        if not self.leave_game('Leave this game anyway?'):
            return
        self.clear()
        self.state = None
        sound.stop()
        f = tk.Frame(self.body, bg=C['bg'])
        f.place(relx=0.5, rely=0.45, anchor='center')
        self.title_art(f)
        self.label(f, TITLE, FT, C['rust2']).pack()
        self.label(f, 'a d20 tale of the fallen world', ('Georgia', 14, 'italic'), C['dim']).pack(pady=(0, 30))
        last = self.shelf().newest()
        if last:
            self.button(f, 'Continue: %s' % last.label, self.continue_game, accent=True, width=max(44, min(70, int(len(last.label) * 0.75) + 10))).pack(pady=5)
        for t, cmd, acc in (('New character', lambda: self.welcome(self.wizard), not last), ('Quick play (pick a ready-made wanderer for any role)', lambda: self.welcome(self.quick_start), False),
                            ('Load a saved game', self.load, False), ('Settings', self.settings_window, False), ('Help: start here', lambda: self.help('00_start-here.md'), False),
                            ('Quit', self.quit, False)):
            self.button(f, t, cmd, accent=acc, width=44).pack(pady=5)
        self.label(f, 'F1 opens help at any time.   Settings (Ctrl+,) holds every setting.   Ctrl+R turns the reader on and off.', F, C['dim']).pack(pady=(30, 0))
        self.tab = 'GAME'
        self.draw_ribbon()
        self.update_status()
        if not getattr(self, '_title_cut', False):          # 1.9.58: Dexter's cut scenes (owner 15:00 "Ashfall needs the same treatment")
            self._title_cut = True
            self.root.after(300, lambda: self.play_cut(['title']))

    # ------------------------------------------------------------ cut scenes (1.9.58; Starfall's sister, SF-30's engine)
    CUT_POINTS = (('vault', lambda st, snap: st.get('Module') == 'tut' and st.get('Scene') == 'door-open'),
                  ('road', lambda st, snap: snap.get('Road')),
                  ('glow', lambda st, snap: st.get('Module') == 'ember' and str(st.get('Scene', '')).startswith('hills')),
                  ('deep', lambda st, snap: snap.get('Deep')),
                  ('lamp', lambda st, snap: st.get('Module') == 'hollow' and st.get('Scene') == 'tavern'))

    def cut_points(self, st):
        """Each scene once a character, the first time its moment comes."""
        seen = st.setdefault('CutsSeen', [])
        snap = sound.snapshot(st)
        new = [n for n, when in self.CUT_POINTS if n not in seen and when(st, snap)]
        if new:
            seen.extend(new)
            self.root.after(60, lambda: self.play_cut(new))

    def play_cut(self, names):
        """Dexter's ANSI cut scenes over the whole window; a click or any key skips one."""
        if not (self.settings.get('Cuts', True) and self.settings.get('Pictures', True)) or getattr(self, '_cut', None):
            return
        try:
            from . import cutscene
            holder = tk.Frame(self.root, bg='#020308')
            holder.place(relx=0, rely=0, relwidth=1, relheight=1)
            self._cut = holder

            def done():
                self._cut = None
                holder.destroy()
            c = cutscene.CutScene(holder, names, on_done=done)
            c.place(relx=0.5, rely=0.5, anchor='center')
            holder.bind('<Button-1>', c.skip)
            c.focus_set()
        except Exception:
            self._cut = None
            try:
                holder.destroy()
            except Exception:
                pass

    def title_art(self, parent):
        """A ruined skyline under the Glow, with ash falling. Drawn, so there is nothing to ship."""
        import random as _r
        w, h = 640, 210
        cv = tk.Canvas(parent, width=w, height=h, bg=C['bg'], highlightthickness=0)
        cv.pack(pady=(0, 6))
        rr = _r.Random(7)
        cx, cy = w // 2, 150
        for i, col in enumerate(('#1f2a1a', '#24331d', '#2b3f20', '#345026', '#41662d', '#5a8a38')):
            r = 110 - i * 15
            cv.create_oval(cx - r, cy - r, cx + r, cy + r, fill=col, outline='')
        core = cv.create_oval(cx - 26, cy - 26, cx + 26, cy + 26, fill='#9fd46a', outline='')
        x = 0
        while x < w:
            bw = rr.randint(18, 46)
            bh = rr.randint(30, 120)
            top = h - bh
            pts = [x, h, x, top]
            if rr.random() < 0.6:
                for _ in range(rr.randint(1, 3)):
                    pts += [x + rr.randint(2, bw - 2), top + rr.randint(-10, 18)]
            pts += [x + bw, top + rr.randint(0, 20), x + bw, h]
            cv.create_polygon(pts, fill='#0f0c0a', outline='#2a211b')
            for _ in range(rr.randint(0, 3)):
                wx, wy = x + rr.randint(3, max(4, bw - 6)), rr.randint(top + 8, h - 8)
                cv.create_rectangle(wx, wy, wx + 3, wy + 4, fill='#c9a25a' if rr.random() < 0.3 else '#1a1410', outline='')
            x += bw + rr.randint(0, 6)
        cv.create_rectangle(0, h - 4, w, h, fill='#0f0c0a', outline='')
        ash = []
        for _ in range(90):
            ax, ay = rr.randint(0, w), rr.randint(0, h - 20)
            ash.append([cv.create_oval(ax, ay, ax + 2, ay + 2, fill=rr.choice(('#6d6257', '#8a7d70', '#4f463e')), outline=''), rr.uniform(0.3, 1.1), rr.uniform(-0.3, 0.3)])
        # 1.9.27: the five wanderers of Quick play walk the skyline, Phantasy Star style, and the ash really falls
        walkers = []
        for i, p in enumerate(chargen.PREMADES):
            o = p['Origin']
            img = pixel.image('machine' if o == 'machine' else 'people', 'hero', pixel.HERO_TINTS.get(p['Role'], '#8a6a4a'), zoom=2)
            walkers.append([cv.create_image(40 + i * 30, h - 4, image=img, anchor='s'), img])
        cv._walkers = walkers

        def tick(k=0):
            if not cv.winfo_exists():
                return
            for a in ash:
                cv.move(a[0], a[2], a[1])
                x0, y0, _, _ = cv.coords(a[0])
                if y0 > h - 6:
                    cv.move(a[0], 0, -(h - 10))
                if x0 < 0 or x0 > w:
                    cv.move(a[0], -w if x0 > w else w, 0)
            for i, wk in enumerate(walkers):
                cv.move(wk[0], 1, (-1 if (k // 3 + i) % 2 else 1))
                x, _ = cv.coords(wk[0])
                if x > w + 40:
                    cv.move(wk[0], -(w + 40 + 5 * 30), 0)
            r = 26 + 4 * math.sin(k / 9.0)                  # the Glow breathes
            cv.coords(core, cx - r, cy - r, cx + r, cy + r)
            g = int(200 + 30 * math.sin(k / 9.0))
            cv.itemconfig(core, fill='#%02x%02x%02x' % (g - 60, g + 12, 90))
            self.root.after(70, lambda: tick(k + 1))
        if self.settings.get('TypeOut', True):
            tick()

    WELCOME_STYLES = (('For the story', 'easy', 'You are here for the people, the places and the tale. The road is kinder.'),
                      ('In the thick of it', 'normal', 'The fallen world as the rules write it. Hard, fair, every roll shown.'),
                      ('I am a master', 'master', 'You have walked this road before. The ash does not forgive.'))

    def welcome(self, then):
        """1.9.59 (owner 2026-12-02 17:02, the rule for every game): a friendly welcome before a new character - how do you
        like to play, and who rolls the dice - then the character, made with you. Both change later in Settings."""
        self.clear()
        f = tk.Frame(self.body, bg=C['bg'])
        f.place(relx=0.5, rely=0.45, anchor='center')
        self.label(f, 'Welcome, wanderer.', FT, C['rust2']).pack(pady=(0, 6))
        self.label(f, 'Before we make your character, two questions, so the game fits the way you like to play. '
                      'You can change both later in Settings.', F, C['text'], wraplength=760).pack(pady=(0, 16))
        self.label(f, 'How do you like to play?', FH, C['amber']).pack(anchor='w')
        pick = {}

        def dice_q(diff):
            pick['d'] = diff
            self.apply_setting('Difficulty', diff)
            for w in f.winfo_children()[3:]:
                w.destroy()
            self.label(f, '  %s.' % next(t for t, d, _ in self.WELCOME_STYLES if d == diff), F, C['text']).pack(anchor='w')
            self.label(f, 'And the dice?', FH, C['amber']).pack(anchor='w', pady=(16, 0))
            for t, mine in (('I roll my own: the die waits for my click, as at the table.', True),
                            ('Let the game roll them for me (every roll still shown).', False)):
                self.button(f, t, lambda m=mine: (self.apply_setting('RollMyself', m), then()), wide=True, wrap=760).pack(fill='x', pady=3)
        for t, d, line in self.WELCOME_STYLES:
            self.button(f, '%s  -  %s' % (t, line), lambda d=d: dice_q(d), wide=True, wrap=760,
                        accent=(d == self.settings.get('Difficulty', 'normal'))).pack(fill='x', pady=3)

    def quick_start(self):
        """Quick play: one ready-made wanderer per role. Play straight away, or open it in the wizard and change anything first."""
        if not rng.started():
            rng.init(int(os.urandom(3).hex(), 16) + 1)
        self.clear()
        outer = tk.Frame(self.body, bg=C['bg'])
        outer.pack(fill='both', expand=True, padx=24, pady=16)
        self.label(outer, 'QUICK PLAY: pick a wanderer', FH, C['rust2']).pack(anchor='w')
        self.label(outer, 'One ready-made character for each role. Play now, or customize first: every choice opens in the character '
                          'maker, already filled in, for you to change.', F, C['dim'], wraplength=1100).pack(anchor='w', pady=(2, 12))
        grid = tk.Frame(outer, bg=C['bg'])
        grid.pack(fill='both', expand=True)
        self.premades = []
        for i, p in enumerate(chargen.PREMADES):
            d = chargen.premade_draft(p)
            self.premades.append(d)
            ch = chargen.finish(dict(d), 'preview')
            card = tk.Frame(grid, bg=C['panel'], highlightbackground=C['line'], highlightthickness=1)
            card.grid(row=i // 3, column=i % 3, sticky='nsew', padx=6, pady=6)
            grid.columnconfigure(i % 3, weight=1)
            role = rules.get('Roles', p['Role'])['Name']
            face = self.face(ch, 96)                          # 1.9.27: each wanderer's own face (their Look)
            if face is not None:
                fl = tk.Label(card, image=face, bg=C['panel2'], bd=0)
                fl.image = face
                fl.pack(side='left', anchor='n', padx=(10, 0), pady=10)
            self.label(card, '%s  the %s' % (p['Name'], role), FB, C['amber'], bg=C['panel']).pack(anchor='w', padx=10, pady=(8, 2))
            self.label(card, chargen.summary(ch), F, C['text'], bg=C['panel'], wraplength=320).pack(anchor='w', padx=10)
            self.label(card, p['Plays'], ('Segoe UI', 10, 'italic'), C['dim'], bg=C['panel'], wraplength=320).pack(anchor='w', padx=10, pady=(4, 6))
            row = tk.Frame(card, bg=C['panel'])
            row.pack(fill='x', padx=10, pady=(0, 10))
            self.button(row, 'Play %s' % p['Name'], lambda k=i: self.begin(chargen.finish(self.premades[k])), accent=True).pack(side='left')
            self.button(row, 'Customize first', lambda k=i: self.wizard(self.premades[k])).pack(side='left', padx=8)
        foot = tk.Frame(outer, bg=C['bg'])
        foot.pack(fill='x', pady=(8, 0))
        self.button(foot, '< Back', self.title_screen).pack(side='left')
        self.button(foot, 'Roll them again', self.quick_start).pack(side='left', padx=8)
        self.button(foot, 'Make my own from scratch', self.wizard).pack(side='left')
        self.tab = 'GAME'
        self.draw_ribbon()

    # ------------------------------------------------------------ the creation wizard
    def wizard(self, draft=None):
        self.clear()
        if not rng.started():
            rng.init(int(os.urandom(3).hex(), 16) + 1)
        self.d = draft or chargen.new_draft()                # a quick-play wanderer arrives filled in, to change as you like
        self.step = 0
        self.ct = ctext()
        self.tips_seen = set()
        outer = tk.Frame(self.body, bg=C['bg'])
        outer.pack(fill='both', expand=True, padx=16, pady=12)
        top = tk.Frame(outer, bg=C['bg'])
        top.pack(fill='x')
        self.w_steps = tk.Frame(top, bg=C['bg'])
        self.w_steps.pack(side='left')
        self.w_main = tk.Frame(outer, bg=C['bg'])
        self.w_main.pack(side='left', fill='both', expand=True, pady=(10, 0))
        side = tk.Frame(outer, bg=C['panel'], width=420)
        side.pack(side='right', fill='y', pady=(10, 0))
        side.pack_propagate(False)
        self.label(side, 'YOUR CHARACTER SO FAR', FB, C['amber']).pack(anchor='w', padx=12, pady=(12, 4))
        nav = tk.Frame(side, bg=C['panel'])
        nav.pack(side='bottom', fill='x', padx=12, pady=12)
        self.w_tip = self.label(side, '', F, C['cyan'], wraplength=350)
        self.w_tip.pack(side='bottom', fill='x', padx=12, pady=8)
        self.w_prev = tk.Text(side, bg=C['panel'], fg=C['text'], font=F, wrap='word', bd=0, height=8, padx=12)
        self.w_prev.pack(fill='both', expand=True)
        self.b_back = self.button(nav, '< Back', lambda: self.go(-1))
        self.b_back.pack(side='left')
        self.b_next = self.button(nav, 'Next >', lambda: self.go(1), accent=True)
        self.b_next.pack(side='right')
        self.draw_step()

    def go(self, delta):
        if delta > 0 and self.step == len(chargen.STEPS) - 1:
            try:
                ch = chargen.finish(self.d)
            except ValueError as e:
                messagebox.showinfo('Not quite ready', str(e))
                return
            self.begin(ch)
            return
        self.step = max(0, min(len(chargen.STEPS) - 1, self.step + delta))
        self.draw_step()

    def coach(self, key):
        if not self.settings['Tutor']:
            self.w_tip.config(text='')
            return
        for t in tutorial.tips():
            if t['Id'] == key:
                self.w_tip.config(text='TIP: ' + ' '.join(t['Text']))

    def draw_step(self):
        for w in self.w_steps.winfo_children():
            w.destroy()
        names = ['1 Origin', '2 Role', '3 Background', '4 Abilities', '5 Mutations', '6 Skills', '7 Look', '8 Name']
        for i, n in enumerate(names):
            fg = C['rust2'] if i == self.step else (C['text'] if i < self.step else C['dim'])
            lb = self.label(self.w_steps, n, FB if i == self.step else F, fg)
            lb.pack(side='left', padx=8)
            lb.bind('<Button-1>', lambda e, j=i: (setattr(self, 'step', j), self.draw_step()))
        for w in self.w_main.winfo_children():
            w.destroy()
        key = chargen.STEPS[self.step]
        advice = self.ct['Steps'].get({'look': 'look', 'name': '7'}.get(key, str(self.step + 1)), '')   # 1.9.25: Look is step 7, Name 8
        if advice:
            self.label(self.w_main, advice, ('Georgia', 12, 'italic'), C['dim'], wraplength=900).pack(anchor='w', pady=(0, 8))
        getattr(self, 'step_' + key)(self.w_main)
        self.coach({'origin': 'chargen-start' if self.step == 0 else 'origin'}.get(key, key if key != 'name' else 'done-creating'))
        self.b_back.config(state='normal' if self.step else 'disabled')
        self.b_next.config(text='Begin >' if self.step == len(chargen.STEPS) - 1 else 'Next >')
        self.preview()

    def cards(self, parent, items, current, on_pick, cols=3):
        grid = tk.Frame(parent, bg=C['bg'])
        grid.pack(fill='both', expand=True)
        for i, (ident, name, body) in enumerate(items):
            sel = ident == current
            card = tk.Frame(grid, bg=C['panel2'] if sel else C['panel'], highlightthickness=2, highlightbackground=C['rust'] if sel else C['line'], cursor='hand2')
            card.grid(row=i // cols, column=i % cols, sticky='nsew', padx=6, pady=6)
            grid.columnconfigure(i % cols, weight=1)
            t = self.label(card, ('> ' if sel else '') + name, FB, C['rust2'] if sel else C['text'], bg=card['bg'])
            t.pack(anchor='w', padx=10, pady=(8, 2))
            b = self.label(card, body, F, C['text'], bg=card['bg'], wraplength=330)
            b.pack(anchor='w', padx=10, pady=(0, 10))
            for wdg in (card, t, b):
                wdg.bind('<Button-1>', lambda e, x=ident: on_pick(x))

    def pitch(self, name, fallback):
        c = self.ct['Cards'].get(name)
        return (c['Pitch'] + '\nGood for: ' + c['Good']) if c else fallback

    def step_origin(self, f):
        cont = rules.content()
        items = [(o['Id'], o['Name'], self.pitch(o['Name'], o['Pitch']) + '\n- ' + '\n- '.join(o['Traits'])) for o in cont['Origins']]
        self.cards(f, items, self.d['Origin'], lambda x: (chargen.set_origin(self.d, x), self.draw_step()))
        o = rules.get('Origins', self.d['Origin']) if self.d['Origin'] else None
        if o and o.get('Stocks'):
            self.label(f, 'Your stock:', FB, C['amber']).pack(anchor='w', pady=(8, 2))
            row = tk.Frame(f, bg=C['bg'])
            row.pack(anchor='w')
            for i, st in enumerate(o['Stocks']):
                b = self.button(row, '%s%s' % ('> ' if st['Id'] == self.d['Stock'] else '', st['Name']), lambda s=st['Id']: (chargen.set_origin(self.d, 'beast', s), self.draw_step()),
                                accent=(st['Id'] == self.d['Stock']), width=9)
                b.grid(row=i // 6, column=i % 6, padx=3, pady=2)
            gift = next(s for s in o['Stocks'] if s['Id'] == self.d['Stock'])['Gift']
            self.label(f, gift, F, C['text']).pack(anchor='w', pady=4)
        if o and o['Id'] == 'machine':
            self.label(f, 'Pick two system modules:', FB, C['amber']).pack(anchor='w', pady=(8, 2))
            row = tk.Frame(f, bg=C['bg'])
            row.pack(anchor='w')
            for i, md in enumerate(rules.content()['Modules']):
                on = md['Id'] in self.d['Modules']
                b = self.button(row, ('[x] ' if on else '[ ] ') + md['Name'] + ': ' + md['Text'], lambda m=md['Id']: self._toggle_module(m), wide=True)
                b.grid(row=i // 2, column=i % 2, sticky='we', padx=3, pady=2)

    def _toggle_module(self, m):
        mods = list(self.d['Modules'])
        if m in mods:
            mods.remove(m)
        elif len(mods) < 2:
            mods.append(m)
        chargen.set_modules(self.d, mods)
        self.draw_step()

    def step_role(self, f):
        items = [(r['Id'], r['Name'], self.pitch(r['Name'], r['Pitch']) + '\nKey: %s.  Hit die d%d.\n%s' % ('/'.join(r['Key']), r['HitDie'], r['Feature'])) for r in rules.content()['Roles']]
        self.cards(f, items, self.d['Role'], lambda x: (chargen.set_role(self.d, x), self._fresh_abil(), self.draw_step()))

    def _fresh_abil(self):
        if self.d['Method'] == 'pointbuy':
            chargen.use_point_buy(self.d)
        elif self.d['Method'] == 'array':
            chargen.use_array(self.d)

    def step_background(self, f):
        items = [(b['Id'], b['Name'], self.pitch(b['Name'], b['Pitch']) + '\nSkills: %s.  Goods: %s.' % (', '.join(b['Skills']), ', '.join('%s x%d' % kv for kv in b['Goods'].items())))
                 for b in rules.content()['Backgrounds']]
        self.cards(f, items, self.d['Background'], lambda x: (chargen.set_background(self.d, x), self.draw_step()), cols=4)

    def step_abilities(self, f):
        row = tk.Frame(f, bg=C['bg'])
        row.pack(anchor='w', pady=4)
        for m, t in (('array', 'Standard array (15 14 13 12 10 8)'), ('pointbuy', 'Point buy (27 points)'), ('oldschool', 'Old School: roll 4d6, drop the lowest')):
            self.button(row, ('> ' if self.d['Method'] == m else '') + t, lambda m=m: self._method(m), accent=self.d['Method'] == m).pack(side='left', padx=4)
        if self.d['Method'] == 'pointbuy':
            self.label(f, 'Points spent: %d of 27. Scores 8-15 before bonuses.' % chargen.cost(self.d['Base']), FB, C['amber']).pack(anchor='w', pady=6)
        elif self.d['Method'] == 'oldschool' and self.d.get('Pool'):
            self.label(f, 'You rolled: %s. Use the arrows to swap scores between abilities.' % ', '.join(map(str, self.d['Pool'])), FB, C['amber']).pack(anchor='w', pady=6)
        else:
            self.label(f, 'Use the arrows to swap scores between abilities.', FB, C['amber']).pack(anchor='w', pady=6)
        grid = tk.Frame(f, bg=C['bg'])
        grid.pack(anchor='w')
        key = rules.get('Roles', self.d['Role'])['Key'] if self.d['Role'] else []
        for i, a in enumerate(rules.ABIL):
            self.label(grid, a + ('  (key)' if a in key else ''), FB, C['rust2'] if a in key else C['text']).grid(row=i, column=0, sticky='w', padx=6, pady=3)
            self.label(grid, str(self.d['Base'][a]), ('Consolas', 16, 'bold')).grid(row=i, column=1, padx=10)
            if self.d['Method'] == 'pointbuy':
                self.button(grid, '-', lambda a=a: self._bump(a, -1)).grid(row=i, column=2, padx=2)
                self.button(grid, '+', lambda a=a: self._bump(a, 1)).grid(row=i, column=3, padx=2)
            else:
                if i > 0:
                    self.button(grid, 'swap up', lambda a=a, b=rules.ABIL[i - 1]: (chargen.swap(self.d, a, b), self.draw_step())).grid(row=i, column=2, padx=2)
                if i < 5:
                    self.button(grid, 'swap down', lambda a=a, b=rules.ABIL[i + 1]: (chargen.swap(self.d, a, b), self.draw_step())).grid(row=i, column=3, padx=2)
            self.label(grid, 'modifier %s' % rules.sg(rules.mod(self.d['Base'][a])), F, C['dim']).grid(row=i, column=4, padx=10)
        if self.d['Origin'] == 'pure':
            self.label(f, 'Old blood (Unchanged): +1 to two different abilities. Pick two:', FB, C['amber']).pack(anchor='w', pady=(12, 2))
            row = tk.Frame(f, bg=C['bg'])
            row.pack(anchor='w')
            for a in rules.ABIL:
                on = a in self.d['FreeAbil']
                self.button(row, ('[x] ' if on else '[ ] ') + a, lambda a=a: self._free(a)).pack(side='left', padx=2)

    def _method(self, m):
        if m == 'array':
            chargen.use_array(self.d)
        elif m == 'pointbuy':
            chargen.use_point_buy(self.d)
        else:
            lines = chargen.roll_old_school(self.d)
            self.coach('abilities')
            self.w_tip.config(text='\n'.join('[ROLL] ' + l for l in lines))
        self.draw_step()
        if m == 'oldschool':
            self.w_tip.config(text='\n'.join('[ROLL] ' + l for l in lines))

    def _bump(self, a, s):
        why = chargen.bump(self.d, a, s)
        self.draw_step()
        if why:
            self.w_tip.config(text=why)

    def _free(self, a):
        cur = list(self.d['FreeAbil'])
        if a in cur:
            cur.remove(a)
        elif len(cur) < 2:
            cur.append(a)
        chargen.set_free_abil(self.d, cur)
        self.draw_step()

    def step_mutations(self, f):
        need = chargen.mutation_counts(self.d)
        n = need.get('physical', 0) + need.get('mental', 0) + (1 if self.d['Role'] == 'psion' and need.get('mental', 0) == 0 and self.d['Origin'] not in ('machine', 'pure') else 0)
        if not self.d['Origin']:
            self.label(f, 'Pick an origin first.', FB).pack(anchor='w')
            return
        if n == 0 and not self.d['Mutations']:
            o = rules.get('Origins', self.d['Origin'])
            self.label(f, '%s: no mutations. %s' % (o['Name'], ' '.join(o['Traits'])), FB, C['green'], wraplength=900).pack(anchor='w', pady=8)
            return
        self.label(f, 'Your origin gives %d physical and %d mental mutation%s.' % (need.get('physical', 0), need.get('mental', 0), '' if need.get('mental', 0) == 1 else 's'), FB, C['amber']).pack(anchor='w')
        row = tk.Frame(f, bg=C['bg'])
        row.pack(anchor='w', pady=6)
        self.button(row, 'Roll my mutations' if not self.d['Mutations'] else 'Roll them all again (fresh start)', self._roll_muts, accent=not self.d['Mutations']).pack(side='left')
        for mid in self.d['Mutations']:
            m = rules.get('Mutations', mid)
            card = tk.Frame(f, bg=C['panel'], highlightthickness=1, highlightbackground=C['line'])
            card.pack(fill='x', pady=4)
            self.label(card, '%s  (%s, d20 %d)' % (m['Name'], m['Kind'], m['Roll']), FB, C['rust2'], bg=C['panel']).pack(anchor='w', padx=10, pady=(6, 0))
            self.label(card, 'POWER: ' + m['Power'], F, C['green'], bg=C['panel'], wraplength=880).pack(anchor='w', padx=10)
            self.label(card, 'QUIRK: ' + m['Quirk'], F, C['amber'], bg=C['panel'], wraplength=880).pack(anchor='w', padx=10, pady=(0, 6))
            if chargen.can_reroll(self.d, {'Difficulty': self.settings['Difficulty']}):
                self.button(card, 'Second Chance: reroll this one (once per character)', lambda x=mid: self._reroll(x)).pack(anchor='e', padx=10, pady=(0, 6))
        if self.d['Rerolled']:
            self.label(f, 'Second Chance used.', F, C['dim']).pack(anchor='w')

    def _roll_muts(self):
        if self.d['Mutations'] and self.d['Rerolled']:
            pass
        lines = chargen.roll_mutations(self.d)
        self.draw_step()
        self.w_tip.config(text='\n'.join(lines))

    def _reroll(self, mid):
        lines = chargen.reroll(self.d, mid)
        self.draw_step()
        self.coach('reroll')
        self.w_tip.config(text='\n'.join(lines))

    def step_skills(self, f):
        if not (self.d['Role'] and self.d['Background']):
            self.label(f, 'Pick a role and a background first.', FB).pack(anchor='w')
            return
        fixed, n, pick = chargen.skill_rules(self.d)
        self.label(f, 'From your background: %s.   Pick %d more (%d picked):' % (', '.join(fixed), n, len(self.d['Skills'])), FB, C['amber']).pack(anchor='w', pady=4)
        grid = tk.Frame(f, bg=C['bg'])
        grid.pack(anchor='w')
        cont = rules.content()
        for i, s in enumerate(pick):
            on = s in self.d['Skills']
            self.button(grid, ('[x] ' if on else '[ ] ') + '%s (%s)' % (s, cont['Skills'][s]), lambda s=s: (chargen.toggle_skill(self.d, s), self.draw_step()), wide=True, width=26).grid(row=i // 3, column=i % 3, padx=3, pady=3, sticky='w')
        self.button(f, 'Pick for me', lambda: (chargen.auto_skills(self.d), self.draw_step())).pack(anchor='w', pady=8)

    def step_look(self, f):
        """1.9.25 (owner 23:22): choose how you look. Your origin decides your body (a beast's stock, a machine's head,
        a changed human's growths, rootfolk's crown); your role decides your kit; the rest is yours."""
        d = self.d
        if not d['Origin'] or not d['Role']:
            self.label(f, 'Pick an origin and a role first: they decide your form.', FB, C['red']).pack(anchor='w')
            return
        d['Form'] = form.fit(d.get('Form') or form.default(d['Origin'], d['Role'], d['Name'], d['Stock']), d['Origin'], d['Role'], d['Stock'])
        row = tk.Frame(f, bg=C['bg'])
        row.pack(fill='both', expand=True)
        left = tk.Frame(row, bg=C['bg'])
        left.pack(side='left', anchor='n', padx=(0, 18))
        img = self.form_image(d['Form'], 256)
        pic = tk.Label(left, image=img, bg=C['panel'], bd=2, relief='flat', highlightthickness=2, highlightbackground=C['line'])
        pic.image = img
        pic.pack()
        o, r = rules.get('Origins', d['Origin']), rules.get('Roles', d['Role'])
        self.label(left, '%s%s %s' % (o['Name'], (' (%s)' % d['Stock']) if d['Stock'] else '', r['Name']), FB, C['rust2']).pack(pady=(6, 0))
        self.button(left, 'Random look', lambda: (form.randomise(d['Form'], int(os.urandom(2).hex(), 16)), self.draw_step()), accent=True).pack(pady=6)
        right = tk.Frame(row, bg=C['bg'])
        right.pack(side='left', fill='both', expand=True, anchor='n')
        origin_keys = [k for k, _ in form.ORIGIN_PARTS.get(d['Origin'], [])]

        def section(title):
            self.label(right, title, FB, C['amber']).pack(anchor='w', pady=(8, 2))

        def choices(key, values):
            line = tk.Frame(right, bg=C['bg'])
            line.pack(anchor='w', pady=1)
            self.label(line, form.WORDS.get(key, key) + ':', F, C['dim']).pack(side='left')
            for v in values:
                on = d['Form'].get(key) == v
                b = self.button(line, v, lambda k=key, v=v: (d['Form'].__setitem__(k, v), self.draw_step()), accent=on)
                b.config(font=('Segoe UI', 9), padx=6, pady=1)
                b.pack(side='left', padx=2)
        section('Your %s form (your origin decides it)' % o['Name'].lower())
        for k, v in form.parts(d['Origin'], d['Role']):
            if k in origin_keys:
                choices(k, v)
        if d['Origin'] == 'beast':
            self.label(right, 'Your stock (%s) shapes your head. Change it on step 1.' % d['Stock'], F, C['dim']).pack(anchor='w')
        section('Your %s\'s kit (your role decides it)' % r['Name'].lower())
        choices('Kit', form.ROLE_KIT.get(d['Role'], []))
        rest = [(k, v) for k, v in form.parts(d['Origin'], d['Role']) if k not in origin_keys and k != 'Kit']
        if rest:
            section('And the rest is yours')
            for k, v in rest:
                choices(k, v)
        section('Your dice')
        dl = tk.Frame(right, bg=C['bg'])
        dl.pack(anchor='w')
        dcv = tk.Canvas(dl, width=150, height=60, bg=C['bg'], highlightthickness=0)
        dcv.pack(side='left')
        body, ink, crit = form.dice_of(d['Form'])
        self.draw_d20(dcv, 34, 30, 24, 14, body, ink, crit)
        self.draw_d20(dcv, 106, 30, 24, 20, body, ink, crit)
        box = tk.Frame(dl, bg=C['bg'])
        box.pack(side='left')
        for key, opts_ in (('Dice', list(form.DICE)), ('Crit', list(form.CRITS))):
            line = tk.Frame(box, bg=C['bg'])
            line.pack(anchor='w', pady=1)
            self.label(line, {'Dice': 'Dice:', 'Crit': 'A natural 20:'}[key], F, C['dim']).pack(side='left')
            for v in opts_:
                b = self.button(line, v, lambda k=key, v=v: (d['Form'].__setitem__(k, v), self.draw_step()), accent=d['Form'].get(key) == v)
                b.config(font=('Segoe UI', 9), padx=6, pady=1)
                b.pack(side='left', padx=2)
        self.label(right, 'Your look and your dice show on your party card, in fights, in the dice tray and on your sheet. They change nothing in the rules.', F, C['dim'], wraplength=620).pack(anchor='w', pady=(12, 0))

    def step_name(self, f):
        self.label(f, 'Name', FB, C['amber']).pack(anchor='w')
        e = tk.Entry(f, font=('Georgia', 16), bg=C['panel'], fg=C['text'], insertbackground=C['text'], relief='flat', width=30)
        e.insert(0, self.d['Name'])
        e.pack(anchor='w', pady=4)
        e.bind('<KeyRelease>', lambda ev: (self.d.__setitem__('Name', e.get()), self.preview()))
        self.label(f, 'Look (one line: what people see first)', FB, C['amber']).pack(anchor='w', pady=(10, 0))
        l = tk.Entry(f, font=F, bg=C['panel'], fg=C['text'], insertbackground=C['text'], relief='flat', width=70)
        l.insert(0, self.d['Look'])
        l.pack(anchor='w', pady=4)
        l.bind('<KeyRelease>', lambda ev: self.d.__setitem__('Look', l.get()))
        row = tk.Frame(f, bg=C['bg'])
        row.pack(anchor='w', pady=8)
        self.label(row, 'Call me: ', F).pack(side='left')
        for p in ('they', 'she', 'he'):
            self.button(row, ('> ' if self.d['Pronoun'] == p else '') + p, lambda p=p: (self.d.__setitem__('Pronoun', p), self.draw_step())).pack(side='left', padx=2)
        probs = chargen.problems(self.d)
        self.label(f, ('Still to do:\n- ' + '\n- '.join(probs)) if probs else 'Ready. Press Begin.', FB, C['red'] if probs else C['green']).pack(anchor='w', pady=10)
        e.focus_set()

    def preview(self):
        d = self.d
        t = self.w_prev
        t.config(state='normal')
        t.delete('1.0', 'end')
        o = rules.get('Origins', d['Origin']) if d['Origin'] else None
        r = rules.get('Roles', d['Role']) if d['Role'] else None
        b = rules.get('Backgrounds', d['Background']) if d['Background'] else None
        if d['Origin'] and d['Role'] and self.settings.get('Pictures', True):          # 1.9.25: your face, as it stands
            try:
                fm = form.fit(d.get('Form') or form.default(d['Origin'], d['Role'], d['Name'], d['Stock']), d['Origin'], d['Role'], d['Stock'])
                t._face = self.form_image(fm, 96)
                t.image_create('end', image=t._face)
                t.insert('end', '\n')
            except tk.TclError:
                pass
        t.insert('end', (d['Name'] or '(no name yet)') + '\n', 'h')
        t.insert('end', '%s %s, %s\n\n' % (o['Name'] if o else '?', r['Name'] if r else '?', b['Name'] if b else '?'))
        try:
            fake = {'Id': 'x', 'Name': d['Name'] or 'You', 'Origin': d['Origin'] or 'changed', 'Stock': d['Stock'], 'Modules': d['Modules'], 'Role': d['Role'] or 'warden',
                    'Background': d['Background'] or 'wanderer', 'Base': d['Base'], 'AbilBonus': {a: 1 for a in d['FreeAbil']}, 'Mutations': d['Mutations'], 'Skills': d['Skills'], 'Level': 1, 'Equipped': {}}
            if r:
                for g in r['Gear']:
                    it = rules.item(g)
                    if it and it['Kind'] == 'armor':
                        fake['Equipped']['armor'] = g
            a = rules.abilities(fake)
            for k in rules.ABIL:
                t.insert('end', '%s %2d (%s)   ' % (k, a[k], rules.sg(rules.mod(a[k]))) + ('\n' if k in ('DEX', 'INT', 'CHA') else ''))
            ac, how = rules.armor_class(fake)
            t.insert('end', '\nHP %d   AC %d   Speed %d ft\n' % (rules.hp_max(fake), ac, rules.speed(fake)))
            t.insert('end', 'AC: %s\n' % how, 'dim')
        except Exception:
            pass
        if d['Mutations']:
            t.insert('end', '\nMutations\n', 'h')
            for m in d['Mutations']:
                mm = rules.get('Mutations', m)
                t.insert('end', '- %s\n' % mm['Name'])
        fixed, n, _ = chargen.skill_rules(d) if d['Role'] else ([], 0, [])
        sk = sorted(set(fixed + d['Skills']))
        if sk:
            t.insert('end', '\nSkills: %s\n' % ', '.join(sk))
        if r:
            t.insert('end', '\nGear: %s\n' % ', '.join(r['Gear']))
        t.tag_config('h', font=FB, foreground=C['rust2'])
        t.tag_config('dim', foreground=C['dim'])
        t.config(state='disabled')

    # ------------------------------------------------------------ all settings in one window (owner 12-01 10:45)
    def voice_choices(self):
        """[(label shown, stored value)]: the Piper voices first (the female one is the default), then Windows' own."""
        out = []
        piper = speech.piper_voices(speech.PIPER_DIR)
        default = speech.piper_model('')
        for label, model in piper:
            out.append((label + ('  (default)' if model == default else ''), '' if model == default else label))
        out.append(('Windows voice' + ('' if piper else '  (default)'), 'windows'))
        return out

    def apply_setting(self, key, value):
        """Change one setting, save it, and make it take effect now."""
        self.settings[key] = value
        self.save_settings()
        try:
            if key == 'Difficulty' and self.state:
                self.state['Difficulty'] = value
            elif key == 'Tutor' and self.state:
                self.state['Tutor'] = value
            elif key == 'Dice':
                dice.SHOW = bool(value)
            elif key == 'TextSize':
                if getattr(self, 'log', None) is not None and self.log.winfo_exists():
                    self.log.config(font=('Georgia', int(value)))
            elif key == 'FullScreen':
                self.root.attributes('-fullscreen', bool(value))
            elif key in ('Pictures', 'FightMenu') and self.state:
                self.render()
            elif key == 'TypeOut' and not value:
                self.finish_typing()
            elif key in ('Sound', 'Ambience', 'Music', 'SoundStyle'):
                sound.STYLE = 'chip' if self.settings.get('SoundStyle') == 'chip' else 'soft'
                sound.stop()
                if self.state:
                    self.ambience()
            elif key == 'Reader' and not value:
                self.hush()
        except Exception:
            pass
        for var, k in ((getattr(self, 'v_diff', None), 'Difficulty'), (getattr(self, 'v_tutor', None), 'Tutor'), (getattr(self, 'v_dice', None), 'Dice'),
                       (getattr(self, 'v_sound', None), 'Sound'), (getattr(self, 'v_effects', None), 'Effects'), (getattr(self, 'v_amb', None), 'Ambience')):
            if var is not None:
                try:
                    var.set(self.settings.get(k))
                except Exception:
                    pass
        self.draw_ribbon()
        self.update_status()
        if self.state and key in ('Difficulty', 'Dice', 'TextSize'):
            self.render()

    def settings_window(self, *_):
        """Settings > All settings (Ctrl+,): game, display, sound and the reader, in one place."""
        old = getattr(self, 'set_win', None)
        if old is not None and old.winfo_exists():
            old.lift()
            return old
        w = tk.Toplevel(self.root, bg=C['bg'])
        self.set_win = w
        w.title('Settings')
        w.geometry('980x800')
        # 1.9.36: the window wanted 1077 x 846 and was fixed at 980 x 800, so the bottom and right were cut off. The
        # body now sits in a scrolling canvas, and the window takes the size it needs (as far as the screen allows).
        holder = tk.Canvas(w, bg=C['bg'], highlightthickness=0)
        vbar = tk.Scrollbar(w, orient='vertical', command=holder.yview)
        holder.configure(yscrollcommand=vbar.set)
        vbar.pack(side='right', fill='y')
        holder.pack(side='left', fill='both', expand=True)
        body = tk.Frame(holder, bg=C['bg'])
        holder.create_window((14, 8), window=body, anchor='nw')
        body.bind('<Configure>', lambda e: holder.configure(scrollregion=(0, 0, body.winfo_reqwidth() + 28, body.winfo_reqheight() + 16)))
        holder.bind('<MouseWheel>', lambda e: holder.yview_scroll(-1 * (e.delta // 120), 'units'))
        w.bind('<MouseWheel>', lambda e: holder.yview_scroll(-1 * (e.delta // 120), 'units'))

        def fit():
            try:
                w.update_idletasks()
                need_w, need_h = body.winfo_reqwidth() + 28 + vbar.winfo_reqwidth(), body.winfo_reqheight() + 16
                sw, sh = w.winfo_screenwidth(), w.winfo_screenheight()
                w.geometry('%dx%d' % (min(need_w, sw - 40), min(need_h, sh - 80)))
            except tk.TclError:
                pass

        def section(title, col, row):
            f = tk.LabelFrame(body, text=' %s ' % title, bg=C['bg'], fg=C['amber'], font=FB, bd=1, relief='groove', padx=8, pady=6)
            f.grid(row=row, column=col, sticky='nsew', padx=6, pady=6)
            return f
        body.columnconfigure(0, weight=1)
        body.columnconfigure(1, weight=1)
        opt = dict(bg=C['bg'], fg=C['text'], selectcolor=C['panel2'], activebackground=C['bg'], activeforeground=C['text'], font=F, anchor='w')

        def check(parent, key, text):
            v = tk.BooleanVar(master=w, value=bool(self.settings.get(key)))
            w._vars = getattr(w, '_vars', []) + [v]
            tk.Checkbutton(parent, text=text, variable=v, command=lambda: self.apply_setting(key, v.get()), **opt).pack(anchor='w')
            return v

        def radios(parent, key, text, values, row_pack=True):
            self.label(parent, text, F, C['dim']).pack(anchor='w', pady=(4, 0))
            line = tk.Frame(parent, bg=C['bg'])
            line.pack(anchor='w')
            cur = self.settings.get(key)
            v = tk.StringVar(master=w, value=str(cur))
            w._vars = getattr(w, '_vars', []) + [v]          # Tk forgets a variable nobody holds: the dots vanish
            for shown, val in values:
                tk.Radiobutton(line, text=shown, value=str(val), variable=v,
                               command=lambda val=val: self.apply_setting(key, val), **opt).pack(side='left', padx=(0, 6))
            return v

        def draw():
            for x in body.winfo_children():
                x.destroy()
            g = section('Game', 0, 0)
            radios(g, 'Difficulty', 'Difficulty', [(d.title(), d) for d in ('easy', 'normal', 'hard', 'master')])
            check(g, 'Tutor', 'Tutorial tips')
            check(g, 'Dice', 'Show dice rolls')
            check(g, 'Autosave', 'Autosave (new day or place; quitting saves)')
            check(g, 'RollMyself', 'Roll my own dice: checks and attacks wait for you to click the die')
            check(g, 'RollForCompanions', "...and the companions' dice too (their pick waits for your click)")
            d = section('Display', 1, 0)
            self.label(d, 'Story text size', F, C['dim']).pack(anchor='w')
            sz = tk.Scale(d, from_=9, to=22, orient='horizontal', bg=C['bg'], fg=C['text'], troughcolor=C['panel2'], highlightthickness=0,
                          command=lambda val: self.apply_setting('TextSize', int(float(val))))
            sz.set(int(self.settings.get('TextSize', 12)))
            sz.pack(fill='x')
            check(d, 'FullScreen', 'Full screen (F11)')
            check(d, 'TypeOut', 'Type out new scenes (any key finishes)')
            check(d, 'Pictures', 'Show pictures (portraits, monsters, places)')
            radios(d, 'FightMenu', 'Fight choices', [('Commands', 'Commands'), ('One list', 'List')])
            check(d, 'CampScreen', 'Show the camp after each rest (and each night on the road)')
            check(d, 'VictoryScreen', 'Show the victory screen after each won fight')
            check(d, 'Cuts', 'Cut scenes in light and dots: the title, the vault door, the first road, the Glow, a Deep Place, the Last Lamp')
            so = section('Sound', 0, 1)
            check(so, 'Sound', 'All sound (Ctrl+Shift+M)')
            check(so, 'Effects', 'Sound effects: dice, blows, the Geiger counter')
            levels = [('Off', 0)] + [('%d%%' % v, v) for v in settings_mod.LEVELS if v]
            radios(so, 'Ambience', 'Ambience, as a share of your system volume', levels)
            radios(so, 'Music', 'Music (a tune for each place and for fights)', levels)
            radios(so, 'SoundStyle', 'Sound style', [('Soft (new)', 'soft'), ('Chip (the first, 8-bit)', 'chip')])
            self.label(so, 'Sound plays on Windows only.', F, C['dim']).pack(anchor='w', pady=(6, 0))
            r = section('Reader  (read-along)', 1, 1)
            check(r, 'Reader', 'Read the story aloud (Ctrl+R)')
            check(r, 'AskReader', 'Ask me when a new character starts')
            check(r, 'ReadChoices', 'Read the replies too')
            check(r, 'ReadRolls', 'Read dice rolls too')
            self.label(r, 'Voice', F, C['dim']).pack(anchor='w', pady=(4, 0))
            choices = self.voice_choices()
            names = [a for a, _ in choices]
            cur = next((a for a, b in choices if b == self.settings.get('Voice', '')), self.settings.get('Voice', '') or (names[0] if names else ''))
            vv = tk.StringVar(value=cur)
            box = ttk.Combobox(r, textvariable=vv, values=names, state='readonly', width=44)
            box.pack(anchor='w')

            def pick_voice(*_):
                val = dict(choices).get(vv.get(), vv.get())
                self.apply_setting('Voice', val)
            box.bind('<<ComboboxSelected>>', pick_voice)

            def more_voices():
                found = speech.windows_voices()
                if found:
                    def add():
                        if box.winfo_exists():
                            for n in found:
                                if n not in names:
                                    names.append(n)
                                    choices.append((n, n))
                            box.config(values=names)
                    self.root.after(0, add)
            import threading
            threading.Thread(target=more_voices, daemon=True).start()
            radios(r, 'Speed', 'Reading speed', [(n, v) for n, v in speech.SPEEDS])
            radios(r, 'VoiceVolume', 'Voice volume', [('40%', 40), ('60%', 60), ('80%', 80), ('100%', 100)])
            self.button(r, 'Try the voice', lambda: self.say('Hello, wanderer. I will read the story to you.')).pack(anchor='w', pady=(8, 0))
            self.more_voices_row(r)
            foot = tk.Frame(body, bg=C['bg'])
            foot.grid(row=2, column=0, columnspan=2, sticky='ew', pady=(6, 0))
            self.button(foot, 'Reset everything to the defaults', reset).pack(side='left')
            self.button(foot, 'Keys...', self.keys_window).pack(side='left', padx=8)
            self.button(foot, 'Close', w.destroy, accent=True).pack(side='right')
            self.label(body, 'Every change is saved at once and kept for next time.', F, C['dim']).grid(row=3, column=0, columnspan=2, sticky='w', pady=(6, 0))
            fit()

        def reset():
            if not messagebox.askyesno('Settings', 'Put every setting back to the defaults?', parent=w):
                return
            settings_mod.reset(self.settings)
            for k in ('Difficulty', 'Tutor', 'Dice', 'TextSize', 'FullScreen', 'TypeOut', 'Sound', 'Ambience', 'Reader'):
                self.apply_setting(k, self.settings[k])
            draw()
        draw()
        return w

    def more_voices_row(self, parent):
        """Get more voices (owner 12-01 10:54): Piper's own English voices on the web, the folder to drop them in, and Windows'
        speech settings (where an English (Australia) voice can be added)."""
        self.label(parent, 'Get more voices', F, C['dim'], bg=parent['bg']).pack(anchor='w', pady=(8, 0))
        row = tk.Frame(parent, bg=parent['bg'])
        row.pack(anchor='w')
        self.button(row, 'Piper voices (web)', lambda: self.open_link(speech.MORE_PIPER)).pack(side='left', padx=(0, 4))
        self.button(row, 'My voices folder', self.open_voices_folder).pack(side='left', padx=4)
        self.button(row, 'Windows voices', lambda: self.open_link(speech.MORE_WINDOWS)).pack(side='left', padx=4)
        self.label(parent, 'Piper: download a voice\'s two files (name.onnx and name.onnx.json) into your voices folder, then '
                           'reopen Settings. Windows: add a voice in Speech settings.', F, C['dim'], bg=parent['bg'], wraplength=420).pack(anchor='w', pady=(4, 0))

    def open_link(self, url):
        try:
            if url.startswith('ms-settings:') and hasattr(os, 'startfile'):
                os.startfile(url)
            else:
                import webbrowser
                webbrowser.open(url)
        except Exception:
            messagebox.showinfo('Get more voices', 'Open this in your browser:\n' + url)

    def open_voices_folder(self):
        d = speech.own_voices_dir()
        try:
            os.makedirs(d, exist_ok=True)
            if hasattr(os, 'startfile'):
                os.startfile(d)
            else:
                messagebox.showinfo('Your voices folder', d)
        except Exception:
            messagebox.showinfo('Your voices folder', d)

    def reader_offer(self, lines):
        """A new character: offer the read-along (owner 12-01 10:45: offered, off by default). The game is already running behind
        this box; closing it, or 'No thanks', leaves the reader off."""
        if not self.settings.get('AskReader', True) or self.settings.get('Reader'):
            return None
        w = tk.Toplevel(self.root, bg=C['panel'])
        w.title('Read along?')
        w.transient(self.root)
        w.geometry('620x400+%d+%d' % (self.root.winfo_rootx() + 160, self.root.winfo_rooty() + 140))
        self.reader_box = w
        self.label(w, 'Would you like the story read aloud?', FH, C['amber'], bg=C['panel']).pack(anchor='w', padx=16, pady=(14, 4))
        self.label(w, 'A voice reads each scene and your replies as you play. You can turn it on or off at any time with Ctrl+R, '
                      'or in Settings.', F, C['text'], bg=C['panel'], wraplength=520).pack(anchor='w', padx=16)
        row = tk.Frame(w, bg=C['panel'])
        row.pack(anchor='w', padx=16, pady=(10, 0))
        self.label(row, 'Voice:', F, C['dim'], bg=C['panel']).pack(side='left')
        choices = self.voice_choices()
        cur = next((a for a, b in choices if b == self.settings.get('Voice', '')), choices[0][0] if choices else '')
        vv = tk.StringVar(value=cur)
        box = ttk.Combobox(row, textvariable=vv, values=[a for a, _ in choices], state='readonly', width=42)
        box.pack(side='left', padx=6)
        box.bind('<<ComboboxSelected>>', lambda e: self.apply_setting('Voice', dict(choices).get(vv.get(), '')))
        sp = tk.Frame(w, bg=C['panel'])
        sp.pack(anchor='w', padx=16, pady=(8, 0))
        self.label(sp, 'Speed:', F, C['dim'], bg=C['panel']).pack(side='left')
        sv = tk.StringVar(master=w, value=str(self.settings.get('Speed', 0)))
        w._vars = [sv]
        for n, v in speech.SPEEDS:
            tk.Radiobutton(sp, text=n, value=str(v), variable=sv, command=lambda v=v: self.apply_setting('Speed', v), bg=C['panel'], fg=C['text'],
                           selectcolor=C['panel2'], activebackground=C['panel'], font=F).pack(side='left')
        self.button(w, 'Try the voice', lambda: self.say('Hello, wanderer. I will read the story to you.')).pack(anchor='w', padx=16, pady=(10, 0))
        never = tk.BooleanVar(value=False)
        tk.Checkbutton(w, text='Don\'t ask me again (Settings can still turn it on)', variable=never, bg=C['panel'], fg=C['dim'],
                       selectcolor=C['panel2'], activebackground=C['panel'], font=F).pack(anchor='w', padx=16, pady=(10, 0))
        foot = tk.Frame(w, bg=C['panel'])
        foot.pack(fill='x', padx=16, pady=14, side='bottom')

        def done(yes):
            if never.get():
                self.apply_setting('AskReader', False)
            if w.winfo_exists():
                w.destroy()
            if yes:
                self.apply_setting('Reader', True)
                self.read_lines(lines)
            else:
                self.hush()
        self.button(foot, 'No thanks', lambda: done(False)).pack(side='left')
        self.button(foot, 'Yes, read it to me', lambda: done(True), accent=True).pack(side='right')
        w.protocol('WM_DELETE_WINDOW', lambda: done(False))
        return w

    # ------------------------------------------------------------ the game screen
    def begin(self, ch):
        if not rng.started():
            rng.init(int(os.urandom(3).hex(), 16) + 1)
        self.state, lines = game.new_game(ch, self.settings['Difficulty'], seed=rng.seed(), tutor=self.settings['Tutor'])
        self.saved_at = ''                              # the last wanderer's save is not this one's
        self.build_game()
        self.show(lines)
        self.render()
        self.read_lines(lines)
        self.reader_offer(lines)                       # a new character: offer the read-along (off unless they say yes)

    def build_game(self):
        self.clear()
        # the side panel is packed first so it always keeps its width; the story takes what is left
        right = tk.Frame(self.body, bg=C['panel'], width=390)
        right.pack(side='right', fill='y', padx=(6, 12), pady=10)
        right.pack_propagate(False)
        left = tk.Frame(self.body, bg=C['bg'])
        left.pack(side='left', fill='both', expand=True, padx=(12, 6), pady=10)
        self.g_title = self.label(left, '', FH, C['rust2'])
        self.g_title.pack(anchor='w')
        self.banner_box = tk.Frame(left, bg=C['bg'])        # 1.9.19: a picture of the place, when the art folder has one
        self.banner_box.pack(fill='x')
        self.banner = tk.Label(self.banner_box, bg=C['bg'], bd=0)
        rep_wrap = tk.Frame(left, bg=C['bg'])
        rep_wrap.pack(side='bottom', fill='x')
        hdr = tk.Frame(rep_wrap, bg=C['bg'])
        hdr.pack(fill='x')
        self.label(hdr, 'WHAT DO YOU DO?   (click a reply, or press its number)', FB, C['amber']).pack(side='left', anchor='sw')
        self.tray = tk.Canvas(hdr, width=470, height=62, bg=C['bg'], highlightthickness=0)     # 1.9.25: the dice tray (owner 23:24)
        self.tray.pack(side='right')
        self._tray_imgs, self._pending_roll, self._tray_hist = [], None, []
        self.replies = tk.Frame(rep_wrap, bg=C['bg'])
        self.replies.pack(fill='x')
        tf = tk.Frame(left, bg=C['panel'])
        tf.pack(fill='both', expand=True, pady=(6, 6))
        self.log = tk.Text(tf, bg=C['panel'], fg=C['text'], font=('Georgia', int(self.settings.get('TextSize', 12))), wrap='word', bd=0, padx=14, pady=10, spacing1=2, spacing3=4, height=6, width=40)
        sb = tk.Scrollbar(tf, command=self.log.yview)
        self.log.config(yscrollcommand=sb.set, state='disabled')
        sb.pack(side='right', fill='y')
        self.log.pack(side='left', fill='both', expand=True)
        for tag, kw in (('roll', {'foreground': C['amber'], 'font': FM}), ('tutor', {'foreground': C['cyan'], 'font': ('Segoe UI', 11, 'italic')}),
                        ('reply', {'foreground': C['green']}), ('head', {'foreground': C['rust2'], 'font': FH}), ('sys', {'foreground': C['dim']}),
                        ('quest', {'foreground': C['amber'], 'font': FB}), ('level', {'foreground': C['green'], 'font': FB})):
            self.log.tag_config(tag, **kw)
        self.log.tag_config('old', foreground=C['dim'])
        # colour by meaning (Doc 1.9.12): how a roll came out, what hurt, and the names of places
        self.log.tag_config('win', foreground=C['green'], font=('Consolas', 10, 'bold'))
        self.log.tag_config('lose', foreground=C['red'], font=('Consolas', 10, 'bold'))
        self.log.tag_config('hurt', foreground=C['red'])
        self.log.tag_config('place', foreground=C['cyan'])
        self.log.tag_config('term', underline=True)          # 1.9.23: hover a named thing for a few words on it (MagicSim's card links)
        self.link_text(self.log, 'term')
        self.link_text(self.log, 'place')
        self.log.tag_config('veil', elide=True)
        self.log.tag_raise('win')
        self.log.tag_raise('lose')
        self.log.bind('<Button-1>', lambda e: self.finish_typing(), add='+')
        self.root.bind('<Key>', lambda e: self.finish_typing(), add='+')
        # the side panel scrolls when a long game fills it (party, foes, pack, quests, standing)
        cv = tk.Canvas(right, bg=C['panel'], highlightthickness=0, width=384)
        sb = tk.Scrollbar(right, command=cv.yview)
        cv.configure(yscrollcommand=sb.set)
        sb.pack(side='right', fill='y')
        cv.pack(side='left', fill='both', expand=True)
        inner = tk.Frame(cv, bg=C['panel'])
        wid = cv.create_window((0, 0), window=inner, anchor='nw', width=360)
        inner.bind('<Configure>', lambda e: cv.configure(scrollregion=cv.bbox('all')))
        cv.bind('<Configure>', lambda e: cv.itemconfigure(wid, width=e.width), add='+')
        cv.bind('<MouseWheel>', lambda e: cv.yview_scroll(-1 * (e.delta // 120), 'units'))
        self.side = inner
        self.side_canvas = cv
        self.root.after(300, self.ambience)          # the ambience starts with the game, at the Ambience setting (60% to begin)

    def place_names(self):
        if self.places is None:
            try:
                names = sorted({p['Name'] for p in mapview.load()['Places'] if len(p['Name']) > 4} | {'Cinder Hollow', 'the Hollow', 'the Spire', 'the Glow'}, key=len, reverse=True)
                self.places = re.compile('|'.join(re.escape(n) for n in names))
            except Exception:
                self.places = re.compile(r'(?!x)x')
        return self.places

    # ------------------------------------------------------------ 1.9.25: the dice tray (owner 23:24: graphical dice)
    def draw_d20(self, cv, x, y, r, face, body, ink, crit, glow=False, tag=None, small=False):
        """A d20 seen face-on: a hexagon with the front triangle, the number in the middle. A natural 20 burns in the
        owner's crit colour; a natural 1 goes dull and cracked."""
        import math
        hexpts = []
        for k in range(6):
            a = math.radians(90 + 60 * k)
            hexpts += [x + r * math.cos(a), y - r * math.sin(a)]
        hexc = '#%02x%02x%02x' % body
        if face == 20:
            hexc = '#%02x%02x%02x' % crit
        elif face == 1:
            hexc = '#%02x%02x%02x' % tuple(int(v * 0.45) for v in body)
        edge = '#%02x%02x%02x' % tuple(int(v * 0.6) for v in body)
        t = tag or ()
        if glow or face == 20:
            cv.create_oval(x - r - 6, y - r - 6, x + r + 6, y + r + 6, outline='#%02x%02x%02x' % crit, width=2, tags=t)
        cv.create_polygon(*hexpts, fill=hexc, outline=edge, width=2, tags=t)
        tri = [x, y - r * 0.82, x - r * 0.72, y + r * 0.42, x + r * 0.72, y + r * 0.42]
        cv.create_polygon(*tri, fill='', outline=edge, width=1, tags=t)
        for k in range(3):                                   # the facet lines out to the corners
            cv.create_line(tri[2 * k], tri[2 * k + 1], hexpts[(2 * k) % 12 if k == 0 else (4 * k) % 12], hexpts[((2 * k) % 12 if k == 0 else (4 * k) % 12) + 1], fill=edge, tags=t)
        inkc = '#%02x%02x%02x' % (ink if face not in (20,) else (30, 20, 10))
        cv.create_text(x, y + r * 0.05, text=str(face), fill=inkc, font=('Georgia', max(8, int(r * (0.55 if not small else 0.6))), 'bold'), tags=t)
        if face == 1:
            cv.create_line(x - r * 0.5, y - r * 0.6, x - r * 0.1, y, x + r * 0.3, y + r * 0.6, fill='#1a1410', width=2, tags=t)

    def dice_for(self, who):
        c = next((m for m in (self.state or {}).get('Party', []) if m['Name'] == who), None)
        return form.dice_of(c.get('Form') if c else None) if c else ((196, 188, 172), (40, 30, 20), (255, 210, 80))

    def tray_show(self, lines):
        """Every d20 in what just happened rolls in the tray and lands on its face: yours in your own dice, the foes'
        in bone. The last five of a move are shown, the newest on the right."""
        cv = getattr(self, 'tray', None)
        if cv is None or not cv.winfo_exists() or not self.settings.get('Pictures', True):
            return
        names = [m['Name'] for m in self.state.get('Party', [])]
        new = dice.faces(lines, names)
        if not new:
            return
        self.root.after(10, lambda: self.ui_tip('ui-dice'))
        hist = (getattr(self, '_tray_hist', []) + [(r, True) for r in new])[-5:]      # the last five dice stay; the new ones tumble
        self._tray_hist = [(r, False) for r, _ in hist]
        import random as _r
        tumble = _r.Random()                                 # its own stream: never the game's dice
        spots = []
        for i, ((who, face, tot, target, res, by), fresh) in enumerate(hist):
            x = 470 - 34 - (len(hist) - 1 - i) * 90
            spots.append((x, who, face, tot, target, res, fresh, by))

        self._tray_gen = gen = getattr(self, '_tray_gen', 0) + 1

        def frame(k):
            if not cv.winfo_exists() or self._tray_gen != gen or self._pending_roll:
                return
            cv.delete('all')
            for x, who, face, tot, target, res, fresh, by in spots:
                body, ink, crit = self.dice_for(who)
                settled = k >= 6 or not fresh
                shown = face if settled else tumble.randint(1, 20)
                dy = 0 if settled else tumble.randint(-3, 3)
                if not fresh:
                    body = tuple(int(v * 0.75) for v in body)        # older dice sit back a little
                self.draw_d20(cv, x, 26 + dy, 22, shown, body, ink, crit)
                if settled:
                    col = C['green'] if res == 'win' else (C['red'] if res == 'lose' else C['dim'])
                    label = (by if len(by) <= 11 else by[:10] + '.') + ('  %d' % tot if tot is not None else '')
                    cv.create_text(x, 57, text=label, fill=col, font=('Segoe UI', 8, 'bold'))
            if k < 6:
                self.root.after(55, lambda: frame(k + 1))
        frame(0 if self.settings.get('TypeOut', True) else 6)

    def rolls_for_me(self, cmd):
        """Does this choice roll a d20 for someone the player is playing? (Only then does the die wait for a click.)"""
        st = self.state
        m = game.mode(st)
        verb = cmd.split(' ', 1)[0]
        if m == 'fight':
            cur = fight.member(st, fight.current(st))
            if cur is not None and cmd == 'bot' and cur.get('Bot') and cur['Id'] not in st['Driving']:
                if not self.settings.get('RollForCompanions'):    # 1.9.40 (backlog #10): a companion's d20 can wait too
                    return False
                cmd = fight.bot_command(st)                 # the pick never rolls (fight.options is plain arithmetic)
                verb = cmd.split(' ', 1)[0]
            elif cur is None or (cur.get('Bot') and cur['Id'] not in st['Driving']):
                return False
            foes = {x['Id'] for x in (st.get('Fight') or {}).get('Foes', [])}
            return verb in ('attack', 'talk', 'flee', 'deathsave') or (verb == 'power' and cmd.split()[-1] in foes)
        if m == 'puzzle':
            return verb == 'hint'
        label = (getattr(self, '_opt_labels', {}) or {}).get(cmd, '')
        return bool(re.search(r' DC \d+, \d+%\]', label))

    def await_roll(self, cmd):
        """Roll my own dice: the hero's die sits in the tray until it is clicked (or Space is pressed). Esc puts it down."""
        cv = self.tray
        st = self.state
        who = ''
        if game.mode(st) == 'fight':
            cur = fight.member(st, fight.current(st))
            who = cur['Name'] if cur else ''
        else:
            lab = self._opt_labels.get(cmd, '')
            mm = re.search(r'\[(\w+) ', lab)
            who = mm.group(1) if mm else (st['Party'][0]['Name'] if st.get('Party') else '')
        body, ink, crit = self.dice_for(who)
        self._pending_roll = cmd
        self._tray_gen = getattr(self, '_tray_gen', 0) + 1     # any dice still tumbling stop
        cv.delete('all')
        self.draw_d20(cv, 470 - 34, 28, 25, 20, body, ink, crit, glow=True, tag='die')
        cv.create_text(470 - 74, 20, anchor='e', text='%s: click the die to roll' % (who or 'Your'), fill=C['amber'], font=('Segoe UI', 10, 'bold'))
        cv.create_text(470 - 74, 40, anchor='e', text='(Space rolls, Esc puts it down)', fill=C['dim'], font=('Segoe UI', 8))
        cv.tag_bind('die', '<Button-1>', lambda e: self.roll_now())
        cv.config(cursor='hand2')
        cv.focus_set()                                      # Space must roll the die, never press a focused reply button
        self.root.bind('<space>', lambda e: self.roll_now())
        self.root.bind('<Escape>', lambda e: self.roll_cancel())

        def pulse(k=0):
            if self._pending_roll != cmd or not cv.winfo_exists():
                return
            cv.move('die', 0, -2 if k % 2 == 0 else 2)
            self.root.after(260, lambda: pulse(k + 1))
        pulse()

    def roll_now(self):
        cmd, self._pending_roll = self._pending_roll, None
        self.root.unbind('<space>')
        self.tray.config(cursor='')
        if cmd:
            self._rolling = True
            try:
                self.do(cmd)
            finally:
                self._rolling = False

    def roll_cancel(self):
        cmd = self._pending_roll
        self._pending_roll = None
        if cmd == 'bot':                                    # a companion's die put down: they roll it themselves, or the fight stops
            self.root.unbind('<space>')
            self.tray.config(cursor='')
            self._rolling = True
            try:
                return self.do('bot')
            finally:
                self._rolling = False
        self.root.unbind('<space>')
        self.tray.config(cursor='')
        self.tray.delete('all')
        self.root.bind('<Escape>', lambda e: self.hush())

    # ------------------------------------------------------------ 1.9.25: the camp (owner 23:27: "a graphical camp ... like Solasta, but in our graphics")
    def camp_scene(self, cv, W, H, night=True, watch=None):
        """The party round a fire: night sky (or the grey of a day), the fire flickering, each member sitting in the
        ring with their own face, a tent behind. watch: (roll, chance, quiet) to show the night watch's die."""
        import random as _r
        r = _r.Random(7)
        cv.delete('all')
        cv._imgs = []
        top, low = ('#0c0e18', '#2a2030') if night else ('#4a4038', '#8a6a50')
        for k in range(10):
            y0, y1 = int(H * 0.62 * k / 10), int(H * 0.62 * (k + 1) / 10) + 1
            a, b = [int(top[i:i + 2], 16) for i in (1, 3, 5)], [int(low[i:i + 2], 16) for i in (1, 3, 5)]
            col = '#%02x%02x%02x' % tuple(int(p + (q - p) * k / 9.0) for p, q in zip(a, b))
            cv.create_rectangle(0, y0, W, y1, fill=col, outline='')
        if night:
            for _ in range(70):
                x, y = r.randrange(W), r.randrange(int(H * 0.55))
                cv.create_rectangle(x, y, x + 1, y + 1, fill=r.choice(('#ffffff', '#c8d0e0', '#8890a0')), outline='')
            cv.create_oval(W - 120, 24, W - 90, 54, fill='#d8d4c0', outline='')       # the moon
            cv.create_oval(W - 112, 22, W - 86, 50, fill=top, outline='')
        hz = int(H * 0.62)
        x = 0
        while x < W:                                       # the ruins on the horizon
            bw, bh = r.randint(20, 60), r.randint(6, 40)
            cv.create_rectangle(x, hz - bh, x + bw, hz, fill='#0a0806' if night else '#3a3028', outline='')
            x += bw + r.randint(4, 30)
        cv.create_rectangle(0, hz, W, H, fill='#1c1612' if night else '#4a3c2e', outline='')
        cx, cy = W // 2, hz + (H - hz) // 2 + 6
        cv.create_oval(cx - 150, cy - 40, cx + 150, cy + 50, fill='#2a1e14' if night else '#5a4836', outline='')   # the firelight on the ground
        cv.create_polygon(cx + 170, cy - 20, cx + 220, cy - 80, cx + 270, cy - 20, fill='#5a4a36', outline='#3a2e22')   # a tent
        cv.create_line(cx + 220, cy - 80, cx + 220, cy - 20, fill='#3a2e22')
        party = [m for m in self.state['Party'] if not m.get('Dead')]
        n = max(1, len(party))
        import math
        for i, m in enumerate(party):                       # the ring round the fire
            a = math.radians(200 + (140.0 * i / max(1, n - 1) if n > 1 else 70))
            px, py = cx + int(130 * math.cos(a)), cy - 10 + int(36 * math.sin(a)) * -1
            img = self.face(m, 64) or pixel.image(pixel.hero_shape(m), 'hero', pixel.HERO_TINTS.get(m['Role'], '#8a6a4a'), zoom=4)
            cv._imgs.append(img)
            cv.create_image(px, py - 20, image=img)
            cv.create_text(px, py + 20, text=m['Name'], fill=C['amber'], font=('Segoe UI', 9, 'bold'))
            cv.create_rectangle(px - 30, py + 30, px + 30, py + 35, fill='#3a2a22', outline='', tags='hp_' + m['Id'])
        for dx in (-14, 0, 14):                             # the logs
            cv.create_line(cx + dx - 10, cy + 14, cx + dx + 10, cy + 4, fill='#4a3020', width=4)

        def flame(k=0):
            if not cv.winfo_exists():
                return
            cv.delete('flame')
            fr = _r.Random(k)
            for j in range(5):
                h = fr.randint(18, 40)
                w = fr.randint(6, 12)
                x0 = cx - 18 + j * 9 + fr.randint(-2, 2)
                col = ('#ff9a30', '#ffcf50', '#ff6a20', '#ffe080', '#ff8030')[j]
                cv.create_polygon(x0 - w // 2, cy + 6, x0, cy + 6 - h, x0 + w // 2, cy + 6, fill=col, outline='', tags='flame')
            for _ in range(4):                               # sparks
                sx, sy = cx + fr.randint(-20, 20), cy - fr.randint(36, 80)
                cv.create_rectangle(sx, sy, sx + 2, sy + 2, fill='#ffb040', outline='', tags='flame')
            self.root.after(120, lambda: flame(k + 1))
        flame()
        if watch:
            roll, chance, quiet = watch
            body, ink, crit = (200, 190, 170), (40, 30, 20), (255, 210, 80)
            self.draw_d20(cv, 70, 70, 30, roll, body, ink, crit)
            cv.create_text(120, 52, anchor='w', text='NIGHT WATCH', fill=C['amber'], font=FB)
            cv.create_text(120, 74, anchor='w', text='d20 %d: %d or less meets something.' % (roll, chance), fill=C['text'], font=F)
            cv.create_text(120, 96, anchor='w', text='A quiet night.' if quiet else 'Something is out there...', fill=C['green'] if quiet else C['red'], font=FB)
        return cx, cy

    def camp_hp(self, cv, before, after):
        """The HP bars under each face fill from before to after."""
        def step(k):
            if not cv.winfo_exists():
                return
            for m in self.state['Party']:
                items = cv.find_withtag('hp_' + m['Id'])
                if not items:
                    continue
                x0, y0, x1, y1 = cv.coords(items[0])
                b, a, top = before.get(m['Id'], m['Hp']['cur']), after.get(m['Id'], m['Hp']['cur']), max(1, m['Hp']['max'])
                v = b + (a - b) * min(1.0, k / 12.0)
                cv.delete('hpf_' + m['Id'])
                cv.create_rectangle(x0, y0, x0 + (x1 - x0) * v / top, y1, fill='#5fae4f', outline='', tags='hpf_' + m['Id'])
                cv.delete('hpt_' + m['Id'])
                cv.create_text((x0 + x1) / 2, y1 + 9, text='%d/%d' % (int(round(v)), top), fill=C['text'], font=('Consolas', 8), tags='hpt_' + m['Id'])
            if k < 12:
                self.root.after(80, lambda: step(k + 1))
        step(0)

    def camp_window(self, lines, hp_before):
        """A long rest (or a night on the road) as a camp: the fire, the party, the night watch's roll, HP filling.
        A short rest shows the same camp by day."""
        night = any(l and (l.startswith('You rest through the night') or 'Night watch' in l) for l in lines)
        watch = None
        for l in lines:
            m = re.search(r'Night watch \([^)]*\): d20 (\d+), (\d+) or less meets something\. (Something is out there|Quiet)', l or '')
            if m:
                watch = (int(m.group(1)), int(m.group(2)), m.group(3) == 'Quiet')
        w = tk.Toplevel(self.root, bg=C['bg'])
        w.title('Camp' if night else 'A short rest')
        w.transient(self.root)
        W, H = 820, 420
        cv = tk.Canvas(w, width=W, height=H, bg='#0c0e18', highlightthickness=0)
        cv.pack()
        self.camp_scene(cv, W, H, night, watch)
        self.camp_hp(cv, hp_before, {m['Id']: m['Hp']['cur'] for m in self.state['Party']})
        said = [l for l in lines if l and not dice.is_roll(l)][:3]
        self.label(w, ' '.join(said)[:300], F, C['text'], wraplength=780).pack(anchor='w', padx=14, pady=(8, 0))
        row = tk.Frame(w, bg=C['bg'])
        row.pack(fill='x', padx=14, pady=10)
        v = tk.BooleanVar(master=w, value=bool(self.settings.get('CampScreen', True)))
        w._v = v
        tk.Checkbutton(row, text='Show the camp after each rest', variable=v, bg=C['bg'], fg=C['dim'], selectcolor=C['panel'], activebackground=C['bg'],
                       command=lambda: self.apply_setting('CampScreen', bool(v.get()))).pack(side='left')
        go = 'On your feet' if not night else ('Morning' if not watch or watch[2] else 'To arms!')
        b = self.button(row, go + '  (Enter)', w.destroy, accent=True)
        b.pack(side='right')
        w.bind('<Return>', lambda e: w.destroy())
        w.bind('<Escape>', lambda e: w.destroy())
        w.focus_set()
        return w

    def short_rest_window(self):
        """The short rest as a screen (Solasta's way): who gets what back, before you commit to it."""
        if not self.state or game.mode(self.state) != 'story':
            return
        w = tk.Toplevel(self.root, bg=C['bg'])
        w.title('Short rest')
        w.transient(self.root)
        W, H = 820, 420
        cv = tk.Canvas(w, width=W, height=H, highlightthickness=0)
        cv.pack()
        self.camp_scene(cv, W, H, night=False)
        now = {m['Id']: m['Hp']['cur'] for m in self.state['Party']}
        gain = {m['Id']: min(m['Hp']['max'], m['Hp']['cur'] + m['Hp']['max'] // 2) for m in self.state['Party'] if not m.get('Dead')}
        self.camp_hp(cv, now, now)
        box = tk.Frame(w, bg=C['bg'])
        box.pack(fill='x', padx=14, pady=(8, 0))
        for m in self.state['Party']:
            if m.get('Dead'):
                continue
            used = [k for k, v in (m.get('Uses') or {}).items() if v]
            bits = ['HP %d -> %d' % (m['Hp']['cur'], gain[m['Id']])]
            if used:
                bits.append('powers back: %s' % ', '.join(used))
            if m.get('WindUsed'):
                bits.append('Second Wind back')
            if m['Role'] == 'psion':
                bits.append('psi back to %d' % (m['Level'] + rules.amod(m, 'WIS')))
            self.label(box, '%s:  %s' % (m['Name'], ';  '.join(bits)), F, C['text']).pack(anchor='w')
        row = tk.Frame(w, bg=C['bg'])
        row.pack(fill='x', padx=14, pady=10)

        def go():
            w.destroy()
            self.do('rest short')
        self.button(row, 'Rest a while  (Enter)', go, accent=True).pack(side='right')
        self.button(row, 'Not now', w.destroy).pack(side='right', padx=6)
        self.label(row, 'Half your HP back, powers and Second Wind restored.', F, C['dim']).pack(side='left')
        w.bind('<Return>', lambda e: go())
        w.bind('<Escape>', lambda e: w.destroy())
        w.focus_set()
        return w

    # ------------------------------------------------------------ 1.9.28: victory (Phantasy Star as the guide)
    def victory_window(self, lines, foes, xp_before):
        """The fight is won: the beaten foes, the XP, each hero's XP bar filling (and LEVEL UP when it does), and what
        was found. Enter goes on."""
        w = tk.Toplevel(self.root, bg=C['bg'])
        w.title('Victory')
        w.transient(self.root)
        W, H = 760, 360
        cv = tk.Canvas(w, width=W, height=H, bg='#120e0b', highlightthickness=0)
        cv.pack()
        cv._imgs = []
        for k in range(0, H, 4):                              # scanlines, for the old-console feel
            cv.create_line(0, k, W, k, fill='#17120e')
        title = cv.create_text(W // 2, 34, text='VICTORY', fill=C['amber'], font=('Georgia', 26, 'bold'))
        m = next((re.search(r'THE FIGHT IS WON\. (\d+) XP(?: \((\d+) each\))?', l) for l in lines if l and l.startswith('THE FIGHT IS WON')), None)
        xp, each = (int(m.group(1)), int(m.group(2) or m.group(1))) if m else (0, 0)
        cv.create_text(W // 2, 66, text='%d XP%s' % (xp, ('  (%d each)' % each) if each != xp else ''), fill=C['text'], font=('Segoe UI', 12, 'bold'))
        beaten = [x for x in foes if not x.get('Status', {}).get('fled')][:6]
        for i, x in enumerate(beaten):                        # the beaten, greyed, in a row
            img = pixel.image(pixel.shape_for(x['Name']), 'foe', '#5a5450', zoom=3)
            cv._imgs.append(img)
            bx = W // 2 - (len(beaten) - 1) * 32 + i * 64
            cv.create_image(bx, 112, image=img)
            cv.create_line(bx - 18, 96, bx + 18, 128, fill=C['red'], width=2)
        party = [c for c in self.state['Party'] if not c.get('Dead') and not c.get('Temp')]
        bars = []
        for i, c in enumerate(party[:4]):
            y = 160 + i * 46
            face = self.face(c, 40) or pixel.image(pixel.hero_shape(c), 'hero', pixel.HERO_TINTS.get(c['Role'], '#8a6a4a'), zoom=2)
            cv._imgs.append(face)
            cv.create_image(60, y + 18, image=face)
            cv.create_text(92, y + 8, anchor='w', text=c['Name'], fill=C['amber'], font=('Segoe UI', 10, 'bold'))
            old_xp, old_lv = xp_before.get(c['Id'], (c.get('Xp', 0), c['Level']))
            lo, hi = game.XP[old_lv - 1], game.XP[min(19, old_lv)]
            cv.create_rectangle(92, y + 20, 560, y + 30, fill='#3a2a22', outline='')
            bar = cv.create_rectangle(92, y + 20, 92, y + 30, fill='#6a8ac0', outline='')
            txt = cv.create_text(570, y + 25, anchor='w', text='', fill=C['text'], font=('Consolas', 9))
            bars.append((bar, txt, old_xp, c.get('Xp', 0), lo, hi, c['Level'] > old_lv, y))
        found = [l for l in lines if l and not dice.is_roll(l) and not l.startswith(('THE FIGHT', 'LEVEL UP', '--', '==')) and
                 re.search(r'\b(find|found|take|loot|salvage|pick up|\+\d)', l, re.I)][:3]
        if found:
            cv.create_text(W // 2, H - 22, text=' '.join(found)[:110], fill=C['green'], font=('Segoe UI', 10))

        def step(k):
            if not cv.winfo_exists():
                return
            t = min(1.0, k / 20.0)
            for bar, txt, a, b, lo, hi, up, y in bars:
                v = a + (b - a) * t
                frac = max(0.0, min(1.0, (v - lo) / float(max(1, hi - lo))))
                cv.coords(bar, 92, y + 20, 92 + int(468 * frac), y + 30)
                cv.itemconfig(txt, text='%d / %d' % (int(v), hi))
                if up and t >= 1.0:
                    cv.create_text(330, y + 8, anchor='w', text='LEVEL UP!', fill='#ffcf50', font=('Segoe UI', 10, 'bold'))
            cv.itemconfig(title, fill=(C['amber'], '#ffcf50')[k % 2] if k < 12 else C['amber'])
            if k < 20:
                self.root.after(50, lambda: step(k + 1))
        step(0)
        row = tk.Frame(w, bg=C['bg'])
        row.pack(fill='x', padx=14, pady=8)
        v = tk.BooleanVar(master=w, value=bool(self.settings.get('VictoryScreen', True)))
        w._v = v
        tk.Checkbutton(row, text='Show this after each won fight', variable=v, bg=C['bg'], fg=C['dim'], selectcolor=C['panel'], activebackground=C['bg'],
                       command=lambda: self.apply_setting('VictoryScreen', bool(v.get()))).pack(side='left')
        self.button(row, 'Onward  (Enter)', w.destroy, accent=True).pack(side='right')
        w.bind('<Return>', lambda e: w.destroy())
        w.bind('<Escape>', lambda e: w.destroy())
        w.focus_set()
        return w

    # ------------------------------------------------------------ 1.9.25: your own face (the Look step)
    def form_image(self, f, size):
        """A Tk image of a form (form.py), blown up by a whole number to fit size. Cached."""
        z = max(1, int(size) // 32)
        key = (repr(sorted(f.items())), z)
        cache = self.__dict__.setdefault('_form_cache', {})
        if key not in cache:
            g = form.grid(f)
            img = tk.PhotoImage(width=32, height=32)
            img.put(' '.join('{' + ' '.join('#%02x%02x%02x' % c for c in row) + '}' for row in g))
            cache[key] = img.zoom(z, z) if z > 1 else img
            if len(cache) > 200:
                cache.pop(next(iter(cache)))
        return cache[key]

    def face(self, c, size):
        """Whose face to show: a painted picture made for this very person wins, then the look chosen in the
        character maker, then the stock picture for the origin and role. None with pictures off."""
        if not self.settings.get('Pictures', True):
            return None
        own = art.find('portrait', c.get('Id') if c.get('Id') not in (None, 'you') else '', c.get('Name', ''))
        if own:
            return art.image(own, size, size)
        if c.get('Form'):
            try:
                return self.form_image(c['Form'], size)
            except (tk.TclError, KeyError, TypeError):
                pass
        return art.image(art.portrait(c), size, size)

    # ------------------------------------------------------------ 1.9.23: hover pop-ups (owner 23:06, MagicSim's card links)
    def describe(self, name):
        """(title, kind, [lines]) for a named thing, a place on the map, or None."""
        d = glossary.describe(name)
        if d is None and self.state and name:
            try:
                mp = mapview.load()
                kn = mapview.known(self.state, mp)
                p = next((q for q in mp['Places'] if q['Name'].lower() == name.lower() or (name == 'the Hollow' and q['Id'] == 'hollow')), None)
                if p is not None:
                    how = {'seen': 'You have been there.', 'rumor': 'You have only heard of it.'}.get(kn.get(p['Id']), 'Not on your map yet.')
                    d = (p['Name'], 'Place' + (' (town)' if p.get('Town') else ''), [how, 'Click to open the map (Ctrl+M).'])
            except Exception:
                d = None
        return d

    def pop(self, name, x, y, pin=False, extra=None):
        """A small card about a thing, beside the mouse. pin=True: its own window that stays until closed."""
        d = self.describe(name)
        if d is None:
            return None
        title, kind, lines = d
        lines = list(lines) + list(extra or [])
        win = tk.Toplevel(self.root, bg=C['amber'])
        if pin:
            win.title(title)
            win.bind('<Escape>', lambda e: win.destroy())
        else:
            win.overrideredirect(True)
            try:
                win.attributes('-topmost', True)
            except tk.TclError:
                pass
        box = tk.Frame(win, bg=C['panel'])
        box.pack(padx=2, pady=2)
        tk.Label(box, text=title, bg=C['panel'], fg=C['rust2'], font=('Georgia', 12, 'bold'), anchor='w').pack(fill='x', padx=10, pady=(8, 0))
        tk.Label(box, text=kind, bg=C['panel'], fg=C['dim'], font=('Segoe UI', 9, 'italic'), anchor='w').pack(fill='x', padx=10)
        for l in lines:
            if l:
                tk.Label(box, text=l, bg=C['panel'], fg=C['text'], font=('Segoe UI', 10), justify='left', anchor='w', wraplength=340).pack(fill='x', padx=10, pady=(4, 0))
        tk.Frame(box, bg=C['panel'], height=8).pack()
        win.update_idletasks()
        sw, sh = win.winfo_screenwidth(), win.winfo_screenheight()
        x = min(x + 16, sw - win.winfo_reqwidth() - 8)
        y = y + 14 if y + 14 + win.winfo_reqheight() < sh - 40 else y - win.winfo_reqheight() - 10
        win.geometry('+%d+%d' % (x, y))
        if self.settings.get('Reader') and pin:
            self.say('%s. %s. %s' % (title, kind, ' '.join(lines)))
        return win

    def _hover_state(self):
        if getattr(self, '_hov', None) is None:
            self._hov = {'win': None, 'job': None, 'key': None}
        return self._hov

    def pop_close(self, _=None):
        h = self._hover_state()
        if h['job']:
            try:
                self.root.after_cancel(h['job'])
            except tk.TclError:
                pass
            h['job'] = None
        if h['win'] is not None:
            try:
                h['win'].destroy()
            except tk.TclError:
                pass
        h['win'], h['key'] = None, None

    def pop_soon(self, key, name, x, y, extra=None):
        """Rest the mouse on a thing for a third of a second and its card pops up; move off and it goes."""
        h = self._hover_state()
        if key == h['key'] and (h['win'] is not None or h['job']):
            return
        self.pop_close()
        h['key'] = key

        def show():
            h['job'] = None
            if h['key'] == key:
                h['win'] = self.pop(name, x, y, extra=extra)
        h['job'] = self.root.after(300, show)

    def link_text(self, t, tag):
        """Hover a tagged name in a Text for its card; click it to keep the card open (a place opens the map)."""
        def at(e):
            idx = t.index('@%d,%d' % (e.x, e.y))
            r = t.tag_prevrange(tag, idx + '+1c')
            if not r or t.compare(idx, '>=', r[1]) or t.compare(idx, '<', r[0]):
                return None
            return t.get(*r)

        def move(e):
            name = at(e)
            if name:
                t.config(cursor='hand2')
                self.pop_soon((str(t), tag, name), name, e.x_root, e.y_root)

        def leave(e):
            t.config(cursor='')
            self.pop_close()

        def click(e):
            name = at(e)
            if not name:
                return
            self.pop_close()
            if tag == 'place' and glossary.describe(name) is None:
                self.world_map()
            else:
                self.pop(name, e.x_root, e.y_root, pin=True)
        t.tag_bind(tag, '<Motion>', move, add='+')
        t.tag_bind(tag, '<Leave>', leave, add='+')
        t.tag_bind(tag, '<Button-1>', click, add='+')
        t.bind('<MouseWheel>', self.pop_close, add='+')

    def hover_item(self, cv, tag, name, extra=None):
        """Hover a drawn thing on a canvas (a tile, a foe, a slot) for its card."""
        cv.tag_bind(tag, '<Enter>', lambda e: self.pop_soon((str(cv), tag), name, e.x_root, e.y_root, extra), add='+')
        cv.tag_bind(tag, '<Leave>', self.pop_close, add='+')
        cv.tag_bind(tag, '<Button-1>', self.pop_close, add='+')

    def hover_widget(self, w, name, extra=None):
        w.bind('<Enter>', lambda e: self.pop_soon((str(w),), name, e.x_root, e.y_root, extra), add='+')
        w.bind('<Leave>', self.pop_close, add='+')
        w.bind('<Button-1>', self.pop_close, add='+')

    def mark_terms(self, t, start='1.0'):
        """Underline every named thing in a Text (the sheet, the guide) so it can be hovered."""
        t.tag_config('term', underline=True)
        text = t.get(start, 'end')
        rx = [glossary.pattern(), re.compile(r'\b(STR|DEX|CON|INT|WIS|CHA|AC|HP|XP|Rads|Proficiency|Speed)\b')]
        for r in rx:
            for m in r.finditer(text):
                t.tag_add('term', '%s+%dc' % (start, m.start()), '%s+%dc' % (start, m.end()))
        self.link_text(t, 'term')

    def show(self, lines):
        self.log.config(state='normal')
        start = self.log.index('end-1c')
        big = any(l and l.startswith('== ') for l in lines)      # a new place or act: worth typing out
        for l in lines:
            if l is None:
                continue
            tag = None
            if dice.is_roll(l):
                tag = 'roll'
            elif l.startswith('TUTOR>') or l.startswith('TIP:'):
                tag = 'tutor'
            elif l.startswith('> '):
                tag = 'reply'
            elif l.startswith('== '):
                tag, l = 'head', l.strip('= ')
            elif l.startswith('QUEST') or l.startswith('THE FIGHT') or l.startswith('A FIGHT'):
                tag = 'quest'
            elif l.startswith('LEVEL UP') or l.startswith('+ '):
                tag = 'level'
            elif l.startswith('-- '):
                tag = 'sys'
            elif re.search(r' takes \d+|is DOWN|Everything goes dark|rads \(now', l):
                tag = 'hurt'
            at = self.log.index('end-1c')
            self.log.insert('end', l + '\n', tag or ())
            if tag == 'roll':
                for word, t in (('SUCCESS', 'win'), ('HIT', 'win'), ('CRITICAL', 'win'), ('FAILED', 'lose'), ('MISS', 'lose'), ('natural 1', 'lose'), ('natural 20', 'win')):
                    i = l.find(word)
                    if i >= 0:
                        self.log.tag_add(t, '%s+%dc' % (at, i), '%s+%dc' % (at, i + len(word)))
            elif tag in (None, 'tutor'):
                for m in self.place_names().finditer(l):
                    self.log.tag_add('place', '%s+%dc' % (at, m.start()), '%s+%dc' % (at, m.end()))
            if tag in (None, 'tutor', 'hurt', 'quest', 'level', 'reply'):
                for m in glossary.pattern().finditer(l):
                    self.log.tag_add('term', '%s+%dc' % (at, m.start()), '%s+%dc' % (at, m.end()))
                    if self.state and 'ui-hover' not in self.state.get('TutorSeen', []):
                        self.root.after(30, lambda: self.ui_tip('ui-hover'))
        if int(float(self.log.index('end'))) > 4000:       # keep the window quick: the full story is in 'The story so far'
            self.log.delete('1.0', '1000.0')
            start = '1.0'
        if self.typing and self.settings.get('TypeOut', True):
            self.log.tag_add('veil', start, 'end')         # still typing the scene: what follows (a tip) waits its turn, never lands mid-line
            self.typing['end'] = self.log.index('end')
        elif big and self.settings.get('TypeOut', True):
            self.log.tag_add('veil', start, 'end')
            self.typing = {'at': start, 'end': self.log.index('end'), 'start': start}
            self.root.after(15, self._type_more)
        self.log.config(state='disabled')
        self.log.see('end')
        self.log.see(start)                                # the start of what just happened stays in view

    def _type_more(self):
        """Lift the veil a few letters at a time: big moments type themselves out. Any key or click finishes."""
        t = self.typing
        if not t:
            return
        try:
            nxt = self.log.index('%s+6c' % t['at'])
            self.log.tag_remove('veil', t['at'], nxt)
            t['at'] = nxt
            self.log.see(nxt)                              # AF-50 (Pat 12-06): the typing runs past the bottom; the pane follows it down
            if self.log.compare(nxt, '>=', t['end']):
                self.typing = None
                return
            self.root.after(12, self._type_more)
        except tk.TclError:
            self.typing = None

    def finish_typing(self):
        if self.typing:
            start = self.typing.get('start')
            try:
                self.log.tag_remove('veil', '1.0', 'end')
                self.log.see('end')                        # AF-50: the whole scene now shows: the newest line in view,
                if start:
                    self.log.see(start)                    # and the scene's first line too when it fits
            except tk.TclError:
                pass
            self.typing = None

    def _watchdog(self, root):
        """1.9.47 (owner 12-02 08:59, "Ashfall (Not Responding)" after a long rest, not seen here): when the window stops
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
                if stalled > 8 and self._beat != logged:
                    logged = self._beat
                    try:
                        import traceback
                        frames = sys._current_frames()
                        with open(os.path.join(ROOT, 'hang-log.txt'), 'a', encoding='utf-8') as h:
                            h.write('\n=== %s  Ashfall %s, Python %s: the window has not answered for %d s. Last command: %s\n' % (
                                _t.strftime('%Y-%m-%d %H:%M:%S'), getattr(sys.modules.get('ashfall'), 'VERSION', '?'), sys.version.split()[0], stalled, self._last_cmd))
                            h.write(''.join(traceback.format_stack(frames.get(main))) if main in frames else '(no stack)\n')
                            for ident, fr in frames.items():
                                if ident != main:
                                    h.write('--- thread %s\n%s' % (ident, ''.join(traceback.format_stack(fr)[-4:])))
                    except Exception:
                        pass
        threading.Thread(target=watch, daemon=True).start()

    def do(self, cmd):
        self._last_cmd = cmd
        if not self.state or getattr(self, '_cut', None):    # 1.9.58: a cut scene playing takes no choice
            return
        if cmd == 'bot' and (game.mode(self.state) != 'fight' or not any(c == 'bot' for _, c in game.options(self.state))):
            return                                          # 1.9.24: a bot's timer from a fight that is over (or a game since loaded) does nothing;
                                                            # 1.9.66 (GEM-507): nor does one that comes due in a turn that is yours
        if self.settings.get('RollMyself') and not getattr(self, '_rolling', False) and self.rolls_for_me(cmd):
            return self.await_roll(cmd)                     # 1.9.25: the die waits for your click
        if cmd.startswith('rest') and game.mode(self.state) != 'story':
            return
        before = (self.state['Module'], self.state['Day'])
        quests_done = sum(1 for v in self.state.get('Quests', {}).values() if v == 'done')     # AF-53: a quest done saves too
        snap = sound.snapshot(self.state)
        self.hush()
        self.finish_typing()
        self.log.tag_add('old', '1.0', 'end')               # what came before goes quiet; what just happened is bright
        hp_before = self.hp_now()
        f_before = self.state.get('Fight') or {}
        foes_before = [dict(x) for x in f_before.get('Foes', [])] if game.mode(self.state) == 'fight' else []
        xp_before = {c['Id']: (c.get('Xp', 0), c['Level']) for c in self.state['Party']}
        if self.state['Module'] not in ('gm', 'road'):
            self.state['LastPlace'] = self.state['Module']   # 1.9.34: the last real place you stood in (the gate is a GM scene)
        travel_before = bool(self.state.get('Travel'))
        lines = game.command(self.state, cmd)
        if self.state.get('Travel') and not travel_before:
            self.state['Travel'].setdefault('From', self.state.get('LastPlace', ''))   # where the journey began, for the road strip
        self._last_lines = lines                            # 1.9.30: the battle screen reads who struck whom
        if game.mode(self.state) == 'story' and self.settings.get('Autosave', True) and (
                (self.state['Module'], self.state['Day']) != before or sum(1 for v in self.state.get('Quests', {}).values() if v == 'done') > quests_done):
            if self.autosave():                             # AF-53 (Pat, 12-06): the player SEES that it saved, and where to find it
                lines = list(lines) + ['Autosaved. (Continue on the title screen picks it up.)']
        self.show(lines)
        self.play_sounds(snap, lines)
        self.tray_show(lines)
        self.flash = {k for k, v in self.hp_now().items() if v < hp_before.get(k, v)}     # whose bar flashes red this move
        self.render()
        if cmd != 'bot':
            self.read_lines(lines)
        if self.settings.get('CampScreen', True) and self.settings.get('Pictures', True) and \
                any(l and (l.startswith('You rest through the night') or 'Night watch' in l or l.startswith('A short rest')) for l in lines):
            self.camp_window(lines, hp_before)               # 1.9.25: the camp, drawn (owner 23:27)
        if foes_before and self.settings.get('VictoryScreen', True) and self.settings.get('Pictures', True) and \
                any(l and l.startswith('THE FIGHT IS WON') for l in lines):
            self.victory_window(lines, foes_before, xp_before)   # 1.9.28: the win, drawn
        if 'campaign-complete' in self.state['Flags'] and 'credits-shown' not in self.state['Flags']:
            self.state['Flags'].append('credits-shown')
            self.credits()

    def hp_now(self):
        st = self.state
        out = {c['Id']: c['Hp']['cur'] for c in st['Party']} if st else {}
        if st and st.get('Fight'):
            out.update({x['Id']: x['Hp'] for x in st['Fight']['Foes']})
        return out

    def play_sounds(self, snap, lines):
        """Effects for what just happened, and the ambience for where you are (sound.py)."""
        try:
            effects, amb = sound.cues(snap, sound.snapshot(self.state), lines)
            on = bool(self.settings.get('Sound', True))
            for name in effects[:1]:                  # one effect at a time: winsound plays one, and the first is the one that matters
                sound.effect(SOUNDS, name, on and bool(self.settings.get('Effects', True)))
            self.ambience(amb)
        except Exception:
            pass

    def ambience(self, amb=None):
        """The background loop for where you are, at the Ambience share of the system volume; silence if sound is off."""
        try:
            if amb is None:
                amb = sound.place_sound(sound.snapshot(self.state)) if self.state else ''
            vol = int(self.settings.get('Ambience', 50))
            mus = int(self.settings.get('Music', 30)) if self.settings.get('Sound', True) else 0
            fighting = bool(self.state) and game.mode(self.state) == 'fight'
            if fighting and mus > 0:                        # 1.9.26: a fight has its own tune
                sound.loop(SOUNDS, '', True, 0, sound.BATTLE, mus)
            elif amb and (vol > 0 or mus > 0) and self.settings.get('Sound', True):
                sound.loop(SOUNDS, amb, True, vol, sound.MUSIC.get(amb) if mus > 0 else None, mus)
            else:
                sound.stop()
        except Exception:
            pass

    def _sound_menu(self):
        for k, v in (('Sound', getattr(self, 'v_sound', None)), ('Effects', getattr(self, 'v_effects', None))):
            if v is not None:
                v.set(bool(self.settings.get(k, True)))
        if getattr(self, 'v_amb', None) is not None:
            self.v_amb.set(int(self.settings.get('Ambience', 50)))
        if getattr(self, 'v_mus', None) is not None:
            self.v_mus.set(int(self.settings.get('Music', 30)))

    def toggle_sound(self, *_):
        self.settings['Sound'] = not self.settings.get('Sound', True)
        self.save_settings()
        self._sound_menu()
        self.draw_ribbon()
        self.ambience()

    def toggle_effects(self, *_):
        self.settings['Effects'] = not self.settings.get('Effects', True)
        self.save_settings()
        self._sound_menu()
        self.draw_ribbon()

    def set_ambience(self, vol):
        self.settings['Ambience'] = int(vol)
        sound.stop()
        self.save_settings()
        self._sound_menu()
        self.draw_ribbon()
        self.ambience()

    def cycle_ambience(self):
        steps = list(settings_mod.LEVELS)
        cur = int(self.settings.get('Ambience', 50))
        self.set_ambience(steps[(steps.index(cur) + 1) % len(steps)] if cur in steps else 50)

    def set_music(self, vol):
        """1.9.46 (owner 12-02 08:23): music has its own levels, off 30 50 70 100."""
        if int(vol):
            self.settings['MusicWas'] = int(vol)
        self.settings['Music'] = int(vol)
        sound.stop()
        self.save_settings()
        self._sound_menu()
        self.draw_ribbon()
        self.ambience()

    def cycle_music(self):
        steps = list(settings_mod.LEVELS)
        cur = int(self.settings.get('Music', 30))
        self.set_music(steps[(steps.index(cur) + 1) % len(steps)] if cur in steps else 30)

    def toggle_style(self, *_):
        """1.9.48: the soft sound or the first, 8-bit one."""
        self.settings['SoundStyle'] = 'soft' if self.settings.get('SoundStyle') == 'chip' else 'chip'
        sound.STYLE = self.settings['SoundStyle']
        sound.stop()
        self.save_settings()
        self.draw_ribbon()
        self.ambience()
        if self.settings.get('Effects', True) and self.settings.get('Sound', True):
            sound.effect(SOUNDS, 'quest')                   # a sample of the new style

    def toggle_music(self, *_):
        """Music off in one click; on again at the level it had."""
        cur = int(self.settings.get('Music', 30))
        self.set_music(0 if cur else int(self.settings.get('MusicWas', 30) or 30))

    def toggle_typeout(self):
        self.settings['TypeOut'] = not self.settings.get('TypeOut', True)
        self.finish_typing()
        self.save_settings()
        self.draw_ribbon()

    def coach_moments(self):
        st = self.state
        if not st.get('Tutor'):
            return
        seen = st.setdefault('TutorSeen', [])
        for m in st.get('Moments', []):
            if m in seen:
                continue
            seen.append(m)
            for t in tutorial.tips():
                if t['Id'] == m or t.get('When') == m:
                    self.show(['TIP: ' + ' '.join(t['Text'])])
        for c in st['Party']:
            if rules.sickness(c) and 'sick' not in seen:
                seen.append('sick')
                self.show(['TIP: ' + ' '.join(next((t['Text'] for t in tutorial.tips() if t['Id'] == 'sick'), ['']))])

    def ui_tip(self, key):
        """1.9.30: a tip the first time a new screen shows (the street, a Deep Place, the dice tray, a link), once a game."""
        st = self.state
        if not st or not st.get('Tutor') or not self.settings.get('Tutor', True):
            return
        seen = st.setdefault('TutorSeen', [])
        if key in seen:
            return
        seen.append(key)
        t = next((x for x in tutorial.tips() if x['Id'] == key), None)
        if t:
            self.show(['TIP: ' + ' '.join(t['Text'])])

    def render(self):
        st = self.state
        if not st:
            return
        self.pop_close()                                    # a card never outlives the screen it was about
        self.coach_moments()
        self.cut_points(st)                                 # 1.9.58: the cut scenes' moments
        v = game.view(st)
        self.tint()
        self.g_title.config(text=v['Title'] + ('   (%s)' % st['Difficulty'].title()))
        pic = art.image(art.scene(st['Module'], st['Scene']), 1024, 200) if self.settings.get('Pictures', True) else None
        town = game.mode(st) == 'story' and self.settings.get('Pictures', True) and battle.is_town_hub(st['Module'], st['Scene'])
        snap_ = sound.snapshot(st)
        room = game.scene(st).get('Room') if game.mode(st) == 'story' else None      # 1.9.43: a site's rooms, seen from inside
        ways = battle.corridor(v['Options']) if (game.mode(st) == 'story' and self.settings.get('Pictures', True) and not town and
                                                  (snap_.get('Deep') or snap_.get('Indoors') or room)) else {}
        if ways and room:
            snap_ = dict(snap_, Indoors=True, Room=room)
            self._room_opts = v['Options']
        if ways and not room and not any(k in ways for k in ('left', 'right', 'ahead', 'down')):
            ways = {}                                       # a Deep Place scene with nowhere to walk keeps its picture
        road = (game.mode(st) == 'story' and self.settings.get('Pictures', True) and not town and not ways and bool(st.get('Travel'))
                and st['Module'] == 'road')
        if game.mode(st) == 'fight' and self.settings.get('Pictures', True):
            self.banner.pack_forget()
            self.fight_board()
        elif getattr(self, 'board', None) is not None and self.board.winfo_exists():
            self.board.pack_forget()
        if town:                                            # 1.9.27: a town is a street you can click
            self.banner.pack_forget()
            self.town_board(v['Options'])
            self.ui_tip('ui-street')
        elif getattr(self, 'street_cv', None) is not None and self.street_cv.winfo_exists():
            self.street_cv.pack_forget()
        if ways:                                            # 1.9.29: a Deep Place, seen from inside
            self.banner.pack_forget()
            self.corridor_board(ways, snap_)
            self.ui_tip('ui-deep')
        elif getattr(self, 'deep_cv', None) is not None and self.deep_cv.winfo_exists():
            self.deep_cv.pack_forget()
        if road:                                            # 1.9.34: the journey, walked across the land
            self.banner.pack_forget()
            self.journey_board()
        elif getattr(self, 'road_cv', None) is not None and self.road_cv.winfo_exists():
            self.road_cv.pack_forget()
        if (game.mode(st) == 'fight' and self.settings.get('Pictures', True)) or town or ways or road:
            pass                                            # the fight board (or the town's street) stands where the place picture goes
        elif pic is not None:
            self.banner.config(image=pic)
            self.banner.image = pic
            self.banner.pack(anchor='w', pady=(4, 0))
        else:
            self.banner.pack_forget()
        self.cast_strip(None if (game.mode(st) != 'story' or town or ways or road or pic is None) else st)
        for w in self.replies.winfo_children():
            w.destroy()
        if v['Mode'] == 'puzzle':
            self.puzzle_board()
        opts = v['Options']
        self._opt_labels = {c: l for l, c in opts}           # 1.9.25: for 'Roll my own dice' (never call game.options twice: it rolls)
        self.root.bind('<Escape>', lambda e: self.hush())     # Esc hushes the reader; in a fight's list it also goes Back
        keys = self.fight_menu(opts) if v['Mode'] == 'fight' and self.settings.get('FightMenu', 'Commands') == 'Commands' else None
        if keys is not None:
            pass                                            # 1.9.21: the fight's command menu drew its own buttons
        elif v['Mode'] == 'shop' and self.settings.get('Pictures', True):
            self.shop_board(opts)
        elif v['Mode'] in ('asi', 'mutate') and self.settings.get('Pictures', True):
            self.levelup_board(opts, v['Mode'])
        elif v['Mode'] == 'puzzle' and self.settings.get('Pictures', True):
            # 1.9.21: the device's own keys are the marks, so the rest go in one short row (the story keeps its room)
            row = tk.Frame(self.replies, bg=C['bg'])
            row.pack(fill='x', pady=2)
            for i, (label, cmd) in enumerate(opts):
                if cmd.startswith('pick '):
                    continue
                b = self.button(row, ('%d. %s' % (i + 1, label)) if i < 9 else label, lambda c=cmd: self.do(c), accent=(cmd == 'try'))
                b.config(font=('Segoe UI', 9), wraplength=300)
                b.pack(side='left', padx=3, fill='y')
        elif len(opts) <= 9:
            for i, (label, cmd) in enumerate(opts):
                b = self.button(self.replies, '%d. %s' % (i + 1, label), lambda c=cmd: self.do(c), wide=True, wrap=1000)
                b.config(font=('Segoe UI', max(9, int(self.settings.get('TextSize', 12)) - 1)))
                b.pack(fill='x', pady=2)
                if cmd == 'bot':
                    b.config(state='disabled')
        else:
            # long lists (a full pack at a trader, a big fight): compact columns, so nothing is ever cut off
            grid = tk.Frame(self.replies, bg=C['bg'])
            grid.pack(fill='x')
            cols = min(4, max(2, -(-len(opts) // 6)))
            rows = -(-len(opts) // cols)
            for i, (label, cmd) in enumerate(opts):
                b = tk.Button(grid, text=('%d. %s' % (i + 1, label)) if i < 9 else label, command=lambda c=cmd: self.do(c), bg=C['btn'], fg=C['text'],
                              activebackground=C['btnhi'], activeforeground=C['text'], relief='flat', bd=0, font=('Segoe UI', 9), padx=8, pady=2,
                              anchor='w', justify='left', cursor='hand2', wraplength=max(160, (max(600, self.replies.winfo_width(), self.root.winfo_width() - 470) // cols) - 24))
                b.grid(row=i % rows, column=i // rows, sticky='ew', padx=2, pady=1)
                if cmd == 'bot':
                    b.config(state='disabled')
            for c in range(cols):
                grid.columnconfigure(c, weight=1, uniform='r')
        for i in range(9):                                  # last turn's keys go first, so a 7 never fires a stale move
            self.root.unbind(str(i + 1))
        if keys is None:
            keys = [(lambda c=c: self.do(c) if c != 'bot' else None) for _, c in opts]
        for i, cb in enumerate(keys[:9]):
            self.root.bind(str(i + 1), lambda e, cb=cb: cb())
        self.side_panel()
        self.update_status()
        self.draw_ribbon()
        if v['Mode'] == 'fight':
            cur = fight.member(st, fight.current(st))
            if self.bot_job:                                # 1.9.66 (GEM-507): one timer, never two
                self.root.after_cancel(self.bot_job)
                self.bot_job = None
            if cur is not None and cur.get('Bot') and cur['Id'] not in st['Driving']:
                self.bot_job = self.root.after(700, lambda: (setattr(self, 'bot_job', None), self.do('bot')))

    TINTS = {'glowstorm': '#1f2a17', 'rain': '#1d2125', 'storm': '#1a1d22', 'acid': '#222516', 'fog': '#26231f', 'ashfall': '#262320',
             'saltstorm': '#2a2722', 'blizzard': '#22262a', 'snow': '#22262a', 'heat': '#2a1f16', 'scorch': '#2e1d12', 'ash': '#262320',
             'hotash': '#2b1f18', 'dust': '#29231a', 'cold': '#20242a', 'hail': '#1f2328', 'aurora': '#1b2226'}

    def tint(self):
        """The story page takes the weather's colour, faintly; a Deep Place is darker (Doc 1.9.12)."""
        try:
            st = self.state
            kind = (st.get('Sky') or {}).get('Kind', '')
            col = '#161310' if 'deep' in str(st.get('Scene', '')) else self.TINTS.get(kind, C['panel'])
            if self.log.cget('bg') != col:
                self.log.config(bg=col)
        except (tk.TclError, AttributeError):
            pass

    def levelup_board(self, opts, mode):
        """1.9.28: a level's ability points as a screen: the hero's face, LEVEL n, the six abilities as tiles, and each
        choice as a big button that says what it changes (score and modifier, before and after)."""
        st = self.state
        pend = (st.get('Pending') or [{}])[0]
        c = game._member(st, pend.get('Who')) or st['Party'][0]
        box = tk.Frame(self.replies, bg=C['panel'], highlightthickness=2, highlightbackground=C['amber'])
        box.pack(fill='x', pady=4)
        face = self.face(c, 96)
        if face is not None:
            fl = tk.Label(box, image=face, bg=C['panel'])
            fl.image = face
            fl.pack(side='left', padx=10, pady=10)
        right = tk.Frame(box, bg=C['panel'])
        right.pack(side='left', fill='both', expand=True, padx=6, pady=8)
        self.label(right, '%s reaches LEVEL %d' % (c['Name'], c['Level']), ('Georgia', 16, 'bold'), '#ffcf50', bg=C['panel']).pack(anchor='w')
        a = rules.abilities(c)
        tiles = tk.Frame(right, bg=C['panel'])
        tiles.pack(anchor='w', pady=4)
        for k in rules.ABIL:
            t = tk.Frame(tiles, bg=C['panel2'], highlightthickness=1, highlightbackground=C['line'])
            t.pack(side='left', padx=2)
            self.label(t, '%s %d (%s)' % (k, a[k], rules.sg(rules.mod(a[k]))), ('Consolas', 10, 'bold'), C['text'], bg=C['panel2']).pack(padx=6, pady=3)
            self.hover_widget(t, k)
        acts = []
        for i, (label, cmd) in enumerate(opts):
            what = label
            pick = cmd.split(' ', 1)[1] if ' ' in cmd else ''
            if mode == 'asi' and pick and pick != 'mutate':
                ups = {k: (1 if '+' in pick else 2) for k in pick.split('+')}
                what = label + '   ->   ' + ',  '.join('%s %d to %d (%s to %s)' % (k, a[k], a[k] + n, rules.sg(rules.mod(a[k])), rules.sg(rules.mod(a[k] + n)))
                                                     for k, n in ups.items())
            b = self.button(right, '%d. %s' % (i + 1, what), lambda cm=cmd: self.do(cm), wide=True, wrap=900, accent=(i == 0))
            b.pack(fill='x', pady=2)
            acts.append(cmd)
        return acts

    def shop_board(self, opts):
        """1.9.22 (owner 22:55): a store as a trade screen. The trader's goods on the left with what each costs, your
        pack on the right with what each fetches; click one to buy or sell it. The first nine carry their number key.
        With pictures off it is the plain list of replies, as before."""
        sh = barter.shops()[self.state['Shop']['Id']]
        head = tk.Frame(self.replies, bg=C['bg'])
        head.pack(fill='x')
        self.label(head, '%s   -   your goods are worth %d bv' % (sh['Name'], barter.wealth(self.state)), FB, C['amber']).pack(side='left')
        for i, (label, cmd) in enumerate(opts):
            if not cmd.startswith(('buy ', 'sell ')):
                self.button(head, ('%d. %s' % (i + 1, label)) if i < 9 else label, lambda c=cmd: self.do(c), accent=True).pack(side='right', padx=3)
        cols = tk.Frame(self.replies, bg=C['bg'])
        cols.pack(fill='x', pady=4)
        half = max(340, (max(self.log.winfo_width(), 700) - 16) // 2)
        for side, verb, title in (('left', 'buy ', 'THE TRADER HAS'), ('left', 'sell ', 'YOU CAN SELL')):
            got = [(i, l, c) for i, (l, c) in enumerate(opts) if c.startswith(verb)]
            per = max(1, half // 92)
            tile_h = 74
            H = 26 + max(1, -(-len(got) // per)) * (tile_h + 6)
            cv = tk.Canvas(cols, width=half, height=min(H, 260), bg='#1c1712', highlightthickness=1, highlightbackground='#4a3c2e',
                           scrollregion=(0, 0, half, H))
            cv.pack(side=side, padx=(0, 8), anchor='n')
            if H > 260:
                cv.bind('<MouseWheel>', lambda e, cv=cv: cv.yview_scroll(-1 if e.delta > 0 else 1, 'units'))
            cv._imgs = []
            cv.create_text(8, 12, anchor='w', text=title, fill=C['amber'], font=('Segoe UI', 9, 'bold'))
            for j, (i, label, cmd) in enumerate(got):
                k = cmd.split(' ', 1)[1].replace('_', ' ')
                price = re.search(r'\((\d+ (?:bv|scrap))\)', label)
                x, y = 6 + (j % per) * 92, 24 + (j // per) * (tile_h + 6)
                tag = 't%d' % i
                cv.create_rectangle(x, y, x + 86, y + tile_h, fill='#2a2116', outline='#4a3c2e', tags=(tag, 'r' + tag))
                ic = pixel.icon(k, rules.item(k), zoom=4)
                cv._imgs.append(ic)
                cv.create_image(x + 43, y + 22, image=ic, tags=tag)
                cv.create_text(x + 43, y + 48, text=k if len(k) <= 13 else k[:12] + '.', fill=C['text'], font=('Segoe UI', 8), tags=tag)
                cv.create_text(x + 43, y + 62, text=price.group(1) if price else '', fill=C['amber'] if verb == 'buy ' else '#9fe070', font=('Consolas', 8, 'bold'), tags=tag)
                if i < 9:
                    cv.create_text(x + 5, y + 4, anchor='nw', text=str(i + 1), fill=C['dim'], font=('Consolas', 8), tags=tag)
                cv.tag_bind(tag, '<Button-1>', lambda e, c=cmd: self.do(c))
                self.hover_item(cv, tag, k, ['%s for %s. Click to %s.' % ('Costs' if verb == 'buy ' else 'Sells', price.group(1) if price else '?', verb.strip())])
                cv.tag_bind(tag, '<Enter>', lambda e, t='r' + tag, cv=cv: (cv.itemconfig(t, outline=C['amber']), cv.config(cursor='hand2')), add='+')
                cv.tag_bind(tag, '<Leave>', lambda e, t='r' + tag, cv=cv: (cv.itemconfig(t, outline='#4a3c2e'), cv.config(cursor='')), add='+')

    def puzzle_board(self):
        """1.9.21 (owner 22:50): the code puzzle as the face of the Old World thing. Six keys with their marks (click
        one, or press its number), a four-mark window, and every try on its own row with LIT lamps (green: right mark,
        right place) and WARM lamps (amber: right mark, wrong place). The numbered replies below still do everything,
        so it plays by key and by ear as before. With pictures off it is the words, as it was."""
        p = self.state['Puzzle']
        if not self.settings.get('Pictures', True):
            return self.puzzle_words(p)
        rows = len(p['Guesses'])
        H = 118 + max(1, rows) * 30
        cv = tk.Canvas(self.replies, height=H, bg='#15110d', highlightthickness=0)
        cv.pack(fill='x', pady=4)
        imgs = []
        cv._imgs = imgs
        w = max(self.log.winfo_width(), 700)
        # the casing: a riveted plate
        cv.create_rectangle(4, 4, w - 4, H - 4, fill='#3a3a40', outline='#5a5a64', width=2)
        cv.create_rectangle(10, 10, w - 10, H - 10, fill='#2a2a30', outline='#1a1a1e')
        for x, y in ((14, 14), (w - 18, 14), (14, H - 18), (w - 18, H - 18)):
            cv.create_oval(x, y, x + 5, y + 5, fill='#6a6a74', outline='')
        cv.create_text(24, 26, anchor='w', text=('THE ' + p['Item'].upper())[:60], fill=C['amber'], font=('Consolas', 11, 'bold'))
        left = puzzle.GUESSES - rows
        cv.create_text(w - 24, 26, anchor='e', text='TRIES LEFT', fill='#8a8a94', font=('Consolas', 9))
        for k in range(puzzle.GUESSES):                              # a lamp for each try still in it
            x = w - 130 - k * 14
            cv.create_oval(x, 20, x + 10, 30, fill='#c0402a' if k < left else '#3a2a22', outline='#1a1a1e')
        # the window: four slots, the pick so far, a known mark ghosted in
        picks = p.get('Picks') or []
        shown = {int(k): v for k, v in p['Shown'].items()}
        for i in range(puzzle.LENGTH):
            x = 24 + i * 52
            cv.create_rectangle(x, 42, x + 44, 86, fill='#101a10', outline='#4a5a4a', width=2)
            name = picks[i] if i < len(picks) else shown.get(i)
            if name:
                img = pixel.glyph(name, None if i < len(picks) else '#3a5a3a', zoom=4)
                imgs.append(img)
                cv.create_image(x + 22, 64, image=img)
            elif i == len(picks):
                cv.create_rectangle(x + 8, 78, x + 36, 81, fill=C['amber'], outline='')    # where the next mark goes
        # the keys
        kx = 24 + puzzle.LENGTH * 52 + 30
        for i, s in enumerate(puzzle.SYMBOLS):
            x = kx + i * 56
            tag = 'key_' + s
            cv.create_rectangle(x, 42, x + 46, 86, fill='#44444c', outline='#6a6a74', width=2, tags=(tag, 'r' + tag))
            img = pixel.glyph(s, zoom=3)
            imgs.append(img)
            cv.create_image(x + 23, 60, image=img, tags=tag)
            cv.create_text(x + 23, 80, text=str(i + 1) if len(picks) < puzzle.LENGTH else '', fill='#9a9aa4', font=('Consolas', 8), tags=tag)
            if len(picks) < puzzle.LENGTH:
                cv.tag_bind(tag, '<Button-1>', lambda e, s=s: self._pick(s))
                cv.tag_bind(tag, '<Enter>', lambda e, t='r' + tag: (cv.itemconfig(t, outline=C['amber']), cv.config(cursor='hand2')), add='+')
                cv.tag_bind(tag, '<Leave>', lambda e, t='r' + tag: (cv.itemconfig(t, outline='#6a6a74'), cv.config(cursor='')), add='+')
        # every try, with its lamps
        for n, g in enumerate(p['Guesses']):
            y = 98 + n * 30
            cv.create_text(24, y + 12, anchor='w', text='%d' % (n + 1), fill='#8a8a94', font=('Consolas', 9))
            for i, name in enumerate(g['G']):
                img = pixel.glyph(name, zoom=2)
                imgs.append(img)
                cv.create_image(52 + i * 26, y + 12, image=img)
            lx = 52 + puzzle.LENGTH * 26 + 16
            for k in range(puzzle.LENGTH):
                col = '#7ae070' if k < g['Lit'] else ('#e0a040' if k < g['Lit'] + g['Warm'] else '#2a2a30')
                cv.create_oval(lx + k * 18, y + 5, lx + k * 18 + 13, y + 18, fill=col, outline='#1a1a1e')
            cv.create_text(lx + puzzle.LENGTH * 18 + 10, y + 12, anchor='w', text='%d LIT  %d WARM' % (g['Lit'], g['Warm']), fill='#b0b0ba', font=('Consolas', 9))
        if not rows:
            cv.create_text(24, 110, anchor='w', text='LIT (green) = right mark, right place.   WARM (amber) = right mark, wrong place.   A mark can come more than once.',
                           fill='#8a8a94', font=('Segoe UI', 9))

    def puzzle_words(self, p):
        p = self.state['Puzzle']
        box = tk.Frame(self.replies, bg=C['panel'])
        box.pack(fill='x', pady=4)
        self.label(box, 'THE OLD WORLD THING: %s. Pick four symbols, then Try it. LIT = right symbol, right place. WARM = right symbol, wrong place.' % p['Item'], FB, C['amber'], bg=C['panel'], wraplength=950).pack(anchor='w', padx=8, pady=4)
        hist = tk.Frame(box, bg=C['panel'])
        hist.pack(anchor='w', padx=8)
        for g in p['Guesses']:
            self.label(hist, '  '.join(g['G']) + '   ->  %d LIT, %d WARM' % (g['Lit'], g['Warm']), FM, C['text'], bg=C['panel']).pack(anchor='w')
        known = '  '.join(p['Shown'].get(i, '?') for i in range(puzzle.LENGTH))
        self.label(box, 'Known: ' + known + '     Your pick: ' + ('  '.join(p.get('Picks') or []) or '-') + '     Guesses left: %d' % (puzzle.GUESSES - len(p['Guesses'])), FB, C['green'], bg=C['panel']).pack(anchor='w', padx=8, pady=4)
        row = tk.Frame(box, bg=C['panel'])
        row.pack(anchor='w', padx=8, pady=4)
        for s in puzzle.SYMBOLS:
            self.button(row, s, lambda s=s: self._pick(s)).pack(side='left', padx=3)
        self.button(row, 'Clear', lambda: self.do('clear')).pack(side='left', padx=10)
        self.button(row, 'Try it', self._try, accent=True).pack(side='left', padx=3)

    def _pick(self, s):
        if len(self.state['Puzzle'].get('Picks') or []) < puzzle.LENGTH:
            self.do('pick %s' % s)                    # the pick lives in the game now, so the log and the voice say it too
        else:
            self.render()

    def _try(self):
        if len(self.state['Puzzle'].get('Picks') or []) == puzzle.LENGTH:
            self.do('try')

    BATTLE_H = 250

    STREET = {   # kind: (style, roof or main colour, sign icon)
        'gate': ('arch', '#6a5a48', None), 'story': ('house', '#b0602a', '!'), 'market': ('house', '#7a6a30', 'goods'),
        'tavern': ('house', '#6a3a2a', 'food'), 'clinic': ('house', '#8a8a90', 'heal'), 'board': ('sign', '#7a5a3a', None),
        'adventure': ('sign', '#5a4a6a', '?'), 'help': ('sign', '#4a5a3a', None), 'around': ('well', '#5a5048', None),
        'deep': ('cave', '#2a2420', None), 'scav': ('ruin', '#3a322a', None), 'wander': ('lane', '#5a4a38', None)}

    def weather_over(self, cv, W, H, kind=None, ground=None):
        """1.9.31: today's weather falling over a drawn scene (the street, the battle, the camp): rain in streaks, snow and
        ash drifting, dust and salt driven sideways, fog banks rolling. Its own random stream; stops when the scene goes."""
        kind = kind or (self.state.get('Sky') or {}).get('Kind', '')
        f = battle.falling(kind)
        cv.delete('wx')
        if not f or not self.settings.get('Pictures', True):
            return
        import random as _r
        r = _r.Random(5)
        shape, col, n, fall, drift, size = f
        bottom = ground or H
        parts = []
        for _ in range(n):
            x, y = r.uniform(0, W), r.uniform(0, bottom)
            if shape == 'streak':
                i = cv.create_line(x, y, x + drift, y + size, fill=col, tags='wx')
            elif shape == 'fog':
                i = cv.create_oval(x - 90, y - 12, x + 90, y + 12, fill=col, outline='', stipple='gray12', tags='wx')
            else:
                i = cv.create_rectangle(x, y, x + size, y + size, fill=col, outline='', tags='wx')
            parts.append([i, r.uniform(0.6, 1.4)])
        gen = cv._wx_gen = getattr(cv, '_wx_gen', 0) + 1

        def tick():
            if not cv.winfo_exists() or cv._wx_gen != gen or not cv.winfo_ismapped():
                return
            for i, sp in parts:
                cv.move(i, drift * sp * (0.3 if shape != 'streak' else 1), fall * sp)
                c = cv.coords(i)
                if not c:
                    continue
                if c[1] > bottom:
                    cv.move(i, 0, -bottom - 10)
                if c[0] > W + 20:
                    cv.move(i, -W - 40, 0)
                elif c[0] < -20:
                    cv.move(i, W + 40, 0)
            self.root.after(60 if shape != 'fog' else 120, tick)
        if self.settings.get('TypeOut', True):
            tick()

    def journey_board(self):
        """1.9.34 (the overworld, Phantasy Star as the guide): on the road, the whole journey as a strip of land, where
        you set out at the left, where you are going at the right, one mark for each day, and the party walking it."""
        st = self.state
        tv = st.get('Travel') or {}
        if getattr(self, 'road_cv', None) is None or not self.road_cv.winfo_exists():
            self.road_cv = tk.Canvas(self.banner_box, height=170, bg='#15110d', highlightthickness=0)
            self.road_cv.bind('<Configure>', lambda e: self.journey_board() if abs(e.width - getattr(self, '_road_w', 0)) > 8 and self.state and
                              self.state.get('Travel') else None)
        cv = self.road_cv
        cv.pack(fill='x', pady=(4, 0))
        cv.delete('all')
        cv._imgs = []
        W = cv.winfo_width() if cv.winfo_width() > 100 else max(self.log.winfo_width(), 700)
        self._road_w = W
        H = 170
        top, hor = battle.sky((st.get('Sky') or {}).get('Kind', ''))
        for k in range(8):
            a, b = [int(top[i:i + 2], 16) for i in (1, 3, 5)], [int(hor[i:i + 2], 16) for i in (1, 3, 5)]
            col = '#%02x%02x%02x' % tuple(int(p + (q - p) * k / 7.0) for p, q in zip(a, b))
            cv.create_rectangle(0, k * 12, W, k * 12 + 13, fill=col, outline='')
        terr = tv.get('Terrain', 'ruins')
        land = {'ruins': '#3a3026', 'glass hills': '#3a4a3e', 'deep woods': '#2a3a22', 'rail line': '#3a3228', 'river': '#2e3a40',
                'lake shore': '#2e3a40', 'hill country': '#3e3428', 'salt flats': '#cfc8b4', 'snowfields': '#c8d0d6'}.get(terr, '#3a3026')
        cv.create_rectangle(0, 96, W, H, fill=land, outline='')
        import random as _r
        import zlib
        r = _r.Random(zlib.crc32(str(tv.get('To')).encode()))
        x = 0
        while x < W:                                          # the far skyline of the land you cross
            bw, bh = r.randint(16, 60), r.randint(4, 30)
            shade = '#1e1812' if terr in ('ruins', 'rail line') else '#26302a'
            if terr in ('glass hills', 'hill country'):
                cv.create_polygon(x, 96, x + bw // 2, 96 - bh, x + bw, 96, fill=shade, outline='')
            elif terr == 'deep woods':
                cv.create_polygon(x, 96, x + 6, 96 - bh - 10, x + 12, 96, fill='#1e2a18', outline='')
            else:
                cv.create_rectangle(x, 96 - bh, x + bw, 96, fill=shade, outline='')
            x += bw + r.randint(0, 24)
        y = 128
        left, right = 90, W - 90
        cv.create_line(left, y, right, y, fill='#8a7a60', width=6)
        cv.create_line(left, y, right, y, fill='#6a5a44', width=2, dash=(8, 6))
        total = max(int(tv.get('Days', 0) or 0), int(tv.get('Left', 0)) + 1, 1)
        done = total - int(tv.get('Left', 0))
        for k in range(total + 1):                            # one post a day
            px = left + (right - left) * k / float(total)
            cv.create_line(px, y - 10, px, y + 10, fill='#4a3a28', width=3)
            cv.create_text(px, y + 22, text='day %d' % k if k else 'set out', fill=C['dim'] if k > done else C['text'], font=('Segoe UI', 8))
        mp = mapview.load()
        kn = mapview.known(st, mp)
        frm = tv.get('From')
        here = next((p for p in mp['Places'] if frm and p['Seen'].split(':')[0] == frm), None) or mapview.here(st, mp, kn)
        to = str(tv.get('To', '')).split(':')[0]
        dest = next((p for p in mp['Places'] if p['Id'] == to), None) or next((p for p in mp['Places'] if p['Seen'].split(':')[0] == to), None)   # 1.9.44: by id first
        for px, name, col in ((left, here['Name'] if here else 'Where you were', C['amber']), (right, dest['Name'] if dest else 'Where you are going', C['rust2'])):
            cv.create_rectangle(px - 16, y - 30, px + 16, y - 6, fill='#4a3e32', outline='#2a2219')
            cv.create_polygon(px - 20, y - 30, px, y - 44, px + 20, y - 30, fill=col, outline='')
            cv.create_text(px, y + 38, text=name, fill=col, font=('Segoe UI', 9, 'bold'))
        frac = min(1.0, (done - 0.5) / float(total)) if done > 0 else 0.0
        prev = getattr(self, '_road_last', None)
        start = prev if (prev is not None and prev <= frac and getattr(self, '_road_key', None) == tv.get('To')) else frac
        self._road_last, self._road_key = frac, tv.get('To')
        figs = []
        for i, m in enumerate([c for c in st['Party'] if not c.get('Dead')][:4]):
            img = pixel.image(pixel.hero_shape(m), 'hero', pixel.HERO_TINTS.get(m['Role'], '#8a6a4a'), zoom=2)
            cv._imgs.append(img)
            figs.append((cv.create_image(left + (right - left) * start - i * 22, y - 4, image=img, anchor='s'), i))
        self.weather_over(cv, W, H, ground=96)
        cv.create_text(10, 12, anchor='w', text='On the road %s: day %d of %d.' % (game.where(terr), done, total), fill=C['amber'], font=('Segoe UI', 9, 'bold'))

        def walk(k):                                          # the party walks from yesterday's place to today's
            if not cv.winfo_exists() or k > 16:
                return
            t = start + (frac - start) * k / 16.0
            for fid, i in figs:
                cv.coords(fid, left + (right - left) * t - i * 22, y - 4 - (2 if (k + i) % 2 else 0))
            self.root.after(60, lambda: walk(k + 1))
        walk(0 if self.settings.get('TypeOut', True) else 16)

    def cast_strip(self, st):
        """1.9.31: who is here. The named people a scene's words have speaking stand beside the place's picture, each with
        a face of their own (a companion in your party has theirs; anyone else always has the same face for their name).
        Hover one for their name."""
        cv = getattr(self, 'cast_cv', None)
        if cv is None or not cv.winfo_exists():
            cv = self.cast_cv = tk.Canvas(self.banner_box, width=440, height=96, bg=C['bg'], highlightthickness=0)
        cv.delete('all')
        if st is None or not self.settings.get('Pictures', True):
            cv.place_forget()
            return
        try:
            text = ' '.join(game.scene(st).get('Text', []))
        except Exception:
            text = ''
        who = form.speakers(text)
        party = {m['Name'].split()[0]: m for m in st['Party']}
        if not who:
            cv.place_forget()
            return
        cv._imgs = []
        x = 440 - 8
        for name in reversed(who):
            m = party.get(name.split()[0])
            img = self.face(m, 64) if m else self.form_image(form.stranger(name), 64)
            if img is None:
                continue
            cv._imgs.append(img)
            cv.create_rectangle(x - 68, 4, x, 72, fill=C['panel'], outline=C['line'])
            cv.create_image(x - 34, 38, image=img)
            cv.create_text(x - 34, 84, text=name if len(name) < 14 else name.split()[0], fill=C['amber'], font=('Segoe UI', 8, 'bold'))
            x -= 76
        cv.place(relx=1.0, x=-4, y=6, anchor='ne')

    def corridor_board(self, ways, snap):
        """1.9.29 (Phantasy Star's dungeons): the way ahead in first person. Walls run away from you in steps; an opening
        on the left or right, a door ahead, a stair down, and the way back are drawn where they are, and each is a click.
        Eyes in the dark ahead when something waits to be fought."""
        if getattr(self, 'deep_cv', None) is None or not self.deep_cv.winfo_exists():
            self.deep_cv = tk.Canvas(self.banner_box, height=230, bg='#0a0806', highlightthickness=0)
            self.deep_cv.bind('<Configure>', lambda e: self.corridor_board(*self._deep_args) if abs(e.width - getattr(self, '_deep_w', 0)) > 8 else None)
        cv = self.deep_cv
        self._deep_args = (ways, snap)
        cv.pack(fill='x', pady=(4, 0))
        cv.delete('all')
        W = cv.winfo_width() if cv.winfo_width() > 100 else max(self.log.winfo_width(), 700)
        self._deep_w = W
        H = 230
        vault = bool(snap.get('Indoors'))
        wall, wall2, floor, ceil = (('#3a3c44', '#2a2c32', '#24252a', '#1a1b20') if vault else ('#3a2e24', '#2a2018', '#1e1812', '#120e0a'))
        cx, cy = W // 2, H // 2
        steps = [(1.0, 1.0), (0.62, 0.66), (0.38, 0.44), (0.22, 0.28)]     # (half-width, half-height) of each frame, as a share
        frames = [(cx - W * a / 2, cy - H * b / 2, cx + W * a / 2, cy + H * b / 2) for a, b in steps]
        cv.create_rectangle(0, 0, W, cy, fill=ceil, outline='')
        cv.create_rectangle(0, cy, W, H, fill=floor, outline='')
        for i in range(len(frames) - 1):                      # the walls, darker as they go
            (ax0, ay0, ax1, ay1), (bx0, by0, bx1, by1) = frames[i], frames[i + 1]
            shade = [wall, wall2, '#1c160f' if not vault else '#1c1d22'][min(i, 2)]
            cv.create_polygon(ax0, ay0, bx0, by0, bx0, by1, ax0, ay1, fill=shade, outline='#0a0806')
            cv.create_polygon(ax1, ay0, bx1, by0, bx1, by1, ax1, ay1, fill=shade, outline='#0a0806')
            cv.create_line(ax0, ay1, bx0, by1, fill='#0a0806')
            cv.create_line(ax1, ay1, bx1, by1, fill='#0a0806')
        for i in range(2):                                    # courses of stone (or a vault's panel seams) on the near walls
            (ax0, ay0, ax1, ay1), (bx0, by0, bx1, by1) = frames[i], frames[i + 1]
            for k in range(1, 6):
                t = k / 6.0
                cv.create_line(ax0, ay0 + (ay1 - ay0) * t, bx0, by0 + (by1 - by0) * t, fill='#0a0806' if not vault else '#2e3036')
                cv.create_line(ax1, ay0 + (ay1 - ay0) * t, bx1, by0 + (by1 - by0) * t, fill='#0a0806' if not vault else '#2e3036')
        fx0, fy0, fx1, fy1 = frames[-1]
        cv.create_rectangle(fx0, fy0, fx1, fy1, fill='#0a0806' if 'ahead' in ways or 'fight' in ways else wall2, outline='#000000')
        import random as _r
        import zlib
        r = _r.Random(zlib.crc32(str(self.state.get('Scene')).encode()))
        for _ in range(26):                                   # the glow in the walls (or a vault's lamps)
            side = r.choice((0, 1))
            i = r.randrange(len(frames) - 1)
            (ax0, ay0, ax1, ay1), (bx0, by0, bx1, by1) = frames[i], frames[i + 1]
            t = r.random()
            x = (ax0 + (bx0 - ax0) * t) if side == 0 else (ax1 + (bx1 - ax1) * t)
            y = (ay0 + (by0 - ay0) * t) + (ay1 - ay0) * r.uniform(0.2, 0.8) * (1 - t * 0.4)
            col = ('#e6ad4f' if vault else '#9fdc6a') if r.random() < 0.6 else ('#5a4a20' if vault else '#4a7a3a')
            cv.create_rectangle(x, y, x + 2, y + 2, fill=col, outline='')

        def clickable(tag, items, label, lx, ly):
            cv.tag_bind(tag, '<Button-1>', lambda e, it=items: self.street_go(e, it))
            cv.tag_bind(tag, '<Enter>', lambda e: cv.config(cursor='hand2'), add='+')
            cv.tag_bind(tag, '<Leave>', lambda e: cv.config(cursor=''), add='+')
            name = label + ('  (%d)' % len(items) if len(items) > 1 else '')
            tid = cv.create_text(lx, ly, text=name, fill=C['amber'], font=('Segoe UI', 9, 'bold'), tags=tag)
            b = cv.bbox(tid)
            cv.tag_lower(cv.create_rectangle(b[0] - 4, b[1] - 2, b[2] + 4, b[3] + 2, fill='#000000', outline='', tags=tag), tid)
        (ax0, ay0, ax1, ay1), (bx0, by0, bx1, by1) = frames[1], frames[2]
        if 'left' in ways:                                    # an opening in the left wall
            gx0, gx1 = ax0 + (bx0 - ax0) * 0.15, ax0 + (bx0 - ax0) * 0.8
            cv.create_polygon(gx0, ay0 + (by0 - ay0) * 0.15, gx1, ay0 + (by0 - ay0) * 0.8, gx1, ay1 + (by1 - ay1) * 0.8, gx0, ay1 + (by1 - ay1) * 0.15,
                              fill='#050403', outline='#e6ad4f', width=1, tags='w_left')
            clickable('w_left', ways['left'], '< ' + self.way_word(ways['left'][0][0], 'Left'), (gx0 + gx1) / 2, cy + 40)
        if 'right' in ways:
            gx0, gx1 = ax1 + (bx1 - ax1) * 0.15, ax1 + (bx1 - ax1) * 0.8
            cv.create_polygon(gx0, ay0 + (by0 - ay0) * 0.15, gx1, ay0 + (by0 - ay0) * 0.8, gx1, ay1 + (by1 - ay1) * 0.8, gx0, ay1 + (by1 - ay1) * 0.15,
                              fill='#050403', outline='#e6ad4f', width=1, tags='w_right')
            clickable('w_right', ways['right'], self.way_word(ways['right'][0][0], 'Right') + ' >', (gx0 + gx1) / 2, cy + 40)
        if 'ahead' in ways:
            cv.create_rectangle(fx0 + 6, fy0 + 6, fx1 - 6, fy1, fill='#050403', outline='#e6ad4f', tags='w_ahead')
            clickable('w_ahead', ways['ahead'], self.way_word(ways['ahead'][0][0], 'Ahead'), cx, fy0 - 10)
        if 'down' in ways:                                    # a stair cut into the floor
            sy = (by1 + H) / 2
            for k in range(5):
                y = sy - 18 + k * 9
                half = 34 + k * 10
                cv.create_rectangle(cx - half, y, cx + half, y + 6, fill=['#2a2018', '#221a12', '#1a140e', '#120e0a', '#0a0806'][k], outline='#000000', tags='w_down')
            clickable('w_down', ways['down'], 'v ' + self.way_word(ways['down'][0][0], 'Down'), cx, min(H - 12, sy + 34))
        if 'fight' in ways:                                   # eyes in the dark ahead
            for dx in (-14, 14):
                cv.create_oval(cx + dx - 4, cy - 6, cx + dx + 4, cy + 2, fill='#ff5a30', outline='', tags='w_fight')
                cv.create_oval(cx + dx - 1, cy - 4, cx + dx + 1, cy - 2, fill='#ffe080', outline='', tags='w_fight')
            clickable('w_fight', ways['fight'], 'Fight!', cx, cy + 24)
        if 'back' in ways:
            clickable('w_back', ways['back'], '<< ' + self.way_word(ways['back'][0][0], 'Back'), 90, H - 16)
        if snap.get('Room'):
            self.room_props(cv, snap['Room'], frames, W, H, cx, cy)
        cv.create_text(10, 12, anchor='w', text='Click a way, or a reply below.', fill=C['dim'], font=('Segoe UI', 9))

    def room_props(self, cv, room, frames, W, H, cx, cy):
        """1.9.43 (BACKLOG-Ashfall #12): what stands in a site's room, drawn in the first-person view - shelves on the left
        wall, a sealed door on the right, a body on the floor, the plinth case, the humming heart, a broken floor. A room
        you have finished shows it: the case open and empty, the door ajar, the shelves bare."""
        sc = game.scene(self.state)
        done = (sc.get('Done') or {}).get('Flag') in self.state['Flags']
        pat = {'case': r'^Open the case', 'shelves': r'^Search it', 'door': r'^(Pick the lock|Force it|Use a key card)',
               'body': r'^Read the notebook', 'heart': r'^(Search the heart|Deal with the keeper|Wake the weather)',
               'hazard': r'^Get across'}.get(room)
        items = [(l, c) for l, c in getattr(self, '_room_opts', []) if pat and re.search(pat, l)] if not done else []
        tag = 'w_prop'
        if items:                                              # the thing in the room is a click too
            cv.tag_bind(tag, '<Button-1>', lambda e, it=items: self.street_go(e, it))
            cv.tag_bind(tag, '<Enter>', lambda e: cv.config(cursor='hand2'), add='+')
            cv.tag_bind(tag, '<Leave>', lambda e: cv.config(cursor=''), add='+')
        (ax0, ay0, ax1, ay1), (bx0, by0, bx1, by1) = frames[0], frames[1]
        floor_y = (ay1 + by1) / 2 + 6
        if room == 'shelves':                                  # three shelves along the near left wall
            for k in range(3):
                t = 0.3 + k * 0.2
                y0, y1 = ay0 + (by0 - ay0) * 0.5 + (ay1 - ay0) * t * 0.55, by0 + (by1 - by0) * t
                cv.create_line(ax0 + 20, y0, bx0 - 6, y1, fill='#6a5238', width=4, tags=tag)
                if not done:
                    for j in range(5):
                        u = 0.15 + j * 0.16
                        x = ax0 + 20 + (bx0 - 6 - ax0 - 20) * u
                        y = y0 + (y1 - y0) * u
                        cv.create_rectangle(x - 5, y - 12, x + 3, y - 2, fill=('#8a7a60', '#5a6a70', '#a05a3a', '#6a6a4a')[(j + k) % 4], outline='#1a140e')
        elif room == 'door':                                   # a sealed door on the right wall
            x0, x1 = ax1 + (bx1 - ax1) * 0.25, ax1 + (bx1 - ax1) * 0.75
            top = lambda x: ay0 + (by0 - ay0) * (x - ax1) / (bx1 - ax1) + 18
            bot = lambda x: ay1 + (by1 - ay1) * (x - ax1) / (bx1 - ax1)
            cv.create_polygon(x0, top(x0), x1, top(x1), x1, bot(x1), x0, bot(x0), fill='#050403' if done else '#4a4c52', outline='#8a8c92', width=2, tags=tag)
            if not done:
                for f in (0.35, 0.65):
                    x = x0 + (x1 - x0) * f
                    cv.create_line(x0, top(x0) + (bot(x0) - top(x0)) * f, x1, top(x1) + (bot(x1) - top(x1)) * f, fill='#2a2c32', width=3)
                cv.create_oval(x0 + 6, (top(x0) + bot(x0)) / 2 - 4, x0 + 14, (top(x0) + bot(x0)) / 2 + 4, fill='#e6ad4f', outline='')
        elif room == 'body':                                   # a body in an old coat, on the floor
            cv.create_oval(cx - 70, floor_y - 8, cx + 40, floor_y + 12, fill='#3a3028', outline='#1a140e', tags=tag)
            cv.create_oval(cx + 30, floor_y - 10, cx + 52, floor_y + 6, fill='#c8c0aa', outline='#1a140e')
            if not done:
                cv.create_rectangle(cx - 30, floor_y - 6, cx - 18, floor_y + 2, fill='#d8d0b8', outline='#1a140e')
        elif room == 'case':                                   # the plinth and its unbroken glass, left of the way on
            cx = cx - W * 0.2
            floor_y += 30
            px0, px1 = cx - 34, cx + 34
            cv.create_rectangle(px0, floor_y - 40, px1, floor_y + 10, fill='#5a5c64', outline='#2a2c32', tags=tag)
            cv.create_rectangle(px0 - 4, floor_y - 92, px1 + 4, floor_y - 40, fill='#10141a', outline='#c8e0f0', width=2, tags=tag)
            if done:
                cv.create_line(px1 + 4, floor_y - 92, px1 + 30, floor_y - 104, fill='#c8e0f0', width=2)     # the lid, open
            else:
                cv.create_oval(cx - 12, floor_y - 70, cx + 12, floor_y - 46, fill='#e6ad4f', outline='#fff0c0', tags=tag)
                cv.create_oval(cx - 26, floor_y - 84, cx + 26, floor_y - 32, outline='#e6ad4f', dash=(2, 3))
        elif room == 'heart':                                  # the humming heart of the place
            col = '#3a3020' if done else '#e6ad4f'
            for r in (60, 42, 26):
                cv.create_oval(cx - r, cy - r * 0.6, cx + r, cy + r * 0.6, outline=col, width=1 if r > 30 else 2, tags=tag)
        elif room == 'hazard':                                 # the floor gives way between you and the far wall
            pts = [cx - 110, floor_y - 4, cx - 60, floor_y - 14, cx - 10, floor_y - 2, cx + 40, floor_y - 16, cx + 100, floor_y - 6,
                   cx + 80, floor_y + 18, cx + 10, floor_y + 24, cx - 70, floor_y + 20]
            cv.create_polygon(pts, fill='#050403', outline='#6a5238', tags=tag)
        elif room == 'lair' and done:
            for dx in (-40, -10, 25):
                cv.create_line(cx + dx, floor_y, cx + dx + 18, floor_y - 6, fill='#d8d0b8', width=3)

    @staticmethod
    def way_word(reply, default):
        """A few words for an opening, from its reply: 'West, into the storerooms.' -> 'West, into the storerooms'."""
        w = reply.split('  [')[0].split('  (')[0].rstrip('.')
        return w if len(w) <= 34 else default

    def town_board(self, opts):
        """1.9.27 (owner 22:55, Phantasy Star as the guide): the town's street. Each place you can go (the gate, the
        trouble at the heart of town, the market, the tavern, the clinic, the boards, the Deep Place, the ruins) stands
        on the street; click one to go there, or to pick from its list when it holds more than one. The replies below
        stay, with their numbers."""
        places = battle.street(opts)
        if getattr(self, 'street_cv', None) is None or not self.street_cv.winfo_exists():
            self.street_cv = tk.Canvas(self.banner_box, height=200, bg='#15110d', highlightthickness=0)
            self.street_cv.bind('<Configure>', lambda e: self.town_board(self._street_opts) if abs(e.width - getattr(self, '_street_w', 0)) > 8 else None)
        cv = self.street_cv
        self._street_opts = opts
        cv.pack(fill='x', pady=(4, 0))
        cv.delete('all')
        cv._imgs = []
        W = cv.winfo_width() if cv.winfo_width() > 100 else max(self.log.winfo_width(), 700)
        self._street_w = W
        H = 200
        pic = art.image(art.scene(self.state['Module'], self.state['Scene']), 1100, 270)
        if pic is not None:
            cv._imgs.append(pic)
            cv.create_image(W // 2, -60, anchor='n', image=pic)
        else:
            cv.create_rectangle(0, 0, W, H, fill='#2a2030', outline='')
        ground = 150
        cv.create_rectangle(0, ground, W, H, fill='#3a3026', outline='')
        cv.create_rectangle(0, ground, W, ground + 2, fill='#4a3e30', outline='')
        for x in range(0, W, 24):                            # cobbles
            cv.create_line(x, ground + 14, x + 12, ground + 14, fill='#2e261e')
            cv.create_line(x + 12, ground + 30, x + 24, ground + 30, fill='#2e261e')
        self.weather_over(cv, W, H, ground=ground + 30)     # 1.9.31: under the buildings, so it never takes a click
        n = max(1, len(places))
        slot = min(130, (W - 20) // n)
        x0 = (W - slot * n) // 2
        for i, (kind, label, items) in enumerate(places):
            cx = x0 + i * slot + slot // 2
            tag = 'st_' + kind
            self.street_place(cv, kind, cx, ground, min(96, slot - 14), tag)
            name = label + ('  (%d)' % len(items) if len(items) > 1 else '')
            cv.create_text(cx + 1, ground + 31, text=name, fill='#000000', font=('Segoe UI', 9, 'bold'), tags=tag, width=slot - 6, justify='center', anchor='n')
            cv.create_text(cx, ground + 30, text=name, fill=C['amber'] if kind == 'story' else C['text'], font=('Segoe UI', 9, 'bold'), tags=tag,
                           width=slot - 6, justify='center', anchor='n')
            cv.tag_bind(tag, '<Button-1>', lambda e, it=items: self.street_go(e, it))
            cv.tag_bind(tag, '<Enter>', lambda e, it=items: (cv.config(cursor='hand2'), self.street_tip(cv, e, it)), add='+')
            cv.tag_bind(tag, '<Leave>', lambda e: (cv.config(cursor=''), cv.delete('tip')), add='+')
        cv.create_text(10, 12, anchor='w', text='Click a place on the street, or a reply below.', fill=C['dim'], font=('Segoe UI', 9))

    def street_tip(self, cv, e, items):
        cv.delete('tip')
        t = items[0][0] if len(items) == 1 else '%d choices here' % len(items)
        t = t if len(t) < 90 else t[:88] + '...'
        x = min(max(10, e.x - 100), max(10, cv.winfo_width() - 420))
        tid = cv.create_text(x + 8, 30, anchor='w', text=t, fill='#231c15', font=('Segoe UI', 9), tags='tip')
        b = cv.bbox(tid)
        cv.tag_lower(cv.create_rectangle(b[0] - 6, b[1] - 3, b[2] + 6, b[3] + 3, fill='#f3e6c4', outline='', tags='tip'), tid)

    def street_go(self, e, items):
        if len(items) == 1:
            return self.do(items[0][1])
        m = tk.Menu(self.root, tearoff=0, bg=C['panel'], fg=C['text'], activebackground=C['rust'], font=F)
        for l, c in items:
            m.add_command(label=l if len(l) < 110 else l[:108] + '...', command=lambda c=c: self.do(c))
        try:
            m.tk_popup(e.x_root, e.y_root)
        finally:
            m.grab_release()

    def street_place(self, cv, kind, cx, ground, size, tag):
        """One place on the street, drawn in blocks."""
        style, col, sign = self.STREET.get(kind, ('house', '#6a5a48', None))
        w2 = size // 2
        dark = '#%02x%02x%02x' % tuple(int(int(col[i:i + 2], 16) * 0.6) for i in (1, 3, 5))
        if style == 'house':
            top = ground - int(size * 0.85)
            cv.create_rectangle(cx - w2, top, cx + w2, ground, fill='#4a3e32', outline='#2a2219', tags=tag)
            cv.create_polygon(cx - w2 - 6, top, cx, top - size // 3, cx + w2 + 6, top, fill=col, outline=dark, tags=tag)
            cv.create_rectangle(cx - 9, ground - 26, cx + 9, ground, fill='#2a2018', outline='', tags=tag)
            for wx in (cx - w2 + 8, cx + w2 - 20):
                cv.create_rectangle(wx, top + 12, wx + 12, top + 24, fill='#e6ad4f', outline='#2a2219', tags=tag)
            cv.create_rectangle(cx - 16, top - 8, cx + 16, top + 12, fill='#2a2018', outline=col, tags=tag)
            if sign == '!':
                cv.create_text(cx, top + 2, text='!', fill='#ffcf50', font=('Georgia', 12, 'bold'), tags=tag)
                cv.create_oval(cx - w2 - 8, top - size // 3 - 8, cx + w2 + 8, ground + 4, outline='#e6ad4f', width=2, dash=(3, 3), tags=tag)
            elif sign:
                ic = pixel.kind_icon(sign, 2)
                cv._imgs.append(ic)
                cv.create_image(cx, top + 2, image=ic, tags=tag)
        elif style == 'arch':
            top = ground - size
            cv.create_rectangle(cx - w2, top, cx - w2 + 14, ground, fill=col, outline=dark, tags=tag)
            cv.create_rectangle(cx + w2 - 14, top, cx + w2, ground, fill=col, outline=dark, tags=tag)
            cv.create_rectangle(cx - w2, top, cx + w2, top + 14, fill=col, outline=dark, tags=tag)
            for k in range(cx - w2, cx + w2, 8):
                cv.create_rectangle(k, top - 6, k + 4, top, fill=col, outline='', tags=tag)
            cv.create_line(cx, top + 14, cx, ground, fill='#3a3026', dash=(2, 4), tags=tag)
        elif style == 'sign':
            cv.create_rectangle(cx - 3, ground - size * 0.7, cx + 3, ground, fill='#3a2a1a', outline='', tags=tag)
            cv.create_rectangle(cx - w2 + 6, ground - size * 0.85, cx + w2 - 6, ground - size * 0.4, fill=col, outline=dark, width=2, tags=tag)
            for k in range(3):
                y = ground - size * 0.78 + k * 9
                cv.create_rectangle(cx - w2 + 14 + k * 6, y, cx + w2 - 18 - k * 4, y + 4, fill='#e8dcc0', outline='', tags=tag)
            if sign == '?':
                cv.create_text(cx + w2 - 14, ground - size * 0.5, text='!', fill='#ffcf50', font=('Georgia', 11, 'bold'), tags=tag)
        elif style == 'well':
            cv.create_rectangle(cx - 18, ground - 22, cx + 18, ground, fill='#6a5a4a', outline='#3a3026', tags=tag)
            cv.create_line(cx - 14, ground - 22, cx - 14, ground - 50, fill='#4a3a28', width=3, tags=tag)
            cv.create_line(cx + 14, ground - 22, cx + 14, ground - 50, fill='#4a3a28', width=3, tags=tag)
            cv.create_polygon(cx - 22, ground - 50, cx, ground - 62, cx + 22, ground - 50, fill='#5a3a2a', outline='', tags=tag)
            for k, dx in enumerate((-36, 30)):                # two townsfolk talking
                img = pixel.image('people', 'hero', ('#7a5a3a', '#4a6a7a')[k], zoom=2)
                cv._imgs.append(img)
                cv.create_image(cx + dx, ground, anchor='s', image=img, tags=tag)
        elif style == 'cave':
            cv.create_arc(cx - w2, ground - size, cx + w2, ground + size, start=0, extent=180, fill='#4a3e32', outline='', tags=tag)
            cv.create_arc(cx - w2 + 16, ground - size + 28, cx + w2 - 16, ground + size, start=0, extent=180, fill='#0a0806', outline='', tags=tag)
            for k in range(4):
                cv.create_rectangle(cx - 14 + k * 9, ground - 20 - (k % 2) * 8, cx - 12 + k * 9, ground - 18 - (k % 2) * 8, fill='#9fdc6a', outline='', tags=tag)
        elif style == 'ruin':
            cv.create_polygon(cx - w2, ground, cx - w2, ground - size * 0.9, cx - 8, ground - size * 0.7, cx + 4, ground - size, cx + w2, ground - size * 0.5,
                              cx + w2, ground, fill='#2a221a', outline='#4a3e32', tags=tag)
            for k in range(5):
                cv.create_rectangle(cx - w2 + 8 + k * 14, ground - size * 0.5 + (k % 2) * 12, cx - w2 + 14 + k * 14, ground - size * 0.5 + 8 + (k % 2) * 12,
                                    fill='#100c08', outline='', tags=tag)
        elif style == 'lane':
            cv.create_polygon(cx - 10, ground, cx + 10, ground, cx + 30, ground + 30, cx - 30, ground + 30, fill='#4a3e30', outline='', tags=tag)
            cv.create_rectangle(cx - 2, ground - size * 0.7, cx + 2, ground, fill='#3a2a1a', outline='', tags=tag)
            cv.create_polygon(cx, ground - size * 0.7, cx + 30, ground - size * 0.65, cx + 36, ground - size * 0.58, cx + 30, ground - size * 0.5, cx, ground - size * 0.52,
                              fill=col, outline='', tags=tag)

    def fight_menu(self, opts):
        """1.9.21 (owner 22:50): the fight's choices as commands, the way old console fights did them. First Fight,
        Skill, Item, Talk / Run; then that command's list, with Back. Clicking a foe on the battle screen lists only what
        this hero can do to it. Returns the visible buttons' actions (for the number keys), or None to show the plain list."""
        groups = battle.group(opts)
        if not groups:
            return None
        st = self.state
        f = st.get('Fight') or {}
        turn = (f.get('Round'), fight.current(st))
        if getattr(self, '_menu_turn', None) != turn:            # a new hero's turn starts at the top of the menu
            self._menu_turn, self._menu_cat, self._menu_target = turn, None, None
        foes = {x['Id']: x for x in f.get('Foes', []) if x['Hp'] > 0 and not x['Status'].get('fled')}
        if self._menu_target and self._menu_target not in foes:
            self._menu_target = None
        cur = fight.member(st, fight.current(st))
        size = max(9, int(self.settings.get('TextSize', 12)) - 1)
        head = tk.Frame(self.replies, bg=C['bg'])
        head.pack(fill='x', pady=(0, 2))
        acts = []

        def back():
            self._menu_cat, self._menu_target = None, None
            self.render()

        def listing(title, items, tname=None):
            self.label(head, title, FB, C['amber']).pack(side='left')
            for label, cmd in items:
                n = len(acts) + 1
                b = self.button(self.replies, '%s%s' % (('%d. ' % n) if n <= 9 else '', battle.short(label, tname)), lambda c=cmd: self.do(c), wide=True, wrap=1000)
                b.config(font=('Segoe UI', size))
                b.pack(fill='x', pady=2)
                acts.append(lambda c=cmd: self.do(c))
                what = re.search(r' with (.+?) \(', label) or re.search(r'^(?:Use )?(.+?)(?: at | on | \()', label)
                if what and glossary.describe(what.group(1)):      # 1.9.30: hover a weapon, a power or an item for its card
                    self.hover_widget(b, what.group(1))
            self.button(head, 'Back (Esc)', back).pack(side='right')
            self.root.bind('<Escape>', lambda e: (self.hush(), back()))
        if self._menu_target:
            x = foes[self._menu_target]
            items = battle.for_target(opts, x['Id'])
            if items:
                listing('%s against %s:' % (cur['Name'] if cur else '', x['Name']), items, x['Name'])
                return acts
            self._menu_target = None
        if self._menu_cat:
            items = dict(groups).get(self._menu_cat)
            if items:
                listing('%s: %s' % (cur['Name'] if cur else '', self._menu_cat), items)
                return acts
            self._menu_cat = None
        self.label(head, "%s's turn. Pick a command, or click a foe." % (cur['Name'] if cur else 'Your'), FB, C['amber']).pack(side='left')
        row = tk.Frame(self.replies, bg=C['bg'])
        row.pack(fill='x', pady=2)

        def open_cat(name):
            self._menu_cat = name
            self.render()
        for i, (name, items) in enumerate(groups):
            b = self.button(row, '%d. %s  (%d)' % (i + 1, name, len(items)), lambda n=name: open_cat(n), accent=(i == 0))
            b.config(font=('Segoe UI', size + 1, 'bold'), padx=18, pady=8)
            b.pack(side='left', padx=4, expand=True, fill='x')
            acts.append(lambda n=name: open_cat(n))
        return acts

    def fight_board(self):
        """1.9.21 (owner 22:50, "Phantasy Star like combat"): the fight as a battle screen. The place stands behind (a
        vault's walls, a Deep Place, a town, the road, the ruins, under the sky you have); the foes stand big in the
        middle; the party's boxes run along the bottom with HP. Whoever's turn it is gets an amber box; damage floats up
        off whoever took it and they shake; healing floats up green; the fallen go grey. Click a foe to see only what you
        can do to it. It shows the fight; the fight itself (fight.py) is unchanged."""
        st, f = self.state, self.state.get('Fight') or {}
        H = self.BATTLE_H
        if getattr(self, 'board', None) is None or not self.board.winfo_exists():
            self.board = tk.Canvas(self.banner_box, height=H, bg='#15110d', highlightthickness=0)
            self._board_imgs, self._board_hp = [], {}
        cv = self.board
        cv.pack(fill='x', pady=(4, 0))
        cv.delete('all')
        self._board_imgs = []
        w = max(cv.winfo_width(), self.log.winfo_width(), self.root.winfo_width() - 470, 700)
        try:
            now = fight.current(st)
        except Exception:
            now = None
        self.battle_backdrop(cv, w, H)
        if not sound.snapshot(st).get('Deep') and not sound.snapshot(st).get('Indoors'):
            self.weather_over(cv, w, H - 62)
        cv.create_text(12, 14, anchor='w', text='ROUND %d' % f.get('Round', 1), fill=C['amber'], font=FB)
        party = list(st['Party'])
        foes = [x for x in f.get('Foes', []) if not x['Status'].get('fled')]
        hp = {c['Id']: c['Hp']['cur'] for c in party}
        hp.update({x['Id']: x['Hp'] for x in foes})
        moved = battle.changes(self._board_hp, hp)
        self._board_hp = hp
        at = {}
        # the foes, big, in the middle
        n = max(1, len(foes))
        size = 112 if n <= 3 else (96 if n <= 5 else 72)
        gap = min(size + 40, (w - 40) // n)
        x0 = w // 2 - gap * (n - 1) // 2
        target = getattr(self, '_menu_target', None)
        for i, x_ in enumerate(foes):
            cx, cy = x0 + i * gap, 30 + size // 2 + (i % 2) * 10
            tag = 'foe_' + x_['Id']
            down = x_['Hp'] <= 0
            mug = art.image(art.creature(x_.get('Cid', '')), size, size) if self.settings.get('Pictures', True) else None
            img = mug or pixel.image(pixel.shape_for(x_['Name']), 'foe', pixel.foe_tint(x_['Name']), zoom=size // 16)
            self._board_imgs.append(img)
            cv.create_oval(cx - size // 2, cy + size // 2 - 8, cx + size // 2, cy + size // 2 + 6, fill='#0e0b08', outline='', tags=tag)
            cv.create_image(cx, cy, image=img, tags=tag)
            if down:
                cv.create_rectangle(cx - size // 2, cy - size // 2, cx + size // 2, cy + size // 2, fill='#15110d', stipple='gray50', outline='', tags=tag)
            if x_['Id'] == target and not down:
                cv.create_rectangle(cx - size // 2 - 4, cy - size // 2 - 4, cx + size // 2 + 4, cy + size // 2 + 4, outline=C['amber'], width=2, dash=(4, 2), tags=tag)
            name = x_['Name'] if len(x_['Name']) < 22 else x_['Name'][:21] + '.'
            cv.create_text(cx, cy - size // 2 - (14 if x_['Id'] == target else 8), text=name + ('  (down)' if down else ''), fill='#ff9a7a' if not down else C['dim'], font=('Segoe UI', 9, 'bold'), tags=tag)
            frac = max(0.0, min(1.0, x_['Hp'] / float(x_['Max'] or 1)))
            cv.create_rectangle(cx - 40, cy + size // 2 + 8, cx + 40, cy + size // 2 + 13, fill='#3a2a22', outline='', tags=tag)
            cv.create_rectangle(cx - 40, cy + size // 2 + 8, cx - 40 + int(80 * frac), cy + size // 2 + 13, fill='#c0602a', outline='', tags=tag)
            if not down:
                cv.tag_bind(tag, '<Button-1>', lambda e, i=x_['Id']: self.pick_target(i))
                self.hover_item(cv, tag, x_['Name'], ['Now: %d of %d HP, AC %d.  Click to see what you can do to it.' % (x_['Hp'], x_['Max'], x_['Ac'])])
                cv.tag_bind(tag, '<Enter>', lambda e: cv.config(cursor='hand2'), add='+')
                cv.tag_bind(tag, '<Leave>', lambda e: cv.config(cursor=''), add='+')
            at[x_['Id']] = (cx, cy - size // 4, tag)
        # the party's boxes along the bottom
        top = H - 62
        m = max(1, len(party))
        bw = min(220, (w - 20) // m)
        for i, c in enumerate(party):
            x = 10 + i * bw
            tag = 'hero_' + c['Id']
            down = c['Hp']['cur'] <= 0
            cur = c['Id'] == now and not down
            cv.create_rectangle(x, top, x + bw - 8, H - 6, fill='#1c1712' if not cur else '#2a2116', outline=C['amber'] if cur else '#4a3c2e', width=2 if cur else 1, tags=tag)
            face = self.face(c, 40)
            img = face or pixel.image(pixel.hero_shape(c), 'hero', pixel.HERO_TINTS.get(c['Role'], '#8a6a4a'), zoom=2)
            self._board_imgs.append(img)
            cv.create_image(x + 26, top + 28, image=img, tags=tag)
            nm = c['Name'] if len(c['Name']) < 15 else c['Name'][:14] + '.'
            cv.create_text(x + 50, top + 12, anchor='w', text=nm + ('  <' if cur else ''), fill=C['amber'] if cur else (C['dim'] if down else C['text']), font=('Segoe UI', 9, 'bold'), tags=tag)
            cv.create_text(x + 50, top + 30, anchor='w', text=('down' if down else 'HP %d/%d' % (c['Hp']['cur'], c['Hp']['max'])), fill=C['red'] if down else C['text'], font=('Consolas', 9), tags=tag)
            frac = max(0.0, min(1.0, c['Hp']['cur'] / float(c['Hp']['max'] or 1)))
            col = '#5fae4f' if frac > 0.5 else ('#d9a23a' if frac > 0.25 else '#c0402a')
            cv.create_rectangle(x + 50, top + 42, x + bw - 18, top + 47, fill='#3a2a22', outline='', tags=tag)
            cv.create_rectangle(x + 50, top + 42, x + 50 + int((bw - 68) * frac), top + 47, fill=col, outline='', tags=tag)
            at[c['Id']] = (x + 26, top + 10, tag)
        lines = getattr(self, '_last_lines', []) or []
        names = {x['Name']: x['Id'] for x in foes}
        names.update({c['Name']: c['Id'] for c in party})
        for l in lines:                                            # 1.9.30: whoever struck lunges at whoever they struck
            m = re.match(r'\[ROLL\] (.+?) attacks (.+?)(?: with .+?)?: d20', l or '')
            if m and m.group(1) in names and names[m.group(1)] in at:
                self.battle_lunge(cv, at[names[m.group(1)]][2], names[m.group(1)] in {x['Id'] for x in foes})
        if any('(natural 20)' in (l or '') and ' attacks ' in (l or '') for l in lines):
            flash = cv.create_rectangle(0, 0, w, H, fill='#ffffff', stipple='gray50', outline='')     # a critical hit: the screen flashes
            self.root.after(90, lambda: cv.winfo_exists() and cv.delete(flash))
        for ident, d in moved.items():                              # damage floats up and the one hit shakes
            if ident in at:
                self.battle_float(cv, at[ident][0], at[ident][1], d)
                if d < 0:
                    self.battle_shake(cv, at[ident][2])
                if ident in {x['Id'] for x in foes} and hp.get(ident, 1) <= 0 and d < 0:
                    self.battle_fall(cv, at[ident][2])
        self._last_lines = []

    def battle_backdrop(self, cv, w, H):
        """The place behind the foes, drawn in hard-edged bands like an old console fight (no picture files needed)."""
        pic = art.image(art.scene(self.state['Module'], self.state['Scene']), 1100, 270) if self.settings.get('Pictures', True) else None
        if pic is not None:                                 # 1.9.24: the place's own banner stands behind the fight
            try:                                            # the ground below the picture is the picture's own last row
                g = pic.get(pic.width() // 2, pic.height() - 1)
                g = '#%02x%02x%02x' % tuple(int(v) for v in (g if isinstance(g, tuple) else str(g).split()))
            except (tk.TclError, ValueError):
                g = '#15110d'
            cv.create_rectangle(0, 0, w, H, fill=g, outline='')
            self._board_imgs.append(pic)
            top = min(0, 160 - int(pic.height() * 0.84))    # the horizon sits at the foes' feet
            cv.create_image(w // 2, top, anchor='n', image=pic)
            cv.create_rectangle(0, H - 70, w, H, fill='#000000', stipple='gray50', outline='')     # the party's boxes stay readable
            return
        snap = sound.snapshot(self.state)
        kind = battle.backdrop(snap)
        top_col, hor_col = battle.sky((self.state.get('Sky') or {}).get('Kind', ''))
        hz = int(H * 0.55)

        def mix(a, b, t):
            a, b = [int(a[i:i + 2], 16) for i in (1, 3, 5)], [int(b[i:i + 2], 16) for i in (1, 3, 5)]
            return '#%02x%02x%02x' % tuple(int(p + (q - p) * t) for p, q in zip(a, b))
        if kind in ('vault', 'deep'):
            wall = '#2a2a30' if kind == 'vault' else '#1a1612'
            cv.create_rectangle(0, 0, w, H, fill=wall, outline='')
            for k in range(6):                                      # a corridor running away from you
                t = k / 6.0
                ix, iy = int(w * 0.5 * t * 0.8), int(hz * 0.5 * t)
                cv.create_rectangle(ix, iy, w - ix, H - iy * 0.6, outline=mix(wall, '#6a6a74' if kind == 'vault' else '#3a2e22', 0.5 - t * 0.4), width=2)
            if kind == 'vault':
                for x in range(40, w, 120):
                    cv.create_rectangle(x, 4, x + 8, 9, fill='#d9a23a', outline='')     # old lamps still lit
            else:
                for x in range(30, w, 90):
                    cv.create_oval(x, hz + 10, x + 6, hz + 16, fill='#5a8a3a', outline='')  # the glow in the walls
        else:
            bands = 8
            for k in range(bands):
                y0, y1 = int(hz * k / bands), int(hz * (k + 1) / bands) + 1
                cv.create_rectangle(0, y0, w, y1, fill=mix(top_col, hor_col, k / float(bands - 1)), outline='')
            ground = {'road': '#3a3026', 'town': '#2e261e', 'ruin': '#2a241e'}[kind]
            cv.create_rectangle(0, hz, w, H, fill=ground, outline='')
            import random as _random, zlib                         # its own stream: the game's dice never move for a picture
            r = _random.Random(zlib.crc32(('%s:%s' % (self.state.get('Module'), self.state.get('Scene'))).encode()))
            x = 0
            while x < w:                                            # the skyline: ruins, roofs, or nothing but the road
                bw = r.randint(18, 60)
                bh = {'ruin': r.randint(12, 60), 'town': r.randint(16, 40), 'road': r.randint(0, 10)}[kind]
                cv.create_rectangle(x, hz - bh, x + bw, hz, fill='#17120e', outline='')
                if kind == 'town' and r.random() < 0.5:
                    cv.create_rectangle(x + bw // 3, hz - bh + 6, x + bw // 3 + 4, hz - bh + 10, fill=C['amber'], outline='')
                if kind == 'ruin' and r.random() < 0.3:
                    cv.create_line(x + bw, hz - bh, x + bw + 8, hz - bh + 14, fill='#17120e', width=3)
                x += bw + r.randint(0, 20)
            if kind == 'road':
                cv.create_polygon(w // 2 - 20, hz, w // 2 + 20, hz, w // 2 + 160, H, w // 2 - 160, H, fill='#4a3e30', outline='')
            for j in range(hz + 8, H, 14):
                cv.create_line(0, j, w, j, fill=mix(ground, '#000000', 0.25))

    def battle_float(self, cv, x, y, d):
        item = cv.create_text(x, y, text=('%+d' % d), fill='#ff5a40' if d < 0 else '#7ae070', font=('Segoe UI', 16, 'bold'))
        shadow = cv.create_text(x + 1, y + 1, text=('%+d' % d), fill='#000000', font=('Segoe UI', 16, 'bold'))
        cv.tag_raise(item)

        def step(k):
            if not cv.winfo_exists():
                return
            if k >= 12:
                cv.delete(item)
                cv.delete(shadow)
                return
            cv.move(item, 0, -2)
            cv.move(shadow, 0, -2)
            self.root.after(60, lambda: step(k + 1))
        step(0)

    def battle_lunge(self, cv, tag, foe):
        """A step toward the other side and back: a foe comes down at the party, a hero steps up at the foes."""
        dy = 12 if foe else -10
        seq = (dy, 0, -dy)

        def step(k):
            if not cv.winfo_exists() or k >= len(seq):
                return
            cv.move(tag, 0, seq[k])
            self.root.after(70, lambda: step(k + 1))
        step(0)

    def battle_fall(self, cv, tag):
        """A foe at 0 HP sinks and goes dark."""
        def step(k):
            if not cv.winfo_exists() or k >= 6:
                return
            cv.move(tag, 0, 3)
            self.root.after(60, lambda: step(k + 1))
        step(0)

    def battle_shake(self, cv, tag):
        moves = (4, -8, 8, -6, 2)

        def step(k):
            if not cv.winfo_exists() or k >= len(moves):
                return
            cv.move(tag, moves[k], 0)
            self.root.after(40, lambda: step(k + 1))
        step(0)

    def pick_target(self, ident):
        """A click on a foe: the menu shows only what this hero can do to it."""
        self._menu_target = None if getattr(self, '_menu_target', None) == ident else ident
        self._menu_cat = None
        self.render()

    def side_panel(self):
        for w in self.side.winfo_children():
            w.destroy()
        st = self.state
        self.label(self.side, 'THE PARTY', FB, C['amber']).pack(anchor='w', padx=10, pady=(10, 4))
        cur = fight.current(st) if game.mode(st) == 'fight' else None
        for i, c in enumerate(st['Party']):
            card = tk.Frame(self.side, bg=C['panel2'] if c['Id'] == cur else C['panel'], highlightthickness=2, highlightbackground=C['rust'] if c['Id'] == cur else C['line'], cursor='hand2')
            card.pack(fill='x', padx=10, pady=4)
            o, r = rules.get('Origins', c['Origin']), rules.get('Roles', c['Role'])
            ac, _ = rules.armor_class(c)
            face = self.face(c, 72)   # 1.9.25: the chosen look first
            if face is not None:
                tk.Label(card, image=face, bg=card['bg'], bd=0).pack(side='left', anchor='n', padx=(6, 0), pady=6)
            head = '%s%s' % (c['Name'], '  (DEAD)' if c.get('Dead') else ('  (bot)' if c.get('Bot') and c['Id'] not in st['Driving'] else ''))
            self.label(card, head, FB, C['rust2'], bg=card['bg']).pack(anchor='w', padx=8, pady=(6, 0))
            self.label(card, '%s %s %d   AC %d   XP %d' % (o['Name'], r['Name'], c['Level'], ac, c.get('Xp', 0)), F, C['dim'], bg=card['bg'],
                       wraplength=230 if face is not None else 0).pack(anchor='w', padx=8)
            self.hp_bar(card, c['Id'], c['Hp']['cur'], c['Hp']['max'], 230 if face is not None else 310)
            words, tone = rules.rads_label(c)             # the rads and the next threshold: a clock you can see (Gandor G5 section 3)
            extra = (words[0].upper() + words[1:] + (('  SICK %d' % rules.sickness(c)) if rules.sickness(c) else '')) if words else ('Power cells: %d' % c['Inventory'].get('Power cell', 0))
            pw = ', '.join('%s %d' % (p['Name'], p['Left']) for p in rules.powers(c))
            self.label(card, extra + (('   Powers: ' + pw) if pw else ''), F, C[tone] if tone else (C['amber'] if rules.sickness(c) else C['text']), bg=card['bg'], wraplength=220 if face is not None else 300).pack(anchor='w', padx=8, pady=(0, 6))
            for wdg in card.winfo_children() + [card]:
                wdg.bind('<Button-1>', lambda e, j=i: self.sheet(j))
            if i > 0 and not c.get('Dead'):
                drive = c['Id'] in st['Driving']
                self.button(card, 'Hand back to the bot' if drive else 'Play this member yourself', lambda cid=c['Id']: self._drive(cid)).pack(anchor='e', padx=8, pady=(0, 6))
        if game.mode(st) == 'fight':
            # the fight you can see (Doc 1.9.12): a card and a bar for every foe, whose turn it is, and the order of turns
            f = st['Fight']
            self.label(self.side, 'THE FOES   round %d' % f['Round'], FB, C['red']).pack(anchor='w', padx=10, pady=(10, 4))
            for x in f['Foes']:
                card = tk.Frame(self.side, bg=C['panel2'] if x['Id'] == cur else C['panel'], highlightthickness=2,
                                highlightbackground=C['red'] if x['Id'] == cur else C['line'])
                card.pack(fill='x', padx=10, pady=3)
                mug = art.image(art.creature(x.get('Cid', '')), 56, 56) if self.settings.get('Pictures', True) else None
                if mug is None and self.settings.get('Pictures', True):          # 1.9.24: a pixel figure when there is no picture
                    mug = pixel.image(pixel.shape_for(x['Name']), 'foe', pixel.foe_tint(x['Name']), zoom=3)
                    self._side_imgs = getattr(self, '_side_imgs', [])[-40:] + [mug]
                if mug is not None:
                    tk.Label(card, image=mug, bg=card['bg'], bd=0).pack(side='left', anchor='n', padx=(6, 0), pady=4)
                self.label(card, '%s%s' % (x['Name'], '   (down)' if x['Hp'] <= 0 else ''), FB, C['dim'] if x['Hp'] <= 0 else C['text'], bg=card['bg']).pack(anchor='w', padx=8, pady=(4, 0))
                self.label(card, 'AC %d   to hit you %+d   hits for %s' % (x['Ac'], x['Atk'], x['Dmg']), F, C['dim'], bg=card['bg']).pack(anchor='w', padx=8)
                self.hp_bar(card, x['Id'], x['Hp'], x['Max'], 240 if mug is not None else 310, foe=True)
                for wdg in [card] + list(card.winfo_children()):        # 1.9.23: hover the foe's card for what it is
                    self.hover_widget(wdg, x['Name'])
            names = {c['Id']: c['Name'] for c in st['Party']}
            names.update({x['Id']: x['Name'] for x in f['Foes']})
            alive_ids = {c['Id'] for c in game.alive(st)} | {x['Id'] for x in f['Foes'] if x['Hp'] > 0}
            order = [i for i in f['Order'] if i in alive_ids]
            if order:
                k = order.index(cur) if cur in order else 0
                turn = order[k:] + order[:k]
                self.label(self.side, 'Turns: ' + '  >  '.join(names.get(i, i) for i in turn), F, C['amber'], wraplength=330).pack(anchor='w', padx=12, pady=(2, 4))
        if game.mode(st) != 'fight':
            self.label(self.side, 'THE MAP  (click to open)', FB, C['amber']).pack(anchor='w', padx=10, pady=(12, 2))
            tiles = self.settings.get('Pictures', True)      # 1.9.33: the little map in the big map's tiles
            sc = 0.3 if tiles else 0.37
            mini = tk.Canvas(self.side, width=int(mapview.W * sc), height=int(mapview.H * sc), bg=mapview.INK['fog'], highlightthickness=1,
                             highlightbackground=C['line'], cursor='hand2')
            mini.pack(anchor='w', padx=10)
            try:
                if tiles:
                    mapview.draw_small(mini, st)
                else:
                    mapview.draw(mini, st, 0.37, small=True)
            except Exception:
                pass
            mini.bind('<Button-1>', lambda e: self.world_map())
        you = st['Party'][0]
        self.label(self.side, 'PACK (%s)' % you['Name'], FB, C['amber']).pack(anchor='w', padx=10, pady=(12, 2))
        inv = ', '.join('%s%s' % (k, '' if q == 1 else ' x%d' % q) for k, q in sorted(you['Inventory'].items()))
        # 1.9.23: the pack in words you can hover (each thing gives its card)
        t = tk.Text(self.side, bg=C['panel'], fg=C['text'], font=F, wrap='word', bd=0, highlightthickness=0, width=34,
                    height=max(1, len(inv) // 34 + 1), cursor='arrow')
        t.insert('1.0', inv or 'empty')
        self.mark_terms(t)
        t.tag_config('term', underline=False)
        t.config(state='disabled')
        t.pack(anchor='w', padx=12, fill='x')
        try:
            t.update_idletasks()
            n = t.count('1.0', 'end', 'displaylines')
            t.config(height=max(1, (n[0] if isinstance(n, tuple) else n) or 1))
        except (tk.TclError, TypeError):
            pass
        t.bind('<MouseWheel>', lambda e: self.side_canvas.yview_scroll(-1 * (e.delta // 120), 'units') or 'break')
        if game.mode(st) == 'story':
            self.button(self.side, 'Use / wear / give gear (Ctrl+G)', self.gear).pack(anchor='w', padx=12, pady=(6, 0))
        openq = [q for q, s in st['Quests'].items() if s != 'done']
        done = sum(1 for s in st['Quests'].values() if s == 'done')
        if openq or done:
            self.label(self.side, 'QUESTS  (%d open, %d done)' % (len(openq), done), FB, C['amber']).pack(anchor='w', padx=10, pady=(12, 2))
            for q in openq[-8:]:
                self.label(self.side, '[open] ' + game.quest_title(q), F, C['text']).pack(anchor='w', padx=12)
            if len(openq) > 8:
                self.label(self.side, '...and %d more (Character > Quest log)' % (len(openq) - 8), F, C['dim']).pack(anchor='w', padx=12)
        if st.get('Travel'):
            tv = st['Travel']
            self.label(self.side, 'ON THE ROAD', FB, C['amber']).pack(anchor='w', padx=10, pady=(12, 2))
            self.label(self.side, '%s. %s. Water: %d.' % (game.where(tv['Terrain']).capitalize(), 'You arrive in the morning' if tv['Left'] == 0 else '%d more day%s' % (tv['Left'], '' if tv['Left'] == 1 else 's'),
                       sum(c['Inventory'].get('Water', 0) for c in game.alive(st))), F, C['text'], wraplength=320).pack(anchor='w', padx=12)
        reps = [(f, n) for f, n in sorted((st.get('Rep') or {}).items()) if n]
        if reps:
            self.label(self.side, 'STANDING', FB, C['amber']).pack(anchor='w', padx=10, pady=(12, 2))
            for f, n in reps:
                self.label(self.side, '%s: %s (%+d)' % (game.factions().get(f, {}).get('Name', f), game.rep_name(n), n), F, C['text'], wraplength=320).pack(anchor='w', padx=12)
        self.label(self.side, 'Day %d.  %s' % (st['Day'], sky.describe(st)), F, C['amber'], wraplength=320).pack(anchor='w', padx=10, pady=(10, 0))
        self.label(self.side, 'Click a face for the full sheet.', F, C['dim']).pack(anchor='w', padx=10, pady=(2, 10))

    def hp_bar(self, parent, ident, cur, top, width, foe=False):
        """An HP bar; red for a moment when it just went down (self.flash)."""
        bar = tk.Canvas(parent, height=14, bg=C['bg'], highlightthickness=0, width=width)
        bar.pack(anchor='w', padx=8, pady=3)
        frac = max(0, cur) / float(max(1, top))
        col = (C['rust2'] if foe else C['green']) if frac > 0.5 else (C['amber'] if frac > 0.25 else C['red'])
        hit = ident in self.flash
        bar.create_rectangle(0, 0, width, 14, fill='#5a1f18' if hit else C['bg'], width=0)
        bar.create_rectangle(0, 0, int(width * frac), 14, fill='#ff6a50' if hit else col, width=0, tags='fill')
        lab = bar.create_text(6, 7, anchor='w', text='HP %d / %d' % (max(0, cur), top), fill=C['text'], font=('Segoe UI', 9, 'bold'))
        x0, y0, x1, y1 = bar.bbox(lab)                 # 1.9.12: a dark plate under the words, so a short red bar never cuts them in half
        bar.tag_lower(bar.create_rectangle(x0 - 3, 1, x1 + 3, 13, fill='#1a1410', width=0), lab)
        if hit:
            self.root.after(260, lambda: bar.winfo_exists() and bar.itemconfigure('fill', fill=col))
        return bar

    def companions(self, *_):
        """Who travels with you, and who is waiting. Changes only out of a fight."""
        if not self.state:
            return
        w = tk.Toplevel(self.root, bg=C['panel'])
        w.title('Companions')
        w.geometry('680x640')
        body = tk.Frame(w, bg=C['panel'])
        body.pack(fill='both', expand=True, padx=12, pady=10)

        def draw():
            for x in body.winfo_children():
                x.destroy()
            st = self.state
            free = game.mode(st) == 'story'
            self.label(body, 'TRAVELING WITH YOU (%d of 3)' % len(st['Party']), FB, C['amber'], bg=C['panel']).pack(anchor='w')
            for c in st['Party'][1:]:
                row = tk.Frame(body, bg=C['panel2'], highlightthickness=1, highlightbackground=C['line'])
                row.pack(fill='x', pady=3)
                face = self.face(c, 64)                    # 1.9.35: their face, their name, then the rest
                if face is not None:
                    fl = tk.Label(row, image=face, bg=C['panel2'])
                    fl.image = face
                    fl.pack(side='left', padx=6, pady=6)
                txt = tk.Frame(row, bg=C['panel2'])
                txt.pack(side='left', fill='x', expand=True)
                self.label(txt, c['Name'] + ('  (fallen)' if c.get('Dead') else ''), FB, C['amber'], bg=C['panel2']).pack(anchor='w')
                self.label(txt, chargen.summary(c), F, C['text'], bg=C['panel2'], wraplength=420).pack(anchor='w')
                b = self.button(row, 'Ask to wait', lambda i=c['Id']: (self.do('leave %s' % i), draw()))
                b.pack(side='right')
                if not free:
                    b.config(state='disabled')
            ro = game.roster(st)
            self.label(body, 'WAITING FOR YOU (%d)' % len(ro), FB, C['amber'], bg=C['panel']).pack(anchor='w', pady=(14, 0))
            if not ro:
                self.label(body, 'Nobody yet. People you help in the regions may ask to travel with you.', F, C['dim'], bg=C['panel'], wraplength=620).pack(anchor='w')
            for cid, c in sorted(ro.items()):
                row = tk.Frame(body, bg=C['panel2'], highlightthickness=1, highlightbackground=C['line'])
                row.pack(fill='x', pady=3)
                face = self.face(c, 64)
                if face is not None:
                    fl = tk.Label(row, image=face, bg=C['panel2'])
                    fl.image = face
                    fl.pack(side='left', padx=6, pady=6)
                txt = tk.Frame(row, bg=C['panel2'])
                txt.pack(side='left', fill='x', expand=True)
                self.label(txt, c['Name'], FB, C['amber'], bg=C['panel2']).pack(anchor='w')
                self.label(txt, chargen.summary(c) + (('\n' + c['Bio']) if c.get('Bio') else ''), F, C['text'], bg=C['panel2'], wraplength=420).pack(anchor='w')
                b = self.button(row, 'Join the party', lambda i=cid: (self.do('join %s' % i), draw()))
                b.pack(side='right')
                if not free or len(st['Party']) >= 3:
                    b.config(state='disabled')
            if not free:
                self.label(body, 'You can change companions out of a fight.', F, C['dim'], bg=C['panel']).pack(anchor='w', pady=8)
        draw()

    def field_guide(self, *_):
        """Creatures you have met and Old World devices you have worked out."""
        if not self.state:
            return
        w = tk.Toplevel(self.root, bg=C['panel'])
        w.title('Field guide')
        w.geometry('700x760')
        t = tk.Text(w, bg=C['panel'], fg=C['text'], font=F, wrap='word', bd=0, padx=16, pady=12)
        sb = tk.Scrollbar(w, command=t.yview)
        t.config(yscrollcommand=sb.set)
        sb.pack(side='right', fill='y')
        t.pack(fill='both', expand=True)
        met = self.state.get('Met', [])
        allc = rules.content()['Creatures']
        t.insert('end', 'CREATURES MET (%d of %d)\n' % (len(met), len(allc)), 'h')
        t._imgs = []
        for cid in met:
            c = rules.get('Creatures', cid)
            if c:
                if self.settings.get('Pictures', True):        # 1.9.28: each creature's figure beside its name
                    mug = art.image(art.creature(cid), 48, 48) or pixel.image(pixel.shape_for(c['Name']), 'foe', pixel.foe_tint(c['Name']), zoom=3)
                    t._imgs.append(mug)
                    t.image_create('end', image=mug, padx=4)
                    t.insert('end', '  ')
                t.insert('end', c['Name'], 'b')
                t.insert('end', '   AC %d, HP about %d, hits for %s\n%s\n\n' % (c['Ac'], c['Hp'], c['Dmg'], c.get('Text', '')))
        if not met:
            t.insert('end', 'Nothing yet. Every creature you fight is written down here.\n\n')
        known = []
        for m in self.state['Party']:
            known += [k for k in m.get('Known', []) if k not in known]
        t.insert('end', 'OLD WORLD DEVICES WORKED OUT (%d)\n' % len(known), 'h')
        for k in known:
            it = rules.item(k) or {}
            what = {'weapon': 'weapon, %s damage%s' % (it.get('Dice'), (', %d charges' % it['Charges']) if it.get('Charges') else ''),
                    'armor': 'armor, AC %s' % it.get('Ac'), 'ring': 'worn, +%s AC' % it.get('Ac'),
                    'heal': 'heals %s%s' % (it.get('Heal'), (', %d uses' % it['Charges']) if it.get('Charges') else ''),
                    'rad': 'removes %d rads' % -it.get('Rads', 0), 'goods': 'a valuable relic, worth %s bv' % it.get('Bv')}.get(it.get('Kind'), '')
            t.insert('end', k, 'b')
            t.insert('end', '   %s\n' % what)
        if not known:
            t.insert('end', 'None yet. Strange devices turn up in ruins, deep places and on the road; work them out with the code puzzle.\n')
        t.tag_config('h', font=FB, foreground=C['amber'])
        t.tag_config('b', font=FB, foreground=C['rust2'])
        t.config(state='disabled')

    def quest_log(self, *_):
        if not self.state:
            return
        w = tk.Toplevel(self.root, bg=C['panel'])
        w.title('Quest log')
        w.geometry('620x700')
        t = tk.Text(w, bg=C['panel'], fg=C['text'], font=F, wrap='word', bd=0, padx=16, pady=12)
        sb = tk.Scrollbar(w, command=t.yview)
        t.config(yscrollcommand=sb.set)
        sb.pack(side='right', fill='y')
        t.pack(fill='both', expand=True)
        qs = self.state['Quests']
        mp = mapview.load()
        mods = {p['Seen'].split(':')[0]: p['Name'] for p in mp['Places']}
        for head, want in (('OPEN', False), ('DONE', True)):
            items = [q for q, s in qs.items() if (s == 'done') == want]
            t.insert('end', '%s (%d)\n' % (head, len(items)), 'h')
            jobs = {j['Quest']: j for j in (self.state.get('GM') or {}).get('Jobs', {}).values()}
            for q in items:
                t.insert('end', '  %s ' % ('[x]' if want else '[ ]'), 'done' if want else 'open')   # 1.9.35: a box ticked when done, and where
                if q in jobs:
                    t.insert('end', 'Odd job: %s' % jobs[q]['Title'], 'name')
                else:
                    t.insert('end', game.quest_title(q), 'name')
                where = mods.get(q.split('-')[0]) or ({'kesslers-door': "Kessler's Vault", 'wennas-garden': 'Cinder Hollow'}.get(q))
                t.insert('end', ('    %s' % where if where else '') + '\n', 'where')
            t.insert('end', '\n')
        t.tag_config('h', font=FB, foreground=C['amber'])
        t.tag_config('done', foreground=C['green'], font=('Consolas', 10, 'bold'))
        t.tag_config('open', foreground=C['amber'], font=('Consolas', 10, 'bold'))
        t.tag_config('where', foreground=C['dim'], font=('Segoe UI', 9, 'italic'))
        t.tag_config('name', font=F)
        self.mark_terms(t)
        t.config(state='disabled')

    def world_map(self, *_):
        """The world as you know it, drawn (mapview.py)."""
        if not self.state:
            return
        w = tk.Toplevel(self.root, bg=C['panel'])
        w.title('The world as you know it')
        cv = tk.Canvas(w, width=mapview.W, height=mapview.H, bg=mapview.INK['fog'], highlightthickness=0)
        cv.pack(padx=10, pady=10)
        if self.settings.get('Pictures', True):
            mapview.draw_world(cv, self.state)       # 1.9.22: the overworld in tiles (owner 22:55, Phantasy Star)
        else:
            mapview.draw(cv, self.state)

    def gear(self, *_):
        """1.9.22 (owner 22:55): the backpack as a grid of things. Pick who; every item is a tile with its count; the
        worn and wielded ones have an amber corner. Click a tile to see what it is and what you can do with it."""
        if not self.state or game.mode(self.state) != 'story':
            return
        w = tk.Toplevel(self.root, bg=C['panel'])
        w.title('Backpack')
        w.geometry('900x640')
        self.label(w, 'BACKPACK - pick who, then click a thing. Out of a fight, using gear costs no time.', FB, C['amber'], bg=C['panel']).pack(anchor='w', padx=12, pady=8)
        body = tk.Frame(w, bg=C['panel'])
        body.pack(fill='both', expand=True)
        sel = {'cid': self.state['Party'][0]['Id'], 'item': None}

        def draw():
            for x in body.winfo_children():
                x.destroy()
            if not w.winfo_exists():
                return
            row = tk.Frame(body, bg=C['panel'])
            row.pack(fill='x', padx=12)
            for m in game.alive(self.state):
                self.button(row, m['Name'], lambda i=m['Id']: (sel.update(cid=i, item=None), draw()), accent=(m['Id'] == sel['cid'])).pack(side='left', padx=2)
            c = game._member(self.state, sel['cid']) or self.state['Party'][0]
            ac, _ = rules.armor_class(c)
            self.label(body, '%s   HP %d/%d   AC %d   Rads %d' % (c['Name'], c['Hp']['cur'], c['Hp']['max'], ac, c.get('Rads', 0)),
                       F, C['text'], bg=C['panel']).pack(anchor='w', padx=12, pady=6)
            split = tk.Frame(body, bg=C['panel'])
            split.pack(fill='both', expand=True, padx=12)
            items = [(k, q) for k, q in sorted(c['Inventory'].items()) if q > 0]
            cols, tile = 7, 64
            cv = tk.Canvas(split, width=cols * (tile + 6) + 6, height=max(1, -(-len(items) // cols)) * (tile + 22) + 8, bg='#1c1712', highlightthickness=0)
            cv.pack(side='left', anchor='n')
            cv._imgs = []
            worn = set(c['Equipped'].values())
            for i, (k, q) in enumerate(items):
                x, y = 6 + (i % cols) * (tile + 6), 6 + (i // cols) * (tile + 22)
                tag = 'it%d' % i
                on = k == sel['item']
                cv.create_rectangle(x, y, x + tile, y + tile, fill='#2e2418' if on else '#2a2116', outline=C['amber'] if on else '#4a3c2e', width=2 if on else 1, tags=tag)
                ic = pixel.icon(k, rules.item(k), zoom=5)
                cv._imgs.append(ic)
                cv.create_image(x + tile // 2, y + tile // 2, image=ic, tags=tag)
                if q > 1:
                    cv.create_text(x + tile - 4, y + tile - 4, anchor='se', text='x%d' % q, fill=C['text'], font=('Consolas', 9, 'bold'), tags=tag)
                if k in worn:
                    cv.create_polygon(x, y, x + 14, y, x, y + 14, fill=C['amber'], outline='', tags=tag)
                short = k if len(k) <= 11 else k[:10] + '.'
                cv.create_text(x + tile // 2, y + tile + 9, text=short, fill=C['dim'], font=('Segoe UI', 8), tags=tag)
                cv.tag_bind(tag, '<Button-1>', lambda e, k=k: (sel.update(item=k), draw()))
                self.hover_item(cv, tag, k, ['You carry %d.%s' % (q, '  Worn or wielded.' if k in worn else '')])
            side = tk.Frame(split, bg=C['panel'])
            side.pack(side='left', fill='both', expand=True, padx=(12, 0))
            k = sel['item'] if sel['item'] in dict(items) else None
            if k is None:
                self.label(side, 'Click a thing to see it.' if items else 'The pack is empty.', F, C['dim'], bg=C['panel']).pack(anchor='w')
                return
            it = rules.item(k) or {}
            self.label(side, k + wear.tag(c, k), FB, C['rust2'], bg=C['panel'], wraplength=300).pack(anchor='w')
            facts = [it.get('Kind', '').title()]
            if it.get('Dice'):
                facts.append('%s damage%s' % (it['Dice'], (', range %d ft' % it['Range']) if it.get('Range') else ''))
            if it.get('Ac'):
                facts.append(('AC %d' if it['Kind'] == 'armor' else 'AC +%d') % it['Ac'])
            if it.get('Heal'):
                facts.append('heals %s' % it['Heal'])
            if it.get('Bv'):
                facts.append('worth about %d bv' % it['Bv'])
            if k in worn:
                facts.append('worn or wielded now')
            self.label(side, ' - '.join(f for f in facts if f), F, C['text'], bg=C['panel'], wraplength=300).pack(anchor='w', pady=(2, 8))
            kid = k.replace(' ', '_')
            acts = [(l, cmd) for l, cmd in game.pack_actions(self.state, c) if cmd.split()[1:2] == [kid]]
            if not acts:
                self.label(side, 'Nothing to do with it right now.', F, C['dim'], bg=C['panel']).pack(anchor='w')
            for label, cmd in acts[:12]:
                self.button(side, label, lambda cm=cmd: (self.do(cm), draw()), wide=True, wrap=300).pack(fill='x', pady=1)
        draw()

    def _drive(self, cid):
        d = self.state['Driving']
        if cid in d:
            d.remove(cid)
        else:
            d.append(cid)
        self.render()

    # ------------------------------------------------------------ sheet, help, save
    def sheet(self, idx):
        """1.9.22 (owner 22:55, Phantasy Star as the guide): the sheet as a status screen. Tabs for each member; on the
        left the portrait, HP and XP bars, the six abilities as tiles and what is worn in its slots; on the right the
        full detail in words (skills, attacks, traits, mutations, pack), as before."""
        if not self.state:
            return
        if getattr(self, '_sheet_win', None) is not None and self._sheet_win.winfo_exists():
            self._sheet_win.destroy()
        w = tk.Toplevel(self.root, bg=C['panel'])
        self._sheet_win = w
        w.geometry('1060x780')
        tabs = tk.Frame(w, bg=C['panel'])
        tabs.pack(fill='x', padx=10, pady=(8, 0))
        for i, m in enumerate(self.state['Party']):
            self.button(tabs, m['Name'], lambda j=i: self.sheet(j), accent=(i == idx)).pack(side='left', padx=2)
        body = tk.Frame(w, bg=C['panel'])
        body.pack(fill='both', expand=True)
        c = self.state['Party'][idx]
        w.title('Character sheet: %s' % c['Name'])
        self.status_card(body, c).pack(side='left', fill='y', padx=10, pady=10)
        self._sheet_body(w, body, c)

    def status_card(self, parent, c):
        """The left half of the sheet, drawn: portrait, name, bars, ability tiles, equipment slots."""
        W, H = 340, 690
        cv = tk.Canvas(parent, width=W, height=H, bg='#1c1712', highlightthickness=1, highlightbackground='#4a3c2e')
        cv._imgs = []
        face = self.face(c, 128)
        img = face or pixel.image(pixel.hero_shape(c), 'hero', pixel.HERO_TINTS.get(c['Role'], '#8a6a4a'), zoom=8)
        cv._imgs.append(img)
        cv.create_rectangle(12, 12, 148, 148, fill='#15110d', outline='#4a3c2e')
        cv.create_image(80, 80, image=img)
        o, r = rules.get('Origins', c['Origin']), rules.get('Roles', c['Role'])
        cv.create_text(160, 22, anchor='nw', text=c['Name'], fill=C['rust2'], font=('Georgia', 16, 'bold'), width=170)
        cv.create_text(160, 54, anchor='nw', text='%s%s\n%s, level %d' % (o['Name'], (' (%s)' % c['Stock']) if c.get('Stock') else '', r['Name'], c['Level']),
                       fill=C['text'], font=('Segoe UI', 10), width=170)
        ac, _ = rules.armor_class(c)
        cv.create_text(160, 104, anchor='nw', text='AC %d    Speed %d' % (ac, rules.speed(c)), fill=C['amber'], font=('Consolas', 11, 'bold'))
        cv.create_text(160, 124, anchor='nw', text='Rads %d%s' % (c.get('Rads', 0), ('   SICK %d' % rules.sickness(c)) if rules.sickness(c) else ''),
                       fill='#9fe070' if not rules.sickness(c) else C['red'], font=('Consolas', 10))

        def bar(y, label, cur, top, col):
            cv.create_text(14, y, anchor='w', text=label, fill=C['dim'], font=('Consolas', 9))
            cv.create_rectangle(60, y - 6, W - 70, y + 6, fill='#3a2a22', outline='')
            frac = max(0.0, min(1.0, cur / float(top or 1)))
            cv.create_rectangle(60, y - 6, 60 + int((W - 130) * frac), y + 6, fill=col, outline='')
            cv.create_text(W - 14, y, anchor='e', text='%d/%d' % (cur, top), fill=C['text'], font=('Consolas', 9))
        hpf = c['Hp']['cur'] / float(c['Hp']['max'] or 1)
        bar(170, 'HP', c['Hp']['cur'], c['Hp']['max'], '#5fae4f' if hpf > 0.5 else ('#d9a23a' if hpf > 0.25 else '#c0402a'))
        lo, hi = game.XP[c['Level'] - 1], game.XP[min(19, c['Level'])]
        bar(192, 'XP', c.get('Xp', 0) - lo, max(1, hi - lo), '#6a8ac0')
        a = rules.abilities(c)
        cv.create_text(14, 222, anchor='w', text='ABILITIES', fill=C['amber'], font=FB)
        for i, k in enumerate(rules.ABIL):
            x, y = 14 + (i % 3) * 106, 236 + (i // 3) * 66
            tg = 'ab' + k
            cv.create_rectangle(x, y, x + 98, y + 58, fill='#2a2116', outline='#4a3c2e', tags=tg)
            cv.create_text(x + 8, y + 12, anchor='w', text=k, fill=C['dim'], font=('Consolas', 10, 'bold'), tags=tg)
            cv.create_text(x + 49, y + 36, text=str(a[k]), fill=C['text'], font=('Georgia', 18, 'bold'), tags=tg)
            cv.create_text(x + 90, y + 12, anchor='e', text=rules.sg(rules.mod(a[k])), fill=C['amber'], font=('Consolas', 10, 'bold'), tags=tg)
            self.hover_item(cv, tg, k, ['%s %d gives %s to rolls that use it.' % (k, a[k], rules.sg(rules.mod(a[k])))])
        cv.create_text(14, 386, anchor='w', text='WORN AND WIELDED', fill=C['amber'], font=FB)
        for i, (slot, word) in enumerate((('weapon', 'Weapon'), ('armor', 'Armour'), ('ring', 'Ring'))):
            y = 400 + i * 58
            name = c['Equipped'].get(slot)
            tg = 'slot' + slot
            cv.create_rectangle(14, y, W - 14, y + 50, fill='#2a2116', outline='#4a3c2e', tags=tg)
            cv.create_rectangle(20, y + 5, 60, y + 45, fill='#15110d', outline='#4a3c2e', tags=tg)
            if name:
                self.hover_item(cv, tg, name)
            if name:
                ic = pixel.icon(name, rules.item(name), zoom=4)
                cv._imgs.append(ic)
                cv.create_image(40, y + 25, image=ic)
            cv.create_text(70, y + 14, anchor='w', text=word.upper(), fill=C['dim'], font=('Consolas', 8))
            cv.create_text(70, y + 32, anchor='w', text=(name + wear.tag(c, name)) if name else '(nothing)', fill=C['text'] if name else C['dim'], font=('Segoe UI', 10))
        n = sum(q for q in c['Inventory'].values() if q > 0)
        cv.create_text(14, 584, anchor='w', text='PACK  %d things' % n, fill=C['amber'], font=FB)
        held = [k for k, q in sorted(c['Inventory'].items()) if q > 0][:14]
        for i, k in enumerate(held):
            x, y = 14 + (i % 7) * 46, 598 + (i // 7) * 44
            tg = 'pk%d' % i
            cv.create_rectangle(x, y, x + 40, y + 40, fill='#2a2116', outline='#4a3c2e', tags=tg)
            ic = pixel.icon(k, rules.item(k), zoom=3)
            cv._imgs.append(ic)
            cv.create_image(x + 20, y + 20, image=ic, tags=tg)
            self.hover_item(cv, tg, k, ['You carry %d.' % c['Inventory'][k]])
        return cv

    def _sheet_body(self, w, body, c):
        t = tk.Text(body, bg=C['panel'], fg=C['text'], font=F, wrap='word', bd=0, padx=16, pady=12)
        sbar = tk.Scrollbar(body, command=t.yview)
        t.config(yscrollcommand=sbar.set)
        sbar.pack(side='right', fill='y')
        t.pack(fill='both', expand=True)
        o, r, b = rules.get('Origins', c['Origin']), rules.get('Roles', c['Role']), rules.get('Backgrounds', c['Background'])
        t.insert('end', c['Name'] + '\n', 'h')
        t.insert('end', '%s%s %s %d, %s. %s\n' % (o['Name'], (' (%s)' % c['Stock']) if c.get('Stock') else '', r['Name'], c['Level'], b['Name'], c.get('Look', '')))
        a = rules.abilities(c)
        t.insert('end', '\nABILITIES\n', 'h2')
        t.insert('end', '   '.join('%s %d (%s)' % (k, a[k], rules.sg(rules.mod(a[k]))) for k in rules.ABIL) + '\n')
        ac, how = rules.armor_class(c)
        t.insert('end', '\nHP %d/%d   AC %d (%s)   Speed %d ft   Proficiency +%d   XP %d (next level at %d)\n' % (c['Hp']['cur'], c['Hp']['max'], ac, how, rules.speed(c), rules.prof(c['Level']), c.get('Xp', 0), game.XP[min(19, c['Level'])]))
        t.insert('end', rules.pack_line(c) + '\n')          # s13.1 the backpack (NetRunner)
        t.insert('end', 'Saves: %s.   Rads %d%s.\n' % (', '.join(r['Saves']), c.get('Rads', 0), ('  Sick %d' % rules.sickness(c)) if rules.sickness(c) else ''))
        t.insert('end', '\nSKILLS\n', 'h2')
        for s in sorted(rules.content()['Skills']):
            parts = rules.skill_parts(c, s)
            t.insert('end', '%s%-12s %s   (%s)\n' % ('* ' if s in c['Skills'] else '  ', s, rules.sg(dice.total(0, parts)), dice.bonus_text(parts) or '+0'))
        t.insert('end', '\nATTACKS\n', 'h2')
        for at in rules.attacks(c):
            t.insert('end', '%s: %s to hit, %s %s damage\n' % (at['Name'] + (wear.tag(c, at['Item']) if at.get('Item') else ''), rules.sg(dice.total(0, at['Parts'])), at['Dice'], rules.sg(rules.amod(c, at['Abil']))))
        for k in (c['Equipped'].get('weapon'), c['Equipped'].get('armor')):      # 1.9.66 (GEM-508): the sheet says so
            if k and wear.cond(c, k) == 'BROKEN':
                t.insert('end', '%s is broken. It does nothing until it is mended (Ctrl+G).\n' % k)
        t.insert('end', '\nORIGIN AND ROLE\n', 'h2')
        t.insert('end', '- ' + '\n- '.join(o['Traits']) + '\n- ' + r['Feature'] + '\n')
        for m in c.get('Modules', []):
            md = rules.get('Modules', m)
            t.insert('end', '- Module: %s: %s\n' % (md['Name'], md['Text']))
        if c['Mutations']:
            t.insert('end', '\nMUTATIONS\n', 'h2')
            for m in c['Mutations']:
                mm = rules.get('Mutations', m)
                t.insert('end', '%s (%s)\n  Power: %s\n  Quirk: %s\n' % (mm['Name'], mm['Kind'], mm['Power'], mm['Quirk']))
        t.insert('end', '\nPACK\n', 'h2')
        t.insert('end', ', '.join('%s x%d' % kv for kv in sorted(c['Inventory'].items())) + '\nWielding: %s\n' % ', '.join('%s: %s%s' % (s, k, wear.tag(c, k)) for s, k in c['Equipped'].items()))
        t.tag_config('h', font=FH, foreground=C['rust2'])
        t.tag_config('h2', font=FB, foreground=C['amber'])
        self.mark_terms(t)                                    # 1.9.23: hover any ability, skill, item or mutation
        t.config(state='disabled')

    def help(self, page=None):
        folder = os.path.join(ROOT, 'data', 'help')
        pages = sorted(p for p in os.listdir(folder) if p.endswith('.md'))
        w = tk.Toplevel(self.root, bg=C['panel'])
        w.title('Ashfall help')
        w.geometry('1000x720')
        lb = tk.Listbox(w, bg=C['panel2'], fg=C['text'], font=F, width=30, bd=0, selectbackground=C['rust'], activestyle='none')
        lb.pack(side='left', fill='y')
        t = tk.Text(w, bg=C['panel'], fg=C['text'], font=('Georgia', 12), wrap='word', bd=0, padx=18, pady=12)
        t.pack(side='left', fill='both', expand=True)
        t.tag_config('h', font=FH, foreground=C['rust2'])
        t.tag_config('b', font=('Georgia', 12, 'bold'))
        titles = []
        for p in pages:
            with open(os.path.join(folder, p), encoding='utf-8') as h:
                first = h.readline().strip('# \n') or p
            titles.append(first)
            lb.insert('end', first)

        def showp(i):
            t.config(state='normal')
            t.delete('1.0', 'end')
            with open(os.path.join(folder, pages[i]), encoding='utf-8') as h:
                for line in h:
                    if line.startswith('#'):
                        t.insert('end', line.strip('# \n') + '\n', 'h')
                        continue
                    if line.lstrip().startswith(('- ', '* ')):
                        line = '  • ' + line.lstrip()[2:]
                    for j, part in enumerate(re.split(r'\*\*', line)):
                        t.insert('end', part, 'b' if j % 2 else ())
            t.config(state='disabled')
        lb.bind('<<ListboxSelect>>', lambda e: lb.curselection() and showp(lb.curselection()[0]))
        i = pages.index(page) if page in pages else 0
        lb.selection_set(i)
        showp(i)

    def autosave(self):
        """True when it saved (AF-53: the caller says so in the log)."""
        if self.keep('auto', quiet=True):
            self.saved_at = 'Day %d' % self.state['Day']
            return True
        return False

    def credits(self):
        st = self.state
        ch = st['Party'][0]
        w = tk.Toplevel(self.root, bg=C['bg'])
        w.title('Ashfall - the end')
        w.geometry('760x760')
        t = tk.Text(w, bg=C['bg'], fg=C['text'], font=('Georgia', 13), wrap='word', bd=0, padx=30, pady=24)
        t.pack(fill='both', expand=True)
        t.insert('end', 'ASHFALL\n', 'h')
        t.insert('end', 'The campaign is complete.\n\n', 'i')
        end = {'spire-seeds-shared': 'You shared the seeds of the Spire with every field.',
               'spire-woken': 'You let the Church wake the Spire.',
               'spire-vane-deal': 'You made a deal with Syndic Vane.'}
        t.insert('end', 'YOUR STORY\n', 'h2')
        t.insert('end', '%s, %s %s, level %d. %d days since the vault door opened.\n' % (
            ch['Name'], rules.get('Origins', ch['Origin'])['Name'], rules.get('Roles', ch['Role'])['Name'], ch['Level'], st['Day']))
        for f, txt in end.items():
            if f in st['Flags']:
                t.insert('end', txt + '\n')
        done = [q.replace('-', ' ').title() for q, v in st['Quests'].items() if v == 'done']
        t.insert('end', 'Quests finished: %d. %s.\n' % (len(done), ', '.join(done)))
        mates = [c['Name'] + (' (fallen)' if c.get('Dead') else '') for c in st['Party'][1:]]
        if mates:
            t.insert('end', 'Walked with you: %s.\n' % ', '.join(mates))
        reps = [(game.factions().get(f, {}).get('Name', f), game.rep_name(n)) for f, n in sorted((st.get('Rep') or {}).items()) if n]
        if reps:
            t.insert('end', '\nHOW THE FACTIONS REMEMBER YOU\n', 'h2')
            for n, r in reps:
                t.insert('end', '%s: %s\n' % (n, r))
        t.insert('end', '\nMADE BY\n', 'h2')
        t.insert('end', 'Design and direction: Michael Knight, Knight Infotech Studios / Simulacrum Studios.\n'
                        'Story, quests, help and tips: Scribe.\nEngine and rules: Doc.\n'
                        'Built on what we learned making Split Horizon.\n\n'
                        'Every name, place and creature in this world is our own.\n\n'
                        'You can keep playing: Cinder Hollow is still there, and so is the road.\n')
        t.tag_config('h', font=FT, foreground=C['rust2'], justify='center')
        t.tag_config('i', font=('Georgia', 14, 'italic'), foreground=C['dim'], justify='center')
        t.tag_config('h2', font=FB, foreground=C['amber'])
        t.config(state='disabled')
        self.button(w, 'Close', w.destroy).pack(pady=10)

    def save(self):
        if not self.state:
            return
        if self.keep('keep'):
            self.saved_at = 'Day %d' % self.state['Day']
            self.show(['-- Saved: %s.' % saves.name_of(self.state)])
            self.update_status()

    def load_window(self):
        """1.9.32: the saved games as slots, newest first: each with its party's faces, the wanderer, level, place, day
        and when it was saved. Click Load (or double-click a slot). Other file... still opens any save."""
        import datetime
        files = self.shelf().list()
        w = tk.Toplevel(self.root, bg=C['bg'])
        w.title('Saved games')
        w.geometry('760x620')
        w.transient(self.root)
        self.label(w, 'SAVED GAMES: load one, or delete the old ones', FH, C['rust2']).pack(anchor='w', padx=14, pady=(12, 4))
        outer = tk.Frame(w, bg=C['bg'])
        outer.pack(fill='both', expand=True, padx=10)
        cv = tk.Canvas(outer, bg=C['bg'], highlightthickness=0)
        sb = tk.Scrollbar(outer, command=cv.yview)
        cv.configure(yscrollcommand=sb.set)
        sb.pack(side='right', fill='y')
        cv.pack(side='left', fill='both', expand=True)
        inner = tk.Frame(cv, bg=C['bg'])
        cv.create_window((0, 0), window=inner, anchor='nw', width=720)
        inner.bind('<Configure>', lambda e: cv.configure(scrollregion=cv.bbox('all')))
        cv.bind('<MouseWheel>', lambda e: cv.yview_scroll(-1 * (e.delta // 120), 'units'))
        w._imgs = []

        def go(p):
            if self.load(p):
                w.destroy()

        def drop(p):
            """1.9.60 (owner 2026-12-02 17:08 "a saves manager so they can delete old saves"): asked first, then moved to
            saves\\_Delete, so a slip can be undone by moving the file back."""
            if not messagebox.askyesno('Delete this save?', 'Delete "%s"?\n\nIt moves to the saves\\_Delete folder, so you can still '
                                       'move it back if you change your mind.' % p.label, parent=w):
                return
            try:
                self.shelf().remove(p.slot)
            except OSError as e:
                messagebox.showwarning('Not deleted', 'That save could not be moved (%s).' % (e.strerror or e), parent=w)
                return
            w.destroy()
            self.load_window()
            if not self.state:
                self.title_screen()                         # its Continue button may have named this one
        shown = 0
        for p in files:
            try:
                d = self.shelf().open(p.slot)[0]
            except saves.SaveRefused as no:
                self.label(inner, '%s: %s' % (p.label or p.slot, no), F, C['dim'], wraplength=690).pack(anchor='w', padx=8, pady=4)
                continue
            party, lead = d['Party'], d['Party'][0]
            card = tk.Frame(inner, bg=C['panel'], highlightthickness=1, highlightbackground=C['line'], cursor='hand2')
            card.pack(fill='x', pady=4)
            faces = tk.Frame(card, bg=C['panel'])
            faces.pack(side='left', padx=8, pady=8)
            for m in party[:4]:
                img = self.face(m, 48) if isinstance(m, dict) else None
                if img is not None:
                    w._imgs.append(img)
                    tk.Label(faces, image=img, bg=C['panel']).pack(side='left', padx=1)
            info = tk.Frame(card, bg=C['panel'])
            info.pack(side='left', fill='x', expand=True, padx=6)
            mod = saves.place(d)
            mod = mod[:1].upper() + mod[1:]
            kind = saves.KINDS[saves.Shelf.split(p.slot)[1]]
            when = datetime.datetime.fromtimestamp(p.saved_at).strftime('%d %b, %H:%M')
            self.label(info, '%s  -  level %s %s' % (lead.get('Name', '?'), lead.get('Level', '?'), (rules.get('Roles', lead.get('Role', '')) or {}).get('Name', '')),
                       FB, C['amber'], bg=C['panel']).pack(anchor='w')
            self.label(info, '%s, day %s, %s' % (mod, d.get('Day', '?'), str(d.get('Difficulty', '')).title()), F, C['text'], bg=C['panel']).pack(anchor='w')
            self.label(info, '%s  -  %s  -  %d in the party' % (kind, when, len(party)), F, C['dim'], bg=C['panel']).pack(anchor='w')
            self.button(card, 'Delete', lambda p=p: drop(p)).pack(side='right', padx=(0, 10))      # 1.9.60 (owner 17:08): a saves manager
            self.button(card, 'Load', lambda p=p: go(p), accent=(shown == 0)).pack(side='right', padx=10)
            for wdg in [card, faces, info] + list(info.winfo_children()):
                wdg.bind('<Double-Button-1>', lambda e, p=p: go(p))
            shown += 1
        if not shown:
            self.label(inner, 'No saved games yet. Ctrl+S saves; the game also saves itself as you go.', F, C['dim']).pack(anchor='w', pady=20)
        bad = self.shelf().damaged()                        # 1.9.66: a save that will not open is named, not passed over in silence
        for f, why in bad:
            self.label(inner, 'Will not open: %s. %s The file is kept.' % (f, why), F, C['dim'], wraplength=690).pack(anchor='w', padx=8, pady=4)
        row = tk.Frame(w, bg=C['bg'])
        row.pack(fill='x', padx=14, pady=10)

        def other():
            os.makedirs(SAVES, exist_ok=True)
            path = filedialog.askopenfilename(initialdir=SAVES, filetypes=[('Ashfall saves', '*.json *.bak *.pre-savekit')])
            if path:
                go(path)
        self.button(row, 'Other file...', other).pack(side='left')
        self.button(row, 'Close', w.destroy).pack(side='right')
        w.bind('<Escape>', lambda e: w.destroy())
        return w

    def load(self, path=None):
        """path: a save of the list, or a file from anywhere. True when it is open. The new game is read and checked first, then
        the running one is saved, and only then does it give way (1.9.66, GEM-506)."""
        if not path:
            return self.load_window()                       # 1.9.32: the save slots
        shelf = self.shelf()
        try:
            if isinstance(path, str):
                st, why = shelf.open_file(path), ''
            else:
                st, info = shelf.open(path.slot)
                why = info.why
        except saves.SaveRefused as no:
            messagebox.showwarning('That save will not open', str(no), parent=self.root)
            return False
        own = self.state and not isinstance(path, str) and path.slot == shelf.slot(shelf.id_of(self.state), 'auto')
        if own:                                             # back to this wanderer's own autosave: saving first would write over it
            if not messagebox.askyesno('Go back?', 'Go back to %s?\n\nWhat happened since then is lost.' % path.label, parent=self.root):
                return False
        elif not self.leave_game('Open the other save anyway?'):
            return False
        return self.play_on(st, why)

    def play_on(self, st, why=''):
        """Show a game that was opened. If the window cannot show it, the running one comes back untouched."""
        was, dice_were, hard = self.state, (rng.state() if rng.started() else None), self.settings['Difficulty']
        try:
            self._show_loaded(st)
        except Exception:
            _crash_log('opening a save: ' + traceback.format_exc())
            self.state = was
            self.settings['Difficulty'] = hard
            if dice_were:
                rng.init(dice_were['Seed'], dice_were['Draws'])
            messagebox.showwarning('That save will not open', 'That save could not be shown. It is kept as it is.', parent=self.root)
            if was:
                self.build_game()
                self.show(was['Log'][-80:])
                self.render()
            else:
                self.title_screen()
            return False
        if why:
            messagebox.showinfo('An earlier save', why, parent=self.root)
        return True

    def _show_loaded(self, st):
        saves.start_dice(st)
        self.state = st
        for m in self.state.get('Party', []) + list((self.state.get('Roster') or {}).values() if isinstance(self.state.get('Roster'), dict) else []):
            if isinstance(m, dict) and not m.get('Form') and m.get('Origin'):
                m['Form'] = form.for_character(m)          # 1.9.33: an older save's people get their faces (looks only)
        self.settings['Difficulty'] = self.state['Difficulty']
        self.build_game()
        self.show(self.state['Log'][-80:])
        self.render()
        self.saved_at = 'Day %d' % self.state['Day']
        sc = game.scene(self.state) if game.mode(self.state) == 'story' else None
        if sc:
            self.read_lines(['Day %d. %s' % (self.state['Day'], game.view(self.state)['Title'])] + [game.fmt(self.state, t) if hasattr(game, 'fmt') else t for t in sc.get('Text', [])])


def _crash_log(text):
    """AF-53 (Pat lost progress after a crash on alt-tab): any error the window would have swallowed is written to
    crash-log.txt beside the game, with the version, so the next one can be found and fixed."""
    import time as _t
    try:
        with open(os.path.join(ROOT, 'crash-log.txt'), 'a', encoding='utf-8') as h:
            h.write('\n=== %s  Ashfall %s, Python %s\n%s' % (_t.strftime('%Y-%m-%d %H:%M:%S'),
                    getattr(sys.modules.get('ashfall'), 'VERSION', '?'), sys.version.split()[0], text))
    except OSError:
        pass


def main():
    import traceback
    sys.excepthook = lambda t, v, tb: (_crash_log(''.join(traceback.format_exception(t, v, tb))), sys.__excepthook__(t, v, tb))
    root = tk.Tk()

    def on_error(t, v, tb):                                 # AF-53: an error in a click or a timer: log it, keep the window up
        _crash_log(''.join(traceback.format_exception(t, v, tb)))
        try:
            app.show(['Something went wrong there; it is written to crash-log.txt. Your autosave is safe (Continue on the title screen).'])
        except Exception:
            pass
    root.report_callback_exception = on_error
    try:
        root.tk.call('tk', 'scaling', 1.25)
    except tk.TclError:
        pass
    app = App(root)
    root.mainloop()
