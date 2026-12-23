"""0.15.4 (Duet): cards GEM-522 and GEM-524, the credit, Shakespeare's two lines, your own dice, and keys that come without a key."""
import os
import random
import re
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_0153_repairs import HERE, PARTS, click, key  # noqa: E402
import pygame  # noqa: E402
import play  # noqa: E402
from ninthlamp import fight as fight_mod, looks, party, rng, rules, saves, script, world  # noqa: E402


def setUpModule():
    pygame.init()


def view(w):
    return play.View(pygame.display.set_mode((play.W, play.H)), w)


def shown(v):
    """Every line the window lays out in one picture."""
    said, wrap = [], v.wrap
    v.wrap = lambda t, f, wd: (said.append(t), wrap(t, f, wd))[1]
    try:
        v.draw()
    finally:
        v.wrap = wrap
    return said


def fights():
    """(chapter, scene, reply number, fight) for every board the story opens."""
    for ch in PARTS:
        w = world.World(chapter=ch, seed=1)
        for sid, s in w.scenes.items():
            for i, r in enumerate(s['Replies']):
                o = script.outcome(r['Leads'])
                if o['Fight']:
                    yield ch, sid, i, o


class Burned(unittest.TestCase):
    """GEM-524."""
    def test_a_burned_thread_is_on_no_later_page(self):
        for n, part in enumerate(('person', 'place', 'promise')):
            for i in range(4):
                w = world.World(chapter='ch08', seed=5)
                h = w.party[i]
                words = h['Threads'][part]
                line = [l for l in w.journal.lines if l['Kind'] == 'thread' and l['Who'] == h['Name']][n]
                self.assertEqual(w.threads_of(h)[part], words)
                v = view(w)
                w.scene, v.life_open = None, i
                self.assertIn('%s: %s' % (part.title(), words), shown(v))
                w.journal.pay(line['Id'])
                self.assertIsNone(w.threads_of(h)[part])
                self.assertIn('%s: %s' % (part.title(), world.GAP), shown(v))
                self.assertFalse([t for t in shown(v) if words in t])
                for ch in ('ch09', 'ch10', 'ch11', 'ch12', 'ch13'):
                    w.chapter = {'ch09': 'ch08'}.get(ch, 'ch%02d' % (int(ch[2:]) - 1))
                    w = world.World(chapter=ch, seed=5, heroes=w.party, carry=w)
                    said = []
                    for sid in w.scenes:
                        w.scene = {'Id': sid, 'Stage': 'pick', 'Said': []}
                        said += w.scene_text() + w.replies()
                    w.scene = None
                    said += [c['Text'] for c in w.thread_choices(h)] + [c['Text'] for c in w.price_choices()] + w.journal.recap()
                    self.assertFalse([t for t in said if words in t], (ch, part))

    def test_a_person_already_burned_is_not_the_one_held_in_chapter_9(self):
        for years in ({'Galen': 2, 'Celyn': 1}, {'Galen': 2}):
            w = world.World(chapter='ch08', seed=1)
            for h in w.party:
                h['YearsGiven'] = years.get(h['Name'], 0)
            w.journal.pay(next(l['Id'] for l in w.journal.lines if l['Who'] == 'Galen' and l['Kind'] == 'thread'))
            w = world.World(chapter='ch09', seed=1, heroes=w.party, carry=w)
            if 'Celyn' in years:
                self.assertEqual((w.flags_value('struck-hero'), w.flags_value('struck-name')), ('Celyn', 'Nesta'))
            else:
                self.assertIn('struck-oswin', w.flags)
        w = world.World(chapter='ch08', seed=1)
        w.party[0]['YearsGiven'] = 1
        w = world.World(chapter='ch09', seed=1, heroes=w.party, carry=w)
        self.assertEqual(w.flags_value('struck-name'), 'Morwen')

    def test_the_boy_is_in_chapter_1_only(self):
        for ch in PARTS:
            w = world.World(chapter=ch, seed=1)
            w.flags += ['boy-stayed', 'boy-brought-out']
            for sid in w.scenes:
                w.scene = {'Id': sid, 'Stage': 'pick', 'Said': []}
                text = ' '.join(w.scene_text())
                self.assertEqual('wrapped in her shawl' in text, sid == 'ch01:s11', sid)
                self.assertEqual('a small wet boy runs out' in text, sid == 'ch01:s12', sid)

    def test_no_label_is_read_out(self):
        w = world.World(chapter='ch12', seed=1)
        for h in w.party[:3]:
            for l in [l for l in w.journal.lines if l['Who'] == h['Name'] and l['Kind'] == 'thread'][:2]:
                w.journal.pay(l['Id'])
        w.scene = {'Id': 'ch12:s05', 'Stage': 'pick', 'Said': []}
        out = w._effects(['UNBURN-CHOSEN 1'])
        w.scene['Stage'] = 'choose'
        while w.scene.get('ChooseUnburn'):
            out += [c['Text'] for c in w.price_choices()] + w.choose_price(0)
        out += w._effects(['JOURNAL-READBACK'])
        self.assertTrue(any('takes one down' in t for t in out))
        self.assertFalse([t for t in out if re.search(r'(^|["\s])(person|place|promise): ', t)])

    def test_the_one_who_walked_in_is_not_read_out(self):
        w = world.World(chapter='ch13', seed=1)
        w.scene = {'Id': 'ch13:s12', 'Stage': 'choose', 'Said': [], 'ChooseHero': 'walk', 'Choose': True}
        gone = w.party[0]
        w.choose_price(0)
        w.choose_price(0)
        self.assertNotIn(gone, w.party)
        text = ' '.join(w._effects(['JOURNAL-READBACK']))
        for t in list(gone['Threads'].values()) + [gone['Memory'], gone['Name']]:
            self.assertNotIn(t, text)
        self.assertIn(w.party[0]['Memory'], text)

    def test_the_lamp_house_shows_no_engine_words(self):
        w = world.World(seed=1)
        w.flags.append('tried=ch01:s09a#0=Celyn')
        self.assertEqual(w.tried('ch01:s09a', 0), 'Celyn')
        w.scene = {'Id': 'ch01:s09a', 'Stage': 'pick', 'Said': []}
        self.assertTrue(w.replies()[0].endswith('[Celyn has tried]'))
        self.assertTrue(w.pick(0)[0].startswith('Celyn has already looked.'))


