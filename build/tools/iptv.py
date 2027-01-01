#!/usr/bin/env python3
"""IPTV mode: brings back the live-channel screen (M3U link / M3U file / Xtream Codes) as a «مباشر» tab that
appears only once the user has added a playlist, adds an «IPTV» entry to the account menu, translates the
sources dialog and channel screen into Arabic, and stops loading iptv-org by default.
usage: python3 tools/iptv.py assets/index.html   (idempotent: refuses to run twice)"""
import sys
p = sys.argv[1]
s = open(p, encoding='utf-8').read()
if 'syncTvNav' in s: sys.exit('already patched')

def rep(a, b, count=1):
    global s
    n = s.count(a)
    if n != count: sys.exit(f'expected {count} match(es), found {n}: {a[:70]!r}')
    s = s.replace(a, b)

# 1) the tab: after «مسرحيات», hidden until there is a source
rep('''  <button class="navb nav-acct" id="bAcctNav"''',
    '''  <button class="navb" data-nav="tv" id="navTv" hidden><svg viewBox="0 0 24 24"><rect x="2.5" y="6" width="19" height="13" rx="2"/><path d="m8 2.5 4 3.5 4-3.5M17.5 12.5h.01"/></svg>مباشر</button>
  <button class="navb nav-acct" id="bAcctNav"''')

# 2) no default source; old installs that only ever had the automatic iptv-org list lose it once
rep("let sources = store.get('sources', [DEFAULT_SRC]);",
    """let sources = store.get('sources', []);
if (!store.get('iptvMigV1')){ if (sources.length === 1 && sources[0].id === DEFAULT_SRC.id){ sources = []; store.set('sources', sources); } store.set('iptvMigV1', 1); }
function syncTvNav(){
  const b = document.getElementById('navTv'); if (b) b.hidden = !sources.length;
  if (!sources.length && nav === 'tv') setNav('series');
}""")

# 3) start on the tab you left, «مباشر» included
rep("const startNav = store.get('nav','series'); setNav(TABS[startNav] && startNav !== 'anim' || startNav === 'dl' ? startNav : 'series');",
    "const startNav = store.get('nav','series'); syncTvNav(); setNav(TABS[startNav] && startNav !== 'anim' || startNav === 'dl' || (startNav === 'tv' && sources.length) ? startNav : 'series');")

# 4) adding / removing a source shows / hides the tab; adding one opens it
rep("function addSource(s){ s.id = s.id || ('s'+Date.now()); sources.push(s); store.set('sources', sources); activeSrc=s.id; renderSources(); loadSource(); if (s.type==='xtream') ensureXtreamVod(); toast('Added '+s.name); }",
    "function addSource(s){ s.id = s.id || ('s'+Date.now()); sources.push(s); store.set('sources', sources); activeSrc=s.id; renderSources(); loadSource(); if (s.type==='xtream') ensureXtreamVod(); syncTvNav(); if ($('#dlg').open) $('#dlg').close(); setNav('tv'); toast('تمت إضافة «'+s.name+'» — القنوات في تبويب «مباشر»، والأفلام والمسلسلات في أقسامها'); }")
rep("    if (activeSrc===d.dataset.del) activeSrc=sources[0]?.id; renderSources(); loadSource(); }",
    "    if (activeSrc===d.dataset.del) activeSrc=sources[0]?.id; delete xvod[d.dataset.del]; renderSources(); loadSource(); syncTvNav(); }")
rep("  if (u){ activeSrc=u.dataset.use; renderSources(); loadSource(); $('#dlg').close(); }",
    "  if (u){ activeSrc=u.dataset.use; renderSources(); loadSource(); $('#dlg').close(); setNav('tv'); }")

# 5) account menu entry
rep("  guide: '<circle cx=\"12\" cy=\"12\" r=\"9\"/><path d=\"m15.5 8.5-2 5-5 2 2-5z\"/>',",
    "  guide: '<circle cx=\"12\" cy=\"12\" r=\"9\"/><path d=\"m15.5 8.5-2 5-5 2 2-5z\"/>',\n  iptv: '<rect x=\"2.5\" y=\"6\" width=\"19\" height=\"13\" rx=\"2\"/><path d=\"m8 2.5 4 3.5 4-3.5M17.5 12.5h.01\"/>',")
