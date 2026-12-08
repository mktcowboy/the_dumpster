"""Geocode and check the producers in producers.py, assign each to a mapped region, write map/producers.json.

Geocoding: OpenStreetMap Nominatim (1 request per second, cached in data/geocode_cache.json; ll= in producers.py wins).
Link check: the page must load (HTTP 200) and mention the producer (a distinctive word of its name, in the page or the
final domain) -> 'ok'. HTTP 401/403/406/429 -> 'blocked' (kept, labelled). Anything else -> dropped from the page and
listed in data/producers_report.json. Run after build_geo.py:  python3 scripts/build_producers.py
"""
import json, re, sys, time, unicodedata, urllib.parse, datetime
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import requests
from shapely.geometry import Point, Polygon, MultiPolygon
sys.path.insert(0, str(Path(__file__).resolve().parent))
import producers as PR

ROOT = Path(__file__).resolve().parent.parent
GC = ROOT / 'data' / 'geocode_cache.json'
LC = ROOT / 'data' / 'linkcheck_cache.json'
UA = 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126 Safari/537.36'
GENERIC = set('coffee cafe café finca hacienda estate estates cooperative cooperativa co-operative company farm farms union society group the and des del de la los las family plantation project trading exports export association asociacion federation federacion national kona'.split())

def fold(s): return unicodedata.normalize('NFKD', s).encode('ascii', 'ignore').decode().lower()
def tokens(name):
    t = [w for w in re.findall(r'[a-z0-9]+', fold(name)) if len(w) >= 4 and w not in GENERIC]
    return t or [w for w in re.findall(r'[a-z0-9]+', fold(name)) if len(w) >= 3]

# ---------------------------------------------------------------- geocode
gcache = json.loads(GC.read_text()) if GC.exists() else {}
def geocode(q):
    if q in gcache: return gcache[q]
    time.sleep(1.1)
    r = requests.get('https://nominatim.openstreetmap.org/search', params={'q': q, 'format': 'json', 'limit': 1},
                     headers={'User-Agent': 'coffee-atlas-build/1.0 (static research page)'}, timeout=30)
    js = r.json() if r.ok else []
    gcache[q] = [round(float(js[0]['lon']), 4), round(float(js[0]['lat']), 4), js[0].get('display_name', '')] if js else None
    GC.write_text(json.dumps(gcache, ensure_ascii=False, indent=0))
    return gcache[q]

# ---------------------------------------------------------------- link check
lcache = json.loads(LC.read_text()) if LC.exists() else {}
def check(p):
    key = p['url'] + '|' + p['name']
    if key in lcache and not lcache[key].get('err'): return lcache[key]
    out = {'status': None, 'final': None, 'result': 'fail'}
    for attempt in range(3):
      try:
        r = requests.get(p['url'], headers={'User-Agent': UA, 'Accept-Language': 'en,es;q=0.8,pt;q=0.6,fr;q=0.5'}, timeout=25, allow_redirects=True)
        out['status'] = r.status_code; out['final'] = r.url
        if r.status_code == 200:
            body = fold(r.text[:600000]) + ' ' + fold(urllib.parse.urlparse(r.url).netloc)
            hits = [t for t in tokens(p['name']) if t in body]
            out['result'] = 'ok' if hits else 'noname'
        elif r.status_code in (401, 403, 406, 429):
            out['result'] = 'blocked'
        out.pop('err', None); break
      except Exception as e:
        out['err'] = type(e).__name__; time.sleep(3)
    if out.get('err'):                                   # Python's LibreSSL fails some TLS setups: retry with curl
        import subprocess, tempfile
        with tempfile.NamedTemporaryFile() as tf:
            cp = subprocess.run(['curl', '-sL', '-m', '25', '-A', UA, '-o', tf.name, '-w', '%{http_code} %{url_effective}', p['url']], capture_output=True, text=True)
            code, _, final = cp.stdout.partition(' ')
            if code.isdigit() and int(code) > 0:
                out = {'status': int(code), 'final': final, 'result': 'fail', 'via': 'curl'}
                if int(code) == 200:
                    body = fold(open(tf.name, errors='ignore').read()[:600000]) + ' ' + fold(urllib.parse.urlparse(final).netloc)
                    out['result'] = 'ok' if any(t in body for t in tokens(p['name'])) else 'noname'
                elif int(code) in (401, 403, 406, 429): out['result'] = 'blocked'
    lcache[key] = out
    return out

