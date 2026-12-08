"""Build the standalone atlas: report.template.html + map/app.js + map/world.json + relief images -> coffee-regions.html
Run from this folder's parent:  python3 build/build_geo.py && python3 build/build.py"""
import base64, datetime, json, re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import coffee_data as D

ROOT = Path(__file__).resolve().parent.parent
html = (ROOT / 'report.template.html').read_text()
world = json.loads((ROOT / 'map' / 'world.json').read_text())
js = (ROOT / 'map' / 'app.js').read_text()

def uri(path, mime):
    return f'data:{mime};base64,' + base64.b64encode((ROOT / 'map' / path).read_bytes()).decode()

# USDA split: arabica / robusta from PSD Online (2026/27, thousand bags), via map/deep.json built by build_deep.py
deep = json.loads((ROOT / 'map' / 'deep.json').read_text())
usda = {}
for k, (a, b) in D.USDA.items():
    p = (deep['countries'].get(k, {}).get('psd') or {}).get('2026') or {}
    ar, ro = p.get('arab'), p.get('rob')
    if ar is None or ro is None or abs(ar + ro - b) > 1: ar = ro = None
    usda[k] = [a, b, ar, ro]
order = sorted(usda, key=lambda k: -usda[k][1])
usda_rank = {k: i + 1 for i, k in enumerate(order)}
TOT_WORLD, ARAB_T, ROB_T = deep['world']['2026']['prod'], deep['world']['2026']['arab'], deep['world']['2026']['rob']
regions = world['regions']
used_src = []
for c in D.COUNTRIES.values():
    for s in c['src']:
        if s not in used_src: used_src.append(s)
for s in ('usda', 'fao', 'wcr'):
    if s not in used_src: used_src.append(s)
src_order = ['usda', 'fao', 'wcr'] + [s for s in used_src if s not in ('usda', 'fao', 'wcr')]
rn = {s: i + 1 for i, s in enumerate(src_order)}

countries_meta = {}
for k, c in D.COUNTRIES.items():
    countries_meta[k] = {kk: c[kk] for kk in ('iso', 'sp', 'var', 'proc', 'harvest', 'alt', 'blurb', 'src', 'chk', 'cont')}
meta = {'usda': usda, 'usda_rank': usda_rank, 'usda_n': len(usda), 'fao': {k: v for k, v in D.FAO.items() if k in D.COUNTRIES},
        'countries': countries_meta, 'sources': {s: list(D.SOURCES[s]) for s in src_order}, 'deep': deep,
        'prod': json.loads((ROOT / 'map' / 'producers.json').read_text())}
PROD = meta['prod']
PROD['meta']['checked_txt'] = datetime.date.fromisoformat(PROD['meta']['checked']).strftime('%-d %B %Y')
n_zone = sum(1 for r in regions if (r.get('zone') or {}).get('ok'))
# fao keys for countries whose FAO name differs
for k in D.COUNTRIES:
    if k in D.FAO: meta['fao'][k] = D.FAO[k]

