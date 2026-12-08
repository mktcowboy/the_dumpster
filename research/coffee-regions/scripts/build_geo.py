"""Resolve every region's geometry spec to simplified polygons (milli-degree delta rings) and write ../map/world.json.
Rings are flat [x0, y0, dx, dy, ...] in integer milli-degrees: x=(lon+180)*1000, y=(90-lat)*1000. Run: python3 build_geo.py"""
import json, sys, unicodedata, collections
from pathlib import Path
from shapely.geometry import shape, box, Point, MultiPolygon, Polygon
from shapely.ops import unary_union
from shapely import make_valid
import coffee_data as D
import zones as Z

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / 'data'
OUT = ROOT / 'map'; OUT.mkdir(exist_ok=True)

def norm(s):
    s = unicodedata.normalize('NFKD', str(s)).encode('ascii', 'ignore').decode().lower()
    return ' '.join(s.replace('-', ' ').replace("'", '').replace('`', '').split())

def clean(g):
    if g is None or g.is_empty: return g
    return g if g.is_valid else make_valid(g).buffer(0)

# ---- sources
ne0 = json.load(open(DATA / 'ne_10m_admin_0_countries.geojson'))['features']
ne1 = json.load(open(DATA / 'ne_10m_admin_1_states_provinces.geojson'))['features']
NE1 = collections.defaultdict(dict)
for f in ne1:
    p = f['properties']
    if p.get('name'): NE1[p['admin']].setdefault(norm(p['name']), []).append(f['geometry'])
GB = {}
def gb(layer):
    if layer not in GB:
        d = json.load(open(DATA / 'gb' / f'{layer}.geojson'))
        m = collections.defaultdict(list)
        for f in d['features']: m[norm(f['properties']['shapeName'])].append(f['geometry'])
        GB[layer] = m
    return GB[layer]
IB = {}
for uf in (11, 29, 31, 32, 33, 35, 41):
    for f in json.load(open(DATA / 'ibge' / f'geo_{uf}.json'))['features']: IB[int(f['properties']['codarea'])] = f['geometry']

def geoms_to_union(gl): return clean(unary_union([clean(shape(g)) for g in gl]))

NE0 = {f['properties']['ADMIN']: f['geometry'] for f in ne0}
def resolve(r, spec=None):
    c = D.COUNTRIES[r['country']]; spec = spec or r['geom']; miss = []
    if spec[0] == 'pt': return None, [spec[1], spec[2]], miss
    if spec[0] == 'a': return clean(shape(NE0[c['ne']])), None, miss
    if spec[0] == 'x':
        g, _, miss = resolve(r, spec[1])
        if g is None: return None, None, miss
        return clean(g.intersection(unary_union([box(*b) for b in spec[2]]))), None, miss
    gl = []
    if spec[0] == 'ne':
        for n in spec[1]:
            k = norm(n); m = NE1[c['ne']]
            if k in m: gl += m[k]
            else: miss.append(n)
    elif spec[0] == 'gb':
        m = gb(spec[1])
        for n in spec[2]:
            k = norm(n)
            hit = m.get(k) or m.get(k + ' ')  # exact only
            if hit: gl += hit
            else: miss.append(n)
    elif spec[0] == 'ibge':
        for code in spec[1]:
            if code in IB: gl.append(IB[code])
            else: miss.append(code)
    if not gl: return None, None, miss
    return geoms_to_union(gl), None, miss

def q(x, y): return round((x + 180) * 1000), round((90 - y) * 1000)   # milli-degrees from (-180, 90)

def rings(g, tol, min_area=0.0):
    """Polygon list for the page: [[ring, ring...], ...]; ring = flat [x0, y0, dx, dy, ...] in milli-degrees."""
    polys = [g] if g.geom_type == 'Polygon' else [p for p in getattr(g, 'geoms', []) if p.geom_type == 'Polygon']
    out = []
    for p in polys:
        if p.area < min_area: continue
        p = p.simplify(tol, preserve_topology=True)
        if p.is_empty or p.geom_type != 'Polygon': continue
        rs = []
        for ring in [p.exterior, *p.interiors]:
            pts = []; last = None
            for x, y in ring.coords[:-1]:
                pt = q(x, y)
                if pt != last: pts.append(pt); last = pt
            if len(pts) < 3: continue
            flat = [pts[0][0], pts[0][1]]
            for (x0, y0), (x1, y1) in zip(pts, pts[1:]): flat += [x1 - x0, y1 - y0]
            rs.append(flat)
        if rs: out.append(rs)
    return out

def ll(x, y): return [round(x, 3), round(y, 3)]

def label_pt(g):
    polys = [g] if g.geom_type == 'Polygon' else list(g.geoms)
    big = max(polys, key=lambda p: p.area)
    pt = big.representative_point(); return [pt.x, pt.y]

