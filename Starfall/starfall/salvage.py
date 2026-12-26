"""salvage.py - SALVAGE (owner 18:09 "salvage"; Gandor RULINGS 18:20 item 2; Shakespeare's mining-and-salvage-lines.md,
883a77b3; NetRunner 2026-12-02). v1: the wreck of a fight won.

WRECKS: every fight she wins leaves one, and she gets ONE try at it, there and then (the button stays until she lifts or
  lands). v1 builds the wrecks that are LAWFUL PREY: pirates, a picket, a claim-jumper, and a commission's enemy (her
  client's war). Those are hers.
A TRY: 1 day. Sensors STANDARD (12) to find what is worth cutting, then Mechanic or Engineer STANDARD (her better hand)
  to cut it.
YIELD, a d6: 1-2 spares (1d6); 3 one lot of her cargo (a bulk good); 4 a span of fuel; 5 a lot of SHIP PARTS (the
  workbench's, s13); 6 HER LOG, still running, and a lot of SALVAGE. (Starfall has no shards: the "1 in 3 a shard" is
  not built.)
A STATE'S SHIP (a patrol; Gandor RULINGS 20:05 item 4) is never hers. It leaves a wreck, and she may RETURN it to that
  state for 10% of its worth (HONEST; that state's standing +1), or CUT it as above (law -2 and that state's standing -3,
  DECEIT). Her worth is the hull's new price; the prize money a fight pays is 1% of it.
NOT BUILT: the derelict sites (s7.2) and their 10% to the Charter / the prize court; the story's fleet hulls and the
  Charter's licence."""
import re
from . import core, dice, rng, trade

STANDARD = 12
LAWFUL = ('pirates', 'picket', 'claim', 'commission')
OWNED = ('patrol',)                     # 20:05 4: a state's ship: return it for a tenth, or cut it
RETURN_PCT = 10
CUT_LAW, CUT_STANDING, RETURN_STANDING = -2, -3, 1


def leave(state, f, how):
    """At the end of a fight: a wreck if she won and the foe was lawful prey."""
    if how != 'won' or f.get('Why') not in LAWFUL + OWNED:
        state.pop('Wreck', None)
        return
    dead = [e for e in f['Foes'] if e.get('Dead') or e.get('Hull', 1) <= 0]
    if not dead:
        return
    e = dead[0]
    state['Wreck'] = {'Name': re.sub(r'^(a|an) ', '', e.get('Ship') or e.get('Name', 'wreck')),   # SF-80: not 'the a lone Wasp'
                      'At': state.get('At'), 'Day': int(state['Day'])}
    if f.get('Why') in OWNED:
        state['Wreck'].update({'Owner': e.get('Faction'), 'Worth': int(e.get('Prize', 0)) * 100})
    state['Out'].append(('The %s drift, dark. Whatever was aboard them is still aboard them.' if state['Wreck']['Name'].lower().startswith(('two ', 'three ', 'four ')) else 'The %s drifts, dark. Whatever was aboard her is still aboard her.') % state['Wreck']['Name'])


def _cutter(state):
    m, e = trade.best(state, 'Mechanic'), trade.best(state, 'Engineer')
    return (m, 'Mechanic') if core.rank(m, 'Mechanic') >= core.rank(e, 'Engineer') else (e, 'Engineer')


def _parts(state, who, skill):
    return core.check_parts(state, skill, who)


def options(state):
    w = state.get('Wreck')
    if not w or w.get('At') != state.get('At'):
        return []
    sen = trade.best(state, 'Sensors')
    who, skill = _cutter(state)
    if w.get('Owner'):
        grp = core.group(w['Owner'])['Name']
        back = w['Worth'] * RETURN_PCT // 100
        return [('Return the %s to %s. (%s, a tenth of her worth; their standing +%d. HONEST)' % (w['Name'], grp, core.mk(back), RETURN_STANDING), 'wreck:return'),
                ('Cut her anyway. (Sensors %d%%, then %s %d%%; law %d and %s %d. DECEIT)' % (
                    dice.odds(_parts(state, sen, 'Sensors'), STANDARD), skill, dice.odds(_parts(state, who, skill), STANDARD), CUT_LAW, grp, CUT_STANDING), 'salvage')]
    return [('Salvage the %s. (1 day; Sensors %d%% to find what is worth cutting, then %s %d%% to cut it)' % (
        w['Name'], dice.odds(_parts(state, sen, 'Sensors'), STANDARD), skill, dice.odds(_parts(state, who, skill), STANDARD)), 'salvage')]


