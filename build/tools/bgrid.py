#!/usr/bin/env python3
"""Films / series tabs: a grid button next to ♥ in the top bar. On: the categories show as a grid of buttons at the top
of the tab (all at once, no sliding); a category shows only its items, «الكل» the usual rows. The category is the filter's, so both stay in step.
usage: python3 tools/bgrid.py assets/index.html   (after tools/iptv_fav.py)"""
import sys
p = sys.argv[1]
s = open(p, encoding='utf-8').read()
if 'function gridPost(' in s: sys.exit('already patched')

def rep(a, b, count=1):
    global s
    n = s.count(a)
    if n != count: sys.exit(f'expected {count} match(es), found {n}: {a[:80]!r}')
    s = s.replace(a, b)

rep('<button class="ib" id="bFav" aria-label="المفضلة">',
    '<button class="ib" id="bGrid" aria-label="عرض الشبكة"><svg viewBox="0 0 24 24"><rect x="3.5" y="3.5" width="7" height="7" rx="1.5"/><rect x="13.5" y="3.5" width="7" height="7" rx="1.5"/><rect x="3.5" y="13.5" width="7" height="7" rx="1.5"/><rect x="13.5" y="13.5" width="7" height="7" rx="1.5"/></svg></button><button class="ib" id="bFav" aria-label="المفضلة">')
rep("function renderBrowse(){\n  const {t, lib: libAll, prov, chs} = tabData(); if (!t) return;",
    """let bGrid = store.get('bGrid', false);
function renderBrowse(){ renderBrowse0(); try{ gridPost(); }catch(e){ console.warn(e); } }
/** grid view: everything as one grid, with the categories as buttons on top */
function gridPost(){
  document.querySelectorAll('#bGrid').forEach(b => b.classList.toggle('act', !!bGrid));
  if (!bGrid || !TABS[nav] || searching || bView) return;
  const cat = serFilters[fk()] || 'الكل';
  $('#hero')?.remove(); stopHero(); $('#browse').classList.add('grid');
  const cats = tabCats(), total = cats.reduce((a, [, n]) => a + (n || 0), 0);
  $('#bBody').insertAdjacentHTML('afterbegin', `<div class="bgchips" role="tablist">` + [['الكل', total], ...cats].map(([c, n]) => `<button class="chip ${c === cat ? 'on' : ''}" data-bgc="${esc(c)}"><span dir="auto">${esc(c)}</span>${n ? `<small>${n}</small>` : ''}</button>`).join('') + `</div>`);
}
document.addEventListener('click', e => {
  const c = e.target.closest('[data-bgc]'); if (!c) return;
  serFilters[fk()] = c.dataset.bgc; store.set('serFilters', serFilters); bView = null; renderBrowse(); $('#browse').scrollTop = 0;
  setTimeout(() => (document.querySelector('.bgchips .chip.on') || document.querySelector('#bBody .tile'))?.focus({preventScroll: true}), 30);
});
function renderBrowse0(){
  const {t, lib: libAll, prov, chs} = tabData(); if (!t) return;""")
rep("$('#bFilter').onclick = openFilter;",
    "$('#bFilter').onclick = openFilter;\n$('#bGrid').onclick = () => { bGrid = !bGrid; store.set('bGrid', bGrid); bView = null; renderBrowse(); $('#browse').scrollTop = 0; toast(bGrid ? '▦ التصنيفات كشبكة في أعلى الصفحة' : 'أُخفيت شبكة التصنيفات'); };")
rep(".navb[hidden]{display:none!important}", """.navb[hidden]{display:none!important}
.bgchips{display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:8px;padding:4px 16px 16px;min-width:0;max-width:100%}
.bgchips .chip{display:flex;justify-content:space-between;gap:6px;align-items:center;text-align:start;min-width:0;border:1px solid var(--line);background:var(--panel2);color:inherit;border-radius:999px;padding:7px 13px;font:600 13.5px var(--font);min-height:40px;cursor:pointer}
.bgchips .chip span{white-space:normal;overflow-wrap:anywhere;line-height:1.35}.bgchips .chip{border-radius:14px!important;height:auto;padding-block:9px}.bgchips .chip small{opacity:.6;font-weight:400;flex:none}.bgchips .chip.on{background:linear-gradient(120deg,#ff5c7a,#ffb04a);color:#1a0d12;border-color:transparent}
#bGrid.act{color:#ffb04a}""")
open(p, 'w', encoding='utf-8').write(s)
print('patched', p)
