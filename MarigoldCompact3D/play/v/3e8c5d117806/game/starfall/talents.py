"""talents.py - Levels 1 to 20 milestones, talents and tabletop-only notes (SF-00 / SF-96; REV-01 sections 1 and 4).
Pure functions on state and pc: no Tk, no file writes, no random, and zero RNG draws on legacy save migration."""
from . import core, sector

COLLATERAL_MK = 25000


def data():
    return core.by_file('talents.json')


def level_row(level):
    lv = max(1, min(20, int(level)))
    for row in data()['Levels']:
        if int(row['Level']) == lv:
            return row
    return data()['Levels'][0]


def talent_by_id(tid):
    for row in data()['Talents']:
        if row['Id'] == tid:
            return row
    return None


def decree_by_id(did):
    for row in data()['Decrees']:
        if row['Id'] == did:
            return row
    return None


def milestone_info(mid):
    return data()['Milestones'].get(mid)


def _pc(pc_or_state):
    if not isinstance(pc_or_state, dict):
        return {}
    return pc_or_state['Pc'] if 'Pc' in pc_or_state and isinstance(pc_or_state['Pc'], dict) else pc_or_state


def skill_cap(pc_or_state):
    pc = _pc(pc_or_state)
    sc = data()['SkillCap']
    return int(sc['Tier3To4']) if int(pc.get('Level', 1)) >= int(sc['Tier3FromLevel']) else int(sc['Tier1To2'])


def ability_cap():
    return int(data().get('AbilityCap', 16))


def has_talent(pc_or_state, tid):
    return tid in (_pc(pc_or_state).get('Talents') or ())


def has_milestone(pc_or_state, mid):
    pc = _pc(pc_or_state)
    if mid in (pc.get('Milestones') or ()):
        return True
    info = milestone_info(mid)
    return bool(info and int(pc.get('Level', 1)) >= int(info['Level']))


def has_decree(pc_or_state, did):
    return _pc(pc_or_state).get('Decree') == did


def init_pc(pc):
    """Set progression fields on a newly created Level 1 captain."""
    pc.setdefault('Talents', [])
    pc.setdefault('TalentPicks', [])
    pc.setdefault('Milestones', [])
    pc.setdefault('MilestonePicks', [])
    pc.setdefault('Favors', 0)
    pc['ProgressedTo'] = int(pc.get('Level', 1))


def ensure(state):
    """Zero-RNG migration for saves created before v0.15.6."""
    pc = state.get('Pc')
    if not isinstance(pc, dict):
        return
    pc.setdefault('Talents', [])
    pc.setdefault('TalentPicks', [])
    pc.setdefault('Milestones', [])
    pc.setdefault('MilestonePicks', [])
    pc.setdefault('Favors', int(pc.get('Favors', 0) or 0))
    cur = int(pc.get('Level', 1))
    done = int(pc.get('ProgressedTo', 1))
    if done < cur:
        for lv in range(max(2, done + 1), min(20, cur) + 1):
            on_level_up(pc, lv)
    pc['ProgressedTo'] = cur


def on_level_up(pc, new_level):
    """Grant the book's milestone or talent pick for new_level (Picks & AbilityPicks are handled by core.gain_xp)."""
    init_pc(pc)
    row = level_row(new_level)
    notes = []
    end_mod = core.mod(pc.get('Abilities', {}).get('END', 7))
    hp_gain = 3 if end_mod >= 1 else 2
    notes.append('+%d HP' % hp_gain)
    notes.append('+1 skill rank')
    if row.get('Ability'):
        notes.append('+1 ability')
    if row.get('LegendAbilities'):
        pc['LegendAbilityPicks'] = int(pc.get('LegendAbilityPicks', 0)) + int(row['LegendAbilities'])
        pc['LegendPicked'] = []
        notes.append('+1 to any two abilities')
    if row.get('TalentTier'):
        tier = int(row['TalentTier'])
        pc['TalentPicks'].append(tier)
        notes.append('Tier %d Talent' % tier)
    if row.get('Milestone'):
        mid = row['Milestone']
        if mid not in pc['Milestones']:
            pc['Milestones'].append(mid)
        minfo = milestone_info(mid)
        notes.append(minfo['Name'] if minfo else mid)
    if row.get('MilestonePick'):
        mp = row['MilestonePick']
        pc['MilestonePicks'].append(mp)
        label = {'favor': '+1 Starting Favor', 'mastery': 'Second-Tier Mastery', 'decree': 'Sector-Wide Charter'}
        notes.append(label.get(mp, mp))
    if int(new_level) == int(data()['SkillCap']['Tier3FromLevel']):
        notes.append('skill cap 8')
    pc['ProgressedTo'] = max(int(pc.get('ProgressedTo', 1)), int(new_level))
    return ', '.join(notes)


