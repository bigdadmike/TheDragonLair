"""Play a Metasphere dive in the console (RIFT-00 step 3, NetRunner 12-14): the place before it has a screen.
  python tools/dive.py [seed] [deep|fractured] [company|power] [story|thick|master]      you choose by number
  python tools/dive.py 7 fractured power thick --picks "2,1,go n2,..."                     replays picks (numbers or commands)
  python tools/dive.py 7 fractured power thick --bot careful                               the bot plays; its shorthand journal is printed
  --voice          the Sleeper's voice can be heard (a power's Deep layer only; Gandor 14:34, behind a flag)
  --sentries 2x2   rank x how many, in place of the owner's usual (the company options being measured)"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from phoenix import metasphere as M, rules as R


def show(d):
    print('   ' + '   '.join('%s %d/%d BP %d%s%s' % (a['name'].split()[0], a['integrity'], a['integrity_max'], a['ch'].get('bp', 0), ' VIRUS' if a['virus'] else '', ' (out)' if a['out'] else '') for a in d['avatars'])
          + ('   ALARM %d' % d['alarm'] if d['alarm'] is not None else ''))
    n = 0
    for o in M.options(d):                                                # Gandor 15:00: "Come out" keeps one key, 0
        if o['cmd'] != 'out': n += 1
        print('   [%d] %s%s' % (0 if o['cmd'] == 'out' else n, o['label'], '' if o['pct'] is None else '  [%d%%]' % o['pct']))


def main(argv):
    se = None
    if '--sentries' in argv:
        i = argv.index('--sentries'); se = tuple(int(x) for x in argv[i + 1].split('x')); argv = argv[:i] + argv[i + 2:]
    for k in ('--picks', '--bot'):
        if k in argv:
            i = argv.index(k); keep = argv[i:i + 2]; argv = argv[:i] + argv[i + 2:] + keep
    args = [a for a in argv[:argv.index('--picks')] if not a.startswith('--')] if '--picks' in argv else [a for a in (argv[:argv.index('--bot')] if '--bot' in argv else argv) if not a.startswith('--')]
    seed = int(args[0]) if args else 1
    depth = args[1] if len(args) > 1 else 'deep'
    owner = args[2] if len(args) > 2 else 'company'
    diff = args[3] if len(args) > 3 else 'thick'
    crew = R.new_crew()
    d = M.start(M.generate(seed, depth, owner, diff, sentries=se, voice='--voice' in argv), crew, seed=seed)
    print('\n'.join(d['log']))
    if '--bot' in argv:
        M.bot(d, argv[argv.index('--bot') + 1])
        print('\n'.join(M.journal(d)))
        return d
    picks = argv[argv.index('--picks') + 1].split(',') if '--picks' in argv else None
    while not d['over']:
        show(d)
        if picks is not None:
            if not picks:
                break
            p = picks.pop(0).strip()
        else:
            p = input('> ').strip()
        o = M.options(d)
        rest = [x for x in o if x['cmd'] != 'out']
        cmd = 'out' if p == '0' else rest[int(p) - 1]['cmd'] if p.isdigit() and 1 <= int(p) <= len(rest) else p
        print('>>> %s' % cmd)
        print('\n'.join(M.act(d, cmd)))
    print('OVER: %s.   Strain: %s' % (d['over'], ', '.join('%s %d' % (c['name'].split()[0], c['strain']) for c in crew)))
    return d


if __name__ == '__main__':
    main(sys.argv[1:])