class Dice(unittest.TestCase):
    """GEM-522."""
    def test_two_new_companies_roll_differently_and_a_save_goes_on(self):
        first = []
        for _ in range(3):
            v = view(world.World())
            v.setup = looks.new_setup()
            for _ in range(3):
                key(v, pygame.K_RETURN)
            for _ in range(4):
                key(v, pygame.K_TAB)
            self.assertIsNone(v.setup)
            state = saves.state_of(v.w)
            first.append([rules.d20() for _ in range(8)])
        self.assertEqual(len({tuple(f) for f in first}), 3)
        saves.world_from(state)
        rng.init(state['dice']['Seed'], state['dice']['Draws'])
        self.assertEqual([rules.d20() for _ in range(8)], first[-1])

    def test_a_new_chapter_goes_on_with_this_games_dice(self):
        rolls = []
        for seed in (4, 4, 9):
            w = world.World(chapter='ch02', seed=seed)
            w.over = True
            nw = w.next_chapter()
            rolls.append([rules.d20() for _ in range(6)])
        self.assertEqual(rolls[0], rolls[1])
        self.assertNotEqual(rolls[0], rolls[2])
        self.assertNotEqual(rolls[0], [7, 20, 10, 9, 18, 14])

    def test_every_way_through_a_chapter_has_its_level_up(self):
        for ch in PARTS:
            for sid, s in world.World(chapter=ch, seed=1).scenes.items():
                have = ['LEVEL-UP' in r['Leads'] for r in s['Replies']]
                self.assertIn(sum(have), (0, len(have)), sid)

    def test_the_oil_works_in_every_fight_it_is_asked_for(self):
        seen = set()
        for ch, sid, i, o in fights():
            fid = o['Fight']
            seen.add(fid)
            for pour in (True, False):
                w = world.World(chapter=ch, seed=2)
                w.items = ['hand-lamp', 'lamp-oil']
                w.scene = {'Id': sid, 'Stage': 'pick', 'Said': []}
                w._start_fight(o, False, [], pour=pour)
                f = w.fight
                lit = sum(f.lit(x, y) for x in range(f.b.w) for y in range(f.b.h))
                if pour:
                    more = lit
                    self.assertTrue(f.oil, fid)
                    self.assertNotIn('lamp-oil', w.items)
                elif fid not in w.NO_HAND_LAMP:
                    self.assertGreaterEqual(more, lit, fid)
        self.assertGreaterEqual(len(seen), 12)

    def test_the_oil_is_not_asked_for_where_nobody_carries_the_lamp(self):
        asked = {}
        for ch, sid, i, o in fights():
            w = world.World(chapter=ch, seed=2)
            w.items = ['hand-lamp', 'lamp-oil']
            w.scene = {'Id': sid, 'Stage': 'pick', 'Said': []}
            if i in w.visible() and not o['Check'] and not o['End']:
                w.pick(w.visible().index(i))
                asked[o['Fight']] = bool((w.scene or {}).get('Oil'))
        self.assertTrue(asked)
        for fid, yes in asked.items():
            self.assertEqual(yes, fid not in world.World.NO_HAND_LAMP, fid)

    def test_first_turn_is_for_one_fight(self):
        w = world.World(seed=2)
        w.flags.append('fight-first-turn')
        w.scene = {'Id': 'ch01:s10', 'Stage': 'pick', 'Said': []}
        w._start_fight({'Fight': 'same'}, False, [], pour=False)
        self.assertEqual({w.fight.b.tokens[k]['Side'] for k in w.fight.order[:4]}, {'party'})
        self.assertNotIn('fight-first-turn', w.flags)

    def test_wisdom_is_the_wisest(self):
        w = world.World(chapter='ch11', seed=1)
        h, parts = w.best('Wisdom')
        self.assertEqual((h['Name'], parts), ('Elspet', [(3, 'WIS')]))
        for name in world.ABILITY_NAMES:
            ab = name[:3].upper()
            self.assertEqual(w.best(name)[0]['Abilities'][ab], max(x['Abilities'][ab] for x in w.party))
        self.assertEqual(w.best('Luck')[1], [(0, 'Luck')])

    def test_the_forgetting_shows_its_true_odds(self):
        w = world.World(chapter='ch04', seed=1)
        sid, i = next((s, i) for s, x in w.scenes.items() for i, r in enumerate(x['Replies']) if 'Wisdom saving' in r['Leads'])
        w.scene = {'Id': sid, 'Stage': 'pick', 'Said': []}
        text = w.replies()[w.visible().index(i)]
        said = int(re.search(r'one is enough, Wisdom save DC 13, (\d+)%', text).group(1))
        won = 0
        for n in range(1500):
            w.scene = {'Id': sid, 'Stage': 'pick', 'Said': []}
            won += w.pick(w.visible().index(i))[0].startswith('SUCCESS')
        self.assertLess(abs(won / 15.0 - said), 3.5)

    def test_a_hero_with_a_company_name_stays_on_the_board(self):
        for name in fight_mod.COMPANY:
            for ch, fid in (('ch05', 'third-gate'), ('ch06', 'patience-deck')):
                w = world.World(chapter=ch, seed=3)
                w.party[2]['Name'] = name
                w.flags += ['company-stood-with-us', 'company-at-sea']
                sid = next(s for c, s, i, o in fights() if o['Fight'] == fid)
                w.scene = {'Id': sid, 'Stage': 'pick', 'Said': []}
                w._start_fight({'Fight': fid}, False, [], pour=False)
                f, v = w.fight, view(w)
                for _ in range(40):
                    if f.over or sum(t['Side'] == 'ally' for t in f.b.tokens.values()):
                        break
                    w.fight_do('end')
                self.assertEqual({k for k, t in f.b.tokens.items() if t['Side'] == 'party'}, {h['Name'] for h in w.party})
                self.assertIn(name + fight_mod.OF_THE_COMPANY, [k for k, t in f.b.tokens.items() if t['Side'] == 'ally'] or [name + fight_mod.OF_THE_COMPANY])
                v.draw()


