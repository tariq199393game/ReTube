#!/usr/bin/env python3
"""Security fixes (page), with tools/sec_native.py:
1) backups: the public copy (Download/ReTube) and «حفظ نسخة في ملف…» are encrypted (AES-GCM 256, key from the backup
   password with PBKDF2-SHA256, 600,000 iterations, random salt) once the user sets a backup password; without one they
   are saved WITHOUT the IPTV accounts and anything holding their passwords (stream links in favourites, recent…).
   The private copy inside the app stays complete (only ReTube can read it). Restoring an encrypted file asks for the
   password. The derived key is kept on this device only (never in a backup).
2) subs.json: accounts are off in ReTube (NO_ACCOUNTS), so the public list of subscription hashes is no longer read
   (the file is removed from the repository and the APK carries an empty list: assets/subs.json).
usage: python3 tools/sec_fix.py assets/index.html   (after tools/speed.py)"""
import sys
p = sys.argv[1]
s = open(p, encoding='utf-8').read()
if 'bkPublic' in s: sys.exit('already patched')

def rep(a, b, count=1):
    global s
    n = s.count(a)
    if n != count: sys.exit(f'expected {count} match(es), found {n}: {a[:90]!r}')
    s = s.replace(a, b)

# --- subs.json no longer read
rep("const SUBS_URL = 'https://raw.githubusercontent.com/tariq199393game/ReTube/main/subs.json';",
    "const SUBS_URL = '';                                   // accounts are off (NO_ACCOUNTS): the public list is no longer read")
rep("  try{ const j = JSON.parse(await httpText(SUBS_URL + '?t=' + Date.now())); if (j && Array.isArray(j.subs)) return {j, online: true}; }catch{}",
    "  if (SUBS_URL) try{ const j = JSON.parse(await httpText(SUBS_URL + '?t=' + Date.now())); if (j && Array.isArray(j.subs)) return {j, online: true}; }catch{}")

# --- the backup key never goes into a backup
rep("|iptvSeen|iptvBase)$|cache:)/;", "|iptvSeen|iptvBase|bkKey)$|cache:)/;")

