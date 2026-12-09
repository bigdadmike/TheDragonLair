// SS-04 check (Shakespeare 2026-12-08): the Journey Forge's "Send" keeps tonight's adventure; the DM Shield's Combat tab
// shows its places with a fight, and "Send to the fight" puts that place's foes in the combat list; Undo takes them back (SS-53).
// Run beside copies named journey.html and shield.html: node test_ss04_send_to_the_fight.js
const { chromium } = require('playwright');
(async () => {
  const b = await chromium.launch(); const ctx = await b.newContext({viewport:{width:1300,height:900}});
  const errs = []; const p = await ctx.newPage(); p.on('pageerror', e => errs.push('journey: ' + e));
  await p.goto('file://' + process.cwd() + '/journey.html'); await p.waitForTimeout(1200);
  await p.click('#gen'); await p.waitForTimeout(800); await p.click('#snd'); await p.waitForTimeout(500);
  const T = await p.evaluate(() => JSON.parse(localStorage.getItem('ssgms_tonight') || 'null'));
  const withFight = T ? T.places.filter(P => P.fight && P.fight.stats.length) : [];
  const o = { sent: !!T, places: T ? T.places.length : 0, fights: withFight.length, sample: withFight[0] && { who: withFight[0].fight.who.slice(0, 80), stat: withFight[0].fight.stats[0].slice(0, 100) } };
  const s = await ctx.newPage(); s.on('pageerror', e => errs.push('shield: ' + e));
  await s.goto('file://' + process.cwd() + '/shield.html'); await s.waitForTimeout(1200);
  await s.evaluate(() => { S.combat = []; S.tab = 'combat'; render(); }); await s.waitForTimeout(200);
  o.card = await s.$('#dm-tonight') !== null;
  o.buttons = await s.$$eval('[data-a="tn-send"]', bs => bs.length);
  if (o.buttons) { await s.click('[data-a="tn-send"]'); await s.waitForTimeout(300);
    o.combat = await s.evaluate(() => S.combat.map(c => c.n + ' AC' + c.ac + ' HP' + c.hp + ' i' + c.init)); }
  // SS-53: Undo takes the sent fight back
  if (o.buttons) { await s.click('[data-a="undo"]'); await s.waitForTimeout(300); o.afterUndo = await s.evaluate(() => S.combat.length); }
  await s.screenshot({ path: 'tonight.png' });
  o.pass = o.sent && o.card && o.buttons === o.fights && (o.combat || []).length > 0 && o.afterUndo === 0 && errs.length === 0;
  o.errs = errs; console.log(JSON.stringify(o, null, 1)); await b.close();
})();
