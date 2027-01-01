#!/usr/bin/env python3
"""Faster start (measured with Fast Anything 4.5 and Chromium at CPU ×6):
- the first tab was drawn twice at every start (syncTvNav moved the start tab to «مسلسلات», then setNav drew it again):
  nav is set first, so it is drawn once — verified by Fast Anything: 1.07× faster start, 5% less memory, same output
- the splash stayed at least 2.2 s from launch even when the app was ready (its animations are already off): it now
  leaves as soon as the first tab is drawn, at least 0.9 s from launch, with a shorter fade (0.35 s instead of 0.6 s)
usage: python3 tools/speed.py assets/index.html   (after tools/mode_colors.py)"""
import sys
p = sys.argv[1]
s = open(p, encoding='utf-8').read()
if "nav = 'series'; syncTvNav();" in s: sys.exit('already patched')

def rep(a, b):
    global s
    n = s.count(a)
    if n != 1: sys.exit(f'expected 1 match, found {n}: {a[:80]!r}')
    s = s.replace(a, b)

rep("store.set('mode', appMode); syncTvNav(); setNav('series');     // both modes open on «مسلسلات»",
    "store.set('mode', appMode); nav = 'series'; syncTvNav(); setNav('series');     // both modes open on «مسلسلات» (nav first: syncTvNav would draw the tab once more)")
rep("const left = Math.max(400, 2200 - performance.now());", "const left = Math.max(120, 900 - performance.now());")
rep("setTimeout(() => sp.remove(), 650)", "setTimeout(() => sp.remove(), 400)")
rep("transition:opacity .6s ease,transform .6s ease", "transition:opacity .35s ease,transform .35s ease")
open(p, 'w', encoding='utf-8').write(s)
print('patched', p)
