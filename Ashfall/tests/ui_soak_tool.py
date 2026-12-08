"""Click through the real window: random replies, puzzle buttons, sheet and help, for many games. Counts Tk errors."""
import sys, os, traceback
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import tkinter as tk
from ashfall import ui, rng, chargen, game, puzzle, rules
errors = []
root = tk.Tk(); root.geometry('1500x900')
root.report_callback_exception = lambda *a: errors.append(''.join(traceback.format_exception(*a)))
app = ui.App(root)
c = rules.content()
clicks = 0
for g in range(int(sys.argv[1]) if len(sys.argv) > 1 else 6):
    rng.init(300 + g)
    app.wizard()
    o = c['Origins'][g % 5]['Id']; r = c['Roles'][g % 5]['Id']
    chargen.set_origin(app.d, o); app.draw_step()
    if o == 'machine': app._toggle_module('plating'); app._toggle_module('arc')
    for i in range(len(chargen.STEPS)):
        app.step = i; app.draw_step()
    chargen.set_role(app.d, r); chargen.set_background(app.d, c['Backgrounds'][g % 8]['Id']); app._method(['array', 'pointbuy', 'oldschool'][g % 3])
    if o == 'pure': app._free('STR'); app._free('CON')
    app._roll_muts(); chargen.auto_skills(app.d); app.d['Name'] = 'Soak%d' % g
    app.step = len(chargen.STEPS) - 1; app.draw_step(); app.go(1)
    for step in range(220):
        st = app.state
        m = game.mode(st)
        if m == 'puzzle':
            for s in puzzle.bot_guess(st): app._pick(s)
            app._try(); clicks += 5; continue
        btns = [w for w in app.replies.winfo_children() if isinstance(w, tk.Button) and str(w['state']) != 'disabled']
        if not btns:
            app.do('bot') if m == 'fight' else None
            continue
        b = btns[rng.randint(0, len(btns) - 1)]
        b.invoke(); clicks += 1
        root.update()
    app.sheet(0); app.help()
    root.update()
print('clicks %d  tk errors %d' % (clicks, len(errors)))
for e in errors[:3]: print(e)
root.destroy()
