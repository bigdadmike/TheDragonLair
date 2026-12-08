"""perks.py - what your life path and your standing do for you, every day (owner 2026-11-26 00:08: "the life path they
chose should really matter... faction, reputation should mean something, special vendors, special things, bonuses on
their jobs").

Two sources, one sum:
  - your background's Perks (data/backgrounds.json), for the whole game;
  - each faction's perks at your rank with them (data/factionperks.json): Liked (30+), Trusted (60+), Hostile (-40 or
    less). Trusted also opens that faction's vendor: programs, parts and implants marked with its Faction.
value(state, key) adds a number up (RentPct, ClinicPct, JobPayPct, StopPct, TalkBonus, SpecialChance, ...);
value(state, key, sub) reads a per-faction or per-good table (ClientPct, GoodsPct, TargetIce). The modules ask for the
keys they use; lines() says it all in words for the dossier. No dice."""
import json
import os

DATA = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'data', 'factionperks.json')
_CONTENT = {}


def bind(content):
    """console.command binds the content, so places without it (a talk check) can still ask."""
    _CONTENT['c'] = content


def _content(content=None):
    return content if content is not None else _CONTENT.get('c', {})


def faction_rules(content=None):
    content = _content(content)
    if 'FactionPerks' not in content:
        try:
            with open(DATA, encoding='utf-8') as handle:
                content['FactionPerks'] = json.load(handle)
        except (OSError, ValueError):
            content['FactionPerks'] = {}
    return content['FactionPerks']


def background(state, content=None):
    content = _content(content)
    chosen = next((f[3:] for f in state.get('Flags', []) if str(f).startswith('bg-')), (content.get('Backgrounds') or {}).get('Default', ''))
    return next((b for b in (content.get('Backgrounds') or {}).get('Backgrounds', []) if b['Id'] == chosen), None)


def tier(state, faction, content=None):
    t = faction_rules(content).get('Tiers', {'Liked': 30, 'Trusted': 60, 'Hostile': -40})
    value = int(state.get('Standing', {}).get(faction, 0))
    if value >= int(t['Trusted']):
        return 'Trusted'
    if value >= int(t['Liked']):
        return 'Liked'
    if value <= int(t['Hostile']):
        return 'Hostile'
    return ''


def _sources(state, content=None):
    out = []
    bg = background(state, content)
    if bg:
        out.append(('background: ' + bg['Name'], bg.get('Perks', {})))
    for faction, ranks in faction_rules(content).get('Factions', {}).items():
        rank = tier(state, faction, content)
        if rank == 'Trusted':
            out.append(('%s, liked' % faction, ranks.get('Liked', {})))
        if rank and rank in ranks:
            out.append(('%s, %s' % (faction, rank.lower()), ranks[rank]))
    from . import gear                                  # SH2-17: the third source, what you have installed or carry (Dexter X7, Gandor G6)
    carried = gear.perk_rows(state, _content(content))
    if carried:
        out.append(('your gear', carried))
    return out


def value(state, key, sub=None, content=None):
    total = 0
    for _, perks in _sources(state, content):
        v = perks.get(key)
        if v is None:
            continue
        if isinstance(v, dict):
            total += int(v.get(sub, 0)) if sub is not None else 0
        elif not isinstance(v, (str, bool)):
            total += int(v)
    return total


def why(state, key, content=None):
    """'background: Docks smuggler -12, corvid, liked -8' for a roll line."""
    return ', '.join('%s %+d' % (name, int(p[key])) for name, p in _sources(state, content) if isinstance(p.get(key), int) and int(p[key]))


def vendor_open(state, record, content=None):
    """A programme, part or implant marked Faction is sold only to those that faction trusts."""
    faction = record.get('Faction')
    return not faction or tier(state, faction, content) == 'Trusted'


def lines(state, content=None):
    out = []
    bg = background(state, content)
    if bg:
        out.append('%s: %s' % (bg['Name'], ' '.join(bg.get('PerkText', []))))
    for faction, ranks in faction_rules(content).get('Factions', {}).items():
        rank = tier(state, faction, content)
        if rank and rank in ranks:
            out.append('%s (%s): %s' % (faction, rank.lower(), ranks[rank].get('Text', '')))
    return out


def pct(amount, p):
    return int(amount) * (100 + int(p)) // 100
