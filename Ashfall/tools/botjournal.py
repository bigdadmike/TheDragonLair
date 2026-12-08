"""botjournal.py - bots play Ashfall and keep a shorthand journal of what a player would trip over (Doc 1.9.11, the owner's
idea: "when you have bots play they should journal as well, maybe in shorthand for you").

usage: python tools/botjournal.py [games] [steps] [out.txt]

Each line: B<n> seed<s> origin/role d<day> module:scene TAG detail. Same tag at the same scene is written once, with a count
at the end of the run. Tags:
  FORCED  a story screen whose one reply is a fight or a roll: a risk the player cannot refuse
  SAME    a roll whose pass and fail go to the same scene and says nothing of its own (PassText/FailText)
  ODDS    the fight button was wrong: it said fine and the party lost, or "This will go badly" and they won with most HP left
  LOOP    the same scene six times in twenty moves
  DEAD    no reply open (the engine's "Move on." fallback)
  TEXT    an unfilled {slot} in what the player reads
  HUNGRY  the party is Hungry (the bill unpaid) for 7 days running
  GLOW    someone at Sick 2 (rads 20+) and still walking around
  QUIET   four road days running with no encounter and no strange event
  ERR     the engine raised
The static scan (no bots) adds, once per scene:
  COUNT   the text names more or fewer foes than the fight holds
  ALLY    the text puts someone at your side, the fight has no Allies
  ONLY    a "(X only)" label that is not a gate
  NAME    a first name used for different people in three or more modules
It ends with a tally: the worst scenes, the win rate of every main-story fight by role, and how often the odds were wrong.
The bots find where it hurts; Doc then plays those spots by hand (the owner: "it takes you to play for the experience")."""
import collections, glob, json, os, re, sys, traceback
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from ashfall import chargen, fight, game, puzzle, rng, rules

W = {'two': 2, 'three': 3, 'four': 4, 'five': 5, 'six': 6, 'seven': 7, 'eight': 8}


class Journal:
    def __init__(self):
        self.first = {}                     # (tag, where) -> first line
        self.count = collections.Counter()
        self.fights = collections.defaultdict(lambda: collections.Counter())   # where -> role:won / role:lost
        self.odds = collections.Counter()

    def note(self, bot, st, tag, detail, where=None):
        where = where or '%s:%s' % (st.get('Module', ''), st.get('Scene', ''))
        key = (tag, where)
        self.count[key] += 1
        if key not in self.first:
            ch = st['Party'][0] if st.get('Party') else {}
            self.first[key] = 'B%d seed%d %s/%s d%d %s %s %s' % (bot['n'], bot['seed'], ch.get('Origin', '?'), ch.get('Role', '?'),
                                                               st.get('Day', 0), where, tag.ljust(6), detail)


def static_scan(j):
    core = {c['Id']: c for c in rules.content()['Creatures']}
    first_names = collections.defaultdict(set)
    fake = {'n': 0, 'seed': 0}
    for p in sorted(glob.glob(os.path.join(ROOT, 'data', 'modules', '*.json'))):
        m = json.load(open(p, encoding='utf-8'))
        for sid, s in m['Scenes'].items():
            where = '%s:%s' % (m['Id'], sid)
            text = ' '.join(s.get('Text', []))
            for full in re.findall(r'\b([A-Z][a-z]{2,}) [A-Z][a-z]{3,}\b', text):
                first_names[full].add(m['Id'])
            for c in s.get('Choices', []):
                if re.match(r'\(\w+ only\)', c['Text']) and not (c.get('If') or {}).get('role') and not (c.get('If') or {}).get('origin'):
                    j.note(fake, {'Party': []}, 'ONLY', c['Text'][:50], where)
                fg = c.get('Fight')
                if not fg or fg.get('Bounty') or fg.get('FoesByRole'):
                    continue
                n = sum(int(e[1]) for e in fg['Foes'])
                names = ' '.join(core[e[0]]['Name'].lower() for e in fg['Foes'] if e[0] in core)
                for mm in re.finditer(r'\b(Two|Three|Four|Five|Six|Seven|Eight|two|three|four|five|six|seven|eight)\s+([a-z\-]+(?:\s[a-z\-]+)?)', text):
                    if W[mm.group(1).lower()] != n and any(w.rstrip('s') in names for w in mm.group(2).split() if len(w) > 3):
                        j.note(fake, {'Party': []}, 'COUNT', '"%s" vs %d in the fight' % (mm.group(0), n), where)
                if re.search(r'at your side|stands beside you|fights beside you|back to back', text) and not fg.get('Allies'):
                    j.note(fake, {'Party': []}, 'ALLY', text[max(0, text.find('side') - 60):text.find('side') + 10], where)
                break
    common = {'The', 'Old', 'Mother', 'Brother', 'Sister', 'Captain', 'Elder', 'Doc', 'Keeper', 'Warden', 'Hunter', 'Cook', 'Auntie', 'Lord', 'Lady'}
    for name, mods in sorted(first_names.items()):
        if len(mods) >= 3 and name not in common:
            j.note(fake, {'Party': []}, 'NAME', '"%s" in %s' % (name, ', '.join(sorted(mods))), 'data:' + name)


