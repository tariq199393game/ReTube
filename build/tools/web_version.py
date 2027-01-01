#!/usr/bin/env python3
"""Web splash (shown when the native splash is not there, e.g. in a browser): «الإصدار X» under the wordmark.
Run again with a new version to update it.
usage: python3 tools/web_version.py assets/index.html 10.7"""
import re, sys
p, ver = sys.argv[1], sys.argv[2]
s = open(p, encoding='utf-8').read()
CSS = ".sp-ver{font:500 clamp(13px,3.2vw,16px)/1 var(--font);color:#faf8fcb3;letter-spacing:.3px;margin-top:-6px;opacity:0;animation:spWord .6s ease 1.1s forwards}\n"
if '.sp-ver{' not in s:
    s = s.replace("@keyframes spIn{", CSS + "@keyframes spIn{", 1)
if 'class="sp-ver"' in s:
    s = re.sub(r'<div class="sp-ver">[^<]*</div>', f'<div class="sp-ver">الإصدار {ver}</div>', s)
else:
    a = '<div class="sp-word"><b>Re</b><span>Tube</span></div>\n'
    assert s.count(a) == 1
    s = s.replace(a, a + f'  <div class="sp-ver">الإصدار {ver}</div>\n')
if '<meta name="app-version"' in s:
    s = re.sub(r'<meta name="app-version" content="[^"]*">', f'<meta name="app-version" content="{ver}">', s)
else:
    s = s.replace('</head>', f'<meta name="app-version" content="{ver}">\n</head>', 1)
open(p, 'w', encoding='utf-8').write(s)
print('web splash version', ver)
