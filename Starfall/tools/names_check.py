#!/usr/bin/env python3
"""names_check.py - one studio, one name per game (Gandor, 2026-11-30).

Usage:  python names_check.py <names.txt> <folder> [<folder> ...]

names.txt holds one proper noun per line (a canon sheet's names: people, places, ships, factions).
Each folder is a game's data (JSON, MD, TXT are read). The script prints every name that occurs
as a whole word in each folder, with its count and one line of context, so a writer can see
whether "Pale" is a planet or an adjective. Case-sensitive on purpose: a proper noun is capitalised.

Exit status 1 when any name hits in any folder, so a build step can refuse.
No name is written anywhere; this only reads.
"""
import os
import re
import sys


def read_folder(folder):
    text = []
    for root, _dirs, files in os.walk(folder):
        for name in files:
            if name.lower().endswith(('.json', '.md', '.txt')):
                path = os.path.join(root, name)
                try:
                    with open(path, encoding='utf-8', errors='ignore') as handle:
                        text.append((path, handle.read()))
                except OSError:
                    pass
    return text


def main(argv):
    if len(argv) < 3:
        print(__doc__)
        return 2
    names = [line.strip() for line in open(argv[1], encoding='utf-8') if line.strip() and not line.startswith('#')]
    hits_any = False
    for folder in argv[2:]:
        files = read_folder(folder)
        print('== %s (%d files)' % (folder, len(files)))
        for name in names:
            pattern = re.compile(r'(?<![A-Za-z])' + re.escape(name) + r'(?![A-Za-z])')
            count = 0
            sample = ''
            for path, body in files:
                found = pattern.search(body)
                if found:
                    count += len(pattern.findall(body))
                    if not sample:
                        start = max(0, found.start() - 40)
                        sample = body[start:found.end() + 40].replace('\n', ' ')
            if count:
                hits_any = True
                print('  %-24s %4d  %s' % (name, count, sample))
    return 1 if hits_any else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
