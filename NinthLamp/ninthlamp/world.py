"""world.py - walking the chapter: the map, the light, the dark, the people and the scenes (Doc, NL 0.1, owner 12-02 09:24:
"the fantasy one done in Ultima Old Skool style"; Python + pygame, 09:29). No pygame here: the window is view/play.py.

The map is Dexter's (data/story/ch01-map.json, MAP-FORMAT-ch01.md), the scenes Shakespeare's (ch01-the-ninth-lamp.md,
read by script.py), the talk Shakespeare's (ch01-talk.json), the rules of the light and the dark Gandor's (K6).
One World holds everything a save needs; step() and the rest return lines to show (the window shows them, the tests
read them).

NOT IN THIS BUILD: fights on the road (the dark's shapes as tokens); building your own heroes (the ready party plays);
burning a memory to reroll (K5 3); stances.
"""
import json
import math
import os
import re

from . import fight as fight_mod, journal as journal_mod, party, rng, rules, script

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
STORY = os.path.join(ROOT, 'data', 'story')
DIRS = {'N': (0, -1), 'S': (0, 1), 'E': (1, 0), 'W': (-1, 0)}
DARK_GAP = 3        # Dexter 12-02 10:03: the dark sends no more than one a mile (3 steps). STANDS (Gandor K9 5, 12-07)


def _load(name):
    with open(os.path.join(STORY, name), encoding='utf-8') as h:
        return h.read()