n_reg = len(regions); n_pts = sum(1 for r in regions if 'p' in r); n_poly = n_reg - n_pts
n_cty = len({r['country'] for r in regions})
tiles = [
  (f'{TOT_WORLD/1000:.1f}<small> M bags</small>', 'World production forecast for 2026/27, 60-kg bags of green coffee (USDA, July 2026)'),
  (f'{n_reg}', f'Growing regions on the map, in {n_cty} countries; {n_zone} drawn as growing zones clipped to their altitude band'),
  (f'{PROD["meta"]["n"]}', f'Named producers pinned on the map (co-operatives, estates, mills, exporters), each with a checked website'),
  (f'{ARAB_T/TOT_WORLD*100:.0f}<small> %</small>', f'Arabica share of 2026/27 output ({ARAB_T/1000:.1f} M bags); robusta is {ROB_T/1000:.1f} M'),
  (f'{71900/TOT_WORLD*100:.0f}<small> %</small>', 'Brazil\'s share of world output, 71.9 M bags forecast, the largest crop on record'),
  (f'{(71900+32500+13400)/TOT_WORLD*100:.0f}<small> %</small>', 'Brazil, Vietnam and Colombia together'),
  (f'{31400/32500*100:.0f}<small> %</small>', 'Share of Vietnam\'s crop that is robusta, making it the world\'s robusta leader (31.4 M bags)'),
  ('23.4°', 'Latitude of the Tropics of Cancer and Capricorn, which bound the coffee belt'),
  ('600–2,200<small> m</small>', 'Typical altitude range of arabica on this map; robusta sits mostly below 800 m'),
]
tiles_html = ''.join(f'<div class="tile"><div class="n">{n}</div><div class="l">{l}</div></div>' for n, l in tiles)
refs_html = ''.join(f'<li id="r-{s}"><a href="{D.SOURCES[s][1]}" target="_blank" rel="noopener">{D.SOURCES[s][0]}</a></li>' for s in src_order)
geo_html = ''.join(f'<li><a href="{u}" target="_blank" rel="noopener">{t}</a></li>' for t, u in D.SRC_GEO)
verified = [k for k, c in D.COUNTRIES.items() if c['chk'] == 'v']
compiled = [k for k, c in D.COUNTRIES.items() if c['chk'] != 'v']
pts = [f"{r['name']} ({r['country']})" for r in regions if 'p' in r]
gaps = (f'<p><b>Checked against sources in this build ({len(verified)} countries):</b> {", ".join(verified)}. Their region altitudes, harvest windows and cup notes were compared with the national coffee bodies or published regional pages listed above.</p>'
        f'<p><b>Compiled ({len(compiled)} countries):</b> {", ".join(compiled)}. Figures come from general references (ICO, Wikipedia country articles, USDA, FAOSTAT) and were not independently checked at region level. Where a regional altitude was not confirmed the panel shows the country-wide range and says so.</p>'
        f'<p><b>Growing zones are derived, not surveyed.</b> {n_zone} of {n_reg} regions are drawn as their administrative units clipped to an altitude band; {sum(1 for r in regions if (r.get("zone") or {}).get("by") == "country")} of those use the country-wide range because no regional range was confirmed, and {sum(1 for r in regions if (r.get("zone") or {}).get("by") == "set")} use a band set for the map where the region has none (Hawaii, Malaysia, Hainan, Taiwan, Galápagos). The zones still contain forest, towns and pasture at the right altitude. The administrative units underneath are larger than formal origin areas: the Guatemala and Honduras regions are Anacafé and IHCAFE promotion areas that cross department lines, Brazil uses IBGE mesoregions, and Brazilian regions without their own range use the country range (0–1,500 m), which clips almost nothing. Areas without a usable boundary of their own (Kaffa, Pyin Oo Lwin, Tenom, Xinglong, Jamaica High Mountain, and the Hawaii, Atherton, Puerto Rico and Galápagos areas) are a box around the known growing area, clipped to land and the altitude band.</p>'
        + (f'<p><b>Points ({n_pts}):</b> {"; ".join(pts)}.</p>' if pts else '') +
        f'<p><b>Not covered:</b> producers below roughly 10,000 t (for example Cambodia, Sierra Leone, Liberia, Gabon, Paraguay, Belize, Trinidad, Fiji, Vanuatu) and single estates. The 2025 reorganisation of Costa Rica\'s ICAFE regions from eight to seven is noted but the eight historical regions are drawn because they are still on bags. Vietnam uses pre-2025 provinces. Harvest windows are typical and shift by altitude and year.</p>')
