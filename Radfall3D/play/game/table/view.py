"""view.py - Radfall 3D on the screen: one window, one pointer, one choice at a time.

The game is in engine.py. This file shows g.page() and g.options(), sends back the id of what was clicked, and plays the
events that come out. It holds no rule and no dice."""
import math
import random
import time as clock

from panda3d.core import CullFaceAttrib, Point2, Point3
from ursina import Entity, Vec3, application, camera, held_keys, mouse, window

from . import TITLE, VERSION, save
from . import board as B
from . import own
from .common import M, opt
from .draw import (AMBER, BLUE, CREAM, FAINT, GLOW, GOLD, GREY, INK, KRAFT, PAPER, RED, RUST, WHITE, Soup, Words, layer, measure, paper, picture, tex)
from .act3 import ASH_RISES, FLOOR, TANK_HP
from .act4 import BOOK, STEAM
from .engine import Game
from .film import Cover, Film
from .scenes import SKY, TOWNS, Crew, Fight, Hall, Hub, Road
from .sheet import sheet
from .sound import Sound

DARK = (.17, .135, .12, .96)
SHUT = (.80, .77, .71, 1)
BAR = [('Move', 'Move'), ('Fight', 'Fight'), ('Skill', 'Skill'), ('Item', 'Item'), ('Watch', 'Overwatch'), ('Grit', 'Grit'), ('Talk', 'Talk, run'), ('End', 'End turn')]
CAST = [k for k in ('torvi', 'bix', 'juniper', 'sable', 'tally', 'gristle', 'raider', 'rust_hound', 'pipe_scuttler', 'bloomvine', 'doc_sallow', 'bardon', 'suttner', 'crake', 'eleven', 'wenna', 'hespa', 'peck', 'governor')] + sorted({c['Standee'] for c in M['Cast'].values()} - {'gristle', 'raider', 'rust_hound', 'pipe_scuttler', 'bloomvine', 'governor'})
ART = ['standee_' + k for k in CAST] + ['face_' + k for k in CAST] + [
    'hex_road', 'hex_ash_flats', 'hex_glass_shelf', 'hex_ruins', 'hex_glow_field', 'hex_settlement_hollow', 'hex_salt_flats', 'sq_salt', 'sq_rail', 'floor_chalk', 'floor_salt', 'hex_basin', 'floor_garden', 'floor_basin', 'sq_mud', 'sq_lit', 'sq_road', 'sq_step', 'sq_rim', 'sq_grate', 'sq_ash', 'floor_rise', 'hex_rise', 'sq_scree', 'sq_hall', 'sq_vent', 'table_wood', 'sq_open', 'sq_open2', 'sq_deck', 'sq_glass', 'sq_roof', 'sq_ramp', 'sq_wet',
    'badge_cover_half', 'badge_cover_full', 'badge_flanked', 'badge_overwatch', 'badge_grit_pip', 'badge_high', 'badge_roof', 'sky_still', 'sky_dust', 'sky_ash', 'sky_acid', 'floor_flats', 'floor_road', 'weather_still_air', 'weather_dust', 'weather_ash_fall', 'weather_acid_rain', 'card_back', 'ring', 'shadow',
    'mote', 'logo_radfall_3d']


class Cam:
    """Low and close, or high and wide. It glides to where it is asked to be."""
    def __init__(self):
        self.at, self.dist, self.pitch, self.yaw = Vec3(0, 1, 0), 14.0, 40.0, 0.0
        self.want = (Vec3(0, 1, 0), 10.0, 30.0, 0.0)
        self.high, self.zoom, self.spin, self.pan = 0, 1.0, 0.0, [0.0, 0.0]

    def goal(self, at, dist, pitch, yaw):
        self.want = (Vec3(*at), dist, pitch, yaw)

    def level(self):
        self.zoom, self.spin, self.pan = 1.0, 0.0, [0.0, 0.0]

    def update(self, dt, cut=False):
        k = 1 if cut else min(1, dt * 4.2)
        a, d, p, y = self.want
        self.at += (a - self.at) * k
        self.dist += (d - self.dist) * k
        self.pitch += (p - self.pitch) * k
        self.yaw += (y - self.yaw) * k
        yr, pr = math.radians(self.yaw), math.radians(self.pitch)
        f = Vec3(math.sin(yr) * math.cos(pr), -math.sin(pr), math.cos(yr) * math.cos(pr))
        camera.position = self.at - f * self.dist
        camera.rotation = (self.pitch, self.yaw, 0)


