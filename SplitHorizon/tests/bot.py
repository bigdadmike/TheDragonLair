"""A player made of code: it types lines into console.command like a person would. It plays honestly except for
one thing: in a handshake it reads the code (a person would work it out from the answers), so a test does not
depend on a guessing strategy.
"""
from splithorizon import console, economy, jobs, run as run_module, system


def path_to(live, start, goal):
    """Node ids from start to goal (breadth first), start left out."""
    queue, seen = [[start]], {start}
    while queue:
        path = queue.pop(0)
        if path[-1] == goal:
            return path[1:]
        for near in system.neighbors(live, path[-1]):
            if near not in seen:
                seen.add(near)
                queue.append(path + [near])
    return []


class Bot:
    def __init__(self, game, choose=None):
        self.game, self.out, self.typed = game, [], []
        self.choose = choose or (lambda scene_id, count: 1)
        self.scan_first = True              # look before stepping, while it is quiet (the trap pass)

    def say(self, line):
        self.typed.append(line)
        lines = console.command(self.game, line)
        self.out.extend(lines)
        return lines

    def answer_pending(self):
        """Answers scenes and events until the board is free. Returns how many it answered."""
        state, answered = self.game['State'], 0
        while (state['Pending'] or state['PendingEvent']) and answered < 50:
            self.say(str(self.choose(state['Pending'] or state['PendingEvent'], 0)))
            answered += 1
        return answered

    def _break(self, node_id):
        """Opens the handshake on a node and answers it. False when the run ended or the breaker could not start."""
        run = self.game['Run']
        breaker = next((p for p in run['Loadout'] if p['Category'] == 'Breaker'), None)
        if breaker is None:
            return False
        for _ in range(6):
            if run['Status'] != 'active':
                return False
            if not run_module.ice_active(system.node(run['System'], node_id)['Ice']):
                return True
            ready_at = run['ReadyAt'].get(breaker['Id'], 0)
            while run['Status'] == 'active' and run['Ticks'] < ready_at:
                self.say('wait')
            if run['Status'] != 'active':
                return False
            self.say('run %s %s' % (breaker['Id'], node_id))
            self._solve()
        return run['Status'] == 'active' and not run_module.ice_active(system.node(run['System'], node_id)['Ice'])

    def _solve(self):
        """Answers an open puzzle (any kind) with the steps that solve it."""
        run = self.game['Run']
        if run is not None and run['Status'] == 'active' and run['Puzzle'] is not None:
            from splithorizon import puzzles
            for step in puzzles.solve_steps(run['Puzzle']):
                if run['Puzzle'] is None or run['Status'] != 'active':
                    break
                self.say(step)

    def run_job(self, number):
        """Takes job <number>, goes for the objective, copies it and jacks out. Returns the run's last status."""
        self.say(str(number))
        self.finish_parts()                      # SH2: a part before the net (the floor, the desk) is played by the role bots
        game = self.game
        if game['Run'] is None:
            return 'not started'
        run = game['Run']
        live = run['System']
        goal = next(n['Id'] for n in live['Nodes'] if n['Objective'])
        for node_id in path_to(live, run['Position'], goal):
            if run['Status'] != 'active':
                break
            from splithorizon import netdepth
            scanner = next((p for p in run['Loadout'] if p['Category'] == 'Scanner'), None)
            if run.get('Depth') and scanner is not None and node_id not in run['Scanned'] and run['ReadyAt'].get(scanner['Id'], 0) <= run['Ticks'] \
                    and not run.get('Hunter') and run['Alarm'] < 3 and self.scan_first:
                self.say('scan')                                                 # look before you step (the trap pass)
            if run['Status'] != 'active':
                break
            if node_id in [n for n, _ in netdepth.disarm_options(run)]:        # a tripwire the scan found: cut it
                self.say('disarm %s' % node_id)
                self._solve()
            if run['Status'] != 'active':
                break
            if run_module.ice_active(system.node(live, node_id)['Ice']) and not self._break(node_id):
                break
            if run['Status'] == 'active':
                self.say('connect %s' % node_id)
        if run['Status'] == 'active' and run['Position'] == goal:
            self.say('escalate')
            if run['Status'] == 'active':
                self.say('copy')
        if run['Status'] == 'active':
            self.say('jackout')
        self.finish_parts()
        return run['Status']

    def finish_parts(self):
        """SH2: the parts after the net (the way out, the van) are played by the role bots."""
        from splithorizon import desk, getaway, party
        for _ in range(300):
            game = self.game
            if not (game.get('Fight') or game.get('Desk') or game.get('Getaway') or game.get('Ritual')):
                break
            who, line = party.bot_line(game)
            if not line:
                if game.get('Ritual'):
                    from splithorizon import ritual
                    line = ritual.bot_step(game['State'], game['Content'], game['Ritual'])
                elif game.get('Getaway'):
                    line = getaway.bot_step(game['State'], game['Content'], game['Getaway'])
                elif game.get('Desk'):
                    line = desk.bot_step(game['State'], game['Content'], game['Desk'])
                else:
                    line = party.gun_step(game)
            self.say(line)

    def pick_job(self):
        """The first story or module job the runner may take; else the first contract; 0 when there is none."""
        state = self.game['State']
        open_jobs = jobs.board(self.game)
        allowed = [n for n, job in enumerate(open_jobs, 1) if not console._needs_jack(state, job) and not jobs.special_needs(state, self.game['Content'], job)]
        story_first = [n for n in allowed if not open_jobs[n - 1].get('Generated')]
        return (story_first or allowed or [0])[0]

    def campaign(self, days=80, until=lambda state: 'ending' in state['Flags'], each_day=None):
        """Plays day after day: answers what is asked, buys the jack when it can, pays debt, takes a job.
        Returns the number of days it took, or -1 when `until` never came true."""
        state = self.game['State']
        for day in range(days):
            self.answer_pending()
            if until(state):
                return day
            if each_day:
                each_day(self)
            if int(state['Act']) >= 3 and 'imp-jack' not in state['Implants'] and int(state['Credits']) >= 1800:
                self.say('buy imp-jack')
                self.answer_pending()
            econ = state.get('Econ') or {}
            if econ.get('Paydata'):
                self.say('fence all')                    # the economy pass: data is sold at the fence
            for program_id in list(state['Deck']['Loaded']):
                program = next((p for p in self.game['Content']['Programs'] if p['Id'] == program_id), None)
                if program and economy.stale(state, self.game['Content'], program) and economy.patch_cost(state, self.game['Content'], program) <= int(state['Credits']):
                    self.say('patch %s' % program_id)
            if int(state['Debt']) > 0 and int(state['Credits']) > 0:
                self.say('pay %d' % state['Credits'])
            number = self.pick_job()
            if number == 0:
                self.say('rest')
            elif self.run_job(number) == 'not started':
                self.answer_pending()
        return -1
