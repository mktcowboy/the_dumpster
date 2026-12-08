"""Merge the deep-data sources into map/deep.json for the country/region panels and the world table.
Inputs: data/deep/{psd_coffee.csv|zip, fao_coffee.json, comtrade.json, sidra_meso_2024.json, censo_estab.json, eva_cafe.json}
plus scripts/deep_curated.py (hand-entered facts from GAIN, Coffee Board of India, UPRA/SICA, ICAFE, provincial sources)."""
import csv, io, json, sys, zipfile
from collections import defaultdict
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import coffee_data as D
import deep_curated as K

ROOT = Path(__file__).resolve().parent.parent
DD = ROOT / 'data' / 'deep'
HA_AC = 2.47105
PSD_NAME = {'Ivory Coast': "Cote d'Ivoire", 'DR Congo': 'Congo (Kinshasa)'}
FAO_NAME = {'Vietnam': 'Viet Nam', 'Bolivia': 'Bolivia (Plurinational State of)', 'Laos': "Lao People's Democratic Republic", 'Tanzania': 'United Republic of Tanzania',
            'Venezuela': 'Venezuela (Bolivarian Republic of)', 'China': 'China, mainland', 'Taiwan': 'China, Taiwan Province of', 'DR Congo': 'Democratic Republic of the Congo',
            'United States': 'United States of America', 'Ivory Coast': "CÃ´te d'Ivoire"}

# ---------------------------------------------------------------- USDA PSD
psd = defaultdict(dict)
_psd = open(DD / 'psd_coffee.csv') if (DD / 'psd_coffee.csv').exists() else io.TextIOWrapper(zipfile.ZipFile(DD / 'psd_coffee.zip').open('psd_coffee.csv'))
for r in csv.DictReader(_psd):
    psd[(r['Country_Name'], int(r['Market_Year']))][r['Attribute_Description']] = float(r['Value'])
def psd_c(name):
    n = PSD_NAME.get(name, name); out = {}
    for my in (2026, 2025):
        v = psd.get((n, my))
        if v and v.get('Production', 0) > 0:
            out[my] = {'prod': v.get('Production'), 'arab': v.get('Arabica Production'), 'rob': v.get('Robusta Production'),
                       'oth': v.get('Other Production'), 'exp': v.get('Exports'), 'bexp': v.get('Bean Exports'), 'dom': v.get('Domestic Consumption')}
    return out
WORLD = {}
for my in (2026, 2025):
    tot = {'prod': 0, 'arab': 0, 'rob': 0}
    for (n, y), v in psd.items():
        if y == my and n != 'European Union':
            for k, a in (('prod', 'Production'), ('arab', 'Arabica Production'), ('rob', 'Robusta Production')): tot[k] += v.get(a, 0)
    WORLD[my] = tot

# ---------------------------------------------------------------- FAOSTAT
fao = json.load(open(DD / 'fao_coffee.json'))
def fao_c(name):
    f = fao.get(FAO_NAME.get(name, name))
    if not f: return None
    for y in (2024, 2023):
        ha, t, yl = f.get(f'Area harvested|{y}'), f.get(f'Production|{y}'), f.get(f'Yield|{y}')
        if t and float(t[0]) > 0:
            o = {'y': y, 't': round(float(t[0])), 'tf': t[1]}
            if ha and float(ha[0]) > 0: o.update(ha=round(float(ha[0])), haf=ha[1])
            if yl and float(yl[0]) > 0: o.update(kgha=round(float(yl[0]), 1), yf=yl[1])
            return o
    return None

# ---------------------------------------------------------------- UN Comtrade top destinations
ctd = json.load(open(DD / 'comtrade.json'))
def dest_c(name):
    c = ctd.get(name)
    if not c or not c.get('rows'): return None
    rows = [r for r in c['rows'] if r['pc'] != 0 and not any(x in r['p'] for x in (', nes', 'Bunkers', 'Free Zones', 'Special Categories'))]
    world = [r for r in c['rows'] if r['pc'] == 0]
    key = 'kg' if sum(r['kg'] or 0 for r in rows) > 0 and (c.get('mirror') or (world and (world[0]['kg'] or 0) > 0)) else 'usd'
    tot = (world[0][key] if world and not c.get('mirror') else sum(r[key] or 0 for r in rows)) or 0
    if tot <= 0: return None
    rows.sort(key=lambda r: -(r[key] or 0))
    top = [[r['p'], round((r[key] or 0) / 1e6, 1), round(100 * (r[key] or 0) / tot, 1)] for r in rows[:5] if (r[key] or 0) > 0]
    return {'y': c['year'], 'mirror': bool(c.get('mirror')), 'by': key, 'tot': round(tot / 1e6, 1), 'top': top}

# ---------------------------------------------------------------- Brazil SIDRA (PAM 2024 + Censo 2017)
pam = defaultdict(dict)
for r in json.load(open(DD / 'sidra_meso_2024.json'))[1:]:
    if r['V'] in ('-', '...', 'X', ''): continue
    pam[r['D1C']][(r['D2C'], r['D4C'])] = float(r['V'])
