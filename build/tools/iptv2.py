#!/usr/bin/env python3
"""IPTV, second pass (after tools/iptv.py):
1) M3U links work in the app: the native text fetch returned the marker "VIDEO:{…}" for anything served as *mpegurl
   (or octet-stream over 5 MB), so playlists parsed to 0 channels. Playlists and Xtream data now come through
   getB64 (raw bytes, no sniffing) and are decoded here. Empty / broken playlists say so.
2) get.php?username=…&password=… links become an Xtream account automatically.
3) Two separate modes: «يوتيوب» (ReTube's catalog) and «IPTV» (only the user's accounts: live, films, series).
   Nothing from one shows in the other. Switch at the top of the account menu; the top bar shows the mode.
4) A simpler accounts dialog: account cards with type + status, add by type (link / Xtream / file), free channels
   folded away; the player choice (already in Settings) and «reset app data» (moved to Settings) leave it.
usage: python3 tools/iptv2.py assets/index.html"""
import re, sys
p = sys.argv[1]
s = open(p, encoding='utf-8').read()
if 'function setMode(' in s: sys.exit('already patched')
if 'syncTvNav' not in s: sys.exit('run tools/iptv.py first')

def rep(a, b, count=1):
    global s
    n = s.count(a)
    if n != count: sys.exit(f'expected {count} match(es), found {n}: {a[:80]!r}')
    s = s.replace(a, b)

# ---------- 1) downloads ----------
rep("const httpJson = u => httpText(u).then(t => JSON.parse(t));",
    """const httpJson = u => httpText(u).then(t => JSON.parse(t));
/** IPTV downloads: raw bytes through the app (its text fetch turns *mpegurl answers into a "VIDEO:" marker), decoded as UTF-8 */
async function fetchText(url){
  if (window.QtvNative && QtvNative.getB64){
    const b64 = await new Promise((res, rej) => { const id = String(++seq); pending[id] = {res, rej}; QtvNative.getB64(id, url); });
    const bin = atob(String(b64 || '')), u8 = new Uint8Array(bin.length);
    for (let i = 0; i < bin.length; i++) u8[i] = bin.charCodeAt(i);
    return new TextDecoder('utf-8').decode(u8);
  }
  return httpText(url);
}""")
rep("const xapi = (s, action, extra='') => httpJson(", "const xapi = (s, action, extra='') => fetchText(")
rep("&action=${action}${extra}`);", "&action=${action}${extra}`).then(t => JSON.parse(t));")
rep("        const txt = await httpText(s.url); all = parseM3U(txt);",
    "        const txt = await fetchText(s.url); all = parseM3U(txt);\n        if (!all.length) throw new Error(/^\\s*[\\[{]/.test(txt) ? 'الرابط يعيد بيانات وليس قائمة M3U' : /<html/i.test(txt) ? 'الرابط يعيد صفحة ويب وليس قائمة M3U — تأكّد من الرابط' : 'القائمة فارغة — تأكّد من الرابط ومن أن اشتراكك فعّال');")
rep("    $('#meta').textContent = 'تعذّر تحميل «'+s.name+'»: '+e.message+' — تحقّق من الرابط أو الاتصال.';",
    "    srcStat[s.id] = {err: e.message}; srcLoaded = true;\n    $('#meta').textContent = 'تعذّر تحميل «'+s.name+'»: '+e.message;\n    if ($('#dlg').open) renderSources();")
rep("  all.forEach(c => c.key = (c.url||'').split('?')[0]);",
    "  all.forEach(c => c.key = (c.url||'').split('?')[0]);\n  if (all.length || !srcStat[s.id] || !srcStat[s.id].err) srcStat[s.id] = {n: all.filter(c=>!c.vod).length, v: all.filter(c=>c.vod).length};\n  srcLoaded = true; if ($('#dlg').open) renderSources();")

