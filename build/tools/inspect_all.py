import json, re, statistics, sys
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, '/home/user/retube-src/tools'); import yt
S = '/tmp/claude-0/s/376178886081/scratchpad/'
cands = {r['p']: r for r in json.load(open(S+'pick.json')) + json.load(open(S+'round2.json'))}.values()
EXTRA_JUNK = re.compile(r'أغاني|اغاني|قفشات|نهايات|تجميعات|سمرات|مهرجان|الشخصيات|دروس|لغة عربية|الأولى ثانوي|اسكتشات|أحلى ضحك|روائع النجوم|الحلقة (الأولى|الثانية|الرابعة)|مرحلة الصوت', re.I)
def secs(d): p = [int(x) for x in d.split(':')]; return sum(v * 60 ** i for i, v in enumerate(reversed(p)))
def look(r):
    if EXTRA_JUNK.search(r['title']): return None
    try: pl = yt.playlist(r['p'])
    except Exception: return None
    v = pl['videos']
    if len(v) < 6: return None
    med = statistics.median(secs(x['dur']) for x in v) / 60
    t = r['title']
    tab = 'series' if re.search(r'مسلسل|المسلسل', t) else 'plays' if re.search(r'مسرحي|مسرح', t) else 'shows' if re.search(r'برنامج|برامج', t) else r['tab']
    if med < 10: return None                                    # clips
    if tab in ('movies', 'plays') and med < 55:
        if tab == 'movies' and 18 <= med < 75: tab = 'series'   # a series filed under films
        else: return None
    return {**r, 'tab': tab, 'videos': len(v), 'median_min': round(med), 'first': v[0]['title'], 'vids': [x['vid'] for x in v]}
with ThreadPoolExecutor(6) as ex: out = [x for x in ex.map(look, cands) if x]
json.dump(out, open(S+'inspected.json','w'), ensure_ascii=False)
from collections import Counter
print('kept', len(out), 'of', len(list(cands)), Counter(x['tab'] for x in out))
