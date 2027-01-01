const {chromium} = require('playwright');
(async () => {
  const b = await chromium.launch(); const ok = (c, m) => console.log((c ? 'PASS ' : 'FAIL ') + m);
  const ctx = await b.newContext({viewport: {width: 400, height: 850}});
  await ctx.addInitScript(() => {
    const deliver = (id, url, asB64) => {
      if (/^https:/i.test(url)) return setTimeout(() => window.__qtvCb(id, false, 'Unable to parse TLS packet header'), 50);   // like the phone
      fetch(url).then(r => { if (!r.ok) throw new Error('HTTP ' + r.status); return r.arrayBuffer(); })
        .then(buf => { const u = new Uint8Array(buf); let s = ''; for (const x of u) s += String.fromCharCode(x); window.__qtvCb(id, true, asB64 ? btoa(s) : new TextDecoder().decode(u)); })
        .catch(e => window.__qtvCb(id, false, e.message));
    };
    window.QtvNative = { get: (id, url) => deliver(id, url, false), getB64: (id, url) => deliver(id, url, true) };
  });
  const p = await ctx.newPage(); const errs = []; p.on('pageerror', e => errs.push(e.message)); p.on('dialog', d => d.accept());
  await p.route(/ytimg|googleapis|gstatic|jsdelivr|nocookie|googleusercontent|youtube|githubusercontent|wikidata|anilist|tvmaze|drive\.google|iptv-org/, r => r.abort());
  await p.goto('file:///home/user/retube-src/assets/index.html'); await p.waitForSelector('.tile'); await p.waitForTimeout(2500);
  await p.click('#bAcctNav'); await p.waitForTimeout(300); await p.click('[data-am="iptv"]'); await p.waitForTimeout(300);
  await p.click('#ipSeg [data-k="x"]'); await p.fill('#xHost', 'https://127.0.0.1:8765'); await p.fill('#xUser', 'u'); await p.fill('#xPass', 'p'); await p.click('#addX');
  await p.waitForTimeout(2500);
  const chs = await p.$$eval('#chs .ch b', e => e.map(x => x.textContent));
  ok(chs.includes('قناة Xtream الأولى'), 'https Xtream on a plain-http server loads: ' + chs.join(', '));
  const src = (await p.evaluate(() => JSON.parse(localStorage.getItem('qtv:sources'))))[0];
  ok(src.host === 'http://127.0.0.1:8765', 'account address saved as http: ' + src.host);
  await p.click('#mobSrc'); await p.waitForTimeout(400);
  console.log('     card:', (await p.$eval('#srcList .ipc', e => e.innerText)).replace(/\s+/g, ' '));
  await p.click('#dlgClose');
  // a provider address that does not exist → Arabic reason
  await p.click('#mobSrc'); await p.waitForTimeout(300); await p.click('#ipSeg [data-k="url"]');
  await p.fill('#m3uUrl', 'http://127.0.0.1:8765/nothing.m3u'); await p.fill('#m3uName', 'غير موجود'); await p.click('#addM3u'); await p.waitForTimeout(1500);
  await p.click('#mobSrc'); await p.waitForTimeout(400);
  const cards = await p.$$eval('#srcList .ipc', e => e.map(x => x.innerText.replace(/\s+/g, ' ')));
  ok(cards.some(c => c.includes('غير موجود') && c.includes('404')), 'missing link explained: ' + cards[1]);
  ok(errs.length === 0, 'page errors: ' + JSON.stringify(errs));
  await b.close();
})();
