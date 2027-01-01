"""Finds Arabic series / films / plays / programmes playlists on YouTube that the catalog does not have yet."""
import json, re, sys
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, '/home/user/retube-src/tools'); import yt
Q = {
 'series': ['مسلسل مصري كامل','مسلسل سوري كامل','مسلسل خليجي كامل','مسلسل كويتي كامل','مسلسل سعودي كامل','مسلسل اردني بدوي كامل','مسلسل لبناني كامل',
            'مسلسل عراقي كامل','مسلسل سوداني','مسلسل مغربي كامل','مسلسل تاريخي عربي كامل','مسلسل رمضان 2025 كامل','مسلسل رمضان 2024 كامل','مسلسل رمضان 2023 كامل',
            'مسلسلات ماسبيرو زمان','مسلسل كوميدي مصري كامل','مسلسل بوليسي مصري','مسلسل صعيدي كامل','مسلسل ديني تاريخي','مسلسل اماراتي كامل','مسلسل عماني','مسلسل بحريني','مسلسل قطري'],
 'movies': ['فيلم عربي كامل','افلام مصرية قديمة كاملة','افلام كوميدي مصري','فيلم سوري كامل','فيلم خليجي كامل','افلام ابيض واسود','افلام روتانا','افلام عربية جديدة كاملة','افلام اكشن مصرية','افلام سعودية'],
 'plays':  ['مسرحية كاملة','مسرحيات كويتية كاملة','مسرحيات مصرية كاملة','مسرحيات سورية','مسرحيات خليجية','مسرحية كوميدية كاملة','مسرحيات سعودية','مسرحيات اطفال'],
 'shows':  ['برنامج وثائقي عربي','برنامج طبخ عربي','برنامج مسابقات عربي','برنامج كوميدي عربي','برامج ماسبيرو زمان','برامج اطفال عربية','برنامج حواري','برنامج ديني','برنامج سفر عربي','برنامج علمي عربي'],
}
have = json.load(open('/tmp/claude-0/s/376178886081/scratchpad/have.json'))
nk = lambda t: re.sub(r'[^\w]+', '', re.sub(r'^(مسلسل|برنامج|مسرحية|فيلم)\s+', '', t.lower()).replace('أ','ا').replace('إ','ا').replace('آ','ا').replace('ة','ه').replace('ى','ي'))
known = {nk(s) for s in have['shows'] + have['grps'] if len(nk(s)) >= 4}
havepl = set(have['pl'])
jobs = [(tab, q) for tab, qs in Q.items() for q in qs]
found = {}
with ThreadPoolExecutor(6) as ex:
    for (tab, q), res in zip(jobs, ex.map(lambda j: yt.search_playlists(j[1]), jobs)):
        for r in res:
            if r['p'] in havepl or not r['p'].startswith('PL') or r['n'] < 6: continue
            k = nk(r['title'])
            if any(x and x in k for x in known if len(x) >= 5): r['dup'] = True
            r.setdefault('tab', tab); r.setdefault('q', q)
            found.setdefault(r['p'], r)
json.dump(list(found.values()), open('/tmp/claude-0/s/376178886081/scratchpad/found.json', 'w'), ensure_ascii=False, indent=0)
new = [r for r in found.values() if not r.get('dup')]
print('playlists found:', len(found), '| not in catalog:', len(new), '| from verified channels:', sum(r['verified'] for r in new))
from collections import Counter
print('verified channels:', Counter(r['owner'] for r in new if r['verified']).most_common(40))