cen = defaultdict(dict)
for r in json.load(open(DD / 'censo_estab.json'))[1:]:
    if r['V'] in ('-', '...', 'X', ''): continue
    cen[r['D1C']][(r['D4C'], r['D5C'])] = int(float(r['V']))
BR_TOT = pam['1']
def br_region(codes):
    def s(d, k): return sum(d[str(c)].get(k, 0) for c in codes)
    t = s(pam, ('214', '2723'))
    o = {'t': round(t), 'ha': round(s(pam, ('2313', '2723'))), 'ha_harv': round(s(pam, ('216', '2723'))),
         'split': [round(s(pam, ('214', '31619'))), round(s(pam, ('214', '31620')))], 'year': '2024', 'src': 'pam',
         'share': round(100 * t / BR_TOT[('214', '2723')], 1)}
    o['farms_detail'] = {'arab': s(cen, ('111647', '46302')), 'rob': s(cen, ('111648', '46302')), 'fam_arab': s(cen, ('111647', '46304')),
                         'fam_rob': s(cen, ('111648', '46304')), 'year': '2017', 'src': 'censo'}
    return o

# ---------------------------------------------------------------- Colombia EVA 2024 + SICA 2023
eva = {}
for r in json.load(open(DD / 'eva_cafe.json')):
    if r['a_o'] == '2024': eva[r['departamento']] = (float(r['sembrada']), float(r['cosechada']), float(r['prod']))
CO_TOT = sum(v[2] for v in eva.values())
SICA = {'Cauca': 93469, 'Huila': 84507, 'Antioquia': 76720, 'Tolima': 62682, 'Nariño': 39391, 'Santander': 33195, 'Caldas': 32255, 'Cundinamarca': 29135,
        'Valle del Cauca': 23081, 'Risaralda': 19119, 'Norte de Santander': 16808, 'Boyacá': 10896, 'Quindío': 5076, 'Magdalena': 5196}
CO_MAP = {'Huila': ['Huila'], 'Nariño': ['Nariño'], 'Cauca': ['Cauca'], 'Tolima': ['Tolima'], 'Antioquia': ['Antioquia'], 'Caldas': ['Caldas'], 'Risaralda': ['Risaralda'],
          'Quindío': ['Quindío'], 'Valle del Cauca': ['Valle del Cauca'], 'Santander': ['Santander'], 'Norte de Santander': ['Norte de Santander'],
          'Cundinamarca & Boyacá': ['Cundinamarca', 'Boyacá'], 'Sierra Nevada (Magdalena, Cesar, La Guajira)': ['Magdalena', 'Cesar', 'La Guajira'],
          'Putumayo & Caquetá': ['Putumayo', 'Caquetá']}
EVA_KEY = {'Valle del Cauca': ['Valle del Cauca', 'Valle Del Cauca', 'Valle']}
def eva_get(dep):
    for k in EVA_KEY.get(dep, [dep]):
        if k in eva: return eva[k]
    raise KeyError(dep)
def co_region(name):
    deps = CO_MAP[name]; v = [eva_get(d) for d in deps]; t = sum(x[2] for x in v)
    o = {'t': round(t), 'ha': round(sum(x[0] for x in v)), 'ha_harv': round(sum(x[1] for x in v)), 'share': round(100 * t / CO_TOT, 1), 'year': '2024', 'src': 'eva'}
    if name == 'Sierra Nevada (Magdalena, Cesar, La Guajira)':
        o['farms'] = 5196 + 10892; o['farms_note'] = 'SICA reports Cesar, La Guajira and Bolívar together (10,892) plus Magdalena (5,196).'
    elif all(d in SICA for d in deps): o['farms'] = sum(SICA[d] for d in deps)
    else: o['farms_note'] = 'SICA groups Putumayo and Caquetá with other departments under "Oficinas Coordinadoras" (6,159 producers in total).'
    if 'farms' in o: o['farms_src'] = 'upra'; o['farms_year'] = '2023'
    return o

# ---------------------------------------------------------------- FAOSTAT history 1961-2024 (production t, area ha)
faoh = json.load(open(DD / 'fao_coffee_hist.json'))
def hist_c(name):
    f = faoh.get(FAO_NAME.get(name, name))
    if not f or 'p' not in f: return None
    ys = sorted(int(y) for y in f['p'])
    return {'y0': ys[0], 'p': [f['p'].get(str(y)) for y in range(ys[0], ys[-1] + 1)], 'a': [f.get('a', {}).get(str(y)) for y in range(ys[0], ys[-1] + 1)]}
WORLD_HIST = hist_c('World')

