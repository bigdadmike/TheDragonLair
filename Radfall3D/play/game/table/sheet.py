"""sheet.py - a character laid out to read: every skill with its sum, every feat, power and mutation in words. Ashfall's
rules work the numbers out; this only puts them in order."""
from ashfall import dice, rules, wear

from .common import M, SKILLS, grown, item_line, plus


def sg(n):
    return '%+d' % n


def sheet(g, c):
    """{'head', 'sub', 'boxes': [(ability, score, mod, save, trained)], 'facts': [(k, v, tip)], 'skills': [(name, total, trained, sum)], 'feats': [(kind, name, text)], 'gear': [(line, tip)]}"""
    o, r, b = rules.get('Origins', c['Origin']), rules.get('Roles', c['Role']), rules.get('Backgrounds', c['Background'])
    lv, ab = rules.level(c), rules.abilities(c)
    boxes = []
    for a in rules.ABIL:
        save = rules.amod(c, a) + (rules.prof(lv) if a in r['Saves'] else 0)
        boxes.append((a, ab[a], rules.amod(c, a), save, a in r['Saves']))
    ac, how = rules.armor_class(c)
    nxt = M['Xp'][lv] if lv < len(M['Xp']) else None
    how = how if isinstance(how, str) else ', '.join('%s %s' % (sg(x[0]), x[1]) if isinstance(x, (list, tuple)) else str(x) for x in how)
    facts = [('HP', '%d of %d' % (c['Hp']['cur'], c['Hp']['max']), 'Hit die d%d.' % r['HitDie']), ('Armour', str(ac), how), ('Speed', '%d squares' % (rules.speed(c) // 5), '%d feet a turn.' % rules.speed(c)),
             ('Initiative', sg(plus(rules.init_parts(c))), dice.bonus_text(rules.init_parts(c))), ('Grit', '%d' % g.grit(c), 'Steady Hand: +5 after a miss. On the road: one more step.'),
             ('Glow', '%d rads' % c.get('Rads', 0), (rules.rads_label(c)[0] or 'The Glow does nothing to a machine') + '.'), ('XP', '%d%s' % (c.get('Xp', 0), ' of %d' % nxt if nxt else ''), 'Level %d.%s' % (lv, '' if nxt else ' That is as far as this first part goes.')),
             ('Proficiency', sg(rules.prof(lv)), 'Added to what you are trained in.')]
    if grown(c):
        facts.append(('Harder hits', sg(grown(c)), 'Damage on everything you hit with: +1 from level 5, and +1 more from level 9. It is in the numbers already.'))
    if c['Role'] == 'psion':
        facts.append(('Psi', str(c.get('Psi', 0)), 'Spent on mind powers, back after a rest.'))
    skills = []
    for s, a in rules.content()['Skills'].items():
        parts = rules.skill_parts(c, s)
        skills.append((s, plus(parts), s in c['Skills'] or any('trained' in str(p[1]) for p in parts), '%s\n%s: %s%s' % (SKILLS[s], s, dice.bonus_text(parts) or '+0', '. Two dice, keep the higher' if rules.has_adv(c, s) else '')))
    feats = [('Role', '%s: %s' % (r['Name'], r['Pitch']), r['Feature'])]
    for t in o['Traits']:
        feats.append(('Origin', o['Name'], t))
    if c.get('Stock'):
        x = next((x for x in o.get('Stocks', []) if x['Id'] == c['Stock']), None)
        if x:
            feats.append(('Stock', x['Name'], x['Gift']))
    for m in c.get('Modules', []):
        x = rules.get('Modules', m)
        feats.append(('Module', x['Name'], x['Text']))
    for m in c['Mutations']:
        x = rules.get('Mutations', m)
        feats.append(('Mutation', x['Name'], '%s Quirk: %s' % (x['Power'], x['Quirk'])))
    for p in rules.powers(c):
        left = 'needs %d psi' % p['Psi'] if p.get('Psi') else '%s left of %s' % (p['Left'], p.get('Uses', p['Left']))
        what = p.get('Text') or ('%s damage, %s.' % (p['Dice'], p['Abil']) if p.get('Dice') else 'Heals %s.' % p.get('Heal', ''))
        feats.append(('Power', p['Name'], '%s (%s)' % (what, left)))
    feats.append(('Background', b['Name'], b['Pitch']))
    gear, worn = [], set((c.get('Equipped') or {}).values())
    for k, q in sorted(c['Inventory'].items(), key=lambda x: (x[0] not in worn, x[0])):
        if q > 0 and rules.item(k):
            gear.append(('%s%s%s%s' % ('* ' if k in worn else '', '%d ' % q if q > 1 else '', k, wear.tag(c, k)), item_line(rules.item(k))))
    hits = ['%s: d20 %s, %s %s' % (a['Name'], dice.bonus_text(a['Parts']), a['Dice'], sg(rules.amod(c, a['Abil']) + grown(c))) for a in rules.attacks(c)]
    return {'head': c['Name'], 'sub': '%s %s, level %d. %s.' % (o['Name'], r['Name'], lv, b['Name']), 'boxes': boxes, 'facts': facts, 'skills': skills, 'feats': feats, 'gear': gear, 'attacks': hits}
