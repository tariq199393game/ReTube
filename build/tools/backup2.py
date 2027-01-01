#!/usr/bin/env python3
"""Local backup keeps the whole account: IPTV accounts, mode, favourites, filters, audio languages, profiles, player…
- the automatic copy is written after ANY settings change (it only followed the library / favourites / profiles)
- playlist caches and the first-seen records stay out of the file
- a fresh install (nothing added, no IPTV account, no favourite) offers «استرجاع إعداداتك» once: one tap → pick
  Download/ReTube/ReTube-backup.json (Android does not let a reinstalled app read it by itself)
- the backup page lists what is in it, and warns that it holds the IPTV passwords
usage: python3 tools/backup2.py assets/index.html"""
import sys
p = sys.argv[1]
s = open(p, encoding='utf-8').read()
if 'BK_VOLATILE' in s: sys.exit('already patched')

def rep(a, b, count=1):
    global s
    n = s.count(a)
    if n != count: sys.exit(f'expected {count} match(es), found {n}: {a[:80]!r}')
    s = s.replace(a, b)

# every settings change schedules the automatic copy (not playback positions / caches / bookkeeping)
rep("if (/^(library|ownLists|myList|profiles|seedRemoved|favs|watched)$/.test(k)) bkSoon();",
    "if (!BK_VOLATILE.test(k) && typeof bkSoon === 'function') bkSoon();")
rep("const store = {", "var BK_VOLATILE = /^(pos:|cache:|iptvSeen$|iptvBase$|bkLast$|bkPub$|bkOffer$|updChecked$|updDismissed$|refLast$|refNextAsk$|appUpdInfo$|dead$|downloads$|nav$|seenLib$|last$|recent$|sub$|subEmail$|deviceId$|seedExtra$|seedVer$|parsedV$|flt$|serFilters$)/;\nconst store = {")
# the file: no caches / first-seen records
rep("const BK_SKIP = /^qtv:(?:p\\d+:)?(sub|subEmail|deviceId|seedExtra|seedVer|updChecked|updDismissed|appUpdInfo|refNextAsk|refLast|downloads|bkLast|bkPub|parsedV|dead)$/;",
    "const BK_SKIP = /^qtv:(?:p\\d+:)?(?:(sub|subEmail|deviceId|seedExtra|seedVer|updChecked|updDismissed|appUpdInfo|refNextAsk|refLast|downloads|bkLast|bkPub|bkOffer|parsedV|dead|iptvSeen|iptvBase)$|cache:)/;")
# fresh device: restore from the app's own copy when it has anything; otherwise offer the file once
rep("""  if (!bkNative('loadBackup')) return;
  if (ownCount()){ if (!store.get('bkLast', 0)) bkSoon(); return; }
  try{
    if (sessionStorage.getItem('qtvBkTried')) return;
    const text = await native('loadBackup'); if (!text) return;
    const o = JSON.parse(text); let lib = []; try{ lib = JSON.parse(o.keys['qtv:library'] || '[]'); }catch{}
    if (!lib.length) return;""",
    """  if (!bkNative('loadBackup')) return;
  if (ownCount() || sources.length || myList.length){ if (!store.get('bkLast', 0)) bkSoon(); return; }
  try{
    if (sessionStorage.getItem('qtvBkTried')) return;
    const text = await native('loadBackup'); if (!text){ bkOffer(); return; }
    const o = JSON.parse(text);
    const has = k => Object.entries(o.keys || {}).some(([kk, v]) => kk.replace(/^qtv:(?:p\\d+:)?/, '') === k && (() => { try{ const x = JSON.parse(v); return Array.isArray(x) ? x.length > 0 : !!x; }catch{ return false; } })());
    if (!(has('library') || has('sources') || has('myList'))){ bkOffer(); return; }
    const lib = [1];""")
rep("async function bkBoot(){", """/** a new install with nothing in it: offer the saved file once (one tap → the file picker) */
function bkOffer(){
  if (store.get('bkOffer', 0) || !bkNative('importBackup') || document.getElementById('bkOffer')) return;
  const d = document.createElement('div'); d.id = 'bkOffer'; d.className = 'bk-offer'; d.dir = 'rtl';
  d.innerHTML = `<div><b>هل استخدمت ReTube من قبل؟</b><small>استرجع حساباتك ومفضلتك وإعداداتك من النسخة الاحتياطية: اختر الملف <b dir="ltr">ReTube-backup.json</b> من مجلد التنزيلات ← ReTube.</small></div>`
    + `<button class="pbtn" data-bko="go">استرجاع إعداداتك</button><button class="gbtn" data-bko="no">لا</button>`;
  d.addEventListener('click', e => { const b = e.target.closest('[data-bko]'); if (!b) return; store.set('bkOffer', 1); d.remove(); if (b.dataset.bko === 'go') bkImport(); });
  setTimeout(() => document.body.appendChild(d), 2500);
}
async function bkBoot(){""")
# backup page: what is in it
rep("""    <div class="st-sec"><h3>ما أضفته</h3><small class="st-h">${n} عنصر أضفته (★)، مع قوائمك وملفات المشاهدين والإعدادات.</small></div>""",
    """    <div class="st-sec"><h3>ما يُحفظ</h3><small class="st-h">• ${n} عنصر أضفته (★) · ${myList.length} في المفضلة · ${sources.length} ${sources.length === 1 ? 'حساب' : 'حسابات'} IPTV · ${profiles().length} ${profiles().length === 1 ? 'ملف مشاهدة' : 'ملفات مشاهدة'}<br>• الإعدادات: الوضع (يوتيوب / IPTV)، المشغّل، لغة الصوت لكل مسلسل، ما شاهدته ومكان التوقف.<br>⚠ الملف يحتوي كلمات مرور حسابات IPTV — احتفظ به لنفسك.</small></div>""")
rep(".navb[hidden]{display:none!important}",
    ".navb[hidden]{display:none!important}\n.bk-offer{position:fixed;left:12px;right:12px;bottom:calc(76px + env(safe-area-inset-bottom));z-index:61;display:flex;flex-wrap:wrap;align-items:center;gap:10px;background:#1b1a22;border:1px solid #ffb04a55;border-radius:16px;padding:12px 14px;box-shadow:0 8px 30px #000a}.bk-offer>div{flex:1 1 100%;display:grid;gap:4px}.bk-offer small{opacity:.8;font-size:12.5px;line-height:1.6}body.big .bk-offer{left:auto;right:4%;bottom:24px;max-width:480px}")
rep("""    const lib = [1];
    sessionStorage.setItem('qtvBkTried', '1');
    const a = bkApply(text, false); if (a) bkReload(`✓ استُرجع ما أضفته (${a} عنصر) من النسخة الاحتياطية`);""",
    """    sessionStorage.setItem('qtvBkTried', '1');
    const a = bkApply(text, false); bkReload(a ? `✓ استُرجع ما أضفته (${a} عنصر) مع حساباتك وإعداداتك` : '✓ استُرجعت حساباتك ومفضلتك وإعداداتك من النسخة الاحتياطية');""")
# an empty new install must not overwrite the saved copy before the user could restore it
rep("function bkSoon(){ if (!bkNative('saveBackup')) return;",
    "function bkSoon(){ if (!bkNative('saveBackup')) return; try{ if (!ownCount() && !sources.length && !myList.length) return; }catch{ return; }")

open(p, 'w', encoding='utf-8').write(s)
print('patched', p)
