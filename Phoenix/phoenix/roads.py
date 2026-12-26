"""There is always a road (0.10.0, Gandor 12-23 05:26, on a find of Dexter's): a crew came home from Havnholm at +7, its own last mission asked for +8,
and nothing said what would move it. Now the line says where to go, and when nobody has trouble left that would move them, the faction's next job counts.
Read here as: as often as the crew is short of what is asked, and never past it. Words are stand-ins (Duet) until Shakespeare has read them."""

from . import act2, act3

LINE = {'Resistance': 'RES', 'Syndicate': 'SYN', 'Riftguard': 'GUARD', 'Zion': 'ZION'}


def asked(c, f):
    """What the faction's next mission asks for, where that mission is given out now; None when there is none here."""
    if f not in c.get('lines', []) or f not in LINE:
        return None
    n = c['missions'].get(f, 0) + 1
    if act3.on(c):
        if c['act3']['over']:
            return None
        if act3.here(c):
            return 6 if n == 5 else None
        return 8 if n == 6 and c['act3']['done'] == act3.SAILED else None
    return 6 if n in (3, 4) and act2.here(c) else 5 if n == 2 and not act2.here(c) else None


def short(c, f):
    """How many the crew are short of it."""
    need = asked(c, f)
    return max(0, need - c['standing'][f]) if need else 0


def trouble(c, f):
    """The side stories of this city that are still open, and have a way that would move this faction."""
    return [q for q in c['data']['Quests'] if q['Id'] not in c['quests'] and not act2.gone(c, q['Id']) and not act3.gone(c, q['Id'])
            and any(ch['Standing'].get(f, 0) > 0 for ch in q['Choices'])]


def open_(c, f):
    """The next job for them counts, though the board alone goes no further than +5."""
    return bool(short(c, f)) and c['standing'][f] >= 5 and not trouble(c, f)


def _place(c, did):
    from . import city
    return city.district(c, did)['Name'].replace('The ', 'the ')


def way(c, f):
    """One sentence: what would move them now. '' where there is nothing to say."""
    if not short(c, f):
        return ''
    if c['standing'][f] < 5:
        return 'Their jobs on the wall will move that.'
    q = trouble(c, f)
    if q:
        from . import city
        return 'A job will not move that. Somebody at %s has trouble that matters to them.' % city._or(list(dict.fromkeys(_place(c, x['At']) for x in q)))
    return 'The next job you do for them will count.'


def stops(c, f, up):
    """Why a move did not move them."""
    from . import city
    if not up:
        return 'It goes no lower for that.'
    if f in city.NEVER_SWORN:
        return 'They go no further than that with anybody.'
    return way(c, f) or 'Work off the wall goes no further than %+d. What people ask of you does, and what the faction itself asks.' % city.BOARD_CAP


def wants(c):
    """The faction that must have a job on today's wall, or None."""
    return next((f for f in c.get('lines', []) if open_(c, f)), None)