def zone_band(r):
    """Altitude band used to clip the outline, and where it came from."""
    if r.get('noclip'): return None, None
    if r.get('zalt'): return Z.parse_band(r['zalt']), 'set'
    sp = r.get('sp') or D.COUNTRIES[r['country']]['sp']
    if r.get('alt'):
        b = Z.parse_band(r['alt']); return (b, 'region') if b else (None, None)
    if sp in ('R', 'L'): return None, None            # country ranges describe arabica; robusta/liberica lowlands are not clipped
    b = Z.parse_band(D.COUNTRIES[r['country']]['alt']); return (b, 'country') if b else (None, None)

ZSTATS = []
regions, problems = [], []
for i, r in enumerate(D.REGIONS):
    g, pt, miss = resolve(r)
    zone = None; zinfo = None
    if g is not None:
        band, bsrc = zone_band(r)
        if band:
            zg, st = Z.clip(g, band, r.get('sp'))
            ok = zg is not None and st['km2_zone'] >= max(3, 0.01 * st['km2_admin'])
            zinfo = {'lo': band[0], 'hi': band[1], 'by': bsrc, 'km2': st['km2_zone'], 'km2_admin': st['km2_admin'], 'ok': ok}
            ZSTATS.append((r['country'], r['name'], band, bsrc, st, ok))
            if ok: zone = zg
    if miss: problems.append((r['country'], r['name'], miss))
    c = D.COUNTRIES[r['country']]
    rec = {'id': i, 'country': r['country'], 'name': r['name'], 'sp': r.get('sp') or c['sp'],
           'alt': r.get('alt'), 'flavor': r.get('flavor'), 'var': r.get('var') or c['var'], 'proc': r.get('proc') or c['proc'],
           'harvest': r.get('harvest') or c['harvest'], 'note': r.get('note'),
           'inh': [k for k in ('var', 'proc', 'harvest') if not r.get(k)] + (['alt'] if not r.get('alt') else [])}
    if zinfo: rec['zone'] = zinfo
    if g is not None:
        shp = zone if zone is not None else g
        b = shp.bounds; lp = label_pt(shp)
        if zone is not None:
            ext = max(b[2] - b[0], b[3] - b[1])
            tol = min(0.02, max(0.0025, ext / 300))          # coarser for big regions: keeps the file small
            minpart = max(0.00012, zone.area * 0.004)          # drop specks under ~0.4% of the zone (or ~1.5 km2)
            rec['g'] = rings(shp.buffer(tol * 0.6).buffer(-tol * 0.6), tol, minpart)
        else:
            rec['g'] = rings(shp, 0.004)
        if zone is not None: rec['ga'] = rings(g, max(0.006, (b[2] - b[0]) / 250), 0.0004)
        rec['c'] = ll(*lp)
        rec['box'] = [round(b[0], 3), round(b[1], 3), round(b[2], 3), round(b[3], 3)]
    elif pt:
        rec['p'] = ll(*pt); rec['c'] = rec['p']
    else:
        problems.append((r['country'], r['name'], 'NO GEOMETRY')); continue
    regions.append(rec)

# ---- countries: coffee countries from the 10m file, everything else from 50m
NOTINT = {'United States of America', 'Australia'}  # point-only producers: not tinted as coffee countries
coffee_ne = {c['ne']: k for k, c in D.COUNTRIES.items() if c['ne'] not in NOTINT}
countries, world = [], []
for f in ne0:
    n = f['properties']['ADMIN']
    if n in coffee_ne:
        g = clean(shape(f['geometry']))
        k = coffee_ne[n]; c = D.COUNTRIES[k]
        if n in ('United States of America',):  # keep Hawaii and the mainland, drop Alaska detail for weight
            g = clean(g.intersection(box(-180, 18, -60, 50)))
        countries.append({'name': k, 'iso': c['iso'], 'g': rings(g, 0.01, 0.0004), 'c': ll(*label_pt(g))})
# Antarctica is cut off by the box
out = {'regions': regions, 'countries': countries}
(OUT / 'world.json').write_text(json.dumps(out, ensure_ascii=False, separators=(',', ':')))
print(len(regions), 'regions;', len(countries), 'coffee countries;', (OUT / 'world.json').stat().st_size, 'bytes')
for p in problems: print('PROBLEM', p)
json.dump([[c, n, b, bs, st, ok] for c, n, b, bs, st, ok in ZSTATS], open(DATA / 'zones_report.json', 'w'), ensure_ascii=False, indent=0)
print(sum(1 for z in ZSTATS if z[5]), 'clipped to altitude band;', sum(1 for z in ZSTATS if not z[5]), 'kept as admin outline (band too small)')
for z in ZSTATS:
    if not z[5]: print('  NOCLIP', z[0], z[1], z[2], z[4])
