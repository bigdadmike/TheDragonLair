"""loads.py - TURRET LOADS (Gandor GM-DESIGN s21.2, numbers ruled 16:54 item 3; NetRunner 2026-12-02).

Each turret (hardpoint) carries one load, fitted at a yard or a hub:
  LASER       today's turret, by its grade (2d6, 2d6+2, 3d6). Every turret starts as one. Refitting one back is free.
  MISSILE     a rack, 2,000 mk fitted. Missiles 400 mk each, 6 to a load. A missile rolls to hit as a laser does and
              does 3d6; but if the foe's guns are working, her gunner may shoot it down first: a d20 of 11+ (50%).
              One missile a round from each rack while the rack has any; an empty rack does nothing.
  SANDCASTER  3,000 mk fitted, 10 canisters at 100 mk. It never fires at her: on the gunner's order ('set:sand'), one
              canister a round, and every hit on us that round soaks 2 more.
ship['Loads'] = ['laser' | 'missile' | 'sand', ...], one per turret; ship['Missiles'], ship['Canisters'] (shared by the
racks and the casters aboard)."""
from . import core

RACK, MISSILE, LOAD = 2000, 400, 6
CASTER, CANISTER, CANISTERS = 3000, 100, 10
SHOT_DOWN = 11          # her gunner's d20 needs this to shoot a missile down (50%)
MISSILE_DMG = '3d6'
SAND_SOAK = 2
NAME = {'laser': 'laser', 'missile': 'missile rack', 'sand': 'sandcaster'}


def ensure(ship):
    loads = ship.setdefault('Loads', [])
    n = int(ship.get('Turrets', 0))
    while len(loads) < n:
        loads.append('laser')
    del loads[n:]
    ship.setdefault('Missiles', 0)
    ship.setdefault('Canisters', 0)
    return loads


def count(ship, kind):
    return sum(1 for x in ensure(ship) if x == kind)


def words(ship):
    """'1 laser, 1 missile rack (4 missiles)'."""
    bits = []
    for k in ('laser', 'missile', 'sand'):
        n = count(ship, k)
        if n:
            extra = ' (%d missile%s)' % (ship['Missiles'], '' if ship['Missiles'] == 1 else 's') if k == 'missile' else \
                ' (%d canister%s)' % (ship['Canisters'], '' if ship['Canisters'] == 1 else 's') if k == 'sand' else ''
            bits.append('%d %s%s%s' % (n, NAME[k], '' if n == 1 else 's', extra))
    return ', '.join(bits) or 'no turrets'


def yard_options(state, here):
    """At a yard or a hub: refit a turret, and stock missiles and canisters."""
    ship = state['Ship']
    if not here.get('Yard'):
        return []
    loads, mk, o = ensure(ship), state['Marks'], []
    for i, k in enumerate(loads):
        if k != 'missile' and mk >= RACK:
            o.append(('Fit turret %d with a missile rack. (%s; missiles %s each, %d to a load)' % (i + 1, core.mk(RACK), core.mk(MISSILE), LOAD), 'load:%d:missile' % i))
        if k != 'sand' and mk >= CASTER:
            o.append(('Fit turret %d with a sandcaster. (%s; canisters %s each)' % (i + 1, core.mk(CASTER), core.mk(CANISTER)), 'load:%d:sand' % i))
        if k != 'laser':
            o.append(('Refit turret %d as a laser. (free)' % (i + 1), 'load:%d:laser' % i))
    if count(ship, 'missile') and ship['Missiles'] < LOAD * count(ship, 'missile'):
        n = min(LOAD * count(ship, 'missile') - ship['Missiles'], max(0, mk) // MISSILE)
        if n:
            o.append(('Load %d missile%s. (%s)' % (n, '' if n == 1 else 's', core.mk(n * MISSILE)), 'load:missiles:%d' % n))
    if count(ship, 'sand') and ship['Canisters'] < CANISTERS * count(ship, 'sand'):
        n = min(CANISTERS * count(ship, 'sand') - ship['Canisters'], max(0, mk) // CANISTER)
        if n:
            o.append(('Load %d sand canister%s. (%s)' % (n, '' if n == 1 else 's', core.mk(n * CANISTER)), 'load:canisters:%d' % n))
    return o


def act(state, here, parts):
    ship, out = state['Ship'], state['Out']
    if not here.get('Yard'):
        return
    loads = ensure(ship)
    if parts[1] == 'missiles':
        n = min(int(parts[2]), LOAD * count(ship, 'missile') - ship['Missiles'], max(0, state['Marks']) // MISSILE)
        if n > 0:
            ship['Missiles'] += n
            state['Marks'] -= n * MISSILE
            out.append('%d missile%s racked, %s.' % (n, '' if n == 1 else 's', core.mk(n * MISSILE)))
        return
    if parts[1] == 'canisters':
        n = min(int(parts[2]), CANISTERS * count(ship, 'sand') - ship['Canisters'], max(0, state['Marks']) // CANISTER)
        if n > 0:
            ship['Canisters'] += n
            state['Marks'] -= n * CANISTER
            out.append('%d sand canister%s stowed, %s.' % (n, '' if n == 1 else 's', core.mk(n * CANISTER)))
        return
    i, kind = int(parts[1]), parts[2]
    if not 0 <= i < len(loads) or loads[i] == kind or kind not in NAME:
        return
    cost = {'missile': RACK, 'sand': CASTER, 'laser': 0}[kind]
    if state['Marks'] < cost:
        out.append('The yard wants %s for it.' % core.mk(cost))
        return
    state['Marks'] -= cost
    loads[i] = kind
    out.append('Turret %d is a %s now%s.' % (i + 1, NAME[kind], (', %s' % core.mk(cost)) if cost else ''))
    if kind == 'missile' and not ship.get('Missiles'):
        out.append('The rack comes empty, and an empty rack does not fire. Load missiles here: %s each, %d to a load.' % (core.mk(MISSILE), LOAD))   # SF-80
    if count(ship, 'missile') == 0:
        ship['Missiles'] = 0
    if count(ship, 'sand') == 0:
        ship['Canisters'] = 0
