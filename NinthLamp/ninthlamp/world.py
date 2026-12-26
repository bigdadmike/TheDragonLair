"""world.py - walking the chapter: the map, the light, the dark, the people and the scenes (Doc, NL 0.1, owner 12-02 09:24:
"the fantasy one done in Ultima Old Skool style"; Python + pygame, 09:29). No pygame here: the window is view/play.py.

The map is Dexter's (data/story/ch01-map.json, MAP-FORMAT-ch01.md), the scenes Shakespeare's (ch01-the-ninth-lamp.md,
read by script.py), the talk Shakespeare's (ch01-talk.json), the rules of the light and the dark Gandor's (K6).
One World holds everything a save needs; step() and the rest return lines to show (the window shows them, the tests
read them).

NOT IN THIS BUILD: fights on the road (the dark's shapes as tokens); building your own heroes (the ready party plays);
burning a memory to reroll (K5 3); stances.
"""
import copy
import heapq
import json
import math
import os
import re

from . import fight as fight_mod, gifts, growth, journal as journal_mod, party, powers, rng, rules, script

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
STORY = os.path.join(ROOT, 'data', 'story')
ABILITY_NAMES = ('Strength', 'Dexterity', 'Constitution', 'Intelligence', 'Wisdom', 'Charisma')
GAP = '---- ----'                                  # NL-105 (K19 s2): a struck name, on screen; the reader says "a name you do not know"

DIRS = {'N': (0, -1), 'S': (0, 1), 'E': (1, 0), 'W': (-1, 0)}
DARK_GAP = 3        # Dexter 12-02 10:03: the dark sends no more than one a mile (3 steps). STANDS (Gandor K9 5, 12-07)
DARK_SENDS = ('The dark sends one: a shape at the edge of the hand-lamp\'s light, keeping pace. It does not come closer, and after a while it falls behind.',
              'The dark sends one. It walks beside you for a while, just past the light, matching your step, and then it is not there.',
              'Something keeps pace in the dark off the road. When the hand-lamp swings toward it, there is only the road.',
              'The dark sends one more. You are getting used to them, which is worse.',      # Shakespeare, NL-73
              # 0.18.2 (hand-play on Master: four lines, over and over, by chapter 3). Duet's stand-ins, Shakespeare's to change
              'The dark sends one. It does not walk. It is standing at the next mile-post when you come to it, looking the other way.',
              'For a while there are five shadows on the road, and then there are four.',
              'The dark sends one, in a coat very like yours. It has stopped to tie a boot. It is still tying it when you look back.',
              'Somebody behind you is humming. When you stop, it finishes the line, and then it stops too.',
              'The dark sends one. It coughs, politely, the way people do outside a door, and waits, and is not asked in.',
              'Something straightens the collar of whoever walks last, as a mother would, and lets go.')


_FILES = {}     # OPT-01 (NetRunner): a story file is read once and again only when it changes (fights re-read the chapter file)


def _load(name):
    path = os.path.join(STORY, name)
    stamp = os.path.getmtime(path)                  # a missing file still raises, as before
    got = _FILES.get(path)
    if got is None or got[0] != stamp:
        with open(path, encoding='utf-8') as h:
            got = _FILES[path] = (stamp, h.read())
    return got[1]


def unlabel(text):
    """'person: Morwen, his sister' -> 'Morwen, his sister': the label is the journal's own, and is never read out."""
    return re.sub(r'^(person|place|promise):\s*', '', text or '')


