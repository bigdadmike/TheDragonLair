"""travel.py - a span takes seven days in the Long whatever the reach (RULINGS-G3 section 4).
Astrogation DC 10, +2 per reach beyond the first; a miss is days late. Then the arrival roll: d20 plus the system's danger."""
from . import commissions, core, dice, freight, quirks, rivals, rng, sector, ship as shipmod, shipfight, systems, talents, trade

DAYS = 7


def can_go(state, target_id, overpressure=False):
    span = 2 if overpressure and talents.overpressure_ready(state) else state['Ship']['Span']
    n = sector.reach(state, span).get(target_id)
    if n is None:
        return 'That is beyond one span for this ship.'
    if state['Ship']['Fuel'] < 1:
        return 'The tanks are dry. Fuel first.'
    if systems.drive_down(state['Ship']):                       # Gandor 15:32: a DOWN drive does not lift
        return 'The drive is down. She will not lift until it is mended: a yard, the spares, or a tug.'
    return ''


def plot_odds(state, sid):
    """GEM-505: the chance the plot to this system is clean, with the same parts the span rolls. (percent, is it the captain's own roll)"""
    reaches = max(1, sector.distance(state, state['At'], sid))
    who = trade.best(state, 'Astrogation')
    extra = [(2, 'the ship checked it')] if 'plot-checked' in state['Flags'] else []
    extra += quirks.plot_mod(state, sector.get(state, sid))
    adv = 1 if reaches >= 2 and talents.has_talent(state, 'deep-range-plot') else 0
    return core.odds_for(state, 'Astrogation', 10 + 2 * (reaches - 1), who=who, extra=extra, adv=adv), who is state['Pc']