class OwnDice(unittest.TestCase):
    def asked(self, ch, part, items=()):
        w = world.World(chapter=ch, seed=1, own_dice=True)
        w.items = list(items)
        sid, i = next((s, i) for s, x in w.scenes.items() for i, r in enumerate(x['Replies']) if part in r['Leads'])
        w.scene = {'Id': sid, 'Stage': 'pick', 'Said': []}
        v = view(w)
        play.pick_reply(v, w, w.visible().index(i))
        v.draw()
        return v

    def give(self, v, text):
        for c in text:
            key(v, ord(c), c)
        key(v, pygame.K_RETURN)
        v.draw()

    def test_only_1_to_20_and_nothing_is_rolled_for_you_unasked(self):
        v = self.asked('ch01', 'Check: Perception')
        for bad in ('', '0', '21', '99'):
            self.give(v, bad)
            self.assertTrue(v.ask_die and v.ask_die['Note'], bad)
        self.give(v, '17')
        self.assertIsNone(v.ask_die)
        self.assertTrue(any('d20 17 ' in m for m in v.msgs))
        self.assertEqual(rules.OWN_D20, [])

    def test_g_lets_the_game_roll(self):
        v = self.asked('ch01', 'Check: Perception')
        key(v, pygame.K_g, 'g')
        self.assertIsNone(v.ask_die)

    def test_the_twenty_faces_can_be_clicked(self):
        for n in (1, 13, 20, 0):
            v = self.asked('ch01', 'Check: Perception')
            click(v, next(r for r, k in v.die_rects if k == n).center)
            self.assertIsNone(v.ask_die, n)
            if n:
                self.assertTrue(any('d20 %d ' % n in m for m in v.msgs), n)

    def test_esc_puts_it_back(self):
        v = self.asked('ch01', 'Check: Perception')
        key(v, pygame.K_ESCAPE)
        self.assertIsNone(v.ask_die)
        self.assertEqual(v.w.scene['Stage'], 'pick')

    def test_both_dice_of_an_advantage_are_yours(self):
        v = self.asked('ch11', 'Check: Wisdom, DC 13. Advantage', ['hand-lamp'])
        self.give(v, '4')
        self.assertTrue(v.ask_die)
        key(v, pygame.K_ESCAPE)
        self.assertTrue(v.ask_die)
        self.give(v, '16')
        self.assertIsNone(v.ask_die)
        self.assertTrue(any('d20 4 and 16, the better kept' in m for m in v.msgs))

    def test_all_four_try_with_your_dice(self):
        v = self.asked('ch04', 'Wisdom saving')
        for n in ('3', '5', '19', '2'):
            self.assertTrue(v.ask_die)
            self.give(v, n)
        said = ' '.join(v.msgs)
        for who, n in zip(v.w.party, (3, 5, 19, 2)):
            self.assertIn('%s, Wisdom save: d20 %d ' % (who['Name'], n), said)


