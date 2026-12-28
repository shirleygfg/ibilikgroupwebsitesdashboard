"""Per-site settings for the v2 room-rental design (all 15 sites)."""
import json, re, sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import site_v3 as S

D = S.D
IB = 'https://www.ibilik.com/locations/malaysia/'
OTHER = [('Bilik sewa KL', 'https://biliksewakl.my/'), ('Bilik sewa PJ', 'https://biliksewapj.my/'), ('Bilik sewa Subang Jaya', 'https://biliksewasubang.my/'),
         ('Room for rent KL (EN)', 'https://roomforrentkl.my/'), ('Bilik sewa seluruh Malaysia', 'https://biliksewa.com.my/'), ('Room for rent Malaysia (EN)', 'https://roomforrent.com.my/')]
OLD_UNITS = {}

def clean_slug(s):
    return re.sub(r'-(shah-alam|kota-kinabalu|puchong|johor-bahru)-\d+$', '', s)

def mk_rooms(rows, unit, start=0):
    out = []
    for i, (t, p, price, img, bits) in enumerate(rows):
        if not (t and price and img) or price < 150: continue
        out.append(dict(title=S.nice(t), path=p, price=price, img=img, bits=bits, unit=unit['slug'], uname=unit['name'], rank=i))
    return out

def city_units(key, base_path, en=False):
    d = D[key]; units, rooms = [], []
    for slug, name, n, lo, q, f, k, rs in d['areas']:
        if not q: continue
        u = dict(src=slug, key=f"{d['path']}/{slug}", slug=slug if en else clean_slug(slug), name=name, count=n, lo=lo, q=q, f=f, k=k, ib=f'{IB}{d["path"]}/{slug}/room-rentals')
        u['rooms'] = mk_rooms(rs, u); rooms += u['rooms']; units.append(u)
    more = [(m[0], m[1]) for m in d['more']]
    return units, rooms, more

def town_units(slugs):
    units, rooms = [], []
    for s in slugs:
        c = D['c:' + s]
        u = dict(src=s, key=S.PATH[s], slug=s, name=S.CITYNAME.get(s, s.replace('-', ' ').title()), count=c['n'], lo=c['lo'], q=c['q'], f=c['f'], k=c['k'], ib=f'{IB}{S.PATH[s]}/room-rentals')
        u['rooms'] = mk_rooms(c['rooms'], u); rooms += u['rooms']; units.append(u)
    return units, rooms

def bm_titles(cfg, short, unit_kind='kawasan'):
    n, lo, m = f"{cfg['n']:,}", S.rm(cfg['lo']), S.MON['bm']
    U = cfg['units']
    cfg.setdefault('title', f'Bilik Sewa {short} dari {lo} | {n} Bilik dengan Gambar ({m})')
    cfg.setdefault('desc', f'Cari bilik sewa di {cfg["place"]} dari {lo} sebulan. Lihat gambar dan harga bilik terbaru' + (f' di {", ".join(u["name"] for u in U[:4])} dan lain-lain' if U else '') + ', kemudian hubungi pemilik di iBilik.')
    cfg.update(t_rooms=f'Semua Bilik Sewa {short} | Gambar & Harga ({m})', t_type=f'Bilik Sewa {short} {{lab}} dari {{lo}} | iBilik',
               t_units=f'{unit_kind.capitalize()} Bilik Sewa {short}' + (f': {", ".join(u["name"] for u in U[:3])} & Lagi' if U else ''),
               t_unit=('Bilik Sewa {u} dari {lo} | {c} Bilik' if unit_kind == 'bandar' else f'Bilik Sewa {{u}}, {short} dari {{lo}} | {{c}} Bilik'),
               t_prices=f'Harga Bilik Sewa {short} Ikut {unit_kind.capitalize()} ({m}) | iBilik', t_guides=f'Panduan Menyewa Bilik di {short} | iBilik', t_faq=f'Soalan Lazim Menyewa Bilik di {short} | iBilik')
    return cfg

