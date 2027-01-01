// real page, Chromium, CPU ×6: time to first tiles + CPU profile of the app code (inclusive per function)
const {chromium, devices} = require('playwright');
const page_ = process.argv[2] || 'file:///home/user/retube-src/assets/index.html', runs = +(process.argv[3] || 5), prof = process.argv[4] === 'prof';
(async () => { const b = await chromium.launch(); const times = []; const inc = {}; let n = 0;
  const warm = {};
  for (let i = 0; i < runs + 1; i++){
    const ctx = await b.newContext({...devices['Pixel 7']});
    await ctx.addInitScript(w => { for (const [k, v] of Object.entries(w)) localStorage.setItem(k, v); window.QtvNative = {appVersion: () => 111}; }, warm);
    const p = await ctx.newPage(); await p.route(/^https?:/, r => r.abort());
    const c = await ctx.newCDPSession(p); await c.send('Emulation.setCPUThrottlingRate', {rate: 6});
    if (prof && i){ await c.send('Profiler.enable'); await c.send('Profiler.setSamplingInterval', {interval: 200}); await c.send('Profiler.start'); }
    await p.goto(page_);
    await p.waitForFunction(() => document.querySelector('#bBody .tile'), null, {timeout: 60000});
    const t = await p.evaluate(() => Math.round(performance.now()));
    if (prof && i){ const {profile} = await c.send('Profiler.stop'); n++;
      const byId = new Map(profile.nodes.map(x => [x.id, x])), parent = new Map(); for (const x of profile.nodes) for (const ch of x.children || []) parent.set(ch, x.id);
      const cnt = {}; profile.samples.forEach((s, j) => cnt[s] = (cnt[s] || 0) + (profile.timeDeltas[j] || 0));
      for (const [id, dt] of Object.entries(cnt)){ const seen = new Set(); let cur = +id;
        while (cur != null){ const y = byId.get(cur), u = y.callFrame.url; const k = (u.split('/').pop() || '(native)') + '::' + (y.callFrame.functionName || '(top)');
          if (!seen.has(k)){ seen.add(k); inc[k] = (inc[k] || 0) + dt; } cur = parent.get(cur); } } }
    if (!i){ Object.assign(warm, await p.evaluate(() => Object.fromEntries(Object.keys(localStorage).map(k => [k, localStorage.getItem(k)])))); }
    else times.push(t);
    await ctx.close(); }
  const s = times.slice().sort((a, b) => a - b); console.log('first tiles (warm start, CPU ×6): median', s[s.length >> 1], 'ms · runs', times.join(' '));
  if (prof) console.log(Object.entries(inc).filter(([k]) => /index\.html|seed\.js|\(program\)|garbage/.test(k)).sort((a, b) => b[1] - a[1]).slice(0, 28).map(([k, v]) => (v / n / 1000).toFixed(0).padStart(6) + ' ms  ' + k).join('\n'));
  await b.close(); })();
