"""Refresh the dashboard data from Windsor.ai (run by GitHub Actions every 6 hours).
Needs the repository secret WINDSOR_API_KEY. Writes data/manifest.json and data/r/<from>_<to>/<source>.json.
Date presets match the dashboard: yesterday, last 7/28/30/90 days, this month, last month, this year,
last 12 months, last year and the year before (Malaysia time),
each with a previous-period and a same-period-last-year comparison."""
import json, os, re, sys, time, datetime as dt, urllib.parse, urllib.request, shutil
from concurrent.futures import ThreadPoolExecutor

KEY = os.environ.get('WINDSOR_API_KEY', '').strip()
if not KEY:
    sys.exit('WINDSOR_API_KEY secret is missing: add it under Settings > Secrets and variables > Actions.')
MYT = dt.timezone(dt.timedelta(hours=8))
TODAY = dt.datetime.now(MYT).date()
Y = TODAY - dt.timedelta(days=1)
iso = lambda d: d.isoformat()

def back(n): return (Y - dt.timedelta(days=n - 1), Y)
def preset(k):
    if k == 'yesterday': return back(1)
    if k == 'last7': return back(7)
    if k == 'last28': return back(28)
    if k == 'last90': return back(90)
    if k == 'thismonth':
        f = TODAY.replace(day=1); return (f, TODAY) if f > Y else (f, Y)
    if k == 'thisyear':
        f = TODAY.replace(month=1, day=1); return (f, TODAY) if f > Y else (f, Y)
    if k == 'last365': return back(365)
    if k == 'lastyear': return (dt.date(TODAY.year - 1, 1, 1), dt.date(TODAY.year - 1, 12, 31))
    if k == 'yearbefore': return (dt.date(TODAY.year - 2, 1, 1), dt.date(TODAY.year - 2, 12, 31))
    if k == 'lastmonth':
        l = TODAY.replace(day=1) - dt.timedelta(days=1); return (l.replace(day=1), l)
    return back(30)
def shift_year(d):
    try: return d.replace(year=d.year - 1)
    except ValueError: return d.replace(year=d.year - 1, day=28)
def cmp(a, b, mode):
    if mode == 'yoy': return (shift_year(a), shift_year(b))
    n = (b - a).days + 1; e = a - dt.timedelta(days=1); return (e - dt.timedelta(days=n - 1), e)
def gsc_min(a, b): return max(50, round(50 * ((b - a).days + 1) / 30))
m16 = TODAY.month - 16; yy = TODAY.year + (m16 - 1) // 12; mm = (m16 - 1) % 12 + 1
GSC_START = dt.date(yy, mm, min(TODAY.day, 28)) + dt.timedelta(days=2)

SRC = {
 'ga4': ('googleanalytics4', ['account_name', 'hostname', 'session_default_channel_group', 'new_vs_returning', 'sessions', 'engaged_sessions', 'screen_page_views', 'conversions'], None, None),
 'ga4_clicks': ('googleanalytics4', ['account_name', 'hostname', 'event_name', 'link_domain', 'event_count'],
                [["event_name", "eq", "click"], "or", ["event_name", "contains", "hatsapp"], "or", ["event_name", "contains", "click_wa"]], None),
 'ga4_daily': ('googleanalytics4', ['date', 'account_name', 'session_default_channel_group', 'sessions', 'conversions'], None, '515378263'),
 'gsc': ('searchconsole', ['account_name', 'query', 'words_in_query', 'clicks', 'impressions', 'position'], 'GSC', None),
 # the brands' target keywords only (exact variants from domain_matrix.json), no impression minimum
 'gsc_tk': ('searchconsole', ['account_name', 'query', 'words_in_query', 'clicks', 'impressions', 'position'], 'TK', None),
}
SPLIT = {'gsc_tk'}  # pulled in chunks of keywords so the request stays short

def _norm(q): return re.sub(r'\s+', ' ', re.sub(r'[()]', ' ', str(q or '').lower())).strip()
def _variants(cluster):
    out = []
    for p in str(cluster or '').split('/'):
        for v in (_norm(p), _norm(re.sub(r'\([^)]*\)', ' ', p))):
            if v and v not in out: out.append(v)
    allv = _norm(cluster)
    return [v for v in out if ' ' in v or ' ' not in allv]
TKV = []
for r in json.load(open('domain_matrix.json', encoding='utf-8')):
    for v in _variants(r.get('keyword_cluster')):
        if v not in TKV: TKV.append(v)
TK_CHUNKS = [TKV[i:i + 80] for i in range(0, len(TKV), 80)]


