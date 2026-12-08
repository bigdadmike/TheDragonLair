"""dossier.py - the character screens (owner 2026-11-25 23:33: "character screens, and everything that we saw in
shadow run"), in the same cockpit steel as the Lattice.

Four tabs:
  RUNNER    your face, handle, rank and level with the experience to the next, who you were before the deck,
            heat / humanity / satisfaction / credits, reputation, every skill as rank pips (hover: what it changes),
            and your implants with what they cost you.
  DECK      the chassis, memory, integrity, trace and cooling, and every program you own as a card: loaded or in
            storage, its strength, protocol, ticks and memory.
  CREW      a dossier card for each crew member: face, class and school, wage, loyalty, burnout, whether they are out.
  STANDING  each faction as a bar from -100 to 100 with its rank word.
dossier_model() is pure (the tests read it); DossierView draws it."""
from . import contracts, deckart, difficulty as difficulty_module, economy, factions, journal, life as life_module, party, portrait
from .matrixview import HUD as NET_HUD

# THE RIG (owner 09:33): the dossier is meatspace, so it is amber phosphor like the console; the net keeps its cyan
HUD = dict(NET_HUD, Text='#FFC56A', Dim='#A07C45', Line='#5A4A2A', Glass='#0A0F0C', Bezel='#1C2024', Bezel2='#2B3036')


def dossier_model(game):
    state, content = game['State'], game['Content']
    level = int(state['Level'])
    xp = int(state['Xp'])
    this_level = 100 * level * (level - 1) // 2
    next_level = 100 * (level + 1) * level // 2
    bg = next((f[3:] for f in state['Flags'] if str(f).startswith('bg-')), content['Backgrounds'].get('Default', ''))
    background = next((b for b in content['Backgrounds'].get('Backgrounds', []) if b['Id'] == bg), None)
    skills = []
    for record in content['Skills']:
        skills.append({'Id': record['Id'], 'Name': record['Name'], 'Family': record.get('Family', ''), 'Rank': journal.skill_rank(state, record['Id']),
                       'Changes': record.get('Changes', ''), 'Trained': record.get('Trained', '')})
    catalog = {i['Id']: i for i in content['Implants']}
    implants = [{'Name': catalog[i]['Name'], 'Humanity': int(catalog[i].get('Humanity', 0)), 'What': catalog[i].get('Description', '')}
                for i in state['Implants'] if i in catalog]
    programs = {p['Id']: p for p in content['Programs']}
    deck = state['Deck']
    cards = []
    for pid in deck['Owned']:
        p = programs.get(pid)
        if p:
            cards.append({'Id': pid, 'Name': p['Name'], 'Category': p['Category'], 'Strength': int(p['Strength']), 'Protocol': str(p.get('Protocol', '')),
                          'Ticks': int(p['Ticks']), 'Memory': int(p['MemoryCost']), 'Loaded': pid in deck['Loaded'], 'What': p.get('Description', '')})
    used = sum(c['Memory'] for c in cards if c['Loaded'])
    roster = {m['Id']: m for m in content['Crew'].get('Members', [])}
    crew = []
    for member_id in state['Crew']['Roster']:
        record = roster.get(member_id, {'Name': member_id, 'Class': ''})
        life = state['Crew']['Members'].get(member_id, {})
        crew.append({'Id': member_id, 'Name': record.get('Name', member_id), 'Class': record.get('Class', ''), 'School': record.get('School', ''),
                     'Wage': int(record.get('Wage', 0)), 'Loyalty': int(life.get('Loyalty', 0)), 'Burnout': int(life.get('Burnout', 0)),
                     'Out': int(life.get('OutUntil', 0)) > int(state['Day']), 'Seated': member_id in state['Crew']['Seated'], 'Line': record.get('Line', '')})
    crew.sort(key=lambda m: not m['Seated'])               # SH2: a bigger roster: the three on the next job first
    standing = [{'Id': f['Id'], 'Name': f['Name'], 'Value': int(state['Standing'].get(f['Id'], 0)), 'Rank': factions.rank_name(int(state['Standing'].get(f['Id'], 0)))}
                for f in content['Factions']]
    return {'Handle': state['Handle'], 'Level': level, 'Rank': journal.rank_title(level), 'Role': party.ROLE_NAMES[party.primary(state)], 'Xp': xp, 'XpFrom': this_level, 'XpTo': next_level,
            'SkillPoints': int(state.get('SkillPoints', 0)), 'Background': background['Name'] if background else '', 'BackgroundLine': background.get('Line', '') if background else '',
            'Heat': int(state['Heat']), 'Humanity': int(state['Humanity']), 'Satisfaction': economy.satisfaction(state, content), 'Credits': int(state['Credits']),
            'Outfit': str(life_module.ensure(state).get('Clothes', {}).get('Level', 'street')),
            'Day': int(state['Day']), 'Act': int(state['Act']), 'Rep': dict(state['Rep']), 'Skills': skills, 'Implants': [i['Name'] for i in implants],
            'ImplantRows': implants, 'Deck': {'Chassis': deck.get('Chassis', ''), 'Memory': used, 'MemoryMax': int(deck['MemoryMax']), 'Integrity': int(deck['Integrity']),
                                             'Trace': 40 + int(deck.get('TraceBonus', 0)), 'Cooling': int(deck.get('Cooling', 0))},
            'Programs': cards, 'Crew': crew, 'Standing': standing,
            'LevelMax': journal.LEVEL_MAX, 'Difficulty': difficulty_module.name(state, content), 'Rating': contracts.rating(state)[0],
            'Stash': len(state.get('Stash') or [])}