# ---------- 3) modes ----------
rep("function syncTvNav(){\n  const b = document.getElementById('navTv'); if (b) b.hidden = !sources.length;\n  if (!sources.length && nav === 'tv') setNav('series');\n}",
    """var srcStat = {}, srcLoaded = false;
let appMode = store.get('mode', 'yt'); if (appMode === 'iptv' && !sources.length) appMode = 'yt';
/** bottom tabs of the current mode: IPTV = مباشر / أفلام / مسلسلات (+ برامج / مسرحيات when the accounts have some) */
function syncTvNav(){
  if (!sources.length && appMode === 'iptv'){ appMode = 'yt'; store.set('mode', 'yt'); }
  const iptv = appMode === 'iptv';
  document.querySelectorAll('.navb[data-nav]').forEach(b => { const n = b.dataset.nav;
    b.hidden = iptv ? !(n === 'tv' || n === 'movies' || n === 'series' || ((n === 'shows' || n === 'plays') && catalog[n].length)) : n === 'tv'; });
  document.body.classList.toggle('m-iptv', iptv);
  if (!iptv && nav === 'tv') setNav('series');
  else if (iptv && (nav === 'shows' || nav === 'plays') && !catalog[nav].length) setNav('tv');
}
function setMode(m){
  if (m === 'iptv' && !sources.length){ openDlg(); return; }
  if (m === appMode){ setNav(m === 'iptv' ? 'tv' : 'series'); return; }
  appMode = m; store.set('mode', m); bView = null; searching = false;
  if (m === 'iptv' && !srcLoaded) loadSource();
  syncTvNav(); setNav(m === 'iptv' ? 'tv' : 'series');
  toast(m === 'iptv' ? 'وضع IPTV — محتوى حساباتك فقط' : 'وضع يوتيوب — محتوى ReTube');
}""")
rep("  const key = nav + '|' + libVer + '|' + library.length + '|' + catVer;",
    "  const key = nav + '|' + libVer + '|' + library.length + '|' + catVer + '|' + appMode;")
rep("  return { t, lib: library.filter(x=>x.tab===nav)", "  return { t, lib: (appMode === 'iptv' ? [] : library).filter(x=>x.tab===nav)")
rep("prov: catalog[nav],\n", "prov: appMode === 'iptv' ? catalog[nav] : [],\n")
rep("  cards = []; $('#bTitle').textContent = t.ar; markFltBtn();",
    "  cards = []; $('#bTitle').textContent = (appMode === 'iptv' ? 'IPTV · ' : '') + t.ar; markFltBtn();")
rep("""  let h = `<div class="hero" id="hero"></div>`;
  let byCat = null, catList = [];""",
    """  if (appMode === 'iptv' && !prov.length){
    stopHero();
    $('#bBody').innerHTML = `<div class="empty">${provLoading || !srcLoaded ? 'جارٍ تحميل مكتبة حساباتك…' : 'لا توجد ' + esc(t.ar) + ' في حسابات IPTV الحالية — القنوات المباشرة في تبويب «مباشر».'}</div>`;
    return;
  }
  let h = `<div class="hero" id="hero"></div>`;
  let byCat = null, catList = [];""")
rep("[...cats].sort((a,b)=>b[1].length-a[1].length).slice(0,16)", "[...cats].sort((a,b)=>b[1].length-a[1].length).slice(0, appMode === 'iptv' ? 120 : 16)")
rep("  for (const id in xvod){ if (!sources.some(s=>s.id===id)) { delete xvod[id]; continue; } for (const it of xvod[id].items) catalog[it.tab].push(it); }\n  if (nav!=='tv') renderBrowse();",
    "  for (const id in xvod){ if (!sources.some(s=>s.id===id)) { delete xvod[id]; continue; } for (const it of xvod[id].items) catalog[it.tab].push(it); }\n  syncTvNav(); if ($('#dlg').open) renderSources();\n  if (nav!=='tv') renderBrowse();")
rep("  const xs = sources.filter(s=>s.type==='xtream' && !xvod[s.id]);", "  if (appMode !== 'iptv') return;\n  const xs = sources.filter(s=>s.type==='xtream' && !xvod[s.id]);")
rep("  if (nav!=='series'){ setNav('series'); return 1; }",
    "  { const home = appMode === 'iptv' ? 'tv' : 'series'; if (nav !== home){ setNav(home); return 1; } }")
# start: only IPTV mode downloads playlists
rep("loadSource().then(()=>{", "(appMode === 'iptv' ? loadSource() : Promise.resolve()).then(()=>{")
rep("$('#nowSub').textContent = 'Last watched — tap to resume'; }", "$('#nowSub').textContent = 'آخر ما شاهدته — اضغط للمتابعة'; }")
rep("setNav(TABS[startNav] && startNav !== 'anim' || startNav === 'dl' || (startNav === 'tv' && sources.length) ? startNav : 'series');",
    "setNav(appMode === 'iptv' ? (['tv', 'movies', 'series'].includes(startNav) ? startNav : 'tv') : (TABS[startNav] && startNav !== 'anim' || startNav === 'dl' ? startNav : 'series'));")
