import json, re, sys, time
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, '/home/user/retube-src/tools'); import yt
S = '/tmp/claude-0/s/376178886081/scratchpad/'; SEED = '/home/user/retube-src/assets/seed.js'
d = json.load(open(S + 'new_rows.json')); rows, src = d['rows'], d['src']
def pdate(vid):
    try:
        s = json.dumps(yt.call('next', {'videoId': vid}), ensure_ascii=False)
        m = re.search(r'"publishDate": \{"simpleText": "([^"]+)"', s) or re.search(r'"dateText": \{"simpleText": "([^"]+)"', s)
        txt = (m.group(1) if m else '').translate(str.maketrans('٠١٢٣٤٥٦٧٨٩', '0123456789'))
        m = re.search(r'(\d{1,2})\D{1,3}(\d{1,2})\D{1,3}(\d{4})', txt)
        if m: return int(m.group(3)) * 10000 + int(m.group(2)) * 100 + int(m.group(1))
        m = re.search(r'(\d{4})-(\d\d)-(\d\d)', s[s.find('publishDate'):][:200]) if 'publishDate' in s else None
        if m: return int(''.join(m.groups()))
        AR = {'يناير':1,'فبراير':2,'مارس':3,'أبريل':4,'ابريل':4,'مايو':5,'يونيو':6,'يوليو':7,'أغسطس':8,'اغسطس':8,'سبتمبر':9,'أكتوبر':10,'اكتوبر':10,'نوفمبر':11,'ديسمبر':12}
        m = re.search(r'(\d{1,2})\s*(\S+)\s*(\d{4})', txt.translate(str.maketrans('٠١٢٣٤٥٦٧٨٩', '0123456789')))
        if m and m.group(2) in AR: return int(m.group(3)) * 10000 + AR[m.group(2)] * 100 + int(m.group(1))
    except Exception: pass
    return None
shows = [r for r in rows if r[0] == 'shows']
with ThreadPoolExecutor(8) as ex: dates = list(ex.map(pdate, [r[2] for r in shows]))
print('dates found', sum(1 for x in dates if x), 'of', len(shows), 'sample', dates[:3])
now = int(time.time() * 1000)
for r in rows:
    while len(r) < 16: r.append(None)
    r[14] = now
for r, dt in zip(shows, dates): r[15] = dt
txt = open(SEED, encoding='utf-8').read()
head, body = txt.split('window.QTV_SEED = ', 1)
seed = json.loads(body.rstrip().rstrip(';'))
have = {(r[0], r[2]) for r in seed['items']}; havepl = {x['p'] for x in seed['src']}
add = [r for r in rows if (r[0], r[2]) not in have]
seed['items'] += add; seed['src'] += [x for x in src if x['p'] not in havepl]
seed['ver'] = int(time.strftime('%Y%m%d%H%M', time.gmtime()))
open(SEED, 'w', encoding='utf-8').write(head + 'window.QTV_SEED = ' + json.dumps(seed, ensure_ascii=False, separators=(',', ':')) + ';\n')
print('added', len(add), '| items now', len(seed['items']), '| src now', len(seed['src']), '| ver', seed['ver'])
