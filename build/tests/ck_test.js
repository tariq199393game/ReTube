const {chromium, devices} = require('playwright');
const PASS = 'Zq9pass44', USER = 'alice77';
(async () => { const b = await chromium.launch(); const ok = (c, m) => console.log((c ? 'PASS ' : 'FAIL ') + m);
  const cases = [
    ['home-locked', 'الحساب مقفل على عنوان', '403 on the stream (your case)'],
    ['dns', 'DNS', 'address blocked (DNS)'],
    ['ok', 'كل شيء يعمل', 'everything works'],
    ['expired', 'منتهي', 'expired account'],
  ];
  for (const [sc, want, label] of cases){
    const ctx = await b.newContext({...devices['Pixel 7']});
    await ctx.addInitScript(({PASS, USER, sc}) => { if (!sessionStorage.getItem('x')){ sessionStorage.setItem('x', 1);
        localStorage.setItem('qtv:iptvMigV1', '1'); localStorage.setItem('qtv:mode', '"yt"');
        localStorage.setItem('qtv:sources', JSON.stringify([{id: 'x1', type: 'xtream', name: 'مزوّدي', host: 'http://prov.example:8080', user: USER, pass: PASS}])); localStorage.setItem('qtv:active', '"x1"'); }
      const reply = (id, ok, body) => setTimeout(() => window.__qtvCb(id, ok, body), 30);
      window.QtvNative = { appVersion: () => 115, isMetered: () => true,
        get(id, url){
          if (sc === 'dns') return reply(id, false, 'Unable to resolve host "prov.example": No address associated with hostname');
          if (/player_api\.php/.test(url) && !/action=/.test(url)){
            const exp = sc === 'expired' ? 1600000000 : 2000000000;
            return reply(id, true, JSON.stringify({user_info: {auth: 1, status: sc === 'expired' ? 'Expired' : 'Active', exp_date: String(exp), active_cons: '0', max_connections: '1'}, server_info: {url: 'prov.example'}})); }
          if (/action=get_live_streams/.test(url)) return reply(id, true, JSON.stringify([{stream_id: 101, name: 'قناة 1', category_id: '1'}]));
          if (/\/live\//.test(url)) return sc === 'ok' ? reply(id, true, 'VIDEO:{"type":"video/mp2t"}') : reply(id, false, 'HTTP 403');
          reply(id, false, 'HTTP 404'); } }; }, {PASS, USER, sc});
    const p = await ctx.newPage(); const errs = []; p.on('pageerror', e => errs.push(e.message)); p.on('dialog', d => d.accept());
    await p.route(/^https?:/, r => r.abort());
    await p.goto('file:///home/user/retube-src/assets/index.html'); await p.waitForTimeout(3500);
    await p.click('#bAcctNav'); await p.waitForTimeout(400); await p.click('[data-am="iptv"]'); await p.waitForTimeout(600);
    await p.click('[data-chk="x1"]');
    await p.waitForSelector('#ckVerdict:not([hidden])', {timeout: 20000});
    const v = await p.textContent('#ckVerdict'), all = await p.textContent('#ckDlg');
    ok(v.includes(want), `${label}: «${v.trim().slice(0, 95)}…»`);
    ok(!all.includes(PASS) && !all.includes(USER), `${label}: password/username never shown`);
    if (sc === 'home-locked'){ await p.screenshot({path: '/tmp/claude-0/s/376178886081/scratchpad/ck_locked.png'});
      await p.evaluate(() => { window.__copied = ''; navigator.clipboard.writeText = t => { window.__copied = t; return Promise.resolve(); }; });
      await p.click('#ckCopy'); await p.waitForTimeout(300); const rep = await p.evaluate(() => window.__copied);
      ok(rep.includes('prov.example:8080') && rep.includes('HTTP 403') && !rep.includes(PASS), 'report to copy: server + reason, no password'); }
    ok(errs.length === 0, `${label}: page errors ${JSON.stringify(errs)}`);
    await ctx.close(); }
  await b.close(); })();
