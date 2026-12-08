"""events2json.py - Shakespeare's career event scenes (scribe/creation-*.md) into data/events.json.
Each scene: a title, the narration, and replies; each reply ends in codes from Gandor's consequence menu (Gain: G-..., Cost: C-...)."""
import glob
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CAREER = {'agent': 'agent', 'charter-navy': 'navy', 'marines': 'marines', 'merchant-line': 'merchant', 'portside': 'portside', 'rockjack': 'rockjack',
          'scholar': 'scholar', 'survey-service': 'survey'}
CODE = re.compile(r'(Gain|Cost): ([GC]-[A-Z]+)([^.]*)\.')


def parse(path):
    text = open(path, encoding='utf-8').read()
    scenes = []
    for block in re.split(r'^### Scene \d+: ', text, flags=re.M)[1:]:
        title, _, rest = block.partition('\n')
        body, _, replies = rest.partition('Replies:')
        replies = re.split(r'^## ', replies, flags=re.M)[0]
        choices = []
        for rep in re.split(r'^- ', replies, flags=re.M)[1:]:
            say, _, leads = rep.partition('Leads to:')
            leads = ' '.join(leads.split())
            codes = [[m.group(2), m.group(3).strip(' ,')] for m in CODE.finditer(leads)]
            result = CODE.sub('', leads).strip()
            choices.append({'Text': ' '.join(say.split()), 'Result': result, 'Codes': codes})
        scenes.append({'Title': title.strip(), 'Text': [p.strip().replace('\n', ' ') for p in body.strip().split('\n\n') if p.strip()], 'Choices': choices})
    return scenes


def main():
    out = {'_about': "Shakespeare's 48 career event scenes (S2), converted by tools/events2json.py. Do not edit here; edit the scribe files."}
    for path in sorted(glob.glob(os.path.join(ROOT, 'scribe', 'creation-*.md'))):
        key = CAREER[os.path.basename(path)[9:-3]]
        out[key] = parse(path)
    bad = [(k, s['Title']) for k, v in out.items() if k != '_about' for s in v if len(s['Choices']) < 2 or any(not c['Codes'] for c in s['Choices'])]
    with open(os.path.join(ROOT, 'data', 'events.json'), 'w', encoding='utf-8') as h:
        json.dump(out, h, indent=1)
    print('events: %d scenes, %d with a problem %s' % (sum(len(v) for k, v in out.items() if k != '_about'), len(bad), bad[:5]))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
