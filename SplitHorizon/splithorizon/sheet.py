"""sheet.py - the runner's printable character sheet (owner 2026-11-26 12:24: "nice looking appropriate character sheets in
the game for your character", after the two-page D&D sheet Coro made him). A Meridian personnel file in two Letter
pages: page one is the numbers (attributes with their d20 modifiers, condition, reputation, every skill, the deck, the
chrome), page two is the person (the portrait, the life path and what it gives, the crew, the factions, the
achievements and the story so far). One self-contained HTML file the browser prints or saves as PDF; the portrait is
the game's own pixel face, drawn as SVG so it prints sharp. build() is pure (the tests read it)."""
import html
import os
import re
import time

from . import chrome, contracts, journal, perks, portrait, story
from . import state as state_module
from .dossier import dossier_model


def build(game, font_path=''):
    """The character sheet (owner 12:41): the interactive tracker, with the paper sheet inside it."""
    from . import tracker
    return tracker.build(game, font_path)


def _e(text):
    return html.escape(str(text if text is not None else ''))


def face_svg(state, implants, outfit, size=240):
    """The runner's portrait (portrait.rows) as crisp SVG squares."""
    seed, gender = portrait.for_state(state)
    rows = portrait.rows(seed, implants, 'decker', outfit, gender)
    h, w = len(rows), len(rows[0]) if rows else 0
    rects = []
    for y, row in enumerate(rows):
        x = 0
        while x < w:                                   # one rect per run of the same colour: a small file
            colour, start = row[x], x
            while x < w and row[x] == colour:
                x += 1
            rects.append('<rect x="%d" y="%d" width="%d" height="1" fill="%s"/>' % (start, y, x - start, colour))
    return ('<svg class="face" viewBox="0 0 %d %d" width="%d" height="%d" shape-rendering="crispEdges" xmlns="http://www.w3.org/2000/svg">%s</svg>'
            % (w, h, size, int(size * h / float(max(1, w))), ''.join(rects)))


def _pips(value, top, cls=''):
    return '<span class="pips %s">%s</span>' % (cls, ''.join('<i class="%s"></i>' % ('on' if n < value else '') for n in range(top)))


def _bar(value, top, cls):
    share = max(0, min(100, int(100 * value / float(max(1, top)))))
    return '<span class="bar %s"><b style="width:%d%%"></b></span>' % (cls, share)


