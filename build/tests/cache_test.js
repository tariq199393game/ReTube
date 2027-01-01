const {chromium} = require('playwright'); const fs = require('fs');
const LIST = '/tmp/claude-0/s/376178886081/scratchpad/iptv/list.m3u';
(async () => {
  const b = await chromium.launch(); const ok = (c, m) => console.log((c ? 'PASS ' : 'FAIL ') + m);
  const ctx = await b.newContext({viewport: {width: 400, height: 850}});
  await ctx.addInitScript(() => {
    const cb = (id, ok, body) => setTimeout(() => window.__qtvCb(id, ok, body), 30);
    const deliver = (id, url, b64) => fetch(url).then(r => { if (!r.ok) throw new Error('HTTP ' + r.status); return r.arrayBuffer(); })
      .then(buf => { const u = new Uint8Array(buf); let s = ''; for (const x of u) s += String.fromCharCode(x); cb(id, true, b64 ? btoa(s) : new TextDecoder().decode(u)); }).catch(e => cb(id, false, e.message));
    window.QtvNative = { get: (id, url) => deliver(id, url, false), getB64: (id, url) => deliver(id, url, true), appVersion: () => 106 };
  });
  const p = await ctx.newPage(); const errs = []; p.on('pageerror', e => errs.push(e.message)); p.on('dialog', d => d.accept());
  let reqs = 0, offline = false; const toasts = [];
  await p.route(/127\.0\.0\.1:8765/, r => { reqs++; offline ? r.abort() : r.continue(); });
  await p.route(/ytimg|googleapis|gstatic|jsdelivr|nocookie|googleusercontent|youtube|githubusercontent|wikidata|anilist|tvmaze|drive\.google|iptv-org/, r => r.abort());
  await p.exposeFunction('__t', m => toasts.push(m));
  const watchToasts = () => p.evaluate(() => { let last = ''; setInterval(() => { const t = document.getElementById('toast'); if (t && t.textContent !== last){ last = t.textContent; window.__t(last); } }, 100); });
  const films = () => p.evaluate(() => [...document.querySelectorAll('#bBody .tile .t-name')].map(x => x.textContent).join(','));
  await p.goto('file:///home/user/retube-src/assets/index.html'); await p.waitForSelector('.tile'); await p.waitForTimeout(2000);
  await p.click('#bAcctNav'); await p.waitForTimeout(300); await p.click('.am-mode [data-mode="iptv"]'); await p.waitForTimeout(300);
  await p.fill('#m3uUrl', 'http://127.0.0.1:8765/list.m3u'); await p.click('#addM3u'); await p.waitForTimeout(2000);
  await p.click('#mobSrc'); await p.waitForTimeout(300); await p.click('#ipSeg [data-k="x"]');
  await p.fill('#xHost', 'http://127.0.0.1:8765'); await p.fill('#xUser', 'u'); await p.fill('#xPass', 'p'); await p.click('#addX'); await p.waitForTimeout(2500);
  ok(reqs > 0, 'first time: downloaded (' + reqs + ' requests)');

  // 1) restart: everything from the device
  reqs = 0; await p.reload(); await p.waitForTimeout(1500);
  const ch = await p.$$eval('#chs .ch', e => e.length);
  await p.click('.navb[data-nav="movies"]'); await p.waitForTimeout(500);
  const f1 = await films();
  ok(ch > 0 && f1.includes('فيلم كوميدي أول') && f1.includes('فيلم Xtream التجريبي'), 'restart: channels (' + ch + ') and films of both accounts at once');
  await p.waitForTimeout(5000);
  ok(reqs === 0, 'restart: no download at all (' + reqs + ' requests)');

  // 2) copies older than 12 h: shown at once, refreshed quietly, the new film announced
  fs.appendFileSync(LIST, '#EXTINF:-1 group-title="أفلام كوميدية",فيلم وصل للتو\nhttp://127.0.0.1:8765/movie/u/p/60.mp4\n');
  await p.evaluate(() => new Promise(res => { const r = indexedDB.open('retube', 1); r.onsuccess = () => { const t = r.result.transaction('iptv', 'readwrite'), st = t.objectStore('iptv');
    st.openCursor().onsuccess = e => { const c = e.target.result; if (c){ const v = c.value; v.at = Date.now() - 13 * 3600e3; c.update(v); c.continue(); } }; t.oncomplete = res; }; }));
  reqs = 0; await p.reload(); await watchToasts(); await p.waitForTimeout(1500);
  await p.click('.navb[data-nav="movies"]'); await p.waitForTimeout(500);
  const f2 = await films(), r0 = reqs;
  ok(f2.includes('فيلم كوميدي أول') && !f2.includes('فيلم وصل للتو') && r0 === 0, 'old copy: shown at once with no download (' + r0 + ' requests)');
  await p.waitForTimeout(7000);
  ok(reqs > 0, 'then refreshed in the background (' + reqs + ' requests)');
  await p.click('.navb[data-nav="series"]'); await p.waitForTimeout(300); await p.click('.navb[data-nav="movies"]'); await p.waitForTimeout(500);
  ok((await films()).includes('فيلم وصل للتو'), 'the new film appears after the quiet refresh');
  ok(toasts.some(t => /IPTV: 1 فيلم/.test(t)), 'announced: ' + JSON.stringify(toasts.filter(t => /IPTV/.test(t))));

  // 3) offline «التحديث»: the saved copy stays
  offline = true; await p.click('#bAcctNav'); await p.waitForTimeout(300); await p.click('[data-am="ref"]'); await p.waitForTimeout(4000);
  await p.click('.navb[data-nav="series"]'); await p.waitForTimeout(300); await p.click('.navb[data-nav="movies"]'); await p.waitForTimeout(500);
  ok((await films()).includes('فيلم وصل للتو') && (await p.$$eval('#chs .ch', e => e.length)) > 0, 'offline refresh keeps the films and channels');
  ok(errs.length === 0, 'page errors: ' + JSON.stringify(errs)); await b.close();
})();
