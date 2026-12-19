r"""CLEARANCE in a console (CLR-03 + GEM-32 shared card rules).
python play_text.py [seed] [--picks file] [--cards]
Picks: one per line, the option's number (1..N playable), or 'name X'.
Pass --cards to also list dimmed unplayable cards and their reasons from the shared clearance.world card engine."""
import sys
from clearance.world import World


def main():
    seed = int(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1].isdigit() else 1
    picks = open(sys.argv[sys.argv.index('--picks') + 1], encoding='utf-8').read().split('\n') if '--picks' in sys.argv else None
    show_cards = '--cards' in sys.argv
    w = World(seed)
    while w.screen != 'over':
        cards = w.card_options()
        playable = [c for c in cards if c['playable']]
        dimmed = [c for c in cards if not c['playable']]
        if not playable:
            break
        print()
        for i, c in enumerate(playable, 1):
            if show_cards:
                print('  %d. [%s · %s] %s' % (i, c['form_code'], c['badge'], c['label']))
            else:
                print('  %d. %s' % (i, c['label']))
        if show_cards and dimmed:
            for c in dimmed:
                print('  - [DIMMED · %s] %s — %s' % (c['form_code'], c['title'], c['reason']))
        p = picks.pop(0).strip() if picks else input('> ').strip()
        if picks is not None:
            print('> ' + p)
        if w.screen == 'name':
            cmd = 'name ' + (p[5:] if p.startswith('name ') else p)
        else:
            cmd = playable[int(p) - 1]['cmd'] if p.isdigit() and 0 < int(p) <= len(playable) else playable[0]['cmd']
        lab = dict((c['cmd'], c['label']) for c in playable).get(cmd, '')
        if w.own_dice and picks is None and ('DC ' in lab or '%' in lab):
            face = input('  Your d20 for this (1-20; Enter lets SUNNY roll): ').strip()
            if face.isdigit() and 1 <= int(face) <= 20:
                w.dice.forced = [int(face)]
        for line in w.act(cmd):
            print(line)
        if picks is not None and not picks:
            break


if __name__ == '__main__':
    main()