class House(unittest.TestCase):
    def walk_to(self, mid, start, tile):
        w = world.World(seed=1)
        w.scene, w.map_id, (w.x, w.y) = None, mid, start
        w.items.append('hand-lamp')
        v = view(w)
        v.draw()
        cx, cy = v.cam()
        pos = ((tile[0] - cx) * play.TS + 9, (tile[1] - cy) * play.TS + 9)
        for _ in range(2):                                     # once from afar, once from beside it
            click(v, pos)
            for _ in range(300):
                v.walk_tick()
            self.assertTrue(w.scene, (mid, tile))
            yield w
            w.scene = None

    def test_a_click_on_the_thing_itself_opens_it(self):
        """The day-book lies on the far side of its table (found by hand: a click on it walked round the table and nothing happened)."""
        for mid, start, tile, scene in (('lamphouse-watch', (9, 10), (13, 2), 'ch01:s09a'), ('lamphouse-watch', (9, 10), (12, 3), 'ch01:s09a'),
                                        ('lamphouse-loft', (4, 9), (12, 5), 'ch01:s09c')):
            for w in self.walk_to(mid, start, tile):
                self.assertEqual(w.scene['Id'], scene)


class Words(unittest.TestCase):
    def test_the_credit_is_on_the_first_screen_and_in_the_readme(self):
        v = view(world.World())
        v.setup = looks.new_setup()
        self.assertIn(looks.CREDIT, shown(v))
        with open(os.path.join(HERE, 'README-FRAME.md'), encoding='utf-8') as h:
            self.assertIn(looks.CREDIT, h.read())
        self.assertTrue(looks.CREDIT.startswith('This work includes material from the System Reference Document 5.2.1 ("SRD 5.2.1") by Wizards of the Coast LLC'))

    def test_the_welcome_leaves_no_word_alone(self):
        v = view(world.World())
        for t in looks.WELCOME:
            self.assertGreater(len(v.wrap(t, v.font, play.W - 80)[-1].split()), 1, t)

    def test_shakespeares_two(self):
        self.assertEqual(world.World.NO_WORDS, 'They nod, and go on with what they were doing.')
        self.assertIn('I have children to count.', world._load('ch01-talk.json'))
        self.assertNotIn('Tonight I have children', world._load('ch01-talk.json'))

    def test_no_writers_note_is_on_the_page(self):
        for ch in PARTS:
            w = world.World(chapter=ch, seed=1)
            for sid, s in w.scenes.items():
                w.scene = {'Id': sid, 'Stage': 'pick', 'Said': []}
                said = list(s['Text'])
                for r in s['Replies']:
                    o = script.outcome(r['Leads'])
                    said += [o['Say'] or ''] + ([o['Check']['Success'] or '', o['Check']['Failure'] or ''] if o['Check'] else [])
                for t in said:
                    self.assertFalse(re.search(r'Only if|Build note|by the rules|Scene \d|fewer foe|rest of the room:|\(below', t), (sid, t[:80]))

    def test_no_child_is_in_a_fight(self):
        """The studio's rule for every game (Oracle): the green had a boy with a slate among the dead you strike."""
        for ch, sid, i, o in fights():
            w = world.World(chapter=ch, seed=2)
            w.scene = {'Id': sid, 'Stage': 'pick', 'Said': []}
            w._start_fight(o, False, [], pour=False)
            for name in list(w.fight.b.tokens) + [w.fight.fourth_name]:
                self.assertFalse(re.search(r'\b(boy|girl|child|children|kid)\b(?!.s shoe)', name), (ch, name))

    def test_an_interlude_is_called_one(self):
        w = world.World(chapter='ch01', seed=1)
        w.scene, w.over = None, True
        v = view(w)
        play.next_chapter(v)
        self.assertEqual((v.w.chapter, v.msgs[0]), ('in01', 'INTERLUDE 1. The Witness.'))


class Keys(unittest.TestCase):
    def test_enter_and_letters_that_come_without_a_key(self):
        v = view(world.World())
        v.setup = looks.new_setup()
        key(v, 0, '\r')
        self.assertEqual(v.setup['Step'], 'style')
        key(v, 0, '3')
        self.assertEqual(v.setup['Style'], 'master')
        self.assertEqual(v.setup['Step'], 'dice')                    # 0.15.8: a number picks it and goes on
        key(v, 0, '\x1b')
        key(v, 0, '\x1b')
        self.assertEqual(v.setup['Step'], 'welcome')


if __name__ == '__main__':
    unittest.main()
