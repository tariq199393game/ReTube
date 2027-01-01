#!/usr/bin/env python3
"""IPTV opens at once: playlists and Xtream data are kept in IndexedDB (no size limit like localStorage's 4 MB copy).
At start the app shows the saved copy; when it is older than 12 h it refreshes in the background (a notice only when
something new appeared). «التحديث» always downloads fresh; offline, the saved copy is used.
usage: python3 tools/iptv_cache.py assets/index.html   (after tools/iptv_lists.py)"""
import sys
p = sys.argv[1]
s = open(p, encoding='utf-8').read()
if 'const IDB = ' in s: sys.exit('already patched')

def rep(a, b, count=1):
    global s
    n = s.count(a)
    if n != count: sys.exit(f'expected {count} match(es), found {n}: {a[:80]!r}')
    s = s.replace(a, b)

rep("const xapi = (s, action, extra='') => fetchSrc(s, 'host', () => `${xbase(s)}/player_api.php?username=${encodeURIComponent(s.user)}&password=${encodeURIComponent(s.pass)}&action=${action}${extra}`).then(t => JSON.parse(t));",
    """/* IPTV data kept on the device (IndexedDB): shown at once, refreshed in the background when older than 12 h */
const IDB = (() => {
  let dbp = null;
  const open = () => dbp || (dbp = new Promise((res, rej) => { const r = indexedDB.open('retube', 1); r.onupgradeneeded = () => r.result.createObjectStore('iptv'); r.onsuccess = () => res(r.result); r.onerror = () => rej(r.error); }));
  return {
    get: k => open().then(db => new Promise(res => { const q = db.transaction('iptv').objectStore('iptv').get(k); q.onsuccess = () => res(q.result || null); q.onerror = () => res(null); })).catch(() => null),
    set: (k, v) => open().then(db => new Promise(res => { const t = db.transaction('iptv', 'readwrite'); t.objectStore('iptv').put(v, k); t.oncomplete = res; t.onerror = res; })).catch(() => {}),
  };
})();
const IPTV_FRESH = 12 * 3600e3;
let iptvForce = false, iptvStale = false, iptvBgT = null;
/** a cached download: the saved copy unless forced; forced but offline → the saved copy */
async function iptvCached(key, fetcher){
  const c = await IDB.get(key);
  if (c && !iptvForce){ if (Date.now() - c.at > IPTV_FRESH){ iptvStale = true; iptvBg(); } return c.v; }
  try{ const v = await fetcher(); IDB.set(key, {at: Date.now(), v}); return v; }
  catch(e){ if (c) return c.v; throw e; }
}
/** the quiet refresh of old copies, once the screen is up */
function iptvBg(){
  clearTimeout(iptvBgT);
  iptvBgT = setTimeout(async () => {
    if (!iptvStale || iptvForce || appMode !== 'iptv') return;
    iptvStale = false;
    try{ const n = await refreshIptv(); if (n) toast(`✓ IPTV: ${n} فيلم/مسلسل جديد — تجدها في «أضيف حديثاً»`); }catch(e){ console.warn(e); }
  }, 4000);
}
const xapi = (s, action, extra='') => iptvCached('x:' + s.id + ':' + action + extra, () => fetchSrc(s, 'host', () => `${xbase(s)}/player_api.php?username=${encodeURIComponent(s.user)}&password=${encodeURIComponent(s.pass)}&action=${action}${extra}`).then(t => JSON.parse(t)));""")
rep("        const txt = await fetchSrc(s, 'url', () => s.url); all = parseM3U(txt);",
    "        const txt = await iptvCached('m3u:' + s.id + ':' + s.url, () => fetchSrc(s, 'url', () => s.url)); all = parseM3U(txt);")
rep("      const txt = o.type === 'file' ? (o.text || '') : await fetchSrc(o, 'url', () => o.url), a = parseM3U(txt);",
    "      const txt = o.type === 'file' ? (o.text || '') : await iptvCached('m3u:' + o.id + ':' + o.url, () => fetchSrc(o, 'url', () => o.url)), a = parseM3U(txt);")
# «التحديث» (and the quiet refresh): fresh downloads
rep("""  ivNew = 0; xvod = {}; srcLoaded = false;
  await loadSource(); await ensureXtreamVod();
  return ivNew;""",
    """  ivNew = 0; iptvForce = true;
  try{ srcLoaded = false; await loadSource(); await ensureXtreamVod(); }   // the old library stays on screen until the new one is in
  finally{ iptvForce = false; }
  return ivNew;""")
rep("  const xs = sources.filter(s=>s.type==='xtream' && !xvod[s.id]);", "  const xs = sources.filter(s=>s.type==='xtream' && (!xvod[s.id] || iptvForce));")

open(p, 'w', encoding='utf-8').write(s)
print('patched', p)
