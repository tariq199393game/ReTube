const {chromium, devices} = require('playwright');
const PASS = 'S3cretPw77', HOST = 'http://127.0.0.1:9';
(async () => { const b = await chromium.launch(); const ok = (c, m) => console.log((c ? 'PASS ' : 'FAIL ') + m);
  const native = `window.__nat = {priv: null, pub: null, exported: null, importText: null};
    const cb = (id, ok, body) => setTimeout(() => window.__qtvCb(id, ok, body), 10);
    window.QtvNative = { appVersion: () => 112,
      setPubBackup(t){ __nat.pub = t; },
      saveBackup(id, data){ __nat.priv = data; if (__nat.pub === null) __nat.pub = data; cb(id, true, JSON.stringify({pub: 'Download/ReTube/ReTube-backup.json'})); },
      loadBackup(id){ cb(id, true, ''); },
      exportBackup(id, data, name){ __nat.exported = data; cb(id, true, 'ok'); },
      importBackup(id){ cb(id, true, __nat.importText || localStorage.getItem('__imp') || ''); } };`;
  // ---- device A: account + favourites, no password yet
  const ctxA = await b.newContext({...devices['Pixel 7']});
  await ctxA.addInitScript(({PASS, HOST}) => { if (sessionStorage.getItem('x')) return; sessionStorage.setItem('x', 1);
    localStorage.setItem('qtv:iptvMigV1', '1');
    localStorage.setItem('qtv:sources', JSON.stringify([{id: 'x1', type: 'xtream', name: 'Xtream · bob@127.0.0.1', host: HOST, user: 'bob', pass: PASS}]));
    localStorage.setItem('qtv:active', '"x1"');
    localStorage.setItem('qtv:myList', JSON.stringify([{k: 'yt:abc', title: 'مسلسل يوتيوب', vid: 'abc'}, {k: 'iptv', title: 'قناة', url: HOST + '/live/bob/' + PASS + '/5.ts'}]));
    localStorage.setItem('qtv:mode', '"yt"'); }, {PASS, HOST});
  await ctxA.addInitScript(native);
  const p = await ctxA.newPage(); const errs = []; p.on('pageerror', e => errs.push(e.message)); p.on('dialog', d => d.accept());
  await p.route(/^https?:/, r => r.abort());
  await p.goto('file:///home/user/retube-src/assets/index.html'); await p.waitForTimeout(6000);
  let n = await p.evaluate(() => __nat);
  ok(n.priv && n.priv.includes(PASS) && n.priv.includes('qtv:sources'), 'private copy (inside the app) is complete: has the IPTV account');
  ok(n.pub && !n.pub.includes(PASS) && !n.pub.includes('qtv:sources') && n.pub.includes('abc') && JSON.parse(n.pub).noIptv === 1, 'public copy without password: no IPTV password anywhere, YouTube favourite kept');
  // open backup page, set password
  await p.click('#bAcctNav'); await p.waitForTimeout(500); await p.click('[data-am="bk"]'); await p.waitForTimeout(600);
  const txt = await p.textContent('#setBody'); ok(txt.includes('ضع كلمة مرور لتُحفظ حساباتك'), 'backup page warns: set a password to keep the IPTV accounts');
  await p.screenshot({path: '/tmp/claude-0/s/376178886081/scratchpad/sec_page.png'});
  await p.click('#bkPw'); await p.waitForTimeout(300);
  await p.fill('#pwA', 'abc'); await p.fill('#pwB', 'abc'); await p.click('#pwOk'); await p.waitForTimeout(200);
  ok(await p.isVisible('#pwErr'), 'too short password refused');
  await p.screenshot({path: '/tmp/claude-0/s/376178886081/scratchpad/sec_dlg.png'});
  await p.fill('#pwA', 'my-backup-pw'); await p.fill('#pwB', 'my-backup-pw'); await p.click('#pwOk');
  await p.waitForFunction(() => __nat.pub && __nat.pub.includes('"enc"'), null, {timeout: 30000});
  n = await p.evaluate(() => __nat);
  const e = JSON.parse(n.pub);
  ok(e.enc && e.enc.alg === 'AES-GCM' && e.enc.it === 600000 && !n.pub.includes(PASS) && !n.pub.includes('abc"') , 'after the password: public copy encrypted (AES-GCM, 600k), nothing readable inside');
  ok(!n.priv.includes('bkKey'), 'the key is never written into a backup');
  await p.evaluate(() => document.getElementById('bkExp').click()); await p.waitForTimeout(3000);
  n = await p.evaluate(() => __nat); ok(n.exported && JSON.parse(n.exported).enc && !n.exported.includes(PASS), '«حفظ نسخة في ملف» is encrypted too');
  const encFile = n.pub; ok(errs.length === 0, 'device A errors ' + JSON.stringify(errs)); await ctxA.close();
  // ---- device B: fresh install, restore the encrypted file
  const ctxB = await b.newContext({...devices['Pixel 7']});
  await ctxB.addInitScript(native); await ctxB.addInitScript(t => { if (!localStorage.getItem('__imp')) localStorage.setItem('__imp', t); }, encFile);
  const q = await ctxB.newPage(); const errsB = []; q.on('pageerror', e => errsB.push(e.message)); q.on('dialog', d => d.accept());
  await q.route(/^https?:/, r => r.abort());
  await q.goto('file:///home/user/retube-src/assets/index.html'); await q.waitForTimeout(3500);
  await q.waitForSelector('[data-bko="go"]', {timeout: 8000}); ok(true, 'new install offers «استرجاع إعداداتك»'); await q.click('[data-bko="go"]');
  await q.waitForSelector('#pwA', {timeout: 5000}); await q.screenshot({path: '/tmp/claude-0/s/376178886081/scratchpad/sec_restore.png'});
  await q.fill('#pwA', 'wrong-one'); await q.keyboard.press('Enter');
  await q.waitForFunction(() => document.querySelector('#pwDlg p') && document.querySelector('#pwDlg p').textContent.includes('غير صحيحة'), null, {timeout: 30000});
  ok(true, 'wrong password: asked again');
  await q.fill('#pwA', 'my-backup-pw'); await q.keyboard.press('Enter');
  await q.waitForFunction(() => (localStorage.getItem('qtv:sources') || '').includes('S3cret'), null, {timeout: 60000}).catch(() => {}); await q.waitForTimeout(1500);
  const src = await q.evaluate(() => JSON.parse(localStorage.getItem('qtv:sources') || '[]'));
  const key = await q.evaluate(() => !!localStorage.getItem('qtv:bkKey'));
  ok(src.length === 1 && src[0].pass === PASS, 'restored on the new device with the right password: IPTV account back (' + src.map(x => x.name).join() + ')');
  ok(key, 'the new device keeps encrypting with the same password');
  ok(errsB.length === 0, 'device B errors ' + JSON.stringify(errsB));
  await b.close(); })();