class DossierView:
    TABS = ('RUNNER', 'DECK', 'CREW', 'STANDING', 'RIVALS')

    def __init__(self, app, tk):
        self.app, self.tk = app, tk
        from . import rig
        self.win = rig.make_bay(app, 'DOSSIER')                # inside the rig's frame (owner 09:33)
        self.win.title('DOSSIER - Split Horizon')
        self.win.configure(bg='#000000')
        self.win.geometry('1180x780')
        self.win.minsize(1000, 700)
        self.cv = tk.Canvas(self.win, bg='#000000', highlightthickness=0, bd=0)
        self.bar = rig.RigScrollbar(tk, self.win, command=self.cv.yview)     # a short screen (1366 x 768) scrolls the sheet
        self.cv.configure(yscrollcommand=self.bar.set)
        self.bar_shown = False
        self.cv.pack(side='left', fill='both', expand=True)
        for sequence, step in (('<MouseWheel>', None), ('<Button-4>', -3), ('<Button-5>', 3)):
            self.cv.bind(sequence, lambda e, s_=step: self.bar_shown and self.cv.yview_scroll(s_ if s_ else (-3 if e.delta > 0 else 3), 'units'))
        self.tab, self.faces, self.closed = 'RUNNER', [], False
        self.cv.bind('<Configure>', lambda e: self.fill())
        self.win.protocol('WM_DELETE_WINDOW', self.close)
        self.fill()

    def alive(self):
        return not self.closed and self.win.winfo_exists()

    def close(self):
        self.closed = True
        try:
            self.win.destroy()
        except Exception:
            pass

    def _font(self, size, bold=False):
        """Pixel-sized (a negative Tk size), so the drawn screen keeps its layout on a 125% Windows screen (THE RIG)."""
        return self.app.pixel_font(size, bold)

    def _bar(self, x, y, w, value, top, color, label, text=None):
        c = self.cv
        c.create_text(x, y, text=label, anchor='w', fill=HUD['Dim'], font=self._font(8, True))
        c.create_text(x + w, y, text=text if text is not None else '%d / %d' % (value, top), anchor='e', fill=HUD['Text'], font=self._font(8, True))
        c.create_rectangle(x, y + 9, x + w, y + 19, fill='#0C1A18', outline='')
        share = max(0.0, min(1.0, value / float(max(1, top))))
        c.create_rectangle(x, y + 9, x + w * share, y + 19, fill=color, outline='')

    def _panel(self, x0, y0, x1, y1, title):
        c = self.cv
        c.create_rectangle(x0, y0, x1, y1, fill=HUD['Bezel'], outline='#000000', width=2)
        for rx, ry in ((x0 + 6, y0 + 6), (x1 - 6, y0 + 6), (x0 + 6, y1 - 6), (x1 - 6, y1 - 6)):
            c.create_oval(rx - 2, ry - 2, rx + 2, ry + 2, fill=HUD['Rivet'], outline='')
        c.create_rectangle(x0 + 10, y0 + 22, x1 - 10, y1 - 10, fill=HUD['Glass'], outline=HUD['Line'])
        c.create_text(x0 + 14, y0 + 12, text=title, anchor='w', fill=HUD['Amber'], font=self._font(9, True))
        return x0 + 18, y0 + 30, x1 - 18, y1 - 16

    def fill(self):
        if not self.alive() or self.app.game is None:
            return
        c = self.cv
        c.delete('all')
        self.faces = []
        w, h = max(1000, c.winfo_width()), max(700, c.winfo_height())
        need = h > c.winfo_height() + 4 and c.winfo_height() > 1
        if need != self.bar_shown:
            self.bar_shown = need
            if need:
                self.bar.pack(side='right', fill='y', before=c)
            else:
                self.bar.pack_forget()
                c.yview_moveto(0)
        c.configure(scrollregion=(0, 0, w, h))
        m = dossier_model(self.app.game)
        c.create_rectangle(0, 0, w, h, fill='#05080A', outline='')
        c.create_rectangle(0, 0, w, 54, fill=HUD['Bezel'], outline='')
        c.create_text(20, 27, text='DOSSIER', anchor='w', fill=HUD['Amber'], font=self._font(16, True))
        for i, tab in enumerate(self.TABS):
            x = 160 + i * 132
            on = tab == self.tab
            tag = 'tab-%s' % tab
            c.create_rectangle(x, 12, x + 124, 44, fill=HUD['Amber'] if on else '#353B41', outline='#4A5259', tags=tag)
            c.create_text(x + 62, 28, text=tab, fill='#0A0F0C' if on else '#E9D3A2', font=self._font(10, True), tags=tag)
            c.tag_bind(tag, '<Button-1>', lambda e, t=tab: self._go(t))
        c.create_text(w - 200, 27, text='DAY %d   ACT %d   %d CREDITS' % (m['Day'], m['Act'], m['Credits']), anchor='e', fill=HUD['Text'], font=self._font(10, True))
        c.create_rectangle(w - 180, 12, w - 20, 44, fill='#353B41', outline=HUD['Amber'], tags='print-sheet')   # the paper sheet (sheet.py)
        c.create_text(w - 100, 28, text='PRINT SHEET', fill=HUD['Amber'], font=self._font(10, True), tags='print-sheet')
        c.tag_bind('print-sheet', '<Button-1>', lambda e: (getattr(self.app, 'sfx', lambda *a: None)(), self.app.print_sheet()))
        c.tag_bind('print-sheet', '<Enter>', lambda e: c.configure(cursor='hand2'))
        c.tag_bind('print-sheet', '<Leave>', lambda e: c.configure(cursor=''))
        getattr(self, '_' + self.tab.lower())(m, 0, 60, w, h)

    def _go(self, tab):
        self.tab = tab
        self.fill()

    def _runner(self, m, x0, y0, x1, y1):
        c = self.cv
        ax, ay, bx, by = self._panel(x0 + 10, y0 + 6, x0 + 330, y1 - 10, 'THE RUNNER')
        seed, gender = portrait.for_state(self.app.game['State'])
        face = portrait.photo(self.tk, self.win, seed, m['Implants'], 'decker', 10, m['Outfit'], gender)
        self.faces.append(face)
        c.create_image((ax + bx) / 2, ay + 146, image=face)
        c.create_rectangle((ax + bx) / 2 - 121, ay + 6, (ax + bx) / 2 + 121, ay + 286, outline=HUD['Line'])
        c.create_text((ax + bx) / 2, ay + 306, text=m['Handle'].upper(), fill=HUD['Amber'], font=self._font(18, True))
        c.create_text((ax + bx) / 2, ay + 326, text='%s %s  -  LEVEL %d OF %d' % (m.get('Role', 'Decker').upper(), m['Rank'].upper(), m['Level'], m.get('LevelMax', 20)), fill=HUD['Text'], font=self._font(10, True))
        c.create_text((ax + bx) / 2, ay + 341, text='RATING %s  -  %s' % (m.get('Rating', 'Green').upper(), m.get('Difficulty', 'Normal').upper()), fill=HUD['Dim'], font=self._font(8, True))
        self._bar(ax, ay + 356, bx - ax, m['Xp'] - m['XpFrom'], m['XpTo'] - m['XpFrom'], HUD['Cyan'], 'EXPERIENCE', '%d / %d' % (m['Xp'], m['XpTo']))
        if m['SkillPoints']:
            c.create_text(ax, ay + 382, text='%d SKILL POINT%s TO SPEND' % (m['SkillPoints'], '' if m['SkillPoints'] == 1 else 'S'), anchor='w', fill=HUD['Gold'], font=self._font(9, True))
        c.create_text(ax, ay + 404, text='// LIFE PATH: ' + m['Background'].upper(), anchor='w', fill=HUD['Magenta'], font=self._font(9, True))
        line_id = c.create_text(ax, ay + 418, text=m['BackgroundLine'], anchor='nw', width=bx - ax, fill=HUD['Dim'], font=self._font(8))
        y = c.bbox(line_id)[3] + 6
        from . import perks
        bg = perks.background(self.app.game['State'], self.app.game['Content'])
        for text in (bg or {}).get('PerkText', []):
            t = c.create_text(ax + 10, y, text='+ ' + text, anchor='nw', width=bx - ax - 10, fill=HUD['Cyan'], font=self._font(8))
            y = c.bbox(t)[3] + 3
        # condition and reputation
        mx0 = x0 + 340
        from . import chrome
        state, content = self.app.game['State'], self.app.game['Content']
        attrs, skills = chrome.sheet_rows(state, content)
        ax, ay, bx, by = self._panel(mx0, y0 + 6, mx0 + 330, y0 + 214, 'CONDITION')
        self._bar(ax, ay + 6, bx - ax, m['Heat'], 20, HUD['Red'], 'HEAT')
        self._bar(ax, ay + 38, bx - ax, m['Humanity'], 100, HUD['Magenta'], 'HUMANITY')
        self._bar(ax, ay + 70, bx - ax, m['Satisfaction'], 100, '#FFB000', 'SATISFACTION')
        y = ay + 104
        c.create_text(ax, y, text='REPUTATION', anchor='w', fill=HUD['Dim'], font=self._font(8, True))
        for i, (name, value) in enumerate(sorted(m['Rep'].items())):
            c.create_text(ax + 6, y + 18 + 16 * i, text='%s %+d' % (name, value), anchor='w', fill=HUD['Text'], font=self._font(8))
        # attributes, base and modified (owner 00:20), the d20 modifier beside them (00:22)
        ax, ay, bx, by = self._panel(mx0, y0 + 220, mx0 + 330, y1 - 10, 'ATTRIBUTES  base / modified  (d20 mod)')
        open_points = chrome.points_open(state, content)
        for i, a in enumerate(attrs):
            y = ay + 6 + i * 26
            tag = 'at-%s' % a['Id']
            boosted = a['Score'] != a['Base']
            c.create_text(ax, y + 8, text=a['Name'].upper(), anchor='w', fill=HUD['Text'], font=self._font(9, True), tags=tag)
            c.create_text(ax + 120, y + 8, text='%d' % a['Base'], anchor='e', fill=HUD['Dim'], font=self._font(10, True), tags=tag)
            c.create_text(ax + 128, y + 8, text='/', anchor='w', fill=HUD['Dim'], font=self._font(9), tags=tag)
            c.create_text(ax + 160, y + 8, text='%d' % a['Score'], anchor='e', fill=HUD['Cyan'] if boosted else HUD['Text'], font=self._font(11, True), tags=tag)
            c.create_rectangle(ax + 176, y, ax + 212, y + 17, fill='#1E2A34', outline=HUD['Magenta'] if a['Mod'] > 0 else HUD['Line'], tags=tag)
            c.create_text(ax + 194, y + 8, text='%+d' % a['Mod'], fill=HUD['Amber'] if a['Mod'] > 0 else (HUD['Red'] if a['Mod'] < 0 else HUD['Dim']), font=self._font(9, True), tags=tag)
            for k in range(18):
                c.create_rectangle(ax + 220 + k * 4, y + 4, ax + 222 + k * 4, y + 13, fill=(HUD['Cyan'] if k < a['Base'] else HUD['Magenta']) if k < a['Score'] else '#14201E', outline='', tags=tag)
            parts = ', '.join('%s %+d' % (why, amt) for amt, why in a['Parts'])
            c.tag_bind(tag, '<Enter>', lambda e, t=a, p=parts: self._tip('%s %d (base %d), modifier %+d' % (t['Name'], t['Score'], t['Base'], t['Mod']),
                                                                       t['What'] + ('  Bonuses: ' + p + '.' if p else '')))
            c.tag_bind(tag, '<Leave>', lambda e: self.cv.delete('tip'))
        y = ay + 6 + len(attrs) * 26 + 8
        if open_points:
            c.create_text(ax, y, text='%d ATTRIBUTE POINT%s TO SPEND (RUNNER > Chrome)' % (open_points, '' if open_points == 1 else 'S'), anchor='w', fill=HUD['Gold'], font=self._font(8, True))
            y += 18
        c.create_text(ax, y, text='// IMPLANTS', anchor='w', fill=HUD['Magenta'], font=self._font(8, True))
        y += 16
        if not m['ImplantRows']:
            c.create_text(ax, y, text='All flesh. Clinic Row can change that.', anchor='nw', width=bx - ax, fill=HUD['Dim'], font=self._font(8))
        for imp in m['ImplantRows'][:4]:
            c.create_text(ax, y, text='%s  (-%d humanity)' % (imp['Name'], imp['Humanity']), anchor='nw', fill=HUD['Cyan'], font=self._font(8, True))
            y += 15
        # skills, base and modified
        sx0 = mx0 + 340
        game = self.app.game
        points = int(game['State'].get('SkillPoints', 0)) if game and game['Run'] is None else 0
        ax, ay, bx, by = self._panel(sx0, y0 + 6, x1 - 10, y1 - 10, 'SKILLS  ranks / with chips' + ('   //   %d POINT%s TO SPEND: CLICK +' % (points, '' if points == 1 else 'S') if points else ''))
        family = None
        y = ay + 4
        for s_ in sorted(skills, key=lambda s: (s['Family'], s['Name'])):
            if s_['Family'] != family:
                family = s_['Family']
                c.create_text(ax, y + 6, text=family.upper(), anchor='w', fill=HUD['Amber'], font=self._font(8, True))
                y += 18
            tag = 'skill-%s' % s_['Id']
            c.create_text(ax + 6, y + 6, text=s_['Name'], anchor='w', fill=HUD['Text'] if s_['Rank'] else HUD['Dim'], font=self._font(9, True), tags=tag)
            c.create_text(bx - 13 * 13 - 8, y + 6, text='%d / %d' % (s_['Base'], s_['Rank']) if s_['Rank'] != s_['Base'] else '%d' % s_['Base'], anchor='e',
                          fill=HUD['Magenta'] if s_['Rank'] != s_['Base'] else HUD['Dim'], font=self._font(9, True), tags=tag)
            for r in range(13):
                px = bx - 13 * 13 + r * 13
                fill = HUD['Cyan'] if r < s_['Base'] else (HUD['Magenta'] if r < s_['Rank'] else '#14201E')
                c.create_rectangle(px, y + 1, px + 9, y + 11, fill=fill, outline='', tags=tag)
            if points and s_['Base'] < 6:                 # train right here (the level-up's point, spent on the sheet)
                plus = 'train-%s' % s_['Id']
                px = bx - 13 * 13 - 70
                c.create_rectangle(px, y, px + 16, y + 13, fill='#3A2A0A', outline=HUD['Amber'], tags=plus)
                c.create_text(px + 8, y + 6, text='+', fill=HUD['Amber'], font=self._font(9, True), tags=plus)
                c.tag_bind(plus, '<Button-1>', lambda e, k=s_['Id']: self._train(k))
                c.tag_bind(plus, '<Enter>', lambda e: c.configure(cursor='hand2'))
                c.tag_bind(plus, '<Leave>', lambda e: c.configure(cursor=''))
            chips = ', '.join('%s +%d' % (why, amt) for amt, why in s_['Parts'])
            c.tag_bind(tag, '<Enter>', lambda e, t=s_, ch=chips: self._tip('%s %d%s' % (t['Name'], t['Base'], (' (with chips %d)' % t['Rank']) if t['Rank'] != t['Base'] else ''),
                                                                         '%s  %s%s' % (t['What'], ('Trained: ' + t['Trained']) if t['Trained'] else '', ('  Chips: ' + ch) if ch else '')))
            c.tag_bind(tag, '<Leave>', lambda e: self.cv.delete('tip'))
            y += 18
            if y > by - 16:
                break

    def _train(self, skill_id):
        getattr(self.app, 'sfx', lambda *a: None)()
        self.app.send('train %s' % skill_id)
        if self.alive():
            self.fill()                                  # the window refills it again when a threaded move lands

    def _animate(self):
        if getattr(self, '_anim', None) is not None or not self.alive():
            return

        def frame(n=[0]):
            self._anim = None
            if not self.alive() or self.tab != 'DECK':
                return
            n[0] += 1
            deckart.blink(self.cv, self.chassis, n[0])
            self._anim = self.app.root.after(60, frame)
        self._anim = self.app.root.after(60, frame)

    def _tip(self, title, text):
        c = self.cv
        c.delete('tip')
        w = c.winfo_width()
        c.create_rectangle(w - 470, 64, w - 14, 150, fill='#353B41', outline='#4A5259', tags='tip')
        c.create_text(w - 460, 74, text=title, anchor='nw', fill='#E9D3A2', font=self._font(10, True), tags='tip')
        c.create_text(w - 460, 94, text=text, anchor='nw', width=440, fill='#E9D3A2', font=self._font(9), tags='tip')

    def _deck(self, m, x0, y0, x1, y1):
        c, d = self.cv, m['Deck']
        ax, ay, bx, by = self._panel(x0 + 10, y0 + 6, x0 + 330, y1 - 10, 'THE DECK')
        c.create_text(ax, ay + 8, text=(d['Chassis'] or 'street').upper() + ' CHASSIS', anchor='w', fill=HUD['Amber'], font=self._font(12, True))
        # the deck itself, drawn for its chassis, lights blinking (owner 23:41)
        deckart.draw(c, ax + 10, ay + 140, bx - ax - 30, d['Chassis'] or 'street', sum(1 for p in m['Programs'] if p['Loaded']), d['MemoryMax'], font=self._font(8))
        self.chassis = d['Chassis'] or 'street'
        self._animate()
        self._bar(ax, ay + 290, bx - ax, d['Memory'], d['MemoryMax'], HUD['Cyan'], 'MEMORY LOADED')
        self._bar(ax, ay + 324, bx - ax, d['Integrity'], max(d['Integrity'], 10), '#2EE6A0', 'INTEGRITY', str(d['Integrity']))
        self._bar(ax, ay + 358, bx - ax, d['Trace'], 80, '#FFB000', 'TRACE YOU GO IN WITH', str(d['Trace']))
        c.create_text(ax, ay + 400, text='COOLING  %+d' % d['Cooling'], anchor='w', fill=HUD['Text'], font=self._font(9, True))
        ax, ay, bx, by = self._panel(x0 + 340, y0 + 6, x1 - 10, y1 - 10, 'PROGRAMS')
        cols = 3
        cw = (bx - ax) / float(cols)
        for i, p in enumerate(sorted(m['Programs'], key=lambda p: (not p['Loaded'], p['Category'], p['Name']))):
            px, py = ax + (i % cols) * cw, ay + (i // cols) * 132
            if py + 124 > by:
                break
            edge = HUD['Amber'] if p['Loaded'] else '#3E6D60'
            c.create_rectangle(px + 4, py + 4, px + cw - 4, py + 124, fill='#071412' if p['Loaded'] else '#0A0E10', outline=edge, width=2)
            c.create_text(px + 14, py + 18, text=p['Name'].upper(), anchor='w', fill=HUD['Text'], font=self._font(11, True))
            c.create_text(px + cw - 14, py + 18, text='LOADED' if p['Loaded'] else 'STORED', anchor='e', fill=edge, font=self._font(8, True))
            c.create_text(px + 14, py + 38, text='%s   %s' % (p['Category'].upper(), (p['Protocol'] or '-').upper()), anchor='w', fill=HUD['Dim'], font=self._font(8, True))
            for r in range(10):
                c.create_rectangle(px + 14 + r * 14, py + 50, px + 24 + r * 14, py + 60, fill=HUD['Cyan'] if r < p['Strength'] else '#14201E', outline='')
            c.create_text(px + cw - 14, py + 55, text='%d TICKS  %d MEM' % (p['Ticks'], p['Memory']), anchor='e', fill=HUD['Dim'], font=self._font(8, True))
            c.create_text(px + 14, py + 72, text=p['What'], anchor='nw', width=cw - 30, fill='#5FA08F', font=self._font(8))
            if self.app.game is not None and self.app.game['Run'] is None and p.get('Id'):     # click a card to load it or put it away
                tag = 'prog-%s' % p['Id']
                c.create_text(px + cw - 14, py + 112, text='CLICK: %s' % ('UNLOAD' if p['Loaded'] else 'LOAD'), anchor='e', fill=HUD['Dim'], font=self._font(7, True))
                c.addtag_enclosed(tag, px + 2, py + 2, px + cw - 2, py + 126)    # the whole card is the button (its filled face takes the click)
                c.tag_bind(tag, '<Button-1>', lambda e, pid=p['Id'], on=p['Loaded']: self._toggle_program(pid, on))
                c.tag_bind(tag, '<Enter>', lambda e, q=p: (c.configure(cursor='hand2'), self._tip('%s  -  %s, strength %d%s' % (q['Name'], q['Category'], q['Strength'],
                                                                                                          (', ' + q['Protocol']) if q['Protocol'] else ''),
                                                                              '%s  %d ticks, %d memory. Click to %s.' % (q['What'], q['Ticks'], q['Memory'],
                                                                                                                        'put it away' if q['Loaded'] else 'load it'))))
                c.tag_bind(tag, '<Leave>', lambda e: (c.configure(cursor=''), self.cv.delete('tip')))

    def _toggle_program(self, program_id, loaded):
        state = self.app.game['State']
        now = list(state['Deck']['Loaded'])
        want = [p for p in now if p != program_id] if loaded else now + [program_id]
        getattr(self.app, 'sfx', lambda *a: None)()
        self.app.send(('load %s' % ' '.join(want)).strip())
        if self.alive():
            self.fill()

    def _crew(self, m, x0, y0, x1, y1):
        """A character sheet for every crew member (owner 00:02): face, level and experience, wallet, wage, loyalty and
        burnout, their class skills as pips (hover one for what it does), what their skills and gear add to the rolls,
        and their gear: what they own and what they are saving for."""
        from . import crewlife
        c = self.cv
        state, content = self.app.game['State'], self.app.game['Content']
        if not m['Crew']:
            ax, ay, bx, by = self._panel(x0 + 10, y0 + 6, x1 - 10, y1 - 10, 'CREW')
            c.create_text((ax + bx) / 2, (ay + by) / 2, text='Nobody rides with you yet. The Noodle bar is where crews are found.', fill=HUD['Dim'], font=self._font(12))
            return
        crew = m['Crew'][:3]
        cw = (x1 - x0 - 20) / float(len(crew))
        for i, member in enumerate(crew):
            sm = crewlife.sheet_model(state, content, member['Id'])
            px0 = x0 + 10 + i * cw
            ax, ay, bx, by = self._panel(px0, y0 + 6, px0 + cw - 8, y1 - 10, '%s  //  %s' % (sm['Class'].upper() or 'CREW', ('OUT' if member['Out'] else 'ON THE CREW' if member['Seated'] else 'BENCHED')))
            face = portrait.photo(self.tk, self.win, sm['Name'], (), sm['Class'], 5, '', (crewlife.record(content, sm['Id']) or {}).get('Gender', ''))
            self.faces.append(face)
            c.create_image(ax + 62, ay + 72, image=face)
            c.create_rectangle(ax + 2, ay + 2, ax + 122, ay + 142, outline=HUD['Magenta'])
            c.create_line(ax + 2, ay + 142, ax + 18, ay + 150, ax + 122, ay + 150, fill=HUD['Magenta'])
            c.create_text(ax + 134, ay + 10, text=sm['Name'].upper(), anchor='w', fill=HUD['Amber'], font=self._font(16, True))
            c.create_text(ax + 134, ay + 32, text='%s%s' % (sm['Class'], (' / ' + sm['School']) if sm['School'] else ''), anchor='w', fill=HUD['Cyan'], font=self._font(9, True))
            c.create_text(ax + 134, ay + 50, text='LVL %d' % sm['Level'], anchor='w', fill=HUD['Text'], font=self._font(12, True))
            self._bar(ax + 134, ay + 66, bx - ax - 134, sm['Xp'], sm['XpTo'], HUD['Cyan'], 'EXP', '%d / %d' % (sm['Xp'], sm['XpTo']))
            c.create_text(ax + 134, ay + 102, text='WALLET %d   WAGE %d' % (sm['Wallet'], sm['Wage']), anchor='w', fill=HUD['Gold'], font=self._font(8, True))
            self._bar(ax + 134, ay + 116, bx - ax - 134, sm['Loyalty'], 10, HUD['Amber'], 'LOYALTY')
            now = party.order(state, sm['Id'])                  # SH2: their bot's standing order; a click moves it on
            nxt = party.ORDERS[(party.ORDERS.index(now) + 1) % len(party.ORDERS)]
            otag = 'order-%s' % sm['Id']
            c.create_text(ax + 134, ay + 150, text='BOT: %s  >' % party.ORDER_TEXT[now].upper(), anchor='w', fill=HUD['Green'] if 'Green' in HUD else HUD['Cyan'],
                          font=self._font(8, True), tags=otag)
            c.tag_bind(otag, '<Button-1>', lambda e, i=sm['Id'], o=nxt: e and self.app.send('party order %s %s' % (i, o)))
            c.tag_bind(otag, '<Enter>', lambda e, n=sm['Name']: self._tip('%s\'s bot' % n, 'Follow the plan: the safe way. Use judgement: takes the chances the odds favour. Ask me: their part waits for you. Click to change.'))
            y = ay + 166
            c.create_text(ax, y, text='// SKILLS', anchor='w', fill=HUD['Magenta'], font=self._font(9, True))
            y += 18
            for sk in sm['Skills']:
                tag = 'cs-%s-%s' % (sm['Id'], sk['Id'])
                c.create_text(ax + 4, y + 6, text=sk['Name'], anchor='w', fill=HUD['Text'] if sk['Rank'] else HUD['Dim'], font=self._font(9, True), tags=tag)
                for r in range(sk['Max']):
                    px = bx - sk['Max'] * 14 + r * 14
                    c.create_polygon(px, y + 11, px + 4, y + 1, px + 12, y + 1, px + 8, y + 11, fill=HUD['Cyan'] if r < sk['Rank'] else '#14201E', outline='', tags=tag)
                c.tag_bind(tag, '<Enter>', lambda e, k=sk, who=sm['Name']: self._tip('%s: %s %d of %d' % (who, k['Name'], k['Rank'], k['Max']), k['What'] + ' Rises as they level.'))
                c.tag_bind(tag, '<Leave>', lambda e: self.cv.delete('tip'))
                y += 20
            y += 6
            c.create_text(ax, y, text='// ON THE ROLLS', anchor='w', fill=HUD['Magenta'], font=self._font(9, True))
            y += 18
            effects = []
            if sm['Class'] == 'Gun':
                effects = [('To hit on the floor', '%+d' % sm['Hit'], 'Added to every shot he takes (Firearms and gear).'),
                           ('Guards to hit him', '%+d' % sm['Guard'], 'Taken off every guard\'s shot at him (Tactics and armour).'),
                           ('Extra HP', '%+d' % sm['Hp'], 'Added to his 10 HP on the floor (Toughness and plating).')]
            elif sm['Class'] in ('Decker', 'Rigger'):           # SH2: the net and the van
                from . import crewlife
                st, ct = self.app.game['State'], self.app.game['Content']
                if sm['Class'] == 'Decker':
                    effects = [('Trace limit on your deck', '%+d' % crewlife.bonus(st, ct, sm['Id'], 'net'), 'Added to the trace limit when she runs the net for you (Netrunning, Ghosting, gear, Logic).')]
                else:
                    effects = [('Getaway rolls', '%+d' % crewlife.bonus(st, ct, sm['Id'], 'drive'), 'Added to every leg of the getaway (Driving, gear, Reflex).'),
                               ('Drone pass', '%d nodes' % (4 + max(0, crewlife.bonus(st, ct, sm['Id'], 'drones'))), 'Nodes his drone maps before anyone jacks in (Drones, gear).')]
            else:
                effects = [('Help at a stop', '%+d' % (sm['Help'] + {'Mage': 12, 'Fixer': 15}.get(sm['Class'], 0)),
                            'On the trade net: %s.' % ('clouding the sniffer for a hack' if sm['Class'] == 'Mage' else 'knowing the price of a bribe'))]
                if sm['Talk']:
                    effects.append(('Talk bonus', '%+d' % sm['Talk'], 'Added when you talk your way past trouble with them along.'))
            for label, value, why in effects:
                tag = 'ce-%s-%s' % (sm['Id'], label.replace(' ', ''))
                c.create_text(ax + 4, y + 6, text=label, anchor='w', fill=HUD['Text'], font=self._font(9), tags=tag)
                c.create_text(bx, y + 6, text=value, anchor='e', fill=HUD['Amber'], font=self._font(10, True), tags=tag)
                c.tag_bind(tag, '<Enter>', lambda e, l=label, w=why: self._tip(l, w))
                c.tag_bind(tag, '<Leave>', lambda e: self.cv.delete('tip'))
                y += 20
            y += 6
            c.create_text(ax, y, text='// GEAR (they buy it themselves)', anchor='w', fill=HUD['Magenta'], font=self._font(9, True))
            y += 18
            for g in sm['Gear']:
                tag = 'cg-%s-%s' % (sm['Id'], g['Name'].replace(' ', ''))
                c.create_rectangle(ax + 2, y, ax + 14, y + 12, fill=HUD['Cyan'] if g['Owned'] else '', outline=HUD['Cyan'], tags=tag)
                c.create_text(ax + 22, y + 6, text=g['Name'], anchor='w', fill=HUD['Text'] if g['Owned'] else HUD['Dim'], font=self._font(9, True), tags=tag)
                c.create_text(bx, y + 6, text='OWNED' if g['Owned'] else '%d cr' % g['Price'], anchor='e', fill='#2EE6A0' if g['Owned'] else HUD['Dim'], font=self._font(8, True), tags=tag)
                c.tag_bind(tag, '<Enter>', lambda e, gg=g: self._tip(gg['Name'], gg['What'] + ('' if gg['Owned'] else ' Saving for it: %d cr.' % gg['Price'])))
                c.tag_bind(tag, '<Leave>', lambda e: self.cv.delete('tip'))
                y += 20
            if y + 30 < by:
                c.create_text(ax, y + 10, text=sm['Line'], anchor='nw', width=bx - ax, fill=HUD['Dim'], font=self._font(8))

    def _rivals(self, m, x0, y0, x1, y1):
        """The Commons board's runners: who they are, how good they have got, and how much they hate you."""
        from . import rivals
        c = self.cv
        rows = rivals.model(self.app.game['State'])
        ax, ay, bx, by = self._panel(x0 + 10, y0 + 6, x1 - 10, y1 - 10, 'THE COMMONS BOARD  //  RIVALS')
        cols = 2
        cw = (bx - ax) / float(cols)
        per = max(1, (len(rows) + 1) // 2)
        rh = min(80, (by - ay) / float(per))
        for i, r in enumerate(rows):
            px, py = ax + (i // per) * cw, ay + (i % per) * rh
            face = portrait.photo(self.tk, self.win, r['Name'], (), r['Style'], 2)
            self.faces.append(face)
            c.create_image(px + 26, py + 30, image=face)
            edge = HUD['Red'] if r['Nemesis'] else HUD['Line']
            c.create_rectangle(px + 2, py + 2, px + cw - 8, py + rh - 4, outline=edge, width=2 if r['Nemesis'] else 1)
            c.create_text(px + 58, py + 12, text=r['Name'].upper() + ('   NEMESIS' if r['Nemesis'] else ''), anchor='w',
                          fill=HUD['Red'] if r['Nemesis'] else HUD['Amber'], font=self._font(11, True))
            c.create_text(px + 58, py + 30, text='%s   skill %d   rep %d   %s' % (r['Style'], r['Skill'], r['Rep'], r['Status'].upper()), anchor='w',
                          fill=HUD['Dim'] if r['Status'] != 'active' else HUD['Text'], font=self._font(8, True))
            c.create_text(px + 58, py + 48, text='GRUDGE', anchor='w', fill=HUD['Dim'], font=self._font(8, True))
            for g in range(12):
                c.create_rectangle(px + 110 + g * 12, py + 43, px + 119 + g * 12, py + 53, fill=(HUD['Red'] if g >= 6 else HUD['Amber']) if g < r['Grudge'] else '#14201E', outline='')
            tag = 'rv-%s' % r['Id']
            c.create_rectangle(px + 2, py + 2, px + cw - 8, py + rh - 4, outline='', fill='', tags=tag)
            c.tag_bind(tag, '<Enter>', lambda e, rr=r: self._tip(rr['Name'], ('Why: ' + '; '.join(rr['Why'])) if rr['Why'] else
                       'No grudge yet. Beat them to an objective or jam their link and they will remember. At 3 they text you, at 5 they snipe your jobs, at 7 they tip off the Port Authority, at 9 they call you out.'))
            c.tag_bind(tag, '<Leave>', lambda e: self.cv.delete('tip'))

    def _standing(self, m, x0, y0, x1, y1):
        c = self.cv
        ax, ay, bx, by = self._panel(x0 + 10, y0 + 6, x1 - 10, y1 - 10, 'STANDING WITH THE FACTIONS OF MERIDIAN')
        mid = ax + 260 + (bx - ax - 420) / 2.0
        half = (bx - ax - 420) / 2.0
        from . import perks
        rules = perks.faction_rules(self.app.game['Content']).get('Factions', {})
        for i, f in enumerate(m['Standing']):
            y = ay + 20 + i * 72
            tier = perks.tier(self.app.game['State'], f['Id'], self.app.game['Content'])
            ranks = rules.get(f['Id'], {})
            now = ranks.get(tier, {}).get('Text', '') if tier else ''
            nxt = 'Liked at 30: %s' % ranks.get('Liked', {}).get('Text', '') if f['Value'] < 30 else ('Trusted at 60: %s' % ranks.get('Trusted', {}).get('Text', '') if f['Value'] < 60 else '')
            c.create_text(ax, y + 34, text=('%s: %s' % (tier.upper(), now)) if now else nxt, anchor='w', fill=(HUD['Red'] if tier == 'Hostile' else HUD['Cyan']) if now else HUD['Dim'],
                          font=self._font(8))
            c.create_text(ax, y + 10, text=f['Name'].upper(), anchor='w', fill=HUD['Text'], font=self._font(11, True))
            c.create_rectangle(mid - half, y + 2, mid + half, y + 20, fill='#0C1A18', outline='')
            c.create_line(mid, y - 2, mid, y + 24, fill=HUD['Dim'])
            share = max(-1.0, min(1.0, f['Value'] / 100.0))
            color = '#2EE6A0' if share > 0 else HUD['Red']
            c.create_rectangle(min(mid, mid + half * share), y + 4, max(mid, mid + half * share), y + 18, fill=color, outline='')
            c.create_text(bx - 140, y + 10, text='%+d' % f['Value'], anchor='e', fill=color if f['Value'] else HUD['Dim'], font=self._font(11, True))
            c.create_text(bx, y + 10, text=f['Rank'].upper(), anchor='e', fill=HUD['Amber'], font=self._font(9, True))
