"""deckart.py - a picture of your cyberdeck, with blinking lights (owner 2026-11-25 23:41: "A picture of your deck with
blinking lights, each deck has its own graphics").

Each chassis has its own look:
  street  a beige keyboard slab, duct tape on one corner, a cracked green screen, three lights
  pro     a matte black wedge, a cyan light strip, a wide screen, eight lights
  top     brushed chrome, a magenta neon edge, a curved screen with code running, a bank of lights
Memory chips sit along the back: lit for the programs loaded. draw() puts it on a Tk canvas under one tag; blink()
flips the lights for a frame number, so a window can animate it with after()."""

LOOKS = {
    'street': {'Body': '#B9AE8E', 'Side': '#8C8264', 'Top': '#CFC4A2', 'Screen': '#0E2A12', 'Code': '#3BFF6A', 'Keys': '#7A715A', 'Edge': '#4A4434',
               'Lights': 3, 'Light': ('#3BFF6A', '#FFB000', '#FF4040'), 'Tape': True, 'Neon': ''},
    'pro': {'Body': '#1C1F22', 'Side': '#111315', 'Top': '#2A2E33', 'Screen': '#04161C', 'Code': '#28E0FF', 'Keys': '#33383D', 'Edge': '#000000',
            'Lights': 8, 'Light': ('#28E0FF', '#28E0FF', '#2EE6A0', '#FFB000'), 'Tape': False, 'Neon': '#28E0FF'},
    'top': {'Body': '#A9B2BA', 'Side': '#6E777F', 'Top': '#D3DAE0', 'Screen': '#12041A', 'Code': '#FF2BD6', 'Keys': '#8A939B', 'Edge': '#3A3F44',
            'Lights': 14, 'Light': ('#FF2BD6', '#28E0FF', '#FFD34D', '#2EE6A0'), 'Tape': False, 'Neon': '#FF2BD6'},
}


def look(chassis):
    return LOOKS.get(str(chassis or 'street'), LOOKS['street'])


def draw(cv, x, y, w, chassis, loaded=0, memory=4, tag='deck', font=('Courier', 8)):
    """The deck in a 3/4 view, its top-left corner at (x, y), w wide (about w * 0.55 tall)."""
    L = look(chassis)
    h = w * 0.34
    d = w * 0.16                                                         # the depth of the slab
    t = (tag, 'deckart')
    # body: a top face, a front face
    cv.create_polygon(x + d, y, x + w, y, x + w - d * 0.3, y + h, x, y + h, fill=L['Top'], outline=L['Edge'], width=2, tags=t)
    cv.create_polygon(x, y + h, x + w - d * 0.3, y + h, x + w - d * 0.3, y + h + d * 0.7, x, y + h + d * 0.7, fill=L['Body'], outline=L['Edge'], width=2, tags=t)
    cv.create_polygon(x + w - d * 0.3, y + h, x + w, y, x + w, y + d * 0.7, x + w - d * 0.3, y + h + d * 0.7, fill=L['Side'], outline=L['Edge'], width=2, tags=t)
    if L['Neon']:
        cv.create_line(x, y + h + d * 0.7, x + w - d * 0.3, y + h + d * 0.7, fill=L['Neon'], width=3, tags=(tag, 'deckart', 'deck-neon'))
    # the screen, hinged up at the back
    sx0, sx1 = x + d + w * 0.06, x + w - w * 0.08
    sy1 = y + 2
    sy0 = y - h * 1.05
    cv.create_polygon(sx0 + d * 0.25, sy0, sx1 + d * 0.25, sy0, sx1, sy1, sx0, sy1, fill=L['Side'], outline=L['Edge'], width=2, tags=t)
    cv.create_polygon(sx0 + d * 0.3 + 6, sy0 + 6, sx1 + d * 0.2 - 6, sy0 + 6, sx1 - 6, sy1 - 6, sx0 + 6, sy1 - 6, fill=L['Screen'], outline='', tags=t)
    for i in range(5):                                                   # code on the screen (scrolls in blink())
        cv.create_text(sx0 + d * 0.3 + 14 - i * 2, sy0 + 14 + i * (h * 0.17), text='', anchor='w', fill=L['Code'], font=font, tags=(tag, 'deckart', 'deck-code-%d' % i))
    if chassis == 'street':                                              # the crack
        cv.create_line(sx1 - 40, sy0 + 10, sx1 - 58, sy0 + 30, sx1 - 50, sy0 + 44, fill='#9CFFB0', tags=t)
    # keys
    rows, cols = 4, 14
    for r in range(rows):
        for col in range(cols):
            kx = x + d * (1 - (r + 0.5) / rows) + 14 + col * (w - d - 40) / cols
            ky = y + 8 + r * (h - 18) / rows
            cv.create_rectangle(kx, ky, kx + (w - d - 40) / cols - 3, ky + (h - 18) / rows - 3, fill=L['Keys'], outline=L['Edge'], tags=t)
    # memory chips along the front, lit for what is loaded
    chips = max(1, int(memory))
    cw = (w * 0.5) / chips
    for i in range(chips):
        cx = x + 10 + i * cw
        cv.create_rectangle(cx, y + h + 6, cx + cw - 3, y + h + d * 0.7 - 6, fill='#28E0FF' if i < loaded else '#1A1A1A', outline='#000000', tags=t)
    # lights along the front right
    for i in range(L['Lights']):
        lx = x + w * 0.58 + i * (w * 0.36 - d * 0.3) / max(1, L['Lights'])
        cv.create_oval(lx, y + h + d * 0.25, lx + 7, y + h + d * 0.25 + 7, fill=L['Light'][i % len(L['Light'])], outline='', tags=(tag, 'deckart', 'deck-light-%d' % i))
    if L['Tape']:
        cv.create_polygon(x + 4, y + h - 18, x + 40, y + h + 6, x + 30, y + h + 16, x - 6, y + h - 8, fill='#9A9A9A', outline='#6A6A6A', tags=t)


CODE = ['> ice.probe(n3)', '0xA3 F1 9C 00 7E', 'handshake ... ok', 'trace 12% ......', 'ley: quiet', '>> rustkey --brute', 'pkt 4096/4096',
        'auth: user', 'SYN SYN ACK', 'mem 3/4  ok']


def blink(cv, chassis, frame, tag='deck'):
    """One animation frame: the lights flicker on their own rhythms, the screen's code scrolls."""
    L = look(chassis)
    for i in range(L['Lights']):
        on = ((frame // (3 + i % 4)) + i * 7) % (3 + i % 3) != 0
        cv.itemconfigure('deck-light-%d' % i, state='normal' if on else 'hidden')
    if frame % 6 == 0:
        start = (frame // 6) % len(CODE)
        for i in range(5):
            cv.itemconfigure('deck-code-%d' % i, text=CODE[(start + i) % len(CODE)])
    if L['Neon']:
        cv.itemconfigure('deck-neon', fill=L['Neon'] if (frame // 10) % 4 else '#FFFFFF')
