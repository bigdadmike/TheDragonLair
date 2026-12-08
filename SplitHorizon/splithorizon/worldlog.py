"""The world log: one record per thing the world did on a day, and the world's turn that writes them.

A record (plain values, so a save keeps it): Id (counts up for ever), Day, Kind, Actor, Target, Value, Template,
Ticks, Dir, Draw.
  Kind      rival_win | rival_fail | rival_jailed | market | city
  Template  the index of the line in data/feed.json under the record's kind; -1 = no news line
  Draw      how many draws the day's stream had used when the record was written
The news feed is fiction told from these records (feed_line). The record is the fact. The newest 600 are kept.

The world's turn runs on the day's own random stream (rng.day_seed), so it never moves the main sequence, and
day 40 is the same day 40 whatever the player did before it.
"""
from . import rng

KEEP = 600
FEED_KEEP = 12
FEED_KINDS = ('rival_win', 'rival_fail', 'market', 'city')


def add_record(state, kind, actor='', target='', value=0, template=-1, ticks=0, direction=''):
    state['WorldSeq'] = int(state['WorldSeq']) + 1
    record = {'Id': state['WorldSeq'], 'Day': int(state['Day']), 'Kind': kind, 'Actor': actor, 'Target': target, 'Value': int(value),
              'Template': int(template), 'Ticks': int(ticks), 'Dir': direction, 'Draw': rng.state()['Draws']}
    log = state['WorldLog']
    log.append(record)
    if len(log) > KEEP:
        del log[:len(log) - KEEP]
    return record


def feed_line(record, feed):
    """The news line for one record, or '' when the record makes no news. Same record, same line, always."""
    if record['Kind'] == 'rival_jailed':
        return '%s was picked up by Port Authority. Bail pending.' % record['Actor']
    if record['Kind'] not in FEED_KINDS or int(record['Template']) < 0:
        return ''
    lines = list(feed.get(record['Kind'], []))
    if int(record['Template']) >= len(lines):
        return ''
    return (str(lines[int(record['Template'])]).replace('{R}', str(record['Actor'])).replace('{F}', str(record['Target']))
            .replace('{T}', str(record['Ticks'])).replace('{D}', str(record['Dir'])))


def add_feed(state, text):
    """One line of news, dated. The feed shows the newest 12."""
    feed = state['Feed']
    feed.append('day %d: %s' % (state['Day'], text))
    if len(feed) > FEED_KEEP:
        del feed[:len(feed) - FEED_KEEP]


def world_day(state, content):
    """The world's turn for state['Day']: rivals, the market, a city line. Returns the records it wrote, in order."""
    records = []
    feed = content['Feed']
    rng.push(rng.day_seed(int(state['Rng']['Seed']), int(state['Day'])))
    try:
        # Rivals: each may take a job; at most two act in a day.
        corps = [f for f in content['Factions'] if f.get('Kind') == 'corp']
        acted = 0
        for rival in state['Rivals']:
            if rival.get('Alive') is not True or rival.get('Jailed') is True:
                continue
            if not rng.chance(30):
                continue
            target = rng.choice(corps)
            if rng.chance(40 + 8 * int(rival['Skill'])):
                rival['Rep'] = int(rival['Rep']) + 50
                template = rng.randint(0, len(feed['rival_win']) - 1)
                ticks = rng.randint(18, 38)
                records.append(add_record(state, 'rival_win', rival['Name'], target['Name'], 50, template, ticks))
            else:
                rival['Rep'] = max(0, int(rival['Rep']) - 30)
                template = rng.randint(0, len(feed['rival_fail']) - 1)
                if rng.chance(8):
                    rival['Jailed'] = True
                    records.append(add_record(state, 'rival_jailed', rival['Name'], target['Name'], -30))
                else:
                    records.append(add_record(state, 'rival_fail', rival['Name'], target['Name'], -30, template))
            acted += 1
            if acted >= 2:
                break
        # The market: every ticker moves every day and every move is logged; only a move of 5 or more is news.
        for faction in content['Factions']:
            ticker = str(faction.get('Ticker', '') or '')
            if ticker == '':
                continue
            move = rng.randint(-6, 6)
            price = max(5, int(state['Market'][ticker]) + move)
            state['Market'][ticker] = price
            template = rng.randint(0, len(feed['market']) - 1) if abs(move) >= 5 else -1
            records.append(add_record(state, 'market', ticker, faction['Name'], move, template, price, 'falls' if move < 0 else 'rises'))
        # The city.
        if rng.chance(35):
            records.append(add_record(state, 'city', template=rng.randint(0, len(feed['city']) - 1)))
    finally:
        rng.pop()
    return records


def get_log(state, day=-1):
    """The records of one day (or of every day kept), oldest first."""
    return [record for record in state['WorldLog'] if day < 0 or int(record['Day']) == day]


def new_rivals(content):
    """The live copies of the game's rivals, for a new runner's state."""
    return [{'Id': r['Id'], 'Name': r['Name'], 'Style': r['Style'], 'Skill': r['Skill'], 'Faction': r['Faction'], 'Rep': r['Rep'],
             'Alive': True, 'Jailed': False, 'Grudge': 0} for r in content['Rivals']]
