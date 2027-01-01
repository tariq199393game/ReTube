const {chromium} = require('playwright');
const URL0 = 'file:///home/user/retube-src/assets/index.html';
const BLOCK = /ytimg|googleapis|gstatic|jsdelivr|nocookie|googleusercontent|youtube|githubusercontent|wikidata|anilist|tvmaze|drive\.google|iptv-org/;
const native = (internal, picked) => `
  window.__saves = [];
  const cb = (id, ok, body) => setTimeout(() => window.__qtvCb(id, ok, body), 30);
  const deliver = (id, url, b64) => fetch(url).then(r => { if (!r.ok) throw new Error('HTTP ' + r.status); return r.arrayBuffer(); })
    .then(buf => { const u = new Uint8Array(buf); let s = ''; for (const x of u) s += String.fromCharCode(x); cb(id, true, b64 ? btoa(s) : new TextDecoder().decode(u)); }).catch(e => cb(id, false, e.message));
  window.QtvNative = { get: (id, url) => deliver(id, url, false), getB64: (id, url) => deliver(id, url, true), appVersion: () => 104,
    saveBackup: (id, data) => { window.__saves.push(data); cb(id, true, JSON.stringify({pub: 'Download/ReTube/ReTube-backup.json'})); },
    loadBackup: (id) => cb(id, true, ${JSON.stringify(internal || '')}),
    importBackup: (id) => cb(id, true, ${JSON.stringify(picked || '')}),
    exportBackup: (id) => cb(id, true, 'pub:Download/ReTube') };`;
(async () => {
  const b = await chromium.launch(); const ok = (c, m) => console.log((c ? 'PASS ' : 'FAIL ') + m);
  const page = async (internal, picked) => { const ctx = await b.newContext({viewport: {width: 400, height: 850}, deviceScaleFactor: 2}); await ctx.addInitScript(native(internal, picked));
    const p = await ctx.newPage(); p.errs = []; p.on('pageerror', e => p.errs.push(e.message)); p.on('dialog', d => d.accept()); await p.route(BLOCK, r => r.abort()); return p; };

  // A) a device with content: every settings change is saved
  let p = await page();
  await p.goto(URL0); await p.waitForSelector('.tile'); await p.waitForTimeout(4500);
  ok((await p.evaluate(() => window.__saves.length)) === 0, 'empty device: nothing saved (the old file is not overwritten)');
  await p.click('#bAcctNav'); await p.waitForTimeout(300); await p.click('.am-mode [data-mode="iptv"]'); await p.waitForTimeout(300);
  await p.fill('#m3uUrl', 'http://127.0.0.1:8765/list.m3u'); await p.fill('#m3uName', 'حسابي'); await p.click('#addM3u'); await p.waitForTimeout(2000);
  await p.click('.navb[data-nav="movies"]'); await p.waitForTimeout(600); await p.click('#bBody .tile'); await p.waitForTimeout(600);
  await p.click('#infoSheet [data-mylist]'); await p.waitForTimeout(4500);
  const saves = await p.evaluate(() => window.__saves);
  const last = JSON.parse(saves[saves.length - 1] || '{"keys":{}}').keys, ks = Object.keys(last);
  console.log('     saves:', saves.length, '| keys:', ks.map(k => k.replace('qtv:', '')).join(','));
  ok(saves.length > 0 && last['qtv:sources'] && JSON.parse(last['qtv:sources']).length === 1, 'saved: the IPTV account');
  ok(last['qtv:mode'] === '"iptv"' && JSON.parse(last['qtv:myList'] || '[]').length === 1, 'saved: IPTV mode and the favourite');
  ok(!ks.some(k => /cache:|iptvSeen|iptvBase/.test(k)), 'no playlist cache / first-seen records in the file');
  const backup = saves[saves.length - 1];
  ok(p.errs.length === 0, 'page errors: ' + JSON.stringify(p.errs));

  // B) new install, no copy inside the app: offer → pick the file → everything back
  p = await page('', backup);
  await p.goto(URL0); await p.waitForSelector('.tile'); await p.waitForTimeout(4000);
  ok(!!(await p.$('#bkOffer')), 'new install offers «استرجاع إعداداتك»');
  await p.screenshot({path: '/tmp/claude-0/s/376178886081/scratchpad/bk_offer.png'});
  ok((await p.evaluate(() => window.__saves.length)) === 0, 'new install saves nothing before restoring');
  await p.click('#bkOffer [data-bko="go"]'); await p.waitForTimeout(4500);
  const st = await p.evaluate(() => ({src: JSON.parse(localStorage.getItem('qtv:sources') || '[]'), mode: JSON.parse(localStorage.getItem('qtv:mode') || '""'), fav: JSON.parse(localStorage.getItem('qtv:myList') || '[]')}));
  ok(st.src.length === 1 && st.src[0].name === 'حسابي' && st.mode === 'iptv' && st.fav.length === 1, 'restored: account, IPTV mode, favourite');
  const tabs = await p.$$eval('#bottom .navb[data-nav]', e => e.filter(x => getComputedStyle(x).display !== 'none').map(x => x.dataset.nav).join(','));
  ok(tabs === 'tv,movies,series', 'after the reload the app is back in IPTV mode: ' + tabs);
  ok(p.errs.length === 0, 'page errors: ' + JSON.stringify(p.errs));

  // C) app data cleared, the app's own copy is there: restored by itself
  p = await page(backup, '');
  await p.goto(URL0); await p.waitForTimeout(6500);
  const st2 = await p.evaluate(() => ({src: JSON.parse(localStorage.getItem('qtv:sources') || '[]').length, fav: JSON.parse(localStorage.getItem('qtv:myList') || '[]').length}));
  ok(st2.src === 1 && st2.fav === 1, 'restored automatically from the app copy (no added items needed)');
  ok(p.errs.length === 0, 'page errors: ' + JSON.stringify(p.errs));
  await b.close();
})();
