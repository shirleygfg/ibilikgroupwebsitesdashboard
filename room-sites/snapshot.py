"""Weekly rent snapshots (our own record): src/snapshots/<YYYY-MM-DD>.json -> {key: {n, lo, med, p25, p75, k}}.
key = ibilik location path of the area or city, e.g. 'kuala-lumpur/cheras' or 'selangor/shah-alam'."""
import json, os, glob
DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'src', 'snapshots')
CITY_PATH = {'kuala-lumpur': 'kuala-lumpur', 'petaling-jaya': 'selangor/petaling-jaya', 'penang': 'penang', 'shah-alam': 'selangor/shah-alam', 'puchong': 'selangor/puchong',
             'johor-bahru': 'johor/johor-bahru', 'subang-jaya': 'selangor/subang-jaya', 'seri-kembangan': 'selangor/seri-kembangan', 'kajang': 'selangor/kajang', 'melaka': 'melaka',
             'klang': 'selangor/klang', 'cyberjaya': 'selangor/cyberjaya', 'putrajaya': 'selangor/putrajaya', 'bangi': 'selangor/bangi', 'kota-kinabalu': 'sabah/kota-kinabalu'}

def rec(n, lo, q, k):
    return {'n': n, 'lo': lo, 'med': q[2], 'p25': q[1], 'p75': q[3], 'k': k} if q else None

def from_v2(D):
    out = {}
    for key, v in D.items():
        if 'areas' in v:
            for slug, name, n, lo, q, f, k, rs in v['areas']:
                r = rec(n, lo, q, k)
                if r: out[f"{v['path']}/{slug}"] = r
        elif key.startswith('c:'):
            r = rec(v['n'], v['lo'], v['q'], v['k'])
            if r: out[CITY_PATH[key[2:]]] = r
    return out

def save(date, snap):
    os.makedirs(DIR, exist_ok=True)
    json.dump(snap, open(os.path.join(DIR, f'{date}.json'), 'w'), indent=0, sort_keys=True)

def load_all():
    return {os.path.basename(p)[:-5]: json.load(open(p)) for p in sorted(glob.glob(os.path.join(DIR, '*.json')))}
