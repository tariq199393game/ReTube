#!/usr/bin/env python3
"""Third mode «إضافاتي»: what the user added from links / files (Drive, upload sites, own YouTube links, device files),
separate from «يوتيوب» (now ReTube's catalog only) and «IPTV». Own favourites / filters per mode.
Start-up: IPTV on «مسلسلات» when there are IPTV accounts, otherwise «يوتيوب» on «مسلسلات».
After adding something, the app shows «إضافاتي».
usage: python3 tools/mine_mode.py assets/index.html   (after tools/bgrid.py)"""
import sys
p = sys.argv[1]
s = open(p, encoding='utf-8').read()
if "appMode === 'mine'" in s: sys.exit('already patched')

def rep(a, b, count=1):
    global s
    n = s.count(a)
    if n != count: sys.exit(f'expected {count} match(es), found {n}: {a[:80]!r}')
    s = s.replace(a, b)

# start-up: IPTV (series) when there are accounts, else YouTube (series)
rep("let appMode = store.get('mode', 'yt'); if (appMode === 'iptv' && !sources.length) appMode = 'yt';",
    "let appMode = sources.length ? 'iptv' : 'yt';                  // every start: IPTV when there are accounts, otherwise YouTube")
rep("const startNav = store.get('nav','series'); syncTvNav(); setNav(appMode === 'iptv' ? (['tv', 'movies', 'series'].includes(startNav) ? startNav : 'tv') : (TABS[startNav] && startNav !== 'anim' || startNav === 'dl' ? startNav : 'series'));",
    "store.set('mode', appMode); syncTvNav(); setNav('series');     // both modes open on «مسلسلات»")
# tabs of «إضافاتي»: the four content tabs
rep("""  document.body.classList.toggle('m-iptv', iptv);""", """  document.body.classList.toggle('m-iptv', iptv); document.body.classList.toggle('m-mine', appMode === 'mine');""")
rep("""function setMode(m){
  if (m === 'iptv' && !sources.length){ openDlg(); return; }
  if (m === appMode){ setNav(m === 'iptv' ? 'tv' : 'series'); return; }""",
    """function setMode(m){
  if (m === 'iptv' && !sources.length){ openDlg(); return; }
  if (m === appMode){ setNav(m === 'iptv' ? 'tv' : 'series'); return; }
  if (m === 'mine'){ appMode = 'mine'; store.set('mode', 'mine'); bView = null; searching = false; syncTvNav(); setNav('series');
    const n = library.filter(x => !x.seed).length; toast(n ? 'إضافاتي — ما أضفته من روابطك وملفاتك (' + n + ')' : 'لم تضف شيئاً بعد — أضف من «لوحة الإضافة»'); return; }""")
rep("""  toast(m === 'iptv' ? 'وضع IPTV — محتوى حساباتك فقط' : 'وضع يوتيوب — محتوى ReTube');""",
    """  toast(m === 'iptv' ? 'وضع IPTV — محتوى حساباتك فقط' : 'وضع يوتيوب — كتالوج ReTube');""")
# content: YouTube = the catalog (seed), «إضافاتي» = what the user added
rep("lib: (appMode === 'iptv' ? [] : library).filter(x=>x.tab===nav)",
    "lib: (appMode === 'iptv' ? [] : library).filter(x=>x.tab===nav && (appMode === 'mine' ? !x.seed : !!x.seed))")
rep("const fk = () => (appMode === 'iptv' ? 'iptv:' : '') + nav;", "const fk = () => (appMode === 'iptv' ? 'iptv:' : appMode === 'mine' ? 'mine:' : '') + nav;")
rep("$('#bTitle').textContent = (appMode === 'iptv' ? 'IPTV · ' : '') + t.ar;", "$('#bTitle').textContent = (appMode === 'iptv' ? 'IPTV · ' : appMode === 'mine' ? 'إضافاتي · ' : '') + t.ar;")
rep("      const la = library.filter(x => x.tab === tab).map(x => ({...x, lib: true}));",
    "      const la = library.filter(x => x.tab === tab && (appMode === 'mine' ? !x.seed : !!x.seed)).map(x => ({...x, lib: true}));")
rep("""<h2>♥ ${appMode === 'iptv' ? 'مفضلة IPTV' : 'المفضلة'}</h2>""", """<h2>♥ ${appMode === 'iptv' ? 'مفضلة IPTV' : appMode === 'mine' ? 'مفضلة إضافاتي' : 'المفضلة'}</h2>""")
# the switch: three modes
rep("""      <button data-mode="yt" class="${appMode !== 'iptv' ? 'on' : ''}"><b>يوتيوب</b><small>محتوى ReTube</small></button>""",
    """      <button data-mode="yt" class="${appMode === 'yt' ? 'on' : ''}"><b>يوتيوب</b><small>كتالوج ReTube</small></button>
      <button data-mode="mine" class="${appMode === 'mine' ? 'on' : ''}"><b>إضافاتي</b><small>${(() => { const n = library.filter(x => !x.seed).length; return n ? n + ' عنصر' : 'روابطك وملفاتك'; })()}</small></button>""")
rep(".am-mode{display:grid;grid-template-columns:1fr 1fr;", ".am-mode{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));")
# after adding: show «إضافاتي»
rep("""function finishAdd(added, tab){""", """function finishAdd(added, tab){
  if (added && appMode !== 'mine'){ appMode = 'mine'; store.set('mode', 'mine'); bView = null; searching = false; syncTvNav(); }""")
open(p, 'w', encoding='utf-8').write(s)
print('patched', p)
