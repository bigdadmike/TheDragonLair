"""AF-53: alt-tab in and out 50 times in a scene, a fight and the camp screen; Autosaved line; quest-done save; crash log."""
import sys, os, traceback, json
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import tkinter as tk
from ashfall import ui, rng, chargen, game, rules
errors = []
root = tk.Tk(); root.geometry('1500x900')
root.report_callback_exception = lambda *a: errors.append(''.join(traceback.format_exception(*a)))
app = ui.App(root)
for _n in ('showinfo', 'showwarning', 'showerror'):
    setattr(ui.messagebox, _n, lambda *a, **k: print('MESSAGEBOX', a, flush=True))
ui.messagebox.askyesno = lambda *a, **k: True
app.play_cut = lambda names: None
c = rules.content()

def alttab(where, n=50):
    print('alttab start', where, flush=True)
    for i in range(n):
        for w in (root,):
            w.event_generate('<FocusOut>'); root.update()
            root.iconify(); root.update()
            root.deiconify(); root.update()
            w.event_generate('<FocusIn>'); root.update()
            root.event_generate('<Unmap>'); root.event_generate('<Map>'); root.update()
            root.event_generate('<Configure>', width=1400 + i, height=880); root.update()
    print('%-8s alt-tab x%d: tk errors so far %d, window alive %s, mode %s' % (where, n, len(errors), bool(root.winfo_exists()), game.mode(app.state) if app.state else '-'))

rng.init(300)
app.wizard()
o = c['Origins'][0]['Id']; r = c['Roles'][0]['Id']
chargen.set_origin(app.d, o); app.draw_step()
for i in range(len(chargen.STEPS)):
    app.step = i; app.draw_step()
chargen.set_role(app.d, r); chargen.set_background(app.d, c['Backgrounds'][0]['Id']); app._method('array')
if o == 'pure': app._free('STR'); app._free('CON')
if o == 'machine': app._toggle_module('plating'); app._toggle_module('arc')
app._roll_muts(); chargen.auto_skills(app.d); app.d['Name'] = 'Tab'
app.step = len(chargen.STEPS) - 1; app.draw_step(); app.go(1)
root.update()
alttab("scene")
from ashfall import fight
fight.new_fight(app.state, [['rusthound', 2]]); app.render(); root.update()
print('mode now', game.mode(app.state), flush=True)
alttab('fight'); saw_fight = game.mode(app.state) == 'fight'
for k in range(30):                                  # play the fight out through the bot button, alt-tabbing every round
    if game.mode(app.state) != 'fight': break
    app.do('bot'); root.update(); alttab('round', 2)
app.camp_window(['You rest through the night. Day 3.'], app.hp_now()); root.update()
kids = [w for w in root.winfo_children() if isinstance(w, tk.Toplevel)]
alttab('camp (%d window)' % len(kids)); saw_camp = bool(kids)
for kk in kids: kk.destroy()
root.update()
log = app.log.get('1.0', 'end')
print('Autosaved lines in the log:', log.count('Autosaved.'), '| autosave file:', any(f.startswith('auto-') for f in os.listdir(ui.SAVES)))
print('fight seen', saw_fight, 'camp seen', saw_camp, '| tk errors', len(errors))
for e in errors[:3]: print(e)
