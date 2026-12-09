// SS-54 check (Shakespeare 2026-12-08): the Map Forge's Module tab sends its fights to the DM Shield (ssgms_tonight), and the
// Shield's Combat tab puts each group in the list with its own count, AC and HP. Run beside copies SSGMS_Map_Forge.html and shield.html.
const { chromium } = require('playwright');
(async () => {
  const b = await chromium.launch(); const ctx = await b.newContext({viewport:{width:1300,height:900}, acceptDownloads:true});
  const errs = []; const p = await ctx.newPage(); p.on('pageerror', e => errs.push('forge: ' + e));
  await p.goto('file://' + process.cwd() + '/SSGMS_Map_Forge.html#Module'); await p.waitForTimeout(1500);
  await p.click('#gen'); await p.waitForTimeout(1500);
  const o = {};
  o.btnShown = await p.$eval('#tnt', e => e.style.display !== 'none');
  await p.click('#tnt'); await p.waitForTimeout(300);
  o.note = await p.$eval('#note', e => e.textContent);
  const T = await p.evaluate(() => JSON.parse(localStorage.getItem('ssgms_tonight') || 'null'));
  o.places = T ? T.places.map(x => x.n + '. ' + x.name + ': ' + x.fight.stats.join(' | ')) : [];
  const s = await ctx.newPage(); s.on('pageerror', e => errs.push('shield: ' + e));
  await s.goto('file://' + process.cwd() + '/shield.html'); await s.waitForTimeout(1200);
  await s.evaluate(() => { S.combat = []; S.tab = 'combat'; render(); }); await s.waitForTimeout(200);
  o.head = await s.$eval('#dm-tonight h2', e => e.textContent).catch(() => 'none');
  o.buttons = await s.$$eval('[data-a="tn-send"]', bs => bs.length);
  if (o.buttons) { await s.click('[data-a="tn-send"]'); await s.waitForTimeout(300); o.combat = await s.evaluate(() => S.combat.map(c => c.n + ' AC' + c.ac + ' HP' + c.hp)); }
  await s.screenshot({ path: 'mapforge_tonight.png' });
  o.pass = o.btnShown && o.places.length > 0 && o.buttons === o.places.length && (o.combat || []).length > 0 && /Map Forge/.test(o.head) && errs.length === 0;
  o.errs = errs; console.log(JSON.stringify(o, null, 1)); await b.close();
})();