# --- helpers: encryption, stripping, password box
rep("function bkSoon(){", r"""/* ---- backup protection ---- */
const BK_IT = 600000;
const b64e = buf => { const a = new Uint8Array(buf); let t = ''; for (let i = 0; i < a.length; i += 0x8000) t += String.fromCharCode.apply(null, a.subarray(i, i + 0x8000)); return btoa(t); };
const b64d = t => Uint8Array.from(atob(t), c => c.charCodeAt(0));
const rndHex = n => hexOf(crypto.getRandomValues(new Uint8Array(n)));
async function bkDerive(pw, saltHex, it){
  const base = await crypto.subtle.importKey('raw', new TextEncoder().encode(pw), 'PBKDF2', false, ['deriveBits']);
  const salt = new Uint8Array(saltHex.match(/../g).map(h => parseInt(h, 16)));
  return hexOf(await crypto.subtle.deriveBits({name: 'PBKDF2', hash: 'SHA-256', salt, iterations: it}, base, 256));
}
const bkAes = k => crypto.subtle.importKey('raw', new Uint8Array(k.match(/../g).map(h => parseInt(h, 16))), 'AES-GCM', false, ['encrypt', 'decrypt']);
/** the IPTV passwords (and links that carry them) — what must never be written in clear outside the app */
function bkSecrets(){
  const out = [];
  for (const x of sources || []){
    if (x.pass && String(x.pass).length >= 3) out.push(String(x.pass));
    if (x.type !== 'xtream' && x.url) out.push(String(x.url));
    try{ const u = new URL(x.url || x.host || ''); if (u.password) out.push(u.password);
      for (const [k, v] of u.searchParams) if (/pass|pwd|token|key|auth/i.test(k) && v.length >= 3) out.push(v); }catch{}
  }
  return [...new Set(out)];
}
/** the backup without IPTV accounts: list items / fields that contain a secret are left out */
function bkStrip(keys){
  const sec = bkSecrets(), has = t => sec.some(z => String(t).includes(z)), out = {};
  for (const [k, v] of Object.entries(keys)){
    if (/^qtv:(?:p\d+:)?(sources|active)$/.test(k)) continue;
    if (!sec.length || !has(v)){ out[k] = v; continue; }
    let o; try{ o = JSON.parse(v); }catch{ continue; }
    if (Array.isArray(o)) out[k] = JSON.stringify(o.filter(x => !has(JSON.stringify(x))));
    else if (o && typeof o === 'object'){ for (const f of Object.keys(o)) if (has(JSON.stringify(o[f]))) delete o[f]; out[k] = JSON.stringify(o); }
  }
  return out;
}
/** what may leave the app (public folder, a file the user saves): encrypted, or without IPTV accounts */
async function bkPublic(){
  const o = JSON.parse(bkData()), key = store.get('bkKey', null);
  if (key && key.k && window.crypto && crypto.subtle){
    const iv = crypto.getRandomValues(new Uint8Array(12));
    const data = await crypto.subtle.encrypt({name: 'AES-GCM', iv}, await bkAes(key.k), new TextEncoder().encode(JSON.stringify(o.keys)));
    return JSON.stringify({app: 'ReTube', v: 2, at: o.at, n: o.n, enc: {alg: 'AES-GCM', kdf: 'PBKDF2-SHA256', it: key.it || BK_IT, salt: key.salt, iv: b64e(iv), data: b64e(data)}});
  }
  o.keys = bkStrip(o.keys); if (sources.length) o.noIptv = 1;
  return JSON.stringify(o);
}
/** an encrypted backup → the plain one (asks for the password; up to 3 tries). null = cancelled */
async function bkOpen(o){
  for (let i = 0; i < 3; i++){
    const pw = await askPass('كلمة مرور النسخة الاحتياطية', i ? 'كلمة المرور غير صحيحة — حاول مرة أخرى.' : 'هذه النسخة مشفّرة. اكتب كلمة المرور التي وضعتها لها.');
    if (pw == null) return null;
    try{
      const k = await bkDerive(pw, o.enc.salt, o.enc.it || BK_IT);
      const plain = await crypto.subtle.decrypt({name: 'AES-GCM', iv: b64d(o.enc.iv)}, await bkAes(k), b64d(o.enc.data));
      store.set('bkKey', {salt: o.enc.salt, it: o.enc.it || BK_IT, k});        // later backups keep the same password
      return JSON.stringify({app: 'ReTube', v: 1, at: o.at, n: o.n, keys: JSON.parse(new TextDecoder().decode(plain))});
    }catch{}
  }
  toast('لم يُفتح الملف: كلمة المرور غير صحيحة'); return null;
}
/** a small password box (works with the remote). twice: asks to repeat it. Resolves the text, or null */
function askPass(title, msg, twice){
  return new Promise(res => {
    document.getElementById('pwDlg')?.remove();
    const d = document.createElement('div'); d.id = 'pwDlg'; d.dir = 'rtl';
    d.innerHTML = `<div class="pw-box"><h3>${esc(title)}</h3><p>${esc(msg || '')}</p>
      <input id="pwA" type="password" dir="ltr" autocomplete="new-password" placeholder="كلمة المرور">
      ${twice ? '<input id="pwB" type="password" dir="ltr" autocomplete="new-password" placeholder="أعد كتابتها">' : ''}
      <p class="pw-err" id="pwErr" hidden></p>
      <div class="pw-row"><button class="pbtn" id="pwOk">موافق</button><button class="gbtn" id="pwNo">إلغاء</button></div></div>`;
    document.body.appendChild(d);
    const done = v => { removeEventListener('keydown', key, true); d.remove(); res(v); };
    const err = t => { const e = d.querySelector('#pwErr'); e.textContent = t; e.hidden = false; };
    const ok = () => { const a = d.querySelector('#pwA').value, b = twice ? d.querySelector('#pwB').value : a;
      if (twice && a.length < 6) return err('6 أحرف على الأقل.'); if (!a) return err('اكتب كلمة المرور.'); if (a !== b) return err('الكلمتان غير متطابقتين.'); done(a); };
    const f = () => [...d.querySelectorAll('input,button')];
    const key = e => {
      if (!d.isConnected) return;
      e.stopImmediatePropagation();
      if (e.key === 'Escape' || e.key === 'GoBack' || e.key === 'BrowserBack'){ e.preventDefault(); done(null); }
      else if (e.key === 'Enter'){ e.preventDefault(); const a = document.activeElement; if (a && a.id === 'pwNo') done(null); else if (a && a.id === 'pwA' && twice) d.querySelector('#pwB').focus(); else ok(); }
      else if (e.key === 'ArrowDown' || e.key === 'ArrowUp'){ e.preventDefault(); const l = f(), i = l.indexOf(document.activeElement); l[(i + (e.key === 'ArrowDown' ? 1 : -1) + l.length) % l.length].focus(); }
      else if ((e.key === 'ArrowLeft' || e.key === 'ArrowRight') && document.activeElement && document.activeElement.tagName === 'BUTTON'){ e.preventDefault(); const l = f().filter(x => x.tagName === 'BUTTON'), i = l.indexOf(document.activeElement); l[(i + 1) % l.length].focus(); }
    };
    addEventListener('keydown', key, true);
    d.querySelector('#pwOk').onclick = ok; d.querySelector('#pwNo').onclick = () => done(null);
    setTimeout(() => d.querySelector('#pwA').focus(), 50);
  });
}
async function bkSetPass(){
  const pw = await askPass('كلمة مرور النسخة الاحتياطية', 'تُشفَّر بها النسخة في مجلد التنزيلات والنسخ التي تحفظها في ملف، ومعها حسابات IPTV. احفظها جيداً: بدونها لا يمكن فتح النسخة على جهاز آخر.', true);
  if (pw == null) return;
  toast('جارٍ التجهيز…');
  try{ const salt = rndHex(16); store.set('bkKey', {salt, it: BK_IT, k: await bkDerive(pw, salt, BK_IT)}); }
  catch{ return toast('هذا الجهاز لا يدعم التشفير. حدّث متصفح النظام (Android System WebView).'); }
  await bkNow(); toast('✓ النسخة الاحتياطية مشفّرة الآن — مع حسابات IPTV'); if ($('#setPg').classList.contains('on')) openBackup();
}
function bkSoon(){""")

