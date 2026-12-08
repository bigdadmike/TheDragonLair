"""The run's command line: splitting a typed line into words, the verbs and their aliases."""

VERBS = tuple(sorted(('abort', 'connect', 'copy', 'disarm', 'escalate', 'help', 'jackout', 'man', 'run', 'scan', 'status', 'sudo', 'uptime', 'wait', 'wipe',
                     'look', 'ward', 'call', 'mend', 'burn', 'use', 'read', 'jam')))   # the last five: the mage on the job (roadmap phase 1)
ALIASES = {'cat': 'read', 'more': 'read', 'ls': 'scan', 'cd': 'connect', 'cp': 'copy', 'rm': 'wipe', 'exit': 'jackout', '?': 'help', 'sleep': 'wait'}


class ShellError(Exception):
    pass


def split_line(line):
    """Words split on spaces and tabs; double quotes keep a phrase together ("" is an empty word)."""
    tokens, current, inside, started = [], [], False, False
    for char in line or '':
        if inside:
            if char == '"':
                inside = False
            else:
                current.append(char)
        elif char == '"':
            inside, started = True, True
        elif char in (' ', '\t'):
            if started:
                tokens.append(''.join(current))
                current, started = [], False
        else:
            current.append(char)
            started = True
    if inside:
        raise ShellError('Unterminated quote')
    if started:
        tokens.append(''.join(current))
    return tokens


def parse(line):
    """{'Verb', 'Arguments', 'Options', 'Raw'}: the verb in lower case with its alias resolved; words that begin
    with -- are options (lower case, without the dashes)."""
    tokens = split_line(line)
    if not tokens:
        return {'Verb': '', 'Arguments': [], 'Options': [], 'Raw': line}
    verb = tokens[0].lower()
    return {'Verb': ALIASES.get(verb, verb),
            'Arguments': [t for t in tokens[1:] if not t.startswith('--')],
            'Options': [t[2:].lower() for t in tokens[1:] if t.startswith('--')],
            'Raw': line}


def is_verb(word):
    return word.lower() in VERBS
