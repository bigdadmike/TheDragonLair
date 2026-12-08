"""catalogue.py - the shop as a catalogue of pictures (THE RIG, owner 2026-11-26 09:33 "AAA circa 1990s"; 23:41
"catalogue of goods actually has pictures"). A screen inside the frame: every program, deck part or implant on sale as
a card with its picture, what it is, what it does and its price, and a BUY plate when you can have it. What you own,
cannot afford or are not trusted with yet shows, dimmed, with the reason. Buying goes through the same command the
YOUR MOVE list uses ('buy <id>'), so nothing here changes the rules."""
from . import icons, rig, shop

KINDS = {'shop': 'PROGRAMS', 'parts': 'DECK PARTS', 'implants': 'CYBERWARE'}


def items(game, kind):
    """[{'Id', 'Name', 'Kind', 'Stats', 'What', 'Price', 'Buy', 'Why'}] for the catalogue of kind."""
    state, content = game['State'], game['Content']
    credits = int(state['Credits'])
    out = []
    if kind == 'shop':
        for p in shop.stock(state, content['Programs']):
            if int(p['Tier']) > int(state['Act']) + 1:
                continue
            owned = p['Id'] in state['Deck']['Owned']
            stats = 'STR %d   MEM %d   %d TICKS%s' % (int(p['Strength']), int(p['MemoryCost']), int(p['Ticks']), ('   ' + p['Protocol'].upper()) if p.get('Protocol') else '')
            why = 'owned' if owned else ('need %d cr' % int(p['Price']) if int(p['Price']) > credits else '')
            out.append({'Id': p['Id'], 'Name': p['Name'], 'Kind': p['Category'].upper(), 'Stats': stats, 'What': p.get('Description', ''),
                        'Price': int(p['Price']), 'Buy': not why, 'Why': why})
    elif kind == 'parts':
        from . import perks
        for part in content['Parts']:
            fitted = part['Id'] in state['Deck']['Parts']
            trusted = perks.vendor_open(state, part, content)
            why = 'fitted' if fitted else ('not trusted yet' if not trusted else ('need %d cr' % int(part['Price']) if int(part['Price']) > credits else ''))
            out.append({'Id': part['Id'], 'Name': part['Name'], 'Kind': str(part.get('Kind', 'PART')).upper(), 'Stats': 'TIER %d' % int(part.get('Tier', 1)),
                        'What': part.get('Description', ''), 'Price': int(part['Price']), 'Buy': not why, 'Why': why})
    else:
        for imp in content['Implants']:
            installed = imp['Id'] in state['Implants']
            why = 'installed' if installed else ('need %d cr' % int(imp['Price']) if int(imp['Price']) > credits else '')
            out.append({'Id': imp['Id'], 'Name': imp['Name'], 'Kind': str(imp.get('Kind', 'IMPLANT')).upper(), 'Stats': 'HUMANITY -%d   A DAY AT THE CLINIC' % int(imp.get('Humanity', 0)),
                        'What': imp.get('Description', ''), 'Price': int(imp['Price']), 'Buy': not why, 'Why': why})
    return out


