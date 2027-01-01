#!/usr/bin/env python3
"""Live channels as a grid, grouped by category: «▦ شبكة / ☰ قائمة» next to the channel search. The grid has a row of
category buttons (with counts) on top and logo cards under it; cards keep the list's class, so playing, ★ favourites and
the remote work as before. The choice is remembered; on big screens the grid column is wider.
usage: python3 tools/chgrid.py assets/index.html"""
import sys
p = sys.argv[1]
s = open(p, encoding='utf-8').read()
if 'chView' in s: sys.exit('already patched')

def rep(a, b, count=1):
    global s
    n = s.count(a)
    if n != count: sys.exit(f'expected {count} match(es), found {n}: {a[:80]!r}')
    s = s.replace(a, b)

rep('<div class="search"><input id="q" placeholder="ابحث في القنوات…"',
    '<div class="search"><button class="btn chvbtn" id="chViewBtn" aria-label="طريقة العرض">▦ شبكة</button><input id="q" placeholder="ابحث في القنوات…"')
rep("""  const curKey = channels[current]?.key;
  $('#chs').innerHTML = view.slice(0, 1500).map((c,i)=>`""",
    """  const curKey = channels[current]?.key;
  syncChView();
  if (chView === 'grid'){
    const counts = {}; channels.forEach(c => counts[c.group] = (counts[c.group] || 0) + 1);
    const chips = ltab === 'all' ? `<div class="chgroups" role="tablist">` + [['__all', 'كل القنوات', channels.length], ...Object.keys(counts).sort().map(g => [g, g, counts[g]])]
      .map(([v, l, n]) => `<button class="chip ${group === v ? 'on' : ''}" data-gg="${esc(v)}"><span dir="auto">${esc(l)}</span><small>${n}</small></button>`).join('') + `</div>` : '';
    $('#chs').innerHTML = chips + (view.length ? `<div class="chgrid">` + view.slice(0, 1500).map((c, i) => `
      <div class="ch chc ${c.key === curKey ? 'on' : ''}${dead.has(c.key) ? ' dead' : ''}" tabindex="0" data-i="${i}" role="option" title="${esc(c.name)}">
        <div class="logo" ${c.logo ? `style="background-image:url('${esc(c.logo)}')"` : ''}>${c.logo ? '' : esc(c.name.slice(0, 2))}</div>
        <b dir="auto">${esc(c.name)}</b>
        <button class="star ${favs.has(c.key) ? 'on' : ''}" data-star="${i}" title="مفضلة" tabindex="-1">★</button>
      </div>`).join('') + `</div>` : `<div class="meta" style="padding:20px">${ltab === 'fav' ? 'لا مفضلة بعد — اضغط ★ على القناة.' : ltab === 'recent' ? 'لم تشاهد شيئاً بعد.' : 'لا قنوات مطابقة.'}</div>`);
    return;
  }
  $('#chs').innerHTML = view.slice(0, 1500).map((c,i)=>`""")
rep("function render(){", """let chView = store.get('chView', 'list');
function syncChView(){
  const b = document.getElementById('chViewBtn'); if (b) b.textContent = chView === 'grid' ? '☰ قائمة' : '▦ شبكة';
  document.querySelector('#view-tv .app')?.classList.toggle('chgrid-on', chView === 'grid');
}
function render(){""")
rep("$('#chs').addEventListener('click', e=>{",
    """$('#chViewBtn').onclick = () => { chView = chView === 'grid' ? 'list' : 'grid'; store.set('chView', chView); render(); toast(chView === 'grid' ? '▦ عرض الشبكة حسب التصنيف' : '☰ عرض القائمة'); };
$('#chs').addEventListener('click', e => { const g = e.target.closest('[data-gg]'); if (!g) return; e.stopPropagation(); group = g.dataset.gg; renderGroups(); render();
  setTimeout(() => ($('#chs .chgroups .chip.on') || $('#chs .chc')).focus({preventScroll: true}), 30); }, true);
$('#chs').addEventListener('click', e=>{""")
rep(".navb[hidden]{display:none!important}", """.navb[hidden]{display:none!important}
.search{display:flex;gap:8px;align-items:center}.search input{flex:1;min-width:0}.chvbtn{flex:0 0 auto;white-space:nowrap}
.chgroups{display:flex;gap:6px;overflow-x:auto;padding:10px 12px;scrollbar-width:none;position:sticky;top:0;z-index:2;background:var(--bg,#0b0a10)}
.chgroups .chip{flex:none;display:inline-flex;gap:6px;align-items:center;border:1px solid var(--line);background:var(--panel2);color:inherit;border-radius:999px;padding:7px 12px;font:600 13px var(--font);min-height:38px;cursor:pointer}
.chgroups .chip small{opacity:.6;font-weight:400}.chgroups .chip.on{background:linear-gradient(120deg,#ff5c7a,#ffb04a);color:#1a0d12;border-color:transparent}
.chgroups .chip:focus-visible{outline:2px solid #fff;outline-offset:2px}
.chgrid{display:grid;grid-template-columns:repeat(auto-fill,minmax(112px,1fr));gap:10px;padding:4px 12px 16px}
.ch.chc{position:relative;display:flex;flex-direction:column;align-items:center;gap:8px;padding:12px 8px 10px;border:1px solid var(--line);border-radius:14px;background:var(--panel2);text-align:center}
.ch.chc .logo{width:64px;height:64px;border-radius:12px;background:#ffffff0f center/contain no-repeat;display:grid;place-items:center;font-weight:700;font-size:18px}
.ch.chc b{font-size:12.5px;line-height:1.35;max-height:2.7em;overflow:hidden;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical}
.ch.chc .star{position:absolute;top:4px;inset-inline-end:4px;font-size:13px}
.ch.chc.on{border-color:#ffb04a;box-shadow:0 0 0 1px #ffb04a}.ch.chc.dead{opacity:.55}
.ch.chc:focus,.ch.chc:focus-visible{outline:3px solid #fff;outline-offset:2px}
body.big .app.chgrid-on{grid-template-columns:220px minmax(0,1.5fr) minmax(0,1fr)}
#view-tv .app>*,#view-tv .list,#view-tv .chs,.chgroups{min-width:0;max-width:100%}""")
open(p, 'w', encoding='utf-8').write(s)
print('patched', p)
