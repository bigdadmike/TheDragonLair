"""The page of level 4 and level 8 (0.10.0): two points on six scores, or one of twelve Traits. The Prelude's window and the city's both draw it.
What the game would choose is lit when it opens; Enter takes what is lit. The rules are phoenix/grow.py's; nothing is decided here."""
import pygame

import typeface
from phoenix import dice, grow, own

BG, PANEL, INK, DIM, AMBER, CYAN, RULE = (8, 8, 14), (20, 17, 30), (232, 228, 240), (150, 144, 165), (255, 170, 70), (80, 210, 255), (72, 64, 96)
ON, HOT = (52, 34, 12), (34, 28, 50)
_FONTS = {}


def fonts():
    if _FONTS.get('of') is not pygame.font.Font:
        _FONTS.update(big=typeface.font(38), mid=typeface.font(24), small=typeface.font(21), tiny=typeface.font(19), of=pygame.font.Font)
        pygame.register_quit(_FONTS.clear)                         # 0.10.1 (NetRunner): a font does not outlive the pygame it was made in
    return _FONTS


def wrap(text, f, w):
    out, line = [], ''
    for word in text.split():
        t = (line + ' ' + word).strip()
        if f.size(t)[0] > w and line:
            out.append(line)
            line = word
        else:
            line = t
    return out + [line] if line else out


def words(s, text, f, col, x, y, w, gap=1):
    for ln in wrap(text, f, w):
        s.blit(f.render(ln, True, col), (x, y))
        y += f.get_height() + gap
    return y


SPACE = 'This one is for good. Enter takes what is lit; 1 to 6 put the points elsewhere.'       # played: a page read with Space, and it had taken four hit points for good


def key(ev, h, sel):
    """What a key on this page presses, or None."""
    if ev.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
        return 'take' if grow.whole(h, sel) else None
    ch = (getattr(ev, 'unicode', '') or ' ')
    return 'up|' + own.AB[int(ch) - 1] if ch in '123456' else None