class CatalogueView:
    CARD_W, CARD_H = 300, 230

    def __init__(self, app, tk, kind):
        self.app, self.tk, self.kind = app, tk, kind
        self.win = rig.make_bay(app, 'CATALOGUE - %s' % KINDS.get(kind, kind.upper()))
        self.win.title('CATALOGUE - %s - Split Horizon' % KINDS.get(kind, kind.upper()))
        self.win.configure(bg=rig.PALETTE['Back'])
        self.cv = tk.Canvas(self.win, bg=rig.PALETTE['Glass'], highlightthickness=0, bd=0)
        bar = rig.RigScrollbar(tk, self.win, command=self.cv.yview)
        self.cv.configure(yscrollcommand=bar.set)
        bar.pack(side='right', fill='y')
        self.cv.pack(fill='both', expand=True)
        self.cv.bind('<Configure>', lambda e: self.fill())
        self.cv.bind('<MouseWheel>', lambda e: self.cv.yview_scroll(-1 if e.delta > 0 else 1, 'units'))
        self.cv.bind('<Button-4>', lambda e: self.cv.yview_scroll(-1, 'units'))
        self.cv.bind('<Button-5>', lambda e: self.cv.yview_scroll(1, 'units'))
        self.pictures, self.closed = [], False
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

    def buy(self, item_id):
        self.app.do('buy %s' % item_id)
        if self.alive():
            self.fill()

    def fill(self):
        if not self.alive() or self.app.game is None:
            return
        cv, P = self.cv, rig.PALETTE
        cv.delete('all')
        self.pictures = []
        font = self.app.pixel_font
        width = max(640, cv.winfo_width())
        cols = max(1, (width - 40) // (self.CARD_W + 16))
        game = self.app.game
        cv.create_text(24, 26, text=KINDS.get(self.kind, self.kind.upper()), anchor='w', fill=P['Cyan'], font=font(16, True))
        cv.create_text(width - 24, 26, text='%s CREDITS' % format(int(game['State']['Credits']), ','), anchor='e', fill=P['Phosphor'], font=font(13, True))
        cv.create_line(24, 46, width - 24, 46, fill=P['Line'])
        rows = items(game, self.kind)
        for n, item in enumerate(rows):
            x = 24 + (n % cols) * (self.CARD_W + 16)
            y = 62 + (n // cols) * (self.CARD_H + 16)
            self._card(x, y, item)
        height = 62 + ((len(rows) + cols - 1) // cols) * (self.CARD_H + 16) + 20
        cv.configure(scrollregion=(0, 0, width, height))

    def _card(self, x, y, item):
        cv, P, font = self.cv, rig.PALETTE, self.app.pixel_font
        w, h = self.CARD_W, self.CARD_H
        live = item['Buy']
        cv.create_rectangle(x, y, x + w, y + h, fill='#101614' if live else '#0C0F0E', outline=P['GunHi'] if live else '#22282C', width=2)
        key = icons.key_for(self.app.game['Content'], 'buy %s' % item['Id']) or 'chip'
        try:
            picture = icons.photo(self.tk, self.app.root, key, '#101614' if live else '#0C0F0E', 6)
        except Exception:
            picture = None
        if picture is not None:
            self.pictures.append(picture)
            cv.create_rectangle(x + 12, y + 12, x + 12 + 76, y + 12 + 76, outline='#2E3338')
            cv.create_image(x + 50, y + 50, image=picture)
        ink = P['Phosphor'] if live else P['PhosphorDim']
        cv.create_text(x + 100, y + 18, text=item['Name'].upper(), anchor='nw', width=w - 110, fill=ink, font=font(11, True))
        cv.create_text(x + 100, y + 42, text=item['Kind'], anchor='nw', fill=P['Magenta'] if live else '#7A3A5A', font=font(8, True))
        cv.create_text(x + 100, y + 60, text=item['Stats'], anchor='nw', width=w - 110, fill=P['Cyan'] if live else '#2E6A78', font=font(8))
        cv.create_text(x + 12, y + 100, text=item['What'], anchor='nw', width=w - 24, fill='#E9D3A2' if live else '#6E6656', font=font(9))
        cv.create_line(x + 12, y + h - 44, x + w - 12, y + h - 44, fill='#22282C')
        cv.create_text(x + 12, y + h - 22, text='%s cr' % format(item['Price'], ','), anchor='w', fill=P['Phosphor'] if live else P['PhosphorDim'], font=font(12, True))
        if live:
            tag = 'buy-%s' % item['Id']
            cv.create_image(x + w - 12, y + h - 22, anchor='e', image=self.app.kit.plate(96, 30, 'main'), tags=(tag, tag + '-img'))
            cv.create_text(x + w - 60, y + h - 22, text='BUY', fill=P['Label'], font=font(10, True), tags=tag)
            cv.tag_bind(tag, '<Button-1>', lambda e, i=item['Id']: (getattr(self.app, 'sfx', lambda *a: None)(), self.buy(i)))
            cv.tag_bind(tag, '<Enter>', lambda e, t=tag: (cv.itemconfigure(t + '-img', image=self.app.kit.plate(96, 30, 'hover')), cv.configure(cursor='hand2')))
            cv.tag_bind(tag, '<Leave>', lambda e, t=tag: (cv.itemconfigure(t + '-img', image=self.app.kit.plate(96, 30, 'main')), cv.configure(cursor='')))
        else:
            cv.create_text(x + w - 12, y + h - 22, text=item['Why'].upper(), anchor='e', fill='#8A8273', font=font(9, True))
