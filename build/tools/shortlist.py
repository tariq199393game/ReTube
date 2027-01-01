import json, re
F = json.load(open('/tmp/claude-0/s/376178886081/scratchpad/found.json'))
OFFICIAL = re.compile(r"Emarat TV|Qatar Television|تلفزيون قطر|AlrayyanTV|الريان|\bMBC|قناة العراقية|EchoroukTV|الشروق|LBCI|Dubai|دبي|^السعودية$|SBC|2MTV|Al Rabiaa|الرابعة|Al Nahar|النهار|ميثاق|METHAQ|EMPC|Egyptian Arts Group|EAG|Fadi Ghazi|فادي غازي|DiMA|Eagle Films|Black Iris|Alanood|العنود|SHAM MEDIA|شام ميديا|Synergy|Shamyana|شاميانا|IH Production|Assada|Leen Art|لين للإنتاج|DS Production|Hashtag|هاشتاج|Movie Night|Price of Passion|Mai Ezz|مي عز الدين|عبد العزيز المسلم|حسن البلام|Maspero|ماسبيرو|Sobky|السبكي|Rotana|روتانا|Arab Telemedia|المركز العربي|Sada El Balad|صدى البلد|CBC|ON Drama|ON E|Al Hayah|الحياة|Kuwait TV|تلفزيون الكويت|Oman TV|تلفزيون سلطنة عمان|Bahrain TV|Abu Dhabi|أبوظبي|Sharjah|الشارقة|Syria Drama|سوريا دراما|Golden Line|كلاكيت|Clacket|Sabah|الصباح|Cedars Art|Abbout|Arabica TV|Rotana Drama|Al Aoula|الأولى|Nessma|Tunisna|Watania|الوطنية|ENTV|Ajyal|أجيال|Al Kass|الكأس", re.I)
JUNK = re.compile(r"برومو|اعلان|إعلان|مشاهد|كواليس|اغنية|أغنية|اغاني|shorts|#short|مقاطع|best of|لقطات|ريلز|reels|تريلر|trailer|مقتطفات|ملخص|highlights|ستوري|status", re.I)
pick = [r for r in F if not r.get('dup') and OFFICIAL.search(r['owner'] or '') and not JUNK.search(r['title']) and r['n'] >= 6]
json.dump(pick, open('/tmp/claude-0/s/376178886081/scratchpad/pick.json','w'), ensure_ascii=False, indent=0)
from collections import Counter
print('candidates:', len(pick), Counter(r['tab'] for r in pick))
for tab in ['series','movies','plays','shows']:
    print('\n==', tab)
    for r in sorted([r for r in pick if r['tab']==tab], key=lambda r:-r['n']): print(f"  {r['n']:>4} | {r['title'][:60]} | {r['owner'][:30]} | {r['p']}")
