"""Room-rental sites v2 design (human-first + AX layer) for all 15 iBilik room-rental matrix sites, 18 Dec 2026.
Framework: 'Room Rental Sites: Human + AI Redesign Proposal'. Data: src/v2_rooms_latest.json (ibilik.com, refreshed weekly by scrape.py)."""
import json, os, re, html, shutil, math, urllib.parse

ROOT = os.path.dirname(os.path.abspath(__file__))
D = json.load(open(f'{ROOT}/src/v2_rooms_latest.json'))
ISO = D['date']
_MB = ['Jan', 'Feb', 'Mac', 'Apr', 'Mei', 'Jun', 'Jul', 'Ogo', 'Sep', 'Okt', 'Nov', 'Dis']; _ME = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']
_y, _m, _d = map(int, ISO.split('-'))
DATE = {'bm': f'{_d} {_MB[_m - 1]} {_y}', 'en': f'{_d} {_ME[_m - 1]} {_y}'}
MON = {'bm': f'{_MB[_m - 1]} {_y}', 'en': f'{_ME[_m - 1]} {_y}'}
PHONE, PHONE_TXT = '+60333595877', '03-3359 5877'
WA_NUM = '601127033990'
OLD18 = json.load(open(f'{ROOT}/src/ib_rooms_1218.json'))
MY_N, MY_LO = (D.get('my') or OLD18['my'])['n'], (D.get('my') or OLD18['my'])['lo']
CITYNAME = {a[0]: a[1] for a in OLD18['my1']['areas'] + OLD18['my2']['areas']}
CITYN = {a[0]: (a[2], a[3]) for a in OLD18['my1']['areas'] + OLD18['my2']['areas']}
PATH = {'kuala-lumpur': 'kuala-lumpur', 'petaling-jaya': 'selangor/petaling-jaya', 'penang': 'penang', 'shah-alam': 'selangor/shah-alam', 'puchong': 'selangor/puchong',
        'johor-bahru': 'johor/johor-bahru', 'subang-jaya': 'selangor/subang-jaya', 'seri-kembangan': 'selangor/seri-kembangan', 'kajang': 'selangor/kajang', 'melaka': 'melaka',
        'klang': 'selangor/klang', 'cyberjaya': 'selangor/cyberjaya', 'putrajaya': 'selangor/putrajaya', 'bangi': 'selangor/bangi', 'kota-kinabalu': 'sabah/kota-kinabalu'}
GEO = {'kuala-lumpur': (3.139, 101.687), 'petaling-jaya': (3.107, 101.607), 'penang': (5.414, 100.329), 'shah-alam': (3.073, 101.518), 'puchong': (3.025, 101.617),
       'johor-bahru': (1.492, 103.741), 'subang-jaya': (3.050, 101.586), 'seri-kembangan': (3.021, 101.705), 'melaka': (2.189, 102.250), 'kajang': (2.993, 101.787),
       'klang': (3.044, 101.445), 'cyberjaya': (2.922, 101.651), 'putrajaya': (2.926, 101.696), 'bangi': (2.896, 101.786), 'kota-kinabalu': (5.980, 116.073)}
