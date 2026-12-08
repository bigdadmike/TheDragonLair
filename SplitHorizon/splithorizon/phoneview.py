"""phoneview.py - the phone, spruced up (owner 2026-11-25 23:59: "the message screen needs to be spruced up, also should
have a delete function... jobs and such came through messages... offers... tied into the trade systems").

A handset look: the contacts down the left, each with a face (or an icon for the city's services) and an unread badge;
the open thread on the right as bubbles, each with a picture of its kind (a briefcase for a job, a chart for the trade
report, a tag for an offer), its day, and what you can do with it: see a job's details or open the board, answer an
offer, open the trade net, or delete it. Delete the thread, everything read, or everything, from the bar at the
bottom. Reading a thread marks it read."""
from . import icons, jobs, phone, portrait, pulse

INK = {'Back': '#0B0C0D', 'Panel': '#14171A', 'Line': '#2E3338', 'Text': '#E9D3A2', 'Dim': '#8A8273', 'Accent': '#FFC56A', 'Cyan': '#28E0FF',
       'Mine': '#1E2A34', 'Job': '#2A2412', 'Trade': '#0F2A24', 'Offer': '#2A1E0A'}
SERVICES = {'TradeNet': 'chart', 'CALLIT': 'pad', 'The Numbers': 'pad', 'Harbor Mutual': 'house', 'Meridian Byte': 'file', 'Clinic Row Polytechnic': 'book'}


