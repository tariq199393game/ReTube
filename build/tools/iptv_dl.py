#!/usr/bin/env python3
"""Downloads of IPTV videos (M3U / Xtream: items without a host), organised in folders:
   series → «<المسلسل>/الموسم N/<المسلسل> S01E02.ext» · films → «أفلام/<الفيلم>.ext»
(the app's dlStart keeps «/» and creates the folders: classes.dex patch). Other downloads keep their flat names.
usage: python3 tools/iptv_dl.py assets/index.html"""
import sys
p = sys.argv[1]
s = open(p, encoding='utf-8').read()
if 'dlSeg(' in s: sys.exit('already patched')

def rep(a, b, count=1):
    global s
    n = s.count(a)
    if n != count: sys.exit(f'expected {count} match(es), found {n}: {a[:80]!r}')
    s = s.replace(a, b)

rep("async function startDownload(it, title, sub, key){",
    """const dlSeg = t => String(t || '').replace(/[\\\\/:*?"<>|\\u0000-\\u001f]+/g, ' ').replace(/\\s+/g, ' ').replace(/^[.\\s]+|[.\\s]+$/g, '').slice(0, 80) || 'ReTube';
const pad2 = n => String(n).padStart(2, '0');
async function startDownload(it, title, sub, key, se){""")
rep("  const fname = (title + (sub ? ' - ' + sub : '')).replace(/[\\\\/:*?\"<>|]+/g, ' ').slice(0, 120) + '.' + ext;",
    """  const iptv = !it.host && !it.vid && /^https?:/i.test(it.url || '');                  // a playlist / Xtream video
  const fname = !iptv ? (title + (sub ? ' - ' + sub : '')).replace(/[\\\\/:*?"<>|]+/g, ' ').slice(0, 120) + '.' + ext
    : se ? `${dlSeg(title)}/الموسم ${se.season || 1}/${dlSeg(title)} S${pad2(se.season || 1)}E${pad2(se.ep || 1)}.${ext}`
    : `أفلام/${it.cat && !/^(أفلام|افلام|movies?|vod|films?|other|أخرى)$/i.test(String(it.cat).trim()) ? dlSeg(it.cat) + '/' : ''}${dlSeg(title)}.${ext}`;""")
rep("    startDownload(it, detail.it.title, 'الحلقة ' + (ep.ep || +de.dataset.dlep + 1) + (ep.season > 1 ? ' · الموسم ' + ep.season : ''), ep.lib ? mediaKey(ep.lib) : ep.key || ep.url); return; }",
    "    startDownload(it, detail.it.title, 'الحلقة ' + (ep.ep || +de.dataset.dlep + 1) + (ep.season > 1 ? ' · الموسم ' + ep.season : ''), ep.lib ? mediaKey(ep.lib) : ep.key || ep.url, {season: ep.season || 1, ep: ep.ep || +de.dataset.dlep + 1}); return; }")
rep("await startDownload(it, detail.it.title, 'الحلقة ' + ep.ep + (ep.season > 1 ? ' · الموسم ' + ep.season : ''), ep.lib ? mediaKey(ep.lib) : ep.key || ep.url); } })();",
    "await startDownload(it, detail.it.title, 'الحلقة ' + ep.ep + (ep.season > 1 ? ' · الموسم ' + ep.season : ''), ep.lib ? mediaKey(ep.lib) : ep.key || ep.url, {season: ep.season || 1, ep: ep.ep}); } })();")
# whole series (when it has several seasons) next to «تنزيل الموسم»
rep("""? `<button class="gbtn" data-dlseason="1">⬇ تنزيل ${new Set(eps.map(e=>e.season)).size > 1 ? seasonLabel(detailSeason) : 'كل الحلقات'}</button>` : '') + `</div>`""",
    """? `<button class="gbtn" data-dlseason="1">⬇ تنزيل ${new Set(eps.map(e=>e.season)).size > 1 ? seasonLabel(detailSeason) : 'كل الحلقات'}</button>` + (new Set(eps.map(e=>e.season)).size > 1 ? `<button class="gbtn" data-dlall="1">⬇ تنزيل المسلسل كاملاً</button>` : '') : '') + `</div>`""")
rep("""  if (e.target.closest('[data-dlseason]') && detail){
    const list = detail.eps.filter(ep => ep.season === detailSeason || new Set(detail.eps.map(x=>x.season)).size === 1);""",
    """  if ((e.target.closest('[data-dlseason]') || e.target.closest('[data-dlall]')) && detail){
    const whole = !!e.target.closest('[data-dlall]');
    const list = detail.eps.filter(ep => whole || ep.season === detailSeason || new Set(detail.eps.map(x=>x.season)).size === 1);""")
# a group of films («عرض الكل» grid): download them all
rep("""      + `<h2 dir="auto">${esc(bView.name)}</h2><span class="cnt">${items.length}</span>`""",
    """      + `<h2 dir="auto">${esc(bView.name)}</h2><span class="cnt">${items.length}</span>`
      + ((window.__dlGroup = items.filter(x => !x.series && !x.eps && canDownload(x))).length > 1 ? `<button class="gbtn dl-grp" data-dlgrp="1">⬇ تنزيل الكل (${window.__dlGroup.length})</button>` : '')""")
rep("const pad2 = n => String(n).padStart(2, '0');",
    """const pad2 = n => String(n).padStart(2, '0');
document.addEventListener('click', e => {
  if (!e.target.closest('[data-dlgrp]')) return;
  const list = (window.__dlGroup || []).filter(x => canDownload(x)); if (!list.length) return;
  if (!confirm('تنزيل ' + list.length + ' فيلم من «' + (bView && bView.name || '') + '»؟ تُحفظ في مجلد باسم المجموعة.')) return;
  (async () => { for (const it of list) await startDownload(it, nameOf(it) || it.title, ''); })();
});""")
rep(".ip-free .frow{margin-top:8px}", ".ip-free .frow{margin-top:8px}\n.row-h .dl-grp{margin-inline-start:auto;min-height:40px}") if ".ip-free .frow{margin-top:8px}" in s else None

# IPTV: every category row opens as a grid (with «تنزيل الكل»), not only those over 6 items
rep("arr.length>6 ? {type:'cat', key:c, name:c} : null", "(arr.length>6 || appMode === 'iptv') ? {type:'cat', key:c, name:c} : null")

open(p, 'w', encoding='utf-8').write(s)
print('patched', p)
