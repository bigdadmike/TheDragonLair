"""bridge.py: what the 3D page sees of Starfall (GEM-368, Milestone 1).

The rules are the game's own: starfall/ and data/ are the 0.15.7 engine, byte for byte. Everything the player does goes in
through game.command(state, cmd) and nothing here rolls, prices or decides. This file reads the state after a move and
says it in the page's words: the six panels, who stands on the stage, what moved, what to sound. The PC window
(play3d.py) and the browser (page/worker.js) run this same file, so the two copies cannot drift.

One player, one Session. Every answer is a JSON-safe dict. Saves are the flat game's own files, with the same names and
rules, so a captain can move between the two games by copying the file."""
import copy
import json
import os
import re
import shutil
import time

from starfall import VERSION, boarding, captlog, commissions, core, dice, game, gear, glossary, jobs, people, rivals, sector, ship as shipmod, shipfight, shocks, sound, trade, travel

BUILD = '3D M1 r7'
SAVE_DIR = os.environ.get('STARFALL3D_SAVES') or os.path.join(core.ROOT, 'saves')
CAPTAIN = 'captain.json'
BEFORE = ['captain-before.json', 'captain-before-2.json', 'captain-before-3.json']
SLOTS = 6

# ------------------------------------------------------------------ replies: tabs, odds, prices
PORT_TABS = ('Trade', 'Work', 'Story', 'Ship', 'Travel', 'Leisure', 'Captain')
PORT_TAB = {'sub:trade': 'Trade', 'sub:exchange': 'Trade', 'sub:ledger': 'Trade', 'sub:papers': 'Trade',
            'sub:jobs': 'Work', 'sub:hall': 'Work', 'scene:shipper': 'Work', 'scene:post': 'Work', 'sub:freight': 'Work', 'mine': 'Work', 'permit': 'Work',
            'salvage': 'Work', 'wreck': 'Work', 'letter': 'Story', 'sub:log': 'Story', 'logsee': 'Story', 'sub:journal': 'Story',
            'sub:yard': 'Ship', 'sub:crew': 'Ship', 'sub:outfit': 'Ship', 'sub:tech': 'Ship', 'sub:claim': 'Ship', 'sub:outpost': 'Ship', 'op': 'Ship', 'refi': 'Ship', 'skim': 'Ship',
            'sub:chart': 'Travel', 'go': 'Travel', 'auto': 'Travel',
            'sub:cards': 'Leisure', 'sub:news': 'Leisure', 'sub:dens': 'Leisure', 'sub:den': 'Leisure', 'den': 'Leisure',
            'sub:sheet': 'Captain', 'sub:train': 'Captain', 'sub:life': 'Captain', 'favor': 'Captain', 'wait': 'Captain'}
SUB_TAB = {'buy': 'Buy', 'sell': 'Sell', 'haggle': 'Haggle', 'spec': 'Specialty', 'sbuy': 'Buy', 'ssell': 'Sell', 'hire': 'Hire', 'fire': 'Pay off', 'swap': 'Swap',
           'go': 'Go Long', 'auto': 'Autopilot', 'job': 'Jobs', 'freight': 'Freight', 'gbuy': 'Buy', 'gsell': 'Sell', 'tech': 'Research', 'logsee': 'Log'}
GEAR_TAB = {'weapon': 'Weapons', 'armor': 'Armour', 'tool': 'Tools'}
SUB_ORDER = ('Weapons', 'Armour', 'Tools', 'Sell', 'Buy', 'Haggle', 'Specialty', 'Go Long', 'Autopilot', 'Hire', 'Swap', 'Pay off')      # a page's tabs keep their places, whatever the day's replies are
EARNS = ('job:take:', 'sub:job:', 'sell:', 'ssell:', 'gsell:')                              # the sum on the right comes to you
FIGHT_TAB = {'set:aim': 'Guns', 'set:sand': 'Guns', 'set:power': 'Engineer', 'set:fix': 'Engineer', 'set:sensors': 'Sensors', 'set:tactics': 'Captain', 'set:seat': 'Captain'}
NO_ROLL = ('yield', 'bswap:', 'pc:', 'sub:', 'buy:', 'sell:', 'sbuy:', 'ssell:', 'gbuy:', 'gsell:', 'refi', 'tech:', 'set:', 'hire:', 'swap:', 'talent:', 'diff:', 'op:')
_ODDS = re.compile(r'(\d+)%(?! (?:cut|of)\b)')
_PRICE = re.compile(r'(\d[\d,]*) mk')
_NOTE = re.compile(r'^(.*[^ ])\s+\(([^()]*(?:\([^()]*\)[^()]*)*)\)\s*$', re.S)      # the last bracket at the end of a reply, with any bracket inside it
_HURT = re.compile(r'(\d)d(\d+), ([A-Z][\w -]+?) (STR|DEX) \((\w+)\)')
_D20 = re.compile(r'd20 (\d+)')
_SAID = re.compile(r"^\s*([A-Z][A-Za-z0-9 .'-]{0,28}?)> (.*)$", re.S)

# ------------------------------------------------------------------ the stage: which set and who stands on it
SCENE_SET = [                                   # (module, scene starts with, set)
    ('tut', 'counter', 'counter'), ('tut', 'pad', 'pad'), ('tut', 'ore', 'exchange'), ('tut', 'crew', 'engine'), ('tut', 'prew', 'engine'),
    ('tut', 'board', 'galley'), ('tut', 'fall-knock', 'engine'), ('tut', 'fall', 'bridge'), ('tut', 'day56', 'trust'), ('tut', 'customs', 'customs'),
    ('tut', 'uncle', 'galley'), ('tut', 'farm', 'exchange'), ('tut', 'ask', 'quay'), ('tut', 'brandis', 'bridge'), ('tut', 'saltmere', 'exchange'),
    ('tut', 'loop', 'galley'), ('tut', 'empty', 'hold'), ('tut', 'fullhold', 'hold'), ('tut', 'lowlaners', 'hail'), ('tut', 'talked', 'hail'), ('tut', 'paid', 'hail'),
    ('tut', 'struck', 'hail'), ('tut', 'made-port', 'quay')]
PLACES = {                                      # the later chapters, scene by scene: (scene starts with, the still behind it); the first that fits wins
    'boat': [('boat-1', 'bridge'), ('boat-2', 'flight'), ('boat-3', 'boarding'), ('', 'boarding')],
    'caught': [('', 'quay')], 'chartroom': [('', 'stamp')], 'fence': [('', 'corridor')], 'lastlight': [('', 'bridge')], 'late': [('', 'berth')],
    'lien': [('lien-3', 'bridge'), ('lien-4', 'trust'), ('', 'paper')], 'lorne': [('', 'galley')], 'orrery': [('', 'bridge')], 'post': [('', 'trust')], 'recruiter': [('', 'quay')], 'shipper': [('', 'quay')],
    'patrons': [('v2', 'berth'), ('v3', 'boarding'), ('v4', 'bridge'), ('s1', 'stamp'), ('s2', 'flight'), ('s3', 'stamp'), ('s4', 'quay'), ('t1', 'trust'), ('t2', 'berth'), ('t3', 'berth'), ('t4', 'trust'),
                ('w1', 'corridor'), ('w2', 'flight'), ('w3', 'bridge'), ('w4', 'corridor'), ('w5', 'corridor'), ('', 'quay')],
    'starfall3': [('sf3-1', 'quay'), ('sf3-2', 'galley'), ('sf3-e', 'berth'), ('sf3-missed', 'bridge'), ('sf3-after', 'bridge'), ('', 'shoal')],
    'turn': [('turn-4', 'berth'), ('turn-5', 'quay'), ('', 'outer')], 'won': [('won-1', 'boarding'), ('won-2', 'galley'), ('won-3', 'bridge'), ('won-4', 'galley'), ('', 'berth')]}
