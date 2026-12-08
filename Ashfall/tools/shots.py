"""Drive the window under xvfb and take screenshots of each screen."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import tkinter as tk
from ashfall import ui, rng, chargen, game, puzzle
OUT = sys.argv[1] if len(sys.argv) > 1 else '/tmp/shots'
os.makedirs(OUT, exist_ok=True)
root = tk.Tk(); root.geometry('1500x900')
app = ui.App(root)
def snap(name):
    root.update(); root.update_idletasks()
    os.system('import -window root -crop 1500x900+0+0 %s/%s.png' % (OUT, name))
steps = []
def s(fn): steps.append(fn)
s(lambda: snap('01_title'))
s(lambda: app.wizard())
s(lambda: (chargen.set_origin(app.d, 'beast', 'hound'), app.draw_step(), snap('02_origin')))
s(lambda: (setattr(app, 'step', 1), chargen.set_role(app.d, 'warden'), app._fresh_abil(), app.draw_step(), snap('03_role')))
s(lambda: (setattr(app, 'step', 2), chargen.set_background(app.d, 'pit'), app.draw_step()))
s(lambda: (setattr(app, 'step', 3), app._method('pointbuy'), snap('04_abilities')))
s(lambda: (setattr(app, 'step', 4), app.draw_step(), app._roll_muts(), snap('05_mutations')))
s(lambda: (setattr(app, 'step', 5), app.draw_step(), chargen.auto_skills(app.d), app.draw_step(), snap('06_skills')))
s(lambda: (setattr(app, 'step', 6), app.d.__setitem__('Name', 'Rook'), app.draw_step(), snap('07_name')))
s(lambda: app.go(1))
s(lambda: snap('08_first_scene'))
def play_until(n):
    for _ in range(n):
        v = game.view(app.state)
        if v['Mode'] == 'fight':
            return
        app.do(v['Options'][0][1])
s(lambda: play_until(9))
s(lambda: snap('09_story'))
def fight_some():
    from ashfall import fight
    for _ in range(3):
        if game.mode(app.state) != 'fight': break
        app.do(fight.bot_command(app.state))
s(lambda: (app.do(game.view(app.state)['Options'][0][1]) if game.mode(app.state)!='fight' else None, snap('10_fight')))
s(lambda: (fight_some(), snap('11_fight_more')))
def to_puzzle():
    st = app.state
    if game.mode(st) == 'fight':
        st['Fight'] = None
    chargen.add_item(st['Party'][0], 'Humming cylinder', 1)
    app.do('puzzle Humming_cylinder you'); app._pick('Gear'); app._pick('Bolt'); app._pick('Eye'); app._pick('Leaf'); app._try(); app._pick('Star')
s(lambda: (to_puzzle(), snap('12_puzzle')))
s(lambda: (app.sheet(0), root.update(), os.system('import -window root %s/13_sheet.png' % OUT)))
s(lambda: (app.help('07_radiation.md'), root.update(), os.system('import -window root %s/14_help.png' % OUT)))
s(lambda: root.destroy())
def run(i=0):
    if i < len(steps):
        try:
            steps[i]()
        except Exception as e:
            import traceback; traceback.print_exc()
        root.after(400, lambda: run(i + 1))
root.after(800, run)
root.mainloop()
print('done')
