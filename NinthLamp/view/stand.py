"""stand.py (GEM-721, 0.15.6): the tabletop look. Everybody stands on the table as a standee, on an oval base: in a fight, in a talk, and
in a scene somebody speaks in. A painted one is art/standees/standee_<name>.png; until it is there, the game's own drawn figure stands on
a base instead, and a file put in later takes its place with no change here. And a die to look at when a roll is told.

Ninth is a child: she stands in talks only, never on a fight board (the studio's rule)."""
import json
import math
import os
import random
import re

import pygame

from ninthlamp import looks
from ninthlamp.art import slug

ROOT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'art')
STANDEES, BACKDROPS, LAYERS = os.path.join(ROOT, 'standees'), os.path.join(ROOT, 'backdrops'), os.path.join(ROOT, 'layers')
NEVER_IN_A_FIGHT = ('ninth',)
SMALL = {'Dwarf': .87, 'Halfling': .80, 'Gnome': .80}
RINGS = {'party': (222, 176, 84), 'ally': (120, 190, 120), 'foe': (136, 170, 214), None: None}
STONE, STONE_LIT, STONE_DARK, INK = (74, 72, 76), (120, 98, 72), (44, 43, 48), (16, 13, 18)

# the people of the talk files: the name to put under them, and other names their picture may have
WHO = {'oswin': ('Oswin',), 'bellamy': ('Mother Bellamy',), 'gwilym': ('Gwilym', 'gwilym-the-miller'), 'ninth': ('Ninth',),
       'fence': ('The man at the fence',), 'constance': ('Constance Fairbairn',), 'abernathy': ('Goodwife Abernathy',),
       'iverson': ('Judith Iverson', 'judith'), 'judith': ('Judith Iverson',), 'candle-seller': ('The candle seller',), 'toll-man': ('The toll man',),
       'viggo': ('Viggo Ashdown',), 'gate-clerk': ('The gate clerk',), 'councillor': ('A councillor',), 'ferrand': ('Thaddeus Ferrand',),
       'brassey': ('Captain Brassey',), 'captain': ('Captain Brassey', 'brassey'), 'ysmay': ('Ysmay',), 'eluned': ('Mother Eluned',),
       'old-man': ('The old man', 'aldwin'), 'aldwin': ('Aldwin',), 'amory': ('Captain Amory',), 'king': ('The king',), 'amabel': ('Amabel',),
       'bertil': ('Bertil',), 'mina': ('Mina',), 'florian': ('Florian',), 'leofric': ('Leofric',), 'ebba': ('Ebba',), 'cuthbert': ('Cuthbert',)}
# who is known in a scene by which word (a name, or what the story calls them)
CALLED = {'oswin': 'Oswin|[Tt]he old lamplighter', 'bellamy': 'Bellamy', 'gwilym': 'Gwilym', 'ninth': '(?<![Tt]he )Ninth', 'constance': 'Constance|Fairbairn', 'abernathy': 'Abernathy',
          'iverson': 'Iverson', 'viggo': 'Viggo', 'ferrand': 'Ferrand', 'brassey': 'Brassey', 'ysmay': 'Ysmay', 'eluned': 'Eluned',
          'aldwin': 'Aldwin', 'amory': 'Amory', 'amabel': 'Amabel', 'bertil': 'Bertil', 'mina': 'Mina', 'florian': 'Florian',
          'gate-clerk': '[Tt]he gate clerk', 'toll-man': '[Tt]he toll man', 'king': '[Tt]he king'}
_FOUND, _RAW, _PIECES, _BASES, _BACKS = {}, {}, {}, {}, {}


def forget():
    """Look in the folders again (the tests put files there)."""
    for d in (_FOUND, _RAW, _PIECES, _BASES, _BACKS):
        d.clear()


# ---- finding a painted one
def file_names(name, chapter=''):
    """The file names a figure may have, the most particular first: "a soldier of the Host 3" is a-soldier-of-the-host-3, then
    a-soldier-of-the-host, then the same with no article or another."""
    s = slug(name)
    out = ['%s-%s' % (s, chapter)] if chapter else []
    bare = re.sub(r'-\d+$', '', s)
    for n in (s, bare, re.sub(r'^a-(?:second|third|fourth)-', 'a-', bare)):      # a second drowned sailor is a drowned sailor too
        core = re.sub(r'^(?:a|an|the)-', '', n)
        out += [n, core, 'the-' + core, 'a-' + core, 'an-' + core]
    return list(dict.fromkeys(out))


