"""NL-105 (NetRunner 12-14): chapter 9 "The Struck Name" (Gandor K19: RULINGS-K19_chapter-9_table_v1)."""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
from ninthlamp import fight as fight_mod, party, script, speech, world  # noqa: E402

GAP = world.GAP


class Before(object):
    """What chapter 8 hands on: the journal, the flags, the things."""
    def __init__(self, journal, flags, items):
        self.journal, self.flags, self.items = journal, list(flags), list(items)


def cap(flags=(), years=(), seed=5, last=None, lines=()):
    """Chapter 9 at level 8, opened as the game opens it. years: (hero index, years given) pairs, as the Rod left them."""
    hs = party.ready_party(8)
    for i, n in years:
        hs[i]['YearsGiven'] = n
    old = world.World(chapter='ch08', seed=seed, heroes=hs)
    for t in lines:
        old.journal.add('party', t, kind='promise')
    fl = list(flags) + (['rod-last=%s' % hs[last]['Name']] if last is not None else [])
    return world.World(chapter='ch09', seed=seed, heroes=hs, carry=Before(old.journal, fl, ['hand-lamp']))


def walk(w, picks, plan='fight'):
    out = []
    for p in picks:
        rs = w.replies()
        i = next(k for k, t in enumerate(rs) if p.lower() in t.lower())
        out += w.pick(i)
        while w.fight:
            out += w.auto(plan) if w.fight.hero_turn() else w.fight_do('end')
        if w.scene and w.scene['Stage'] == 'choose':
            out += w.choose_price(0)
        if w.scene and w.scene['Stage'] == 'after':
            out += w.go_on()
    return out


def square(w):
    w.scene = {'Id': 'ch09:s10', 'Stage': 'pick', 'Said': []}
    w._start_fight({'Fight': 'first-lamp-square'}, False, [], pour=False)
    return w.fight


class Order(unittest.TestCase):
    def test_nine_follows_cuthbert_and_the_later_interludes_are_placed(self):
        self.assertEqual(world.World(chapter='in07', seed=3).next_chapter_id(), 'ch09')
        self.assertEqual(world.World.INTERLUDE_BEFORE['ch11'], 'in08')      # K19 s1: the lamplighter before 11
        self.assertEqual(world.World.INTERLUDE_BEFORE['ch12'], 'in09')      # the king before 12
        self.assertNotIn('ch10', world.World.INTERLUDE_BEFORE)              # chapter 10 follows at once

    def test_every_reply_leads_on(self):
        w = world.World(chapter='ch09', seed=3)
        self.assertEqual(len(w.scenes), 12)
        for sid, sc in w.scenes.items():
            for r in sc['Replies']:
                o = script.outcome(r['Leads'])
                self.assertTrue(o['Goto'] or o['End'] or o['Fight'], (sid, r['Text']))

    def test_the_chapter_file_has_no_check_left(self):
        with open(os.path.join(world.STORY, 'ch09-the-ninth-lamp.md'), encoding='utf-8') as h:
            self.assertNotIn('[CHECK', h.read())