class View(Entity):
    """The one Ursina entity: it gets update() and input()."""
    def __init__(self, app, seed=None, slot=None):
        super().__init__(name='view', ignore_paused=True)
        self.app = app
        self.sky, self.base, self.low, self.top, self.tipl, self.curtain = layer('sky', 5), layer('hud', 20), layer('labels', 12), layer('modal', 40), layer('tip', 60), layer('curtain', 80)
        self.stagel = layer('stage', 74)                     # films and loading screens, over everything but the first curtain
        self.hush = 0.0
        self.sure = None                                         # whose unspent turn Space has asked about, once
        self.cover, self.film = None, None
        self.hots, self.over, self.key = [], None, None
        self.modal, self.menu_key = None, None               # 'menu', 'sheet', 'log', 'help' or a held roll
        self.q, self.wait, self.rush, self.floats = [], 0.0, False, []
        self.tray, self.scroll, self.typed, self.who = None, 0, '', 0
        self.lines, self.tip_np, self.toast = [], None, None
        self.scene, self.cam, self.labels = None, Cam(), {}
        self.die = None
        self.stage = 0                                       # the loading steps still to do
        self.ready, self.aspect, self.drag = False, 0, None
        self.set = dict({'anim': 'normal', 'big': False, 'seen': False, 'music': .7, 'noise': .8}, **save.settings())
        self.sound = Sound(app, self.set['music'], self.set['noise'])
        self.finger, self.was_at = None, None                # the choice the keyboard is on, until the mouse moves
        self.pin = None                                      # the driver's pointer, when there is no hand on the mouse
        camera.fov = 60
        self.g = Game(int(seed) if seed else random.SystemRandom().randint(1, 2000000000))
        self.slot = slot
        self.loading(0)

    # ================================================================ the first picture, before anything heavy
    def loading(self, k):
        for n in self.curtain.getChildren():
            n.removeNode()
        a = window.aspect_ratio
        paper(self.curtain, -a, .52, a * 2, 1.04, (.13, .10, .09, 1), None, shadow=0)
        Words(self.curtain, TITLE, 0, .17, .10, (.93, .55, .27, 1), align='c', bold=True)
        Words(self.curtain, 'Setting the table', 0, .02, .034, CREAM, align='c')
        paper(self.curtain, -.32, -.06, .64, .03, (.26, .21, .19, 1), None, shadow=0)
        if k > .02:
            paper(self.curtain, -.32, -.06, .64 * k, .03, GOLD, None, shadow=0)
        Words(self.curtain, 'Simulacrum Studios   version %s' % VERSION, 0, -.42, .02, (.66, .60, .54, 1), align='c')

    def load_some(self):
        if self.stage < 2:                                   # let the card reach the glass first
            self.stage += 1
            return
        n = self.stage - 2
        for name in ART[n:n + 4]:
            tex(name)
        self.stage += 4
        self.loading(min(1.0, (n + 4) / len(ART)))
        if n + 4 >= len(ART):
            for c in self.curtain.getChildren():
                c.removeNode()
            self.ready = True
            if self.slot:
                self.load(self.slot)
            self.sync(cut=True)
            if not self.slot and not self.set['seen']:       # the opening, once; the menu has it after that
                self.change('seen', True)
                self.show_film('opening')

    def show_film(self, key):
        self.modal = None
        self.film = Film(self.stagel, key)
        self.sound.tune(self.film.music)
        self.hud()

    def end_film(self):
        self.film = None
        self.over = None
        self.mood()
        if not self.q and self.wait <= 0:
            self.sync()

    def mood(self):
        """The music and the sky's noise that belong to where you are."""
        if self.film:
            return
        st = self.g.state
        m = st['Mode']
        back = st.get('Back', 'travel') if m == 'card' else m
        key = {'hub': st['Town'], 'travel': st['Map'], 'fight': 'fight'}.get(back, 'title')
        if m == 'fight' and st['Fight']:
            key = 'hall' if st['Fight']['Key'] == 'spire' else 'big' if M['Fights'][st['Fight']['Key']].get('Big') or st['Fight']['Key'] == 'toll' else 'fight'
        if m == 'end':
            end = self.g.ending()
            key = {'end-roots': 'garden', 'end-iron': 'saltpan', 'end-chalk': 'limewash', 'end-cold': 'hollow'}[end] if end else 'seam' if self.g.flag('convoy-done') or self.g.flag('pit-done') else 'title'
        self.sound.tune(key)
        s = self.scene
        self.sound.weather(('' if s.under else s.sky) if isinstance(s, Fight) else (st['Weather'] if isinstance(s, Road) else ('still' if isinstance(s, Hub) else '')))

    # ================================================================ sizes, places, the pointer
    def speed(self):
        return 100.0 if self.set['anim'] == 'off' else (7.0 if self.rush else (2.2 if self.set['anim'] == 'quick' else 1.0))

    def pointer(self):
        return self.pin if self.pin else (mouse.x, mouse.y)

    def ray(self, y):
        """Where the pointer meets the level y of the board."""
        a = window.aspect_ratio
        mx, my = self.pointer()
        near, far = Point3(), Point3()
        base = self.app
        if not base.camLens.extrude(Point2(mx / (a / 2), my * 2), near, far):
            return None
        p, q = base.render.getRelativePoint(base.cam, near), base.render.getRelativePoint(base.cam, far)
        d = q[1] - p[1]
        if abs(d) < 1e-6:
            return None
        t = (y - p[1]) / d
        return None if not 0 < t < 1 else (p[0] + (q[0] - p[0]) * t, y, p[2] + (q[2] - p[2]) * t)

    def screen(self, p):
        a = window.aspect_ratio
        out = Point2()
        base = self.app
        if not base.camLens.project(base.cam.getRelativePoint(base.render, Point3(*p)), out):
            return None
        return out[0] * a / 2, out[1] / 2

    def hot(self, x, y, w, h, do=None, tip='', why='', ident='', parent='base'):
        self.hots.append({'x': x, 'y': y, 'w': w, 'h': h, 'do': do, 'tip': tip, 'why': why, 'id': ident, 'layer': parent})

    def under(self):
        """The widget under the pointer; while something is laid over the table, only that answers."""
        x, y = self.pointer()
        live = 'top' if self.is_modal() else 'base'
        if self.finger:
            if self.was_at is not None and abs(x - self.was_at[0]) + abs(y - self.was_at[1]) > .004:
                self.finger = None                           # a hand on the mouse again
            else:
                h = next((h for h in self.hots if h['id'] == self.finger and h['layer'] == live), None)
                if h:
                    return h
        for h in reversed(self.hots):
            if h['id'] == 'shortlog' and isinstance(self.scene, Fight) and not self.busy() and self.scene.body_at(x, y):
                continue                                     # a piece standing behind the log is still a piece you can click
            if h['layer'] == live and h['x'] <= x <= h['x'] + h['w'] and h['y'] - h['h'] <= y <= h['y']:
                return h
        return None

    def keyed(self):
        """What the keyboard can stand on, top to bottom: the panel's open choices, or whatever is laid over the table."""
        top = self.is_modal()
        p = next((h for h in self.hots if h['id'] == 'panel'), None)
        out = [h for h in self.hots if h['do'] and not h['why'] and h['layer'] == ('top' if top else 'base') and (top or p and p['x'] <= h['x'] and p['y'] - p['h'] <= h['y'] <= p['y'])]
        return sorted(out, key=lambda h: (-round(h['y'], 2), h['x']))

    def step(self, n):
        """The next choice down, or up; round again at either end."""
        hs = self.keyed()
        if not hs:
            return
        i = next((i for i, h in enumerate(hs) if h['id'] == self.finger), None)
        self.finger = hs[(0 if n > 0 else -1) if i is None else (i + n) % len(hs)]['id']
        self.was_at = tuple(self.pointer())

    def is_modal(self):
        return bool(self.modal or (self.g.state['Pend'] and not self.busy()))

    def busy(self):
        return bool(self.q or self.wait > 0 or self.die or self.cover or self.film)

    # ================================================================ doing things
    def send(self, cmd):
        """One choice to the game, and its events on the queue."""
        if self.busy():
            return
        if cmd == 'continue':
            return self.load(save.latest())
        g = self.g
        opts = {o['id']: o for o in g.options()}
        o = opts.get(cmd)
        if o and o['why']:
            self.say(o['why'])
            return
        if o is None and str(cmd).partition(':')[0] not in ('go', 'move', 'name'):
            return
        if self.toast:
            self.toast[1] = 0
        self.sound.play({'buy': 'coin', 'sell': 'coin', 'debt': 'coin', 'collect': 'coin', 'turnin': 'coin', 'settle': 'coin', 'card': 'card'}.get(str(cmd).partition(':')[0], 'click'))
        ev = g.do(cmd)
        self.tray = None if cmd.split(':')[0] not in ('swap', 'dash') else self.tray
        self.scroll = self.scroll if g.state['Mode'] == 'create' and cmd.split(':')[0] in ('skill', 'up', 'down', 'swap', 'look', 'mod', 'free') else 0
        self.q += ev
        self.rush = False
        save.write(g.state, 'auto')
        if not self.busy():
            self.sync()
        else:
            self.hud()

    def say(self, s):
        """A line across the middle: why not, or what was saved."""
        if self.toast:
            self.toast[0].removeNode()
        n = self.tipl.attachNewNode('toast')
        w, h = measure(s, .026, .9)
        n.setPos(*((0, 0, 0) if isinstance(self.scene, Fight) else (-.30, -.68, 0)))       # over the board, not over the panel
        paper(n, -w / 2 - .03, .30, w + .06, h + .035, DARK, CREAM)
        Words(n, s, 0, .288, .026, CREAM, .9, 'c')
        self.toast = [n, 2.6]

    def load(self, slot):
        s, hurt = save.read(slot), save.damaged(slot)
        if s is None:
            self.say('That save is damaged, and there is no earlier copy of it. Nothing was changed.' if hurt else 'That slot is empty.')
            return
        self.g = Game(state=s)
        for x in (self.cover, self.film):
            if x:
                x.np.removeNode()
        self.cover, self.film = None, None
        self.q, self.wait, self.die, self.modal, self.tray, self.scroll = [], 0, None, None, None, 0
        self.lines = [l.replace('[ROLL] ', '') for l in s['Log'][-60:]]
        self.drop_scene()
        self.sync(cut=True)
        self.say(('That save was damaged. This is the one before it: %s.' if hurt else 'Back to: %s.') % save.line(s))

    def store(self, slot):
        if self.g.state['Ironman']:
            self.say('Ironman keeps its own save after every choice. There is no other.')
        elif self.g.state['Mode'] == 'welcome':
            self.say('Nothing to save yet.')
        else:
            save.write(self.g.state, slot)
            self.say('Saved: %s.' % save.line(self.g.state))

    # ================================================================ which scene
    def drop_scene(self):
        if self.scene:
            self.scene.drop()
            self.scene = None
        for l in self.labels.values():
            l['np'].removeNode()
        self.labels = {}

    def set_scene(self, kind, *a):
        self.drop_scene()
        self.scene = kind(self, *a)
        self.cam.level()

    @staticmethod
    def fight_key(key):
        b = M['Fights'][key]['Board']
        return {'salt': 'saltfight', 'basin': 'mudfight'}.get(b, b)

    def sync(self, cut=False, covered=False):
        """The table as it now stands: right scene, right pieces, right panel."""
        st = self.g.state
        m = st['Mode']
        back = st.get('Back', 'travel') if m == 'card' else m
        want = {'welcome': Crew, 'party': Crew, 'create': Crew, 'end': Crew, 'hub': TOWNS[st['Town']], 'travel': Road, 'fight': Fight}[back]
        if m == 'card' and st.get('Hall') and (st['Card']['Id'] == 'console' or st['Card']['Id'] == 'after' and not self.g.flag('hall-left')):         # what is said in the hall is read in the hall
            want = Hall
        fresh = type(self.scene) is not want
        if fresh and not cut and not covered and want not in (Crew, Hall) and self.set['anim'] != 'off':
            key = self.fight_key(st['Fight']['Key']) if want is Fight else (st['Town'] if back == 'hub' else st['Map'])
            self.cover = Cover(self.stagel, key, lambda: self.sync(covered=True), self.set['anim'] == 'quick', self.g.state['Act'])
            self.sound.play('page')
            return self.hud()
        if fresh:
            if want is Fight:
                self.set_scene(Fight, self.snap())
            elif want is Hall:
                self.set_scene(Hall, st['Hall'])
            else:
                self.set_scene(want)
            if not cut:
                self.cam.dist, self.cam.pitch = self.cam.dist * 1.25, min(80, self.cam.pitch + 14)
        s = self.scene
        s.hover = None
        if want is Crew:
            if m == 'create':
                s.show([own.draft(st['Draft'])])
            elif st['Party']:
                s.show([c['Standee'] for c in st['Party']])
            else:
                s.show(['torvi', 'bix', 'juniper', 'sable', 'tally'])
        elif back == 'hub':
            s.spots()
        elif want is Road:
            if not s.walk:
                s.at = Vec3(*s.spot(tuple(st['Hex'])))
            s.sync()
        elif want is Fight:
            f = st['Fight']
            s.focus = f['Active'] or s.focus
            for c in st['Party']:
                if c['Id'] in s.pieces:
                    s.hp[c['Id']] = [c['Hp']['cur'], c['Hp']['max']]
                    s.pieces[c['Id']].tip = 1 if c['Hp']['cur'] <= 0 else 0
                    s.goal[c['Id']] = Vec3(*s.stand(f['Pos'][c['Id']]))
            for x in f['Foes']:
                if x['Id'] in s.pieces:
                    s.hp[x['Id']] = [max(0, x['Hp']), x['Max']]
                    s.pieces[x['Id']].tip = 1 if x['Hp'] <= 0 or (x.get('Status') or {}).get('fled') else 0
                    s.goal[x['Id']] = Vec3(*s.stand(f['Pos'][x['Id']], x['Size']))
            s.eyes()
        dark = back == 'hub' and (st['Card'] or {}).get('Id') == 'garden' or want is Fight and st['Fight']['Key'] == 'garden'      # Dexter: "by dark", in full daylight
        s.root.setColorScale(*((.74, .76, .92, 1) if dark and want is Fight else (.46, .50, .72, 1) if dark else (1, 1, 1, 1)))
        if cut:
            s.update(0)
            self.cam.update(0, True)
        w = 'still' if (want is Fight and s.under) else (st['Weather'] if want in (Road, Fight) else 'still')
        k = .45 if want is Road and st['Night'] or dark and want is not Fight else 1.0
        if want is Fight:
            w = s.sky
        window.color = (*(c * k for c in SKY[w]), 1)
        self.mood()
        self.hud()

    def snap(self):
        """A fight board from a save."""
        f = self.g.state['Fight']
        return {'Key': f['Key'], 'Board': f['Board'], 'Pos': f['Pos'], 'Foes': f['Foes'], 'Hp': {c['Id']: [c['Hp']['cur'], c['Hp']['max']] for c in self.g.state['Party']}, 'Watch': f['Watch'], 'Crates': [dict(k) for k in f.get('Crates', [])], 'Cut': f.get('Cut', False),
                'Tanks': [dict(k) for k in f.get('Tanks', [])], 'Valve': f.get('Valve', ''), 'Ash': f.get('Ash', 0), 'Allies': [dict(a) for a in f.get('Allies', [])], 'Doors': list(f.get('Doors', [])), 'Hiss': list(f.get('Hiss', []))}

    # ================================================================ playing the events
    def play(self, e):
        """Show one event. Returns the seconds it takes at normal speed."""
        t, s = e['t'], self.scene
        fight = s if isinstance(s, Fight) else None
        if t == 'log':
            self.lines.append(e['text'].replace('[ROLL] ', ''))
            del self.lines[:-60]
            return 0
        if t == 'scene':
            self.show_film(e['id'])
            return 0
        if t == 'mode' and e.get('fight') and not e.get('ready') and self.set['anim'] != 'off':
            self.q.insert(0, dict(e, ready=True))
            self.cover = Cover(self.stagel, self.fight_key(e['fight']['Key']), lambda: None, self.set['anim'] == 'quick', self.g.state['Act'])
            self.sound.play('page')
            return 0
        if t == 'mode' and e.get('fight'):
            self.set_scene(Fight, e['fight'])
            self.mood()
            self.cam.dist, self.cam.pitch = 26, 74
            self.scene.eyes(False)
            self.hud()
            self.banner(M['Boards'][e['fight']['Board']]['Name'])
            return 1.0
        if t == 'march' and isinstance(s, Road):
            s.walk.append(tuple(e['to']))
            self.sound.play('step', 1, .12)
            s.lines()
            return .34
        if t == 'weather':
            if isinstance(s, Road):
                s.weather(e['kind'])
                window.color = (*SKY[e['kind']], 1)
            if e['kind'] == 'acid':
                self.sound.play('thunder')
            self.banner(('Weather, d6: %d. ' % e['face'] if e['face'] else '') + M['Weather'][e['kind']]['Name'], 'sky_' + e['kind'])
            return .9
        if t == 'die':
            if e.get('stage') or e['sides'] == 4:
                self.throw(e)
                return 0
            if fight and e['who'] in fight.at:
                self.float(e['who'], '%s%s' % (e['total'], '' if e.get('need') is None else ' against %d' % e['need']), CREAM, .032, .0)
                return .42
            return 0
        if t == 'rads':
            self.sound.play('sizzle')
            return 0
        if t == 'card':
            self.sound.play('card')
            return 0
        if t == 'level':
            c = self.g.hero(e['who'])
            if c and not any(x['t'] == 'level' for x in self.q):         # one fanfare for the crew, not one a head
                self.sound.play('level')
                self.banner('Level %d' % e['n'])
                return 1.1
            return 0
        if t == 'grit':
            self.sound.play('grit')
            if fight and e['who'] in fight.at:
                self.float(e['who'], 'Steady Hand +5', (.98, .80, .36, 1), .03, .06)
            return .35
        if fight is None:
            return 0
        w = e.get('who')
        if t == 'round':
            self.banner('Round %d' % e['n'])
            return .55
        if t == 'turn':
            fight.focus = w
            fight.eyes(False)
            if w in fight.pieces:
                fight.pieces[w].ring.show()
            self.hud()
            return .22
        if t == 'step' and w in fight.goal:
            size = fight.pieces[w].size
            fight.goal[w] = Vec3(*fight.stand(e['to'], size))
            self.sound.play('step', 1, .15)
            return .13
        if t == 'attack':
            a, b = fight.pieces.get(w), fight.pieces.get(e['target'])
            if a and b:
                if not e['ranged']:
                    a.lunge = (e['target'], fight.t)
                else:
                    self.tracer(fight.at[w], fight.at[e['target']], a.h, b.h)
                self.sound.play(('shot' if self.loud(w) else 'bow') if e['ranged'] else ('hit' if e['hit'] else 'miss'), 1, .08)
                if e['crit'] and e['hit']:
                    self.sound.play('crit')
                elif e['ranged'] and e['hit']:
                    self.sound.play('hit', .7, .1)
                if e['hit']:
                    b.flash = 1.0
                    fight.hp[e['target']][0] = max(0, fight.hp[e['target']][0] - e['n'])
                    self.float(e['target'], '%s-%d' % ('Critical ' if e['crit'] else '', e['n']), (1, .36, .24, 1), .052 if e['crit'] else .044, 0)
                else:
                    self.float(e['target'], 'Miss', (.90, .88, .84, 1), .032, 0)
            return .5
        if t == 'hp' and w in fight.hp:
            fight.hp[w][0] = max(0, min(fight.hp[w][1], fight.hp[w][0] + e['n']))
            self.float(w, '%+d' % e['n'], (.56, .94, .44, 1) if e['n'] > 0 else (.86, .96, .36, 1), .04, 0)
            return .35
        if t == 'down' and w in fight.pieces:
            fight.pieces[w].tip = 1
            fight.hp[w][0] = 0
            self.sound.play('down')
            return .45
        if t == 'rest' and w in fight.pieces:                    # off shift: the lamp goes down, and it stays on its feet
            fight.pieces[w].rest = True
            fight.hp[w][0] = 0
            return .3
        if t == 'stand' and w in fight.pieces:
            fight.pieces[w].tip = 0
            fight.hp[w][0] = 1
            return .4
        if t == 'haul':
            fight.goal[w] = Vec3(*fight.stand(e['path'][-2]))
            fight.haul(e['n'], e['path'][-1])
            self.sound.play('haul')
            return .7
        if t == 'crate':
            self.sound.play('sizzle', .7, .1)
            a = fight.crate_at[e['n']][0]
            self.float_at((a.x, a.y + .8, a.z), 'Lost' if e['gone'] else '-%d' % e['d'], (.80, .95, .40, 1), .034)
            if e['gone']:
                fight.lose_crate(e['n'])
            return .3
        if t == 'wire':
            self.sound.play('spark')
            fight.spark()
            self.float(w, 'The wire', (1, .86, .36, 1), .04, 0)
            return .5
        if t == 'arrive':
            x = e['foe']
            fight.put(x['Id'], 'standee_' + x['Standee'], 'foe', x['Size'], e['at'], x['Name'], [x['Hp'], x['Max']])
            self.sound.play('arrive', .9, .08)
            self.float(x['Id'], x['Name'], (1, .70, .40, 1), .030, 0)
            self.hud()
            return .5
        if t == 'tank':
            a = fight.tanks[e['n']].getPos()
            fight.pieces[w].lunge = (w, fight.t)
            self.sound.play('drink', .9, .1)
            self.float_at((a[0], a[1] + 1.1, a[2]), 'Dry' if e['gone'] else '-%d' % e['d'], (.56, .86, .95, 1), .04)
            if e['gone']:
                fight.dry_tank(e['n'])
            return .45
        if t == 'valve':
            fight.valve(e['how'])
            self.sound.play('wheel')
            self.banner('The Seam is shut' if e['how'] == 'shut' else 'The capacitor is out')
            return 1.1
        if t == 'ash':
            fight.rise(e['n'])
            self.sound.play('ash')
            self.banner('The ash is rising')
            return 1.0
        if t == 'steam':
            fight.blow(e['cells'])
            self.sound.play('steam')
            return .55
        if t == 'doors':
            fight.turn_doors(e['cells'])
            self.sound.play('doors')
            self.banner('The bulkheads turn')
            return .7
        if t == 'hiss':
            fight.hiss(e['cells'])
            self.sound.play('hiss', .8)
            return .25
        if t == 'book':
            self.sound.play('bell')
            self.banner('A mark in the shift book: %d of %d' % (e['n'], BOOK) if e['n'] < BOOK else 'Off shift')
            return 1.0
        if t == 'watch':
            self.float(w, 'Holding the shot', (1, .55, .45, 1), .028, 0)
            return .35
        if t == 'area':
            self.float(w, e['name'], (.86, .70, 1, 1), .036, 0)
            return .5
        if t == 'fight_end':
            self.hud()
            self.sound.tune('')
            self.sound.play('lose' if e['result'] == 'lost' else ('page' if e['result'] == 'fled' else 'win'))
            self.banner({'won': 'The board is yours', 'talked': 'Weapons down', 'fled': 'Away', 'lost': 'Everything goes dark'}[e['result']])
            return 1.3
        return 0

    def loud(self, who):
        """Does this shooter go bang? Bows, bolts and minds do not."""
        c = self.g.hero(who)
        w = ((c.get('Equipped') or {}).get('weapon') or '') if c else 'rifle'
        return not any(k in w.lower() for k in ('bow', 'sling', 'knife', 'spear')) and bool(w)

    def float(self, who, s, col, size, up):
        p = self.scene.at[who]
        self.float_at((p.x, p.y + self.scene.pieces[who].h + .25 + up * 6, p.z), s, col, size)

    def float_at(self, at, s, col, size):
        n = self.low.attachNewNode('float')
        w, h = measure(s, size)
        paper(n, -w / 2 - .012, .0, w + .024, h + .008, (.10, .08, .07, .80), None, shadow=0)
        Words(n, s, 0, -.002, size, col, align='c', bold=True)
        self.floats.append([n, at, 0.0, .95])

    def tracer(self, a, b, ha, hb):
        s = Soup()
        for i in range(7):
            k = (i + .5) / 7
            x, y, z = a.x + (b.x - a.x) * k, a.y + ha * .55 + (b.y + hb * .5 - a.y - ha * .55) * k, a.z + (b.z - a.z) * k
            s.box(x - .045, y - .045, z - .045, x + .045, y + .045, z + .045, (1, .92, .62, 1))
        self.floats.append([s.node(self.scene.root), None, 0.0, .28])

    def banner(self, s, pic=None):
        n = self.tipl.attachNewNode('banner')
        w, h = measure(s, .044)
        x = -w / 2 - (.05 if pic else 0)
        paper(n, x - .04, .245, w + .08 + (.10 if pic else 0), h + .045, PAPER, INK)
        if pic:
            picture(n, pic, x - .02, .24, .085, .085)
            x += .085
        Words(n, s, x, .226, .044, RUST, bold=True)
        self.floats.append([n, None, 0.0, 1.05])

    def throw(self, e):
        """A real die on the tray: about three quarters of a second, and a click ends it."""
        self.sound.play('dice', 1, .08)
        n = self.tipl.attachNewNode('die')
        a = window.aspect_ratio
        cx = -.18 if a > 1.5 else -.10
        paper(n, cx - .29, .27, .58, .50, (.30, .19, .13, .97), (.80, .62, .29, 1), .008, .03)
        lab = Words(n, e['label'], cx, -.115, .024, CREAM, .52, 'c')
        body = n.attachNewNode('body')
        body.setPos(cx, .085, 0)
        body.setScale(.115 if e['sides'] == 20 else .13)
        self.solid(body, e['sides'])
        self.die = {'np': n, 'body': body, 'e': e, 't': 0.0, 'cx': cx, 'done': False, 'lab': lab, 'spin': (random.uniform(500, 900), random.uniform(400, 800))}

    @staticmethod
    def solid(parent, sides):
        if sides == 4:
            v = [(0, 1.1, 0), (-.95, -.6, -.55), (.95, -.6, -.55), (0, -.6, 1.05)]
            f = [(0, 1, 2), (0, 2, 3), (0, 3, 1), (1, 3, 2)]
        else:
            p = (1 + math.sqrt(5)) / 2
            v = [(-1, p, 0), (1, p, 0), (-1, -p, 0), (1, -p, 0), (0, -1, p), (0, 1, p), (0, -1, -p), (0, 1, -p), (p, 0, -1), (p, 0, 1), (-p, 0, -1), (-p, 0, 1)]
            v = [tuple(c / 1.9 for c in q) for q in v]
            f = [(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6), (7, 1, 8), (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1)]
        s = Soup()
        for i, q in enumerate(f):
            a, b, c = (v[k] for k in q)
            k = .62 + .38 * ((i * 7) % 11) / 11
            n = len(s.v)
            s.v += [(a, (.05, .04, .04, 1), (0, 0)), (b, (.05, .04, .04, 1), (0, 0)), (c, (.05, .04, .04, 1), (0, 0))]
            m = [sum(z) / 3 for z in zip(a, b, c)]
            s.v += [(tuple(m[j] * 1.012 + (z[j] - m[j]) * .93 for j in range(3)), (.80 * k, .34 * k, .18 * k, 1), (0, 0)) for z in (a, b, c)]
            s.t += [(n, n + 1, n + 2), (n + 3, n + 4, n + 5)]
        q = s.node(parent)
        q.setTwoSided(False)
        q.setAttrib(CullFaceAttrib.make(CullFaceAttrib.MCullCounterClockwise))

    def die_step(self, dt):
        d = self.die
        d['t'] += dt * min(self.speed(), 12)
        e, spin = d['e'], .62
        if d['t'] < spin:
            k = 1 - (d['t'] / spin) ** 2 * .75
            d['body'].setHpr(d['body'].getHpr() + (d['spin'][0] * dt * k, d['spin'][1] * dt * k, 0))
            d['body'].setPos(d['cx'] + math.sin(d['t'] * 13) * .05 * k, .085 + abs(math.sin(d['t'] * 15)) * .06 * k, 0)
        elif not d['done']:
            d['done'] = True
            self.sound.play('dice_land')
            n = d['np']
            Words(n, str(e['face']), d['cx'], .135, .092, WHITE, align='c', bold=True)
            if e.get('need') is not None:
                ok = e['ok']
                s = '%d with everything added. It needs %d.' % (e['total'], e['need'])
                Words(n, s, d['cx'], -.115 - d['lab'].h - .008, .022, CREAM, .54, 'c')
                paper(n, d['cx'] - .11, .258, .22, .05, GLOW if ok else RED, None, shadow=0)
                Words(n, 'Yes' if ok else 'No', d['cx'], .252, .034, WHITE, align='c', bold=True)
            else:
                Words(n, '%d in all' % e['total'], d['cx'], -.115 - d['lab'].h - .008, .026, CREAM, align='c', bold=True)
        if d['t'] > spin + 1.15:
            d['np'].removeNode()
            self.die = None
            if not self.q:
                self.after()

    def after(self):
        """The last event has been shown."""
        self.wait, self.rush = 0, False
        self.sync()

    # ================================================================ every frame
    def update(self):
        import ursina
        dt = min(.1, ursina.time.dt_unscaled)
        if not self.ready:
            self.load_some()
            return
        a = round(window.aspect_ratio, 3)
        if a != self.aspect:
            self.aspect = a
            self.hud()
        self.sound.update(dt)
        if self.film:
            if not self.film.update(dt):
                self.end_film()
        if self.cover:
            c = self.cover
            if not c.update(dt):
                self.cover = None
                self.over = None
                if not self.q and self.wait <= 0:
                    self.hud()
        off = self.scene.offset if self.scene else 0
        lens = self.app.camLens
        lens.setFilmOffset(lens.getFilmSize()[0] * off * .5 * min(1.0, 1.1 / a * 1.45), 0)
        if self.die:
            self.die_step(dt)
        elif self.film or self.cover:
            pass
        elif self.wait > 0:
            self.wait -= dt * self.speed()
            if self.wait <= 0 and not self.q:
                self.after()
        n = 0
        while self.q and self.wait <= 0 and not self.die and not self.film and (not self.cover or self.cover.out or self.cover.frames >= 5 and self.q[0].get('ready')) and n < 60:
            n += 1
            self.wait = self.play(self.q.pop(0))
            if self.wait == 0 and not self.q and not self.die and not self.film and not self.cover:
                self.after()
        if self.scene:
            self.scene.update(dt)
        self.cam.update(dt)
        self.floaters(dt)
        if isinstance(self.scene, Fight):
            self.tags()
            self.crate_tags()
            self.tank_tags()
        elif isinstance(self.scene, Hub):
            self.signs()
        self.look()
        if self.toast:
            self.toast[1] -= dt
            if self.toast[1] <= 0:
                self.toast[0].removeNode()
                self.toast = None

    def floaters(self, dt):
        for f in self.floats[:]:
            f[2] += dt * min(4, self.speed())
            if f[2] >= f[3]:
                f[0].removeNode()
                self.floats.remove(f)
            elif f[1]:
                p = self.screen((f[1][0], f[1][1] + f[2] * .5, f[1][2]))
                if p:
                    f[0].setPos(p[0], p[1], 0)

    def look(self):
        """What the pointer is on: a widget, a hex, a square or a piece."""
        h = self.under()
        what = None
        if h is None and self.scene and not self.is_modal() and not self.busy():
            if isinstance(self.scene, Fight):
                x, y = self.pointer()
                what = self.scene.body_at(x, y) or self.scene.point(self.ray)
            else:
                what = self.scene.point(self.ray)
        if self.scene and what != self.scene.hover and not self.busy():
            self.scene.hover = what
            if isinstance(self.scene, Fight):
                self.scene.eyes()
            elif isinstance(self.scene, Road):
                self.scene.lines()
        key = (h['id'], h['x'], h['y'], h['tip'], h['why']) if h else ('w', str(what), self.g.state['Mode'])
        if key != self.over:
            self.over = key
            self.draw_tip(h, what)

    def draw_tip(self, h, what):
        if self.tip_np:
            self.tip_np.removeNode()
            self.tip_np = None
        s, rows = '', None
        if h:
            s = '\n'.join(x for x in (h['tip'], h['why']) if x)
        elif what is not None and isinstance(self.scene, Road) and self.g.state['Mode'] == 'travel':
            pr = self.g.preview(what)
            s = pr['text'] + ('' if pr['cost'] is None or self.g.state['Sel'] == list(what) else '\nClick to choose it.')
        elif what is not None and isinstance(self.scene, Fight):
            if self.tray != 'foe:%s' % (what,):              # its tray is open and says all of this; the tip lay on top of the first button
                s, rows = self.fight_tip(what)
        n = self.tipl.attachNewNode('hovertip')
        self.tip_np = n
        if h and h['do']:
            paper(n, h['x'] - .004, h['y'] + .004, h['w'] + .008, h['h'] + .008, (0, 0, 0, 0), None, shadow=0)
            self.frame(n, h['x'] - .003, h['y'] + .003, h['w'] + .006, h['h'] + .006, AMBER if not h['why'] else GREY)
        if not s:
            return
        size = .0215
        w, hh = measure(s, size, .46)
        extra = .052 if rows else 0
        w = max(w, .06 * len(rows)) if rows else w
        a = window.aspect_ratio / 2 - (0 if h or isinstance(self.scene, Fight) else .73)      # a tip about the board stays off the panel
        x, y = self.pointer()
        px = x + .022 if x + .03 + w < a - .02 else x - w - .05
        if h:                                                # beside the widget, never on top of it
            px = h['x'] - w - .04 if h['x'] - w - .05 > -a else min(h['x'], a - w - .045)
            y = h['y'] if h['x'] - w - .05 > -a else h['y'] + hh + .035
            if h['y'] < -.33:                                # over the bar: above it, so the next button stays in sight
                px, y = max(-a + .02, min(h['x'], a - w - .045)), h['y'] + hh + (.079 if isinstance(self.scene, Fight) else .040)      # and above the line that says who acts
        py = min(.488, max(-.485 + hh + extra + .03, y + (.0 if h else .02)))
        if not h and isinstance(self.scene, Fight):          # the board's own tips stay off that line too
            py = max(py, -.342 + hh + .022 + extra)
        paper(n, px, py, w + .034, hh + .022 + extra, DARK, (.78, .70, .58, 1), .002, .009)
        for i, (pic, _) in enumerate(rows or []):
            picture(n, pic, px + .012 + i * .056, py - .010, .046, .046)
        Words(n, s, px + .013, py - .009 - extra, size, CREAM, .46)

    def frame(self, parent, x, y, w, h, col, t=.0045):
        for a, b, c, d in ((x, y, w, t), (x, y - h + t, w, t), (x, y, t, h), (x + w - t, y, t, h)):
            paper(parent, a, b, c, d, col, None, r=.002, shadow=0)

    def fight_tip(self, what):
        g, s = self.g, self.scene
        f = g.state['Fight']
        if not f:
            return '', None
        me = g.hero(f['Active'])
        if isinstance(what, str):
            x = next((x for x in f['Foes'] if x['Id'] == what), None)
            if what in s.friends:
                a = next(a for a in f['Allies'] if a['Id'] == what)
                return '%s is with you, and %s.' % (a['Name'], M['Allies'][a['Key']]['Note']), None
            if x is None:
                c = g.hero(what)
                can = [o for o in g.options() if o['id'] == 'pick:' + what]
                return g.unit_line(c) + ('\nClick: %s acts first.' % c['Name'] if can else ''), None
            t = '%s: HP %d of %d, AC %d. Hits for %s, reach %d.' % (x['Name'], x['Hp'], x['Max'], x['Ac'], x['Dmg'], x['Range'])
            rows = []
            if what in f['Watch']:
                t += '\nHolding a shot on the red squares.'
                rows.append(('badge_overwatch', ''))
            sore = g.hero(f.get('Sore', {}).get(what))
            if sore and sore['Hp']['cur'] > 0:
                t += '\nIt has not forgotten that %s hurt it last.' % sore['Name']
            if me and me['Hp']['cur'] > 0:
                o = g.foe_odds(x, me)
                if not o['why']:
                    t += '\nIt would hit %s %d%% of the time from there.' % (me['Name'], o['pct'])
                got = self.on_foe(what)
                if len(got) > 1:
                    t += '\nClick to choose: ' + ', '.join('%s %d%%' % (o['label'].split(' with ')[-1], o['pct'] or 0) for o in sorted(got, key=lambda o: -(o['pct'] or 0))) + '.'
                elif got:
                    t += '\nClick: ' + got[0]['label'] + (', %d%%' % got[0]['pct'] if got[0]['pct'] is not None else '') + '. ' + got[0]['tip']
                else:
                    no = [o for o in g.options() if o['group'] == 'Fight' and o['id'].endswith(':' + what) and o['why']]
                    if no:
                        t += '\n' + no[0]['why']
                        up = g.step_up(me, what)
                        if up:
                            t += '\nClick: walk up to it, %d square%s, then %d%%.' % (up[1], '' if up[1] == 1 else 's', up[2])
            return t, rows or None
        c = next((k for k in g.tanks() if tuple(k['At']) == tuple(what)), None) if isinstance(what, tuple) else None
        if c:
            return 'A rain tank: %s They come for these. Stand beside it, and they have to get past you.' % ('dry.' if c['Gone'] else '%d of %d left in it. Half cover, +2 AC.' % (c['Hp'], TANK_HP)), None
        if s.bd.at(*what) == 'C':
            near = me is not None and g.by_console(me['Id'])
            return 'The console, and the shift book: %d of %d marks. ' % (f.get('Book', 0), BOOK) + ('Click: make a mark, with your action. One a round.' if near else 'Click to walk up to it. A mark takes your action. At four the Governor goes off shift.'), None
        if what == g.valve_at():
            how = f.get('Valve')
            if how:
                return 'The wheel. ' + ('It is shut, and the Glow has gone out of the floor.' if how == 'shut' else 'The cradle is empty. The ash is coming up.'), None
            near = me is not None and B.dist(g.pos(me['Id']), what) <= 1
            return 'The wheel, and the Relay Capacitor in its cradle. ' + ('Click: what you can do here.' if near else 'Click to walk up to it. It takes your action: shut the Seam, or take the capacitor.'), None
        c = self.crate_on(what)
        if c:
            got = [o for o in g.options() if o['id'] == 'haul:%d' % c['N']]
            dry = g.bd().roofed(*c['At'])
            t = '%s: %d of 6 left in it.%s' % (c['Name'][:1].upper() + c['Name'][1:], c['Hp'], ' Dry.' if dry else ' The rain takes 1d4 a round.')
            if got:
                t += '\n' + (got[0]['why'] or 'Click: haul it. ' + got[0]['tip'])
            elif not dry and me:
                t += '\nStand next to it to haul it.'
            return t, None
        l = s.look
        k = s.bd.at(*what)
        name = {'#': {'toll': 'Booth wall', 'switch': 'Railcar', 'fence': 'Fence post', 'spire': 'The wall of the hall'}.get(f['Board'], 'Wall') + ': full cover, +5 AC to whoever is behind it.', 'P': 'Bulkhead: full cover, +5 AC. It turns every second round.' if f.get('Doors') else 'Pier: full cover, +5 AC.', 'v': 'A steam grate.', 'c': 'Wreck: half cover, +2 AC.', 'b': 'Low wall: half cover, +2 AC.', 'B': 'Low wall: half cover, +2 AC.', '^': 'The deck, one tier up: +2 to shoot down.',
                'g': 'Glass shelf, one tier up: +2 to shoot down.', '/': 'Ramp.', '%': 'Ramp, from one tier up to two.', '=': 'The rim, two tiers up: +2 to shoot down.', 'J': 'The gantry, two tiers up: +2 to shoot down.',
                '*': 'Lit floor. ' + ('The Seam is shut, and it is only floor.' if f.get('Valve') == 'shut' else 'Ending a turn here burns for %s, with a CON save against the Glow. Walking across is fine.' % FLOOR), 'r': 'Under a roof.', 'H': 'The hauler: full cover, +5 AC.', 'k': 'A crate: half cover, +2 AC.', 'w': 'The trip-wire. It goes off once, %s.' % ('and it has' if f.get('Cut') else '1d6, or 2d6 through a machine')}.get(k, 'Open ground.')
        if g.steamed(what):
            name += ' Hissing: whoever stands here at the top of the next round takes %s.' % STEAM
        if f.get('Ash') and g.ash_over(what):
            name += ' Under the ash: ending a turn here is %s.' % ASH_RISES
        if not l:
            return name, None
        rows = []
        t = '%s\n%d square%s%s.' % (name, l['cost'], '' if l['cost'] == 1 else 's', ', and your action: a dash' if l['dash'] else '')
        if l['cover']:
            rows.append(('badge_cover_full' if l['cover'] == B.FULL else 'badge_cover_half', ''))
            t += ' Cover here: +%d AC from one side.' % l['cover']
        if l['high']:
            rows.append(('badge_high', ''))
        if l['roof']:
            rows.append(('badge_roof', ''))
        if l['watched']:
            rows.append(('badge_overwatch', ''))
            t += '\nCrosses ground watched by %s.' % ' and '.join(s.names[w] for w in l['watched'])
        by = {}                                                 # one line for each weapon: four lines that all end in (Hunting bow) hid half the hall
        for ident, pct, how in sorted(l['hits'], key=lambda h: -h[1])[:6]:
            by.setdefault(how, []).append('%s %d%%' % (s.names[ident], pct))
        for how, who in by.items():
            t += '\nFrom here, %s: %s.' % (how, ', '.join(who))
        return t, rows or None

    def crate_on(self, cell):
        return next((k for k in self.g.crates() if not k['Gone'] and tuple(k['At']) == tuple(cell)), None) if isinstance(cell, tuple) else None

    def on_foe(self, ident):
        """What the active hero can do to this foe now, best odds first, basic attacks before spent-on powers."""
        o = [o for o in self.g.options() if o['group'] in ('Fight', 'Skill') and o['id'].split(':')[0] in ('atk', 'pow') and o['id'].endswith(':' + ident) and not o['why']]
        return sorted(o, key=lambda o: (o['group'] != 'Fight', -(o['pct'] or 0)))

    # ------------------------------------------------ labels that follow the pieces
    def tags(self):
        s, g = self.scene, self.g
        f = g.state['Fight']
        me = g.hero(f['Active']) if f and not self.busy() else None
        for i, p in s.pieces.items():
            if i in s.friends:
                continue
            hp, full = s.hp[i]
            pct = badge = None
            if me and me['Hp']['cur'] > 0 and p.side == 'foe' and not p.tip and not f['Acted'].get(me['Id']):
                got = self.best_odds.get(i) if getattr(self, 'best_odds', None) else None
                if got:
                    pct, badge = got
            key = (hp, full, pct, badge, bool(p.tip), i in (f or {}).get('Watch', {}))
            l = self.labels.get(i)
            if l is None or l['key'] != key:
                if l:
                    l['np'].removeNode()
                n = self.low.attachNewNode('tag')
                self.labels[i] = l = {'np': n, 'key': key}
                if not p.tip:
                    w = .085 if p.size == 1 else .12
                    paper(n, -w / 2, 0, w, .013, (.12, .09, .08, 1), None, r=.004, shadow=0)
                    k = max(0, hp / max(1, full))
                    if k > 0:
                        paper(n, -w / 2 + .002, -.002, (w - .004) * k, .009, (GLOW if k > .5 else (AMBER if k > .25 else RED)) if p.side == 'hero' else RED, None, r=.003, shadow=0)
                    if pct is not None:
                        paper(n, -.036, .044, .072, .036, PAPER, INK, .0022, .008, 0)
                        Words(n, '%d%%' % pct, 0, .041, .025, INK, align='c', bold=True)
                    over = [b for b in (badge if pct is not None else None, 'badge_overwatch' if key[-1] else None) if b]
                    for k, b in enumerate(over):                  # above its own number, never over the number next door
                        picture(n, b, (k - len(over) / 2) * .040, .082 if pct is not None else .044, .040, .040)
                    l['top'] = .335 - (.036 if over and pct is not None else 0)
            a = s.at[i]
            q = self.screen((a.x, a.y + p.h + .16, a.z)) if not p.tip else None
            if q:
                l['np'].show()
                l['np'].setPos(q[0], min(q[1], l.get('top', .335)), 0)     # never behind the strip
            else:
                l['np'].hide()

    def tank_tags(self):
        """How much is left in each tank, over the tank."""
        s = self.scene
        for n, node in s.tanks.items():
            k = next((k for k in self.g.tanks() if k['N'] == n), None)
            i, key = 'tank%d' % n, (k['Hp'], k['Gone']) if k else None
            l = self.labels.get(i)
            if l is None or l['key'] != key:
                if l:
                    l['np'].removeNode()
                q = self.low.attachNewNode('tag')
                self.labels[i] = l = {'np': q, 'key': key}
                if k:
                    paper(q, -.046, 0, .092, .015, (.12, .09, .08, 1), None, r=.004, shadow=0)
                    if k['Hp'] > 0:
                        paper(q, -.044, -.002, .088 * k['Hp'] / TANK_HP, .011, (.36, .72, .86, 1), None, r=.003, shadow=0)
            a = node.getPos()
            p = self.screen((a[0], a[1] + 1.30, a[2])) if k and not self.cover else None
            if p:
                l['np'].show()
                l['np'].setPos(p[0], min(p[1], .335), 0)
            else:
                l['np'].hide()

    def crate_tags(self):
        s = self.scene
        for n, (at, _) in s.crate_at.items():
            k = next((k for k in self.g.crates() if k['N'] == n), None)
            i = 'crate%d' % n
            dry = bool(k) and self.g.bd().roofed(*k['At'])
            key = (k['Hp'], k['Gone'], dry) if k else None
            l = self.labels.get(i)
            if l is None or l['key'] != key:
                if l:
                    l['np'].removeNode()
                q = self.low.attachNewNode('tag')
                self.labels[i] = l = {'np': q, 'key': key}
                if k and not k['Gone']:
                    paper(q, -.036, 0, .072, .013, (.12, .09, .08, 1), None, r=.004, shadow=0)
                    paper(q, -.034, -.002, .068 * k['Hp'] / 6.0, .009, BLUE if dry else AMBER, None, r=.003, shadow=0)
                    picture(q, 'badge_roof' if dry else 'sky_acid', -.018, .044, .036, .036)
            p = self.screen((at.x, at.y + .95, at.z)) if k and not k['Gone'] else None
            if p and (not self.busy() or not self.cover):
                l['np'].show()
                l['np'].setPos(p[0], min(p[1], .335), 0)
            else:
                l['np'].hide()

    def count_odds(self):
        """The best plain shot at each foe from where the hero stands, with its shield."""
        g = self.g
        f = g.state['Fight']
        self.best_odds = {}
        me = g.hero(f['Active']) if f else None
        if me is None or me['Hp']['cur'] <= 0:
            return
        for x in g.foes_up():
            got = [o for a in g.attacks(me) if not a.get('Power') for o in [g.odds(me, a, x)] if not o['why']] or [o for a in g.attacks(me) for o in [g.odds(me, a, x)] if not o['why']]
            if got:
                o = max(got, key=lambda o: o['pct'])
                self.best_odds[x['Id']] = (o['pct'], 'badge_flanked' if o['flank'] else {5: 'badge_cover_full', 2: 'badge_cover_half'}.get(o['cover']))

    def signs(self):
        """The places in a town carry their names, and a click on a name is a visit."""
        st = self.g.state
        show = st['Mode'] == 'hub' and not st['Place'] and not st['Shop'] and not self.is_modal()
        if not show:
            for l in self.labels.values():
                l['np'].hide()
            return
        self.hots = [h for h in self.hots if not h['id'].startswith('sign:')]
        for k, (x, z) in self.scene.SPOTS.items():
            name = M['Hub'][k][0]
            w, _ = measure(name, .025)
            if k not in self.labels:
                n = self.low.attachNewNode('sign')
                paper(n, -w / 2 - .02, .031, w + .04, .062, PAPER, INK)
                Words(n, name, 0, .0175, .025, INK, align='c', bold=True)
                self.labels[k] = {'np': n, 'key': k}
            p = self.screen((x, self.scene.HIGHSIGN.get(k, 1.9), z))
            if not p:
                self.labels[k]['np'].hide()
            else:
                a = window.aspect_ratio / 2                  # clear of the plates on one side and the panel on the other
                p = (max(-a + .34 + w / 2, min(a - .76 - w / 2, p[0])), min(.36, p[1]))
                self.labels[k]['np'].show()
                self.labels[k]['np'].setPos(p[0], p[1], 0)
                self.hots.insert(0, {'x': p[0] - w / 2 - .02, 'y': p[1] + .031, 'w': w + .04, 'h': .062, 'do': lambda k=k: self.send('place:' + k), 'tip': M['Hub'][k][1], 'why': '', 'id': 'sign:' + k, 'layer': 'base'})

    # ================================================================ the paper on the glass
    def button(self, parent, x, y, w, h, label, do, tip='', why='', ident='', size=.024, fill=KRAFT, col=INK, align='l', sub='', pic=None, bold=False, lay='base', subcol=None):
        paper(parent, x, y, w, h, SHUT if why else fill, FAINT if why else INK, .0024, .010, .004)
        pad = .016
        if pic:
            k = min(h - .012, .07)
            picture(parent, pic, x + .008, y - (h - k) / 2, k, k, (1, 1, 1, .45) if why else WHITE)
            pad += k
        tw = w - pad - .014
        _, th = measure(label, size, tw)
        sh = measure(sub, .0185, tw)[1] if sub else 0
        ty = y - (h - th - sh) / 2 + .002
        c = (.42, .39, .36, 1) if why else col
        Words(parent, label, x + (pad if align == 'l' else w / 2), ty, size, c, tw, align, bold)
        if sub:
            Words(parent, sub, x + (pad if align == 'l' else w / 2), ty - th, .0185, (.60, .22, .14, 1) if why else subcol or FAINT, tw, align)
        self.hot(x, y, w, h, do, tip, '' if sub == why else why, ident, lay)

    def hud(self):
        for l in (self.base, self.top):
            for n in l.getChildren():
                n.removeNode()
        self.hots, self.over = [], None
        if self.tip_np:
            self.tip_np.removeNode()
            self.tip_np = None
        if not self.ready:
            return
        st = self.g.state
        a = window.aspect_ratio / 2
        in_fight = isinstance(self.scene, Fight)
        if in_fight:
            self.count_odds()
        if st['Party'] and st['Mode'] not in ('welcome', 'party', 'create', 'end') or in_fight:
            self.plates(a, in_fight)
        if in_fight:
            self.fight_hud(a)
        else:
            if st['Mode'] in ('hub', 'travel', 'card'):
                self.status(a)
            if st['Mode'] == 'create' and st['Draft']:
                self.so_far(a)
            if not (self.busy() and st['Mode'] == 'fight'):
                self.panel(a)
        self.corner(a)
        if not self.modal and not in_fight and st['Mode'] not in ('welcome', 'party', 'create', 'end'):
            self.table_legend(a)
        if self.modal:
            getattr(self, 'show_' + self.modal)(a)
        elif st['Pend'] and not self.busy():
            self.show_pend(a)

    def table_legend(self, a):
        """0.4.8 (P1_GEM-735): compact 1-line camera and control legend on the 3D table."""
        line = 'Click a standee or spot to act  |  Drag to turn table  |  Scroll to zoom  |  F1 Help'
        lw, lh = measure(line, .018)
        lx, ly = -a + .014, -.452
        paper(self.base, lx, ly, lw + .028, lh + .016, (.09, .08, .07, .86), GOLD, .0018, .006, 0)
        Words(self.base, line, lx + .014, ly - .006, .018, CREAM)

    def toggle_start_dice(self):
        """0.4.8 (P1_GEM-735): toggle Own-Dice right on the 3D start card."""
        st = self.g.state
        st['Dice'] = 'own' if st.get('Dice', 'app') == 'app' else 'app'
        self.sound.play('click')
        self.hud()

    def corner(self, a):
        x = a - .012
        st = self.g.state
        todo = [('Menu', 'menu', 'Save, load, speed, how to play. Esc.')]
        if st['Party']:
            todo += [('Log', 'log', 'Every roll with its sum. L.'), ('Sheets', 'sheet', 'Skills, feats, powers and packs. C.')]
        for label, m, tip in todo:
            w = .108
            x -= w + .006
            self.button(self.base, x, .492, w, .062, label, lambda m=m: self.open(m), tip, ident='open:' + m, size=.022, align='c')

    def open(self, m):
        self.sound.play('page')
        self.modal, self.scroll2 = (None if self.modal == m else m), 0
        self.hud()

    # ------------------------------------------------ the side panel: words and choices
    def panel(self, a):
        st, g = self.g.state, self.g
        w = .70 if a > .8 else .60
        x, y, h = a - w - .012, .418, .905
        opts = self.offer() if not self.busy() and not st['Pend'] else []
        pg = g.page()
        tx, ty, tw = x + .024, y - .020, w - .048
        face = pg.get('who')
        naming = st['Mode'] == 'create' and st['Step'] == 'name'
        start_dice = st['Mode'] == 'welcome' and st['Step'] == 'difficulty'
        top = tw * .72 * .2625 + .008 if st['Mode'] == 'welcome' else max(measure(pg['title'], .034, tw - (.16 if face else 0))[1], .112 if face else 0) + .008
        size = .026 if self.set['big'] else .0235
        room = h * (.60 if len(opts) <= 4 else .47)
        while size > .0185 and measure(pg['text'], size, tw)[1] > room:
            size -= .0008
        pins = [o for o in opts if o['id'] == 'next' or o['group'] == 'Nav']      # Next, Back, Done: always in sight, never scrolled away
        pins.sort(key=lambda o: o['id'] == 'next')
        opts = [o for o in opts if o not in pins]
        rows = sum(r[2] + .006 for r in self.rows(opts, tw)) + (.068 if pins else 0)
        need = .020 + top + measure(pg['text'], size, tw)[1] + .014 + (.134 if naming else 0) + (.068 if start_dice else 0) + rows + .022
        while need > h and size > .0192:                     # smaller words before a hidden choice
            was = measure(pg['text'], size, tw)[1]
            size -= .0006
            need -= was - measure(pg['text'], size, tw)[1]
        h = min(h, max(.20, need))
        paper(self.base, x, y, w, h, PAPER, INK, .003, .014, .010)
        self.hot(x, y, w, h, None, ident='panel')
        if st['Mode'] == 'welcome':
            k = tw * .72
            picture(self.base, 'logo_radfall_3d', x + (w - k) / 2, ty, k, k * .179)
        else:
            if face:
                picture(self.base, 'face_' + face, x + w - .138, y - .010, .122, .122)
            Words(self.base, pg['title'], tx, ty, .034, RUST, tw - (.16 if face else 0), bold=True)
        ty -= top
        t = Words(self.base, pg['text'], tx, ty, size, INK, tw)
        ty -= t.h + .014
        if naming:
            paper(self.base, tx, ty, tw, .06, WHITE, INK, .002, .006, 0)
            Words(self.base, (self.typed or '') + '_', tx + .014, ty - .012, .028, INK)
            ty -= .066
            self.button(self.base, tx, ty, tw, .062, 'That is my name', lambda: self.send('name:' + self.typed), why='' if self.typed.strip() else 'Type a name first.', ident='name!', align='c')
            ty -= .068
        if pins:
            k = (tw - .008 * (len(pins) - 1)) / len(pins)
            for i, o in enumerate(pins):
                self.button(self.base, tx + i * (k + .008), y - h + .078, k, .062, o['label'], lambda c=o['id']: self.send(c), o['tip'], o['why'], o['id'], .023, sub=o['why'] if len(o['why']) < 30 else '', align='c',
                            fill=(1, .88, .58, 1) if o['id'] == 'next' else (.90, .86, .77, 1))
        self.choices(opts, tx, ty, tw, ty - (y - h) - .010 - (.076 if pins else 0) - (.068 if start_dice else 0))
        if start_dice:
            own = st.get('Dice', 'app') == 'own'
            dlbl = 'Dice: Roll my own dice (click to switch)' if own else 'Dice: The game rolls (click to roll your own)'
            self.button(self.base, tx, y - h + .074, tw, .056, dlbl, self.toggle_start_dice,
                        'Switch between app-rolled dice and rolling your own physical dice at the desk.',
                        ident='start_dice', size=.020, align='c', fill=(.92, .88, .79, 1))

    def offer(self):
        """The panel's choices, with Continue on top of the welcome when there is a table to come back to."""
        out = self.trim(self.g.options())
        st = self.g.state
        if st['Mode'] == 'welcome' and st['Step'] == 'difficulty':
            k = save.latest()
            if k:
                out.insert(0, opt('continue', 'Continue', save.line(save.read(k)) + ('. The last save was damaged: this is the one before it' if save.damaged(k) else '')))
        return out

    @staticmethod
    def trim(opts):
        """One Push the Pace on the panel, not five: whoever holds the most Grit."""
        push = [o for o in opts if o['group'] == 'Grit']
        best = max(push, key=lambda o: int(o['tip'].split()[0])) if push else None
        first = {'walk': 0, 'jobhere': 1, 'card': 2, 'town': 9}               # the way on goes on top, the way back at the foot
        return sorted((o for o in opts if o['group'] != 'Grit' or o is best), key=lambda o: first.get(o['id'], 5))

    def telling(self, opts):
        """When a choice is about who you are, its tip is printed under it."""
        st = self.g.state
        return st['Mode'] == 'welcome' or self.g.raising() or (st['Mode'] == 'create' and len(opts) <= 7) or (st['Mode'] == 'party' and st['Step'] == 'lead')

    def rows(self, opts, w):
        out, show = [], self.telling(opts)
        for o in opts:
            sub = o['why'] if o['why'] and len(o['why']) < 120 else o.get('note', '')
            if show and not sub:
                sub = o['tip'].split('\n')[0]
            h = max(.062, measure(o['label'], .023, w - .034)[1] + (measure(sub, .0185, w - .034)[1] if sub else 0) + .020)
            out.append((o, sub, h))
        return out

    def choices(self, opts, x, y, w, room, lay='base', parent=None):
        """A list of buttons that fits, with the rest one wheel-turn away. A shut one says why on its face."""
        parent = parent or self.base
        rows, show = self.rows(opts, w), self.telling(opts)
        total = sum(r[2] + .006 for r in rows)
        more = total > room
        if more:
            room -= .066
        self.scroll = max(0, min(self.scroll, len(rows) - 1))
        while more and self.scroll > 0 and sum(r[2] + .006 for r in rows[self.scroll - 1:]) <= room:
            self.scroll -= 1
        i, top = self.scroll if more else 0, y
        while i < len(rows) and y - rows[i][2] >= top - room - .0005:
            o, sub, h = rows[i]
            st = self.g.state
            gold = o['id'] in ('walk', 'on', 'go:start', 'continue', 'east', 'north') or o['label'].startswith('Turn the page') or o['id'] == 'stay' and not any(q['id'] == 'east' for q in opts) or (st['Mode'] == 'welcome' and st['Step'] == 'dice' and o['id'] == 'dice:' + st.get('Dice', 'app'))
            self.button(parent, x, y, w, h, o['label'], lambda c=o['id']: self.send(c), (o['tip'][len(sub):].lstrip('\n') if show and sub and o['tip'].startswith(sub) else o['tip']), o['why'], o['id'], .023, sub=sub, lay=lay, subcol=(.50, .12, .08, 1) if o.get('note') and not o.get('plain') else None, fill=(1, .88, .58, 1) if gold else ((.90, .86, .77, 1) if o['group'] in ('Nav', 'Sell') else KRAFT))
            y -= h + .006
            i += 1
        self.can_scroll = more
        if more:
            k = (w - .008) / 2
            up, down = self.scroll, len(rows) - i
            self.button(parent, x, y, k, .062, 'Up (%d above)' % up, lambda: self.roll(-5), why='' if up else 'This is the top.', ident='up', size=.020, align='c', lay=lay, fill=(.93, .90, .83, 1))
            self.button(parent, x + k + .008, y, k, .062, 'More (%d below)' % down, lambda: self.roll(5), why='' if down else 'That is all of them.', ident='down', size=.020, align='c', lay=lay, fill=(.93, .90, .83, 1))

    def roll(self, n):
        self.scroll = max(0, self.scroll + n)
        self.hud()

    # ------------------------------------------------ who is here
    def plates(self, a, fight):
        g, st = self.g, self.g.state
        x, y, w, h = -a + .012, (.36 if fight else .345), .285, .088
        f = st['Fight']
        for c in st['Party']:
            on = bool(f and f['Active'] == c['Id'] and not self.busy())
            paper(self.base, x, y, w, h, (1, .97, .88, 1) if on else PAPER, AMBER if on else INK, .005 if on else .0024, .010, .005)
            picture(self.base, 'face_' + c['Standee'], x + .004, y - .005, .078, .078, WHITE if c['Hp']['cur'] > 0 else (.55, .5, .5, .8))
            Words(self.base, c['Name'], x + .088, y - .006, .024, INK, bold=True)
            hp = self.scene.hp[c['Id']][0] if fight and c['Id'] in self.scene.hp else c['Hp']['cur']
            Words(self.base, 'HP %d/%d' % (max(0, hp), c['Hp']['max']), x + w - .012, y - .008, .0195, INK if hp > c['Hp']['max'] / 4 else RED, align='r')
            bw = w - .10
            paper(self.base, x + .088, y - .040, bw, .013, (.24, .19, .17, 1), None, r=.004, shadow=0)
            k = max(0, hp) / max(1, c['Hp']['max'])
            if k > 0:
                paper(self.base, x + .090, y - .042, (bw - .004) * k, .009, GLOW if k > .5 else (AMBER if k > .25 else RED), None, r=.003, shadow=0)
            for i in range(g.grit(c)):
                picture(self.base, 'badge_grit_pip', x + .088 + i * .029, y - .056, .028, .028)
            note = 'Glow %d' % c['Rads'] if c.get('Rads') else ''
            if hp <= 0:
                note = 'Down'
            Words(self.base, note, x + w - .012, y - .060, .0185, (.32, .50, .16, 1) if hp > 0 else RED, align='r', bold=True)
            i = st['Party'].index(c)
            can = bool(f and not self.busy() and 'pick:' + c['Id'] in [o['id'] for o in g.options()]) if not st['Pend'] else False
            tip = '%d Grit. ' % g.grit(c) + ('Click: %s acts now.' % c['Name'] if can else 'Click for the sheet.')
            self.hot(x, y, w, h, (lambda c=c: self.send('pick:' + c['Id'])) if can else (lambda i=i: self.sheet_of(i)), tip, ident='plate:' + c['Id'])
            y -= h + .007

    def sheet_of(self, i):
        self.who = i
        self.open('sheet')

    def status(self, a):
        """Day, sky, what is owed, and the food bill's countdown."""
        from ashfall import bill
        st = self.g.state
        x, y, w, h = -a + .012, .490, .46, .098
        wt = M['Weather'][st['Weather']]
        paper(self.base, x, y, w, h, PAPER, INK, .0024, .010, .005)
        picture(self.base, 'sky_' + st['Weather'], x + .008, y - .010, .078, .078)
        Words(self.base, 'Day %d%s. %s' % (st['Day'], ' (night)' if st['Night'] else '', wt['Name']), x + .096, y - .008, .025, INK, bold=True)
        Words(self.base, 'Clinic: %s' % ('clear' if st['Debt'] <= 0 else '%g bv owed' % st['Debt']), x + .096, y - .037, .0205, INK if st['Debt'] <= 0 else RUST)
        Words(self.base, 'Food %s' % bill.status(st), x + .096, y - .062, .0205, INK)
        Words(self.base, '%d water, %d bv' % (self.g.water(), self.g.wealth()), x + w - .012, y - .037, .0205, RED if self.g.water() < len([c for c in self.g.living() if c['Origin'] != 'machine']) else INK, align='r')
        bots = [c for c in self.g.living() if c['Origin'] == 'machine']                  # a machine runs down a cell every third night: red when tonight would go short
        n = sum(c['Inventory'].get('Power cell', 0) for c in self.g.living())
        if bots:
            Words(self.base, '%d cell%s' % (n, '' if n == 1 else 's'), x + w - .012, y - .011, .0205, RED if n < len([c for c in bots if not c.get('CellLeft')]) else INK, align='r')
        j = st['Job']
        tip = '%s on the road: %s\nIn a fight: %s\nbv is what your goods are worth in trade. Food and water count, so it falls as you eat and drink.' % (wt['Name'], wt['Map'], wt['Fight'])
        if bots:
            tip += '\n' + self.g.cell_line(bots[0])
        if j:
            tip += '\nJob: %s' % j['Text']
        tip += '\nStanding: ' + ', '.join('%s %+d' % (M['Factions'][k], n) for k, n in st['Standing'].items())
        if st['Mode'] in ('hub', 'travel', 'card') and self.g.next_line():
            tip = self.g.next_line() + '\n' + tip
        self.hot(x, y, w, h, None, tip, ident='status')

    # ------------------------------------------------ the fight: strip, bar, tray, log
    def fight_hud(self, a):
        g, st = self.g, self.g.state
        f = st['Fight']
        if f:
            order = [i for i in f['Order'] if i in self.scene.pieces]
            n, k = len(order), .066
            w = n * (k + .006) + .10
            x = max(-a + .012, min(-w / 2, a - .36 - w))
            paper(self.base, x, .492, w, .098, PAPER, INK, .0024, .010, .005)
            Words(self.base, 'Round', x + .014, .484, .019, FAINT)
            Words(self.base, str(f['Round']), x + .044, .466, .044, RUST, align='c', bold=True)
            i = x + .094
            for who in order:
                p = self.scene.pieces[who]
                foe = p.side == 'foe'
                now = who == (f['Active'] if not self.busy() else self.scene.focus)
                paper(self.base, i, .486, k, k + .018, {True: (.90, .74, .66, 1), False: (.96, .88, .66, 1)}[foe], AMBER if now else INK, .006 if now else .002, .007, 0)
                name = next((c['Standee'] for c in st['Party'] if c['Id'] == who), None) or next(z['Standee'] for z in f['Foes'] if z['Id'] == who)
                picture(self.base, 'face_' + name, i + .003, .484, k - .006, k - .006, WHITE if not p.tip else (.4, .36, .35, .7))
                Words(self.base, str(f['Totals'].get(who, '')) if not p.tip else ('out' if foe else 'down'), i + k / 2, .4245, .0185, INK if not p.tip else RED, align='c', bold=True)
                self.hot(i, .486, k, k + .018, (lambda c=who, z=foe and not p.tip: self.face(c, z)), '%s: %d on the strip.%s' % (self.scene.names[who], f['Totals'].get(who, 0), ' Acting now.' if now else ' Click for what you can do to it.' if foe and not p.tip else ''), ident='strip:' + who)
                i += k + .006
        self.short_log(a)
        if not f or self.busy() or st['Pend']:
            return
        me = g.hero(f['Active'])
        if me is None:
            return
        opts = g.options()
        bw, bh, gap = .163, .092, .007
        x = -(bw * 8 + gap * 7) / 2
        y = -.396
        used = f['Acted'][me['Id']]
        self.hotbar = []
        for n, (key, label) in enumerate(BAR, 1):
            mine = [o for o in opts if o['group'] == key]
            live = [o for o in mine if not o['why']]
            why, sub, tip, do = '', '', '', (lambda key=key: self.pull(key))
            if me['Hp']['cur'] <= 0:
                why = '%s is down.' % me['Name']
                if key == 'Fight':
                    why, label, sub, do = '', 'Death save', '55%', lambda: self.send('death')
            elif key == 'Move':
                left = f['Pool'].get(me['Id'], 0)
                sub = '%d square%s left' % (left, '' if left == 1 else 's')
                tip = 'Click a blue square to walk there. An amber one costs your action.'
                why = '' if left > 0 or live else 'No squares left.'
            elif key == 'Fight':
                sub = 'best %d%%' % max(o['pct'] for o in live) if live else ''
                why = '' if live else ('Already acted this turn.' if used else 'Nobody is in reach or in sight.')
                if why and not used and any(o['id'].startswith('pow:') and not o['why'] for o in opts):
                    why = 'Nobody is in reach of that. Your powers are under 3, Skill.'         # a psion with a staff in hand had 65% over a foe and no way in
                if why and not used and any(o['why'] == 'Out of ammo.' for o in mine):
                    why = 'Out of ammo.'
                tip = 'Or click a foe on the board.'
            elif key in ('Skill', 'Item'):
                sub = '%d ready' % len(live) if live else ''
                why = '' if live else ('Already acted this turn.' if used else ('Nothing here fits right now.' if mine else 'Nothing of that kind.'))
                if why.startswith('Nothing') and g.walks(me, key):
                    why, sub = '', 'walk up first'
                do = do if mine or not why else None
            elif key == 'Watch':
                why, tip = mine[0]['why'], mine[0]['tip']
                do = lambda: self.send('watch')
            elif key == 'Grit':
                sub = '%d held' % g.grit(me)
                tip = 'Grit is offered after the die: when +5 would turn a miss, the table asks if you want it.'
                why = '' if g.grit(me) else 'No Grit left. A quiet camp gives one back.'
                do = lambda: self.say('Steady Hand comes after the die: when +5 would turn it, you will be asked.')
            elif key == 'Talk':
                by = {o['id']: o['pct'] for o in live if o['pct'] is not None}
                sub = '\n'.join('%s %d%%' % (w, by[k]) for k, w in (('talk', 'talk'), ('flee', 'run')) if k in by)      # two odds: say which is which
                if any(o['id'] == 'out' for o in live):
                    sub = 'over the rim'
                why = '' if live else (mine[0]['why'] if mine else '')
            else:
                tip, do = mine[0]['tip'], lambda: self.send('end')
            on = self.tray == key
            self.button(self.base, x, y, bw, bh, '%d  %s' % (n, label), do, tip, why, 'bar:' + key, .0235 if len(label) < 9 else .0200, (1, .90, .62, 1) if on else ((.86, .62, .50, 1) if key == 'End' else KRAFT), align='c', sub={'Nobody is in reach or in sight.': 'No target', 'Out of ammo.': 'No ammo', 'Nobody is in reach of that. Your powers are under 3, Skill.': 'See 3, Skill', 'Already acted this turn.': 'Action used', 'Nothing here fits right now.': 'Not now', 'Nothing of that kind.': 'None', 'No squares left.': 'No squares', 'No Grit left. A quiet camp gives one back.': 'None left'}.get(why, 'No gun' if 'shoots' in why else 'Action used' if 'already acted' in why else ('Down' if 'is down' in why else 'Shut')) if why else sub, bold=True)
            self.hotbar.append(do if not why or key in ('Skill', 'Item', 'Fight', 'Talk') else None)
            x += bw + gap
        line = g.unit_line(me) if me['Hp']['cur'] > 0 else g.page()['text']
        ks = [k for k in g.crates()]
        if ks:
            line += '   Crates: %d dry, %d in the rain%s.' % (sum(1 for k in ks if not k['Gone'] and g.bd().roofed(*k['At'])), sum(1 for k in ks if not k['Gone'] and not g.bd().roofed(*k['At'])), ', %d lost' % sum(1 for k in ks if k['Gone']) if any(k['Gone'] for k in ks) else '')
        ks = g.tanks()
        if ks:
            line += '   Tanks: %d of %d standing.' % (sum(1 for k in ks if not k['Gone']), len(ks))
        if g.console_at():
            line += '   Shift book: %d of %d.' % (f.get('Book', 0), BOOK)
        if f.get('Valve') == 'taken':
            line += '   Get everybody to the rim, then Talk, run.'
        lw = measure(line, .0215, 1.5)[0] * 1.06 + .03                          # a dark strip, so that it reads over any floor
        paper(self.base, -lw / 2, -.349, lw, .034, (.17, .135, .12, .84), None, .002, .010, 0)
        Words(self.base, line, 0, -.354, .0215, CREAM, 1.5, 'c', bold=True)
        if self.tray:
            self.pulled(opts, a)

    def pull(self, key):
        self.tray, self.scroll = (None if self.tray == key else key), 0
        self.hud()

    def pulled(self, opts, a):
        """The tray above the bar: every way to do that thing, with its odds or the reason it is shut."""
        if self.tray.startswith('foe:'):
            who = self.tray[4:]
            rows = [o for o in opts if o['group'] in ('Fight', 'Skill') and o['id'].endswith(':' + who)]
            title = self.scene.names.get(who, '')
            me = self.g.hero(self.g.state['Fight']['Active'])
            up = self.g.step_up(me, who) if me and not any(not o['why'] for o in rows) else None
            if up:                                               # out of reach: one click walks to the best square
                rows.append(opt('move:%d,%d' % up[0], 'Walk up: %d square%s, then %s at %d%%' % (up[1], '' if up[1] == 1 else 's', up[3], up[2]), 'The nearest good square for it. Your action is still yours.'))
        else:
            rows, title = [o for o in opts if o['group'] == self.tray], dict(BAR)[self.tray]
            me = self.g.hero(self.g.state['Fight']['Active'])
            if me and self.tray in ('Skill', 'Item'):
                far = self.g.walks(me, self.tray)               # one click walks there; the same friend is not listed again as out of reach
                rows = [o for o in rows if not (far and o['why'].endswith("is out of arm's reach.") and any(w['tip'].startswith(o['why'][:-len(" is out of arm's reach.")] + ' has') for w in far))] + far
        if not rows:
            return
        flat = {c['Id']: c['Name'] for c in self.g.state['Party'] if c['Hp']['cur'] <= 0}      # whoever is on the floor comes first on the list
        lies = lambda o: self.tray == 'Item' and (o['id'].split(':')[-1] in flat or any(o['label'].startswith('Walk up to %s:' % n) for n in flat.values()))
        rows.sort(key=lambda o: (bool(o['why']), o['id'] != 'out', not lies(o), -(o['pct'] or 0)))
        rows = [dict(o, label=o['label'] + (': %d%%' % o['pct'] if o['pct'] is not None else '')) for o in rows]
        w = .74
        need = sum(max(.062, measure(o['label'], .023, w - .074)[1] + (measure(o['why'], .0185, w - .074)[1] if o['why'] else 0) + .020) + .006 for o in rows) + .091
        h = min(need, .54)
        x, y = -w / 2, -.340 + h
        paper(self.base, x, y, w, h, PAPER, INK, .003, .012, .010)
        self.hot(x, y, w, h, None, ident='tray')
        Words(self.base, title, x + .02, y - .010, .028, RUST, bold=True)
        self.button(self.base, x + w - .125, y - .006, .115, .062, 'Close', lambda: self.pull(self.tray), size=.020, align='c', ident='close', fill=(.93, .90, .83, 1))
        self.choices(rows, x + .02, y - .074, w - .04, h - .086)

    def center(self, who):
        self.scene.focus = who
        self.cam.pan = [0.0, 0.0]

    def face(self, who, foe):
        """A face on the strip: look at the piece, and open what the active hero can do to a foe. It never strikes by itself."""
        self.center(who)
        me = self.g.hero(self.g.state['Fight']['Active'])
        if foe and me and me['Hp']['cur'] > 0 and not self.busy() and not self.g.state['Pend']:
            self.tray, self.scroll, self.over = 'foe:' + who, 0, None
            self.hud()

    def short_log(self, a):
        w = .40
        x, y = -a + .012, .360 - len(self.g.state['Party']) * .095 - .004        # under the party's plates, where the board does not go
        h = max(.10, y + .375)
        paper(self.base, x, y, w, h, (.17, .135, .12, .84), None, .002, .010, 0)
        lines, total, out = self.lines[-9:], 0.0, []
        for s in reversed(lines):
            hh = measure(s, .0178, w - .03)[1]
            if total + hh > h - .018:
                break
            total += hh
            out.append((s, hh))
        yy = y - .008
        for s, hh in reversed(out):
            Words(self.base, s, x + .015, yy, .0178, (1, .80, .52, 1) if s.startswith(('Round', 'Critical')) else CREAM, w - .03)
            yy -= hh
        self.hot(x, y, w, h, lambda: self.open('log'), 'Click for the whole log.', ident='shortlog')

    # ------------------------------------------------ laid over the table
    def sheetpaper(self, w, h, title, close=True):
        a = window.aspect_ratio
        paper(self.top, -a, .52, a * 2, 1.04, (.05, .04, .035, .58), None, shadow=0)
        paper(self.top, -w / 2, h / 2, w, h, PAPER, INK, .003, .016, .012)
        Words(self.top, title, -w / 2 + .03, h / 2 - .020, .038, RUST, w - .2, bold=True)
        if close:
            self.button(self.top, w / 2 - .155, h / 2 - .015, .13, .062, 'Close', lambda: self.open(self.modal), 'Esc.', size=.023, align='c', ident='close', lay='top')
        return -w / 2 + .03, h / 2 - .085

    def so_far(self, a):
        """While you build: the person as they stand, on a card of their own."""
        from ashfall import rules
        d = self.g.state['Draft']
        rows = []
        for k, kind in (('Origin', 'Origins'), ('Role', 'Roles'), ('Background', 'Backgrounds')):
            if d[k]:
                rows.append((k, rules.get(kind, d[k])['Name']))
        if d.get('Stock') and d['Origin']:
            x = next((x for x in rules.get('Origins', d['Origin']).get('Stocks', []) if x['Id'] == d['Stock']), None)
            if x:
                rows.append(('Stock', x['Name']))
        if d['Modules'] and d['Origin'] == 'machine':
            rows.append(('Modules', ', '.join(rules.get('Modules', m)['Name'] for m in d['Modules'])))
        if self.g.state['Step'] not in ('origin', 'stock', 'modules', 'role', 'background'):
            rows.append(('Scores', '  '.join('%s %d' % (k, v) for k, v in d['Base'].items())))
        if d['Mutations']:
            rows.append(('Marks', ', '.join(rules.get('Mutations', m)['Name'] for m in d['Mutations'])))
        if d['Skills']:
            rows.append(('Skills', ', '.join(d['Skills'])))
        if not rows:
            return
        w = .92
        hs = [max(.030, measure(v, .0215, w - .17)[1]) + .004 for _, v in rows]
        h = sum(hs) + .066
        x, y = -a + .03, -.485 + h
        paper(self.base, x, y, w, h, PAPER, INK, .003, .012, .008)
        Words(self.base, 'You, so far', x + .02, y - .012, .027, RUST, bold=True)
        yy = y - .052
        for (k, v), hh in zip(rows, hs):
            Words(self.base, k, x + .02, yy, .0205, FAINT)
            Words(self.base, v, x + .15, yy, .0215, INK, w - .17)
            yy -= hh

    def show_pend(self, a):
        """A roll in the hand: throw it, say what your own die said, or decide about Grit."""
        g = self.g
        p = g.state['Pend']
        opts = g.options()
        nums = [o for o in opts if o['group'] == 'Number']
        cols = 10 if len(nums) > 8 else max(1, len(nums))
        rows = math.ceil(len(nums) / cols) if nums else 0
        low = g.state['Mode'] == 'fight'                    # in a fight it lies along the bottom, so you see who you are hitting (Dexter, by hand)
        if low and nums:
            cols = min(20, len(nums))
            rows = math.ceil(len(nums) / cols)
        w = (1.5 if rows else 1.0) if low else .84
        grit = p['Phase'] == 'grit'
        hh = measure(p['Label'], .028, w - .06)[1]
        d20 = p['Die'] == 20 and p.get('Dc') is not None and not grit
        odds, oh = '', 0.0
        if d20:                                              # the honest sum, before the die leaves the hand
            from ashfall import dice
            parts = [tuple(q) for q in p['Parts']]
            odds = 'd20 %s against %s %d: %d or better, %d%%.' % (dice.bonus_text(parts) or '+0', p.get('Against', 'DC'), p['Dc'], max(2, min(20, p['Dc'] - sum(q[0] for q in parts))), dice.odds_adv(parts, p['Dc'], p.get('Adv', 0)))
            oh = measure(odds, .0225, w - .06)[1]
        h = .115 + hh + (oh + .010 if d20 else 0) + (.17 if grit else 0) + (.075 if not grit else 0) + (rows * .074 + .045 if rows else 0)
        h -= .03 if low else 0
        x, y = -w / 2, -.49 + h if low else h / 2 - .02
        paper(self.top, x, y, w, h, PAPER, INK, .003, .016, .012)
        self.hot(x, y, w, h, None, ident='pend', parent='top')
        Words(self.top, 'So close' if grit else 'Your roll', x + .03, y - .016, .036, RUST, bold=True)
        ty = y - .064
        Words(self.top, p['Label'], x + .03, ty, .028, INK, w - .06)
        ty -= hh + .012
        if d20:                                              # the honest sum, before the die leaves the hand
            Words(self.top, odds, x + .03, ty, .0225, FAINT, w - .06)
            ty -= oh + .010
        if grit:
            Words(self.top, opts[0]['tip'], x + .03, ty, .024, INK, w - .06)
            ty -= .042
            self.button(self.top, x + .03, ty, w * .56, .075, opts[0]['label'], lambda: self.send('steady'), ident='steady', lay='top', pic='badge_grit_pip', fill=(1, .88, .58, 1), bold=True)
            self.button(self.top, x + .04 + w * .56, ty, w * .44 - .07, .075, opts[1]['label'], lambda: self.send('leave'), opts[1]['tip'], ident='leave', lay='top', align='c')
            return
        self.button(self.top, x + .03, ty, w - .06, .066, opts[0]['label'] + ' here', lambda: self.send('roll'), ident='roll', lay='top', align='c', fill=(1, .88, .58, 1), bold=True)
        ty -= .078
        if nums:
            two = p.get('Adv', 0)
            many = p.get('Many') and g.hero(next(i for i in p['Many'] if i not in p.get('Faces', {})))['Name']
            Words(self.top, 'Or roll your own for %s and click what came up:' % many if many else 'Or roll your own%s and click what came up:' % (', twice, and take the %s,' % ('higher' if two > 0 else 'lower') if two else ''), x + .03, ty, .022, FAINT)
            ty -= .036
            bw = (w - .06 - (cols - 1) * .006) / cols
            for i, o in enumerate(nums):
                self.button(self.top, x + .03 + (i % cols) * (bw + .006), ty - (i // cols) * .074, bw, .068, o['label'], lambda c=o['id']: self.send(c), ident=o['id'], lay='top', align='c', size=.028, bold=True)

    def show_menu(self, a):
        st = self.g.state
        x, y = self.sheetpaper(1.02, .97, TITLE)
        w = .46
        iron = 'Ironman keeps one save, after every choice.' if st['Ironman'] else ''
        for i, s in enumerate(('quick', '1', '2', '3')):
            got = save.read(s)
            name = 'Quick save (F5)' if s == 'quick' else 'Save in slot %s' % s
            self.button(self.top, x, y - i * .078, w, .072, name, lambda s=s: (self.store(s), self.hud()), why=iron, ident='save:' + s, lay='top', sub=save.line(got) if got else 'Damaged' if save.damaged(s) else 'Empty')
        for i, s in enumerate(('quick', '1', '2', '3', 'auto')):
            got = save.read(s)
            name = {'quick': 'Load the quick save (F9)', 'auto': 'Load the last autosave'}.get(s, 'Load slot %s' % s)
            self.button(self.top, x + w + .04, y - i * .078, w, .072, name, lambda s=s: self.load(s), why=(iron if s != 'auto' else '') or ('' if got else 'This save is damaged, and there is no earlier copy of it.' if save.damaged(s) else 'Empty.'), ident='load:' + s, lay='top', sub=save.line(got) if got and not iron else '')
        y -= .40
        anim = {'normal': 'Pieces move at table speed', 'quick': 'Pieces move quickly', 'off': 'No animation'}
        nxt = {'normal': 'quick', 'quick': 'off', 'off': 'normal'}
        self.button(self.top, x, y, w, .066, anim[self.set['anim']], lambda: self.change('anim', nxt[self.set['anim']]), 'Click to change it.', ident='anim', lay='top')
        self.button(self.top, x + w + .04, y, w, .066, 'Larger text: %s' % ('on' if self.set['big'] else 'off'), lambda: self.change('big', not self.set['big']), 'The side panel\'s words, a size up.', ident='big', lay='top')
        y -= .078
        self.button(self.top, x, y, w, .066, 'Full screen (F11)', self.full, ident='full', lay='top')
        self.button(self.top, x + w + .04, y, w, .066, 'How the table works (F1)', lambda: self.open('help'), ident='help', lay='top')
        y -= .078
        loud = [(0, 'off'), (.35, 'low'), (.7, 'middle'), (1.0, 'full')]
        for i, (k, label) in enumerate((('music', 'Music'), ('noise', 'Sounds and weather'))):
            at = min(range(4), key=lambda j: abs(loud[j][0] - self.set[k]))
            self.button(self.top, x + i * (w + .04), y, w, .066, '%s: %s' % (label, loud[at][1]), lambda k=k, at=at: self.volume(k, loud[(at + 1) % 4][0]), 'Click to change it.', ident=k, lay='top')
        y -= .078
        self.button(self.top, x, y, w, .066, 'Watch the opening', lambda: self.show_film('opening'), 'The five pictures you saw when you first sat down.', ident='opening', lay='top')
        if not self.sound.ok:
            Words(self.top, 'The sound folder is missing.', x + w + .05, y - .02, .02, FAINT)
        y -= .078
        self.button(self.top, x, y, w, .066, 'Deal a new table', self.fresh_game, 'Back to the welcome. Your slots stay as they are.', ident='new', lay='top')
        self.button(self.top, x + w + .04, y, w, .066, 'Leave the table', self.leave, 'Your place is kept: the last autosave is this moment.', ident='quit', lay='top')
        Words(self.top, 'Version %s. Deal number %d.' % (VERSION, st['Seed']), x, y - .082, .019, FAINT)

    def change(self, k, v):
        self.set[k] = v
        save.settings(self.set)
        self.hud()

    def volume(self, k, v):
        setattr(self.sound, k, v)
        self.sound.play('grit')
        self.change(k, v)

    def full(self):
        window.fullscreen = not window.fullscreen

    def leave(self):
        application.quit()

    def fresh_game(self):
        self.g = Game(random.SystemRandom().randint(1, 2000000000))
        self.modal, self.lines, self.tray = None, [], None
        self.sync()

    def show_help(self, a):
        W = min(1.60, a * 2 - .06)
        x, y = self.sheetpaper(W, .94, 'How the table works')
        tips = M['Tips'] + (M['Tips4'] if self.g and self.g.state['Act'] >= 4 else []) + ['Hover anything to read it. A shut button says why it is shut.', 'On the road: click a hex to see what it costs, then say go. In a fight: click a square to walk, click a foe to strike.']
        keys = [('V', 'Low and close, or high and wide'), ('Wheel', 'Nearer and further'), ('W A S D', 'Slide the view'), ('Q E', 'Turn it'), ('1 to 8', 'The bar, or the choices in the panel'), ('Space', 'End the turn; hurry the pieces along'),
                ('C', 'Character sheets'), ('L', 'The log'), ('F5 F9', 'Quick save, quick load'), ('Tab', 'The next choice. Shift and Tab, the one before'), ('Enter', 'Take the choice that is lit')]
        w, size, gap = W - .12, .0245, .012
        while size > .0185 and sum(measure(s, size, w)[1] + gap for s in tips) + .008 + .043 * ((len(keys) + 1) // 2) > .80:
            size, gap = size - .0005, max(.006, gap - .0005)
        for s in tips:
            t = Words(self.top, s, x + .03, y, size, INK, w)
            paper(self.top, x, y - .010, .013, .013, RUST, None, r=.005, shadow=0)
            y -= t.h + gap
        y -= .008
        for i, (k, s) in enumerate(keys):
            xx, yy = x + (i % 2) * (W - .10) / 2, y - (i // 2) * .043
            Words(self.top, k, xx, yy, min(.0225, size), RUST, bold=True)
            Words(self.top, s, xx + .115, yy, min(.0225, size), INK)

    def show_log(self, a):
        W = min(1.60, a * 2 - .06)
        x, y = self.sheetpaper(W, .94, 'The log')
        lines, w, size = [l.replace('[ROLL] ', '') for l in self.g.state['Log']], W - .07, .0205
        end = max(1, len(lines) - getattr(self, 'scroll2', 0) * 4)
        room, out = .80, []
        for s in reversed(lines[:end]):
            hh = measure(s, size, w)[1] + .003
            if room - hh < 0:
                break
            room -= hh
            out.append((s, hh))
        for s, hh in reversed(out):
            Words(self.top, s, x, y, size, INK, w)
            y -= hh
        Words(self.top, 'Turn the wheel for what came before.', x + .18, .438, .019, FAINT)

    def show_sheet(self, a):
        g = self.g
        party = g.state['Party'] + g.state['Bench']
        self.who %= len(party)
        s = sheet(g, party[self.who])
        W = min(1.70, a * 2 - .04)
        x, y = self.sheetpaper(W, .97, s['head'])
        Words(self.top, s['sub'], x + measure(s['head'], .038)[0] + .035, y + .056, .0225, FAINT)
        k = (W - .06 - .02 * 3) / 4
        for i, c in enumerate(party[:8]):
            bw = min(.17, (W - .06) / len(party) - .008)
            self.button(self.top, x + i * (bw + .008), y, bw, .062, c['Name'], lambda i=i: self.turn_to(i), ident='who:%d' % i, size=.022, align='c', lay='top', fill=(1, .90, .62, 1) if i == self.who else KRAFT)
        y -= .076
        picture(self.top, 'standee_' + party[self.who]['Standee'], x, y, .22, .22)
        for i, (n, sc, m, sv, tr) in enumerate(s['boxes']):
            bx, by = x + .235 + (i % 3) * .098, y - (i // 3) * .110
            paper(self.top, bx, by, .092, .103, KRAFT, INK, .002, .008, 0)
            Words(self.top, n, bx + .046, by - .005, .0185, FAINT, align='c', bold=True)
            Words(self.top, '%+d' % m, bx + .046, by - .022, .034, INK, align='c', bold=True)
            Words(self.top, '%d, save %+d' % (sc, sv), bx + .046, by - .072, .0165, RUST if tr else FAINT, align='c')
            self.hot(bx, by, .092, .103, None, '%s %d gives %+d. Saves: %+d%s.' % (n, sc, m, sv, ', trained' if tr else ''), ident='ab:' + n, parent='top')
        yy = y - .232
        for i, (n, v, t) in enumerate(s['facts']):
            fx, fy = x + (i % 2) * .265, yy - (i // 2) * .034
            Words(self.top, n, fx, fy, .0205, FAINT)
            Words(self.top, v, fx + .118, fy, .0205, INK, bold=True)
            self.hot(fx, fy, .25, .032, None, t, ident='fact:' + n, parent='top')
        yy -= (len(s['facts']) + 1) // 2 * .034 + .012
        Words(self.top, 'In a fight', x, yy, .026, RUST, bold=True)
        yy -= .036
        for t in s['attacks']:
            w = Words(self.top, t, x, yy, .0195, INK, .53)
            yy -= w.h + .004
        yy -= .006
        Words(self.top, 'Pack', x, yy, .026, RUST, bold=True)
        yy -= .036
        n = max(1, (len(s['gear']) + 1) // 2)
        for i, (t, tip) in enumerate(s['gear']):
            gx, gy = x + (i // n) * .27, yy - (i % n) * .0275
            if gy < -.468:
                continue
            Words(self.top, t, gx, gy, .0190, INK, .265)
            self.hot(gx, gy, .26, .027, None, tip, ident='g%d' % i, parent='top')
        sx, sy = x + .56, y
        Words(self.top, 'Skills', sx, sy, .026, RUST, bold=True)
        sy -= .040
        for n, tot, tr, how in s['skills']:
            paper(self.top, sx, sy, .30, .040, (1, .94, .78, 1) if tr else (.92, .89, .82, 1), FAINT, .0014, .006, 0)
            Words(self.top, n, sx + .012, sy - .005, .0215, INK, bold=tr)
            Words(self.top, '%+d' % tot, sx + .288, sy - .005, .0225, INK, align='r', bold=True)
            if tr:
                Words(self.top, 'trained', sx + .232, sy - .008, .0165, RUST, align='r')
            self.hot(sx, sy, .30, .040, None, how, ident='sk:' + n, parent='top')
            sy -= .044
        fx, fy, fw = sx + .33, y, W / 2 - .03 - (sx + .33)
        Words(self.top, 'Feats, powers and marks', fx, fy, .026, RUST, bold=True)
        fy -= .040
        size = .0205
        while size > .0165 and sum(measure(t, size, fw)[1] + size * 1.35 + .010 for _, _, t in s['feats']) > .80:
            size -= .0006
        for kind, n, t in s['feats']:
            Words(self.top, '%s: %s' % (kind, n.split(':')[0]), fx, fy, size, RUST, bold=True)
            fy -= size * 1.35
            w = Words(self.top, t, fx, fy, size, INK, fw)
            fy -= w.h + .010

    def turn_to(self, i):
        self.who = i
        self.hud()

    # ================================================================ hands
    def text_input(self, key):
        st = self.g.state
        if self.ready and st['Mode'] == 'create' and st['Step'] == 'name' and not self.modal and len(self.typed) < 18 and (key.isalnum() or key in " '-"):
            self.typed += key
            self.finger = None                               # a name being typed is what Enter takes, not the one that was lit
            self.hud()

    def input(self, key):
        if not self.ready:
            return
        if self.film or self.cover:
            if key == 'escape' and self.film:
                self.film.drop()
                self.end_film()
                self.hush = clock.monotonic() + .6            # the same press, or its echo, does not open the menu as well (PC-Ops, on Windows)
            elif key in ('left mouse down', 'space', 'enter'):
                if self.film and not self.cover:
                    if not self.film.go():
                        self.end_film()
                elif self.cover:
                    self.cover.skip()
            return
        st = self.g.state
        if key.replace(' hold', '') == 'tab' and any(held_keys[k] for k in ('shift', 'left shift', 'right shift')):
            key = 'shift-tab'                                # Ursina drops the 'shift-' on its way here
        naming = st['Mode'] == 'create' and st['Step'] == 'name' and not self.modal
        if key == 'left mouse down':
            self.finger = None
            return self.press()
        hand = self.is_modal() and not (st['Pend'] and not self.modal) or not self.busy() and not st['Pend'] and st['Mode'] != 'fight'      # Oracle, Dec 22: every screen up to the first turn from the keyboard
        if hand and key.replace(' hold', '') in ('tab', 'shift-tab') or hand and (self.modal or st['Mode'] != 'travel') and key.replace(' hold', '') in ('up arrow', 'down arrow'):
            return self.step(-1 if key.replace(' hold', '') in ('shift-tab', 'up arrow') else 1)
        if hand and key in ('enter', 'space') and self.finger and not (naming and key == 'space'):
            h = next((h for h in self.keyed() if h['id'] == self.finger), None)
            if h:
                i = self.finger
                h['do']()
                if not any(h['id'] == i and not h['why'] for h in self.hots) or i == 'next':
                    self.finger = None
                return None
        if key in ('scroll up', 'scroll down'):
            n = 1 if key == 'scroll down' else -1
            h = self.under()
            if self.modal == 'log':
                self.scroll2 = max(0, min(len(st['Log']) // 4, getattr(self, 'scroll2', 0) - n))
                return self.hud()
            if h and h['layer'] == 'base' and getattr(self, 'can_scroll', False) and h['id'][:5] not in ('plate', 'strip', 'statu'):
                return self.roll(n)
            if not self.is_modal():
                self.cam.zoom = max(.6, min(1.5, self.cam.zoom * (1.08 if n > 0 else .926)))
            return None
        if key == 'right mouse down':
            if self.tray:
                self.tray = None
                self.hud()
            elif st['Mode'] == 'travel' and st['Sel']:
                self.send('go:%d,%d' % tuple(st['Sel']))
            return None
        if naming:
            if key in ('backspace', 'backspace hold'):
                self.typed = self.typed[:-1]
                return self.hud()
            if key == 'enter' and self.typed.strip():
                return self.send('name:' + self.typed)
            if len(key) == 1 or key == 'space':
                return None
        if key == 'escape' and clock.monotonic() < self.hush:
            return None
        if key == 'escape':
            if self.modal:
                return self.open(self.modal)
            if self.tray:
                return self.pull(self.tray)
            if st['Mode'] in ('create', 'party') and any(o['id'] == 'prev' and not o['why'] for o in self.g.options()):
                return self.send('prev')                     # Esc goes back a page while you are still sitting down; the menu has its own button
            return self.open('menu')
        quick = {'f1': lambda: self.open('help'), 'f5': lambda: self.store('quick'), 'f9': lambda: self.load('quick'), 'f11': self.full}
        if key in quick:
            return quick[key]()
        if key in ('c', 'l') and st['Party']:
            return self.open({'c': 'sheet', 'l': 'log'}[key])
        if self.modal:
            return None
        if key == 'v':
            self.cam.high = 1 - self.cam.high
            return self.say('High and wide' if self.cam.high else 'Low and close')
        k = key.replace(' hold', '')
        if k in ('w', 'a', 's', 'd', 'up arrow', 'left arrow', 'down arrow', 'right arrow'):
            d = {'w': (0, 1), 's': (0, -1), 'a': (-1, 0), 'd': (1, 0), 'up arrow': (0, 1), 'down arrow': (0, -1), 'left arrow': (-1, 0), 'right arrow': (1, 0)}[k]
            y = math.radians(self.cam.yaw)
            self.cam.pan[0] = max(-8, min(8, self.cam.pan[0] + (d[0] * math.cos(y) + d[1] * math.sin(y)) * .7))
            self.cam.pan[1] = max(-6, min(6, self.cam.pan[1] + (d[1] * math.cos(y) - d[0] * math.sin(y)) * .7))
            return None
        if k in ('q', 'e'):
            self.cam.spin = max(-75, min(75, self.cam.spin + (15 if k == 'q' else -15)))
            return None
        if self.busy():
            if key in ('space', 'enter'):
                self.rush = True
            return None
        fight = st['Mode'] == 'fight'
        if st['Pend']:
            if key in ('space', 'enter'):
                self.send('steady' if st['Pend']['Phase'] == 'grit' else 'roll')
            return None
        if key == 'space' and fight:
            f = st['Fight']                                      # Dexter, by hand on 0.3.0: Space throws the dice too, and one press too many threw a hero's turn away
            me, now = self.g.hero(f['Active']), (f['Round'], f['Active'])
            if me['Hp']['cur'] > 0 and not f['Acted'].get(me['Id']) and self.sure != now and any(o['group'] in ('Fight', 'Skill') and not o['why'] for o in self.g.options()):
                self.sure = now
                return self.say('%s can still act. Space again ends the turn.' % me['Name'])
            return self.send('end' if self.g.hero(st['Fight']['Active'])['Hp']['cur'] > 0 else 'death')
        opts = self.g.options() if fight else self.offer()
        if key in ('enter', 'space') and (st['Card'] or {}).get('Id') == 'console' and not st['After']:      # Dexter, by hand on 0.4.0: with one lever open, Space ended the campaign
            return self.say('Not that one by accident. Click the lever, or press its number.')
        if key in ('enter', 'space') and len([o for o in opts if not o['why']]) == 1:
            return self.send(next(o['id'] for o in opts if not o['why']))
        if key in ('enter', 'space') and not fight and opts:         # more than one way on: light the likely one, and the next Enter takes it
            ids = [h['id'] for h in self.keyed()]
            self.step(1)
            self.finger = next((i for i in ('next', 'street') if i in ids), self.finger)      # leaning on Enter walks you on or out, and never pays a bill
            return None
        if key.isdigit() and key != '0':
            n = int(key) - 1
            if fight:
                if n < len(self.hotbar) and self.hotbar[n]:
                    self.hotbar[n]()
            elif self.scroll + n < len(opts):
                self.send(opts[self.scroll + n]['id'])
        return None

    def press(self):
        if self.die or self.q or self.wait > 0:              # a click hurries whatever is being shown
            self.rush = True
            if self.die:
                self.die['t'] = max(self.die['t'], .62) if not self.die['done'] else 9
            return None
        h = self.under()
        if h:
            if h['why']:
                return self.say(h['why'])
            return h['do']() if h['do'] else None
        if self.is_modal():
            return self.open(self.modal) if self.modal else None
        st, s = self.g.state, self.scene
        self.over = None
        self.look()
        w = s.hover if s else None
        if w is None:
            return None
        if isinstance(s, Road) and st['Mode'] == 'travel':
            if st['Sel'] == list(w) and (self.g.preview(w)['ok'] or self.g.part_way(self.g.preview(w))):
                return self.send('walk')
            return self.send('go:%d,%d' % w)
        if isinstance(s, Fight) and st['Fight']:
            if isinstance(w, str) and w in s.friends:
                return self.say(self.fight_tip(w)[0])
            if isinstance(w, str):
                if self.g.hero(w):
                    return self.send('pick:' + w)
                got = self.on_foe(w)
                if self.tray == 'foe:' + w and got:
                    return self.send(got[0]['id'])
                if len(got) == 1:
                    return self.send(got[0]['id'])
                self.tray, self.scroll, self.over = 'foe:' + w, 0, None
                return self.hud()
            if self.tray:
                self.tray = None
                self.hud()
            if s.bd.at(*w) == 'C':
                me = self.g.hero(st['Fight']['Active'])
                if me is not None and (self.g.by_console(me['Id']) or any('the console' in o['label'] for o in self.g.walks(me, 'Skill'))):
                    self.tray, self.scroll = 'Skill', 0
                    return self.hud()
                return self.say('The console is too far for this turn.')
            if w == self.g.valve_at() and not st['Fight'].get('Valve'):
                me = self.g.hero(st['Fight']['Active'])
                if me is not None and (B.dist(self.g.pos(me['Id']), w) <= 1 or any('the wheel' in o['label'] for o in self.g.walks(me, 'Skill'))):
                    self.tray, self.scroll = 'Skill', 0
                    return self.hud()
                return self.say('The wheel is too far for this turn.')
            k = self.crate_on(w)
            if k:
                o = next((o for o in self.g.options() if o['id'] == 'haul:%d' % k['N']), None)
                return self.send(o['id']) if o else self.say('It is dry where it is.' if self.g.bd().roofed(*k['At']) else 'Stand next to the crate, then haul it.')
            if s.look:
                return self.send('move:%d,%d' % w)
        return None


def calm(scene):
    """Take Ursina's fog off the 3D scene. It is a straight fog that begins and ends at distance 0 (its far point lies along an axis that Ursina's own
    y-up setting has turned away), so what it does is up to the graphics driver. Mesa on Linux draws none. On the first Windows PC everything on the
    table came out black, and only the panels, which hang on the glass and not on the scene, were left. Nothing here uses fog."""
    scene.clearFog()


def plain(glass):
    """Take Ursina's shader off the glass. It puts a picture down whole, whatever part of it a card asks for: on a PC no film ever moved, the rain and the
    dust stood still, and an upright picture was pulled wide to fill its frame. The board never had one either. (In the browser the glass is no Entity
    and has none to take off.)"""
    if isinstance(glass, Entity):
        glass.setShaderOff(1)


def run(seed=None, slot=None, size=(1280, 720), full=False, drive=None):
    """Open the window. drive: a function called with the view each frame, for the test driver."""
    import os
    from panda3d.core import Filename
    from ursina import Ursina, scene
    from .common import HERE
    ico = os.path.join(HERE, 'radfall3d.ico')
    app = Ursina(title=TITLE, icon=Filename.fromOsSpecific(ico) if os.path.exists(ico) else 'textures/ursina.ico', borderless=False, fullscreen=full, size=size, development_mode=False, editor_ui_enabled=False)
    calm(scene)
    plain(camera.ui)
    window.color = (.13, .10, .09, 1)
    v = View(app, seed, slot)
    if drive:
        return app, v
    app.run(info=False)
    return app, v
