// SS-42 check (NetRunner 12-08). Run beside old.html (the Shield before SS-42) and shield.html (after): node test_ss42_old_save_opens_as_before.js
// A screen saved by the OLD Shield (before SS-42) opens in the new one exactly as it was, scene cards included.
const { chromium } = require('playwright');
(async () => {
  const b = await chromium.launch(); const ctx = await b.newContext(); const p = await ctx.newPage(); const errs = [];
  p.on('pageerror', e => errs.push(String(e))); p.on('dialog', d => d.accept());
  await p.goto('file://' + process.cwd() + '/old.html'); await p.waitForTimeout(1000);
  await p.evaluate(() => { S.notes.loot += '\nA ring from the owner.'; save(); });
  const saved = await p.evaluate(() => localStorage.getItem(KEY).length);
  await p.goto('file://' + process.cwd() + '/shield.html'); await p.waitForTimeout(1000);
  const r = await p.evaluate(() => ({party:S.party.length, encs:S.encs.length, ring:/A ring from the owner/.test(S.notes.loot), blank:isBlank(), leth:isLeth()}));
  await p.evaluate(() => { S.tab = 'notes'; render(); }); await p.waitForTimeout(300);
  r.sceneCards = !!(await p.$('#dm-scene-cards')); r.hint = !!(await p.$('#dm-blank-hint')); r.saved = saved; r.errs = errs;
  console.log(JSON.stringify(r)); await b.close();
})();
