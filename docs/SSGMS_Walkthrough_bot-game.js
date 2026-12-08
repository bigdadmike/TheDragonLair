const {chromium}=require('playwright');const fs=require('fs');
const J=[];const say=(t)=>{J.push(t);console.log(t)};
const strip=s=>String(s).replace(/<[^>]+>/g,'');
(async()=>{
fs.rmSync('prof_game',{recursive:true,force:true});fs.cpSync('prof_bak','prof_game',{recursive:true});
const ctx=await chromium.launchPersistentContext('./prof_game',{viewport:{width:1366,height:850}});
const sh=ctx.pages()[0]||await ctx.newPage(), pt=await ctx.newPage(), tr=await ctx.newPage();
for(const p of [sh,pt,tr]){p.on('pageerror',e=>say('PAGEERROR '+e.message));p.on('dialog',d=>{say('DIALOG '+d.message().slice(0,120));d.accept()})}
const U=f=>'file://'+process.cwd()+'/tools/'+f;
await sh.goto(U('SSGMS_DM_Shield.html'));await pt.goto(U('SSGMS_Party_Tracker.html'));await tr.goto(U('SSGMS_Campaign_Tracker.html'));
const shot=async(p,n,full)=>{await p.bringToFront();await p.screenshot({path:'shots/'+n+'.png',fullPage:!!full})};
const tab=async(p,t)=>{await p.locator(`[data-tab=${t}]`).first().click();await p.waitForTimeout(150)};
// --- Shield helpers
const S=()=>sh.evaluate(()=>JSON.parse(JSON.stringify({combat:S.combat,turn:S.turn,round:S.round,log:S.log,party:S.party.map(p=>p.n)})));
let lastTop=null;
const newLogs=async()=>{const s=await S();const out=[];for(const l of s.log){if(l===lastTop)break;out.push(strip(l))}lastTop=s.log[0];return out.reverse()};
const slog=async(t)=>{await tab(sh,'notes');await sh.fill('#slin',t);await sh.click('[data-a=sladd]');await tab(sh,'combat')};
const qcheck=async(pcIdx,kind,dc)=>{await sh.selectOption('#dm-qpc',String(pcIdx));await sh.selectOption('#dm-qkind',kind);await sh.fill('#dm-qdc',String(dc||''));await sh.click('[data-a=dm-qroll]');await sh.waitForTimeout(200);const l=(await newLogs()).pop()||'';const m=/=\s*(-?\d+)/.exec(l);return {line:l,total:m?Number(m[1]):null}};
// --- setup: Merrin into the Shield's party
await tab(sh,'party');await sh.locator('textarea').first().fill(fs.readFileSync('merrin.json','utf8'));await sh.click('[data-a=import]');await sh.waitForTimeout(300);await sh.evaluate(()=>window.scrollTo(0,0));await shot(sh,'g01_shield_party');
const party=(await S()).party;say('PARTY in the Shield: '+party.join(', '));
const idx=n=>party.findIndex(x=>x.indexOf(n)===0);
await tab(sh,'notes');await shot(sh,'g02_shield_notes_before');await tab(sh,'combat');await newLogs();
const clock=async(n,t)=>{say(`TURN ${n} of 8: ${t}`);await slog(`Turn ${n}/8: ${t}`)};

const WHO={Vaelen:'vaelen',Kaelen:'kaelen',Torin:'torin',Vespera:'vespera',Merrin:'imp-'};
const sel=n=>WHO[n]==='imp-'?"[data-who^='imp-']":`[data-who=${WHO[n]}]`;
const toasts=()=>pt.evaluate(()=>[...document.body.children].filter(e=>e.tagName==='DIV'&&/d20 \[/.test(e.textContent)&&e.textContent.length<200).map(e=>e.textContent.trim()));
const ptRoll=async(n,skill)=>{await pt.bringToFront();await pt.locator(sel(n)).first().click();await tab(pt,'sheet');await pt.locator(`[data-roll='skill:${skill}']`).first().click();await pt.waitForTimeout(300);const L=(await toasts()).filter(x=>x.indexOf(skill+':')===0);const tx=L[L.length-1]||'';const m=/d20 \[(\d+)\] ([+-]\d+) = (-?\d+)/.exec(tx);return m?{line:n+', '+tx,d:Number(m[1]),total:Number(m[3])}:{line:'? '+tx,total:null}};
const ptInit=async(n)=>{await pt.bringToFront();await pt.locator(sel(n)).first().click();await tab(pt,'combat');await pt.locator('[data-a=startcombat]').first().click();await pt.waitForTimeout(300);const L=await toasts();const tx=L[L.length-1]||'';const m=/d20 \[(\d+)\] ([+-]\d+) = (-?\d+)/.exec(tx);if(/nitiative/.test(tx)&&m)return {line:tx,total:Number(m[3])};const v=await pt.evaluate(()=>{const i=[...document.querySelectorAll('input')].find(e=>e.offsetParent&&/init/i.test((e.closest('div')||{}).innerText||''));return i?i.value:''});return {line:'(read from the sheet) initiative '+v+' / toast: '+tx,total:Number(v)||0}};
let fightResult='none',fightSeen=false;
async function runFight(label,P){
 await sh.bringToFront();
 say('  '+label+' Roll initiative.');
 await sh.bringToFront();await tab(sh,'combat');
 // add four PCs
 await tab(sh,'party');for(const n of ['Vaelen','Kaelen','Torin','Merrin']){await tab(sh,'party');const pid=await sh.evaluate(n=>S.party.find(p=>p.n.indexOf(n)===0).id,n);await sh.locator(`[data-a=pinit][data-id=${pid}]`).click();await sh.waitForTimeout(150)}
 await tab(sh,'monsters');await sh.selectOption('#ob-sel','13');await sh.fill('#ob-n','3');await sh.evaluate(()=>window.scrollTo(0,0));await shot(sh,P+'g05_monsters_ourbeasts');await sh.click('[data-a=ob-add]');await sh.waitForTimeout(250);
 await tab(sh,'combat');await newLogs();
 let st=await S();const cid=n=>st.combat.find(c=>c.n.indexOf(n)===0).id;
 for(const n of ['Vaelen','Kaelen','Torin','Merrin']){const q=await ptInit(n);const id=cid(n);await sh.bringToFront();await sh.locator(`input[data-f=init][data-id=${id}]`).fill(String(q.total));await sh.locator(`input[data-f=init][data-id=${id}]`).dispatchEvent('change');say(`  ${n} rolls initiative on their own sheet: ${q.line}`)}
 await sh.click('[data-a=sort]');await sh.waitForTimeout(150);await sh.click('[data-a=startc]');await sh.waitForTimeout(250);await newLogs();
 await sh.evaluate(()=>window.scrollTo(0,0));await shot(sh,P+'g06_combat_start',true);
 const KIT={Vaelen:{hit:5,dmg:7,n:3,slots:2,alt:{hit:5,dmg:5,n:1},str:-1,what:'Scorching Ray, three rays'},Kaelen:{hit:5,dmg:7,n:1,str:1,what:'longbow'},Torin:{hit:5,dmg:10,n:1,str:3,what:'greatsword',graze:3,surge:1},Merrin:{hit:5,dmg:13,n:1,str:-1,what:'shortbow with Sneak Attack'}};
 const setN=async(id,v)=>{await sh.fill('#'+id,String(v));await sh.locator('#'+id).dispatchEvent('change')};
 const focus=async(id)=>{await sh.selectOption('#fc-sel',id);await sh.waitForTimeout(120)};
 const act=async(a)=>{await sh.locator(`[data-a=${a}]`).first().click();await sh.waitForTimeout(150)};
 let webbed=false,shotFocus=false,shotNow=false,potions=2,rounds=0,gone=[];
 for(let guard=0;guard<80;guard++){
  st=await S();const foes=st.combat.filter(c=>c.side==='foe'&&c.hp>0),pcs=st.combat.filter(c=>c.side!=='foe'&&c.hp>0);
  if(!foes.length){fightResult='won';break} if(!pcs.length){fightResult='lost';break} if(st.round>10){fightResult='stalled';break}
  const c=st.combat.find(x=>x.id===st.turn);if(!c){say('  no actor at turn '+st.turn);break}
  if(st.round!==rounds){rounds=st.round;say(`  -- Round ${rounds}`)}
  if(c.hp<=0){await act('next');continue}
  await focus(c.id);
  if(c.side==='foe'){
   if(c.hp*2<=c.max){await act('fc-now');const l=(await newLogs()).pop();say('   '+l);if(!shotNow){await sh.evaluate(()=>window.scrollTo(0,0));await shot(sh,P+'g08_what_now');shotNow=true}
     say(`   DM: ${c.n} goes up into the web and is out of the fight.`);gone.push(c.n);await act('next');
     await sh.locator(`xpath=//input[@id='amt${c.id}']/following::button[normalize-space()='x'][1]`).click();await sh.waitForTimeout(200);await newLogs();continue}
   const stuck=pcs.find(p=>p.cond&&p.cond.Restrained);const tg=stuck||pcs.find(p=>p.n.indexOf('Torin')===0)||pcs[0];
   await sh.selectOption('#fc-tgt',tg.id);const before=tg.hp;await act(stuck?'fc-attack-adv':'fc-attack');for(const l of await newLogs())say('   '+l);
   const s2=await S();const now=s2.combat.find(x=>x.id===tg.id);
   if(now.hp<before&&!webbed&&now.hp>0){webbed=true;await focus(tg.id);await sh.selectOption('#fc-cond','Restrained');await act('fc-cond');for(const l of await newLogs())say('   '+l+' (the web)')}
  }else{
   const name=Object.keys(KIT).find(k=>c.n.indexOf(k)===0),k=KIT[name];
   const downed=st.combat.find(p=>p.side!=='foe'&&p.hp<=0);
   if(c.cond&&c.cond.Restrained){await setN('fc-sv',k.str);await setN('fc-dc',11);const pre=(await S()).log[0];await act('fc-save');const l=(await newLogs()).pop()||'';say('   '+name+' tears at the web: '+l);if(/SAVED/.test(l)){await sh.selectOption('#fc-cond','Restrained');await act('fc-cond');for(const x of await newLogs())say('   '+x)}}
   else if(name==='Merrin'&&downed&&potions>0){potions--;await focus(downed.id);await setN('fc-amt',7);await act('fc-heal');for(const l of await newLogs())say('   Merrin pours a potion into '+downed.n+': '+l)}
   else{
    const tg=foes.slice().sort((a,b)=>a.hp-b.hp)[0];let kit=k;if(name==='Vaelen'){if(k.slots>0)k.slots--;else kit=k.alt}
    let swings=(name==='Torin'&&k.surge>0)?(k.surge--,2):1;
    for(let s=0;s<swings;s++){const b=(await S()).combat.find(x=>x.id===tg.id);if(!b||b.hp<=0)break;
     await setN('fc-hit',kit.hit);await setN('fc-dmg',kit.dmg);await setN('fc-n',kit.n);await sh.selectOption('#fc-tgt',tg.id);
     if(!shotFocus){await sh.evaluate(()=>window.scrollTo(0,0));await shot(sh,P+'g07_focus_tray_before');}
     await act('fc-attack');for(const l of await newLogs())say('   '+(name==='Vaelen'&&kit===k?'[Scorching Ray] ':s?'[Action Surge] ':'')+l);
     if(!shotFocus){await sh.evaluate(()=>window.scrollTo(0,0));await shot(sh,P+'g07b_focus_tray_after',true);shotFocus=true}
     const a=(await S()).combat.find(x=>x.id===tg.id);
     if(name==='Torin'&&a&&a.hp===b.hp&&a.hp>0){await sh.fill('#amt'+tg.id,'3');await sh.locator(`xpath=//input[@id='amt${tg.id}']/following::button[normalize-space()='Dmg'][1]`).click();await sh.waitForTimeout(120);await newLogs();say('   Graze: the miss still does 3 to '+tg.n+' (row Dmg button).')}
    }}
  }
  await act('next');
 }
 st=await S();say(`  FIGHT ${fightResult} in round ${st.round}. Up into the web: ${gone.join(', ')||'none'}. Party: `+st.combat.filter(c=>c.side!=='foe').map(c=>`${c.n} ${c.hp}/${c.max}`).join(', '));
 await sh.evaluate(()=>window.scrollTo(0,0));await shot(sh,P+'g09_combat_end',true);
 
 fs.writeFileSync('fight_state.json',JSON.stringify(st.combat));
 await act('endc');

 return fightResult}
// ===== THE FLOOD AT LORGATE =====
say('== The flood at Lorgate. Five bots at the table: Vaelen (sorcerer), Kaelen (ranger), Torin (fighter), Vespera (cleric), Merrin (rogue). Every bot rolls on its own sheet in the Party Tracker; the DM runs the foes and the clock in the Shield.');
const done={bridge:false,mill:false,chapel:false,steading:false,levee:false};let wynnHurt=false,carried=false;
let t=1;let lines=[];
let r=await ptRoll('Torin','Athletics');say('  T1 Torin at the cart, Athletics DC 13: '+r.line);await pt.evaluate(()=>window.scrollTo(0,0));await shot(pt,'g04_pt_skillroll');
done.bridge=true;
if(r.total>=18){await clock(1,'The bell. All five run to the bridge; Torin heaves the cart clear in one go (beat the DC by 5). Nine cross.');t=2}
else if(r.total>=13){await clock(1,'The bell. All five run to the bridge.');await clock(2,'Torin clears the cart. Nine people cross.');t=3}
else{await clock(1,'The bell. All five run to the bridge.');await clock(2,'Torin cannot shift it. Merrin cuts the traces: the cart is lost, nine people cross.');t=3}
say('  Bots decide: split. Vespera to the chapel (a priest to a priest), then the levee. The other four to the mill, then the far steading (rumour 3).');
const TRY={chapel:[['Vespera','Persuasion',13,'asks Runa Applegarth to open the door'],['Vespera','Intimidation',13,'tells Runa Applegarth what the town will remember']],
 mill:[['Vaelen','Persuasion',16,'talks to the miller'],['Torin','Athletics',13,'picks the miller up']],
 levee:[['Vespera','Athletics',13,'and Hesta Reed cut the bank'],['Vespera','Athletics',13,'and Hesta Reed dig again']],
 steading:[['Kaelen','Medicine',11,'splints Wynn Marsh']]};
const G=[{name:'Vespera',todo:['chapel','levee'],at:null,state:'go',tries:0,free:false},{name:'The four',todo:['mill','steading'],at:null,state:'go',tries:0,free:false}];
let pathDue=false,pathDone=false,fought=false;
for(;t<=8;t++){const ev=[];
 for(const g of G){
  let moved=false;
  for(let step=0;step<2;step++){
  if(g.state==='path'){ if(!pathDone){pathDone=true;const q=await ptRoll('Kaelen','Animal Handling');say(`  T${t} three giant spiders on the only path. Kaelen tries to give them the path, Animal Handling DC 13: `+q.line);
     if(q.total>=13){ev.push('The four: Kaelen talks the spiders off the path; nobody draws')}
     else{fought=true;await slog(`Turn ${t}/8: spiders on the only path. Fight.`);const fr=await runFight('It fails.','');ev.push('The four: the fight on the path, '+fr)}}
    g.state='go';break}
  if(g.state==='go'){ if(!g.todo.length){const back=Object.keys(done).filter(k=>!done[k]&&k!=='steading');const pick=back[0];if(pick&&t<8){g.todo.push(pick);g.rev=true}else{break}}
    g.at=g.todo[0];g.tries=0;g.state='deal';ev.push(`${g.name} reach${g.name==='Vespera'?'es':''} the ${g.at}`);if(g.free){g.free=false;continue}break}
  if(g.state==='deal'){const REV={chapel:['Vaelen','Persuasion',13,'talks to Runa Applegarth'],levee:['Torin','Athletics',13,'takes the spade at the levee'],mill:['Vespera','Persuasion',16,'talks to the miller']};const tr2=TRY[g.at];const [who,skill,dc,what]=(g.rev&&g.name==='The four'||g.rev&&g.at==='mill')?REV[g.at]:tr2[Math.min(g.tries,tr2.length-1)];if(done[g.at]){g.todo.shift();g.state='go';break}const q=await ptRoll(who,skill);g.tries++;const ok=q.total>=dc;
    say(`  T${t} ${who} ${what}, ${skill} DC ${dc}: ${q.line} -> ${ok?'yes':'no'}`);
    if(g.at==='steading'){done.steading=true;wynnHurt=!ok;ev.push('Far steading: Wynn Marsh is '+(ok?'splinted and carried':'moved badly, carried all the same'));g.todo.shift();g.state='path';break}
    if(ok){done[g.at]=true;if(g.at==='mill'&&who==='Torin')carried=true;ev.push({chapel:'Chapel: the benches go out of the window; the door is open',mill:'Mill: '+(carried?'the miller is carried out, cursing':'the miller comes')+'; six down the ladder',levee:'Levee: Vespera chose to cut the bank; it goes where she meant'}[g.at]);g.todo.shift();g.state='go';if(q.total>=dc+5)g.free=true;break}
    const left=8-t,need=2*(g.todo.length-1);
    if((g.tries<2&&left-1>=need)||g.todo.length===1){ev.push(`${g.at}: no. They try another way`);break}
    ev.push(`${g.at}: no. ${g.name} move${g.name==='Vespera'?'s':''} on`);g.todo.shift();g.state='go';break}
  }}
 if(ev.length)await clock(t,ev.join('. ')+'.');else await clock(t,'They carry, and count heads.');
}
const mill=done.mill,chapel=done.chapel,wynn=!wynnHurt&&done.steading,levee=done.levee,fight=fought;
if(!fought&&process.env.DRILL){say('== DRILL (not part of the game): the spider fight the party talked its way past, run once to show the Shield in a fight.');await runFight('DRILL.','d_')}
const saved=[true,mill,chapel,done.steading,levee];const n=saved.filter(Boolean).length;
const ending=n===5?'Everyone counted at dawn. The town is smaller and it is all there.':n>=3?'Most. The party will be told the names of the others, kindly, more than once.':'The water takes more than it leaves.';
say(`DAWN (turn 8): bridge yes, mill ${mill?'yes':'no'}, chapel ${chapel?'yes':'no'}, far steading ${done.steading?(wynn?'yes':'yes, hurt in the carrying'):'not reached'}, levee ${levee?'cut clean':'failed'}. ${ending}`);
await slog('Dawn: '+ending+' Lorgate gives 375 gp in small coin and work: 75 each.');
await tab(sh,'notes');await sh.evaluate(()=>window.scrollTo(0,0));await shot(sh,'g10_session_log',true);
// ===== after the game: the players' own sheets
const fin=fs.existsSync('fight_state.json')&&fight?JSON.parse(fs.readFileSync('fight_state.json')):[];
await pt.bringToFront();
const who={Vaelen:'vaelen',Kaelen:'kaelen',Torin:'torin',Sister:'vespera',Merrin:'imp-'};if(!fight)fin.length=0;
for(const [n,w] of Object.entries(who)){await pt.locator(w==='imp-'?"[data-who^='imp-']":`[data-who=${w}]`).first().click();await pt.waitForTimeout(120);
 const c=fin.find(x=>x.n.indexOf(n)===0);if(c&&c.hp<c.max){await pt.fill('#amt',String(c.max-c.hp));await pt.click('[data-a=dmg]');await pt.waitForTimeout(100)}
 await tab(pt,'sheet');await pt.fill('#pamt','75');await pt.selectOption('#pden','gp').catch(()=>{});await pt.click('[data-a=padd]');await pt.waitForTimeout(100);
 if(n==='Torin'){await pt.evaluate(()=>window.scrollTo(0,0));await shot(pt,'g11_pt_after_torin')}}
say('AFTER: each player marks their own damage and 75 gp on their sheet in the Party Tracker.');
await tab(pt,'combat');await pt.locator('[data-a=short]').first().click().catch(()=>{});await pt.waitForTimeout(200);await pt.evaluate(()=>window.scrollTo(0,0));await shot(pt,'g12_pt_short_rest');
// ===== the world moves on
await tr.bringToFront();await tr.reload();await tr.waitForTimeout(300);
await tr.fill('#note','The flood at Lorgate: '+ending);await tr.click('#add');await tr.locator('[data-day="1"]').click();await tr.waitForTimeout(300);await shot(tr,'g13_tracker_nextday',true);
await tr.locator('[data-t=Log]').click();await tr.waitForTimeout(200);await shot(tr,'g14_tracker_log');
say('WORLD: logged in the Campaign Tracker; a day passes.');
fs.writeFileSync('journal.txt',J.join('\n'));await ctx.close()})().catch(e=>{console.log('CRASH',e.message);fs.writeFileSync('journal.txt',J.join('\n'));process.exit(1)});
