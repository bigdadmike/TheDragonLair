// SS-70 check (Dexter 2026-12-09): the Character Forge's step pills go to their step (SS-51) AND, on a wide screen, the step bar stays
// in reach under the title bar as you scroll; a phone keeps its screen (the bar scrolls away). Dark theme: the light buttons are readable.
// Run beside a copy of SSGMS_Character_Forge.html named cf.html: node test_ss70_step_bar.js
const { chromium } = require('playwright');
(async () => {
  const b = await chromium.launch(); const o = {};
  for (const [w, h] of [[1280, 900], [390, 800]]) {
    const p = await b.newPage({viewport: {width: w, height: h}}); const errs = []; p.on('pageerror', e => errs.push(String(e)));
    await p.goto('file://' + process.cwd() + '/cf.html'); await p.waitForTimeout(1200);
    const steps = [];
    for (const n of [4, 2, 3, 1]) {
      await p.click('.step-pill[data-step="' + n + '"]'); await p.waitForTimeout(700);
      steps.push(await p.evaluate(n => { const bar = document.querySelector('.step-bar').getBoundingClientRect();
        return {n, active: [...document.querySelectorAll('.step-pill.active')].map(x => x.getAttribute('data-step')).join(','),
                focus: document.activeElement.id, barOnScreen: bar.bottom > 0 && bar.top < innerHeight}; }, n));
    }
    await p.click('text=Dark / Light'); await p.waitForTimeout(300);
    const dark = await p.evaluate(() => [...document.querySelectorAll('button.alt')].every(b => getComputedStyle(b).color !== 'rgb(23, 18, 13)'));
    o[w] = {steps, dark, errs};
    await p.close();
  }
  const wide = o[1280].steps.every(s => s.active === String(s.n) && s.focus.startsWith('cf-') && s.barOnScreen);
  const phone = o[390].steps.every(s => s.active === String(s.n) && s.focus.startsWith('cf-'));
  o.pass = wide && phone && o[1280].dark && !o[1280].errs.length && !o[390].errs.length;
  console.log(JSON.stringify(o)); await b.close();
})();