def windsor(src, a, b, mn=None, fields=None):
    if src in SPLIT and mn != 'chunk':
        rows = []
        for ch in TK_CHUNKS: rows += windsor_q(src, a, b, [["query", "in", json.dumps(ch, ensure_ascii=False)]], fields)
        return rows
    return windsor_q(src, a, b, [["impressions", "gte", mn]] if SRC[src][2] == 'GSC' else SRC[src][2], fields)

def windsor_q(src, a, b, flt, fields=None):
    conn, f0, _, acc = SRC[src]
    q = {'api_key': KEY, 'date_from': iso(a), 'date_to': iso(b), 'fields': ','.join(fields or f0)}
    if flt: q['filter'] = json.dumps(flt)
    if acc: q['select_accounts'] = acc
    url = f'https://connectors.windsor.ai/{conn}?' + urllib.parse.urlencode(q)
    for i in range(4):
        try:
            with urllib.request.urlopen(url, timeout=900) as r:
                j = json.loads(r.read().decode())
            rows = j.get('data') if isinstance(j, dict) else j
            if rows is None: raise RuntimeError(str(j)[:300])
            return rows
        except Exception as e:
            print(f'  retry {i + 1} {src} {a}..{b}: {str(e).replace(KEY, "***")[:200]}', flush=True); time.sleep(20 * (i + 1))
    raise RuntimeError(f'{src} {a}..{b} failed')

PRESETS = ['yesterday', 'last7', 'last28', 'last30', 'last90', 'thismonth', 'lastmonth', 'thisyear', 'last365', 'lastyear', 'yearbefore']
man = {'updated': dt.datetime.now(MYT).strftime('%Y-%m-%d %H:%M MYT'), 'today': iso(TODAY), 'gsc_start': iso(GSC_START), 'presets': {}, 'cmp': {}}
jobs = {}
for k in PRESETS:
    a, b = preset(k); mn = gsc_min(a, b)
    man['presets'][k] = [iso(a), iso(b)]; man['cmp'][k] = {}
    for rng in [(a, b)] + [cmp(a, b, m) for m in ('prev', 'yoy')]:
        for s in SRC:
            if s.startswith('gsc') and rng[0] < GSC_START: continue
            f = f'data/r/{iso(rng[0])}_{iso(rng[1])}/' + (f'gsc_{mn}.json' if s == 'gsc' else f'{s}.json')
            jobs[f] = (s, rng[0], rng[1], mn)
    for m in ('prev', 'yoy'):
        c = cmp(a, b, m); man['cmp'][k][m] = [iso(c[0]), iso(c[1])]

def run(item):
    f, (s, a, b, mn) = item
    # finished ranges more than 4 days old do not change: keep the stored copy
    if os.path.exists(f) and b < TODAY - dt.timedelta(days=4): return f, 'kept', None
    t = time.time(); rows = windsor(s, a, b, mn)
    os.makedirs(os.path.dirname(f), exist_ok=True)
    json.dump(rows, open(f, 'w'), separators=(',', ':'))
    return f, f'{len(rows)} rows in {time.time() - t:.0f}s', None

def safe(item):
    try: return run(item)
    except Exception as e: return item[0], 'FAILED ' + str(e).replace(KEY, '***')[:200], e

failed = 0
with ThreadPoolExecutor(3) as ex:
    for f, msg, err in ex.map(safe, jobs.items()):
        failed += err is not None
        print(f, msg, flush=True)
# target keywords by month, last ~200 days (the page shows the latest 6 calendar months)
try:
    t = time.time(); m_rows = windsor('gsc_tk', max(GSC_START, TODAY - dt.timedelta(days=199)), TODAY, None, ['account_name', 'query', 'year_month', 'clicks', 'impressions', 'position'])
    json.dump(m_rows, open('data/gsc_tk_m.json', 'w'), separators=(',', ':'), ensure_ascii=False)
    print('data/gsc_tk_m.json', len(m_rows), f'rows in {time.time() - t:.0f}s', flush=True)
except Exception as e:
    failed += 1; print('data/gsc_tk_m.json FAILED', str(e).replace(KEY, '***')[:200], flush=True)
man['failed'] = failed
# drop ranges no preset uses any more
keep = {os.path.dirname(f) for f in jobs}
if os.path.isdir('data/r'):
    for d in os.listdir('data/r'):
        if f'data/r/{d}' not in keep: shutil.rmtree(f'data/r/{d}')
json.dump(man, open('data/manifest.json', 'w'), indent=1)
print('done', man['updated'])
