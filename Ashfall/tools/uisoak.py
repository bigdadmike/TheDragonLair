"""Click through the real window: random replies, puzzle buttons, sheet and help, for many games. Counts Tk errors."""
import sys, os, traceback
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import tkinter as tk
from ashfall import ui, rng, chargen, game, puzzle, rules, battle
errors = []
root = tk.Tk(); root.geometry('1500x900')
root.report_callback_exception = lambda *a: errors.append(''.join(traceback.format_exception(*a)))
app = ui.App(root)
c = rules.content()
clicks = 0
for g in range(int(sys.argv[1]) if len(sys.argv) > 1 else 6):
    rng.init(300 + g)
    app.settings['RollMyself'] = (g % 3 == 2)                 # 1.9.25: every third game rolls its own dice
    app.settings['RollForCompanions'] = (g % 6 == 5)          # 1.9.40: and every sixth rolls the companions' too
    app.settings['Pictures'] = (g % 4 != 3)                     # 1.9.33: every fourth game plays with pictures off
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
    app.settings['Cuts'] = (g % 2 == 0)                         # 1.9.58: cut scenes in every other game, skipped as they come
    for step in range(220):
        for _k in range(12):
            if not getattr(app, '_cut', None):
                break
            for w in list(app._cut.winfo_children()):
                try:
                    w.skip()
                except Exception:
                    errors.append('cut skip')
            root.update()
        st = app.state
        m = game.mode(st)
        if m == 'puzzle':
            for s in puzzle.bot_guess(st): app._pick(s)
            app._try(); clicks += 5; continue
        def walk(w):
            for x in w.winfo_children():
                yield x
                yield from walk(x)
        btns = [w for w in walk(app.replies) if isinstance(w, tk.Button) and str(w['state']) != 'disabled']
        if m == 'shop' and step % 3:                         # 1.9.22: the trade screen's tiles do the same commands
            o = game.options(st)
            app.do(o[rng.randint(0, len(o) - 1)][1]); clicks += 1; root.update()
            continue
        if m == 'story' and step % 6 == 2 and getattr(app, 'street_cv', None) is not None and app.street_cv.winfo_exists() and app.street_cv.winfo_ismapped():
            ones = [(k, g) for k, _, g in battle.street(game.options(st)) if len(g) == 1]      # 1.9.27: walk the town's street
            if ones:
                cvs = app.street_cv
                k = ones[rng.randint(0, len(ones) - 1)][0]
                it = cvs.find_withtag('st_' + k)
                if it:
                    bx = cvs.bbox(it[0])
                    cvs.event_generate('<Button-1>', x=(bx[0] + bx[2]) // 2, y=(bx[1] + bx[3]) // 2); root.update(); clicks += 1
                    continue
        if m == 'story' and step % 4 == 1 and getattr(app, 'deep_cv', None) is not None and app.deep_cv.winfo_exists() and app.deep_cv.winfo_ismapped():
            dv = app.deep_cv                                      # 1.9.29: walk a Deep Place by its openings
            tags = [t for t in ('w_left', 'w_right', 'w_ahead', 'w_down', 'w_back') if dv.find_withtag(t)]
            ok = [t for t in tags if len(battle.corridor(game.options(st)).get(t[2:], [])) == 1]
            if ok:
                bx = dv.bbox(dv.find_withtag(ok[rng.randint(0, len(ok) - 1)])[0])
                dv.event_generate('<Button-1>', x=(bx[0] + bx[2]) // 2, y=(bx[1] + bx[3]) // 2); root.update(); clicks += 1
                continue
        if m == 'fight' and step % 7 == 3:                  # 1.9.21: a click on a foe on the battle screen
            up = [x for x in st['Fight']['Foes'] if x['Hp'] > 0]
            if up:
                app.pick_target(up[0]['Id']); root.update()
                btns = [w for w in walk(app.replies) if isinstance(w, tk.Button) and str(w['state']) != 'disabled']
        if not btns:
            app.do('bot') if m == 'fight' else None
            continue
        for t in [x for x in root.winfo_children() if isinstance(x, tk.Toplevel)]:
            t.destroy()                                       # 1.9.25: camp screens open after rests; close them like a player would
        if step % 40 == 5 and m == 'story':
            sw = app.short_rest_window()
            if sw is not None:
                root.update(); sw.event_generate('<Return>'); root.update(); clicks += 1
                continue
        b = btns[rng.randint(0, len(btns) - 1)]
        b.invoke(); clicks += 1
        if app._pending_roll:
            root.update(); app.roll_now(); clicks += 1
        root.update()
    for i in range(len(app.state['Party'])):
        app.sheet(i)
    app.help(); app.world_map(); app.quest_log(); app.field_guide(); app.companions()
    app.sky_window(); app.story_so_far(); app.keys_window(); app.text_size(1); app.text_size(-1)
    app.toggle_reader(); app.toggle_reader(); app.cycle_speed(); app.toggle_read_choices(); app.toggle_read_choices(); app.read_again(); app.hush()
    for t in ('GAME', 'CHARACTER', 'WORLD', 'READER', 'VIEW', 'SOUND', 'HELP'):
        app.set_tab(t)
    app.quick_save()
    lw = app.load_window(); root.update(); lw.destroy()          # 1.9.32: the save slots open and close
    if game.mode(app.state) == 'story':
        app.gear(); root.update()
        gw = [x for x in root.winfo_children() if isinstance(x, tk.Toplevel)][-1]
        for k in range(3):                                    # 1.9.22: click a tile, then one of its buttons
            cvs = [x for x in walk(gw) if isinstance(x, tk.Canvas)]
            its = cvs[0].find_withtag('it%d' % k) if cvs else ()
            if not its:
                break
            x0, y0 = cvs[0].coords(its[0])[:2]
            cvs[0].event_generate('<Button-1>', x=int(x0) + 8, y=int(y0) + 8); root.update()
            bs = [x for x in walk(gw) if isinstance(x, tk.Button) and 'Give' not in x.cget('text')]
            if bs:
                bs[-1].invoke(); root.update(); clicks += 1
        gw.destroy()
    root.update()
print('clicks %d  tk errors %d' % (clicks, len(errors)))
for e in errors[:3]: print(e)
root.destroy()