# adding / using / deleting accounts
rep("syncTvNav(); if ($('#dlg').open) $('#dlg').close(); setNav('tv'); toast('تمت إضافة «'+s.name+'» — القنوات في تبويب «مباشر»، والأفلام والمسلسلات في أقسامها'); }",
    "if ($('#dlg').open) $('#dlg').close(); appMode = 'iptv'; store.set('mode', 'iptv'); syncTvNav(); setNav('tv'); toast('تمت إضافة «'+s.name+'» — أنت الآن في وضع IPTV'); }")
rep("  if (u){ activeSrc=u.dataset.use; renderSources(); loadSource(); $('#dlg').close(); setNav('tv'); }",
    "  if (u){ activeSrc=u.dataset.use; store.set('active', activeSrc); renderSources(); loadSource(); $('#dlg').close(); if (appMode !== 'iptv'){ appMode = 'iptv'; store.set('mode', 'iptv'); syncTvNav(); } setNav('tv'); }")
rep("  if (d){ sources=sources.filter(s=>s.id!==d.dataset.del); store.set('sources',sources);",
    "  if (d){ const sd = sources.find(s=>s.id===d.dataset.del); if (sd && !confirm('حذف الحساب «'+sd.name+'»؟')) return; delete srcStat[d.dataset.del]; sources=sources.filter(s=>s.id!==d.dataset.del); store.set('sources',sources);")
rep("$('#addM3u').onclick = ()=>{ const url=$('#m3uUrl').value.trim(); if(!/^https?:\\/\\//.test(url)) return toast('أدخل رابطاً صحيحاً يبدأ بـ http:// أو https://');",
    """$('#addM3u').onclick = ()=>{ const url=$('#m3uUrl').value.trim(); if(!/^https?:\\/\\//.test(url)) return toast('أدخل رابطاً صحيحاً يبدأ بـ http:// أو https://');
  const xm = url.match(/^(https?:\\/\\/[^/?#]+)\\/(?:get|player_api)\\.php\\?(.+)$/i);
  if (xm){ const q = new URLSearchParams(xm[2]), user = q.get('username'), pass = q.get('password');
    if (user && pass){ $('#m3uUrl').value=''; const nm = $('#m3uName').value.trim(); $('#m3uName').value='';
      return addSource({type:'xtream', name: nm || ('Xtream · '+user+'@'+new URL(xm[1]).hostname), host: xm[1], user, pass}); } }""")

# account menu: mode switch on top, «حسابات IPTV» row
rep("    <div class=\"am-tiles\">",
    """    <div class="am-mode" role="group" aria-label="الوضع">
      <button data-mode="yt" class="${appMode !== 'iptv' ? 'on' : ''}"><b>يوتيوب</b><small>محتوى ReTube</small></button>
      <button data-mode="iptv" class="${appMode === 'iptv' ? 'on' : ''}"><b>IPTV</b><small>${sources.length ? sources.length + (sources.length === 1 ? ' حساب' : ' حسابات') : 'أضف حساباً'}</small></button>
    </div>
    <div class="am-tiles">""")
rep("      ${row('iptv', 'IPTV · قنوات وقوائم تشغيل', `<span class=\"am-val\">${sources.length ? sources.length + ' مصدر' : 'أضف رابطاً'}</span><span class=\"am-chev\">${amIcon('chev')}</span>`)}",
    "      ${row('iptv', 'حسابات IPTV', `<span class=\"am-val\">${sources.length ? sources.length : 'أضف حساباً'}</span><span class=\"am-chev\">${amIcon('chev')}</span>`)}")
rep("  $('#acctMenuBody').querySelectorAll('[data-am]').forEach(b => b.onclick = e => {",
    "  $('#acctMenuBody').querySelectorAll('[data-mode]').forEach(b => b.onclick = () => { closeMenu(); setMode(b.dataset.mode); });\n  $('#acctMenuBody').querySelectorAll('[data-am]').forEach(b => b.onclick = e => {")

