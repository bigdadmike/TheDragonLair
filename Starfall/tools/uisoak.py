"""Click through the real window with random replies for many games. Counts Tk errors. xvfb-run python -m tools.uisoak [games] [clicks] [picture.png] [seed]"""
import os
import random
import sys
import traceback
import tkinter as tk

from starfall import ui

errors = []
root = tk.Tk()
root.geometry('1280x800')
root.report_callback_exception = lambda *a: errors.append(''.join(traceback.format_exception(*a)))
ui.SAVE = '/tmp/sf_uisoak_%d.json' % os.getpid()
ui.PREFS = '/tmp/sf_uisoak_prefs_%d.json' % os.getpid()
app = ui.App(root)
R = random.Random(int(sys.argv[4]) if len(sys.argv) > 4 else 9)
clicks = 0
for g in range(int(sys.argv[1]) if len(sys.argv) > 1 else 6):
    app.new()
    for step in range(int(sys.argv[2]) if len(sys.argv) > 2 else 250):
        btns = [b for w in app.replies.winfo_children() for b in ([w] if isinstance(w, tk.Button) else w.winfo_children()) if isinstance(b, tk.Button)]
        if not btns:
            break
        R.choice(btns).invoke()
        clicks += 1
        if step % 25 == 0:
            root.update()
            app._size(1 if step % 50 else -1)
        if step % 40 == 7:
            app._set_tab(R.choice(('CAPTAIN', 'VIEW', 'SOUND', 'READER')))                # SF-17: the ribbon, a tab and a button on it
            plates = [w for f in app.rib.winfo_children() for w in f.winfo_children() if isinstance(w, tk.Button) and str(w.cget('state')) == 'normal'
                      and w.cget('text').strip() not in ('Quit', 'New', 'Load', 'Full screen', 'Keys', 'About', 'Achievements')]
            if plates:
                R.choice(plates).invoke()
        if step % 13 == 5 and app.state is not None and app.state['Screen'] == 'create' and app.state['Pc'].get('Career'):
            app._tweak_look(R.choice(('Hair', 'Coat', 'Kit', 'Dice', 'Crit', None)))        # SF-5: the look maker
        if step % 9 == 4:                                                  # SF-5: hover a link, pin one now and then
            rr = app.text.tag_ranges('link')
            if rr:
                k = R.randrange(0, len(rr), 2)
                app._card(app.text.get(rr[k], rr[k + 1]), 100, 100, step % 18 == 4)
                root.update()
                app._card_off(force=True)
        if step % 70 == 35:                                                # SF-17: the big chart, hovered and closed
            app.open_chart(); root.update()
            cw = app._chart_win
            class _E: pass
            e = _E(); e.x, e.y = R.randrange(0, 1000), R.randrange(0, 700)
            app._chart_hover(cw[1], e); app._chart_hover(app.map, e)
            if step % 140 == 35:
                cw[0].destroy()
        if step % 90 == 45 and app.state is not None:                     # SF-19: the achievements window
            app.achievements(); root.update()
            aw = getattr(app, '_ach_win', None)
            if aw is not None and aw.winfo_exists():
                aw.destroy()
        if step % 50 == 25:
            app.sheet()
            root.update()
            sw = getattr(app, '_sheet_win', None)
            if sw is not None and sw.winfo_exists():
                sw.destroy()
        w = getattr(app, '_popup_win', None)                                # SF-5: victory / level cards: read and closed
        if w is not None and w.winfo_exists():
            popups = getattr(app, '_soak_popups', 0) + 1
            app._soak_popups = popups
            w.destroy()
        if step % 60 == 30:
            app.prefs['Pictures'] = True
        if step == 120:
            app.save()
            app.load()
    app.toggle_reader()
root.update()
if len(sys.argv) > 3:
    import subprocess
    subprocess.call(['import', '-window', 'root', sys.argv[3]])
print('uisoak: %d clicks, %d errors, %d victory/level cards' % (clicks, len(errors), getattr(app, '_soak_popups', 0)))
for e in errors[:3]:
    print(e)
sys.exit(1 if errors else 0)
