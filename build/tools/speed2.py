#!/usr/bin/env python3
"""Faster IPTV start (measured in Chromium at CPU ×6 with a 31,815-entry M3U and a big Xtream provider):
1) M3U lists are read in a background thread (Web Worker): it starts at the first line of the script, reads the saved
   copy from IndexedDB itself and parses it (parseM3U + classify, unchanged) while the page starts; a fresh download is
   parsed there too. The page never holds the 6 MB text. Without Worker / IndexedDB: the old way.
2) Opening in IPTV mode, the YouTube catalog (29,000 items) is built right after the first IPTV screen instead of
   before it. Anything that needs it earlier builds it at once (switching mode, YouTube tabs, favourites, refresh).
   Until then saving the library keeps the catalog's own state (episode splits, learned durations) untouched.
usage: python3 tools/speed2.py assets/index.html   (after tools/iptv_check.py)"""
import sys
p = sys.argv[1]
s = open(p, encoding='utf-8').read()
if 'm3uWorker' in s: sys.exit('already patched')

def rep(a, b):
    global s
    n = s.count(a)
    if n != 1: sys.exit(f'expected 1 match, found {n}: {a[:90]!r}')
    s = s.replace(a, b)

# ---------------------------------------------------------------- 1) M3U in a Web Worker
rep("let appMode = sources.length ? 'iptv' : 'yt';", r"""let appMode = sources.length ? 'iptv' : 'yt';
/* M3U lists are parsed in a background thread; the saved copy is read there from IndexedDB, starting right now */
const m3uWorker = (() => {
  let w = null, seq = 0; const wait = {};
  const src = () => `${parseM3U.toString()}\n${classify.toString()}
    const idbGet = k => new Promise(res => { try{ const r = indexedDB.open('retube', 1); r.onupgradeneeded = () => r.result.createObjectStore('iptv');
      r.onsuccess = () => { try{ const q = r.result.transaction('iptv').objectStore('iptv').get(k); q.onsuccess = () => res(q.result || null); q.onerror = () => res(null); }catch(e){ res(null); } };
      r.onerror = () => res(null); }catch(e){ res(null); } });
    const parse = t => { const all = parseM3U(t || ''); for (const c of all) c.key = (c.url || '').split('?')[0]; return all; };
    onmessage = async e => { const {id, text, key} = e.data;
      try{ if (key != null){ const c = await idbGet(key); postMessage({id, hit: !!c, at: c ? c.at : 0, len: c ? String(c.v || '').length : 0, all: c ? parse(c.v) : null}); }
        else postMessage({id, all: parse(text)}); }
      catch(err){ postMessage({id, err: String(err && err.message || err)}); } };`;
  const get = () => { if (w !== null) return w; try{ w = new Worker(URL.createObjectURL(new Blob([src()], {type: 'text/javascript'})));
      w.onmessage = e => { const r = wait[e.data.id]; delete wait[e.data.id]; if (r) e.data.err ? r.rej(new Error(e.data.err)) : r.res(e.data); };
      w.onerror = () => { for (const k in wait){ wait[k].rej(new Error('worker')); delete wait[k]; } w = false; }; }catch{ w = false; } return w; };
  const ask = msg => new Promise((res, rej) => { const ww = get(); if (!ww) return rej(new Error('no worker')); const id = ++seq; wait[id] = {res, rej}; ww.postMessage({id, ...msg}); });
  return {
    cached: key => ask({key}),                                             // {hit, at, all} from the saved copy
    parse: text => ask({text}).then(r => r.all).catch(() => { const all = parseM3U(text); all.forEach(c => c.key = (c.url||'').split('?')[0]); return all; }),
  };
})();
const m3uEarly = (() => { try{
  const s0 = sources.find(x => x.id === store.get('active', sources[0] && sources[0].id)) || sources[0];
  if (!s0 || s0.type !== 'm3u' || !s0.url || typeof indexedDB === 'undefined') return null;
  const key = 'm3u:' + s0.id + ':' + s0.url; return {id: s0.id, key, p: m3uWorker.cached(key).catch(() => null)};
}catch{ return null; } })();""")

