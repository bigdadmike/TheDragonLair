// SS-08 check (Shakespeare 2026-12-08): the DM Shield's empty-box buttons now say what they need.
// Run beside a copy of SSGMS_DM_Shield.html named shield.html: node test_ss08_shield_empty_boxes.js
// Needs Node and Playwright with Chromium. Results 12-08 17:35: all four say their line; no page errors.
const { chromium } = require('playwright');
(async () => {
  const b = await chromium.launch(); const p = await b.newPage({viewport:{width:1300,height:900}});
  const errs = []; p.on('pageerror', e => errs.push(String(e))); p.on('console', m => { if (m.type()==='error') errs.push(m.text()); });
  await p.goto('file://' + process.cwd() + '/shield.html'); await p.waitForTimeout(1500);
  const out = {};
  out.qpc = await p.$eval('#dm-qpc', s => s.options[0] && s.options[0].text).catch(e => 'ERR ' + e);
  await p.click('[data-a="dm-qroll"]'); out.qroll = await p.$eval('[data-a="dm-qroll"]', b => b.textContent);
  await p.waitForTimeout(2700); out.qrollAfter = await p.$eval('[data-a="dm-qroll"]', b => b.textContent);
  // add a foe
  await p.fill('#an', 'Goblin'); await p.click('[data-a="addc"]'); await p.waitForTimeout(300);
  const dmg = await p.$('button[data-a="dmg"]'); out.hasDmg = !!dmg;
  if (dmg) { const id = await dmg.getAttribute('data-id'); await dmg.click(); await p.waitForTimeout(200);
    out.amtPh = await p.$eval('#amt' + id, e => e.placeholder); out.amtFocus = await p.evaluate(i => document.activeElement && document.activeElement.id, 'x');
    await p.fill('#amt' + id, '3'); const hp0 = await p.evaluate(() => S.combat[0].hp);
    await p.click('button[data-a="dmg"]'); await p.waitForTimeout(200); out.hp = [hp0, await p.evaluate(() => S.combat[0].hp)]; }
  // session log: find its tab
  await p.evaluate(() => { S.tab = 'notes'; render(); }); await p.waitForTimeout(200);
  const sl = await p.$('[data-a="sladd"]'); out.hasSl = !!sl;
  if (sl) { const n0 = await p.evaluate(() => (S.slog||[]).length); await sl.click(); await p.waitForTimeout(150);
    out.slPh = await p.$eval('#slin', e => e.placeholder); out.slFocus = await p.evaluate(() => document.activeElement.id);
    await p.fill('#slin', 'The goblin ran.'); await p.click('[data-a="sladd"]'); out.slog = [n0, await p.evaluate(() => (S.slog||[]).length)]; }
  await p.evaluate(() => { S.tab = 'combat'; render(); }); await p.waitForTimeout(200);
  await p.screenshot({ path: 'combat.png' });
  out.errs = errs; console.log(JSON.stringify(out, null, 1)); await b.close();
})();

// ---- part 2: an empty party

(async () => {
  const b = await chromium.launch(); const p = await b.newPage({viewport:{width:1300,height:900}});
  const errs = []; p.on('pageerror', e => errs.push(String(e)));
  await p.goto('file://' + process.cwd() + '/shield.html'); await p.waitForTimeout(1200);
  await p.evaluate(() => { S.party = []; var q = document.getElementById('dm-quick-check'); if (q) q.remove(); render(); });
  await p.waitForTimeout(300);
  const o = {};
  o.qpc = await p.$eval('#dm-qpc', s => s.options[0] && s.options[0].text);
  await p.click('[data-a="dm-qroll"]'); o.now = await p.$eval('[data-a="dm-qroll"]', b => b.textContent);
  await p.waitForTimeout(2700); o.after = await p.$eval('[data-a="dm-qroll"]', b => b.textContent);
  await p.screenshot({ path: 'noparty.png', clip: {x:0,y:0,width:1300,height:900} });
  o.errs = errs; console.log(JSON.stringify(o)); await b.close();
})();