class StruckName(unittest.TestCase):
    def test_the_hero_with_the_most_years_loses_their_persons_name(self):
        w = cap(years=[(0, 1), (2, 3)])
        hero = w.party[2]
        name = party.ready_party(8)[2]['Threads']['person'].split(',')[0]
        self.assertIn('struck-years', w.flags)
        self.assertEqual(w.flags_value('struck-hero'), hero['Name'])
        self.assertEqual(w.flags_value('struck-name'), name)                # chapter 12 can buy it back
        line = next(l['Text'] for l in w.journal.lines if l['Who'] == hero['Name'] and l['Text'].startswith('person:'))
        self.assertTrue(line.startswith('person: %s, ' % GAP), line)
        self.assertNotIn(name, ' '.join(l['Text'] or '' for l in w.journal.lines))
        self.assertIn(', ', line[len('person: ' + GAP):])                   # the rest of the line unchanged
        self.assertIn(hero['Name'], ' '.join(w.scene_text()))               # {hero:years} is named
        self.assertNotIn('{hero:years}', ' '.join(w.scene_text() + w.replies()))

    def test_a_tie_goes_to_whoever_used_the_rod_last(self):
        w = cap(years=[(0, 2), (3, 2)], last=3)
        self.assertEqual(w.flags_value('struck-hero'), w.party[3]['Name'])
        w = cap(years=[(0, 2), (3, 2)], last=0)
        self.assertEqual(w.flags_value('struck-hero'), w.party[0]['Name'])

    def test_the_rod_remembers_who_used_it_last(self):
        w = cap()
        w.scene = {'Id': 'ch09:s01', 'Stage': 'pick', 'Said': [], 'Hero': w.party[1]['Name']}
        w._effects(['YEARS-GIVEN'])
        self.assertEqual(w.flags_value('rod-last'), w.party[1]['Name'])

    def test_no_years_given_it_is_oswins_own_name(self):
        w = cap(lines=['A promise to Oswin: we will come back.'])
        self.assertIn('struck-oswin', w.flags)
        self.assertNotIn('struck-years', w.flags)
        self.assertIn('A promise to %s: we will come back.' % GAP, [l['Text'] for l in w.journal.lines])
        text = ' '.join(w.scene_text())
        self.assertIn('I cannot think what to put here', text)
        self.assertEqual(len(w.replies()), 1)                               # "Say everything else about them" needs struck-years

    def test_it_happens_once(self):
        w = cap(years=[(1, 1)])
        n = len(w.flags)
        w._effects(['STRUCK-NAME'])
        self.assertEqual(len(w.flags), n)

    def test_the_reader_says_a_name_you_do_not_know(self):
        self.assertIn('a name you do not know', speech._clean('person: %s, his sister.' % GAP))


class Checks(unittest.TestCase):
    def test_the_host_stood_down_is_a_part_of_the_roll_not_advantage(self):
        w = cap(flags=['offered-ysmay', 'host-stood-down'])
        w.scene_start('ch09:s10')
        ck = w.reply_check(0)
        self.assertEqual((ck['Skill'], ck['Dc']), ('Persuasion', 16))
        self.assertIn((2, 'the Host stood down'), ck['Parts'])
        base = cap(flags=['offered-ysmay'])
        base.scene_start('ch09:s10')
        self.assertNotIn((2, 'the Host stood down'), base.reply_check(0)['Parts'])
        pct = lambda x: int(x.replies()[0].rsplit(', ', 1)[1].rstrip('%]'))
        self.assertEqual(pct(w) - pct(base), 10)
        out = w.pick(0)
        self.assertTrue(any('+2 the Host stood down' in l for l in out if l.startswith('[ROLL]')), out)
        self.assertFalse(any('advantage' in l for l in out))

    def test_a_pass_steps_her_aside_and_a_fail_starts_the_fight(self):
        seen = set()
        for s in range(40):
            w = cap(flags=['offered-ysmay'], seed=s)
            w.scene_start('ch09:s10')
            out = w.pick(0)
            ok = 'SUCCESS' in ' '.join(out)
            self.assertEqual(bool(w.fight), not ok)
            self.assertEqual('ysmay-stood-aside' in w.flags, ok)
            seen.add(ok)
        self.assertEqual(seen, {True, False})

    def test_insight_and_arcana_as_ruled(self):
        w = cap(years=[(0, 1)])
        w.scene_start('ch09:s02')
        self.assertEqual((w.reply_check(0)['Skill'], w.reply_check(0)['Dc']), ('Insight', 14))
        w.scene_start('ch09:s07')
        self.assertEqual((w.reply_check(1)['Skill'], w.reply_check(1)['Dc']), ('Arcana', 15))


