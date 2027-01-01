#!/usr/bin/env python3
"""A colour per mode: YouTube red, IPTV green, «إضافاتي» blue — a badge with the mode's name by the tab title (and by
the logo on big screens), the active tab and a line along the top of the bottom bar, the mode buttons, the selected
category / filter chips.
usage: python3 tools/mode_colors.py assets/index.html   (after tools/mine_mode.py)"""
import sys
p = sys.argv[1]
s = open(p, encoding='utf-8').read()
if 'mode-badge' in s: sys.exit('already patched')

def rep(a, b, count=1):
    global s
    n = s.count(a)
    if n != count: sys.exit(f'expected {count} match(es), found {n}: {a[:80]!r}')
    s = s.replace(a, b)

# body class for every mode + the big-screen badge
rep("document.body.classList.toggle('m-iptv', iptv); document.body.classList.toggle('m-mine', appMode === 'mine');",
    "document.body.classList.toggle('m-iptv', iptv); document.body.classList.toggle('m-mine', appMode === 'mine'); document.body.classList.toggle('m-yt', appMode === 'yt');\n  { const bm = document.getElementById('bigMode'); if (bm) bm.textContent = MODE_NAME[appMode] || ''; }")
rep("function syncTvNav(){", "const MODE_NAME = {yt: 'يوتيوب', iptv: 'IPTV', mine: 'إضافاتي'};\nfunction syncTvNav(){")
rep('<header id="bigbar" dir="rtl">', '<header id="bigbar" dir="rtl"><span class="mode-badge" id="bigMode"></span>')
# the tab title: a coloured badge with the mode's name
rep("$('#bTitle').textContent = (appMode === 'iptv' ? 'IPTV · ' : appMode === 'mine' ? 'إضافاتي · ' : '') + t.ar;",
    "$('#bTitle').innerHTML = `<span class=\"mode-badge\">${MODE_NAME[appMode] || ''}</span>${esc(t.ar)}`;")
# colours
rep(".navb[hidden]{display:none!important}", """.navb[hidden]{display:none!important}
body{--mode:#ff3b3b}body.m-yt{--mode:#ff3b3b}body.m-iptv{--mode:#22c55e}body.m-mine{--mode:#3b82f6}
.mode-badge{display:inline-flex;align-items:center;gap:5px;background:var(--mode);color:#fff;font:800 12px/1 var(--font);padding:5px 9px;border-radius:999px;margin-inline-end:8px;vertical-align:middle;letter-spacing:.2px;box-shadow:0 0 0 1px #ffffff22}
.mode-badge:empty{display:none}
#bigbar .tb-brand{order:-1}#bigbar .mode-badge{order:0;margin-inline:10px 14px;font-size:13px}
.bottom .navb.on,#bigbar .navb.on{color:var(--mode)!important}
.bottom .navb.on svg{stroke:var(--mode)}
.bottom{box-shadow:inset 0 2px 0 var(--mode)}
.am-mode button[data-mode="yt"]{--c:#ff3b3b}.am-mode button[data-mode="iptv"]{--c:#22c55e}.am-mode button[data-mode="mine"]{--c:#3b82f6}
.am-mode button b::before{content:"";display:inline-block;width:8px;height:8px;border-radius:50%;background:var(--c);margin-inline-end:6px;vertical-align:middle}
.am-mode button.on{background:var(--c)!important;color:#fff!important}.am-mode button.on small{color:#ffffffcc!important}.am-mode button.on b::before{background:#fff}
.bgchips .chip.on,#fltDlg .chip.on{background:var(--mode)!important;color:#fff!important;border-color:transparent!important}""")
open(p, 'w', encoding='utf-8').write(s)
print('patched', p)
