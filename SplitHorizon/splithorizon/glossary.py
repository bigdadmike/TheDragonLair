"""glossary.py - a card for every name the log prints (Doc, SH2-21; owner 2026-12-02 00:48 "They both need the full
treatment": the hover cards and keyword links Ashfall got, MagicSim style).

Programs, ICE, factions, districts, people, deck parts, chrome, skills, crew, rivals, commodities and the systems you
run: every one the data knows gets a card read from its own data file (the Description, Blurb, Persona or Line the
writers gave it; nothing new is written here but the labels). The window underlines these names in the log and shows
the card on hover; a click pins it. entries() and links() are pure (the tests read them)."""
import json
import os
import re

_CACHE = {}
_PAT = []


def _load(data, name):
    try:
        with open(os.path.join(data, name + '.json'), encoding='utf-8') as h:
            return json.load(h)
    except (OSError, ValueError):
        return {}


def entries(data):
    """{name: (kind, title, [lines])} from the data folder."""
    if data in _CACHE:
        return _CACHE[data]
    out = {}

    def add(name, kind, lines, title=None):
        name = str(name or '').strip()
        if len(name) >= 3 and name not in out:
            out[name] = (kind, title or name, [l for l in lines if l])
    for p in _load(data, 'programs') or []:
        add(p['Name'], 'program', ['%s v%d, strength %d, %d memory.' % (p.get('Category', ''), p.get('Version', 1), p.get('Strength', 0), p.get('MemoryCost', 0)),
                                   p.get('Description', ''), ('Protocol: %s.' % p['Protocol']) if p.get('Protocol') else ''])
    for i in _load(data, 'ice') or []:
        add(i['Name'], 'ice', ['%s, tier %d, strength %d.' % (i.get('Type', ''), i.get('Tier', 1), i.get('Strength', 0)), i.get('Description', ''),
                               ('Protocol: %s.' % i['Protocol']) if i.get('Protocol') else ''])
    for f in _load(data, 'factions') or []:
        add(f['Name'], 'faction', ['A %s%s.' % (f.get('Kind', ''), (', ticker %s' % f['Ticker']) if f.get('Ticker') else ''), f.get('Blurb', '')])
    trade = _load(data, 'trade') or {}
    for name, _x, _y in (_load(os.path.join(data, 'art'), 'art') or {}).get('Districts', {}).values():
        add(name, 'district', ['A district of the city.'])            # the eight on the map of Meridian
    for fid, name in trade.get('Districts', []):                     # the trade net's own: districts, or a place in one
        note = (trade.get('Places') or {}).get(fid)
        add(name, 'place' if note else 'district', [note or 'A district of the city.'])
    for c in trade.get('Commodities', []):
        add(c['Name'], 'goods', ['%s on the trade net, about %d cr a lot.' % (c.get('Kind', 'Goods'), c.get('Base', 0))])
    for n in (_load(data, 'npcs') or {}).get('Npcs', []):
        add(n['Name'], 'person', [n.get('Role', ''), n.get('Persona', '')])
    for p in _load(data, 'parts') or []:
        add(p['Name'], 'deck part', [p.get('Description', ''), '%d cr.' % p.get('Price', 0) if p.get('Price') else ''])
    for p in _load(data, 'implants') or []:
        add(p['Name'], 'chrome', [p.get('Description', ''), '%d cr.' % p.get('Price', 0) if p.get('Price') else ''])
    for s in (_load(data, 'skills') or {}).get('Skills', []):
        add(s['Name'], 'skill', ['%s skill, on %s.' % (s.get('Family', ''), s.get('Attribute', '')), s.get('Changes', '')])
    for m in (_load(data, 'crew') or {}).get('Members', []):
        add(m['Name'], 'crew', [m.get('Line', ''), ('Wage %d cr a run.' % m['Wage']) if m.get('Wage') else ''])
    for r in _load(data, 'rivals') or []:
        add(r['Name'], 'rival', ['A rival runner: a %s, skill %d.' % (r.get('Style', ''), r.get('Skill', 0))])
    for f in (_load(data, 'fixers') or {}).get('Fixers', []):
        add(f['Name'], 'fixer', ['A fixer, out of %s.' % f.get('From', 'the city')])
    for s in _load(data, 'systems') or []:
        add(s['Name'], 'system', ['Tier %d, pays %d cr.' % (s.get('Tier', 1), s.get('Payout', 0)), s.get('Brief', '')])
    _CACHE[data] = out
    return out


def describe(data, name):
    return entries(data).get(name)


def pattern(data):
    if not _PAT or _PAT[0][0] != data:
        names = sorted(entries(data), key=len, reverse=True)
        _PAT[:] = [(data, re.compile(r'(?<![\w-])(' + '|'.join(re.escape(n) for n in names) + r')(?![\w-])'))]
    return _PAT[0][1]


def links(data, line):
    """[(start, end, name)] for the names in one printed line ([ROLL] lines and prompts too)."""
    if not entries(data):
        return []
    return [(m.start(), m.end(), m.group(1)) for m in pattern(data).finditer(str(line))]
