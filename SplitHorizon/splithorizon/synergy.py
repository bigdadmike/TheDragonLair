"""The companion, sYn3rgy: what it says. The words are data (data/synergy.json, Shakespeare's line bank:
Moments [{Moment, Lines [{MinDeck, Line}]}], GlitchTails, _how.Prefix); no line lives in the engine.

A line is only picked when the deck is good enough for it (MinDeck against the chassis tier). Slots: {0} ticks,
{R} a runner, {F} a faction, {D} up or down. A deck with 1 integrity or less cuts the line short and ends it in a
glitch. One random draw, two when it glitches. Silence ('') when the companion is switched off, gone, the bank
is missing or the bank has no such moment.
"""
from . import rng

DECK_TIERS = {'street': 1, 'pro': 2, 'top': 3}
RUN_MOMENTS = ('traced', 'flatline', 'deckfail', 'early')


def deck_tier(state):
    """1 for the street deck, 2 and 3 for the better chassis; anything unknown is 1."""
    return DECK_TIERS.get(str(state['Deck'].get('Chassis', '')), 1)


def is_companion_line(text):
    """A line the companion speaks (hidden when it is switched off). SYSOP> is its old name in the story files."""
    return text.startswith('sYn3rgy>') or text.startswith('SYSOP>')


def can_speak(state):
    return state.get('Companion') is True and 'sysop-gone' not in state.get('Flags', [])


def line(state, bank, moment, ticks=0, runner='', faction='', direction=''):
    if not can_speak(state) or not bank:
        return ''
    tier = deck_tier(state)
    pool = [str(entry['Line']) for found in bank.get('Moments', []) if found.get('Moment') == moment
            for entry in found.get('Lines', []) if int(entry['MinDeck']) <= tier and int(entry.get('MinRuns', 0)) <= int(state.get('Runs', 0))]
    if not pool:
        return ''
    text = rng.choice(pool)
    text = text.replace('{0}', str(ticks)).replace('{R}', runner).replace('{F}', faction).replace('{D}', direction)
    tails = list(bank.get('GlitchTails', []))
    if int(state['Deck']['Integrity']) <= 1 and tails and len(text) > 12:
        cut = text.find(' ', len(text) // 2)
        if cut > 0:
            text = text[:cut] + ' ' + str(rng.choice(tails))
    return str(bank.get('_how', {}).get('Prefix', 'sYn3rgy> ')) + text


def after_run(state, bank, outcome, ticks=0, alarm=0):
    """The companion speaks after a run. This only names the moment; the words come from the bank."""
    if outcome == 'success':
        moment = 'success_clean' if alarm == 0 else 'success'
    elif outcome in RUN_MOMENTS:
        moment = outcome
    else:
        return ''
    return line(state, bank, moment, ticks=ticks)
