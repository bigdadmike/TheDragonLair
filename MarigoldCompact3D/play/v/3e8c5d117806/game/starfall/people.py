"""people.py - who is talking to you (owner 17:52: "SSI gold features, look and feel of interface ... and how you see and
interact with everyone"; Gandor GM-GOLDBOX GB8 "short text and the picture"; NetRunner 2026-12-02).

The Gold Box games put the person you were dealing with in a framed portrait above the words, with a line on who they
are. Starfall's scenes are text; this reads the screen's own text and says who is speaking, what they are to you, and how
they feel about you where the game knows it. The window draws it (ui.py's encounter frame); the text stays as it was.

who(state, lines) -> {'Name', 'Role', 'Mood', 'Tone'} for the LAST person to speak in these lines, or None. A speaker is:
  "Name> ..." (the game's own line for anyone talking), or '"...," says Name.' / 'says Name' / 'asks Name' in a scene.
Not the captain, not her ship (the ship's voice is the log, not a face).
Role, from what the game holds: your crew (their role), a rival captain (their ship, and their attitude: cold, wary,
easy, warm), a den keeper (the den), Mister Selwood (the loan shark), or the scene's own words ("a clerk named Averill").
"""
import re

from . import core

_SAYS = re.compile(r'(?:says|asks|calls|tells you),? ((?:Captain |Mister |Old )?[A-Z][a-z]+(?: [A-Z][a-z]+)?)(?=[.,;:!?"])')   # a dialogue tag: 'says Averill.' (not 'says Saltmere is short')
_NAMED = re.compile(r'\b(?:[Aa]n?|[Tt]he) ([a-z][a-z ]{2,30}?) named ([A-Z][a-z]+(?: [A-Z][a-z]+)?)')
_LINE = re.compile(r'^\s*((?:Captain |Mister )?[A-Z][a-z]+(?: [A-Z][a-z\']+){0,2})> ')
_NOT = {'The', 'You', 'Your', 'It', 'He', 'She', 'They', 'This', 'That', 'There', 'Customs', 'Cotter'}

MOODS = [(3, 'warm to you', 'good'), (1, 'easy with you', 'good'), (0, 'neutral', 'plain'), (-2, 'wary of you', 'warn'), (-99, 'cold to you', 'bad')]


def _mood(att):
    for at, word, tone in MOODS:
        if att >= at:
            return word, tone
    return 'cold to you', 'bad'


def speakers(state, lines):
    """Every speaker in these lines, in order (a name may repeat)."""
    pc = ((state.get('Pc') or {}).get('Name') or '').strip()
    ship = ((state.get('Ship') or {}).get('Name') or '').strip()
    out = []
    for line in lines:
        line = str(line)
        found = []
        m = _LINE.match(line)
        if m:
            found.append(m.group(1))
        found += [g for g in _SAYS.findall(line)]
        for name in found:
            name = name.strip()
            if not name or name.split()[0] in _NOT or name in (pc, ship) or (pc and name == pc.split()[0]):
                continue
            out.append(name)
    return out


def _roles_in(lines):
    roles = {}
    for line in lines:
        for role, name in _NAMED.findall(str(line)):
            roles[name] = role
    return roles


def who(state, lines):
    names = speakers(state, lines)
    if not names:
        return None
    name = names[-1]
    bare = name.replace('Captain ', '').replace('Mister ', '')
    role, mood, tone = _roles_in(lines).get(name) or _roles_in(lines).get(bare) or '', '', 'plain'
    ship = state.get('Ship') or {}
    for c in ship.get('Crew', []):
        if c['Name'] in (name, bare) or bare in (c['Name'].split()[0], c['Name'].split()[-1]):
            return {'Name': c['Name'], 'Role': 'your %s' % c['Role'].lower(), 'Mood': 'aboard', 'Tone': 'good'}
    if state.get('Rivals'):
        from . import rivals
        for r in state['Rivals']:
            i = rivals.info(r) or {}
            if i.get('Captain') in (name, bare):
                mood, tone = _mood(int(r.get('Attitude', 0)))
                return {'Name': i['Captain'], 'Role': 'captain of the %s, a rival trader' % i.get('Ship', '?'), 'Mood': mood, 'Tone': tone}
    try:
        dens = core.by_file('den.json')
        for k in dens.get('Dens', {}).values():
            if k['Keeper'] in (name, bare):
                return {'Name': k['Keeper'], 'Role': 'keeper of %s' % k['Where'], 'Mood': '', 'Tone': 'plain'}
        if bare == 'Selwood':
            from . import den
            s = den.shark(state)
            return {'Name': 'Mister Selwood', 'Role': 'a lender, beside the Trust', 'Mood': ('you owe him %s' % core.mk(s['Owed'])) if s else '',
                    'Tone': 'warn' if s else 'plain'}
    except (OSError, ValueError, KeyError):
        pass
    return {'Name': name, 'Role': role, 'Mood': mood, 'Tone': tone}
