"""ALTERED HORIZON: Split Horizon's system.py (SplitHorizonPy, the core game), copied unchanged.

Systems: the template (data/systems.json, a generated contract, a module encounter), its check, and the live
copy a run happens in.

A template: Id, Name, Tier, Entry, Nodes [{Id, Kind, IceId, Loot, Objective}], Links [{A, B}].
An instance: the same nodes with their ICE as live objects (Broken, Bypassed) and Access, Revealed, Visited, Looted.
"""

NODE_KINDS = ('Gateway', 'Junction', 'DataStore', 'Security')


class SystemError_(Exception):
    """A system that cannot be built or a node that is not there."""


def new_instance(template, ice_catalog):
    """A fresh live copy of a template. The template and the catalog are not changed."""
    by_id = {ice['Id']: ice for ice in ice_catalog}
    nodes = []
    for node in template['Nodes']:
        live = {'Id': node['Id'], 'Kind': node['Kind'], 'Loot': node.get('Loot', 0), 'Objective': bool(node.get('Objective', False)),
                'Ice': None, 'Access': 0, 'Revealed': False, 'Visited': False, 'Looted': False}
        ice_id = node.get('IceId')
        if ice_id:
            record = by_id.get(ice_id)
            if record is None:
                raise SystemError_('Unknown ICE: %s' % ice_id)
            live['Ice'] = {'Id': record['Id'], 'Name': record['Name'], 'Type': record['Type'], 'Strength': record['Strength'],
                           'Damage': record['Damage'], 'Protocol': str(record.get('Protocol', '') or ''), 'Broken': False, 'Bypassed': False}
            # a module's own ICE keeps its name and protocol on the catalog ICE that stands in for it
            if node.get('IceName'):
                live['Ice']['Name'] = node['IceName']
            if node.get('IceProtocol'):
                live['Ice']['Protocol'] = node['IceProtocol']
        if node['Id'] == template['Entry']:
            live['Revealed'] = True
            live['Visited'] = True
        nodes.append(live)
    return {'Id': template['Id'], 'Name': template['Name'], 'Tier': template['Tier'], 'Entry': template['Entry'],
            'Nodes': nodes, 'Links': [{'A': link['A'], 'B': link['B']} for link in template['Links']]}


def node(system, node_id):
    for candidate in system['Nodes']:
        if candidate['Id'] == node_id:
            return candidate
    raise SystemError_('Unknown node: %s' % node_id)


def neighbors(system, node_id):
    """Ids of the nodes linked to this one, in link order."""
    node(system, node_id)
    out = []
    for link in system['Links']:
        if link['A'] == node_id:
            out.append(link['B'])
        elif link['B'] == node_id:
            out.append(link['A'])
    return out


def reachable(template):
    """Ids that can be reached from the Entry over the links, the Entry first."""
    seen = [str(template['Entry'])]
    queue = list(seen)
    while queue:
        current = queue.pop(0)
        for link in template['Links']:
            other = ''
            if link['A'] == current:
                other = str(link['B'])
            if link['B'] == current:
                other = str(link['A'])
            if other != '' and other not in seen:
                seen.append(other)
                queue.append(other)
    return seen


def check_template(template, ice_catalog):
    """What is wrong with a template, one line each. Empty = good."""
    if template is None:
        return ['template: is null']
    problems = ['template: missing %s' % name for name in ('Id', 'Name', 'Tier', 'Entry', 'Nodes', 'Links') if name not in template]
    if problems:
        return problems
    ids = [str(n['Id']) for n in template['Nodes']]
    reported = set()
    for node_id in ids:
        if ids.count(node_id) > 1 and node_id not in reported:
            problems.append('node: duplicate Id %s' % node_id)
            reported.add(node_id)
    known_ice = {ice['Id'] for ice in ice_catalog}
    for n in template['Nodes']:
        if n.get('Kind') not in NODE_KINDS:
            problems.append('node %s: unknown Kind %s' % (n['Id'], n.get('Kind')))
        if n.get('IceId') not in (None, '') and n['IceId'] not in known_ice:
            problems.append('node %s: unknown ICE %s' % (n['Id'], n['IceId']))
    for link in template['Links']:
        for end in (link['A'], link['B']):
            if end not in ids:
                problems.append('link: unknown node %s' % end)
    if not any(n.get('Objective') is True for n in template['Nodes']):
        problems.append('template: no objective node')
    if template['Entry'] not in ids:
        problems.append('template: Entry is not a node: %s' % template['Entry'])
    else:
        can_reach = reachable(template)
        for node_id in ids:
            if node_id not in can_reach:
                problems.append('node %s: not reachable from Entry' % node_id)
    return problems