class PhoneView:
    def __init__(self, app, tk):
        self.app, self.tk = app, tk
        from . import rig
        self.win = rig.make_bay(app, 'PHONE')                # inside the rig's frame (owner 09:33)
        self.win.title('Phone')
        self.win.configure(bg=INK['Back'])
        self.win.geometry('980x680')
        self.win.minsize(820, 560)
        self.faces, self.closed, self.sender = {}, False, None
        top = tk.Frame(self.win, bg=INK['Back'])
        top.pack(fill='x', padx=12, pady=(10, 4))
        tk.Label(top, text='MESSAGES', bg=INK['Back'], fg=INK['Accent'], font=app.font(14, True)).pack(side='left')
        self.count = tk.Label(top, text='', bg=INK['Back'], fg=INK['Dim'], font=app.font(10, True))
        self.count.pack(side='left', padx=12)
        for word, what in (('Delete everything', 'all'), ('Delete read', 'read')):
            app._button(top, word, lambda w=what: self.delete(w))
        body = tk.Frame(self.win, bg=INK['Back'])
        body.pack(fill='both', expand=True, padx=12, pady=(0, 12))
        self.list = self._scroller(body, 300, 'left')
        self.thread = self._scroller(body, 0, 'left', expand=True)
        self.win.protocol('WM_DELETE_WINDOW', self.close)
        self.win.bind('<Escape>', lambda e: self.close())
        self.fill()

    def _scroller(self, parent, width, side, expand=False):
        tk = self.tk
        frame = tk.Frame(parent, bg=INK['Panel'], highlightthickness=1, highlightbackground=INK['Line'])
        frame.pack(side=side, fill='both', expand=expand, padx=(0, 8) if not expand else 0)
        cv = tk.Canvas(frame, bg=INK['Panel'], highlightthickness=0, bd=0, width=width or 600)
        bar = self.app._scrollbar(frame, cv.yview)
        cv.configure(yscrollcommand=bar.set)
        bar.pack(side='right', fill='y')
        cv.pack(side='left', fill='both', expand=True)
        cv.bind('<MouseWheel>', lambda e: cv.yview_scroll(-1 if e.delta > 0 else 1, 'units'))
        cv.bind('<Configure>', lambda e: self._draw_thread() if cv is getattr(self, 'thread', None) else None)
        return cv

    def alive(self):
        return not self.closed and self.win.winfo_exists()

    def close(self):
        self.closed = True
        try:
            self.win.destroy()
        except Exception:
            pass
        self.app.phone_win = None
        self.app._status()

    def face(self, sender, scale=2):
        key = (sender, scale)
        if key not in self.faces:
            if sender in SERVICES:
                self.faces[key] = icons.photo(self.tk, self.win, SERVICES[sender], INK['Panel'], scale * 2)
            else:
                self.faces[key] = portrait.photo(self.tk, self.win, sender, (), '', scale)
        return self.faces[key]

    def kind_icon(self, kind, bg):
        key = ('kind', kind, bg)
        if key not in self.faces:
            self.faces[key] = icons.photo(self.tk, self.win, icons.KINDS.get(kind, 'bubble'), bg, 2)
        return self.faces[key]

    # ------------------------------------------------------------------ filling

    def fill(self):
        if not self.alive() or self.app.game is None:
            return
        state = self.app.game['State']
        phone.number_all(state)
        found = phone.threads(state)
        self.count.configure(text='%d thread%s, %d unread' % (len(found), '' if len(found) == 1 else 's', phone.unread(state)))
        names = [s for s, _, _ in found]
        if self.sender not in names:
            self.sender = names[0] if names else None
        if self.sender:
            phone.thread(state, self.sender)                    # opening a thread reads it, before the list counts
        cv = self.list
        cv.delete('all')
        y = 6
        for sender, new, last in found:
            tag = 'c-%d' % y
            on = sender == self.sender
            cv.create_rectangle(4, y, 292, y + 70, fill='#22303A' if on else INK['Panel'], outline=INK['Accent'] if on else INK['Line'], tags=tag)
            cv.create_image(36, y + 35, image=self.face(sender, 2), tags=tag)
            cv.create_text(70, y + 16, text=sender if len(sender) <= 22 else sender[:21] + '.', anchor='w', fill=INK['Accent'] if new else INK['Text'], font=self.app.font(11, True), tags=tag)
            cv.create_text(70, y + 40, text=last['Text'][:34] + ('...' if len(last['Text']) > 34 else ''), anchor='w', fill=INK['Dim'], font=self.app.font(9), tags=tag)
            cv.create_text(70, y + 58, text='day %d' % int(last['Day']), anchor='w', fill='#5E666C', font=self.app.font(8), tags=tag)
            if new:
                cv.create_oval(262, y + 8, 286, y + 32, fill='#C0392B', outline='', tags=tag)
                cv.create_text(274, y + 20, text=str(new), fill='#FFFFFF', font=self.app.font(9, True), tags=tag)
            cv.tag_bind(tag, '<Button-1>', lambda e, s=sender: self.open(s))
            y += 76
        cv.configure(scrollregion=(0, 0, 296, max(y, 10)))
        self._draw_thread()

    def open(self, sender):
        self.sender = sender
        self.fill()

    def _draw_thread(self):
        cv = self.thread
        if not self.alive() or self.app.game is None:
            return
        cv.delete('all')
        self.buttons = []
        width = max(400, cv.winfo_width())
        if not self.sender:
            cv.create_text(width / 2, 80, text='No messages. The city will text you.', fill=INK['Dim'], font=self.app.font(12))
            return
        state, content = self.app.game['State'], self.app.game['Content']
        box = phone.thread(state, self.sender)                   # reading marks them read
        cv.create_image(48, 52, image=self.face(self.sender, 3))
        cv.create_text(96, 28, text=self.sender.upper(), anchor='w', fill=INK['Accent'], font=self.app.font(15, True))
        cv.create_text(96, 54, text='%d message%s' % (len(box), '' if len(box) == 1 else 's'), anchor='w', fill=INK['Dim'], font=self.app.font(9))
        self._button(cv, width - 150, 20, 'Delete thread', lambda: self.delete(self.sender))
        offers = [(o, r) for o, r in pulse.offers_open(state, content) if r['From'] == self.sender]
        y = 100
        for m in box:
            kind = m.get('Kind', 'text')
            fill = {'job': INK['Job'], 'trade': INK['Trade'], 'offer': INK['Offer']}.get(kind, INK['Mine'])
            text_id = cv.create_text(70, y + 30, text=m['Text'], anchor='nw', width=width - 120, fill=INK['Text'], font=self.app.font(10))
            box_bottom = cv.bbox(text_id)[3] + 10
            actions = self._actions(m, offers)
            if actions:
                box_bottom += 34
            bubble = cv.create_rectangle(56, y, width - 30, box_bottom, fill=fill, outline=INK['Line'])
            cv.tag_lower(bubble, text_id)
            cv.create_image(36, y + 18, image=self.kind_icon(kind, INK['Panel']))
            cv.create_text(70, y + 14, text='#%d   day %d%s' % (int(m['N']), int(m['Day']), '   ' + kind.upper() if kind != 'text' else ''), anchor='w',
                           fill=INK['Dim'], font=self.app.font(8, True))
            self._button(cv, width - 100, y + 4, 'Delete', lambda n=m['N']: self.delete(str(n)), small=True)
            x = 70
            for word, fn in actions:
                x = self._button(cv, x, box_bottom - 32, word, fn) + 8
            y = box_bottom + 12
        for offer, record in offers:                             # offers still open: answer them here
            text_id = cv.create_text(70, y + 30, text=record.get('Text', 'An offer.'), anchor='nw', width=width - 120, fill=INK['Text'], font=self.app.font(10))
            bottom = cv.bbox(text_id)[3] + 44
            bubble = cv.create_rectangle(56, y, width - 30, bottom, fill=INK['Offer'], outline=INK['Accent'])
            cv.tag_lower(bubble, text_id)
            cv.create_image(36, y + 18, image=self.kind_icon('offer', INK['Panel']))
            cv.create_text(70, y + 14, text='OFFER %d - answer it' % int(offer['N']), anchor='w', fill=INK['Accent'], font=self.app.font(8, True))
            x = self._button(cv, 70, bottom - 32, 'Yes', lambda n=offer['N']: self.app._answer(n, 'yes')) + 8
            self._button(cv, x, bottom - 32, 'No', lambda n=offer['N']: self.app._answer(n, 'no'))
            y = bottom + 12
        cv.configure(scrollregion=(0, 0, width, y + 20))
        cv.yview_moveto(1.0)
        self.app._status()

    def _actions(self, m, offers):
        """The buttons under a message."""
        kind = m.get('Kind', 'text')
        out = []
        if kind == 'job':
            number = self._job_number((m.get('Data') or {}).get('Job', ''))
            if number:
                out.append(('Details', lambda n=number: self.app.job_details(n)))
                out.append(('Take it', lambda n=number: self.app.do(str(n))))
            else:
                out.append(('Gone from the board', lambda: None))
        if kind == 'trade':
            out.append(('Open the trade net', lambda: (self.app.do('screen:trade'), self.app.root.lift())))
        return out

    def _job_number(self, job_id):
        for number, job in enumerate(jobs.board(self.app.game), 1):
            if job.get('Id') == job_id:
                return number
        return 0

    def _button(self, cv, x, y, word, fn, small=False):
        """A chrome button on the canvas; returns its right edge."""
        font = self.app.font(8 if small else 9, True)
        tag = 'b-%d' % len(self.buttons)
        self.buttons.append((word, fn))
        text_id = cv.create_text(x + 10, y + 13, text=word, anchor='w', fill='#E9D3A2', font=font, tags=tag)
        x0, y0, x1, y1 = cv.bbox(text_id)
        rect = cv.create_rectangle(x, y, x1 + 10, y + 26, fill='#353B41', outline='#4A5259', tags=tag)
        cv.tag_lower(rect, text_id)
        cv.tag_bind(tag, '<Button-1>', lambda e: fn())
        return x1 + 10

    def delete(self, what):
        if self.app.busy is not None:
            return
        if what == 'all' and not self.app.ask('Delete every message on the phone?'):
            return
        phone.delete(self.app.game['State'], what)
        if what == self.sender:
            self.sender = None
        self.fill()