def play(j, n, seed, origin, role, bg, steps, difficulty):
    bot = {'n': n, 'seed': seed}
    rng.init(seed)
    ch = chargen.quick(origin, role, bg, 'Bot')
    st, _ = game.new_game(ch, difficulty, seed=seed, tutor=False)
    recent = collections.deque(maxlen=20)
    hungry = quiet = 0
    last_day = st['Day']
    for i in range(steps):
        m = game.mode(st)
        where = '%s:%s' % (st.get('Module', ''), st.get('Scene', ''))
        recent.append(where)
        if recent.count(where) >= 6 and m == 'story' and st.get('Module') != 'road' and not re.search(r'square|hub|board|inn|tavern|clinic|market|messengers|rumors', where):
            j.note(bot, st, 'LOOP', 'x%d in the last 20 moves' % recent.count(where))
            recent.clear()
        if st['Day'] != last_day:
            if any(c.get('Hungry') for c in st['Party']):
                hungry += st['Day'] - last_day
                if hungry >= 7:
                    j.note(bot, st, 'HUNGRY', '7+ days hungry')
                    hungry = 0
            else:
                hungry = 0
            if any(int(c.get('Rads', 0)) >= 20 for c in game.alive(st)):
                j.note(bot, st, 'GLOW', 'rads %s' % ','.join(str(c.get('Rads', 0)) for c in game.alive(st)))
            last_day = st['Day']
        if m == 'puzzle':
            p = st['Puzzle']
            if not p['Hinted'] and rng.randint(1, 2) == 1:
                game.command(st, 'hint')
                continue
            game.command(st, 'guess ' + ' '.join(puzzle.bot_guess(st)))
            continue
        opts = game.options(st)
        if m == 'fight':
            cur = fight.member(st, fight.current(st))
            out = game.command(st, 'bot' if (cur and cur.get('Bot')) else fight.bot_command(st))
            _after_fight(j, bot, st, out)
            continue
        if m == 'shop':
            game.command(st, opts[-1][1])
            continue
        if not opts or opts == [('Move on.', 'fallback')]:
            j.note(bot, st, 'DEAD', 'no reply open')
        story = [o for o in opts if o[1].startswith('choose')]
        if m == 'story' and len(story) == 1 and st.get('Module') not in ('road', 'gm'):
            only = game.scene(st)['Choices'][int(story[0][1].split()[1])] if story[0][1].split()[1].isdigit() else {}
            if only.get('Fight') or only.get('Check'):          # a risk you cannot refuse; a lone "Go on." is just a page turn
                j.note(bot, st, 'FORCED', story[0][0][:60])
        pick = opts[rng.randint(0, len(opts) - 1)]
        if pick[1].startswith('choose'):
            sc = game.scene(st)
            try:
                c = sc['Choices'][int(pick[1].split()[1])]
            except (IndexError, ValueError, KeyError):
                c = {}
            ck = c.get('Check') or {}
            if ck and ck.get('Pass') == ck.get('Fail') and not ck.get('PassText') and not ck.get('FailText'):
                j.note(bot, st, 'SAME', '%s DC%s "%s"' % (ck.get('Skill'), ck.get('Dc'), c['Text'][:40]))
            if c.get('Fight'):
                _, badly = fight.preview(st, game._fight_foes(st, c['Fight']), ambush=bool(c['Fight'].get('Ambush')))
                st['_jfight'] = {'where': where, 'badly': badly, 'main': 'main' in where or st.get('Module') in ('ember', 'spire', 'rain', 'kessler')}
        out = game.command(st, pick[1])
        _after_fight(j, bot, st, out)
        for l in out:
            if re.search(r'\{[a-z_:]+\}', l):
                j.note(bot, st, 'TEXT', l[:70])
                break
        if any(l.startswith('== Day') and 'on the road' in l for l in out):
            blob = ' '.join(out)
            if 'Something is out there' in blob or '[STRANGE]' in blob:
                quiet = 0
            else:
                quiet += 1
                if quiet >= 4:
                    j.note(bot, st, 'QUIET', '4 road days, nothing met', 'road:' + ((st.get('Travel') or {}).get('Terrain') or '?'))
                    quiet = 0
    return st


