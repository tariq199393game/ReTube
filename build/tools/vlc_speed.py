#!/usr/bin/env python3
"""Faster VLC start (native player, baksmali output of classes.dex):
network buffer 2500 ms → 1000 ms, and no waiting on clock sync for live streams (clock-jitter=0, clock-synchro=0).
usage: python3 tools/vlc_speed.py <baksmali-out-dir>"""
import sys
p = sys.argv[1] + '/app/qanawat/tv/PlayerActivity.smali'
s = open(p, encoding='utf-8').read()
if '--clock-jitter=0' in s: sys.exit('already patched')
a = '''    const-string v1, "--network-caching=2500"

    invoke-virtual {p1, v1}, Ljava/util/ArrayList;->add(Ljava/lang/Object;)Z
'''
assert s.count(a) == 1, 'anchor'
s = s.replace(a, '''    const-string v1, "--network-caching=1000"

    invoke-virtual {p1, v1}, Ljava/util/ArrayList;->add(Ljava/lang/Object;)Z

    const-string v1, "--clock-jitter=0"

    invoke-virtual {p1, v1}, Ljava/util/ArrayList;->add(Ljava/lang/Object;)Z

    const-string v1, "--clock-synchro=0"

    invoke-virtual {p1, v1}, Ljava/util/ArrayList;->add(Ljava/lang/Object;)Z
''')
open(p, 'w', encoding='utf-8').write(s)
print('patched', p)
