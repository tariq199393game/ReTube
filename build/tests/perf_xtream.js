// IPTV start with a big M3U (31,815 entries), warm (2nd launch: IPTV cache filled), Chromium, CPU ×N:
// time to first tiles, longest frozen stretch of the page, CPU profile (inclusive, page code)
const {chromium, devices} = require('playwright');
const page_ = process.argv[2] || 'file:///home/user/retube-src/assets/index.html', runs = +(process.argv[3] || 3), rate = +(process.argv[4] || 6), prof = process.argv[5] === 'prof';
(async () => { const b = await chromium.launch(); let warm = null; const ctx0 = await b.newContext({...devices['Pixel 7']}); let inited = false; const T = [], F = [], inc = {}; let n = 0;
  for (let i = 0; i < runs + 1; i++){
    const ctx = ctx0; if (!inited){ inited = true;
    await ctx.addInitScript(w => {
      if (!localStorage.getItem('qtv:sources')) { localStorage.setItem('qtv:iptvMigV1', '1'); localStorage.setItem('qtv:sources', JSON.stringify([{id: 'x9', type: 'xtream', name: 'BigX', host: 'http://127.0.0.1:8768', user: 'u', pass: 'p'}])); localStorage.setItem('qtv:active', '"x9"'); }
      const cb = (id, ok, body) => window.__qtvCb(id, ok, body);
      window.QtvNative = { appVersion: () => 118, isTV: () => false,
        get(id, url){ fetch(url).then(r => r.text()).then(t => cb(id, true, t)).catch(e => cb(id, false, e.message)); },
        getB64(id, url){ fetch(url).then(r => r.arrayBuffer()).then(buf => { const a = new Uint8Array(buf); let s = ''; for (let j = 0; j < a.length; j += 0x8000) s += String.fromCharCode.apply(null, a.subarray(j, j + 0x8000)); cb(id, true, btoa(s)); }).catch(e => cb(id, false, e.message)); } };
      window.__long = 0; new PerformanceObserver(l => { for (const e of l.getEntries()) window.__long = Math.max(window.__long, e.duration); }).observe({type: 'longtask', buffered: true});
    }, null); }
    const p = await ctx.newPage(); await p.route(/^https?:\/\/(?!127\.0\.0\.1)/, r => r.abort());
    const c = await ctx.newCDPSession(p); await c.send('Emulation.setCPUThrottlingRate', {rate});
    if (prof && i){ await c.send('Profiler.enable'); await c.send('Profiler.setSamplingInterval', {interval: 300}); await c.send('Profiler.start'); }
    await p.goto(page_);
    await p.waitForFunction(() => { const t = document.querySelectorAll('#bBody .tile'); return t.length > 5 && document.body.classList.contains('m-iptv'); }, null, {timeout: 120000, polling: 50});
    const t = await p.evaluate(() => Math.round(performance.now()));
    await p.waitForTimeout(1500);
    const lg = await p.evaluate(() => Math.round(window.__long));
    if (prof && i){ const {profile} = await c.send('Profiler.stop'); n++;
      const byId = new Map(profile.nodes.map(x => [x.id, x])), parent = new Map(); for (const x of profile.nodes) for (const ch of x.children || []) parent.set(ch, x.id);
      const cnt = {}; profile.samples.forEach((s, j) => cnt[s] = (cnt[s] || 0) + (profile.timeDeltas[j] || 0));
      for (const [id, dt] of Object.entries(cnt)){ const seen = new Set(); let cur = +id;
        while (cur != null){ const y = byId.get(cur), u = y.callFrame.url; const k = (u.split('/').pop() || '(native)') + '::' + (y.callFrame.functionName || '(top)');
          if (!seen.has(k)){ seen.add(k); inc[k] = (inc[k] || 0) + dt; } cur = parent.get(cur); } } }
    if (i){ T.push(t); F.push(lg); }
    await p.close(); }
  await ctx0.close(); const med = a => a.slice().sort((x, y) => x - y)[a.length >> 1];
  console.log(`Xtream big provider, warm, CPU ×${rate}: first tiles median ${med(T)} ms [${T.join(' ')}] · longest freeze median ${med(F)} ms [${F.join(' ')}]`);
  if (prof) console.log(Object.entries(inc).filter(([k]) => /index\.html/.test(k)).sort((a, b) => b[1] - a[1]).slice(0, 30).map(([k, v]) => (v / n / 1000).toFixed(0).padStart(6) + ' ms  ' + k).join('\n'));
  await b.close(); })();
