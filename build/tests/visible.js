// time until the content is really visible: first tiles drawn AND the splash removed (warm start, CPU ×N)
const {chromium, devices} = require('playwright');
(async () => { const b = await chromium.launch(); const rate = +(process.argv[2] || 6);
  for (const [name, file] of [['before', '/tmp/claude-0/s/376178886081/scratchpad/index.before-speed.html'], ['after', '/home/user/retube-src/assets/index.html']]){
    let warm = {}; const tiles = [], vis = [], draws = [];
    for (let i = 0; i < 6; i++){
      const ctx = await b.newContext({...devices['Pixel 7']});
      await ctx.addInitScript(w => { for (const [k, v] of Object.entries(w)) localStorage.setItem(k, v); window.QtvNative = {appVersion: () => 111};
        window.__draws = 0; new MutationObserver(() => { if (!window.__tiles && document.querySelector('#bBody .tile')) window.__tiles = performance.now();
          if (window.__tiles && !window.__vis && !document.getElementById('splash')) window.__vis = performance.now(); }).observe(document, {childList: true, subtree: true}); }, warm);
      const p = await ctx.newPage(); await p.route(/^https?:/, r => r.abort());
      const c = await ctx.newCDPSession(p); await c.send('Emulation.setCPUThrottlingRate', {rate});
      // the seed/index pair must be side by side: copy the page next to seed.js
      await p.goto(name === 'before' ? 'file:///home/user/retube-src/assets/__before.html' : 'file://' + file);
      await p.waitForFunction(() => window.__vis, null, {timeout: 60000});
      const r = await p.evaluate(() => [Math.round(window.__tiles), Math.round(window.__vis)]);
      if (!i) warm = await p.evaluate(() => Object.fromEntries(Object.keys(localStorage).map(k => [k, localStorage.getItem(k)])));
      else { tiles.push(r[0]); vis.push(r[1]); }
      await ctx.close(); }
    const med = a => a.slice().sort((x, y) => x - y)[a.length >> 1];
    console.log(name.padEnd(7), `CPU ×${rate}: first tiles ${med(tiles)} ms · content visible (splash gone) ${med(vis)} ms   [${vis.join(' ')}]`); }
  await b.close(); })();
