#!/usr/bin/env python3
"""Grabit player (page side): «Grabit» is the default player (Settings: Grabit / VLC / المدمج). Episodes hand the player
the season (links known up front: IPTV, direct links), so its «الحلقات» / «الحلقة التالية» work inside it; back in the
app, the episode reached, where it stopped and what was watched are saved. A file it cannot play reopens in VLC.
usage: python3 tools/gplayer.py assets/index.html   (after tools/alang.py)"""
import sys
p = sys.argv[1]
s = open(p, encoding='utf-8').read()
if 'gpEngine' in s: sys.exit('already patched')

def rep(a, b, count=1):
    global s
    n = s.count(a)
    if n != count: sys.exit(f'expected {count} match(es), found {n}: {a[:80]!r}')
    s = s.replace(a, b)

# which native player: Grabit (default) or VLC; both go through playVLC()
rep("const useVLC = x => vlcReady() && (store.get('player','vlc') === 'vlc' || vlcOnly(x));",
    """if (!store.get('gpMigV1')){ store.set('player', 'grabit'); store.set('gpMigV1', 1); }     // Grabit's player becomes the default once
const gpReady = () => !!(window.QtvNative && QtvNative.setPlayer && QtvNative.gpResult);
{ const t = store.get('gpOpen', 0);                                // the app closed while Grabit's player was open, moments ago: back to VLC
  if (t){ store.set('gpOpen', 0); if (Date.now() - t < 120000 && store.get('player', 'grabit') === 'grabit'){ store.set('player', 'vlc');
    setTimeout(() => toast('توقف مشغّل Grabit على هذا الجهاز — عاد التطبيق إلى VLC (يمكنك تغييره من الإعدادات)'), 3500); } } }
const gpEngine = () => gpReady() && store.get('player', 'grabit') === 'grabit' ? 'grabit' : 'vlc';
const useVLC = x => vlcReady() && (['vlc', 'grabit'].includes(store.get('player', 'grabit')) || vlcOnly(x));
let nextQueue = null, forceVlc = false;""")
rep("""async function playVLC(url, title, key, libId){
  try{ const a = ALANGS.find(x => x[0] === nextAlang); window.QtvNative && QtvNative.setAudioLang && QtvNative.setAudioLang(a && a[2] || ''); }catch{}
  nextAlang = '';""",
    """async function playVLC(url, title, key, libId){
  const lang = nextAlang;
  try{ const a = ALANGS.find(x => x[0] === nextAlang); window.QtvNative && QtvNative.setAudioLang && QtvNative.setAudioLang(a && a[2] || ''); }catch{}
  nextAlang = '';
  const engine = forceVlc ? 'vlc' : gpEngine(), queue = nextQueue; forceVlc = false; nextQueue = null;
  try{ if (gpReady()){ QtvNative.setPlayer(engine); QtvNative.setQueue(engine === 'grabit' && queue ? JSON.stringify(queue) : ''); } }catch{}
  if (engine === 'grabit'){
    store.set('gpOpen', Date.now()); await new Promise(r => setTimeout(r, 300));     // saved before the player opens
    const r0 = await playVLC0(url, title, key, libId);
    store.set('gpOpen', 0);
    let g = {}; try{ g = JSON.parse(QtvNative.gpResult() || '{}'); }catch{}
    if (g.fallback){                                          // ExoPlayer could not play it: VLC, same episode and minute
      const it = queue && queue.items[g.index] || {url, title, start: 0};   // VLC resumes where this episode stopped (its saved position)
      toast('يُفتح بمشغّل VLC…'); nextAlang = lang; forceVlc = true;
      if (queue && g.index){ g.vlcIndex = g.index; }
      const r1 = await playVLC(it.url, it.title || title, queue ? queue.keys[g.index] : key, libId);
      return Object.assign(r1 || {}, {gp: g});
    }
    return Object.assign(r0 || {}, {gp: g});
  }
  return playVLC0(url, title, key, libId);
}
async function playVLC0(url, title, key, libId){""")
# episodes: the season goes with the episode (links known now: IPTV / direct)
rep("""    nextAlang = serLang(epCtx.title);
    const r = await playVLC(url, label + (e.epTitle ? ' — '+e.epTitle : ''), e.key || e.url, e.lib && e.lib.id);""",
    """    nextAlang = serLang(epCtx.title);
    let qIdx = null;
    if (gpEngine() === 'grabit' && !e.lib){
      const list = epCtx.list, idx = [];
      for (let k = 0; k < list.length; k++) if (!list[k].lib && /^https?:|^content:/i.test(list[k].url || '')) idx.push(k);
      if (idx.length > 1 && idx.includes(i)){
        const lab = x => `${x.season > 1 || list.some(y => y.season > 1) ? seasonLabel(x.season) + ' · ' : ''}${x.epEnd ? epLabel(x) : 'الحلقة ' + (x.ep || list.indexOf(x) + 1)}` + (x.epTitle ? ' — ' + x.epTitle : '');
        qIdx = idx;
        nextQueue = {series: epCtx.title, index: idx.indexOf(i), keys: idx.map(k => list[k].key || list[k].url),
          items: idx.map(k => ({url: localUri(list[k].key || list[k].url) || list[k].url, title: lab(list[k]), start: Math.max(0, store.get('pos:' + (list[k].key || list[k].url), 0)) * 1000}))};
        nextQueue.items[nextQueue.index].url = url;
      }
    }
    const r = await playVLC(url, label + (e.epTitle ? ' — '+e.epTitle : ''), e.key || e.url, e.lib && e.lib.id);
    if (r && r.gp && qIdx){                                   // back from Grabit's player: the episodes it went through
      const g = r.gp, li = g.vlcIndex != null ? g.vlcIndex : g.index, list = epCtx.list;
      for (const w of g.watched || []) if (qIdx[w] != null){ const k = list[qIdx[w]].key || list[qIdx[w]].url; markWatched(k); store.set('pos:' + k, 0); }
      if (qIdx[li] != null){
        const cur = list[qIdx[li]], k = cur.key || cur.url; epCtx.i = qIdx[li]; noteLast(epCtx.title, cur);
        if (g.vlcIndex == null){ if (g.ended || (g.dur && g.pos >= g.dur * 0.93)){ store.set('pos:' + k, 0); markWatched(k); } else if (g.pos > 30000) store.set('pos:' + k, Math.floor(g.pos / 1000)); }
      }
      renderEpisodes(); return;
    }""")
