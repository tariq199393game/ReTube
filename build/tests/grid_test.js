const {chromium, devices} = require('playwright');
(async () => {
  const b = await chromium.launch(); const ok = (c, m) => console.log((c ? 'PASS ' : 'FAIL ') + m);
  for (const [label, opts] of [['phone', {...devices['Pixel 7']}], ['tv', {viewport: {width: 1280, height: 720}, deviceScaleFactor: 1}]]){
    const ctx = await b.newContext(opts);
    await ctx.addInitScript(() => {
      const cb = (id, ok, body) => setTimeout(() => window.__qtvCb(id, ok, body), 30);
      const deliver = (id, url, b64) => fetch(url).then(r => { if (!r.ok) throw new Error('HTTP ' + r.status); return r.arrayBuffer(); })
        .then(buf => { const u = new Uint8Array(buf); let s = ''; for (const x of u) s += String.fromCharCode(x); cb(id, true, b64 ? btoa(s) : new TextDecoder().decode(u)); }).catch(e => cb(id, false, e.message));
      window.QtvNative = { get: (id, url) => deliver(id, url, false), getB64: (id, url) => deliver(id, url, true), appVersion: () => 106 };
      const si = Storage.prototype.setItem, ri = Storage.prototype.removeItem, cl = Storage.prototype.clear;
      Storage.prototype.setItem = function(k, v){ if (k === 'qtv:chView') console.log('SET chView', v, new Error().stack.split('\n').slice(2, 4).join(' | ')); return si.call(this, k, v); };
      Storage.prototype.removeItem = function(k){ if (k === 'qtv:chView') console.log('REMOVE chView', new Error().stack.split('\n').slice(2, 5).join(' | ')); return ri.call(this, k); };
      Storage.prototype.clear = function(){ console.log('CLEAR', new Error().stack.split('\n').slice(2, 5).join(' | ')); return cl.call(this); };
      localStorage.setItem('qtv:iptvMigV1', '1'); localStorage.setItem('qtv:mode', '"iptv"'); localStorage.setItem('qtv:nav', '"tv"');
      localStorage.setItem('qtv:sources', JSON.stringify([{id: 't1', type: 'm3u', name: 'قائمتي', url: 'http://127.0.0.1:8765/list.m3u'}])); localStorage.setItem('qtv:active', '"t1"');
    });
    const p = await ctx.newPage(); p.on('console', m => { if (/chView|CLEAR/.test(m.text())) console.log('    ', label, m.text().slice(0, 260)); }); const errs = []; p.on('pageerror', e => errs.push(e.message));
    await p.route(/ytimg|googleapis|gstatic|jsdelivr|nocookie|googleusercontent|youtube|githubusercontent|wikidata|anilist|tvmaze|drive\.google|iptv-org/, r => r.abort());
    await p.goto('file:///home/user/retube-src/assets/index.html'); await p.waitForTimeout(3500);
    await p.click((label === 'tv' ? '#bigbar ' : '#bottom ') + '.navb[data-nav="tv"]'); await p.waitForTimeout(600);
    await p.click('#chViewBtn'); await p.waitForTimeout(400);
    const chips = await p.$$eval('#chs .chgroups .chip', e => e.map(x => x.innerText.replace(/\s+/g, ' ')));
    ok(chips.length === 6 && chips[0].startsWith('كل القنوات') && chips.some(c => c.startsWith('رياضة') && c.endsWith('4')), label + ': category buttons ' + chips.join(' | '));
    ok((await p.$$eval('#chs .chgrid .chc', e => e.length)) === 12, label + ': 12 channel cards');
    for (const c of await p.$$('#chs .chgroups .chip')) if ((await c.innerText()).startsWith('رياضة')){ await c.click(); break; }
    await p.waitForTimeout(400);
    const names = await p.$$eval('#chs .chgrid .chc b', e => e.map(x => x.textContent));
    ok(names.length === 4 && names.every(n => /رياضة/.test(n)), label + ': «رياضة» shows ' + names.join(', '));
    await p.screenshot({path: '/tmp/claude-0/s/376178886081/scratchpad/grid_' + label + '.png'});
    await p.click('#chs .chgrid .chc .star'); await p.waitForTimeout(200);
    ok((await p.evaluate(() => JSON.parse(localStorage.getItem('qtv:favs') || '[]').length)) === 1, label + ': ★ on a card adds the channel');
    await p.click('#chs .chgrid .chc:nth-child(2)'); await p.waitForTimeout(500);
    ok((await p.textContent('#nowName')) === names[1], label + ': a card plays it (' + await p.textContent('#nowName') + ')');
    if (label === 'tv'){
      await p.focus('#chs .chgrid .chc'); await p.keyboard.press('ArrowRight'); await p.waitForTimeout(150);
      const f = await p.evaluate(() => { const a = document.activeElement; return a && a.classList.contains('chc') ? a.querySelector('b').textContent : (a && a.id || a.tagName); });
      ok(/رياضة/.test(f) && f !== names[0], 'tv: remote arrow moves to the next card (' + f + ')');
    }
    const pre = await p.evaluate(() => localStorage.getItem('qtv:chView')); console.log('     before restart:', pre);
    await p.waitForTimeout(2500); await p.reload(); await p.waitForTimeout(3000); await p.click((label === 'tv' ? '#bigbar ' : '#bottom ') + '.navb[data-nav="tv"]'); await p.waitForTimeout(600);
    console.log('     after restart:', await p.evaluate(() => ({favs: localStorage.getItem('qtv:favs'), keys: Object.keys(localStorage).length, view: localStorage.getItem('qtv:chView'), nav: document.querySelector('.navb.on')?.dataset.nav, chs: document.getElementById('chs').innerHTML.slice(0, 80), meta: document.getElementById('meta').textContent})));
    ok(!!(await p.$('#chs .chgrid')), label + ': grid remembered after restart');
    ok(await p.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1 && [...document.querySelectorAll('#chs .chc')].every(c => c.getBoundingClientRect().right <= innerWidth + 1)), label + ': nothing wider than the screen');
    ok(errs.length === 0, label + ': page errors ' + JSON.stringify(errs)); await ctx.close();
  }
  await b.close();
})();
