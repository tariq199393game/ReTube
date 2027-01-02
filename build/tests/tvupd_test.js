const {chromium} = require('playwright');
(async () => { const b = await chromium.launch(); const ok = (c, m) => console.log((c ? 'PASS ' : 'FAIL ') + m);
  const ctx = await b.newContext({viewport: {width: 1280, height: 720}});
  await ctx.addInitScript(() => { localStorage.setItem('qtv:appUpdInfo', JSON.stringify({app: 200, appName: '13.0', notes: 'تجربة'}));
    let n = 0; const cb = (id, ok, body) => setTimeout(() => window.__qtvCb(id, ok, body), 20);
    window.QtvNative = { appVersion: () => 118, isTV: () => true,
      dlStart(id){ cb(id, true, '77'); }, dlStatus(id){ n++; cb(id, true, JSON.stringify([{status: n >= 4 ? 'done' : 'running', bytes: n * 10e6, total: 46e6}])); },
      installDl(){ window.__installed = 1; return 'ok'; } }; });
  const p = await ctx.newPage(); const errs = []; p.on('pageerror', e => errs.push(e.message));
  await p.route(/^https?:/, r => r.abort());
  await p.goto('file:///home/user/retube-src/assets/index.html'); await p.waitForTimeout(4500);
  const f1 = await p.evaluate(() => document.activeElement && document.activeElement.dataset.upd);
  ok(f1 === 'get', 'TV: the banner opens with «تحديث الآن» selected');
  await p.keyboard.press('ArrowLeft'); const f2 = await p.evaluate(() => document.activeElement.dataset.upd);
  await p.keyboard.press('ArrowRight'); const f3 = await p.evaluate(() => document.activeElement.dataset.upd);
  ok(f2 === 'later' && f3 === 'get', '←/→ move between «تحديث الآن» and «لاحقاً»');
  await p.screenshot({path: '/tmp/claude-0/s/376178886081/scratchpad/tvupd.png'});
  await p.keyboard.press('Enter'); await p.waitForTimeout(700);
  const f4 = await p.evaluate(() => { const a = document.activeElement; return a && a !== document.body ? (a.className || a.tagName) : 'NOTHING'; });
  const bar = await p.evaluate(() => !!document.querySelector('#appUpd #updPct'));
  ok(bar && f4 !== 'NOTHING', 'OK starts the download, and the remote keeps a selection on the page (' + f4 + ')');
  const before = await p.evaluate(() => document.activeElement.outerHTML.slice(0, 60));
  await p.keyboard.press('ArrowDown'); await p.waitForTimeout(200); await p.keyboard.press('ArrowLeft'); await p.waitForTimeout(200);
  const after = await p.evaluate(() => document.activeElement.outerHTML.slice(0, 60));
  ok(before !== after, 'arrows still move around the page during the download');
  await p.waitForTimeout(6500);
  ok(await p.evaluate(() => window.__installed === 1 && !document.getElementById('appUpd')), 'download ends → installer opens, the bar goes away');
  ok(errs.length === 0, 'page errors ' + JSON.stringify(errs));
  await b.close(); })();
