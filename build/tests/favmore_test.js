const {chromium} = require('playwright');
(async () => {
  const b = await chromium.launch(); const ok = (c, m) => console.log((c ? 'PASS ' : 'FAIL ') + m);
  const ctx = await b.newContext({viewport: {width: 400, height: 850}});
  await ctx.addInitScript(() => {
    if (!localStorage.getItem('qtv:myList')) localStorage.setItem('qtv:myList', JSON.stringify(Array.from({length: 10}, (_, i) => 'I:http://127.0.0.1:8765/movie/u/p/' + (10 + i) + '.mp4')));
    const cb = (id, ok, body) => setTimeout(() => window.__qtvCb(id, ok, body), 30);
    const deliver = (id, url, b64) => fetch(url).then(r => { if (!r.ok) throw new Error('HTTP ' + r.status); return r.arrayBuffer(); })
      .then(buf => { const u = new Uint8Array(buf); let s = ''; for (const x of u) s += String.fromCharCode(x); cb(id, true, b64 ? btoa(s) : new TextDecoder().decode(u)); }).catch(e => cb(id, false, e.message));
    window.QtvNative = { get: (id, url) => deliver(id, url, false), getB64: (id, url) => deliver(id, url, true), appVersion: () => 100 };
  });
  const p = await ctx.newPage(); const errs = []; p.on('pageerror', e => errs.push(e.message)); p.on('dialog', d => d.accept());
  await p.route(/ytimg|googleapis|gstatic|jsdelivr|nocookie|googleusercontent|youtube|githubusercontent|wikidata|anilist|tvmaze|drive\.google|iptv-org/, r => r.abort());
  await p.goto('file:///home/user/retube-src/assets/index.html'); await p.waitForSelector('.tile'); await p.waitForTimeout(2500);
  await p.click('#bAcctNav'); await p.waitForTimeout(300); await p.click('.am-mode [data-mode="iptv"]'); await p.waitForTimeout(300);
  await p.fill('#m3uUrl', 'http://127.0.0.1:8765/list.m3u'); await p.click('#addM3u'); await p.waitForTimeout(2000);
  await p.click('.navb[data-nav="movies"]'); await p.waitForTimeout(700);
  let opened = false;
  for (const m of await p.$$('[data-more]')) if ((await m.getAttribute('data-more')).includes('mylist')){ await m.click(); opened = true; break; }
  await p.waitForTimeout(600);
  const n = await p.$$eval('#bBody .tgrid .tile', e => e.length);
  ok(opened && n === 10, '«عرض الكل» on IPTV favourites shows ' + n + ' films');
  ok((await p.$eval('#bBody h2', e => e.textContent)) === 'المفضلة', 'grid title: ' + await p.$eval('#bBody h2', e => e.textContent));
  ok(errs.length === 0, 'page errors: ' + JSON.stringify(errs)); await b.close();
})();
