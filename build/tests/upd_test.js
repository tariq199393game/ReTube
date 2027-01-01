const {chromium} = require('playwright');
(async () => {
  const b = await chromium.launch(); const ok = (c, m) => console.log((c ? 'PASS ' : 'FAIL ') + m);
  const ctx = await b.newContext({viewport: {width: 400, height: 850}, deviceScaleFactor: 2});
  await ctx.addInitScript(() => {
    window.__calls = []; let polls = 0;
    const cb = (id, ok, body) => setTimeout(() => window.__qtvCb(id, ok, body), 30);
    const deliver = (id, url, b64) => {
      if (/latest\.json/.test(url)) return cb(id, true, JSON.stringify({catalog: 1, app: 98, appName: '11.0', apk: 'https://github.com/x/ReTube/raw/main/ReTube.apk', notes: 'test'}));
      fetch(url).then(r => { if (!r.ok) throw new Error('HTTP ' + r.status); return r.arrayBuffer(); })
        .then(buf => { const u = new Uint8Array(buf); let s = ''; for (const x of u) s += String.fromCharCode(x); cb(id, true, b64 ? btoa(s) : new TextDecoder().decode(u)); })
        .catch(e => cb(id, false, e.message));
    };
    window.QtvNative = {
      get: (id, url) => deliver(id, url, false), getB64: (id, url) => deliver(id, url, true),
      appVersion: () => 97,
      dlStart: (id, url, title, fname) => { window.__calls.push({dlStart: {url, title, fname}}); cb(id, true, String(100 + window.__calls.length)); },
      dlStatus: (id, ids) => { polls++; cb(id, true, JSON.stringify(ids.split(',').map(i => ({id: i, status: polls > 2 ? 'done' : 'run', bytes: polls * 15e6, total: 46e6, uri: 'content://x/' + i})))); },
      installDl: dmId => { window.__calls.push({installDl: dmId}); return 'ok'; }
    };
  });
  const p = await ctx.newPage(); const errs = []; p.on('pageerror', e => errs.push(e.message)); p.on('dialog', d => d.accept());
  await p.route(/ytimg|googleapis|gstatic|jsdelivr|nocookie|googleusercontent|youtube|wikidata|anilist|tvmaze|drive\.google|iptv-org/, r => r.abort());
  await p.goto('file:///home/user/retube-src/assets/index.html'); await p.waitForSelector('.tile'); await p.waitForTimeout(3000);

  // 1) update from the menu
  await p.click('#bAcctNav'); await p.waitForTimeout(400);
  const row = await p.$('[data-am="upd"]');
  ok(!!row, 'menu row: ' + (row ? (await row.innerText()).replace(/\s+/g, ' ') : '-'));
  await row.click(); await p.waitForTimeout(1500);
  ok(!!(await p.$('#appUpd .upd-bar')), 'progress bar shown: ' + (await p.$eval('#updPct', e => e.textContent).catch(() => '-')));
  await p.screenshot({path: '/tmp/claude-0/s/376178886081/scratchpad/upd_bar.png'});
  await p.waitForTimeout(3500);
  const calls = await p.evaluate(() => window.__calls);
  const st = calls.find(c => c.dlStart), ins = calls.find(c => c.installDl);
  ok(st && /ReTube\.apk\?v=98$/.test(st.dlStart.url) && st.dlStart.fname === 'ReTube-11.0.apk', 'APK download started: ' + JSON.stringify(st && st.dlStart));
  ok(!!ins, 'installer opened for download ' + (ins && ins.installDl));

  // 2) IPTV downloads in folders
  await p.click('#bAcctNav'); await p.waitForTimeout(300); await p.click('.am-mode [data-mode="iptv"]'); await p.waitForTimeout(400);
  await p.fill('#m3uUrl', 'http://127.0.0.1:8765/list.m3u'); await p.click('#addM3u'); await p.waitForTimeout(1800);
  await p.click('.navb[data-nav="movies"]'); await p.waitForTimeout(600);
  await p.click('#bBody .tile'); await p.waitForTimeout(700);
  const dlb = await p.$('[data-dlit]'); ok(!!dlb, 'film has a download button');
  if (dlb){ await dlb.click(); await p.waitForTimeout(500); }
  await p.evaluate(() => document.getElementById('infoSheet').classList.remove('on')); await p.waitForTimeout(300);
  await p.click('.navb[data-nav="series"]'); await p.waitForTimeout(600);
  await p.click('#bBody .tile'); await p.waitForTimeout(900);
  const epb = await p.$('[data-dlep]'); ok(!!epb, 'episode has a download button');
  if (epb){ await epb.click(); await p.waitForTimeout(500); }
  await p.screenshot({path: '/tmp/claude-0/s/376178886081/scratchpad/dl_eps.png'});
  const names = (await p.evaluate(() => window.__calls)).filter(c => c.dlStart).map(c => c.dlStart.fname);
  console.log('     files:', JSON.stringify(names));
  ok(names.some(n => /^أفلام\//.test(n) && n.endsWith('.mp4')), 'film → أفلام/…');
  ok(names.includes('مسلسل التجربة/الموسم 1/مسلسل التجربة S01E01.mkv'), 'episode → <المسلسل>/الموسم 1/<المسلسل> S01E01.mkv');
  // whole series
  const all = await p.$('[data-dlall]'); ok(!!all, 'series page has «تنزيل المسلسل كاملاً»');
  if (all){ await all.click(); await p.waitForTimeout(1200); }
  // a group of films
  await p.evaluate(() => { document.getElementById('detailSheet').classList.remove('on'); }); await p.waitForTimeout(300);
  await p.click('.navb[data-nav="movies"]'); await p.waitForTimeout(600);
  const more = await p.$$('[data-more]'); let opened = false;
  for (const m of more){ if ((await m.getAttribute('data-more')).includes('كوميدية')){ await m.click(); opened = true; break; } }
  await p.waitForTimeout(600);
  const g = await p.$('[data-dlgrp]'); ok(opened && !!g, 'films group has: ' + (g ? await g.innerText() : '-'));
  if (g){ await g.click(); await p.waitForTimeout(1200); }
  await p.screenshot({path: '/tmp/claude-0/s/376178886081/scratchpad/dl_grp.png'});
  const names2 = (await p.evaluate(() => window.__calls)).filter(c => c.dlStart).map(c => c.dlStart.fname);
  console.log('     files:', JSON.stringify(names2));
  ok(names2.includes('مسلسل التجربة/الموسم 2/مسلسل التجربة S02E01.mkv'), 'whole series includes season 2');
  ok(names2.includes('أفلام/أفلام كوميدية/فيلم كوميدي أول.mp4') && names2.includes('أفلام/أفلام كوميدية/فيلم كوميدي ثان.mp4'), 'films group → أفلام/<المجموعة>/');
  ok(errs.length === 0, 'page errors: ' + JSON.stringify(errs));
  await b.close();
})();
