"""button_audit.py - clicks every button in the game, one at a time, each in a fresh window (owner 2026-11-26 12:33: "do an
intensive button handler check on all buttons"). For every context (the title screen, the board on each ribbon tab, every
screen, every bay, a run, the menus) it finds everything clickable: widgets with a click binding, canvas items with one,
and menu entries. Then, for each, it builds the context again in a new window and clicks it. It reports:
  CRASH   an exception, raised or caught by Tk
  DEAD    nothing changed: no screen, no bay, no log line, no game state, no setting, no focus
  HIDDEN  the move list changed screen while a bay still covers it (the Life > Markets bug)
Usage (from the game folder, needs a display):  python tools/button_audit.py [context-name ...]"""
import copy
import hashlib
import json
import os
import sys
import tempfile
import time
import tkinter
import traceback

sys.path[:0] = ['.', 'tests']
from splithorizon import window  # noqa: E402

SKIP = ('quit', 'Quit', 'QUIT', ' QUIT ')


def new_app(errors):
    root = tkinter.Tk()
    root.report_callback_exception = lambda *a: errors.append(''.join(traceback.format_exception(*a))[-1200:])
    app = window.App(root, tkinter, saves_folder=tempfile.mkdtemp(), confirm=lambda q: True, speaker=lambda t: None, stopper=lambda j: None)
    root.geometry('1600x900+0+0')
    app.settings['skip_splash'] = True
    app.settings['boot_sequence'] = False
    app.root.attributes('-fullscreen', False)
    app.toggle_fullscreen = lambda: 'break'          # F11 / Alt+Enter would change the screen size mid-audit
    return root, app


def settle(root, n=4):
    for _ in range(n):
        root.update()
        time.sleep(0.01)


def runner(app, root, seed=2):
    app.show_boot()
    settle(root)
    app.tutorial_pick = False
    app.new_runner('Audit', seed=seed)
    settle(root)


def on_board(app, root):
    runner(app, root)
    app.do('2')                                      # answer the opening scene: the board
    settle(root)


def in_run(app, root):
    on_board(app, root)
    app.matrix_var.set(False)
    app.send('take 1')
    settle(root)


CONTEXTS = {
    'boot-empty': lambda app, root: (app.show_boot(), settle(root)),
    'boot-saves': lambda app, root: (on_board(app, root), app.do('save'), app.show_boot(), settle(root)),
    'boot-new': lambda app, root: (on_board(app, root), app.do('save'), app.show_boot(new=True), settle(root)),
    'scene': runner,
    'board-RUN': lambda app, root: (on_board(app, root), app.show_tab('RUN'), settle(root)),
    'board-DECK': lambda app, root: (on_board(app, root), app.show_tab('DECK'), settle(root)),
    'board-CITY': lambda app, root: (on_board(app, root), app.show_tab('CITY'), settle(root)),
    'board-RUNNER': lambda app, root: (on_board(app, root), app.show_tab('RUNNER'), settle(root)),
    'run': in_run,
    'matrix': lambda app, root: (in_run(app, root), app.matrix_window(), settle(root)),
}
for screen in ('programs', 'parts', 'deck', 'studio', 'shop', 'stores', 'pawn', 'fence', 'den', 'bar', 'clinic', 'market', 'trade', 'contracts',
               'stash', 'modules', 'chrome', 'sheet', 'skills', 'implants', 'standing', 'journal', 'insure', 'crew', 'home', 'bank', 'school', 'jackin'):
    CONTEXTS['screen-' + screen] = (lambda s: lambda app, root: (on_board(app, root), app.do('screen:' + s), settle(root)))(screen)
for bay in ('manual_window', 'life_window', 'phone_window', 'news_window', 'market_window', 'settings_window', 'game_menu', 'achievements_window',
            'about', 'level_card'):
    def _bay(app, root, b=bay):
        on_board(app, root)
        if b == 'level_card':
            app.game['State']['SkillPoints'] = 1
            app.level_card('LEVEL 2: Script Kid. Deck integrity +1. A skill point.')
        else:
            getattr(app, b)()
        settle(root)
    CONTEXTS['bay-' + bay] = _bay
for kind in ('shop', 'parts', 'implants'):
    CONTEXTS['catalogue-' + kind] = (lambda k: lambda app, root: (on_board(app, root), app.game['State'].update(Credits=20000), app.catalogue_window(k), settle(root)))(kind)
for tab in ('RUNNER', 'DECK', 'CREW', 'STANDING', 'RIVALS'):
    def _dossier(app, root, t=tab):
        on_board(app, root)
        app.game['State']['SkillPoints'] = 1
        view = app.dossier_window()
        view._go(t)
        settle(root)
    CONTEXTS['dossier-' + tab] = _dossier
CONTEXTS['job-details'] = lambda app, root: (on_board(app, root), app.job_details(1), settle(root))
CONTEXTS['run-card'] = lambda app, root: (on_board(app, root), app.run_card(['Jacked out.', 'JOB DONE. Payout 300.'], (400, 0, 0, 1)), settle(root))
CONTEXTS['night-card'] = lambda app, root: (on_board(app, root), app.do('rest'), settle(root, 30))



