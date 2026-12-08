"""dice.py - the d20 and showing the roll (from Split Horizon SH2: "our transparent roll system like DDO").
Every check is d20 + modifiers against a DC (or an AC). Meet or beat it. A natural 20 always works; a natural 1 never does.
  [ROLL] Celyn vs a locked lamp house: d20 14 +5 = 19 vs DC 15. SUCCESS.
Nothing here rolls; it only judges and says what was rolled."""

SHOW = True
TAG = '[ROLL]'


def is_roll(text):
    return str(text).lstrip().startswith(TAG)


def note(text):
    return ['%s %s' % (TAG, text)] if SHOW else []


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


def odds_adv(parts, dc, adv=0):
    """odds() with advantage (roll twice, keep the better) or disadvantage counted."""
    p = odds(parts, dc) / 100.0
    if adv > 0:
        p = 1 - (1 - p) ** 2
    elif adv < 0:
        p = p * p
    return int(round(p * 100))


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