def depart(state, target_id, overpressure=False):
    why = can_go(state, target_id, overpressure=overpressure)
    if why:
        state['Out'].append(why)
        return
    if state.get('Owed'):                                     # what the landing announced is taken before she lifts (Gandor 09:57)
        shipmod.settle(state, lifting=True)
        if state['Screen'] in ('over', 'shark'):              # 18:00 4: Mister Selwood waits for an answer first
            return
        if state.get('Pending'):                              # the first payment's scene first; then she lifts (scene_start's GoAfter)
            state['GoAfter'] = target_id
            state['GoAfterOver'] = bool(overpressure)
            return
        why = can_go(state, target_id, overpressure=overpressure)    # the payment may have left too little for the fuel
        if why:
            state['Out'].append(why)
            return
    state.pop('Wreck', None)                                  # 18:20 2: one try at a wreck, before she lifts
    ship, out = state['Ship'], state['Out']
    eff_span = 2 if overpressure and talents.overpressure_ready(state) else ship['Span']
    reaches = sector.reach(state, eff_span)[target_id]
    pushed = bool(overpressure and reaches > ship['Span'])
    origin, dest = sector.here(state), sector.get(state, target_id)
    fares = trade.rules()['Fares']
    cab = ice = carried = late_n = 0
    if origin['Pattern']:
        room = max(0, ship['Cabins'] - 1 - len(ship['Crew']))
        bf = state.pop('BookedFor', None)
        ride_on = bool(bf and bf != target_id and (state.get('Auto') or {}).get('To') == bf)    # SF-39: on the autopilot's course, they stay aboard
        if bf and bf != target_id and state.get('Booked') and not ride_on:                     # SF-39: they booked for somewhere else
            state['Out'].append('Your booked passenger wanted %s. They come anyway, and say so for seven days.' % sector.get(state, bf)['Name'])
            state['BookedLate'] = True                                  # Gandor G11 s13 4: at the right port later, half
        booked = state.pop('Booked', 0)
        state.pop('BookedAboard', None)
        walk = rng.randint(0, 2 + origin['Law'] // 2)
        short = (state.get('ShortList') or {}).pop(origin['Id'], 0)     # s13 3: a passenger put ashore here; this list is one shorter
        walk = max(0, walk - short)
        if bf and bf != target_id and booked:                           # G11 s13 1-2: a fare only at the booked port; they stay aboard
            carried = min(booked, room)
            state['Booked'], state['BookedFor'] = carried, bf
            state['BookedAboard'] = True                                # Doc 12-08: aboard already, not waiting on the dock
            cab = carried + min(room - carried, walk)
        else:
            carried = 0
            cab = min(room, max(booked, walk))
            if bf and booked and state.pop('BookedLate', False):        # s13 4: late at the right port, half, as a late job
                late_n = min(booked, cab)
        ice = min(ship['Ice'], max(state.pop('BookedIce', 0), rng.randint(0, 3)))
        if not dest.get('Pattern'):                                     # SF-80: nobody books passage to a system with no port
            cab, ice, late_n = carried, 0, 0
    special = 0
    if origin['Pattern']:                                               # Gandor G12 5: the port card's fare takes a cabin first
        from . import portdeck
        special, sorry = portdeck.fare_aboard(state, origin, target_id, room)
        if sorry:
            out.append(sorry)
        if special:
            cab = min(cab, room - 1) + 1
    cab, ice, share, said = systems.boarding(ship, cab, ice)            # Gandor 15:32: life support at a departure
    if said:
        out.append(said)
    if special and cab < 1:
        special = 0
    late_n = min(late_n, max(0, cab - carried))
    fare = ((cab - carried - (1 if special else 0)) * fares['cabin_passenger_per_transit'] - late_n * fares['cabin_passenger_per_transit'] // 2) // share \
        + special + ice * fares['ice_berth_per_transit']
    if late_n:
        state['FareLate'] = sector.get(state, target_id)['Name']
    cold = 0
    if quirks.has(state, 'cold-start') and origin['Pattern']:          # SF-18: she will not wake on the first try
        if not core.check(state, 'Engineer', 10, 'waking a cold drive', who=trade.best(state, 'Engineer')):
            cold = 1
            out.append('%s will not wake. A day with a spanner below before she lifts.' % ship['Name'])
    ship['Fuel'] -= 1
    burn = quirks.fuel_after_span(state)
    if burn:
        out.append(burn)
    aboard = []                                                    # Shakespeare's AAA pass: a thaw roll for sleepers nobody saw board
    if cab:
        aboard.append('%d in the cabin%s' % (cab, '' if cab == 1 else 's'))
    if ice:
        aboard.append('%d sleeper%s in the cold boxes' % (ice, '' if ice == 1 else 's'))
    out.append('%s lifts from %s for %s%s.' % (ship['Name'], origin['Name'], dest['Name'], (', with ' + ' and '.join(aboard)) if aboard else ''))
    from . import captlog
    captlog.note(state, 'Lifted from %s for %s%s.' % (origin['Name'], dest['Name'], (' with %d passenger%s' % (cab + ice, '' if cab + ice == 1 else 's')) if cab or ice else ''))
    if 'cut-lift' not in state['Flags']:                       # Dexter's ANSI cut scenes (owner 13:48): the first lift, and the Long
        state['Flags'].append('cut-lift')
        state['Cut'] = ['lift', 'long']
    if cab or ice:
        out.append('Aboard: %d passenger%s in cabins, %d on ice. Fares on arrival: %s.' % (cab, '' if cab == 1 else 's', ice, core.mk(fare)))
    who = trade.best(state, 'Astrogation')
    dc = 10 + 2 * (reaches - 1)
    late = 0
    extra = [(2, 'the ship checked it')] if 'plot-checked' in state['Flags'] else []
    extra += quirks.plot_mod(state, dest)                              # SF-18: her old charts
    if 'plot-checked' in state['Flags']:
        state['Flags'].remove('plot-checked')
    deep_plot = reaches >= 2 and talents.has_talent(state, 'deep-range-plot')
    astro_adv = 1 if deep_plot else 0
    if not core.check(state, 'Astrogation', dc, 'plotting the span', who=who, extra=extra, adv=astro_adv) and \
            not (quirks.has(state, 'long-legs') and core.check(state, 'Astrogation', dc, 'plotting it again (long legs)', who=who, extra=extra, adv=astro_adv)):
        if deep_plot:
            trim_mk = max(1, shipmod.span_fuel_cost(ship) // 10)
            state['Marks'] = max(0, state['Marks'] - trim_mk)
            out.append('  Deep-Range Plot: the course drifts, so she burns %s of reserve fuel trim and arrives on time.' % core.mk(trim_mk))
        elif talents.edge_ready(state):
            late = 1
            if ship['Hp'] > 1:
                ship['Hp'] -= 1
            talents.use_edge(state, 'trimmed a missed span plot to 1 day late (-1 hull strain).')
        else:
            late = rng.randint(1, 3)
    base_days = 5 if reaches >= 3 and talents.has_talent(state, 'chart-the-dark') else DAYS
    out.append('%s> Drive is hot. %s days in the Long. Entered.' % (ship['Name'], 'Five' if base_days == 5 else 'Seven'))
    if base_days == 5:
        out.append('  Chart the Dark: five days in the Long across three reaches.')
    if pushed:
        state['Pc']['OverpressureSpan'] = talents.span_index(state) + 1
        out.append('  Overpressure Drive: pushing a 1-span coil across two reaches.')
        if not core.check(state, 'Mechanic', 14, 'cooling the overpressured drive', who=trade.best(state, 'Mechanic')):
            ship['Hp'] = max(1, ship['Hp'] - 2)
            out.append('  Overpressure Drive: a coil blows on exit. 2 hull damage (%d/%d).' % (ship['Hp'], ship['MaxHp']))
        else:
            out.append('  Overpressure Drive: the coils hold together on exit.')
    freight.on_depart(state, late)                                     # G10 3/4: freight and mail ride this span
    if late:
        out.append('The plot was a little off. She comes out %d day%s late.' % (late, '' if late == 1 else 's'))
    days = base_days + late + cold
    state['Day'] += days
    state['At'] = target_id
    state['LandDay'] = int(state['Day'])                                 # Gandor G13 5: no price event starts where she lands, that day
    state['Haggle'] = {}
    state['HaggleWay'] = {}
    state['Fares'] = fare
    state['Thaw'] = ice
    state['Stats']['Spans'] = state['Stats'].get('Spans', 0) + 1
    trade.tick(state, days)
    systems.fly(state, days)                                           # s13.2: repairs in flight, a roll a day, with spares
    rivals.week(state)
    state['Screen'] = 'arrive'
    _event(state, origin, dest)


def _event(state, origin, dest):
    """What meets you when the stars come back: the arrival table."""
    out = state['Out']
    out += ['', 'DAY %d. %s.' % (state['Day'], dest['Name'])]
    if dest.get('Line'):
        out.append(dest['Line'] if dest['Id'] not in state['Seen'] else '')
    from . import game
    if game.tut_arrival(state, dest):
        return
    from . import dens
    if dens.goons(state, dest):                              # s23.4: a missed period with the shark: his goons at the exit
        return
    from . import selwood
    if selwood.goons(state):                                 # 18:00 4: a missed cut on the bailout
        return
    roll = rng.randint(1, 20)
    from . import tech, jobs as _jobs
    if tech.has(state, 'quiet'):                           # SF-36 tech: quiet running, the lower of two rolls
        roll = min(roll, rng.randint(1, 20))
    if tech.has(state, 'mast') and dest.get('Pattern'):    # SF-36 tech: the sensor mast reads the dock from orbit
        from . import ledger
        ledger.note_port(state, dest)
    mods = [(dest['Danger'], 'danger'), (-4 if dest.get('Seat') else 0, 'a seat world'), (2 if not dest['Pattern'] else 0, 'no port'),
            (quirks.arrival_mod(state), 'her drive'), (_jobs.on_arrive_danger(state, dest), 'somebody talked')]                 # SF-18: loud or quiet
    total = roll + sum(a for a, _ in mods)
    if state['Stats'].get('Spans', 0) <= 1:
        total = 1                      # the first trip is always quiet
    else:
        out += dice.note('Arrival: d20 %d %s = %d.' % (roll, dice.bonus_text(mods), total))
    state['Event'] = ''
    ship = state['Ship']['Name']
    if total <= 8:
        out.append(rng.choice(['A quiet arrival. The beacon is already singing its numbers at you.', 'Nothing out here but running lights and a queue of ore barges.',
                               '%s> Arrived. No contacts. Entered.' % ship]))
    elif total <= 11:
        if dest['Law'] >= 2 and dest['Pattern']:
            state['Event'] = 'customs'
            out.append('A customs boat matches course. "Heave to for inspection."')
        else:
            out.append('A customs beacon blinks at you, unmanned for years.')
    elif total <= 13:
        holder = core.group(dest['Faction'])
        if state['Rep'].get(dest['Faction'], 0) < -3 and holder['Kind'] == 'state':
            foe = shipfight.make_foe('cutter', dest['Faction'], name='Lawful Occasion')
            shipfight.start(state, [foe], why='patrol', can_hail=False, band='long', text=[
                'A patrol escort of %s swings onto your tail. They know your name, and they are not hailing.' % holder['Name']])
            state['Back'] = 'arrive'
        else:
            out.append('A patrol looks you over at long range, and lets you be.')
    elif total <= 15:
        state['Event'] = 'distress'
        out.append('A weak signal, looping: a prospector\'s boat, dead in space, air running short.')
    elif total == 16:
        state['Event'] = 'derelict'
        out.append('Sensors show a hull drifting off the lane. No power, no beacon. Old.')
    elif total == 19:
        state['Event'] = 'picket'
        out.append('Somebody\'s drones hold the lane. A recorded voice: "Two thousand marks for passage. Pay, or do not pass."')
    elif total == 20:
        state['Event'] = 'rival'
        r = rivals.meet(state, dest['Id'])
        d = rivals.info(r)
        state['Met'] = r['Id']
        from . import life
        life.once(state, 'met:' + r['Id'], 'Met Captain %s of the %s, in the Long.' % (d['Captain'], d['Ship']))
        out.append('Another ship drops out of the Long almost on top of you: the %s, Captain %s. %s' % (d['Ship'], d['Captain'], d['Line']))
        if rivals.hail(r):
            out.append('%s> "%s"' % (d['Captain'], rivals.hail(r)))
        if r['Attitude'] <= -3 and dest['Pattern']:      # at -3 it works against you when it can: it takes the best of the board
            for p in dest['Port'].values():
                p['Room'] = max(0, p['Room'] - 6)
            out.append('They make sure they are down first, and sell into the best of the board before you are on the pad.')
        elif r['Attitude'] >= 3:                              # at +3 it offers help: a true tip, free
            out.append('%s> "%s"' % (d['Captain'], trade.rumour(state)))
    else:                               # 17-18, and anything past 20: pirates
        wake = dest['Faction'] == 'RW' or any(sector.get(state, i)['Faction'] == 'RW' for i in dest['Links'])
        faction = 'RW' if wake else 'LL'
        foe = shipfight.pirate_foe(state, dest, faction)             # s5.4: the clock's ladder, not the luck of the arrival
        if foe['Kind'] in ('wasp', 'wasps'):                           # s5.4: fighters with no hull behind them have no name in the log
            seen = '%s> Contact off the exit point: %s. They have been waiting.' % (ship, commissions.FOE_WORDS[foe['Kind']])
        else:
            seen = '%s> Contact off the exit point. %s %s. The log has her as the %s. She has been waiting.' % (
                ship, 'An' if foe['Name'][:1].lower() in 'aeiou' else 'A', foe['Name'], foe['Ship'])      # SF-80: not "A armed trader"
        shipfight.start(state, [foe], why='pirates', band='long', text=['You come out of the Long and the board lights up at once.', seen])
        state['Back'] = 'arrive'


def event_options(state):
    from . import salvage                                 # Gandor 18:20 2: the wreck of a fight won, one try
    if state.get('Wreck') and not state.get('Event'):
        return salvage.options(state) + [('Take her in.', 'ev:land')]
    ev = state.get('Event')
    pc = state['Pc']
    if ev == 'distress':
        return [('Match course and help. (Mechanic %d%%)' % core.odds_for(state, 'Mechanic', 12, trade.best(state, 'Mechanic')), 'ev:help'),
                ('Log the position for the port and fly on.', 'ev:pass')]
    if ev == 'derelict':
        return [('Go aboard in a suit and see what is left. (Zero-G %d%%)' % core.odds_for(state, 'Zero-G', 12), 'ev:board'), ('Leave the dead alone.', 'ev:pass')]
    if ev == 'customs':
        has_cb = any(l['Id'] == 'contraband' for l in state['Ship'].get('Spec', []))
        dc = (12 if 'flagged' in state['Flags'] else 10) + trade.papers_dc(state, sector.here(state)) - (2 if talents.has_decree(state, 'free-port-charter') else 0)
        adv = talents.customs_adv(state, has_cb)
        return [('Heave to and show your papers. (Admin %d%%%s)' % (core.odds_for(state, 'Admin', dc, adv=adv), ', advantage' if adv > 0 else ''), 'ev:papers')]
    if ev == 'picket':
        o = [('Invoke Name on the Hull: demand safe passage. (once a cycle, free)', 'ev:namehull')] if talents.name_hull_ready(state) else []
        if state['Marks'] >= 2000:
            o.append(('Pay the two thousand.', 'ev:toll'))
        return o + [('Fight the picket.', 'ev:fight'), ('Run the line. (Pilot %d%%)' % core.odds_for(state, 'Pilot', 14, trade.best(state, 'Pilot')), 'ev:runline')]
    if ev == 'rival':
        return [('Answer the hail and swap news.', 'ev:news'), ('Race them in. (Pilot %d%%)' % core.odds_for(state, 'Pilot', 13, trade.best(state, 'Pilot')), 'ev:race')]
    return [('Take her in.', 'ev:land')]


def event_act(state, cmd):
    out, ev = state['Out'], state.get('Event')
    if cmd == 'salvage':
        from . import salvage
        salvage.cut(state)
        return
    if cmd == 'wreck:return':
        from . import salvage
        salvage.give_back(state)
        return
    here = sector.here(state)
    state['Event'] = ''
    if cmd == 'ev:help' and ev == 'distress':
        if core.check(state, 'Mechanic', 12, 'jury-rigging their air plant', who=trade.best(state, 'Mechanic')):
            gift = rng.randint(5, 20) * 100
            state['Marks'] += gift
            state['Rep']['FH'] = state['Rep'].get('FH', 0) + 1
            out.append('Two hours in a stranger\'s engine room and the fans turn over. The prospector presses %s on you and will not hear no.' % core.mk(gift))
        else:
            out.append('You cannot fix it, but you can take them aboard. They ride in to %s in your galley, drinking your tea, '
                       'and go ashore there with their thanks and nothing else.' % here['Name'])      # SF-84 2: they were never put ashore
        core.gain_xp(state, 30, 'a life saved')
    elif cmd == 'ev:board' and ev == 'derelict':
        if core.check(state, 'Zero-G', 12, 'crossing to the wreck'):
            if rng.chance(40) and trade.free_holds(state) > 0:
                n = min(trade.free_holds(state), rng.randint(1, 2))
                held = state['Ship']['Cargo'].get('machinery', 0)
                state['Paid']['machinery'] = state['Paid'].get('machinery', 0) * held // (held + n)
                state['Ship']['Cargo']['machinery'] = held + n
                out.append('The hold is cracked open, but %d lot%s of machine parts are still strapped down. Yours now.' % (n, '' if n == 1 else 's'))
            else:
                gift = rng.randint(8, 30) * 100
                state['Marks'] += gift
                out.append('The strongbox is still bolted to the captain\'s deck. %s, and a logbook that stops mid-sentence.' % core.mk(gift))
            core.gain_xp(state, 30, 'salvage')
            out.extend(rivals.on(state, 'derelict', here['Id']))     # a speculator's claim (R03's MeetsYou)
        else:
            state['Ship']['Hp'] = max(1, state['Ship']['Hp'] - 1)
            out.append('A loose plate swings round and clips your own hull on the way back. 1 damage, and nothing to show for it.')
    elif cmd == 'ev:papers' and ev == 'customs':
        has_cb = any(l['Id'] == 'contraband' for l in state['Ship'].get('Spec', []))
        dc = (12 if 'flagged' in state['Flags'] else 10) + trade.papers_dc(state, here) - (2 if talents.has_decree(state, 'free-port-charter') else 0)
        if core.check(state, 'Admin', dc, 'papers in order', adv=talents.customs_adv(state, has_cb)):
            out.append('"All in order, Captain. Fly safe."')
        else:
            state['Marks'] -= 2000 if 'flagged' in state['Flags'] else 500
            out.append('A stamp is missing. It is always a stamp. The fine is %s.' % core.mk(2000 if 'flagged' in state['Flags'] else 500))
    elif cmd == 'ev:namehull' and ev == 'picket' and talents.invoke_name_hull_passage(state, 'the picket'):
        pass
    elif cmd == 'ev:toll' and ev == 'picket':
        state['Marks'] -= 2000
        out.append('You pay. The drones roll aside like a gate.')
    elif cmd == 'ev:fight' and ev == 'picket':
        shipfight.start(state, [shipfight.make_foe('picket', 'LL', name='Toll Taker')], why='picket', can_hail=False, band='medium',
                        text=['You arm the turret. The picket boat wakes up, and so do her drones.'])
        state['Back'] = 'arrive'
        return
    elif cmd == 'ev:runline' and ev == 'picket':
        if core.check(state, 'Pilot', 14, 'running the picket line', who=trade.best(state, 'Pilot')):
            out.append('You go through the gap at full burn. The drones turn too late.')
        else:                                                   # SF-13 (acting Gandor 12-02): a failed run costs more than the toll
            dmg = core.d(2)
            state['Ship']['Hp'] = max(1, state['Ship']['Hp'] - dmg)
            if state['Marks'] >= 2000:
                state['Marks'] -= 2000
                out.append('The drones box you in and walk you back to the line: %d hull damage, and the toll is taken anyway, 2,000.' % dmg)
            else:
                cargo = state['Ship']['Cargo']
                lot = max((g for g in cargo if cargo[g] > 0), key=lambda g: cargo[g], default=None)
                if lot:
                    cargo[lot] -= 1
                    if cargo[lot] <= 0:
                        del cargo[lot]
                    out.append('The drones box you in: %d hull damage, and with no 2,000 to take they take a lot of %s instead.' % (dmg, lot))
                else:
                    out.append('The drones box you in and find nothing worth taking: %d hull damage, and a mark against the ship.' % dmg)
                    state['Rep']['LL'] = state['Rep'].get('LL', 0) - 1
    elif cmd == 'ev:news' and ev == 'rival':
        out.append('You trade an hour of gossip across the gap. "%s"' % trade.rumour(state))
        r = rivals.by_id(state, state.get('Met'))
        if r is not None:
            out.extend(l for l in [rivals.answered(state, r)] if l)
    elif cmd == 'ev:race' and ev == 'rival':
        if core.check(state, 'Pilot', 13, 'racing them in', who=trade.best(state, 'Pilot')):
            out.append('You are down and at the exchange a full hour before them. The clerks noticed.')
            core.gain_xp(state, 20, 'first to the dock')
            r = rivals.by_id(state, state.get('Met'))
            if r is not None:
                out.extend(l for l in [rivals.feel(state, r, -1, 'you beat them to the dock')] if l)
        else:
            out.append('They beat you in, and take the best of the board.')
            for p in here['Port'].values():
                p['Room'] = max(0, p['Room'] - 6)
    elif cmd == 'ev:pass':
        out.append('You fly on.')
    land(state)


def land(state):
    """Down on the pad, or on station where there is no pad: fares, fees, the cycle, the commission."""
    out, ship = state['Out'], state['Ship']
    here = sector.here(state)
    state['Screen'] = 'port'
    state['Sub'] = ''
    out.append('')
    xp = core.data()['Xp']
    if here['Id'] not in state['Seen']:
        state['Seen'].append(here['Id'])
        from . import life                                        # a life so far: a place first seen
        life.port(state, here)
        core.gain_xp(state, xp['SystemSurvey'] if state['Pc']['Career'] == 'survey' else xp['System'], 'a new system charted')
    from . import captlog
    captlog.note(state, 'Down at %s.' % here['Name'] if here['Pattern'] else 'Held station at %s.' % here['Name'])
    from . import journal                                     # GB1: the place's numbered entry, the first time
    jl = journal.on_land(state, here)
    if jl:
        out.append(jl)
    if here['Pattern']:
        out.append('%s is down at %s.' % (ship['Name'], here['Name']))
        mended = systems.mend_at_port(state)            # Gandor 18:00 1a: what was mending is OK at a port
        if mended:
            out.append(mended)
        from . import selwood
        selwood.settle(state)                           # 18:00 4: his cut, at each settlement
        state['PortDraw'] = True                        # owner 18:05: a port card on landing (1 in 6), once the landing is done
        line = shipmod.says(state, 'Port', here['Pattern'])
        if line:
            out.append(line)
        late_port = state.pop('FareLate', None)
        if late_port:                                     # Shakespeare 12-07 20:02, Gandor G11 s13 4
            out.append('Your passenger counts out half and puts the rest away where you can see it go. "You were paid for the days you kept."')
            out.append('%s> Item. Fare for %s, half. The log has the passage as late.' % (ship['Name'], late_port))
        if state.get('Fares'):
            state['Marks'] += state['Fares']
            out.append('Passenger fares: %s.' % core.mk(state['Fares']))
            if state.get('Thaw') and not core.check(state, 'Medic', 8, 'thawing the sleepers', who=trade.best(state, 'Medic')):
                state['Marks'] -= 300
                out.append('One sleeper comes up rough. The clinic bill is %s.' % core.mk(300))
        mail = state.get('Mail')
        if mail and mail['To'] == here['Id']:
            state['Marks'] += mail['Pay']
            state['Mail'] = None
            out.append('Charter mail delivered: %s. The Charter always pays.' % core.mk(mail['Pay']))
        from . import tech, ledger as _lg
        tech.fit(state, here)                             # SF-36: research waiting to be fitted, at a yard or hub
        if tech.has(state, 'network'):                    # SF-36 tech: the broker's network keeps nearby prices fresh
            for i, p in list(_lg.book(state)['Ports'].items()):
                s2 = sector.get(state, i)
                if i != here['Id'] and state['Day'] - p['Day'] <= 14 and any(i in here['Reach'].get(k, []) for k in ('1', '2')):
                    day = p['Day']
                    _lg.note_port(state, s2)
                    _lg.book(state)['Ports'][i]['Day'] = day          # still "seen" when you saw it; the prices are today's
                    if p.get('Sheet'):
                        _lg.book(state)['Ports'][i]['Sheet'] = True       # SF-80: still a sheet, not a board you saw
        from . import outposts as _op                     # SF-36: what the outpost earned and owes
        _op.settle(state)
        from . import game as _g                          # GM-E6: a letter carried here pays as you land
        _g.letter_arrive(state, here)
        freight.on_land(state, here)                      # G10 3/4: freight paid, the board new, the mail paid at a post office
        if not state.get('Pending'):                      # Gandor 13:45 5: the rival on your pair, here, on a 1 in 3 (scene G3)
            met = rivals.meet_late(state, here)
            if met:
                state['Pending'] = met
        from . import law
        if law.shut(state, here):                         # G10 4: caught here; the port does not know your ship
            out.append('The port office has your ship on a list. Nobody here will trade with you until day %s.' % law.reopens(state))
        from . import ledger                              # SF-31: the dock's prices go in the ledger as you land
        ledger.note_port(state, here)
        talents.veterans_ledger_on_land(state)
        fee = shipmod.berth_fee(here, state)
        state['Marks'] -= fee
        out.append('Berthing: %s.' % (core.mk(fee) if fee else '0 mk (charter waived)'))
    else:
        out.append('%s holds station at %s. There is no port here.' % (ship['Name'], here['Name']))
    state['Fares'] = state['Thaw'] = 0
    from . import specialty
    specialty.on_land(state)                                  # SF-16: stale data, live cargo, a thief, customs on the lots
    trade.on_land(state, here)                                # Gandor s18.1: a thief at Scuttle, munitions' customs (NetRunner)
    from . import dens
    dens.on_land(state, here)                                 # s23: the shark's calendar, Cotter's slips (NetRunner)
    if here['Pattern']:
        shipmod.announce(state)                               # Gandor 09:57: announced on landing, settled on leaving (NetRunner)
    from . import jobs
    jobs.on_land(state)                                       # SF-37: jobs that end here
    commissions.on_arrive(state)
