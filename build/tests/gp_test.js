const {chromium} = require('playwright');
(async () => {
  const b = await chromium.launch(); const ok = (c, m) => console.log((c ? 'PASS ' : 'FAIL ') + m);
  const ctx = await b.newContext({viewport: {width: 400, height: 850}});
  await ctx.addInitScript(() => {
    window.__log = []; window.__gp = [];        // queued results the fake Grabit player will give, one per open
    const cb = (id, ok, body) => setTimeout(() => window.__qtvCb(id, ok, body), 30);
    const deliver = (id, url, b64) => fetch(url).then(r => r.arrayBuffer()).then(buf => { const u = new Uint8Array(buf); let s = ''; for (const x of u) s += String.fromCharCode(x); cb(id, true, b64 ? btoa(s) : new TextDecoder().decode(u)); }).catch(e => cb(id, false, e.message));
    let engine = 'vlc', queue = '', res = '';
    window.QtvNative = { get: (id, url) => deliver(id, url, false), getB64: (id, url) => deliver(id, url, true), appVersion: () => 109, vlcAvailable: () => true, setAudioLang(){},
      setPlayer: e => { engine = e; }, setQueue: q => { queue = q; }, gpResult: () => res,
      playVlc: (id, url, title, start) => { window.__log.push({engine, url: url.split('/').pop(), start, queue: queue ? JSON.parse(queue) : null});
        res = engine === 'grabit' ? JSON.stringify(window.__gp.shift() || {index: 0, pos: 1000, dur: 2000000, watched: []}) : '';
        cb(id, true, JSON.stringify({pos: 61000, dur: 2000000})); } };
  });
  const p = await ctx.newPage(); const errs = []; p.on('pageerror', e => errs.push(e.message)); p.on('dialog', d => d.accept());
  await p.route(/ytimg|googleapis|gstatic|jsdelivr|nocookie|googleusercontent|youtube|githubusercontent|wikidata|anilist|tvmaze|drive\.google|iptv-org/, r => r.abort());
  await p.goto('file:///home/user/retube-src/assets/index.html'); await p.waitForSelector('.tile'); await p.waitForTimeout(2500);
  await p.click('#bAcctNav'); await p.waitForTimeout(300); await p.click('[data-am="set"]'); await p.waitForTimeout(400);
  ok((await p.$eval('#setBody [data-pl].on', e => e.dataset.pl)) === 'grabit', 'Settings: Grabit is the default player (' + (await p.$$eval('#setBody [data-pl]', e => e.map(x => x.textContent).join(' / '))) + ')');
  await p.evaluate(() => document.getElementById('setPg').classList.remove('on'));
  await p.click('#bAcctNav'); await p.waitForTimeout(300); await p.click('.am-mode [data-mode="iptv"]'); await p.waitForTimeout(300);
  await p.fill('#m3uUrl', 'http://127.0.0.1:8765/list.m3u'); await p.click('#addM3u'); await p.waitForTimeout(2000);
  await p.click('.navb[data-nav="series"]'); await p.waitForTimeout(600);
  for (const t of await p.$$('#bBody .tile')) if ((await t.innerText()).includes('مسلسل التجربة')){ await t.click(); break; }
  await p.waitForTimeout(900);

  // 1) an episode: Grabit with the season; back at episode 2, minute 2, episode 1 watched
  await p.evaluate(() => window.__gp.push({index: 1, pos: 120000, dur: 2400000, ended: false, watched: [0]}));
  await p.click('#dsAct [data-ep]'); await p.waitForTimeout(1200);
  let log = await p.evaluate(() => window.__log), L = log[log.length - 1];
  ok(L.engine === 'grabit' && L.queue && L.queue.items.length === 3 && L.queue.index === 0 && L.queue.series === 'مسلسل التجربة', 'episode opens Grabit with the season: ' + (L.queue ? L.queue.items.map(x => x.title).join(' | ') : '-'));
  const st = await p.evaluate(() => ({w: JSON.parse(localStorage.getItem('qtv:watched') || '[]'), pos: Object.fromEntries(Object.keys(localStorage).filter(k => k.startsWith('qtv:pos:')).map(k => [k.slice(8).split('/').pop(), localStorage.getItem(k)]))}));
  console.log('     stored:', JSON.stringify(st));
  ok(st.w.some(k => /11\.mkv$/.test(k)) && st.pos['12.mkv'] === '120', 'episode 1 watched, episode 2 resumes at 2:00');
  ok((await p.$eval('#dsAct .pbtn', e => e.innerText)).includes('الحلقة 2'), 'series page continues at episode 2: ' + (await p.$eval('#dsAct .pbtn', e => e.innerText)).replace(/\s+/g, ' '));

  // 2) ExoPlayer cannot play it → VLC, same episode
  await p.evaluate(() => window.__gp.push({index: 1, pos: 5000, dur: 0, fallback: true, watched: []}));
  await p.click('#dsAct [data-ep]'); await p.waitForTimeout(1500);
  log = await p.evaluate(() => window.__log);
  const [a, c] = log.slice(-2);
  ok(a.engine === 'grabit' && c.engine === 'vlc' && c.url === a.queue.items[a.queue.index].url.split('/').pop() && c.queue === null, 'fallback: reopened in VLC (' + a.engine + ' → ' + c.engine + ', ' + c.url + ')');

  // 3) a film: Grabit, no season
  await p.evaluate(() => document.getElementById('detailSheet').classList.remove('on'));
  await p.click('.navb[data-nav="movies"]'); await p.waitForTimeout(600); await p.click('#bBody .tile'); await p.waitForTimeout(600);
  await p.click('#infoSheet [data-play]'); await p.waitForTimeout(800);
  L = (await p.evaluate(() => window.__log)).pop();
  ok(L.engine === 'grabit' && L.queue === null, 'film: Grabit, single video');

  // 4) VLC chosen
  await p.evaluate(() => { document.getElementById('infoSheet').classList.remove('on'); localStorage.setItem('qtv:player', '"vlc"'); });
  await p.click('#bBody .tile'); await p.waitForTimeout(600); await p.click('#infoSheet [data-play]'); await p.waitForTimeout(800);
  L = (await p.evaluate(() => window.__log)).pop();
  ok(L.engine === 'vlc', 'VLC chosen in Settings: VLC opens');
  ok(errs.length === 0, 'page errors: ' + JSON.stringify(errs)); await b.close();
})();
