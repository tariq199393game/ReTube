const {chromium} = require('playwright');
(async () => {
  const b = await chromium.launch(); const ok = (c, m) => console.log((c ? 'PASS ' : 'FAIL ') + m);
  const ctx = await b.newContext({viewport: {width: 400, height: 850}, deviceScaleFactor: 2});
  await ctx.addInitScript(() => {
    window.__log = [];
    const cb = (id, ok, body) => setTimeout(() => window.__qtvCb(id, ok, body), 30);
    const deliver = (id, url, b64) => fetch(url).then(r => { if (!r.ok) throw new Error('HTTP ' + r.status); return r.arrayBuffer(); })
      .then(buf => { const u = new Uint8Array(buf); let s = ''; for (const x of u) s += String.fromCharCode(x); cb(id, true, b64 ? btoa(s) : new TextDecoder().decode(u)); }).catch(e => cb(id, false, e.message));
    window.QtvNative = { get: (id, url) => deliver(id, url, false), getB64: (id, url) => deliver(id, url, true), appVersion: () => 101, vlcAvailable: () => true,
      setAudioLang: v => window.__log.push('lang:' + v),
      playVlc: (id, url, title) => { window.__log.push('play:' + url.split('/').pop()); cb(id, true, JSON.stringify({pos: 0, dur: 0})); } };
  });
  const p = await ctx.newPage(); const errs = []; p.on('pageerror', e => errs.push(e.message)); p.on('dialog', d => d.accept());
  await p.route(/ytimg|googleapis|gstatic|jsdelivr|nocookie|googleusercontent|youtube|githubusercontent|wikidata|anilist|tvmaze|drive\.google|iptv-org/, r => r.abort());
  await p.goto('file:///home/user/retube-src/assets/index.html'); await p.waitForSelector('.tile'); await p.waitForTimeout(2500);
  // YouTube series: no selector
  await p.click('.navb[data-nav="series"]'); await p.waitForTimeout(600); await p.click('#bBody .row .tile'); await p.waitForTimeout(1200);
  ok(!(await p.$('#detailSheet.on [data-alang]')), 'YouTube series window has no language selector');
  await p.evaluate(() => document.getElementById('detailSheet').classList.remove('on'));

  await p.click('#bAcctNav'); await p.waitForTimeout(300); await p.click('.am-mode [data-mode="iptv"]'); await p.waitForTimeout(300);
  await p.fill('#m3uUrl', 'http://127.0.0.1:8765/list.m3u'); await p.click('#addM3u'); await p.waitForTimeout(2000);
  await p.click('.navb[data-nav="series"]'); await p.waitForTimeout(600); await p.click('#bBody .tile'); await p.waitForTimeout(1000);
  const sel = await p.$('#detailSheet [data-alang]'); ok(!!sel, 'IPTV series window has «لغة الصوت»');
  await p.screenshot({path: '/tmp/claude-0/s/376178886081/scratchpad/alang_ds.png'});
  await sel.selectOption('ar'); await p.waitForTimeout(400);
  await p.click('#dsAct [data-ep]'); await p.waitForTimeout(800);
  let log = await p.evaluate(() => window.__log); console.log('     log:', JSON.stringify(log));
  const iPlay = log.findIndex(x => x.startsWith('play:'));
  ok(iPlay > 0 && log[iPlay - 1] === 'lang:ara,ar', 'Arabic passed to VLC just before the episode');
  await p.evaluate(() => document.getElementById('detailSheet').classList.remove('on'));
  await p.click('.navb[data-nav="movies"]'); await p.waitForTimeout(600); await p.click('#bBody .tile'); await p.waitForTimeout(600);
  await p.click('#infoSheet [data-play]'); await p.waitForTimeout(800);
  log = await p.evaluate(() => window.__log); console.log('     log:', JSON.stringify(log));
  ok(log[log.length - 2] === 'lang:' && log[log.length - 1].startsWith('play:'), 'a film plays with no language forced');
  await p.evaluate(() => document.getElementById('infoSheet').classList.remove('on'));
  await p.click('.navb[data-nav="series"]'); await p.waitForTimeout(600); await p.click('#bBody .tile'); await p.waitForTimeout(1000);
  ok((await p.$eval('#detailSheet [data-alang]', e => e.value)) === 'ar', 'choice kept for the series');
  ok(errs.length === 0, 'page errors: ' + JSON.stringify(errs)); await b.close();
})();
