#!/usr/bin/env python3
"""Grabit player in ReTube (native side, baksmali output of classes.dex):
- the code that opens VLC opens app.retube.gp.GPlayerActivity instead when GPlayerActivity.use is set
- bridge: setPlayer("grabit"|"vlc"), setQueue(json) (the season), gpResult() (index / pos / watched / fallback)
The player itself is classes2.dex (built from /home/user/gp/src with kotlinc + R8).
usage: python3 tools/gplayer_native.py <baksmali-out-dir>"""
import sys
d = sys.argv[1] + '/app/qanawat/tv/'
p = d + 'MainActivity$Bridge.smali'
s = open(p, encoding='utf-8').read()
if 'setPlayer(' in s: sys.exit('already patched')

head = '.method synthetic lambda$playVlc$19$app-qanawat-tv-MainActivity$Bridge(Ljava/lang/String;Ljava/lang/String;Ljava/lang/String;Ljava/lang/String;Ljava/lang/String;)V\n    .registers 9\n'
assert s.count(head) == 1, 'playVlc lambda'
s = s.replace(head, head.replace('.registers 9', '.registers 10'))
i = s.index(head.replace('.registers 9', '.registers 10'))
a = '    const-class v2, Lapp/qanawat/tv/PlayerActivity;\n'
j = s.index(a, i)
s = s[:j] + '''    const-class v2, Lapp/qanawat/tv/PlayerActivity;

    sget-boolean v3, Lapp/retube/gp/GPlayerActivity;->use:Z

    if-eqz v3, :gp_vlc

    const-class v2, Lapp/retube/gp/GPlayerActivity;

    :gp_vlc
''' + s[j + len(a):]

M = '''.method public setPlayer(Ljava/lang/String;)V
    .registers 3
    .annotation runtime Landroid/webkit/JavascriptInterface;
    .end annotation

    const-string v0, "grabit"

    invoke-virtual {v0, p1}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z

    move-result v0

    sput-boolean v0, Lapp/retube/gp/GPlayerActivity;->use:Z

    return-void
.end method

.method public setQueue(Ljava/lang/String;)V
    .registers 2
    .annotation runtime Landroid/webkit/JavascriptInterface;
    .end annotation

    sput-object p1, Lapp/retube/gp/GPlayerActivity;->queue:Ljava/lang/String;

    return-void
.end method

.method public gpResult()Ljava/lang/String;
    .registers 2
    .annotation runtime Landroid/webkit/JavascriptInterface;
    .end annotation

    sget-object v0, Lapp/retube/gp/GPlayerActivity;->result:Ljava/lang/String;

    if-nez v0, :gp_have

    const-string v0, ""

    :gp_have
    return-object v0
.end method

'''
k = s.index('.method public isMetered()Z')
s = s[:k] + M + s[k:]
open(p, 'w', encoding='utf-8').write(s)
print('patched Bridge')
