#!/usr/bin/env python3
"""IPTV, third pass (after iptv.py, iptv2.py):
- providers that only speak plain http on their port answer an https request with "Unable to parse TLS packet header":
  retry over http and keep the working address on the account (stream links are built from it too)
- connection errors in Arabic (TLS, wrong address, login refused, timeout, not found)
usage: python3 tools/iptv3.py assets/index.html"""
import sys
p = sys.argv[1]
s = open(p, encoding='utf-8').read()
if 'function fetchSrc(' in s: sys.exit('already patched')
if 'function setMode(' not in s: sys.exit('run tools/iptv2.py first')

def rep(a, b, count=1):
    global s
    n = s.count(a)
    if n != count: sys.exit(f'expected {count} match(es), found {n}: {a[:80]!r}')
    s = s.replace(a, b)

rep("const xapi = (s, action, extra='') => fetchText(`${xbase(s)}/player_api.php?username=${encodeURIComponent(s.user)}&password=${encodeURIComponent(s.pass)}&action=${action}${extra}`).then(t => JSON.parse(t));",
    """const TLS_ERR = /TLS|SSL|handshake|Unable to parse|plaintext|ERR_SSL|EPROTO|wrong version number/i;
/** an account's request; https that the server cannot speak (plain http port) → retry over http and keep that address */
async function fetchSrc(s, key, build){
  const url = build();
  try{ return await fetchText(url); }
  catch(e){
    if (!TLS_ERR.test(String(e && e.message)) || !/^https:/i.test(url)) throw e;        // the address this request used (parallel requests share the switch)
    if (/^https:/i.test(s[key] || '')){ s[key] = s[key].replace(/^https:/i, 'http:'); store.set('sources', sources); }
    return await fetchText(url.replace(/^https:/i, 'http:'));
  }
}
/** connection errors in words */
function errAr(m){
  m = String(m || '');
  if (TLS_ERR.test(m)) return 'تعذّر الاتصال الآمن بالمزوّد — جرّب الرابط بـ http:// بدل https://';
  if (/UnknownHost|Unable to resolve|ENOTFOUND|getaddrinfo|No address/i.test(m)) return 'عنوان المزوّد غير صحيح، أو لا يوجد اتصال بالإنترنت';
  if (/HTTP 40[13]|auth/i.test(m)) return 'المزوّد رفض الدخول — تأكّد من اسم المستخدم وكلمة المرور وأن الاشتراك فعّال';
  if (/HTTP 404/.test(m)) return 'الرابط غير موجود على الخادم (404) — تأكّد من الرابط';
  if (/HTTP 5\\d\\d/.test(m)) return 'خادم المزوّد لا يستجيب الآن (' + m + ') — حاول لاحقاً';
  if (/timed? ?out|timeout/i.test(m)) return 'انتهت مهلة الاتصال — خادم المزوّد بطيء أو لا يستجيب';
  if (/refused|ECONNREFUSED|Failed to connect/i.test(m)) return 'الخادم رفض الاتصال — تأكّد من العنوان ورقم المنفذ';
  if (/JSON|Unexpected token/i.test(m)) return 'المزوّد أعاد رداً غير متوقع — تأكّد من العنوان وبيانات الحساب';
  return m;
}
const xapi = (s, action, extra='') => fetchSrc(s, 'host', () => `${xbase(s)}/player_api.php?username=${encodeURIComponent(s.user)}&password=${encodeURIComponent(s.pass)}&action=${action}${extra}`).then(t => JSON.parse(t));""")
rep("        const txt = await fetchText(s.url); all = parseM3U(txt);", "        const txt = await fetchSrc(s, 'url', () => s.url); all = parseM3U(txt);")
rep("    srcStat[s.id] = {err: e.message}; srcLoaded = true;", "    srcStat[s.id] = {err: errAr(e.message)}; srcLoaded = true;")
rep("    }catch(e){ xvod[s.id] = {items, err:e.message}; toast('تعذّر تحميل مكتبة المزوّد: '+e.message); }",
    "    }catch(e){ xvod[s.id] = {items, err:e.message}; toast('تعذّر تحميل مكتبة المزوّد: '+errAr(e.message)); }")
# the meta line under the channel list used the raw message too
rep("    $('#meta').textContent = 'تعذّر تحميل «'+s.name+'»: '+e.message;", "    $('#meta').textContent = 'تعذّر تحميل «'+s.name+'»: '+errAr(e.message);")

open(p, 'w', encoding='utf-8').write(s)
print('patched', p)