def draw(s, rect, h, sel, mouse, left=()):
    """left: the names of those who are asked after this one. Returns [(rect, key)]."""
    F, hits = fonts(), []
    x, y, w = rect.x + 16, rect.y + 12, rect.w - 32
    pygame.draw.rect(s, BG, rect)
    pygame.draw.rect(s, RULE, rect, 1, border_radius=8)
    keys = [k for _, k in grow.options(h, sel)]
    name = h.get('Name') or h['name']
    s.blit(F['big'].render('Level %d' % grow.owes(h), True, INK), (x, y))
    t = F['small'].render('%s%s' % (name, ', and then %s' % ', '.join(n.split()[0] for n in left) if left else ''), True, AMBER)
    s.blit(t, (rect.right - 16 - t.get_width(), y + 9))
    y = words(s, '%s has two points to put on what they are, or one Trait: something that most people are not.' % name.split()[0], F['small'], INK, x, y + 34, w) + 6

    def card(r, k, on, shut=False, at=13):
        hot = not shut and r.collidepoint(mouse)
        pygame.draw.rect(s, ON if on else HOT if hot else PANEL, r, border_radius=8)
        pygame.draw.rect(s, AMBER if on else INK if hot else RULE, r, 2 if on else 1, border_radius=8)
        if on:
            c = (r.right - 14, r.y + at)
            pygame.draw.lines(s, AMBER, False, [(c[0] - 6, c[1]), (c[0] - 2, c[1] + 4), (c[0] + 5, c[1] - 5)], 3)
        if not shut:
            hits.append((r, k))

    up = sel.get('Up') or []
    cw = (w - 5 * 8) // 6
    for i, ab in enumerate(own.AB):
        r, k = pygame.Rect(x + i * (cw + 8), y, cw, 74), 'up|' + ab
        n, more = grow.score(h, ab), up.count(ab)
        card(r, k, bool(more), k not in keys, 36)
        s.blit(F['tiny'].render('%d  %s' % (i + 1, own.AB_NAME[ab]), True, INK), (r.x + 9, r.y + 7))
        s.blit(F['big'].render(str(n + more), True, AMBER if more else INK), (r.x + 9, r.y + 22))
        s.blit(F['tiny'].render('from %d' % n if more else dice.signed(dice.mod(n)) + ' on a roll', True, INK), (r.x + 9, r.y + 54))
    y += 82
    tw, th = (w - 3 * 8) // 4, 122
    for i, (t, (say, does)) in enumerate(grow.TRAITS.items()):
        r, no = pygame.Rect(x + (i % 4) * (tw + 8), y + (i // 4) * (th + 6), tw, th), grow.free(h, t)
        card(r, 'trait|' + t, sel.get('Trait') == t, bool(no))
        s.blit(F['small'].render(t, True, DIM if no else INK), (r.x + 9, r.y + 7))
        yy = words(s, no or say, F['tiny'], DIM if no else INK, r.x + 9, r.y + 25, tw - 14, 0) + 2
        if not no:
            words(s, does, F['tiny'], CYAN, r.x + 9, yy, tw - 14, 0)
    y += 3 * (th + 6) + 2
    ask = grow.asks(h, sel)
    if ask:                                                              # who the rank is with, which piece it is
        xx = x
        for t, p in ask:
            t = t.replace('A chip: ', '')
            bw = F['tiny'].size(t)[0] + 18
            if xx + bw > x + w:
                xx, y = x, y + 28
            r = pygame.Rect(xx, y, bw, 24)
            card(r, 'pick|' + p, False)
            if sel.get('Pick') == p:
                pygame.draw.rect(s, ON, r, border_radius=8)
                pygame.draw.rect(s, AMBER, r, 2, border_radius=8)
            s.blit(F['tiny'].render(t, True, AMBER if sel.get('Pick') == p else INK), (r.x + 9, r.y + 6))
            xx += bw + 6
        y += 32
    ok = grow.whole(h, sel)
    base = rect.bottom - 52
    if ok and not sel.get('Trait'):
        words(s, grow.what(h, sel), F['small'], CYAN, x, y + 2, w)
    elif ok and sel.get('Pick') and sel['Trait'] == 'Cybernetic Veteran' and y < base - 40:
        words(s, {'subdermal': '1 more armor, for good.', 'interface': '1 more on every Metasphere check, for good.'}.get(sel['Pick'], '%s: one skill they were never taught, for good.' % sel['Pick'][5:]), F['small'], CYAN, x, y, w)
    r = pygame.Rect(x, base, 250, 40)
    if sel != grow.start(h):
        hot = r.collidepoint(mouse)
        pygame.draw.rect(s, HOT if hot else PANEL, r, border_radius=8)
        pygame.draw.rect(s, INK if hot else RULE, r, 1, border_radius=8)
        t = F['small'].render('What the game would choose', True, INK)
        s.blit(t, (r.centerx - t.get_width() // 2, r.centery - t.get_height() // 2))
        hits.append((r, 'usual'))
    r = pygame.Rect(rect.right - 16 - 380, base, 380, 40)
    f = F['mid']
    t = ('Take it: %s' % grow.taken(h, sel)) if ok else {'Faction Rank': 'With whom?', 'Cybernetic Veteran': 'Which piece?'}.get(sel.get('Trait'), 'One more point')
    if f.size(t)[0] > r.w - 16:
        f = F['small']
    if ok:
        hot = r.collidepoint(mouse)
        pygame.draw.rect(s, (255, 200, 120) if hot else AMBER, r, border_radius=8)
        hits.append((r, 'take'))
    else:
        pygame.draw.rect(s, RULE, r, 1, border_radius=8)
    p = f.render(t, True, (20, 14, 6) if ok else INK)
    s.blit(p, (r.centerx - p.get_width() // 2, r.centery - p.get_height() // 2))
    return sorted(hits, key=lambda z: keys.index(z[1]))                # as the choices stand, so that a key and a press are the same