# ---------- 4) the dialog ----------
start = s.index('<dialog id="dlg" dir="rtl">'); end = s.index('</dialog>', start) + len('</dialog>')
old = s[start:end]
preset = re.search(r'<select id="preset">.*?</select>', old, re.S).group(0)
player = re.search(r'<select id="playerSel">.*?</select>', old, re.S).group(0)
s = s[:start] + f'''<dialog id="dlg" dir="rtl" class="ipdlg">
  <div class="mh">حسابات IPTV <button class="btn" id="dlgClose" aria-label="إغلاق">✕</button></div>
  <div class="mb">
    <div class="srcs" id="srcList"></div>
    <section class="ip-add">
      <h4>إضافة حساب</h4>
      <div class="ip-seg" id="ipSeg" role="tablist"><button data-k="url" class="on">رابط M3U</button><button data-k="x">Xtream</button><button data-k="file">ملف M3U</button></div>
      <div class="ip-f" data-f="url">
        <input id="m3uUrl" placeholder="الصق رابط قائمة التشغيل http://…" dir="ltr" autocomplete="off">
        <input id="m3uName" placeholder="اسم الحساب (اختياري)">
        <button class="btn pri" id="addM3u">إضافة</button>
        <small>روابط ‎get.php?username=…&amp;password=…‎ تُضاف تلقائياً كحساب Xtream (أخف وأسرع، ومعها الأفلام والمسلسلات).</small>
      </div>
      <div class="ip-f" data-f="x" hidden>
        <input id="xHost" placeholder="عنوان المزوّد http://host:port" dir="ltr" autocomplete="off">
        <div class="frow"><input id="xUser" placeholder="اسم المستخدم" dir="ltr" autocomplete="off"><input id="xPass" placeholder="كلمة المرور" type="password" dir="ltr"></div>
        <button class="btn pri" id="addX">إضافة</button>
      </div>
      <div class="ip-f" data-f="file" hidden>
        <label class="btn pri ip-file">اختر ملف ‎.m3u‎ من جهازك<input type="file" id="m3uFile" accept=".m3u,.m3u8,audio/x-mpegurl,text/plain" hidden></label>
      </div>
    </section>
    <details class="ip-free"><summary>قنوات مجانية مفتوحة (iptv-org)</summary>
      <div class="frow">{preset}<button class="btn" id="addPreset" style="flex:0 0 auto">إضافة</button></div>
    </details>
    <div class="field" style="display:none">{player}</div>
  </div>
</dialog>''' + s[end:]

rep("function renderSources(){\n  $('#srcList').innerHTML = sources.map(s=>`",
    """const SRC_KIND = {m3u: 'رابط M3U', file: 'ملف M3U', xtream: 'Xtream'};
function renderSources(){
  $('#srcList').innerHTML = sources.map(s => {
    const st = srcStat[s.id], xv = xvod[s.id];
    const info = !st ? (s.id === activeSrc && !srcLoaded && appMode === 'iptv' ? 'جارٍ التحميل…' : 'اضغط للفتح')
      : st.err ? '⚠ ' + st.err : st.n + ' قناة' + (st.v ? ' · ' + st.v + ' فيلم/حلقة' : '') + (xv && xv.items.length ? ' · ' + xv.items.length + ' فيلم/مسلسل' : '');
    return `<div class="ipc ${s.id === activeSrc ? 'on' : ''}${st && st.err ? ' err' : ''}"><button class="ipc-main" data-use="${esc(s.id)}"><b dir="auto">${esc(s.name)}</b><small><span class="ipk">${SRC_KIND[s.type] || esc(s.type)}</span><span dir="auto">${esc(info)}</span></small></button><button class="btn ipc-del" data-del="${esc(s.id)}" aria-label="حذف">✕</button></div>`;
  }).join('') || '<div class="ip-empty">لا توجد حسابات بعد — أضف رابط قائمة تشغيل أو حساب Xtream بالأسفل.</div>';
}
function renderSourcesOld(){
  $('#srcList').innerHTML = sources.map(s=>`""")
rep("$('#dlgClose').onclick = ()=>$('#dlg').close();",
    """$('#dlgClose').onclick = ()=>$('#dlg').close();
$('#ipSeg').onclick = e => { const b = e.target.closest('[data-k]'); if (!b) return;
  $('#ipSeg').querySelectorAll('[data-k]').forEach(x => x.classList.toggle('on', x === b));
  document.querySelectorAll('#dlg .ip-f').forEach(f => f.hidden = f.dataset.f !== b.dataset.k); };""")