deeprefs = ''.join(f'<li><a href="{u}" target="_blank" rel="noopener">{t}</a></li>' for t, u in deep['src'].values())
cv = json.loads((ROOT / 'map' / 'deep_coverage.json').read_text())
deepcov = (f'<p><b>Coverage of the detailed figures.</b> Countries ({len(D.COUNTRIES)}): USDA output, exports and arabica/robusta split for {cv.get("country.psd",0)}; FAOSTAT tonnes, harvested area and yield for {cv.get("country.fao",0)}; '
           f'top export destinations for {cv.get("country.dest_top",0)}; farm or farmer counts for {cv.get("country.farms",0)}; smallholder share for {cv.get("country.small",0)}; a national-body area figure for {cv.get("country.area",0)}; '
           f'main ports for {cv.get("country.ports",0)}; national coffee body for {cv.get("country.body",0)}; an official sub-national breakdown for {cv.get("country.breakdown",0)} (Ethiopia, Indonesia, Peru, Costa Rica).</p>'
           f'<p>Regions ({len(D.REGIONS)}): production tonnes for {cv.get("region.t",0)} (Brazil 15, Colombia 14, India 8, Mexico 7, Honduras 4, Vietnam 3); share of national output for {cv.get("region.share",0)}; planted area for {cv.get("region.ha",0)}; '
           f'farm counts for {cv.get("region.farms",0) + cv.get("region.farms_detail",0)}; regional-state or province context only for {cv.get("region.state",0)} (Ethiopia, Indonesia); '
           f'{PROD["meta"]["n"]} named producers on the map, in {len({(p["country"], p.get("region")) for p in PROD["list"] if p.get("region")})} regions. The other {len(D.REGIONS) - cv.get("region.any",0)} regions have no published region-level figure in the sources used, and their panels say so.</p>'
           '<p><b>Not available for this build:</b> USDA 2026 Coffee Annual reports for Vietnam, Uganda, China, Ecuador and several smaller origins (Vietnam uses the 2025 report); zone-level volumes for Ethiopia (ECTA publishes regional-state shares only); '
           'county volumes for Kenya (the Kenya News Agency report on 2023/24 county output could not be reached), department volumes for Guatemala, region volumes for Peru beyond the four USDA shares, Honduras volumes for Intibucá and Olancho, and province volumes for Gia Lai, Kon Tum and the northern Vietnamese provinces. '
           'Brazil farm counts are from the 2017 agricultural census; Colombia producer counts are 2023, areas and output 2024. Colombia EVA labels output as parchment or green ("pergamino o seco de trilla"); its total matches FAOSTAT green coffee, so shares are the safer comparison.</p>')
repl = {'n:regions': n_reg, 'n:countries': n_cty, 'n:poly': n_poly, 'n:pts': n_pts, 'n:src': len(src_order),
        't:world': f'{TOT_WORLD/1000:.0f}', 't:brazilpct': f'{71900/TOT_WORLD*100:.0f}', 't:top3': f'{(71900+32500+13400)/TOT_WORLD*100:.0f}',
        't:arabpct': f'{ARAB_T/TOT_WORLD*100:.0f}', 'tiles': tiles_html, 'refs': refs_html, 'geocredits': geo_html, 'gaps': gaps,
        'n:zones': n_zone, 'n:prod': PROD['meta']['n'], 'n:prodc': len({p['country'] for p in PROD['list']}),
        'prodchecked': datetime.date.fromisoformat(PROD['meta']['checked']).strftime('%-d %B %Y'), 'prodropped': PROD['meta']['dropped'],
        'built': datetime.date.today().strftime('%-d %B %Y'), 'deeprefs': deeprefs, 'deepcov': deepcov}
for k, v in repl.items(): html = html.replace('{{' + k + '}}', str(v))
html = re.sub(r'\{\{rn:(\w+)\}\}', lambda m: str(rn[m.group(1)]), html)
def js_safe(o): return json.dumps(o, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')
html = html.replace('{{css:maplibre}}', (ROOT / 'vendor' / 'maplibre-gl.css').read_text()).replace('{{js:maplibre}}', (ROOT / 'vendor' / 'maplibre-gl.js').read_text().replace('</script', '<\\/script'))
html = html.replace('{{data:world}}', js_safe(world)).replace('{{data:meta}}', js_safe(meta)).replace('{{js:app}}', js)
left = re.findall(r'\{\{[^}]+\}\}', html)
assert not left, left
out = ROOT / 'coffee-regions.html'
out.write_text(html)
print(f'wrote {out} {out.stat().st_size/1e6:.2f} MB; {n_reg} regions ({n_poly} outlines, {n_pts} points), {n_cty} countries, {len(src_order)} sources')