# ---------------------------------------------------------------- regions
W = json.loads((ROOT / 'map' / 'world.json').read_text())
def decode(g):
    polys = []
    for poly in g:
        rings = []
        for f in poly:
            x, y = f[0], f[1]; pts = [(x / 1000 - 180, 90 - y / 1000)]
            for i in range(2, len(f), 2): x += f[i]; y += f[i + 1]; pts.append((x / 1000 - 180, 90 - y / 1000))
            rings.append(pts)
        polys.append(Polygon(rings[0], rings[1:]).buffer(0))
    return MultiPolygon([q for p in polys for q in getattr(p, 'geoms', [p])])
REG = []
for r in W['regions']:
    if 'g' in r: REG.append((r, decode(r.get('ga') or r['g']), decode(r['g'])))
def assign(country, lon, lat):
    pt = Point(lon, lat); cands = [x for x in REG if x[0]['country'] == country]
    inz = [x for x in cands if x[2].contains(pt)]
    if inz: return inz[0][0]['name'], 'zone'
    ina = [x for x in cands if x[1].contains(pt)]
    if ina: return ina[0][0]['name'], 'unit'
    if cands:
        best = min(cands, key=lambda x: x[1].distance(pt))
        if best[1].distance(pt) < 0.6: return best[0]['name'], 'near'
    return None, None

names = {(r['country'], r['name']) for r in W['regions']}
for p in PR.PRODUCERS:
    if p['region']: assert (p['country'], p['region']) in names, (p['country'], p['region'])

with ThreadPoolExecutor(4) as ex: checks = list(ex.map(check, PR.PRODUCERS))
LC.write_text(json.dumps(lcache, ensure_ascii=False, indent=0))

out, report = [], []
for p, ck in zip(PR.PRODUCERS, checks):
    rec = {k: p[k] for k in ('country', 'name', 'kind', 'url', 'desc')}
    if p['ll']: lon, lat = p['ll']; rec['geo'] = 'set'
    else:
        g = geocode(p['place'])
        if not g: report.append({**rec, 'why': 'not geocoded', 'place': p['place']}); continue
        lon, lat = g[0], g[1]; rec['geo'] = 'town'
    reg, how = assign(p['country'], lon, lat)
    if p['region']: rec['region'] = p['region']; rec['fit'] = 'given' if reg == p['region'] else 'given-outside'
    elif reg: rec['region'] = reg; rec['fit'] = how
    rec['ll'] = [round(lon, 4), round(lat, 4)]; rec['place'] = p['place'].rsplit(',', 1)[0] if p['place'].count(',') >= 1 else p['place']
    rec['check'] = ck['result']
    if ck['result'] in ('ok', 'blocked'): out.append(rec)
    else: report.append({**rec, 'why': f"link {ck['result']} (HTTP {ck['status']}{', ' + ck.get('err', '') if ck.get('err') else ''})"})
meta = {'checked': datetime.date.today().isoformat(), 'n': len(out), 'dropped': len(report)}
(ROOT / 'map' / 'producers.json').write_text(json.dumps({'meta': meta, 'list': out}, ensure_ascii=False, separators=(',', ':')))
(ROOT / 'data' / 'producers_report.json').write_text(json.dumps(report, ensure_ascii=False, indent=1))
print(f"{len(out)} producers kept ({sum(1 for x in out if x['check']=='blocked')} blocked), {len(report)} dropped; "
      f"{len({(x['country'], x.get('region')) for x in out if x.get('region')})} regions with a producer")
for x in report: print('  DROP', x['country'], '|', x['name'], '|', x['why'], '|', x['url'])
for x in out:
    if x.get('fit') == 'given-outside' and x['geo'] == 'town': print('  OUTSIDE', x['country'], '|', x['name'], '|', x.get('region'), x['ll'])