# --- automatic backup: private copy complete, public copy protected
rep("  try{ const r = JSON.parse(await native('saveBackup', bkData()) || '{}');",
    "  try{ if (QtvNative.setPubBackup) QtvNative.setPubBackup(await bkPublic());\n    const r = JSON.parse(await native('saveBackup', bkData()) || '{}');")
# --- manual export
rep("  const name = 'ReTube-backup-' + new Date().toISOString().slice(0, 10) + '.json', data = bkData();",
    "  const name = 'ReTube-backup-' + new Date().toISOString().slice(0, 10) + '.json', data = await bkPublic();")
# --- restore: encrypted files
rep("  let o; try{ o = JSON.parse(text); }catch{}\n  const n = o && o.n != null ? o.n : '؟'",
    "  let o; try{ o = JSON.parse(text); }catch{}\n  if (o && o.enc){ const t = await bkOpen(o); if (t == null) return; text = t; }\n  const n = o && o.n != null ? o.n : '؟'")
# --- backup page: password state
rep("<br>⚠ الملف يحتوي كلمات مرور حسابات IPTV — احتفظ به لنفسك.</small></div>",
    "</small></div>\n    <div class=\"st-sec\"><h3>كلمة المرور والتشفير</h3><small class=\"st-h\">${store.get('bkKey', null) ? '🔒 النسخة في مجلد التنزيلات والملفات التي تحفظها مشفّرة بكلمة مرورك، ومعها حسابات IPTV.' : '🔓 بدون كلمة مرور: النسخة في مجلد التنزيلات والملفات التي تحفظها لا تحتوي حسابات IPTV (حفاظاً على كلمات مرورها).' + (sources.length ? '<br><b>⚠ ضع كلمة مرور لتُحفظ حساباتك في الملف أيضاً.</b>' : '')}<br>النسخة داخل التطبيق كاملة دائماً، ولا يقرؤها غير ReTube.</small>\n      <button class=\"btn bk-b\" id=\"bkPw\">${store.get('bkKey', null) ? '🔑 تغيير كلمة المرور' : '🔑 ضع كلمة مرور'}</button></div>")
rep("  $('#bkExp').onclick = bkExport; $('#bkImp').onclick = bkImport;",
    "  $('#bkExp').onclick = bkExport; $('#bkImp').onclick = bkImport; $('#bkPw').onclick = bkSetPass;")
# --- style
rep(".navb[hidden]{display:none!important}", """.navb[hidden]{display:none!important}
#pwDlg{position:fixed;inset:0;z-index:400;background:#000b;display:grid;place-items:center;padding:20px}
#pwDlg .pw-box{background:#17161c;border:1px solid #ffffff1f;border-radius:18px;padding:22px;width:min(420px,100%);box-shadow:0 20px 60px #000c}
#pwDlg h3{margin:0 0 8px;font-size:18px}#pwDlg p{margin:0 0 14px;color:#fffa;font-size:14px;line-height:1.6}
#pwDlg input{width:100%;box-sizing:border-box;margin-bottom:10px;padding:12px 14px;border-radius:12px;border:1px solid #ffffff2a;background:#0c0b10;color:#fff;font-size:16px}
#pwDlg input:focus,#pwDlg button:focus{outline:3px solid #fff;outline-offset:2px}
#pwDlg .pw-err{color:#ff7a8a;margin:0 0 10px}#pwDlg .pw-row{display:flex;gap:10px;margin-top:6px}#pwDlg .pw-row button{flex:1}""")
rep("بعد حذف التطبيق وتثبيته من جديد: سجّل الدخول، ثم القائمة", "بعد حذف التطبيق وتثبيته من جديد: القائمة")   # there is no sign-in
open(p, 'w', encoding='utf-8').write(s)
print('patched', p)
