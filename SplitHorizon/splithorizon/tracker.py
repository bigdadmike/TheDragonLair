"""tracker.py - the runner's character sheet as a live page, after the tracker Coro made Michael for his D&D characters
(owner 2026-11-26 12:41: "maybe we should use that type of thing for the Character Sheet... Love the reference page in
it also"). One self-contained HTML file the game writes from the save and opens in the browser:
  a sticky bar of the numbers that matter, then tabs:
  RUNNER     the face, who you are, attributes (click one to roll it), condition, reputation, the life path
  SKILLS     every skill with its rank pips, chips in magenta; click one to roll it
  DECK       the chassis and every program as a card
  CHROME     implants, the neural processor, sockets and chips
  CITY       crew, the factions, rivals
  STORY      the story so far and the achievements
  REFERENCE  look anything up: attributes, skills, programs, ICE and its puzzles, netrunning terms, your life, the
             factions, and every page of the manual, as chips that open a card (an (i) on the sheet does the same)
  DICE       the d20 the game uses: attribute or skill modifier, a DC, normal / advantage / disadvantage, and a log
  NOTES      your own notes, kept in this browser
  PRINT      the two-page paper sheet (sheet.build_print), with a Print / Save as PDF button
The sheet is a snapshot of the save when it was opened; notes and the dice log are the browser's."""
import html
import json

from . import chrome, contracts, perks, puzzles, story
from .dossier import dossier_model

TERMS = {
    'heat': ('Heat', 'Your life', 'How many people are looking for you, 0 to 20. Alarm on a run turns into heat when you leave (a third of it). '
             'Heat comes down a little each day you rest and each week. High heat brings the hunters.'),
    'humanity': ('Humanity', 'Your life', 'What is left of you after the chrome, out of 100. Every implant costs some.'),
    'satisfaction': ('Satisfaction', 'Your life', 'How well you live, out of 100. It changes your pay and your nerve. Your home, how you live and '
                     'what you own set where it heads; it moves halfway there every billing day.'),
    'credits': ('Credits', 'Your life', 'Your money. Every seventh day is billing day: rent, living, the rig and Marrow\'s payment on the deck.'),
    'experience': ('Experience', 'Your life', 'Jobs, scenes and skills used earn it. Each level gives deck integrity and a skill point; every few '
                   'levels an attribute point. The cap is level 20.'),
    'trace': ('Trace', 'Netrunning', 'The run\'s clock. Every action adds to it; the button says how much. When trace is full the system has '
              'found you. If it is past halfway, leave.'),
    'alarm': ('Alarm', 'Netrunning', 'How awake the system is. Noisy programs raise it. It becomes heat when you leave, and a loud run is paid less.'),
    'integrity': ('Integrity', 'Netrunning', 'Your deck\'s health. ICE that hits you takes it down; at zero the deck fails.'),
    'memory': ('Memory', 'Netrunning', 'How many programs the deck holds loaded at once, by their memory cost.'),
    'protocols': ('Protocols', 'Netrunning', 'Brute beats logic, logic beats phantom, phantom beats brute. A program with the edge gets more moves '
                  '(or guesses) and sometimes a hint.'),
    'd20 check': ('The d20 check', 'Dice', 'A d20 plus your modifiers against a DC. An attribute\'s modifier is (score - 10) / 2, rounded down: '
                  '10 is +0, 12 is +1, 8 is -1. Meet or beat the DC and it works.'),
    'point buy': ('Point buy', 'Dice', 'A new runner\'s attributes start at 8 with 27 points to spend: a point a step, two a step once a '
                  'score is 15, 18 at most. The life path adds its bonus on top.'),
    'tripwire': ('Tripwire', 'Netrunning', 'A trap on a node: walk in blind and it springs (alarm and trace). Scan to find it; a Breaker can '
                 'disarm it, by a small minefield or a roll.'),
    'honeypot': ('Honeypot', 'Netrunning', 'Data that looks rich. Copy it and the system knows.'),
    'mirror': ('Mirror', 'Netrunning', 'A false node that throws you back.'),
    'merc rating': ('Merc rating', 'Contracts', 'Green, Regular, Veteran, Elite, Legendary: from your wins and your reliability. It adds points '
                    'to bargain a board job\'s terms with.'),
    'reputation': ('Reputation', 'Your life', 'Street (your name on the street), Reliability (whether you finish what you take), Notoriety '
                   '(how loud you are) and City (work for the city). Jobs, scenes and how you run move them.'),
}
PUZZLE_TEXT = {
    'circuit': 'Barrier ICE. Turn tiles until power runs from the source on the left to the sink on the right.',
    'breach': 'Sentry ICE. Pick codes from the lit line: the top row first, then the column of your pick, then its row. Get the target into the buffer in order.',
    'wave': 'Tracer ICE. Nudge frequency, amplitude and phase until your wave lies on theirs.',
    'mines': 'Attack ICE. Probe cells; a number counts the kill-switches touching it. Flag them and open a lane from the left edge to the right.',
    'code': 'Black ICE (and every ICE with puzzles code). A short code: placed means right and in place, present means right but elsewhere.',
}