# Settings: the three players
rep("""<button class="chip ${pl === 'vlc' ? 'on' : ''}" data-pl="vlc">VLC</button><button class="chip ${pl !== 'vlc' ? 'on' : ''}" data-pl="web">المشغّل المدمج</button></div><small class="st-h">VLC يشغّل كل صيغ الملفات تقريباً مع الترجمة؛ حلقات يوتيوب تعمل دائماً في المشغّل المدمج.</small>""",
    """${gpReady() ? `<button class="chip ${pl === 'grabit' ? 'on' : ''}" data-pl="grabit">Grabit</button>` : ''}<button class="chip ${pl === 'vlc' ? 'on' : ''}" data-pl="vlc">VLC</button><button class="chip ${pl === 'web' ? 'on' : ''}" data-pl="web">المشغّل المدمج</button></div><small class="st-h">Grabit: مشغّل بأسلوب Netflix — الحلقات، الحلقة التالية، الصوت والترجمة، السرعة، الإيماءات وصورة داخل صورة (وإن تعذّر ملف يُفتح تلقائياً بـ VLC). VLC يشغّل كل صيغ الملفات تقريباً. حلقات يوتيوب تعمل دائماً في المشغّل المدمج.</small>""")
rep("const pl = store.get('player', 'vlc'), vlc = vlcReady();", "const pl = store.get('player', 'grabit'), vlc = vlcReady();")
rep("$('#playerSel').value = store.get('player','vlc');", "$('#playerSel').value = store.get('player','grabit') === 'web' ? 'web' : 'vlc';")
rep("toast(b.dataset.pl === 'vlc' ? 'سيتم التشغيل بمشغّل VLC' : 'سيتم التشغيل بالمشغّل المدمج');",
    "toast(b.dataset.pl === 'grabit' ? 'سيتم التشغيل بمشغّل Grabit' : b.dataset.pl === 'vlc' ? 'سيتم التشغيل بمشغّل VLC' : 'سيتم التشغيل بالمشغّل المدمج');")

open(p, 'w', encoding='utf-8').write(s)
print('patched', p)