CSS = """
@font-face { font-family: 'ShareTech'; src: url('%(font)s'); }
@page { size: letter; margin: 0.3in; }
* { box-sizing: border-box; -webkit-print-color-adjust: exact; print-color-adjust: exact; }
body { margin: 0; background: #050607; font-family: 'ShareTech', 'Consolas', 'Courier New', monospace; color: #e9d3a2; font-size: 9.6pt; }
.page { width: 7.9in; min-height: 10.35in; margin: 0.25in auto; background: #0b0c0d; padding: 0.26in; position: relative; border: 2px solid #4a5259;
        box-shadow: inset 0 0 0 1px #000, 0 0 0 4px #23272b; page-break-after: always; break-after: page; }
.page:last-child { page-break-after: auto; break-after: auto; }
@media print { body { background: #0b0c0d; } .page { margin: 0 auto; } .noprint { display: none; } }
.band { background: linear-gradient(#23272b, #0e1012); border: 1px solid #4a5259; padding: 10px 14px 8px; display: flex; justify-content: space-between; align-items: flex-end; }
.band h1 { margin: 0; font-size: 26pt; letter-spacing: 3px; color: #ff3fa4; font-weight: normal; text-shadow: 0 0 8px #ff3fa466; }
.band .sub { color: #43e3ff; font-size: 8.5pt; letter-spacing: 2px; }
.band .file { text-align: right; font-size: 8pt; color: #a07c45; line-height: 1.5; }
.strip { display: flex; gap: 0; border: 1px solid #4a5259; border-top: none; margin-bottom: 10px; background: #070908; }
.strip div { flex: 1; padding: 4px 8px; border-right: 1px solid #23272b; }
.strip div:last-child { border-right: none; }
.strip b { display: block; font-size: 11pt; font-weight: normal; color: #ffc56a; }
.strip small, .lbl { font-size: 6.8pt; letter-spacing: 1.5px; color: #a07c45; text-transform: uppercase; }
.cols { display: flex; gap: 10px; }
.col { flex: 1; display: flex; flex-direction: column; gap: 10px; }
.box { border: 1px solid #4a5259; background: #0a0f0c; }
.box h2 { margin: 0; background: #23272b; color: #ffc56a; font-size: 8pt; letter-spacing: 2px; font-weight: normal; padding: 3px 8px; border-bottom: 1px solid #3a3326; }
.box h2 em { color: #ff3fa4; font-style: normal; }
.box .in { padding: 6px 8px; }
table { width: 100%%; border-collapse: collapse; }
td { padding: 2px 3px; vertical-align: middle; }
tr + tr td { border-top: 1px dotted #3a3326; }
.attr td.name { font-size: 9pt; letter-spacing: 1px; }
.score { font-size: 13pt; text-align: right; width: 36px; color: #ffc56a; }
.base { color: #a07c45; text-align: right; width: 26px; }
.mod { width: 38px; text-align: center; }
.mod span { display: inline-block; min-width: 32px; border: 1px solid #4a5259; border-radius: 3px; padding: 1px 0; font-size: 10pt; background: #070908; color: #ffc56a; }
.mod span.plus { border-color: #ff3fa4; }
.pips { white-space: nowrap; }
.pips i { display: inline-block; width: 7px; height: 9px; margin-right: 1.5px; background: #14201e; }
.pips i.on { background: #43e3ff; }
.pips.chip i.on { background: #ff3fa4; }
.fam { font-size: 6.8pt; letter-spacing: 2px; color: #ff3fa4; padding-top: 5px; }
.bar { display: inline-block; width: 100%%; height: 9px; border: 1px solid #4a5259; background: #14201e; vertical-align: middle; }
.bar b { display: block; height: 100%%; }
.bar.heat b { background: #ff4d4d; } .bar.hum b { background: #ff3fa4; } .bar.sat b { background: #ffb000; } .bar.xp b { background: #43e3ff; }
.row { display: flex; justify-content: space-between; gap: 8px; }
.prog { border: 1px solid #ffc56a; padding: 4px 6px; margin-bottom: 5px; background: #071412; }
.prog.off { border: 1px dashed #3e6d60; color: #5fa08f; background: transparent; }
.prog .t { display: flex; justify-content: space-between; font-size: 9pt; letter-spacing: 1px; }
.prog .w { font-size: 7.6pt; color: #5fa08f; margin-top: 2px; }
.tag { font-size: 6.8pt; letter-spacing: 1.5px; border: 1px solid #3e6d60; color: #5fa08f; padding: 0 4px; }
.tag.on { border-color: #ffc56a; color: #ffc56a; }
.small { font-size: 7.8pt; line-height: 1.4; }
.portrait { border: 2px solid #4a5259; background: #000; padding: 6px; text-align: center; }
.portrait .cap { color: #ffc56a; font-size: 8pt; letter-spacing: 2px; padding-top: 5px; }
.stamp { position: absolute; right: 0.45in; top: 1.15in; transform: rotate(-8deg); border: 3px double #ff4d4d; color: #ff4d4d; padding: 3px 10px;
         font-size: 12pt; letter-spacing: 3px; opacity: 0.85; }
.ach { display: inline-block; border: 1px solid #ffc56a; padding: 1px 6px; margin: 0 4px 4px 0; font-size: 7.6pt; background: #ffc56a; color: #0a0f0c; }
.ach.off { border: 1px dashed #3a3326; color: #6e6656; background: transparent; }
.recap p { margin: 0 0 5px; }
.foot { position: absolute; bottom: 0.12in; left: 0.26in; right: 0.26in; display: flex; justify-content: space-between; font-size: 6.8pt;
        color: #a07c45; letter-spacing: 1px; }
.print { position: fixed; top: 12px; right: 12px; background: #23272b; color: #ffc56a; border: 1px solid #ff3fa4; padding: 8px 16px; font: inherit; cursor: pointer; }
"""