class World(object):
    def __init__(self, chapter='ch01', seed=None, heroes=None, style='thick', own_dice=False):
        self.chapter = chapter
        self.data = json.loads(_load('%s-map.json' % chapter))
        self.scenes = script.parse(_load('%s-the-ninth-lamp.md' % chapter), chapter)
        self.talk_data = json.loads(_load('%s-talk.json' % chapter)).get('People', {})
        try:                                                    # NL-03 (Gandor 18:19 s4): which checks write a Life line, Shakespeare's words
            self.life_checks = json.loads(_load('life-lines-%s.json' % chapter)).get('Checks', {})
        except (IOError, OSError, ValueError):
            self.life_checks = {}
        self._add_lamp_house()                                  # NL 0.4.0 (Gandor K10, Dexter's rooms, Shakespeare's scenes)
        rng.init(seed if seed is not None else 1202)
        self.party = heroes or party.ready_party(1)            # NL 0.3.0: the four the player made, or the ready party
        for h in self.party:                                   # NL 0.5.0: each hero's life so far (the person, not the story)
            h.setdefault('Life', ['%s %s %s. Set out on the King\'s Road from the sea.' % ('An' if h['Species'][:1] in 'AEIOU' else 'A', h['Species'], h['Class'])])
        self.style, self.own_dice = style, bool(own_dice)
        rules.STYLE = style
        self.journal = journal_mod.Journal()
        for h in self.party:
            party.write_threads(self.journal, h)
            if h.get('Memory'):
                self.journal.add(h['Name'], h['Memory'])                     # Gandor 10:37: one small memory each
        st = self.data['Start']
        self.map_id, self.x, self.y, self.facing = st['Map'], st['At'][0], st['At'][1], st.get('Facing', 'S')
        self.flags, self.played, self.items = ['seen=%s' % self.map_id], [], []          # where they start is not a place first seen
        self.steps, self.since_send, self.sends, self.dark_on = 0, 99, 0, False
        self.scene = None             # {'Id', 'Stage': 'pick'|'fight'|'choose'|'after', 'Said': [lines]}
        self.fight = None
        self.talking = None           # person id
        self.last_journal = ''
        self.over = False
        self.log = []
        self._light_cache = {}
        self._fire_here(start=True)

    # ------------------------------------------------------------------ the map
    # ------------------------------------------------------------------ NL 0.4.0: the lamp house (K10)
    HOUSE_DOOR = (14, 4)             # Aldersford: the house at the green's north-east corner; its door faces north
    HOUSE_SPOTS = [                  # (map, spot, scene, only if): walking up to the thing opens its scene
        ('lamphouse-watch', 'day-book', 's09a', None), ('lamphouse-wick', 'lamp-oil', 's09b', None),
        ('lamphouse-wick', 'trapdoor', 's09b', None), ('lamphouse-loft', 'bed', 's09c', None),
        ('lamphouse-cellar', 'the man in the cellar', 's09d', 'man')]
    BELLAMY = ('Mother Bellamy: "That house by the lamp has been shut since before I was born. This morning the door was '
               'standing open. Nobody here opened it. Nobody here would."')

    def _add_lamp_house(self):
        """Dexter's four rooms (a picture each, Rows the walk mask) join the chapter's maps; Shakespeare's four scenes
        join its scenes; one door is cut in Aldersford. If the files are not there, the chapter plays as written."""
        self.house = False
        try:
            maps = json.loads(_load('lamp-house-maps.json'))['Maps']
            self.scenes.update(script.parse(_load('%s-the-lamp-house.md' % self.chapter), self.chapter))
        except Exception:
            return
        for mid, m in maps.items():
            m = dict(m)
            m['Doors'] = [dict(d, To=('aldersford' if d['Goes'] == 'aldersford' else d['Goes']),
                               ArriveAt=(d.get('ArriveAt') or [self.HOUSE_DOOR[0], self.HOUSE_DOOR[1] - 1])) for d in m.pop('Places', [])]
            m.pop('Dark', None)                                   # K10: no great light inside; the dark does not send in a house
            m['EdgeNote'] = 'A wall.'
            self.data['Maps'][mid] = m
        ald = self.data['Maps']['aldersford']
        x, y = self.HOUSE_DOOR
        row = ald['Rows'][y]
        ald['Rows'][y] = row[:x] + '/' + row[x + 1:]
        ald.setdefault('Doors', []).append({'Name': 'the lamp house door', 'At': [x, y], 'To': 'lamphouse-watch', 'ArriveAt': [9, 11],
                                            'If': 'scene:%s:s09' % self.chapter, 'Else': 'The lamp house. Its door stands open on the dark. The great lamp first.'})
        self.house = True

    def door_at(self, x, y):
        for d in self.m().get('Doors', []):
            if list(d['At']) == [x, y]:
                return d
        return None

    def _spot_scene(self, px, py):
        """Walking up to one of the house's things (within a step of it, coming from further off) opens its scene."""
        for mid, spot, sc, need in self.HOUSE_SPOTS:
            if mid != self.map_id:
                continue
            sx, sy = self.m()['Spots'][spot]
            near = max(abs(self.x - sx), abs(self.y - sy)) <= 1
            was = max(abs(px - sx), abs(py - sy)) <= 1
            if near and not was:
                if need == 'man' and ('watch-kept' in self.flags or 'watch-relieved' in self.flags or 'cellar-fought' in self.flags):
                    return ['An upturned jar. It is only a jar.']
                if spot == 'bed' and 'hand-lamp' in self.items and 'boy-found' not in self.flags:
                    self.flags.append('boy-found')            # K10: no check if the hand-lamp's bearer walks to the bed
                    self.scene_start('%s:%s' % (self.chapter, sc))
                    return ['The hand-lamp finds him before you do. Under the bed, two eyes.']
                return self.scene_start('%s:%s' % (self.chapter, sc))
        return []

    def visible(self):
        """The indices of the scene's replies that are offered now (NL 0.4.0): "(With FLAG x)" needs the flag,
        "(Once found)" needs the boy found, and a thing done once is not offered twice."""
        if not self.scene:
            return []
        if self.scene.get('Oil'):
            return [0, 1]
        sid, out = self.scene['Id'], []
        for i, r in enumerate(self.scenes[sid]['Replies']):
            t = r['Text']
            m = re.match(r'\(With FLAG ([a-z-]+)\)', t)
            if m and m.group(1) not in self.flags:
                continue
            if sid.endswith('s09b'):
                if t.startswith('Take the filling can') and 'lamp-oil' in self.items + self.flags:
                    continue
                if 'trapdoor-open' in self.flags and ('knot' in t or t.startswith(('Break the bolt', 'Cut the cord'))):
                    continue
            if sid.endswith('s09c'):
                done = 'boy-brought-out' in self.flags or 'boy-stayed' in self.flags
                if t.startswith('(Once found)') and ('boy-found' not in self.flags or done):
                    continue
                if t.startswith('Search') and 'boy-found' in self.flags:
                    continue
            out.append(i)
        return out

    def m(self, map_id=None):
        return self.data['Maps'][map_id or self.map_id]

    def size(self, map_id=None):
        rows = self.m(map_id)['Rows']
        return len(rows[0]), len(rows)

    def ch(self, x, y, map_id=None):
        rows = self.m(map_id)['Rows']
        if 0 <= y < len(rows) and 0 <= x < len(rows[y]):
            return rows[y][x]
        return None

    def legend(self, c):
        return self.data['Legend'].get(c, {'Name': '?', 'Walk': False, 'Tile': 'grass'})

    def cond(self, c):
        """An If: 'flag:<name>' or 'scene:<id>' (that scene has played); empty is true."""
        if not c:
            return True
        kind, _, what = c.partition(':')
        if kind == 'flag':
            return what in self.flags
        if kind == 'scene':
            return what in self.played
        return False

    # ------------------------------------------------------------------ the light (K6 2.2)
    def lamp_lit(self, lamp):
        return bool(lamp.get('Lit')) or (lamp.get('LitBy') and self.cond(lamp['LitBy']))

    def lit_set(self, map_id=None):
        """Every lit tile on a map, as a set of (x, y)."""
        map_id = map_id or self.map_id
        key = (map_id, tuple(sorted(self.flags)), 'hand-lamp' in self.items, self.x, self.y)
        if key in self._light_cache:
            return self._light_cache[key]
        m, (w, h) = self.m(map_id), self.size(map_id)
        lit = set()
        lamps = {l['Id']: l for l in m.get('Lamps', [])}
        for l in m.get('Lamps', []):
            if not self.lamp_lit(l):
                continue
            if l.get('LightsWholeMap'):
                lit.update((x, y) for x in range(w) for y in range(h))
                continue
            r = int(l.get('ReachTiles', 0))
            lx, ly = l['At']
            lit.update((x, y) for x in range(max(0, lx - r), min(w, lx + r + 1)) for y in range(max(0, ly - r), min(h, ly + r + 1))
                       if math.hypot(x - lx, y - ly) <= r)
        pt = int(self.data['Light'].get('PostTiles', 2))
        for p in m.get('Posts', []):
            if p.get('Of') in lamps and self.lamp_lit(lamps[p['Of']]):
                px, py = p['At']
                lit.update((x, y) for x in range(px - pt, px + pt + 1) for y in range(py - pt, py + pt + 1))
        if 'hand-lamp' in self.items and map_id == self.map_id:
            lt = int(self.data['Light'].get('HandLampTiles', 1))
            lit.update((x, y) for x in range(self.x - lt, self.x + lt + 1) for y in range(self.y - lt, self.y + lt + 1))
        self._light_cache = {key: lit}
        return lit

    def is_lit(self, x=None, y=None):
        return ((self.x if x is None else x), (self.y if y is None else y)) in self.lit_set()

    def _post_lit(self, x, y):
        m = self.m()
        lamps = {l['Id']: l for l in m.get('Lamps', [])}
        pt = int(self.data['Light'].get('PostTiles', 2))
        return any(p.get('Of') in lamps and self.lamp_lit(lamps[p['Of']]) and abs(x - p['At'][0]) <= pt and abs(y - p['At'][1]) <= pt
                   for p in m.get('Posts', []))

    def lamp_light(self, x, y):
        """Lit by a lamp (not only by the hand-lamp): the road's own light."""
        m = self.m()
        for l in m.get('Lamps', []):
            if self.lamp_lit(l) and (l.get('LightsWholeMap') or math.hypot(x - l['At'][0], y - l['At'][1]) <= int(l.get('ReachTiles', 0))):
                return True
        return False

    # ------------------------------------------------------------------ people
    def people(self):
        """Who is standing on this map now: [(person dict, (x, y))]."""
        return [(p, tuple(p['At'])) for p in self.m().get('People', []) if self.cond(p.get('If'))]

    def person_at(self, x, y):
        return next((p for p, at in self.people() if at == (x, y)), None)

    def next_to(self):
        """A person on or beside the party's tile (Ultima: talk to who is next to you)."""
        for p, (px, py) in self.people():
            if abs(px - self.x) <= 1 and abs(py - self.y) <= 1:
                return p
        return None

    # ------------------------------------------------------------------ walking
    def place_at(self, x, y):
        for p in self.m().get('Places', []):
            (x0, y0), (x1, y1) = p['Area']
            if x0 <= x <= x1 and y0 <= y <= y1:
                return p
        return None

    def gate_at(self, x, y):
        for g in self.m().get('Gates', []):
            if [x, y] in g['Tiles'] and not self.cond(g.get('Unless')):
                return g
        return None

    def can_stand(self, x, y):
        """A tile the party can step onto and stay on this map: in the map, walkable, no gate, nobody there, not a way in."""
        w, h = self.size()
        if not (0 <= x < w and 0 <= y < h) or self.gate_at(x, y) or self.person_at(x, y):
            return False
        leg = self.legend(self.ch(x, y))
        return bool(leg.get('Walk')) and not (leg.get('Enter') and self.place_at(x, y)) and not self.door_at(x, y)

    def scene_ground(self, x, y):
        """True when stepping onto (x, y) would open a scene: an Area trigger that has not played and whose If holds,
        or a tile within a step of one of the lamp house's things (the day-book, the oil, the trapdoor, the bed, the man)."""
        for t in self.m().get('Triggers', []):
            if t.get('Area') and not (t.get('Once', True) and t['Scene'] in self.played) and self.cond(t.get('If')):
                (x0, y0), (x1, y1) = t['Area']
                if x0 <= x <= x1 and y0 <= y <= y1:
                    return True
        for mid, spot, _sc, _need in (self.HOUSE_SPOTS if self.m().get('Spots') else ()):      # beside a thing of the lamp house: its scene opens
            if mid == self.map_id and spot in self.m()['Spots']:
                sx, sy = self.m()['Spots'][spot]
                if max(abs(x - sx), abs(y - sy)) <= 1:
                    return True
        return False

    def path_to(self, tx, ty):
        """Click to move (owner 12-07 15:29, the painted-map feel; NetRunner): the steps, as 'N'/'S'/'E'/'W', of the
        shortest walk from the party to (tx, ty). A way in (a town on the road, a door) may be the LAST step, never a
        step on the way, so a walk never enters a place the player did not click. A click on a person, or on a tile
        nobody can stand on, walks to the nearest tile beside it. [] when there is no way, or she is already there.
        The walk is the same steps the arrow keys would make: scenes, touches and the dark fire on each one."""
        if self.talking or self.scene or self.over:
            return []
        w, h = self.size()
        if not (0 <= tx < w and 0 <= ty < h):
            return []
        start = (self.x, self.y)
        leg = self.legend(self.ch(tx, ty))
        door = bool(leg.get('Walk')) and bool((leg.get('Enter') and self.place_at(tx, ty)) or self.door_at(tx, ty)) and not self.gate_at(tx, ty) and not self.person_at(tx, ty)
        if self.can_stand(tx, ty):
            goals = {(tx, ty)}
        else:
            goals = {(tx + dx, ty + dy) for dx, dy in DIRS.values() if self.can_stand(tx + dx, ty + dy) or (tx + dx, ty + dy) == start}
        if not goals or (start in goals and not door):
            return []
        # NL 0.4.1 (NetRunner, mouse play in the lamp house): a walk does not cross ground that would open a scene (the
        # ring on the green), unless the click is on that ground or there is no other way. First try keeps off it.
        keep_off = bool(self.door_at(tx, ty)) or not self.scene_ground(tx, ty)       # a door is left by, not stood on
        found = None
        for off in ((True, False) if keep_off else (False,)):
            ok = (lambda x, y: self.can_stand(x, y) and not self.scene_ground(x, y)) if off else self.can_stand
            came, todo, found = {start: None}, [start], None
            while todo and found is None:
                nxt = []
                for at in todo:
                    if at in goals and (at == start or ok(*at)):
                        found = at
                        break
                    for d in ('N', 'E', 'S', 'W'):
                        to = (at[0] + DIRS[d][0], at[1] + DIRS[d][1])
                        if to not in came and ok(*to):
                            came[to] = (at, d)
                            nxt.append(to)
                todo = nxt
            if found is not None:
                break
        if found is None:
            return []
        steps = []
        while came[found] is not None:
            found, d = came[found][0], came[found][1]
            steps.append(d)
        steps.reverse()
        if door:                                     # the last step is onto the way in
            end = start
            for d in steps:
                end = (end[0] + DIRS[d][0], end[1] + DIRS[d][1])
            steps.append(next(d for d, (dx, dy) in DIRS.items() if (end[0] + dx, end[1] + dy) == (tx, ty)))
        return steps

    def step(self, d):
        """One step N, S, E or W. Returns the lines to show."""
        if self.talking:
            return ['(You are talking. Type a word and press Enter, or BYE.)']
        if self.scene or self.over:
            return []
        self.facing = d
        dx, dy = DIRS[d]
        nx, ny = self.x + dx, self.y + dy
        w, h = self.size()
        m = self.m()
        out = []
        if not (0 <= nx < w and 0 <= ny < h):
            return self._leave(d, nx, ny)
        g = self.gate_at(nx, ny)
        if g:
            return [g['Says']]
        c = self.ch(nx, ny)
        leg = self.legend(c)
        who = self.person_at(nx, ny)
        if who:
            return self.talk_start(who)
        if not leg.get('Walk'):
            return ['Blocked: %s.' % leg.get('Name', 'something')]
        dr = self.door_at(nx, ny)                                # NL 0.4.0: a door or stair of the lamp house
        if dr:
            if not self.cond(dr.get('If')):
                return [dr.get('Else') or ('The trapdoor is bolted, and the bolt is tied down with grey cord.' if 'ladder' in dr.get('Name', '') else 'Not yet.')]
            self.map_id, (self.x, self.y) = dr['To'], dr['ArriveAt']
            self._light_cache = {}
            self.steps += 1
            return ['%s.' % (self.m()['Name'][0].upper() + self.m()['Name'][1:])] + (self._spot_scene(-9, -9) or [])
        px, py = self.x, self.y
        self.x, self.y = nx, ny
        self.steps += 1
        self.since_send += 1
        if self.m().get('Spots'):
            got = self._spot_scene(px, py)
            if got or self.scene:
                return out + got
        pl = self.place_at(nx, ny) if leg.get('Enter') else None
        if pl:
            return out + self._enter(pl)
        for t in m.get('Touches', []):
            if tuple(t['At']) == (nx, ny) and t.get('Says') and self.cond(t.get('If')):
                out.append(t['Says'])
        out += self._fire_here()
        if not self.scene:
            out += self._dark_step()
        return out

    def _leave(self, d, nx, ny):
        m = self.m()
        if m.get('Exit') != 'edge':
            return [m.get('EdgeNote', 'The road goes on, but not tonight.')]
        for e in m.get('ExitsBy', []):
            on = (e['Edge'] == d) and ((e.get('Row') is None or e['Row'] == self.y) and (e.get('Col') is None or e['Col'] == self.x))
            if on:
                if not self.cond(e.get('If')):
                    return [e.get('Else', 'Not tonight.')]
                return self._go(e['To'])
        return self._go(m['ExitTo'])

    def _go(self, to):
        self.map_id, (self.x, self.y) = to['Map'], to['At']
        self.facing = to.get('Facing', self.facing)
        self._light_cache = {}
        self._first_seen()
        return ['%s.' % self.m()['Name']] + self._fire_here()

    def _enter(self, place):
        if not place.get('Goes'):
            return [place.get('Says') or place['Name'].capitalize() + '.']
        target = place['Goes']
        self.map_id = target
        self.x, self.y = place.get('ArriveAt', self.data['Maps'][target].get('ArriveAt', [0, 0]))
        self._light_cache = {}
        self._first_seen()
        out = ['%s.' % self.m()['Name']]
        out += self._fire_here(place=place['Id'])
        return out

    def _dark_step(self):
        """K6 2.1: on an unlit tile the dark may send one, 1 in N a step; Dexter's limit, none within a mile of the last."""
        dk = self.m().get('Dark')
        if not dk or self.lamp_light(self.x, self.y) or self._post_lit(self.x, self.y) or not self.dark_on and self.map_id != 'overworld':
            return []                         # Dexter 10:19: the hand-lamp lights you, it does not keep the dark from sending
        if self.since_send < (2 if self.style == 'master' else DARK_GAP):       # K9 3: Master, a gap of 2
            return []
        if rng.randint(1, max(2, int(dk.get('SendsOneIn', 8)) - (2 if self.style == 'master' else 0))) != 1:    # NL 0.3.0: Master, the dark sends more often
            return []
        self.since_send = 0
        self.sends += 1
        return ['The dark sends one: a shape at the edge of the hand-lamp\'s light, keeping pace. It does not come closer, '
                'and after a while it falls behind.']

    # ------------------------------------------------------------------ scenes
    def _fire_here(self, start=False, place=None):
        """A Trigger on this map: Start (the chapter opens), Area (stepping into it) or Place (walking into a town)."""
        maps = [self.m()]
        if place:
            maps.append(self.data['Maps']['overworld'])
        for m in maps:
            for t in m.get('Triggers', []):
                sid = t['Scene']
                if t.get('Once', True) and sid in self.played:
                    continue
                if not self.cond(t.get('If')):
                    continue
                hit = False
                if start and t.get('Start'):
                    hit = True
                elif place and t.get('Place') == place:
                    hit = True
                elif t.get('Area') and m is self.m():
                    (x0, y0), (x1, y1) = t['Area']
                    hit = x0 <= self.x <= x1 and y0 <= self.y <= y1
                if hit:
                    return self.scene_start(sid)
        return []

    def triggered(self):
        """Scene ids that are reached by walking (they play where they are on the map, not straight after another)."""
        out = set()
        for m in self.data['Maps'].values():
            for t in m.get('Triggers', []):
                if t.get('Area') or t.get('Place'):
                    out.add(t['Scene'])
        return out

    def scene_start(self, sid):
        if sid not in self.scenes:
            return []
        self.scene = {'Id': sid, 'Stage': 'pick', 'Said': []}
        out = []
        if sid not in self.played:
            self.played.append(sid)
            out = self._effects(self.scenes[sid].get('OnOpen', []))          # NL 0.4.0: "Do:" under the narration, once
        return out

    def scene_text(self):
        s = self.scenes[self.scene['Id']]
        extra = []
        if self.scene['Id'].endswith(':s12') and 'boy-stayed' in self.flags:
            extra = ['When the great lamp takes, the light goes in at the round window of the lamp house, and a moment later the door '
                     'bangs open and a small wet boy runs out onto the green, stops in the middle of it with everyone looking, and shouts '
                     'his own name, and it is his, and he keeps it.']
        if self.scene['Id'].endswith(':s11') and 'boy-brought-out' in self.flags:
            extra = ['Mother Bellamy has him wrapped in her shawl. He is watching the lamp. His lips are moving. He is practising.']
        return [self.words(p) for p in s['Text']] + extra

    def replies(self):
        """The replies, with {hero} named as the one who would step forward (the best at the reply's check)."""
        if not self.scene or self.scene['Stage'] != 'pick':
            return []
        if self.scene.get('Oil'):                     # K10 s6: the oil is asked for (Shakespeare's words)
            return ['Pour it.', 'Keep it.']
        out = []
        rs = self.scenes[self.scene['Id']]['Replies']
        for r in [rs[i] for i in self.visible()]:
            ck = script.outcome(r['Leads'])['Check']
            who = self.best(ck['Skill'])[0]['Name'] if ck else self.party[0]['Name']
            text = self.words(r['Text']).replace(self.party[0]['Name'] + ',', who + ',', 1) if '{hero}' in r['Text'] else self.words(r['Text'])
            text = re.sub(r'^\((With FLAG [a-z-]+|Once found)\)\s*', '', text)
            if ck and self.tried(self.scene['Id'], rs.index(r)):
                text += '  [%s has tried]' % self.tried(self.scene['Id'], rs.index(r))
            elif ck:                                   # Gandor 10:37: the dice are shown before the choice
                h, parts = self.best(ck['Skill'])
                need = ck['Dc'] - sum(a for a, _ in parts)
                pct = max(5, min(95, (21 - need) * 5))
                text += '  [%s, %s DC %d, %d%%]' % (h['Name'], ck['Skill'], ck['Dc'], pct)
            out.append(text)
        return out

    def words(self, text):
        """{hero}, {hero:lighter} and {party} filled in."""
        best = self.scene.get('Hero') if self.scene else None
        text = text.replace('{hero:lighter}', self.lighter()['Name'])
        text = text.replace('{hero}', best or self.party[0]['Name'])
        return text.replace('{party}', ', '.join(h['Name'] for h in self.party[:-1]) + ' and ' + self.party[-1]['Name'])

    LIFE_FLAGS = {'watch-kept': 'Sat a watch in the dark with a man three hundred years late for his own.',
                  'boy-brought-out': 'Took a boy by the hand out of the lamp house. He would not say his name.',
                  'boy-stayed': 'Told a boy to stay hidden until it was light. He did.'}       # Shakespeare, life-lines.md

    def _first_seen(self):
        """s4: a place first seen goes in every hero's life, once."""
        if 'seen=%s' % self.map_id in self.flags:
            return
        self.flags.append('seen=%s' % self.map_id)
        nm = self.m()['Name']
        for h in self.party:
            self.life(h['Name'], 'First saw %s.' % nm)

    def life(self, name, text):
        """One line in a hero's life so far (NL 0.5.0). The journal is the story; this is the person."""
        h = next((x for x in self.party if x['Name'] == name), None)
        if h is not None:
            h.setdefault('Life', []).append(text)

    def _start_fight(self, o, fewer, out, pour):
        """Set the board for the fight o names (the cellar, or the green). pour: the lamp-oil goes in for this one fight."""
        out = list(out)
        if pour and 'lamp-oil' in self.items:
            self.items.remove('lamp-oil')
            self.flags.append('lamp-oil')                           # spent: one fight
        oil = pour
        bearer = next((h['Name'] for h in self.party if h.get('Stance') == 'bear the light'), self.party[-1]['Name'])
        if o['Fight'] == 'lamp-house-cellar':             # NL 0.4.0 (K10): one owed dead, five by five, no great lamp
            rows = ['PP...', 'PP...', '.....', '.....', '...E.']    # the ladder's corner, and him on his jar
            self.fight = fight_mod.Fight(self.party, rows, bearer=bearer if 'hand-lamp' in self.items else '', foes=['the man in the cellar'],
                                         oil=oil, foe_first=(o.get('FightOn') == 'fail'))
            self.scene['AfterFight'] = ['FLAG cellar-fought']
        else:                                             # NL 0.2: the grid fight on the green
            fid = 'aldersford-green' if o['Fight'] == 'same' else o['Fight']
            rows = fight_mod.parse_rows(_load('%s-the-ninth-lamp.md' % self.chapter), fid)
            self.fight = fight_mod.Fight(self.party, rows, first='fight-first-turn' in self.flags, fewer=fewer,
                                         bearer=bearer if 'hand-lamp' in self.items else '', oil=oil,
                                         fourth=not ('watch-kept' in self.flags or 'watch-relieved' in self.flags or 'cellar-fought' in self.flags))
        self.scene['Stage'] = 'fight'
        out += self.fight._drain()
        self.scene['Said'] = out
        return out

    def tried(self, sid, i):
        """Who has already taken the check on reply i of scene sid (K10 s6: one try), or None."""
        return self.flags_value('tried=%s#%d' % (sid, i))

    def lighter(self):
        return next((h for h in self.party if h['Name'] == self.flags_value('lighter')), self.party[-1])

    def flags_value(self, key):
        return next((f.split('=', 1)[1] for f in self.flags if f.startswith(key + '=')), None)

    def best(self, skill):
        """The hero best at a skill, and the parts of the roll (5.2)."""
        if ' or ' in skill:                                      # K10: the game picks the better hero at either
            return max((self.best(k.strip()) for k in skill.split(' or ')), key=lambda hp: sum(a for a, _ in hp[1]))
        if skill not in rules.SKILLS:
            return self.party[0], [(0, skill)]
        h = max(self.party, key=lambda x: sum(a for a, _ in rules.skill_parts(x, skill)))
        return h, rules.skill_parts(h, skill)

    def reply_check(self, i):
        """The check reply i would roll (or None): for asking the player for their own die first (NL 0.3.0)."""
        if not self.scene or self.scene['Stage'] != 'pick' or self.scene.get('Oil'):
            return None
        rs = self.scenes[self.scene['Id']]['Replies']
        vis = self.visible()
        if not 0 <= i < len(vis):
            return None
        i = vis[i]
        ck = script.outcome(rs[i]['Leads'])['Check']
        if not ck or self.tried(self.scene['Id'], i):
            return None
        h, parts = self.best(ck['Skill'])
        return {'Hero': h['Name'], 'Skill': ck['Skill'], 'Dc': ck['Dc'], 'Parts': parts}

    def pick(self, i):
        """The player picks reply i (0-based). Returns the lines it leads to."""
        if not self.scene or self.scene['Stage'] != 'pick':
            return []
        if self.scene.get('Oil'):
            if i not in (0, 1):
                return []
            ask = self.scene.pop('Oil')
            return [('The oil goes into the hand-lamp. It throws twice its light.' if i == 0 else 'The can stays stoppered. Another time.')] + \
                self._start_fight(ask['o'], ask['fewer'], [], pour=(i == 0))
        rs = self.scenes[self.scene['Id']]['Replies']
        vis = self.visible()
        if not 0 <= i < len(vis):
            return []
        r = rs[vis[i]]
        sid0 = self.scene['Id']
        tried = self.tried(sid0, vis[i])
        if tried:                                    # K10 s6 (Shakespeare's line): the reply stays, the roll does not
            self.scene['Stage'] = 'after'
            self.scene['Said'] = ['%s has already looked. There is nothing more to find by looking again.' % tried]
            self.scene['Next'] = None
            return list(self.scene['Said'])
        hero = re.search(r'\{hero\}', r['Text'])
        o = script.outcome(r['Leads'])
        out = []
        if o['Check']:
            ck = o['Check']
            h, parts = self.best(ck['Skill'])
            self.scene['Hero'] = h['Name']
            roll = rules.d20()                       # NL 0.3.0: your own die if you chose to roll it
            total = roll + sum(a for a, _ in parts)
            ok = total >= ck['Dc']
            if sid0.endswith('s09c') and r['Text'].startswith('Search'):
                if ok:
                    self.flags.append('boy-found')
                elif not ck['Failure']:
                    ck = dict(ck, Failure='Dust, a chest, a bed made tight enough to bounce a coin on. Nothing moves. Nothing breathes, that you can hear.')   # Shakespeare, NL-03
            bits = ' '.join('%+d %s' % (a, w) for a, w in parts)
            used = ck['Skill']
            if ' or ' in used:                       # K10 s6: a roll that offers two skills names the one used
                used = max((k.strip() for k in used.split(' or ')), key=lambda k: sum(a for a, _ in self.best(k)[1]))
            out.append('[ROLL] %s, %s: d20 %d %s = %d vs DC %d. %s' % (h['Name'], used, roll, bits, total, ck['Dc'], 'SUCCESS' if ok else 'FAILED'))
            what = re.sub(r'^\((With FLAG [a-z-]+|Once found)\)\s*', '', self.words(r['Text'])).rstrip('.')
            ruled = self.life_checks.get(sid0)
            if ruled is not None:                    # NL-03: a ruled scene writes only its Life pair; no pair, no line; no numbers
                pair = next((c['Life'] for c in ruled if c.get('Reply') == r['Text']), None)
                line = pair[0 if ok else 1] if pair else None
                if line:
                    self.life(h['Name'], self.words(line))
            elif sid0[-4:] in ('s09a', 's09b', 's09c', 's09d') or bool(ck['SuccessDo'] or ck['FailureDo'] or o['Fight']):
                self.life(h['Name'], ('%s: did it, by %s.' if ok else '%s: tried, and could not.') % (what[:70], used))   # a scene with no ruled lines yet: still no numbers
            if sid0[-4:] in ('s09a', 's09b', 's09c', 's09d'):        # K10 s6: one try a check in a place scene
                self.flags.append('tried=%s#%d=%s' % (sid0, vis[i], h['Name']))
            said = ck['Success'] if ok else ck['Failure']
            if said:
                out.append(self.words(said[0].upper() + said[1:]))
            out += self._effects(ck['SuccessDo'] if ok else ck['FailureDo'])
        elif hero:
            self.scene['Hero'] = self.party[0]['Name']
        if o['Say']:
            out.append(self.words(o['Say']))
        out += self._effects(o['Do'] + self.scenes[self.scene['Id']].get('AllDo', []))
        passed = bool(o['Check']) and bool(out) and 'SUCCESS' in out[0]
        if o.get('FightOn') == 'fail' and passed:
            o = dict(o, Fight=None)                                # he listened: no fight
            if 'watch-kept' in self.flags:                          # Gandor 18:19: way 2 passed is its own flag, watch-relieved
                self.flags.remove('watch-kept')
                self.flags.append('watch-relieved')
                for h in self.party:
                    if h.get('Life') and h['Life'][-1] == self.LIFE_FLAGS['watch-kept']:
                        h['Life'][-1] = 'Told a dead man his watch was over, and was believed.'
        house = sid0[-4:] in ('s09a', 's09b', 's09c', 's09d')
        if sid0.endswith('s09b') and o['Goto'] == '9d':
            if 'trapdoor-open' not in self.flags:
                self.flags.append('trapdoor-open')
            out.append('The trapdoor is open. A ladder goes down into the dark.')
            if o['Check'] and not passed:
                self.flags.append('he-speaks-first')
        if house and not o['Fight']:
            o = dict(o, Goto=None)                                 # in the house you walk from room to room
        fewer = bool(o['Check']) and o['Fight'] == 'same' and out and 'SUCCESS' in out[0]
        self.scene['Stage'] = 'choose' if self.scene.pop('Choose', False) else 'after'
        self.scene['Said'] = out
        self.scene['Next'] = 'end' if o['End'] else (script.sid_of(self.chapter, o['Goto']) if o['Goto'] else (
            '%s:s11' % self.chapter if o['Fight'] and not house else None))
        if o['Fight']:
            if 'lamp-oil' in self.items:                 # K10 s6: the game asks before a fight while she carries the oil
                self.scene['Stage'] = 'pick'
                self.scene['Oil'] = {'o': {k: v for k, v in o.items() if k in ('Fight', 'FightOn', 'Check')}, 'fewer': fewer, 'Said': list(out)}
                out.append('Pour the oil now? It will make the hand-lamp throw twice its light, for this one fight.')
                self.scene['Said'] = out
                return out
            return self._start_fight(o, fewer, out, pour=False)
        return out

    # ------------------------------------------------------------------ the grid fight
    def auto(self, plan='lamp'):
        """A hero's turn played by the bot (tests, --shots): 'lamp' walks the hero toward the lamp and lights it when
        next to it; 'fight' attacks whatever is in reach and closes in otherwise. Returns lines."""
        f = self.fight
        if not f or not f.hero_turn():
            return []
        out = []
        t = f.tok(f.current())
        if plan == 'lamp' and getattr(f, 'speaking', None):
            plan = 'fight'                                   # one speaks; the rest keep the owed dead off
        if not f.lamp:
            plan = 'fight'                                   # the cellar: nothing to light (K10)
        goal = f.lamp or (t['X'], t['Y'])
        if plan == 'fight' and f.standing('foe'):
            e = min(f.standing('foe'), key=lambda k: fight_mod.board_mod.Board.distance((t['X'], t['Y']), (f.tok(k)['X'], f.tok(k)['Y'])))
            goal = (f.tok(e)['X'], f.tok(e)['Y'])
        for _ in range(fight_mod.SPEED):
            if (plan == 'lamp' and f.can_light()) or (plan == 'fight' and f.targets()):
                break
            best = None
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    nx, ny = t['X'] + dx, t['Y'] + dy
                    if (dx or dy) and f.walkable(nx, ny) and not f.b.at(nx, ny):
                        d = fight_mod.board_mod.Board.distance((nx, ny), goal)
                        if best is None or d < best[0]:
                            best = (d, dx, dy)
            if not best or f.step(best[1], best[2]):
                break
        if plan == 'lamp' and f.can_light():
            return out + self.fight_do('light')
        if f.targets():
            return out + self.fight_do('attack')
        return out + self.fight_do('end')

    def fight_do(self, what, *args):
        """'step' dx dy, 'attack' [target], 'light', 'end'. Returns lines; when the fight is over, its end."""
        f = getattr(self, 'fight', None)
        if not f or f.over:
            return []
        out = {'step': f.step, 'attack': f.attack, 'light': f.light, 'end': f.end_turn}[what](*args)
        if f.over:
            out += self._fight_over()
        return out

    def _fight_over(self):
        f, out = self.fight, []
        if self.scene.get('AfterFight'):                          # the cellar (K10)
            if f.over == 'won':
                out.append('He is gone. The jar is only a jar. Nothing is written.')
                out += self._effects(self.scene['AfterFight'])
            else:
                out.append('Everyone is down. When you wake, the cellar is empty and the ladder is where it was.')
                if self.style != 'story':
                    who = [h['Name'] for h in self.party] if self.style == 'master' else [max(self.party, key=lambda h: self.journal.memories(h['Name']))['Name']]
                    gone = [n for n in who if self.journal.strike(n)]
                    if gone:
                        out.append('%s %s one thing less.' % (' and '.join(gone), 'remembers' if len(gone) == 1 else 'each remember'))
                out += self._effects(self.scene['AfterFight'])
            down = f.went_down()                                    # s4: a fight in which she went down
            for h in self.party:
                if f.over != 'won' or h['Name'] in down:
                    self.life(h['Name'], 'Went down in the oil cellar, in the dark, and got up again; he does not owe a watch now.' if f.over == 'won' else 'Went down in the oil cellar, in the dark, and was carried up the ladder by friends.')
            out += f.result(self.journal)
            self.scene['Stage'] = 'after'
            self.scene['Said'] = out
            self.fight = None
            return out
        if f.over == 'driven-off':
            out.append('DRIVEN OFF. The green is light, and the owed dead are gone back into the dark.')
            self.flags.append('lit-in-the-fight')
            self.flags.append('lighter=%s' % f.lighter)          # scene 11's {hero:lighter} is the one who said the words
        elif f.over == 'won':
            out.append('THE GREEN IS YOURS. The owed dead lie still on the turf, and the lamp is still dark.')
        else:
            out.append('Everyone is down. The owed dead stand over you a long time, then walk back into the dark, '
                       'as if they had only meant to be remembered. You wake on the grass at dawn.')
            # Gandor K9 3-4 (12-07): Story, it costs nothing. Thick, the hero with the most memories loses ONE. Master, every hero does.
            if self.style != 'story':
                who = [h['Name'] for h in self.party] if self.style == 'master' else [max(self.party, key=lambda h: self.journal.memories(h['Name']))['Name']]
                gone = [n for n in who if self.journal.strike(n)]
                for n in gone:
                    self.life(n, 'Lost something to the dark. Does not know what. The journal has a line struck through.')
                if gone:
                    out.append('Something went with them. %s %s one thing less this morning; the journal has a line struck through.' % (
                        ' and '.join(gone), 'remembers' if len(gone) == 1 else 'each remember'))
        for h in self.party:
            self.life(h['Name'], {'driven-off': 'Stood on the green at Aldersford when the Ninth Lamp was lit, and saw the owed dead go back the way they came.',
                                  'won': 'Fought the owed dead on the green at Aldersford, to the end, without the lamp.'}.get(f.over, 'Went down on the green at Aldersford, and woke at dawn at the edge of it, alive, and not sure why.'))
        if f.over == 'driven-off' and getattr(f, 'lighter', None):
            self.life(f.lighter, 'Said the words in the middle of the fight, with both hands full, and the lamp took.')
        out += f.result(self.journal)
        self.scene['Stage'] = 'after'
        self.scene['Said'] = out
        self.fight = None
        return out

    # ------------------------------------------------------------------ the lamp's price, chosen (bible 4.3)
    def price_choices(self):
        """What the lighter can pay: memories first; a thread only if no memory is left (threads are a great lamp's price)."""
        return [l for l in self.journal.payable() if l['Kind'] == 'memory'][:4]   # Gandor 10:27/10:37: up to four, oldest
        # first, never a promise or a thread

    def choose_price(self, i):
        if not self.scene or self.scene.get('Stage') != 'choose':
            return []
        ch = self.price_choices()
        if not 0 <= i < len(ch):
            return []
        line = ch[i]
        out = ['The price, shown once: "%s"' % line['Text'], 'Then it is gone.']
        self.journal.pay(line['Id'])
        self.life(self.lighter()['Name'], 'Lit the Ninth Lamp. Paid for it with a memory, freely, and has not asked for it back.')
        out.append('The Ninth is lit. The light runs west down the King\'s Road to meet Wickmere\'s.')
        self.scene['Stage'] = 'after'
        self.scene['Said'] = self.scene.get('Said', []) + out
        return out

    def go_on(self):
        """After the reply's words: the next scene, or back to walking."""
        if not self.scene or self.scene['Stage'] != 'after':
            return []
        nxt = self.scene.get('Next')
        was = self.scene['Id']
        self.scene = None
        if was.endswith(':s09') and getattr(self, 'house', False) and 'bellamy-said' not in self.flags:
            self.flags.append('bellamy-said')
            return [self.BELLAMY, '(The lamp house is the door at the north-east corner of the green. Or walk onto the green.)']
        if nxt == 'end':
            self.over = True
            n = int(self.chapter[2:]) if self.chapter[2:].isdigit() else 1
            out = ['END OF CHAPTER %d.' % n]
            if self.next_chapter_id():
                out.append('(Enter, or a click: on to chapter %d.)' % (n + 1))      # NL-43: the road goes on
            return out
        if nxt and nxt in self.scenes and (nxt not in self.triggered() or nxt in self.played):
            return self.scene_start(nxt)
        if nxt and nxt in self.triggered():
            return ['(%s)' % self._where_next(nxt)]
        return []

    CARRY_FLAGS = ('ninth-lit', 'river-road-lead', 'receiver-face')      # NL-43: what chapter 1 hands chapter 2 (the interlude's FACTs; K12 s4)

    def next_chapter_id(self):
        """'ch02' after 'ch01', if that chapter's files are in the story folder (NL-43)."""
        if not self.chapter[2:].isdigit():
            return None
        nid = 'ch%02d' % (int(self.chapter[2:]) + 1)
        ok = all(os.path.exists(os.path.join(STORY, f % nid)) for f in ('%s-map.json', '%s-the-ninth-lamp.md', '%s-talk.json'))
        return nid if ok else None

    def next_chapter(self):
        """The same company, journal, flags and things, into the next chapter (NL-43)."""
        nid = self.next_chapter_id()
        if not nid:
            return None
        nw = World(chapter=nid, heroes=self.party, style=self.style, own_dice=self.own_dice)
        nw.journal = self.journal
        nw.flags += [f for f in self.flags if not f.startswith('seen=') and f not in nw.flags]
        nw.items += [i for i in self.items if i not in nw.items]
        nw._light_cache = {}
        return nw

    def _where_next(self, sid):
        for m in self.data['Maps'].values():
            for t in m.get('Triggers', []):
                if t['Scene'] == sid:
                    if t.get('Place'):
                        return 'On to %s.' % next((p['Name'] for p in self.data['Maps']['overworld']['Places'] if p['Id'] == t['Place']), t['Place'])
                    return 'Walk on down the road.' if m.get('Kind') == 'overworld' else 'Walk on.'
        return 'Walk on.'

    def _effects(self, dos):
        out = []
        for d in dos:
            name, arg = script.effect(d)
            if name == 'FLAG' and arg not in self.flags:
                self.flags.append(arg)
                if arg in self.LIFE_FLAGS:
                    self.life((self.scene or {}).get('Hero') or self.party[0]['Name'], self.LIFE_FLAGS[arg])
            elif name in ('JOURNAL-LINE', 'JOURNAL-SAME'):
                text = arg if name == 'JOURNAL-LINE' else self.last_journal
                if text:
                    self.last_journal = text
                    self.journal.add('party', text)
                    out.append('JOURNAL: %s' % text)
            elif name == 'GIVE' and arg not in self.items:
                self.items.append(arg)
                out.append('You have the %s.' % arg.replace('-', ' '))
                self._light_cache = {}
            elif name == 'DARK-ON':
                self.dark_on = True
            elif name == 'DARK-TAKE':
                self.journal.dark_takes(int(arg or 1))              # unchosen, unshown: noticed at camp (bible 4.4)
            elif name == 'BURN-CHOSEN':
                if 'ninth-lit' not in self.flags:
                    self.flags.append('ninth-lit')                  # Dexter's flag: the map waits on it (Words.FlagWanted)
                    self._light_cache = {}
                if self.price_choices():
                    self.scene['Choose'] = True              # the window asks which line; choose_price pays it
                else:
                    out.append('The Ninth is lit. The light runs west down the King\'s Road to meet Wickmere\'s.')
            elif name == 'CAMP':
                for h in self.party:
                    h['Hp'] = h['MaxHp']
                out.append('CAMP. Everyone sleeps, more or less.')
                out += self.journal.notice_at_camp()
            elif name == 'LEVEL-UP':
                for h in self.party:
                    h['Level'] = max(h['Level'], int(arg or 2))
                    h['MaxHp'] = h['Hp'] = rules.max_hp(h['Class'], h['Level'], h['Abilities']['CON'])
                out.append('LEVEL %s. Every hero is level %s.' % (arg, arg))
                for h in self.party:
                    self.life(h['Name'], 'Came to level %s. The road teaches, if you live.' % arg)
            elif name == 'THREAD-PROMISE-NOTE':
                self.journal.add('party', 'A promise to Oswin: we will come back.', kind='promise')   # never payable (Gandor 10:27)
                out.append('JOURNAL: A promise to Oswin: we will come back.')
        return out

    # ------------------------------------------------------------------ talk (Ultima's keyword talk, Shakespeare's words)
    def talk_start(self, person):
        pid = person['Talk'].split(':', 1)[1]
        self.talking = pid
        t = self.talk_data.get(pid, {})
        return ['%s' % t.get('Look', 'Someone.'), '(Type a word and press Enter: NAME, JOB, or anything they mention. BYE to leave.)']

    def known_words(self):
        """The CAPITAL words this person has used so far (and NAME, JOB, BYE)."""
        if not self.talking:
            return []
        return ['NAME', 'JOB'] + sorted(self.__dict__.setdefault('_heard', {}).get(self.talking, set())) + ['BYE']

    def ask(self, word):
        if not self.talking:
            return []
        w = word.strip().upper()
        t = self.talk_data.get(self.talking, {})
        words = t.get('Words', {})
        key = w if w in words else next((k for k in words if k.startswith(w[:4]) and len(w) >= 4), None)
        lines = words.get(key) or words.get('UNKNOWN') or ['...']
        heard = self.__dict__.setdefault('_heard', {}).setdefault(self.talking, set())
        for l in lines:
            heard.update(x for x in re.findall(r'\b([A-Z]{3,})\b', l) if x in words and x not in ('NAME', 'JOB', 'BYE'))
        if key == 'NAME' and 'met=%s' % self.talking not in self.flags:     # s4: a person met by name
            self.flags.append('met=%s' % self.talking)
            nm = re.split(r'[.,!?;]', lines[0])[0].strip() if lines else self.talking.title()
            for h in self.party:
                self.life(h['Name'], 'Met %s, at %s.' % (nm, t.get('Where', self.m()['Name'])))
        dos = t.get('Do', {}).get(key, []) if isinstance(t.get('Do'), dict) else []
        out = list(lines) + self._effects(dos)
        if key == 'BYE':
            self.talking = None
        return out

    # ------------------------------------------------------------------ where am I
    def where(self):
        m = self.m()
        bits = [m['Name']]
        if self.map_id == 'overworld':
            eighth = next((l for l in m.get('Lamps', []) if l['Id'] == 'eighth'), None)
            if eighth:
                bits.append('%.2f miles from the Eighth' % (abs(self.x - eighth['At'][0]) * float(m.get('TileMiles', 0.25))))
        bits.append('in the light' if self.lamp_light(self.x, self.y) else ('by the hand-lamp' if self.is_lit() else 'in the dark'))
        return ', '.join(bits)
