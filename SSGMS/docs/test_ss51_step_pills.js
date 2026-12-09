// SS-51 check (Shakespeare 2026-12-08): each Character Forge step pill takes you to its part of the sheet and marks itself active.
// Run beside a copy of SSGMS_Character_Forge.html named cf.html: node test_ss51_step_pills.js
const { chromium } = require('playwright');
(async () => {
  const b = await chromium.launch(); const p = await b.newPage({viewport:{width:1300,height:800}});
  const errs = []; p.on('pageerror', e => errs.push(String(e)));
  await p.goto('file://' + process.cwd() + '/cf.html'); await p.waitForTimeout(1500);
  const o = {steps: []};
  for (const n of [4, 2, 3, 1]) {
    const pill = await p.$('.step-pill[data-step="' + n + '"]'); if (!pill) { o.steps.push({n, pill: false}); continue; }
    await pill.click(); await p.waitForTimeout(700);
    o.steps.push(await p.evaluate(n => ({n, focus: document.activeElement && document.activeElement.id,
      active: [...document.querySelectorAll('.step-pill.active')].map(x => x.getAttribute('data-step')).join(','), state: CF_STATE.step}), n));
  }
  o.pass = o.steps.every(s => s.active === String(s.n) && s.state === s.n && s.focus && s.focus.startsWith('cf-')) && errs.length === 0;
  o.errs = errs; console.log(JSON.stringify(o)); await b.close();
})();