WHO_AT = {                                      # who is standing there when the words call them only "she" or "the officer"; a name with no picture yet stands as a pawn (ART-LIST.json, wanted)
    'caught': [('', 'Port officer', 'contact_officer')], 'fence': [('', 'The fence', 'contact_fence')], 'lastlight': [('', 'Warrant Officer Pryce', 'contact_keeper')], 'late': [('', 'A rival captain', 'contact_trooper')],
    'lorne': [('', 'Lorne', 'contact_factor')], 'orrery': [('', 'The astronomer', 'contact_astronomer')], 'post': [('', 'The postmaster', 'contact_postmaster')], 'recruiter': [('', 'The recruiter', 'contact_officer')],
    'patrons': [('v1', 'The Varn officer', 'contact_varn'), ('v4-woke', 'The cruiser\'s captain', 'contact_fleet'), ('v4', 'The Varn officer', 'contact_varn'), ('s1', 'The elder', 'contact_elder'), ('s3', 'The elder', 'contact_elder'), ('s4-first', 'An old woman', 'contact_elder'),
                ('t3', 'The escort\'s captain', 'contact_fleet'), ('w', 'Commander Tresham', 'contact_officer')],
    'won': [('', 'Lieutenant Corwen', 'contact_corwen')], 'boat': [('boat-3', 'Lieutenant Corwen', 'contact_corwen')]}
PORT_WHO = {'pickpocket': ('A quick hand', 'contact_rigger'), 'press': ('The club men', 'contact_trooper'), 'friend': ('An old friend', 'contact_keeper'), 'rival': ('A rival captain', 'contact_trooper'), 'stranger': ('A stranger', 'contact_keeper'),
            'deal': ('A dockhand', 'contact_rigger'), 'brawl': ('Somebody squaring up', 'contact_trooper'), 'customs': ('Customs officer', 'contact_officer'), 'fare': ('Somebody with one bag', 'contact_auditor')}
PORTS = {'Redoubt': 'redoubt', 'hub': 'yard', 'yard': 'yard', 'foundry': 'yard', 'market': 'quay', 'farm': 'quay', 'depot': 'pad', 'mine': 'berth', 'haven': 'berth'}      # the room behind each kind of port
SETS = {'counter': 'trust', 'pad': 'pad', 'exchange': 'exchange', 'engine': 'engine', 'galley': 'galley', 'bridge': 'bridge', 'trust': 'trust', 'customs': 'quay',
        'quay': 'quay', 'hold': 'corridor', 'hail': 'outer', 'port': 'quay', 'berth': 'berth', 'create': 'corridor'}
WITH = {'counter': ['averill'], 'engine': ['prew'], 'customs': ['officer', 'halloran'], 'hold': ['halloran', 'prew'], 'trust': ['clerk']}
FIXED = {'averill': ('Averill', 'contact_averill'), 'clerk': ('The Trust\'s clerk', 'contact_averill'), 'officer': ('Customs officer', 'contact_officer')}
CREW_PIC = {'prew': 'crew_prew', 'halloran': 'crew_halloran'}
MEN = ['crew_captain-man-3', 'contact_factor', 'contact_keeper', 'contact_trooper', 'contact_auditor', 'contact_suit', 'contact_officer', 'crew_captain']
WOMEN = ['contact_rigger', 'crew_captain-woman-1', 'crew_captain-woman-2']
LOOKS = ['crew_captain', 'crew_captain-woman-1', 'crew_captain-woman-2', 'crew_captain-man-3', 'contact_rigger', 'contact_trooper', 'contact_keeper', 'contact_suit', 'contact_officer', 'contact_auditor', 'contact_factor', 'pawn']
LOOK_FOR = {'marines': 'contact_trooper', 'rockjack': 'contact_suit', 'navy': 'contact_officer', 'scholar': 'contact_auditor', 'portside': 'contact_rigger',
            'survey': 'contact_keeper', 'merchant': 'crew_captain', 'agent': 'contact_auditor'}
READY_LOOK = {'Juno Vale': 'crew_captain-woman-2', 'Lyra Quince': 'crew_captain-woman-1', 'Bram Okafor': 'contact_trooper'}      # the three ready captains have a face of their own
CONTACTS = [('factor', 'The factor', 'buys and sells', 'contact_factor', 'sub:trade', 'Trade'), ('broker', 'The hall broker', 'jobs, commissions', 'contact_auditor', 'tab:Work', 'Work'),
            ('harbour', 'The harbour office', 'fuel, repairs, refits', 'contact_officer', 'sub:yard', 'Ship'), ('stranger', 'A stranger', 'letters, leads, the log', 'contact_keeper', 'tab:Story', 'Story'),
            ('hands', 'Hands for hire', 'crew', 'contact_rigger', 'sub:crew', 'Ship')]
FOE_PIC = {'wasp': 'foe_courier', 'wasps': 'foe_courier', 'picket': 'foe_courier', 'raider': 'foe_tern', 'even': 'foe_tern', 'corsair': 'foe_kite', 'wake': 'foe_cruiser', 'cutter': 'foe_cruiser'}
FACTIONS = {'CH': 'the Charter', 'VA': 'Varn', 'HA': 'Halden', 'SA': 'Sarai', 'OS': 'Ostrel', 'DO': 'the Combine', 'CV': 'C and V', 'RW': 'the Red Wake', 'LL': 'the Lowlanes', 'FH': 'the Free Hands', '-': 'nobody'}

# ------------------------------------------------------------------ films and loading captions (Clock, Quill, Shakespeare)
FILMS = {'opening': 'opening_the-paper-and-the-long', 'commission': 'cutscene_01_commission-day', 'span': 'cutscene_02_first-jump', 'loss': 'cutscene_03_first-loss',
         'audit': 'cutscene_04_the-audit', 'berth': 'cutscene_05_the-last-berth'}
ENDING_LINE = {'ending-paid-off': 'Every line on the paper is settled, yours with the rest.', 'ending-signed-on': 'The ships have an owner again. So does the quarrel.',
               'ending-paper-called': 'The Trust has its ships. You have no payments left to make.', 'ending-sent-long': 'The dark is empty again. Your next payment is due in twenty-eight days.'}      # Shakespeare, Dec 22
ENDINGS = ('ending-paid-off', 'ending-signed-on', 'ending-paper-called', 'ending-sent-long')


def _hash(text):
    n = 7
    for ch in str(text):
        n = (n * 131 + ord(ch)) % 1000003
    return n


def line_kind(line, ship=''):
    s = str(line).strip().strip('*').strip()
    if not s:
        return 'gap'
    if dice.is_roll(s):
        return 'win' if re.search(r'\b(SUCCESS|HIT|CRITICAL)\b', s) else ('lose' if re.search(r'\b(FAILED|MISS)\b', s) else 'roll')
    m = _SAID.match(s)
    if m:
        return 'ship' if ship and m.group(1) == ship else 'said'
    if s.startswith('WHY NOT'):
        return 'why'
    if s.startswith('+') or s.startswith('Sold') or 'COMMISSION DONE' in s or s.startswith('ACHIEVEMENT'):
        return 'good'
    if s.startswith('COMMISSION BROKEN') or 'cannot make the payment' in s or 'not something you can do' in s:
        return 'bad'
    if re.match(r'STR \d', s):
        return 'plain'
    first = s.split('.')[0]
    if s.isupper() or (first.isupper() and len(first) > 3):
        return 'head'
    if s.startswith('"'):
        return 'said'
    return 'note' if str(line).startswith('  ') else 'plain'


ROLES_ON = {'shipper': 'contact_factor', 'factor': 'contact_factor', 'merchant': 'contact_factor', 'dealer': 'contact_factor', 'broker': 'contact_auditor', 'clerk': 'contact_auditor', 'inspector': 'contact_auditor', 'agent': 'contact_suit',
            'dockhand': 'contact_rigger', 'recruiter': 'contact_officer', 'officer': 'contact_officer', 'postmaster': 'contact_auditor', 'sergeant': 'contact_trooper', 'lieutenant': 'contact_trooper'}
_ROLE = re.compile(r'\b[Tt]he (%s)\b' % '|'.join(ROLES_ON))
_SUM = re.compile(r'd20 \d+(.*?) = (-?\d+)(?: vs [A-Za-z ]*?(\d+))?')


def read_roll(line):
    """One [ROLL] line as the die on the table shows it, or None."""
    if not dice.is_roll(line):
        return None
    body = str(line).strip().replace(dice.TAG, '', 1).strip()
    d = _D20.search(body)
    if not d:
        return None
    m, kind = _SUM.search(body), line_kind(line)
    return {'By': body.split(':')[0], 'D20': int(d.group(1)), 'Mods': re.sub(r'\(natural \d+\)', '', m.group(1)).strip() if m else '', 'Total': int(m.group(2)) if m else None,
            'Say': plain_roll(body).split(': ', 1)[-1], 'Need': int(m.group(3)) if m and m.group(3) else None, 'Res': kind if kind in ('win', 'lose') else ''}


