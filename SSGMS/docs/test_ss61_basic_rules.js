// SS-61 check (NetRunner 12-08; Doc 18:42): "Basic Rules" records are not open content: never shown as open text, labelled "(not open)".
// Run beside a copy of SSGMS_DM_Shield.html named shield.html: node test_ss61_basic_rules.js   (Node + Playwright with Chromium)
const { chromium } = require('playwright');
(async () => {
  const b = await chromium.launch(); const p = await b.newPage(); const errs = [];
  p.on('pageerror', e => errs.push(String(e))); p.on('console', m => { if (m.type()==='error' && !/Failed to load resource|net::/.test(m.text())) errs.push(m.text()); });
  await p.goto('file://' + process.cwd() + '/shield.html'); await p.waitForTimeout(1200);
  const r = await p.evaluate(() => ({
    basicLegacy: isOpen({ns:'legacy', src:'Free Basic Rules (2014)'}),
    basicLabelled: isOpen({ns:'legacy', src:'Free Basic Rules (2014) (not open)'}),
    srdLegacy: isOpen({ns:'legacy', src:'SRD 5.1'}),
    srdNs: isOpen({ns:'srd', src:''}),
    homebrew: isOpen({ns:'expanded', src:'Homebrew'}),
    mm: isOpen({ns:'legacy', src:'Monster Manual'}),
    label: lkSrcLabel({book:'Free Basic Rules (2014)'}),
    labelTwice: lkSrcLabel({book:'Free Basic Rules (2014) (not open)'}),
    srdLabel: lkSrcLabel({source:'srd-5.2'}),
    note: closedNote({name:'Goblin', src:'Free Basic Rules (2014)'}).indexOf('(not open)') > 0
  }));
  for (const t of await p.evaluate(() => TABS.map(x => x[0]))) { await p.evaluate(tt => { S.tab = tt; render(); }, t); await p.waitForTimeout(80); }
  r.errs = errs; console.log(JSON.stringify(r)); await b.close();
  const ok = !r.basicLegacy && !r.basicLabelled && r.srdLegacy && r.srdNs && r.homebrew && !r.mm && r.label === 'Free Basic Rules (2014) (not open)' &&
             r.labelTwice === 'Free Basic Rules (2014) (not open)' && r.srdLabel === 'SRD 5.2' && r.note && !errs.length;
  console.log(ok ? 'OK' : 'FAILED'); process.exit(ok ? 0 : 1);
})();
