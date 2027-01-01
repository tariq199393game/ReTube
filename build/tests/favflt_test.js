const {chromium} = require('playwright');
(async () => {
  const b = await chromium.launch(); const ok = (c, m) => console.log((c ? 'PASS ' : 'FAIL ') + m);
  const ctx = await b.newContext({viewport: {width: 400, height: 850}, deviceScaleFactor: 2});
  await ctx.addInitScript(() => {
    const cb = (id, ok, body) => setTimeout(() => window.__qtvCb(id, ok, body), 30);
    const deliver = (id, url, b64) => fetch(url).then(r => { if (!r.ok) throw new Error('HTTP ' + r.status); return r.arrayBuffer(); })
      .then(buf => { const u = new Uint8Array(buf); let s = ''; for (const x of u) s += String.fromCharCode(x); cb(id, true, b64 ? btoa(s) : new TextDecoder().decode(u)); }).catch(e => cb(id, false, e.message));
    window.QtvNative = { get: (id, url) => deliver(id, url, false), getB64: (id, url) => deliver(id, url, true), appVersion: () => 99 };
  });
  const p = await ctx.newPage(); const errs = []; p.on('pageerror', e => errs.push(e.message)); p.on('dialog', d => d.accept());
  await p.route(/ytimg|googleapis|gstatic|jsdelivr|nocookie|googleusercontent|youtube|githubusercontent|wikidata|anilist|tvmaze|drive\.google|iptv-org/, r => r.abort());
  await p.goto('file:///home/user/retube-src/assets/index.html'); await p.waitForSelector('.tile'); await p.waitForTimeout(2500);
  const closeAll = () => p.evaluate(() => ['infoSheet', 'detailSheet', 'favPg'].forEach(i => document.getElementById(i).classList.remove('on')));
  const filt = async (cat, show) => { await p.click('#bFilter'); await p.waitForTimeout(400);
    for (const c of await p.$$('#fltCats .chip')) if ((await c.innerText()).startsWith(cat)){ await c.click(); break; }
    await p.click('#fltShow [data-v="' + show + '"]'); await p.click('#fltApply'); await p.waitForTimeout(700);
    return p.$eval('#bBody', e => e.innerText.replace(/\s+/g, ' ')); };

  // YouTube: favourite «غزل البنات», then filter «المفضلة فقط»
  await p.click('.navb[data-nav="movies"]'); await p.waitForTimeout(500);
  await p.click('#bSearch'); await p.fill('#bq', 'غزل البنات'); await p.waitForTimeout(600);
  await p.click('#bBody .tile'); await p.waitForTimeout(600); await p.click('#infoSheet [data-mylist]'); await p.waitForTimeout(300); await closeAll();
  await p.fill('#bq', ''); await p.keyboard.press('Escape'); await p.waitForTimeout(400);
  let t = await filt('الكل', 'fav');
  ok(t.includes('غزل البنات') && !t.includes('عسل اسود'), 'YouTube: «المفضلة فقط» shows only favourites: ' + t.slice(0, 90));
  await p.click('#bFilter'); await p.waitForTimeout(300); await p.click('#fltReset'); await p.click('#fltApply'); await p.waitForTimeout(500);

  // IPTV: favourite one of the two comedy films; category + «المفضلة فقط»
  await p.click('#bAcctNav'); await p.waitForTimeout(300); await p.click('.am-mode [data-mode="iptv"]'); await p.waitForTimeout(300);
  await p.fill('#m3uUrl', 'http://127.0.0.1:8765/list.m3u'); await p.click('#addM3u'); await p.waitForTimeout(2000);
  await p.click('.navb[data-nav="movies"]'); await p.waitForTimeout(600);
  for (const tl of await p.$$('#bBody .tile')){ if ((await tl.innerText()).includes('فيلم كوميدي ثان')){ await tl.click(); break; } }
  await p.waitForTimeout(600); await p.click('#infoSheet [data-mylist]'); await p.waitForTimeout(300); await closeAll();
  t = await filt('أفلام كوميدية', 'fav');
  ok(t.includes('فيلم كوميدي ثان') && !t.includes('فيلم كوميدي أول') && !t.includes('فيلم تجريبي'), 'IPTV: category + «المفضلة فقط»: ' + t.slice(0, 90));
  await p.screenshot({path: '/tmp/claude-0/s/376178886081/scratchpad/favflt.png'});
  ok(!t.includes('غزل البنات'), 'IPTV results have no YouTube favourite');
  const bar = await p.$eval('#fltBar', e => e.innerText.replace(/\s+/g, ' ')).catch(() => '');
  ok(bar.includes('المفضلة فقط') && bar.includes('أفلام كوميدية'), 'active filters shown under the bar: ' + bar);
  ok(errs.length === 0, 'page errors: ' + JSON.stringify(errs)); await b.close();
})();
