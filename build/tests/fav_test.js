const {chromium} = require('playwright');
(async () => {
  const b = await chromium.launch(); const ok = (c, m) => console.log((c ? 'PASS ' : 'FAIL ') + m);
  const ctx = await b.newContext({viewport: {width: 400, height: 850}, deviceScaleFactor: 2});
  await ctx.addInitScript(() => {
    const cb = (id, ok, body) => setTimeout(() => window.__qtvCb(id, ok, body), 30);
    const deliver = (id, url, b64) => fetch(url).then(r => { if (!r.ok) throw new Error('HTTP ' + r.status); return r.arrayBuffer(); })
      .then(buf => { const u = new Uint8Array(buf); let s = ''; for (const x of u) s += String.fromCharCode(x); cb(id, true, b64 ? btoa(s) : new TextDecoder().decode(u)); }).catch(e => cb(id, false, e.message));
    window.QtvNative = { get: (id, url) => deliver(id, url, false), getB64: (id, url) => deliver(id, url, true), appVersion: () => 98 };
  });
  const p = await ctx.newPage(); const errs = []; p.on('pageerror', e => errs.push(e.message)); p.on('dialog', d => d.accept());
  await p.route(/ytimg|googleapis|gstatic|jsdelivr|nocookie|googleusercontent|youtube|githubusercontent|wikidata|anilist|tvmaze|drive\.google|iptv-org/, r => r.abort());
  await p.goto('file:///home/user/retube-src/assets/index.html'); await p.waitForSelector('.tile'); await p.waitForTimeout(2500);
  await p.click('#bAcctNav'); await p.waitForTimeout(300); await p.click('.am-mode [data-mode="iptv"]'); await p.waitForTimeout(300);
  await p.fill('#m3uUrl', 'http://127.0.0.1:8765/list.m3u'); await p.click('#addM3u'); await p.waitForTimeout(2000);
  const closeAll = () => p.evaluate(() => { document.getElementById('infoSheet').classList.remove('on'); document.getElementById('detailSheet').classList.remove('on'); document.getElementById('favPg').classList.remove('on'); });

  // favourite a film (♡ on its sheet) and a series (♡ on its page)
  await p.click('.navb[data-nav="movies"]'); await p.waitForTimeout(600);
  await p.click('#bBody .tile'); await p.waitForTimeout(600);
  const film = await p.$eval('#infoSheet', e => e.innerText.split('\n').find(l => l.includes('فيلم')) || '');
  await p.click('#infoSheet [data-mylist]'); await p.waitForTimeout(400); await closeAll();
  await p.click('.navb[data-nav="series"]'); await p.waitForTimeout(600);
  await p.click('#bBody .tile'); await p.waitForTimeout(900);
  const heart = await p.$('#detailSheet [data-mylist]'); if (heart) await heart.click(); await p.waitForTimeout(400); await closeAll();

  await p.click('#bFav'); await p.waitForTimeout(500);
  const fav = await p.$eval('#favBody', e => e.innerText.replace(/\s+/g, ' '));
  console.log('     fav page:', fav.slice(0, 160));
  ok(fav.includes('مفضلة IPTV') && fav.includes('مسلسل التجربة') && /فيلم/.test(fav.split('أفلام')[1] || ''), 'IPTV favourites page shows the film and the series');
  await p.screenshot({path: '/tmp/claude-0/s/376178886081/scratchpad/fav_page.png'});
  await closeAll();
  await p.click('.navb[data-nav="movies"]'); await p.waitForTimeout(600);
  ok((await p.$eval('#bBody', e => e.innerText)).includes('المفضلة'), 'favourites row on the IPTV films tab');

  // filter: playlist groups
  await p.click('#bFilter'); await p.waitForTimeout(400);
  const chips = await p.$$eval('#fltCats .chip', e => e.map(x => x.innerText.replace(/\s+/g, ' ')));
  ok(chips.some(c => c.startsWith('أفلام كوميدية') && c.endsWith('2')), 'filter lists playlist groups: ' + chips.join(' | '));
  await p.screenshot({path: '/tmp/claude-0/s/376178886081/scratchpad/flt_iptv.png'});
  for (const c of await p.$$('#fltCats .chip')) if ((await c.innerText()).startsWith('أفلام كوميدية')){ await c.click(); break; }
  await p.click('#fltSort [data-v="az"]'); await p.click('#fltApply'); await p.waitForTimeout(600);
  const grid = await p.$eval('#bBody', e => e.innerText.replace(/\s+/g, ' '));
  ok(grid.includes('أفلام كوميدية') && grid.includes('فيلم كوميدي أول') && !grid.includes('فيلم تجريبي من القائمة') && grid.includes('تنزيل الكل'), 'filtered grid: ' + grid.slice(0, 120));
  ok((await p.$eval('#bBody', e => e.innerText)).indexOf('فيلم كوميدي أول') < (await p.$eval('#bBody', e => e.innerText)).indexOf('فيلم كوميدي ثان'), 'sorted A–Z');
  await p.screenshot({path: '/tmp/claude-0/s/376178886081/scratchpad/flt_grid.png'});

  // YouTube mode: its own favourites and filter
  await p.click('#bAcctNav'); await p.waitForTimeout(300); await p.click('.am-mode [data-mode="yt"]'); await p.waitForTimeout(800);
  await p.click('.navb[data-nav="movies"]'); await p.waitForTimeout(600);
  ok(!(await p.$eval('#bBody', e => e.innerText)).includes('فيلم كوميدي'), 'YouTube films tab not filtered by the IPTV choice');
  await p.click('#bFav'); await p.waitForTimeout(500);
  const fy = await p.$eval('#favBody', e => e.innerText);
  ok(!fy.includes('مسلسل التجربة') && !fy.includes('مفضلة IPTV'), 'YouTube favourites do not show IPTV items');
  ok(errs.length === 0, 'page errors: ' + JSON.stringify(errs)); await b.close();
})();
