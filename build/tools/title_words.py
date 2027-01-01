#!/usr/bin/env python3
"""Card titles: «فيلم / كامل / حصري / مسرحية…» are removed only as whole words — they used to be cut out of other words
(«فيلمي» → «ي», «كاملين» → «ين»). No look-behind in the regex (old TV WebViews would fail to parse the page): the
character before the word is captured and put back.
usage: python3 tools/title_words.py assets/index.html"""
import sys
p = sys.argv[1]
s = open(p, encoding='utf-8').read()
if "(^|[^\\u0600-\\u06FF])(?:حصرياً" in s: sys.exit('already patched')

def rep(a, b, count=1):
    global s
    n = s.count(a)
    if n != count: sys.exit(f'expected {count} match(es), found {n}: {a[:80]!r}')
    s = s.replace(a, b)

rep("|حصرياً|حصريا|حصري|الفيلم|فيلم|المسرحية|مسرحية|مسرحيه|كاملة|كامله|كامل|بجودة عالية|",
    "|(^|[^\\u0600-\\u06FF])(?:حصرياً|حصريا|حصري|الفيلم|فيلم|المسرحية|مسرحية|مسرحيه|الكاملة|الكامله|الكامل|كاملاً|كاملا|كاملة|كامله|كامل)(?![\\u0600-\\u06FF])|بجودة عالية|")
rep("p.replace(JUNK,'').trim().length > 1", "p.replace(JUNK,'$1').trim().length > 1")
rep(".replace(/[#_]+/g,' ').replace(JUNK,' ')", ".replace(/[#_]+/g,' ').replace(JUNK,'$1 ')")
rep(""".replace(/(?:ال)?(?:فيلم|افلام|أفلام|مسرحية|مسرحيه)\\s+(?:ال)?(?:عربي|مصري|كوميدي|كوميدى|كوميدية|كوميديه|اجنبي|أجنبي|خليجي|كويتي|كويتية|النادر|القديم|الرومانسي|الدرامي|الاكشن|الأكشن)(?=\\s|$|[.|])/g,' ')""",
    """.replace(/(^|[^\\u0600-\\u06FF])(?:ال)?(?:فيلم|افلام|أفلام|مسرحية|مسرحيه)\\s+(?:ال)?(?:عربي|مصري|كوميدي|كوميدى|كوميدية|كوميديه|اجنبي|أجنبي|خليجي|كويتي|كويتية|النادر|القديم|الرومانسي|الدرامي|الاكشن|الأكشن)(?=\\s|$|[.|])/g,'$1 ')""")
open(p, 'w', encoding='utf-8').write(s)
print('patched', p)