# ------------------------------------------------------------------ the same roll in plain words (PC-Ops, Dec 22: a player of twelve must follow it)
ABILITY = {'STR': 'strength', 'DEX': 'quick hands', 'END': 'staying power', 'INT': 'wits', 'EDU': 'schooling', 'SOC': 'standing'}      # the rules' own words for the six, career.py
_ROLLED = re.compile(r'^(.*?): d20 (\d+)(?: \(natural \d+\))?(.*?) = (-?\d+)(?: vs (?:DC|AC|Defence|the house) (\d+))?(?: \((advantage|disadvantage): (\d+), (\d+)\))?(?: against their d20 (\d+)(.*?) = (-?\d+))?\.(?: ([A-Z]+)\.)?(.*)$', re.S)
_SHEETS = re.compile(r"^The broker's sheets: 2d6 (\d)\+(\d) \+8 ([+-]\d+) INT x2 ([+-]\d+) Broker x2 = (\d+) of the nearest ports known\.$")
_PART = re.compile(r'([+-]\d+) (.*?)(?= [+-]\d+ |$)')


def _parts(text):
    out = []
    for n, why in _PART.findall(text.strip()):
        why = ABILITY.get(why, why)
        out.append(', %s %s' % (n, 'no training in ' + why[10:] if why.startswith('untrained ') else why))
    return ''.join(out) or (', %s' % text.strip() if text.strip() else '')


def plain_roll(text):
    """'d20 11 +3 Astrogation = 14 vs DC 10. SUCCESS.' said as 'rolled 11, +3 Astrogation. Total 14, needed 10. Success.' The sums are the rules' own."""
    m = _SHEETS.match(text)
    if m:
        a, b, wits, broker, known = (int(x) for x in m.groups())
        extra = ''.join(', %+d %s' % (n, w) for n, w in ((wits, 'for your wits'), (broker, 'for your Broker skill')) if n)
        return "The broker's price sheets: rolled %d and %d, +8%s. You know the prices at %d of the nearest ports." % (a, b, extra, known)
    m = _ROLLED.match(text)
    if not m:
        return plain(text)
    who, d, mods, total, need, adv, r1, r2, td, tmods, ttotal, res, rest = m.groups()
    s = '%s: rolled %s%s%s' % (who[:1].upper() + who[1:], d, ', the best there is' if d == '20' else ', the worst there is' if d == '1' else '', _parts(mods))
    if adv:
        s += ' (the %s of %s and %s)' % ('better' if adv == 'advantage' else 'worse', r1, r2)
    s += '. Total %s%s.' % (total, ', needed %s' % need if need else '')
    if td:
        s += ' They rolled %s%s. Total %s.' % (td, _parts(tmods), ttotal)
    return s + (' %s.' % res.capitalize() if res else '') + plain(rest)


_SWAP = [(re.compile(a), b) for a, b in (
    (r'\bshields? soaks 0(?: a hit)?', 'no shield'), (r'\bShields? soaks 0(?: a hit)?', 'No shield'),
    (r'\bShields? soaks (\d+)(?: a hit)?', r'Shield \1 (takes \1 off every hit)'), (r'\bshields? soaks (\d+)(?: a hit)?', r'shield \1 (takes \1 off every hit)'),
    (r'\bsoaks (\d+) more\b', r'does \1 less'), (r'(\d+|all of it) soaked by the shield', r'\1 taken off by the shield'), (r'\bSoak\b', 'Shield'), (r'\bsoak\b', 'shield'),
    (r'\b(?:against|vs) DC (\d+)', r'needs \1'), (r'\bDC (\d+)', r'needs \1'), (r'\b(\d+)d6(\+\d+)?\b(?! lots)', r'\1 dice\2 of damage'),
    (r'\b1 reach away\b', '1 span away'), (r'\b(\d+) reaches away\b', r'\1 spans away'), (r'\bsix reaches\b', 'six spans'), (r'\b2 reaches\b', '2 spans'), (r'\btwo reaches\b', 'two spans'), (r'\bthree reaches\b', 'three spans'), (r'\b2-reach\b', '2-span'),
    (r'^Sensors the automation:', 'Sensors, on automatic:'), (r'\b(an?) ((?:\w+ )?\w+) \(\2\)', r'\1 \2'),
    (r'\b([Aa]) natural (\d+)\b', r'\1 roll of \2'),
    (r' \((?:Days \d+-\d+|Post-Starfall)\)', ''),
    (r'\bthe two (\w+) does\b', r'the two \1 do'), (r'\bjump out\b', 'go Long'), (r'-reach jump\b', '-reach span'))]


def plain(text):
    """The flat game's words, with four swaps and no more: Shield and never soak (Gandor, Dec 21), 'needs 12' for DC 12, dice of damage for 2d6,
    and span or Long, never jump (Shakespeare). The meaning and every number stay the rules' own."""
    for a, b in _SWAP:
        text = a.sub(b, text)
    return text


MAP_WORDS = [('YOUR MAP.', 'head'), ('', 'gap'), ('Forty worlds lie past the edge of the old charts. Fly the map the story was written on, or a new one.', 'plain'),
             ('On a new map the ports the story needs stay where they are. Every other world, and who holds it, is somewhere new.', 'plain'),
             ('Every map has a number. Give a friend the same number and they fly the same map. You can type a number to fly that one.', 'plain')]


def MAP_REPLY(cmd):
    if cmd == 'reseed':
        return 'Show me another map number.'
    return 'Fly the first map, the one the story was written on.' if cmd == 'tail:charted' else 'Fly a new map, number %s.' % cmd[5:]


def is_save_name(f):
    return f.endswith('.json') and (f == CAPTAIN or f in BEFORE or f.startswith('slot-'))


