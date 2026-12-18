"""Weekly re-read of ibilik.com location pages for the room-rental sites (Python port of ibv2.js).

Keeps the site structure stable: it re-reads the same areas and cities that src/v2_rooms_latest.json
already holds (no areas added or dropped), updates counts, prices, features and the 24 latest rooms,
saves a dated copy plus a weekly snapshot, and writes src/scrape_report.json.
If a page cannot be read, the previous figures for it are kept and the report says so.
Exit code 2 when more than a third of the pages failed (the workflow then skips deploying)."""
import json, os, re, sys, time, datetime as dt
import requests
from bs4 import BeautifulSoup

ROOT = os.path.dirname(os.path.abspath(__file__))
SRC = f'{ROOT}/src'
BASE = 'https://www.ibilik.com'
B = '/locations/malaysia/'
UA = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36 iBilikGroupRoomSites/1.0',
      'Accept-Language': 'en-MY,en;q=0.9,ms;q=0.8'}
RE = re.compile(r'/room-rentals/([0-9a-f-]{36}/[^/?#]+)')
F = [r'private bath|attached bath|en-?suite|own bathroom|bilik air sendiri|master room', r'air-?con|aircon|air conditioner|\bac\b',
     r'\blrt\b|\bmrt\b|\bktm\b|\bbrt\b|monorail|near train|train station', r'female|ladies|lady|women|girl|perempuan|wanita',
     r'zero deposit|0 deposit|no deposit|low deposit|tiada deposit|without deposit|half month deposit', r'fully furnished|fully-furnished|full furnished']
F = [re.compile(x) for x in F]
S = requests.Session(); S.headers.update(UA)
FAILS = []

def get(path):
    for i in range(3):
        try:
            r = S.get(BASE + path, timeout=40)
            if r.status_code == 200 and len(r.text) > 2000: return BeautifulSoup(r.text, 'html.parser')
            err = f'HTTP {r.status_code}, {len(r.text)} bytes'
        except Exception as e:
            err = str(e)[:120]
        time.sleep(3 * (i + 1))
    raise RuntimeError(f'{path}: {err}')

def short(t):
    t = ''.join(ch if (ch.isalnum() or ch.isspace() or ch in "&@/,.'()+-") else ' ' for ch in t)
    return re.sub(r'\s+', ' ', t).strip()[:80]

def num(s): return int(s.replace(',', ''))

def tn(d):
    t = d.title.get_text() if d.title else ''
    n = re.match(r'^([\d,]+)', t.strip()); lo = re.search(r'from RM\s?([\d,]+)', t, re.I)
    return (num(n.group(1)) if n else None, num(lo.group(1)) if lo else None)

def room_id(a):
    m = RE.search(a.get('href') or ''); return m.group(1) if m else None

def cards(d):
    out, seen = [], set()
    for a in d.find_all('a'):
        rid = room_id(a)
        if not rid or rid in seen: continue
        box = a
        while box.parent is not None and box.parent.name not in (None, '[document]'):
            p = box.parent
            ids = {x for x in (room_id(y) for y in p.find_all('a')) if x}
            if len(ids) > 1: break
            box = p
        seen.add(rid)
        txt = re.sub(r'\s+', ' ', box.get_text())
        pm = re.search(r'(?:RM|MYR)\s?([\d,]+)\s*/\s*month', txt, re.I)
        h = box.find('h3'); img = box.find('img')
        src = (img.get('src') or img.get('data-src') or '') if img else ''
        ip = re.search(r'assets-prod\.ibilik\.com/([^?\s"]+)', src)
        x = txt.lower(); bits = 0
        for i, r in enumerate(F):
            if r.search(x): bits |= 1 << i
        out.append([short(h.get_text().strip()) if h else '', rid, num(pm.group(1)) if pm else None, ip.group(1) if ip else '', bits])
    return out

def jround(v): return int(v + 0.5)  # JavaScript Math.round for non-negative values

def quart(a):
    s = sorted(x for x in a if x)
    if not s: return None
    at = lambda p: s[min(len(s) - 1, jround(p * (len(s) - 1)))]
    return [s[0], at(.25), at(.5), at(.75), s[-1]]

def feats(L): return [jround(100 * sum(1 for c in L if c[4] >> i & 1) / len(L)) if L else 0 for i in range(len(F))]