def painted(*names):
    """The path of the first standee there is for these file names, or None."""
    for n in names:
        if n not in _FOUND:
            p = os.path.join(STANDEES, 'standee_%s.png' % n)
            _FOUND[n] = p if os.path.isfile(p) else None
        if _FOUND[n]:
            return _FOUND[n]
    return None


def of_person(pid, chapter=''):
    """A talk file's person. Somebody the game draws younger in this chapter (ysmay@ch09) is not shown with the older picture."""
    from play import NPC_LOOKS
    if '%s@%s' % (pid, chapter) in NPC_LOOKS:
        return painted('%s-%s' % (pid, chapter), *(['ysmay-ch09'] if pid == 'ysmay' and chapter in ('ch10', 'ch11', 'in05') else []))      # 0.15.9: the same woman of thirty; chapter 12's girl of nineteen waits for her own
    who = WHO.get(pid, ())
    return painted(pid, *[slug(n) for n in who[1:]] + ([n for n in file_names(who[0])] if who else []))


def of_hero(h):
    """The painted figure that stands for a hero, in the player's colours ("...galen.png|cloth=60,100,70"), or None for a drawn one (0.15.10)."""
    pic = h.get('Portrait', '')
    own = painted('hero_' + slug(os.path.splitext(pic)[0])) if pic else None
    if own:
        return own
    fig = looks.figure_of(h)
    path = painted(fig) if fig != 'drawn' else None
    return path and '|'.join([path] + ['%s=%d,%d,%d' % ((k,) + tuple(c)) for k, c in sorted(looks.colours_of(h).items())])


def _coloured(raw, path):
    """A painted figure with some of it in other colours: art/layers/<figure>_<skin, hair, cloth or cloak>.png is that part of the painting
    in grey, with the painter's light and lines in it, and it is multiplied by the colour."""
    first, stem = path.split('|')[0], os.path.basename(path.split('|')[0])[8:-4]
    out = raw.copy()
    for part in path.split('|')[1:]:
        name, c = part.split('=')
        p = os.path.join(LAYERS, '%s_%s.png' % (stem, name))
        if os.path.isfile(p):
            lay = pygame.image.load(p).convert_alpha()
            lay.fill(tuple(min(255, int(int(x) * 1.12)) for x in c.split(',')) + (255,), special_flags=pygame.BLEND_RGBA_MULT)
            out.blit(lay, (0, 0))
    return out


def of_token(k, t):
    """A foe or an ally on a fight board, by its own name there."""
    if slug(re.sub(r'\s*\d+$', '', str(k))) in NEVER_IN_A_FIGHT:
        return None
    if ' rat' in ' ' + str(k):
        return painted('a-giant-rat', 'giant-rat', 'the-giant-rat')
    if t.get('Side') == 'ally':
        got = of_person(str(k).lower())
        if got:
            return got
    return painted(*file_names(k))


# 0.18.2 (hand-play): drawn figures of a few squares stood among painted ones on every board. Until somebody nameless has a painting of their own
# they borrow one: pale for the dead, warm for the living, some of them turned about ("~"). In a fight nobody with a name borrows, and nobody
# is borrowed from who has one; in the talks one does, Captain Amory (LENT, below). A file standee_<their name>.png takes its place, as ever.
DEAD, WORN, WARM = (170, 194, 230, 26, 34, 48), (192, 186, 208, 26, 26, 36), (255, 240, 214, 16, 10, 4)
CROWD = [('the-shepherd', DEAD), ('the-schoolmaster-with-the-slate', DEAD), ('the-woman-in-the-wedding-dress', DEAD), ('a-drowned-sailor', DEAD),
         ('the-schoolmaster-with-the-slate~', WORN), ('the-shepherd~', WORN), ('a-drowned-sailor~', WORN), ('the-woman-in-the-wedding-dress~', WORN)]