rep("      ${row('set', 'الإعدادات')}",
    "      ${row('iptv', 'IPTV · قنوات وقوائم تشغيل', `<span class=\"am-val\">${sources.length ? sources.length + ' مصدر' : 'أضف رابطاً'}</span><span class=\"am-chev\">${amIcon('chev')}</span>`)}\n      ${row('set', 'الإعدادات')}")
rep("    else if (k === 'set') openSettings();",
    "    else if (k === 'set') openSettings();\n    else if (k === 'iptv') openDlg();")

# 6) Arabic: sources dialog
for a, b in [
    ('<dialog id="dlg">\n  <div class="mh">Sources <button', '<dialog id="dlg" dir="rtl">\n  <div class="mh">IPTV · المصادر وقوائم التشغيل <button'),
    ('<label>Your sources (tap to switch the TV list)</label>', '<label>مصادرك (اضغط على مصدر لعرض قنواته في تبويب «مباشر»)</label>'),
    ('<label>Quick add (iptv-org, free-to-air)</label>', '<label>إضافة سريعة: قنوات مجانية مفتوحة (iptv-org)</label>'),
    ('<option value="https://iptv-org.github.io/iptv/languages/ara.m3u">All Arabic-language channels</option>', '<option value="https://iptv-org.github.io/iptv/languages/ara.m3u">كل القنوات الناطقة بالعربية</option>'),
    ('>Egypt</option>', '>مصر</option>'), ('>Saudi Arabia</option>', '>السعودية</option>'), ('>UAE</option>', '>الإمارات</option>'),
    ('>Kuwait</option>', '>الكويت</option>'), ('>Qatar</option>', '>قطر</option>'), ('>Lebanon</option>', '>لبنان</option>'),
    ('>Iraq</option>', '>العراق</option>'), ('>Morocco</option>', '>المغرب</option>'), ('>Algeria</option>', '>الجزائر</option>'),
    ('>Tunisia</option>', '>تونس</option>'), ('>Jordan</option>', '>الأردن</option>'),
    ('>Movie channels (global)</option>', '>قنوات أفلام (عالمية)</option>'), ('>Series channels (global)</option>', '>قنوات مسلسلات (عالمية)</option>'),
    ('>Kids (global)</option>', '>قنوات أطفال (عالمية)</option>'),
    ('id="addPreset" style="flex:0 0 auto">Add</button>', 'id="addPreset" style="flex:0 0 auto">إضافة</button>'),
    ('<label>M3U playlist URL (live, movies & series are detected automatically)</label>', '<label>رابط قائمة تشغيل M3U — القنوات المباشرة تظهر في «مباشر»، والأفلام والمسلسلات تُكتشف تلقائياً وتُضاف إلى أقسامها</label>'),
    ('<input id="m3uName" placeholder="Name" style="flex:1">', '<input id="m3uName" placeholder="الاسم (اختياري)" style="flex:1">'),
    ('<input id="m3uUrl" placeholder="https://…/playlist.m3u" style="flex:2">', '<input id="m3uUrl" placeholder="https://…/playlist.m3u" dir="ltr" style="flex:2">'),
    ('<button class="btn" id="addM3u">Add URL</button>', '<button class="btn pri" id="addM3u">إضافة الرابط</button>'),
    ('>Load .m3u file<input', '>تحميل ملف ‎.m3u<input'),
    ('<label>Xtream Codes login (your provider subscription — fills Movies & Series)</label>', '<label>حساب Xtream Codes (اشتراكك لدى مزوّد الخدمة: القنوات + مكتبة الأفلام والمسلسلات)</label>'),
    ('<input id="xHost" placeholder="http://provider.host:port">', '<input id="xHost" placeholder="http://provider.host:port" dir="ltr">'),
    ('<input id="xUser" placeholder="Username"><input id="xPass" placeholder="Password" type="password">', '<input id="xUser" placeholder="اسم المستخدم" dir="ltr"><input id="xPass" placeholder="كلمة المرور" type="password" dir="ltr">'),
    ('<button class="btn" id="addX">Add Xtream account</button>', '<button class="btn" id="addX">إضافة حساب Xtream</button>'),
    ('<button class="btn" id="reset">Reset app data</button>', '<button class="btn" id="reset">مسح كل بيانات التطبيق</button>'),
    ("|| '<small style=\"color:var(--muted)\">No sources yet.</small>';", "|| '<small style=\"color:var(--muted)\">لا توجد مصادر بعد — الصق رابط قائمة تشغيل M3U بالأسفل.</small>';"),
    ('title="Remove">✕</button>', 'title="حذف">✕</button>'),
    ("if (sources.some(s=>s.url===url)) { toast('Already added'); return; }", "if (sources.some(s=>s.url===url)) { toast('مضافة مسبقاً'); return; }"),
    ("if(!/^https?:\\/\\//.test(url)) return toast('Enter a valid http(s) URL');", "if(!/^https?:\\/\\//.test(url)) return toast('أدخل رابطاً صحيحاً يبدأ بـ http:// أو https://');"),
    ("if (!parseM3U(text).length) return toast('No channels found in that file');", "if (!parseM3U(text).length) return toast('لم يُعثر على قنوات في هذا الملف');"),
    ("return toast('Fill host (with http://), username and password');", "return toast('أدخل عنوان المزوّد (مع http://) واسم المستخدم وكلمة المرور');"),
    ("if(!confirm('Clear all sources, favorites, library and history?')) return;", "if(!confirm('مسح كل المصادر والمفضلة والمكتبة والسجل؟')) return;"),
]: rep(a, b)