def unit(first, pagebase):
    d = get(first); n, lo = tn(d); L = cards(d)
    for pg in (2, 3):
        if len(L) >= 48: break
        try: L += cards(get(f'{pagebase}/page/{pg}'))
        except Exception: break
    seen = set(); L = [c for c in L if not (c[1] in seen or seen.add(c[1]))][:48]
    return {'n': n, 'lo': lo, 'q': quart([c[2] for c in L]), 'f': feats(L), 'k': len(L), 'rooms': [c for c in L if c[2] and c[3] and c[0]][:24]}

def ok(u): return u['k'] >= 5 and u['q'] and u['n']

def main():
    prev = json.load(open(f'{SRC}/v2_rooms_latest.json'))
    today = dt.datetime.now(dt.timezone(dt.timedelta(hours=8))).date().isoformat()
    D = {'date': today}; pages = 0
    try:
        n, lo = tn(get(B)); D['my'] = {'n': n, 'lo': lo} if n else prev.get('my')
    except Exception as e:
        FAILS.append(f'malaysia: {e}'); D['my'] = prev.get('my')
    for key, v in prev.items():
        if key in ('date', 'my'): continue
        if key.startswith('c:'):
            path = SITE_PATH.get(key[2:]); pages += 1
            try:
                u = unit(f'{B}{path}/', f'{B}{path}')
                if not ok(u): raise RuntimeError(f'only {u["k"]} listings read')
                D[key] = u
            except Exception as e:
                FAILS.append(f'{key}: {e}'); D[key] = v
            print(key, D[key]['n'], D[key]['k'], D[key]['q'], flush=True)
        else:
            base = f'{B}{v["path"]}'; city = dict(v); city['areas'] = []
            try:
                n, lo = tn(get(base + '/')); city['n'] = n or v['n']; city['lo'] = lo or v['lo']
            except Exception as e:
                FAILS.append(f'{key}: {e}')
            for a in v['areas']:
                slug, name = a[0], a[1]; pages += 1
                try:
                    u = unit(f'{base}/{slug}/room-rentals', f'{base}/{slug}')
                    if not ok(u): raise RuntimeError(f'only {u["k"]} listings read')
                    city['areas'].append([slug, name, u['n'], u['lo'], u['q'], u['f'], u['k'], u['rooms']])
                except Exception as e:
                    FAILS.append(f'{key}/{slug}: {e}'); city['areas'].append(a)
                print(key, slug, city['areas'][-1][2], city['areas'][-1][6], city['areas'][-1][4], flush=True)
            D[key] = city
    json.dump(D, open(f'{SRC}/v2_rooms_latest.json', 'w'), ensure_ascii=False, separators=(',', ':'))
    sys.path.insert(0, ROOT); import snapshot
    fresh = {k: v for k, v in D.items()}
    # snapshot only what was actually read this week (kept-over figures are not new observations)
    failed = {f.split(':')[0] for f in FAILS}
    for k in list(fresh):
        if k.startswith('c:') and k in failed: fresh.pop(k)
    snap = snapshot.from_v2({k: v for k, v in fresh.items() if k not in ('date', 'my')})
    for f in failed:
        if '/' in f:
            key, slug = f.split('/', 1); snap.pop(f"{D[key]['path']}/{slug}", None)
    snapshot.save(today, snap)
    rep = {'date': today, 'pages': pages, 'failed': FAILS, 'snapshot_keys': len(snap)}
    json.dump(rep, open(f'{SRC}/scrape_report.json', 'w'), indent=1)
    print(json.dumps(rep, indent=1))
    if len(FAILS) > pages / 3: sys.exit(2)

SITE_PATH = {'kuala-lumpur': 'kuala-lumpur', 'petaling-jaya': 'selangor/petaling-jaya', 'penang': 'penang', 'shah-alam': 'selangor/shah-alam', 'puchong': 'selangor/puchong',
             'johor-bahru': 'johor/johor-bahru', 'subang-jaya': 'selangor/subang-jaya', 'seri-kembangan': 'selangor/seri-kembangan', 'kajang': 'selangor/kajang', 'melaka': 'melaka',
             'klang': 'selangor/klang', 'cyberjaya': 'selangor/cyberjaya', 'putrajaya': 'selangor/putrajaya', 'bangi': 'selangor/bangi', 'kota-kinabalu': 'sabah/kota-kinabalu'}

if __name__ == '__main__':
    main()
