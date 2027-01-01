import json, re
S = '/tmp/claude-0/s/376178886081/scratchpad/'
X = json.load(open(S+'inspected.json'))
import subprocess
have_vids = set(json.loads(subprocess.run(['node','-e',"global.window={};eval(require('fs').readFileSync('/home/user/retube-src/assets/seed.js','utf8'));console.log(JSON.stringify(window.QTV_SEED.items.map(r=>r[2])))"],capture_output=True,text=True).stdout))
def core(t):
    t = re.sub(r'\(.*?\)|\[.*?\]|״|"|“|”|׀.*$|\|.*$|-.*$|ـ.*$|HD|FULL|Full|كامل[ةه]?|الحلقات|جودة عالية|رمضان \d{4}|\d{4}|المسلسل|مسلسل|البدوي|اللبناني|السوري|المغربي|الكوميدي|النادر|البوليسي|المغربي|الجزء\s*\S+|جـ\s*\d', ' ', t)
    return re.sub(r'\s+', ' ', t).strip().replace('أ','ا').replace('إ','ا').replace('ة','ه')
OFF_TV = re.compile(r'ماسبيرو|MBC|Emarat|الإمارات|Qatar|قطر|Alrayyan|الريان|العراقية|Echorouk|الشروق|LBCI|Dubai|دبي|السعودية|2MTV|الرابعة|Abu Dhabi|أبوظبي|CBC|Watania|Rotana|روتانا|Nahar|النهار')
keep, dropped_overlap, dropped_dup = {}, 0, 0
for x in X:
    ov = sum(v in have_vids for v in x['vids']) / len(x['vids'])
    if ov > 0.5: dropped_overlap += 1; continue
    k = x['tab'] + '|' + core(x['title'])
    old = keep.get(k)
    better = lambda a, b: (bool(OFF_TV.search(a['owner'])), a['videos']) > (bool(OFF_TV.search(b['owner'])), b['videos'])
    if old is None or better(x, old):
        if old: dropped_dup += 1
        keep[k] = x
    else: dropped_dup += 1
final = sorted(keep.values(), key=lambda x: (['series','movies','plays','shows'].index(x['tab']), -x['videos']))
for i, x in enumerate(final): x.pop('vids', None); x['code'] = {'series':'S','movies':'M','plays':'P','shows':'B'}[x['tab']] + str(1 + sum(1 for y in final[:i] if y['tab'] == x['tab']))
json.dump(final, open(S+'final.json','w'), ensure_ascii=False, indent=0)
from collections import Counter
print('final', len(final), Counter(x['tab'] for x in final), '| dropped: already in catalog', dropped_overlap, '| duplicates', dropped_dup)
for x in final:
    if x['tab'] != 'series': print(x['code'], x['videos'], x['median_min'], 'min |', x['title'][:55], '|', x['owner'][:25])
