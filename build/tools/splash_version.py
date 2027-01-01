#!/usr/bin/env python3
"""Native splash: draw «الإصدار <versionName>» under the ReTube wordmark (fades in with it).
Edits baksmali output of classes.dex in place.
usage: python3 tools/splash_version.py <baksmali-out-dir>"""
import sys
p = sys.argv[1] + '/app/qanawat/tv/SplashView.smali'
s = open(p, encoding='utf-8').read()
if '->verText' in s: sys.exit('already patched')

FIELDS = '''.field private ver:Landroid/graphics/Paint;

.field private verText:Ljava/lang/String;

'''
first_field = s.index('.field ')
s = s[:first_field] + FIELDS + s[first_field:]

# inside onDraw, right after "Tube" is drawn (v0 = this, v1 = canvas, v13 = baseline y of the wordmark; v2..v6 free)
anchor = '''    invoke-virtual {v1, v6, v14, v13, v2}, Landroid/graphics/Canvas;->drawText(Ljava/lang/String;FFLandroid/graphics/Paint;)V

    :cond_1b6
    return-void'''
assert s.count(anchor) == 1, 'onDraw anchor not found'
CODE = '''    invoke-virtual {v1, v6, v14, v13, v2}, Landroid/graphics/Canvas;->drawText(Ljava/lang/String;FFLandroid/graphics/Paint;)V

    :try_ver_draw_start
    iget-object v2, v0, Lapp/qanawat/tv/SplashView;->ver:Landroid/graphics/Paint;

    if-nez v2, :ver_ready

    new-instance v2, Landroid/graphics/Paint;

    const/4 v3, 0x1

    invoke-direct {v2, v3}, Landroid/graphics/Paint;-><init>(I)V

    const v3, -0x4c050704

    invoke-virtual {v2, v3}, Landroid/graphics/Paint;->setColor(I)V

    sget-object v3, Landroid/graphics/Paint$Align;->CENTER:Landroid/graphics/Paint$Align;

    invoke-virtual {v2, v3}, Landroid/graphics/Paint;->setTextAlign(Landroid/graphics/Paint$Align;)V

    iget v3, v0, Lapp/qanawat/tv/SplashView;->dp:F

    const/high16 v4, 0x41600000    # 14.0f

    mul-float/2addr v3, v4

    invoke-virtual {v2, v3}, Landroid/graphics/Paint;->setTextSize(F)V

    iput-object v2, v0, Lapp/qanawat/tv/SplashView;->ver:Landroid/graphics/Paint;

    const-string v3, ""

    :try_ver_name_start
    invoke-virtual {v0}, Lapp/qanawat/tv/SplashView;->getContext()Landroid/content/Context;

    move-result-object v4

    invoke-virtual {v4}, Landroid/content/Context;->getPackageManager()Landroid/content/pm/PackageManager;

    move-result-object v5

    invoke-virtual {v4}, Landroid/content/Context;->getPackageName()Ljava/lang/String;

    move-result-object v4

    const/4 v6, 0x0

    invoke-virtual {v5, v4, v6}, Landroid/content/pm/PackageManager;->getPackageInfo(Ljava/lang/String;I)Landroid/content/pm/PackageInfo;

    move-result-object v4

    iget-object v3, v4, Landroid/content/pm/PackageInfo;->versionName:Ljava/lang/String;
    :try_ver_name_end
    .catch Ljava/lang/Throwable; {:try_ver_name_start .. :try_ver_name_end} :catch_ver_name

    :ver_name_ok
    new-instance v4, Ljava/lang/StringBuilder;

    invoke-direct {v4}, Ljava/lang/StringBuilder;-><init>()V

    const-string v5, "\\u0627\\u0644\\u0625\\u0635\\u062f\\u0627\\u0631 "

    invoke-virtual {v4, v5}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    invoke-virtual {v4, v3}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    invoke-virtual {v4}, Ljava/lang/StringBuilder;->toString()Ljava/lang/String;

    move-result-object v3

    iput-object v3, v0, Lapp/qanawat/tv/SplashView;->verText:Ljava/lang/String;

    :ver_ready
    iget-object v3, v0, Lapp/qanawat/tv/SplashView;->re:Landroid/graphics/Paint;

    invoke-virtual {v3}, Landroid/graphics/Paint;->getAlpha()I

    move-result v3

    invoke-virtual {v2, v3}, Landroid/graphics/Paint;->setAlpha(I)V

    iget-object v3, v0, Lapp/qanawat/tv/SplashView;->verText:Ljava/lang/String;

    invoke-virtual {v0}, Lapp/qanawat/tv/SplashView;->getWidth()I

    move-result v4

    int-to-float v4, v4

    const/high16 v5, 0x40000000    # 2.0f

    div-float/2addr v4, v5

    iget v5, v0, Lapp/qanawat/tv/SplashView;->dp:F

    const/high16 v6, 0x42000000    # 32.0f

    mul-float/2addr v5, v6

    add-float/2addr v5, v13

    invoke-virtual {v1, v3, v4, v5, v2}, Landroid/graphics/Canvas;->drawText(Ljava/lang/String;FFLandroid/graphics/Paint;)V
    :try_ver_draw_end
    .catch Ljava/lang/Throwable; {:try_ver_draw_start .. :try_ver_draw_end} :cond_1b6

    :cond_1b6
    return-void

    :catch_ver_name
    const-string v3, ""

    goto :ver_name_ok'''
s = s.replace(anchor, CODE)
open(p, 'w', encoding='utf-8').write(s)
print('patched', p)
