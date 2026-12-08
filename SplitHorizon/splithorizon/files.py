"""files.py - things to read inside the systems (the diehard pass, 2026-11-25): mail, memos, logs, the odd password on a
sticky note. A run places a few files on its nodes, by a hash of seed, system and day (never the random stream). Read
one where you stand: it costs a tick, and once read it stays read (flag read:<id>), so the recap and the story can
count what you know. The words are data/files.json (Scribe writes them; the engine takes any number).
"""
import zlib

from . import system


def _catalog(content):
    return content.get('Files') or {}


def place(state, content, live, job):
    """Puts this run's files on its nodes: the system's own (if it is a story system) and up to two of its faction's."""
    catalog = _catalog(content)
    act = int(state['Act'])
    own = [f for f in catalog.get('Systems', {}).get(str(job.get('Id', '')), []) if int(f.get('Act', 1)) <= act]
    pool = [f for f in catalog.get('Factions', {}).get(str(job.get('Faction', '')), []) if int(f.get('Act', 1)) <= act]
    seed = zlib.crc32(('%s:%s:%s:files' % (state['Rng']['Seed'], job.get('Id', job.get('Name', '')), state['Day'])).encode('utf-8'))
    picked = list(own)
    if pool:
        for k in range(2):
            record = pool[(seed >> (k * 7)) % len(pool)]
            if record not in picked:
                picked.append(record)
    nodes = [n for n in live['Nodes'] if n['Id'] != live['Entry']] or live['Nodes']
    objective = next((n for n in live['Nodes'] if n['Objective']), nodes[-1])
    for k, record in enumerate(picked):
        node = objective if record.get('Node') == 'objective' else nodes[(seed >> (k * 3 + 1)) % len(nodes)]
        node.setdefault('Files', []).append(dict(record))


def here(run):
    """The files on the node you are on, as records."""
    return list(system.node(run['System'], run['Position']).get('Files', []))


def unread(state, run):
    return [f for f in here(run) if ('read:%s' % f['Id']) not in state['Flags']]


def read(state, run, name=''):
    """Reads a file where you stand (by name, or the first unread one). One tick. Returns the lines."""
    files = here(run)
    if not files:
        return ['? nothing to read on %s.' % run['Position']]
    record = next((f for f in files if name and name.lower() in (f['Name'].lower(), f['Id'].lower())), None) if name else None
    if record is None:
        record = (unread(state, run) or files)[0]
    run['Ticks'] = min(int(run['TraceMax']), int(run['Ticks']) + 1)
    flag = 'read:%s' % record['Id']
    if flag not in state['Flags']:
        state['Flags'] = list(state['Flags']) + [flag]
    lines = ['---- %s ----' % record['Name']] + [str(t) for t in record.get('Text', [])] + ['---- end of file (trace +1) ----']
    if run['Ticks'] >= run['TraceMax']:
        run['Status'] = 'traced'
        lines.append('TRACE COMPLETE. Connection identified.')
    return lines


def listing(state, run):
    """For a scan or status: the files on this node."""
    return ['  file: %s%s' % (f['Name'], '' if ('read:%s' % f['Id']) not in state['Flags'] else '  (read)') for f in here(run)]
