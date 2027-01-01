const {chromium, devices} = require('playwright');
const S = '/tmp/claude-0/s/376178886081/scratchpad/';
(async () => { const b = await chromium.launch(); const ok = (c, m) => console.log((c ? 'PASS ' : 'FAIL ') + m);
  const init = `localStorage.setItem('qtv:library', ${JSON.stringify(JSON.stringify([{id: 'own1', tab: 'series', title: 'رحلتي إلى البحر', raw: 'رحلتي.mp4', host: 'url', url: 'https://example.com/a.mp4', added: Date.now()}]))});
    localStorage.setItem('qtv:iptvMigV1','1'); localStorage.setItem('qtv:sources', JSON.stringify([{id:'t1',type:'m3u',name:'x',url:'http://127.0.0.1:8765/list.m3u'}])); localStorage.setItem('qtv:active','"t1"');
    window.QtvNative = { get(id, url){ fetch(url).then(r => r.text()).then(t => window.__qtvCb(id, true, t)).catch(e => window.__qtvCb(id, false, e.message)); },
      getB64(id, url){ fetch(url).then(r => r.arrayBuffer()).then(buf => { let s = ''; for (const x of new Uint8Array(buf)) s += String.fromCharCode(x); window.__qtvCb(id, true, btoa(s)); }).catch(e => window.__qtvCb(id, false, e.message)); }, appVersion: () => 110 };`;
  for (const [label, opts] of [['phone', {...devices['Pixel 7']}], ['tv', {viewport: {width: 1280, height: 720}}]]){
    const ctx = await b.newContext(opts); await ctx.addInitScript(init);
    const p = await ctx.newPage(); const errs = []; p.on('pageerror', e => errs.push(e.message)); p.on('dialog', d => d.accept());
    await p.route(/ytimg|googleapis|gstatic|jsdelivr|nocookie|youtube|githubusercontent|example\.com/, r => r.abort());
    await p.goto('file:///home/user/retube-src/assets/index.html'); await p.waitForTimeout(3500);
    const shot = async name => { await p.waitForTimeout(500); await p.screenshot({path: S + 'col_' + label + '_' + name + '.png'}); };
    const state = () => p.evaluate(() => { const on = document.querySelector((document.body.classList.contains('big') ? '#bigbar' : '#bottom') + ' .navb.on'); const bd = document.querySelector(document.body.classList.contains('big') ? '#bigMode' : '#bTitle .mode-badge');
      return {mode: getComputedStyle(document.body).getPropertyValue('--mode').trim(), badge: bd && bd.textContent, badgeBg: bd && getComputedStyle(bd).backgroundColor, nav: on && getComputedStyle(on).color}; });
    const want = {iptv: ['IPTV', 'rgb(34, 197, 94)'], yt: ['يوتيوب', 'rgb(255, 59, 59)'], mine: ['إضافاتي', 'rgb(59, 130, 246)']};
    for (const m of ['iptv', 'yt', 'mine']){
      if (m !== 'iptv'){ await p.click(label === 'tv' ? '#bigbar .nav-acct, #bAcctNav' : '#bAcctNav'); await p.waitForTimeout(400); if (m === 'yt' || label !== 'tv') {} await p.click('.am-mode [data-mode="' + m + '"]'); await p.waitForTimeout(800); }
      if (label === 'phone' && m === 'mine'){ await p.click('#bAcctNav'); await p.waitForTimeout(400); await shot('menu'); await p.evaluate(() => document.getElementById('acctMenu').classList.remove('on')); }
      const st = await state();
      ok(st.badge === want[m][0] && st.badgeBg === want[m][1] && st.nav === want[m][1], `${label} ${m}: badge «${st.badge}» ${st.badgeBg}, active tab ${st.nav}`);
      await shot(m);
    }
    ok(errs.length === 0, label + ' errors ' + JSON.stringify(errs)); await ctx.close();
  }
  await b.close(); })();
