#!/usr/bin/env python3
"""IPTV «فحص الاتصال»: a button on every IPTV account (in «حسابات IPTV») that finds why an account does not play here:
1) the network (Wi-Fi / mobile data), 2) reaching the provider's server (address blocked / no answer / refused / HTTP
error), 3) the account (Xtream: active, expired, banned, connections in use), 4) playing one real channel (the app's
fetch answers "VIDEO:" for a stream without downloading it). Ends with the likely cause in plain words and a short
report to copy for the provider — the password is never shown (masked in every address).
usage: python3 tools/iptv_check.py assets/index.html   (after tools/sec_fix.py)"""
import sys
p = sys.argv[1]
s = open(p, encoding='utf-8').read()
if 'iptvCheck' in s: sys.exit('already patched')

def rep(a, b):
    global s
    n = s.count(a)
    if n != 1: sys.exit(f'expected 1 match, found {n}: {a[:90]!r}')
    s = s.replace(a, b)

# button on each account
rep('''<button class="btn ipc-del" data-del="${esc(s.id)}" aria-label="حذف">✕</button></div>`;''',
    '''<button class="btn ipc-chk" data-chk="${esc(s.id)}" aria-label="فحص الاتصال" title="فحص الاتصال">فحص</button><button class="btn ipc-del" data-del="${esc(s.id)}" aria-label="حذف">✕</button></div>`;''')
rep("  const u=e.target.closest('[data-use]'), d=e.target.closest('[data-del]');",
    "  const ck = e.target.closest('[data-chk]'); if (ck){ iptvCheck(sources.find(s => s.id === ck.dataset.chk)); return; }\n  const u=e.target.closest('[data-use]'), d=e.target.closest('[data-del]');")