# reset → Settings
rep("$('#reset').onclick = ()=>{ if(!confirm(", "const resetApp = ()=>{ if(!confirm(")
rep("  $('#stX').onclick = closeSettings;\n  $('#setBody').querySelectorAll('[data-lang]')",
    "  $('#stX').onclick = closeSettings;\n  $('#setBody').insertAdjacentHTML('beforeend', '<div class=\"st-sec\"><h3>بيانات التطبيق</h3><button class=\"btn\" id=\"stReset\">مسح كل بيانات التطبيق</button></div>');\n  $('#stReset').onclick = resetApp;\n  $('#setBody').querySelectorAll('[data-lang]')")

# ---------- styles ----------
rep(".navb[hidden]{display:none!important}", """.navb[hidden]{display:none!important}
.am-mode{display:grid;grid-template-columns:1fr 1fr;gap:8px;margin:12px 0 4px;padding:5px;border-radius:16px;background:#ffffff0d}
.am-mode button{border:0;border-radius:12px;padding:10px 8px;background:none;color:#cfcbd6;display:grid;gap:2px;font:600 15px var(--font);cursor:pointer;min-height:52px}
.am-mode button small{font:400 11.5px var(--font);color:#9a95a6}
.am-mode button.on{background:linear-gradient(120deg,#ff5c7a,#ffb04a);color:#1a0d12}
.am-mode button.on small{color:#3a1d22}
.am-mode button:focus-visible{outline:2px solid #fff;outline-offset:2px}
.ipdlg .mb{display:grid;gap:16px}
.ipc{display:flex;align-items:stretch;gap:8px;background:var(--panel2);border:1px solid var(--line);border-radius:14px;padding:6px}
.ipc.on{border-color:#ffb04a}
.ipc-main{flex:1;min-width:0;display:grid;gap:4px;text-align:start;background:none;border:0;color:inherit;padding:8px 10px;cursor:pointer;border-radius:10px;font:inherit}
.ipc-main b{font-size:15px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.ipc-main small{display:flex;flex-wrap:wrap;gap:6px;align-items:center;color:var(--muted);font-size:12px}
.ipc.err .ipc-main small span:last-child{color:#ff8a9a}
.ipk{background:#ffb04a22;color:#ffcf8a;border-radius:6px;padding:1px 7px;font-weight:600}
.ipc-del{flex:0 0 auto;align-self:center}
.ip-empty{color:var(--muted);font-size:13px;line-height:1.6;padding:6px 2px}
.ip-add{display:grid;gap:10px;border-top:1px solid var(--line);padding-top:14px}
.ip-add h4{margin:0;font-size:14px}
.ip-seg{display:grid;grid-template-columns:repeat(3,1fr);gap:4px;padding:4px;border-radius:12px;background:#ffffff0d}
.ip-seg button{border:0;border-radius:9px;padding:9px 4px;background:none;color:#cfcbd6;font:600 13px var(--font);cursor:pointer;min-height:40px}
.ip-seg button.on{background:#ffffff1f;color:#fff}
.ip-f{display:grid;gap:8px}
.ip-f[hidden]{display:none}
.ipdlg input,.ipdlg select{background:var(--panel2);border:1px solid var(--line);border-radius:10px;padding:11px 12px;width:100%;color:inherit;font:16px var(--font)}
.ip-f small{color:var(--muted);font-size:11.5px;line-height:1.6}
.ip-file{text-align:center;cursor:pointer}
.ip-free summary{cursor:pointer;color:var(--muted);font-size:13px;padding:4px 0}
.ip-free .frow{margin-top:8px}""")

# «مباشر» first in the bar (it only shows in IPTV mode)
m = re.search(r'  <button class="navb" data-nav="tv" id="navTv" hidden>.*?</button>\n', s)
s = s[:m.start()] + s[m.end():]
rep('  <button class="navb" data-nav="movies">', m.group(0) + '  <button class="navb" data-nav="movies">')

# IPTV: no «your own library» prompt when the accounts have no pictures
rep("  if (!heroList.length){\n    el.classList.add('empty');",
    "  if (!heroList.length && appMode === 'iptv'){ el.outerHTML = '<div style=\"height:' + (document.body.classList.contains('big') ? 84 : 72) + 'px\"></div>'; return; }\n  if (!heroList.length){\n    el.classList.add('empty');")

open(p, 'w', encoding='utf-8').write(s)
print('patched', p)
