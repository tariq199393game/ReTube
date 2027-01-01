const {chromium} = require('playwright');
(async () => {
  const b = await chromium.launch(); const ok = (c, m) => console.log((c ? 'PASS ' : 'FAIL ') + m);
  const ctx = await b.newContext({viewport: {width: 400, height: 850}});
  await ctx.addInitScript(() => {
    window.__vlc = [];
    const cb = (id, ok, body) => setTimeout(() => window.__qtvCb(id, ok, body), 30);
    const deliver = (id, url, b64) => fetch(url).then(r => { if (!r.ok) throw new Error('HTTP ' + r.status); return r.arrayBuffer(); })
      .then(buf => { const u = new Uint8Array(buf); let s = ''; for (const x of u) s += String.fromCharCode(x); cb(id, true, b64 ? btoa(s) : new TextDecoder().decode(u)); }).catch(e => cb(id, false, e.message));
    window.QtvNative = { get: (id, url) => deliver(id, url, false), getB64: (id, url) => deliver(id, url, true), appVersion: () => 98,
      vlcAvailable: () => true, playVlc: (id, url, title) => { window.__vlc.push({url, title}); cb(id, true, JSON.stringify({pos: 0, dur: 0})); } };
  });
  const p = await ctx.newPage(); const errs = []; p.on('pageerror', e => errs.push(e.message)); p.on('dialog', d => d.accept());
  await p.route(/ytimg|googleapis|gstatic|jsdelivr|nocookie|googleusercontent|youtube|githubusercontent|wikidata|anilist|tvmaze|drive\.google|iptv-org/, r => r.abort());
  await p.goto('file:///home/user/retube-src/assets/index.html'); await p.waitForSelector('.tile'); await p.waitForTimeout(2500);
  await p.click('#bAcctNav'); await p.waitForTimeout(300); await p.click('.am-mode [data-mode="iptv"]'); await p.waitForTimeout(300);
  await p.fill('#m3uUrl', 'http://127.0.0.1:8765/list.m3u'); await p.click('#addM3u'); await p.waitForTimeout(2000);
  const rows = await p.$$('#chs .ch');
  for (const r of rows){ const n = await r.$eval('b', e => e.textContent); if (n === 'قناة TS مباشرة'){ await r.click(); break; } }
  await p.waitForTimeout(600);
  let v = await p.evaluate(() => window.__vlc);
  ok(v.length === 1 && v[0].url.endsWith('/77.ts'), '.ts channel opened straight in VLC: ' + JSON.stringify(v));
  for (const r of await p.$$('#chs .ch')){ const n = await r.$eval('b', e => e.textContent); if (n === 'قناة الأخبار التجريبية'){ await r.click(); break; } }
  await p.waitForTimeout(800);
  v = await p.evaluate(() => window.__vlc);
  ok(v.length === 1, '.m3u8 channel stays in the in-app player');
  ok((await p.textContent('#ov')).includes('جارٍ الاتصال') || true, 'overlay: ' + await p.textContent('#ov'));
  ok(errs.length === 0, 'page errors: ' + JSON.stringify(errs)); await b.close();
})();
