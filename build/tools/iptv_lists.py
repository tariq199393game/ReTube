#!/usr/bin/env python3
"""IPTV mode: «شوهد مؤخراً» and «أضيف حديثاً» rows, and «التحديث» re-checks the IPTV accounts.
- recently played: an IPTV film when it plays, a series when one of its episodes plays (per profile, last 40)
- recently added: Xtream gives the date each film / series was added; for M3U the app remembers when it first saw an item
  (the first load of an account counts as nothing new); the last 14 days, newest first
- «التحديث» in IPTV mode reloads the accounts and says how many new films / series it found
usage: python3 tools/iptv_lists.py assets/index.html"""
import sys
p = sys.argv[1]
s = open(p, encoding='utf-8').read()
if 'function refreshIptv(' in s: sys.exit('already patched')

def rep(a, b, count=1):
    global s
    n = s.count(a)
    if n != count: sys.exit(f'expected {count} match(es), found {n}: {a[:80]!r}')
    s = s.replace(a, b)

# Xtream: keep the provider's «added» date
rep("items.push({kind:'movie', title:x.name, img:x.stream_icon||'', cat, url:xurl(s,'movie',x.stream_id,x.container_extension||'mp4'), tab: tabFor(cat,'movies')}); }",
    "items.push({kind:'movie', title:x.name, img:x.stream_icon||'', cat, url:xurl(s,'movie',x.stream_id,x.container_extension||'mp4'), tab: tabFor(cat,'movies'), added: (+x.added || 0) * 1000}); }")
rep("items.push({kind:'series', title:x.name, img:x.cover||'', cat, plot:x.plot||'', x:{sid:s.id, id:x.series_id}, tab: tabFor(cat,'series')}); }",
    "items.push({kind:'series', title:x.name, img:x.cover||'', cat, plot:x.plot||'', x:{sid:s.id, id:x.series_id}, tab: tabFor(cat,'series'), added: (+x.last_modified || 0) * 1000}); }")

# catalog: which account an item comes from, and when it was first seen
rep("""  for (const id in xvod){ if (!sources.some(s=>s.id===id)) { delete xvod[id]; continue; } for (const it of xvod[id].items) catalog[it.tab].push(it); }
  syncTvNav(); if ($('#dlg').open) renderSources();""",
    """  for (const tab in catalog) for (const it of catalog[tab]) if (!it.src) it.src = activeSrc;   // playlist items: the open account
  for (const id in xvod){ if (!sources.some(s=>s.id===id)) { delete xvod[id]; continue; } for (const it of xvod[id].items){ it.src = id; catalog[it.tab].push(it); } }
  stampSeen();
  syncTvNav(); if ($('#dlg').open) renderSources();""")
rep("function buildCatalog(){", """/* IPTV: first-seen dates («أضيف حديثاً») and recently played («شوهد مؤخراً») */
const ivKey = it => it.kind === 'series' ? 'S:' + normKey(it.title) : 'M:' + (it.url || it.title);
let ivSeen = store.get('iptvSeen', {}), ivBase = new Set(store.get('iptvBase', [])), ivNew = 0;
function stampSeen(){
  const now = Date.now(); let changed = false; const srcs = new Set();
  for (const tab in catalog) for (const it of catalog[tab]){
    const k = ivKey(it); srcs.add(it.src);
    if (!(k in ivSeen)){ ivSeen[k] = ivBase.has(it.src) ? now : 0; changed = true; if (ivBase.has(it.src)) ivNew++; }
  }
  for (const id of srcs) if (id && !ivBase.has(id)){ ivBase.add(id); changed = true; }
  if (changed){ store.set('iptvSeen', ivSeen); store.set('iptvBase', [...ivBase]); }
}
const ivAdded = it => Math.max(it.added || 0, ivSeen[ivKey(it)] || 0);
function noteIptvPlay(it){ if (!it || it.lib || it.host) return; const k = ivKey(it); store.set('iptvRecent', [k, ...store.get('iptvRecent', []).filter(x => x !== k)].slice(0, 40)); }
/** «التحديث» in IPTV mode: reload every account, count what is new */
async function refreshIptv(){
  ivNew = 0; xvod = {}; srcLoaded = false;
  await loadSource(); await ensureXtreamVod();
  return ivNew;
}
function buildCatalog(){""")

# recently played: films (playCard) and series (an episode)
rep("""  const lu = localUri(it.url);
  if (useVLC(it)){ playVLC(lu || it.url, it.title, it.url); return; }""",
    """  const lu = localUri(it.url);
  noteIptvPlay(it);
  if (useVLC(it)){ playVLC(lu || it.url, it.title, it.url); return; }""")
