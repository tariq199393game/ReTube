const {chromium, devices} = require('playwright');
(async () => {
  const b = await chromium.launch(); const ok = (c, m) => console.log((c ? 'PASS ' : 'FAIL ') + m);
  const ctx = await b.newContext({...devices['Pixel 7']});
  const p = await ctx.newPage(); const errs = []; p.on('pageerror', e => errs.push(e.message));
  let dlgAnswer = true; const dialogs = [];
  p.on('dialog', d => { dialogs.push(d.message()); dlgAnswer ? d.accept() : d.dismiss(); });
  await p.route(/ytimg|googleapis|gstatic|jsdelivr|nocookie|googleusercontent|youtube|githubusercontent|wikidata|anilist|tvmaze|drive\.google|iptv-org/, r => r.abort());
  await p.goto('file:///home/user/retube-src/assets/index.html'); await p.waitForSelector('.tile'); await p.waitForTimeout(3000);
  await p.click('.navb[data-nav="movies"]'); await p.waitForTimeout(800);
  const cdp = await ctx.newCDPSession(p);
  const favs = () => p.evaluate(() => JSON.parse(localStorage.getItem('qtv:myList') || '[]').length);
  const sheetOpen = () => p.evaluate(() => document.getElementById('infoSheet').classList.contains('on') || document.getElementById('detailSheet').classList.contains('on'));
  const closeAll = () => p.evaluate(() => ['infoSheet', 'detailSheet'].forEach(i => document.getElementById(i).classList.remove('on')));
  const center = async sel => { const r = await (await p.$(sel)).boundingBox(); return {x: r.x + r.width / 2, y: r.y + r.height / 2}; };
  const sel = '#bBody .row .tile[data-k]';
  await (await p.$(sel)).scrollIntoViewIfNeeded(); await p.waitForTimeout(300);
  const touch = (type, pt) => cdp.send('Input.dispatchTouchEvent', {type, touchPoints: type === 'touchEnd' ? [] : [{x: pt.x, y: pt.y}]});
  const hold = async (pt, ms) => { await touch('touchStart', pt); await p.waitForTimeout(ms); await touch('touchEnd', pt); await p.waitForTimeout(400); };

  let pt = await center(sel), n0 = await favs();
  await hold(pt, 900);
  ok(await favs() === n0 + 1, 'long press adds to favourites (' + n0 + ' → ' + await favs() + ')');
  ok(!(await sheetOpen()), 'long press does not open the card');
  ok(dialogs.length === 0, 'adding asks nothing');

  // Android: the gesture cancels the pointer and fires contextmenu at ~500 ms
  const sel2 = '#bBody .row .tile[data-k]:nth-of-type(2)';
  const pt2 = await center(sel2); const n1 = await favs();
  await touch('touchStart', pt2); await p.waitForTimeout(450);
  await p.$eval(sel2, (t, c) => { t.dispatchEvent(new PointerEvent('pointercancel', {bubbles: true})); t.dispatchEvent(new MouseEvent('contextmenu', {bubbles: true, cancelable: true, clientX: c.x, clientY: c.y})); }, pt2);
  await p.waitForTimeout(300); await touch('touchEnd', pt2); await p.waitForTimeout(400);
  ok(await favs() === n1 + 1, 'Android long-press signal (contextmenu) adds too');

  // removal asks; «إلغاء» keeps it, «موافق» removes it
  dlgAnswer = false; await hold(pt, 900);
  ok(dialogs.length === 1 && dialogs[0].includes('إزالة') && await favs() === n1 + 1, 'removal asks first; cancel keeps it: ' + dialogs[0]);
  dlgAnswer = true; await hold(pt, 900);
  ok(dialogs.length === 2 && await favs() === n1, 'confirming removes it');

  // a swipe along the row is not a hold
  const n2 = await favs();
  await touch('touchStart', pt); for (let i = 1; i <= 6; i++){ await touch('touchMove', {x: pt.x - i * 15, y: pt.y}); await p.waitForTimeout(40); }
  await p.waitForTimeout(800); await touch('touchEnd', pt); await p.waitForTimeout(400);
  ok(await favs() === n2, 'swiping the row adds nothing');
  await closeAll();

  // a quick vertical swipe over a card (the page scrolls: the browser cancels the pointer, no pointerup) adds nothing
  const n3 = await favs(); pt = await center(sel);
  await touch('touchStart', pt); for (let i = 1; i <= 5; i++){ await touch('touchMove', {x: pt.x, y: pt.y - i * 30}); await p.waitForTimeout(20); }
  await touch('touchEnd', pt); await p.waitForTimeout(1200);
  ok(await favs() === n3, 'scrolling the page over a card adds nothing');
  await closeAll();
  // Android scroll: pointerdown then pointercancel, and no pointerup / pointermove (the browser took the gesture)
  const n5 = await favs();
  await p.$eval(sel, t => { const r = t.getBoundingClientRect(), o = {bubbles: true, pointerType: 'touch', isPrimary: true, clientX: r.x + 20, clientY: r.y + 20};
    t.dispatchEvent(new PointerEvent('pointerdown', o)); setTimeout(() => t.dispatchEvent(new PointerEvent('pointercancel', o)), 120); });
  await p.waitForTimeout(1200);
  ok(await favs() === n5, 'Android scroll (pointer cancelled, never lifted) adds nothing');
  await closeAll();
  // a quick tap adds nothing either
  const n4 = await favs(); pt = await center(sel); await hold(pt, 60); await p.waitForTimeout(1000);
  ok(await favs() === n4, 'a tap adds nothing');
  await closeAll();
  // a short tap still opens the card
  pt = await center(sel); await hold(pt, 80);
  ok(await sheetOpen(), 'short tap opens the card');
  ok(errs.length === 0, 'page errors: ' + JSON.stringify(errs)); await b.close();
})();