def pending_count(pc):
    return (int(pc.get('AbilityPicks', 0)) + int(pc.get('LegendAbilityPicks', 0)) + int(pc.get('Picks', 0))
            + len(pc.get('TalentPicks') or ()) + len(pc.get('MilestonePicks') or ()))


def available_talents(pc, max_tier):
    owned = set(pc.get('Talents') or ())
    return [t for t in data()['Talents'] if not t.get('TabletopOnly') and int(t['Tier']) <= int(max_tier) and t['Id'] not in owned]


def cycle_index(state):
    return max(0, (int(state.get('Day', 1)) - 1) // 28)


def span_index(state):
    return int((state.get('Stats') or {}).get('Spans', 0))


# ---------------------------------------------------------------- active milestone & talent helpers

def edge_ready(state):
    pc = _pc(state)
    return has_milestone(pc, 'signature-edge') and int(pc.get('EdgeCycle', -1)) != cycle_index(state)


def use_edge(state, detail):
    pc = _pc(state)
    pc['EdgeCycle'] = cycle_index(state)
    state.setdefault('Out', []).append('  Signature Edge (once a cycle): %s' % detail)


def customs_adv(state, has_contraband=False):
    """Advantage (+1) on customs checks from Hardened Crew (L7) or Clean Manifest (Tier 1, when no contraband)."""
    pc = _pc(state)
    if has_milestone(pc, 'hardened-crew'):
        return 1
    if not has_contraband and has_talent(pc, 'clean-manifest'):
        return 1
    return 0


def panic_adv(state):
    """Advantage (+1) on checks to resist press-gang panic, brawls or intimidation (Hardened Crew, L7)."""
    return 1 if has_milestone(state, 'hardened-crew') else 0


def diplomacy_parts(state):
    """+1 from Brokered Name (L9) on Diplomacy, hails, rival bar talks and Patron/commission negotiations."""
    return [(1, 'Brokered Name')] if has_milestone(state, 'brokered-name') else []


def cold_calc_ready(state):
    pc = _pc(state)
    return has_talent(pc, 'cold-calculation') and int(pc.get('ColdCalcCycle', -1)) != cycle_index(state)


def use_cold_calc(state, offer, kind):
    if not cold_calc_ready(state):
        return False
    pc = _pc(state)
    pc['ColdCalcCycle'] = cycle_index(state)
    out = state.setdefault('Out', [])
    if kind == 'favor':
        pc['Favors'] = int(pc.get('Favors', 0)) + 1
        out.append('Cold Calculation: you hold the silence until the agent concedes a marker. (+1 Favor in your book.)')
    else:
        offer['Pay'] = int(offer['Pay'] * 110 // 100)
        out.append('Cold Calculation: you lay the numbers out flat. The agent raises the pay 10%% to %s.' % core.mk(offer['Pay']))
    return True


def jury_rig_ready(state):
    pc = _pc(state)
    ship = state.get('Ship') or {}
    if not has_talent(pc, 'jury-rig'):
        return False
    if int(pc.get('JurySpan', -1)) == span_index(state):
        return False
    from . import systems
    return ship.get('Hp', 0) < ship.get('MaxHp', 0) or systems.level(ship, 'drive') == systems.DAMAGED


def use_jury_rig(state):
    if not jury_rig_ready(state):
        return False
    pc, ship, out = _pc(state), state['Ship'], state.setdefault('Out', [])
    from . import systems
    pc['JurySpan'] = span_index(state)
    if systems.level(ship, 'drive') == systems.DAMAGED:
        ship['Systems']['drive'] = systems.OK
        if 'drive' in ship.get('Mend', []):
            ship['Mend'].remove('drive')
        systems._refit(state, 'drive')
        out.append('Jury-Rig: an hour in the drive casing clears the fault. Drive: OK, no fee and no spare spent.')
    elif ship['Hp'] < ship['MaxHp']:
        ship['Hp'] += 1
        out.append('Jury-Rig: you plate over a seam yourself. +1 hull (%d/%d), no fee and no spare spent.' % (ship['Hp'], ship['MaxHp']))
    return True


def overpressure_ready(state):
    pc, ship = _pc(state), state.get('Ship') or {}
    if not has_talent(pc, 'overpressure-drive') or int(ship.get('Span', 1)) != 1:
        return False
    return int(pc.get('OverpressureSpan', -1)) != span_index(state)


def name_hull_ready(state):
    pc = _pc(state)
    return has_talent(pc, 'name-on-the-hull') and int(pc.get('NameHullCycle', -1)) != cycle_index(state)


def name_hull_active_here(state, here=None):
    here = here or sector.here(state)
    return state.get('NameHullPort') == [here['Id'], int(state.get('Day', 1))]


def invoke_name_hull_port(state):
    if not name_hull_ready(state):
        return False
    pc, here, out = _pc(state), sector.here(state), state.setdefault('Out', [])
    pc['NameHullCycle'] = cycle_index(state)
    fee = 0
    if not has_decree(pc, 'free-port-charter'):
        from . import ship as shipmod
        fee = shipmod.berth_fee(here)
        state['Marks'] += fee
    state['NameHullPort'] = [here['Id'], int(state['Day'])]
    out.append('Name on the Hull: the harbour office knows the %s. Berthing refunded%s, and fuel sells at half-price cost today.' % (
        state['Ship']['Name'], (' (%s)' % core.mk(fee)) if fee else ''))
    return True


def invoke_name_hull_passage(state, what='the picket'):
    if not name_hull_ready(state):
        return False
    pc = _pc(state)
    pc['NameHullCycle'] = cycle_index(state)
    state.setdefault('Out', []).append('Name on the Hull: "%s, passing through." %s clears the lane without a shot or a toll.' % (
        state['Ship']['Name'], what[:1].upper() + what[1:]))
    return True


def shadow_hidden_lots(state):
    """Up to 2 specialty lots across contraband, arms, and dreamleaf hidden by Shadow Bulkhead."""
    if not has_talent(state, 'shadow-bulkhead'):
        return 0
    spec = (state.get('Ship') or {}).get('Spec') or []
    n = sum(1 for l in spec if l.get('Id') in ('contraband', 'arms', 'dreamleaf'))
    return min(2, n)


def shadow_covers_all(state):
    if not has_talent(state, 'shadow-bulkhead'):
        return False
    spec = (state.get('Ship') or {}).get('Spec') or []
    n = sum(1 for l in spec if l.get('Id') in ('contraband', 'arms', 'dreamleaf'))
    return 0 < n <= 2


def veterans_ledger_on_land(state):
    """Level 15 Veteran's Ledger: once per span on landing, learn a rival captain's true state and refresh their port board."""
    pc = _pc(state)
    if not has_milestone(pc, 'veterans-ledger') or not state.get('Rivals'):
        return
    sp = span_index(state)
    if int(pc.get('VetLedgerSpan', -1)) == sp:
        return
    pc['VetLedgerSpan'] = sp
    from . import ledger, rivals
    r = state['Rivals'][sp % len(state['Rivals'])]
    d = rivals.info(r)
    at_sys = sector.get(state, r['At'])
    if at_sys and at_sys.get('Pattern'):
        ledger.note_port(state, at_sys)
    pair_txt = ''
    if r.get('Pair'):
        a, b, g = r['Pair']
        pair_txt = ', working %s between %s and %s' % (g, sector.get(state, a)['Name'], sector.get(state, b)['Name'])
    state.setdefault('Out', []).append("Veteran's Ledger: the %s (%s, rated %s) is at %s%s." % (
        d['Ship'], d['Captain'], rivals.letter(r), at_sys['Name'] if at_sys else 'the Long', pair_txt))


def collateral_bonus(state, here=None):
    """Level 17 Sector Standing: 25,000 mk of word-collateral at friendly hubs."""
    pc = _pc(state)
    if not has_milestone(pc, 'sector-standing'):
        return 0
    here = here or (sector.here(state) if state.get('Sector') else None)
    if not here or here.get('Pattern') != 'hub':
        return 0
    if int((state.get('Rep') or {}).get(here.get('Faction'), 0)) < 0:
        return 0
    return COLLATERAL_MK


def favor_port_options(state, here):
    pc = _pc(state)
    if int(pc.get('Favors', 0)) <= 0 or not here.get('Pattern'):
        return []
    n = int(pc['Favors'])
    tag = '%d favor%s left' % (n, '' if n == 1 else 's')
    out = [('Call in a favor for market word and papers. (%s: a true trade tip and +1 on your next haggle here)' % tag, 'favor:port')]
    return out


def spend_favor_port(state, here):
    pc = _pc(state)
    if int(pc.get('Favors', 0)) <= 0 or not here.get('Pattern'):
        return False
    from . import trade
    pc['Favors'] = int(pc['Favors']) - 1
    state['PapersInOrder'] = here['Id']
    state.setdefault('Out', []).append('You call in a favor at %s. A factor stamps your manifest (+1 on your next haggle here) and leans in: "%s"' % (
        here['Name'], trade.rumour(state)))
    return True


# ---------------------------------------------------------------- Train screen & Sheets

def _step_kind(pc):
    if int(pc.get('AbilityPicks', 0)) > 0:
        return 'ability'
    if int(pc.get('LegendAbilityPicks', 0)) > 0:
        return 'legend_ability'
    if int(pc.get('Picks', 0)) > 0:
        return 'skill'
    if pc.get('TalentPicks'):
        return 'talent'
    if pc.get('MilestonePicks'):
        return 'milestone'
    return ''


def train_body(state):
    pc = state['Pc']
    ensure(state)
    from . import boarding, career
    kind = _step_kind(pc)
    head = ['TRAINING & MILESTONES. Level %d (%s). Personal HP %d. Skill cap %d.' % (
        pc['Level'], level_row(pc['Level'])['Window'], boarding.captain_hp(pc), skill_cap(pc)), '']
    if kind == 'ability':
        cap = ability_cap()
        return head + ['A level like this one changes you. Raise one ability by 1 (up to %d).' % cap, '  ' + career.ability_line(pc)]
    if kind == 'legend_ability':
        left = int(pc.get('LegendAbilityPicks', 0))
        return head + ['LEGEND OF THE TAIL. Raise %s distinct ability by 1 (Tier 4 capstone: may rise past %d).' % (
            'two abilities: pick the first' if left >= 2 else 'one more', ability_cap()), '  ' + career.ability_line(pc)]
    if kind == 'skill':
        n = int(pc.get('Picks', 0))
        return head + ['You have %d skill pick%s to spend (max rank %d at Level %d).' % (n, '' if n == 1 else 's', skill_cap(pc), pc['Level']),
                       'What do you put the hours into?', '  Skills: ' + career.skills_line(pc)]
    if kind == 'talent':
        tier = int(pc['TalentPicks'][0])
        lines = head + ['CHOOSE A TALENT (Tier %d or lower; %d talent pick%s waiting).' % (
            tier, len(pc['TalentPicks']), '' if len(pc['TalentPicks']) == 1 else 's'), '']
        for t in available_talents(pc, tier):
            lines.append('  [Tier %d] %s: %s' % (t['Tier'], t['Name'], t['Summary']))
        tt = [t for t in data()['Talents'] if t.get('TabletopOnly') and int(t['Tier']) <= tier]
        if tt:
            lines += ['', '  Tabletop-only at this tier (listed for book parity, not spent in the video game):']
            for t in tt:
                lines.append('    %s: %s' % (t['Name'], t['Summary']))
        return lines
    if kind == 'milestone':
        mp = pc['MilestonePicks'][0]
        if mp == 'favor':
            return head + ['LEVEL 3 MILESTONE: +1 STARTING FAVOR.',
                           'Choose a port faction or a rival captain who owes you one: +1 standing or attitude now, and +1 Favor in your ledger.']
        if mp == 'mastery':
            return head + ['LEVEL 10 MILESTONE: SECOND-TIER MASTERY.',
                           'Choose one trained skill to upgrade its station tool bonus by +1 permanently.',
                           '  Skills: ' + career.skills_line(pc)]
        if mp == 'decree':
            lines = head + ['LEVEL 20 CAPSTONE: LEGEND OF THE TAIL - PERMANENT CHARTER.',
                            'Choose one permanent sector-wide decree across all forty systems:', '']
            for d in data()['Decrees']:
                lines.append('  %s: %s' % (d['Name'], d['Summary']))
            return lines
    return head + ['Nothing waiting to train right now.']


def train_options(state):
    pc = state['Pc']
    ensure(state)
    kind = _step_kind(pc)
    back = [('Read the Level 1 to 20 table and talents.', 'sub:levels'), ('Back to the ship.', 'sub:')]
    if kind == 'ability':
        ab = pc['Abilities']
        cap = ability_cap()
        pool = [a for a in core.data()['Abilities'] if ab[a] < cap] or list(core.data()['Abilities'])
        return [(('%s %d to %d (modifier %+d to %+d)' % (a, ab[a], ab[a] + 1, core.mod(ab[a]), core.mod(ab[a] + 1)))
                 if core.mod(ab[a] + 1) != core.mod(ab[a]) else ('%s %d to %d (modifier stays %+d)' % (a, ab[a], ab[a] + 1, core.mod(ab[a]))),
                 'ability:' + a) for a in pool]
    if kind == 'legend_ability':
        ab = pc['Abilities']
        picked = set(pc.get('LegendPicked') or ())
        pool = [a for a in core.data()['Abilities'] if a not in picked] or list(core.data()['Abilities'])
        return [(('%s %d to %d (Legend capstone; modifier %+d to %+d)' % (a, ab[a], ab[a] + 1, core.mod(ab[a]), core.mod(ab[a] + 1)))
                 if core.mod(ab[a] + 1) != core.mod(ab[a]) else ('%s %d to %d (Legend capstone; modifier stays %+d)' % (a, ab[a], ab[a] + 1, core.mod(ab[a]))),
                 'ability:' + a) for a in pool]
    if kind == 'skill':
        cap = skill_cap(pc)
        all_ = [s for s in sorted(core.data()['Skills']) if s not in core.NO_USE_YET]
        pool = [s for s in all_ if pc['Skills'].get(s, -1) < cap] or all_
        return [('%s%s: %s' % (s, (' %d' % pc['Skills'][s]) if s in pc['Skills'] else ' (untrained)', core.skill_use(s)), 'train:' + s) for s in pool] + back
    if kind == 'talent':
        tier = int(pc['TalentPicks'][0])
        avail = available_talents(pc, tier)
        return [('Learn %s (Tier %d). (%s)' % (t['Name'], t['Tier'], t['Summary']), 'talent:' + t['Id']) for t in avail] + back
    if kind == 'milestone':
        mp = pc['MilestonePicks'][0]
        if mp == 'favor':
            here = sector.here(state) if state.get('Sector') else {}
            opts = []
            seen_g = []
            if here.get('Faction') and here['Faction'] != '-':
                seen_g.append(here['Faction'])
            for gid in ('CH', 'HA', 'VA', 'SA', 'OS', 'CV', 'FH', 'RW'):
                if gid not in seen_g:
                    seen_g.append(gid)
            for gid in seen_g[:4]:
                g = core.group(gid)
                opts.append(('Favor with %s. (standing +1, +1 contact, +1 Favor)' % g['Name'], 'ms:favor:group:' + gid))
            from . import rivals
            for r in (state.get('Rivals') or [])[:3]:
                d = rivals.info(r)
                opts.append(('Favor with Captain %s of the %s. (attitude +1, +1 Favor)' % (d['Captain'], d['Ship']), 'ms:favor:rival:' + r['Id']))
            return opts + back
        if mp == 'mastery':
            trained = sorted(pc.get('Skills') or {}) or sorted(core.data()['Skills'])[:6]
            return [('Master %s. (+1 permanent station tool bonus on %s checks)' % (s, s), 'ms:mastery:' + s) for s in trained] + back
        if mp == 'decree':
            return [('Proclaim %s. (%s)' % (d['Name'], d['Summary']), 'ms:decree:' + d['Id']) for d in data()['Decrees']] + back
    return back


def train_act(state, cmd):
    pc, out = state['Pc'], state['Out']
    ensure(state)
    parts = cmd.split(':')
    verb = parts[0]
    if verb == 'ability' and len(parts) >= 2 and parts[1] in core.data()['Abilities']:
        a = parts[1]
        if int(pc.get('AbilityPicks', 0)) > 0:
            if pc['Abilities'][a] >= ability_cap() and any(v < ability_cap() for v in pc['Abilities'].values()):
                out.append('  %s is already at the cap of %d.' % (a, ability_cap()))
                return True
            pc['AbilityPicks'] -= 1
            pc['Abilities'][a] += 1
            out.append('  %s +1.' % a)
        elif int(pc.get('LegendAbilityPicks', 0)) > 0:
            picked = pc.setdefault('LegendPicked', [])
            if a in picked and any(k not in picked for k in core.data()['Abilities']):
                out.append('  Pick two distinct abilities for Legend of the Tail.')
                return True
            pc['LegendAbilityPicks'] -= 1
            picked.append(a)
            pc['Abilities'][a] += 1
            out.append('  Legend of the Tail: %s +1 (now %d).' % (a, pc['Abilities'][a]))
        else:
            return False
    elif verb == 'train' and len(parts) >= 2 and int(pc.get('Picks', 0)) > 0 and parts[1] in core.data()['Skills']:
        pc['Picks'] -= 1
        core.learn(pc, parts[1], out, cap=skill_cap(pc))
    elif verb == 'talent' and len(parts) >= 2 and pc.get('TalentPicks'):
        tid = parts[1]
        tier = int(pc['TalentPicks'][0])
        avail = {t['Id']: t for t in available_talents(pc, tier)}
        if tid not in avail:
            return False
        pc['TalentPicks'].pop(0)
        pc['Talents'].append(tid)
        t = avail[tid]
        out.append('  Talent learned: %s (Tier %d). %s' % (t['Name'], t['Tier'], t['Summary']))
    elif verb == 'ms' and len(parts) >= 3 and pc.get('MilestonePicks'):
        mp = pc['MilestonePicks'][0]
        if mp == 'favor' and parts[1] == 'favor' and len(parts) >= 4:
            kind, target = parts[2], parts[3]
            if kind == 'group' and core.by_id('Groups', target):
                pc['MilestonePicks'].pop(0)
                state.setdefault('Rep', {})[target] = int(state.get('Rep', {}).get(target, 0)) + 1
                pc['Contacts'] = int(pc.get('Contacts', 0)) + 1
                pc['Favors'] = int(pc.get('Favors', 0)) + 1
                out.append('  Starting Favor: %s standing +1, +1 contact, and +1 Favor in your ledger.' % core.group(target)['Name'])
            elif kind == 'rival':
                from . import rivals
                r = rivals.by_id(state, target) if state.get('Rivals') else None
                if r is None:
                    return False
                pc['MilestonePicks'].pop(0)
                pc['Favors'] = int(pc.get('Favors', 0)) + 1
                line = rivals.feel(state, r, 1, 'an old favour acknowledged')
                out.append('  Starting Favor: +1 Favor in your ledger. %s' % (line or ('Captain %s nods across the dock.' % rivals.info(r)['Captain'])))
            else:
                return False
        elif mp == 'mastery' and parts[1] == 'mastery' and parts[2] in core.data()['Skills']:
            sk = parts[2]
            pc['MilestonePicks'].pop(0)
            pc['Mastery'] = sk
            out.append('  Second-Tier Mastery: %s (+1 permanent station tool bonus).' % sk)
        elif mp == 'decree' and parts[1] == 'decree' and decree_by_id(parts[2]):
            d = decree_by_id(parts[2])
            pc['MilestonePicks'].pop(0)
            pc['Decree'] = d['Id']
            if d['Id'] == 'letters-of-marque':
                for gid in ('CH', 'VA', 'HA', 'SA'):
                    state.setdefault('Rep', {})[gid] = int(state.get('Rep', {}).get(gid, 0)) + 1
            out.append('  Legend of the Tail Charter proclaimed: %s. %s' % (d['Name'], d['Summary']))
        else:
            return False
    else:
        return False
    if pending_count(pc) <= 0 and state.get('Sub') == 'train':
        state['Sub'] = ''
    return True


def sheet_lines(state):
    """Lines for the Captain's Sheet (sub == 'sheet')."""
    pc = state['Pc']
    ensure(state)
    from . import boarding
    row = level_row(pc['Level'])
    t_names = [talent_by_id(t)['Name'] for t in (pc.get('Talents') or []) if talent_by_id(t)]
    m_names = [milestone_info(m)['Name'] for m in (pc.get('Milestones') or []) if milestone_info(m)]
    if pc.get('Mastery'):
        m_names.append('Second-Tier Mastery (%s +1)' % pc['Mastery'])
    if pc.get('Decree') and decree_by_id(pc['Decree']):
        m_names.append('Charter: %s' % decree_by_id(pc['Decree'])['Name'])
    lines = [
        '  Personal HP %d (boarding)   Skill cap %d   Favors %d   %s.' % (
            boarding.captain_hp(pc), skill_cap(pc), int(pc.get('Favors', 0)), row['Window']),
        '  Talents: %s.' % (', '.join(t_names) if t_names else 'none yet (first at Level 2)'),
        '  Milestones: %s.' % (', '.join(m_names) if m_names else 'Starting ship station & career kit'),
    ]
    if pc['Level'] < 20:
        nxt = level_row(pc['Level'] + 1)
        lines.append('  Next (Level %d, %s XP total): %s.' % (nxt['Level'], '{:,}'.format(nxt['TotalXp']), nxt['Reward']))
    return lines


def table_lines(state):
    """Full Level 1-20 book progression & talent reference screen (sub == 'levels')."""
    pc = state['Pc']
    ensure(state)
    from . import boarding
    owned_t = set(pc.get('Talents') or ())
    lines = [
        'LEVELS 1 TO 20, MILESTONES AND TALENTS (as ruled in the Starfall book).',
        'Every level grants +2 Personal HP (+3 if END modifier is +1 or more; Level 1 is 10 + END mod + 2 per career term),',
        '+1 skill rank (cap 6 at Levels 1-10, cap 8 at Levels 11-20), and the Milestone Reward below.',
        'You are Level %d (%d/%d XP to next), Personal HP %d.' % (
            pc['Level'], pc.get('Xp', 0), core.need_xp(pc['Level']), boarding.captain_hp(pc)),
        '',
        'LEVEL TABLE:'
    ]
    for row in data()['Levels']:
        mark = '*' if int(row['Level']) <= int(pc['Level']) else ' '
        lines.append(' %s L%-2d (%6s XP)  %-38s  %s' % (
            mark, row['Level'], '{:,}'.format(row['TotalXp']), row['Window'], row['Reward']))
    for tier, label in ((1, 'TIER 1 TALENTS (Levels 1-5)'), (2, 'TIER 2 TALENTS (Levels 6-10)'),
                        (3, 'TIER 3 TALENTS (Levels 11-15)'), (4, 'TIER 4 TALENTS (Levels 16-20)')):
        lines += ['', label + ':']
        for t in data()['Talents']:
            if int(t['Tier']) != tier:
                continue
            tag = ' [KNOWN]' if t['Id'] in owned_t else (' [TABLETOP ONLY]' if t.get('TabletopOnly') else '')
            lines.append('  %s%s: %s' % (t['Name'], tag, t['Summary']))
    lines += ['', 'TABLETOP-ONLY RULES & CLAUSES (listed so book and game agree):']
    for note in data()['TabletopNotes']:
        lines.append('  - ' + note)
    return lines