# SH2: every role (owner 2026-11-26 13:36): the party bar, the desk, the floor, the van, the mage's spells, the settings
def role_board(app, root, role):
    app.role_pick = role
    on_board(app, root)
    app.auto_paused = True                           # the crew's bots hold still while the audit clicks
    settle(root)


def role_take(app, root, role, to_van=False):
    role_board(app, root, role)
    app.matrix_var.set(False)
    app.send('take 1')
    settle(root)
    if to_van:
        from splithorizon import console, party
        game = app.game
        while game['Run'] is not None:
            who, line = party.bot_line(game)
            console.command(game, line or party.decker_step(game))
        app.refresh()
        settle(root)


for role in ('gun', 'mage', 'face', 'rigger'):
    CONTEXTS['sh2-board-' + role] = (lambda r: lambda app, root: role_board(app, root, r))(role)
CONTEXTS['sh2-desk'] = lambda app, root: role_take(app, root, 'face')
CONTEXTS['sh2-floor'] = lambda app, root: role_take(app, root, 'gun')
CONTEXTS['sh2-van'] = lambda app, root: role_take(app, root, 'rigger', to_van=True)
CONTEXTS['sh2-mage-matrix'] = lambda app, root: (role_take(app, root, 'mage'), app.matrix_window(), settle(root))
CONTEXTS['sh2-crossing'] = lambda app, root: role_take(app, root, 'mage')
CONTEXTS['sh2-welcome'] = lambda app, root: (app.show_boot(), settle(root), app.sh2_welcome(), settle(root))
CONTEXTS['sh2-settings'] = lambda app, root: (role_board(app, root, 'face'), app.settings_window(), settle(root))


def clickables(app, root):
    """[(kind, address, label)]: widgets and canvas items with a click binding, and menu entries."""
    out, seen = [], set()

    def walk(w):
        try:
            if w.winfo_ismapped() and w.bind('<Button-1>'):
                label = ''
                try:
                    label = str(w.cget('text'))
                except Exception:
                    pass
                out.append(('widget', str(w), label.strip()))
            if w.winfo_class() == 'Canvas' and w.winfo_ismapped():
                for item in w.find_all():
                    for tag in w.gettags(item):
                        if (str(w), tag) not in seen and w.tag_bind(tag, '<Button-1>'):
                            seen.add((str(w), tag))
                            text = ''
                            for i in w.find_withtag(tag):
                                if w.type(i) == 'text':
                                    text = w.itemcget(i, 'text')
                                    break
                            out.append(('canvas', (str(w), tag), text.strip() or tag))
        except tkinter.TclError:
            return
        for c in w.winfo_children():
            walk(c)
    walk(root)
    return out