def en_titles(cfg, short, unit_kind='area'):
    n, lo, m = f"{cfg['n']:,}", S.rm(cfg['lo']), S.MON['en']
    U = cfg['units']
    cfg.setdefault('title', f'Room for Rent in {short} from {lo} | {n} Rooms with Photos ({m})')
    cfg.setdefault('desc', f'Find a room to rent in {cfg["place"]} from {lo} a month. See photos and prices of the latest rooms' + (f' in {", ".join(u["name"] for u in U[:4])} and more' if U else '') + ', then contact the owner on iBilik.')
    cfg.update(t_rooms=f'All Rooms for Rent in {short} | Photos & Prices ({m})', t_type=f'{{lab}} Rooms for Rent in {short} from {{lo}} | iBilik',
               t_units=f'Room Rental {unit_kind.capitalize()}s in {short}' + (f': {", ".join(u["name"] for u in U[:3])} & More' if U else ''),
               t_unit=('Room for Rent in {u} from {lo} | {c} Rooms' if unit_kind == 'city' else f'Room for Rent in {{u}}, {short} from {{lo}} | {{c}} Rooms'),
               t_prices=f'Room Rental Prices in {short} by {unit_kind.capitalize()} ({m}) | iBilik', t_guides=f'Guides to Renting a Room in {short} | iBilik', t_faq=f'Room Rental FAQ: {short} | iBilik')
    return cfg

def city_site(dom, ga, key, place, short, en=False, old_units=()):
    units, rooms, more = city_units(key, D[key]['path'], en)
    d = D[key]
    cfg = dict(dom=dom, ga=ga, lang='en' if en else 'bm', kind='city', place=place, brand=('Room for Rent ' if en else 'Bilik Sewa ') + short, units=units, rooms=rooms, n=d['n'], lo=d['lo'], more=more,
               ib_all=f'{IB}{d["path"]}/room-rentals', unit_base='/areas/' if en else '/kawasan/', uw='area' if en else 'kawasan', uws='areas' if en else 'kawasan', other=OTHER,
               old_unit_map={u['src']: u['slug'] for u in units}, old_units=list(old_units))
    return en_titles(cfg, short) if en else bm_titles(cfg, short)

def cluster_site(dom, ga, lead, place, short, slugs):
    units, rooms = town_units(slugs)
    c = D['c:' + lead]
    cfg = dict(dom=dom, ga=ga, lang='bm', kind='cluster', place=place, brand='Bilik Sewa ' + short, units=units, rooms=rooms, n=sum(u['count'] for u in units), lo=min(u['lo'] for u in units),
               ib_all=f'{IB}{S.PATH[lead]}/room-rentals', unit_base='/bandar/', uw='bandar', uws='bandar', other=OTHER, old_unit_map={u['src']: u['slug'] for u in units},
               h1=f'Bilik sewa {short} dan sekitar,<br>dari <em>{S.rm(min(u["lo"] for u in units))}</em> sebulan')
    cfg['title'] = f'Bilik Sewa {short} & Sekitar dari {S.rm(cfg["lo"])} | {cfg["n"]:,} Bilik dengan Gambar ({S.MON["bm"]})'
    cfg['desc'] = f'Bilik sewa di {short} dan bandar berdekatan ({", ".join(u["name"] for u in units[1:4])}): gambar dan harga bilik terbaru di iBilik dari {S.rm(cfg["lo"])} sebulan.'
    return bm_titles(cfg, short, 'bandar')

