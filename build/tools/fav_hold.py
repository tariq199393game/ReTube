#!/usr/bin/env python3
"""Long press on a card (phone) to add / remove a favourite — removal asks first.
The 650 ms timer never fired on phones: the card's <img> starts a native drag / long-press gesture, the browser sends
pointercancel (≈500 ms) and the timer was cleared. Now: images cannot be dragged / open the system menu, Android's own
long-press signal (contextmenu) triggers it too, and moving the finger (a scroll) cancels it.
usage: python3 tools/fav_hold.py assets/index.html"""
import sys
p = sys.argv[1]
s = open(p, encoding='utf-8').read()
if 'tpX = ' in s: sys.exit('already patched')

def rep(a, b, count=1):
    global s
    n = s.count(a)
    if n != count: sys.exit(f'expected {count} match(es), found {n}: {a[:80]!r}')
    s = s.replace(a, b)

rep("""let tpT = null, tpLong = false;
document.addEventListener('pointerdown', e => {
  const t = e.target.closest && e.target.closest('.tile[data-k]'); if (!t) return;
  tpLong = false; clearTimeout(tpT);
  tpT = setTimeout(() => { tpLong = true; if (navigator.vibrate) navigator.vibrate(30); favToggleAsk(cards[+t.dataset.k]); }, 650);
}, true);
['pointerup', 'pointercancel', 'pointerleave'].forEach(ev => document.addEventListener(ev, () => clearTimeout(tpT), true));
document.addEventListener('click', e => { if (tpLong && e.target.closest('.tile[data-k]')){ e.preventDefault(); e.stopPropagation(); tpLong = false; } }, true);
document.addEventListener('contextmenu', e => { if (e.target.closest('.tile[data-k]')) e.preventDefault(); }, true);""",
    """let tpT = null, tpLong = false, tpX = 0, tpY = 0, tpAt = 0;
const tpFire = t => { if (tpLong) return; clearTimeout(tpT); tpLong = true; tpAt = Date.now(); if (navigator.vibrate) navigator.vibrate(30); favToggleAsk(cards[+t.dataset.k]); };
document.addEventListener('pointerdown', e => {
  const t = e.target.closest && e.target.closest('.tile[data-k]'); if (!t) return;
  tpLong = false; clearTimeout(tpT); tpX = e.clientX; tpY = e.clientY;
  tpT = setTimeout(() => tpFire(t), 600);
}, true);
document.addEventListener('pointermove', e => { if (tpT && (Math.abs(e.clientX - tpX) > 10 || Math.abs(e.clientY - tpY) > 10)){ clearTimeout(tpT); tpT = null; } }, true);   // a scroll, not a hold
document.addEventListener('pointerup', () => { clearTimeout(tpT); tpT = null; }, true);
// Android's own long-press signal (it also cancels the pointer, which used to stop the timer)
document.addEventListener('contextmenu', e => { const t = e.target.closest && e.target.closest('.tile[data-k]'); if (!t) return; e.preventDefault();
  if (!tpLong && !(tpX && (Math.abs(e.clientX - tpX) > 10 || Math.abs(e.clientY - tpY) > 10))) tpFire(t); }, true);
document.addEventListener('click', e => { if (tpLong && e.target.closest('.tile[data-k]')){ e.preventDefault(); e.stopPropagation(); if (Date.now() - tpAt > 60) tpLong = false; } }, true);""")
# cards: no image drag / system menu / text selection on hold
rep(".navb[hidden]{display:none!important}",
    ".navb[hidden]{display:none!important}\n.tile,.tile *{-webkit-touch-callout:none;-webkit-user-select:none;user-select:none}.tile img{-webkit-user-drag:none;user-drag:none;pointer-events:none}")
# images in cards: not draggable
rep("function favToggleAsk(it){", "document.addEventListener('dragstart', e => { if (e.target.closest && e.target.closest('.tile')) e.preventDefault(); }, true);\nfunction favToggleAsk(it){")
open(p, 'w', encoding='utf-8').write(s)
print('patched', p)
