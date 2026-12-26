"""uncle.py - THE LETTER TO THE UNCLE (Gandor, the Post table, 12-07 18:39; Shakespeare's uncle-letter.md; NetRunner).

The rules in words:
- His first letter ends "Write when you have made your first payment. I want to know which of us was right."
- After the first payment is met, the Captain's Log carries OWED: a letter to your uncle.
- At any post office, once in a game, she writes. Postage 20 mk. She chooses what she asks for, on the button: NEWS or HELP.
- The OWED line closes when she posts.
- 56 days later his answer is waiting: the log says so, and names the nearest post office. She collects it at any post office.
- NEWS: his broker's sheets, fresh: the boards of the 10 ports nearest that post office, as they stand that day.
  They go where the first sheets went: the Market analyzer and the ticker.
- HELP: 2,000 mk, and one line that there will be no more. It does not come twice.
- Nothing else moves. No roll.
"""
from . import core, freight, ledger, sector

COST = 20
WAIT = 56
HELP = 2000
SHEETS = 10


def _u(state):
    return state.get('UncleLetter')


def owed(state):
    return 'first-payment' in state['Flags'] and not _u(state)


def waiting(state):
    u = _u(state)
    return bool(u) and not u.get('Got') and state['Day'] >= u['Ready']


def nearest_post(state):
    """The nearest post office to where she is (here, if this is one), for the log's 'where'."""
    here = sector.here(state)
    posts = sorted((sector.distance(state, here['Id'], s['Id']), s['Name'], s['Id']) for s in state['Sector']['Systems'] if freight.post_office(s))
    return posts[0][2] if posts else None


def options(state, here):
    """The buttons at a post office. Each says what it costs and what comes of it."""
    if not freight.post_office(here):
        return []
    if owed(state):
        # Shakespeare 19:15, the two buttons. Gandor 19:08: under 20 mk she cannot post, "and the button says why".
        short = '' if state['Marks'] >= COST else ' WHY NOT: postage is %s and you have %s.' % (core.mk(COST), core.mk(state['Marks']))
        return [("Write to your uncle. Ask him for news. (%s) His broker's sheets, in %d days.%s" % (core.mk(COST), WAIT, short), 'uncle:news'),
                ('Write to your uncle. Ask him for help. (%s) Money, once, in %d days.%s' % (core.mk(COST), WAIT, short), 'uncle:help')]
    if waiting(state):
        return [("Collect your uncle's answer.", 'uncle:collect')]
    return []


def act(state, what):
    here, out = sector.here(state), state['Out']
    if not freight.post_office(here):
        return
    if what in ('news', 'help') and owed(state):
        if state['Marks'] < COST:
            out.append('The clerk reads the tariff card to you. Twenty marks. You have not got it.')        # Shakespeare 19:15
            return
        state['Marks'] -= COST
        state['UncleLetter'] = {'Ask': what, 'Posted': state['Day'], 'Ready': state['Day'] + WAIT, 'Got': False}
        out.append('You write to your uncle. Three lines. You tear up the first two drafts.')       # Shakespeare, uncle-letter.md
        from . import life
        life.add(state, 'Wrote to the uncle. Asked for %s.' % ('news' if what == 'news' else 'help'))      # Shakespeare 19:15
        out.append('You ask him for %s. Posted, %s. His answer will be at a post office from day %d.' % (
            'news of the lanes' if what == 'news' else 'help', core.mk(COST), state['Day'] + WAIT))
    elif what == 'collect' and waiting(state):
        u = _u(state)
        u['Got'], u['GotDay'] = True, state['Day']
        from . import life
        life.add(state, 'The uncle answered with %s.' % ('his broker\'s sheets' if u['Ask'] == 'news' else 'money, and word that it was the last'))      # Shakespeare 19:15
        if u['Ask'] == 'help':
            state['Marks'] += HELP
            out.append('A thin envelope, Charter post. The date on it is from before you signed. A banker\'s draft for %s, and a half sheet. "I wrote two answers before I went ashore, and left them both with my broker. This one is for a captain who met a payment and then asked for help, so we were each '
                       'half right. Here it is. There is no more behind it. I am not being stern, I am being accurate. Make it enough. Your uncle."' % core.mk(HELP))   # Shakespeare 19:15
            out.append('%s> Item. %s, received, from a relative. The log has no debt against it.' % (state['Ship']['Name'], core.mk(HELP)))
        else:
            near = sorted((sector.distance(state, here['Id'], s['Id']), s['Name'], s['Id']) for s in state['Sector']['Systems']
                          if s.get('Pattern') and s.get('Port') and s['Id'] != here['Id'])[:SHEETS]
            for _, _, sid in near:
                ledger.note_port(state, sector.get(state, sid))
            out.append('A thick envelope, Charter post. The sheets in it are new. The letter is not. "I wrote two answers before I went ashore, and left them both with my broker. If you have this one, it was you who was right. You asked for news and not for money, and that tells '
                       'me more than the payment did. My broker will put in his sheets, copied the week he gets your letter, for the ports nearest your postmark. Trust them fresh. Check them '
                       'after. Your uncle."')      # Shakespeare 19:15
            out.append('%s> Item. A broker\'s price sheets, as of day %d, for %s. The Market analyzer and the ticker have them.' % (
                state['Ship']['Name'], state['Day'], ', '.join(n for _, n, _ in near)))


def log(state):
    """The Captain's Log: OWED until she posts; then nothing; then the answer, waiting."""
    if owed(state):
        return [('OWED', 'A letter to your uncle', nearest_post(state), 'He asked which of you was right. Any post office, %s.' % core.mk(COST))]
    if waiting(state):
        return [('OWED', "Your uncle's answer is waiting", nearest_post(state), 'He does not write twice. At any post office. He was asked for %s.' % ('news' if _u(state)['Ask'] == 'news' else 'help'))]
    return []