# 7) Arabic: channel screen
for a, b in [
    ('<button data-lt="all" class="on">All</button>', '<button data-lt="all" class="on">الكل</button>'),
    ('<button data-lt="fav">★ Favs</button>', '<button data-lt="fav">★ المفضلة</button>'),
    ('<button data-lt="recent">Recent</button>', '<button data-lt="recent">الأخيرة</button>'),
    ('<button class="srcbtn" id="openSrc">⚙ Sources & playlists</button>', '<button class="srcbtn" id="openSrc">⚙ المصادر وقوائم التشغيل</button>'),
    ('<button class="btn" id="mobGroups">☰ Categories</button>', '<button class="btn" id="mobGroups">☰ التصنيفات</button>'),
    ('<button class="btn" id="mobSrc">⚙ Sources</button>', '<button class="btn" id="mobSrc">⚙ المصادر</button>'),
    ('<input id="q" placeholder="Search channels…  ابحث"', '<input id="q" placeholder="ابحث في القنوات…"'),
    ('<div class="meta" id="meta">Loading…</div>', '<div class="meta" id="meta">جارٍ التحميل…</div>'),
    ('<div class="overlay" id="ov">Pick a channel to start watching</div>', '<div class="overlay" id="ov">اختر قناة لبدء المشاهدة</div>'),
    ('title="Previous (↑)"', 'title="القناة السابقة (↑)"'), ('title="Next (↓)"', 'title="القناة التالية (↓)"'), ('title="Fullscreen (F)"', 'title="ملء الشاشة (F)"'),
    ('<button class="btn pri" id="ytGo">Play</button>', '<button class="btn pri" id="ytGo">تشغيل</button>'),
    ('<h3>Shortcuts</h3>', '<h3>اختصارات</h3>'),
    ('<p><kbd>↑</kbd><kbd>↓</kbd> change channel · <kbd>F</kbd> fullscreen · <kbd>M</kbd> mute · <kbd>S</kbd> favorite · <kbd>/</kbd> search</p>',
     '<p><kbd>↑</kbd><kbd>↓</kbd> تغيير القناة · <kbd>F</kbd> ملء الشاشة · <kbd>M</kbd> كتم الصوت · <kbd>S</kbd> مفضلة · <kbd>/</kbd> بحث</p>'),
    ('<p>Some public streams go offline or block in-app playback. Failed channels are marked so you can skip them.</p>',
     '<p>بعض البثوث تتوقف أو تمنع التشغيل داخل التطبيق؛ القنوات التي فشلت تُعلَّم لتتجاوزها.</p>'),
    ('<span>All channels</span>', '<span>كل القنوات</span>'),
    ("${ltab==='fav'?'No favorites yet — tap ★ on a channel.':ltab==='recent'?'Nothing watched yet.':'No channels match.'}",
     "${ltab==='fav'?'لا مفضلة بعد — اضغط ★ بجانب القناة.':ltab==='recent'?'لم تشاهد شيئاً بعد.':'لا قنوات مطابقة.'}"),
    ("`<div class=\"meta\">Showing first 1500 — use search or categories to narrow.</div>`", "`<div class=\"meta\">تُعرض أول 1500 قناة — استخدم البحث أو التصنيفات.</div>`"),
    ("$('#meta').textContent = `${view.length} channel${view.length===1?'':'s'}`", "$('#meta').textContent = `${view.length} قناة`"),
    ("' <span class=\"dead\">· failed last time</span>'", "' <span class=\"dead\">· فشلت آخر مرة</span>'"),
    ('title="Favorite" tabindex="-1">★</button>', 'title="مفضلة" tabindex="-1">★</button>'),
    ("$('#meta').textContent='No sources — add one in ⚙ Sources'; return; }", "$('#meta').textContent='لا توجد مصادر — أضف رابط قائمة تشغيل من ⚙ المصادر'; return; }"),
    ("$('#meta').textContent = 'Loading '+s.name+'…';", "$('#meta').textContent = 'جارٍ تحميل '+s.name+'…';"),
    ("toast('Offline — using cached playlist');", "toast('لا يوجد اتصال — تُعرض النسخة المحفوظة من القائمة');"),
    ("$('#meta').textContent = 'Could not load \"'+s.name+'\": '+e.message+'. Check the URL or your connection.';", "$('#meta').textContent = 'تعذّر تحميل «'+s.name+'»: '+e.message+' — تحقّق من الرابط أو الاتصال.';"),
    ("toast('Provider library failed: '+e.message);", "toast('تعذّر تحميل مكتبة المزوّد: '+e.message);"),
]: rep(a, b)