NAT12 = ['kuala-lumpur', 'petaling-jaya', 'penang', 'shah-alam', 'puchong', 'johor-bahru', 'subang-jaya', 'seri-kembangan', 'melaka', 'kajang', 'klang', 'cyberjaya']
def nation_site(dom, ga, brand, en=False, extra=(), **kw):
    units, rooms = town_units(NAT12 + list(extra))
    more = [(S.CITYNAME.get(s, s), D['c:' + s]['n'], f'{IB}{S.PATH[s]}/room-rentals') for s in ['putrajaya', 'bangi', 'kota-kinabalu'] if s not in extra]
    cfg = dict(dom=dom, ga=ga, lang='en' if en else 'bm', kind='nation', place='Malaysia', brand=brand, units=units, rooms=rooms, n=S.MY_N, lo=S.MY_LO, more=more, ib_all=IB,
               unit_base='/areas/' if en else '/bandar/', uw='city' if en else 'bandar', uws='cities' if en else 'bandar', other=OTHER, old_unit_map={u['src']: u['slug'] for u in units}, **kw)
    return en_titles(cfg, 'Malaysia', 'city') if en else bm_titles(cfg, 'Malaysia', 'bandar')

def kk_site():
    c = D['c:kota-kinabalu']
    u0 = dict(slug='kota-kinabalu', name='Kota Kinabalu')
    rooms = mk_rooms(c['rooms'], u0)
    cfg = dict(dom='biliksewakotakinabalu.my', ga='G-9MGLJJNBJ2', lang='bm', kind='single', place='Kota Kinabalu', brand='Bilik Sewa KK', units=[], rooms=rooms, n=c['n'], lo=c['lo'], q=c['q'], k=c['k'],
               ib_all=f'{IB}sabah/kota-kinabalu/room-rentals', unit_base='/kawasan/', uw='kawasan', uws='kawasan', other=OTHER, old_unit_map={},
               sub=f"{c['n']:,} bilik di iBilik. Pilih bajet dan jenis bilik, lihat gambar dan harga, terus hubungi pemilik.")
    return bm_titles(cfg, 'KK')

SITES = {}
def add(c): SITES[c['dom']] = c
add(city_site('biliksewashahalam.my', 'G-0H28WYYG90', 'sa', 'Shah Alam', 'Shah Alam'))
add(city_site('biliksewapenang.my', 'G-LTE16ZL498', 'pg', 'Pulau Pinang', 'Penang'))
add(city_site('biliksewajohorbahru.my', 'G-7TVS9JQ6M6', 'jb', 'Johor Bahru', 'JB'))
add(city_site('biliksewapuchong.my', 'G-66EEH1M9YY', 'pc', 'Puchong', 'Puchong'))
add(city_site('biliksewakl.my', 'G-4QXY6SH0V8', 'kl', 'Kuala Lumpur', 'KL'))
add(city_site('biliksewapj.my', 'G-SDZ2154X52', 'pj', 'Petaling Jaya', 'PJ'))
add(city_site('biliksewasubang.my', 'G-B7K9R9GSCK', 'sj', 'Subang Jaya', 'Subang Jaya'))
add(city_site('roomforrentkl.my', 'G-R68Z4G2QCC', 'kl', 'Kuala Lumpur', 'KL', en=True))
# roomforrentkl.my: name iBilik in the title and keep the description under ~155 characters
# (Search Console near miss "ibilik kl", approved by Shirley 28 Dec 2026).
_c = SITES['roomforrentkl.my']
_c['title'] = f"Room for Rent in KL from {S.rm(_c['lo'])} | {_c['n']:,} iBilik Rooms ({S.MON['en']})"
_c['desc'] = f"{_c['n']:,} iBilik rooms for rent in KL from {S.rm(_c['lo'])} a month. See photos and prices in {', '.join(u['name'] for u in _c['units'][:3])} and more, then contact the owner."
add(cluster_site('biliksewacyberjaya.my', 'G-1W422ZHS0J', 'cyberjaya', 'Cyberjaya dan sekitar', 'Cyberjaya', ['cyberjaya', 'putrajaya', 'seri-kembangan', 'puchong', 'bangi', 'kajang']))
add(nation_site('biliksewamalaysia.my', 'G-6Y4RYFN4CK', 'Bilik Sewa Malaysia', compare=True,
                title=f'Bilik Sewa Malaysia: Bandingkan 12 Bandar dari {S.rm(S.MY_LO)} | {S.MY_N:,} Bilik', sub=f'{S.MY_N:,} bilik di iBilik. Bandingkan harga bilik di 12 bandar utama, lihat gambar, terus hubungi pemilik.'))
