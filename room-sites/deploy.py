"""Publish each rebuilt room-rental site to its Netlify project, then ping IndexNow for the live domains.

Needs the repository secret NETLIFY_AUTH_TOKEN (a Netlify personal access token).
Without it the script only reports what it would deploy and exits 0, so the weekly
refresh still saves this week's prices and snapshot."""
import io, json, os, sys, time, zipfile, urllib.request, urllib.error

ROOT = os.path.dirname(os.path.abspath(__file__))
OUT = f'{ROOT}/out_v2'
TOKEN = os.environ.get('NETLIFY_AUTH_TOKEN', '').strip()
KEY = open(f'{ROOT}/indexnow_key.txt').read().strip()
# Netlify project name for each site folder (the merged KK and Putrajaya sites are redirect-only and are not rebuilt)
PROJECT = {d: d.replace('.', '-') for d in ['biliksewashahalam.my', 'biliksewapenang.my', 'biliksewajohorbahru.my', 'biliksewapuchong.my', 'biliksewakl.my',
                                             'biliksewapj.my', 'biliksewasubang.my', 'roomforrentkl.my', 'biliksewacyberjaya.my', 'biliksewamalaysia.my',
                                             'biliksewanearme.my', 'biliksewa.com.my', 'roomforrent.com.my']}

def api(method, path, data=None, ctype='application/json'):
    req = urllib.request.Request('https://api.netlify.com/api/v1' + path, data=data, method=method,
                                 headers={'Authorization': f'Bearer {TOKEN}', 'Content-Type': ctype, 'User-Agent': 'ibilik-room-sites'})
    with urllib.request.urlopen(req, timeout=300) as r:
        return json.loads(r.read().decode() or 'null')

def zipdir(d):
    b = io.BytesIO()
    with zipfile.ZipFile(b, 'w', zipfile.ZIP_DEFLATED) as z:
        for base, _, files in os.walk(d):
            for f in files:
                p = os.path.join(base, f); z.write(p, os.path.relpath(p, d))
    return b.getvalue()

def host(dom):
    sys.path.insert(0, ROOT); import sites_v3
    return sites_v3.SITES[dom].get('host') or dom

def live(dom):
    """True when https://<domain>/ serves this site (custom domain attached), so IndexNow can verify the key file."""
    try:
        with urllib.request.urlopen(f'https://{host(dom)}/{KEY}.txt', timeout=30) as r:
            return r.read().decode().strip() == KEY
    except Exception:
        return False

def indexnow(dom):
    urls = []
    sm = open(f'{OUT}/{dom}/sitemap.xml').read()
    import re
    urls = re.findall(r'<loc>([^<]+)</loc>', sm)
    h = host(dom)
    body = json.dumps({'host': h, 'key': KEY, 'keyLocation': f'https://{h}/{KEY}.txt', 'urlList': urls[:10000]}).encode()
    req = urllib.request.Request('https://api.indexnow.org/indexnow', data=body, method='POST', headers={'Content-Type': 'application/json; charset=utf-8'})
    try:
        with urllib.request.urlopen(req, timeout=60) as r: return r.status, len(urls)
    except urllib.error.HTTPError as e: return e.code, len(urls)

def main():
    doms = [d for d in PROJECT if os.path.isdir(f'{OUT}/{d}')]
    for d in doms: open(f'{OUT}/{d}/{KEY}.txt', 'w').write(KEY)
    rep = {'deployed': [], 'skipped': [], 'indexnow': {}}
    if not TOKEN:
        print('NETLIFY_AUTH_TOKEN is not set: built the sites but did not publish them. Add the secret to publish automatically.')
        rep['skipped'] = doms
    else:
        sites = {}
        for page in range(1, 6):
            batch = api('GET', f'/sites?filter=all&per_page=100&page={page}')
            for s in batch: sites[s['name']] = s['id']
            if len(batch) < 100: break
        for d in doms:
            sid = sites.get(PROJECT[d])
            if not sid: rep['skipped'].append(d); print('no Netlify project', PROJECT[d]); continue
            dep = api('POST', f'/sites/{sid}/deploys', zipdir(f'{OUT}/{d}'), 'application/zip')
            for _ in range(60):
                st = api('GET', f'/deploys/{dep["id"]}')['state']
                if st in ('ready', 'error'): break
                time.sleep(5)
            print(d, 'deploy', st, flush=True)
            (rep['deployed'] if st == 'ready' else rep['skipped']).append(d)
        time.sleep(20)
        for d in rep['deployed']:
            if live(d): rep['indexnow'][d] = indexnow(d)
            else: rep['indexnow'][d] = 'domain not live yet'
            print(d, 'IndexNow', rep['indexnow'][d], flush=True)
    json.dump(rep, open(f'{ROOT}/src/deploy_report.json', 'w'), indent=1)
    if TOKEN and rep['skipped']: sys.exit(1)

if __name__ == '__main__':
    main()
