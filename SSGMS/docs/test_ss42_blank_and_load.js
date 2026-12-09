// SS-42 check (NetRunner 12-08): a NEW DM Shield starts blank; "Load Lethchauntos" puts the sample back; a saved screen loads as before;
// scene card 3 says whose ward-stone. Run beside a copy of SSGMS_DM_Shield.html named shield.html: node test_ss42_blank_and_load.js
// Needs Node and Playwright with Chromium. Every tab is opened and every button on the Data and Notes tabs that is safe is pressed.
const { chromium } = require('playwright');
const file = 'file://' + process.cwd() + '/' + (process.argv[2] || 'shield.html');
(async () => {
  const b = await chromium.launch(); const ctx = await b.newContext({viewport:{width:1300,height:900}}); const p = await ctx.newPage();
  const errs = []; p.on('pageerror', e => errs.push(String(e))); p.on('console', m => { if (m.type()==='error' && !/Failed to load resource|net::/.test(m.text())) errs.push(m.text()); });
  p.on('dialog', d => d.accept());
  await p.goto(file); await p.waitForTimeout(1200);
  const out = {};
  out.newIsBlank = await p.evaluate(() => ({party:S.party.length, encs:(S.encs||[]).length, cards:S.camp.cards.length, session:S.notes.session, sample:S.sample||null, blank:typeof isBlank==='function'?isBlank():'n/a'}));
  await p.evaluate(() => { S.tab = 'notes'; render(); }); await p.waitForTimeout(300);
  out.hintOnNotes = !!(await p.$('#dm-blank-hint')); out.sceneCardsWhenBlank = !!(await p.$('#dm-scene-cards'));
  await p.click('#dm-blank-hint [data-a="loadleth"]'); await p.waitForTimeout(300);
  out.afterLoad = await p.evaluate(() => ({party:S.party.length, encs:S.encs.length, cards:S.camp.cards.length, sample:S.sample, session:S.notes.session.slice(0,40)}));
  await p.evaluate(() => { S.tab = 'notes'; render(); }); await p.waitForTimeout(300);
  out.scene3 = await p.$eval('#dm-scene-cards', e => (e.innerText.match(/Scene 3[^\n]*/)||[''])[0]).catch(e => 'ERR '+e);
  out.noEmptyName = !(await p.content()).includes("restores 's ward") && !(await p.content()).includes(">'s ancient");
  // a saved screen loads as before
  await p.reload(); await p.waitForTimeout(1000);
  out.reloadKeepsSample = await p.evaluate(() => ({party:S.party.length, sample:S.sample}));
  // reset gives blank again
  await p.evaluate(() => { S.tab = 'data'; render(); }); await p.waitForTimeout(200);
  out.dataHasButton = !!(await p.$('[data-a="loadleth"]'));
  await p.click('[data-a="reset"]'); await p.waitForTimeout(300);
  out.afterReset = await p.evaluate(() => ({party:S.party.length, blank:isBlank()}));
  await p.evaluate(() => { S.tab = 'data'; render(); }); await p.waitForTimeout(200);
  await p.click('[data-a="loadleth"]'); await p.waitForTimeout(300);
  out.dataLoad = await p.evaluate(() => S.party.length);
  // every tab once
  out.tabs = [];
  for (const t of await p.evaluate(() => TABS.map(x => x[0]))) { await p.evaluate(tt => { S.tab = tt; render(); }, t); await p.waitForTimeout(120); out.tabs.push(t); }
  await p.evaluate(() => { S.tab = 'notes'; render(); }); await p.waitForTimeout(200); await p.screenshot({path:'notes_after_load.png'});
  await p.evaluate(() => { localStorage.clear(); }); await p.reload(); await p.waitForTimeout(1000);
  await p.evaluate(() => { S.tab = 'notes'; render(); }); await p.waitForTimeout(300); await p.screenshot({path:'notes_new_blank.png'});
  out.errs = errs; console.log(JSON.stringify(out, null, 1)); await b.close();
})();
