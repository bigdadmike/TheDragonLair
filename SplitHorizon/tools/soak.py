"""soak.py <seed> <steps> - a GUI soak test: random clicks through the move list, every screen and Esc, with every
Tk callback error caught. Run from the game folder (needs a display). Prints the day reached and any errors."""
import sys, tempfile, tkinter, random, traceback
sys.path[:0]=['.','tests']
from splithorizon import window
errors=[]
root = tkinter.Tk()
root.report_callback_exception = lambda *a: errors.append(''.join(traceback.format_exception(*a))[-900:])
app = window.App(root, tkinter, saves_folder=tempfile.mkdtemp(), confirm=lambda q: True, speaker=lambda t: None, stopper=lambda j: None)
root.geometry('1600x900+0+0'); app.settings['skip_splash']=True; app.settings['boot_sequence']=False
seed=int(sys.argv[1]); rnd=random.Random(seed)
app.show_boot(); root.update(); app.tutorial_pick=(seed%3==0)
if len(sys.argv) > 3:                                  # SH2: soak <seed> <steps> <role>
    app.pick_role(sys.argv[3])
app.settings['bot_ms'] = 30
app.new_runner('Fz%d'%seed, seed=seed)
opens=[app.manual_window, app.life_window, app.phone_window, app.news_window, app.market_window, app.dossier_window, app.settings_window, app.game_menu,
       lambda: app.catalogue_window(rnd.choice(['shop','parts','implants'])), app.matrix_window]
for step in range(int(sys.argv[2])):
    try:
        r=rnd.random()
        if r<0.12:
            rnd.choice(opens)()
        elif r<0.25:
            app._escape()
        elif r<0.30:
            from splithorizon import party
            ms = party.members(app.game['State'], app.game['Content'])
            app.take_part(rnd.choice(ms)['Id'])
        else:
            bs=[w for w in app.move_buttons() if getattr(w,'move',None)]
            if bs:
                w=rnd.choice(bs); app.do(w.move['Command'], w.move.get('Confirm',''))
        root.update()
    except Exception:
        errors.append('STEP %d: '%step + traceback.format_exc()[-900:])
    if app.game is None or app.game.get('Quit'): break
print('seed', seed, 'day', app.game and app.game['State']['Day'], 'errors', len(errors))
for e in errors[:3]: print(e)