LOANS = [('clerk', [('the-schoolmaster-with-the-slate', WARM), ('the-schoolmaster-with-the-slate~', WARM)]),
         ('dun$', [('the-schoolmaster-with-the-slate', DEAD), ('the-shepherd', WORN), ('the-schoolmaster-with-the-slate~', WORN), ('the-shepherd~', DEAD)]),
         ('^(owed|ring) dead|out of the dark$', CROWD),
         ('^a livery dead|^a door guard', [('a-soldier-of-the-host', (196, 206, 232, 30, 34, 46)), ('a-soldier-of-the-host~', (212, 206, 222, 30, 30, 38))]),
         ("^the king's servant$|^the undercroft guardian$", [('the-door-guardian', (206, 214, 236, 24, 28, 40))]),
         ('bargeman', [('a-drowned-sailor', DEAD)]), ('drover', [('the-shepherd~', DEAD)]), ('old woman with the empty', [('the-woman-in-the-wedding-dress', (120, 124, 150, 20, 22, 30))]),
         ('^the man in the cellar$', [('the-shepherd', DEAD)]),
         ('^a walker with letters$', [('the-schoolmaster-with-the-slate~', DEAD)]), ('^a walker with a bundle$', [('the-woman-in-the-wedding-dress~', WORN)]),      # 0.18.3 (NetRunner): the
         ('^a walker with a jar$', [('a-drowned-sailor~', DEAD)]), ("^a walker with a child's shoe$", [('the-shepherd', WORN)])]                                        # last three still drawn


# and three of the talks: two whom the story calls by what they do, and a soldier of the Host who is one, whatever his rank
LENT = {'gate-clerk': ('the-schoolmaster-with-the-slate~', WARM), 'fence': ('a-drowned-sailor~', DEAD), 'amory': ('a-soldier-of-the-host', (236, 236, 244, 16, 18, 26))}


def loan(k):
    """(path, tint) of the painting somebody nameless borrows, or (None, None)."""
    k = str(k)
    if k in LENT:
        path = painted(LENT[k][0].rstrip('~'))
        return (path + '~' if path and LENT[k][0].endswith('~') else path), (LENT[k][1] if path else None)
    last = re.search(r'(\d+)$', k)
    n = int(last.group(1)) - 1 if last else next((i for i, w in enumerate(('first', 'second', 'third', 'fourth')) if w in k), 0)
    for word, whose in LOANS:
        if re.search(word, re.sub(r'\s*\d+$', '', k)):
            name, tint = whose[n % len(whose)]
            path = painted(name.rstrip('~'))
            return (path + '~' if path and name.endswith('~') else path), (tint if path else None)
    return None, None


