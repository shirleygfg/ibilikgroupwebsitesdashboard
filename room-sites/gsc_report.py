"""Weekly Search Console "near miss" report for the room-rental sites, via Windsor.ai.

Near miss = a page + query pair in average position 5-20 over the last 28 days with enough impressions
to matter: the queries where a better title, description or answer on the page could move it onto page 1.
Writes reports/gsc-near-miss-latest.json and reports/gsc-near-miss-<date>.md. Needs secret WINDSOR_API_KEY.
Nothing on the sites is changed here: fixes are drafted and applied only after approval."""
import json, os, sys, time, datetime as dt, urllib.parse, urllib.request

ROOT = os.path.dirname(os.path.abspath(__file__))
KEY = os.environ.get('WINDSOR_API_KEY', '').strip()
DOMS = ['biliksewashahalam.my', 'biliksewapenang.my', 'biliksewajohorbahru.my', 'biliksewapuchong.my', 'biliksewakl.my', 'biliksewapj.my', 'biliksewasubang.my',
        'roomforrentkl.my', 'biliksewacyberjaya.my', 'biliksewamalaysia.my', 'biliksewanearme.my', 'biliksewa.com.my', 'roomforrent.com.my']
MYT = dt.timezone(dt.timedelta(hours=8))
TODAY = dt.datetime.now(MYT).date()
A, B = TODAY - dt.timedelta(days=30), TODAY - dt.timedelta(days=3)   # GSC data lags ~2-3 days

def windsor():
    q = {'api_key': KEY, 'date_from': A.isoformat(), 'date_to': B.isoformat(), 'fields': 'account_name,page,query,clicks,impressions,position',
         'filter': json.dumps([['impressions', 'gte', 5]])}
    url = 'https://connectors.windsor.ai/searchconsole?' + urllib.parse.urlencode(q)
    for i in range(4):
        try:
            with urllib.request.urlopen(url, timeout=900) as r: j = json.loads(r.read().decode())
            rows = j.get('data') if isinstance(j, dict) else j
            if rows is None: raise RuntimeError(str(j)[:200])
            return rows
        except Exception as e:
            print('retry', i + 1, str(e).replace(KEY, '***')[:200], flush=True); time.sleep(20 * (i + 1))
    raise RuntimeError('Windsor pull failed')

def site_of(r):
    s = (r.get('account_name') or '') + ' ' + (r.get('page') or '')
    # custom domain, or the Netlify address for sites whose domain is not attached yet
    return next((d for d in DOMS if d in s or d.replace('.', '-') + '.netlify.app' in s), None)

def main():
    if not KEY: sys.exit('WINDSOR_API_KEY secret is missing.')
    rows = [r for r in windsor() if site_of(r)]
    totals = {}
    for r in rows:
        t = totals.setdefault(site_of(r), {'clicks': 0, 'impressions': 0}); t['clicks'] += r['clicks'] or 0; t['impressions'] += r['impressions'] or 0
    near = [dict(site=site_of(r), page=r['page'], query=r['query'], clicks=int(r['clicks'] or 0), impressions=int(r['impressions'] or 0), position=round(r['position'] or 0, 1))
            for r in rows if 5 <= (r['position'] or 0) <= 20 and (r['impressions'] or 0) >= 10]
    near.sort(key=lambda x: (-x['impressions'], x['position']))
    rep = {'generated': TODAY.isoformat(), 'range': [A.isoformat(), B.isoformat()], 'sites_with_data': sorted(totals), 'totals': totals,
           'sites_without_data': [d for d in DOMS if d not in totals], 'near_miss': near[:100]}
    os.makedirs(f'{ROOT}/reports', exist_ok=True)
    json.dump(rep, open(f'{ROOT}/reports/gsc-near-miss-latest.json', 'w'), indent=1, ensure_ascii=False)
    md = [f'# Room-rental sites: Search Console near misses, {A} to {B}', '',
          f'Pairs of page + query in average position 5-20 with at least 10 impressions. {len(near)} found.', '',
          '| Site | Query | Page | Impr. | Clicks | Pos. |', '|---|---|---|---:|---:|---:|']
    md += [f"| {x['site']} | {x['query']} | {x['page'].split(x['site'])[-1] or '/'} | {x['impressions']} | {x['clicks']} | {x['position']} |" for x in near[:60]]
    md += ['', '## Sites with no Search Console data yet', '', *[f'- {d}' for d in rep['sites_without_data']]]
    open(f'{ROOT}/reports/gsc-near-miss-{TODAY}.md', 'w').write('\n'.join(md) + '\n')
    print(json.dumps({k: rep[k] for k in ('range', 'sites_with_data', 'sites_without_data')}), len(near), 'near misses')

if __name__ == '__main__':
    main()