rep("$('#srcList').onclick = e=>{", r"""/* ---------- «فحص الاتصال»: why an IPTV account does not play on this network ---------- */
function ckMask(t, s){                                         // never show the password (nor the username in links)
  let o = String(t || '');
  for (const z of [s && s.pass, s && s.user].filter(x => x && String(x).length >= 2)) o = o.split(String(z)).join('•••');
  return o.replace(/(password|pass|pwd|token)=[^&\s]+/gi, '$1=•••');
}
function ckWhy(e){                                             // the app's error text → [short label, explanation]
  const m = String(e && e.message || e || '');
  let h = m.match(/HTTP (\d{3})/); if (h){ const c = +h[1];
    if (c === 401 || c === 403) return ['رفض المزوّد (HTTP ' + c + ')', 'الخادم وصل لكنه رفض هذا الاتصال — غالباً لأن الحساب مقفل على عنوان إنترنت آخر، أو لأن المزوّد يحجب شبكات الجوال أو الـ VPN.'];
    if (c === 404) return ['غير موجود (HTTP 404)', 'العنوان أو القناة غير موجودة عند المزوّد — قد يكون الرابط قديماً.'];
    if (c === 429) return ['طلبات كثيرة (HTTP 429)', 'المزوّد يحدّ الاتصالات — انتظر قليلاً ثم أعد المحاولة.'];
    if (c === 451) return ['محجوب قانونياً (HTTP 451)', 'الخدمة محجوبة في هذه المنطقة أو الشبكة.'];
    if (c >= 500) return ['عطل عند المزوّد (HTTP ' + c + ')', 'الخادم نفسه معطّل الآن — ليست مشكلة في جهازك أو شبكتك.'];
    return ['HTTP ' + c, 'رد غير متوقع من الخادم.']; }
  if (/resolve host|UnknownHost|No address associated|ENOTFOUND|EAI_/i.test(m)) return ['العنوان محجوب أو غير موجود (DNS)', 'هذه الشبكة لا تعرف عنوان المزوّد — شركة الاتصالات تحجبه غالباً. جرّب «DNS الخاص» (dns.google) من إعدادات الجوال.'];
  if (/timed? ?out|timeout|ETIMEDOUT/i.test(m)) return ['الخادم لا يرد', 'لا رد من الخادم على هذه الشبكة — حجب من الشبكة، أو الخادم متوقف.'];
  if (/refused|ECONNREFUSED/i.test(m)) return ['الاتصال مرفوض', 'الخادم أغلق الاتصال — المنفذ مغلق على هذه الشبكة أو الخدمة متوقفة.'];
  if (/reset|ECONNRESET|unexpected end|closed/i.test(m)) return ['انقطع الاتصال', 'بدأ الاتصال ثم قُطع — علامة معتادة على الحجب من الشبكة.'];
  if (/unreachable|ENETUNREACH|EHOSTUNREACH|Failed to connect/i.test(m)) return ['تعذّر الوصول للخادم', 'لا يوجد طريق إلى الخادم من هذه الشبكة.'];
  if (/SSL|TLS|certificate|handshake/i.test(m)) return ['خطأ في الاتصال الآمن', 'شهادة الخادم غير صالحة أو الاتصال الآمن محجوب.'];
  if (/NO_APP/.test(m)) return ['يعمل داخل التطبيق فقط', 'الفحص يحتاج تطبيق ReTube.'];
  return ['خطأ', m.slice(0, 120)];
}
const ckHost = s => { try{ const u = new URL(s.type === 'xtream' ? s.host : s.url); return u.hostname + (u.port ? ':' + u.port : ''); }catch{ return ''; } };
async function iptvCheck(s){
  if (!s) return;
  document.getElementById('ckDlg')?.remove();
  const d = document.createElement('dialog'); d.id = 'ckDlg'; d.dir = 'rtl';   // a modal: above the accounts window (also modal)
  d.innerHTML = `<div class="ck-box"><h3>فحص الاتصال · <span dir="auto">${esc(s.name)}</span></h3><ol id="ckSteps"></ol><div id="ckVerdict" class="ck-v" hidden></div>
    <div class="ck-row"><button class="pbtn" id="ckCopy" hidden>نسخ التقرير</button><button class="gbtn" id="ckClose">إغلاق</button></div></div>`;
  document.body.appendChild(d); try{ d.showModal(); }catch{ d.setAttribute('open', ''); }
  d.addEventListener('cancel', e => { e.preventDefault(); close(); });
  const close = () => { removeEventListener('keydown', key, true); try{ d.close(); }catch{} d.remove(); };
  const key = e => { if (!d.isConnected) return; if (e.key === 'Escape' || e.key === 'GoBack' || e.key === 'BrowserBack'){ e.preventDefault(); e.stopImmediatePropagation(); close(); }
    else if (/^Arrow/.test(e.key)){ e.preventDefault(); e.stopImmediatePropagation(); const l = [...d.querySelectorAll('button:not([hidden])')], i = l.indexOf(document.activeElement); l[(i + 1) % l.length]?.focus(); }
    else if (e.key === 'Enter'){ e.stopImmediatePropagation(); } };
  addEventListener('keydown', key, true);
  d.querySelector('#ckClose').onclick = close; setTimeout(() => d.querySelector('#ckClose').focus(), 50);
  const report = [];
  const step = (title) => { const li = document.createElement('li'); li.innerHTML = `<span class="ck-i">⏳</span><div><b>${esc(title)}</b><small>جارٍ الفحص…</small></div>`; d.querySelector('#ckSteps').appendChild(li);
    return (ok, msg, detail) => { li.querySelector('.ck-i').textContent = ok === true ? '✅' : ok === false ? '❌' : 'ℹ️'; li.querySelector('small').textContent = msg + (detail ? ' — ' + detail : ''); report.push((ok === true ? '✓ ' : ok === false ? '✗ ' : '• ') + title + ': ' + ckMask(msg + (detail ? ' — ' + detail : ''), s)); }; };
  const verdict = (ok, t) => { const v = d.querySelector('#ckVerdict'); v.hidden = false; v.className = 'ck-v ' + (ok ? 'ok' : 'bad'); v.textContent = t; report.push('', 'النتيجة: ' + t);
    const c = d.querySelector('#ckCopy'); c.hidden = false; c.onclick = async () => { const txt = ['فحص اتصال ReTube · ' + new Date().toLocaleString('ar'), 'الخادم: ' + ckHost(s), ...report].join('\n');
      try{ await navigator.clipboard.writeText(txt); toast('✓ نُسخ التقرير — أرسله للمزوّد'); }
      catch{ const ta = document.createElement('textarea'); ta.value = txt; document.body.appendChild(ta); ta.select(); try{ document.execCommand('copy'); toast('✓ نُسخ التقرير — أرسله للمزوّد'); }catch{ toast('تعذّر النسخ'); } ta.remove(); } }; };
  // 1) network
  let metered = null; try{ metered = window.QtvNative && QtvNative.isMetered ? !!QtvNative.isMetered() : null; }catch{}
  step('الشبكة')(null, metered === true ? 'بيانات الجوال (أو شبكة محدودة)' : metered === false ? 'Wi-Fi' : 'غير معروف', navigator.onLine === false ? 'لا يوجد اتصال بالإنترنت' : '');
  if (navigator.onLine === false) return verdict(false, 'الجهاز غير متصل بالإنترنت.');
  // 2) server + 3) account
  let streamUrl = '';
  const srv = step('الوصول إلى خادم المزوّد (' + ckHost(s) + ')');
  if (s.type === 'xtream'){
    let j;
    try{ j = JSON.parse(await httpText(`${xbase(s)}/player_api.php?username=${encodeURIComponent(s.user)}&password=${encodeURIComponent(s.pass)}`)); srv(true, 'الخادم يرد'); }
    catch(e){ const [a, b] = ckWhy(e); srv(false, a, b); return verdict(false, b); }
    const acc = step('حالة الحساب'), u = (j && j.user_info) || {};
    if (!u || +u.auth === 0){ acc(false, 'مرفوض', 'اسم المستخدم أو كلمة المرور غير صحيحة، أو الحساب محذوف'); return verdict(false, 'المزوّد لا يقبل بيانات هذا الحساب — تأكد منها أو راسل المزوّد.'); }
    const exp = +u.exp_date ? new Date(+u.exp_date * 1000) : null, st = String(u.status || '');
    const cons = u.max_connections != null ? `الاتصالات ${u.active_cons || 0} من ${u.max_connections}` : '';
    if (st && !/^active$/i.test(st)){ acc(false, 'الحساب ' + ({Expired: 'منتهي', Banned: 'محظور', Disabled: 'موقوف'}[st] || st), cons); return verdict(false, 'الحساب ' + ({Expired: 'منتهي الصلاحية', Banned: 'محظور', Disabled: 'موقوف'}[st] || st) + ' عند المزوّد.'); }
    if (exp && exp < new Date()){ acc(false, 'انتهى في ' + exp.toLocaleDateString('ar'), cons); return verdict(false, 'انتهت صلاحية الاشتراك — جدّده عند المزوّد.'); }
    acc(true, 'فعّال' + (exp ? ' حتى ' + exp.toLocaleDateString('ar') : ''), cons);
    if (u.max_connections != null && +u.active_cons >= +u.max_connections && +u.max_connections > 0){ report.push('• كل الاتصالات المسموحة مستخدمة الآن'); }
    const ch = (s.id === activeSrc && channels.find(c => c.url)) || null;
    if (ch) streamUrl = ch.url;
    else { try{ const live = JSON.parse(await httpText(`${xbase(s)}/player_api.php?username=${encodeURIComponent(s.user)}&password=${encodeURIComponent(s.pass)}&action=get_live_streams`)); const x = (live || [])[0]; if (x) streamUrl = xurl(s, 'live', x.stream_id, 'm3u8'); }catch{} }
  } else {
    try{ const txt = s.type === 'file' ? (s.text || '') : await fetchText(s.url); const all = parseM3U(txt); srv(true, 'القائمة وصلت', all.length + ' قناة/فيديو'); const x = all.find(c => c.url); if (x) streamUrl = x.url; }
    catch(e){ const [a, b] = ckWhy(e); srv(false, a, b); return verdict(false, b); }
  }
  // 4) a real channel
  const play = step('تشغيل قناة تجريبية');
  if (!streamUrl){ play(null, 'لا توجد قناة للتجربة'); return verdict(true, 'الخادم والحساب يعملان على هذه الشبكة.'); }
  try{ const r = await httpText(streamUrl);
    if (/^VIDEO:/.test(r) || /#EXTM3U|#EXTINF|#EXT-X-/.test(String(r).slice(0, 2000))){ play(true, 'البث يصل إلى الجهاز'); return verdict(true, 'كل شيء يعمل على هذه الشبكة ✓ — إن لم يعمل فيديو معيّن فالمشكلة في تلك القناة أو الحلقة فقط.'); }
    play(null, 'رد غير متوقع', String(r).slice(0, 60)); return verdict(false, 'الخادم يرد على الحساب لكن البث لا يصل كفيديو — قد يكون المزوّد يحجب البث من هذه الشبكة.');
  }catch(e){ const [a, b] = ckWhy(e); play(false, a, b);
    return verdict(false, /HTTP 40[13]/.test(String(e && e.message)) ? 'الحساب فعّال لكن المزوّد يرفض البث من هذه الشبكة. الأرجح: الحساب مقفل على عنوان إنترنت واحد (منزلك)، أو المزوّد يحجب الجوال والـ VPN. اطلب منه فتح الحساب على أكثر من عنوان أو رابطاً بديلاً.' : b); }
}
$('#srcList').onclick = e=>{""")

