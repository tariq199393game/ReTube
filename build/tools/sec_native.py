#!/usr/bin/env python3
"""Security fixes (native):
1) catalogUpdate only downloads from the ReTube repository on GitHub (any frame in the WebView can reach the bridge:
   before, any address could replace seed.js, which the page runs at every start); no "..", "%" or "\\" in the address
2) saveBackup: the public copy (Download/ReTube) can differ from the private one — setPubBackup(text) gives it
   (encrypted, or without IPTV passwords); the private copy inside the app stays complete
usage: python3 tools/sec_native.py <baksmali-out-dir>   (after tools/gplayer_native.py)"""
import sys
p = sys.argv[1] + '/app/qanawat/tv/MainActivity$Bridge.smali'
s = open(p, encoding='utf-8').read()
if 'untrusted catalog source' in s: sys.exit('already patched')
B = 'Lapp/qanawat/tv/MainActivity$Bridge;'

def rep(a, b):
    global s
    n = s.count(a)
    if n != 1: sys.exit(f'expected 1 match, found {n}: {a[:90]!r}')
    s = s.replace(a, b)

# 1) catalog source
head = '''.method synthetic lambda$catalogUpdate$0$app-qanawat-tv-MainActivity$Bridge(Ljava/lang/String;)Ljava/lang/String;
    .registers 12
    .annotation system Ldalvik/annotation/Throws;
        value = {
            Ljava/lang/Exception;
        }
    .end annotation
'''
chk = '''
    const-string v0, "https://raw.githubusercontent.com/tariq199393game/ReTube/"
    invoke-virtual {p1, v0}, Ljava/lang/String;->startsWith(Ljava/lang/String;)Z
    move-result v0
    if-eqz v0, :cu_bad
    const-string v0, ".."
    invoke-virtual {p1, v0}, Ljava/lang/String;->contains(Ljava/lang/CharSequence;)Z
    move-result v0
    if-nez v0, :cu_bad
    const-string v0, "%"
    invoke-virtual {p1, v0}, Ljava/lang/String;->contains(Ljava/lang/CharSequence;)Z
    move-result v0
    if-nez v0, :cu_bad
    const-string v0, "\\\\"
    invoke-virtual {p1, v0}, Ljava/lang/String;->contains(Ljava/lang/CharSequence;)Z
    move-result v0
    if-eqz v0, :cu_ok
    :cu_bad
    new-instance p1, Ljava/io/IOException;
    const-string v0, "untrusted catalog source"
    invoke-direct {p1, v0}, Ljava/io/IOException;-><init>(Ljava/lang/String;)V
    throw p1
    :cu_ok
'''
rep(head, head + chk)

# 2) public backup text
rep('''    :try_start_51
    iget-object v0, p0, Lapp/qanawat/tv/MainActivity$Bridge;->this$0:Lapp/qanawat/tv/MainActivity;

    invoke-virtual {v0, p1}, Lapp/qanawat/tv/MainActivity;->writePublic([B)Ljava/lang/String;''',
'''    :try_start_51
    sget-object v0, %(B)s->pubBk:Ljava/lang/String;
    if-eqz v0, :pb_same
    const-string v1, "UTF-8"
    invoke-virtual {v0, v1}, Ljava/lang/String;->getBytes(Ljava/lang/String;)[B
    move-result-object p1
    :pb_same
    iget-object v0, p0, Lapp/qanawat/tv/MainActivity$Bridge;->this$0:Lapp/qanawat/tv/MainActivity;

    invoke-virtual {v0, p1}, Lapp/qanawat/tv/MainActivity;->writePublic([B)Ljava/lang/String;''' % {'B': B})
i = s.index('.method public saveBackup(')
s = s[:i] + '''.method public setPubBackup(Ljava/lang/String;)V
    .registers 2
    .annotation runtime Landroid/webkit/JavascriptInterface;
    .end annotation
    sput-object p1, %(B)s->pubBk:Ljava/lang/String;
    return-void
.end method

''' % {'B': B} + s[i:]
j = s.index('\n# direct methods') if '\n# direct methods' in s else s.index('\n.method')
s = s[:j] + '\n.field public static pubBk:Ljava/lang/String;\n' + s[j:]
open(p, 'w', encoding='utf-8').write(s)
print('patched catalogUpdate + saveBackup')
