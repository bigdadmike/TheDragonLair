"""compass.py - the one line that says what the story is waiting for, and which way that is. The words are in tools/words4.py (Next).
It names only what somebody at this table has already said out loud."""
import math

from . import board as B
from .common import M

WINDS = ('east', 'northeast', 'north', 'northwest', 'west', 'southwest', 'south', 'southeast')


class Compass:
    def next_key(self):
        """(which line, the hex it points at on this board or None)."""
        st, f = self.state, self.flag
        spot = lambda name, of: next(([int(v) for v in k.split(',')] for k, n in M['Maps'][of]['Places'].items() if n == name), None)
        town = lambda name, of: next([int(v) for v in k.split(',')] for k, t in M['Maps'][of]['Towns'].items() if t == name)
        if st['Act'] == 1:
            if not f('toll-clear'):
                return ('toll' if f('contract') else 'contract', 'glass', M['Maps']['glass']['Toll'] if f('contract') else town('hollow', 'glass'))
            return ('gate' if f('contract-paid') or not f('contract') else 'gate-paid', 'glass', M['Maps']['glass']['End'])
        if st['Act'] == 2:
            if f('convoy-done'):
                return ('crack', 'salt', None)
            return ('convoy', 'salt', spot('the fuel canopy', 'salt')) if st.get('Deal') else (self.deal_key(), 'salt', None)
        if st['Act'] == 3:
            if f('pit-done'):
                return ('north', 'basin', town('garden', 'basin'))
            left = [M['Seams'][k] for k in self.open_seams() if k != 'relay']
            if left:
                return ('seams', 'basin', min((s['At'] for s in left), key=lambda h: B.hex_dist(tuple(h), tuple(st['Hex'])) if st['Map'] == 'basin' else 0))
            return ('pit', 'basin', M['Seams']['relay']['At'])
        if f('spire-done') or self.ending():
            return ('done', 'crown', None)
        if not f('fence-done'):
            return ('fence', 'crown', spot('the outer fence', 'crown'))
        return ('console' if f('hall-left') else 'spire', 'crown', spot('the Ash Crown', 'crown'))

    def deal_key(self):
        """Both sides want the core, and neither is named here before one of them has told you so (hand play on the story table, 0.4.6)."""
        a, b = self.flag('heard-clean'), self.flag('heard-salt')
        return 'deal' if a and b else 'deal-clean' if a else 'deal-salt' if b else 'word'

    def way_to(self, h):
        """'3 hexes northwest', from where the crew stands."""
        at = self.state['Hex']
        n = B.hex_dist(tuple(at), tuple(h))
        if not n:
            return ''
        x, y = (h[0] - at[0]) * .866, (at[1] + .5 * (at[0] % 2)) - (h[1] + .5 * (h[0] % 2))
        return '%d hex%s %s' % (n, '' if n == 1 else 'es', WINDS[round(math.atan2(y, x) / (math.pi / 4)) % 8])

    def next_line(self):
        key, of, h = self.next_key()
        t = M['Next'].get(key, '')
        if not t:
            return ''
        if h and self.state['Map'] == of and self.state['Mode'] == 'travel':
            way = self.way_to(h)
            near = next((x['Name'] for x in M['Seams'].values() if x['At'] == list(h)), '') if key == 'seams' else ''       # one of several: say which
            t += '' if not way else ' ' + (M['Next']['Near'] % (near[0].upper() + near[1:], way) if near else M['Next']['Way'] % (way[0].upper() + way[1:]))
        elif self.state['Map'] != of and self.state['Mode'] == 'travel':
            t += ' ' + M['Next']['Off'] % M['Maps'][of]['Name']
        return t + self.job_way() + self.tap_way()

    def tap_way(self):
        """With less than a day's water in the packs: the nearest place you know that sells it (hand play on the story table, 0.4.5). Every town does."""
        st = self.state
        n, w = len([c for c in self.living() if c['Origin'] != 'machine']), self.water()
        towns = [([int(v) for v in k.split(',')], t) for k, t in M['Maps'][st['Map']]['Towns'].items() if [int(v) for v in k.split(',')] in st['Known']]
        if st['Mode'] == 'hub' and w < n:
            return '\n' + M['Next']['WaterHub']
        if st['Mode'] != 'travel' or w >= n or not towns:
            return ''
        h, t = min(towns, key=lambda x: B.hex_dist(tuple(x[0]), tuple(st['Hex'])))
        way = self.way_to(h)
        return '\n' + M['Next']['Water'] % (M['Towns'][t]['Name'], way or M['Next']['Here'])

    def job_way(self):
        """The job you took, on the board it is on: 'Job: the glass shelf, 7 hexes southeast.' It is often still in the fog."""
        j = self.state['Job']
        if self.state['Mode'] != 'travel' or not j or j.get('Ready') or j['Map'] != self.state['Map']:
            return ''
        way = self.way_to([int(v) for v in j['At'].split(',')])
        return '\n' + M['Next']['Job'] % (self.place_name(j['At']), way) if way else ''
