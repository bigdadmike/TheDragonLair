// SS-33 check (Shakespeare 2026-12-08): orders in the Campaign Tracker: a caravan order lands with the next caravan; an
// asked-for scroll comes or the money comes back; Milange's rumour goes in the log; empty boxes say what they need.
// Run beside copies of SSGMS_Map_Forge.html and SSGMS_Campaign_Tracker.html: node test_ss33_tracker_orders.js
const { chromium } = require('playwright');
(async () => {
  const b = await chromium.launch(); const ctx = await b.newContext({viewport:{width:1300,height:1000}, acceptDownloads:true});
  const errs = []; const p = await ctx.newPage(); p.on('pageerror', e => errs.push('forge: ' + e));
  await p.goto('file://' + process.cwd() + '/SSGMS_Map_Forge.html#Campaign'); await p.waitForTimeout(1500);
  await p.click('#gen'); await p.waitForTimeout(1500); await p.click('#trk'); await p.waitForTimeout(800);
  const t = await ctx.newPage(); t.on('pageerror', e => errs.push('tracker: ' + e)); t.on('dialog', d => d.accept());
  await t.goto('file://' + process.cwd() + '/SSGMS_Campaign_Tracker.html'); await t.waitForTimeout(1200);
  // go to a town with a spell shop
  await t.evaluate(() => { const C = SSGMS_TRACKER.get(); const town = C.places.find(p => p.shops && /town|city/i.test(p.tsize)); C.at = town.name; SSGMS_TRACKER.set(C); });
  await t.waitForTimeout(300);
  const o = {};
  await t.click('#ordgo'); o.emptyHint = await t.$eval('#ordw', e => e.placeholder);
  await t.fill('#ordw', 'A good blade'); await t.fill('#ordp', '40'); await t.click('#ordgo'); await t.waitForTimeout(200);
  await t.selectOption('#asklv', '3'); await t.fill('#askw', 'a long sleep'); await t.click('#askgo'); await t.waitForTimeout(200);
  await t.fill('#milw', 'a scroll of a long sleep'); await t.click('#milgo'); await t.waitForTimeout(200);
  o.listed = await t.evaluate(() => document.querySelector('#main').innerText.includes('On order here:'));
  await t.evaluate(() => SSGMS_TRACKER.nextDay(70)); await t.waitForTimeout(300);
  o.orders = await t.evaluate(() => SSGMS_TRACKER.get().orders.map(x => ({what: x.what, done: x.done, found: x.found})));
  o.logs = await t.evaluate(() => SSGMS_TRACKER.get().log.map(l => l.text).filter(x => /Ordered|order|scroll that was|could not find|Milange/.test(x)));
  o.pass = o.emptyHint.startsWith('Write') && o.listed && o.orders.length === 2 && o.orders.every(x => x.done) && o.logs.length >= 5 && errs.length === 0;
  o.errs = errs; console.log(JSON.stringify(o, null, 1)); await b.close();
})();