class Folio(unittest.TestCase):
    def test_the_gap_question_is_asked_once(self):
        w = cap()
        w.scene_start('ch09:s07')
        self.assertEqual(len(w.replies()), 2)
        w.pick(1)
        w.go_on()
        self.assertEqual(w.scene['Id'], 'ch09:s07')
        self.assertEqual(len(w.replies()), 1)                               # only "Take the Folio" now

    def test_her_letter_is_named_properly(self):
        w = cap()
        w.scene_start('ch09:s06')
        self.assertIn("You have Ysmay's letter.", w.pick(1))

    def test_taking_it_is_free(self):
        w = cap()
        w.scene_start('ch09:s07')
        lines = len([l for l in w.journal.lines if not l['Gone']])
        life = [list(h.get('Life', [])) for h in w.party]
        out = w.pick(0)
        self.assertIn('the-loose-folio', w.items)
        self.assertEqual(w.scene['Stage'], 'after')                         # no price asked
        self.assertEqual(len([l for l in w.journal.lines if not l['Gone']]), lines)
        self.assertEqual([h.get('Life', []) for h in w.party], life)
        self.assertTrue(any('loose folio' in l for l in out))

    def test_a_use_strikes_a_life_line_the_player_picks_shown_first(self):
        w = cap()
        w.items.append('the-loose-folio')
        h = w.party[0]
        h['Life'] = ['Was born by a mill pond.', 'Learned to swim late.', 'Came to level 8.']
        w.scene = {'Id': 'ch09:s07', 'Stage': 'pick', 'Said': [], 'Hero': h['Name']}
        out = w._effects(['FOLIO-USE', 'FLAG folio-used-once'])
        self.assertTrue(w.scene.get('Choose'))
        self.assertNotIn('folio-used-once', w.flags)                         # what it buys waits until it is paid
        self.assertEqual([c['Text'] for c in w.price_choices()], h['Life'])  # the window lists the Life lines
        w.scene['Stage'] = 'choose'
        w.scene.pop('Choose')
        out = w.choose_price(1)
        self.assertIn('Learned to swim late.', out[0])
        self.assertEqual(h['Life'], ['Was born by a mill pond.', GAP, 'Came to level 8.'])
        self.assertIn('folio-used-once', w.flags)
        self.assertEqual(len(w.life_choices(h)), 2)                          # a gap cannot be paid twice

    def test_no_folio_no_use(self):
        w = cap()
        w.scene = {'Id': 'ch09:s07', 'Stage': 'pick', 'Said': []}
        w._effects(['FOLIO-USE'])
        self.assertFalse(w.scene.get('Choose'))


class Square(unittest.TestCase):
    def _count(self, late=None, seed=9):
        w = cap(seed=seed)
        f = square(w)
        if late:
            w.fight = f = fight_mod.SquareFight(w.party, f.rows, bearer=f.bearer, late=late)
        for h in w.party:                                                    # nobody falls: watch the count only
            f.tok(h['Name'])['Hp'] = f.tok(h['Name'])['Max'] = 9999
        seen, where = {}, {}
        while w.fight and f.round <= 5:
            foes = [k for k, t in f.b.tokens.items() if t['Side'] == 'foe']
            if f.round not in seen:
                seen[f.round] = len(foes)
            w.fight_do('end')
        return f, [seen[r] for r in (1, 2, 3, 4, 5)]

    def test_four_then_two_one_one_as_ruled_from_the_board(self):
        f, seen = self._count()
        self.assertIsInstance(f, fight_mod.SquareFight)
        self.assertEqual(seen, [4, 6, 7, 8, 8])                             # K19 addendum 1 (Gandor 12-14): 2,1,1
        self.assertEqual(f.stats, fight_mod.SOLDIER)

    def test_the_ruled_two_a_round_still_plays(self):
        f, seen = self._count(late=(2, 2, 2))
        self.assertEqual(seen, [4, 6, 8, 10, 10])

    def test_they_come_out_of_the_side_streets(self):
        w = cap(seed=2)
        f = square(w)
        self.assertEqual(f._street(0)[0], 0)                                 # the west edge
        self.assertEqual(f._street(1)[0], f.b.w - 1)                         # the east edge

    def test_the_oldest_lamp_cannot_be_lit(self):
        w = cap()
        f = square(w)
        self.assertIsNotNone(f.lamp)
        t = f.tok(f.current())
        f.b.move(f.current(), 2, 1) if hasattr(f.b, 'move') else t.update(X=2, Y=1)
        self.assertFalse(f.can_light())
        self.assertEqual(w.fight_do('light'), [])
        self.assertFalse(f.lamp_lit)

    def test_standing_at_the_end_of_round_six_wins(self):
        w = cap(seed=4)
        f = square(w)
        for h in w.party:
            f.tok(h['Name'])['Hp'] = f.tok(h['Name'])['Max'] = 9999
        out = []
        while w.fight:
            out += w.fight_do('end')
        self.assertEqual(f.over, 'stood')
        self.assertEqual(f.round, 6)
        self.assertTrue(any('that will do' in l for l in out))
        self.assertNotIn('square-lost', w.flags)
        self.assertEqual(w.scene['Stage'], 'after')

    def test_every_soldier_down_wins_only_after_the_last_have_come(self):
        w = cap(seed=4)
        f = square(w)
        for k in f.standing('foe'):
            f.tok(k)['Down'] = True
        f._check_end()
        self.assertIsNone(f.over)                                            # round 1: more are coming
        f.round = 4
        f._check_end()
        self.assertEqual(f.over, 'won')

    def test_everyone_down_you_wake_at_dawn_and_she_is_gone(self):
        w = cap(seed=4)
        f = square(w)
        for h in w.party:
            f.tok(h['Name'])['Hp'] = 1
        out = []
        n = 0
        while w.fight and n < 400:
            out += w.fight_do('end')
            n += 1
        self.assertEqual(f.over, 'lost')
        self.assertIn('square-lost', w.flags)
        self.assertTrue(any('gone into the door before you' in l for l in out))
        self.assertTrue(all(h['Hp'] >= 1 for h in w.party))                  # K5: down, never dead

    def test_the_dark_counts_all_fight(self):
        w = cap(seed=6)
        f = square(w)
        while w.fight:
            w.auto('fight') if f.hero_turn() else w.fight_do('end')
        self.assertGreater(f.tally.points, 0)


