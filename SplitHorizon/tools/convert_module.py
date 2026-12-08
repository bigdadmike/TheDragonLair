"""Checks a MODULE.md or a side-quest file and, when it is clean, writes data/modules/<prefix>.json.

    python tools/convert_module.py <file.md>             check only
    python tools/convert_module.py <file.md> --install   check, then write the JSON of each clean module

Prints one line per problem: ERROR stops the module from loading, NOTE does not. Exit code 1 when any module
of the file has an ERROR.
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from splithorizon import content, modules  # noqa: E402


def main(argv):
    if not argv:
        print(__doc__)
        return 2
    path, install = argv[0], '--install' in argv[1:]
    story_ids = {scene['Id'] for scene in content.load_records(os.path.join(ROOT, 'data', 'story.json'))}
    bad = 0
    for module in modules.read_file(path):
        problems = modules.check_module(module, story_ids)
        print(modules.summary(module, problems))
        for line in problems:
            print(line)
        if modules.errors(problems):
            bad += 1
            if install:
                print('Not installed: fix the ERROR lines first.')
            continue
        if install:
            folder = os.path.join(ROOT, 'data', 'modules')
            os.makedirs(folder, exist_ok=True)
            target = os.path.join(folder, module['Prefix'] + '.json')
            with open(target, 'w', encoding='utf-8', newline='\n') as handle:
                json.dump(module, handle, indent=1)
            print('Installed: %s' % target)
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
