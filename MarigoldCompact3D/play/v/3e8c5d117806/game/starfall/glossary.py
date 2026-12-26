"""glossary.py - a card for every name the game prints (Doc SF-5; owner 2026-12-01 23:06 for Ashfall: "hover over
descriptions ... links on keywords to popup a descript", and 00:48 for Starfall: "They both need the full treatment").

Every world, flag, good, skill, career, homeworld, hull and rival captain the data knows gets a card: a title, a kind
and a few lines, all read from the data files (nothing here is new writing beyond the labels). The window underlines
these names wherever they appear and shows the card on hover. entries() is pure (the tests read it)."""
import re

from . import core

_CACHE = {}

ABILITIES = {'STR': 'Strength', 'DEX': 'Dexterity', 'END': 'Endurance', 'INT': 'Intellect', 'EDU': 'Education', 'SOC': 'Social standing'}


def _money(n):
    return '{:,} mk'.format(int(n))


def entries():
    """{name: (kind, title, [lines])}."""
    if _CACHE:
        return _CACHE
    out = {}
    c = core.data()
    sector = core.by_file('sector.json')
    trade = core.by_file('trade.json')
    ships = core.by_file('ships.json')
    rivals = core.by_file('rivals.json')
    pats = {p['Id']: p['Name'] for p in trade.get('PortPatterns', [])}
    for s in sector.get('Systems', []):
        p = s.get('Profile', {})
        port = s.get('Port')
        lines = ['Held by %s.' % s.get('HolderName', 'nobody')]
        lines.append(('%s port (%s).' % (pats.get(port, str(port).title()), s.get('PortSize', ''))) if port else 'No port: nothing to buy or sell here.')
        lines.append('Law %s, danger %s, tech %s.' % (p.get('Law', '?'), s.get('Danger', 0), p.get('Tech', '?')))
        if s.get('GasGiant'):
            lines.append('A gas giant: you can skim fuel here.')
        if s.get('Hub'):
            lines.append('A hub: lanes run out of it in every direction.')
        out[s['Name']] = ('world', s['Name'], lines)
    for g in c.get('Groups', []):
        card = ('flag', g['Name'][0].upper() + g['Name'][1:], [g.get('Pitch', '')])
        out[g['Name']] = card
        if g.get('Short') and g['Short'] not in out:
            out[g['Short']] = card
    for b in trade.get('Bulk', []):
        out[b['Name']] = ('good', b['Name'], ['Bulk cargo, about %s a lot.' % _money(b['Base']), b.get('Note', '').capitalize() + '.'])
    for sp in trade.get('Specialty', []):
        where = ', '.join(sp.get('Source', []))
        sells = ', '.join(sorted({w for x in sp.get('SellsAt', []) for w in x.get('Where', [])}))
        lines = ['Specialty cargo, about %s to buy%s.' % (_money(sp.get('Buy', 0)), (' at ' + where) if where else '')]
        if sells:
            lines.append('Sells best at %s.' % sells)
        if sp.get('Risk') and sp['Risk'] != 'none':
            lines.append('Risk: %s.' % sp['Risk'])
        lines.append('A lot or two a visit at the source; buy and sell it on the exchange.')     # SF-16: traded now
        out[sp['Name']] = ('good', sp['Name'], lines)
    for skill, ab in c.get('Skills', {}).items():
        use = core.skill_use(skill)
        out[skill] = ('skill', skill, [use[:1].upper() + use[1:] + '.', 'Rolls with it add your %s (%s) modifier.' % (ABILITIES.get(ab, ab), ab),
                                       'Untrained, a check takes -3.'])
    for car in c.get('Careers', []):
        out[car['Name']] = ('career', car['Name'], [car.get('Pitch', ''), 'Skills: ' + ', '.join(car.get('Skills', [])[:6]) + '.'])
    for h in c.get('Homeworlds', []):
        out[h['Name']] = ('homeworld', h['Name'], [h.get('Pitch', ''), 'Starts you with: ' + ', '.join(h.get('Skills', [])) + '.'])
    for h in ships.get('Hulls', []):
        out[h['Name']] = ('hull', h['Name'],
                          ['A hull: %s.' % h.get('Role', 'a ship'), '%d tons, %d cargo lots, hull %d, %d turret%s.' % (h.get('Tons', 0), h.get('CargoLots', 0), h.get('HullPoints', 0),
                                                                              h.get('Hardpoints', 0), '' if h.get('Hardpoints') == 1 else 's'),
                           'New %s, used %s.' % (_money(h.get('PriceNew', 0)), _money(h.get('PriceUsed', 0)))])
    for r in rivals.get('Rivals', []):
        cap = r.get('Captain', {})
        lines = ['A rival captain: %s, %s.' % (cap.get('Career', ''), r.get('Style', ''))]
        if r.get('ShipName'):
            lines.append('Flies the %s.' % r['ShipName'])
        if r.get('Haunts'):
            lines.append('Haunts: %s.' % ', '.join(r['Haunts'][:4]))
        if r.get('Name'):
            out[r['Name']] = ('rival', r['Name'], lines)
    from . import gear as _gear
    for g in _gear.data().get('Gear', []):                            # SF-20: what a person carries
        if g['Id'] not in out:
            out[g['Id']] = ('gear', g['Id'], [g.get('Says', ''), '%s. %s new at an outfitter.' % (_gear.what(g)[0].upper() + _gear.what(g)[1:], _money(g['Price']))])
    for q in ships.get('Quirks', {}).get('Slots', []):                # SF-18: ship quirks
        if q.get('Name') and q['Name'] not in out and len(q['Name']) > 5:
            out[q['Name']] = ('quirk', q['Name'], [q.get('Text', ''), 'A ship quirk: ' + q.get('Effect', '')])
    paper = c.get('Paper', {})                                     # SF-9: the rules words, from the rules' own numbers
    kinds = c.get('Commissions', {}).get('Kind', {})
    rules_words = {
        'the paper': ['What you owe the Greyline Trust on your ship.', 'A payment of %s every %d days; miss one and the balance rises %d%%. The Trust\'s grace: a new captain\'s first three payments are half, and in them only a second miss in a row raises the balance.' % (
            _money(paper.get('Payment', 8000)), paper.get('Every', 28), paper.get('MissedRise', 5))],
        'the Long': ['The space between stars, where a ship falls from mark to mark.', 'Every fall is seven days aboard, if the plot is clean (Astrogation, DC 10).'],
        'span': ['One fall of a ship\'s drive: the systems one span away are on the chart.', 'Fuel is counted in spans; the tank holds four.'],
        'courier': ['A commission to carry a sealed lot somewhere, by a date.', 'Pays at the plain rate (x%s).' % kinds.get('courier', 1.0)],
        'escort': ['A commission to see another ship through.', 'Pays x%s; expect a fight.' % kinds.get('escort', 1.5)],
        'picket': ['A commission to hold a lane for a while.', 'Pays x%s; expect a fight.' % kinds.get('picket', 1.5)],
        'raid': ['A commission to hit somebody else\'s shipping.', 'Pays x%s; the fights are harder.' % kinds.get('raid', 2.0)],
        'Rating': ['Your unit rating, F to A: who will hire you and what a commission meets.', 'It rises a letter for every three commissions done; a broken one costs a letter.'],
        'Defence': ['What a shot at a ship must meet or beat: 10 plus the pilot and the ship\'s agility, more when evading.'],
        'soaks': ['A shield takes this much off every hit before the hull feels it.'],
    }
    for k, lines in rules_words.items():
        if k not in out:
            out[k] = ('rule', k[0].upper() + k[1:], lines)
    from . import talents as _talents
    for t in _talents.data().get('Talents', []):
        if t['Name'] not in out:
            tag = ('Tabletop-only Tier %d talent.' if t.get('TabletopOnly') else 'Tier %d talent.') % int(t['Tier'])
            out[t['Name']] = ('rule', t['Name'], [tag, t['Summary']])
    for mid, m in _talents.data().get('Milestones', {}).items():
        if m['Name'] not in out:
            out[m['Name']] = ('rule', m['Name'], ['Level %d milestone.' % int(m['Level']), m['Summary']])
    for d in _talents.data().get('Decrees', []):
        if d['Name'] not in out:
            out[d['Name']] = ('rule', d['Name'], ['Level 20 permanent charter.', d['Summary']])
    out['The paper'] = out['the paper']
    out.pop('', None)
    _CACHE.update({k: v for k, v in out.items() if len(k) >= 3})
    return _CACHE


