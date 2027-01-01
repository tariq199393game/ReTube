#!/usr/bin/env python3
"""Favourites and the filter in IPTV mode.
- favourites: IPTV films / series were saved (same keys as always: a film by its link, a series by its name) but
  nothing showed them — the «المفضلة» page and the favourites row only read the YouTube library. In IPTV mode they
  now read the accounts' catalog (and in YouTube mode only the library, as before).
- filter: in IPTV mode the categories are the playlist's groups (with counts), plus the same sorts and «لم أشاهده بعد»;
  results show as a grid (with «تنزيل الكل» for films). Choices are kept per mode.
usage: python3 tools/iptv_fav.py assets/index.html"""
import sys
p = sys.argv[1]
s = open(p, encoding='utf-8').read()
if "'iptv:' : '') + nav" in s: sys.exit('already patched')

def rep(a, b, count=1):
    global s
    n = s.count(a)
    if n != count: sys.exit(f'expected {count} match(es), found {n}: {a[:80]!r}')
    s = s.replace(a, b)

# ---- filter settings per mode: inside the filter block only
a0 = s.index("/* ---------- filter & sort (modal next to search; works with the remote) ---------- */")
a1 = s.index("$('#bFilter').onclick = openFilter;")
blk = s[a0:a1]
blk = blk.replace("fltOf(nav)", "fltOf(fk())").replace("serFilters[nav]", "serFilters[fk()]").replace("fltState[nav]", "fltState[fk()]")
blk = blk.replace("let fltState = store.get('flt', {});",
                  "let fltState = store.get('flt', {});\nconst fk = () => (appMode === 'iptv' ? 'iptv:' : '') + nav;          // filter choices are kept per mode")
# categories of IPTV mode: the playlist groups, biggest first
blk = blk.replace("function tabCats(){                                            // [name, count] of the current tab, in display order\n  const {lib: libAll} = tabData(); if (!libAll) return [];",
                  "function tabCats(){                                            // [name, count] of the current tab, in display order\n  if (appMode === 'iptv'){ const c = new Map(); for (const x of catalog[nav] || []) if (x.cat) c.set(x.cat, (c.get(x.cat) || 0) + 1); return [...c].sort((a, b) => b[1] - a[1]); }\n  const {lib: libAll} = tabData(); if (!libAll) return [];")
assert "appMode === 'iptv'){ const c = new Map()" in blk
s = s[:a0] + blk + s[a1:]

# ---- IPTV mode, filter active: a grid of the filtered / sorted catalog
rep("""  let h = `<div class="hero" id="hero"></div>`;
  let byCat = null, catList = [];""",
    """  if (appMode === 'iptv'){
    const f = fltOf(fk()), cat = serFilters[fk()] || 'الكل', has = cat !== 'الكل' && prov.some(x => x.cat === cat);
    if (has || f.sort !== 'def' || f.show !== 'all'){
      stopHero(); B.classList.add('grid');
      let list = has ? prov.filter(x => x.cat === cat) : prov;
      if (f.show === 'new') list = list.filter(x => !(x.url && watched.has(x.url)) && !(x.eps && x.eps.length && x.eps.every(e => watched.has(e.url))));
      if (f.sort === 'az') list = [...list].sort((a, b) => String(a.title || '').localeCompare(String(b.title || ''), 'ar'));
      else if (f.sort === 'big') list = [...list].sort((a, b) => ((b.eps || []).length - (a.eps || []).length) || durSecs(b.dur) - durSecs(a.dur));
      window.__dlGroup = list.filter(x => !x.eps && !x.x && canDownload(x));
      $('#bBody').innerHTML = `<div class="gridwrap"><div class="row-h"><h2 dir="auto">${esc(has ? cat : 'الكل')}</h2><span class="cnt">${list.length}</span>`
        + (window.__dlGroup.length > 1 ? `<button class="gbtn dl-grp" data-dlgrp="1">⬇ تنزيل الكل (${window.__dlGroup.length})</button>` : '')
        + `</div><div class="tgrid posters">${list.length ? list.slice(0, 1500).map(x => tile(x, {poster: true})).join('') : ''}</div>${list.length ? '' : '<div class="empty">لا توجد نتائج لهذه الفلاتر</div>'}</div>`;
      return;
    }
  }
  let h = `<div class="hero" id="hero"></div>`;
  let byCat = null, catList = [];""")

# ---- favourites row on the tab: IPTV favourites in IPTV mode
rep("""  { const mine = [...libSer.filter(sr => myList.includes('S:' + normKey(sr.title))), ...lib.filter(x => myList.includes('I:' + (x.id || x.vid || x.url)))]""",
    """  { const mine = [...libSer.filter(sr => myList.includes('S:' + normKey(sr.title))), ...lib.filter(x => myList.includes('I:' + (x.id || x.vid || x.url))), ...(appMode === 'iptv' ? prov.filter(x => inMyList(x)) : [])]""")

# ---- «المفضلة» page: the accounts' catalog in IPTV mode
rep("""    const la = library.filter(x => x.tab === tab).map(x => ({...x, lib: true}));
    const {series: ls, rest} = libSeries(la);
    const arr = [...ls.filter(sr => myList.includes('S:' + normKey(sr.title))), ...rest.filter(x => myList.includes('I:' + (x.id || x.vid || x.url)))]
      .sort((a, b) => myList.indexOf(myKey(a)) - myList.indexOf(myKey(b)));""",
    """    let arr;
    if (appMode === 'iptv') arr = (catalog[tab] || []).filter(x => inMyList(x)).sort((a, b) => myList.indexOf(myKey(a)) - myList.indexOf(myKey(b)));
    else {
      const la = library.filter(x => x.tab === tab).map(x => ({...x, lib: true}));
      const {series: ls, rest} = libSeries(la);
      arr = [...ls.filter(sr => myList.includes('S:' + normKey(sr.title))), ...rest.filter(x => myList.includes('I:' + (x.id || x.vid || x.url)))]
        .sort((a, b) => myList.indexOf(myKey(a)) - myList.indexOf(myKey(b)));
    }""")
rep("""<h2>♥ المفضلة</h2>""", """<h2>♥ ${appMode === 'iptv' ? 'مفضلة IPTV' : 'المفضلة'}</h2>""")
rep("""      : '<p class="ap-empty">قائمتك فارغة.""", """      : appMode === 'iptv' ? '<p class="ap-empty">لا توجد مفضلة في IPTV بعد. اضغط مطولاً على فيلم أو مسلسل من حساباتك، أو اضغط ♡ في صفحته. للقنوات المباشرة: نجمة ★ بجانب القناة في «مباشر».</p>'
      : '<p class="ap-empty">قائمتك فارغة.""")
open(p, 'w', encoding='utf-8').write(s)
print('patched', p)
