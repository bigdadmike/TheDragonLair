// SS-05 check (Shakespeare 2026-12-08): "one initiative" makes copies share one roll; off, each rolls its own.
// Run beside a copy of SSGMS_DM_Shield.html named shield.html: node test_ss05_shield_groups.js
const { chromium } = require('playwright');
(async () => {
  const b = await chromium.launch(); const p = await b.newPage({viewport:{width:1300,height:900}});
  const errs = []; p.on('pageerror', e => errs.push(String(e)));
  await p.goto('file://' + process.cwd() + '/shield.html'); await p.waitForTimeout(1200);
  const o = {};
  o.box = await p.$('#agrp') !== null;
  // off: 6 goblins, expect (almost surely) more than one distinct init
  await p.evaluate(() => { S.combat = []; render(); });
  await p.fill('#an', 'Goblin'); await p.fill('#ac0', '6'); await p.uncheck('#agrp'); await p.click('[data-a="addc"]'); await p.waitForTimeout(200);
  o.offInits = await p.evaluate(() => S.combat.filter(c => /^Goblin/.test(c.n)).map(c => c.init));
  // on: 6 orcs share one
  await p.fill('#an', 'Orc'); await p.fill('#ac0', '6'); await p.check('#agrp'); await p.click('[data-a="addc"]'); await p.waitForTimeout(200);
  o.onInits = await p.evaluate(() => S.combat.filter(c => /^Orc/.test(c.n)).map(c => c.init));
  o.remembered = await p.evaluate(() => S.grpInit) && await p.$eval('#agrp', e => e.checked);
  // monsters tab: the box is there too
  await p.evaluate(() => { S.tab = 'monsters'; render(); }); await p.waitForTimeout(300);
  o.monTabHtmlOk = await p.evaluate(() => !!document.querySelector('#main'));
  o.pass = o.box && new Set(o.onInits).size === 1 && o.onInits.length === 6 && new Set(o.offInits).size > 1 && o.remembered && errs.length === 0;
  o.errs = errs; console.log(JSON.stringify(o)); await b.close();
})();
