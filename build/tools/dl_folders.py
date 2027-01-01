#!/usr/bin/env python3
"""Downloads in folders (native): dlStart keeps «/» in the file name and creates the folders before enqueueing.
usage: python3 tools/dl_folders.py <baksmali-out-dir>"""
import sys
p = sys.argv[1] + '/app/qanawat/tv/MainActivity$Bridge.smali'
s = open(p, encoding='utf-8').read()
a = '    const-string v2, "[\\\\\\\\/:*?\\"<>|]"'
if a not in s: sys.exit('already patched (or anchor changed)')
s = s.replace(a, '    const-string v2, "[\\\\\\\\:*?\\"<>|]"')
b = '''    invoke-virtual {p3, v2, v3}, Ljava/lang/String;->replaceAll(Ljava/lang/String;Ljava/lang/String;)Ljava/lang/String;

    move-result-object p3
'''
assert s.count(b) == 1
s = s.replace(b, b + '''
    invoke-virtual {p1, p2}, Lapp/qanawat/tv/MainActivity;->getExternalFilesDir(Ljava/lang/String;)Ljava/io/File;

    move-result-object v2

    if-eqz v2, :dl_nodir

    new-instance v3, Ljava/io/File;

    invoke-direct {v3, v2, p3}, Ljava/io/File;-><init>(Ljava/io/File;Ljava/lang/String;)V

    invoke-virtual {v3}, Ljava/io/File;->getParentFile()Ljava/io/File;

    move-result-object v3

    if-eqz v3, :dl_nodir

    invoke-virtual {v3}, Ljava/io/File;->mkdirs()Z

    :dl_nodir
''')
open(p, 'w', encoding='utf-8').write(s)
print('patched dlStart')
