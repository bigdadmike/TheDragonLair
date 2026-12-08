"""play.py - the text frame: create a character, generate a city, take one first check. Run: python -m altered.play"""
import sys
from . import career, city, dice, rng


def main(inp=input, out=print, seed=None):
    c = career.new(seed)
    while c['Step'] != 'done':
        lines, opts = career.prompt(c)
        for l in lines:
            out(l)
        if not opts:
            v = inp('> ')
        else:
            for i, (t, _) in enumerate(opts, 1):
                out('  %d. %s' % (i, t))
            raw = inp('> ').strip()
            v = opts[int(raw) - 1][1] if raw.isdigit() and 0 < int(raw) <= len(opts) else raw
        if not career.answer(c, v):
            out('(That is not one of the choices - pick a number.)')
    for l in career.sheet(c):
        out(l)
    town = city.generate(c['Seed'])
    d0 = town['Districts'][0]
    out('')
    out('You step off the night train into %s, %s district. %s runs it; the mood is %s.' % (town['Name'], d0['Name'], d0['Power'][0].upper() + d0['Power'][1:], d0['Mood']))
    rng.init(c['Seed'])
    parts = career.check_parts(c, 'Nerve')
    dc = 10 + d0['Danger']
    if c['Dice'] == 'mine':
        raw = inp('Roll a d20 for Nerve against DC %d and type it: ' % dc).strip()
        roll = int(raw) if raw.isdigit() and 1 <= int(raw) <= 20 else rng.randint(1, 20)
    else:
        roll = rng.randint(1, 20)
    for l in dice.check_lines(c['Name'], roll, parts, dc):
        out(l)
    return c, town


if __name__ == '__main__':
    main()
