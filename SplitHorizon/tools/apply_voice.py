"""apply_voice.py - apply Shakespeare's SH2 story patches to data/story.json, in his order: the a1-sable scene, the role lines,
the recap pass. Every anchor must be found exactly once or the entry is reported and skipped. Run once per patch set."""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HERE = os.path.dirname(os.path.abspath(__file__))


def main():
    path = os.path.join(ROOT, 'data', 'story.json')
    story = json.load(open(path, encoding='utf-8'))
    scenes = story['Scenes'] if isinstance(story, dict) else story
    by = {s['Id']: s for s in scenes}
    report = []
    scene = json.load(open(os.path.join(HERE, 'sh2_voice_batch1.json'), encoding='utf-8'))['Scene']
    scene = {k: v for k, v in scene.items() if not k.startswith('_')}
    if scene['Id'] not in by:
        scenes.insert([s['Id'] for s in scenes].index('a1-wake') + 1, scene)
        by[scene['Id']] = scene
        report.append('added scene %s' % scene['Id'])
    for e in json.load(open(os.path.join(HERE, 'sh2_roles_patch.json'), encoding='utf-8'))['Patch']:
        sc = by.get(e['Scene'])
        text = sc.get('Text', []) if sc else []
        if not sc or text.count(e['Anchor']) != 1:
            done = sc and all(l in text for l in e['Lines'])
            report.append('%s %s %s: anchor %s' % ('ok  ' if done else 'SKIP', e['Scene'], e['Op'], 'already applied' if done else 'not found once'))
            continue
        i = text.index(e['Anchor'])
        if e['Op'] == 'Replace':
            text[i:i + 1] = e['Lines']
        else:
            text[i + 1:i + 1] = e['Lines']
        report.append('ok   %s %s (%d lines)' % (e['Scene'], e['Op'], len(e['Lines'])))
    for e in json.load(open(os.path.join(HERE, 'sh2_recap_patch.json'), encoding='utf-8'))['Entries']:
        sc = by.get(e['Scene'])
        if not sc or sc.get('Recap') not in (e['Was'], e.get('Now') or e.get('Recap')):
            report.append('SKIP recap %s: the scene\'s recap is not the one the patch was written against' % e['Scene'])
            continue
        sc['Recap'] = e.get('Now') or e.get('Recap')
        report.append('ok   recap %s' % e['Scene'])
    json.dump(story, open(path, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    print('\n'.join(report))
    return 1 if any(r.startswith('SKIP') for r in report) else 0


if __name__ == '__main__':
    sys.exit(main())
