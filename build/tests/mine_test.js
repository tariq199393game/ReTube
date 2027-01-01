const {chromium, devices} = require('playwright');
const URL0 = 'file:///home/user/retube-src/assets/index.html';
const BLOCK = /ytimg|googleapis|gstatic|jsdelivr|nocookie|googleusercontent|youtube|githubusercontent|wikidata|anilist|tvmaze|drive\.google|iptv-org|example\.com/;
const OWN = [{id: 'own1', tab: 'movies', title: 'رحلتي إلى البحر', raw: 'رحلتي إلى البحر.mp4', host: 'url', url: 'https://example.com/mine.mp4', added: Date.now()}];
(async () => {
  const b = await chromium.launch(); const ok = (c, m) => console.log((c ? 'PASS ' : 'FAIL ') + m);
  const mk = async (init) => { const ctx = await b.newContext({...devices['Pixel 7']}); await ctx.addInitScript(init);
    const p = await ctx.newPage(); p.errs = []; p.on('pageerror', e => p.errs.push(e.message)); p.on('dialog', d => d.accept()); await p.route(BLOCK, r => r.abort()); return p; };
  const tabs = p => p.$$eval('#bottom .navb[data-nav]', e => e.filter(x => getComputedStyle(x).display !== 'none').map(x => x.dataset.nav).join(','));
  const search = async (p, nav, q) => { await p.click('.navb[data-nav="' + nav + '"]'); await p.waitForTimeout(400); await p.click('#bSearch'); await p.fill('#bq', q); await p.waitForTimeout(500);
    const t = await p.$eval('#bBody', e => e.innerText.replace(/\s+/g, ' ')); await p.fill('#bq', ''); await p.keyboard.press('Escape'); await p.waitForTimeout(300); return t; };

  // 1) no IPTV account: YouTube on series; three modes; «إضافاتي»
  let p = await mk(`localStorage.setItem('qtv:library', ${JSON.stringify(JSON.stringify(OWN))}); localStorage.setItem('qtv:mode', '"iptv"'); localStorage.setItem('qtv:nav', '"movies"');`);
  await p.goto(URL0); await p.waitForSelector('.tile'); await p.waitForTimeout(2500);
  ok(await tabs(p) === 'movies,series,shows,plays' && (await p.$eval('.navb.on', e => e.dataset.nav)) === 'series', 'no account: starts in YouTube on «مسلسلات»');
  await p.click('#bAcctNav'); await p.waitForTimeout(300);
  const modes = await p.$$eval('.am-mode [data-mode]', e => e.map(x => x.innerText.replace(/\s+/g, ' ')));
  ok(modes.length === 3 && modes[1].startsWith('إضافاتي') && modes[1].includes('1 عنصر'), 'three modes: ' + modes.join(' | '));
  await p.screenshot({path: '/tmp/claude-0/s/376178886081/scratchpad/mine_menu.png'});
  await p.evaluate(() => document.getElementById('acctMenu').classList.remove('on'));
  let t = await search(p, 'movies', 'رحلتي');
  ok(t.includes('لا توجد نتائج'), 'YouTube mode: own film not there');
  ok(!(await search(p, 'movies', 'غزل البنات')).includes('لا توجد نتائج'), 'YouTube mode: catalog films there');
  await p.click('#bAcctNav'); await p.waitForTimeout(300); await p.click('.am-mode [data-mode="mine"]'); await p.waitForTimeout(700);
  t = await search(p, 'movies', 'رحلتي');
  ok(t.includes('رحلتي إلى البحر') && !t.includes('لا توجد نتائج'), '«إضافاتي»: own film there');
  ok((await search(p, 'movies', 'غزل البنات')).includes('لا توجد نتائج'), '«إضافاتي»: no catalog films');
  await p.click('.navb[data-nav="movies"]'); await p.waitForTimeout(500);
  ok((await p.textContent('#bTitle')).startsWith('إضافاتي'), 'title: ' + await p.textContent('#bTitle'));
  await p.screenshot({path: '/tmp/claude-0/s/376178886081/scratchpad/mine_movies.png'});

  // 2) grid button (YouTube films)
  await p.click('#bAcctNav'); await p.waitForTimeout(300); await p.click('.am-mode [data-mode="yt"]'); await p.waitForTimeout(700);
  await p.click('.navb[data-nav="movies"]'); await p.waitForTimeout(600);
  await p.click('#bGrid'); await p.waitForTimeout(700);
  const chips = await p.$$eval('.bgchips .chip', e => e.map(x => x.innerText.replace(/\s+/g, ' ')));
  const n0 = 1e9, rowsOn = !!(await p.$('#bBody .row'));
  const gridLayout = await p.$eval('.bgchips', e => getComputedStyle(e).display === 'grid' && e.getBoundingClientRect().height > 100);
  ok(chips.length > 2 && chips[0].startsWith('الكل') && gridLayout && rowsOn, 'grid on: ' + chips.length + ' categories as a grid on top, content rows kept');
  await p.screenshot({path: '/tmp/claude-0/s/376178886081/scratchpad/bgrid.png'});
  const c2 = (await p.$$('.bgchips .chip'))[2]; const c2t = (await c2.innerText()).split('\n')[0]; await c2.click(); await p.waitForTimeout(700);
  const n1 = await p.$$eval('#bBody .tgrid .tile', e => e.length);
  ok(n1 > 0 && n1 < n0 && (await p.$eval('.bgchips .chip.on', e => e.innerText)).startsWith(c2t), 'category «' + c2t + '» shows ' + n1 + ' cards');
  await p.click('.bgchips .chip'); await p.waitForTimeout(500); await p.click('#bGrid'); await p.waitForTimeout(600);
  ok(!!(await p.$('#bBody .row')) && !(await p.$('.bgchips')), 'grid off: categories grid hidden, rows as usual');
  ok(p.errs.length === 0, 'page errors: ' + JSON.stringify(p.errs));

  // 3) with an IPTV account (last mode YouTube): starts in IPTV on series
  p = await mk(`localStorage.setItem('qtv:iptvMigV1', '1'); localStorage.setItem('qtv:mode', '"yt"'); localStorage.setItem('qtv:nav', '"movies"');
    localStorage.setItem('qtv:sources', JSON.stringify([{id: 't1', type: 'm3u', name: 'x', url: 'http://127.0.0.1:8765/list.m3u'}])); localStorage.setItem('qtv:active', '"t1"');
    window.QtvNative = { get(id, url){ fetch(url).then(r => r.text()).then(t => window.__qtvCb(id, true, t)).catch(e => window.__qtvCb(id, false, e.message)); },
      getB64(id, url){ fetch(url).then(r => r.arrayBuffer()).then(buf => { let s = ''; for (const x of new Uint8Array(buf)) s += String.fromCharCode(x); window.__qtvCb(id, true, btoa(s)); }).catch(e => window.__qtvCb(id, false, e.message)); }, appVersion: () => 106 };`);
  await p.goto(URL0); await p.waitForTimeout(3500);
  ok(await tabs(p) === 'tv,movies,series' && (await p.$eval('.navb.on', e => e.dataset.nav)) === 'series', 'with an IPTV account: starts in IPTV on «مسلسلات» (' + await tabs(p) + ')');
  ok(p.errs.length === 0, 'page errors: ' + JSON.stringify(p.errs));
  await b.close();
})();
