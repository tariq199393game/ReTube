const {chromium, devices} = require('playwright');
(async () => { const b = await chromium.launch(); const out = [];
  for (const [label, opts] of [['phone', {...devices['Pixel 7']}], ['tv', {viewport: {width: 1280, height: 720}}]]){
  const ctx = await b.newContext(opts);
  await ctx.addInitScript(() => { if (sessionStorage.getItem('x')) return; sessionStorage.setItem('x', 1);
    localStorage.setItem('qtv:iptvMigV1', '1'); localStorage.setItem('qtv:sources', JSON.stringify([{id: 'e1', type: 'm3u', name: '<img src=x onerror="window.__xss=(window.__xss||[]).concat(\'srcname\')">', url: 'http://127.0.0.1:8766/evil.m3u'}])); localStorage.setItem('qtv:active', '"e1"'); localStorage.setItem('qtv:mode', '"iptv"'); });
  await ctx.addInitScript(() => { window.QtvNative = { get(id, url){ fetch(url).then(r => r.text()).then(t => window.__qtvCb(id, true, t)).catch(e => window.__qtvCb(id, false, e.message)); }, appVersion: () => 111 }; });
  const p = await ctx.newPage(); const errs = []; p.on('pageerror', e => errs.push(e.message)); p.on('dialog', d => d.dismiss());
  await p.route(/^https?:\/\/(?!127\.0\.0\.1)/, r => r.abort());
  await p.goto('file:///home/user/retube-src/assets/index.html'); await p.waitForTimeout(4000);
  const tryClick = async (sel, wait = 700) => { try { const el = await p.$(sel); if (el){ await el.click({timeout: 1500}); await p.waitForTimeout(wait); return true; } } catch {} return false; };
  const navs = await p.$$eval('.navb[data-nav]:not([hidden])', a => a.map(x => x.dataset.nav));
  for (const n of navs){
    if (n === 'acct') continue;
    await p.evaluate(n => { const b = [...document.querySelectorAll('.navb[data-nav="'+n+'"]')].find(x => x.offsetParent); (b || document.querySelector('.navb[data-nav="'+n+'"]')).click(); }, n); await p.waitForTimeout(900);
    // open the first few tiles (details / series page), then back
    const tiles = await p.$$('#bBody .tile, #chGrid .ch, .chlist .ch, #view-tv [data-i]');
    for (let i = 0; i < Math.min(tiles.length, 4); i++){ try { await tiles[i].click({timeout: 1500}); await p.waitForTimeout(700); await p.keyboard.press('Escape'); await p.waitForTimeout(300); } catch {} }
    await tryClick('#bgBtn, [data-act=bgrid], .bgrid-btn'); await p.keyboard.press('Escape');
  }
  // search, favourites, filter, accounts dialog
  await p.evaluate(() => { try { const q = document.querySelector('#bq'); q.value = 'img'; q.dispatchEvent(new Event('input', {bubbles: true})); } catch {} }); await p.waitForTimeout(1200);
  for (const s of ['#favBtn, [data-act=fav]', '#fltBtn, #bFlt', '#bAcctNav']) { await tryClick(s); await p.keyboard.press('Escape'); }
  await tryClick('#bSrc, [data-proxy=bSrc]'); await p.waitForTimeout(800);
  const r = await p.evaluate(() => window.__xss || []);
  const shown = await p.evaluate(() => { const t = document.body.innerText; return {imgText: (t.match(/<img src=x/g) || []).length, injectedImgs: document.querySelectorAll('img[src="x"]').length}; });
  out.push(label + ' trap names shown as text: ' + shown.imgText + ' · real <img src=x> elements created: ' + shown.injectedImgs);
  await p.screenshot({path: __dirname + '/xss_' + label + '.png'});
  out.push(`${label}: ${r.length ? 'EXECUTED ← ' + [...new Set(r)].join(', ') : 'nothing executed'} · tabs visited ${navs.join(',')} · page errors ${errs.length}`);
  await ctx.close(); }
  console.log(out.join('\n')); await b.close(); })();