class World(object):
    def __init__(self, chapter='ch01', seed=None, heroes=None, style='thick', own_dice=False, carry=None, own_fight=False):
        self.chapter = chapter
        self.data = json.loads(_load('%s-map.json' % chapter))
        self.scenes = script.parse(_load('%s-the-ninth-lamp.md' % chapter), chapter)
        self.talk_data = json.loads(_load('%s-talk.json' % chapter)).get('People', {})
        try:                                                    # NL-03 (Gandor 18:19 s4): which checks write a Life line, Shakespeare's words
            lines = json.loads(_load('life-lines-%s.json' % chapter))
            self.life_checks, self.life_moments = lines.get('Checks', {}), lines.get('Moments', {})
        except (IOError, OSError, ValueError):
            self.life_checks, self.life_moments = {}, {}
        for sid, mine in json.loads(_load('life-lines-stand-ins.json'))['Checks'].items():      # 0.15.11: for the replies no life-lines file rules
            if sid in self.scenes:
                has = self.life_checks.setdefault(sid, [])
                has += [c for c in mine if c['Reply'] not in [x.get('Reply') for x in has]]
        self._add_lamp_house()                                  # NL 0.4.0 (Gandor K10, Dexter's rooms, Shakespeare's scenes)
        rng.init(seed if seed is not None else 1202)
        self.party = heroes or party.ready_party(1)            # NL 0.3.0: the four the player made, or the ready party
        for h in self.party:                                   # NL 0.5.0: each hero's life so far (the person, not the story)
            h.setdefault('Life', ['%s %s %s. Set out on the King\'s Road from the sea.' % ('An' if h['Species'][:1] in 'AEIOU' else 'A', h['Species'], h['Class'])])
        self.style, self.own_dice, self.own_fight = style, bool(own_dice), bool(own_fight)      # own_fight (0.15.11): the heroes' d20s in a fight too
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
        self.company = getattr(carry, 'company', '')            # GEM-521: which company's saves this game keeps (its slot name)
        if carry is not None:         # NL-105: what the last chapter hands on is here BEFORE the first scene opens (chapter 9 opens on STRUCK-NAME)
            self.journal = carry.journal
            self.flags += [f for f in carry.flags if not f.startswith('seen=') and f not in self.flags]
            self.items += [i for i in carry.items if i not in self.items]
        self.grow_now = False                                  # 0.18.0: a night has gone by and somebody has something to choose: the window asks
        self.felled = {}                                       # who put how many down in this chapter's fights
        self.began = {h['Name']: len(h['Life']) for h in self.party}      # 0.15.11: how long each life was when this chapter opened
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

    def thing_at(self, x, y):
        """The spot of a house's thing whose picture was clicked: the book lies on the far side of its table, and nobody stands on a table."""
        if self.can_stand(x, y) or self.door_at(x, y) or not self.m().get('Spots'):
            return None
        spots = [tuple(self.m()['Spots'][s]) for mid, s, _sc, _need in (self.HOUSE_SPOTS if self.m().get('Spots') else ()) if mid == self.map_id]
        return min((q for q in spots if max(abs(q[0] - x), abs(q[1] - y)) <= 2), key=lambda q: max(abs(q[0] - x), abs(q[1] - y)), default=None)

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
            m = re.match(r'\(With FLAG ([a-z0-9-]+)\)', t)
            if m and m.group(1) not in self.flags:
                continue
            m = re.match(r'\(Without FLAG ([a-z0-9-]+)\)', t)       # NL-106: a reply only while a flag is NOT set
            if m and m.group(1) in self.flags:
                continue
            if sid == 'ch10:s08' and 'Hold up the Seal' in t and 'the-seal' not in self.items:   # NL-106 (K20 s4): the Seal AND the flag
                continue
            if sid.endswith('s09b'):
                if t.startswith('Take the filling can') and 'lamp-oil' in self.items + self.flags:
                    continue
                if 'trapdoor-open' in self.flags and ('knot' in t or t.startswith(('Break the bolt', 'Cut the cord'))):
                    continue
            if sid == 'ch08:s08' and 'fought-the-host' in self.flags and t.startswith('Speak the lamp words'):   # NL-96 (K18 s2): the guardian knows
                continue
            if 'on the mound first' in t and (self.style == 'master' or all(h['Hp'] >= h['MaxHp'] for h in self.party)):      # 0.18.0 (Gandor 04:40): once, for who is hurt, and not on Master
                continue
            if sid == 'ch09:s07' and 'unwrite' in t and 'asked-the-folio' in self.flags:   # NL-105 hand-play: asked once, answered or not
                continue
            if sid == 'ch07:s11' and 'minute-lost' in self.flags and t.startswith('Let her go'):   # NL-92 (K17 s5): the minute is lost
                continue
            if sid.endswith('s09c'):
                done = 'boy-brought-out' in self.flags or 'boy-stayed' in self.flags
                if t.startswith('(Once found)') and ('boy-found' not in self.flags or done):
                    continue
                if t.startswith('Search') and 'boy-found' in self.flags:
                    continue
            out.append(i)
        if not out and self.scenes[sid]['Replies'] and all(re.match(r'\(With FLAG ', r['Text']) for r in self.scenes[sid]['Replies']):
            out = list(range(len(self.scenes[sid]['Replies'])))      # NL-106: every way on is by flag and none is set (ch10 s02 without interlude 5): offer them all
        said, once = set(), []
        for i in out:                                             # 0.18.2 (hand-play, Ysmay on her ladder): two flags, one sentence, and it stood there twice
            t = re.sub(r'^(\((With(?:out)? FLAG [a-z0-9-]+|Once found)\)\s*)+', '', self.scenes[sid]['Replies'][i]['Text'])
            if t not in said:
                said.add(t)
                once.append(i)
        return once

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
        if '|' in c:                                                 # 0.15.5: this or that
            return any(self.cond(p) for p in c.split('|'))
        kind, _, what = c.partition(':')
        if kind == 'flag':
            return what in self.flags
        if kind == 'scene':
            return what in self.played
        return False

    TOLD = {}

    def told_before(self, word):
        """0.17.0, by hand: chapter 2 called Mother Bellamy "A stranger", after a whole night in her village. Whoever an earlier chapter's
        scenes have named is known. Not in the chapters that go back in time: there nobody has met anybody yet."""
        n = self.chapter[2:]
        if self.chapter[:2] != 'ch' or not n.isdigit() or self.data.get('Past'):
            return False
        for i in range(1, int(n)):
            if i not in self.TOLD:
                ch = 'ch%02d' % i
                self.TOLD[i] = ' '.join(' '.join(s['Text']) for s in script.parse(_load('%s-the-ninth-lamp.md' % ch), ch).values())
        return bool(re.search(r'\b(?:%s)\b' % word, ' '.join(self.TOLD[i] for i in range(1, int(n)))))

    def what_a_level_gives(self, before):
        """0.15.9: what is new, said plainly. before: (hit points, level) of each hero as they were."""
        more = ['%s %d' % (h['Name'], h['MaxHp']) for h, (hp, _) in zip(self.party, before) if h['MaxHp'] > hp]
        out = ['Hit points now: %s.' % ', '.join(more)] if more else []
        old, new = rules.proficiency(max(1, before[0][1])), rules.proficiency(self.party[0]['Level'])
        if new > old:
            out.append('What each of you is trained in goes from +%d to +%d.' % (old, new))
        twice = [h['Name'] for h, (_, lv) in zip(self.party, before) if lv < 5 <= h['Level'] and h['Class'] in fight_mod.EXTRA_ATTACK]
        if twice:
            out.append('%s strike%s twice in a turn now.' % (' and '.join(twice) if len(twice) < 3 else ', '.join(twice[:-1]) + ' and ' + twice[-1], 's' if len(twice) == 1 else ''))
        for h, (_, lv) in zip(self.party, before):                    # a cantrip's dice grow at 5, 11 and 17
            dice = lambda n: 1 + (n >= 5) + (n >= 11) + (n >= 17)
            if h['Class'] == 'Barbarian' and lv < powers.RAGE_OFTEN <= h['Level']:
                out.append('%s can rage in every fight now, and not once a day.' % h['Name'])
            sneak = powers.sneak_dice(h)
            if powers.by_itself(h) and (lv < 5 or sneak > powers.sneak_dice(dict(h, Level=lv))):
                out.append('%s\'s Sneak Attack is %dd6 now%s.' % (h['Name'], sneak, ', and once a turn, by itself' if lv < 5 else ''))
            if h['Class'] == 'Bard' and lv < 5 <= h['Level']:
                out.append('%s\'s Inspiration is a d%d now, twice in a fight.' % (h['Name'], powers.lent_die(h)))
            if lv < gifts.LEVEL <= h['Level']:                        # 0.18.0: the subclass
                sub = gifts.subclass(h)
                out.append('%s is %s now. %s: %s' % (h['Name'], gifts.CALLED[h['Class']], sub[1] + (' (V)' if sub[2] else ''), sub[3]))
            if h['Class'] == 'Druid' and lv < 10 <= h['Level']:
                out.append('%s\'s Land\'s Aid is %dd6 now.' % (h['Name'], gifts.land_dice(h)))
            if h['Species'] == 'Dragonborn' and gifts.breath_dice(h) > gifts.breath_dice(dict(h, Level=lv)):
                out.append('%s\'s breath is %dd10 now.' % (h['Name'], gifts.breath_dice(h)))
            if h['Class'] == 'Paladin' and h['Level'] > lv:
                out.append('%s\'s Lay on Hands is %d hit points a day now.' % (h['Name'], powers.pool(dict(h, Day=None))))
            if h['Class'] in fight_mod.CANTRIP and dice(h['Level']) > dice(lv):
                out.append("%s's %s rolls %s dice of damage now." % (h['Name'], fight_mod.KIT[h['Class']]['Attack'][0], {2: 'two', 3: 'three', 4: 'four'}[dice(h['Level'])]))
        return out

    # ------------------------------------------------------------------ 0.18.0: what a hero is asked as they rise (growth.py)
    def waiting(self):
        """[(hero, question)] for everybody who has something to choose, in the order of the company."""
        return [(h, growth.due(h)[0]) for h in self.party if growth.due(h)] if not self.data.get('Player') else []

    def ask_growth(self):
        """After a night's sleep: hit points as they ought to be, and whoever has something to choose is asked. Returns the line that says so."""
        for h in self.party:
            growth.refresh(h)
            h['Hp'] = h['MaxHp']
        who = [h['Name'] for h, _ in self.waiting()]
        self.grow_now = bool(who)
        return ['Something to choose: %s.' % (who[0] if len(who) == 1 else ', '.join(who[:-1]) + ' and ' + who[-1])] if who else []

    NIGHTS = ('Everyone sleeps, more or less.', 'You sleep. Somebody talks in the night, and nobody says who.', 'You sleep in your cloaks, and wake up stiff, and all four of you wake up.', 'You sleep, in turns, and the turns are kept.',
              'You sleep like people who have walked all day.', 'Nobody dreams anything that they tell the others.', 'You sleep. The lamp is burning when the first of you wakes up.')        # 0.18.4: a night was the same sentence seven times

    asks_again = False                                       # the window asks for a human's second try; a bot that only picks replies is not stopped by it

    def growth_page(self, name=None):
        """The next question: of that hero, or of the first who has one. None when nobody has."""
        h, key = next(((h, k) for h, k in self.waiting() if name in (None, h['Name'])), (None, None))
        return growth.Page(h, key, others=[s for o in self.party if o is not h for s in o['Skills']]) if h else None

    def grow(self, page):
        """The answer on a page is taken. Returns the line that says so; it goes into the hero's life too."""
        h, got = page.hero, page.got()
        if page.key not in growth.due(h) or not page.ready():
            return []
        growth.put(h, page.key, got)
        line = growth.said(h, page.key, got)
        self.life(h['Name'], growth.life_said(h, page.key, got))
        return [line]

    def grow_as_lit(self):
        """Everything that waits, as it is lit: the bots, and the tests."""
        out = []
        while self.waiting():
            out += self.grow(self.growth_page())
        self.grow_now = False
        return out

    # ------------------------------------------------------------------ the light (K6 2.2)
    def lamp_lit(self, lamp):
        if lamp.get('OutBy') and self.cond(lamp['OutBy']):           # Dexter 12-15 10:20: interlude 1's Ninth goes out in Scene 3 ("scene:in01:s03")
            return False
        return bool(lamp.get('Lit')) or (lamp.get('LitBy') and self.cond(lamp['LitBy']))

    def lit_set(self, map_id=None):
        """Every lit tile on a map, as a set of (x, y)."""
        map_id = map_id or self.map_id
        key = (map_id, tuple(sorted(self.flags)), 'hand-lamp' in self.items, self.x, self.y, len(self.played))   # a scene: condition is read from played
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

    def gate_between(self, tx, ty):
        """0.17.0: what stands between her and (tx, ty) when only a gate does: its own words ("The ford is black water..."), or None."""
        came, todo = {(self.x, self.y)}, [(self.x, self.y, None)]
        while todo:
            nx = []
            for x, y, g in todo:
                for dx, dy in DIRS.values():
                    to = (x + dx, y + dy)
                    if to in came:
                        continue
                    shut = self.gate_at(*to)
                    if to == (tx, ty) or shut or self.can_stand(*to):
                        came.add(to)
                        g2 = g or shut
                        if to == (tx, ty):
                            return g2['Says'] if g2 else None
                        nx.append(to + (g2,))
            todo = nx
        return None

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
        easiest walk from the party to (tx, ty). A way in (a town on the road, a door) may be the LAST step, never a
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
        if self.m().get('Kind') == 'overworld':                                      # 0.17.0 (by hand): on the open road the scene IS the way. A click past the
            keep_off = False                                                         # edge of the light walked round it, and round the two scenes after it, to the town
        found = None
        for off in ((True, False) if keep_off else (False,)):
            ok = (lambda x, y: self.can_stand(x, y) and not self.scene_ground(x, y)) if off else self.can_stand
            # 0.15.11 (hand-play): by the road where there is one, and round the woods. The four walked over the tree tops beside a clear lane.
            came, best, todo, found, n = {start: None}, {start: 0}, [(0, 0, start)], None, 0
            while todo:
                far, _, at = heapq.heappop(todo)
                if far > best[at]:
                    continue
                if at in goals and (at == start or ok(*at)):
                    found = at
                    break
                for d in ('N', 'E', 'S', 'W'):
                    to = (at[0] + DIRS[d][0], at[1] + DIRS[d][1])
                    if not ok(*to):
                        continue
                    leg = self.legend(self.ch(*to))
                    c = far + (10 if leg.get('Cost', 1) > 1 else 4 if leg.get('Tile') == 'dirt' else 5)
                    if c < best.get(to, 1 << 30):
                        n += 1
                        came[to], best[to] = (at, d), c
                        heapq.heappush(todo, (c, n, to))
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
        there = lambda to: bool(to) and to['Map'] in self.data['Maps']          # 0.15.10 (NetRunner): the toll bridge has an edge and nowhere beyond it
        if m.get('Exit') != 'edge':
            return [m.get('EdgeNote', 'The road goes on, but not tonight.')]
        for e in m.get('ExitsBy', []):
            on = (e['Edge'] == d) and ((e.get('Row') is None or e['Row'] == self.y) and (e.get('Col') is None or e['Col'] == self.x))
            if on:
                if not self.cond(e.get('If')):
                    return [e.get('Else', 'Not tonight.')]
                if there(e['To']):
                    return self._go(e['To'])
        return self._go(m['ExitTo']) if there(m.get('ExitTo')) else [m.get('EdgeNote', 'The road goes on, but not tonight.')]

    def _go(self, to):
        self.map_id, (self.x, self.y) = to['Map'], to['At']
        self.facing = to.get('Facing', self.facing)
        self._light_cache = {}
        self._first_seen()
        return ['%s.' % (self.m()['Name'][:1].upper() + self.m()['Name'][1:])] + self._fire_here()

    def _enter(self, place):
        if not place.get('Goes'):
            return [place.get('Says') or place['Name'][:1].upper() + place['Name'][1:] + '.']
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
        if getattr(self, 'dark_since_scene', 0) >= 2:                  # Gandor 12-15 BAD 8: at most two dark lines between two scenes
            return []
        self.since_send = 0
        self.sends += 1
        self.dark_since_scene = getattr(self, 'dark_since_scene', 0) + 1
        first, other = [[i for i, t in enumerate(DARK_SENDS) if t.startswith('The dark sends') == k] for k in (True, False)]
        if getattr(self, 'dark_last', None) in first:                   # never two "The dark sends one" back to back: the other family between
            self.dark_b = (getattr(self, 'dark_b', -1) + 1) % len(other)
            i = other[self.dark_b]
        else:
            self.dark_a = (getattr(self, 'dark_a', -1) + 1) % len(first)
            i = first[self.dark_a]
        self.dark_last = i
        return [DARK_SENDS[i]]                                         # NL-73: the ways in turn, so a long walk does not repeat itself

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
        to = (self.data.get('SceneMaps') or {}).get(sid)           # Dexter NL-83: a scene told somewhere else moves the party there (ch06's Kelpmouth)
        if to and to.get('Map') in self.data['Maps']:
            self.map_id, (self.x, self.y) = to['Map'], tuple(to['At'])
            self.facing = to.get('Facing', self.facing)
            self._light_cache = {}
        out = []
        self.dark_since_scene = 0                                      # BAD 8: the count of dark lines starts again at every scene
        if sid in ('in08:s01', 'ch11:s01') and self.reckoning() is None and self.count():      # 0.17.0 (by hand): whoever left the sixth door shut read "LAMPS STILL LIT 47 of 62"
            self.flags.append('reckoning=%d' % self.count()[3])                                 # to the last page, on a road where every lamp had gone out. The dead walk all the same
        if sid not in self.played:
            self.played.append(sid)
            for _ in range({'ch11:s03': 6, 'ch11:s04': 1, 'ch11:s05': 2}.get(sid, 0)):
                self.reckoning_night()                                   # 0.15.9: the nights on the Patience (K20 s5: a lamp a night)
            out = self._effects(self.scenes[sid].get('OnOpen', []))          # NL 0.4.0: "Do:" under the narration, once
        return out

    def scene_text(self):
        s = self.scenes[self.scene['Id']]
        extra = []
        if self.scene['Id'] == 'ch01:s12' and 'boy-stayed' in self.flags:            # GEM-524: that morning, and no other chapter's
            extra = ['When the great lamp takes, the light goes in at the round window of the lamp house, and a moment later the door '
                     'bangs open and a small wet boy runs out onto the green, stops in the middle of it with everyone looking, and shouts '
                     'his own name, and it is his, and he keeps it.']
        if self.scene['Id'] == 'ch01:s11' and 'boy-brought-out' in self.flags:
            extra = ['Mother Bellamy has him wrapped in her shawl. He is watching the lamp. His lips are moving. He is practising.']
        shown = []
        for p in s['Text']:                                     # NL-68 (K14 s2): a paragraph "(With FLAG x) ..." shows only with the flag
            m = re.match(r'\(With FLAG ([a-z0-9-]+)\)\s*', p)
            if m:
                if m.group(1) not in self.flags:
                    continue
                p = p[m.end():]
            m = re.match(r'\(Without FLAG ([a-z0-9-]+)\)\s*', p)       # NL-106
            if m:
                if m.group(1) in self.flags:
                    continue
                p = p[m.end():]
            shown.append(p)
        if self.scene['Id'] == 'ch07:s05':                      # 0.15.9: the four things on the shelf are the ready four's own (the ferry, the chapel, the coin, the book)
            own = {'Galen': "A ferry rope's end.", 'Elspet': 'A chapel candle.', 'Celyn': 'A coin.', 'Idwal': 'A page from the twelfth chapter of a book.'}
            ready = {r['Name']: r['Threads'] for r in party.READY}
            other = ['A button.', 'A burnt match.', 'A key.', 'A letter with nothing on it.']      # stand-ins, for Shakespeare
            things = [own[h['Name']] if ready.get(h['Name']) == h.get('Threads') and h['Name'] in own else other[i % 4] for i, h in enumerate(self.party)]
            shown = [p.replace(' '.join(own.values()), ' '.join(things)) for p in shown]
        return [self.words(p) for p in shown] + extra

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
            text = re.sub(r'^\((With(?:out)? FLAG [a-z0-9-]+|Once found)\)\s*', '', text)
            if ck and self.tried(self.scene['Id'], rs.index(r)):
                text += '  [%s has tried]' % self.tried(self.scene['Id'], rs.index(r))
            elif ck and ck['Skill'].lower().startswith('wisdom saving'):      # GEM-522: all of them try, and one is enough
                miss = 1.0
                for x in self.party:
                    miss *= (1 - max(1, min(19, 21 - ck['Dc'] + sum(a for a, _ in self.save_parts(x)))) / 20.0) ** (2 if gifts.two_dice(x, 'WIS') else 1)
                text += '  [everyone tries, one is enough, Wisdom save DC %d, %d%%]' % (ck['Dc'], min(99, int(round(100 * (1 - miss)))))
            elif ck:                                   # Gandor 10:37: the dice are shown before the choice
                h, parts = self.best(ck['Skill'])
                parts = parts + self.extra_parts(self.scene['Id'], r['Text'])
                need = ck['Dc'] - sum(a for a, _ in parts)
                pct = max(5, min(95, (21 - need) * 5))
                if self.has_advantage(r['Leads']) or self._cunning(h, ck['Skill']):       # NL-71 (K15 s2): the button says so
                    pct = max(5, min(99, 100 - (100 - pct) * (100 - pct) // 100))
                    text += '  [%s, %s DC %d, with advantage, %d%%]' % (h['Name'], self.better_of(ck['Skill']), ck['Dc'], pct)
                else:
                    text += '  [%s, %s DC %d, %d%%]' % (h['Name'], self.better_of(ck['Skill']), ck['Dc'], pct)
            price = self.price_note(r['Leads'])
            if price:
                text += '  [%s]' % price
            out.append(text)
        return out

    # 0.16.0 (hand-play): what a relic will take, said before the choice, as the dice are, and from whom: the player's to say. "Weigh her with
    # the Scale" asked nothing first, nobody could step back from it, and the first in the company paid every time. Words: Duet's stand-ins.
    RELIC = {'BURN-THREAD': ('the Scale\'s price: one of you loses the memory of a kindness, and chooses which',
                             'The Scale takes the memory of a kindness from whoever holds it. Who takes it in hand?'),
             'MARK-THREAD': ('the Bell\'s price: somebody who loves one of you forgets every word that one ever said',
                             'Whoever takes the Bell down, somebody who loves them will forget every word they ever said. Who takes it down?'),
             'YEARS-GIVEN': ('the Rod\'s price: a year of one of you, off the far end',
                             'The Rod takes a year from whoever holds it, off the far end. Who holds it?')}

    def relic(self, leads):
        """('BURN-THREAD' | 'MARK-THREAD' | 'YEARS-GIVEN', the heroes who have it to give), or ('', [])."""
        m = re.search(r'\b(BURN-THREAD-UNLESS ([a-z0-9-]+)|BURN-THREAD(?! (?:promise|place))|MARK-THREAD|YEARS-GIVEN)\b', leads)
        if not m or (m.group(2) and m.group(2) in self.flags):
            return '', []
        kind = 'BURN-THREAD' if m.group(2) else m.group(1)
        if kind == 'YEARS-GIVEN':
            return kind, list(self.party)
        can = [h for h in self.party if self.thread_choices(h)]
        if kind == 'MARK-THREAD':                                 # K7 2: a PERSON is marked, while anybody has one
            can = [h for h in can if self.loved(h)] or can
        return kind, can

    def loved(self, hero):
        """The people this hero still remembers whom nobody has marked."""
        return [l for l in self.thread_choices(hero) if l['Part'] == 'person']

    def price_note(self, leads):
        kind, can = self.relic(leads)
        if not kind and re.search(r'(?<!UN)\bBURN-CHOSEN\b', leads):
            return 'the lamp\'s price: one memory' if self.price_choices() else ''
        return self.RELIC[kind][0] if can else ''

    def taker_choices(self):
        """Who takes the relic in hand: one line for each who has something to give, and a way back."""
        r = self.scenes[self.scene['Id']]['Replies'][self.scene['ChooseTaker']]
        kind, can = self.relic(r['Leads'])
        def say(h):
            n, left = h['Name'], self.thread_choices(h)
            if kind == 'YEARS-GIVEN':
                y = h.get('YearsGiven', 0)
                return '%s. %s given so far.' % (n, {0: 'No years', 1: 'One year'}.get(y, '%d years' % y))
            if kind == 'MARK-THREAD' and self.loved(h):
                who = self.loved(h)[0]['Text'].split(',')[0]            # 0.17.0: two of the ready four have somebody who has died; on this road the dead remember too
                return '%s, and %s forgets the voice%s.' % (n, who + ', who is dead,' if who in ('Father Hywel', 'Mistress Gwenllian') else who, ' all the same' if who in ('Father Hywel', 'Mistress Gwenllian') else '')
            if len(left) == 1:
                return '%s, with one thing left to give: %s' % (n, re.split(r'[,.] ', left[0]['Text'])[0].rstrip('.') + '.')
            return '%s, with %s things left to give.' % (n, {2: 'two', 3: 'three'}.get(len(left), len(left)))
        return [{'Id': i, 'Who': h['Name'], 'Kind': 'hero', 'Text': say(h)} for i, h in enumerate(can)] + [{'Id': -1, 'Who': '', 'Kind': 'hero', 'Text': self.STEP_BACK}]

    def words(self, text):
        """{hero}, {hero:lighter} and {party} filled in."""
        best = self.scene.get('Hero') if self.scene else None
        text = text.replace('{hero:lighter}', self.lit_name())   # NL-106: once the Toll Key is held, its holder
        if '{hero:bearer}' in text:                                   # 0.15.9: the one who carries the hand-lamp, as the fights and the table have it
            text = text.replace('{hero:bearer}', next((h['Name'] for h in self.party if h.get('Stance') == 'bear the light'), self.party[-1]['Name']))
        if '{hero:reader}' in text:                                   # 0.15.9: "who reads the most" was always the first in the company, the fighter
            text = text.replace('{hero:reader}', max(self.party, key=lambda h: h['Abilities']['INT'])['Name'])
        text = text.replace('{hero:years}', self.flags_value('struck-hero') or self.party[0]['Name']).replace('{struck}', GAP)   # NL-105 (K19 s2)
        text = text.replace('{king}', self.KING_NAME if 'king-named' in self.flags else GAP)   # NL-115 (K23 2.2): printed only in the NAME AND DEATH ending
        text = text.replace('{hero}', best or self.party[0]['Name'])
        if 'grey-cord' not in self.items:                             # 0.15.11 (hand-play): chapter 4 has it: "If the party has no grey cord, use a rope"
            text = text.replace('together with the grey cord', 'together with a rope').replace('The grey cord was enough', 'The rope was enough')
        return text.replace('{party}', ', '.join(h['Name'] for h in self.party[:-1]) + ' and ' + self.party[-1]['Name'])

    KING_NAME = 'Alun Rede'      # NL-115: Shakespeare's (chapter 13). K23 2.2: his to screen and Paralegal's to pass. Printed only once KING-NAMED.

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
        if h is not None and text not in h.setdefault('Life', []):     # 0.15.9: a thing is done once (the Scale's line stood twice)
            h['Life'].append(text)

    NO_HAND_LAMP = ('house-of-arrears', 'the-arrears')          # GEM-522: nobody carries it there, so the oil is not asked for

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
        elif o['Fight'] in ('undercroft-guardian', 'undercroft-rats'):   # NL-68 (K14 s3): the undercroft, two lit squares, no great lamp
            rows = fight_mod.parse_rows(_load('%s-the-ninth-lamp.md' % self.chapter), 'undercroft-guardian')
            if o['Fight'] == 'undercroft-guardian':
                self.fight = fight_mod.Fight(self.party, rows, bearer=bearer if 'hand-lamp' in self.items else '', oil=oil, fourth=False,
                                             foes=['the king\'s servant'], stats=fight_mod.GUARDIAN, words=True, lit_squares='P')
            else:
                rows = [r.replace('E', '.') for r in rows]
                rows[1] = '#E.E.E#'
                self.fight = fight_mod.Fight(self.party, rows, bearer=bearer if 'hand-lamp' in self.items else '', oil=oil, fourth=False,
                                             foes=['a giant rat', 'a second rat', 'a third rat'], stats=fight_mod.RAT, lit_squares='P')
            self.scene['Undercroft'] = o['Fight']
        elif o['Fight'] in ('coldbrook-ford', 'coldbrook-undercroft'):   # NL-96 (Gandor K18 s5, s6): Coldbrook
            rows = fight_mod.parse_rows(_load('%s-the-ninth-lamp.md' % self.chapter), o['Fight'])
            hb = bearer if 'hand-lamp' in self.items else ''
            if o['Fight'] == 'coldbrook-ford':
                self.fight = fight_mod.FordFight(self.party, rows, parley='spoke-to-captain' in self.flags, bearer=hb)
            else:
                self.fight = fight_mod.CroftFight(self.party, rows, lit_stair='coldbrook-lit' in self.flags, bearer=hb)
            self.scene['Coldbrook'] = o['Fight']
        elif o['Fight'] == 'sixth-door':                  # NL-106 (Gandor K20 s4): the door's guards on the stair
            rows = fight_mod.parse_rows(_load('%s-the-ninth-lamp.md' % self.chapter), 'sixth-door')
            self.fight = fight_mod.DoorFight(self.party, rows, bearer=bearer if 'hand-lamp' in self.items else '')
            self.scene['Door'] = True
        elif o['Fight'] == 'first-lamp-square':           # NL-105 (Gandor K19 s5): the square of the oldest lamp
            rows = fight_mod.parse_rows(_load('%s-the-ninth-lamp.md' % self.chapter), 'first-lamp-square')
            self.fight = fight_mod.SquareFight(self.party, rows, bearer=bearer if 'hand-lamp' in self.items else '')
            self.scene['Square'] = True
        elif o['Fight'] == 'house-of-arrears':            # NL-92 (Gandor K17 s5): the walkers, the door guardian, the shelves
            rows = fight_mod.parse_rows(_load('%s-the-ninth-lamp.md' % self.chapter), 'house-of-arrears')
            self.fight = fight_mod.HouseFight(self.party, rows, rang='rang-the-bell' in self.flags, bearer='')
            self.scene['House'] = True
        elif o['Fight'] == 'patience-deck':               # NL-80 (Gandor K16 s4): the deck of the Patience, four drowned sailors
            rows = fight_mod.parse_rows(_load('%s-the-ninth-lamp.md' % self.chapter), 'patience-deck')
            ladder = self.flags_value('ladder-hero') if 'patience-ladder' in self.flags else None
            self.fight = fight_mod.DeckFight(self.party, rows, first='fight-first-turn' in self.flags, ladder=ladder,
                                             allies='company-at-sea' in self.flags, bearer=bearer if 'hand-lamp' in self.items else '',
                                             ready='patience-ready' in self.flags)
            self.scene['Deck'] = True
        elif o['Fight'] == 'the-arrears':                 # NL-114 (Gandor K22 s3): the DEFEND fight for the king's shelves
            rows = fight_mod.parse_rows(_load('%s-the-ninth-lamp.md' % self.chapter), 'the-arrears')
            file_ = 'host-in-file' in self.flags
            self.fight = fight_mod.ShelvesFight(self.party, rows, first=4 if file_ else 6, late=2 if file_ else 3,
                                                hold=2 if 'seal-held-the-front' in self.flags else 0)
            self.scene['Shelves'] = True
        elif o['Fight'] == 'the-eighth':                  # NL-112 (Gandor K21 s3): the DEFEND fight at the Eighth
            rows = fight_mod.parse_rows(_load('%s-the-ninth-lamp.md' % self.chapter), 'the-eighth')
            self.fight = fight_mod.EighthFight(self.party, rows, extra=2 if 'stopped-at-aldersford' in self.flags else 0,
                                               bearer=bearer if 'hand-lamp' in self.items else '',
                                               late={'master': 3, 'story': 1}.get(self.style, 2))   # K21 addendum 1 (16:31): Story-heavy, ONE a round after dusk   # K21: master measured 24.5 % at two a round (under 30): three a round
            if 'struck-oswin' in self.flags:
                self.fight.OLD = 'the old lamplighter'                 # 0.15.9: nobody can say his name
            self.scene['Eighth'] = True
        elif o['Fight'] == 'third-gate':                  # NL-71 (Gandor K15 s4): the DEFEND fight, dusk to dawn
            rows = fight_mod.parse_rows(_load('%s-the-ninth-lamp.md' % self.chapter), 'third-gate')
            self.fight = fight_mod.DefendFight(self.party, rows, allies='company-stood-with-us' in self.flags,
                                               bearer=bearer if 'hand-lamp' in self.items else '')
            self.scene['Defend'] = True
        elif o['Fight'] == 'clerks-road':                 # NL-61 (Gandor K13 s3): the half-wrapped lamp, four duns, the flicker
            rows = fight_mod.parse_rows(_load('%s-the-ninth-lamp.md' % self.chapter), 'clerks-road')
            if 'start-facing' in self.flags:              # "Turn and face them": the duns start one row nearer
                rows = rows[:-2] + [rows[-1], '#' + '.' * (len(rows[-1]) - 2) + '#']
            self.fight = fight_mod.Fight(self.party, rows, first='start-at-lamp' in self.flags and 'You ran for it, and you are there first: your four act before the duns.',
                                         bearer=bearer if 'hand-lamp' in self.items else '', oil=oil, fourth=False, flicker=True,
                                         foes=['the first dun', 'the second dun', 'the third dun', 'the fourth dun'])
            self.scene['Road'] = True
        elif o['Fight'] == 'drowned-weir':                # GEM-83 (Clock GM_Ruling_GEM-41 s2): bank-escape ('fled') or beat all 3 ('won'), fourth=False
            rows = fight_mod.parse_rows(_load('%s-the-ninth-lamp.md' % self.chapter), 'drowned-weir')
            self.fight = fight_mod.WeirFight(self.party, rows, first='fight-first-turn' in self.flags, fewer=fewer,
                                             owed=fight_mod.parse_foes(_load('%s-the-ninth-lamp.md' % self.chapter), 'drowned-weir'),
                                             bearer=bearer if 'hand-lamp' in self.items else '', oil=oil)
            self.scene['Weir'] = True
        else:                                             # NL 0.2: the grid fight on the green
            fid = 'aldersford-green' if o['Fight'] == 'same' else o['Fight']
            rows = fight_mod.parse_rows(_load('%s-the-ninth-lamp.md' % self.chapter), fid)
            self.fight = fight_mod.Fight(self.party, rows, first='fight-first-turn' in self.flags, fewer=fewer,
                                         owed=fight_mod.parse_foes(_load('%s-the-ninth-lamp.md' % self.chapter), fid),   # Gandor 12-15 BAD 2
                                         bearer=bearer if 'hand-lamp' in self.items else '', oil=oil,
                                         fourth=not ('watch-kept' in self.flags or 'watch-relieved' in self.flags or 'cellar-fought' in self.flags))
        if oil:
            self.fight.oil = True                                # GEM-522: every fight it is asked for, not the first six
        if 'fight-first-turn' in self.flags:
            self.flags.remove('fight-first-turn')                # GEM-522: they saw THIS one coming
        self.scene['Stage'] = 'fight'
        self.scene['Fought'] = True                              # 0.15.7: when it is over the page does not tell its opening again
        out += self.fight._drain()
        self.scene['Said'] = out
        return out

    def tried(self, sid, i):
        """Who has already taken the check on reply i of scene sid (K10 s6: one try), or None."""
        return self.flags_value('tried=%s#%d' % (sid, i))

    def extra_parts(self, sid, reply_text):
        """NL-105 (K19 s3): a part a flag adds to one check, shown on the roll by name (not advantage)."""
        if sid == 'ch09:s10' and 'host-stood-down' in self.flags and 'step aside' in reply_text:
            return [(2, 'the Host stood down')]
        return []

    def struck_name(self):
        """NL-105 (K19 s2, K7 ruling 6): strike one name from everyone. The hero with the most YEARS GIVEN to the Rod loses the name
        of their thread PERSON (a tie: the one who used the Rod last); if nobody gave a year, it is Oswin's own name. The person
        lives; the name is a gap on every line that held it, and chapter 12 can buy it back (kept in struck-name=). Returns lines."""
        if 'struck-years' in self.flags or 'struck-oswin' in self.flags or any(h['Threads']['person'].startswith(GAP) for h in self.party):
            return []                                                # once; and a save loaded into chapter 9 is not struck again
        holds = [h for h in self.party if self.threads_of(h)['person']]      # GEM-524: a person already burned cannot be the one held
        top = max([h.get('YearsGiven', 0) for h in holds] or [0])
        if top <= 0:
            self.flags += ['struck-oswin', 'struck-name=Oswin']
            name = 'Oswin'
        else:
            tied = [h for h in holds if h.get('YearsGiven', 0) == top]
            last = self.flags_value('rod-last')
            hero = next((h for h in tied if h['Name'] == last), tied[0])
            name = hero['Threads']['person'].split(',', 1)[0].strip()
            self.flags += ['struck-years', 'struck-hero=%s' % hero['Name'], 'struck-name=%s' % name]
            self.life(hero['Name'], 'Woke at Coldbrook knowing a face, and a place, and everything but the name.')
        for l in self.journal.lines:                                 # every line that held the name holds the gap now
            if l.get('Text') and name in l['Text']:
                l['Text'] = l['Text'].replace(name, GAP)
        for h in self.party:
            h['Life'] = [t.replace(name, GAP) for t in h.get('Life', [])]
            for part, t in h['Threads'].items():                     # 0.15.11 (NetRunner): the place and the promise held it still ("and later to teach Morwen")
                h['Threads'][part] = t.replace(name, GAP) if isinstance(t, str) else t
        return []

    def threads_of(self, hero):
        """GEM-524: {'person', 'place', 'promise'}: as the journal holds them now; None for one that is gone."""
        mine = [l for l in self.journal.lines if l['Kind'] == 'thread' and l['Who'] == hero['Name']]
        return {p: (None if l['Gone'] or not l.get('Text') else unlabel(l['Text'])) for p, l in zip(('person', 'place', 'promise'), mine)}

    def life_choices(self, holder):
        """NL-105 (K19 s4): what the Loose Folio can take: one of the holder's Life lines not already a gap."""
        return [{'Id': i, 'Who': holder['Name'], 'Kind': 'life', 'Text': t} for i, t in enumerate(holder.get('Life', [])) if t != GAP]

    def lighter(self):
        return next((h for h in self.party if h['Name'] == self.flags_value('lighter')), self.party[-1])

    PAID_FOR = ('ch03', 'ch07')                                # the court reads who paid; the shelf keeps what was paid

    def lit_name(self):
        """Who {hero:lighter} is: the Key's holder; in the court and at your own shelf whoever paid for the Ninth (0.18.2); else who said the words."""
        if self.chapter in self.PAID_FOR:
            who = self.flags_value('ninth-paid') or next((l.get('Who') for l in self.journal.lines if l.get('Kept') and any(h['Name'] == l.get('Who') for h in self.party)), None)
            if any(h['Name'] == who for h in self.party):
                return who
        return self.flags_value('key-holder') or self.lighter()['Name']

    def flags_value(self, key):
        return next((f[len(key) + 1:] for f in self.flags if f.startswith(key + '=')), None)      # GEM-524: a key may hold a '=' of its own (tried=ch01:s09a#0)

    TELLERS = {'gwilym': 'Gwilym', 'leofric': 'Leofric', 'viggo': 'Viggo', 'judith': 'Judith', 'ysmay': 'Ysmay', 'aldwin': 'Aldwin',
               'ebba': 'Ebba', 'cuthbert': 'Cuthbert', 'oswin': 'Oswin', 'king': 'The king'}

    def teller_name(self):
        """The one person an interlude is told by (Dexter's map Player, with its Then), as the roll line names them."""
        p = self.data.get('Player') or {}
        look, name = p.get('Look'), p.get('Name')
        for t in p.get('Then', []):
            if self.cond(t.get('If')):
                look, name = t['Look'], t.get('Name')
        if look == 'oswin' and 'struck-oswin' in self.flags:
            return 'The lamplighter'                                  # in08: on the OSWIN branch he cannot say his own name
        return name or self.TELLERS.get(look, (look or 'You').capitalize())

    def best(self, skill):
        """The hero best at a skill, and the parts of the roll (5.2)."""
        if ' or ' in skill:                                      # K10: the game picks the better hero at either
            return max((self.best(k.strip()) for k in skill.split(' or ')), key=lambda hp: sum(a for a, _ in hp[1]))
        sv = re.match(r'(Strength|Dexterity|Constitution|Intelligence|Wisdom|Charisma) save$', skill)
        if sv:                                                   # NL-92 (K17 s2): ONE hero's save, the best at it
            ab = sv.group(1)[:3].upper()
            parts = lambda x: [(rules.mod(x['Abilities'][ab]), ab)] + ([(rules.proficiency(x['Level']), 'trained')] if ab in rules.SAVES.get(x['Class'], ()) else [])
            h = max(self.party, key=lambda x: sum(a for a, _ in parts(x)))
            return h, parts(h)
        if skill == 'Luck' and self.data.get('Player'):          # NL-120/123 (Shakespeare 19:26 a): an interlude's plain roll is its teller's, not Galen's
            return {'Name': self.teller_name()}, [(0, skill)]
        if skill[:3].upper() in rules.ABILITIES and skill in ABILITY_NAMES:      # GEM-522: a plain ability check: the best at it, with what they have
            ab = skill[:3].upper()
            h = max(self.party, key=lambda x: x['Abilities'][ab])
            return h, [(rules.mod(h['Abilities'][ab]), ab)] + rules.style_parts()
        if skill not in rules.SKILLS:
            return self.party[0], [(0, skill)] + rules.style_parts()
        h = max(self.party, key=lambda x: sum(a for a, _ in rules.skill_parts(x, skill)))
        return h, rules.skill_parts(h, skill)

    def better_of(self, skill):
        """Of 'X or Y', the one the company is better at: it is what the reply, the die and the roll all name (0.17.0)."""
        return max((k.strip() for k in skill.split(' or ')), key=lambda k: sum(a for a, _ in self.best(k)[1])) if ' or ' in skill else skill

    @staticmethod
    def save_parts(h, ab='WIS'):
        """One hero's own save."""
        return [(rules.mod(h['Abilities'][ab]), ab)] + ([(rules.proficiency(h['Level']), 'trained')] if ab in rules.SAVES.get(h['Class'], ()) else []) + rules.style_parts()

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
        parts = parts + self.extra_parts(self.scene['Id'], rs[i]['Text'])
        dice = [h['Name']]                                       # whose d20s the roll needs, in the order they are read
        if ck['Skill'].lower().startswith('wisdom saving'):
            h, parts, dice = self.party[0], self.save_parts(self.party[0]), [x['Name'] for x in self.party for _ in range(2 if gifts.two_dice(x, 'WIS') else 1)]
        elif self.has_advantage(rs[i]['Leads']) or self._cunning(h, ck['Skill']):
            dice = [h['Name'], h['Name']]
        return {'Hero': h['Name'], 'Skill': self.better_of(ck['Skill']), 'Dc': ck['Dc'], 'Parts': parts, 'Dice': dice}

    @staticmethod
    def _cunning(h, skill):
        """A gnome's save by Intelligence, Wisdom or Charisma: two dice."""
        return skill.endswith(' save') and gifts.two_dice(h, skill[:3].upper())

    def _d20(self, h, out):
        """One d20 of a hero's in a scene. A halfling's 1 is thrown again (0.18.0)."""
        n = rules.d20()
        if n == 1 and h.get('Species') == 'Halfling':
            out.append('[ROLL] %s: a 1, and a halfling throws it again.' % h['Name'])
            n = rules.d20()
        return n

    def unsaid(self, sid, reply, ok):
        """0.15.11 (hand-play): eighteen checks answered a miss with the number and nothing more. What is said then."""
        if World._unsaid is None:
            World._unsaid = json.loads(_load('unsaid-lines.json'))
        return World._unsaid.get(sid, {}).get(reply, {}).get('Success' if ok else 'Failure')

    _unsaid = None

    def has_advantage(self, leads):
        adv = re.search(r'Advantage With (?:FLAG|ITEM) ([a-z0-9-]+)', leads)
        return bool(adv and (adv.group(1) in self.flags or adv.group(1) in self.items))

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
        kind, can = self.relic(r['Leads'])
        taker = self.scene.pop('Taker', None)
        if len(can) > 1 and not taker:                             # 0.16.0: who takes the relic in hand, before anything happens
            self.scene.update(Stage='choose', ChooseTaker=vis[i], Said=[self.RELIC[kind][1]])
            return []
        self.scene['Chose'] = re.sub(r'\s*\[[^\]]*(?:DC \d|has tried)[^\]]*\]$', '', self.replies()[i])       # 0.15.9: the page keeps what was picked above what came of it
        sid0 = self.scene['Id']
        tried = self.tried(sid0, vis[i])
        if tried:                                    # K10 s6 (Shakespeare's line): the reply stays, the roll does not
            self.scene['Stage'] = 'after'
            self.scene['Said'] = ['%s has already looked. There is nothing more to find by looking again.' % tried]
            self.scene['Next'] = None
            return list(self.scene['Said'])
        hero = re.search(r'\{hero\}', r['Text'])
        o = script.outcome(r['Leads'])
        out, forgot = [], []
        if o['Check'] and o['Check']['Skill'].lower().startswith('wisdom saving'):   # NL-68 (K14 s2): EACH hero saves; any one success is enough
            ck = o['Check']
            oks = []
            for x in self.party:
                parts = self.save_parts(x)
                roll = self._d20(x, out)
                if gifts.two_dice(x, 'WIS'):
                    second = self._d20(x, out)
                    out.append('[ROLL] %s, a gnome\'s cunning: d20 %d and %d, the better kept.' % (x['Name'], roll, second))
                    roll = max(roll, second)
                good = roll == 20 or (roll != 1 and roll + sum(a for a, _ in parts) >= ck['Dc'])
                oks.append(good)
                out.append('[ROLL] %s, Wisdom save: d20 %d %s = %d vs DC %d. %s' % (x['Name'], roll, ' '.join('%+d %s' % (a, w) for a, w in parts), roll + sum(a for a, _ in parts), ck['Dc'], 'SUCCESS' if good else 'FAILED'))
            ok = any(oks)
            n = sum(oks)
            forgot = [x['Name'] for x, good in zip(self.party, oks) if not good]
            for x in self.party if ok else []:
                if x['Name'] not in forgot:
                    self.life(x['Name'], json.loads(_load('life-lines-stand-ins.json'))['Kept'])
            out.insert(0, 'SUCCESS: %s the reason.' % ('one of you keeps' if n == 1 else 'all of you keep' if n == len(oks) else '%s of you keep' % ('two', 'three')[n - 2]) if ok else 'FAILED: nobody keeps it.')
            if ok:
                out.append(self.words('Those who forgot stand still; the others lead them.' if not all(oks) else 'Nobody forgets. The grey cord was enough.'))
            if not ok:
                out.append('You stand in the ring a long time. Then one of you remembers the box, and walks to it, and you follow.')
            o = dict(o, Check=None)
        if o['Check']:
            ck = o['Check']
            h, parts = self.best(ck['Skill'])
            parts = parts + self.extra_parts(sid0, r['Text'])
            self.scene['Hero'] = h['Name']
            if sid0 == 'ch09:s07' and 'asked-the-folio' not in self.flags:
                self.flags.append('asked-the-folio')
            stood = self.scene.pop('Stood', None)        # 0.18.0: the first try, when its hero let it stand
            roll = stood or self._d20(h, out)            # NL 0.3.0: your own die if you chose to roll it
            if not stood and (self.has_advantage(r['Leads']) or self._cunning(h, ck['Skill'])):           # NL-71 (K15 s2): Bertil shows the way; NL-112 (K21 2.3): the hand-lamp
                second = self._d20(h, out)
                out.append('[ROLL] With advantage: d20 %d and %d, the better kept.' % (roll, second))
                roll = max(roll, second)
            total = roll + sum(a for a, _ in parts)
            ok = total >= ck['Dc']
            if not ok and not stood and self.asks_again and gifts.can_again(h) and total + 19 >= ck['Dc'] + roll - 1:      # 0.18.0: a human's second try, asked before anything comes of the first
                bits = ' '.join('%+d %s' % (a, w) for a, w in parts)
                self.scene.update(Stage='choose', ChooseAgain={'I': i, 'Roll': roll, 'Hero': h['Name'], 'Taker': taker},
                                  Said=out + ['[ROLL] %s, %s: d20 %d %s = %d vs DC %d. FAILED' % (h['Name'], self.better_of(ck['Skill']), roll, bits, total, ck['Dc']),
                                              'Not good enough: %d, and it wants %d. Once a day a human tries again. Now?' % (total, ck['Dc'])])
                return list(self.scene['Said'][:-1])
            if sid0.endswith('s09c') and r['Text'].startswith('Search'):
                if ok:
                    self.flags.append('boy-found')
                elif not ck['Failure']:
                    ck = dict(ck, Failure='Dust, a chest, a bed made tight enough to bounce a coin on. Nothing moves. Nothing breathes, that you can hear.')   # Shakespeare, NL-03
            bits = ' '.join('%+d %s' % (a, w) for a, w in parts)
            used = ck['Skill']
            if ' or ' in used:                       # K10 s6: a roll that offers two skills names the one used
                used = self.better_of(used)
            out.append('[ROLL] %s, %s: d20 %d %s = %d vs DC %d. %s' % (h['Name'], used, roll, bits, total, ck['Dc'], 'SUCCESS' if ok else 'FAILED'))
            what = re.sub(r'^\((With(?:out)? FLAG [a-z0-9-]+|Once found)\)\s*', '', self.words(r['Text'])).rstrip('.')
            ruled = self.life_checks.get(sid0)
            if ruled is not None:                    # NL-03: a ruled scene writes only its Life pair; no pair, no line; no numbers
                pair = next((c['Life'] for c in ruled if c.get('Reply') == r['Text']), None)
                line = pair[0 if ok else 1] if pair else None
                if line:
                    self.life(h['Name'], self.words(line))
            elif sid0[-4:] in ('s09a', 's09b', 's09c', 's09d') or bool(ck['SuccessDo'] or ck['FailureDo'] or o['Fight']):
                self.life(h['Name'], ('%s: did it, by %s.' % (what[:70], used)) if ok else ('%s: tried, and could not.' % what[:70]))   # NL-68 hand-play: the failure line had one %s for two   # a scene with no ruled lines yet: still no numbers
            if sid0[-4:] in ('s09a', 's09b', 's09c', 's09d'):        # K10 s6: one try a check in a place scene
                self.flags.append('tried=%s#%d=%s' % (sid0, vis[i], h['Name']))
            said = (ck['Success'] if ok else ck['Failure']) or self.unsaid(sid0, r['Text'], ok)
            if said:
                out.append(self.words(said[0].upper() + said[1:]))
            out += self._effects(ck['SuccessDo'] if ok else ck['FailureDo'])
        elif taker or can:
            self.scene['Hero'] = taker or can[0]['Name']
        elif hero:
            self.scene['Hero'] = self.party[0]['Name']
        if o['Say']:
            out.append(self.words(o['Say']))
        for m in getattr(self, 'life_moments', {}).get(sid0, []):     # NL-63 (K12 s5): a moment that is not a check, in every hero's life
            if m.get('Reply') in ('*', r['Text']) and m.get('Life') and m.get('Unless') not in self.flags:
                for h in self.party:                                      # Who (0.15.11): a thing one of them did is in one life, not in four
                    if m.get('Who') is None or m['Who'] == 'lighter' and h['Name'] == self.lit_name() or m['Who'] == 'forgot' and h['Name'] in forgot:
                        self.life(h['Name'], self.words(m['Life']))
                break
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
        if 'rats-woken' in self.flags and 'rats-fought' not in self.flags and not o['Fight']:   # NL-68 (K14 s3): BARE, the Stealth missed
            self.flags.append('rats-fought')
            o = dict(o, Fight='undercroft-rats')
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
        if self.scene.pop('NoKey', False):                     # NL-106 (K20 s2): no Key, no door: on to the chapter's end
            self.scene['Next'] = '%s:s12' % self.chapter
        if o['Fight']:
            if 'lamp-oil' in self.items and 'hand-lamp' in self.items and o['Fight'] not in self.NO_HAND_LAMP:   # K10 s6: the game asks before a fight while she carries the oil
                self.scene['Stage'] = 'pick'
                self.scene['Oil'] = {'o': {k: v for k, v in o.items() if k in ('Fight', 'FightOn', 'Check')}, 'fewer': fewer, 'Said': list(out)}
                out.append('Pour the oil now? It will make the hand-lamp throw twice its light, for this one fight.')
                self.scene['Said'] = out
                return out
            return self._start_fight(o, fewer, out, pour=False)
        return out

    # ------------------------------------------------------------------ 0.16.0: Lay on Hands between the fights ("spent as the player likes")
    def hands_for(self, name):
        """The paladin who can lay hands on that hero now, outside a fight, or None: one with something left today, and not on themselves."""
        h = next((x for x in self.party if x['Name'] == name), None)
        if self.fight or not h or h['Hp'] >= h['MaxHp']:
            return None
        return next((p for p in self.party if p is not h and powers.of(p)[0] == 'Lay on Hands' and powers.pool(p)), None)

    def lay_hands(self, name):
        """Five points at a time, as in a fight. Returns the line."""
        p = self.hands_for(name)
        if not p:
            return []
        h = next(x for x in self.party if x['Name'] == name)
        n = min(powers.HANDS, powers.pool(p), h['MaxHp'] - h['Hp'])
        h['Hp'] += n
        day = p.setdefault('Day', {})
        day['Hands'] = int(day.get('Hands', 0)) + n
        return ['%s, Lay on Hands for %s: %d back. %s has %d of %d. %d left today.' % (p['Name'], name, n, name, h['Hp'], h['MaxHp'], powers.pool(p))]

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
        if plan == 'lamp' and getattr(f, 'words', False) and f.can_light():   # NL-68 (K14): the guardian: say the words from a lit square
            return out + self.fight_do('light')
        if not f.lamp and plan != 'bank':
            plan = 'fight'                                   # the cellar: nothing to light (K10)
        goal = f.lamp or (t['X'], t['Y'])
        if plan == 'bank' and hasattr(f, 'bank_squares'):
            open_bank = [q for q in f.bank_squares() if not f.b.at(*q) or (t['X'], t['Y']) == q]
            if open_bank and not f.at_bank(f.current()):
                # Fill deepest bank tiles first: (0, 5), then (0, 4), then (1, 4), (1, 3) using 8-way 5.2 movement
                goal = min(open_bank, key=lambda q: (f.cost(*q), q[0], -q[1]))
                start_xy = (t['X'], t['Y'])
                best_c, came_p, todo_p = {start_xy: 0}, {start_xy: None}, [start_xy]
                while todo_p:
                    todo_p.sort(key=lambda p: best_c[p])
                    at_p = todo_p.pop(0)
                    if at_p == goal:
                        break
                    for dx in (-1, 0, 1):
                        for dy in (-1, 0, 1):
                            if not (dx or dy):
                                continue
                            to_p = (at_p[0] + dx, at_p[1] + dy)
                            if not f.walkable(*to_p) or f.b.at(*to_p):
                                continue
                            nc = best_c[at_p] + f.cost(*to_p)
                            if to_p not in best_c or nc < best_c[to_p]:
                                best_c[to_p], came_p[to_p] = nc, (at_p, (dx, dy))
                                if to_p not in todo_p:
                                    todo_p.append(to_p)
                if goal in came_p and came_p[goal] is not None:
                    steps_p, cur_p = [], goal
                    while came_p[cur_p] is not None:
                        cur_p, d_p = came_p[cur_p]
                        steps_p.append(d_p)
                    for dx, dy in reversed(steps_p):
                        if f.step(dx, dy):
                            break
            return out + self.fight_do('end')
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
        if self.bots_know:
            who = f.current()
            out += self.bot_power()
            if f.over or f.current() != who:                 # Magic Missile was the blow
                return out
        if f.targets():
            return out + self.fight_do('attack')
        return out + self.fight_do('end')

    bots_know = True                                         # 0.16.0: the bot uses the class abilities; False counts a fight without them

    def bot_power(self):
        """The hero's class ability when a plain player would use it (Fight.bot_power), and the fight's end if it ends there."""
        f = self.fight
        out = f.bot_power()
        return out + (self._fight_over() if f.over else [])

    def fight_ask(self, what, args=(), typed=()):
        """0.15.11: the next hero's d20 this order needs that the player has not typed yet, as reply_check gives one; None if
        there is none. The order is tried on a copy of the fight, with the dice as they stand, and nothing of it is kept."""
        f = getattr(self, 'fight', None)
        if not self.own_fight or not f or f.over:
            return None
        g, at = copy.deepcopy(f), rng.mark()
        rules.OWN_D20[:], rules.ASKING[0] = list(typed), True
        try:
            {'step': g.step, 'attack': g.attack, 'light': g.light, 'end': g.end_turn, 'power': g.use, 'gift': g.gift_use}[what](*args)
        except rules.DieWanted as e:
            return dict(e.check, Dice=[None] * len(typed) + [e.check['Hero']], Before=list(g.log))
        finally:
            rules.OWN_D20[:], rules.ASKING[0] = [], False
            rng.back(at)
        return None

    def fight_do(self, what, *args):
        """'step' dx dy, 'attack' [target], 'power' [target], 'light', 'end'. Returns lines; when the fight is over, its end."""
        f = getattr(self, 'fight', None)
        if not f or f.over:
            return []
        out = {'step': f.step, 'attack': f.attack, 'light': f.light, 'end': f.end_turn, 'power': f.use, 'gift': f.gift_use}[what](*args)
        if f.over:
            out += self._fight_over()
        return out

    def _fight_over(self):
        f, out = self.fight, []
        for t in f.b.tokens.values() if hasattr(f, 'b') else ():
            if t['Side'] == 'foe' and t['Down'] and t.get('StruckBy') in [h['Name'] for h in self.party]:
                self.felled[t['StruckBy']] = self.felled.get(t['StruckBy'], 0) + 1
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
        if self.scene.get('Undercroft'):                           # NL-68 (K14): the guardian or the rats
            if f.over == 'driven-off':
                out.append('The king\'s servant looks at the light a long time. Then he steps aside, and bows, very slightly, to the box.')
                life = 'Told a king\'s servant the light would be kept, and he stepped aside.'
                self.flags.append('guardian-stepped-aside')
            elif f.over == 'won':
                out.append('It is over.' if self.scene['Undercroft'] == 'undercroft-rats' else 'The king\'s servant goes down on one knee, and then he is only a coat on the stones.')
                life = 'Reached past something living in the dark for a box.' if self.scene['Undercroft'] == 'undercroft-rats' else 'Fought a king\'s servant who did not want to win.'
            else:
                out.append('Everyone is down. When you wake, the room is quiet, and the box is where it was, waiting.')
                life = 'Went down under the river, in a room three hundred years old, and woke.'
            for h in self.party:
                self.life(h['Name'], life)
            out += f.result(self.journal)
            self.scene['Stage'] = 'after'
            self.scene['Said'] = out
            self.fight = None
            return out
        if self.scene.get('Door'):                                 # NL-106 (K20 s4): the sixth door
            if f.pushed:
                self.flags = [x for x in self.flags if not x.startswith('guards-pushed=')] + ['guards-pushed', 'guards-pushed=%d' % f.pushed]
                self.flags = [x for i, x in enumerate(self.flags) if x != 'guards-pushed' or i == self.flags.index('guards-pushed')]
            if f.over == 'won':
                out.append('The stair is empty as far down as your light goes.' + (' The ones you sent back do not come up again.' if f.pushed else ''))
                life = 'Cleared the stair under the oldest lamp of the king\'s bound debtors.' if not f.pushed else 'Put the king\'s bound debtors back through their own door.'
            else:
                out.append('Everyone is down. When you wake, the guards have gone back down the stair. They do not come past the door. It stands open.')
                if 'door-lost' not in self.flags:
                    self.flags.append('door-lost')
                life = 'Went down on the stair under the oldest lamp, and woke with the door still open.'
            for h in self.party:
                self.life(h['Name'], life)
            out += f.result(self.journal)
            self.scene['Stage'] = 'after'
            self.scene['Said'] = out
            self.fight = None
            return out
        if self.scene.get('Square'):                               # NL-105 (K19 s5): the square of the oldest lamp
            if f.over == 'stood':
                out.append('Ysmay lowers her hand. "For form\'s sake," she says, "that will do." The owed dead stop where they stand, and go back into the side streets the way they came.')
                life = 'Stood six rounds in the square of the oldest lamp, with one small light, until Ysmay lowered her hand.'
            elif f.over == 'won':
                out.append('The last of them goes down on the paving. Ysmay looks at her own hand, still lifted, and lowers it. "For form\'s sake," she says, "that will do."')
                life = 'Put down every soldier Ysmay called into the square of the oldest lamp.'
            else:
                out.append('Everyone is down. You wake on the square at dawn. The step of the oldest lamp is empty: Ysmay is gone into the door before you.')
                if 'square-lost' not in self.flags:
                    self.flags.append('square-lost')
                life = 'Went down in the square of the oldest lamp, and woke at dawn with the door open and Ysmay gone.'
            for h in self.party:
                self.life(h['Name'], life)
            out += f.result(self.journal)
            self.scene['Stage'] = 'after'
            self.scene['Said'] = out
            self.fight = None
            return out
        if self.scene.get('Coldbrook') == 'coldbrook-ford':        # NL-96 (K18 s5, s8): the ford
            if f.over == 'enough':
                out.append('The ranks stand still in the stream. Captain Amory sheathes his old sword and walks back to his fire. "Sit," he says. "Now we can talk."')
                life, self.scene['Next'] = 'Said enough at the ford of Coldbrook, and the Host stopped.', '%s:s05' % self.chapter
            elif f.over in ('bank', 'won'):
                out.append('The north bank. Behind you the ranks stop in the water, and turn, and wait, as soldiers do when nobody has told them what comes next.')
                life = 'Crossed the ford at Coldbrook with the Host at our heels.'
            else:
                out.append('Everyone is down in the shallows. The Host stops. When you wake, Captain Amory is sitting by his fire, waiting, as if nothing had happened.')
                life, self.scene['Next'] = 'Went down in the ford at Coldbrook, and woke by the captain\'s fire.', '%s:s05' % self.chapter
            for h in self.party:
                self.life(h['Name'], life)
            out += f.result(self.journal)
            self.scene['Stage'] = 'after'
            self.scene['Said'] = out
            self.fight = None
            return out
        if self.scene.get('Coldbrook') == 'coldbrook-undercroft':  # NL-96 (K18 s6): the undercroft
            if f.over in ('won', 'touched'):
                out.append('The undercroft is still. On the stone table, under its cloth, the Seal waits.' if f.over == 'won' else
                           'The undercroft holds its breath. The Seal is under your hand.')
                life = 'Reached the Seal of Coldbrook in the king\'s undercroft.'
            else:
                out.append('Everyone is down. You wake at the foot of the stair, and the guardian is standing where it stood, in front of the table, waiting. You go back up.')
                if 'seal-left' not in self.flags:
                    self.flags.append('seal-left')
                life, self.scene['Next'] = 'Went down in the undercroft of Coldbrook, and came back up without the Seal.', '%s:s11' % self.chapter
            for h in self.party:
                self.life(h['Name'], life)
            out += f.result(self.journal)
            self.scene['Stage'] = 'after'
            self.scene['Said'] = out
            self.fight = None
            return out
        if self.scene.get('House'):                                # NL-92 (K17 s5, s7): the House of Arrears
            if f.minute_lost and 'minute-lost' not in self.flags:
                self.flags.append('minute-lost')
            if f.over == 'won':
                out.append('The door guardian goes down on one knee in the doorway, and then it is only a coat on the threshold, and the grey beyond it is quiet.')
                if f.minute_lost:
                    out.append('But one of them got past you to the queue. The fisherwoman will not have her minute.')
                life = 'Rang a bell with no tongue, and the door of the House of Arrears held.' if f.rang else 'Held the door of the House of Arrears.'
            else:
                out.append('Everyone is down. You wake in the queue outside, on the hill road, and the door is shut: Mother Eluned shut it herself.')
                if 'minute-lost' not in self.flags:
                    self.flags.append('minute-lost')
                life = 'Went down in the House of Arrears, and woke in the queue outside.'
                if self.style != 'story':
                    who = [h['Name'] for h in self.party] if self.style == 'master' else [max(self.party, key=lambda h: self.journal.memories(h['Name']))['Name']]
                    gone = [n for n in who if self.journal.strike(n)]
                    if gone:
                        out.append('%s %s one thing less.' % (' and '.join(gone), 'remembers' if len(gone) == 1 else 'each remember'))
            for h in self.party:
                self.life(h['Name'], life)
            out += f.result(self.journal)
            self.scene['Stage'] = 'after'
            self.scene['Said'] = out
            self.fight = None
            return out
        if self.scene.get('Deck'):                                 # NL-80 (K16 s4, s6): the deck of the Patience
            if f.over == 'won':
                out.append('The last of the drowned crew goes down on the deck and is only water and a coat. The ship creaks, and is quiet.')
            elif f.over == 'door':
                out.append('The drowned crew stand back from the master\'s door, dripping, as if you had always been expected.')
            else:
                out.append('Everyone is down. You wake in the boat, soaked, with the Patience still riding at anchor, its stern lamp lit, waiting for you.')
                if self.style != 'story':
                    who = [h['Name'] for h in self.party] if self.style == 'master' else [max(self.party, key=lambda h: self.journal.memories(h['Name']))['Name']]
                    gone = [n for n in who if self.journal.strike(n)]
                    if gone:
                        out.append('%s %s one thing less.' % (' and '.join(gone), 'remembers' if len(gone) == 1 else 'each remember'))
            for h in self.party:                                     # ScreenPlay NL-81: over the side INSTEAD of the deck line
                self.life(h['Name'], 'Went over the side of the Patience, and was hauled into the boat.' if h['Name'] in f.overboard
                          else 'Fought the drowned on the deck of the Patience, by the light of an ordinary lamp.')
            out += f.result(self.journal)
            self.scene['Stage'] = 'after'
            self.scene['Said'] = out
            self.fight = None
            return out
        if self.scene.get('Shelves'):                              # NL-114 (K22 s3): what is counted is shelves standing
            up = f.shelves_up()
            if f.over == 'lost':
                out.append('Everyone is down. The king carries you behind a shelf, one at a time, saying "Excuse me" to the dead as he does it.')
            if f.quiet:
                out.append(f.quiet)
            out.append('THE SHELVES. %d of 12 stand.' % up)
            if up >= f.KEEP:
                self.flags.append('guarded-his-house')
                out.append('The crush thins, and stops, and stands. He goes along the slope setting things square, and does not look at you, and is not able to speak.')
                life = 'Stood beside the king in the Arrears and kept his shelves standing.'
            else:
                out.append('The crush thins, and stops. Half the slope is on the floor. He begins, at once, to pick it up.')
                life = 'Stood beside the king in the Arrears while the shelves came down.'
            for h in self.party:
                self.life(h['Name'], life)
            out += f.result(self.journal)
            self.scene['Stage'] = 'after'
            self.scene['Said'] = out
            self.fight = None
            return out
        if self.scene.get('Eighth'):                               # NL-112 (K21 s3): dawn at the Eighth, and who paid
            if f.over == 'dawn-lit':
                out.append('DAWN. The Eighth is still lit. The ring stops where it stands, a hundred deep, and none of it comes on.')
                life = 'Kept the Eighth lit from dusk to dawn, at Wickmere Cross, at home.'
            else:
                out.append('Everyone is down. When you wake it is dawn, and the Eighth is burning, and the old man is sitting beside it with both hands on the glass.')
                life = 'Went down under the Eighth, at home, and woke to find it lit.'
            if f.paid:                                             # 0.15.9: one line of it, however often (oswin-paid= has the count); Oswin paid: a line nobody wrote (the scribe's)
                self.journal.add('party', (GAP if 'struck-oswin' in self.flags else 'Oswin') + ' gave the lamp something of his own tonight. He would not say what.')
            if f.paid:
                self.flags.append('oswin-paid=%d' % f.paid)
            if f.hero_paid:
                self.flags.append('let-me=%s' % ','.join(f.hero_paid))
                out.append('%s said "Let me." The Eighth has not been paid yet: it is owed %s.' % (
                    ' and '.join(dict.fromkeys(f.hero_paid)), 'one memory' if len(f.hero_paid) == 1 else '%d memories' % len(f.hero_paid)))
                if self.price_choices():                           # K21 addendum 1 (Gandor 16:31): EVERY "Let me." is chosen and shown, one window each, in order
                    self.scene['ChooseAfterFight'] = True
                    self.scene['EighthOwed'] = list(f.hero_paid)
            for h in self.party:
                self.life(h['Name'], life)
            out += f.result(self.journal)
            self.scene['Stage'] = 'choose' if self.scene.pop('ChooseAfterFight', False) else 'after'
            self.scene['Said'] = out
            self.fight = None
            return out
        if self.scene.get('Defend'):                               # NL-71 (K15 s4, s6): the lamp over the Third Gate
            if f.left:
                self.count_move(owed=-100 * f.left)
            if f.over == 'dawn-lit':
                out.append('DAWN. The lamp over the Third Gate is still lit. Ferrand looks at it a long moment from the stair head, and goes down, and does not come back.')
                self.flags.append('third-gate-lit')
                life = 'Kept the lamp over the Third Gate lit from dusk to dawn.'
            else:
                out.append('DAWN. The lamp over the Third Gate is wrapped in grey cloth, and dark. Ferrand bows to it, as to a guest who is leaving, and goes down the stair.'
                           if f.over == 'dawn-out' else
                           'Everyone is down. The clerks wrap the lamp in grey cloth, carefully, and the roof goes dark. You wake at dawn under it.')
                life = 'Lost the lamp over the Third Gate, and saw the count move the wrong way.'
                if f.over == 'lost' and self.style != 'story':
                    who = [h['Name'] for h in self.party] if self.style == 'master' else [max(self.party, key=lambda h: self.journal.memories(h['Name']))['Name']]
                    gone = [n for n in who if self.journal.strike(n)]
                    if gone:
                        out.append('%s %s one thing less.' % (' and '.join(gone), 'remembers' if len(gone) == 1 else 'each remember'))
            out.append(self.count_line())
            for h in self.party:
                self.life(h['Name'], life)
            out += f.result(self.journal)
            self.scene['Stage'] = 'after'
            self.scene['Said'] = out
            self.fight = None
            return out
        if self.scene.get('Road'):                                 # NL-61 (K13): the clerk's road
            if f.over == 'driven-off':
                out.append('THE CLOTH IS OFF. The lamp burns steady over the King\'s Road, and the court\'s duns have gone back toward Averin Cross.')
                self.flags.append('cloth-torn')
                life = 'Tore the cloth from a lamp that was still lit.'                      # Shakespeare NL-64
            elif f.over == 'won':
                out.append('The last dun lies in the road, a coat full of nothing, its candle still burning.')
                life = 'Fought the court\'s duns in a flickering light.'                    # Shakespeare NL-64
            else:
                out.append('Everyone is down. The duns stand over you with their candles, read something none of you can hear, '
                           'and walk back toward Averin Cross. You wake at dawn under the stuttering lamp.')
                life = 'Went down on the King\'s Road under a half-wrapped lamp, and woke in the morning.'
                if self.style != 'story':
                    who = [h['Name'] for h in self.party] if self.style == 'master' else [max(self.party, key=lambda h: self.journal.memories(h['Name']))['Name']]
                    gone = [n for n in who if self.journal.strike(n)]
                    if gone:
                        out.append('%s %s one thing less.' % (' and '.join(gone), 'remembers' if len(gone) == 1 else 'each remember'))
            for h in self.party:
                self.life(h['Name'], life)
            out += f.result(self.journal)
            self.scene['Stage'] = 'after'
            self.scene['Said'] = out
            self.fight = None
            return out
        if self.scene.get('Weir') or (self.chapter == 'ch02' and (self.scene or {}).get('Id', '').startswith('ch02:')):   # NL-73 / GEM-83: the weir is not the green
            if f.over in ('won', 'driven-off', 'fled'):
                out.append('THE BANK. The river\'s dead turn, all together, and walk back down into the water. The hand-lamp is still lit.')
                life = 'Kept the light on the weir, and fought the river\'s dead to the bank.'
            else:
                out.append('Everyone is down. The river\'s dead step over you, wet and patient, and go back into the river. '
                           'You wake on the weir walk at dawn, with the hand-lamp still in somebody\'s fist.')
                life = 'Went down on the weir with the light still in hand, and woke on the planks at dawn.'
                if self.style != 'story':
                    who = [h['Name'] for h in self.party] if self.style == 'master' else [max(self.party, key=lambda h: self.journal.memories(h['Name']))['Name']]
                    gone = [n for n in who if self.journal.strike(n)]
                    if gone:
                        out.append('%s %s one thing less.' % (' and '.join(gone), 'remembers' if len(gone) == 1 else 'each remember'))
            for h in self.party:
                self.life(h['Name'], life)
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
        """What can be given, or taken down again, as the window lists it."""
        return [dict(l, Text=self.whose(l.get('Who'), l['Text'])) for l in self._price_choices()]

    def whose(self, who, text):
        """0.16.0 (hand-play, Idwal at the shelf): "her library" and "her book" stand alone in a list: say whose, while the hero still knows."""
        h = next((x for x in self.party if x['Name'] == who), None)
        nm = h['Threads'].get('person', '').split(',', 1)[0].strip() if h else ''
        if not nm or nm == GAP or nm in text:
            return text
        return re.sub(r'\bher (library|book)\b', lambda m: "%s's %s" % (nm, m.group(1)), text, count=1)

    def _price_choices(self):
        """What the lighter can pay: memories first; a thread only if no memory is left (threads are a great lamp's price)."""
        if (self.scene or {}).get('ChooseTaker') is not None:       # 0.16.0
            return self.taker_choices()
        if (self.scene or {}).get('ChooseAgain'):                   # 0.18.0
            n = self.scene['ChooseAgain']['Hero']
            return [{'Id': 0, 'Who': n, 'Kind': 'again', 'Text': 'Once more. %s will not have it left like this.' % n}, {'Id': 1, 'Who': n, 'Kind': 'again', 'Text': 'Let it stand, and keep the second try for later today.'}]
        if (self.scene or {}).get('ChooseHero'):                    # NL-115 (K23 2.3): which of you takes the crown, or walks into the lamp
            if self.scene.get('WalkAsk'):                           # asked twice
                n = self.scene['WalkAsk']
                return [{'Id': 0, 'Who': n, 'Kind': 'hero', 'Text': ('Yes. %s takes the crown, and stays for good.' if self.scene['ChooseHero'] == 'crown' else 'Yes. %s steps in, and is gone for good.') % n},
                        {'Id': 1, 'Who': n, 'Kind': 'hero', 'Text': 'No. Not %s.' % n}]
            verb = 'takes the crown, and stays' if self.scene['ChooseHero'] == 'crown' else 'steps into the cupped place'
            return [{'Id': i, 'Who': h['Name'], 'Kind': 'hero', 'Text': '%s %s.' % (h['Name'], verb)} for i, h in enumerate(self.party)] + \
                [{'Id': -1, 'Who': '', 'Kind': 'hero', 'Text': self.STEP_BACK}]     # 0.15.5: a way back, until the second yes
        if (self.scene or {}).get('ChooseUnburn'):                  # NL-116 (K22 addendum 1): this hero's own shelf, to take ONE line down
            who = self.scene['ChooseUnburn'][0]
            return [{'Id': l['Id'], 'Who': who, 'Kind': 'shelf', 'Text': unlabel(l['Kept'])} for l in self.journal.shelf(who)]
        if (self.scene or {}).get('ChooseLife'):                    # NL-105 (K19 s4): the Folio shows the holder's Life lines
            return self.life_choices(next(h for h in self.party if h['Name'] == self.scene['ChooseLife']))
        if (self.scene or {}).get('ChooseThread'):                  # NL-107 (NetRunner): a relic's price is a THREAD of its holder; the window
            holder = next(h for h in self.party if h['Name'] == self.scene['ChooseThread'])   # listed the party's memories
            return (self.loved(holder) if self.scene.get('MarkThread') else []) or self.thread_choices(holder)
        mine = self.payer()                                         # 0.15.5: "whoever says it" pays: their own lines stand first
        lines = [l for l in self.journal.payable() if l['Kind'] == 'memory']
        return sorted(lines, key=lambda l: l['Who'] != mine)[:4]    # Gandor 10:27/10:37: up to four, oldest first, never a promise or a thread

    def payer(self):
        """Whose memory a great lamp asks for first: the one who says the words, or whoever said "Let me." at the Eighth."""
        owed = (self.scene or {}).get('EighthOwed') if (self.scene or {}).get('Eighth') else None
        return owed[0] if owed else self.lighter()['Name']

    def thread_choices(self, holder):
        return [dict(l, Part=l.get('Text', '').partition(':')[0], Text=re.sub(r'^(person|place|promise):\s*', '', l.get('Text', '')))          # Gandor 12-15 BAD 5: the window shows the thread, not its label
                for l in self.journal.payable(holder['Name']) if l['Kind'] == 'thread' and not l.get('Marked')]   # NL-92 (K17 s3): a marked thread is passed by

    def choose_price(self, i):
        if not self.scene or self.scene.get('Stage') != 'choose':
            return []
        if self.scene.get('ChooseAgain'):                          # 0.18.0: a human's second try
            if i not in (0, 1):
                return []
            a = self.scene.pop('ChooseAgain')
            self.scene.update(Stage='pick', Said=[])
            if a.get('Taker'):
                self.scene['Taker'] = a['Taker']
            if i:
                self.scene['Stood'] = a['Roll']
            else:
                gifts.spend(next(h for h in self.party if h['Name'] == a['Hero']), 'Again')
                if self.own_dice:                                  # their own die again: the window asks for it
                    self.scene['Retry'] = a['I']                # the reply's own place, as pick() has it
                    return []
            return self.pick(a['I'])
        if self.scene.get('ChooseTaker') is not None:               # 0.16.0
            ch = self.price_choices()
            if not 0 <= i < len(ch):
                return []
            at = self.visible().index(self.scene.pop('ChooseTaker'))
            self.scene.update(Stage='pick', Said=[])
            if ch[i]['Id'] == -1:                                   # stepped back: the scene as it was
                return []
            self.scene['Taker'] = ch[i]['Who']
            out = self.pick(at)
            if self.scene['Stage'] == 'choose' and len(self.price_choices()) == 1:      # it was named already: nothing more to ask
                out = [re.sub(r' (?:Whose memory|Which one) is it\?$', '', l) for l in out]
                self.scene['Said'] = list(out)
                out += self.choose_price(0)
            return out
        if self.scene.get('ChooseHero'):                            # NL-115 (K23 2.3)
            ch = self.price_choices()
            if not 0 <= i < len(ch):
                return []
            kind, out = self.scene['ChooseHero'], []
            if not self.scene.get('WalkAsk'):
                if ch[i]['Id'] == -1:                           # 0.15.5: the scene stands as it opened, with its own "Step back. Choose again."
                    self.scene = {'Id': self.scene['Id'], 'Stage': 'pick', 'Said': []}
                    return []
                name = ch[i]['Who']
                if kind == 'crown' or self.flags_value('forgotten') != name:   # asked twice (both); once to walk in for the Crown's Shadow's bearer, who has learned to be forgotten
                    self.scene['WalkAsk'] = name
                    out = ['%s. "%s"' % (name, 'Say it again. I should not like there to be a mistake.' if kind == 'crown' else 'Nobody will be able to thank you. Say it again, if you mean it.')]   # Shakespeare, NL-117
                    self.scene['Said'] = self.scene.get('Said', []) + out
                    return out
                out.append('"You, then. You have had the practice."')   # Shakespeare, NL-117: the Shadow's bearer is asked once
            else:
                name = self.scene.pop('WalkAsk')
                if i == 1:
                    out = ['Not %s. Choose again.' % name]
                    self.scene['Said'] = self.scene.get('Said', []) + out
                    return out
            hero = next(h for h in self.party if h['Name'] == name)
            pr = 'no-crown' if kind == 'crown' else 'nobody-whole'  # K23 addendum 1 (Gandor 16:44): the promise breaks HERE, at the second yes; stepping back cost nothing
            if 'pending-break-%s' % pr in self.flags:
                self.flags.remove('pending-break-%s' % pr)
                out += self._effects(['BREAK-PROMISE %s' % pr, 'DARK-TAKE 3', 'FLAG broke-%s' % pr])
            self.party.remove(hero)                                 # for good
            if kind == 'crown':
                self.flags.append('crowned=%s' % name)
                out.append('%s takes the book, and the seven pieces, and the chair. The others do not say goodbye; it would be writing it down.' % name)
            else:
                self.flags.append('walked-in=%s' % name)
                for l in self.journal.lines:                        # K23 s3: the hero is gone and the journal shows the gap; nothing more is taken
                    for key in ('Text', 'Kept', 'Lost'):
                        if l.get(key) and name in l[key]:
                            l[key] = l[key].replace(name, GAP)
                    if l.get('Who') == name:
                        l['Who'] = GAP
                for h in self.party:
                    h['Life'] = [t.replace(name, GAP) for t in h.get('Life', [])]
                out.append('%s steps in. There were always three of you.' % GAP)
            self.scene.pop('ChooseHero', None)
            self.scene['Stage'] = 'after'
            self.scene['Said'] = self.scene.get('Said', []) + out
            return out
        if self.scene.get('ChooseUnburn'):                          # NL-116 (K22 addendum 1): one line each, chosen
            ch = self.price_choices()
            if not 0 <= i < len(ch):
                return []
            who = self.scene['ChooseUnburn'].pop(0)
            back = unlabel(self.journal.unburn(who, ch[i]['Id']))
            self.brought_home(who, ch[i]['Id'])
            back = self.whose(who, back)
            out = ['%s takes one down, and reads it out: "%s"' % (who, back[:1].upper() + back[1:])]
            if self.scene['ChooseUnburn']:
                out.append('%s stands at the shelf. Which one comes down?' % self.scene['ChooseUnburn'][0])
            else:
                self.scene.pop('ChooseUnburn', None)
                self.scene['Stage'] = 'after'
            self.scene['Said'] = self.scene.get('Said', []) + out
            return out
        if self.scene.get('ChooseLife'):                            # NL-105 (K19 s4): the Folio takes a fact about yourself
            holder = next(h for h in self.party if h['Name'] == self.scene['ChooseLife'])
            ch = self.life_choices(holder)
            if not 0 <= i < len(ch):
                return []
            out = ['The price, shown once: "%s"' % ch[i]['Text'], 'Then it is gone. On %s\'s Life page the line reads: %s' % (holder['Name'], GAP)]
            holder['Life'][ch[i]['Id']] = GAP
            self.scene.pop('ChooseLife', None)
            out += self._effects(self.scene.pop('AfterPrice', []))
            self.scene['Stage'] = 'after'
            self.scene['Said'] = self.scene.get('Said', []) + out
            return out
        if self.scene.get('ChooseThread'):                          # NL-68 (K14 s4): the Scale takes a thread
            holder = next(h for h in self.party if h['Name'] == self.scene['ChooseThread'])
            ch = self.price_choices()
            if not 0 <= i < len(ch):
                return []
            line = next((l for l in self.journal.lines if l['Id'] == ch[i]['Id']), ch[i])   # the window's copy is label-free; the journal's own line is the one paid
            if self.scene.pop('MarkThread', False):                 # NL-92 (K7 2, K17 s3): MARKED, not burned; nothing is struck
                line['Marked'] = True
                line['Text'] = '%s (marked: remembers everything %s did and not one thing %s said)' % (line['Text'], holder['Name'], holder['Name'])
                out = ['The price, shown once: "%s"' % re.sub(r'^(person|place|promise):\s*', '', line['Text']), 'Nothing is struck. They will remember all of it but the voice.']
                self.life(holder['Name'], 'Took the Bell Without a Tongue. Somebody at home will not remember the sound of this voice.')   # NL-93
                self.scene.pop('ChooseThread', None)
                out += self._effects(self.scene.pop('AfterPrice', []))
                self.scene['Stage'] = 'after'
                self.scene['Said'] = self.scene.get('Said', []) + out
                return out
            out = ['The price, shown once: "%s"' % ch[i]['Text'], 'Then it is gone.']
            self.journal.pay(line['Id'])
            self.life(holder['Name'], 'Weighed an alderman on the Scale, and paid with the memory of a kindness.' if self.chapter == 'ch05' else   # K15 s6
                      'Weighed a stranger\'s debt on the Scale, and paid with the memory of a kindness.')
            self.scene.pop('ChooseThread', None)
            out.append('The pans swing and settle. The answer comes into %s\'s head as plainly as a sum.' % holder['Name'])
            out += self._effects(self.scene.pop('AfterPrice', []))
            self.scene['Stage'] = 'after'
            self.scene['Said'] = self.scene.get('Said', []) + out
            return out
        ch = self.price_choices()
        if not 0 <= i < len(ch):
            return []
        line = ch[i]
        out = ['The price, shown once: "%s"' % line['Text'], 'Then it is gone.']
        self.journal.pay(line['Id'])
        if self.scene.get('Eighth'):                                # NL-112: the Eighth's price, owed since "Let me."
            owed = self.scene.get('EighthOwed') or []
            who = owed.pop(0) if owed else (line['Who'] if any(h['Name'] == line['Who'] for h in self.party) else self.lighter()['Name'])
            life = 'Said "Let me." at the Eighth, so that an old man would not have to.'
            if not any(h['Name'] == who and life in h.get('Life', []) for h in self.party):
                self.life(who, life)
            if owed and self.price_choices():                       # NL-116: a second "Let me." is chosen too; only the dark takes unseen
                out.append('The Eighth has had %s\'s line and wants one more. It is an old lamp, and tonight it is hungry. Choose again.' % who)   # Shakespeare, NL-117
                self.scene['Said'] = self.scene.get('Said', []) + out
                return out
            out.append('The Eighth is paid.')
        else:
            lit, paid = self.lighter()['Name'], line['Who']
            self.flags.append('lamp-line=%s:%d' % (self.chapter, line['Id']))
            if self.chapter == 'ch01' and any(h['Name'] == paid for h in self.party):
                self.flags.append('ninth-paid=%s' % paid)
            if paid == lit or self.chapter == 'ch06':              # the Fourteenth's line is about who paid, and nothing else
                self.life(paid if any(h['Name'] == paid for h in self.party) else lit, self.LIFE_LIT.get(self.chapter, 'Lit the Ninth Lamp. Paid for it with a memory, freely, and has not asked for it back.'))
            else:                                                  # 0.18.2 (hand-play): Corwin spoke, Ansa's memory went, and Corwin's life said that Corwin had paid
                lamp = {'ch08': 'the great lamp of Coldbrook'}.get(self.chapter, 'the Ninth Lamp')
                self.life(lit, 'Lit %s%s.' % (lamp, ', which had never been lit' if self.chapter == 'ch08' else ''))
                self.life(paid, 'Paid for %s with a memory, freely, and has not asked for it back.' % lamp)
            if self.chapter == 'ch06' and 'fourteenth-lit-again' not in self.flags:      # 0.15.9: its map waits on it
                self.flags.append('fourteenth-lit-again')
                self._light_cache = {}
            out.append(self.LIT_LINE.get(self.chapter, 'The lamp is lit, and the road can see.'))
            out += self.one_more_lit()
        self.scene['Stage'] = 'after'
        self.scene['Said'] = self.scene.get('Said', []) + out
        return out

    def brought_home(self, who, line_id):
        """0.18.2 (hand-play): "and has not asked for it back" stood on the last page of somebody who had just carried it home."""
        ch = next((f.split('=')[1].split(':')[0] for f in self.flags if f.startswith('lamp-line=') and f.endswith(':%d' % line_id)), None)
        lamp = {'ch01': 'Ninth Lamp', 'ch08': 'lamp of Coldbrook'}.get(ch)
        h = next((x for x in self.party if x['Name'] == who), None)
        if lamp and h:
            h['Life'] = [t.replace(', and has not asked for it back.', ', and carried it home again from the king\'s own shelf.') if lamp in t else t for t in h.get('Life', [])]

    def one_more_lit(self):
        """0.18.2 (hand-play): the great lamp of Coldbrook was lit, and the count of lit lamps on the screen did not move."""
        c = self.count() if self.chapter == 'ch08' else None
        if not c:
            return []
        self.count_set(c[0], c[1], min(c[3], c[2] + 1), c[3])
        return [self.count_line()]

    STEP_BACK = 'None of us. Step back.'

    LIT_LINE = {'ch01': 'The Ninth is lit. The light runs west down the King\'s Road to meet Wickmere\'s.',     # NL-96: each chapter's own lamp
                'ch06': 'The Fourteenth is lit again. The light comes down through the lamp house window like a moon that stays.',
                'ch08': 'The great lamp of Coldbrook is lit, for the first time, perhaps, in three hundred years.'}

    LIFE_LIT = {'ch06': 'Paid a line to relight our own lamp.',             # 0.15.9 (hand-play): every lamp was "the Ninth" in a life; this one is life-lines-ch06's
                'ch08': 'Lit the great lamp of Coldbrook, which had never been lit, and paid for it with a memory.'}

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
            return self.end_lines()
        road = [t['Scene'] for m in self.data['Maps'].values() if m.get('Kind') == 'overworld' for t in m.get('Triggers', []) if t.get('Area')]
        if nxt in road and nxt in self.played:                    # 0.17.0: met already, further down the road: it is not told twice
            return ['(%s)' % w for w in (self.way_words(),) if w]
        if nxt and nxt in self.scenes and (nxt not in self.triggered() or nxt in self.played):
            return self.scene_start(nxt)
        if nxt and nxt in self.triggered():
            return ['(%s)' % ' '.join(x for x in (self._where_next(nxt), self.way_words()) if x)]
        return []

    @staticmethod
    def title_of(chapter):
        """'What the River Owes': the name in the first line of a chapter's own file."""
        m = re.match(r'# The Ninth Lamp: (?:Chapter|Interlude) \d+, (.+?)(?: \(|$)', _load('%s-the-ninth-lamp.md' % chapter).split('\n', 1)[0].strip())
        return m.group(1) if m else ''

    def this_chapter(self):
        """What the chapter wrote in the lives: (the lines all of them share, {name: only theirs}). A save from before 0.15.11
        does not know where the chapter began: then the last few lines."""
        new = {h['Name']: h['Life'][self.began[h['Name']] if h['Name'] in self.began else -5:] for h in self.party}
        both = [l for l in new[self.party[0]['Name']] if all(l in new[k] for k in new)] if len(self.party) > 1 else []
        return both, {k: [l for l in v if l not in both] for k, v in new.items()}

    def own_lives(self):
        """For the last page: {name: the lines of that life which are not everybody's}, what matters most at the end of each list."""
        lives = {h['Name']: h.get('Life') or [] for h in self.party}
        def weight(l):
            return 2 if l.startswith('Lit the Ninth') else 1 if l.startswith(('Lit ', 'Paid for the', 'Said "Let me', 'Took ', 'Gave ', 'Read a king')) else -1 if l.startswith(('Grew in', 'Got good at', 'Had been ', 'Learned to ')) else 0
        return {k: sorted((l for l in v[1:] if not l.startswith(('Came to level', 'First saw')) and not all(l in x for x in lives.values())), key=weight) for k, v in lives.items()}

    def end_lines(self):
        """What a chapter's end says (and says again when a save made there is opened, GEM-521)."""
        n = int(self.chapter[2:]) if self.chapter[2:].isdigit() else 1
        out = ['END OF %s %d.' % ('INTERLUDE' if self.chapter.startswith('in') else 'CHAPTER', n)]   # NL-71: in02 said "END OF CHAPTER 2"
        nid = self.next_chapter_id()
        if nid:                                                  # NL-71: after interlude 3 it is chapter 5, not 4
            out.append('(Enter, or a click: on to %s %d.)' % ('interlude' if nid.startswith('in') else 'chapter', int(nid[2:])))      # NL-43: the road goes on
        return out

    CARRY_FLAGS = ('ninth-lit', 'river-road-lead', 'receiver-face')      # NL-43: what chapter 1 hands chapter 2 (the interlude's FACTs; K12 s4)

    INTERLUDE_BEFORE = {'ch02': 'in01', 'ch04': 'in02', 'ch05': 'in03', 'ch06': 'in04', 'ch07': 'in05', 'ch08': 'in06', 'ch09': 'in07', 'ch11': 'in08', 'ch12': 'in09'}   # NL-96: Ebba before 8, Cuthbert (Chandler 4) before 9             # NL-68 (K14 s1), NL-71 (K15 s0): Leofric's night; Viggo's company

    def next_chapter_id(self):
        """'ch02' after 'ch01', if that chapter's files are in the story folder (NL-43)."""
        if self.chapter in self.INTERLUDE_BEFORE.values():            # NL-68 (K14): an interlude hands on to the chapter after it
            nid = next(c for c, i in self.INTERLUDE_BEFORE.items() if i == self.chapter)
        elif not self.chapter[2:].isdigit():
            return None
        else:
            nid = 'ch%02d' % (int(self.chapter[2:]) + 1)
            il = self.INTERLUDE_BEFORE.get(nid)
            if il and all(os.path.exists(os.path.join(STORY, f % il)) for f in ('%s-map.json', '%s-the-ninth-lamp.md', '%s-talk.json')):
                nid = il
        ok = all(os.path.exists(os.path.join(STORY, f % nid)) for f in ('%s-map.json', '%s-the-ninth-lamp.md', '%s-talk.json'))
        return nid if ok else None

    def next_chapter(self):
        """The same company, journal, flags and things, into the next chapter (NL-43)."""
        nid = self.next_chapter_id()
        if not nid:
            return None
        nw = World(chapter=nid, seed=rng.randint(1, 2000000000), heroes=self.party, style=self.style, own_dice=self.own_dice, own_fight=self.own_fight, carry=self)   # GEM-522: this game's own dice go on
        if 'the-scale' in nw.items and 'has-the-scale' not in nw.flags:
            nw.flags.append('has-the-scale')                          # NL-71 (K15 s2): a save from before the flag
        nw._light_cache = {}
        return nw

    def way_on(self):
        """0.15.9 (hand-play: chapter 2 opened on the green with only "Walk on down the road."): the tile on this map where
        the story goes on, as (x, y, edge): the ground, the town or the way out that the next walked scene waits behind.
        edge is 'N'/'S'/'E'/'W' when it is the way out of this map, else None. None when the story is not waiting for a walk."""
        if self.talking or self.scene or self.over:
            return None
        nxt = None
        for mid, m in self.data['Maps'].items():
            for t in m.get('Triggers', []):
                if nxt is None and (t.get('Area') or t.get('Place')) and t['Scene'] not in self.played and self.cond(t.get('If')):
                    nxt = (mid if t.get('Area') else 'overworld', t)
        if not nxt or not self.m().get('Rows'):
            return None
        mid, t = nxt
        w, h = self.size()
        goal = {}
        if mid == self.map_id:
            (x0, y0), (x1, y1) = t['Area'] if t.get('Area') else next(p['Area'] for p in self.m()['Places'] if p['Id'] == t['Place'])
            goal = {(x, y): None for x in range(x0, x1 + 1) for y in range(y0, y1 + 1)}
        elif self.m().get('Exit') == 'edge':
            for x in range(w):
                for y in range(h):
                    for d, on in (('E', x == w - 1), ('W', x == 0), ('S', y == h - 1), ('N', y == 0)):
                        if not on:
                            continue
                        by = next((e for e in self.m().get('ExitsBy', []) if e['Edge'] == d and e.get('Row') in (None, y) and e.get('Col') in (None, x)), None)
                        if (by['To'] if by else self.m().get('ExitTo') or {}).get('Map') == mid and (not by or self.cond(by.get('If'))):
                            goal[(x, y)] = d
        roads = {at: d for at, d in goal.items() if self.legend(self.ch(*at)).get('Tile') == 'dirt'}
        goal = roads or goal                                     # a town is left by its road, and a stretch of country crossed by it
        came, todo = {(self.x, self.y)}, [(self.x, self.y)]
        while todo and goal:
            nx = []
            for at in todo:
                if at in goal:
                    return at + (goal[at],)
                for dx, dy in DIRS.values():
                    to = (at[0] + dx, at[1] + dy)
                    if to not in came and (self.can_stand(*to) or (to in goal and self.place_at(*to) and self.legend(self.ch(*to)).get('Walk'))):
                        came.add(to)
                        nx.append(to)
            todo = nx
        return None

    def way_steps(self):
        """The walk to way_on(), by the road where there is one: a step off it counts as five (a company does not cut through the
        woods because the woods are two steps shorter). It ends with the step out of the map when the way on is out of it."""
        at = self.way_on()
        if not at:
            return []
        goal, start = at[:2], (self.x, self.y)
        cost = lambda x, y: 1 if self.legend(self.ch(x, y)).get('Tile') in ('dirt', 'cobble', 'ford') else 5
        best, todo = {start: (0, None, None)}, [(0, start)]
        while todo:
            c, here = heapq.heappop(todo)
            if here == goal:
                break
            if c > best[here][0]:
                continue
            for d, (dx, dy) in DIRS.items():
                to = (here[0] + dx, here[1] + dy)
                if not (self.can_stand(*to) or to == goal):
                    continue
                if to not in best or c + cost(*to) < best[to][0]:
                    best[to] = (c + cost(*to), here, d)
                    heapq.heappush(todo, (c + cost(*to), to))
        steps, here = [], goal
        while best.get(here, (0, None, None))[1] is not None:
            steps.append(best[here][2])
            here = best[here][1]
        return steps[::-1] + ([at[2]] if at[2] else [])

    def way_words(self):
        """'The way on is south.': which way way_on() lies from where the company stands, in a plain word, or ''."""
        at = self.way_on()
        if not at:
            return ''
        dx, dy = at[0] - self.x, at[1] - self.y
        if not dx and not dy:
            d = {'N': 'north', 'S': 'south', 'E': 'east', 'W': 'west'}.get(at[2], '')
        else:
            ns = '' if abs(dy) * 2 < abs(dx) else ('south' if dy > 0 else 'north')
            ew = '' if abs(dx) * 2 < abs(dy) else ('east' if dx > 0 else 'west')
            d = ns + ew
        return 'The way %s is %s.' % ('out of here' if at[2] else 'on', d) if d else ''

    def _where_next(self, sid):
        for m in self.data['Maps'].values():
            for t in m.get('Triggers', []):
                if t['Scene'] == sid:
                    if t.get('Place'):
                        return 'On to %s.' % next((p['Name'] for p in self.data['Maps']['overworld']['Places'] if p['Id'] == t['Place']), t['Place'])
                    return 'Walk on down the road.' if m.get('Kind') == 'overworld' else 'Walk on.'
        return 'Walk on.'

    def count(self):
        """NL-71 (K15 s3): (living, owed dead, lamps lit, lamps) once chapter 5 has put it on screen, else None. Kept in the flags (saved, carried)."""
        v = self.flags_value('count')
        return tuple(int(n) for n in v.split(',')) if v else None

    def count_set(self, living, owed, lit, of):
        self.flags = [f for f in self.flags if not f.startswith('count=')] + ['count=%d,%d,%d,%d' % (living, max(0, owed), lit, of)]

    def count_move(self, owed=0):
        c = self.count()
        if c:
            self.count_set(c[0], c[1] + owed, c[2], c[3])

    def owed_text(self, owed):
        """Gandor 20:58 (ruled the closing count by ending): only NAME AND DEATH pays the count; the fourth falls; the crown holds."""
        if 'ending-named' in self.flags:
            return 'OWED DEAD: paid.'
        if 'ending-fourth' in self.flags or 'ending-fourth-ysmay' in self.flags:
            return 'OWED DEAD {:,}, and falling.'.format(owed)
        if 'ending-crowned' in self.flags:
            return 'OWED DEAD {:,}, held.'.format(owed)
        return 'OWED DEAD {:,}.'.format(owed)

    def count_line(self):
        c = self.count()
        line = 'THE COUNT: LIVING {:,}. {} LAMPS STILL LIT {} of {}.'.format(c[0], self.owed_text(c[1]), c[2], c[3]) if c else ''
        n = self.reckoning()
        if c and 'ending-relit' in self.flags:                       # Gandor 12-15 10:19 (BAD 11): every lamp is lit again; no Reckoning, no walk
            return 'THE COUNT: LIVING {:,}. OWED DEAD {:,}. LAMPS STILL LIT {} of {}.'.format(c[0], c[1], c[3], c[3])
        if c and n is not None:                                      # NL-106 (K20 s5): the count gains a line
            line = 'THE COUNT: LIVING {:,}. {}'.format(c[0], self.owed_text(c[1]))   # NL-116 (K20 addendum 1 and 3): once the walk begins, LAMPS STILL LIT is struck
            if any(f in self.flags or any(x.startswith(f + '=') for x in self.flags) for f in ('king-named', 'crowned', 'walked-in')):
                return line                                          # K23 addendum 3 (Gandor 17:14): where the dead have stood down, the last count has no Reckoning
            been = lambda sid: sid in self.played or (self.scene or {}).get('Id') == sid
            late = self.chapter == 'ch13' or been('ch12:s08')
            line += ' THE RECKONING.' if late else ' THE RECKONING. ' + (                               # 0.15.9 (hand-play): it stood at 62 while they were at the sea, and when they had turned back
                'The dead walk east again, back up the road.' if been('ch11:s11') or self.chapter in ('in09', 'ch12') else
                'The dead have reached the sea.' if been('ch11:s10') else
                'The dead walk west: %d great lamp%s from the sea.' % (n, '' if n == 1 else 's'))
        return line

    def reckoning(self):
        """NL-106 (K20 s5): how many great lamps the walking dead are from the sea, or None before the sixth door opens."""
        v = self.flags_value('reckoning')
        return int(v) if v is not None else None

    def reckoning_night(self):
        """K20 s5: one night of the Reckoning: the dead are one great lamp nearer the sea. (Chapter 11, K21, rules the race.)"""
        n = self.reckoning()
        if n is not None and n > 0:
            self.flags = [f for f in self.flags if not f.startswith('reckoning=')] + ['reckoning=%d' % (n - 1)]
        return self.reckoning()

    def lean(self):
        """NL-71 (K15 s1): the interlude's lean, + doubting, - loyal."""
        return next((int(f[5:]) for f in self.flags if f.startswith('lean=')), 0)

    ITEM_SAY = {'ysmays-letter': 'You have Ysmay\'s letter.', 'the-toll-key': 'You have the Toll Key.',
                'oswins-spare-wick': 'You have Oswin\'s spare wick.', 'the-crowns-shadow': 'You have the Crown\'s Shadow.',   # NL-116: "the oswins spare wick" (Gandor)
                # Gandor 12-15 BADs 7 and 13: every item by its own name, capitals and apostrophes as the story writes them
                'constance-note': 'You have Constance\'s note.', 'the-scale': 'You have the Scale.', 'the-seal': 'You have the Seal.',
                'the-receivers-slate': 'You have the Receiver\'s slate.', 'the-bell-without-a-tongue': 'You have the Bell Without a Tongue.',
                'the-counting-rod': 'You have the Counting Rod.', 'the-loose-folio': 'You have the loose folio.', 'the-reed-slate': 'You have the reed slate.',
                'leofric-key': 'You have Leofric\'s key.', 'iverson-receipt': 'You have Iverson\'s receipt.', 'register-copy': 'You have the copy of the register.',
                'hand-lamp': 'You have the hand-lamp.', 'lamp-oil': 'You have the lamp oil.', 'court-candles': 'You have the court candles.',
                'grey-cord': 'You have the grey cord.', 'torn-page': 'You have the torn page.', 'dog': 'The dog comes with you.', 'lamp-house': 'The lamp house is yours.'}

    def _effects(self, dos):
        out = []
        for d in dos:
            if ((self.scene or {}).get('ChooseThread') or (self.scene or {}).get('ChooseLife')) and (self.scene or {}).get('Choose'):   # NL-68 hand-play: after a relic's price is asked,
                self.scene.setdefault('AfterPrice', []).append(d)                                 # what it buys waits until it is paid
                continue
            name, arg = script.effect(d)
            if name == 'FLAG' and arg not in self.flags:
                self.flags.append(arg)
                if arg in ('name-bought', 'wife-walks', 'lines-bought'):    # NL-115 (K22 2.1): which promise bought it, for chapter 13
                    made = [x for x in self.flags if x.startswith('promise-') and x != 'promise-kept' and not any(y.endswith(':' + x) for y in self.flags if y.startswith('bought='))]
                    if made:
                        self.flags.append('bought=%s:%s' % (arg, made[-1]))
                if arg == 'patience-ladder':                        # NL-80 (K16 s4): who missed the climb comes up in round 2
                    self.flags.append('ladder-hero=%s' % ((self.scene or {}).get('Hero') or self.party[-1]['Name']))
                if arg in self.LIFE_FLAGS:
                    self.life((self.scene or {}).get('Hero') or self.party[0]['Name'], self.LIFE_FLAGS[arg])
            elif name in ('JOURNAL-LINE', 'JOURNAL-SAME'):
                text = arg if name == 'JOURNAL-LINE' else self.last_journal
                if text:
                    self.last_journal = text
                    if any(l['Text'] == text and not l['Gone'] and l['Who'] == 'party' for l in self.journal.lines):     # 0.15.9: already written there
                        continue
                    self.journal.add('party', text)
                    out.append('JOURNAL: %s' % text)
            elif name == 'GIVE' and arg == 'the-toll-key' and (self.scene or {}).get('NoKey'):   # NL-106 (K20 s2): nobody can hold it; the door waits
                if 'key-not-taken' not in self.flags:
                    self.flags.append('key-not-taken')
            elif name == 'GIVE' and arg not in self.items:
                self.items.append(arg)
                if arg == 'the-scale' and 'has-the-scale' not in self.flags:
                    self.flags.append('has-the-scale')                   # K15 s2: chapter 5 asks for it as a flag
                out.append((self.ITEM_SAY.get(arg) or '').replace('Oswin\'s', 'the old lamplighter\'s' if 'struck-oswin' in self.flags else 'Oswin\'s') or 'You have the %s.' % (arg[4:] if arg.startswith('the-') else arg).replace('-', ' '))
                self._light_cache = {}
            elif name == 'DARK-ON':
                self.dark_on = True
            elif name == 'UNSTRIKE':                                # NL-114 (K22 s2): the struck name bought back: the flag and every gap it made
                nm = self.flags_value('struck-name')
                if nm:
                    for l in self.journal.lines:
                        for key in ('Text', 'Kept'):                # a line on the king's shelf has its gap mended too
                            if l.get(key) and GAP in l[key]:
                                l[key] = l[key].replace(GAP, nm)
                    for h in self.party:
                        h['Life'] = [t if t == GAP else t.replace(GAP, nm) for t in h.get('Life', [])]     # a Life line the Folio took is a whole gap: it stays
                        for part in ('person', 'place', 'promise'):
                            if GAP in h['Threads'].get(part, '') and h['Threads'][part] != GAP:
                                h['Threads'][part] = h['Threads'][part].replace(GAP, nm)
                    who = self.flags_value('struck-hero')
                    self.flags = [x for x in self.flags if x not in ('struck-years', 'struck-oswin') and not x.startswith(('struck-hero=', 'struck-name='))]
                    self.flags.append('name-unstruck=%s' % nm)
                    if who:
                        self.flags.append('unstruck-hero=%s' % who)
                    out.append('The name is %s. Of course it is. It always was.' % nm)   # Shakespeare, NL-117
            elif name == 'UNBURN-CHOSEN':                           # NL-114 (K22 s2): one line each, of those they CHOSE to burn
                queue, none = [], []                                # K22 addendum 1 (Gandor 16:38): each hero PICKS one line from their own shelf
                for h in self.party:
                    mine = self.journal.shelf(h['Name'])
                    if len(mine) > 1:
                        queue.append(h['Name'])                     # a real choice: the window shows that hero's shelf
                        continue
                    back = unlabel(self.journal.unburn(h['Name']))
                    if back:
                        self.brought_home(h['Name'], mine[0]['Id'])
                        back = self.whose(h['Name'], back)
                        out.append('%s takes one down, and reads it out: "%s"' % (h['Name'], back[:1].upper() + back[1:]))
                    else:
                        none.append(h['Name'])
                for who, whose in [(n, n + '\'s') for n in none] if len(none) < 3 else [(', '.join(none[:-1]) + ' and ' + none[-1], 'theirs')]:      # 0.15.5: said once, not four times
                    out.append('%s %s along the shelf. Nothing on it is %s alone.' % (who, 'look' if whose == 'theirs' else 'looks', whose))
                if queue:
                    self.scene['ChooseUnburn'] = queue
                    self.scene['Choose'] = True
                    out.append('%s stands at the shelf. Which one comes down?' % queue[0])
            elif name == 'BREAK-PROMISE':                           # NL-115 (K22 2.1, K23 2.3): what it bought is taken back as it was
                out.append('THE PROMISE IS BROKEN. He writes that down too, in the same careful hand.')
                for b in [x for x in self.flags if x.startswith('bought=') and x.endswith(':promise-' + arg)]:
                    thing = b[len('bought='):].split(':')[0]
                    if thing == 'name-bought':
                        nm, who = self.flags_value('name-unstruck'), self.flags_value('unstruck-hero')
                        if nm:
                            for l in self.journal.lines:
                                for key in ('Text', 'Kept', 'Lost'):
                                    if l.get(key) and nm in l[key]:
                                        l[key] = l[key].replace(nm, GAP)
                            for h in self.party:
                                h['Life'] = [t.replace(nm, GAP) for t in h.get('Life', [])]
                                for part in ('person', 'place', 'promise'):
                                    if nm in h['Threads'].get(part, ''):
                                        h['Threads'][part] = h['Threads'][part].replace(nm, GAP)
                            self.flags = [x for x in self.flags if not x.startswith(('name-unstruck=', 'unstruck-hero=')) and x != 'name-bought']
                            self.flags += (['struck-years', 'struck-hero=%s' % who] if who else ['struck-oswin']) + ['struck-name=%s' % nm]
                            out.append('The name goes out of your mouths in the middle of a breath. Far below, a shelf has one more thing on it, folded once. Where it was, there is %s again.' % GAP)
                    elif thing == 'wife-walks':
                        self.flags = [x for x in self.flags if x != 'wife-walks'] + ['wife-taken-back']
                        out.append('Far up the slope, a woman in an apron stops. She stands a while with her hand on her hip, as you do when you have forgotten what you came upstairs for. Then she walks back down. She does not look at you. She is not cross. That is the worst of it.')
                    elif thing == 'lines-bought':
                        n = self.journal.reshelve()
                        self.flags = [x for x in self.flags if x != 'lines-bought']
                        if n:
                            out.append('%s back on the shelf, each folded once, each with the day written on it. You were reading one of them aloud. You stop, and cannot think what came next.' % ('One line goes' if n == 1 else '%s lines go' % {2: 'Two', 3: 'Three', 4: 'Four'}.get(n, n)))
                    self.flags.remove(b)
                self.flags = [x for x in self.flags if x != 'promise-' + arg]
            elif name == 'KING-NAMED':                              # NL-115 (K23 2.2): from here the screen may print it
                self.flags.append('king-named')
                out.append('His name was %s. You may say it now. So may anyone.' % self.KING_NAME)
                self.journal.home()                                 # 0.15.5: "every burned thing going home to whoever is left to hold it"
            elif name in ('CROWN-CHOSEN', 'WALK-IN-CHOSEN'):        # NL-115 (K23 2.3): which of you? The window asks.
                self.scene['ChooseHero'] = 'crown' if name == 'CROWN-CHOSEN' else 'walk'
                self.scene['Choose'] = True
                out.append('"Which of you will hold the book?"' if name == 'CROWN-CHOSEN' else '"Whose name goes into the lamp?"')   # Shakespeare, NL-117
            elif name == 'CAMP-TALK':                               # NL-115: the game does not say what is said
                self.flags.append('camp-talk')
            elif name == 'JOURNAL-LINE-UNWRITTEN':                  # NL-115: a line in the journal that none of you wrote
                self.journal.add('party', arg)
                out.append('JOURNAL (in nobody\'s hand): %s' % arg)
            elif name == 'JOURNAL-READBACK':                        # NL-115 (Shakespeare, s10): the journal read back, all of it; a burned line is read as its gap
                kept = [l for l in self.journal.lines if l.get('Kind') == 'memory' and l.get('Who') != GAP]     # GEM-524: nobody reads out the one who walked in
                out.append('THE JOURNAL, READ BACK (%d lines, %d of them gaps):' % (len(kept), sum(1 for l in kept if l['Gone'])))
                out += ['  %s' % (GAP if l['Gone'] or not l.get('Text') else l['Text']) for l in kept]
            elif name == 'COUNT-SHOW' and not arg:                  # NL-115 (s10): the count of the owed dead, as it stands at the end
                out.append(self.count_line())
            elif name == 'COUNT-SHOW':                              # NL-112 (K21 2.4): the party's own count is the reckoning's, kept in the journal
                n = self.reckoning()
                if n is not None:
                    out.append('THE RECKONING: the dead are %s great lamp%s from the sea.' % (n, '' if n == 1 else 's'))
                    self.journal.add('party', 'We counted them from the rail. %s great lamp%s from the sea.' % (n, '' if n == 1 else 's'))
            elif name == 'FORGOTTEN':                               # NL-112 (K21 2.1): the Crown's Shadow's price, paid once, on taking
                who = self.words('{hero:lighter}')
                self.flags.append('forgotten=%s' % who)
                out.append('%s takes the Shadow, and the price is paid at once: nobody outside this company will remember %s\'s name until the end.' % (who, who))
            elif name == 'DARK-TAKE':
                self.journal.dark_takes(int(arg or 1))              # unchosen, unshown: noticed at camp (bible 4.4)
            elif name == 'BURN-CHOSEN':
                if self.chapter == 'ch01' and 'ninth-lit' not in self.flags:   # NL-96: only chapter 1's lamp is the Ninth
                    self.flags.append('ninth-lit')                  # Dexter's flag: the map waits on it (Words.FlagWanted)
                    self._light_cache = {}
                if self.price_choices():
                    self.scene['Choose'] = True              # the window asks which line; choose_price pays it
                else:
                    out.append(self.LIT_LINE.get(self.chapter, 'The lamp is lit, and the road can see.'))
                    out += self.one_more_lit()
            elif name == 'CAMP':
                for h in self.party:
                    h['Hp'] = h['MaxHp']
                again = [h['Name'] for h in self.party if h.get('Day')]
                powers.new_day(self.party)                          # 0.16.0: Lay on Hands and Rage are kept by the day
                awake = self.scene and (self.scene['Id'] == 'ch09:s11' or re.search(r'do not sleep|nobody sleeps much', ' '.join(self.scene_text())))      # 0.17.0: the page had just said that nobody did
                out.append(('The night goes by, with your boots off.%s' if awake else self.NIGHTS[int(self.chapter[2:]) % len(self.NIGHTS) if self.chapter[:2] == 'ch' else 0] + '%s') % (' What %s spent today is back.' % ' and '.join(again) if again else ''))
                out += self.journal.notice_at_camp()
                out += self.ask_growth()
            elif name == 'SHORT-REST':                              # 0.18.0 (Gandor 04:40, Coldbrook's mound): half of what is missing
                back = []
                for h in self.party:
                    n = (h['MaxHp'] - h['Hp'] + 1) // 2
                    h['Hp'] += n
                    back += ['%s %d' % (h['Name'], n)] if n else []
                out.append('Half of what was missing is back: %s.' % ', '.join(back) if back else 'Nobody needed it, and everybody was glad of it.')
            elif name == 'LEVEL-UP':
                before = [(h['MaxHp'], h['Level']) for h in self.party]
                for h in self.party:
                    h['Level'] = max(h['Level'], int(arg or 2))
                    h['MaxHp'] = h['Hp'] = growth.max_hp(h)
                powers.new_day(self.party)                          # hit points come back whole here, and so does the day's pool
                out.append('LEVEL %s. Every hero is level %s.' % (arg, arg))
                out = [l for l in out if not l.startswith('Something to choose')]          # the night has said it already
                out += self.what_a_level_gives(before)
                out += self.ask_growth()
                for h in self.party:
                    self.life(h['Name'], 'Came to level %s.%s' % (arg, '' if any('The road teaches' in str(t) for t in h.get('Life', [])) else ' The road teaches, if you live.'))     # 0.15.9: once in a life
            elif name == 'MARK-THREAD':                             # NL-92 (K7 2, K17 s3): the Bell's price, a person MARKED
                holder = next((h for h in self.party if h['Name'] == (self.scene or {}).get('Hero')), self.party[0])
                if self.thread_choices(holder):
                    self.scene['Choose'] = True
                    self.scene['ChooseThread'] = holder['Name']
                    self.scene['MarkThread'] = True
                    out.append('The Bell wants its price from %s: someone who loves %s will remember everything %s did, and not one thing %s said. Whose memory is it?' % ((holder['Name'],) * 4))
            elif name == 'BURN-THREAD-UNLESS' and arg in self.flags:    # K15 s2: the answer is known already; nothing is asked
                out.append('The Scale has answered this before, at the bridge. Nobody needs to pay twice to remember it.')
            elif name == 'BURN-THREAD-UNLESS':
                out += self._effects(['BURN-THREAD'])
            elif name == 'YEARS-GIVEN':                             # NL-80 (K7 2, K16 s5): the Rod's price, a year off the far end
                holder = next((h for h in self.party if h['Name'] == (self.scene or {}).get('Hero')), self.party[0])
                holder['YearsGiven'] = holder.get('YearsGiven', 0) + int(arg or 1)
                self.flags = [f for f in self.flags if not f.startswith('rod-last=')] + ['rod-last=%s' % holder['Name']]   # NL-105 (K19 s2): a tie goes to the last
                self.life(holder['Name'], 'Gave a year, off the far end, to halve a tithe.')
                out.append('%s uses the Rod. Years given: %d.' % (holder['Name'], holder['YearsGiven']))
            elif name == 'COUNT-ON':                                # NL-71 (K15 s3): the count comes on screen and stays
                if not self.count():
                    self.count_set(12404, 9731, 47, 62)
                    out.append(self.count_line())
            elif name == 'COUNT-SET':
                c = self.count() or (12404, 9731, 47, 62)
                if arg == 'host':                                   # NL-96 (K18 s3): the Host at Coldbrook, once
                    if 'host-counted' in self.flags:
                        continue
                    self.flags.append('host-counted')
                    self.count_set(c[0], c[1] + 3000, c[2], c[3])
                elif arg == 'host-stood-down':                      # K18 s3: two thirds go home
                    self.count_set(c[0], c[1] - 2000, c[2], c[3])
                elif arg == 'book':                                   # s07: the book's total (K15 s3)
                    self.count_set(c[0], 11520, c[2], c[3])
                elif arg == 'tithe':                                # NL-80 (K16 s3): the tithe taken while you watch
                    self.count_set(c[0], c[1] + 200, c[2], c[3])
                    self.flags.append('tithe-watched')
                elif arg == 'tithe-halved':                         # K16 s3: the Rod halves it
                    self.count_set(c[0], c[1] + (-100 if 'tithe-watched' in self.flags else 100), c[2], c[3])   # 12:24: half the tithe either way
                elif arg == 'reckoning':                            # NL-106 (K20 s5): the door is open; the dead walk west
                    self.flags = [f for f in self.flags if not f.startswith('reckoning=')] + ['reckoning=%d' % c[3]]
                    self.count_set(*c)
                elif arg == 'night':                                # s11: what the night left
                    if 'third-gate-lit' not in self.flags:
                        self.count_set(c[0], c[1] + 1000, c[2] - 1, c[3])
                out.append(self.count_line())
            elif name == 'BURN-THREAD' and arg == 'promise':        # NL-96 (K7 2, K18 s4): the Seal takes the PROMISE, no choice, shown first
                order = [self.lighter()] + [h for h in self.party if h is not self.lighter()]
                for h in order:
                    pr = [l for l in self.journal.payable(h['Name']) if l['Kind'] == 'thread' and l['Text'].startswith('promise:') and not l.get('Marked')]
                    if pr:
                        if h is not order[0]:
                            out.append('%s has no promise left to give. %s takes the Seal instead.' % (order[0]['Name'], h['Name']))
                        out.append('The price, shown once: "%s"' % self.whose(h['Name'], unlabel(pr[0]['Text'])))
                        self.journal.pay(pr[0]['Id'])
                        out.append('Then it is gone. On %s\'s sheet the line reads: promise: ----' % h['Name'])
                        self.life(h['Name'], 'Took the Seal of Coldbrook, and paid with a promise: the one made before any lamp was lit.')
                        break
                else:
                    out.append('Nobody has a promise left to give. The Seal stays on the table.')
            elif name == 'BURN-THREAD' and arg == 'place':          # NL-106 (K7 2, K20 s2): the Toll Key takes the PLACE, no choice, shown first
                order = [self.lighter()] + [h for h in self.party if h is not self.lighter()]
                for h in order:
                    pl = [l for l in self.journal.payable(h['Name']) if l['Kind'] == 'thread' and l['Text'].startswith('place:') and not l.get('Marked')]
                    if pl:
                        if h is not order[0]:
                            out.append('%s has no place left to give. %s takes the Key instead.' % (order[0]['Name'], h['Name']))
                        out.append('The price, shown once: "%s"' % self.whose(h['Name'], unlabel(pl[0]['Text'])))
                        self.journal.pay(pl[0]['Id'])
                        out.append('Then it is gone. On %s\'s sheet the line reads: place: ----' % h['Name'])
                        self.life(h['Name'], 'Took the Toll Key, and paid with the way home: all of it, once.')
                        self.flags = [f for f in self.flags if not f.startswith('key-holder=')] + ['key-holder=%s' % h['Name']]
                        break
                else:
                    out.append('Nobody has a place left to give. The Key stays where it is.')
                    self.scene['NoKey'] = True
            elif name == 'BURN-THREAD':                             # NL-68 (K14 s4): a relic's price, a THREAD, chosen and shown first
                holder = next((h for h in self.party if h['Name'] == (self.scene or {}).get('Hero')), self.party[0])
                if self.thread_choices(holder):
                    self.scene['Choose'] = True
                    self.scene['ChooseThread'] = holder['Name']
                    out.append('The Scale wants its price from %s: the memory of a kindness done to %s. Which one is it?' % (holder['Name'], holder['Name']))
            elif name == 'FACT-NUDGE':                              # NL-71 (K15 s1): the company leans loyal or doubting; a counter
                n = self.lean() + (1 if arg == 'company-doubting' else -1)
                self.flags = [f for f in self.flags if not f.startswith('lean=')] + ['lean=%d' % n]
            elif name == 'FACT-BY-LEAN':                            # K15 s1: "talk to my company first" follows the lean
                n = self.lean()
                fact = 'company-doubting' if n > 0 else ('company-loyal' if n < 0 else 'company-split')
                if fact not in self.flags:
                    self.flags.append(fact)
            elif name == 'STRUCK-NAME':                             # NL-105 (K19 s2): chapter 9 opens on it
                out += self.struck_name()
            elif name == 'FOLIO-USE':                               # NL-105 (K19 s4): the Folio's price, each USE: a fact about yourself
                holder = next((h for h in self.party if h['Name'] == (self.scene or {}).get('Hero')), self.party[0])
                if 'the-loose-folio' not in self.items:
                    out.append('You do not have the Folio.')
                elif self.life_choices(holder):
                    self.scene['Choose'] = True
                    self.scene['ChooseLife'] = holder['Name']
                    out.append('The Folio wants its price from %s: a fact about %s. Which one is it?' % (holder['Name'], holder['Name']))
                else:
                    out.append('%s has no fact left to give. The Folio will not open.' % holder['Name'])
            elif name == 'THREAD-PROMISE-NOTE':
                self.journal.add('party', 'A promise to Oswin: we will come back.', kind='promise')   # never payable (Gandor 10:27)
                out.append('JOURNAL: A promise to Oswin: we will come back.')
        return out

    # ------------------------------------------------------------------ talk (Ultima's keyword talk, Shakespeare's words)
    NO_WORDS = 'They nod, and go on with what they were doing.'   # Shakespeare, 12-22: a person with no words of their own

    def talk_entry(self, pid):
        """GEM-520: a person's words, from the file the person on the map names ("ch01-talk.json:bellamy"), not only from this
        chapter's: Aldersford stands in chapters 2 to 6 too, and its people speak chapter 1's words. This map's person first."""
        here = self.data['Maps'].get(self.map_id, {})
        for m in [here] + [x for x in self.data['Maps'].values() if x is not here]:
            for p in m.get('People', []):
                name, _, who = p.get('Talk', '').rpartition(':')
                if who == pid and name:
                    try:
                        got = json.loads(_load(name)).get('People', {}).get(pid)
                    except (IOError, OSError, ValueError):
                        got = None
                    if got:
                        return got
        return self.talk_data.get(pid, {})

    @staticmethod
    def _said(lines):
        """An answer's lines without the empty ones."""
        return [l for l in ([lines] if isinstance(lines, str) else (lines or [])) if isinstance(l, str) and l.strip()]

    def talk_start(self, person):
        pid = (person.get('Talk') or person.get('Id') or '' if isinstance(person, dict) else str(person)).split(':', 1)[-1]
        t = self.talk_entry(pid)
        if not any(self._said(l) for l in t.get('Words', {}).values()):       # no words: one plain line, and no box to be shut in
            self.talking = None
            return [t.get('Look') or self.NO_WORDS]
        self.talking = pid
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
        t = self.talk_entry(self.talking)
        words = t.get('Words', {})
        if w in ('BYE', 'ESC'):                                 # GEM-520: these two always end a talk, whoever it is
            self.talking = None
            return self._said(words.get('BYE'))
        key = w if w in words else next((k for k in words if k.startswith(w[:4]) and len(w) >= 4), None)
        lines = self._said(words.get(key)) or self._said(words.get('UNKNOWN')) or ['...']
        heard = self.__dict__.setdefault('_heard', {}).setdefault(self.talking, set())
        for l in lines:
            heard.update(x for x in re.findall(r'\b([A-Z]{3,})\b', l) if x in words and x not in ('NAME', 'JOB', 'BYE'))
        if key == 'NAME' and 'met=%s' % self.talking not in self.flags:     # s4: a person met by name
            self.flags.append('met=%s' % self.talking)
            nm = re.split(r'[.,!?;]', lines[0])[0].strip() if lines else self.talking.title()
            for h in self.party:
                self.life(h['Name'], 'Met %s, at %s.' % (nm, self._met_at(t)))
        return list(lines) + self._talk_effects(self.talking, key, t)

    def _met_at(self, t):
        """Where a person is met, for the Lives page: the writer's own notes ("Scene 5", "(from scene 12, if ask-gwilym)") left out."""
        at = re.sub(r'\s*\([^)]*\)', '', t.get('Where', ''))
        at = re.sub(r',?\s*(?:after )?\b[Ss]cenes? \d.*$', '', at).strip(' ,')
        return at or self.m()['Name']

    def _talk_effects(self, pid, key, t):
        """GEM-520: what an answer sets, written in the talk file as {"MILLER": {"FLAG": "ask-gwilym"}}: key and value, once a person.
        Read as a list it set a flag with no name, and nothing ever came of it."""
        dos = (t.get('Do') or {}).get(key) if isinstance(t.get('Do'), dict) else None
        if not dos:
            return []
        if isinstance(dos, dict):
            known = {l.get('Text') or l.get('Kept') for l in self.journal.lines}      # a scene may have written the same words already, and a line paid stays paid
            dos = ['%s %s' % (k, '"%s"' % v if k == 'JOURNAL-LINE' else v) for k, v in dos.items() if k != 'JOURNAL-LINE' or v not in known]
        once = 'told=%s:%s' % (pid, key)
        if once in self.flags:
            return []
        self.flags.append(once)
        return self._effects(dos)

    # ------------------------------------------------------------------ saves (GEM-521): the work is in saves.py
    def to_dict(self):
        from . import saves
        return saves.state_of(self)

    @classmethod
    def from_dict(cls, state):
        from . import saves
        return saves.world_from(state)

    # ------------------------------------------------------------------ where am I
    def where(self):
        m = self.m()
        bits = [m['Name'][:1].upper() + m['Name'][1:]]
        if self.map_id == 'overworld':
            eighth = next((l for l in m.get('Lamps', []) if l['Id'] == 'eighth'), None)
            if eighth:
                bits.append('%.2f miles from the Eighth' % (abs(self.x - eighth['At'][0]) * float(m.get('TileMiles', 0.25))))
        wrapped = self.fight and getattr(self.fight, 'wrapped', False)     # 0.18.2 (hand-play): "Sevengates, in the light" under a wrapped lamp
        lit = 'in the light' if self.lamp_light(self.x, self.y) and not wrapped else 'by the hand-lamp' if self.is_lit() else 'in the dark'
        if not ((self.data.get('Past') or self.data.get('Player')) and lit == 'by the hand-lamp'):      # 0.15.9: the hand-lamp is a thing of today
            bits.append(lit)
        return ', '.join(bits)