def _after_fight(j, bot, st, out):
    jf = st.get('_jfight')
    if not jf or game.mode(st) == 'fight':
        return
    blob = ' '.join(out)
    if 'THE FIGHT IS WON' in blob:
        res = 'won'
    elif 'Everything goes dark' in blob:
        res = 'lost'
    else:
        res = 'other'
    st.pop('_jfight', None)
    role = st['Party'][0]['Role'] if st.get('Party') else '?'
    j.fights[jf['where']][role + ':' + res] += 1
    if jf.get('main'):
        j.fights[jf['where']]['main'] = 1
    up = [c for c in game.alive(st)]
    hp = sum(c['Hp']['cur'] for c in up) / max(1, sum(c['Hp']['max'] for c in up)) if up else 0
    if res == 'lost' and not jf['badly']:
        j.odds['said fine, lost'] += 1
        j.note(bot, st, 'ODDS', 'said fine, lost', jf['where'])
    elif res == 'won' and jf['badly'] and hp > 0.5:
        j.odds['said badly, won easy'] += 1
        j.note(bot, st, 'ODDS', 'said badly, won with %d%% HP' % (hp * 100), jf['where'])
    else:
        j.odds['right'] += 1


def main():
    games = int(sys.argv[1]) if len(sys.argv) > 1 else 100
    steps = int(sys.argv[2]) if len(sys.argv) > 2 else 400
    out = sys.argv[3] if len(sys.argv) > 3 else os.path.join(ROOT, 'BOT-JOURNAL.txt')
    base = int(os.environ.get('SOAK_BASE', 2000))
    j = Journal()
    static_scan(j)
    c = rules.content()
    for g in range(games):
        o = c['Origins'][g % 5]['Id']
        r = c['Roles'][(g // 5) % 5]['Id']
        b = c['Backgrounds'][g % 8]['Id']
        d = ['easy', 'normal', 'hard', 'master'][g % 4]
        try:
            play(j, g, base + g, o, r, b, steps, d)
        except Exception as e:
            j.note({'n': g, 'seed': base + g}, {'Party': [], 'Day': 0}, 'ERR', '%s: %s' % (type(e).__name__, str(e)[:60]), 'engine:' + traceback.extract_tb(e.__traceback__)[-1].name)
    lines = ['BOT JOURNAL  %d games x %d moves, seeds %d+   (tags: see tools/botjournal.py)' % (games, steps, base), '']
    by_tag = collections.Counter(t for t, _ in j.count)
    lines.append('TAGS (distinct places): ' + '  '.join('%s %d' % (t, n) for t, n in by_tag.most_common()))
    tot = sum(j.odds.values()) or 1
    lines.append('ODDS on fight buttons: right %d%%, said fine and lost %d%%, said badly and won easy %d%%  (%d fights)' % (
        100 * j.odds['right'] // tot, 100 * j.odds['said fine, lost'] // tot, 100 * j.odds['said badly, won easy'] // tot, tot))
    lines += ['', 'WORST 25 (most hits):']
    worst = sorted(((n, k) for k, n in j.count.items() if k[0] not in ('NAME',)), reverse=True)[:25]
    for n, k in worst:
        lines.append('  x%-4d %s' % (n, j.first[k]))
    lines += ['', 'FIGHTS bots met 5+ times, by the role that led (won/lost):']
    for where, cn in sorted(j.fights.items(), key=lambda kv: -sum(v for k, v in kv[1].items() if k != 'main')):
        total = sum(v for k, v in cn.items() if k != 'main')
        if total < 5:
            continue
        roles = sorted({k.split(':')[0] for k in cn if ':' in k})
        lines.append('  %-38s %s%s' % (where, '  '.join('%s %d/%d' % (r, cn[r + ':won'], cn[r + ':lost']) for r in roles), '  (main)' if cn.get('main') else ''))
    lines += ['', 'EVERY ENTRY (one per tag and place):']
    for k in sorted(j.first, key=lambda k: (k[0], k[1])):
        lines.append('  x%-4d %s' % (j.count[k], j.first[k]))
    open(out, 'w', encoding='utf-8').write('\n'.join(lines) + '\n')
    print('\n'.join(lines[:40]))


if __name__ == '__main__':
    main()
