import json, re
S = '/tmp/claude-0/s/376178886081/scratchpad/'
F = json.load(open(S + 'final.json'))
C = [(r'العراقية|MBC IRAQ|الرابعة', 'عراقي'), (r'Emarat|الإمارات|Dubai|دبي|Abu Dhabi|أبوظبي', 'إماراتي'), (r'Qatar|قطر|Alrayyan|الريان', 'قطري'),
     (r'LBCI|Eagle Films|FG For Art|فادي غازي|Price of Passion', 'لبناني'), (r'2MTV|DiMA|الأولى', 'مغربي'), (r'Echorouk', 'جزائري'), (r'Ashorooq|الشروق الفضائ', 'سوداني'),
     (r'ميثاق|METHAQ|Black Iris|العنود|Alanood', 'أردني'), (r'Shamyana|شاميانا|SHAM MEDIA|شام ميديا|Leen Art|لين للإنتاج|Golden Line', 'سوري'),
     (r'المسلم|البلام|Assada|IH Production', 'كويتي'), (r'^السعودية$|SBC|MBC1|Shahid', 'سعودي'), (r'Watania|الوطنية', 'تونسي'),
     (r'ماسبيرو|Maspero|MBC مصر|MBC DRAMA|Nahar|النهار|Hashtag|هاشتاج|EMPC|Egyptian Arts|EAG|Synergy|السبكي|Sobky|Movie Night|DS Production|مي عز الدين|CBC|Rotana|روتانا|ذاكرة|الهيئة الوطنية', 'مصري')]
TAB = {'series': 'مسلسلات', 'movies': 'أفلام', 'plays': 'مسرحيات', 'shows': 'برامج'}
rows = []
for x in F:
    country = next((c for pat, c in C if re.search(pat, x['owner'])), 'أخرى')
    rows.append({'c': x['code'], 't': TAB[x['tab']], 'n': x['title'].strip(), 'o': x['owner'].replace('بواسطة', '').strip(), 'v': x['videos'], 'm': x['median_min'], 'k': country, 'p': x['p']})
json.dump(rows, open('/home/user/retube-src/review/rows.json', 'w'), ensure_ascii=False)
from collections import Counter
print(len(rows), Counter(r['k'] for r in rows))