def _gloss(game):
    """{key: {'t': title, 'k': kind, 's': summary}} and the Reference page's sections {section: [keys]}."""
    state, content = game['State'], game['Content']
    g, refs = {}, {}

    def add(section, key, title, kind, text):
        key = str(key).lower()
        if not text:
            return
        g[key] = {'t': title, 'k': kind, 's': text}
        refs.setdefault(section, [])
        if key not in refs[section]:
            refs[section].append(key)
    for a in chrome.rules(content).get('Attributes', []):
        if a['Id'] != 'MAGIC':
            add('Attributes', a['Name'], a['Name'], 'Attribute', a.get('What', ''))
    for s_ in content['Skills']:
        add('Skills', s_['Name'], s_['Name'], 'Skill: %s' % s_.get('Family', ''), ' '.join(x for x in (s_.get('Changes', ''), ('Trained by: ' + s_['Trained']) if s_.get('Trained') else '') if x))
    owned = set(state['Deck']['Owned'])
    for p in content['Programs']:
        if p['Id'] in owned:
            add('Your programs', p['Name'], p['Name'], '%s, strength %s%s' % (p['Category'], p['Strength'], (', ' + p['Protocol']) if p.get('Protocol') else ''),
                p.get('Description', ''))
    for kind, title in puzzles.TITLES.items():
        add('ICE and its puzzles', title, title.title(), 'Puzzle', PUZZLE_TEXT.get(kind, ''))
    for ice in content['Ice']:
        if int(ice.get('Tier', 1)) <= int(state['Act']) + 1:
            add('ICE and its puzzles', ice['Name'], ice['Name'], '%s ICE, strength %s, %s' % (ice['Type'], ice['Strength'], ice.get('Protocol', '')), ice.get('Description', ''))
    for key, (title, kind, text) in TERMS.items():
        add('Netrunning' if kind in ('Netrunning', 'Dice', 'Contracts') else 'Your life', key, title, kind, text)
    for imp in content['Implants']:
        add('Chrome', imp['Name'], imp['Name'], 'Implant, -%s humanity' % imp.get('Humanity', 0), imp.get('Description', ''))
    for part in content['Parts']:
        if part['Id'] in state['Deck'].get('Parts', []):
            add('Chrome', part['Name'], part['Name'], 'Deck part (%s)' % part.get('Kind', ''), part.get('Description', ''))
    for f in content['Factions']:
        add('Factions', f['Name'], f['Name'], 'Faction (%s)' % f.get('Kind', ''), f.get('Blurb', ''))
    for key, page in sorted((content.get('Help') or {}).items(), key=lambda kv: kv[1]['Title']):
        add('The manual', 'manual: ' + page['Title'], page['Title'], 'The manual', '\n'.join(page['Lines']).strip())
    return g, refs


def model(game):
    """Everything the page draws, as JSON-ready data."""
    state, content = game['State'], game['Content']
    m = dossier_model(game)
    attrs, skills = chrome.sheet_rows(state, content)
    bg = perks.background(state, content) or {}
    gloss, refs = _gloss(game)
    return {
        'handle': m['Handle'], 'rank': m.get('Role', 'Decker') + ' ' + m['Rank'], 'level': m['Level'], 'levelMax': m['LevelMax'], 'xp': m['Xp'], 'xpFrom': m['XpFrom'], 'xpTo': m['XpTo'],
        'skillPoints': m['SkillPoints'], 'credits': m['Credits'], 'day': m['Day'], 'act': m['Act'], 'heat': m['Heat'], 'humanity': m['Humanity'],
        'satisfaction': m['Satisfaction'], 'rep': m['Rep'], 'difficulty': m['Difficulty'], 'rating': contracts.rating(state)[0],
        'background': m['Background'], 'backgroundLine': m['BackgroundLine'], 'perks': list(bg.get('PerkText', [])),
        'attrs': [{'id': a['Id'], 'name': a['Name'], 'base': a['Base'], 'score': a['Score'], 'mod': a['Mod'],
                   'parts': ['%s %+d' % (why, amt) for amt, why in a['Parts']]} for a in attrs],
        'skills': [{'name': s_['Name'], 'family': s_['Family'], 'base': s_['Base'], 'rank': s_['Rank']} for s_ in skills],
        'deck': m['Deck'], 'programs': m['Programs'], 'implants': m['ImplantRows'],
        'chrome': [l for l in chrome.text(state, content)[1:] if not l.startswith('Attributes') and '<' not in l],
        'crew': m['Crew'], 'standing': m['Standing'],
        'recap': [l for l in story.recap(state, content)[1:] if l.strip()],
        'achievements': [{'name': a['Name'], 'text': a['Text'], 'on': a['Id'] in set(state.get('Achievements', []))} for a in content.get('Achievements', [])],
        'gloss': gloss, 'refs': refs,
    }


