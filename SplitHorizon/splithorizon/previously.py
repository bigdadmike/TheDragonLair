"""previously.py - "Previously on Split Horizon", the first screen when a runner loads (owner 2026-11-26 13:07: "maybe the
recap is the first popup screen, it tells you the story so far, tells you the last day of news, gives you a summary of
all your financials, and a summary of market stocks, commodities, apps you are selling, the summary should be about the
character. The page should have Play (Default) Pause and Stop for audio controls").
sections(game) is pure (the tests read it): [{'Title', 'Lines', 'Spoken'}], about the runner, in the order a series'
recap would tell it: who you are now, the story so far, yesterday's news, your money, what you hold and sell."""
from . import chrome, contracts, economy, exchange, finance, journal, news, studio, story, trade


def _who(state, content):
    level = int(state['Level'])
    attrs, _ = chrome.sheet_rows(state, content)
    best = sorted(attrs, key=lambda a: -a['Score'])[:2]
    crew = len(state.get('Crew', {}).get('Roster', []))
    from . import party
    lines = ['%s. %s %s, level %d of %d. Day %d, act %d.' % (state['Handle'], party.ROLE_NAMES[party.primary(state)], journal.rank_title(level), level, journal.LEVEL_MAX, int(state['Day']), int(state['Act'])),
             'Best at: %s.' % ' and '.join('%s %d' % (a['Name'], a['Score']) for a in best),
             'Heat %d of 20, humanity %d, satisfied %d. Merc rating %s.' % (int(state['Heat']), int(state['Humanity']), economy.satisfaction(state, content),
                                                                        contracts.rating(state)[0]),
             '%d run%s, %d won, %d flatline%s.%s' % (int(state['Runs']), '' if int(state['Runs']) == 1 else 's', int(state['Wins']), int(state['Flatlines']),
                                                      '' if int(state['Flatlines']) == 1 else 's', ('  A crew of %d.' % crew) if crew else '')]
    if int(state.get('SkillPoints', 0)):
        lines.append('%d skill point%s waiting to be spent.' % (int(state['SkillPoints']), '' if int(state['SkillPoints']) == 1 else 's'))
    return lines


def _news(state):
    stories = news.stories(state)
    if not stories:
        return ['Nothing on the wire yet. The first edition lands after your first night.']
    last = max(int(s_['Day']) for s_ in stories)
    heads = [s_['Head'] for s_ in stories if int(s_['Day']) == last]
    return ['Day %d:' % last] + heads[-8:]


def _money(state, content):
    m = finance.summary(state, content)
    lines = ['Net worth %s. This week you earned %s and spent %s.' % (format(m['Net'], ','), format(m['Earned'], ','), format(-m['Spent'], ','))]
    for heading, items in m['Sections']:
        if heading.startswith(('Cash', 'What you owe', 'Next billing')):
            for label, value in items:
                lines.append('%s: %s' % (label, format(value, ',') if isinstance(value, int) else value))
    return lines


def _holdings(state, content):
    lines = []
    folio = exchange.portfolio_text(state, content)
    if folio and not folio[0].startswith('PORTFOLIO: nothing'):
        lines.append('Stocks. ' + folio[0].replace('PORTFOLIO: ', '').capitalize())
        lines += [l.strip() for l in folio[1:6]]
    else:
        lines.append('Stocks: none held.')
    cargo = trade.ensure(state).get('Cargo') or {}
    names = {k: g.get('Name', k) for k, g in trade.goods(content).items()}
    if cargo:
        lines.append('Commodities: ' + ', '.join('%s x%d' % (names.get(k, k), int(v.get('Qty', 0))) for k, v in sorted(cargo.items()) if int(v.get('Qty', 0))))
    else:
        lines.append('Commodities: no cargo.')
    released = studio.ensure(state).get('Released') or []
    if released:
        lines.append('Apps and programs on sale: ' + '; '.join('%s (%s, %d sold, %s earned)' % (r['Name'], r.get('Category', r.get('Kind', '')), int(r.get('Sold', 0)),
                                                                                                 format(int(r.get('Earned', 0)), ',')) for r in released[-5:]))
    else:
        lines.append('Apps: nothing on the Grid yet (the studio makes them).')
    return lines


def sections(game):
    state, content = game['State'], game['Content']
    recap = [l for l in story.recap(state, content)[1:] if l.strip()]
    out = [{'Title': 'WHO YOU ARE NOW', 'Lines': _who(state, content)},
           {'Title': 'THE STORY SO FAR', 'Lines': recap},
           {'Title': 'THE LAST DAY\'S NEWS', 'Lines': _news(state)},
           {'Title': 'YOUR MONEY', 'Lines': _money(state, content)},
           {'Title': 'WHAT YOU HOLD AND SELL', 'Lines': _holdings(state, content)}]
    for s_ in out:
        s_['Spoken'] = '%s. %s' % (s_['Title'].capitalize(), ' '.join(s_['Lines']))
    return out
