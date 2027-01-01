const {chromium} = require('playwright');
const URL0 = 'file:///home/user/retube-src/assets/index.html';
const BLOCK = /ytimg|googleapis|gstatic|jsdelivr|nocookie|googleusercontent|youtube|githubusercontent|wikidata|anilist|tvmaze|drive\.google|iptv-org/;
const FAKE_NATIVE = () => {
  // stands in for the app's bridge: get() turns *mpegurl answers into the "VIDEO:" marker like the real one; getB64() returns raw bytes
  window.QtvNative = {
    get(id, url){ fetch(url).then(async r => { const ct = r.headers.get('content-type') || '';
      if (/mpegurl|^video\//i.test(ct)) return window.__qtvCb(id, true, 'VIDEO:{"url":"' + url + '"}');
      if (!r.ok) return window.__qtvCb(id, false, 'HTTP ' + r.status);
      window.__qtvCb(id, true, await r.text()); }).catch(e => window.__qtvCb(id, false, e.message)); },
    getB64(id, url){ fetch(url).then(r => { if (!r.ok) throw new Error('HTTP ' + r.status); return r.arrayBuffer(); }).then(b => { let s = ''; for (const x of new Uint8Array(b)) s += String.fromCharCode(x); window.__qtvCb(id, true, btoa(s)); }).catch(e => window.__qtvCb(id, false, e.message)); }
  };
};
(async () => {
  const b = await chromium.launch();
  const ok = (c, m) => console.log((c ? 'PASS ' : 'FAIL ') + m);
  const ctx = await b.newContext({viewport: {width: 400, height: 850}, deviceScaleFactor: 2});
  await ctx.addInitScript(FAKE_NATIVE);
  const p = await ctx.newPage(); const errs = []; p.on('pageerror', e => errs.push(e.message));
  p.on('dialog', d => d.accept());
  await p.route(BLOCK, r => r.abort());
  const vis = sel => p.$eval(sel, e => getComputedStyle(e).display !== 'none').catch(() => false);
  const tabs = () => p.$$eval('#bottom .navb[data-nav]', e => e.filter(x => getComputedStyle(x).display !== 'none').map(x => x.dataset.nav).join(','));
  const search = async (nav, q) => { await p.click('.navb[data-nav="' + nav + '"]'); await p.waitForTimeout(500); await p.click('#bSearch'); await p.fill('#bq', q); await p.waitForTimeout(500);
    const t = await p.$eval('#bBody', e => e.innerText.replace(/\s+/g, ' ')); await p.fill('#bq', ''); await p.keyboard.press('Escape'); await p.waitForTimeout(300); return t; };

  await p.goto(URL0); await p.waitForSelector('.tile'); await p.waitForTimeout(2500);
  ok(await tabs() === 'movies,series,shows,plays', 'start in YouTube mode, tabs: ' + await tabs());

  await p.click('#bAcctNav'); await p.waitForTimeout(400);
  ok(!!(await p.$('.am-mode [data-mode="iptv"]')), 'menu has the YouTube / IPTV switch');
  await p.screenshot({path: '/tmp/claude-0/s/376178886081/scratchpad/m_menu.png'});
  await p.click('.am-mode [data-mode="iptv"]'); await p.waitForTimeout(400);
  ok(await p.$eval('#dlg', d => d.open), 'IPTV with no account opens the accounts dialog');
  ok(await vis('.ip-f[data-f="url"]') && !(await vis('.ip-f[data-f="x"]')) && !(await vis('.ip-f[data-f="file"]')), 'only the link form is shown');
  await p.screenshot({path: '/tmp/claude-0/s/376178886081/scratchpad/m_dlg.png'});
  await p.click('#ipSeg [data-k="x"]'); await p.waitForTimeout(150);
  ok(await vis('.ip-f[data-f="x"]') && !(await vis('.ip-f[data-f="url"]')), 'Xtream tab shows the Xtream form');
  await p.click('#ipSeg [data-k="url"]');

  // the bug: playlist served as audio/x-mpegurl
  await p.fill('#m3uUrl', 'http://127.0.0.1:8765/list.m3u'); await p.fill('#m3uName', 'قائمتي'); await p.click('#addM3u');
  await p.waitForTimeout(1800);
  const chs = await p.$$eval('#chs .ch b', e => e.map(x => x.textContent));
  ok(chs.length === 3, 'M3U served as audio/x-mpegurl loads: ' + chs.length + ' channels');
  ok(await tabs() === 'tv,movies,series', 'IPTV mode tabs: ' + await tabs());
  let t = await search('movies', 'فيلم تجريبي');
  ok(t.includes('فيلم تجريبي من القائمة') && !t.includes('لا توجد نتائج'), 'IPTV films tab has the playlist film');
  await p.click('.navb[data-nav="movies"]'); await p.waitForTimeout(600);
  const body = await p.$eval('#bBody', e => e.innerText);
  ok(!body.includes('أضيف حديثاً') && !body.includes('كلاسيكيات السينما'), 'IPTV films tab has no YouTube rows');
  ok((await p.textContent('#bTitle')).startsWith('IPTV'), 'title shows the mode: ' + await p.textContent('#bTitle'));
  await p.screenshot({path: '/tmp/claude-0/s/376178886081/scratchpad/m_iptv_movies.png'});
  t = await search('movies', 'غزل البنات');
  ok(t.includes('لا توجد نتائج'), 'YouTube film not found in IPTV mode');

  // back to YouTube
  await p.click('#bAcctNav'); await p.waitForTimeout(300); await p.click('.am-mode [data-mode="yt"]'); await p.waitForTimeout(800);
  ok(await tabs() === 'movies,series,shows,plays', 'back in YouTube mode, tabs: ' + await tabs());
  t = await search('movies', 'فيلم تجريبي');
  ok(t.includes('لا توجد نتائج'), 'playlist film not in YouTube mode');
  t = await search('movies', 'غزل البنات');
  ok(t.includes('غزل البنات') && !t.includes('لا توجد نتائج'), 'YouTube films back');

  // get.php → Xtream ; a link that returns a web page → clear error
  await p.click('#bAcctNav'); await p.waitForTimeout(300); await p.click('[data-am="iptv"]'); await p.waitForTimeout(300);
  await p.fill('#m3uUrl', 'http://127.0.0.1:8765/get.php?username=u&password=p&type=m3u_plus&output=ts'); await p.click('#addM3u'); await p.waitForTimeout(2200);
  const srcs = await p.evaluate(() => JSON.parse(localStorage.getItem('qtv:sources')));
  ok(srcs.some(s => s.type === 'xtream' && s.user === 'u' && s.host === 'http://127.0.0.1:8765'), 'get.php link became an Xtream account');
  ok((await p.$$eval('#chs .ch b', e => e.map(x => x.textContent))).includes('قناة Xtream الأولى'), 'Xtream live channel listed');
  t = await search('movies', 'Xtream');
  ok(t.includes('فيلم Xtream التجريبي'), 'Xtream film in IPTV films');
  await p.click('#bAcctNav'); await p.waitForTimeout(300); await p.click('[data-am="iptv"]'); await p.waitForTimeout(300);
  await p.fill('#m3uUrl', 'http://127.0.0.1:8765/page.m3u'); await p.fill('#m3uName', 'رابط خاطئ'); await p.click('#addM3u'); await p.waitForTimeout(1500);
  await p.click('#bAcctNav'); await p.waitForTimeout(300); await p.click('[data-am="iptv"]'); await p.waitForTimeout(500);
  const cards = await p.$$eval('#srcList .ipc', e => e.map(x => x.innerText.replace(/\s+/g, ' ')));
  console.log('     cards:', JSON.stringify(cards));
  ok(cards.some(c => c.includes('رابط خاطئ') && c.includes('صفحة ويب')), 'broken link card says why');
  await p.screenshot({path: '/tmp/claude-0/s/376178886081/scratchpad/m_cards.png'});
  await p.click('#srcList .ipc [data-use]'); await p.waitForTimeout(1500);

  await p.reload(); await p.waitForTimeout(3500);
  ok(await tabs() === 'tv,movies,series' && await p.$eval('#navTv', e => e.classList.contains('on')), 'restart stays in IPTV mode on «مباشر»');
  ok((await p.$$eval('#chs .ch', e => e.length)) === 3, 'channels reload after restart');

  await p.click('#mobSrc'); await p.waitForTimeout(300);
  while (await p.$('#srcList [data-del]')){ await p.click('#srcList [data-del]'); await p.waitForTimeout(400); }
  await p.click('#dlgClose'); await p.waitForTimeout(500);
  ok(await tabs() === 'movies,series,shows,plays', 'all accounts deleted → YouTube mode');
  await p.click('#bAcctNav'); await p.waitForTimeout(300); await p.click('[data-am="set"]'); await p.waitForTimeout(400);
  ok(!!(await p.$('#stReset')), 'Settings has «مسح كل بيانات التطبيق»');
  ok(errs.length === 0, 'page errors: ' + JSON.stringify(errs));
  await b.close();
})();
