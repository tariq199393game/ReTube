import json, re, sys, subprocess
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, '/home/user/retube-src/tools'); import yt
S = '/tmp/claude-0/s/376178886081/scratchpad/'
STARS = ['فاتن حمامة','اسماعيل يس','عبد الحليم حافظ','شادية','فريد شوقي','رشدي اباظة','سعاد حسني','عادل امام','نور الشريف','محمود عبد العزيز','احمد زكي','فؤاد المهندس','نجيب الريحاني','ليلى مراد','هند رستم','عمر الشريف','محمود ياسين','نادية الجندي','يحيى الفخراني','احمد حلمي','محمد هنيدي','محمد سعد','كريم عبد العزيز','احمد السقا','ياسمين عبد العزيز','هاني رمزي']
FILM_Q = ['فيلم '+s+' كامل' for s in STARS] + ['فيلم كوميدي مصري كامل','فيلم عربي قديم ابيض واسود كامل','افلام الستينات كاملة','فيلم رومانسي مصري كامل','فيلم اكشن عربي كامل','فيلم سوري كامل','فيلم مغربي كامل','فيلم لبناني كامل','فيلم خليجي كامل','فيلم سعودي كامل','فيلم عراقي كامل','فيلم تونسي كامل','فيلم جزائري كامل','فيلم أطفال عربي كامل','روتانا سينما فيلم','روتانا كلاسيك فيلم','فيلم النادر كامل','فيلم ديني عربي كامل','فيلم تاريخي عربي كامل']
PLAY_Q = ['مسرحية '+s for s in ['عادل امام كاملة','محمد صبحي كاملة','سمير غانم كاملة','فؤاد المهندس كاملة','سعيد صالح كاملة','محمد نجم كاملة','محمد هنيدي كاملة','عبد الحسين عبد الرضا','سعاد عبدالله','طارق العلي','حياة الفهد','دريد لحام','ناصر القصبي','عبدالرحمن العقل','داود حسين','شويكار','نجيب الريحاني','اسماعيل يس','الفنانين المتحدين','كوميدية كاملة HD','خليجية كاملة','كويتية كاملة','مصرية قديمة كاملة','ماسبيرو كاملة','المسرح القومي','اطفال كاملة','سورية كاملة','لبنانية كاملة','مغربية كاملة','تونسية','عراقية كاملة','سعودية كاملة','اماراتية']]
OFF = re.compile(r'Rotana|روتانا|El Nasr Film|أفلام النصر|ماسبيرو|Maspero|Hashtag|هاشتاج|MBC|Shahid|شاهد|EMPC|Al Nahar|النهار|Egyptian Arts|EAG|Synergy|Sobky|السبكي|Movie Night|DiMA|Eagle Films|Shamyana|شاميانا|Golden Line|Arab Telemedia|المركز العربي|Film Clinic|New Century|نيو سينشري|Misr Cinema|Elsobky|العدل|Al Adl|مسرح مصر|Masrah Masr|فرقة المسرح العربي|Georges Khabbaz|Ahmed Helmy|دريد لحام|المصرية اللبنانية|Al Masreya Al Lobnaneya|ART أفلام|MelodyClassic|ميلودى كلاسيك|مبارك المانع|Mubarak Almanea|عبد العزيز المسلم|حسن البلام|طارق العلي|Tarek Al Ali|Kuwait TV|تلفزيون الكويت|Qatar|قطر|Alrayyan|الريان|Emarat|الإمارات|Dubai|دبي|Abu Dhabi|أبوظبي|السعودية|SBC|2M|Al Aoula|الأولى|Watania|الوطنية|ENTV|العراقية|LBCI|Syria Drama|سوريا دراما|Leen Art|Arabica|National Theatre|البيت الفني', re.I)
JUNK = re.compile(r'مسلسل|الحلقة|حلقة|مشاهد|مشهد|ملخص|كواليس|اغاني|أغاني|اغنية|أغنية|برومو|اعلان|إعلان|تريلر|trailer|قفشات|لقاء|حوار|برنامج|live|بث مباشر|تجميعة|افضل مقاطع|اجمل مقاطع|ساعة من|ساعات من|لمدة ساعة', re.I)
def mins(d): p = [int(x) for x in d.split(':')]; return sum(v * 60 ** i for i, v in enumerate(reversed(p))) / 60
seed = json.loads(subprocess.run(['node','-e',"global.window={};eval(require('fs').readFileSync('/home/user/retube-src/assets/seed.js','utf8'));console.log(JSON.stringify(window.QTV_SEED.items.map(r=>r[2])))"],capture_output=True,text=True).stdout)
have = set(seed)
jobs = [('movies', q) for q in FILM_Q] + [('plays', q) for q in PLAY_Q]
with ThreadPoolExecutor(6) as ex: res = list(ex.map(lambda j: (j, yt.search_videos(j[1], pages=2)), jobs))
found, other = {}, Counter()
for (tab, q), vs in res:
    for v in vs:
        if v['vid'] in have or JUNK.search(v['title']) or mins(v['dur']) < 60 or mins(v['dur']) > 300: continue
        t = 'plays' if re.search(r'مسرحي', v['title']) else 'movies' if re.search(r'فيلم|الفيلم', v['title']) else tab
        if not OFF.search(v['owner']):
            if v['verified']: other[v['owner']] += 1
            continue
        found.setdefault(v['vid'], {**v, 'tab': t})
json.dump([v for _, vs in res for v in vs], open(S+'fp_raw.json','w'), ensure_ascii=False)
json.dump(list(found.values()), open(S + 'fp_found.json', 'w'), ensure_ascii=False)
print('new official films/plays:', len(found), Counter(x['tab'] for x in found.values()))
print('by channel:', Counter(x['owner'] for x in found.values()).most_common(30))
print('verified channels NOT whitelisted (check):', other.most_common(30))