def build_print(game, font_path=''):
    """The paper sheet: two Letter pages of HTML (the tracker's Print tab, and what the browser prints)."""
    state, content = game['State'], game['Content']
    m = dossier_model(game)
    attrs, skills = chrome.sheet_rows(state, content)
    bg = perks.background(state, content) or {}
    rating = contracts.rating(state)[0]
    handle = m['Handle']
    file_no = 'MPD-%05d-%s' % (sum(ord(c) for c in handle) * 37 % 100000, (handle[:3] or 'XXX').upper())
    stamp_word = 'WANTED' if m['Heat'] >= 15 else ('PERSON OF INTEREST' if m['Heat'] >= 8 else '')
    # ---------------------------------------------------------------- page one: the numbers
    a_rows = ''.join('<tr class="attr"><td class="name">%s</td><td class="base">%d</td><td class="score">%d</td><td class="mod"><span class="%s">%+d</span></td>'
                     '<td>%s</td></tr>' % (_e(a['Name'].upper()), a['Base'], a['Score'], 'plus' if a['Mod'] > 0 else '', a['Mod'], _pips(a['Score'], 18))
                     for a in attrs)
    s_rows, family = '', None
    for s_ in sorted(skills, key=lambda s: (s['Family'], s['Name'])):
        if s_['Family'] != family:
            family = s_['Family']
            s_rows += '<tr><td colspan="3" class="fam">%s</td></tr>' % _e(family.upper())
        chips = s_['Rank'] - s_['Base']
        s_rows += '<tr><td>%s</td><td style="text-align:right">%s</td><td>%s%s</td></tr>' % (
            _e(s_['Name']), ('%d / %d' % (s_['Base'], s_['Rank'])) if chips else '%d' % s_['Base'], _pips(s_['Base'], 6),
            _pips(chips, chips, 'chip') if chips > 0 else '')
    rep = ''.join('<div class="row"><span>%s</span><b>%+d</b></div>' % (_e(k), v) for k, v in sorted(m['Rep'].items()))
    d = m['Deck']
    progs = ''.join('<div class="prog%s"><div class="t"><span>%s</span><span class="tag%s">%s</span></div>'
                    '<div class="row small"><span>%s %s</span><span>STR %d &middot; %d TICKS &middot; %d MEM</span></div><div class="w">%s</div></div>'
                    % ('' if p['Loaded'] else ' off', _e(p['Name'].upper()), ' on' if p['Loaded'] else '', 'LOADED' if p['Loaded'] else 'STORED',
                       _e(p['Category'].upper()), _e((p['Protocol'] or '').upper()), p['Strength'], p['Ticks'], p['Memory'], _e(p['What']))
                    for p in sorted(m['Programs'], key=lambda p: (not p['Loaded'], p['Category'], p['Name']))[:8])
    implants = ''.join('<div class="row small"><span>%s</span><span>-%d humanity</span></div>' % (_e(i['Name']), i['Humanity']) for i in m['ImplantRows']) \
        or '<div class="small">All flesh. Clinic Row can change that.</div>'
    chrome_lines = [l for l in chrome.text(state, content)[1:] if not l.startswith('Attributes') and '<' not in l][:5]     # the state, not the commands
    chrome_html = ''.join('<div class="small">%s</div>' % _e(l) for l in chrome_lines)
    xp_span = max(1, m['XpTo'] - m['XpFrom'])
    page1 = """
<div class="page">
  <div class="band"><div><div class="sub">MERIDIAN PORT AUTHORITY // PERSONNEL FILE</div><h1>%(handle)s</h1></div>
    <div class="file">FILE %(file)s<br>DAY %(day)d &middot; ACT %(act)d<br>PRINTED %(printed)s</div></div>
  <div class="strip">
    <div><small>Rank</small><b>%(rank)s</b></div><div><small>Level</small><b>%(level)d of %(levelmax)d</b></div>
    <div><small>Life path</small><b>%(bgname)s</b></div><div><small>Merc rating</small><b>%(rating)s</b></div>
    <div><small>Difficulty</small><b>%(difficulty)s</b></div><div><small>Credits</small><b>%(credits)s</b></div>
  </div>
  %(stamp)s
  <div class="cols">
    <div class="col" style="flex:1.05">
      <div class="box"><h2>ATTRIBUTES <em>// base, score, d20 modifier</em></h2><div class="in"><table>%(attrs)s</table></div></div>
      <div class="box"><h2>CONDITION</h2><div class="in">
        <div class="row"><span class="lbl">Heat</span><span>%(heat)d / 20</span></div>%(heatbar)s
        <div class="row" style="margin-top:5px"><span class="lbl">Humanity</span><span>%(hum)d / 100</span></div>%(humbar)s
        <div class="row" style="margin-top:5px"><span class="lbl">Satisfaction</span><span>%(sat)d / 100</span></div>%(satbar)s
        <div class="row" style="margin-top:5px"><span class="lbl">Experience</span><span>%(xp)d / %(xpto)d</span></div>%(xpbar)s
        %(points)s
      </div></div>
      <div class="box"><h2>REPUTATION</h2><div class="in small">%(rep)s</div></div>
      <div class="box"><h2>CHROME <em>// implants, processor, sockets</em></h2><div class="in">%(implants)s%(chrome)s</div></div>
    </div>
    <div class="col">
      <div class="box"><h2>SKILLS <em>// ranks, chips in magenta</em></h2><div class="in"><table class="small">%(skills)s</table></div></div>
      <div class="box"><h2>THE DECK <em>// %(chassis)s chassis</em></h2><div class="in">
        <div class="row small"><span>Memory %(mem)d / %(memmax)d</span><span>Integrity %(integ)d</span><span>Trace %(trace)d</span><span>Cooling %(cool)+d</span></div>
        <div style="margin-top:6px">%(progs)s</div></div></div>
    </div>
  </div>
  <div class="foot"><span>SPLIT HORIZON &middot; THE RUNNER, PAGE 1 OF 2</span><span>%(handle)s &middot; %(file)s</span></div>
</div>""" % {
        'handle': _e(handle.upper()), 'file': file_no, 'day': m['Day'], 'act': m['Act'], 'printed': time.strftime('%Y-%m-%d'),
        'rank': _e(m.get('Role', 'Decker') + ' ' + m['Rank']), 'level': m['Level'], 'levelmax': m['LevelMax'], 'bgname': _e(m['Background'] or 'Unknown'), 'rating': _e(rating),
        'difficulty': _e(m['Difficulty']), 'credits': format(m['Credits'], ','),
        'stamp': '<div class="stamp">%s</div>' % stamp_word if stamp_word else '',
        'attrs': a_rows, 'heat': m['Heat'], 'heatbar': _bar(m['Heat'], 20, 'heat'), 'hum': m['Humanity'], 'humbar': _bar(m['Humanity'], 100, 'hum'),
        'sat': m['Satisfaction'], 'satbar': _bar(m['Satisfaction'], 100, 'sat'), 'xp': m['Xp'], 'xpto': m['XpTo'],
        'xpbar': _bar(m['Xp'] - m['XpFrom'], xp_span, 'xp'),
        'points': ('<div class="small" style="margin-top:6px;color:#ff3fa4">%d skill point(s) to spend</div>' % m['SkillPoints']) if m['SkillPoints'] else '',
        'rep': rep, 'implants': implants, 'chrome': chrome_html, 'skills': s_rows, 'chassis': _e((d['Chassis'] or 'street').upper()),
        'mem': d['Memory'], 'memmax': d['MemoryMax'], 'integ': d['Integrity'], 'trace': d['Trace'], 'cool': d['Cooling'], 'progs': progs}
    # ---------------------------------------------------------------- page two: the person
    perk_html = ''.join('<div class="small">+ %s</div>' % _e(t) for t in bg.get('PerkText', []))
    crew = ''.join('<div class="row small"><span>%s</span><span>%s%s &middot; loyalty %d</span></div>'
                   % (_e(c['Name']), _e(c['Class']), ' (out)' if c['Out'] else '', c['Loyalty']) for c in m['Crew']) \
        or '<div class="small">Nobody rides with you yet. The noodle bar is where crews are found.</div>'
    standing = ''.join('<tr><td>%s</td><td style="width:45%%">%s</td><td style="text-align:right;width:34px">%+d</td><td style="width:70px">%s</td></tr>'
                       % (_e(f['Name']), _bar(f['Value'] + 100, 200, 'sat' if f['Value'] >= 0 else 'heat'), f['Value'], _e(f['Rank'] or 'Unknown'))
                       for f in m['Standing'])
    earned = set(state.get('Achievements', []))
    ach = ''.join('<span class="ach%s">%s</span>' % ('' if a['Id'] in earned else ' off', _e(a['Name'])) for a in content.get('Achievements', []))
    recap = [l for l in story.recap(state, content)[1:] if l.strip()]
    recap_html = ''.join('<p>%s</p>' % _e(l) for l in recap[:14])
    page2 = """
<div class="page">
  <div class="band"><div><div class="sub">PERSONNEL FILE %(file)s // CONTINUED</div><h1>%(handle)s</h1></div>
    <div class="file">%(rank)s<br>LEVEL %(level)d</div></div>
  <div class="cols" style="margin-top:10px">
    <div class="col" style="flex:0 0 2.75in">
      <div class="portrait">%(face)s<div class="cap">%(handle)s</div></div>
      <div class="box"><h2>LIFE PATH <em>// %(bgname)s</em></h2><div class="in"><div class="small">%(bgline)s</div>%(perks)s</div></div>
      <div class="box"><h2>CREW</h2><div class="in">%(crew)s</div></div>
    </div>
    <div class="col">
      <div class="box"><h2>THE STORY SO FAR</h2><div class="in small recap">%(recap)s</div></div>
      <div class="box"><h2>STANDING WITH THE FACTIONS</h2><div class="in"><table class="small">%(standing)s</table></div></div>
      <div class="box"><h2>ACHIEVEMENTS <em>// %(earned)d of %(total)d</em></h2><div class="in">%(ach)s</div></div>
      <div class="box"><h2>RUN REMINDERS</h2><div class="in small">
        Trace is the clock; alarm turns into heat; integrity is the deck's health. Scan before you move: a tripwire costs
        alarm and trace. Each ICE is its own puzzle (circuit, breach, wave, minefield, code) and your program's strength and
        protocol buy the moves. Copy the objective, then jack out. Rest to cool the heat.</div></div>
    </div>
  </div>
  <div class="foot"><span>SPLIT HORIZON &middot; THE PERSON, PAGE 2 OF 2</span><span>%(handle)s &middot; %(file)s</span></div>
</div>""" % {
        'file': file_no, 'handle': _e(handle.upper()), 'rank': _e(m['Rank'].upper()), 'level': m['Level'],
        'face': face_svg(state, m['Implants'], m['Outfit'], 236), 'bgname': _e((m['Background'] or 'unknown').upper()), 'bgline': _e(m['BackgroundLine']),
        'perks': perk_html, 'crew': crew, 'recap': recap_html, 'standing': standing, 'earned': len([a for a in content.get('Achievements', []) if a['Id'] in earned]),
        'total': len(content.get('Achievements', [])), 'ach': ach}
    return CSS % {'font': font_path}, page1 + page2


def write(game, saves_folder, data_folder):
    from . import tracker
    """Writes saves\\sheets\\<handle>.html and returns its path."""
    folder = os.path.join(saves_folder, 'sheets')
    os.makedirs(folder, exist_ok=True)
    font = os.path.abspath(os.path.join(data_folder, 'fonts', 'ShareTechMono-Regular.ttf'))
    font_url = 'file:///' + font.replace('\\', '/').lstrip('/') if os.path.isfile(font) else ''
    name = re.sub(r'[^A-Za-z0-9_-]', '_', str(game['State']['Handle'])) or 'runner'
    path = os.path.join(folder, '%s.html' % state_module.file_name(name))
    with open(path, 'w', encoding='utf-8') as handle:
        handle.write(tracker.build(game, font_url))
    return path
