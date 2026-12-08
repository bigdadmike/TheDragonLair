"""The economy pass (owner 2026-11-25: money has to matter; Jones in the Fast Lane and the Game of Life; loan sharks,
goons, a gambling den, a pawnshop, satisfaction, and a voice for every fixture NPC)."""
import unittest

from bot import Bot
from splithorizon import console, economy, rng, underworld, world
from test_crew import board_game


def to_billing(game):
    """Moves the game to the day before the next billing day, then rests into it. Returns the rest's lines."""
    state = game['State']
    Bot(game).answer_pending()                     # last week's Fate card first
    state['Day'] = (int(state['Day']) // 7 + 1) * 7 - 1
    return console.command(game, 'rest')


class LoanTests(unittest.TestCase):
    def test_marrow_takes_the_deck_payment_on_billing_day(self):
        game, _ = console.start('Payer', 3)
        Bot(game).answer_pending()
        loan = game['State']['Econ']['Loan']
        self.assertEqual((loan['Owed'], loan['Weekly']), (1200, 150), 'canon: the deck was Marrow\'s, 1,200')
        game['State']['Credits'] = 2000
        lines = to_billing(game)
        self.assertEqual(loan['Owed'], 1050)
        self.assertTrue(any(l.startswith('MARROW>') for l in lines), lines)

    def test_a_missed_payment_goes_on_the_debt_and_hardcore_strips_the_deck(self):
        game, _ = console.start('Late', 3)
        Bot(game).answer_pending()
        state = game['State']
        state['Deck']['Owned'].append('brk-2')
        for week in range(3):
            state['Credits'] = 0
            to_billing(game)
        self.assertGreater(int(state['Debt']), 0)
        self.assertIn('brk-2', state['Deck']['Owned'], 'normal mode never strips the deck')
        game2, _ = console.start('Harsh', 3)
        Bot(game2).answer_pending()
        state2 = game2['State']
        console.command(game2, 'hardcore on')
        state2['Deck']['Owned'].append('brk-2')
        for week in range(3):
            state2['Credits'] = 0
            lines = to_billing(game2)
        self.assertNotIn('brk-2', state2['Deck']['Owned'])
        self.assertEqual(state2['Econ']['Loan']['Owed'], 0)
        self.assertTrue(any('collector' in l for l in lines))


class FenceTests(unittest.TestCase):
    def test_data_goes_in_the_bag_and_loses_value(self):
        game = board_game(act=2)
        state, content = game['State'], game['Content']
        economy.bag(state, content, {'Faction': 'corvid', 'Name': 'Test'}, 200)
        lot = state['Econ']['Paydata'][0]
        today = economy.price(state, content, lot)
        state['Day'] += 5
        later = economy.price(state, content, lot)
        mood_ratio = economy.mood(state, content, 'corvid')
        self.assertTrue(today > 0 and later > 0)
        self.assertLess(later * 100 // mood_ratio, today * 100 // economy.mood(state, content, 'corvid') + 1 or 1)
        before = state['Credits']
        console.command(game, 'fence all')
        self.assertGreater(state['Credits'], before)
        self.assertEqual(state['Econ']['Paydata'], [])

    def test_a_fixer_gets_a_better_cut(self):
        game = board_game(act=2)
        state, content = game['State'], game['Content']
        lot = {'Faction': 'corvid', 'Value': 1000, 'Day': state['Day'], 'From': 'x'}
        plain = economy.price(state, content, lot)
        console.command(game, 'hire odile')
        self.assertGreater(economy.price(state, content, lot), plain)


class CleanAndSatisfactionTests(unittest.TestCase):
    def test_clean_bonus_and_dirty_docking(self):
        game = board_game()
        state, content = game['State'], game['Content']
        self.assertEqual(economy.clean_adjust(state, content, 1000, 0)[0], 150)
        self.assertEqual(economy.clean_adjust(state, content, 1000, 3)[0], 0)
        self.assertEqual(economy.clean_adjust(state, content, 1000, 9)[0], -150)

    def test_goods_lift_satisfaction_and_satisfaction_pays(self):
        game = board_game()
        state, content = game['State'], game['Content']
        state['Credits'] = 20000
        self.assertEqual(economy.performance(state, content), (0, 0))
        self.assertTrue(console.command(game, 'buy aquarium')[0].startswith('! no room'), 'a fish needs a loft')
        console.command(game, 'move loft')
        console.command(game, 'live good')
        for good in ('aquarium', 'desk', 'vinyl', 'suit', 'mattress'):
            console.command(game, 'buy %s' % good)
        self.assertGreaterEqual(economy.target(state, content), 80)
        for _ in range(6):
            to_billing(game)
        self.assertGreaterEqual(economy.satisfaction(state, content), 75)
        pay, trace = economy.performance(state, content)
        self.assertGreater(pay, 0)
        self.assertGreater(trace, 0)
        self.assertEqual(economy.perform_pay(state, content, 1000), 1000 + 10 * pay)

    def test_a_spa_night_is_used_at_once(self):
        game = board_game()
        state, content = game['State'], game['Content']
        before = economy.satisfaction(state, content)
        console.command(game, 'buy spa')
        self.assertEqual(economy.satisfaction(state, content), before + 20)
        self.assertNotIn('g-spa', state['Econ']['Goods'])


class SharkTests(unittest.TestCase):
    def test_borrow_interest_and_the_goons(self):
        game = board_game(act=1)
        state, content = game['State'], game['Content']
        state['Credits'] = 0
        lines = console.command(game, 'borrow 500')
        self.assertTrue(lines[0].startswith('ROOK>'), lines)
        self.assertEqual((state['Credits'], state['Econ']['Shark']['Owed']), (500, 500))
        self.assertTrue(console.command(game, 'borrow 5000')[0].startswith('ROOK>'), 'over the limit: Rook says no')
        humanity = state['Humanity']
        to_billing(game)                                   # borrowed this week: no miss yet, interest only
        self.assertEqual(state['Econ']['Shark']['Owed'], 550)
        lines = to_billing(game)                           # nothing paid: the first visit
        self.assertTrue(any(l.startswith('GOON>') for l in lines), lines)
        self.assertEqual(state['Econ']['Shark']['Missed'], 1)
        Bot(game).answer_pending()                   # the billing day's Fate card
        state['Credits'] = 100
        console.command(game, 'pay rook 100')
        self.assertEqual(state['Econ']['Shark']['Missed'], 0)

    def test_a_gun_on_the_crew_turns_the_goons_away(self):
        game = board_game(act=3)
        state = game['State']
        console.command(game, 'hire brask')
        console.command(game, 'borrow 300')
        to_billing(game)
        state['Credits'] = 0
        lines = to_billing(game)
        self.assertTrue(any('Brask stood in the doorway' in l for l in lines), lines)


class DenTests(unittest.TestCase):
    def test_bets_are_a_hash_not_the_dice(self):
        game = board_game(act=2)
        state = game['State']
        before = rng.state()
        results = [[l for l in console.command(game, 'bet 50 dice') if not l.startswith('[ROLL]')][0] for _ in range(20)]
        self.assertEqual(rng.state(), before, 'no draws from the random stream')
        self.assertTrue(any(r.startswith('COIN>') for r in results))
        self.assertEqual(state['Econ']['Ledger']['bets'], 20)
        self.assertTrue(console.command(game, 'bet 99999 wheel')[0].startswith('COIN>'), 'the house limit')
        twin = board_game(act=2)
        self.assertEqual([[l for l in console.command(twin, 'bet 50 dice') if not l.startswith('[ROLL]')][0] for _ in range(20)], results, 'same seed, same night')


class PawnTests(unittest.TestCase):
    def test_sell_pawn_redeem_and_forfeit(self):
        game = board_game(act=2)
        state = game['State']
        console.command(game, 'buy coffee machine')
        console.command(game, 'buy jacket')
        credits = state['Credits']
        console.command(game, 'sell coffee machine')
        self.assertEqual(state['Credits'], credits + 120 * 35 // 100)
        console.command(game, 'pawn jacket')
        self.assertNotIn('g-jacket', state['Econ']['Goods'])
        console.command(game, 'redeem rainproof jacket')
        self.assertIn('g-jacket', state['Econ']['Goods'])
        console.command(game, 'pawn jacket')
        state['Day'] += 15
        lines = world.new_day(state, game['Content'])
        self.assertTrue(any('ran out' in l for l in lines))
        self.assertIn('Rainproof jacket', [t[2] for t in underworld.shelf(state, game['Content'])])

    def test_second_hand_programs_come_stale(self):
        game = board_game(act=2)
        state, content = game['State'], game['Content']
        state['Deck']['Owned'].append('brk-2')
        console.command(game, 'sell brk-2')
        self.assertNotIn('brk-2', state['Deck']['Owned'])
        name = next(p['Name'] for p in content['Programs'] if p['Id'] == 'brk-2')
        console.command(game, 'secondhand %s' % name.lower())
        self.assertIn('brk-2', state['Deck']['Owned'])
        program = next(p for p in content['Programs'] if p['Id'] == 'brk-2')
        self.assertTrue(economy.stale(state, content, program))
        console.command(game, 'patch brk-2')
        self.assertFalse(economy.stale(state, content, program))


class ProfileAndVoiceTests(unittest.TestCase):
    def test_how_you_handle_money_changes_how_the_city_sees_you(self):
        game = board_game(act=2)
        state, content = game['State'], game['Content']
        self.assertEqual(underworld.known_as(state, content), '')
        for _ in range(12):
            console.command(game, 'bet 10 dice')
        self.assertTrue(underworld.has(state, content, 'gambler'))
        self.assertTrue(economy.fate_condition(state, content, 'money:gambler'))
        self.assertIn('the city knows you as a gambler', console.command(game, 'sheet'))
        line = underworld.say(state, content, 'dealer', 'greet')
        self.assertTrue(line.startswith('COIN>'))
        pool = next(n for n in content['Npcs'] if n['Id'] == 'dealer')['Lines']['greet_gambler']
        self.assertIn(line[len('COIN> '):], pool, 'a gambler hears the gambler lines')

    def test_every_npc_has_a_persona_and_lines(self):
        game = board_game()
        for record in game['Content']['Npcs']:
            self.assertTrue(record['Persona'] and record['Role'], record['Id'])
            self.assertTrue(all(record['Lines'][k] for k in record['Lines']), record['Id'])

    def test_every_fate_condition_is_one_the_engine_reads(self):
        game = board_game()
        state, content = game['State'], game['Content']
        for card in economy.data(content)['Fate']:
            cond = card['Cond']
            self.assertTrue(cond == '' or cond.split(':')[0] in ('flag', 'hired', 'money') or cond.split('>=')[0] in ('heat', 'credits', 'act'), cond)
            economy.fate_condition(state, content, cond)


class WeekTests(unittest.TestCase):
    def test_billing_day_brings_a_fate_card(self):
        game = board_game()
        state = game['State']
        to_billing(game)
        lines = console.command(game, 'board')
        self.assertTrue(state['PendingEvent'].startswith('fate-'), lines)
        Bot(game).answer_pending()
        self.assertEqual(state['PendingEvent'], '')

    def test_a_tier_three_job_takes_longer(self):
        game = board_game(act=3)
        content = game['Content']
        self.assertEqual([economy.prep_days(content, {'Tier': t}) for t in (1, 2, 3)], [0, 1, 2])

    def test_work_is_a_safe_day(self):
        game = board_game(act=2)
        state = game['State']
        credits, day, heat = state['Credits'], state['Day'], state['Heat']
        console.command(game, 'work')
        self.assertEqual((state['Day'], state['Heat']), (day + 1, heat))
        self.assertGreaterEqual(state['Credits'], credits)


if __name__ == '__main__':
    unittest.main()


class CityNumbersTests(unittest.TestCase):
    """Owner 2026-11-25 14:36: flavourful lotteries on the city's numbers, a mini prediction market, a phone."""
    def test_the_city_counts_what_you_do(self):
        from splithorizon import city
        game = board_game(act=2)
        state, content = game['State'], game['Content']
        before = city.day_count(state, content, 'breakins', state['Day'])
        city.note(state, 'runs', 3)
        self.assertEqual(city.day_count(state, content, 'breakins', state['Day']), before + 3)

    def test_a_numbers_ticket_settles_and_texts_you(self):
        from splithorizon import city, phone
        game = board_game(act=2)
        state, content = game['State'], game['Content']
        lines = console.command(game, 'numbers 50 breakins over')
        self.assertTrue(lines[0].startswith('TALLY>'), lines)
        self.assertEqual(len(state['Econ']['Numbers']), 1)
        console.command(game, 'rest')
        self.assertEqual(state['Econ']['Numbers'], [], 'settled when the day was done')
        self.assertTrue(any(m['From'] == 'Mother Tally' for m in state['Phone']))

    def test_callit_contracts_price_and_settle(self):
        from splithorizon import city
        game = board_game(act=2)
        state, content = game['State'], game['Content']
        listed = city.contracts(state, content)
        self.assertTrue(listed)
        price = city.price(state, content, listed[0])
        self.assertTrue(1 <= price <= 99)
        credits = state['Credits']
        console.command(game, 'callit 1 yes 10')
        self.assertEqual(state['Credits'], credits - 10 * price)
        self.assertTrue(console.command(game, 'callit 1 yes 50')[0].startswith('!'), 'a cap a side')
        for _ in range(8):
            Bot(game).answer_pending()
            console.command(game, 'rest')
        self.assertEqual(state['Econ']['Callit']['Holdings'], [], 'settled on billing day')
        self.assertTrue(any(m['From'] == 'CALLIT' for m in state['Phone']))

    def test_the_finance_summary(self):
        from splithorizon import finance
        game = board_game(act=2)
        console.command(game, 'borrow 300')
        console.command(game, 'numbers 20 snuffouts under')
        lines = console.command(game, 'finance')
        self.assertTrue(lines[0].startswith('MONEY. Net worth'))
        self.assertTrue(any('Rook' in l for l in lines))
        self.assertTrue(any('Numbers: 20 on snuffouts under' in l for l in lines))

    def test_things_you_own_do_something_on_a_day_of_rest(self):
        game = board_game(act=2)
        state = game['State']
        console.command(game, 'move walkup')
        console.command(game, 'buy guitar')
        state['Humanity'] = 50
        lines = console.command(game, 'rest')
        self.assertGreaterEqual(state['Humanity'], 53, 'rest +1, the walk-up +1, the guitar +1')
        self.assertTrue(any(l.startswith('At home:') for l in lines), lines)


class StudioTests(unittest.TestCase):
    """Owner 2026-11-25 14:43: craft your own programs and apps, sell them on the Grid, faction commissions."""
    def build(self, game, start, choices=('power', 'solid', 'polish')):
        lines = console.command(game, start)
        for choice in choices:
            Bot(game).answer_pending()
            lines += console.command(game, 'develop %s' % choice)
        return lines

    def test_a_program_of_your_own_loads_and_sells(self):
        game = board_game(act=2)
        state = game['State']
        day = state['Day']
        lines = self.build(game, 'craft program breaker phantom')
        self.assertTrue(any(l.startswith('RELEASED:') for l in lines), lines)
        mine = state['Studio']['Programs'][0]
        self.assertEqual((mine['Category'], mine['Protocol']), ('Breaker', 'phantom'))
        self.assertIn(mine['Id'], state['Deck']['Owned'])
        self.assertGreaterEqual(state['Day'], day + 3, 'three days of work')
        console.command(game, 'load %s' % mine['Id'])
        self.assertIn(mine['Id'], state['Deck']['Loaded'])
        credits = state['Credits']
        for _ in range(8):
            Bot(game).answer_pending()
            console.command(game, 'rest')
        self.assertGreater(state['Studio']['Released'][0]['Sold'], 0)

    def test_an_app_sells_and_never_loads(self):
        game = board_game(act=2)
        state = game['State']
        self.build(game, 'craft app games', ('quiet', 'clean', 'polish'))
        self.assertEqual(state['Studio']['Programs'], [])
        self.assertEqual(state['Studio']['Released'][0]['Kind'], 'app')

    def test_a_commission_goes_to_the_faction(self):
        from splithorizon import studio
        game = board_game(act=2)
        state = game['State']
        offer = studio.commissions(state, game['Content'])[0]
        before, credits = state['Standing'][offer['Faction']], state['Credits']
        lines = self.build(game, 'craft for 1')
        self.assertTrue(any('It is theirs now' in l for l in lines), lines)
        self.assertGreater(state['Standing'][offer['Faction']], before)
        self.assertEqual(state['Studio']['Released'], [], 'not yours to sell')
        self.assertEqual(state['Studio']['Programs'], [], 'not yours to load')

    def test_bugs_cost_reviews(self):
        from splithorizon import studio
        game = board_game(act=2)
        state, content = game['State'], game['Content']
        good = {'Points': 15, 'Bugs': 0, 'Axes': {'polish': 5}}
        bad = {'Points': 15, 'Bugs': 5, 'Axes': {}}
        self.assertGreater(studio.score(state, content, good), studio.score(state, content, bad))


class FlatTests(unittest.TestCase):
    """Owner 2026-11-25 14:47: your team uses the flat."""
    def test_the_crew_like_your_place_or_grumble_about_it(self):
        from splithorizon import crew
        game = board_game(act=3)
        state = game['State']
        console.command(game, 'hire brask')
        before = crew.condition(state, 'brask')['Loyalty']
        lines = to_billing(game)
        self.assertEqual(crew.condition(state, 'brask')['Loyalty'], before - 1, 'a capsule: no room')
        self.assertTrue(any('not enough beds' in l for l in lines), lines)
        Bot(game).answer_pending()                       # the billing day's Fate card
        console.command(game, 'move walkup')
        console.command(game, 'buy heavy bag')
        before = crew.condition(state, 'brask')['Loyalty']
        lines = to_billing(game)
        self.assertEqual(crew.condition(state, 'brask')['Loyalty'], before + 1)
        self.assertTrue(any('heavy bag' in l for l in lines), lines)


class TeamCostTests(unittest.TestCase):
    """Owner 2026-11-25 14:52: costs go up with a team; food; you need a bigger flat."""
    def test_a_team_eats_and_needs_beds(self):
        game = board_game(act=3)
        state, content = game['State'], game['Content']
        alone = economy.weekly_out(content, state)
        console.command(game, 'hire brask')
        console.command(game, 'hire odile')
        self.assertEqual(economy.weekly_out(content, state), alone + 2 * 45 * 115 // 100 + 2 * 15, 'two eat (15% spoils without a fridge), and the rig grows')
        self.assertFalse(economy.flat_room(state, content), 'a capsule sleeps one')
        console.command(game, 'move walkup')
        self.assertTrue(economy.flat_room(state, content), 'a walk-up sleeps three')


class ExchangeTests(unittest.TestCase):
    """Owner 2026-11-25 14:52: a stock market like Bulls and Bears: 25 companies with bios, an index, events."""
    def test_twenty_five_companies_an_index_and_bios(self):
        from splithorizon import exchange
        game = board_game(act=2)
        state, content = game['State'], game['Content']
        self.assertEqual(len(exchange.companies(content)), 25)
        self.assertTrue(all(c['Bio'] for c in exchange.companies(content)))
        lines = console.command(game, 'market')
        self.assertTrue(lines[0].startswith('Meridian 25: '), lines[0])
        self.assertTrue(console.command(game, 'stock NDL')[0].startswith('NDL  Neon Noodle Co'))

    def test_buy_sell_and_what_you_paid(self):
        from splithorizon import exchange
        game = board_game(act=2)
        state, content = game['State'], game['Content']
        credits = state['Credits']
        each = exchange.price(state, content, 'FRY')
        console.command(game, 'trade buy FRY 10')
        self.assertEqual(state['Credits'], credits - each * 10 - each * 10 * 3 // 100, 'StreetTick takes 3%')
        self.assertEqual(exchange.held(state, content, 'FRY'), 10)
        self.assertTrue(console.command(game, 'portfolio')[0].startswith('PORTFOLIO: worth'))
        console.command(game, 'trade sell FRY 10')
        self.assertEqual(exchange.held(state, content, 'FRY'), 0)

    def test_prices_move_by_day_and_news_never_draws_dice(self):
        from splithorizon import exchange
        game = board_game(act=2)
        state, content = game['State'], game['Content']
        before = dict(exchange.ensure(state, content)['Prices'])
        draws = rng.state()
        for _ in range(10):
            exchange.day(state, content)
            state['Day'] += 1
        self.assertEqual(rng.state(), draws)
        self.assertNotEqual(before, exchange.ensure(state, content)['Prices'])
        self.assertTrue(all(v >= 1 for v in exchange.ensure(state, content)['Prices'].values()))


class TeamLifeTests(unittest.TestCase):
    """Owner 2026-11-25 14:57: the crew get sick, win the lottery, die, get fired, and text you."""
    def test_fire_and_the_others_notice(self):
        from splithorizon import crew
        game = board_game(act=3)
        state = game['State']
        console.command(game, 'hire brask')
        console.command(game, 'hire odile')
        before = crew.condition(state, 'odile')['Loyalty']
        lines = console.command(game, 'fire brask')
        self.assertNotIn('brask', crew.ensure(state)['Roster'])
        self.assertEqual(crew.condition(state, 'odile')['Loyalty'], before - 1)
        self.assertIn('brask', [c['Id'] for c in crew.data(game['Content'])['Members']] )
        self.assertNotIn('brask', [c['Id'] for c in crew.candidates(state, game['Content'])], 'fired is gone for good')

    def test_a_crew_life_over_weeks_texts_and_sickness(self):
        from splithorizon import crew, teamlife
        game = board_game(act=3)
        state, content = game['State'], game['Content']
        console.command(game, 'hire brask')
        console.command(game, 'hire odile')
        seen = []
        for _ in range(60):
            state['Day'] += 1
            seen += teamlife.day(state, content)
            if not crew.ensure(state)['Roster']:
                break
        texts = [m for m in state.get('Phone', []) if m['From'] in ('Brask', 'Odile')]
        self.assertTrue(texts or seen, 'sixty days and the crew never once made itself felt')

    def test_a_bad_run_can_cost_a_life(self):
        from splithorizon import crew, teamlife
        game = board_game(act=3)
        state, content = game['State'], game['Content']
        console.command(game, 'hire brask')
        lost = 0
        for n in range(60):
            if 'brask' not in crew.ensure(state)['Roster']:
                break
            lost += len([l for l in teamlife.casualties(state, content, {'Crew': [{'Id': 'brask'}], 'Status': 'traced'}, 'job %d' % n) if not l.startswith('[ROLL]')])
        self.assertEqual(lost, 1)
        self.assertIn('brask-dead', state['Flags'])


class PulseTests(unittest.TestCase):
    """Owner 2026-11-25 14:55: the world keeps moving; texts bring news and offers; the day has hours."""
    def test_a_week_of_texts_and_an_offer_taken(self):
        from splithorizon import pulse
        game = board_game(act=2)
        state, content = game['State'], game['Content']
        for _ in range(7):
            Bot(game).answer_pending()
            console.command(game, 'rest')
        self.assertGreaterEqual(len(state['Phone']), 7)
        found = pulse.offers_open(state, content)
        if not found:
            for _ in range(5):
                Bot(game).answer_pending()
                console.command(game, 'rest')
                found = pulse.offers_open(state, content)
                if found:
                    break
        self.assertTrue(found, 'no offer in twelve days')
        offer, record = found[0]
        Bot(game).answer_pending()
        lines = console.command(game, 'reply %d yes' % offer['N'])
        self.assertTrue(lines[0].startswith('You take'), lines)
        self.assertEqual(pulse.offers_open(state, content), [])

    def test_errands_take_hours_and_midnight_turns_the_day(self):
        from splithorizon import pulse
        game = board_game(act=2)
        state = game['State']
        state['Hour'] = 22
        day = state['Day']
        console.command(game, 'bar')
        self.assertEqual(pulse.hour(state), 23)
        lines = console.command(game, 'bar')
        self.assertEqual(state['Day'], day + 1)
        self.assertTrue(any('past midnight' in l for l in lines))
        self.assertEqual(pulse.hour(state), 8)


class NewsTests(unittest.TestCase):
    """Owner 2026-11-25 15:03: Meridian's papers pick up your jobs, the markets, the underground, new tech."""
    def test_a_week_of_papers(self):
        from splithorizon import news
        game = board_game(act=2)
        state, content = game['State'], game['Content']
        bot = Bot(game)
        for _ in range(3):
            bot.answer_pending()
            bot.say(str(bot.pick_job() or 'rest'))
            if game['Run'] is not None:
                bot.say('jackout')
        for _ in range(7):
            bot.answer_pending()
            console.command(game, 'rest')
        outlets = {s['Outlet'] for s in news.stories(state)}
        self.assertTrue({'byte', 'underground', 'journal'} <= outlets, outlets)
        bot.answer_pending()
        lines = console.command(game, 'news byte')
        self.assertTrue(lines[0].startswith('MERIDIAN BYTE'), lines)

    def test_your_breach_makes_the_paper(self):
        from splithorizon import news
        game = board_game(act=2)
        state, content = game['State'], game['Content']
        news.job(state, content, {'Name': 'Test Office', 'Faction': 'corvid', 'Tier': 2, 'Brief': 'Copy the claims file.'}, {'Status': 'jackedout', 'Success': True, 'Alarm': 2})
        self.assertIn('TEST OFFICE', news.stories(state)[-1]['Head'].upper())


class JonesTests(unittest.TestCase):
    """Owner 2026-11-25 15:05-15:08 (approved all): goals and a rival, a bank and muggings, school, careers and
    clothes, breakdowns, travel time, weekends."""
    def test_goals_and_the_rival_race(self):
        from splithorizon import life
        game = board_game(act=2)
        state, content = game['State'], game['Content']
        lines = console.command(game, 'goals 2000 20 3 10')
        self.assertTrue(lines[0].startswith('Your goals:'))
        before = dict(life.ensure(state, content)['Rival'])
        for _ in range(2):
            to_billing(game)
        self.assertGreater(life.ensure(state, content)['Rival']['Wealth'], before['Wealth'])
        state['Rep']['Street'] = 50
        state['Credits'] = 9000
        Bot(game).answer_pending()
        lines = to_billing(game)
        self.assertTrue(life.ensure(state, content)['Won'] or 'won-city' in state['Flags'], lines)

    def test_the_bank_is_safe_and_cash_crossing_the_city_is_not(self):
        from splithorizon import life
        game = board_game(act=2)
        state, content = game['State'], game['Content']
        console.command(game, 'deposit 4000')
        self.assertEqual(life.ensure(state, content)['Bank'], 4000)
        console.command(game, 'withdraw 1000')
        self.assertEqual(state['Credits'], 2000)
        mugged = 0
        for _ in range(60):
            state['Credits'] = 3000
            life.ensure(state, content)['Out'] = True
            state['Day'] += 1
            mugged += len(life.night(state, content))
        self.assertGreater(mugged, 0)
        self.assertEqual(life.ensure(state, content)['Bank'], 3000, 'the bank is never mugged')

    def test_school_gives_a_skill_and_a_degree_and_careers_need_it(self):
        from splithorizon import journal, life
        game = board_game(act=2)
        state, content = game['State'], game['Content']
        before = journal.skill_rank(state, 'intrusion')
        day = state['Day']
        console.command(game, 'enroll net-arch')
        self.assertEqual(journal.skill_rank(state, 'intrusion'), before + 1)
        self.assertIn('net-cert', life.ensure(state, content)['Degrees'])
        self.assertGreaterEqual(state['Day'], day + 2)
        for _ in range(6):
            Bot(game).answer_pending()
            console.command(game, 'work')
        self.assertEqual(life.ensure(state, content)['Career']['Rung'], 1, 'lead tech after five shifts')
        console.command(game, 'clothes smart')
        for _ in range(7):
            Bot(game).answer_pending()
            console.command(game, 'work')
        self.assertEqual(life.ensure(state, content)['Career']['Rung'], 2, 'the Grid wants the certificate and smart clothes')

    def test_things_break_and_get_repaired(self):
        from splithorizon import life
        game = board_game(act=2)
        state, content = game['State'], game['Content']
        console.command(game, 'buy coffee machine')
        broke = False
        for _ in range(40):
            to_billing(game)
            if 'g-coffee' in life.broken(state):
                broke = True
                break
        self.assertTrue(broke, 'forty weeks and the coffee machine never broke')
        Bot(game).answer_pending()
        state['Credits'] = 1000
        console.command(game, 'repair g-coffee')
        self.assertNotIn('g-coffee', life.broken(state))

    def test_travel_adds_hours(self):
        from splithorizon import pulse
        game = board_game(act=2)
        state = game['State']
        state['Hour'] = 10
        console.command(game, 'pawn')                     # the pawnshop is on the Washline; the capsule is on Neon Row
        self.assertEqual(pulse.hour(state), 12)


class NewModuleTests(unittest.TestCase):
    """Owner 2026-11-25 15:24: four more modules, and every module asks for a level."""
    def test_every_module_has_a_level_and_the_four_new_ones_load(self):
        game = board_game(act=3)
        content = game['Content']
        self.assertTrue(all(int(m.get('MinLevel', 0)) >= 1 for m in content['Modules']))
        prefixes = {m['Prefix']: int(m['MinLevel']) for m in content['Modules']}
        self.assertEqual({p: prefixes.get(p) for p in ('kes', 'crk', 'rok', 'tly')}, {'kes': 2, 'crk': 3, 'rok': 4, 'tly': 5})

    def test_each_new_module_plays_to_its_end(self):
        from splithorizon import jobs
        for prefix in ('kes', 'crk', 'rok', 'tly'):
            game = board_game(act=3)
            state = game['State']
            state['Level'] = 6
            state['Implants'] = list(state['Implants']) + ['imp-jack']
            self.assertTrue(console.command(game, 'start %s' % prefix)[0].startswith('Side-campaign started'), prefix)
            bot = Bot(game)
            for _ in range(40):
                bot.answer_pending()
                if prefix in state['ModulesDone']:
                    break
                number = next((n for n, j in enumerate(jobs.board(game), 1) if str(j.get('Encounter', '')).startswith(prefix)), 0)
                if number:
                    bot.run_job(number)
                else:
                    console.command(game, 'rest')
            self.assertIn(prefix, state['ModulesDone'], prefix)

    def test_a_low_level_runner_is_told_the_level(self):
        game = board_game(act=3)
        game['State']['Level'] = 1
        self.assertEqual(console.command(game, 'start tly')[0], "Tally's Last Count is for runners of level 5 and up. You are level 1.")


class LifeBotTests(unittest.TestCase):
    """The player-like balance bot (owner, approved 15:08): a runner who lives still reaches an ending and does not
    drown in debt. lifebot.py main() prints the full balance report."""
    def test_a_runner_with_a_life_still_finishes(self):
        import lifebot
        for seed in (1, 5):
            game, loops, track = lifebot.play(seed)
            self.assertIn('ending', game['State']['Flags'], seed)
            self.assertLess(int(game['State']['Debt']), 3000, seed)
            self.assertTrue(any(t[3] >= 50 for t in track), 'a life worth living, some of the time')
