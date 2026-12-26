"""Take pictures of the real window: xvfb-run python -m tools.shots <folder>"""
import os
import subprocess
import sys
import tkinter as tk

from starfall import game, shipfight, ui

out = sys.argv[1] if len(sys.argv) > 1 else '/tmp/sfshots'
os.makedirs(out, exist_ok=True)
root = tk.Tk()
root.geometry('1280x800')
ui.SAVE, ui.PREFS = '/tmp/sf_shot.json', '/tmp/sf_shot_prefs.json'
app = ui.App(root)


def snap(name):
    root.update()
    subprocess.call(['import', '-window', 'root', os.path.join(out, name + '.png')])


snap('1-title')
app.state = game.new_game(21)
app.show(game.view(app.state), fresh=True)
snap('2-who')
for c in ('name:Juno Vale', 'keep', 'home:shipborn', 'career:merchant', 'skill:Broker', 'skill:Pilot'):
    app.do(c)
snap('3-term')
app.state = game.new_game(21)
app.show(game.view(app.state), fresh=True)
app.do('ready:0')
app.do('ship:Marigold'); app.do('tail:charted')
snap('4-counter')
app.do('pick:0')
snap('4b-pad')
while app.state['Screen'] in ('scene', 'arrive'):
    app.do(game.view(app.state)['Options'][0]['Cmd'])
snap('5-kettle')
app.do('sub:trade')
snap('5-exchange')
app.do('sub:')
app.do('sub:chart')
snap('7-chart')
shipfight.start(app.state, [shipfight.make_foe('raider', 'LL')], band='long', text=['You come out of the Long and the board lights up at once.'])
app.show(game.view(app.state))
app.do('close')
app.do('fire')
snap('8-fight')
app.state = game.new_game(5)
app.show(game.view(app.state), fresh=True)
for c in ('name:Rook Maren', 'keep', 'home:belt', 'career:rockjack', 'skill:Zero-G', 'skill:Mechanic'):
    app.do(c)
snap('3-event')
print('shots in', out)
