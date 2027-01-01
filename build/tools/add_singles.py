import json, re, time
S = '/tmp/claude-0/s/376178886081/scratchpad/'; SEED = '/home/user/retube-src/assets/seed.js'
F = json.load(open(S + 'fp_final.json'))
CLASSIC_CH = re.compile(r'El Nasr|ART أفلام|MelodyClassic|Al Masreya|ماسبيرو|Hashtag Classic|هاشتاج كلاسيك|Rotana Classic|Movie Night')
MODERN = re.compile(r'20[0-2]\d|غادة عادل|أحمد عز|احمد عز|محمد رمضان|العوضي|هنيدي|حلمي|حلمى|محمد سعد|هاني رمزي|هانى رمزى|ياسمين|كريم عبد العزيز|السقا|تامر حسني|يسرا|منى زكي|مصطفى قمر|ممدوح|علي ربيع|الليثي')
EMO = re.compile('[\U0001F000-\U0001FAFF\u2600-\u27BF\uFE0F\u200d]')
def grp(x):
    o, t = x['owner'], x['title']
    if x['tab'] == 'movies':
        if re.search(r'DiMA|Watania|Aoula', o): return 'أفلام مغاربية'
        if re.search(r'Eagle Films', o): return 'أفلام لبنانية'
        return 'أفلام مصرية كلاسيكية' if CLASSIC_CH.search(o) and not MODERN.search(t) else 'أفلام عربية مصرية'
    if 'دريد لحام' in o: return 'مسرحيات دريد لحام'
    if 'Georges Khabbaz' in o: return 'مسرحيات لبنانية'
    if re.search(r'DiMA|Watania|Aoula', o): return 'مسرحيات مغاربية'
    if re.search(r'فرقة المسرح العربي|البلام|Mubarak|المانع', o): return 'مسرحيات خليجية ومصرية'
    if 'ماسبيرو' in o: return 'مسرحيات ماسبيرو'
    return 'مسرحيات مصرية كاملة'
txt = open(SEED, encoding='utf-8').read(); head, body = txt.split('window.QTV_SEED = ', 1)
seed = json.loads(body.rstrip().rstrip(';'))
have = {(r[0], r[2]) for r in seed['items']}; now = int(time.time() * 1000); add = []
for x in F:
    if (x['tab'], x['vid']) in have: continue
    title = re.sub(r'\s{2,}', ' ', EMO.sub('', x['title'])).strip()
    r = [x['tab'], grp(x), x['vid'], title, x['dur']] + [None] * 11; r[14] = now; add.append(r)
seed['items'] += add
R = seed['rules']
def ins(tab, before_c, rules):
    i = next(i for i, r in enumerate(R[tab]) if r['c'] == before_c)
    for r in reversed(rules):
        if r not in R[tab]: R[tab].insert(i, r)
ins('movies', 'أفلام هندية', [{'c': 'أفلام مغاربية', 'g': ['أفلام مغاربية']}, {'c': 'أفلام لبنانية', 'g': ['أفلام لبنانية']}])
last = R['plays'][-1]['c']
ins('plays', last, [{'c': 'مسرحيات لبنانية', 'g': ['مسرحيات لبنانية']}, {'c': 'مسرحيات مغاربية', 'g': ['مسرحيات مغاربية']}])
seed['ver'] = int(time.strftime('%Y%m%d%H%M', time.gmtime()))
open(SEED, 'w', encoding='utf-8').write(head + 'window.QTV_SEED = ' + json.dumps(seed, ensure_ascii=False, separators=(',', ':')) + ';\n')
from collections import Counter
print('added', len(add), Counter((r[0], r[1]) for r in add)); print('items', len(seed['items']), 'ver', seed['ver'])
print('plays rows order:', [r['c'] for r in R['plays']][-4:])
