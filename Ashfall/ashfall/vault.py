"""vault.py - the one-cost rule for an Old World site (Gandor, GM-RULINGS-G5 section 2 as amended 2026-11-30 21:13;
NetRunner N12c).

"Every door says what it takes." A site whose era rolled 11 or more (late Old World, war-time, deep Old World)
carries ONE cost, said at the door before the choice to enter and paid on entry, found something or not:
  late Old World   the Glow in the walls: 6 rads to everyone who goes in, no save
  war-time         somebody is hurt getting in: a companion the player names (never the lead) to 1 HP and -1 CON
                   until the party next stands in a town, where the mending is 6 bv on the bill.
                   With nobody beside the lead: 10 rads to the lead
  deep Old World   a charge spent for good: one charged item of the player's choosing loses 1 from its most
                   (kept on the character). With none: 10 rads to the lead
A post-collapse site is a scavenging day's house and costs nothing.
Numbers: tuning.json group "VaultCost" (Rads 6, NoneRads 10, MendBv 6). No dice.
state['Vault'] = {'Prefix', 'Cost': what it took in words, 'Took': {item: n}} from entry until the party leaves the
site; then the debrief line "Cost: ... Took: ..." is said once."""
from . import rules

PAYS = ('late Old World', 'war-time', 'deep Old World')


def door_line(era):
    """What the door says before the choice to enter; '' for a site that costs nothing."""
    rads, none = rules.tune('VaultCost', 'Rads', 6), rules.tune('VaultCost', 'NoneRads', 10)
    said = {'late Old World': 'the Glow in the walls. %d rads to everyone who goes in, and no save.' % rads,
            'war-time': 'somebody is hurt getting in. One companion of your choosing, never you: down to 1 HP and -1 CON until the next town, '
                        'where the mending is %d bv on the bill. With nobody beside you, %d rads.' % (rules.tune('VaultCost', 'MendBv', 6), none),
            'deep Old World': 'a charge spent for good. One charged thing of your choosing loses 1 from the most it can hold. With none, %d rads.' % none}.get(era)
    return 'The door says what it takes: ' + said if said else ''


def charged(state):
    """[(character, item id, most it holds now)] for every charged thing a living member carries."""
    out = []
    for c in state['Party']:
        if c.get('Dead'):
            continue
        for item_id, n in sorted(c['Inventory'].items()):
            it = rules.item(item_id) or {}
            if n > 0 and it.get('Charges') and rules.charge_max(c, item_id) > 0:
                out.append((c, item_id, rules.charge_max(c, item_id)))
    return out


def options(state, era):
    """The replies at the threshold: [(label, command)]. One reply when there is nothing to choose."""
    none = rules.tune('VaultCost', 'NoneRads', 10)
    lead = next(c for c in state['Party'] if not c.get('Dead'))
    if era == 'war-time':
        mates = [c for c in state['Party'] if not c.get('Dead') and c is not lead]
        if mates:
            return [('%s takes the hurt (1 HP, -1 CON until the next town)' % c['Name'], 'vault hurt %s' % c['Id']) for c in mates]
        return [('Nobody is beside you. You take it: %d rads.' % none, 'vault rads')]
    if era == 'deep Old World':
        things = charged(state)
        if things:
            return [('The %s gives up a charge for good (%s carries it; it holds %d, then %d)' % (item_id, c['Name'], most, most - 1),
                     'vault charge %s %s' % (c['Id'], item_id.replace(' ', '_'))) for c, item_id, most in things][:8]
        return [('You carry nothing with a charge. You take it: %d rads.' % none, 'vault rads')]
    return [('Go in. (%d rads each, no save.)' % rules.tune('VaultCost', 'Rads', 6), 'vault glow')]


def pay(state, era, words):
    """Pays the cost the player chose. Returns (lines, what it cost in words) or (None, '') for a reply that is
    not one of the options."""
    legal = [cmd for _, cmd in options(state, era)]
    cmd = 'vault ' + ' '.join(words)
    if cmd not in legal:
        return None, ''
    lead = next(c for c in state['Party'] if not c.get('Dead'))
    if words[0] == 'glow':
        lines = []
        n = rules.tune('VaultCost', 'Rads', 6)
        for c in state['Party']:
            if not c.get('Dead'):
                lines += rules.add_rads(state, c, n)
        return ['The walls hum. It is in your teeth before you are through the door.'] + lines, '%d rads each' % n
    if words[0] == 'rads':
        n = rules.tune('VaultCost', 'NoneRads', 10)
        return rules.add_rads(state, lead, n), '%d rads to %s' % (n, lead['Name'])
    if words[0] == 'hurt':
        c = next(m for m in state['Party'] if m['Id'] == words[1])
        c['Hp']['cur'] = min(c['Hp']['cur'], 1)
        c.setdefault('AbilBonus', {})['CON'] = int((c.get('AbilBonus') or {}).get('CON', 0)) - 1
        c['VaultHurt'] = int(c.get('VaultHurt', 0)) + 1
        c['Hp']['max'] = rules.hp_max(c)
        c['Hp']['cur'] = min(c['Hp']['cur'], c['Hp']['max'])
        return ['%s goes first, and the door takes its price. %s is at 1 HP and -1 CON until a town can mend it.' % (c['Name'], c['Name'])], '%s, hurt at the door' % c['Name']
    c = next(m for m in state['Party'] if m['Id'] == words[1])
    item_id = words[2].replace('_', ' ')
    most = rules.charge_max(c, item_id) - 1
    c.setdefault('ChargeCap', {})[item_id] = most
    c.setdefault('Charges', {})[item_id] = min(int(c['Charges'].get(item_id, most)), most)
    return ['The door drinks from the %s. It will never hold more than %d now.' % (item_id.lower(), most)], 'a charge of the %s, for good' % item_id.lower()


def mend(state):
    """In a town: whoever the door hurt is mended, and the mending goes on the bill. Returns lines."""
    from . import bill
    lines = []
    for c in state['Party']:
        n = int(c.pop('VaultHurt', 0) or 0)
        if n and not c.get('Dead'):
            c.setdefault('AbilBonus', {})['CON'] = int((c.get('AbilBonus') or {}).get('CON', 0)) + n
            c['Hp']['max'] = rules.hp_max(c)
            cost = rules.tune('VaultCost', 'MendBv', 6) * n
            bill.book(state)['Owed'] = float(bill.book(state)['Owed']) + cost
            lines.append('The clinic sets what the door broke in %s: CON is back. %d bv goes on the bill.' % (c['Name'], cost))
    return lines


def took(state, give):
    """Loot packed while inside is counted for the debrief."""
    v = state.get('Vault')
    if v:
        for k, n in (give or {}).items():
            v['Took'][k] = v['Took'].get(k, 0) + int(n)


def debrief(state):
    """Said once, on leaving: 'Cost: Hob, hurt at the door. Took: 1 Medi-cube, 14 Scrap.'"""
    v = state.pop('Vault', None)
    if not v:
        return []
    got = ', '.join('%d %s' % (n, k) for k, n in sorted(v['Took'].items())) or 'nothing'
    return ['Cost: %s. Took: %s.' % (v['Cost'], got)]
