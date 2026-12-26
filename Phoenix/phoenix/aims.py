"""What the crew is after (0.9.6). By hand: the first morning in the city names a key, a voice and a reason, and then nothing in the game says it again.
Zen, "who has heard", said what she says to everybody, and the journal was empty. The journal's first page says how the story stands now, in every act,
and Zen has one thing to say to somebody who has only just come. Words here are stand-ins (Duet) until Shakespeare has read them. Nothing is rolled."""

from . import act2, act3, favour, needs

THREE = {'KEY': ('The key', 'a way down to Deep 43, and the glyph on the engine there'),
         'VOICE': ('The voice', 'the signal the Spire opens to, which the Resistance sent once, and has never sent again'),
         'REASON': ('The reason', 'the ground round the Spire, and the wardens who stand on it')}
STAGE = ('Not begun.', 'Begun: the last part is still to do.', 'You have it.')
GATE = {'VOICE': ' The Resistance will want a job done for it first.', 'REASON': ' The Riftguard will want a job done for it first.'}
MORNING = 'A story day begins in the morning, in the first part of the day, and it takes the whole of it. Look for the word STORY among the things you can do.'
ZEN = ('"A key, a voice, and a reason. I heard. None of the three is on my wall, and nobody who holds one hands it to a stranger." She turns a card over. '
       '"So work. Let them learn your names. Somebody will send for you. Somebody always does."')


def first_booth(c):
    """Whether Zen should say it: the first time at the booth, while nothing of the story has been begun."""
    return c['data'].get('Act', 1) == 1 and not act2.here(c) and not act3.here(c) and not c.get('zen_heard') and not c.get('act_over') and not any(needs.start(c)['stage'].values())


def page(c):
    """The journal's first page: a heading, and how things stand."""
    owed = favour.note(c)                                                         # 0.10.2
    return _page(c) + ([owed] if owed else [])


def _page(c):
    if act3.on(c) and c['act3'].get('done') is not None:
        return _act3(c)
    if act2.here(c):
        return _act2(c)
    n = needs.start(c)
    if c.get('act_over'):
        return ['WHAT YOU ARE AFTER', 'You have been to the foot of the Iron Spire, and you know now who else wants it shut.',
                'The skyrail to New Jerusalem leaves every morning, from any street of this city. The city stays open for as long as you want it.']
    out = ['WHAT YOU ARE AFTER', 'Greta is in the Iron Spire. The Spire wants three things of whoever comes to it, and this city holds all three.']
    for k in needs.NEEDS:
        name, what = THREE[k]
        shut = GATE.get(k) if not n['stage'][k] and needs.gate(c, k) else ''
        out.append('%s: %s. %s%s' % (name, what, STAGE[min(2, n['stage'][k])], shut or ''))
    out.append(('Somebody will send for you from day %d. ' % needs.OPENS if c['day'] < needs.OPENS else '') + MORNING)
    return out


def _named(done, days, words):
    return ', '.join(words(d)['Name'] for d in days[:done])


def _act2(c):
    done = min(act2.start(c)['done'], len(act2.DAY))
    out = ['WHAT YOU ARE AFTER', 'New Jerusalem sealed the Spire once. Somebody here knows why, and has what it takes to open it.']
    if done:
        out.append('Behind you: %s.' % _named(done, act2.DAY, act2.W))
    if done < len(act2.DAY):
        out.append('Next: %s. (%d of %d)' % (act2.W(act2.DAY[done])['Name'], done + 1, len(act2.DAY)))
        out.append(MORNING)
    else:
        out.append('You have what opens it. Next: the boat north, to Havnholm, any morning that you are ready. This city stays open until then.')
    return out


def _act3(c):
    all_ = act3.DAY + ['A3-5', 'A3-6', 'A3-7']
    done = min(c['act3']['done'], len(all_))
    out = ['WHAT YOU ARE AFTER', 'The way home, and the north stair, before anybody else is on it.']
    if done:
        out.append('Behind you: %s.' % _named(done, all_, act3.W))
    if done < len(all_) and not c['act3'].get('over'):
        out.append('Next: %s. (%d of %d)' % (act3.W(all_[done])['Name'], done + 1, len(all_)))
        out.append(MORNING)
    return out