add(nation_site('biliksewanearme.my', 'G-C6WJGCDQK7', 'Bilik Sewa Near Me', nearme=True,
                h1=f'Bilik sewa berdekatan anda,<br>dari <em>{S.rm(S.MY_LO)}</em> sebulan', sub=f'Tekan "Guna lokasi saya" untuk melihat bandar paling dekat dahulu. {S.MY_N:,} bilik di iBilik di seluruh Malaysia.',
                title=f'Bilik Sewa Berdekatan Anda dari {S.rm(S.MY_LO)} | {S.MY_N:,} Bilik di 12 Bandar', desc=f'Cari bilik sewa berdekatan anda: guna lokasi anda untuk melihat bandar terdekat, gambar dan harga bilik terbaru di iBilik dari {S.rm(S.MY_LO)} sebulan.'))
add(nation_site('biliksewa.com.my', 'G-SXMRB99VJY', 'BilikSewa.com.my', extra=['kota-kinabalu'], title=f'BilikSewa.com.my: Bilik Sewa Seluruh Malaysia dari {S.rm(S.MY_LO)} | {S.MY_N:,} Bilik'))
add(nation_site('roomforrent.com.my', 'G-XXC91SLJ3G', 'RoomForRent.com.my', en=True, title=f'RoomForRent.com.my: Rooms for Rent across Malaysia from {S.rm(S.MY_LO)} | {S.MY_N:,} Rooms'))

MERGED = {'biliksewakotakinabalu.my': 'https://biliksewa.com.my/bandar/kota-kinabalu/', 'biliksewaputrajaya.my': 'https://biliksewacyberjaya-my.netlify.app/bandar/putrajaya/'}
def build_redirect(dom, to):
    import os, shutil
    out = f'{S.ROOT}/out_v2/{dom}'
    if os.path.exists(out): shutil.rmtree(out)
    os.makedirs(out)
    open(f'{out}/_redirects', 'w').write(f'/*  {to}  301!\n')
    open(f'{out}/index.html', 'w').write(f'<!DOCTYPE html><html lang="ms"><head><meta charset="utf-8"><title>Dipindahkan</title><link rel="canonical" href="{to}"><meta http-equiv="refresh" content="0;url={to}"><meta name="robots" content="noindex"></head><body><p>Laman ini telah dipindahkan ke <a href="{to}">{to}</a>.</p></body></html>')
    open(f'{out}/robots.txt', 'w').write('User-agent: *\nAllow: /\n')

# Sites whose own domain is not bought/attached yet are published on their Netlify address, so canonical URLs, sitemaps
# and structured data point at an address that actually loads. Remove a domain from this set once it is attached in Netlify.
NOT_LIVE = {'biliksewashahalam.my', 'biliksewapenang.my', 'biliksewajohorbahru.my', 'biliksewapuchong.my', 'biliksewacyberjaya.my', 'biliksewamalaysia.my', 'biliksewanearme.my'}
for _d in NOT_LIVE:
    if _d in SITES: SITES[_d]['host'] = _d.replace('.', '-') + '.netlify.app'
MERGED['biliksewaputrajaya.my'] = 'https://biliksewacyberjaya-my.netlify.app/bandar/putrajaya/'

if __name__ == '__main__':
    for d, to in MERGED.items():
        if not sys.argv[1:] or d in sys.argv[1:]: build_redirect(d, to); print(d, '-> redirect', to)
    import os
    for d in [x for x in (sys.argv[1:] or SITES) if x in SITES]:
        c = SITES[d]
        old = f'{S.ROOT}/out/{d}/areas'; oj = f'{S.ROOT}/out/{d}/old_units.json'
        c['old_units'] = json.load(open(oj)) if os.path.exists(oj) else (sorted(os.listdir(old)) if os.path.isdir(old) else [])
        print(d, S.build(c), 'pages,', len(c['units']), 'units,', len(c['rooms']), 'rooms')
