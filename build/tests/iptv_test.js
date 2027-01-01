const {chromium} = require('playwright');
const URL0 = 'file:///home/user/retube-src/assets/index.html';
const BLOCK = /ytimg|googleapis|gstatic|jsdelivr|nocookie|googleusercontent|youtube|githubusercontent|wikidata|anilist|tvmaze|drive\.google/;
(async () => {
  const b = await chromium.launch();
  const ok = (c, m) => console.log((c ? 'PASS ' : 'FAIL ') + m);

  // A) an old install that only had the automatic iptv-org list
  {
    const ctx = await b.newContext({viewport: {width: 400, height: 850}});
    await ctx.addInitScript(() => { if (!localStorage.getItem('qtv:iptvMigV1')) localStorage.setItem('qtv:sources', JSON.stringify([{id:'iptvorg-ara', type:'m3u', name:'Arabic channels (iptv-org)', url:'https://iptv-org.github.io/iptv/languages/ara.m3u'}])); });
    const p = await ctx.newPage(); let iptvorg = 0;
    await p.route(/iptv-org/, r => { iptvorg++; r.abort(); }); await p.route(BLOCK, r => r.abort());
    await p.goto(URL0); await p.waitForSelector('.tile'); await p.waitForTimeout(2500);
    ok(await p.$eval('#navTv', e => getComputedStyle(e).display === 'none'), 'old install: automatic iptv-org list removed, «مباشر» hidden');
    ok(iptvorg === 0, 'old install: no request to iptv-org (' + iptvorg + ')');
    await ctx.close();
  }

  // B) fresh install → add M3U → Xtream → restart → delete
  const ctx = await b.newContext({viewport: {width: 400, height: 850}});
  const p = await ctx.newPage(); const errs = []; p.on('pageerror', e => errs.push(e.message));
  await p.route(BLOCK, r => r.abort()); await p.route(/iptv-org/, r => r.abort());
  await p.goto(URL0); await p.waitForSelector('.tile'); await p.waitForTimeout(2500);
  ok(await p.$eval('#navTv', e => getComputedStyle(e).display === 'none'), 'fresh install: «مباشر» hidden');

  await p.click('#bAcctNav'); await p.waitForTimeout(400);
  const row = await p.$('[data-am="iptv"]');
  ok(!!row, 'menu has IPTV row: ' + (row ? (await row.innerText()).replace(/\s+/g, ' ') : '-'));
  await row.click(); await p.waitForTimeout(400);
  ok(await p.$eval('#dlg', d => d.open), 'IPTV dialog opens');
  await p.screenshot({path: '/tmp/claude-0/s/376178886081/scratchpad/iptv_dlg.png'});

  await p.fill('#m3uName', 'قائمتي'); await p.fill('#m3uUrl', 'http://127.0.0.1:8765/list.m3u'); await p.click('#addM3u');
  await p.waitForTimeout(1500);
  ok(!(await p.$eval('#dlg', d => d.open)), 'dialog closes after adding');
  ok((await p.$eval('#navTv', e => getComputedStyle(e).display !== 'none')) && await p.$eval('#navTv', e => e.classList.contains('on')), '«مباشر» visible and open');
  const chs = await p.$$eval('#chs .ch b', e => e.map(x => x.textContent));
  ok(chs.length === 3, 'live channels: ' + chs.join(', '));
  console.log('     meta:', await p.textContent('#meta'), '| groups:', (await p.$$eval('#groups .g span', e => e.map(x => x.textContent))).join(', '));
  await p.screenshot({path: '/tmp/claude-0/s/376178886081/scratchpad/iptv_tv.png'});

  for (const [nav, q] of [['movies', 'فيلم تجريبي'], ['series', 'مسلسل التجربة']]){
    await p.click('.navb[data-nav="' + nav + '"]'); await p.waitForTimeout(600);
    await p.click('#bSearch'); await p.fill('#bq', q); await p.waitForTimeout(600);
    const t = await p.$eval('#bBody', e => e.innerText.replace(/\s+/g, ' ').slice(0, 80));
    ok(t.includes(q) && !t.includes('لا توجد نتائج'), nav + ' tab finds playlist item «' + q + '»: ' + t);
    await p.fill('#bq', ''); await p.keyboard.press('Escape'); await p.waitForTimeout(300);
  }

  await p.click('#bAcctNav'); await p.waitForTimeout(300); await p.click('[data-am="iptv"]'); await p.waitForTimeout(300);
  await p.fill('#xHost', 'http://127.0.0.1:8765'); await p.fill('#xUser', 'u'); await p.fill('#xPass', 'p'); await p.click('#addX');
  await p.waitForTimeout(2000);
  ok((await p.$$eval('#chs .ch b', e => e.map(x => x.textContent))).includes('قناة Xtream الأولى'), 'Xtream live channel listed');
  await p.click('.navb[data-nav="movies"]'); await p.waitForTimeout(600);
  await p.click('#bSearch'); await p.fill('#bq', 'Xtream'); await p.waitForTimeout(600);
  ok((await p.$eval('#bBody', e => e.innerText)).includes('فيلم Xtream التجريبي'), 'Xtream film in Films tab');
  await p.fill('#bq', ''); await p.keyboard.press('Escape'); await p.click('#navTv'); await p.waitForTimeout(500);

  await p.reload(); await p.waitForTimeout(3500);
  ok(await p.$eval('#navTv', e => getComputedStyle(e).display !== 'none' && e.classList.contains('on')), 'after restart: opens on «مباشر»');

  await p.click('#mobSrc'); await p.waitForTimeout(300);
  while (await p.$('#srcList [data-del]')){ await p.click('#srcList [data-del]'); await p.waitForTimeout(500); }
  await p.click('#dlgClose'); await p.waitForTimeout(500);
  ok(await p.$eval('#navTv', e => getComputedStyle(e).display === 'none') && await p.$eval('.navb[data-nav="series"]', e => e.classList.contains('on')), 'all sources deleted: «مباشر» hidden, back to Series');
  ok(errs.length === 0, 'page errors: ' + JSON.stringify(errs));
  await b.close();
})();
