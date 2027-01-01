#!/usr/bin/env python3
"""Filter ∩ favourites: «المفضلة فقط» in the filter's «العرض», combined with the category and the sort (both modes).
usage: python3 tools/fav_filter.py assets/index.html   (after tools/iptv_fav.py)"""
import sys
p = sys.argv[1]
s = open(p, encoding='utf-8').read()
if "['fav','المفضلة فقط']" in s: sys.exit('already patched')

def rep(a, b, count=1):
    global s
    n = s.count(a)
    if n != count: sys.exit(f'expected {count} match(es), found {n}: {a[:80]!r}')
    s = s.replace(a, b)

rep("const FLT_SHOW = [['all','الكل'],['new','لم أشاهده بعد']];", "const FLT_SHOW = [['all','الكل'],['new','لم أشاهده بعد'],['fav','المفضلة فقط']];")
# YouTube mode: the tab's series / videos
rep("""  if (f.sort === 'az'){ const c = (a, b) => String(a.title||'').localeCompare(String(b.title||''), 'ar'); libSer = [...libSer].sort(c); lib = [...lib].sort(c); }""",
    """  if (f.show === 'fav'){ lib = lib.filter(x => inMyList(x)); libSer = libSer.filter(sr => inMyList(sr)); }
  if (f.sort === 'az'){ const c = (a, b) => String(a.title||'').localeCompare(String(b.title||''), 'ar'); libSer = [...libSer].sort(c); lib = [...lib].sort(c); }""")
# IPTV mode: the accounts' catalog
rep("""      if (f.show === 'new') list = list.filter(x => !(x.url && watched.has(x.url)) && !(x.eps && x.eps.length && x.eps.every(e => watched.has(e.url))));""",
    """      if (f.show === 'new') list = list.filter(x => !(x.url && watched.has(x.url)) && !(x.eps && x.eps.length && x.eps.every(e => watched.has(e.url))));
      if (f.show === 'fav') list = list.filter(x => inMyList(x));""")
open(p, 'w', encoding='utf-8').write(s)
print('patched', p)
