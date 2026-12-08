"""dice.py - the d20 and showing the roll (owner 2026-11-26 00:22: "switch it all to d20 system, it is easier to use DC
checks, and our transparent roll system like DDO will be better for it").

THE D20: every check is d20 + modifiers against a DC (or an AC, for a shot). Meet or beat it and it works. A natural
20 always succeeds; a natural 1 always fails. The line says it all:

  [ROLL] RustKey vs Clay Tile: d20 14 +12 strength 3 +2 Logic = 28 vs DC 19 (Clay Tile, strength 2). SUCCESS.

What follows is the original percent-check note, kept for the lines that are not checks (house odds and the like).

dice.py - show the roll (owner 2026-11-25 17:20: "Like DDO and other games, we should reveal the mechanic, you rolled
x your bonuses were x, your skill check was successful/failed... but also the enemy rolls that do not need to be
secret. Like to hit").

Every check in the game is a d100 rolled under a target: the target is a base plus bonuses and minus penalties. A roll
line names who rolled, for what, the roll, the target and how the target was made, and the result:

  [ROLL] RustKey vs Bulkhead (Barrier 2): rolled 37, needed 65 or less = base 50, +20 strength 3 vs 2, -5 heat. SUCCESS.
  [ROLL] Guard G2 shoots at Brask: rolled 81, needed 45 or less = base 45. MISS.

Rolls that would spoil a surprise stay hidden (who is coming up the stairs, and when). The lines are on unless the
player types "dice off" (state['ShowDice']); console.command sets SHOW from the state before every command, so the
modules that roll need no state of their own. Nothing here rolls; it only says what was rolled."""

SHOW = True
TAG = '[ROLL]'


def set_from(state):
    global SHOW
    SHOW = state.get('ShowDice', True) is not False


def parts_text(base, parts):
    """'base 50, +20 strength 3 vs 2, -5 heat' from a base and [(amount, why)]. Zero amounts are left out."""
    out = ['base %d' % int(base)]
    for amount, why in parts:
        if int(amount):
            out.append('%+d %s' % (int(amount), why))
    return ', '.join(out)


def target(base, parts, low=None, high=None):
    """The target from a base and its parts, inside low..high when given. Returns (target, clamp note)."""
    raw = int(base) + sum(int(a) for a, _ in parts)
    value = raw
    if low is not None:
        value = max(int(low), value)
    if high is not None:
        value = min(int(high), value)
    note = '' if value == raw else ' (kept inside %d..%d)' % (int(low if low is not None else value), int(high if high is not None else value))
    return value, note


def line(who, roll, need, base, parts=(), win='SUCCESS', lose='FAILED', note=''):
    """One roll line, or '' when the dice are hidden. roll <= need is a success."""
    if not SHOW:
        return ''
    ok = int(roll) <= int(need)
    return '%s %s: rolled %d, needed %d or less = %s%s. %s.' % (TAG, who, int(roll), int(need), parts_text(base, parts), note, win if ok else lose)


def lines(*args, **kwargs):
    """line() as a list: [] when hidden, so callers can extend()."""
    said = line(*args, **kwargs)
    return [said] if said else []


def note(text):
    """A plain mechanic line (no roll): how a number was made. [] when hidden."""
    return ['%s %s' % (TAG, text)] if SHOW else []


def is_roll(text):
    return str(text).lstrip().startswith(TAG)


# ---------------------------------------------------------------- the d20 (owner 00:22)

def total(roll, parts):
    return int(roll) + sum(int(a) for a, _ in parts)


def passed(roll, parts, dc):
    """Meet or beat the DC; a natural 20 always works, a natural 1 never does."""
    if int(roll) == 20:
        return True
    if int(roll) == 1:
        return False
    return total(roll, parts) >= int(dc)


def odds(parts, dc):
    """The chance a check works, in percent (5..95: the natural 1 and 20)."""
    need = int(dc) - sum(int(a) for a, _ in parts)
    return max(5, min(95, (21 - need) * 5))


def bonus_text(parts):
    return ' '.join('%+d %s' % (int(a), why) for a, why in parts if int(a))


def check_line(who, roll, parts, dc, against='DC', win='SUCCESS', lose='FAILED', note=''):
    """One d20 line, or '' when the dice are hidden."""
    if not SHOW:
        return ''
    ok = passed(roll, parts, dc)
    natural = ' (natural 20)' if int(roll) == 20 else (' (natural 1)' if int(roll) == 1 else '')
    bonus = bonus_text(parts)
    return '%s %s: d20 %d%s%s = %d vs %s %d%s. %s.' % (TAG, who, int(roll), natural, (' ' + bonus) if bonus else '', total(roll, parts), against, int(dc), note,
                                                     win if ok else lose)


def check_lines(*args, **kwargs):
    said = check_line(*args, **kwargs)
    return [said] if said else []


def dc_from_percent(percent):
    """The DC that gives a plain d20 about this chance (for the city's own odds: the house, a mugger, a rival)."""
    return max(2, min(21, 21 - int(round(int(percent) / 5.0))))