rep("""        const txt = await iptvCached('m3u:' + s.id + ':' + s.url, () => fetchSrc(s, 'url', () => s.url)); all = parseM3U(txt);
        if (!all.length) throw new Error(""",
"""        const mkey = 'm3u:' + s.id + ':' + s.url;
        const early = m3uEarly && m3uEarly.key === mkey && !iptvForce ? await m3uEarly.p : null;
        if (m3uEarly && m3uEarly.key === mkey) m3uEarly.key = '';          // only for the first load
        let txt = '';
        if (early && early.hit && early.all){                              // the saved copy, parsed in the background thread
          all = early.all; if (Date.now() - early.at > IPTV_FRESH){ iptvStale = true; iptvBg(); }
        } else { txt = await iptvCached(mkey, () => fetchSrc(s, 'url', () => s.url)); all = await m3uWorker.parse(txt); }
        if (!all.length && !txt) throw new Error('القائمة فارغة');
        if (!all.length) throw new Error(""")
rep("        if (txt.length < 4e6) store.set(cacheKey, txt);", "        if (txt && txt.length < 4e6) store.set(cacheKey, txt);")
rep("  all.forEach(c => c.key = (c.url||'').split('?')[0]);\n",
    "  all.forEach(c => { if (!c.key) c.key = (c.url||'').split('?')[0]; });\n  if (!seedsReady) setTimeout(ensureSeeds, 300);                     // the YouTube catalog, after the first IPTV screen\n")

# ---------------------------------------------------------------- 2) the YouTube catalog after the first IPTV screen
rep("""(function applySeed(){
  const S = window.QTV_SEED; if (!S || !S.items) return;""",
"""var seedsReady = false;                               // var: saveLib can run before this line (then: old behaviour)
/** builds the built-in catalog (29,000 items) into the library; at start, or right after the first IPTV screen */
function ensureSeeds(){
  if (seedsReady) return; seedsReady = true;
  const n0 = library.length;
  applySeed();
  const seeds = library.filter(x => x.seed);
  if (seedsDeferred){                                  // the start-up passes the catalog missed
    markCompilations(seeds); for (const x of seeds) if (x.tab === 'anim') x.tab = 'series';
    libVer++; if (appMode !== 'iptv' && nav !== 'tv' && nav !== 'dl') renderBrowse();
  }
  return library.length - n0;
}
var seedsDeferred = appMode === 'iptv';              // opening in IPTV mode: the first screen does not need it
function applySeed(){
  const S = window.QTV_SEED; if (!S || !S.items) return;""")
rep("""  store.set('seedVer', S.ver);
  saveLib();   // also converts the old storage format to the compact one
})();""", """  store.set('seedVer', S.ver);
  saveLib();   // also converts the old storage format to the compact one
}
if (!seedsDeferred) ensureSeeds(); else setTimeout(ensureSeeds, 4000);""")
# saving before the catalog is built must not wipe its state
rep("""const saveLib = () => {
  libVer++;""", """const saveLib = () => {
  libVer++;
  if (seedsReady === false){ store.set('library', library.filter(x => !x.seed)); return; }   // catalog not built yet: keep seedState""")
# readers that need the catalog
rep("function setMode(m){", "function setMode(m){\n  ensureSeeds();")
rep("""function renderBrowse0(){
  const {t, lib: libAll""", """function renderBrowse0(){
  if (appMode !== 'iptv') ensureSeeds();
  const {t, lib: libAll""")
rep("function openFav(){\n  favItems = [];", "function openFav(){\n  ensureSeeds();\n  favItems = [];")
rep("async function refreshAll(o = {}){", "async function refreshAll(o = {}){\n  ensureSeeds();")
open(p, 'w', encoding='utf-8').write(s)
print('patched', p)
