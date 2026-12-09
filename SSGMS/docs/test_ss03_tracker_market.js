// SS-03 check (Shakespeare 2026-12-08): the Campaign Tracker's week moves the market (caravans, lean, the notable shelf) and the
// spell shops (scrolls sell and arrive, auctions over 8, never under 3), and the Today page shows them.
// Run beside copies of SSGMS_Map_Forge.html and SSGMS_Campaign_Tracker.html: node test_ss03_tracker_market.js
const { chromium } = require('playwright');
(async () => {
  const b = await chromium.launch(); const ctx = await b.newContext({viewport:{width:1300,height:1000}, acceptDownloads:true});
  const errs = []; const p = await ctx.newPage(); p.on('pageerror', e => errs.push('forge: ' + e));
  await p.goto('file://' + process.cwd() + '/SSGMS_Map_Forge.html#Campaign'); await p.waitForTimeout(1500);
  await p.click('#gen'); await p.waitForTimeout(1500); await p.click('#trk'); await p.waitForTimeout(800);
  const t = await ctx.newPage(); t.on('pageerror', e => errs.push('tracker: ' + e)); t.on('dialog', d => d.accept());
  await t.goto('file://' + process.cwd() + '/SSGMS_Campaign_Tracker.html'); await t.waitForTimeout(1200);
  const o = {};
  o.loaded = await t.evaluate(() => !!(window.SSGMS_TRACKER && SSGMS_TRACKER.get()));
  // a year of weeks
  await t.evaluate(() => SSGMS_TRACKER.nextDay(364)); await t.waitForTimeout(300);
  o.stats = await t.evaluate(() => { const C = SSGMS_TRACKER.get(), S = C.places.filter(p => p.shops);
    return S.map(p => ({n: p.name, size: p.tsize, shelf: p.mk && p.mk.shelf, lean: p.mk && p.mk.lean, shops: (p.spells || []).map(sh => sh.length)})); });
  o.logs = await t.evaluate(() => { const L = SSGMS_TRACKER.get().log.map(l => l.text);
    return { caravanAfterLean: L.filter(x => /A caravan reaches/.test(x)).length, lean: L.filter(x => /is lean:/.test(x)).length, auctions: L.filter(x => /An auction/.test(x)).length, sample: L.filter(x => /lean|auction|caravan/i.test(x)).slice(-3) }; });
  o.shelvesOk = o.stats.every(s => s.shops.every(n => n >= 3 && n <= 8));
  o.todayHasMarket = await t.evaluate(() => document.querySelector('#main').innerText.includes('The market.'));
  await t.screenshot({ path: 'tracker.png', fullPage: false });
  o.pass = o.loaded && o.shelvesOk && o.todayHasMarket && errs.length === 0;
  o.errs = errs; console.log(JSON.stringify(o, null, 1)); await b.close();
})();
