#!/usr/bin/env python3
"""Favourites added by a plain touch / scroll: when the browser takes a touch for scrolling it sends pointercancel and then
nothing (no pointermove, no pointerup), so the hold timer kept running and fired. pointercancel ends it again; a real hold
still works through Android's long-press signal (contextmenu). Only a primary touch / left button starts a hold.
usage: python3 tools/fav_hold2.py assets/index.html   (after tools/fav_hold.py)"""
import sys
p = sys.argv[1]; s = open(p, encoding='utf-8').read()
if "document.addEventListener('pointercancel'" in s: sys.exit('already patched')
a = "  const t = e.target.closest && e.target.closest('.tile[data-k]'); if (!t) return;\n  tpLong = false; clearTimeout(tpT); tpX = e.clientX; tpY = e.clientY;"
assert s.count(a) == 1, 'pointerdown anchor'
s = s.replace(a, "  const t = e.target.closest && e.target.closest('.tile[data-k]'); if (!t) return;\n  tpLong = false; clearTimeout(tpT); tpT = null; tpX = e.clientX; tpY = e.clientY;\n  if (!e.isPrimary || (e.pointerType === 'mouse' && e.button !== 0)) return;")
b = "document.addEventListener('pointerup', () => { clearTimeout(tpT); tpT = null; }, true);"
assert s.count(b) == 1, 'pointerup anchor'
s = s.replace(b, b + "\ndocument.addEventListener('pointercancel', () => { clearTimeout(tpT); tpT = null; }, true);   // the browser took the touch (a scroll): not a hold")
open(p, 'w', encoding='utf-8').write(s); print('patched', p)
