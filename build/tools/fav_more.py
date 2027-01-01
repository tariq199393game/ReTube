#!/usr/bin/env python3
"""«عرض الكل» on the favourites row showed an empty grid in IPTV mode: the grid only collected YouTube items.
usage: python3 tools/fav_more.py assets/index.html"""
import sys
p = sys.argv[1]; s = open(p, encoding='utf-8').read()
a = "bView.type==='mylist' ? [...libSer.filter(sr => myList.includes('S:' + normKey(sr.title))), ...lib.filter(x => myList.includes('I:' + (x.id || x.vid || x.url)))]"
if s.count(a) != 1: sys.exit('anchor not found (already patched?)')
s = s.replace(a, "bView.type==='mylist' ? [...libSer.filter(sr => myList.includes('S:' + normKey(sr.title))), ...lib.filter(x => myList.includes('I:' + (x.id || x.vid || x.url))), ...(appMode === 'iptv' ? prov.filter(x => inMyList(x)) : [])].sort((a, b) => myList.indexOf(myKey(a)) - myList.indexOf(myKey(b)))")
open(p, 'w', encoding='utf-8').write(s); print('patched', p)
