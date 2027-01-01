#!/usr/bin/env python3
"""Preferred audio language for VLC (native, baksmali output):
- PlayerActivity.alang (static): when set, LibVLC starts with --audio-language=<codes> (VLC picks that track if the file has it)
- Bridge.setAudioLang(String): the page sets it before each play (a series' chosen language, or "" for none)
usage: python3 tools/vlc_alang.py <baksmali-out-dir>"""
import sys
d = sys.argv[1] + '/app/qanawat/tv/'
pa = open(d + 'PlayerActivity.smali', encoding='utf-8').read()
if '->alang:' in pa: sys.exit('already patched')
i = pa.index('.field ')
pa = pa[:i] + '.field public static alang:Ljava/lang/String;\n\n' + pa[i:]
a = '''    const-string v1, "--no-stats"

    invoke-virtual {p1, v1}, Ljava/util/ArrayList;->add(Ljava/lang/Object;)Z
'''
assert pa.count(a) == 1, 'no-stats anchor'
pa = pa.replace(a, a + '''
    sget-object v1, Lapp/qanawat/tv/PlayerActivity;->alang:Ljava/lang/String;

    if-eqz v1, :alang_skip

    invoke-virtual {v1}, Ljava/lang/String;->isEmpty()Z

    move-result v3

    if-nez v3, :alang_skip

    new-instance v3, Ljava/lang/StringBuilder;

    const-string v1, "--audio-language="

    invoke-direct {v3, v1}, Ljava/lang/StringBuilder;-><init>(Ljava/lang/String;)V

    sget-object v1, Lapp/qanawat/tv/PlayerActivity;->alang:Ljava/lang/String;

    invoke-virtual {v3, v1}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    invoke-virtual {v3}, Ljava/lang/StringBuilder;->toString()Ljava/lang/String;

    move-result-object v1

    invoke-virtual {p1, v1}, Ljava/util/ArrayList;->add(Ljava/lang/Object;)Z

    :alang_skip
''')
open(d + 'PlayerActivity.smali', 'w', encoding='utf-8').write(pa)

br = open(d + 'MainActivity$Bridge.smali', encoding='utf-8').read()
j = br.index('.method public isMetered()Z')
br = br[:j] + '''.method public setAudioLang(Ljava/lang/String;)V
    .registers 2
    .annotation runtime Landroid/webkit/JavascriptInterface;
    .end annotation

    sput-object p1, Lapp/qanawat/tv/PlayerActivity;->alang:Ljava/lang/String;

    return-void
.end method

''' + br[j:]
open(d + 'MainActivity$Bridge.smali', 'w', encoding='utf-8').write(br)
print('patched PlayerActivity + Bridge')