def describe(name):
    return entries().get(name)


_PAT = []


def pattern():
    """One regex for every name, longest first, whole words only."""
    if not _PAT:
        names = sorted(entries(), key=len, reverse=True)
        _PAT.append(re.compile(r'(?<![\w-])(' + '|'.join(re.escape(n) for n in names) + r')(?![\w-])'))
    return _PAT[0]


SKIP = {'Admin', 'Melee', 'Pilot', 'Medic', 'Broker', 'Leadership', 'Tactics', 'Survival', 'Sensors', 'Deceive', 'Persuade', 'Computers',
        'Engineer', 'Mechanic', 'Streetwise', 'Gunnery', 'Astrogation', 'Zero-G', 'Gun Combat'}


def links(line):
    """[(start, end, name)] for the names in one printed line. A skill is linked only where it reads as a skill
    (capitalised mid-sentence or after '+N'); the rest always."""
    out = []
    for m in pattern().finditer(line):
        name = m.group(1)
        if name in SKIP and m.start() == 0:
            continue
        kind = entries()[name][0]
        if kind == 'flag' and re.match(r' [A-Z][a-z]', line[m.end():m.end() + 3]):   # 'the Charter Navy' is a career,
            continue                                                                   # not the Charter's card
        out.append((m.start(), m.end(), name))
    return out
