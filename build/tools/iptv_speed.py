#!/usr/bin/env python3
"""Faster IPTV playback (page side):
- live channels that are not HLS (raw MPEG-TS «.ts», no extension, rtmp/udp…) open straight in VLC — the web player
  cannot play them and used to fail after retries before suggesting VLC
- hls.js tuned for a fast start: no low-latency mode (IPTV is plain HLS; LL adds part requests), first segment
  prefetched, no bandwidth test (starts on an estimate), quality capped to the player size, short live buffer,
  quicker timeouts and fewer manifest retries
usage: python3 tools/iptv_speed.py assets/index.html"""
import sys
p = sys.argv[1]
s = open(p, encoding='utf-8').read()
if 'HLS_FAST' in s: sys.exit('already patched')

def rep(a, b, count=1):
    global s
    n = s.count(a)
    if n != count: sys.exit(f'expected {count} match(es), found {n}: {a[:80]!r}')
    s = s.replace(a, b)

rep("    hls = new Hls({ lowLatencyMode:!!o.live, backBufferLength:30, manifestLoadingMaxRetry:2, levelLoadingMaxRetry:2 });",
    """    const HLS_FAST = { enableWorker:true, lowLatencyMode:false, startFragPrefetch:true, testBandwidth:false, abrEwmaDefaultEstimate:5e6, capLevelToPlayerSize:true,
      startLevel:-1, liveSyncDurationCount:2, maxBufferLength: o.live ? 8 : 30, maxMaxBufferLength: o.live ? 20 : 120, backBufferLength: o.live ? 6 : 30,
      manifestLoadingTimeOut:8000, manifestLoadingMaxRetry:1, levelLoadingTimeOut:8000, levelLoadingMaxRetry:2, fragLoadingTimeOut:12000, fragLoadingMaxRetry:3 };
    hls = new Hls(HLS_FAST);""")
rep("  stopAll(); overlay('Connecting…');", "  stopAll(); overlay('جارٍ الاتصال…');")
rep("""  startStream(ch.url, { live:true,
    onOk: () => { if (dead.delete(ch.key)) { store.set('dead',[...dead]); render(); } },""",
    """  if (vlcReady() && !/\\.m3u8(\\?|$)/i.test(ch.url || '')){                         // raw TS / rtmp / udp: VLC plays it at once
    stopAll(); overlay(''); render(); document.querySelector('.ch.on')?.scrollIntoView({block:'nearest'});
    playVLC(ch.url, ch.name).then(r => { if (r && r.error){ dead.add(ch.key); store.set('dead',[...dead]); render(); } else if (dead.delete(ch.key)){ store.set('dead',[...dead]); render(); } });
    return;
  }
  startStream(ch.url, { live:true,
    onOk: () => { if (dead.delete(ch.key)) { store.set('dead',[...dead]); render(); } },""")
open(p, 'w', encoding='utf-8').write(s)
print('patched', p)