def reachable(root, kind, address):
    """True when a click at the thing's centre lands on it: a button under a bay (a screen inside the frame) cannot be
    clicked by a player, so it is not audited there."""
    try:
        if kind == 'widget':
            w = root.nametowidget(address)
            x, y = w.winfo_rootx() + min(3, w.winfo_width() // 2), w.winfo_rooty() + min(3, w.winfo_height() // 2)
        elif kind == 'canvas':
            path, tag = address
            w = root.nametowidget(path)
            box = w.bbox(*w.find_withtag(tag))
            if not box:
                return False
            x = w.winfo_rootx() + int((box[0] + box[2]) / 2 - w.canvasx(0))
            y = w.winfo_rooty() + int((box[1] + box[3]) / 2 - w.canvasy(0))
            if not (0 <= x - w.winfo_rootx() <= w.winfo_width() and 0 <= y - w.winfo_rooty() <= w.winfo_height()):
                return False                         # scrolled out of view: the player scrolls first
        else:
            return True
        hit = root.winfo_containing(x, y)
        while hit is not None:
            if hit is w:
                return True
            hit = hit.master
        return False
    except Exception:
        return False


def menu_entries(app):
    out = []
    for name, menu in (getattr(app, 'menus', {}) or {}).items():
        end = menu.index('end')
        for i in range(0, (end or 0) + 1):
            if menu.type(i) in ('command', 'checkbutton', 'radiobutton'):
                out.append(('menu', (name, i), '%s > %s' % (name, menu.entrycget(i, 'label'))))
    return out


def signature(app, root):
    bays = [b for b in getattr(app, 'bays', []) if b.winfo_exists()]
    tops = [w for w in root.winfo_children() if w.winfo_class() == 'Toplevel' and w.winfo_exists()]
    state = json.dumps(app.game['State'], sort_keys=True, default=str) if app.game else ''
    try:
        log = app.log.index('end') if app.game else ''
    except Exception:
        log = ''
    try:
        focus = str(root.focus_get())
    except Exception:
        focus = ''
    return {'bays': [str(b) for b in bays], 'tops': len(tops), 'screen': getattr(app, 'screen', ''), 'tab': getattr(app, 'tab', ''),
            'log': log, 'state': hashlib.md5(state.encode()).hexdigest(), 'settings': json.dumps(app.settings, sort_keys=True, default=str),
            'frame': str(getattr(app, 'frame', '')), 'focus': focus, 'game': app.game is not None,
            'canvas': hashlib.md5(json.dumps(sorted(_canvas_texts(root))).encode()).hexdigest(),
            'picks': json.dumps([getattr(app, k, None) for k in ('portrait_pick', 'background', 'difficulty', 'tutorial_pick', 'attr_buy', 'manual_page')],
                                sort_keys=True, default=str)}


def _canvas_texts(root):
    out = []

    def walk(w):
        try:
            if w.winfo_class() == 'Canvas':
                for i in w.find_all():
                    opts = [w.type(i)] + [str(w.coords(i))]
                    for o in ('text', 'fill', 'outline', 'image', 'width'):
                        try:
                            opts.append(str(w.itemcget(i, o)))
                        except Exception:
                            pass
                    out.append('|'.join(opts))
            if w.winfo_class() in ('Label', 'Frame'):
                out.append('|'.join(str(w.cget(o)) for o in (('text', 'fg', 'bg', 'image') if w.winfo_class() == 'Label' else ('bg', 'highlightbackground'))))
        except Exception:
            pass
        for c in w.winfo_children():
            walk(c)
    walk(root)
    return out


def click(app, root, kind, address):
    if kind == 'widget':
        w = root.nametowidget(address)
        w.event_generate('<Enter>')
        w.event_generate('<ButtonPress-1>', x=3, y=3)       # one press: <Button-1> is the same event as <ButtonPress-1>
        if w.winfo_exists():
            w.event_generate('<ButtonRelease-1>', x=3, y=3)
    elif kind == 'canvas':
        path, tag = address
        cv = root.nametowidget(path)
        spot = None
        for item in cv.find_withtag(tag):            # aim where a player would: the centre of one of its parts that is on top
            box = cv.bbox(item)
            if not box:
                continue
            cx, cy = (box[0] + box[2]) // 2, (box[1] + box[3]) // 2
            top = cv.find_overlapping(cx, cy, cx, cy)
            if top and tag in cv.gettags(top[-1]):
                spot = (cx, cy)
                break
        if spot is None:
            raise RuntimeError('covered: no part of %s is on top anywhere' % tag)
        x, y = int(spot[0] - cv.canvasx(0)), int(spot[1] - cv.canvasy(0))
        cv.event_generate('<Motion>', x=x, y=y)
        cv.event_generate('<ButtonPress-1>', x=x, y=y)
        if cv.winfo_exists():
            cv.event_generate('<ButtonRelease-1>', x=x, y=y)
    else:
        name, index = address
        app.menus[name].invoke(index)


class Rows(list):
    """Results that print as they come (a long audit is not lost to a timeout)."""
    def append(self, row):
        list.append(self, row)
        print('ROW %-22s %-7s %-40s %s' % (row[0], row[1], row[2][:40].replace('\n', ' '), row[3].replace('\n', ' | ')[:300]), flush=True)


def audit(names):
    results = Rows()
    for name in names:
        build = CONTEXTS[name]
        errors = []
        root, app = new_app(errors)
        try:
            build(app, root)
            items = [i for i in clickables(app, root) if reachable(root, i[0], i[1])] + (menu_entries(app) if name == 'board-RUN' else [])
        except Exception:
            results.append((name, 'SETUP', '', traceback.format_exc()[-800:]))
            root.destroy()
            continue
        root.destroy()
        if errors:
            results.append((name, 'CRASH', '(setting up)', errors[0]))
        for kind, address, label in items:
            if label in SKIP or label.strip().lower() == 'quit':
                continue
            errors = []
            root, app = new_app(errors)
            try:
                build(app, root)
                errors[:] = []
                before = signature(app, root)
                click(app, root, kind, address)
                settle(root, 12)
                if not root.winfo_exists():
                    results.append((name, 'OK', label, 'closed the window'))
                    continue
                after = signature(app, root)
                if errors:
                    results.append((name, 'CRASH', label, errors[0]))
                elif before == after:
                    results.append((name, 'DEAD', label, '%s %s' % (kind, address)))
                elif after['screen'] != before['screen'] and after['bays'] and after['bays'] == before['bays']:     # a new screen it opened is no hiding
                    results.append((name, 'HIDDEN', label, 'screen %r -> %r under %d bay(s)' % (before['screen'], after['screen'], len(after['bays']))))
                else:
                    changed = [k for k in before if before[k] != after[k]]
                    results.append((name, 'OK', label, ','.join(changed)))

            except tkinter.TclError as error:
                if 'application has been destroyed' in str(error):
                    results.append((name, 'OK', label, 'closed the window'))
                else:
                    results.append((name, 'CRASH', label, traceback.format_exc()[-800:]))
            except RuntimeError as error:
                results.append((name, 'COVERED', label, str(error)))
            except Exception:
                results.append((name, 'CRASH', label, traceback.format_exc()[-800:]))
            finally:
                try:
                    root.destroy()
                except Exception:
                    pass
    return results


if __name__ == '__main__':
    names = sys.argv[1:] or list(CONTEXTS)
    results = audit(names)
    counts = {}
    for row in results:
        counts[row[1]] = counts.get(row[1], 0) + 1
    print('SUMMARY', counts)
