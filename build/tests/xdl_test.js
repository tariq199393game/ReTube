const {chromium} = require('playwright');
(async () => {
  const b = await chromium.launch(); const ok = (c, m) => console.log((c ? 'PASS ' : 'FAIL ') + m);
  const ctx = await b.newContext({viewport: {width: 400, height: 850}});
  await ctx.addInitScript(() => {
    window.__calls = [];
    const cb = (id, ok, body) => setTimeout(() => window.__qtvCb(id, ok, body), 30);
    const deliver = (id, url, b64) => fetch(url).then(r => { if (!r.ok) throw new Error('HTTP ' + r.status); return r.arrayBuffer(); })
      .then(buf => { const u = new Uint8Array(buf); let s = ''; for (const x of u) s += String.fromCharCode(x); cb(id, true, b64 ? btoa(s) : new TextDecoder().decode(u)); }).catch(e => cb(id, false, e.message));
    window.QtvNative = { get: (id, url) => deliver(id, url, false), getB64: (id, url) => deliver(id, url, true), appVersion: () => 98,
      dlStart: (id, url, title, fname) => { window.__calls.push({url, fname}); cb(id, true, String(200 + window.__calls.length)); },
      dlStatus: (id, ids) => cb(id, true, JSON.stringify(ids.split(',').map(i => ({id: i, status: 'run', bytes: 1, total: 10})))), installDl: () => 'ok' };
  });
  const p = await ctx.newPage(); const errs = []; p.on('pageerror', e => errs.push(e.message)); p.on('dialog', d => d.accept());
  await p.route(/ytimg|googleapis|gstatic|jsdelivr|nocookie|googleusercontent|youtube|githubusercontent|wikidata|anilist|tvmaze|drive\.google|iptv-org/, r => r.abort());
  await p.goto('file:///home/user/retube-src/assets/index.html'); await p.waitForSelector('.tile'); await p.waitForTimeout(2500);
  await p.click('#bAcctNav'); await p.waitForTimeout(300); await p.click('.am-mode [data-mode="iptv"]'); await p.waitForTimeout(300);
  await p.click('#ipSeg [data-k="x"]'); await p.fill('#xHost', 'http://127.0.0.1:8765'); await p.fill('#xUser', 'u'); await p.fill('#xPass', 'p'); await p.click('#addX');
  await p.waitForTimeout(2500);
  await p.click('.navb[data-nav="series"]'); await p.waitForTimeout(800);
  await p.click('#bBody .tile'); await p.waitForTimeout(1500);
  const all = await p.$('[data-dlall]'); ok(!!all, 'Xtream series has «تنزيل المسلسل كاملاً»');
  if (all){ await all.click(); await p.waitForTimeout(1500); }
  await p.evaluate(() => document.getElementById('detailSheet').classList.remove('on'));
  await p.click('.navb[data-nav="movies"]'); await p.waitForTimeout(800);
  await p.click('[data-more]'); await p.waitForTimeout(600);
  const g = await p.$('[data-dlgrp]'); ok(!!g, 'Xtream films group: ' + (g ? await g.innerText() : '-'));
  if (g){ await g.click(); await p.waitForTimeout(1500); }
  const f = (await p.evaluate(() => window.__calls)).map(c => c.fname); console.log('     files:', JSON.stringify(f));
  ok(['مسلسل Xtream التجريبي/الموسم 1/مسلسل Xtream التجريبي S01E01.mkv', 'مسلسل Xtream التجريبي/الموسم 1/مسلسل Xtream التجريبي S01E02.mkv', 'مسلسل Xtream التجريبي/الموسم 2/مسلسل Xtream التجريبي S02E01.mp4'].every(x => f.includes(x)), 'Xtream series in season folders');
  ok(f.includes('أفلام/أفلام عربية/فيلم Xtream التجريبي.mp4') && f.includes('أفلام/أفلام عربية/فيلم Xtream الثاني.mkv'), 'Xtream films in the group folder');
  ok(errs.length === 0, 'page errors: ' + JSON.stringify(errs)); await b.close();
})();