# ---- a figure on its base, as one picture and the point it stands on
def base(w, ring=None):
    """An oval of dark stone, lamp-warm on the left, w wide. ring: whose it is."""
    key = (w, ring)
    if key not in _BASES:
        z, h, thick = 4, max(8, int(w * .34)), max(3, int(w * .10))
        s = pygame.Surface((w * z, (h + thick) * z), pygame.SRCALPHA)
        r = lambda dy, m: pygame.Rect(m, dy * z + m, w * z - 2 * m, h * z - 2 * m)
        pygame.draw.ellipse(s, INK, r(thick, 0))
        pygame.draw.rect(s, INK, (0, h * z // 2, w * z, thick * z))
        pygame.draw.ellipse(s, STONE_DARK, r(thick, z))
        pygame.draw.rect(s, STONE_DARK, (z, h * z // 2, w * z - 2 * z, thick * z - z))
        pygame.draw.ellipse(s, INK, r(0, 0))
        top = r(0, z)
        for i in range(12):                                        # lit from the lamp's side
            q = i / 11.0
            c = tuple(int(a + (b - a) * q) for a, b in zip(STONE_LIT, STONE))
            pygame.draw.ellipse(s, c, (top.x + int(top.w * .5 * q * .9), top.y, top.w - int(top.w * .5 * q * .9), top.h))
        if ring:
            pygame.draw.ellipse(s, ring, r(0, z), max(2 * z, w * z // 30))
        _BASES[key] = pygame.transform.smoothscale(s, (w, h + thick)), h // 2
    return _BASES[key]


def _measure(raw):
    """Where a painted standee's base touches the table: the middle of its lowest rows, and the lowest row."""
    m = pygame.mask.from_surface(raw, 90)
    boxes = m.get_bounding_rects()
    if not boxes:
        return raw.get_width() // 2, raw.get_height() - 1
    low = max(b.bottom for b in boxes) - 1
    y = max(0, low - raw.get_height() // 25)
    xs = [x for x in range(raw.get_width()) if m.get_at((x, y))]
    return (xs[0] + xs[-1]) // 2 if xs else raw.get_width() // 2, low


def _painting(path):
    if path not in _RAW:
        try:
            if '|' in path:                                        # the player's colours: the last dozen are kept, since a page of choices goes through many
                for old in [k for k in _RAW if '|' in k][:-12]:
                    del _RAW[old]
                plain = _painting(path.split('|')[0])
                _RAW[path] = (_coloured(plain[0], path),) + plain[1:]
            else:
                raw = pygame.image.load(path.rstrip('~')).convert_alpha()
                if path.endswith('~'):
                    raw = pygame.transform.flip(raw, True, False)
                _RAW[path] = (raw,) + _measure(raw)
        except Exception:                                          # a file that cannot be read is as good as none
            _RAW[path] = None
    return _RAW[path]


def piece(path, drawn, tall, ring=None, small=1.0, tint=None, name=''):
    """(picture, foot x, foot y): a painted standee, or the drawn figure on a base. tall: how high a grown one is, base and all."""
    got = _painting(path) if path else None
    key = (path if got else id(drawn), tall, ring, small, tint)
    if key in _PIECES:
        return _PIECES[key][0]
    if len(_PIECES) > 400:
        _PIECES.clear()
    if got:
        raw, fx, fy = got
        k = tall * small / float(raw.get_height())
        img = pygame.transform.smoothscale(raw, (max(1, int(raw.get_width() * k)), max(1, int(raw.get_height() * k))))
        if tint:
            img.fill(tint[:3] + (255,), special_flags=pygame.BLEND_RGBA_MULT)
            if len(tint) > 3:                                      # and a cold light on it, so a dark coat is seen on a dark floor
                img.fill(tint[3:], special_flags=pygame.BLEND_RGB_ADD)
        fx, fy = int(fx * k), int(fy * k) + 1
        if ring:                                                   # whose it is: a thin line of light round the painted base
            wide, high = int(raw.get_width() * k * .70), int(raw.get_width() * k * .20)
            back = pygame.Surface((max(img.get_width(), fx + wide // 2 + 2), img.get_height() + 3), pygame.SRCALPHA)
            pygame.draw.ellipse(back, ring, (fx - wide // 2, fy - high, wide, high + 3))
            back.blit(img, (0, 0))
            img = back
        out = img, fx, fy
    else:
        k = tall * .95 / 28.0                                      # as high as a painted one, from the base's foot to the hair (Dexter 19:13)
        fig = pygame.Surface((drawn.get_width(), drawn.get_height() + 1), pygame.SRCALPHA)       # a row over the hair, so its ink goes all the way round
        fig.blit(drawn, (0, 1))
        for x in range(drawn.get_width()):
            if drawn.get_at((x, 0))[3] > 90:
                fig.set_at((x, 0), (18, 14, 20, 255))
        high = fig.get_height()
        while fig.get_height() < high * k:           # its corners rounded as it grows, so a large one is not all steps
            fig = pygame.transform.scale2x(fig)
        fig = pygame.transform.smoothscale(fig, (int(drawn.get_width() * k), int(high * k)))
        stone, mid = base(max(12, int(drawn.get_width() * k * 1.05)), ring)
        w = max(fig.get_width(), stone.get_width())
        feet, k = fig.get_height() - int(2 * k), int(k)                            # the drawn figures' soles stand two rows above their picture's foot
        img = pygame.Surface((w, feet + stone.get_height() - mid + k), pygame.SRCALPHA)
        img.blit(stone, ((w - stone.get_width()) // 2, img.get_height() - stone.get_height()))
        img.blit(fig, ((w - fig.get_width()) // 2, img.get_height() - stone.get_height() + mid + k - feet))
        out = img, w // 2, img.get_height()
    _PIECES[key] = out, drawn                                      # the drawn figure is held, so its id stays its own
    return out


def fallen(p, wide):
    """A standee knocked over: on its side, no wider than its square."""
    img = p[0]
    key = ('down', id(img), wide)
    if key not in _PIECES:
        k = min(1.0, wide / float(img.get_height()))
        s = pygame.transform.rotate(pygame.transform.smoothscale(img, (max(1, int(img.get_width() * k)), max(1, int(img.get_height() * k)))), -90)
        s.fill((170, 170, 180, 255), special_flags=pygame.BLEND_RGBA_MULT)
        _PIECES[key] = s, img
    return _PIECES[key][0]


# ---- a head and shoulders, for the small pictures
def bust(path, size):
    """The head and shoulders of a painted standee, size by size, or None. The head is where the figure is first as wide as a head,
    so that a staff or a sword held up is not taken for one."""
    key = ('bust', path, size)
    if key in _PIECES:
        return _PIECES[key]
    got, out = _painting(path) if path else None, None
    if got:
        raw = got[0]
        m = pygame.mask.from_surface(raw, 90)
        box = max(m.get_bounding_rects(), key=lambda r: r.w * r.h)
        least, head = box.h * .07, None
        for y in range(box.top, box.top + box.h // 2):
            runs, start = [], None
            for x in range(box.left, box.right + 1):
                on = x < raw.get_width() and m.get_at((x, y))
                if on and start is None:
                    start = x
                elif not on and start is not None:
                    runs.append((x - start, start))
                    start = None
            if runs and max(runs)[0] >= least:
                head = y, max(runs)[1] + max(runs)[0] // 2
                break
        if head:
            side = int(box.h * .34)
            card = pygame.Surface((side, side))
            for y in range(side):                                  # a dark card, a little warmer toward the foot
                q = y / float(side)
                pygame.draw.line(card, (int(34 + 20 * q), int(31 + 12 * q), int(42 + 4 * q)), (0, y), (side, y))
            card.blit(raw, (side // 2 - head[1], int(side * .12) - head[0]))
            out = pygame.transform.smoothscale(card, (size, size))
    _PIECES[key] = out
    return out


# ---- the people of a scene
# Who walks into a scene that its words do not name by a name (0.15.7, Dexter 19:13): a person's word, or a foe's own name on the fight board.
# With a flag after it, only then ('-flag': only without it). In the order they stand, the nearest to the company first.
WALK_IN = {
    'ch01:s05': ['fence'], 'ch01:s10': ['the shepherd', 'the woman in the wedding dress', 'the schoolmaster with the slate'],
    'ch02:s04': ['abernathy'], 'ch02:s07': ['constance'],
    'ch02:s09': ['constance', 'the bargeman who swore by the water', 'the old woman with the empty bread basket'],
    'ch03:s02': ['candle-seller'], 'ch03:s04': ['iverson'], 'ch03:s05': ['iverson'], 'ch03:s07': ['iverson'],
    'ch03:s09': ['the first dun', 'the second dun'], 'ch03:s10': ['the first dun', 'the second dun', 'the third dun', 'the fourth dun'],
    'ch04:s02': ['toll-man'], 'ch04:s06': [("the king's servant", 'undercroft-guardian')], 'ch04:s08': ['viggo'], 'ch04:s10': ['toll-man'],
    'ch05:s01': ['gate-clerk'], 'ch05:s02': ['councillor'], 'ch05:s03': ['clerk 1', 'clerk 2'], 'ch05:s08': ['ferrand'],
    'ch05:s09': ['clerk 1', 'ferrand', 'owed dead 1'], 'ch05:s10': ['clerk 1', 'owed dead 1', 'clerk 2'], 'ch06:s07': ['a drowned sailor', 'a second drowned sailor'],
    'ch07:s09': ['a walker with a jar', 'a walker with a bundle'], 'ch07:s12': [('ebba', '-bell-left')],
    'ch08:s02': ['constance'], 'ch08:s06': ['amory', 'a soldier of the Host 1', 'a soldier of the Host 2'],
    'ch08:s08': ['the undercroft guardian', 'a livery dead 1', 'a livery dead 2'], 'ch08:s12': ['ebba'],
    'ch09:s10': ['ysmay', 'a soldier of the Host 1', 'a soldier of the Host 2'], 'ch10:s04': ['old-man'],
    'ch10:s08': ['a door guard 1', 'a door guard 2'], 'ch11:s10': ['ring dead 1', 'ring dead 2', 'ring dead 3'],
    # 0.15.9, second look (a farm, six ploughmen, a woman at her door, and an empty table): who else the words put in front of the company
    'ch01:s07': ['a villager on a step', 'another villager on a step'], 'ch01:s09d': ['the man in the cellar'],
    'ch02:s03': ['abernathy', 'owed dead 1', 'owed dead 3'], 'ch03:s01': ['a carter'], 'ch03:s03': ['the new teacher'], 'ch03:s06': ['iverson', 'a clerk of the court'],
    'ch04:s12': ['a carter'], 'ch05:s12': ['councillor'], 'ch06:s03': ['a fisherman on the wall', 'a fisherwoman on the wall'],
    'ch06:s06': ['a drowned sailor', 'a second drowned sailor'], 'ch07:s02': ['a fisherwoman in the queue', 'a carter in the queue', 'a villager in the queue'],
    'ch07:s03': ['a fisherwoman in the queue'], 'ch08:s03': ['a soldier of the Host 1', 'a soldier of the Host 2', 'a soldier of the Host 3'],
    'ch08:s11': ['a soldier of the Host 1', 'a soldier of the Host 2', 'a soldier of the Host 3'], 'ch08:s10': ['a soldier of the Host 1', 'a soldier of the Host 2', 'a soldier of the Host 3'], 'ch09:s01': ['ebba'], 'ch10:s10': ['owed dead 1', 'owed dead 2', 'owed dead 3'],
    'ch11:s02': ['owed dead 1', 'owed dead 2', 'owed dead 3'], 'ch11:s07': ['ring dead 1', 'ring dead 2', 'ring dead 3'], 'ch11:s09': ['oswin'], 'ch11:s11': ['oswin', 'ring dead 2'], 'ch11:s12': ['oswin'],
    'ch12:s04': ['king'], 'ch12:s05': ['king'], 'ch12:s06': ['amabel', 'king'], 'ch12:s09': ['ysmay', 'king'], 'in09:s03': ['amabel'], 'ch12:s07': ['king'], 'ch13:s07': ['king'], 'ch13:s08': ['king'],
    'ch13:s10': ['oswin', ('amabel', 'wife-walks')],
    'in05:s03': ['an old woman of Kelpmouth'], 'in06:s03': ['a soldier of the Host 1', 'a soldier of the Host 2', 'a soldier of the Host 3'],
    # 0.15.9: the interludes too (by hand: the woman in grey is what Gwilym sees, and she was not there)
    'in01:s02': ['constance'], 'in01:s03': ['constance'], 'in01:s04': ['constance'], 'in03:s04': ['ferrand'], 'in06:s02': ['constance'], 'in06:s04': ['amory'],
    'in07:s01': ['amory'], 'in07:s03': ['amory'], 'in08:s02': ['ring dead 1', 'ring dead 2'], 'in08:s03': ['ring dead 1', 'ring dead 2'], 'in08:s04': ['ring dead 1', 'ring dead 2'],
}


def walk_in(sid, flags):
    """WALK_IN for this scene, as these flags have it."""
    out = []
    for x in WALK_IN.get(sid, ()):
        who, flag = x if isinstance(x, tuple) else (x, '')
        if not flag or (flag[1:] not in flags if flag[0] == '-' else flag in flags):
            out.append(who)
    return out


NOT_HERE = {('ch11:s11', 'king'), ('ch02:s10', 'constance'), ('ch08:s11', 'king')}      # told of, a thousand miles away; gone, with her candle out; paying them, elsewhere


def cast(text, sid='', most=2):
    """Who stands on the table in a scene: the people its words show doing something here and now, in the order they come. What somebody
    is only said to have done (inside quotation marks, or in the past) puts nobody on the table."""
    told = re.sub(r'"[^"]*"', '"', text)
    out = []
    for pid, called in CALLED.items():
        m = re.search(r"\b(?:%s)\b(?!'s)(?! is gone)(?! is (?:still )?asleep)(?:,? (?:[a-z]+ ){0,2}(?:is|has|(?!was\b)[a-z]{2,}s)\b)|\b(?:says|asks|answers|calls) (?:[A-Z]\w+ ){0,2}(?:%s)\b(?!'s)" % (called, called), told)
        if m and (sid, pid) not in NOT_HERE:
            out.append((m.start(), pid))
    return [p for _, p in sorted(out)][:most]


# ---- the place behind them
# 0.15.9 (hand-play): scenes told indoors or under the ground on a map that shows the street above them. Each borrows a room this game has
# drawn, gone soft, until Crystal paints the place itself: a wooden room by candles, a room of shelves, or fitted stone.
ROOM_WOOD, ROOM_SHELVES, ROOM_STONE = 'lamphouse-watch.png', 'lamphouse-wick.png', 'undercroft-board.png'
BEHIND = {}
for _sids, _pic in (
        ('ch01:s13', 'lamphouse-loft.png'),
        ('ch02:s07 ch02:s08 ch03:s03 ch03:s04 ch03:s05 ch03:s06 ch03:s07 ch03:s08 ch04:s11 ch05:s02 ch05:s04 ch05:s06 ch05:s07 ch05:s08 ch06:s04 '
         'ch07:s04 ch07:s05 ch07:s06 ch07:s07 ch07:s08 ch07:s09 ch07:s10 ch07:s11 in01:s01 in03:s03 in03:s04 in04:s01 in04:s02 in04:s03 in05:s04 in06:s05', ROOM_WOOD),
        ('ch09:s05 ch09:s06 ch09:s07 in05:s01 in05:s02', ROOM_SHELVES),
        ('ch04:s05 ch04:s06 ch04:s07 ch11:s09 in02:s02 in02:s03', ROOM_STONE),
        ('ch08:s08 ch08:s09', 'coldbrook-undercroft.png'), ('ch10:s08', 'sixth-door-board.png'), ('ch10:s09', 'arrears.png'), ('in05:s05', 'patience.png')):
    for _s in _sids.split():
        BEHIND[_s] = _pic


def place_of(picture):
    return re.sub(r'\.\w+$', '', picture or '')


LIGHT_IN_IT = ('wickmere',)                                     # painted with its great lamp burning, and only so far: with the lamp out, the place's own map stands behind (0.15.9)


def backdrop(picture, wide, high, lit=False):
    """The place behind the table, wide by high: a painted backdrop, or the place's own map picture gone soft and dark, or a night sky.
    lit: a great lamp of that place burns now, so a painting with the light on (backdrop_<place>-lit) comes first."""
    stem = place_of(picture)
    key = (stem, wide, high, bool(lit))
    if key in _BACKS:
        return _BACKS[key]
    raw, soft = None, False
    for n in dict.fromkeys(((stem + '-lit', re.sub(r'-(?:night|dusk)$', '', stem) + '-lit') if lit else ()) + (stem, re.sub(r'-(?:night|dusk)$', '', stem), stem.split('-')[0] if stem.startswith('lamphouse') else stem)):
        if not lit and n in LIGHT_IN_IT:
            continue
        for ext in ('.png', '.jpg'):
            p = os.path.join(BACKDROPS, 'backdrop_%s%s' % (n, ext))
            if n and os.path.isfile(p) and raw is None:
                try:
                    raw = pygame.image.load(p).convert()
                except Exception:
                    raw = None
    if raw is None and stem:
        try:
            raw, soft = pygame.image.load(os.path.join(os.path.dirname(ROOT), 'data', 'story', picture)).convert(), True
        except Exception:
            raw = None
    s = pygame.Surface((wide, high))
    if raw is None:
        for y in range(high):
            q = y / float(high)
            pygame.draw.line(s, (int(14 + 16 * q), int(18 + 18 * q), int(38 + 24 * q)), (0, y), (wide, y))
        sky = random.Random(9)                                   # 0.15.8: stars all over it, the same every time (they stood in rows in one corner)
        for i in range(90):
            c = 70 + sky.randrange(120)
            x, y = sky.randrange(wide), int(high * .72 * sky.random() ** 1.3)
            s.set_at((x, y), (c, c, min(255, c + 20)))
            if i % 11 == 0:
                s.set_at((min(wide - 1, x + 1), y), (c, c, min(255, c + 20)))
    else:
        rw, rh = raw.get_size()
        cw = min(rw, int(rh * wide / float(high)))
        ch = min(rh, int(cw * high / float(wide)))
        part = raw.subsurface(((rw - cw) // 2, (rh - ch) // 2 if soft else int((rh - ch) * .13), cw, ch))     # a painted one: its lamp and its roofs; the table hides the ground
        if soft:                                                   # a map seen from above, far behind: its colours and lights, not its lines
            part = pygame.transform.smoothscale(part, (max(8, wide // 14), max(8, high // 14)))
        s = pygame.transform.smoothscale(part, (wide, high))
        if soft:
            s.fill((112, 112, 138), special_flags=pygame.BLEND_RGB_MULT)
    edge = pygame.Surface((wide, high), pygame.SRCALPHA)
    for y in range(high):                                          # the lower third goes to dark, so the figures read
        q = max(0.0, (y / float(high) - .5) / .5)
        pygame.draw.line(edge, (10, 8, 14, int(190 * q)), (0, y), (wide, y))
    s.blit(edge, (0, 0))
    _BACKS[key] = s
    return s


def table(s, r, light):
    """The table's edge along the foot of r, and one warm lamp on it. light: the view's own soft disc, to add."""
    top = r.bottom - r.h // 4
    d = pygame.Surface((r.w, r.bottom - top))
    for y in range(d.get_height()):
        q = y / float(d.get_height())
        pygame.draw.line(d, (int(58 - 26 * q), int(40 - 20 * q), int(28 - 14 * q)), (0, y), (r.w, y))
    for i in range(1, 6):
        pygame.draw.line(d, (34, 23, 17), (0, d.get_height() * i * i // 36), (r.w, d.get_height() * i * i // 36))
    s.blit(d, (r.x, top))
    pygame.draw.line(s, (120, 84, 50), (r.x, top), (r.right - 1, top), 2)
    s.blit(light, (r.centerx - light.get_width() // 2, r.bottom - r.h // 5 - light.get_height() // 2), special_flags=pygame.BLEND_RGB_ADD)
    return top


# ---- a die to look at
ROLLED = re.compile(r'\[ROLL\] (.+?)(?:, | at |: ).*?d20 (\d+)')


def dice_in(lines):
    """The d20s told in these lines: [{'Who', 'N', 'End'}]. End is the last word in capitals: HIT, MISS, SUCCESS, FAILED."""
    out = []
    for l in lines:
        m = ROLLED.match(l or '')
        if m and 1 <= int(m.group(2)) <= 20:
            end = re.findall(r'\b([A-Z]{2,}(?: [A-Z]{2,})*)\b', re.sub(r'\[ROLL\]|\b(?:DEX|DC|AC|STR|CON|INT|WIS|CHA)\b', '', l))
            out.append({'Who': m.group(1), 'N': int(m.group(2)), 'End': end[-1] if end else ('initiative' if 'initiative' in l else '')})
    return out


def die(s, cx, cy, size, n, font, cold=False, turn=0.0, dim=1.0):
    """A d20 seen from above, its number in dark ink on bone, or on cold grey for the other side's."""
    face = (150, 172, 200) if cold else (236, 224, 196)
    if n == 20:
        face = (240, 196, 84)
    elif n == 1:
        face = (206, 104, 84)
    face = tuple(int(c * dim) for c in face)
    shade, line = tuple(int(c * .72) for c in face), (30, 24, 26)
    at = lambda r, a: (cx + r * math.sin(math.radians(a + turn)), cy - r * math.cos(math.radians(a + turn)))
    outer, inner = [at(size, a) for a in range(0, 360, 60)], [at(size * .62, a) for a in (0, 120, 240)]
    pygame.draw.polygon(s, shade, outer)
    pygame.draw.polygon(s, face, inner)
    for i in range(3):
        for j in (-1, 0, 1):
            pygame.draw.line(s, line, inner[i], outer[(i * 2 + j) % 6], 1)
    pygame.draw.polygon(s, line, inner, 1)
    pygame.draw.polygon(s, line, outer, 2)
    img = font.render(str(n), True, (24, 18, 22))
    k = size * .62 / img.get_height()
    img = pygame.transform.smoothscale(img, (max(1, int(img.get_width() * k)), max(1, int(img.get_height() * k))))
    s.blit(img, (cx - img.get_width() // 2, cy - img.get_height() // 2 + int(size * .03)))


def line_for(names):
    """Shakespeare's one line for a figure, when there is one (lines.json)."""
    if '' not in _FOUND:
        try:
            with open(os.path.join(STANDEES, 'lines.json'), encoding='utf-8') as f:
                _FOUND[''] = json.load(f)
        except (OSError, ValueError):
            _FOUND[''] = {}
    return next((_FOUND[''][n] for n in names if n in _FOUND['']), '')