# ---------------------------------------------------------------- Mexico SIAP 2024 (cherry)
siap = json.load(open(DD / 'siap_cafe_2024.json'))
def mx_region(state):
    v = siap['states'].get(state)
    if not v: return None
    return {'t': round(v['t_cherry']), 'tu': 'cherry', 'ha': round(v['ha']), 'ha_harv': round(v['ha_harv']), 'year': '2024', 'src': 'siap',
            'share': round(100 * v['t_cherry'] / siap['national']['t_cherry'], 1), 'share_base': f"of Mexico's {siap['national']['t_cherry']:,.0f} t of cherry (SIAP 2024)"}

# ---------------------------------------------------------------- assemble
regions_by_c = defaultdict(list)
for r in D.REGIONS: regions_by_c[r['country']].append(r)
BR_CODES = {r['name']: r['geom'][1] for r in D.REGIONS if r['country'] == 'Brazil'}
eth_share = dict(K.COUNTRY['Ethiopia']['breakdown']['rows'])
idn_t = dict(K.COUNTRY['Indonesia']['breakdown']['rows'])
out_c, out_r = {}, {}
for name in D.COUNTRIES:
    c = {'psd': psd_c(name), 'fao': fao_c(name), 'dest': dest_c(name), 'hist': hist_c(name)}
    c.update(K.COUNTRY.get(name, {})); out_c[name] = c
for name, rs in regions_by_c.items():
    for r in rs:
        key = name + '|' + r['name']; o = None
        if name == 'Brazil': o = br_region(BR_CODES[r['name']])
        elif name == 'Colombia': o = co_region(r['name'])
        elif name == 'Mexico': o = mx_region(r['name'])
        elif (name, r['name']) in K.REGION: o = dict(K.REGION[(name, r['name'])])
        elif name == 'Ethiopia':
            st = K.ETH_STATE[r['name']]
            o = {'state': [st, eth_share[st], 'g_ET'], 'note': f'Zone-level production is not published. The {st} regional state, which includes this zone, produced {eth_share[st]}% of national output (ECTA 3-year average).'}
        elif name == 'Indonesia' and r['name'] in K.IDN_PROV:
            p = K.IDN_PROV[r['name']]
            o = {'state': [p, idn_t[p], 'bps', 't'], 'note': f'Region-level output is not published. {p} province produced {idn_t[p]:,} t in 2023 (BPS); this region is one part of it.'}
        if o: out_r[key] = o
missing = [k for k in K.REGION if k[0] + '|' + k[1] not in out_r]
assert not missing, missing
IN_TOT = 360500
for k, o in out_r.items():
    if k.startswith('India|') and o.get('t'): o['share'] = round(100 * o['t'] / IN_TOT, 1); o['share_base'] = 'of India\'s 360,500 t (Coffee Board 2023-24)'
    if k.startswith('Vietnam|') and o.get('t'):
        f = out_c['Vietnam']['fao']; o['share'] = round(100 * o['t'] / f['t'], 1); o['share_base'] = f"of FAOSTAT's national {f['t']:,} t ({f['y']}); different source and year, indicative only"
    if k.startswith('Honduras|') and o.get('share'): o['share_base'] = 'of Honduras\'s 7,159,804 quintales (IHCAFE 2022-23); tonnes = quintales × 46 kg'
    if k.startswith('Brazil|'): o['share_base'] = 'of Brazil\'s 3,382,422 t (IBGE PAM 2024)'
    if k.startswith('Colombia|'): o['share_base'] = f'of the EVA 2024 department total ({round(CO_TOT):,} t)'
deep = {'countries': out_c, 'regions': out_r, 'world': WORLD, 'world_hist': WORLD_HIST, 'src': {k: list(v) for k, v in K.DSRC.items()}, 'ha_ac': HA_AC,
        'notes': {'eva_unit': 'EVA labels coffee output "pergamino o seco de trilla"; the 2024 department total (about 833,000 t) matches FAOSTAT green coffee (839,847 t), so figures are shown as reported and shares are the safer comparison.'}}
p = ROOT / 'map' / 'deep.json'
p.write_text(json.dumps(deep, ensure_ascii=False, separators=(',', ':')))
cov = defaultdict(int)
for n, c in out_c.items():
    for f in ('psd', 'fao', 'dest', 'hist', 'farms', 'small', 'area', 'ports', 'body', 'notes', 'breakdown'):
        if c.get(f): cov['country.' + f] += 1
    if c.get('dest') and c['dest'].get('top'): cov['country.dest_top'] += 1
for k, o in out_r.items():
    for f in ('t', 'share', 'ha', 'farms', 'farms_detail', 'state', 'producers'):
        if o.get(f): cov['region.' + f] += 1
    if o.get('producers'): cov['region.producer_names'] += len(o['producers'])
cov['region.any'] = len(out_r)
print(f'wrote {p} {p.stat().st_size/1e3:.0f} KB; {len(out_c)} countries, {len(out_r)} regions with deep data of {len(D.REGIONS)}')
for k in sorted(cov): print(f'  {k}: {cov[k]}')
json.dump(dict(cov), open(ROOT / 'map' / 'deep_coverage.json', 'w'), indent=1)
