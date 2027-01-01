#!/usr/bin/env python3
"""In-app update: «تحديث التطبيق» in the account menu (and «تحديث الآن» on the new-version notice) checks GitHub,
downloads the APK inside the app with progress (DownloadManager via dlStart/dlStatus) and opens the Android installer
(QtvNative.installDl, added to classes.dex by tools/splash_version.py's sibling patch). Falls back to the browser link.
usage: python3 tools/appupdate.py assets/index.html"""
import sys
p = sys.argv[1]
s = open(p, encoding='utf-8').read()
if 'function updateApp(' in s: sys.exit('already patched')

def rep(a, b, count=1):
    global s
    n = s.count(a)
    if n != count: sys.exit(f'expected {count} match(es), found {n}: {a[:80]!r}')
    s = s.replace(a, b)

# the notice: «تحديث الآن» downloads and installs inside the app
rep("""    + `<button class="pbtn" data-upd="get">تحميل</button><button class="gbtn" data-upd="later">لاحقاً</button>`;""",
    """    + `<button class="pbtn" data-upd="get">تحديث الآن</button><button class="gbtn" data-upd="later">لاحقاً</button>`;""")
rep("""    if (b.dataset.upd === 'get'){
      const a = document.createElement('a'); a.href = info.apk || `https://github.com/${UPDATE_REPO}`; a.target = '_blank'; a.rel = 'noopener';
      document.body.appendChild(a); a.click(); a.remove();
      toast('⬇ ثبّت الملف بعد اكتمال التنزيل — بياناتك تبقى كما هي');
    } else store.set('updDismissed', info.app);
    d.remove();""",
    """    if (b.dataset.upd === 'get'){ d.remove(); updateApp(info); return; }
    store.set('updDismissed', info.app);
    d.remove();""")

rep("// \"تحديث\": first the catalog from GitHub (applied by reloading), then new videos on the YouTube lists",
    """const APP_VER_NAME = (document.querySelector('meta[name="app-version"]') || {}).content || '';
const openApkLink = info => { const a = document.createElement('a'); a.href = (info && info.apk) || `https://github.com/${UPDATE_REPO}`; a.target = '_blank'; a.rel = 'noopener';
  document.body.appendChild(a); a.click(); a.remove(); toast('⬇ ثبّت الملف بعد اكتمال التنزيل — بياناتك تبقى كما هي'); };
let updBusy = false;
/** check GitHub → download the APK in the app (progress) → Android installer; the browser link when the app cannot */
async function updateApp(info){
  if (updBusy) return toast('جارٍ تنزيل التحديث…');
  if (!info){
    toast('جارٍ البحث عن تحديث…');
    try{ info = JSON.parse(await httpText(UPD_BASE + 'latest.json?t=' + Date.now())); }catch{ return toast('تعذّر الاتصال بخادم التحديثات — تحقّق من الإنترنت'); }
  }
  const cur = window.QtvNative && QtvNative.appVersion ? QtvNative.appVersion() : 0;
  if (cur && !(info.app > cur)) return toast('لديك آخر إصدار' + (APP_VER_NAME ? ' (' + APP_VER_NAME + ')' : '') + ' ✓');
  if (!window.QtvNative || !QtvNative.dlStart || !QtvNative.dlStatus || !QtvNative.installDl) return openApkLink(info);
  updBusy = true;
  const bar = document.createElement('div'); bar.id = 'appUpd'; bar.dir = 'rtl';
  bar.innerHTML = `<div><b>تنزيل ReTube ${esc(info.appName || '')}</b><small id="updPct">يبدأ التنزيل…</small><i class="upd-bar"><i id="updFill"></i></i></div>`;
  document.getElementById('appUpd')?.remove(); document.body.appendChild(bar);
  const done = msg => { updBusy = false; bar.remove(); if (msg) toast(msg); };
  try{
    const url = (info.apk || `https://github.com/${UPDATE_REPO}/raw/main/ReTube.apk`) + (/\\?/.test(info.apk || '') ? '&' : '?') + 'v=' + (info.app || Date.now());
    const dmId = await native('dlStart', url, 'ReTube ' + (info.appName || ''), 'ReTube-' + (info.appName || info.app || 'update') + '.apk');
    for (let i = 0; i < 900; i++){                                   // up to 15 minutes
      await new Promise(r => setTimeout(r, 1000));
      const r = (JSON.parse(await native('dlStatus', String(dmId))) || [])[0];
      if (!r) return done('تعذّر تنزيل التحديث — أُلغي التنزيل');
      if (r.status === 'fail') return done('تعذّر تنزيل التحديث — تحقّق من الإنترنت وحاول مجدداً');
      const pct = r.total > 0 ? Math.floor(r.bytes / r.total * 100) : 0;
      const pe = document.getElementById('updPct'), fe = document.getElementById('updFill');
      if (pe) pe.textContent = r.total > 0 ? `${pct}% · ${fmtSize(r.bytes)} من ${fmtSize(r.total)}` : 'جارٍ التنزيل…';
      if (fe) fe.style.width = pct + '%';
      if (r.status === 'done'){
        const res = QtvNative.installDl(String(dmId));
        if (res === 'ok') return done('اضغط «تثبيت» في النافذة التالية — بياناتك تبقى كما هي. إن طُلب منك، اسمح لـ ReTube بتثبيت التطبيقات.');
        done(); return openApkLink(info);
      }
    }
    done('التنزيل بطيء جداً — يكمل في الخلفية، وتجده في الإشعارات');
  }catch(e){ done(); openApkLink(info); }
}
// "تحديث": first the catalog from GitHub (applied by reloading), then new videos on the YouTube lists""")

# account menu row
rep("      ${row('set', 'الإعدادات')}",
    "      ${row('upd', 'تحديث التطبيق', `<span class=\"am-val\">${store.get('appUpdInfo', null) && window.QtvNative && QtvNative.appVersion && store.get('appUpdInfo').app > QtvNative.appVersion() ? '<b class=\"am-new\">جديد ' + esc(store.get('appUpdInfo').appName || '') + '</b>' : esc(APP_VER_NAME)}</span><span class=\"am-chev\">${amIcon('chev')}</span>`)}\n      ${row('set', 'الإعدادات')}")
rep("    else if (k === 'set') openSettings();", "    else if (k === 'set') openSettings();\n    else if (k === 'upd') updateApp();")
rep("  guide: '<circle cx=\"12\" cy=\"12\" r=\"9\"/><path d=\"m15.5 8.5-2 5-5 2 2-5z\"/>',",
    "  guide: '<circle cx=\"12\" cy=\"12\" r=\"9\"/><path d=\"m15.5 8.5-2 5-5 2 2-5z\"/>',\n  upd: '<path d=\"M12 3v12M7 10l5 5 5-5M4 19h16\"/>',")
rep("#appUpd>div{flex:1;display:flex;flex-direction:column;gap:2px}",
    "#appUpd>div{flex:1;display:flex;flex-direction:column;gap:2px}\n.upd-bar{display:block;height:6px;border-radius:6px;background:#ffffff22;margin-top:6px;overflow:hidden}.upd-bar>i{display:block;height:100%;width:0;background:linear-gradient(90deg,#ff5c7a,#ffb04a);transition:width .4s}\n.am-new{color:#1a0d12;background:linear-gradient(120deg,#ff5c7a,#ffb04a);border-radius:999px;padding:2px 9px;font-size:12px}")
open(p, 'w', encoding='utf-8').write(s)
print('patched', p)