class Session(object):
    def __init__(self, save_dir=None):
        self.dir = save_dir or SAVE_DIR
        self.state = None
        self.view = None
        self.screen = 'title'
        self.landing = None
        self.dirty = 0                                  # goes up at every write, so the browser copy knows to keep its files

    # -------------------------------------------------------------- the player's moves
    def hello(self):
        return {'ok': True, 'version': VERSION, 'build': BUILD, 'saves': self.saves(), 'playing': self.state is not None}

    def new(self, seed=None):
        kept = None
        if self.state is not None and self.state.get('Screen') not in ('create', 'over'):
            self.save()
        if self._keep():
            kept = self._whose(self._path(BEFORE[0]))
        self.state, self.landing, self.screen = game.new_game(seed), None, 'title'
        snap = self._snap(game.view(self.state), None)
        if kept and kept[0]:
            snap['toast'] = '%s is kept under Saved captains.' % kept[0]
        return snap

    def act(self, cmds):
        """One command, or a short run of them (the chart's one button opens the chart and goes)."""
        if self.state is None:
            return {'error': 'no captain'}
        cmds = [cmds] if isinstance(cmds, str) else list(cmds)
        snap, was = None, self.state.get('Screen')
        for i, cmd in enumerate(cmds):
            if cmd == 'restart':
                return self.new()
            if i < len(cmds) - 1 and cmd not in [c for _, c in game.options(self.state)]:
                if cmd == 'sub:':
                    self._climb()
                continue
            before = self._mark()
            view = game.command(self.state, cmd)
            snap = self._snap(view, before, cmd)
        self._autosave(cmds[-1], snap, was)
        return snap

    def _climb(self):
        """Back to the ramp from a page two or three deep, by its own ways back, so the chart, the ledger and the people on the quay answer from anywhere in port."""
        for _ in range(4):
            opts = game.options(self.state)
            if any(c == 'sub:sheet' for _, c in opts):
                return
            back = next((c for t, c in opts if c == 'sub:'), None) or next((c for t, c in opts if c.startswith('sub:') and t.startswith(('Back', 'Walk away'))), None)
            if back is None:
                return
            game.command(self.state, back)

    def look(self, name):
        """The captain's standee: the player's own pick. It is a picture and nothing else."""
        if self.state is not None and name in LOOKS:
            self.state['Look3D'] = name
        return self.again()

    def prefs(self, new=None):
        """The page's own options (sound, motion, size). A file beside the saves, because the PC window's address changes."""
        path = self._path('options3d.json')
        if new is not None:
            os.makedirs(self.dir, exist_ok=True)
            with open(path, 'w', encoding='utf-8') as f:
                json.dump(new, f)
            self.dirty += 1
            return new
        try:
            with open(path, encoding='utf-8') as f:
                return json.load(f)
        except Exception:
            return {}

    def own_dice(self, on):
        if self.state is not None:
            self.state['OwnDice'] = bool(on)
        return self.again()

    def again(self):
        return self._snap(game.view(self.state), None) if self.state is not None else {'error': 'no captain'}

    # -------------------------------------------------------------- saves: the flat game's files and rules (GEM-500)
    def _path(self, name):
        return os.path.join(self.dir, name)

    def _whose(self, path):
        try:
            d = game.peek(path)
            return (d.get('Pc') or {}).get('Name'), d.get('Seed')
        except Exception:
            return None

    def _keep(self):
        """The captain in captain.json is copied aside before a new one can land on it; the last three are kept."""
        src = self._path(CAPTAIN)
        if not os.path.exists(src):
            return False
        paths = [self._path(n) for n in BEFORE]
        if not (os.path.exists(paths[0]) and self._whose(paths[0]) == self._whose(src)):
            for a, b in ((paths[1], paths[2]), (paths[0], paths[1])):
                if os.path.exists(a):
                    os.replace(a, b)
        shutil.copy2(src, paths[0])
        self.dirty += 1
        return True

    def _can_save(self):
        return self.state is not None and self.state.get('Screen') not in ('create', 'over') and bool(self.state.get('Ship'))

    def save(self, slot=None):
        if not self._can_save():
            return {'ok': False, 'why': 'A captain is saved once they have a ship.' if self.state is not None else 'No captain yet.'}
        if slot and self.state.get('Difficulty') == 'master':
            return {'ok': False, 'why': 'I am a master keeps one save: the captain\'s own.'}
        os.makedirs(self.dir, exist_ok=True)
        game.save(self.state, self._path('slot-%d.json' % int(slot) if slot else CAPTAIN))
        self.dirty += 1
        return {'ok': True, 'saves': self.saves()}

    def saves(self):
        out = []
        for f in (os.listdir(self.dir) if os.path.isdir(self.dir) else []):
            if not is_save_name(f):
                continue
            try:
                d = game.peek(self._path(f))
                pc, ship = d.get('Pc') or {}, d.get('Ship') or {}
                at = next((s['Name'] for s in (d.get('Sector') or {}).get('Systems', []) if s.get('Id') == d.get('At')), '?')
                out.append({'File': f, 'Name': pc.get('Name', '?'), 'Level': pc.get('Level', 1), 'Ship': ship.get('Name', '?'), 'Day': d.get('Day', 1), 'At': at, 'Marks': int(d.get('Marks', 0)),
                            'Owed': int(ship.get('Balance', 0)), 'Look': d.get('Look3D') or READY_LOOK.get(pc.get('Name')) or LOOK_FOR.get(pc.get('Career'), LOOKS[0]),
                            'Kind': 'As you go' if f == CAPTAIN else ('Slot %s' % f[5:-5] if f.startswith('slot-') else 'Kept when you chose New'),
                            'When': int(os.path.getmtime(self._path(f)))})
            except Exception:
                out.append({'File': f, 'Name': 'A save that cannot be read', 'Bad': True, 'When': 0})
        return sorted(out, key=lambda s: -s['When'])

    def load(self, name=None):
        found = self.saves()
        name = name or next((s['File'] for s in found if not s.get('Bad')), None)
        if not name or not is_save_name(name) or os.path.basename(name) != name or not os.path.exists(self._path(name)):
            return {'error': 'That save is not there.'}
        if name in BEFORE:                              # opening the captain before swaps the two (NetRunner's rule)
            now, old, tmp = self._path(CAPTAIN), self._path(name), self._path('swap.tmp')
            if os.path.exists(now) and self._whose(now) != self._whose(old):
                os.replace(now, tmp)
                os.replace(old, now)
                os.replace(tmp, old)
                name = CAPTAIN
                self.dirty += 1
        try:
            self.state = game.load(self._path(name))
        except Exception as e:
            return {'error': 'That save cannot be read (%s).' % type(e).__name__}
        if self.state.get('Screen') in ('scene', 'shark', 'portcard'):          # what was said before the scene is old news on a load; the scene speaks first
            self.state['Out'] = []
        self.landing, self.screen = self._landing(), 'title'
        return self._snap(game.view(self.state), None)

    def _landing(self):
        return (self.state.get('At'), self.state.get('LandDay'))

    def _autosave(self, cmd, snap, was=''):
        """The game saves itself at every landing (GEM-500; NetRunner's rule), and when a scene or a fight ends at the ramp."""
        s = self.state
        if was == 'create' and self._can_save():                                # a new captain has a ship: kept from here on, through the opening too (GEM-720, NetRunner and Oracle)
            self.save()
            snap['saved'] = True
            return
        if s.get('Sub') or s.get('Screen') not in ('arrive', 'port') or not self._can_save():
            return
        if self._landing() != self.landing or (s['Screen'] == 'port' and (was in ('scene', 'fight') or str(cmd).startswith(('ev:', 'done')))):
            self.landing = self._landing()
            self.save()
            snap['saved'] = True

    # -------------------------------------------------------------- reading a move
    def _mark(self):
        s = self.state
        ship = s.get('Ship') or {}
        return {'At': s.get('At'), 'Sub': s.get('Sub') or '', 'Day': s.get('Day'), 'Marks': s.get('Marks'), 'Fuel': ship.get('Fuel'), 'Hp': ship.get('Hp'), 'Level': (s.get('Pc') or {}).get('Level'),
                'Party': [p['Name'] for p in (s.get('Boarding') or {}).get('Party') or []], 'Fight': copy.deepcopy(s.get('Fight')) if s.get('Screen') == 'fight' else None, 'Flags': list(s.get('Flags') or []), 'Missed': ship.get('Missed', 0),
                'Crew': [c['Name'] for c in ship.get('Crew', [])], 'Scene': dict(s.get('Scene') or {}), 'Cargo': dict(ship.get('Cargo') or {})}

    def _snap(self, view, before, cmd=''):
        s = self.state
        self.view = view
        mode, ship = view['Mode'], (s.get('Ship') or {})
        said = [str(x) for x in (s.get('Out') or [])]
        lines, joined = [{'T': str(l), 'K': line_kind(l, ship.get('Name', ''))} for l in view['Text']], 0
        for i in range(len(lines) - 1, 0, -1):         # the flat game wraps some lines by hand; here the page does the wrapping
            a, b = lines[i - 1], lines[i]
            if a['K'] in ('plain', 'head') and b['K'] == 'plain' and i != len(said) and b['T'][:1].islower() and (a['T'].rstrip()[-1:].isalnum() or a['T'].rstrip()[-1:] in ',;'):
                a['T'] = a['T'].rstrip() + ' ' + b['T'].strip()
                del lines[i]
                joined += i < len(said)
        foes = [f['Ship'] for f in (((before or {}).get('Fight') or s.get('Fight') or {}).get('Foes') or [])] + ((before or {}).get('Party') or [])
        for l in lines:
            m = _SAID.match(l['T'].strip()) if l['K'] in ('said', 'ship') else None
            if m:
                l['Who'], l['T'] = m.group(1), m.group(2)
            if l['K'] in ('win', 'lose', 'roll'):
                l['T'] = l['T'].strip().replace(dice.TAG, '', 1).strip()
                if l['K'] != 'roll' and any(l['T'].startswith(n) for n in foes):       # their hit is not good news
                    l['K'] = 'lose' if l['K'] == 'win' else 'roll'
        self._first_span(before, lines, said)
        for l in lines:
            l['T'] = plain_roll(l['T']) if l['K'] in ('win', 'lose', 'roll') else plain(l['T'])
        if mode == 'create' and (s.get('Create') or {}).get('Step') == 'tail':
            lines[len(said) - joined:] = [{'T': t, 'K': k} for t, k in MAP_WORDS]
        if s.get('Sub') == 'outfit':                                                               # the numbers stand on the replies; here is what the thing is
            for l in lines:
                l['T'] = self._ware(l['T'])
        if any(o['Cmd'].startswith('talent:') for o in view['Options']):                      # each talent stands in its own reply; the text need not say it twice
            lines = [l for l in lines if not l['T'].lstrip().startswith('[Tier ')]
        out = {'Mode': mode, 'Sub': s.get('Sub') or '', 'Title': 'The Marigold Compact' if view['Title'] == 'Starfall' and mode != 'scene' else view['Title'], 'Lines': lines, 'New': len(said) - joined, 'Options': self._options(view), 'Input': view['Input'],
               'Strip': self._strip(), 'Ship': self._ship(), 'Crew': self._crew(), 'Captain': self._captain(), 'OwnDice': bool(s.get('OwnDice')), 'Dirty': self.dirty,
               'Version': VERSION, 'Seed': s.get('Seed')}
        out['Tabs'] = []
        for o in out['Options']:
            if o['Tab'] not in out['Tabs']:
                out['Tabs'].append(o['Tab'])
        out['Root'] = self._root(view)
        if out['Root']:
            out['Tabs'] = [t for t in PORT_TABS if t in out['Tabs']]
        elif mode == 'port':
            out['Tabs'].sort(key=lambda t: SUB_ORDER.index(t) if t in SUB_ORDER else len(SUB_ORDER) + (t == 'Back'))
        if s.get('Sector') and ship:
            out['Map'] = self._map(view['Map'])
            out['Dock'] = self._dock(view)
        out['Stage'] = self._stage(view)
        if mode == 'fight':
            out['Fight'] = self._fight(s['Fight'])
        if mode == 'boarding':
            out['Board'] = self._board(boarding.fight(s))
        out['Moves'] = self._moves(before, said)
        out['Rolls'] = [r for r in (read_roll(l) for l in said) if r]
        out['Sound'] = {'Cues': sound.cues(self.screen, mode, view['Text'] if before is not None else []), 'Bed': sound.bed(mode), 'Tune': sound.tune('fight' if mode == 'boarding' else mode)}
        out['Films'] = self._films(before)
        out['Hint'] = self._hint(view, out)
        out['OpenLedger'] = self._payday(before, out)
        self.screen = mode
        return out

    def _hint(self, view, out):
        """Which first-hour line belongs on this screen (page/words.json has the lines). The page shows each until it is ticked off."""
        s, mode = self.state, view['Mode']
        sid = (s.get('Scene') or {}).get('Id', '') if mode == 'scene' else ''
        if mode == 'create':
            return 'tut_02' if (s.get('Create') or {}).get('Step') not in ('welcome', 'dice', 'ship', 'tail') else ''
        if mode == 'fight':
            return 'tut_08'
        if sid.startswith('counter'):
            return 'tut_01'
        if sid.startswith('ore'):
            return 'tut_04'
        if mode == 'port' and out['Stage']['Set'] == 'chart':
            return 'tut_05'
        return 'tut_03' if mode == 'port' else ''

    def _first_span(self, before, lines, said):
        """The ship's wrong date, once, on the first span (front/first_span.json holds Shakespeare's words)."""
        s = self.state
        if before is None or not before['At'] or s.get('At') == before['At'] or 'firstspan' in s.setdefault('Films3D', []):
            return
        s['Films3D'].append('firstspan')
        try:
            with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'first_span.json'), encoding='utf-8') as f:
                words = json.load(f)['lines']
        except Exception:
            return
        ship = s['Ship']['Name']
        at = next((i + 1 for i, l in enumerate(lines) if l['K'] == 'ship'), 1)
        for n, (who, text) in enumerate(words):
            who = who.replace('{ship}', ship)
            lines.insert(at + n, {'T': text.replace('{ship}', ship), 'K': 'ship' if who == ship else 'said', 'Who': who})
            said.insert(at + n, '%s> %s' % (who, text.replace('{ship}', ship)))

    def _payday(self, before, out):
        """The Ledger opens itself once a captain, as the captain walks off the exchange floor for the first time after the first span."""
        s = self.state
        if before is None or not out['Root'] or 'ledger' in s.setdefault('Films3D', []) or int(s['Day']) < 8 or not before['Sub'].startswith('trade'):
            return False
        s['Films3D'].append('ledger')
        return any(o['Cmd'] == 'sub:ledger' for o in out['Options'])

    def _root(self, view):
        """At the ramp, with the whole port to choose from (a page you only read, like the ledger, keeps those replies)."""
        return view['Mode'] == 'port' and any(o['Cmd'] == 'sub:sheet' for o in view['Options']) and not any(o['Cmd'] == 'sub:' or o['Text'].startswith('Back') for o in view['Options'])

    def _options(self, view):
        s, mode = self.state, view['Mode']
        root = self._root(view)
        out = []
        for o in view['Options']:
            cmd, text = o['Cmd'], o['Text']
            m = _NOTE.match(text)
            label, note = (m.group(1), m.group(2)) if m and mode != 'scene' else (text, '')
            if cmd.startswith('logsee:') and cmd[7:].isdigit() and int(cmd[7:]) < len(captlog.entries(s)):      # the flat game cuts these at 60 letters
                label = captlog.entries(s)[int(cmd[7:])][1]
            odds, price = _ODDS.search(note or text), _PRICE.search(note or text)
            if cmd.startswith('gbuy:'):
                note = _HURT.sub(lambda m: '%s to %d damage, %s with %s, %s' % (m.group(1), int(m.group(1)) * int(m.group(2)), m.group(3), m.group(4), m.group(5)), note)
            label, note = plain(label), plain(note)
            if mode == 'create' and cmd.startswith(('tail:', 'reseed')):
                label = MAP_REPLY(cmd)
            if price and not odds:                                          # the sum stands on the right; the words need not say it again
                note = re.sub(r'(?:^|[,;] )%s mk(?! a cycle)(?:$|[,;] )' % re.escape(price.group(1)), '', note, count=1)
                note = 'a lot, to begin with' if note == 'from %s mk a lot' % price.group(1) else note
            if odds and note and cmd != 'yield':                            # the odds stand on the right too
                note = re.sub(r'\s*\b%s%%' % odds.group(1), '', note, count=1).strip(' ,;')
            if cmd.startswith('ability:'):
                label, note = self._ability(cmd[8:], label, note)
            if cmd.startswith(('job:take:', 'sub:job:')) and mode == 'port':
                note, pay = self._work(cmd)
                price = price or _PRICE.search(pay)
                label = label.replace(': fetch to ', ': fetch from ')
            keys = (cmd, ':'.join(cmd.split(':')[:2]), cmd.split(':')[0])
            if cmd == 'sub:' or (mode == 'port' and text.startswith('Back')) or (cmd == 'sub:hall' and text.startswith('Walk away')):
                tab = 'Back'
            elif root:
                tab = next((PORT_TAB[k] for k in keys if k in PORT_TAB), 'Story' if cmd.startswith(('scene:', 'pick')) else 'Captain')
            elif mode == 'fight':
                tab = FIGHT_TAB.get(keys[1], 'The move')
            elif mode == 'port':
                tab = GEAR_TAB.get((gear.item(cmd[5:]) or {}).get('Kind'), 'Buy') if keys[2] == 'gbuy' else SUB_TAB.get(cmd.split(':')[2] if cmd.startswith('sub:qty:') else keys[2], 'More')
            else:
                tab = 'Reply'
            out.append({'Cmd': cmd, 'Text': label, 'Note': note, 'Odds': int(odds.group(1)) if odds and cmd != 'yield' else None, 'Price': price.group(1) if price and not odds else None,
                        'Tab': tab, 'Roll': self._rolls(cmd, text), 'Earns': cmd.startswith(EARNS), 'Off': label.startswith('(') and mode == 'port'})
        return out

    def _ware(self, text):
        """The outfitter's list, in the data's own words for each thing (the flat game never shows them). A line that promises a rule stays out."""
        g = gear.item(text.strip().split('  ')[0].split(' \u00b7 ')[0].strip())
        says = (g or {}).get('Says') or ''
        return '%s \u00b7 %s' % (g['Id'], says) if says and not re.search(r'\d|check|bonus|works from|Without|One group|customs stop', says) else text

    def _work(self, cmd):
        """How far, how much room and by when, beside the job itself: the board's own facts, where the hand is (the text above may have scrolled away)."""
        s, i = self.state, int(cmd.split(':')[2])
        here = s['At']
        if cmd.startswith('job:take:'):
            j = jobs.board(s, sector.here(s))[i]
            far, lots, due, pay = j['Place'], j['Lots'], j['Due'], j['Pay']
        else:
            j = commissions.offers(s, sector.here(s))[i]
            far, lots, due, pay = j['Target'], j['Holds'] if j['Kind'] == 'courier' else 0, j['By'], j['Pay']
        n = sector.distance(s, here, far)
        bits = ['%d span%s' % (n, '' if n == 1 else 's')] if 0 < n < 9 else []
        if cmd.startswith('job:take:') and j['Verb'] == 'fetch' and bits:
            bits = [bits[0] + ' and back']
        bits += ['%d lot%s of hold' % (lots, '' if lots == 1 else 's')] if lots else []
        return ', '.join(bits + ['by day %d' % due]), core.mk(pay)

    def _ability(self, ab, label, note):
        """'STR 11 to 12' says nothing to a new captain. The whole word, and the skills that roll with it, yours first (from the rules' own table)."""
        name = glossary.ABILITIES.get(ab)
        if not name or not label.startswith(ab + ' '):
            return label, note
        mine = (self.state.get('Pc') or {}).get('Skills') or {}
        use = sorted((k for k, v in core.data()['Skills'].items() if v == ab), key=lambda k: -int(mine.get(k) or 0))[:4]
        use += ['your own hit points'] if ab == 'END' else []
        return '%s (%s) %s' % (name, ab, label[len(ab) + 1:]), '%s: %s' % (', '.join(use), note) if use and note else note

    def _rolls(self, cmd, text):
        """Is this reply a die in the captain's own hand? (the flat game's rule)"""
        if cmd.startswith(NO_ROLL):
            return False
        if cmd.startswith('go:') and self.state.get('Ship'):
            return bool(travel.plot_odds(self.state, cmd[3:])[1])
        return bool(_ODDS.search(text))

    def _strip(self):
        s, ship = self.state, self.state.get('Ship')
        if not ship or not s.get('Sector'):
            return None
        owes = ship['Balance'] > 0
        r = dict(game.ribbon(s))
        pay = shipmod.payment_due(s)
        return {'At': sector.here(s)['Name'], 'Day': int(s['Day']), 'Marks': int(s['Marks']), 'DueDay': int(s['Due']) if owes else None, 'DueSum': int(pay) if owes else 0, 'Left': int(s['Due']) - int(s['Day']) if owes else None,
                'Balance': int(ship['Balance']), 'Hull': [ship['Hp'], ship['MaxHp']], 'Soak': ship['Soak'], 'Fuel': [ship['Fuel'], ship['MaxFuel']],
                'Hold': [trade.used_holds(s), ship['Holds']], 'Rating': r.get('Rating'), 'Trade': r.get('Trade'), 'Level': (s.get('Pc') or {}).get('Level')}

    def _captain(self):
        s, pc = self.state, self.state.get('Pc') or {}
        cr = s.get('Create') or {}
        look = s.get('Look3D') or READY_LOOK.get(pc.get('Name') or cr.get('Name')) or LOOK_FOR.get(pc.get('Career') or cr.get('Career'), LOOKS[0])
        return {'Name': pc.get('Name') or cr.get('Name') or '', 'Level': pc.get('Level', 1), 'Xp': pc.get('Xp'), 'Look': look, 'Looks': LOOKS, 'Abilities': (pc.get('Abilities') or {}) if s.get('Screen') != 'create' or cr.get('Step') not in ('welcome', 'dice', 'name') else {},
                'Skills': pc.get('Skills') or {}, 'Career': pc.get('Career') or '', 'Rank': pc.get('Rank') if isinstance(pc.get('Rank'), str) else '', 'Age': pc.get('Age'), 'Terms': pc.get('Terms'), 'Scars': pc.get('Scars') or [],
                'Step': cr.get('Step') if s.get('Screen') == 'create' else None}

    def _ship(self):
        s, ship = self.state, self.state.get('Ship')
        if not ship:
            return None
        hurt = [k for k, v in (ship.get('Systems') or {}).items() if v and v >= 1]
        return {'Name': ship['Name'], 'Class': ship['Class'], 'Hull': [ship['Hp'], ship['MaxHp']], 'Soak': ship['Soak'], 'Fuel': [ship['Fuel'], ship['MaxFuel']], 'Span': ship['Span'],
                'Turrets': ship['Turrets'], 'Loads': list(ship.get('Loads') or []), 'Hurt': hurt, 'Balance': ship['Balance'], 'Pic': 'ship_' + str(ship.get('Hull', 'tern'))}

    def _pic(self, name, role='', text=''):
        low = str(name).lower()
        for k, p in CREW_PIC.items():
            if k in low:
                return p
        her = re.search(r'\b(woman|she|her|girl)\b', text, re.I)
        look = self._captain()['Look']
        pool = [p for p in (WOMEN if her else MEN + WOMEN) if p != look] or ['pawn']
        return pool[_hash(name) % len(pool)]

    def _crew(self):
        s, ship = self.state, self.state.get('Ship')
        if not ship:
            return None
        cap = self._captain()
        rows = [{'Name': cap['Name'], 'Post': 'Captain', 'Pic': cap['Look'], 'Skill': 'level %s' % cap['Level'], 'Pay': 0}]
        for c in ship['Crew']:
            rows.append({'Name': c['Name'], 'Post': c['Role'], 'Pic': self._pic(c['Name'], c['Role']), 'Skill': '%s %d' % (c['Skill'], c['Level']), 'Pay': c['Pay']})
        cyc = int(core.data().get('Paper', {}).get('CycleDays', 28)) if isinstance(core.data().get('Paper'), dict) else 28
        return {'Rows': rows, 'Berths': ship['Cabins'], 'WageDay': int(s.get('Cycle') or cyc), 'Booked': int(s.get('Booked') or 0)}

    def _map(self, m):
        s = self.state
        legal = {c for _, c in game.options(s)}
        at_port = s.get('Screen') == 'port'
        ports = (s.get('Ledger') or {}).get('Ports') or {}
        cargo = [g for g, n in (s['Ship'].get('Cargo') or {}).items() if n]
        out = []
        for d in m['Systems']:
            sy = sector.get(s, d['Id'])
            r = d['Reach']
            row = {'Id': d['Id'], 'Name': d['Name'], 'X': d['X'], 'Y': d['Y'], 'Faction': d['Faction'], 'Holder': FACTIONS.get(d['Faction'], d['Faction']), 'Type': d['Pattern'], 'Danger': d['Danger'], 'Law': sy.get('Law'),
                   'Seat': d['Seat'], 'Here': d['Here'], 'Reach': r, 'Seen': d['Seen'], 'Target': d['Target'], 'Log': d['Log'], 'Rivals': d['Rivals'], 'Line': sy.get('Line') or '',
                   'Spans': max(1, sector.distance(s, s['At'], d['Id'])) if not d['Here'] else 0}
            if at_port and r and not d['Here']:
                why = travel.can_go(s, d['Id'])
                pct, mine = travel.plot_odds(s, d['Id'])
                row.update({'Go': not why, 'Why': why or '', 'Odds': pct, 'Mine': bool(mine), 'Lands': int(s['Day']) + travel.DAYS, 'Left': s['Ship']['Fuel'] - 1, 'Pump': bool(sy.get('Pattern'))})
            if sy.get('Pattern'):
                row['Sells'] = [trade.name(g) for g in trade.GOODS if trade.sells(sy, g)]
                row['Buys'] = [trade.name(g) for g in trade.GOODS if trade.buys(sy, g)]
                row['Wants'] = [trade.name(g) for g in cargo if trade.buys(sy, g)]
            seen = ports.get(d['Id'])
            if seen:
                row['Prices'] = {'Day': seen.get('Day'), 'Rows': [[trade.name(g), v[0], v[1]] for g, v in list((seen.get('Goods') or {}).items())[:9] if isinstance(v, list) and len(v) > 1]}
            out.append(row)
        return {'Systems': out, 'Lanes': m['Lanes'], 'X0': m['X0'], 'W': m['W'], 'H': m['H'], 'Route': m['Route'], 'Days': travel.DAYS, 'Chart': 'sub:chart' in legal or s.get('Sub') in ('chart', 'autopick')}

    def _dock(self, view):
        """The quay: who stands on it, the hold as tiles, and the market."""
        s, here = self.state, sector.here(self.state)
        legal = [c for _, c in game.options(s)]
        root = self._root(view)
        tabs = {o['Tab'] for o in self._options(view)} if root else set()
        people_ = []
        for key, name, does, pic, cmd, tab in CONTACTS:
            here_now = here.get('Pattern') and (not root or (cmd in legal if cmd.startswith('sub:') else tab in tabs))
            people_.append({'Key': key, 'Name': name, 'Does': does, 'Pic': pic if pic != self._captain()['Look'] else 'contact_trooper', 'Cmd': cmd, 'Tab': tab, 'On': bool(here_now)})
        sub = s.get('Sub') or ''
        busy = 'factor' if sub.startswith(('trade', 'qty', 'market', 'exchange', 'spec')) else 'broker' if sub.startswith(('jobs', 'hall', 'freight', 'job')) else \
            'harbour' if sub.startswith(('yard', 'outfit', 'hulls', 'tech', 'claim')) else 'hands' if sub.startswith('crew') else 'stranger' if sub.startswith(('log', 'journal')) else ''
        goods = []
        if here.get('Pattern'):
            for g in trade.GOODS:
                have = s['Ship']['Cargo'].get(g, 0)
                b, v = trade.can_buy(s, here, g), trade.can_sell(s, here, g)
                goods.append({'Id': g, 'Name': trade.name(g), 'Sells': trade.buy_price(s, here, g) if trade.sells(here, g) else None, 'Pays': trade.sell_price(s, here, g) if trade.buys(here, g) else None,
                              'Have': have, 'Paid': (s.get('Paid') or {}).get(g) if have else None, 'CanBuy': b, 'CanSell': v, 'BuyAll': trade.cost_of(s, here, g, b) if b else 0,
                              'SellAll': trade.take_of(s, here, g, v) if v else 0, 'Shut': g in (s.get('Refused') or {}), 'NoBuy': '' if b else self._no_buy(here, g), 'NoSell': '' if v else self._no_sell(here, g, have)})
        return {'Port': here['Name'], 'Type': here.get('Pattern') or '', 'Holder': FACTIONS.get(here['Faction'], ''), 'Law': here.get('Law'), 'Danger': here['Danger'], 'Contacts': people_, 'Busy': busy,
                'Goods': goods, 'Tiles': [{'Name': n, 'Kind': k, 'N': c} for n, k, c in self._tiles()], 'Trading': sub == 'trade', 'TradeCmd': 'sub:trade' if 'sub:trade' in legal else ''}

    def _no_buy(self, here, g):
        """Why a buy button is shut, in the order trade.can_buy looks at it."""
        s = self.state
        if not trade.sells(here, g):
            return 'Not sold'
        if g in (s.get('Refused') or {}) or shocks.shut(here):
            return 'Shut to you'
        if trade.free_holds(s) <= 0:
            return 'Hold is full'
        return 'None left' if here['Port'][g]['Stock'] <= 0 else 'Short of marks'

    def _no_sell(self, here, g, have):
        s = self.state
        if not have:
            return 'None aboard'
        if not trade.buys(here, g):
            return 'Not wanted'
        if g in (s.get('Refused') or {}) or shocks.shut(here) or shocks.wont_buy(here, g):
            return 'Shut to you'
        return 'Full up'

    def _tiles(self):
        s, ship = self.state, self.state['Ship']
        out = [(trade.name(g), 'cargo', n) for g, n in ship['Cargo'].items() if n]
        rest = trade.used_holds(s) - sum(n for _, _, n in out)
        if rest > 0:
            out.append(('Freight and sealed lots', 'freight', rest))
        free = trade.free_holds(s)
        if free > 0:
            out.append(('Free', 'free', free))
        return out

    def _stage(self, view):
        """Which set stands on the table, and who is on it."""
        s, mode = self.state, view['Mode']
        cap = self._captain()
        me = {'Name': cap['Name'] or 'You', 'Pic': cap['Look'], 'Side': 'you'}
        if mode == 'create' and cap['Step'] in ('welcome', 'dice', 'ship', 'tail'):
            return {'Set': 'pad3d', 'Still': '', 'Cast': [], 'Step': cap['Step']}
        if mode == 'create':
            return {'Set': 'create', 'Still': SETS['create'], 'Cast': [me], 'Step': cap['Step']}
        if mode == 'fight':
            return {'Set': 'fight', 'Still': '', 'Cast': []}
        if mode == 'arrive':
            foe = None
            text = ' '.join(l for l in view['Text'])
            if re.search(r'hail|contact|raider|Wake|Lowlan|pirate|boarding', text, re.I) and len(view['Options']) > 1:
                foe = 'foe_kite'
            return {'Set': 'mark', 'Still': '', 'Cast': [], 'Foe': foe, 'World': sector.here(s)['Name'], 'Type': sector.here(s).get('Pattern') or ''}
        if mode == 'port':
            sub = s.get('Sub') or ''
            return {'Set': 'chart' if sub in ('chart', 'autopick') else 'dock', 'Still': 'exchange' if sub.startswith(('trade', 'qty', 'market', 'exchange', 'spec')) else PORTS.get(sector.here(s)['Name']) or PORTS.get(sector.here(s).get('Pattern'), 'quay'), 'Cast': []}
        if mode == 'boarding':
            f = boarding.fight(s)
            ours = [{'Name': p['Name'], 'Pic': me['Pic'] if p['You'] else self._pic(p['Name']), 'Side': 'you' if p['You'] else 'ours'} for p in f['Side']]
            rough = [x for x in ('contact_trooper', 'contact_suit', 'contact_keeper', 'contact_rigger') if x != me['Pic']]
            them = [{'Name': p['Name'], 'Pic': rough[i % len(rough)], 'Side': 'them'} for i, p in enumerate(f['Party'])]
            return {'Set': 'boarding', 'Still': ('boarding', 'corridor', 'bridge')[min(2, f['Room'])], 'Cast': ours + them}
        if mode == 'shark':
            return {'Set': 'diorama', 'Still': 'trust', 'Cast': [me, {'Name': 'Mister Selwood', 'Pic': 'contact_auditor' if me['Pic'] != 'contact_auditor' else 'contact_factor', 'Side': 'them'}, {'Name': FIXED['clerk'][0], 'Pic': FIXED['clerk'][1], 'Side': 'them'}]}
        if mode == 'portcard':
            k = (s.get('PortCard') or {}).get('Id', '')
            name, pic = PORT_WHO.get(k, ('A stranger', 'contact_keeper'))
            if k == 'rival':
                r = rivals.by_id(s, s['PortCard'].get('Rival'))
                name = rivals.info(r)['Captain'] if r else name
            return {'Set': 'diorama', 'Still': 'corridor' if k in ('friend', 'rival', 'stranger', 'brawl') else 'quay', 'Cast': [me, {'Name': name, 'Pic': pic if pic != me['Pic'] else 'contact_suit', 'Side': 'them'}]}
        if mode == 'over':
            return {'Set': 'diorama', 'Still': 'bridge', 'Cast': [me]}
        sc = s.get('Scene') or {}
        mod, sid = sc.get('Module', ''), sc.get('Id', '')
        key = next((k for m, p, k in SCENE_SET if m == mod and sid.startswith(p)), None) if mode == 'scene' else 'port'
        cast, seen = [me], {me['Name']}
        text = ' '.join(l for l in view['Text'])
        for w in WITH.get(key, []):
            name, pic = FIXED[w] if w in FIXED else (next((c['Name'] for c in (s.get('Ship') or {}).get('Crew', []) if w in c['Name'].lower()), w.title()), CREW_PIC[w])
            cast.append({'Name': name, 'Pic': pic, 'Side': 'them'})
            seen.add(name)
        for c in (s.get('Ship') or {}).get('Crew', []):
            last = c['Name'].split()[-1]
            if last in text and c['Name'] not in seen and not any(x['Name'].split()[-1] == last for x in cast):
                cast.append({'Name': c['Name'], 'Pic': self._pic(c['Name']), 'Side': 'them'})
                seen.add(c['Name'])
        for n in people.speakers(s, [str(x) for x in view['Text']]):
            if not any(n.split()[-1] in x['Name'] or x['Name'].split()[-1] in n for x in cast):
                cast.append({'Name': n, 'Pic': self._pic(n, text=text), 'Side': 'them'})
        if sid.startswith('brandis'):
            cast.append({'Name': 'Brandis', 'Pic': 'contact_brandis', 'Side': 'them'})
        if len(cast) == 1:                             # a scene with somebody the words never name: the role stands there
            m = _ROLE.search(text)
            if m:
                pic = ROLES_ON[m.group(1).lower()]
                cast.append({'Name': 'The ' + m.group(1).lower(), 'Pic': pic if pic != me['Pic'] else 'contact_trooper', 'Side': 'them'})
        for p, name, pic in WHO_AT.get(mod, []) if mode == 'scene' else []:
            if sid.startswith(p):
                last = name.split()[-1]
                cast = [c for c in cast if c['Name'].split()[-1] != last and c['Name'] not in ('The clerk', 'The officer')]
                cast.insert(1, {'Name': name, 'Pic': pic if pic != me['Pic'] else 'contact_trooper', 'Side': 'them'})
                break
        if key is None:
            key = 'galley' if any(x['Pic'] in ('crew_prew', 'crew_halloran') for x in cast[1:]) else 'port'
        place = next((k for p, k in PLACES.get(mod, []) if sid.startswith(p)), None) if mode == 'scene' else None
        return {'Set': 'hail' if key == 'hail' else 'diorama', 'Still': place or SETS.get(key, 'quay'), 'Cast': cast[:4], 'Foe': 'foe_tern' if key == 'hail' else None, 'Ship': key == 'pad'}

    def _fight(self, f):
        s, ship = self.state, self.state['Ship']
        seats = shipfight.seats(s)
        foes = []
        for i, e in enumerate(f['Foes']):
            foes.append({'I': i, 'Name': e['Ship'], 'What': e['Name'], 'Kind': e['Kind'], 'Hull': [max(0, e['Hull']), e['MaxHull']], 'Soak': e['Soak'], 'Def': shipfight.foe_def(e), 'Guns': e['Guns'], 'Wing': e.get('Wing', 0),
                         'Pic': FOE_PIC.get(e['Kind'], 'foe_kite'), 'Out': bool(e.get('Gone') or e.get('Dead') or e['Hull'] <= 0), 'N': 2 if e['Kind'] == 'wasps' and e['Hull'] * 2 > e['MaxHull'] else 1,
                         'Sys': {k: v for k, v in (e.get('Sys') or {}).items() if v}})
        o = shipfight.orders(s) or {}
        return {'Round': f['Round'], 'Band': f['Band'], 'Mod': shipfight.band_mod(s), 'Run': f.get('Run', 0), 'Def': shipfight.my_def(s), 'Foes': foes, 'Wing': f.get('Out', 0),
                'Power': o.get('power', 'guns'), 'Sensors': o.get('sensors') or 'watching', 'Aim': o.get('aim') or '', 'Seats': {k: v or 'automation' for k, v in seats.items()} if isinstance(seats, dict) else {}, 'Why': f.get('Why', '')}

    def _board(self, f):
        """The boarding fight as the rail and the table show it."""
        def one(p):
            return {'Name': p['Name'], 'Hp': [max(0, p['Hp']), p['MaxHp']], 'Down': bool(p['Down']), 'Role': p.get('Role', '')}
        return {'Round': f['Round'], 'Room': boarding.ROOMS[min(2, f['Room'])], 'What': f['What'], 'Melee': f['Melee'], 'Cover': f['Cover'], 'Hatch': f['Hatch'], 'Us': [one(p) for p in f['Side']], 'Them': [one(p) for p in f['Party']]}

    def _moves(self, before, said):
        """What the page plays out: shots, hurts, a span, a level, lots carried."""
        if before is None:
            return []
        s, out = self.state, []
        ship = s.get('Ship') or {}
        f0 = before['Fight']
        if f0:
            names = [(i, e['Ship']) for i, e in enumerate(f0['Foes'])]
            for k, l in enumerate(said):
                if not dice.is_roll(l) or 'turret' not in l and 'attack' not in l and 'Wing' not in l:
                    continue
                body = l.split(']', 1)[-1].strip()
                hit = bool(re.search(r'\b(HIT|CRITICAL)\b', body))
                held = hit and 'all of it soaked' in ' '.join(said[k + 1:k + 2])                  # the shield took the lot: nobody is hurt
                foe = next((i for i, n in names if body.startswith(n)), None)
                m = _D20.search(body)
                if foe is not None:
                    out.append({'Type': 'shot', 'From': foe, 'To': 'me', 'Hit': hit, 'Held': held, 'D20': int(m.group(1)) if m else None})
                else:
                    to = next((i for i, n in names if (' at ' + n) in body), next((i for i, e in enumerate(f0['Foes']) if e['Hull'] > 0), 0))
                    out.append({'Type': 'shot', 'From': 'me', 'To': to, 'Hit': hit, 'Held': held, 'D20': int(m.group(1)) if m else None})
            now = (s.get('Fight') or {}).get('Foes') or []
            for i, e in enumerate(f0['Foes']):
                after = now[i]['Hull'] if i < len(now) and s.get('Screen') == 'fight' else (0 if s.get('LastFight') == 'won' else e['Hull'])
                if after < e['Hull']:
                    out.append({'Type': 'hurt', 'Who': i, 'N': e['Hull'] - after, 'Dead': after <= 0})
            if before['Hp'] is not None and ship.get('Hp', 0) < before['Hp']:
                out.append({'Type': 'hurt', 'Who': 'me', 'N': before['Hp'] - ship['Hp'], 'Dead': False})
            if s.get('Screen') != 'fight':
                out.append({'Type': 'fightover', 'How': s.get('LastFight') or ''})
        if before['At'] and s.get('At') and s['At'] != before['At']:
            a, b = sector.get(s, before['At']), sector.get(s, s['At'])
            crew = [{'Who': _SAID.match(x.strip()).group(1), 'T': _SAID.match(x.strip()).group(2)} for x in said if _SAID.match(x.strip())]
            out.append({'Type': 'span', 'From': a['Name'], 'To': b['Name'], 'FromId': a['Id'], 'ToId': b['Id'], 'Days': int(s['Day']) - int(before['Day']), 'Day': int(before['Day']),
                        'Fuel': (before['Fuel'] or 0) - ship.get('Fuel', 0), 'Marks': int(s['Marks']) - int(before['Marks']), 'Fares': int(s.get('Fares') or 0), 'Late': any('days late' in x or 'day late' in x for x in said), 'Said': crew[:4]})
        elif before['Day'] is not None and s.get('Day') and int(s['Day']) > int(before['Day']):
            out.append({'Type': 'days', 'N': int(s['Day']) - int(before['Day'])})
        lv = (s.get('Pc') or {}).get('Level')
        if before['Level'] and lv and lv > before['Level'] and s.get('Screen') != 'create':
            out.append({'Type': 'level', 'N': lv})
        d = sum((ship.get('Cargo') or {}).values()) - sum(before['Cargo'].values())
        if d and s.get('Screen') in ('port', 'scene'):
            out.append({'Type': 'lots', 'N': d})
        return out

    def _films(self, before):
        """Which film slot is due now. Each plays once a captain, at the moment, never on a load. 03 is for a dead hand only,
        04 for the Trust's arrears only (Shakespeare, 16:37). The page skips a slot whose file is missing."""
        if before is None:
            return []
        s, ship = self.state, self.state.get('Ship') or {}
        seen = s.setdefault('Films3D', [])
        due = []
        if (s.get('Scene') or {}).get('Id') == 'pad' and before['Scene'].get('Id') != 'pad':
            due.append('commission')
        if 'cut-lift' in s.get('Flags', []) and 'cut-lift' not in before['Flags']:
            due.append('span')
        if any(c.get('Dead') for c in ship.get('Crew', [])):
            due.append('loss')
        if ship.get('Missed', 0) > before['Missed']:
            due.append('audit')
        if any(e in s.get('Flags', []) and e not in before['Flags'] for e in ENDINGS):
            due.append('berth')
        due = [d for d in due if d not in seen]
        seen.extend(due)
        done = next((e for e in ENDINGS if e in s.get('Flags', [])), '')
        end = game.ENDING_NAME[done] if done else ''
        return [{'Slot': d, 'File': FILMS[d], **({'End': end, 'Line': ENDING_LINE.get(done, '')} if d == 'berth' else {})} for d in due]


_one = None


def call(name, args_json='[]'):
    """The page's one door: call('act', '["fire"]') -> JSON. Never raises: a fault comes back as text for the page to show."""
    global _one
    if _one is None:
        _one = Session()
    if name not in ('hello', 'new', 'act', 'look', 'own_dice', 'again', 'save', 'saves', 'load', 'prefs'):
        return json.dumps({'error': 'unknown call'})
    try:
        t = time.time()
        r = getattr(_one, name)(*json.loads(args_json or '[]'))
        if isinstance(r, dict):
            r['Ms'] = int((time.time() - t) * 1000)
        return json.dumps(r)
    except Exception:
        import traceback
        return json.dumps({'error': 'The game hit a fault.', 'trace': traceback.format_exc()[-1800:]})
