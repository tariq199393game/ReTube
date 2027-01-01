const {chromium} = require('playwright');
(async () => { const b = await chromium.launch(); const ok = (c, m) => console.log((c ? 'PASS ' : 'FAIL ') + m);
  for (const [age, expect] of [[5000, 'vlc'], [600000, 'grabit']]){
    const ctx = await b.newContext(); await ctx.addInitScript(`if (!sessionStorage.getItem('x')){ sessionStorage.setItem('x',1); localStorage.setItem('qtv:gpMigV1','1'); localStorage.setItem('qtv:player','"grabit"'); localStorage.setItem('qtv:gpOpen', String(Date.now() - ${age})); }
      window.QtvNative = { setPlayer(){}, gpResult(){ return ''; }, playVlc(){}, vlcAvailable: () => true, appVersion: () => 109 };`);
    const p = await ctx.newPage(); const errs = []; p.on('pageerror', e => errs.push(e.message)); await p.route(/ytimg|googleapis|gstatic|jsdelivr|youtube|githubusercontent/, r => r.abort());
    await p.goto('file:///home/user/retube-src/assets/index.html'); await p.waitForTimeout(5000);
    const pl = await p.evaluate(() => JSON.parse(localStorage.getItem('qtv:player'))), t = await p.textContent('#toast');
    ok(pl === expect && (expect === 'vlc' ? t.includes('عاد التطبيق إلى VLC') : true), `closed ${age / 1000}s before reopening → player ${pl}` + (expect === 'vlc' ? ' · «' + t.trim().slice(0, 40) + '…»' : ''));
    ok(errs.length === 0, 'errors ' + JSON.stringify(errs)); await ctx.close(); }
  await b.close(); })();