def give_back(state):
    """20:05 4: return a state's wreck for a tenth of her worth."""
    w, out = state.pop('Wreck', None), state['Out']
    if not w or not w.get('Owner'):
        return
    back = w['Worth'] * RETURN_PCT // 100
    state['Marks'] += back
    state['Rep'][w['Owner']] = state['Rep'].get(w['Owner'], 0) + RETURN_STANDING
    out.append('Her owner is alive, and listed. You hand her back: %s from %s, and a line in their good book.' % (core.mk(back), core.group(w['Owner'])['Name']))


def cut(state):
    w, out, ship = state.pop('Wreck', None), state['Out'], state['Ship']
    if not w:
        return
    if w.get('Owner'):                                   # 20:05 4: a state's ship, cut anyway
        from . import law
        law.move(state, CUT_LAW, 'you cut up a %s ship' % core.group(w['Owner'])['Name'])
        state['Rep'][w['Owner']] = state['Rep'].get(w['Owner'], 0) + CUT_STANDING
        out.append('Her owner is alive, and listed. You keep her, and hope nobody asks. (%s standing %d)' % (core.group(w['Owner'])['Name'], CUT_STANDING))
    state['Day'] += 1
    trade.tick(state, 1)
    sen = trade.best(state, 'Sensors')
    if not core.check(state, 'Sensors', STANDARD, 'sweeping the wreck', who=sen):
        out.append('The sensors find nothing but cold metal.')
        return
    out.append('%s sweeps her with the sensors. There is something worth cutting, there.' % sen['Name'])
    who, skill = _cutter(state)
    if not core.check(state, skill, STANDARD, 'cutting her open', who=who):
        out.append('The torch gutters. Nothing comes loose.')
        return
    from . import mining
    y = rng.randint(1, 6)
    if y <= 2:
        n = rng.randint(1, 6)
        ship['Spares'] = int(ship.get('Spares', 0)) + n
        out.append('Spares, a crate of them, still in their grease. (%d spares; %d aboard)' % (n, ship['Spares']))
    elif y == 3:
        gid = trade.GOODS[rng.randint(1, len(trade.GOODS)) - 1]
        if trade.free_holds(state) >= 1:
            had = ship['Cargo'].get(gid, 0)
            paid = state.setdefault('Paid', {})
            paid[gid] = int(paid.get(gid, 0)) * had // (had + 1)
            ship['Cargo'][gid] = had + 1
            out.append('One lot of her cargo, intact. (%s)' % trade.name(gid).lower())
        else:
            out.append('One lot of her cargo, intact, and no room in the hold for it. You leave it.')
    elif y == 4:
        if ship['Fuel'] < ship['MaxFuel']:
            ship['Fuel'] += 1
            out.append('Her tanks have fuel left. You take it. (a span; %d of %d)' % (ship['Fuel'], ship['MaxFuel']))
        else:
            out.append('Her tanks have fuel left, and yours are full.')
    elif y == 5:
        out.append('Ship parts: a whole system\'s worth, for the workbench.' if mining._lot(state, 'shipparts') else
                   'Ship parts: a whole system\'s worth, and no room in the hold. You leave them.')
    else:
        out.append('Her log, still running. Someone\'s last entries.')
        from . import captlog
        captlog.note(state, 'The log of the %s, salvaged: her last entries.' % w['Name'])
        if mining._lot(state, 'salvage'):
            out.append('And a lot of salvage worth the hauling.')
