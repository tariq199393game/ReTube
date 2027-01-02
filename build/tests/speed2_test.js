const {chromium, devices} = require('playwright');
(async () => { const b = await chromium.launch(); const ok = (c, m) => console.log((c ? 'PASS ' : 'FAIL ') + m);
  const counts = {};
  for (const f of ['__before.html', 'index.html']){
    const ctx = await b.newContext({...devices['Pixel 7']});
    await ctx.addInitScript(() => { if (!localStorage.getItem('qtv:sources')){ localStorage.setItem('qtv:iptvMigV1', '1');
        localStorage.setItem('qtv:sources', JSON.stringify([{id: 'b1', type: 'm3u', name: 'Big', url: 'http://127.0.0.1:8767/big.m3u'}])); localStorage.setItem('qtv:active', '"b1"');
        localStorage.setItem('qtv:seedState', JSON.stringify({'7Q5roDLYaQQ': {comp: {total: 5276, n: 3, est: false, anchors: {'1': 1700}}}})); }
      const cb = (id, ok, body) => window.__qtvCb(id, ok, body);
      window.QtvNative = { appVersion: () => 118, get(id, url){ fetch(url).then(r => r.text()).then(t => cb(id, true, t)).catch(e => cb(id, false, e.message)); },
        getB64(id, url){ fetch(url).then(r => r.arrayBuffer()).then(buf => { const a = new Uint8Array(buf); let s = ''; for (let j = 0; j < a.length; j += 0x8000) s += String.fromCharCode.apply(null, a.subarray(j, j + 0x8000)); cb(id, true, btoa(s)); }).catch(e => cb(id, false, e.message)); } }; });
    const p = await ctx.newPage(); const errs = []; p.on('pageerror', e => errs.push(e.message)); p.on('dialog', d => d.accept());
    await p.route(/^https?:\/\/(?!127\.0\.0\.1)/, r => r.abort());
    for (const launch of [1, 2]){
      await p.goto('file:///home/user/retube-src/assets/' + f); await p.waitForFunction(() => document.querySelectorAll('#bBody .tile').length > 5, null, {timeout: 60000});
      if (launch === 2 && f === 'index.html'){
        const early = await p.evaluate(() => JSON.parse(localStorage.getItem('qtv:seedState') || '{}'));
        ok(early['7Q5roDLYaQQ'] && early['7Q5roDLYaQQ'].comp && early['7Q5roDLYaQQ'].comp.anchors['1'] === 1700, 'catalog settings (episode split, duration) kept while the catalog waits');
      }
      await p.waitForTimeout(5000); }
    await p.click('#bAcctNav'); await p.waitForTimeout(400); await p.click('[data-am="iptv"]'); await p.waitForTimeout(800);
    counts[f] = (await p.textContent('#srcList')).match(/\d[\d,]* قناة[^✕]*/)?.[0];
    await p.keyboard.press('Escape'); await p.waitForTimeout(300);
    { const st = await p.evaluate(() => JSON.parse(localStorage.getItem('qtv:seedState') || '{}'));
      ok(st['7Q5roDLYaQQ'] && st['7Q5roDLYaQQ'].comp && st['7Q5roDLYaQQ'].comp.anchors['1'] === 1700, f + ': the episode split you set is kept'); }
    if (f === 'index.html'){
      await p.click('#bAcctNav'); await p.waitForTimeout(400); await p.click('.am-mode [data-mode="yt"]'); await p.waitForTimeout(1500);
      const yt = await p.evaluate(() => ({tiles: document.querySelectorAll('#bBody .tile').length, rows: [...document.querySelectorAll('#bBody .row h2, #bBody .row-h h2')].map(h => h.textContent.trim()).slice(0, 4).join(' | ')}));
      ok(yt.tiles > 50, 'switch to YouTube: catalog complete (' + yt.tiles + ' tiles · ' + yt.rows + ')');
    }
    ok(errs.length === 0, f + ' page errors ' + JSON.stringify(errs));
    await ctx.close(); }
  ok(counts['__before.html'] && counts['__before.html'] === counts['index.html'], `same list from the background thread: before «${counts['__before.html']}» · after «${counts['index.html']}»`);
  await b.close(); })();
