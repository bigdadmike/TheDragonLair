"""0.10.3 (Duet, by hand): the fight that has stopped for your answer, drawn: your four on the left, whoever still stands on the right, each with what they have left.
It was a sentence with sixteen numbers in it. The faces are Dexter's (art/made_*, the four's own portraits, the foes' round tokens), until Crystal paints these."""
import os

import pygame  # noqa: E402

import own as ownview  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
FOES = (('guard', 'gcsecurity'), ('collector', 'enforcer'), ('warden', 'reinforcement'), ('masked', 'cellfighter'), ('ley-guard', 'security'), ('watchman', 'security'),
        ('breach-touched', 'riftstalker'), ('sledge', 'reinforcement'), ('in front', 'abysslead'), ('in grey', 'abyssop'), ("dig's", 'reinforcement'), ('lesser', 'echo'))
FIRST = (("stair's warden", 'guardian'), ("stair's last", 'spireecho'))
TALL = 126
_PIX = {}


def now(c):
    """The foes of a fight that waits for an answer, or None."""
    x = (c.get('nights') or [{}])[0].get('mid') or c.get('great')
    return x['foes'] if x else None


def token(name):
    n = name.lower()
    return next((t for w, t in FIRST + FOES if w in n), 'operative')


def _pic(path, size):
    if (path, size) not in _PIX:
        _PIX[path, size] = pygame.transform.smoothscale(pygame.image.load(path), (size, size)) if os.path.exists(path) else None
    return _PIX[path, size]


def face(h, size):
    if h.get('own'):
        return ownview.face(h['own'], size)
    return _pic(os.path.join(HERE, '..', 'art', h['name'].replace(' ', '_') + '.png'), size)


NAMES = {"the stair's last guard": 'Last guard', 'the lesser one on its left': 'On its left', 'the lesser one on its right': 'On its right', "the stair's warden": 'Warden',
         "the first of the dig's two": 'First', "the second of the dig's two": 'Second', 'the one in front': 'In front'}


def short(n):
    """'the second masked hand' is 'Second masked hand' under a picture, and "the stair's warden" is "Stair's warden"."""
    if n in NAMES:
        return NAMES[n]
    n = n[4:] if n.startswith('the ') else n
    return n[:1].upper() + n[1:]


def draw(s, rect, c, small, colours, fit):
    """rect: the room it has. colours: ink, dim, amber, red, green, rule. Returns the boxes, for the pointer: (rect, hero or foe)."""
    ink, dim, amber, red, green, rule = colours
    x0, y0, w, _ = rect
    foes = [f for f in now(c) if f['hp'] > 0]
    n = len(c['crew']) + len(foes)
    step = min(88, (w - 40) // max(1, n))
    size = min(64, step - 14)
    hit = []

    def one(x, pic, name, hp, whole, down, theirs):
        px = x + (step - size) // 2
        if pic is not None:
            if down:
                pic = pic.copy()
                pic.fill((70, 70, 80), special_flags=pygame.BLEND_RGB_MULT)
            s.blit(pic, (px, y0 + 4))
        if not theirs:
            pygame.draw.rect(s, dim if down else amber, (px - 1, y0 + 3, size + 2, size + 2), 1)
        for a, b in (('', ''), ('First ', '1st '), ('Second ', '2nd '), ('Third ', '3rd '), ('Fourth ', '4th '), ('Fifth ', '5th ')):
            if a and name.startswith(a) and small.size(name)[0] > step - 2:
                name = b + name[len(a):]
        t = small.render(fit(name, step), True, dim if down else ink)
        s.blit(t, (x + (step - t.get_width()) // 2, y0 + size + 8))
        by = y0 + size + 28
        pygame.draw.rect(s, rule, (x + 6, by, step - 12, 7))
        if hp > 0:
            k = hp / float(whole)
            pygame.draw.rect(s, red if theirs else green if k > .5 else amber, (x + 6, by, max(2, int((step - 12) * k)), 7))
        t = small.render('down' if down else '%d of %d' % (hp, whole), True, dim if down else ink)
        s.blit(t, (x + (step - t.get_width()) // 2, by + 9))
        return pygame.Rect(x, y0, step, TALL)
    x = x0 + 6
    for h in c['crew']:
        hit.append((one(x, face(h, size), h['name'].split()[0], max(0, h['hp']), h['hp_max'], h['hp'] <= 0, False), h))
        x += step
    x = x0 + w - 6 - step * len(foes)
    mid = (x0 + 6 + step * len(c['crew']) + x) // 2
    pygame.draw.line(s, rule, (mid, y0 + 8), (mid, y0 + TALL - 12))
    for f in foes:
        hit.append((one(x, _pic(os.path.join(HERE, '..', 'art', 'token_%s_48.png' % token(f['n'])), size), short(f['n']), f['hp'], f['hp_max'], False, True), f))
        x += step
    return hit