PAGE = r"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>__TITLE__</title>
<style>
@font-face{font-family:'ShareTech';src:url('__FONT__')}
:root{--bg:#0b0c0d;--gun:#23272b;--gunhi:#4a5259;--glass:#0a0f0c;--well:#070908;--amber:#ffc56a;--dim:#a07c45;--label:#e9d3a2;--cyan:#43e3ff;--mag:#ff3fa4;--red:#ff4d4d;--green:#7dff8a;--line:#3a3326}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--label);font:15px/1.45 'ShareTech',Consolas,'Courier New',monospace}
button,input,select,textarea{font:inherit;color:inherit}
button{background:linear-gradient(#3a4148,#23272b);border:1px solid var(--gunhi);border-radius:4px;padding:5px 12px;cursor:pointer;color:var(--label);letter-spacing:1px}
button:hover{border-color:var(--amber);color:var(--amber)}
button.main{border-color:var(--mag)}
#top{position:sticky;top:0;z-index:10;background:linear-gradient(#1c2024,#0e1012);border-bottom:2px solid var(--gunhi);padding:8px 14px;display:flex;flex-wrap:wrap;gap:10px;align-items:center}
#top .nm{font-size:24px;color:var(--mag);letter-spacing:3px;margin-right:6px}
#top .nm small{display:block;font-size:11px;color:var(--cyan);letter-spacing:2px}
.stat{background:var(--well);border:1px solid var(--gunhi);border-radius:6px;padding:3px 12px;text-align:center;min-width:80px}
.stat small{display:block;font-size:10px;letter-spacing:2px;color:var(--dim);text-transform:uppercase}
.stat b{font-size:19px;color:var(--amber);font-weight:normal}
nav{display:flex;gap:3px;padding:10px 14px 0;flex-wrap:wrap;border-bottom:1px solid var(--gunhi)}
nav button{border-radius:6px 6px 0 0;border-bottom:none}
nav button.on{background:var(--amber);color:#0a0f0c;border-color:var(--amber)}
main{padding:4px 14px 60px}
.grid{display:grid;gap:12px;grid-template-columns:repeat(auto-fit,minmax(320px,1fr))}
.card{background:var(--glass);border:1px solid var(--gunhi);border-radius:4px;padding:10px 12px;margin-top:12px;box-shadow:inset 0 0 0 1px #000}
h2{margin:0 0 8px;font-size:12px;letter-spacing:3px;color:var(--amber);text-transform:uppercase;font-weight:normal;border-bottom:1px solid var(--line);padding-bottom:4px}
h2 em{color:var(--mag);font-style:normal}
.lbl{font-size:10px;letter-spacing:2px;text-transform:uppercase;color:var(--dim)}
.row{display:flex;gap:8px;align-items:center;flex-wrap:wrap}
.ab{display:grid;grid-template-columns:repeat(4,1fr);gap:8px}
.abox{border:1px solid var(--gunhi);border-radius:4px;text-align:center;padding:6px 4px;background:var(--well);cursor:pointer}
.abox:hover{border-color:var(--amber)}
.abox .mod{font-size:28px;color:var(--amber)}
.abox .sc{font-size:13px;color:var(--label)}
.abox .sc.up{color:var(--cyan)}
.line{display:flex;align-items:center;gap:8px;padding:3px 0;border-bottom:1px dotted var(--line)}
.line .n{flex:1;cursor:pointer}.line .n:hover{color:var(--amber);text-decoration:underline}
.line .v{width:52px;text-align:right;color:var(--amber)}
.fam{color:var(--mag);font-size:11px;letter-spacing:2px;margin-top:8px}
.pips i{display:inline-block;width:10px;height:12px;margin-right:2px;background:#14201e;border:1px solid #1e2a28}
.pips i.on{background:var(--cyan);border-color:var(--cyan)}.pips i.chip{background:var(--mag);border-color:var(--mag)}
.bar{height:12px;background:#14201e;border:1px solid var(--gunhi);margin:3px 0 8px}
.bar i{display:block;height:100%}
.prog{border:1px solid var(--amber);border-radius:4px;padding:8px 10px;margin:6px 0;background:#071412}
.prog.off{border:1px dashed #3e6d60;background:transparent}
.prog .t{display:flex;justify-content:space-between;color:var(--label);letter-spacing:1px}
.prog .w{color:#5fa08f;font-size:13px;margin-top:3px}
.tag{font-size:10px;letter-spacing:2px;border:1px solid currentColor;padding:0 5px;color:var(--amber)}
.tag.off{color:#3e6d60}
.face{display:block;margin:auto;border:3px solid var(--gunhi);background:#000;image-rendering:pixelated}
.ach{display:inline-block;padding:3px 10px;margin:3px;border-radius:12px;border:1px solid var(--amber);color:#0a0f0c;background:var(--amber)}
.ach.off{background:transparent;color:#6e6656;border:1px dashed #3a3326}
.info{cursor:help;color:var(--cyan);border:1px solid var(--cyan);border-radius:50%;padding:0 5px;margin-left:5px;font-size:11px;line-height:15px;display:inline-block;user-select:none}
.info:hover{background:var(--cyan);color:#000}
.refchip{display:inline-block;padding:3px 11px;margin:3px;border:1px solid var(--gunhi);border-radius:14px;background:var(--well);cursor:pointer}
.refchip:hover{border-color:var(--amber);color:var(--amber)}
#pop{position:fixed;inset:0;background:#000b;z-index:50;display:none;align-items:center;justify-content:center;padding:16px}
#pop.on{display:flex}
#pop .box{background:var(--glass);border:2px solid var(--mag);border-radius:6px;max-width:640px;width:100%;padding:16px 20px;max-height:85vh;overflow:auto;box-shadow:0 0 40px #ff3fa455}
#pop h3{margin:0;color:var(--amber);font-size:22px;font-weight:normal;letter-spacing:2px}
#pop .kind{font-size:11px;letter-spacing:2px;text-transform:uppercase;color:var(--cyan);margin:2px 0 10px}
#pop #pbody{white-space:pre-wrap}
#log{max-height:300px;overflow:auto;font-size:14px}
#log div{padding:3px 0;border-bottom:1px dotted var(--line)}
.big{font-size:30px;color:var(--amber)}
.hit{color:var(--green)}.miss{color:var(--red)}
input[type=text],input[type=number],select,textarea{background:var(--well);border:1px solid var(--gunhi);border-radius:4px;padding:5px 7px;color:var(--amber)}
textarea{width:100%;min-height:340px;line-height:1.5}
iframe{width:100%;height:80vh;border:1px solid var(--gunhi);background:#050607}
.mut{color:var(--dim)}
@media(max-width:700px){.ab{grid-template-columns:repeat(2,1fr)}}
@media print{#top,nav,#pop{display:none}main{padding:0}}
</style></head><body>
<div id="top"></div>
<div id="pop"><div class="box"><h3 id="ptitle"></h3><div class="kind" id="pkind"></div><div id="pbody"></div><div style="text-align:right;margin-top:12px"><button id="pclose">Close [Esc]</button></div></div></div>
<nav id="nav"></nav>
<main id="main"></main>
<script>
"use strict";
var M=__MODEL__;
var FACE=__FACE__;
var PAPER=__PAPER__;
var KEY="splithorizon-sheet-"+M.handle;
var TABS=[["runner","Runner"],["skills","Skills"],["deck","Deck"],["chrome","Chrome"],["city","City"],["story","Story"],["ref","Reference"],["dice","Dice"],["notes","Notes"],["print","Print"]];
var tab="runner";
try{tab=localStorage.getItem(KEY+"-tab")||"runner"}catch(e){}
function $(s){return document.querySelector(s)}
function esc(t){return String(t==null?"":t).replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/"/g,"&quot;")}
function sg(n){return (n>=0?"+":"")+n}
function gk(k){return M.gloss[String(k).toLowerCase()]}
function ic(k){return gk(k)?'<span class="info" data-info="'+esc(String(k).toLowerCase())+'">i</span>':""}
function bar(v,top,col){var p=Math.max(0,Math.min(100,Math.round(100*v/Math.max(1,top))));return '<div class="bar"><i style="width:'+p+'%;background:'+col+'"></i></div>'}
function pips(base,rank,top){var h='<span class="pips">';for(var i=0;i<top;i++)h+='<i class="'+(i<base?"on":(i<rank?"chip":""))+'"></i>';return h+'</span>'}
function mod(s){return Math.floor((s-10)/2)}
function renderTop(){
 $("#top").innerHTML='<div class="nm">'+esc(M.handle.toUpperCase())+'<small>'+esc(M.rank.toUpperCase())+' &middot; LEVEL '+M.level+' OF '+M.levelMax+'</small></div>'+
 [["Credits",M.credits.toLocaleString(),"credits"],["Heat",M.heat+" / 20","heat"],["Humanity",M.humanity,"humanity"],["Satisfied",M.satisfaction,"satisfaction"],["Day",M.day+" &middot; act "+M.act,""],["Rating",M.rating,"merc rating"]].map(function(s){
  return '<div class="stat"><small>'+s[0]+(s[2]?ic(s[2]):"")+'</small><b>'+s[1]+'</b></div>'}).join("");
}
function renderNav(){$("#nav").innerHTML=TABS.map(function(t){return '<button data-tab="'+t[0]+'" class="'+(tab===t[0]?"on":"")+'">'+t[1]+'</button>'}).join("")}
function tRunner(){
 var h='<div class="grid"><div><div class="card"><div class="row" style="align-items:flex-start;flex-wrap:nowrap">'+FACE+'<div style="flex:1">'+
 '<h2>The runner</h2><div class="big">'+esc(M.handle)+'</div><div>'+esc(M.rank)+' &middot; level '+M.level+' of '+M.levelMax+'</div>'+
 '<div class="mut">Life path: '+esc(M.background)+' &middot; '+esc(M.difficulty)+'</div>'+
 '<div style="margin-top:8px"><span class="lbl">Experience'+ic("experience")+'</span> '+M.xp+' / '+M.xpTo+bar(M.xp-M.xpFrom,M.xpTo-M.xpFrom,"var(--cyan)")+'</div>'+
 (M.skillPoints?'<div style="color:var(--mag)">'+M.skillPoints+' skill point(s) to spend: the Dossier\'s + in the game.</div>':'')+'</div></div></div>';
 h+='<div class="card"><h2>Attributes <em>// click to roll a d20</em>'+ic("d20 check")+ic("point buy")+'</h2><div class="ab">'+M.attrs.map(function(a){
  return '<div class="abox" data-roll="attr:'+a.id+'" data-hover="'+esc(a.name.toLowerCase())+'" data-extra="'+esc(a.parts.length?'Bonuses: '+a.parts.join(", ")+'. ':'')+'Click to roll it."><span class="lbl">'+esc(a.name)+'</span>'+ic(a.name)+'<div class="mod">'+sg(a.mod)+'</div>'+
  '<div class="sc'+(a.score!==a.base?' up':'')+'">'+a.score+(a.score!==a.base?' <span class="mut">(base '+a.base+')</span>':'')+'</div></div>'}).join("")+'</div></div></div>';
 h+='<div><div class="card"><h2>Condition</h2>'+
 '<span class="lbl">Heat'+ic("heat")+'</span> '+M.heat+' / 20'+bar(M.heat,20,"var(--red)")+
 '<span class="lbl">Humanity'+ic("humanity")+'</span> '+M.humanity+' / 100'+bar(M.humanity,100,"var(--mag)")+
 '<span class="lbl">Satisfaction'+ic("satisfaction")+'</span> '+M.satisfaction+' / 100'+bar(M.satisfaction,100,"#ffb000")+'</div>';
 h+='<div class="card"><h2>Reputation'+ic("reputation")+'</h2>'+Object.keys(M.rep).sort().map(function(k){return '<div class="line"><span style="flex:1">'+esc(k)+'</span><span class="v">'+sg(M.rep[k])+'</span></div>'}).join("")+'</div>';
 h+='<div class="card"><h2>Life path <em>// '+esc(M.background)+'</em></h2><div>'+esc(M.backgroundLine)+'</div>'+M.perks.map(function(p){return '<div style="color:var(--cyan)">+ '+esc(p)+'</div>'}).join("")+'</div></div></div>';
 return h;
}
function tSkills(){
 var fam=null,h='<div class="card"><h2>Skills <em>// rank pips, chips in magenta; click to roll</em></h2>';
 M.skills.slice().sort(function(a,b){return a.family<b.family?-1:a.family>b.family?1:(a.name<b.name?-1:1)}).forEach(function(s){
  if(s.family!==fam){fam=s.family;h+='<div class="fam">'+esc(fam.toUpperCase())+'</div>'}
  h+='<div class="line" data-hover="'+esc(s.name.toLowerCase())+'"><span class="n" data-roll="skill:'+esc(s.name)+'">'+esc(s.name)+'</span>'+ic(s.name)+'<span class="v">'+(s.rank!==s.base?s.base+' / '+s.rank:s.base)+'</span>'+pips(s.base,s.rank,6)+'</div>'});
 return h+'</div>';
}
function tDeck(){
 var d=M.deck;
 var h='<div class="card"><h2>The deck <em>// '+esc((d.Chassis||"street").toUpperCase())+' chassis</em></h2><div class="row">'+
 [["Memory"+ic("memory"),d.Memory+" / "+d.MemoryMax],["Integrity"+ic("integrity"),d.Integrity],["Trace you go in with"+ic("trace"),d.Trace],["Cooling",sg(d.Cooling)]].map(function(s){return '<div class="stat"><small>'+s[0]+'</small><b>'+s[1]+'</b></div>'}).join("")+'</div></div>';
 h+='<div class="card"><h2>Programs <em>// protocols matter</em>'+ic("protocols")+'</h2><div class="grid">'+M.programs.slice().sort(function(a,b){return (b.Loaded-a.Loaded)||(a.Category<b.Category?-1:1)}).map(function(p){
  return '<div class="prog'+(p.Loaded?'':' off')+'" data-hover="'+esc(p.Name.toLowerCase())+'"><div class="t"><span>'+esc(p.Name.toUpperCase())+ic(p.Name)+'</span><span class="tag'+(p.Loaded?'':' off')+'">'+(p.Loaded?'LOADED':'STORED')+'</span></div>'+
  '<div class="mut">'+esc(p.Category)+' &middot; '+esc(p.Protocol||'-')+' &middot; strength '+p.Strength+' &middot; '+p.Ticks+' ticks &middot; '+p.Memory+' memory</div>'+pips(p.Strength,p.Strength,10)+'<div class="w">'+esc(p.What)+'</div></div>'}).join("")+'</div></div>';
 return h;
}
function tChrome(){
 return '<div class="card"><h2>Implants</h2>'+(M.implants.length?M.implants.map(function(i){return '<div class="line" data-hover="'+esc(i.Name.toLowerCase())+'"><span style="flex:1">'+esc(i.Name)+ic(i.Name)+'</span><span class="mut">-'+i.Humanity+' humanity</span></div>'}).join(""):'<div class="mut">All flesh. Clinic Row can change that.</div>')+'</div>'+
 '<div class="card"><h2>Processor, sockets and chips</h2>'+M.chrome.map(function(l){return '<div>'+esc(l)+'</div>'}).join("")+'</div>';
}
function tCity(){
 var h='<div class="grid"><div class="card"><h2>Crew</h2>'+(M.crew.length?M.crew.map(function(c){return '<div class="line"><span style="flex:1">'+esc(c.Name)+'</span><span class="mut">'+esc(c.Class)+(c.Out?' (out)':'')+' &middot; loyalty '+c.Loyalty+' &middot; burnout '+c.Burnout+'</span></div>'}).join(""):'<div class="mut">Nobody rides with you yet. The noodle bar is where crews are found.</div>')+'</div>';
 h+='<div class="card"><h2>The factions</h2>'+M.standing.map(function(f){var w=Math.round(Math.abs(f.Value)/2);
  return '<div class="line" data-hover="'+esc(f.Name.toLowerCase())+'"><span style="flex:1">'+esc(f.Name)+ic(f.Name)+'</span><span style="width:160px;position:relative;height:12px;background:#14201e;border:1px solid var(--gunhi)"><i style="position:absolute;top:0;bottom:0;'+(f.Value>=0?'left:50%':'right:50%')+';width:'+w+'%;background:'+(f.Value>=0?'var(--green)':'var(--red)')+'"></i><i style="position:absolute;left:50%;top:-2px;bottom:-2px;width:1px;background:var(--amber)"></i></span><span class="v">'+sg(f.Value)+'</span><span class="mut" style="width:80px">'+esc(f.Rank||"Unknown")+'</span></div>'}).join("")+'</div></div>';
 return h;
}
function tStory(){
 var n=M.achievements.filter(function(a){return a.on}).length;
 return '<div class="grid"><div class="card"><h2>The story so far</h2>'+M.recap.map(function(l){return '<p style="margin:0 0 8px">'+esc(l)+'</p>'}).join("")+'</div>'+
 '<div class="card"><h2>Achievements <em>// '+n+' of '+M.achievements.length+'</em></h2>'+M.achievements.map(function(a){return '<span class="ach'+(a.on?'':' off')+'" data-text="'+esc(a.name+': '+a.text)+'">'+esc(a.name)+'</span>'}).join("")+'</div></div>';
}
function tRef(){
 var h='<div class="card"><h2>Look something up</h2><div class="row"><input id="lk" type="text" list="lkl" style="flex:1;min-width:240px" placeholder="Type a skill, program, ICE, term or manual page"><button data-a="lookup" class="main">Open</button></div><datalist id="lkl">'+
 Object.keys(M.gloss).sort().map(function(k){return '<option value="'+esc(M.gloss[k].t)+'">'}).join("")+'</datalist><p class="mut">Click any chip, or any (i) on the sheet, for the card.</p></div>';
 Object.keys(M.refs).forEach(function(sec){h+='<div class="card"><h2>'+esc(sec)+'</h2>'+M.refs[sec].map(function(k){return '<span class="refchip" data-info="'+esc(k)+'" data-hover="'+esc(k)+'">'+esc(M.gloss[k].t)+'</span>'}).join("")+'</div>'});
 return h;
}
function tDice(){
 var opts='<option value="0">(no modifier)</option>'+M.attrs.map(function(a){return '<option value="'+a.mod+'">'+esc(a.name)+' '+sg(a.mod)+'</option>'}).join("");
 return '<div class="grid"><div class="card"><h2>The d20'+ic("d20 check")+'</h2><div class="row"><div><span class="lbl">Attribute</span><br><select id="dattr">'+opts+'</select></div>'+
 '<div><span class="lbl">Bonus</span><br><input id="dbonus" type="number" value="0" style="width:70px"></div><div><span class="lbl">DC</span><br><input id="ddc" type="number" value="12" style="width:70px"></div>'+
 '<div><span class="lbl">Mode</span><br><select id="dmode"><option value="n">Normal</option><option value="a">Advantage</option><option value="d">Disadvantage</option></select></div></div>'+
 '<div class="row" style="margin-top:10px"><button class="main" data-a="roll">Roll d20</button>'+[4,6,8,10,12,100].map(function(d){return '<button data-die="'+d+'">d'+d+'</button>'}).join("")+'<button data-a="clear">Clear log</button></div></div>'+
 '<div class="card"><h2>Roll log</h2><div id="log"></div></div></div>';
}
function tNotes(){var v="";try{v=localStorage.getItem(KEY+"-notes")||""}catch(e){}
 return '<div class="card"><h2>Notes <em>// kept in this browser</em></h2><textarea id="notes" placeholder="Contacts, leads, what Marrow said, which ICE bit you...">'+esc(v)+'</textarea></div>'}
function tPrint(){return '<div class="card"><h2>The paper sheet <em>// two Letter pages</em></h2><div class="row" style="margin-bottom:10px"><button class="main" data-a="print">Print / Save as PDF</button><span class="mut">Prints the two pages below, not this page.</span></div><iframe id="paper"></iframe></div>'}
var LOG=[];try{LOG=JSON.parse(localStorage.getItem(KEY+"-log")||"[]")}catch(e){}
function logLine(t){LOG.unshift(t);LOG=LOG.slice(0,80);try{localStorage.setItem(KEY+"-log",JSON.stringify(LOG))}catch(e){}renderLog()}
function renderLog(){var l=$("#log");if(l)l.innerHTML=LOG.map(function(t){return '<div>'+t+'</div>'}).join("")}
function d(n){return 1+Math.floor(Math.random()*n)}
function rollD20(label,m,dc,mode){
 var a=d(20),b=d(20),r=mode==="a"?Math.max(a,b):mode==="d"?Math.min(a,b):a,tot=r+m;
 var how=mode==="n"?"d20 "+r:(mode==="a"?"advantage ":"disadvantage ")+a+" / "+b;
 var verdict=dc?(tot>=dc?' <b class="hit">MEETS DC '+dc+'</b>':' <b class="miss">UNDER DC '+dc+'</b>'):"";
 if(r===20)verdict+=' <b class="hit">NATURAL 20</b>';if(r===1)verdict+=' <b class="miss">NATURAL 1</b>';
 logLine(esc(label)+": "+how+" "+sg(m)+" = <b>"+tot+"</b>"+verdict)}
function render(){renderTop();renderNav();
 var fn={runner:tRunner,skills:tSkills,deck:tDeck,chrome:tChrome,city:tCity,story:tStory,ref:tRef,dice:tDice,notes:tNotes,print:tPrint}[tab]||tRunner;
 $("#main").innerHTML=fn();renderLog();
 if(tab==="print"){var f=$("#paper");f.srcdoc=PAPER}
 var n=$("#notes");if(n)n.addEventListener("input",function(){try{localStorage.setItem(KEY+"-notes",n.value)}catch(e){}})}
function showPop(k){var g=gk(k);if(!g)return;$("#ptitle").textContent=g.t;$("#pkind").textContent=g.k;$("#pbody").textContent=g.s;$("#pop").classList.add("on")}
function hidePop(){$("#pop").classList.remove("on")}
document.addEventListener("click",function(e){
 var t=e.target.closest("[data-info]");if(t){e.stopPropagation();showPop(t.getAttribute("data-info"));return}
 if(e.target.id==="pop"||e.target.id==="pclose"){hidePop();return}
 var b=e.target.closest("[data-tab]");if(b){tab=b.getAttribute("data-tab");try{localStorage.setItem(KEY+"-tab",tab)}catch(x){}render();window.scrollTo(0,0);return}
 var r=e.target.closest("[data-roll]");if(r){var p=r.getAttribute("data-roll").split(":"),m=0,label="";
  if(p[0]==="attr"){var a=M.attrs.filter(function(x){return x.id===p[1]})[0];m=a.mod;label=a.name}
  else{var s=M.skills.filter(function(x){return x.name===p.slice(1).join(":")})[0];m=s.rank;label=s.name+" (rank)"}
  rollD20(label,m,0,"n");if(tab!=="dice"){var top=$("#top");top.style.boxShadow="0 0 0 2px var(--amber)";setTimeout(function(){top.style.boxShadow=""},350);
   var last=LOG[0];showToast(last)}return}
 var a=e.target.closest("[data-a]");if(a){var w=a.getAttribute("data-a");
  if(w==="lookup"){var v=$("#lk").value.trim().toLowerCase();var key=Object.keys(M.gloss).filter(function(k){return k===v||M.gloss[k].t.toLowerCase()===v})[0];if(key)showPop(key)}
  if(w==="roll"){var sel=$("#dattr");rollD20(sel.options[sel.selectedIndex].text,Number(sel.value)+Number($("#dbonus").value||0),Number($("#ddc").value||0),$("#dmode").value)}
  if(w==="clear"){LOG=[];logLine("(log cleared)")}
  if(w==="print"){var f=$("#paper");if(f&&f.contentWindow)f.contentWindow.print()}
  return}
 var dd=e.target.closest("[data-die]");if(dd){var n=Number(dd.getAttribute("data-die"));logLine("d"+n+": <b>"+d(n)+"</b>")}
},true);
document.addEventListener("keydown",function(e){if(e.key==="Escape")hidePop();if(e.key==="Enter"&&e.target.id==="lk"){var b=document.querySelector("[data-a=lookup]");b&&b.click()}});
// hover cards (owner 13:23: hovering a program showed nothing): anything with data-hover shows its glossary card's summary
// beside the mouse; data-text shows its own words; a click on an (i) or a chip still opens the full card
var tipEl=null;
function tipShow(e,html){if(!tipEl){tipEl=document.createElement("div");tipEl.id="hovertip";tipEl.style.cssText="position:fixed;z-index:70;max-width:380px;background:#0a0f0c;border:1px solid #43e3ff;color:#e9d3a2;padding:8px 11px;font-size:13px;line-height:1.4;pointer-events:none;box-shadow:0 4px 18px #000c";document.body.appendChild(tipEl)}
 tipEl.innerHTML=html;tipEl.style.display="block";var x=e.clientX+16,y=e.clientY+18;var w=tipEl.offsetWidth,h=tipEl.offsetHeight;
 if(x+w>innerWidth-8)x=e.clientX-w-12;if(y+h>innerHeight-8)y=e.clientY-h-12;tipEl.style.left=x+"px";tipEl.style.top=y+"px"}
function tipHide(){if(tipEl)tipEl.style.display="none"}
document.addEventListener("mousemove",function(e){var t=e.target.closest("[data-hover],[data-text]");if(!t){tipHide();return}
 var txt=t.getAttribute("data-text");if(txt){tipShow(e,esc(txt));return}
 var g=gk(t.getAttribute("data-hover"));if(!g){tipHide();return}
 var s=g.s.length>420?g.s.slice(0,420)+"...":g.s;tipShow(e,'<b style="color:#ffc56a">'+esc(g.t)+'</b> <span style="color:#43e3ff;font-size:11px">'+esc(g.k)+'</span><br>'+esc(s).replace(/\n/g,"<br>")+(t.getAttribute("data-extra")?'<br><span style="color:#43e3ff">'+esc(t.getAttribute("data-extra"))+'</span>':''))});
document.addEventListener("mouseleave",tipHide);
var toastT=null;
function showToast(html){var t=$("#toast");if(!t){t=document.createElement("div");t.id="toast";t.style.cssText="position:fixed;right:16px;bottom:16px;background:#0a0f0c;border:2px solid #ffc56a;padding:10px 14px;z-index:60;max-width:420px";document.body.appendChild(t)}
 t.innerHTML=html;t.style.display="block";clearTimeout(toastT);toastT=setTimeout(function(){t.style.display="none"},3500)}
render();
</script></body></html>
"""


def build(game, font_path=''):
    from . import sheet
    m = model(game)
    css, pages = sheet.build_print(game, font_path)
    paper = ('<!doctype html><html><head><meta charset="utf-8"><style>%s</style></head><body>%s</body></html>' % (css, pages))
    state = game['State']
    face = sheet.face_svg(state, dossier_model(game)['Implants'], dossier_model(game)['Outfit'], 200)

    def js(value):
        return json.dumps(value, ensure_ascii=False).replace('</', '<\\/')
    return (PAGE.replace('__TITLE__', html.escape('%s - Split Horizon character sheet' % m['handle']))
                .replace('__FONT__', font_path)
                .replace('__MODEL__', js(m))
                .replace('__FACE__', js(face))
                .replace('__PAPER__', js(paper)))
