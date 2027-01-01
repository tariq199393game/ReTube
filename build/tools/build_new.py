#!/usr/bin/env python3
"""Turns the reviewed YouTube playlists into catalog rows (same format as seed.js) and refresh sources,
with duplicates removed: videos already in the catalog, the same series twice, a series the catalog already has.
usage: python3 tools/build_new.py   (reads the review list, writes new_rows.json + report)"""
import json, re, subprocess, sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, '/home/user/retube-src/tools'); import yt

S = '/tmp/claude-0/s/376178886081/scratchpad/'
ROOT = '/home/user/retube-src/'
REV = json.load(open(ROOT + 'review/rows.json', encoding='utf-8'))
seed = json.loads(subprocess.run(['node', '-e', "global.window={};eval(require('fs').readFileSync('%sassets/seed.js','utf8'));console.log(JSON.stringify(window.QTV_SEED))" % ROOT], capture_output=True, text=True).stdout)
have_vids = {r[2] for r in seed['items']}

def nk(t):
    t = re.sub(r'^(?:مسلسل|المسلسل|برنامج|البرنامج|مسرحية)\s+', '', str(t or '').strip())
    t = t.lower().replace('أ', 'ا').replace('إ', 'ا').replace('آ', 'ا').replace('ة', 'ه').replace('ى', 'ي')
    return re.sub(r'[^\w]+', '', t)
have_shows = {nk(r[5]) for r in seed['items'] if len(r) > 5 and r[5]} | {nk(r[1]) for r in seed['items'] if r[0] in ('series', 'shows')}

ORD = {'الاولى': 1, 'الأولى': 1, 'الاول': 1, 'الأول': 1, 'الثانية': 2, 'الثاني': 2, 'الثالثة': 3, 'الثالث': 3, 'الرابعة': 4, 'الرابع': 4, 'الخامسة': 5, 'الخامس': 5,
       'السادسة': 6, 'السادس': 6, 'السابعة': 7, 'السابع': 7, 'الثامنة': 8, 'الثامن': 8, 'التاسعة': 9, 'التاسع': 9, 'العاشرة': 10, 'العاشر': 10}
UNITS = {'الحادية': 1, 'الحادي': 1, 'الثانية': 2, 'الثاني': 2, 'الثالثة': 3, 'الثالث': 3, 'الرابعة': 4, 'الرابع': 4, 'الخامسة': 5, 'الخامس': 5, 'السادسة': 6, 'السادس': 6,
         'السابعة': 7, 'السابع': 7, 'الثامنة': 8, 'الثامن': 8, 'التاسعة': 9, 'التاسع': 9}
TENS = {'عشر': 10, 'عشرة': 10, 'العشرون': 20, 'العشرين': 20, 'الثلاثون': 30, 'الثلاثين': 30, 'الأربعون': 40, 'الاربعون': 40, 'الخمسون': 50}
EPW = r'(?:الحلقة|الحلقه|حلقة|حلقه|episode|ep\.?|e)'
def ep_of(t):
    t = t.replace('ـ', '')
    m = re.search(EPW + r'\s*[:#\-–]?\s*0*(\d{1,4})(?!\d)', t, re.I)
    if m: return int(m.group(1))
    m = re.search(r'(?:الحلقة|الحلقه)\s+(\S+)(?:\s+(?:و\s*)?(\S+))?', t)
    if m:
        a, b = m.group(1), (m.group(2) or '').lstrip('و')
        if a in ORD and b not in TENS: return ORD[a] if a != 'العاشرة' or b != 'عشر' else 10
        if a in UNITS and b in TENS: return UNITS[a] + TENS[b]
        if a in ('العشرون', 'العشرين', 'الثلاثون', 'الثلاثين'): return TENS[a]
    return None

def season_of(title):
    m = re.search(r'(?:الجزء|الموسم|جـ|ج)\s*(?:ال)?(\d+|الأول|الاول|الثاني|الثالث|الرابع|الخامس)', title)
    if not m: return 1
    v = m.group(1); return int(v) if v.isdigit() else {'الأول': 1, 'الاول': 1, 'الثاني': 2, 'الثالث': 3, 'الرابع': 4, 'الخامس': 5}[v]

