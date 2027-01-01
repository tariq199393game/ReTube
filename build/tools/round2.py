import json, re, sys
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, '/home/user/retube-src/tools'); import yt
exec(open('/home/user/retube-src/tools/shortlist.py').read().split("pick = ")[0])   # OFFICIAL / JUNK patterns
Q = {'plays': ['مسرحيات روتانا كلاسيك','مسرح مصر الموسم','مسرحيات تلفزيون الكويت','مسرحية خليجية كاملة HD','مسرحيات ماسبيرو','مسرحية عادل امام كاملة','مسرحيات عبد الحسين عبد الرضا','مسرحية سعودية كاملة','مسرحيات اماراتية','مسرحية قطرية','مسرح الريان','مسرحيات عراقية كاملة','مسرحيات سمير غانم','مسرحية محمد صبحي','مسرحيات رمضان مسرح'],
     'movies': ['افلام روتانا كلاسيك كاملة','روتانا سينما فيلم كامل','افلام ماسبيرو زمان','فيلم مصري قديم كامل HD','افلام اسماعيل ياسين كاملة','افلام سورية كاملة','فيلم سعودي كامل','افلام اماراتية','افلام مغربية كاملة','افلام تونسية','افلام جزائرية كاملة','فيلم كويتي','افلام هاشتاج كلاسيك','افلام عادل امام كاملة']}
have = json.load(open('/tmp/claude-0/s/376178886081/scratchpad/have.json')); havepl = set(have['pl'])
old = {r['p'] for r in json.load(open('/tmp/claude-0/s/376178886081/scratchpad/found.json'))}
jobs = [(t, q) for t, qs in Q.items() for q in qs]; out = []
with ThreadPoolExecutor(6) as ex:
    for (t, q), res in zip(jobs, ex.map(lambda j: yt.search_playlists(j[1]), jobs)):
        for r in res:
            if r['p'] in havepl or r['p'] in old or r['n'] < 3: continue
            if OFFICIAL.search(r['owner'] or '') and not JUNK.search(r['title']): r['tab'] = t; r['q'] = q; out.append(r)
uniq = {r['p']: r for r in out}.values()
json.dump(list(uniq), open('/tmp/claude-0/s/376178886081/scratchpad/round2.json','w'), ensure_ascii=False)
for r in sorted(uniq, key=lambda r:(r['tab'], -r['n'])): print(f"{r['tab']:6} {r['n']:>4} | {r['title'][:60]} | {r['owner'][:28]} | {r['p']}")
