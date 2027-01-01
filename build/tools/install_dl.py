#!/usr/bin/env python3
"""In-app update (native): Bridge.installDl(downloadId) opens the Android installer on a finished DownloadManager file
(content:// URI + read grant). Needs REQUEST_INSTALL_PACKAGES in the manifest (added with apktool, see build/README.md).
usage: python3 tools/install_dl.py <baksmali-out-dir>"""
import sys
p = sys.argv[1] + '/app/qanawat/tv/MainActivity$Bridge.smali'
s = open(p, encoding='utf-8').read()
if 'installDl' in s: sys.exit('already patched')
M = '''.method public installDl(Ljava/lang/String;)Ljava/lang/String;
    .registers 7
    .annotation runtime Landroid/webkit/JavascriptInterface;
    .end annotation

    :try_start_inst
    iget-object v0, p0, Lapp/qanawat/tv/MainActivity$Bridge;->this$0:Lapp/qanawat/tv/MainActivity;
    const-string v1, "download"
    invoke-virtual {v0, v1}, Lapp/qanawat/tv/MainActivity;->getSystemService(Ljava/lang/String;)Ljava/lang/Object;
    move-result-object v1
    check-cast v1, Landroid/app/DownloadManager;
    invoke-static {p1}, Ljava/lang/Long;->parseLong(Ljava/lang/String;)J
    move-result-wide v2
    invoke-virtual {v1, v2, v3}, Landroid/app/DownloadManager;->getUriForDownloadedFile(J)Landroid/net/Uri;
    move-result-object v1
    if-nez v1, :inst_have_uri
    const-string v0, "no-file"
    return-object v0
    :inst_have_uri
    new-instance v2, Landroid/content/Intent;
    const-string v3, "android.intent.action.VIEW"
    invoke-direct {v2, v3}, Landroid/content/Intent;-><init>(Ljava/lang/String;)V
    const-string v3, "application/vnd.android.package-archive"
    invoke-virtual {v2, v1, v3}, Landroid/content/Intent;->setDataAndType(Landroid/net/Uri;Ljava/lang/String;)Landroid/content/Intent;
    const v3, 0x10000001
    invoke-virtual {v2, v3}, Landroid/content/Intent;->addFlags(I)Landroid/content/Intent;
    invoke-virtual {v0, v2}, Lapp/qanawat/tv/MainActivity;->startActivity(Landroid/content/Intent;)V
    const-string v0, "ok"
    return-object v0
    :try_end_inst
    .catch Ljava/lang/Throwable; {:try_start_inst .. :try_end_inst} :catch_inst
    :catch_inst
    move-exception v0
    invoke-virtual {v0}, Ljava/lang/Throwable;->toString()Ljava/lang/String;
    move-result-object v0
    return-object v0
.end method

'''
i = s.index('.method public isMetered()Z')
open(p, 'w', encoding='utf-8').write(s[:i] + M + s[i:])
print('added installDl')