rep(".ipc-del{flex:0 0 auto;align-self:center}", """.ipc-del{flex:0 0 auto;align-self:center}
.ipc-chk{flex:0 0 auto;align-self:center;font-size:13px;padding:8px 12px;margin-inline-end:6px}
#ckDlg{position:fixed;inset:0;z-index:400;background:transparent;border:0;margin:0;width:100%;height:100%;max-width:none;max-height:none;box-sizing:border-box;padding:16px;color:#fff}
#ckDlg[open]{display:grid;place-items:center}#ckDlg::backdrop{background:#000b}
#ckDlg .ck-box{background:#17161c;border:1px solid #ffffff1f;border-radius:18px;padding:20px;width:min(520px,100%);max-height:90vh;overflow:auto;box-shadow:0 20px 60px #000c}
#ckDlg h3{margin:0 0 12px;font-size:18px}#ckDlg ol{list-style:none;margin:0;padding:0;display:grid;gap:10px}
#ckDlg li{display:flex;gap:10px;align-items:flex-start;background:#ffffff0a;border-radius:12px;padding:10px 12px}
#ckDlg li .ck-i{font-size:18px;line-height:1.2}#ckDlg li b{display:block;font-size:14px}#ckDlg li small{display:block;color:#fffb;font-size:13px;line-height:1.6;margin-top:2px}
#ckDlg .ck-v{margin-top:14px;padding:12px 14px;border-radius:12px;font-size:14px;line-height:1.7;font-weight:700}
#ckDlg .ck-v.ok{background:#22c55e22;border:1px solid #22c55e66}#ckDlg .ck-v.bad{background:#ff3b3b1f;border:1px solid #ff3b3b66}
#ckDlg .ck-row{display:flex;gap:10px;margin-top:14px}#ckDlg .ck-row button{flex:1}
#ckDlg button:focus{outline:3px solid #fff;outline-offset:2px}""")
open(p, 'w', encoding='utf-8').write(s)
print('patched', p)
