#!/usr/bin/env python3
"""The app update with the TV remote:
- the «نسخة جديدة» banner takes the remote's focus on TV («تحديث الآن» selected, OK presses it; ←/→ between its
  buttons; ↑/↓ or Back return to the page, the banner stays)
- pressing «تحديث الآن» removed the focused button, leaving the remote on nothing (the screen felt frozen during the
  download): the focus now goes back to where it was; the progress bar never takes it, and has «إخفاء» (the download
  goes on; Android's notification shows it, and the installer opens when it ends)
usage: python3 tools/tv_update.py assets/index.html   (after tools/speed2.py)"""
import sys
p = sys.argv[1]
s = open(p, encoding='utf-8').read()
if 'updFocusBack' in s: sys.exit('already patched')

def rep(a, b):
    global s
    n = s.count(a)
    if n != 1: sys.exit(f'expected 1 match, found {n}: {a[:90]!r}')
    s = s.replace(a, b)

rep("function showAppUpdate(info){", r"""/* the remote and the update banner: where the focus was, to give it back */
const isTvUi = () => document.body.classList.contains('big') || !!(window.QtvNative && QtvNative.isTV && (() => { try{ return QtvNative.isTV(); }catch{ return false; } })());
let updPrevFocus = null;
function updFocusBack(){
  const t = updPrevFocus; updPrevFocus = null;
  if (t && t !== document.body && t.isConnected && !t.closest('#appUpd')){ try{ t.focus({preventScroll: true}); return; }catch{} }
  const a = [...document.querySelectorAll('.navb.on:not([hidden])')].find(x => x.offsetParent) || document.querySelector('#bBody .tile, #bBody button');
  if (a) try{ a.focus({preventScroll: true}); }catch{}
}
addEventListener('keydown', e => {
  const bar = document.getElementById('appUpd'), a = document.activeElement;
  if (!bar || !a || !bar.contains(a)) return;
  const bs = [...bar.querySelectorAll('button')], i = bs.indexOf(a);
  if (e.key === 'ArrowLeft' || e.key === 'ArrowRight'){ e.preventDefault(); e.stopImmediatePropagation(); bs[(i + (e.key === 'ArrowLeft' ? 1 : -1) + bs.length) % bs.length].focus(); }
  else if (e.key === 'ArrowUp' || e.key === 'ArrowDown' || e.key === 'Escape' || e.key === 'GoBack' || e.key === 'BrowserBack'){ e.preventDefault(); e.stopImmediatePropagation(); updFocusBack(); }
  else if (e.key === 'Enter' || e.key === ' '){ e.preventDefault(); e.stopImmediatePropagation(); a.click(); }
}, true);
function showAppUpdate(info){""")
rep("""    if (b.dataset.upd === 'get'){ d.remove(); updateApp(info); return; }
    store.set('updDismissed', info.app);
    d.remove();
  });
  document.body.appendChild(d);""", """    if (b.dataset.upd === 'get'){ d.remove(); updFocusBack(); updateApp(info); return; }
    store.set('updDismissed', info.app);
    d.remove(); updFocusBack();
  });
  document.body.appendChild(d);
  if (isTvUi()) setTimeout(() => { if (!d.isConnected) return; updPrevFocus = document.activeElement; d.querySelector('[data-upd="get"]').focus({preventScroll: true}); }, 60);""")
# the progress bar: never holds the focus, can be hidden
rep("""  bar.innerHTML = `<div><b>تنزيل ReTube ${esc(info.appName || '')}</b><small id="updPct">يبدأ التنزيل…</small><i class="upd-bar"><i id="updFill"></i></i></div>`;
  document.getElementById('appUpd')?.remove(); document.body.appendChild(bar);
  const done = msg => { updBusy = false; bar.remove(); if (msg) toast(msg); };""",
"""  bar.innerHTML = `<div><b>تنزيل ReTube ${esc(info.appName || '')}</b><small id="updPct">يبدأ التنزيل…</small><i class="upd-bar"><i id="updFill"></i></i></div><button class="gbtn" id="updHide">إخفاء</button>`;
  const hadFocus = document.getElementById('appUpd')?.contains(document.activeElement);
  document.getElementById('appUpd')?.remove(); document.body.appendChild(bar);
  if (hadFocus) updFocusBack();
  bar.querySelector('#updHide').onclick = () => { const f = bar.contains(document.activeElement); bar.hidden = true; if (f) updFocusBack(); toast('يكمل التنزيل في الخلفية — ستفتح نافذة التثبيت عند انتهائه'); };
  const done = msg => { updBusy = false; const f = bar.contains(document.activeElement); bar.remove(); if (f) updFocusBack(); if (msg) toast(msg); };""")
rep("      await new Promise(r => setTimeout(r, 1000));\n      const r = (JSON.parse(await native('dlStatus', String(dmId))) || [])[0];",
    "      await new Promise(r => setTimeout(r, 1500));                   // a light check every 1.5 s (the download itself is Android's)\n      const r = (JSON.parse(await native('dlStatus', String(dmId))) || [])[0];")
rep("#appUpd small{opacity:.75;font-size:12px}", "#appUpd small{opacity:.75;font-size:12px}\n#appUpd[hidden]{display:none!important}\n#appUpd button:focus{outline:3px solid #fff;outline-offset:2px}")
rep("    for (let i = 0; i < 900; i++){", "    for (let i = 0; i < 600; i++){")   # 600 × 1.5 s = still 15 minutes
open(p, 'w', encoding='utf-8').write(s)
print('patched', p)