rep("""  epCtx.i = i; const e = epCtx.list[i]; noteLast(epCtx.title, e); setTimeout(renderPsList, 50);""",
    """  epCtx.i = i; const e = epCtx.list[i]; noteLast(epCtx.title, e); setTimeout(renderPsList, 50);
  if (!e.lib && detail && detail.it && !detail.it.lib && !detail.it.libseries) noteIptvPlay(detail.it);""")

# the two rows on the IPTV tabs (after the favourites row)
rep("  if (recentL.length) h += row('أكمل المشاهدة', recentL.map(x=>tile(x)).join(''));",
    """  if (recentL.length) h += row('أكمل المشاهدة', recentL.map(x=>tile(x)).join(''));
  if (appMode === 'iptv'){
    const rk = store.get('iptvRecent', []), byK = new Map(prov.map(x => [ivKey(x), x]));
    const played = rk.map(k => byK.get(k)).filter(Boolean);
    if (played.length) h += row('شوهد مؤخراً', played.slice(0, 24).map(x => tile(x, {poster: true})).join(''));
    const cut = Date.now() - 14 * DAY, fresh = prov.filter(x => ivAdded(x) > cut).sort((a, b) => ivAdded(b) - ivAdded(a));
    if (fresh.length) h += row('أضيف حديثاً', fresh.slice(0, 30).map(x => tile(x, {poster: true})).join(''), fresh.length > 30 ? {type: 'ivnew', key: '', name: 'أضيف حديثاً'} : null);
  }""")
rep("bView.type==='mylist' ? [", "bView.type==='ivnew' ? prov.filter(x => ivAdded(x) > Date.now() - 14 * DAY).sort((a, b) => ivAdded(b) - ivAdded(a)) : bView.type==='mylist' ? [")

# «التحديث»: in IPTV mode, the accounts first
rep("""  if (!o.silent) toast('🔄 جارٍ البحث عن حلقات جديدة في الخلفية…');
  let n = 0, failed = 0, total = 0;""",
    """  if (appMode === 'iptv' && sources.length){
    if (!o.silent) toast('🔄 جارٍ فحص حسابات IPTV…');
    try{ const k = await refreshIptv(); if (!o.silent || k) toast(k ? `✓ IPTV: ${k} فيلم/مسلسل جديد — تجدها في «أضيف حديثاً»` : '✓ حسابات IPTV محدّثة — لا جديد'); }catch(e){ console.warn(e); }
    o = Object.assign({}, o, {silent: true});                  // the YouTube lists update quietly, so the IPTV result stays on screen
  }
  if (!o.silent) toast('🔄 جارٍ البحث عن حلقات جديدة في الخلفية…');
  let n = 0, failed = 0, total = 0;""")
# films / series from EVERY account (live channels stay those of the open account)
rep("""  vodRaw = all.filter(c=>c.vod);
  group='__all'; renderGroups(); render(); buildCatalog();
}""",
    """  vodRaw = all.filter(c=>c.vod); vodRaw.forEach(c => c.src = s.id);
  group='__all'; renderGroups(); render(); buildCatalog();
  const others = sources.filter(o => o.id !== s.id && o.type !== 'xtream');
  if (!others.length) return;
  const extra = await Promise.all(others.map(async o => {
    try{
      const txt = o.type === 'file' ? (o.text || '') : await fetchSrc(o, 'url', () => o.url), a = parseM3U(txt);
      srcStat[o.id] = {n: a.filter(c=>!c.vod).length, v: a.filter(c=>c.vod).length};
      return a.filter(c=>c.vod).map(c => (c.src = o.id, c));
    }catch(e){ srcStat[o.id] = {err: errAr(e.message)}; return []; }
  }));
  if (activeSrc !== s.id) return;                               // the user opened another account meanwhile
  vodRaw = vodRaw.concat(...extra); buildCatalog();
}""")
rep("    if (c.vod==='movie') catalog[tabFor(c.group,'movies')].push({kind:'movie', title:c.name, img:c.logo, cat:c.group, url:c.url});",
    "    if (c.vod==='movie') catalog[tabFor(c.group,'movies')].push({kind:'movie', title:c.name, img:c.logo, cat:c.group, url:c.url, src:c.src});")
rep("      if (!s){ s = {kind:'series', title:c.series, img:c.logo, cat:c.group, eps:[]}; ser.set(c.series, s); catalog[tabFor(c.group,'series')].push(s); }",
    "      if (!s){ s = {kind:'series', title:c.series, img:c.logo, cat:c.group, eps:[], src:c.src}; ser.set(c.series, s); catalog[tabFor(c.group,'series')].push(s); }")

open(p, 'w', encoding='utf-8').write(s)
print('patched', p)
