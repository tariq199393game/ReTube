const {chromium} = require('playwright'); const fs = require('fs');
const LIST = '/tmp/claude-0/s/376178886081/scratchpad/iptv/list.m3u';
(async () => {
  const b = await chromium.launch(); const ok = (c, m) => console.log((c ? 'PASS ' : 'FAIL ') + m);
  const ctx = await b.newContext({viewport: {width: 400, height: 850}, deviceScaleFactor: 2});
  await ctx.addInitScript(() => {
    const cb = (id, ok, body) => setTimeout(() => window.__qtvCb(id, ok, body), 30);
    const deliver = (id, url, b64) => fetch(url).then(r => { if (!r.ok) throw new Error('HTTP ' + r.status); return r.arrayBuffer(); })
      .then(buf => { const u = new Uint8Array(buf); let s = ''; for (const x of u) s += String.fromCharCode(x); cb(id, true, b64 ? btoa(s) : new TextDecoder().decode(u)); }).catch(e => cb(id, false, e.message));
    window.QtvNative = { get: (id, url) => deliver(id, url, false), getB64: (id, url) => deliver(id, url, true), appVersion: () => 103, vlcAvailable: () => true, setAudioLang(){},
      playVlc: (id) => cb(id, true, JSON.stringify({pos: 0, dur: 0})) };
  });
  const p = await ctx.newPage(); p.on('console', m => { if (m.type() === 'warning' || m.type() === 'error') console.log('     console:', m.text().slice(0, 200)); }); const errs = []; p.on('pageerror', e => errs.push(e.message)); p.on('dialog', d => d.accept());
  const toasts = []; await p.exposeFunction('__t', m => toasts.push(m));
  await p.route(/ytimg|googleapis|gstatic|jsdelivr|nocookie|googleusercontent|youtube|githubusercontent|wikidata|anilist|tvmaze|drive\.google|iptv-org/, r => r.abort());
  await p.goto('file:///home/user/retube-src/assets/index.html'); await p.waitForSelector('.tile'); await p.waitForTimeout(2500);
  await p.evaluate(() => { let last = ''; setInterval(() => { const t = document.getElementById('toast'); if (t && t.textContent !== last){ last = t.textContent; window.__t((performance.now() / 1000).toFixed(1) + 's ' + last); } }, 100); });
  const rows = () => p.$$eval('#bBody .row', e => e.map(r => (r.querySelector('h2') || {}).textContent + ': ' + [...r.querySelectorAll('.tile .t-name')].map(x => x.textContent).join(', ')));
  const closeAll = () => p.evaluate(() => ['infoSheet', 'detailSheet'].forEach(i => document.getElementById(i).classList.remove('on')));
  await p.click('#bAcctNav'); await p.waitForTimeout(300); await p.click('.am-mode [data-mode="iptv"]'); await p.waitForTimeout(300);
  await p.fill('#m3uUrl', 'http://127.0.0.1:8765/list.m3u'); await p.click('#addM3u'); await p.waitForTimeout(2000);
  await p.click('#mobSrc'); await p.waitForTimeout(300); await p.click('#ipSeg [data-k="x"]');
  await p.fill('#xHost', 'http://127.0.0.1:8765'); await p.fill('#xUser', 'u'); await p.fill('#xPass', 'p'); await p.click('#addX'); await p.waitForTimeout(2500);
  await p.click('.navb[data-nav="movies"]'); await p.waitForTimeout(700);
  let r = await rows(); console.log('     rows:', JSON.stringify(r));
  const fresh = r.find(x => x.startsWith('أضيف حديثاً')) || '';
  ok(fresh.includes('فيلم Xtream التجريبي') && !fresh.includes('فيلم Xtream الثاني') && !fresh.includes('فيلم كوميدي'), 'first load: only the Xtream film added 2 days ago is new');

  // a new film appears in the playlist → «التحديث»
  fs.appendFileSync(LIST, '#EXTINF:-1 group-title="أفلام كوميدية",فيلم جديد جداً\nhttp://127.0.0.1:8765/movie/u/p/50.mp4\n');
  await p.click('#mobSrc').catch(() => {}); await p.evaluate(() => document.getElementById('dlg').close());

  await p.click('#bAcctNav'); await p.waitForTimeout(300); await p.click('[data-am="ref"]'); await p.waitForTimeout(9000);
  console.log('     toasts:', JSON.stringify([...new Set(toasts)].filter(t => /IPTV|جارٍ|✓/.test(t))));
  ok(toasts.some(t => /IPTV: 1 فيلم\/مسلسل جديد/.test(t)), '«التحديث» reports 1 new IPTV item');
  await p.click('.navb[data-nav="movies"]'); await p.waitForTimeout(700);
  r = await rows();
  ok((r.find(x => x.startsWith('أضيف حديثاً')) || '').includes('فيلم جديد جداً'), 'the new film is in «أضيف حديثاً»');

  // recently played
  for (const t of await p.$$('#bBody .tile')) if ((await t.innerText()).includes('فيلم كوميدي أول')){ await t.click(); break; }
  await p.waitForTimeout(500); await p.click('#infoSheet [data-play]'); await p.waitForTimeout(800); await closeAll();
  await p.click('.navb[data-nav="series"]'); await p.waitForTimeout(600); await p.click('.navb[data-nav="movies"]'); await p.waitForTimeout(600);
  r = await rows(); console.log('     rows:', JSON.stringify(r.slice(0, 3)));
  ok((r.find(x => x.startsWith('شوهد مؤخراً')) || '').includes('فيلم كوميدي أول'), 'played film in «شوهد مؤخراً»');
  await p.click('.navb[data-nav="series"]'); await p.waitForTimeout(600);
  for (const t of await p.$$('#bBody .tile')) if ((await t.innerText()).includes('مسلسل التجربة')){ await t.click(); break; }
  await p.waitForTimeout(900); await p.click('#dsAct [data-ep]'); await p.waitForTimeout(800); await closeAll();
  await p.click('.navb[data-nav="movies"]'); await p.waitForTimeout(500); await p.click('.navb[data-nav="series"]'); await p.waitForTimeout(600);
  r = await rows();
  ok((r.find(x => x.startsWith('شوهد مؤخراً')) || '').includes('مسلسل التجربة'), 'series with a played episode in «شوهد مؤخراً»');
  await p.screenshot({path: '/tmp/claude-0/s/376178886081/scratchpad/lists.png'});
  await p.click('#bAcctNav'); await p.waitForTimeout(300); await p.click('.am-mode [data-mode="yt"]'); await p.waitForTimeout(800);
  r = await rows(); ok(!r.some(x => x.startsWith('شوهد مؤخراً')), 'YouTube mode has no IPTV rows');
  ok(errs.length === 0, 'page errors: ' + JSON.stringify(errs)); await b.close();
})();