OWN_SITE = {'kuala-lumpur': 'https://biliksewakl.my/', 'petaling-jaya': 'https://biliksewapj.my/', 'subang-jaya': 'https://biliksewasubang.my/'}
import snapshot as SNAP, datetime as _dt
HIST = SNAP.load_all(); HDATES = sorted(HIST)
MSHORT = {'bm': ['Jan', 'Feb', 'Mac', 'Apr', 'Mei', 'Jun', 'Jul', 'Ogo', 'Sep', 'Okt', 'Nov', 'Dis'], 'en': ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']}
def dlab(iso, lang, year=False):
    d = _dt.date.fromisoformat(iso); return f'{d.day} {MSHORT[lang][d.month - 1]}' + (f' {d.year}' if year else '')
NEXT_ISO = (_dt.date.fromisoformat(ISO) + _dt.timedelta(days=7)).isoformat()
def trend(key):
    """Our own weekly record for one area/city: history, and the change in median vs the previous snapshot.
    Changes over 25% in one snapshot, or from samples under 20 listings, are held back (status 'held') until the next snapshot confirms them."""
    h = [(d, HIST[d][key]) for d in HDATES if key in HIST[d]]
    if not h or h[-1][0] != ISO: return {'hist': h, 'status': 'none'}
    if len(h) < 2: return {'hist': h, 'status': 'first'}
    (pd, p), (cd, c) = h[-2], h[-1]
    chg = (c['med'] - p['med']) / p['med'] * 100
    st = 'held' if abs(chg) > 25 or min(p['k'], c['k']) < 20 else 'ok'
    return {'hist': h, 'status': st, 'prev': pd, 'pmed': p['med'], 'cmed': c['med'], 'chg': round(chg)}
e = lambda s: html.escape(str(s), quote=True)
rm = lambda n: f'RM{n:,}'

# ---------------- strings ----------------
T = {
 'bm': dict(lang='ms-MY', rooms='bilik', rooms_on='bilik di iBilik', month='/bulan', a_month='sebulan', find='Cari bilik', all_rooms='Semua bilik', see_room='Lihat bilik', home='Utama',
    nav_rooms='Bilik', nav_prices='Harga', nav_guides='Panduan', faq='Soalan lazim', about='Tentang', skip='Langkau ke kandungan', menu='Menu', open_menu='Buka menu', crumbs='Laluan',
    h1='Bilik sewa {place},<br>dari <em>{lo}</em> sebulan', sub='{n} bilik di iBilik. Pilih bajet dan {uw}, lihat gambar dan harga, terus hubungi pemilik.',
    budget='Bajet', type='Jenis bilik', any_budget='Semua', any_type='Semua', any_unit='Semua', updated='Dikemas kini {d}',
    budgets=['Bawah RM500', 'RM500 – RM700', 'RM700 – RM1,000', 'Lebih RM1,000'], sort='Susun', newest='Terbaru', cheap='Harga: rendah ke tinggi', dear='Harga: tinggi ke rendah',
    latest_h='Bilik terbaru di {place}', latest_p='Gambar dan harga sebenar daripada iklan iBilik.', see_all='Lihat semua', may_gone='Bilik mungkin sudah disewa. Sahkan dengan pemilik di iBilik.',
    pick_h='Pilih ikut {uw}', pick_p='Bilangan bilik dan harga biasa di setiap {uw}.', all_units='Semua {uw}', mostly='kebanyakan', most_cap='Kebanyakan',
    how_h='Cara menyewa bilik', s1h='1. Senarai pendek', s1p='Tapis ikut bajet, {uw} dan jenis bilik. Pilih 2–3 bilik yang anda suka.', s2h='2. Lihat bilik dahulu', s2p='Hubungi pemilik di iBilik dan atur masa untuk melihat bilik.',
    s3h='3. Bayar selepas melihat', s3p='Semak perjanjian sewa. Bayar deposit hanya selepas anda melihat bilik.', why_h='Kenapa cari di sini',
    w1h='Bilik sebenar, dikemas kini', w1p='Setiap bilik di sini ialah iklan iBilik dengan gambar dan harga, dikemas kini setiap minggu.', w2h='Harga jelas sebelum bertanya',
    w2p='Lihat harga biasa setiap {uw} supaya anda tahu bajet sebelum menghubungi sesiapa.', w3h='Bantuan di WhatsApp', w3p='Beritahu bajet dan lokasi anda di WhatsApp, pasukan iBilik bantu carikan bilik.',
    all_q='Semua soalan', band_h='Belum jumpa bilik yang sesuai?', band_p='Lihat semua {n} bilik di {place} di iBilik, atau WhatsApp kami bajet anda.', band_ib='Lihat semua di iBilik', wa='WhatsApp kami',
    wa_short='WhatsApp', call='Telefon', ask='Tanya', wa_room='Hi iBilik, saya berminat dengan bilik ini: {t} ({p}/bulan, {loc}). {u} (dari {dom})', wa_msg='Hi iBilik, saya sedang mencari bilik sewa di {where}. Boleh bantu? (dari {dom})',
    list_h1='Bilik sewa di {place}', list_lead='{k} bilik terbaru dengan gambar dan harga. Tapis ikut bajet, {uw} dan jenis bilik.', showing='Menunjukkan {k} iklan terbaru daripada {n} bilik di {place} di iBilik ({d}). Bilik mungkin sudah disewa.',
    none='Tiada bilik sepadan di sini. Cuba bajet atau {uw} lain, atau', none_link='lihat semua {n} bilik di iBilik', more_h='Mahu lebih pilihan?', more_p='Semua {n} bilik di {place} ada di iBilik, dengan penapis lengkap.',
    count_rooms='{k} bilik', type_lead='{k} bilik terbaru {words} di {place}, dari {lo} sebulan.', filter_aria='Tapis bilik', quick='Carian pantas',
    units_h1='{UW} bilik sewa di {place}', units_lead='{c} {uw} dengan paling banyak bilik di iBilik. Tekan {uw} untuk melihat bilik dan harga.', other_units='{UW} lain di iBilik',
    units_band_h='Tak pasti {uw} mana?', units_band_p='Bandingkan harga di halaman harga, atau WhatsApp kami.',
    unit_h1='Bilik sewa {u}, dari {lo}', unit_lead='{c} bilik di iBilik. Kebanyakan {t} sebulan.', unit_latest='Bilik terbaru di {u}', unit_all='Semua {c} di iBilik',
    glance='Sekilas {u}', based='Berdasarkan {k} iklan terbaru di iBilik, {d}.', near_h='{UW} berdekatan harga', unit_faq_h='Soalan tentang {u}', unit_band_h='Lihat semua bilik di {u}', unit_band_p='{c} bilik di {u} ada di iBilik.',
    own_site='Laman khas {u}', rail_hi='{p} bilik di sini dekat stesen LRT atau KTM.', rail_lo='Sedikit sahaja bilik di sini yang dekat stesen tren; lebih sesuai jika anda berkenderaan.',
    furn='{p} bilik berperabot penuh, dan {p2} ada aircond.', dep='{p} pemilik menawarkan deposit rendah atau tiada deposit.', fem='Ada pilihan bilik khas wanita ({x}% iklan terbaru).', bath='{p} bilik ada bilik air sendiri.',
    pct=['Hampir semua', 'Kebanyakan', 'Kira-kira separuh', 'Sebahagian', 'Sedikit'], f_rail='dekat LRT/KTM', f_furn='berperabot',
    range_h='Harga sewa sebulan', cheapest='Termurah', typical='Kebanyakan', highest='Tertinggi', range_note='Daripada {k} iklan terbaru di iBilik, {d}. Butiran di <a href="{u}">halaman harga</a>.',
    q1='Berapa sewa bilik di {u}?', a1='Bilik di {u} bermula dari {lo} sebulan. Kebanyakan bilik dalam iklan terbaru berharga {t}.',
    q2='Adakah bilik di {u} dekat LRT atau KTM?', a2='{x}% iklan terbaru di {u} menyebut stesen LRT, MRT atau KTM berdekatan.',
    q3='Ada bilik wanita atau deposit rendah di {u}?', a3='{x}% iklan terbaru ialah bilik khas wanita dan {y}% menyebut deposit rendah atau tiada deposit.',
    hq1='Berapa sewa bilik di {place}?', ha1='Bilik bermula dari {lo} sebulan. Kebanyakan bilik dalam iklan terbaru berharga antara {a} dan {b}, bergantung pada {uw}.',
    hq2='{UW} mana paling banyak bilik?', ha2='{u1} ({c1} bilik), diikuti {u2} ({c2}) dan {u3} ({c3}).',
    hq3='Ada bilik khas wanita atau tanpa deposit?', ha3='Ada. Guna pilihan Wanita sahaja atau Deposit rendah dalam carian untuk melihat bilik yang sepadan.',
    hq4='Bagaimana nak hubungi pemilik bilik?', ha4='Tekan bilik yang anda suka untuk membukanya di ibilik.com dan hubungi pemilik di situ. Perlukan bantuan? <a href="{wa}">WhatsApp iBilik</a>.',
    xq=[('Berapa deposit biasa untuk bilik sewa?', 'Lazimnya sebulan sewa sebagai deposit keselamatan, kadangkala dengan deposit utiliti kecil. Ramai pemilik di iBilik mengiklankan deposit rendah atau tiada deposit.'),
        ('Adakah elektrik, air dan Wi-Fi termasuk dalam sewa?', 'Bergantung pada pemilik. Tanya sebelum melihat bilik, dan pastikan ia ditulis dalam perjanjian sewa.'),
        ('Bolehkah saya menyewa untuk tempoh pendek?', 'Sesetengah pemilik menerima sewa bulanan tanpa kontrak panjang. Nyatakan tempoh anda semasa menghubungi pemilik.'),
        ('Saya pemilik. Bagaimana menyenaraikan bilik?', 'Daftar dan iklankan bilik anda di <a href="{reg}">iBilik</a>.')],
    pr_h1='Harga bilik sewa {place}, {m}', pr_lead='Bilik bermula dari {lo} sebulan. Kebanyakan bilik antara {a} dan {b}; {lo_u} antara yang paling murah, {hi_u} paling mahal.',
    pr_lead1='Bilik bermula dari {lo} sebulan. Kebanyakan bilik dalam iklan terbaru berharga {t}.',
    th=['{UW}', 'Bilik', 'Termurah', 'Kebanyakan', 'Median', 'Dekat LRT/KTM', 'Deposit rendah', 'Wanita'], method_h='Cara angka ini dikira',
    method='Bilangan bilik dan harga termurah diambil daripada halaman lokasi iBilik pada {d}. "Kebanyakan" ialah julat separuh di tengah (persentil ke-25 hingga ke-75) dan "median" ialah harga tengah, daripada sehingga 48 iklan terbaru bagi setiap {uw}.',
    method2='Peratus ialah bahagian iklan terbaru yang menyebut ciri itu dalam tajuk atau butirannya, jadi ia anggaran, bukan semakan setiap bilik.', src='Sumber: <a href="{u}">iBilik, bilik sewa {place}</a>. Data yang sama dalam format mesin: <a href="/data/rooms.json">/data/rooms.json</a>.',
    pr_band_h='Sedia untuk melihat bilik?', pr_band_p='Lihat bilik terbaru dengan gambar, atau buka semua bilik di iBilik.',
    g_h1='Panduan menyewa bilik di {place}', g_lead='Bacaan ringkas sebelum anda menyewa.', g_rooms='Bilik untuk anda', g_more='Panduan lain',
    faq_band_h='Ada soalan lain?', faq_band_p='WhatsApp atau telefon iBilik, atau lihat bilik di iBilik.',
    ab_h1='Tentang laman ini', ab_p='Laman ini membantu anda mencari bilik sewa di {place}. Setiap bilik di sini ialah iklan di <a href="{u}">iBilik</a>, dengan gambar dan harga yang dikemas kini setiap minggu. Bilik dihubungi dan disewa terus dengan pemilik di ibilik.com.',
    ab_h2='Tentang iBilik', ab_p2='iBilik ditubuhkan pada 2013 dan kini menyenaraikan {my} bilik di seluruh Malaysia. iBilik juga mengurus lebih 900 hartanah.', ab_h3='Hubungi kami',
    f_about='Bilik sewa di {place}, daripada iklan iBilik yang dikemas kini setiap minggu. Bilik disenaraikan dan dihubungi di ibilik.com.', f_find='Cari bilik', f_other='Bandar lain', f_list='Senaraikan bilik anda',
    f_fine='Harga dan kekosongan berubah; sahkan dengan pemilik sebelum membuat bayaran. Dikemas kini {d}.', nf_h='Halaman tidak dijumpai', nf_p='Halaman ini mungkin telah dipindahkan.',
    near_btn='Guna lokasi saya', near_msg='Bandar terdekat dengan anda:', near_err='Lokasi tidak dapat dibaca. Pilih bandar di bawah.', compare_h='Bandingkan bandar',
    types=[('wanita', 'Wanita sahaja', 'khas wanita', 3), ('deposit-rendah', 'Deposit rendah', 'deposit rendah atau tiada deposit', 4), ('dekat-lrt', 'Dekat LRT/KTM', 'dekat stesen LRT atau KTM', 2),
           ('bilik-air-sendiri', 'Bilik air sendiri', 'dengan bilik air sendiri', 0), ('bawah-rm500', 'Bawah RM500', 'bawah RM500 sebulan', -1)],
    tags=['Bilik air sendiri', 'Aircond', 'Dekat LRT/KTM', 'Wanita sahaja', 'Deposit rendah', 'Perabot penuh'],
    tr_h='Trend sewa minggu ini', tr_p='Harga median setiap {uw} daripada rekod harga mingguan kami sendiri: {d} berbanding {pd}.',
    tr_first='Rekod harga mingguan', tr_first_p='Kami mula merekod harga median setiap {uw} pada {d}. Perbandingan mingguan pertama akan dipaparkan pada {nd}.',
    tr_th=['{UW}', 'Median {pd}', 'Median {d}', 'Perubahan'], tr_up='Naik {x}%', tr_dn='Turun {x}%', tr_flat='Hampir sama', tr_held='Sedang disemak*',
    tr_held_note='* Perubahan lebih 25% dalam seminggu, atau daripada kurang 20 iklan, boleh berpunca daripada sekumpulan iklan baharu dan bukan perubahan harga sebenar. Kami paparkan selepas rekod minggu berikutnya mengesahkannya.',
    tr_sum='Berbanding {pd}, median naik di {up} {uw}, turun di {dn} dan hampir sama di {fl}.', tr_fact='Median {d}: <b>{m}</b> ({c} sejak {pd})', tr_fact1='Rekod harga mingguan bermula {d}',
    tr_hist_h='Rekod harga mingguan', tr_hist_p='Median sewa sebulan setiap {uw}, direkod setiap minggu daripada iklan terbaru di iBilik. Ini rekod kami sendiri; ia bertambah setiap minggu.',
    tr_more='Lihat rekod mingguan',
    rooms_path='/bilik/', prices_path='/harga/', guides_path='/panduan/', faq_path='/soalan/', about_path='/tentang/'),
 'en': dict(lang='en-MY', rooms='rooms', rooms_on='rooms on iBilik', month='/month', a_month='a month', find='Find a room', all_rooms='All rooms', see_room='See room', home='Home',
    nav_rooms='Rooms', nav_prices='Prices', nav_guides='Guides', faq='FAQ', about='About', skip='Skip to content', menu='Menu', open_menu='Open menu', crumbs='Breadcrumb',
    h1='Rooms for rent in {place},<br>from <em>{lo}</em> a month', sub='{n} rooms on iBilik. Pick a budget and {uw}, see photos and prices, then contact the owner.',
    budget='Budget', type='Room type', any_budget='Any', any_type='Any', any_unit='Any', updated='Updated {d}',
    budgets=['Under RM500', 'RM500 – RM700', 'RM700 – RM1,000', 'Over RM1,000'], sort='Sort', newest='Newest', cheap='Price: low to high', dear='Price: high to low',
    latest_h='Latest rooms in {place}', latest_p='Real photos and prices from iBilik listings.', see_all='See all', may_gone='Rooms may already be taken. Check with the owner on iBilik.',
    pick_h='Choose by {uw}', pick_p='Room count and typical price in each {uw}.', all_units='All {uws}', mostly='mostly', most_cap='Mostly',
    how_h='How renting works', s1h='1. Shortlist', s1p='Filter by budget, {uw} and room type. Pick 2–3 rooms you like.', s2h='2. View the room first', s2p='Contact the owner on iBilik and arrange a viewing.',
    s3h='3. Pay after viewing', s3p='Check the tenancy agreement. Pay the deposit only after you have seen the room.', why_h='Why search here',
    w1h='Real rooms, kept up to date', w1p='Every room here is an iBilik listing with photos and price, refreshed every week.', w2h='Clear prices before you ask',
    w2p='See the typical price in each {uw}, so you know your budget before contacting anyone.', w3h='Help on WhatsApp', w3p='Tell us your budget and location on WhatsApp and the iBilik team will help you find a room.',
    all_q='All questions', band_h='Not found the right room yet?', band_p='See all {n} rooms in {place} on iBilik, or WhatsApp us your budget.', band_ib='See all on iBilik', wa='WhatsApp us',
    wa_short='WhatsApp', call='Call', ask='Ask', wa_room="Hi iBilik, I'm interested in this room: {t} ({p}/month, {loc}). {u} (from {dom})", wa_msg="Hi iBilik, I'm looking for a room to rent in {where}. Can you help? (from {dom})",
    list_h1='Rooms for rent in {place}', list_lead='{k} latest rooms with photos and prices. Filter by budget, {uw} and room type.', showing='Showing the {k} latest listings out of {n} rooms in {place} on iBilik ({d}). Rooms may already be taken.',
    none='No rooms match here. Try another budget or {uw}, or', none_link='see all {n} rooms on iBilik', more_h='Want more choice?', more_p='All {n} rooms in {place} are on iBilik, with full filters.',
    count_rooms='{k} rooms', type_lead='{k} latest rooms {words} in {place}, from {lo} a month.', filter_aria='Filter rooms', quick='Quick search',
    units_h1='Room rental {uws} in {place}', units_lead='The {c} {uws} with the most rooms on iBilik. Tap one to see its rooms and prices.', other_units='Other {uws} on iBilik',
    units_band_h='Not sure which {uw}?', units_band_p='Compare prices on the prices page, or WhatsApp us.',
    unit_h1='Rooms for rent in {u}, from {lo}', unit_lead='{c} rooms on iBilik. Mostly {t} a month.', unit_latest='Latest rooms in {u}', unit_all='All {c} on iBilik',
    glance='{u} at a glance', based='Based on the {k} latest listings on iBilik, {d}.', near_h='{UWS} at a similar price', unit_faq_h='Questions about {u}', unit_band_h='See all rooms in {u}', unit_band_p='{c} rooms in {u} are on iBilik.',
    own_site='Dedicated {u} site', rail_hi='{p} of the rooms here are near an LRT or KTM station.', rail_lo='Few rooms here are near a train station; it suits renters with their own transport.',
    furn='{p} of the rooms are fully furnished, and {p2} have air-con.', dep='{p} of owners offer a low or zero deposit.', fem='There are female-only rooms ({x}% of the latest listings).', bath='{p} of the rooms have a private bathroom.',
    pct=['Almost all', 'Most', 'About half', 'Some', 'A few'], f_rail='near LRT/KTM', f_furn='furnished',
    range_h='Monthly rent', cheapest='Cheapest', typical='Mostly', highest='Highest', range_note='From the {k} latest listings on iBilik, {d}. Details on the <a href="{u}">prices page</a>.',
    q1='How much is a room in {u}?', a1='Rooms in {u} start from {lo} a month. Most rooms in the latest listings cost {t}.',
    q2='Are rooms in {u} near LRT or KTM?', a2='{x}% of the latest listings in {u} mention a nearby LRT, MRT or KTM station.',
    q3='Are there female-only or low-deposit rooms in {u}?', a3='{x}% of the latest listings are female-only and {y}% mention a low or zero deposit.',
    hq1='How much is a room in {place}?', ha1='Rooms start from {lo} a month. Most rooms in the latest listings cost between {a} and {b}, depending on the {uw}.',
    hq2='Which {uw} has the most rooms?', ha2='{u1} ({c1} rooms), followed by {u2} ({c2}) and {u3} ({c3}).',
    hq3='Are there female-only or no-deposit rooms?', ha3='Yes. Use Female only or Low deposit in the search to see matching rooms.',
    hq4='How do I contact the owner?', ha4='Tap a room to open it on ibilik.com and contact the owner there. Need help? <a href="{wa}">WhatsApp iBilik</a>.',
    xq=[('How much deposit is normal?', 'Usually one month of rent as a security deposit, sometimes with a small utility deposit. Many owners on iBilik advertise a low or zero deposit.'),
        ('Are electricity, water and Wi-Fi included?', 'It depends on the owner. Ask before the viewing and make sure it is written in the tenancy agreement.'),
        ('Can I rent for a short period?', 'Some owners accept month-to-month rent without a long contract. Mention your stay length when you contact the owner.'),
        ('I am an owner. How do I list a room?', 'Register and list your room on <a href="{reg}">iBilik</a>.')],
    pr_h1='Room rental prices in {place}, {m}', pr_lead='Rooms start from {lo} a month. Most rooms cost between {a} and {b}; {lo_u} is among the cheapest and {hi_u} the most expensive.',
    pr_lead1='Rooms start from {lo} a month. Most rooms in the latest listings cost {t}.',
    th=['{UW}', 'Rooms', 'Cheapest', 'Mostly', 'Median', 'Near LRT/KTM', 'Low deposit', 'Female'], method_h='How these figures are worked out',
    method='Room counts and the cheapest rent come from iBilik location pages on {d}. "Mostly" is the middle half of prices (25th to 75th percentile) and "median" the middle price, from up to 48 latest listings per {uw}.',
    method2='Percentages are the share of the latest listings that mention the feature in the title or details, so they are estimates, not a check of every room.', src='Source: <a href="{u}">iBilik, rooms for rent in {place}</a>. The same data, machine-readable: <a href="/data/rooms.json">/data/rooms.json</a>.',
    pr_band_h='Ready to see rooms?', pr_band_p='Browse the latest rooms with photos, or open all rooms on iBilik.',
    g_h1='Guides to renting a room in {place}', g_lead='Short reads before you rent.', g_rooms='Rooms for you', g_more='More guides',
    faq_band_h='Another question?', faq_band_p='WhatsApp or call iBilik, or browse rooms on iBilik.',
    ab_h1='About this site', ab_p='This site helps you find a room to rent in {place}. Every room here is a listing on <a href="{u}">iBilik</a>, with photos and prices refreshed every week. You contact and rent directly from the owner on ibilik.com.',
    ab_h2='About iBilik', ab_p2='iBilik was founded in 2013 and now lists {my} rooms across Malaysia. iBilik also manages more than 900 properties.', ab_h3='Contact us',
    f_about='Rooms for rent in {place}, from iBilik listings refreshed every week. Rooms are listed and contacted on ibilik.com.', f_find='Find a room', f_other='Other cities', f_list='List your room',
    f_fine='Prices and availability change; confirm with the owner before paying. Updated {d}.', nf_h='Page not found', nf_p='This page may have moved.',
    near_btn='Use my location', near_msg='Nearest city to you:', near_err='Could not read your location. Choose a city below.', compare_h='Compare cities',
    types=[('female-only', 'Female only', 'for women only', 3), ('low-deposit', 'Low deposit', 'with a low or zero deposit', 4), ('near-lrt', 'Near LRT/KTM', 'near an LRT or KTM station', 2),
           ('private-bathroom', 'Private bathroom', 'with a private bathroom', 0), ('under-rm500', 'Under RM500', 'under RM500 a month', -1)],
    tags=['Private bathroom', 'Air-con', 'Near LRT/KTM', 'Female only', 'Low deposit', 'Fully furnished'],
    tr_h='Rent trend this week', tr_p='Median rent per {uw} from our own weekly price record: {d} compared with {pd}.',
    tr_first='Weekly price record', tr_first_p='We started recording the median rent for each {uw} on {d}. The first week-on-week comparison appears on {nd}.',
    tr_th=['{UW}', 'Median {pd}', 'Median {d}', 'Change'], tr_up='Up {x}%', tr_dn='Down {x}%', tr_flat='About the same', tr_held='Under review*',
    tr_held_note='* A change of more than 25% in a week, or one based on fewer than 20 listings, can come from a batch of new listings rather than a real price move. We show it once the next weekly record confirms it.',
    tr_sum='Compared with {pd}, the median rose in {up} {uws}, fell in {dn} and stayed about the same in {fl}.', tr_fact='Median {d}: <b>{m}</b> ({c} since {pd})', tr_fact1='Weekly price record started {d}',
    tr_hist_h='Weekly price record', tr_hist_p='Median monthly rent per {uw}, recorded every week from the latest listings on iBilik. This is our own record; it grows every week.',
    tr_more='See the weekly record',
    rooms_path='/rooms/', prices_path='/prices/', guides_path='/guides/', faq_path='/faq/', about_path='/about/'),
}
TAG_ORDER = [3, 4, 2, 0, 5, 1]
TAG_KEYS = ['bath', 'ac', 'rail', 'female', 'dep', 'furn']

ACR = {'Lrt', 'Ktm', 'Mrt', 'Brt', 'Ac', 'Ss', 'Usj', 'Uitm', 'Msu', 'Mmu', 'Wifi', 'Rm', 'Klia', 'Kl', 'Ttdi', 'Pj', 'Sek', 'Ioi', 'Jb', 'Kk', 'Ciq', 'Uep', 'Apu', 'Ucsi', 'Upm', 'Ukm', 'Utm', 'Usm', 'Mrt2'}
def nice(t):
    letters = [c for c in t if c.isalpha()]
    if letters and sum(c.isupper() for c in letters) / len(letters) > .6:
        t = ' '.join(w.capitalize() for w in t.lower().split())
    t = ' '.join(w.upper() if w.strip('(),.') in ACR else w for w in t.split())
    t = t.strip(' ,.-')
    return t[:1].upper() + t[1:]

# ---------------- icons ----------------
I = {
 'search': '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" aria-hidden="true"><circle cx="11" cy="11" r="7"/><path d="M20 20l-4-4"/></svg>',
 'phone': '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M5 4h4l2 5-2.5 1.5a11 11 0 0 0 5 5L15 13l5 2v4a2 2 0 0 1-2 2A16 16 0 0 1 3 6a2 2 0 0 1 2-2"/></svg>',
 'pin': '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M12 21s-7-6.1-7-11.5a7 7 0 0 1 14 0C19 14.9 12 21 12 21z"/><circle cx="12" cy="9.5" r="2.5"/></svg>',
 'arrow': '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M5 12h14M13 6l6 6-6 6"/></svg>',
 'menu': '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" aria-hidden="true"><path d="M4 7h16M4 12h16M4 17h16"/></svg>',
 's1': '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><circle cx="11" cy="11" r="7"/><path d="M20 20l-4-4M8 11h6"/></svg>',
 's2': '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M3 11l9-7 9 7v9a1 1 0 0 1-1 1h-5v-6H9v6H4a1 1 0 0 1-1-1z"/></svg>',
 's3': '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 12l5 5L20 6"/></svg>',
 'fresh': '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><path d="M20 12a8 8 0 1 1-2.3-5.7M20 4v5h-5"/></svg>',
 'eye': '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M2 12s3.5-7 10-7 10 7 10 7-3.5 7-10 7S2 12 2 12z"/><circle cx="12" cy="12" r="3"/></svg>',
 'chat': '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round" aria-hidden="true"><path d="M4 5h16v11H9l-5 4z"/></svg>',
 'loc': '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><circle cx="12" cy="12" r="4"/><path d="M12 2v3M12 19v3M2 12h3M19 12h3"/></svg>',
 'wa': '<svg viewBox="0 0 32 32" aria-hidden="true"><path fill="currentColor" d="M16 3C8.8 3 3 8.7 3 15.8c0 2.5.7 4.9 2 7L3 29l6.4-2c2 1.1 4.3 1.7 6.6 1.7 7.2 0 13-5.7 13-12.8S23.2 3 16 3zm0 23.4c-2.1 0-4.1-.6-5.9-1.7l-.4-.3-3.8 1.2 1.2-3.7-.3-.4c-1.2-1.8-1.9-3.9-1.9-6.1C4.9 9.8 9.9 5 16 5s11.1 4.8 11.1 10.6S22.1 26.4 16 26.4zm6.1-7.9c-.3-.2-2-1-2.3-1.1-.3-.1-.5-.2-.8.2-.2.3-.9 1.1-1.1 1.3-.2.2-.4.3-.7.1-.3-.2-1.4-.5-2.7-1.6-1-.9-1.7-2-1.9-2.3-.2-.3 0-.5.1-.7l.5-.6c.2-.2.2-.4.3-.6.1-.2 0-.5 0-.6l-1-2.5c-.3-.7-.5-.6-.8-.6h-.6c-.2 0-.6.1-.9.4-.3.3-1.2 1.1-1.2 2.7 0 1.6 1.2 3.2 1.3 3.4.2.2 2.3 3.5 5.6 4.9.8.3 1.4.5 1.9.7.8.2 1.5.2 2.1.1.6-.1 2-.8 2.2-1.6.3-.8.3-1.4.2-1.6-.1-.1-.3-.2-.6-.3z"/></svg>',
}

CSS = open(f'{ROOT}/style_base.css').read() + r"""
.wa-fab{position:fixed;right:16px;bottom:88px;z-index:60;display:inline-flex;align-items:center;gap:10px;height:58px;padding:0 18px 0 16px;border-radius:999px;background:#25d366;color:#fff;text-decoration:none;font:600 16px/1 Poppins,sans-serif;box-shadow:0 10px 28px rgba(0,0,0,.25)}
.wa-fab svg{width:30px;height:30px;flex:none}.wa-fab:hover{background:#1ebe5a}.wa-fab span{display:none}@media(min-width:900px){.wa-fab{bottom:24px;right:24px}.wa-fab span{display:inline}}
@media(max-width:899px){.wa-fab{width:58px;padding:0;justify-content:center}}
.btn.wa{background:#25d366;color:#fff}.btn.wa:hover{background:#1ebe5a}.btn.wa svg{width:22px;height:22px}
.hero.img{background-size:cover;background-position:center}
.chg{font-weight:600;white-space:nowrap}.chg.up{color:#b42318}.chg.dn{color:#067647}.chg.fl{color:#475467}#rekod table.pt th[scope=col]{white-space:nowrap}#rekod table.pt th[scope=row]{position:sticky;left:0;background:#fff;z-index:1}table.pt.tr{min-width:0}table.pt.tr thead th:not(:first-child){text-align:right}@media(max-width:559px){table.pt.tr th,table.pt.tr td{padding-left:8px;padding-right:8px;font-size:14px}table.pt.tr thead th{font-size:11px}.chg{white-space:normal}}
.near{margin-top:14px;display:flex;flex-wrap:wrap;gap:10px;align-items:center}.near .btn{min-height:44px;background:#fff;color:var(--b)}.near .btn:hover{background:var(--sky)}.near p{color:#fff;font-weight:500}
.card{position:relative}.card .cl{color:inherit;text-decoration:none}.card .cl::after{content:"";position:absolute;inset:0;z-index:1}.card:focus-within{box-shadow:0 0 0 3px var(--y)}.acts2{margin-top:auto;padding-top:6px;display:flex;align-items:center;justify-content:space-between;gap:8px}.acts2 .go{margin:0;padding:0}.ask{position:relative;z-index:2;display:inline-flex;align-items:center;gap:6px;min-height:36px;padding:0 12px;border-radius:999px;background:#25d366;color:#fff;font-weight:600;font-size:14px;text-decoration:none}.ask:hover{background:#1ebe5a}.ask svg{width:18px;height:18px}
@media(max-width:559px){.grid .card .acts2{display:flex}.grid .card .acts2 .go{display:none}.ask{min-height:34px;padding:0 10px;font-size:13.5px}}
.ac .km{position:absolute;top:10px;left:10px;background:var(--y);color:var(--ink);font-weight:700;font-size:13px;border-radius:999px;padding:3px 10px}
"""

# ---------------- site build ----------------
def build(cfg):
    L = T[cfg['lang']]; lang = cfg['lang']; DOM = cfg['dom']; GA = cfg['ga']; PLACE = cfg['place']; UW, UWS = cfg['uw'], cfg['uws']
    OUT = f'{ROOT}/out_v2/{DOM}'; OLD = f'{ROOT}/out/{DOM}'
    HOST = cfg.get('host') or DOM   # public address: the Netlify address until the site's own domain is attached
    U = lambda p: f'https://{HOST}{p}'
    def utm(u):
        if 'ibilik.com' not in u: return u
        return u + ('&' if '?' in u else '?') + f'utm_source={DOM}&utm_medium=matrix_site&utm_campaign=ibilik'
    IB_ALL = utm(cfg['ib_all'])
    IB_REG = utm('https://www.ibilik.com/register')
    ib_room = lambda p: utm(f'https://www.ibilik.com/room-rentals/{p}')
    def wa(where=None): return f'https://wa.me/{WA_NUM}?text=' + urllib.parse.quote(L['wa_msg'].format(where=where or PLACE, dom=DOM))
    fmt = lambda s, **k: s.format(uw=UW, uws=UWS, UW=UW[:1].upper() + UW[1:], UWS=UWS[:1].upper() + UWS[1:], place=PLACE, **k)
    units = cfg['units']; N, LO = cfg['n'], cfg['lo']
    UNIT_BASE = cfg['unit_base']
    rooms = cfg['rooms']
    RP, PP, GP, FP, AP = L['rooms_path'], L['prices_path'], L['guides_path'], L['faq_path'], L['about_path']
    PAGES = []
    if os.path.exists(OUT): shutil.rmtree(OUT)
    os.makedirs(OUT + '/img')
    for f in ['logo.png', 'logo-white.png', 'favicon.png']: shutil.copy(f'{OLD}/img/{f}', f'{OUT}/img/{f}')
    hero_bg = None
    if os.path.exists(f'{OLD}/img/hero.webp'):
        shutil.copy(f'{OLD}/img/hero.webp', f'{OUT}/img/hero.webp'); hero_bg = '/img/hero.webp'
    for u in units:
        ph = f'{OLD}/img/area-{u["src"]}.webp'
        if os.path.exists(ph): shutil.copy(ph, f'{OUT}/img/area-{u["src"]}.webp'); u['img'] = f'/img/area-{u["src"]}.webp'
        else: u['img'] = f'/p/{u["rooms"][0]["img"]}' if u['rooms'] else None
    types = [t for t in L['types'] if len([r for r in rooms if tmatch(r, t)]) >= 6]
    pct = lambda p: L['pct'][0] if p >= 85 else L['pct'][1] if p >= 60 else L['pct'][2] if p >= 40 else L['pct'][3] if p >= 20 else L['pct'][4]
    typical = lambda q: f'{rm(q[1])} – {rm(q[3])}'
    has = lambda r, i: r['bits'] >> i & 1
    def loc(r): return r['uname'] if cfg['kind'] in ('nation', 'cluster') else f'{r["uname"]}, {PLACE}'
    for u in units: u['tr'] = trend(u.get('key', ''))
    def chg_txt(t, cls=True):
        if t['status'] == 'held': return L['tr_held']
        x = t['chg']; txt = L['tr_flat'] if abs(x) < 1 else (L['tr_up'] if x > 0 else L['tr_dn']).format(x=abs(x))
        return f'<span class="chg {"up" if x >= 1 else "dn" if x <= -1 else "fl"}">{txt}</span>' if cls else txt
    def trend_section(soft=False):
        if not units: return ''
        tu = [u for u in units if u['tr']['status'] in ('ok', 'held')]
        sc = ' class="soft"' if soft else ''
        if not tu:
            return (f'<section{sc}><div class="w"><div class="sh"><div><h2>{L["tr_first"]}</h2><p>{fmt(L["tr_first_p"], d=dlab(ISO, lang, True), nd=dlab(NEXT_ISO, lang, True))}</p></div>'
                    f'<a class="more" href="{PP}#rekod">{L["tr_more"]} {I["arrow"]}</a></div></div></section>')
        pds = [u['tr']['prev'] for u in tu]; pd = max(set(pds), key=pds.count)
        ok = [u['tr']['chg'] for u in tu if u['tr']['status'] == 'ok']
        summ = fmt(L['tr_sum'], pd=dlab(pd, lang), up=sum(x >= 1 for x in ok), dn=sum(x <= -1 for x in ok), fl=sum(abs(x) < 1 for x in ok))
        th = L['tr_th']
        rows = ''.join(f'<tr><th scope="row"><a href="{UNIT_BASE}{u["slug"]}/">{e(u["name"])}</a></th><td class="n">{rm(u["tr"]["pmed"])}</td><td class="n">{rm(u["tr"]["cmed"])}</td><td class="n">{chg_txt(u["tr"])}</td></tr>' for u in tu)
        held = any(u['tr']['status'] == 'held' for u in tu)
        return (f'<section{sc} id="trend"><div class="w"><div class="sh"><div><h2>{L["tr_h"]}</h2><p>{fmt(L["tr_p"], d=dlab(ISO, lang), pd=dlab(pd, lang))} {summ}</p></div>'
                f'<a class="more" href="{PP}#rekod">{L["tr_more"]} {I["arrow"]}</a></div>'
                f'<div class="tw"><table class="pt tr"><thead><tr>' + ''.join(f'<th scope="col">{fmt(h, d=dlab(ISO, lang), pd=dlab(pd, lang))}</th>' for h in th) + f'</tr></thead><tbody>{rows}</tbody></table></div>'
                + (f'<p class="note">{L["tr_held_note"]}</p>' if held else '') + '</div></section>')
    def history_section():
        if not units: return ''
        ds = [d for d in HDATES if d <= ISO and any(u.get('key') in HIST[d] for u in units)][-8:]
        head = ''.join(f'<th scope="col">{dlab(d, lang, d == ds[0])}</th>' for d in ds)
        rows = ''.join(f'<tr><th scope="row"><a href="{UNIT_BASE}{u["slug"]}/">{e(u["name"])}</a></th>' + ''.join(f'<td class="n">{rm(HIST[d][u["key"]]["med"]) if u.get("key") in HIST[d] else "–"}{"*" if d == ISO and u["tr"]["status"] == "held" else ""}</td>' for d in ds) + '</tr>' for u in units)
        extra = '' if len(ds) > 1 else f'<p class="note">{fmt(L["tr_first_p"], d=dlab(ISO, lang, True), nd=dlab(NEXT_ISO, lang, True))}</p>'
        held = any(u['tr']['status'] == 'held' for u in units)
        return (f'<section class="soft" id="rekod"><div class="w"><div class="sh"><div><h2>{L["tr_hist_h"]}</h2><p>{fmt(L["tr_hist_p"])}</p></div></div>'
                f'<div class="tw"><table class="pt"><thead><tr><th scope="col">{fmt(L["tr_th"][0])}</th>{head}</tr></thead><tbody>{rows}</tbody></table></div>{extra}'
                + (f'<p class="note">{L["tr_held_note"]}</p>' if held else '') + '</div></section>')

    ORG = {'@type': 'Organization', '@id': 'https://www.ibilik.com/#organization', 'name': 'iBilik', 'legalName': 'iBilik Tech Sdn Bhd', 'url': 'https://www.ibilik.com/', 'email': 'info@ibilik.com',
           'telephone': '+603-3359 5877', 'foundingDate': '2013',
           'contactPoint': {'@type': 'ContactPoint', 'contactType': 'customer service', 'telephone': '+60-11-2703 3990', 'availableLanguage': ['ms', 'en']},
           'address': {'@type': 'PostalAddress', 'streetAddress': 'No 65, Jalan Raja Bot, Kawasan 18', 'addressLocality': 'Klang', 'postalCode': '41400', 'addressRegion': 'Selangor', 'addressCountry': 'MY'},
           'sameAs': ['https://www.facebook.com/iBilik.Official', 'https://www.instagram.com/ibilik.official/', 'https://www.tiktok.com/@ibilik.com', 'https://x.com/ibilik_com']}
    NAV = [(L['nav_rooms'], RP)] + ([(UWS[:1].upper() + UWS[1:], UNIT_BASE)] if units else []) + [(L['nav_prices'], PP), (L['nav_guides'], GP)]
    OTHER = [(n, u) for n, u in cfg['other'] if DOM not in u]
    GA_JS = (f'<script async src="https://www.googletagmanager.com/gtag/js?id={GA}"></script><script>window.dataLayer=window.dataLayer||[];function gtag(){{dataLayer.push(arguments)}}gtag("js",new Date());gtag("config","{GA}");'
             'document.addEventListener("click",function(v){var a=v.target.closest("a[data-cta]");if(!a)return;var h=a.getAttribute("href")||"";'
             'gtag("event",/^tel:/.test(h)?"phone_click":(/wa\\.me/.test(h)?"whatsapp_click":(/room-rentals\\/[0-9a-f-]{36}/.test(h)?"room_click":"cta_click")),{cta:a.dataset.cta,link_url:a.href});});</script>')
    FONT = '<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin><link href="https://fonts.googleapis.com/css2?family=Poppins:wght@400;500;600;700&display=swap" rel="stylesheet">'
    ld = lambda *objs: ''.join(f'<script type="application/ld+json">{json.dumps(o, ensure_ascii=False)}</script>' for o in objs if o)

    def page(path, title, desc, body, crumbs=(), extra_ld=(), active=None, img=None, where=None):
        crumbs = [(L['home'], '/')] + list(crumbs)
        bc = {'@context': 'https://schema.org', '@type': 'BreadcrumbList', 'itemListElement': [{'@type': 'ListItem', 'position': i + 1, 'name': n, 'item': U(u)} for i, (n, u) in enumerate(crumbs)]}
        wp = {'@context': 'https://schema.org', '@type': 'WebPage', '@id': U(path) + '#webpage', 'url': U(path), 'name': title, 'description': desc, 'inLanguage': L['lang'], 'dateModified': ISO,
              'isPartOf': {'@type': 'WebSite', '@id': U('/') + '#website'}, 'publisher': {'@id': ORG['@id']}}
        site = {'@context': 'https://schema.org', '@type': 'WebSite', '@id': U('/') + '#website', 'url': U('/'), 'name': cfg['brand'], 'inLanguage': L['lang'], 'publisher': {'@id': ORG['@id']}} if path == '/' else None
        org = dict({'@context': 'https://schema.org'}, **ORG) if path in ('/', AP) else None
        nav = ''.join(f'<a href="{u}"{" aria-current=page" if active == u else ""}>{n}</a>' for n, u in NAV)
        mnav = nav + f'<a href="{FP}">{L["faq"]}</a><a href="{e(wa(where))}" data-cta="menu_whatsapp">WhatsApp</a><a href="tel:{PHONE}" data-cta="menu_phone">{L["call"]} {PHONE_TXT}</a>'
        og = f'<meta property="og:image" content="https://{HOST}{e(img)}">' if img else ''
        doc = f'''<!DOCTYPE html><html lang="{L['lang']}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>{e(title)}</title><meta name="description" content="{e(desc)}"><link rel="canonical" href="{U(path)}"><meta name="robots" content="index,follow,max-image-preview:large">
<meta property="og:type" content="website"><meta property="og:site_name" content="{e(cfg['brand'])}"><meta property="og:title" content="{e(title)}"><meta property="og:description" content="{e(desc)}"><meta property="og:url" content="{U(path)}">{og}
<meta name="theme-color" content="#2b74bb"><link rel="icon" href="/img/favicon.png"><link rel="alternate" type="text/plain" href="/llms.txt" title="llms.txt">{FONT}{GA_JS}<style>{CSS}</style>
{ld(wp, site, org, bc, *extra_ld)}</head><body><a class="skip" href="#main">{L['skip']}</a>
<header class="hd"><div class="w"><a class="logo" href="/" aria-label="{e(cfg['brand'])}"><img src="/img/logo.png" alt="iBilik" width="120" height="34"></a>
<nav class="mn" aria-label="{L['menu']}">{nav}</nav><a class="btn" data-cta="header" href="{RP}">{I['search']}{L['find']}</a>
<details class="mm"><summary aria-label="{L['open_menu']}">{I['menu']}</summary><nav aria-label="{L['menu']}">{mnav}</nav></details></div></header>
<main id="main">{body}</main>
<footer><div class="w"><div class="cols"><div class="co"><a class="lg" href="/"><img src="/img/logo-white.png" alt="iBilik" width="112" height="32" loading="lazy"></a>
<p>{fmt(L['f_about'])}</p>
<p style="margin-top:10px">iBilik Tech Sdn Bhd (1382832-P)<br>No 65, Jalan Raja Bot, Kawasan 18, 41400 Klang, Selangor<br>WhatsApp <a href="{e(wa(where))}" data-cta="footer_whatsapp">011-2703 3990</a> · <a href="tel:{PHONE}" data-cta="footer_phone">{PHONE_TXT}</a><br><a href="mailto:info@ibilik.com">info@ibilik.com</a></p></div>
<div><h3>{UWS[:1].upper() + UWS[1:] if units else L['f_find']}</h3><ul>{"".join(f'<li><a href="{UNIT_BASE}{u["slug"]}/">{e(u["name"])}</a></li>' for u in units) if units else "".join(f'<li><a href="{RP}{s}/">{e(l)}</a></li>' for s, l, _, _ in types)}</ul></div>
<div><h3>{L['f_find']}</h3><ul><li><a href="{RP}">{L['all_rooms']}</a></li>{"".join(f'<li><a href="{RP}{s}/">{e(l)}</a></li>' for s, l, _, _ in types) if units else ""}<li><a href="{PP}">{L['nav_prices']}</a></li><li><a href="{GP}">{L['nav_guides']}</a></li><li><a href="{FP}">{L['faq']}</a></li><li><a href="{AP}">{L['about']}</a></li><li><a href="{e(IB_REG)}" data-cta="footer_list">{L['f_list']}</a></li></ul></div>
<div><h3>{L['nav_guides']}</h3><ul>{"".join(f'<li><a href="{GP}{s}/">{e(t)}</a></li>' for s, t, d, _ in G)}</ul></div></div>
<p class="fine">{L['f_fine'].format(d=DATE[lang])}</p></div></footer>
<a class="wa-fab" data-cta="whatsapp_float" href="{e(wa(where))}" aria-label="WhatsApp iBilik">{I['wa']}<span>WhatsApp</span></a>
<div class="abar"><a class="btn" data-cta="bar_search" href="{RP}">{I['search']}{L['find']}</a><a class="btn o" data-cta="bar_phone" href="tel:{PHONE}">{I['phone']}{L['call']} iBilik</a></div>
</body></html>'''
        fp = OUT + path + ('index.html' if path.endswith('/') else '')
        os.makedirs(os.path.dirname(fp), exist_ok=True)
        open(fp, 'w').write(doc)
        if path != '/404.html': PAGES.append(path)

    def card(r, cta='room_card', eager=False):
        tg = ''.join(f'<span class="tag">{e(L["tags"][i])}</span>' for i in [i for i in TAG_ORDER if has(r, i)][:3])
        b = '500' if r['price'] < 500 else ('700' if r['price'] <= 700 else ('1000' if r['price'] <= 1000 else '1001'))
        t = ' '.join(TAG_KEYS[i] for i in range(6) if has(r, i))
        ask = f'https://wa.me/{WA_NUM}?text=' + urllib.parse.quote(L['wa_room'].format(t=r['title'], p=rm(r['price']), loc=loc(r), u=ib_room(r['path']).split('?')[0], dom=DOM))
        return (f'<article class="card" data-p="{r["price"]}" data-a="{r["unit"]}" data-t="{t}" data-b="{b}" data-r="{r["rank"]}">'
                f'<div class="ph"><img src="/p/{e(r["img"])}" alt="{e(r["title"])}" width="640" height="480" loading="{"eager" if eager else "lazy"}" decoding="async"><span class="pr">{rm(r["price"])}<small>{L["month"]}</small></span></div>'
                f'<div class="bd"><h3><a class="cl" data-cta="{cta}" href="{e(ib_room(r["path"]))}">{e(r["title"])}</a></h3><div class="ar">{I["pin"]}{e(loc(r))}</div><div class="tags">{tg}</div>'
                f'<div class="acts2"><span class="go">{L["see_room"]} {I["arrow"]}</span><a class="ask" data-cta="{cta}_whatsapp" href="{e(ask)}" aria-label="{e(L["ask"])}: {e(r["title"])}">{I["wa"]}{L["ask"]}</a></div></div></article>')

    def itemlist(name, rs):
        return {'@context': 'https://schema.org', '@type': 'ItemList', 'name': name, 'numberOfItems': len(rs),
                'itemListElement': [{'@type': 'ListItem', 'position': i + 1, 'item': {'@type': 'Offer', 'name': r['title'], 'url': ib_room(r['path']).split('?')[0], 'price': r['price'], 'priceCurrency': 'MYR',
                                     'priceSpecification': {'@type': 'UnitPriceSpecification', 'price': r['price'], 'priceCurrency': 'MYR', 'unitText': 'MONTH'},
                                     'image': f'https://{HOST}/p/{r["img"]}', 'areaServed': loc(r), 'seller': {'@id': ORG['@id']}}} for i, r in enumerate(rs)]}
    faq_html = lambda qs: '<div class="faq">' + ''.join(f'<details><summary>{e(q)}</summary><p>{a}</p></details>' for q, a in qs) + '</div>'
    faq_ld = lambda qs: {'@context': 'https://schema.org', '@type': 'FAQPage', 'mainEntity': [{'@type': 'Question', 'name': q, 'acceptedAnswer': {'@type': 'Answer', 'text': re.sub('<[^>]+>', '', a)}} for q, a in qs]}
    def band(h, p, url=None, where=None):
        return (f'<section><div class="w"><div class="band"><div><h2>{e(h)}</h2><p>{e(p)}</p></div><div class="acts">'
                f'<a class="btn wa" data-cta="band_whatsapp" href="{e(wa(where))}">{I["wa"]}{L["wa"]}</a><a class="btn o" style="background:transparent;color:#fff;box-shadow:inset 0 0 0 2px #fff" data-cta="band_ibilik" href="{e(url or IB_ALL)}">{L["band_ib"]} {I["arrow"]}</a></div></div></div></section>')
    def crumbs_html(cr):
        cr = [(L['home'], '/')] + cr
        return f'<nav class="crumbs" aria-label="{L["crumbs"]}">' + ' › '.join(f'<a href="{u}">{e(n)}</a>' for n, u in cr[:-1]) + f' › <span aria-current="page">{e(cr[-1][0])}</span></nav>'
    def latest(n, pool=None):
        pool = pool if pool is not None else rooms
        by = {}
        for r in sorted(pool, key=lambda r: r['rank']): by.setdefault(r['unit'], []).append(r)
        order = [u['slug'] for u in units] or list(by)
        out, i = [], 0
        while len(out) < n and any(i < len(v) for v in by.values()):
            for a in order:
                v = by.get(a, [])
                if i < len(v) and len(out) < n: out.append(v[i])
            i += 1
        return out
    def chips(light=False, current=None):
        return f'<nav class="chips{" lt" if light else ""}" aria-label="{L["quick"]}">' + ''.join(f'<a class="chip" href="{RP}{s}/"{" aria-current=page" if current == f"{RP}{s}/" else ""}>{e(l)}</a>' for s, l, _, _ in types) + '</nav>'
    tsel = lambda pre=None: ''.join(f'<option value="{TAG_KEYS[i]}"{" selected" if pre == TAG_KEYS[i] else ""}>{e(L["tags"][i])}</option>' for i in [3, 4, 2, 0, 5])
    bsel = lambda pre=None: f'<option value="">{L["any_budget"]}</option>' + ''.join(f'<option value="{v}"{" selected" if pre == "b" + v else ""}>{e(l)}</option>' for v, l in zip(['500', '700', '1000', '1001'], L['budgets']))
    usel = lambda pre=None: (f'<option value="">{fmt(L["any_unit"])}</option>' + ''.join(f'<option value="{u["slug"]}"{" selected" if pre == u["slug"] else ""}>{e(u["name"])}</option>' for u in units))
    def find_form():
        uf = f'<div><label for="f-a">{UW[:1].upper() + UW[1:]}</label><select id="f-a" name="u">{usel()}</select></div>' if units else ''
        return (f'<form class="find" action="{RP}" method="get" role="search"><div><label for="f-b">{L["budget"]}</label><select id="f-b" name="b">{bsel()}</select></div>{uf}'
                f'<div{" class=hm" if units else ""}><label for="f-t">{L["type"]}</label><select id="f-t" name="t"><option value="">{L["any_type"]}</option>{tsel()}</select></div>'
                f'<button class="btn" type="submit" data-cta="hero_search">{I["search"]}{L["find"]}</button></form>')
    def ucard(u, extra=''):
        im = f'<img src="{e(u["img"])}" alt="{e(u["name"])}" width="480" height="600" loading="lazy" decoding="async">' if u['img'] else ''
        geo = f' data-lat="{GEO[u["src"]][0]}" data-lng="{GEO[u["src"]][1]}"' if cfg.get('nearme') and u['src'] in GEO else ''
        return (f'<a class="ac" href="{UNIT_BASE}{u["slug"]}/"{geo}>{im}<div class="ov"><b>{e(u["name"])}</b><span>{u["count"]:,} {L["rooms"]} · {L["mostly"]} {typical(u["q"])}</span></div>{extra}</a>')
    def rangebar(q, lo, k, label):
        q = list(q); q[0] = min(q[0], lo) if lo else q[0]; a, hi = q[0], q[4]; span = max(hi - a, 1); X = lambda v: 100 * (v - a) / span
        return (f'<div class="range" role="img" aria-label="{e(label)}: {L["cheapest"]} {rm(q[0])}, {L["typical"]} {typical(q)}, {L["highest"]} {rm(q[4])}"><b>{L["range_h"]}</b><div class="bar"><div class="mid" style="left:{X(q[1]):.1f}%;width:{max(X(q[3]) - X(q[1]), 2):.1f}%"></div>'
                f'<span class="lab bt" style="left:0%;transform:none">{L["cheapest"]}<b>{rm(q[0])}</b></span><span class="lab t" style="left:{min(max((X(q[1]) + X(q[3])) / 2, 18), 82):.1f}%">{L["typical"]}<b>{typical(q)}</b></span><span class="lab bt" style="right:0;left:auto;transform:none;text-align:right">{L["highest"]}<b>{rm(q[4])}</b></span></div>'
                f'<p class="note" style="margin-top:0">{L["range_note"].format(k=k, d=DATE[lang], u=PP)}</p></div>')

    FILTER_JS = r"""<script>(function(){var f=document.getElementById('flt');if(!f)return;var cards=[].slice.call(document.querySelectorAll('#res .card')),cnt=document.getElementById('cnt'),emp=document.getElementById('emp'),res=document.getElementById('res'),W=cnt.dataset.w;
var q=new URLSearchParams(location.search);['b','u','t','s'].forEach(function(k){if(q.get(k)&&f[k])f[k].value=q.get(k)});
function run(push){var b=f.b.value,a=f.u?f.u.value:'',t=f.t.value,s=f.s.value;var vis=cards.filter(function(c){var ok=(!b||c.dataset.b===b)&&(!a||c.dataset.a===a)&&(!t||(' '+c.dataset.t+' ').indexOf(' '+t+' ')>-1);c.hidden=!ok;return ok});
vis.sort(function(x,y){return s==='lo'?x.dataset.p-y.dataset.p:(s==='hi'?y.dataset.p-x.dataset.p:x.dataset.r-y.dataset.r)}).forEach(function(c){res.appendChild(c)});
cnt.textContent=vis.length+' '+W;emp.hidden=vis.length>0;if(push){var p=new URLSearchParams();['b','u','t','s'].forEach(function(k){if(f[k]&&f[k].value)p.set(k,f[k].value)});history.replaceState(null,'',location.pathname+(p.toString()?'?'+p:''));}}
f.addEventListener('change',function(){run(true)});f.addEventListener('submit',function(ev){ev.preventDefault();run(true)});run(false);})();</script>"""
    NEAR_JS = r"""<script>(function(){var b=document.getElementById('nearbtn');if(!b)return;b.addEventListener('click',function(){var m=document.getElementById('nearmsg');if(!navigator.geolocation){m.textContent=m.dataset.err;return}
navigator.geolocation.getCurrentPosition(function(p){var la=p.coords.latitude,ln=p.coords.longitude,g=document.getElementById('units'),cs=[].slice.call(g.querySelectorAll('.ac[data-lat]'));
cs.forEach(function(c){var d=Math.sqrt(Math.pow((c.dataset.lat-la)*111,2)+Math.pow((c.dataset.lng-ln)*111*Math.cos(la*Math.PI/180),2));c.dataset.d=d;var k=c.querySelector('.km');if(!k){k=document.createElement('span');k.className='km';c.appendChild(k)}k.textContent=Math.round(d)+' km'});
cs.sort(function(x,y){return x.dataset.d-y.dataset.d}).forEach(function(c){g.appendChild(c)});var n=cs[0];m.innerHTML=m.dataset.msg+' <a style="color:#ffd21f" href="'+n.getAttribute('href')+'">'+n.querySelector('b').textContent+'</a>';
if(window.gtag)gtag('event','near_me',{city:n.querySelector('b').textContent});g.scrollIntoView({behavior:'smooth'})},function(){m.textContent=m.dataset.err},{timeout:10000})})})();</script>"""

    G = []
    gdir = f'{OLD}/guides'
    for s in sorted(os.listdir(gdir)) if os.path.isdir(gdir) else []:
        fp = f'{gdir}/{s}/index.html'
        if not os.path.isfile(fp): continue
        old = open(fp).read()
        h1m = re.search(r'<h1[^>]*>(.*?)</h1>', old, re.S); lm = re.search(r'<p class="lead">(.*?)</p>', old, re.S); pm = re.search(r'<div class="w prose">(.*?)</div></section>', old, re.S)
        if not (h1m and pm): continue
        G.append((s, html.unescape(re.sub('<[^>]+>', '', h1m.group(1))).strip(), html.unescape(re.sub('<[^>]+>', '', lm.group(1) if lm else '')).strip(), pm.group(1)))
    # ---------------- home ----------------
    typ = sorted(units, key=lambda u: u['q'][2]) if units else []
    home_rooms = latest(6)
    peek = latest(8)[6:8]
    HFAQ = []
    if units:
        HFAQ.append((fmt(L['hq1']), fmt(L['ha1'], lo=rm(LO), a=rm(min(u['q'][1] for u in units)), b=rm(max(u['q'][3] for u in units)))))
        if len(units) >= 3:
            HFAQ.append((fmt(L['hq2']), L['ha2'].format(u1=e(units[0]['name']), c1=f"{units[0]['count']:,}", u2=e(units[1]['name']), c2=f"{units[1]['count']:,}", u3=e(units[2]['name']), c3=f"{units[2]['count']:,}")))
    else:
        HFAQ.append((fmt(L['hq1']), fmt(L['pr_lead1'], lo=rm(LO), t=typical(cfg['q']))))
    HFAQ += [(L['hq3'], L['ha3']), (L['hq4'], L['ha4'].format(wa=e(wa())))]
    near = (f'<div class="near"><button class="btn" type="button" id="nearbtn" data-cta="near_me">{I["loc"]}{L["near_btn"]}</button><p id="nearmsg" aria-live="polite" data-msg="{e(L["near_msg"])}" data-err="{e(L["near_err"])}"></p></div>') if cfg.get('nearme') else ''
    hero_style = f' class="hero img" style="background-image:linear-gradient(160deg,rgba(43,116,187,.82),rgba(11,42,91,.86)),url({hero_bg})"' if hero_bg else ' class="hero"'
    h1 = cfg.get('h1') or fmt(L['h1'], lo=rm(LO))
    sub = cfg.get('sub') or fmt(L['sub'], n=f'{N:,}')
    body = (f'<section{hero_style}><div class="w"><div><h1>{h1}</h1><p class="sub">{sub}</p>{near}{find_form()}{chips()}<p class="upd">{L["updated"].format(d=DATE[lang])}</p></div>'
            f'<div class="peek" aria-hidden="true">{"".join(card(r, "hero_peek", eager=True) for r in peek)}</div></div></section>')
    if cfg.get('nearme') and units:
        body += f'<section class="soft"><div class="w"><div class="sh"><div><h2>{fmt(L["pick_h"])}</h2><p>{fmt(L["pick_p"])}</p></div></div><div class="agrid" id="units">{"".join(ucard(u) for u in units)}</div></div></section>'
    body += (f'<section><div class="w"><div class="sh"><div><h2>{fmt(L["latest_h"])}</h2><p>{L["latest_p"]}</p></div><a class="more" href="{RP}">{L["see_all"]} {I["arrow"]}</a></div>'
             f'<div class="grid">{"".join(card(r) for r in home_rooms)}</div><p class="note">{L["may_gone"]}</p></div></section>')
    if units and not cfg.get('nearme'):
        body += (f'<section class="soft"><div class="w"><div class="sh"><div><h2>{fmt(L["pick_h"])}</h2><p>{fmt(L["pick_p"])}</p></div><a class="more" href="{UNIT_BASE}">{fmt(L["all_units"])} {I["arrow"]}</a></div>'
                 f'<div class="agrid">{"".join(ucard(u) for u in units)}</div></div></section>')
    body += trend_section()
    if cfg.get('compare') and units:
        rows = ''.join(f'<tr><th scope="row"><a href="{UNIT_BASE}{u["slug"]}/">{e(u["name"])}</a></th><td class="n">{u["count"]:,}</td><td class="n">{rm(u["lo"] or u["q"][0])}</td><td class="n">{typical(u["q"])}</td><td class="n">{u["f"][2]}%</td></tr>' for u in units)
        th = L['th']
        body += (f'<section><div class="w"><div class="sh"><div><h2>{L["compare_h"]}</h2></div><a class="more" href="{PP}">{L["nav_prices"]} {I["arrow"]}</a></div><div class="tw"><table class="pt"><thead><tr><th scope="col">{fmt(th[0])}</th><th scope="col">{th[1]}</th><th scope="col">{th[2]}</th><th scope="col">{th[3]}</th><th scope="col">{th[5]}</th></tr></thead><tbody>{rows}</tbody></table></div></div></section>')
    body += (f'<section><div class="w"><div class="sh"><h2>{L["how_h"]}</h2></div><ol class="steps">'
             f'<li><span class="ic">{I["s1"]}</span><div><h3>{L["s1h"]}</h3><p>{fmt(L["s1p"])}</p></div></li><li><span class="ic">{I["s2"]}</span><div><h3>{L["s2h"]}</h3><p>{L["s2p"]}</p></div></li>'
             f'<li><span class="ic">{I["s3"]}</span><div><h3>{L["s3h"]}</h3><p>{L["s3p"]}</p></div></li></ol></div></section>'
             f'<section class="soft"><div class="w"><div class="sh"><h2>{L["why_h"]}</h2></div><div class="why">'
             f'<div><span class="ic">{I["fresh"]}</span><div><h3>{L["w1h"]}</h3><p>{L["w1p"]}</p></div></div><div><span class="ic">{I["eye"]}</span><div><h3>{L["w2h"]}</h3><p>{fmt(L["w2p"])}</p></div></div>'
             f'<div><span class="ic">{I["chat"]}</span><div><h3>{L["w3h"]}</h3><p>{L["w3p"]}</p></div></div></div></div></section>'
             f'<section><div class="w"><div class="sh"><h2>{L["faq"]}</h2><a class="more" href="{FP}">{L["all_q"]} {I["arrow"]}</a></div>{faq_html(HFAQ)}</div></section>'
             + band(L['band_h'], fmt(L['band_p'], n=f'{N:,}')) + (NEAR_JS if cfg.get('nearme') else ''))
    page('/', cfg['title'], cfg['desc'], body, extra_ld=[itemlist(fmt(L['latest_h']), home_rooms), faq_ld(HFAQ)], img=f'/p/{home_rooms[0]["img"]}')

    # ---------------- room lists ----------------
    def listing(path, title, h1, lead, pool, crumbs, cur=None, preset=None):
        order = {u['slug']: i for i, u in enumerate(units)}
        rs = sorted(pool, key=lambda r: (r['rank'], order.get(r['unit'], 0)))
        uf = f'<label class="vh" for="a">{UW}</label><select id="a" name="u">{usel()}</select>' if units else ''
        body = (f'<div class="ph1"><div class="w">{crumbs_html(crumbs)}<h1>{e(h1)}</h1><p class="lead">{lead}</p>{chips(True, cur)}</div></div>'
                f'<div class="fbar"><div class="w"><form id="flt" role="search" aria-label="{L["filter_aria"]}"><label class="vh" for="b">{L["budget"]}</label><select id="b" name="b">{bsel(preset)}</select>{uf}'
                f'<label class="vh" for="t">{L["type"]}</label><select id="t" name="t"><option value="">{L["any_type"]}</option>{tsel(preset)}</select>'
                f'<label class="vh" for="s">{L["sort"]}</label><select id="s" name="s"><option value="">{L["newest"]}</option><option value="lo">{L["cheap"]}</option><option value="hi">{L["dear"]}</option></select></form></div></div>'
                f'<section style="padding-top:8px"><div class="w"><p class="cnt" id="cnt" aria-live="polite" data-w="{L["rooms"]}">{len(rs)} {L["rooms"]}</p><div class="grid" id="res">{"".join(card(r) for r in rs)}</div>'
                f'<p class="empty" id="emp" hidden>{fmt(L["none"])} <a href="{e(IB_ALL)}" data-cta="empty_ibilik">{L["none_link"].format(n=f"{N:,}")}</a>.</p>'
                f'<p class="note">{fmt(L["showing"], k=len(rs), n=f"{N:,}", d=DATE[lang])}</p></div></section>' + band(L['more_h'], fmt(L['more_p'], n=f'{N:,}')) + FILTER_JS)
        page(path, title, re.sub('<[^>]+>', '', lead)[:155], body, crumbs=crumbs, extra_ld=[itemlist(h1, rs[:30])], active=RP, img=f'/p/{rs[0]["img"]}' if rs else None)
    listing(RP, cfg['t_rooms'], fmt(L['list_h1']), fmt(L['list_lead'], k=len(rooms)), rooms, [(L['nav_rooms'], RP)])
    for s, lab, words, bit in types:
        pool = [r for r in rooms if tmatch(r, (s, lab, words, bit))]
        pre = 'b500' if bit == -1 else TAG_KEYS[bit]
        lo = min(r['price'] for r in pool)
        listing(f'{RP}{s}/', cfg['t_type'].format(lab=lab, lo=rm(lo)), f'{lab} · {PLACE}', fmt(L['type_lead'], k=len(pool), words=words, lo=rm(lo)), pool, [(L['nav_rooms'], RP), (lab, f'{RP}{s}/')], cur=f'{RP}{s}/', preset=pre)

    # ---------------- unit pages ----------------
    if units:
        more = cfg.get('more') or []
        body = (f'<div class="ph1"><div class="w">{crumbs_html([(UWS[:1].upper() + UWS[1:], UNIT_BASE)])}<h1>{fmt(L["units_h1"])}</h1><p class="lead">{fmt(L["units_lead"], c=len(units))}</p></div></div>'
                f'<section><div class="w"><div class="agrid">{"".join(ucard(u) for u in units)}</div>'
                + (f'<h2 style="font-size:20px;margin:36px 0 12px">{fmt(L["other_units"])}</h2><div class="chips lt" style="flex-wrap:wrap">' + ''.join(f'<a class="chip" data-cta="more_area" href="{e(utm(m[2]) if len(m) > 2 else IB_ALL)}">{e(m[0])} · {m[1]:,} {L["rooms"]}</a>' for m in more) + '</div>' if more else '')
                + '</div></section>' + band(fmt(L['units_band_h']), fmt(L['units_band_p'])))
        page(UNIT_BASE, cfg['t_units'], fmt(L['units_lead'], c=len(units)), body, crumbs=[(UWS[:1].upper() + UWS[1:], UNIT_BASE)], active=UNIT_BASE)
        for u in units:
            q, f, name = u['q'], u['f'], u['name']; lo = u['lo'] or q[0]
            pool = [r for r in rooms if r['unit'] == u['slug']]
            pts = [L['rail_hi'].format(p=pct(f[2])) if f[2] >= 20 else L['rail_lo'], L['furn'].format(p=pct(f[5]), p2=pct(f[1]).lower())]
            if f[4] >= 15: pts.append(L['dep'].format(p=pct(f[4])))
            if f[3] >= 8: pts.append(L['fem'].format(x=f[3]))
            if f[0] >= 15: pts.append(L['bath'].format(p=pct(f[0])))
            sim = sorted([x for x in units if x is not u], key=lambda x: abs(x['q'][2] - q[2]))[:4]
            afaq = [(L['q1'].format(u=name), L['a1'].format(u=name, lo=rm(lo), t=typical(q))), (L['q2'].format(u=name), L['a2'].format(u=name, x=f[2])), (L['q3'].format(u=name), L['a3'].format(u=name, x=f[3], y=f[4]))]
            own = None
            facts = (f'<div class="facts"><span class="fact"><b>{u["count"]:,}</b> {L["rooms"]}</span><span class="fact">{L["most_cap"]} <b>{typical(q)}</b></span>'
                     + (f'<span class="fact">{pct(f[2])} {L["f_rail"]}</span>' if f[2] >= 40 else '') + (f'<span class="fact">{pct(f[5])} {L["f_furn"]}</span>' if f[5] >= 60 else '')
                     + (f'<span class="fact">{L["tr_fact"].format(d=dlab(ISO, lang), m=rm(u["tr"]["cmed"]), c=chg_txt(u["tr"], False)[:1].lower() + chg_txt(u["tr"], False)[1:], pd=dlab(u["tr"]["prev"], lang))}</span>' if u['tr']['status'] == 'ok' else (f'<a class="fact" href="{PP}#rekod">{L["tr_fact1"].format(d=dlab(ISO, lang, True))}</a>' if u['tr']['status'] == 'first' else ''))
                     + (f'<a class="fact" href="{own}">{L["own_site"].format(u=e(name))} →</a>' if own else '') + '</div>')
            ib_u = utm(u['ib'])
            body = (f'<div class="ph1"><div class="w">{crumbs_html([(UWS[:1].upper() + UWS[1:], UNIT_BASE), (name, f"{UNIT_BASE}{u['slug']}/")])}'
                    f'<h1>{L["unit_h1"].format(u=e(name), lo=rm(lo))}</h1><p class="lead">{L["unit_lead"].format(c=f"{u['count']:,}", t=typical(q))}</p>{facts}</div></div>'
                    f'<section style="padding-top:28px"><div class="w"><div class="sh"><div><h2>{L["unit_latest"].format(u=e(name))}</h2></div><a class="more" data-cta="area_ibilik_top" href="{e(ib_u)}">{L["unit_all"].format(c=f"{u['count']:,}")} {I["arrow"]}</a></div>'
                    f'<div class="grid">{"".join(card(r) for r in pool[:12])}</div><p class="note">{L["may_gone"]}</p></div></section>'
                    f'<section class="soft"><div class="w two"><div><h2 style="font-size:22px;margin-bottom:14px">{L["glance"].format(u=e(name))}</h2><ul class="pts">{"".join(f"<li>{e(p)}</li>" for p in pts)}</ul>'
                    f'<p class="note">{L["based"].format(k=u["k"], d=DATE[lang])}</p></div><div>{rangebar(q, lo, u["k"], name)}</div></div></section>'
                    + (f'<section><div class="w"><div class="sh"><h2>{fmt(L["near_h"])}</h2></div><div class="agrid">{"".join(ucard(x) for x in sim)}</div></div></section>' if sim else '')
                    + f'<section class="soft"><div class="w"><div class="sh"><h2>{L["unit_faq_h"].format(u=e(name))}</h2></div>{faq_html(afaq)}</div></section>'
                    + band(L['unit_band_h'].format(u=name), L['unit_band_p'].format(c=f"{u['count']:,}", u=name), url=ib_u, where=f'{name}, {PLACE}' if cfg['kind'] == 'city' else name))
            page(f'{UNIT_BASE}{u["slug"]}/', cfg['t_unit'].format(u=name, lo=rm(lo), c=f"{u['count']:,}"), L['unit_lead'].format(c=f"{u['count']:,}", t=typical(q)) + ' ' + L['latest_p'],
                 body, crumbs=[(UWS[:1].upper() + UWS[1:], UNIT_BASE), (name, f"{UNIT_BASE}{u['slug']}/")], extra_ld=[itemlist(L['unit_latest'].format(u=name), pool[:12]), faq_ld(afaq)], active=UNIT_BASE,
                 img=u['img'] if u['img'] and u['img'].startswith('/') else None, where=f'{name}, {PLACE}' if cfg['kind'] == 'city' else name)

    # ---------------- prices ----------------
    th = L['th']
    if units:
        rows = ''.join(f'<tr><th scope="row"><a href="{UNIT_BASE}{u["slug"]}/">{e(u["name"])}</a></th><td class="n">{u["count"]:,}</td><td class="n">{rm(u["lo"] or u["q"][0])}</td><td class="n">{typical(u["q"])}</td><td class="n">{rm(u["q"][2])}</td><td class="n">{u["f"][2]}%</td><td class="n">{u["f"][4]}%</td><td class="n">{u["f"][3]}%</td></tr>' for u in units)
        table = (f'<div class="tw"><table class="pt"><caption class="vh">{fmt(L["pr_h1"], m=MON[lang])}</caption><thead><tr>' + ''.join(f'<th scope="col">{fmt(h)}</th>' for h in th) + f'</tr></thead><tbody>{rows}</tbody></table></div>')
        lead = fmt(L['pr_lead'], lo=rm(LO), a=rm(min(u['q'][1] for u in units)), b=rm(max(u['q'][3] for u in units)), lo_u=e(typ[0]['name']), hi_u=e(typ[-1]['name']))
    else:
        table = rangebar(cfg['q'], LO, cfg['k'], PLACE)
        lead = fmt(L['pr_lead1'], lo=rm(LO), t=typical(cfg['q']))
    body = (f'<div class="ph1"><div class="w">{crumbs_html([(L["nav_prices"], PP)])}<h1>{fmt(L["pr_h1"], m=MON[lang])}</h1><p class="lead">{lead}</p></div></div>'
            f'<section style="padding-top:28px"><div class="w">{table}<div class="prose" style="margin-top:24px"><h2>{L["method_h"]}</h2><p>{fmt(L["method"], d=DATE[lang])}</p><p>{L["method2"]}</p><p>{fmt(L["src"], u=e(IB_ALL))}</p></div></div></section>'
            + history_section()
            + band(L['pr_band_h'], L['pr_band_p']))
    dataset = {'@context': 'https://schema.org', '@type': 'Dataset', 'name': fmt(L['pr_h1'], m=MON[lang]), 'description': re.sub('<[^>]+>', '', lead), 'url': U(PP), 'dateModified': ISO, 'creator': {'@id': ORG['@id']},
               'spatialCoverage': f'{PLACE}, Malaysia', 'inLanguage': L['lang'], 'distribution': {'@type': 'DataDownload', 'encodingFormat': 'application/json', 'contentUrl': U('/data/rooms.json')},
               'variableMeasured': ['rooms listed', 'lowest rent MYR/month', 'typical range MYR/month (25th-75th percentile)', 'median rent MYR/month']}
    page(PP, cfg['t_prices'], re.sub('<[^>]+>', '', lead), body, crumbs=[(L['nav_prices'], PP)], extra_ld=[dataset], active=PP)

    # ---------------- guides (content carried over from the previous version of each site) ----------------
    gl = lambda skip=None: '<div class="gl">' + ''.join(f'<a href="{GP}{s}/"><b>{e(t)}</b><span>{e(d)}</span></a>' for s, t, d, _ in G if s != skip) + '</div>'
    page(GP, cfg['t_guides'], fmt(L['g_h1']) + '. ' + L['g_lead'], f'<div class="ph1"><div class="w">{crumbs_html([(L["nav_guides"], GP)])}<h1>{fmt(L["g_h1"])}</h1><p class="lead">{L["g_lead"]}</p></div></div><section><div class="w">{gl()}</div></section>',
         crumbs=[(L['nav_guides'], GP)], active=GP)
    old_unit_map = cfg.get('old_unit_map', {})
    for s, t, d, inner in G:
        inner = inner.replace('href="/guides/', f'href="{GP}')
        for o, n in old_unit_map.items(): inner = inner.replace(f'href="/areas/{o}/"', f'href="{UNIT_BASE}{n}/"')
        inner = re.sub(r'href="/areas/[^"]*"', f'href="{UNIT_BASE if units else RP}"', inner)
        inner = re.sub(r'<a ([^>]*?)href="https://www\.ibilik\.com[^"]*"([^>]*)>', lambda mm: f'<a data-cta="guide_ibilik" href="{e(IB_ALL)}">', inner)
        inner = re.sub(r'\s*class="check"', '', inner).replace('class="tw"', 'class="tw" style="margin:0 0 16px"')
        inner = re.sub(r'<table(?![^>]*class="pt")', '<table class="pt"', inner)
        rec = latest(3, [r for r in rooms if r['price'] < 700]) or latest(3)
        body = (f'<div class="ph1"><div class="w">{crumbs_html([(L["nav_guides"], GP), (t, f"{GP}{s}/")])}<h1>{e(t)}</h1><p class="lead">{e(d)}</p></div></div>'
                f'<section style="padding-top:28px"><div class="w prose">{inner}</div></section>'
                f'<section class="soft"><div class="w"><div class="sh"><h2>{L["g_rooms"]}</h2><a class="more" href="{RP}">{L["all_rooms"]} {I["arrow"]}</a></div><div class="grid">{"".join(card(r, "guide_room") for r in rec)}</div></div></section>'
                + (f'<section><div class="w"><div class="sh"><h2>{L["g_more"]}</h2></div>{gl(s)}</div></section>' if len(G) > 1 else ''))
        art = {'@context': 'https://schema.org', '@type': 'Article', 'headline': t, 'description': d, 'dateModified': ISO, 'inLanguage': L['lang'], 'author': {'@id': ORG['@id']}, 'publisher': {'@id': ORG['@id']}, 'mainEntityOfPage': U(f'{GP}{s}/')}
        page(f'{GP}{s}/', f'{t} | iBilik', d or t, body, crumbs=[(L['nav_guides'], GP), (t, f'{GP}{s}/')], extra_ld=[art], active=GP)

    # ---------------- FAQ / about / 404 ----------------
    AFAQ = HFAQ + [(q, a.format(reg=e(IB_REG))) for q, a in L['xq']]
    page(FP, cfg['t_faq'], fmt(L['faq']) + ': ' + PLACE, f'<div class="ph1"><div class="w">{crumbs_html([(L["faq"], FP)])}<h1>{L["faq"]}</h1></div></div><section style="padding-top:20px"><div class="w">{faq_html(AFAQ)}</div></section>'
         + band(L['faq_band_h'], L['faq_band_p']), crumbs=[(L['faq'], FP)], extra_ld=[faq_ld(AFAQ)])
    page(AP, f'{L["about"]} | {cfg["brand"]}', re.sub('<[^>]+>', '', fmt(L['ab_p'], u=''))[:155],
         f'<div class="ph1"><div class="w">{crumbs_html([(L["about"], AP)])}<h1>{L["ab_h1"]}</h1></div></div><section style="padding-top:28px"><div class="w prose"><p>{fmt(L["ab_p"], u=e(IB_ALL))}</p>'
         f'<h2>{L["ab_h2"]}</h2><p>{L["ab_p2"].format(my=f"{MY_N:,}")}</p><h2>{L["ab_h3"]}</h2><p>iBilik Tech Sdn Bhd (1382832-P)<br>No 65, Jalan Raja Bot, Kawasan 18, 41400 Klang, Selangor<br>'
         f'WhatsApp: <a href="{e(wa())}" data-cta="about_whatsapp">011-2703 3990</a> · {L["call"]}: <a href="tel:{PHONE}" data-cta="about_phone">{PHONE_TXT}</a> · <a href="mailto:info@ibilik.com">info@ibilik.com</a></p></div></section>', crumbs=[(L['about'], AP)])
    page('/404.html', f'{L["nf_h"]} | {cfg["brand"]}', L['nf_p'], f'<div class="ph1"><div class="w"><h1>{L["nf_h"]}</h1><p class="lead">{L["nf_p"]}</p><p style="margin-top:16px"><a class="btn" href="{RP}">{L["all_rooms"]}</a></p></div></div>')

    # ---------------- AX files ----------------
    data = {'site': U('/'), 'place': PLACE, 'language': L['lang'], 'updated': ISO, 'source': cfg['ib_all'], 'rooms_listed': N, 'lowest_rent_myr': LO,
            'trend_method': 'Weekly snapshots kept by us of each area median; change = this snapshot vs the previous one. Changes over 25% or from fewer than 20 listings are withheld (null) until the next snapshot.',
            'method': 'Room counts and lowest rent from iBilik location pages; typical range = 25th-75th percentile and median of up to 48 latest listings per area; percentages = share of latest listings mentioning the feature.',
            'contact': {'whatsapp': '+60 11-2703 3990', 'phone': '+60 3-3359 5877', 'email': 'info@ibilik.com'},
            UWS.replace(' ', '_'): [{'name': u['name'], 'page': U(f'{UNIT_BASE}{u["slug"]}/'), 'rooms_listed': u['count'], 'lowest_rent_myr': u['lo'], 'typical_range_myr': [u['q'][1], u['q'][3]], 'median_rent_myr': u['q'][2],
                       'pct_near_rail': u['f'][2], 'pct_low_or_no_deposit': u['f'][4], 'pct_female_only': u['f'][3], 'pct_private_bathroom': u['f'][0], 'pct_fully_furnished': u['f'][5], 'listings_sampled': u['k'],
                       'weekly_median_history': [{'date': d, 'median_rent_myr': r['med'], 'rooms_listed': r['n'], 'listings_sampled': r['k']} for d, r in u['tr']['hist']],
                       'weekly_change_pct': u['tr'].get('chg') if u['tr']['status'] == 'ok' else None} for u in units],
            'latest_rooms': [{'title': r['title'], 'location': loc(r), 'rent_myr_month': r['price'], 'url': ib_room(r['path']).split('?')[0], 'features': [T['en']['tags'][i] for i in TAG_ORDER if has(r, i)]} for r in sorted(rooms, key=lambda r: r['rank'])]}
    if not units: data['typical_range_myr'] = [cfg['q'][1], cfg['q'][3]]; data['median_rent_myr'] = cfg['q'][2]
    os.makedirs(OUT + '/data', exist_ok=True)
    json.dump(data, open(OUT + '/data/rooms.json', 'w'), ensure_ascii=False, indent=1)
    llms = [f'# {cfg["brand"]} ({DOM})', '', f'> Rooms for rent in {PLACE}, Malaysia, from iBilik listings. {N:,} rooms on iBilik from {rm(LO)}/month. Updated {ISO}. Rooms are contacted and rented on ibilik.com; help on WhatsApp +60 11-2703 3990.', '',
            '## Key pages', f'- [Home]({U("/")}): latest rooms with photos; search by budget, {UW} and room type', f'- [All rooms]({U(RP)}): {len(rooms)} latest listings with price, location and features',
            *[f'- [{l}]({U(f"{RP}{s}/")})' for s, l, _, _ in types], f'- [Prices]({U(PP)}): full table, weekly median-rent record per {UW}, method and sources', f'- [FAQ]({U(FP)})']
    if units: llms += ['', f'## {UWS[:1].upper() + UWS[1:]}', *[f'- [{u["name"]}]({U(f"{UNIT_BASE}{u["slug"]}/")}): {u["count"]:,} rooms, from {rm(u["lo"] or u["q"][0])}, typically {typical(u["q"])}' for u in units]]
    llms += ['', '## Guides', *[f'- [{t}]({U(f"{GP}{s}/")}): {d}' for s, t, d, _ in G], '', '## Data', f'- [rooms.json]({U("/data/rooms.json")}): the same figures as the pages, machine-readable', '',
             '## Contact', '- iBilik Tech Sdn Bhd · WhatsApp +60 11-2703 3990 · 03-3359 5877 · info@ibilik.com']
    open(OUT + '/llms.txt', 'w').write('\n'.join(llms) + '\n')
    open(OUT + '/sitemap.xml', 'w').write('<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' + ''.join(f'<url><loc>{U(p)}</loc><lastmod>{ISO}</lastmod></url>' for p in PAGES) + '</urlset>')
    open(OUT + '/robots.txt', 'w').write(f'User-agent: *\nAllow: /\n\nSitemap: {U("/sitemap.xml")}\n')
    red = ['/p/*  https://assets-prod.ibilik.com/:splat  200', f'https://www.{DOM}/*  https://{DOM}/:splat  301!']
    if GP != '/guides/': red += [f'/guides/  {GP}  301', f'/guides/*  {GP}:splat  301']
    if UNIT_BASE != '/areas/':
        for o, n in old_unit_map.items(): red.append(f'/areas/{o}/  {UNIT_BASE}{n}/  301')
        red += [f'/areas/  {UNIT_BASE if units else RP}  301', f'/areas/*  {UNIT_BASE if units else RP}  301']
    else:
        valid = {u['slug'] for u in units}
        for o, n in old_unit_map.items():
            if o != n: red.append(f'/areas/{o}/  /areas/{n}/  301')
        for o in cfg.get('old_units', []):
            if o not in valid and o not in old_unit_map: red.append(f'/areas/{o}/  /areas/  301')
    open(OUT + '/_redirects', 'w').write('\n'.join(red) + '\n')
    open(OUT + '/_headers', 'w').write('/img/*\n  Cache-Control: public, max-age=31536000, immutable\n/*\n  X-Content-Type-Options: nosniff\n  Referrer-Policy: strict-origin-when-cross-origin\n')
    return len(PAGES)

def tmatch(r, t):
    s, lab, words, bit = t
    return r['price'] < 500 if bit == -1 else bool(r['bits'] >> bit & 1)
