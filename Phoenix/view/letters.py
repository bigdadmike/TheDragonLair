"""0.8.4. Some keyboards, and programs that press keys for you, send the letter and no key: Enter then comes as '\\r' with key 0, and the
game would not hear it (PC-Ops found it in CLEARANCE). Every window takes its events from here, and such a one gets its key back."""
import pygame

BY_LETTER = {'\r': pygame.K_RETURN, '\n': pygame.K_RETURN, '\x1b': pygame.K_ESCAPE, '\x08': pygame.K_BACKSPACE, '\t': pygame.K_TAB, ' ': pygame.K_SPACE}


def plain(ev):
    if ev.type != pygame.KEYDOWN or getattr(ev, 'key', 0):
        return ev
    ch = getattr(ev, 'unicode', '') or ''
    k = BY_LETTER.get(ch) or (ord(ch.lower()) if len(ch) == 1 and ' ' < ch < '\x7f' else 0)
    return pygame.event.Event(ev.type, dict(ev.dict, key=k)) if k else ev


def events():
    return [plain(ev) for ev in pygame.event.get()]
