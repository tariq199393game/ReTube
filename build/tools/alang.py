#!/usr/bin/env python3
"""Default audio language per series / programme, from its window («🔊 لغة الصوت»):
episodes start on that audio track when the file has several (VLC: --audio-language via QtvNative.setAudioLang;
in-app HLS player: the matching hls.js audio track). «افتراضي» = the file's own default. Other videos are not affected.
usage: python3 tools/alang.py assets/index.html"""
import sys
p = sys.argv[1]
s = open(p, encoding='utf-8').read()
if 'const ALANGS' in s: sys.exit('already patched')

def rep(a, b, count=1):
    global s
    n = s.count(a)
    if n != count: sys.exit(f'expected {count} match(es), found {n}: {a[:80]!r}')
    s = s.replace(a, b)

rep("async function playVLC(url, title, key, libId){",
    """/* default audio language per series: [value, label, VLC codes, hls.js match] */
const ALANGS = [['', 'افتراضي'], ['ar', 'العربية', 'ara,ar', /^(ar|ara)\\b|arab|عرب/i], ['en', 'English', 'eng,en', /^(en|eng)\\b|english/i],
  ['tr', 'Türkçe', 'tur,tr', /^(tr|tur)\\b|turk/i], ['fr', 'Français', 'fra,fre,fr', /^(fr|fra|fre)\\b|fran/i], ['es', 'Español', 'spa,es', /^(es|spa)\\b|espa/i],
  ['hi', 'हिन्दी', 'hin,hi', /^(hi|hin)\\b|hindi/i], ['ur', 'اردو', 'urd,ur', /^(ur|urd)\\b|urdu/i], ['ko', '한국어', 'kor,ko', /^(ko|kor)\\b|korean/i], ['ja', '日本語', 'jpn,ja', /^(ja|jpn)\\b|japan/i]];
let serLangs = store.get('serLang', {});
const serLang = title => serLangs[normKey(title || '')] || '';
let nextAlang = '';                                           // set just before an episode plays; every other play clears it
function setSerLang(title, v){ const k = normKey(title || ''); if (v) serLangs[k] = v; else delete serLangs[k]; store.set('serLang', serLangs);
  const a = ALANGS.find(x => x[0] === v); toast(v ? '🔊 لغة الصوت: ' + a[1] + ' — تُختار تلقائياً إن وُجدت في الحلقة' : 'لغة الصوت: افتراضي الملف'); }
const alangSel = it => `<label class="gbtn alang" title="لغة الصوت المفضلة إن تعددت اللغات">🔊 <select data-alang="1" aria-label="لغة الصوت">${ALANGS.map(([v, l]) => `<option value="${v}"${serLang(it.title) === v ? ' selected' : ''}>${v ? l : 'لغة الصوت: افتراضي'}</option>`).join('')}</select></label>`;
async function playVLC(url, title, key, libId){
  try{ const a = ALANGS.find(x => x[0] === nextAlang); window.QtvNative && QtvNative.setAudioLang && QtvNative.setAudioLang(a && a[2] || ''); }catch{}
  nextAlang = '';""")
# episodes of a series: its language
rep("""  if (useVLC(e.lib || e)){
    let url; try{ url = e.lib ? await vlcUrl(e.lib) : e.url; }catch(err){ toast('تعذّر فتح الملف: '+err.message); return; }""",
    """  if (useVLC(e.lib || e)){
    let url; try{ url = e.lib ? await vlcUrl(e.lib) : e.url; }catch(err){ toast('تعذّر فتح الملف: '+err.message); return; }
    nextAlang = serLang(epCtx.title);""")
rep("""  openPlayer(label);
  if (e.lib) playLibFile(e.lib); else playVod(e.url, label, null, e.key);""",
    """  openPlayer(label); webAlang = serLang(epCtx.title);
  if (e.lib) playLibFile(e.lib); else playVod(e.url, label, null, e.key);""")
# in-app HLS player: pick the matching audio rendition
rep("""    hls.on(Hls.Events.MANIFEST_PARSED, ()=> v.play().catch(()=>overlay('Tap ▶ to play')));""",
    """    const al = ALANGS.find(x => x[0] === webAlang); webAlang = '';
    hls.on(Hls.Events.MANIFEST_PARSED, ()=> {
      if (al && al[3] && hls.audioTracks && hls.audioTracks.length > 1){ const i = hls.audioTracks.findIndex(t => al[3].test(t.lang || '') || al[3].test(t.name || '')); if (i >= 0) hls.audioTrack = i; }
      v.play().catch(()=>overlay('اضغط ▶ للتشغيل')); });""")
rep("function startStream(url, o={}){", "var webAlang = '';\nfunction startStream(url, o={}){")
# the selector in the series window (series that play in VLC / the app, not YouTube)
rep("""    + myListBtn(it)
    + (eps.some(e => canDownload(""",
    """    + myListBtn(it)
    + (eps.some(e => !(e.lib && (e.lib.vid || e.lib.list))) ? alangSel(it) : '')
    + (eps.some(e => canDownload(""")
rep("$('#fltClose').onclick = () => $('#fltDlg').close();",
    "$('#fltClose').onclick = () => $('#fltDlg').close();\ndocument.addEventListener('change', e => { const sl = e.target.closest && e.target.closest('[data-alang]'); if (sl && detail) setSerLang(detail.it.title, sl.value); });")
rep(".navb[hidden]{display:none!important}",
    ".navb[hidden]{display:none!important}\n.gbtn.alang{display:inline-flex;align-items:center;gap:4px;position:relative}.gbtn.alang select{background:none;border:0;color:inherit;font:inherit;padding:0 2px;max-width:12em;cursor:pointer}.gbtn.alang select option{background:#1b1a22;color:#fff}")
open(p, 'w', encoding='utf-8').write(s)
print('patched', p)