def clean_name(t):
    t = re.split(r'\s*[|׀]\s*|\s+-\s+|\s+ـ\s+', t)[0]
    t = re.sub(r'[״"“”«»()\[\]]', ' ', t)
    t = re.sub(r'\b(?:HD|FULL|Full|4K)\b|كامل[ةه]?|الحلقات|جميع|جودة عالية|حلقات|رمضان\s*\d{4}|\d{4}|الجزء\s*\S+|الموسم\s*\S+|جـ\s*\d+', ' ', t)
    t = re.sub(r'^(?:المسلسل|مسلسل)\s+(?:البدوي|اللبناني|السوري|المغربي|الكوميدي|النادر|البوليسي|السوداني|الجاسوسية)?\s*', '', t.strip())
    return re.sub(r'\s{2,}', ' ', t).strip(' -–:')

def name_from_videos(vids, fallback):
    """what the episode titles share before the episode number: the series' real name"""
    pre = Counter()
    for v in vids[:12]:
        m = re.split(EPW + r'\s*[:#\-–]?\s*(?:\d|ال)', v['title'], maxsplit=1, flags=re.I)
        p = clean_name(m[0]) if m and m[0] else ''
        p = re.sub(r'[A-Za-z][A-Za-z\s\-]+$', '', p).strip() if re.search(r'[\u0600-\u06ff]', p) else p
        if 2 <= len(p) <= 40: pre[p] += 1
    if pre:
        n, c = pre.most_common(1)[0]
        if c >= max(2, len(vids[:12]) // 2): return n
    return clean_name(fallback)

GENRE = {'مصري': 'مصري', 'سوري': 'سوري', 'سوداني': 'سوداني', 'كويتي': 'خليجي', 'قطري': 'خليجي', 'إماراتي': 'خليجي', 'سعودي': 'خليجي'}
SHOW_CAT = [(r'علي جمعة|هو الله|أسماء الله|القرآن', 'ديني'), (r'العلم والإيمان', 'علمي'), (r'كاني وماني|الزهور|الأطفال', 'أطفال'),
            (r'اديني عقلك|فكر ثواني|شد حيلك', 'مسابقات'), (r'فزلكة|فرفشة', 'كوميدي'), (r'كان زمان|كتاب عربي', 'تاريخي'), (r'القهاوي', 'تراث وسفر')]
FILM_GRP = {'M1': 'أفلام مصرية كلاسيكية', 'M2': 'أفلام مصرية كلاسيكية', 'M3': 'أفلام عربية مصرية', 'M4': 'مختارات'}

NAME_FIX = {'S1': 'بلحظة', 'S2': 'الحب الحقيقي', 'S5': '50 ألف', 'S6': 'مملكة يوسف المغربي', 'S8': 'عبدو وعبدو', 'S10': 'وين كنتي', 'S22': 'رجل الأقدار',
  'S25': 'جمان', 'S28': 'فلاشات', 'S32': 'سيد الناس', 'S33': 'فهد البطل', 'S34': 'صاحب البهجة', 'S39': 'خيط حرير', 'S41': 'أولاد الراعي', 'S49': 'يا ريت',
  'S50': 'سيف بن ذي يزن', 'S51': 'الأبرياء', 'S52': 'زينة', 'S53': 'مزاج الخير', 'S54': 'الشك', 'S55': 'خمسة ونص', 'S57': 'علاقة مشروعة', 'S58': 'تحت الوصاية',
  'S60': 'لا إله إلا الله', 'S63': 'وانت عامل ايه', 'S64': 'حرب الجواسيس', 'S79': 'عشاق رغم الطلاق', 'S80': 'كتيبة 101', 'S85': 'الجبل', 'S103': 'البراني',
  'S104': 'سكة الخطر', 'S105': 'العشرين', 'S109': 'جرحك يا ذيب', 'S117': 'أمود', 'S129': 'دكين', 'S132': 'المطاردة', 'S134': 'السراب', 'S135': 'الشيمة',
  'S136': 'الكنز', 'S139': 'حالة خاصة', 'S143': 'خط الرجعة', 'S145': 'ساكن ومسكون', 'S146': 'الرجل الغامض', 'S125': 'أذكى غبي في العالم', 'S87': 'رأفت الهجان',
  'B3': 'نور الدين', 'B10': 'شد حيلك', 'B11': 'كاني وماني', 'B18': 'فكر ثواني واكسب دقائق', 'B8': 'فزلكة عربية', 'X1': 'محارب', 'X2': 'القصير', 'X3': 'راعي الأولة', 'X4': 'العشرة', 'X5': 'إفراج', 'X6': 'لا إله إلا الله', 'X7': 'رأفت الهجان', 'X8': 'رأفت الهجان'}
def fetch(r): return r, yt.playlist(r['p'], max_pages=20)
with ThreadPoolExecutor(6) as ex: got = list(ex.map(fetch, REV))

rows, src, report, series_names = [], [], [], {}
for r, pl in got:
    vids = [v for v in pl['videos'] if v['vid'] not in have_vids]
    gone = len(pl['videos']) - len(vids)
    if len(vids) < 3: report.append(f"✗ {r['c']} {r['n']}: already in the catalog ({gone} of {len(pl['videos'])} videos)"); continue
    tab = {'مسلسلات': 'series', 'برامج': 'shows', 'أفلام': 'movies', 'مسرحيات': 'plays'}[r['t']]
    if tab in ('series', 'shows'):
        name = NAME_FIX.get(r['c']) or (name_from_videos(vids, r['n']) if tab == 'series' else clean_name(r['n']) or r['n'])
        k = nk(name)
        if k in have_shows: report.append(f"✗ {r['c']} {name}: the catalog already has this series"); continue
        se = season_of(r['n'])
        if (k, se) in series_names:
            o = series_names[(k, se)]
            report.append(f"✗ {r['c']} {name}: same as {o['code']} ({o['n']} vs {len(vids)} videos) — kept the longer one")
            if o['n'] >= len(vids): continue
            rows[:] = [x for x in rows if x[1] != o['grp']]; src[:] = [x for x in src if x['g'] != o['grp']]
        grp = name if se == 1 else f'{name} · الموسم {se}'
        cat = GENRE.get(r['k'], 'عربي') if tab == 'series' else next((c for pat, c in SHOW_CAT if re.search(pat, r['n'])), 'أخرى')
        used, nxt = set(), 1
        eps = [ep_of(v['title']) for v in vids]
        if sum(e is not None for e in eps) < len(eps) * 0.6: eps = [None] * len(eps)   # numbers unreliable: playlist order
        for v, e in zip(vids, eps):
            if e is None or e in used:
                while nxt in used: nxt += 1
                e = nxt
            used.add(e)
            rows.append([tab, grp, v['vid'], v['title'], v['dur'], name, se, e, '', '', cat, 0])
        src.append({'t': tab, 'g': grp, 'p': r['p'], 'mn': 8 if tab == 'series' else 5, 'mx': 300, 's': name, 'se': se, 'c': cat})
        series_names[(k, se)] = {'code': r['c'], 'n': len(vids), 'grp': grp}
        report.append(f"✓ {r['c']} {tab} «{name}»{' الموسم ' + str(se) if se > 1 else ''} — {len(vids)} حلقة · {cat}" + (f" (skipped {gone} already in the catalog)" if gone else ''))
    else:
        grp = FILM_GRP.get(r['c'], 'أفلام عربية مصرية') if tab == 'movies' else {'X9': 'مسرحيات خليجية ومصرية', 'P1': 'مسرحيات ماسبيرو'}.get(r['c'], 'مسرحيات مصرية كاملة')
        for v in vids: rows.append([tab, grp, v['vid'], v['title'], v['dur']])
        src.append({'t': tab, 'g': grp, 'p': r['p'], 'mn': 45 if tab == 'movies' else 25, 'mx': 300})
        report.append(f"✓ {r['c']} {tab} «{r['n']}» — {len(vids)} → {grp}")

seen = set(); rows = [x for x in rows if not ((x[0], x[2]) in seen or seen.add((x[0], x[2])))]   # one row per (tab, video)
json.dump({'rows': rows, 'src': src}, open(S + 'new_rows.json', 'w'), ensure_ascii=False)
open(S + 'new_report.txt', 'w').write('\n'.join(report))
print('new rows', len(rows), Counter(x[0] for x in rows), '| playlists kept', len(src), 'of', len(REV))
print('\n'.join(l for l in report if l.startswith('✗')))