# 8) the tabs cached their lists by library version only, so films / series a playlist or Xtream added never showed
rep("function buildCatalog(){\n  catalog = {movies:[], series:[], shows:[], plays:[], anim:[]};",
    "var catVer = 0;\nfunction buildCatalog(){\n  catVer++;\n  catalog = {movies:[], series:[], shows:[], plays:[], anim:[]};")
rep("  const key = nav + '|' + libVer + '|' + library.length;", "  const key = nav + '|' + libVer + '|' + library.length + '|' + catVer;")

# 9) hidden must win over .navb{display:flex}; the remaining English strings
rep(".navb{flex:1;max-width:180px;", ".navb[hidden]{display:none!important}\n.navb{flex:1;max-width:180px;")
rep("overlay('Pick a channel to start watching');", "overlay('اختر قناة لبدء المشاهدة');", 2)
rep("toast('Resumed at '+fmt(p));", "toast('متابعة من '+fmt(p));")
rep("|| attrs['tvg-name'] || 'Channel';", "|| attrs['tvg-name'] || 'قناة';")
rep("toast(favs.has(k)?'Added to favorites':'Removed from favorites')", "toast(favs.has(k)?'أُضيفت إلى المفضلة':'أُزيلت من المفضلة')")

# 10) big screens: the top bar's browse buttons covered the channel list
rep(".navb[hidden]{display:none!important}", ".navb[hidden]{display:none!important}\nbody.big.navtv #bigbar [data-proxy]{display:none}\nbody.big.navtv #bigbar{background:#0a0a0bf2}\nbody.big.navtv #view-tv .app{padding-top:76px;box-sizing:border-box}\nbody.big.navtv #view-tv .side .brand{display:none}")
rep("  $('#view-tv').classList.toggle('on', n==='tv');", "  $('#view-tv').classList.toggle('on', n==='tv'); document.body.classList.toggle('navtv', n==='tv');")

open(p, 'w', encoding='utf-8').write(s)
print('patched', p)
