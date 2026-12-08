"""lifebot.py - a bot that plays like a person with a life (owner, approved 15:08: a player-like balance bot). It
runs the campaign like Bot, and between jobs it lives: banks its savings, buys things for its place, moves up,
lives better when it can, hires crew, takes a day of work when there is no job, has a small flutter, and answers
the billing day's Fate card. Its numbers are the balance report for Gandor (see main())."""
from bot import Bot
from splithorizon import console, economy, life, crew


class LifeBot(Bot):
    def live(self):
        game = self.game
        state, content = game['State'], game['Content']
        if game['Run'] is not None or state['Pending'] or state['PendingEvent']:
            return
        credits = int(state['Credits'])
        econ = economy.ensure(state)
        if econ.get('Paydata'):
            self.say('fence all')
        if econ['Home'] == 'capsule' and credits > 1800:
            self.say('move walkup')
        elif econ['Home'] == 'walkup' and credits > 4000 and int(state['Act']) >= 3:
            self.say('move loft')
        credits = int(state['Credits'])
        if credits > 2500 and econ['Life'] != 'good':
            self.say('live good')
        elif credits < 300 and econ['Life'] != 'cheap':
            self.say('live cheap')
        elif 300 <= credits <= 2500 and econ['Life'] != 'decent':
            self.say('live decent')
        for good in sorted(economy.goods_catalog(content), key=lambda g: int(g['Price'])):
            if good['Kind'] != 'consumable' and good['Id'] not in econ['Goods'] and economy._room(state, content, good) \
                    and int(state['Credits']) - economy.good_price(state, content, good) > 1200:
                self.say('buy %s' % good['Id'])
                break
        for member in crew.candidates(state, content):
            if int(state['Credits']) > 1500 and len(crew.ensure(state)['Roster']) + 1 < economy.beds(content, state):
                self.say('hire %s' % member['Id'])
                break
        for good_id in life.broken(state):
            if int(state['Credits']) > 800:
                self.say('repair %s' % good_id)
        if int(state['Day']) % 5 == 0 and int(state['Credits']) > 800:
            self.say('bet 50 dice')
        if int(state['Credits']) > 3000:
            self.say('deposit %d' % (int(state['Credits']) - 1500))
        if int(state['Credits']) < 300 and int(life.ensure(state, content)['Bank']) > 0:
            self.say('withdraw %d' % min(int(life.ensure(state, content)['Bank']), 800))


def play(seed, days=200):
    game, _ = console.start('life%d' % seed, seed)
    bot = LifeBot(game, choose=lambda scene_id, count: 1)
    track = []

    def each(b):
        b.answer_pending()
        b.live()
        s = b.game['State']
        track.append((int(s['Day']), int(s['Credits']), int(life.ensure(s, b.game['Content'])['Bank']), economy.satisfaction(s, b.game['Content'])))
    loops = bot.campaign(days=days, each_day=each)
    return game, loops, track


def main():
    for seed in (1, 2, 3, 4, 5, 6):
        game, loops, track = play(seed)
        s, c = game['State'], game['Content']
        sat = [t[3] for t in track]
        print('seed %d: ended=%s day %d level %d | cash %d bank %d debt %d | satisfaction avg %d max %d | home %s goods %d crew %d | won-city %s | rival wealth %d'
              % (seed, 'ending' in s['Flags'], s['Day'], s['Level'], s['Credits'], life.ensure(s, c)['Bank'], s['Debt'], sum(sat) // max(1, len(sat)), max(sat or [0]),
                 economy.ensure(s)['Home'], len(economy.ensure(s)['Goods']), len(crew.ensure(s)['Roster']), life.ensure(s, c)['Won'], life.ensure(s, c)['Rival']['Wealth']))


if __name__ == '__main__':
    main()