class Carry(unittest.TestCase):
    def test_chapter_eight_hands_on_before_the_name_is_struck(self):
        hs = party.ready_party(8)
        hs[3]['YearsGiven'] = 1
        name = hs[3]['Threads']['person'].split(',')[0]
        w8 = world.World(chapter='in07', seed=3, heroes=hs)
        w8.flags.append('rod-last=%s' % hs[3]['Name'])
        w8.journal.add('party', 'We owe %s a letter.' % name)
        w9 = w8.next_chapter()
        self.assertEqual(w9.chapter, 'ch09')
        self.assertIs(w9.journal, w8.journal)                                # the same journal, and the gap is in it
        self.assertIn('We owe %s a letter.' % GAP, [l['Text'] for l in w9.journal.lines])
        self.assertEqual(w9.flags_value('struck-hero'), hs[3]['Name'])
        self.assertEqual(sum(1 for t in hs[3]['Life'] if t.startswith('Woke at Coldbrook')), 1)

    def test_a_save_loaded_into_chapter_nine_is_not_struck_twice(self):
        w = cap(years=[(0, 1)])
        again = world.World(chapter='ch09', seed=1, heroes=w.party)          # what load() does before it puts the save back
        self.assertEqual(sum(1 for t in w.party[0]['Life'] if t.startswith('Woke at Coldbrook')), 1)
        self.assertNotIn('struck-oswin', again.flags)


class Whole(unittest.TestCase):
    def test_the_chapter_plays_to_its_end_and_carries(self):
        w = cap(flags=['ysmay-stood', 'weighed-ysmay', 'host-stood-down'], years=[(1, 2)], seed=11)
        out = walk(w, ['Say everything else', 'carried her bill', 'workshop first', "Aldwin's place", 'Keep it', 'Take the Folio',
                       'We weighed you', 'You could have asked', 'Stand and light', 'Let her sleep', 'The sixth door'])
        text = ' '.join(out)
        self.assertTrue(w.over)
        self.assertIn('END OF CHAPTER 9', text)
        for fl in ('struck-years', 'knows-the-workshop', 'found-the-folio-first', 'offered-ysmay', 'ysmay-sleeps'):
            self.assertIn(fl, w.flags)
        self.assertIn('the-loose-folio', w.items)
        self.assertIn('ysmays-letter', w.items)
        self.assertTrue(all(h['Level'] == 9 for h in w.party))

    def test_the_view_names_the_square(self):
        with open(os.path.join(HERE, 'view', 'play.py'), encoding='utf-8') as h:
            src = h.read()
        self.assertIn('THE SQUARE OF THE OLDEST LAMP   round %d of %d', src)


class ThreadWindow(unittest.TestCase):
    """NL-107: when a relic asks for a THREAD, the price window lists that hero's threads (it listed the party's memories)."""
    def test_the_window_lists_what_the_click_pays(self):
        w = cap()
        h = w.party[0]
        w.scene = {'Id': 'ch09:s07', 'Stage': 'pick', 'Said': [], 'Hero': h['Name']}
        w._effects(['BURN-THREAD'])
        self.assertEqual(w.scene.get('ChooseThread'), h['Name'])
        self.assertEqual(w.price_choices(), w.thread_choices(h))
        self.assertTrue(all(c['Kind'] == 'thread' and c['Who'] == h['Name'] for c in w.price_choices()))


if __name__ == '__main__':
    unittest.main()
