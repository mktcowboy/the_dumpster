"""Apply the v3 'deep data' changes to the v2 sources (map/app.js, report.template.html, scripts/build.py). Idempotent."""
from pathlib import Path
H = Path(__file__).resolve().parent; ROOT = H.parent.parent
def rd(p): return (ROOT / p).read_text()
def wr(p, s): (ROOT / p).write_text(s)
def sub(s, old, new, label):
    assert old in s, 'anchor missing: ' + label
    return s.replace(old, new, 1)

# ---------------- app.js
s = rd('map/app.js')
if 'DEEP DATA (v3)' not in s:
    s = sub(s, '  function selectRegion(r, zoom) {', (H / 'deep_panels.js').read_text() + '  function selectRegion(r, zoom) {', 'selectRegion')
    s = sub(s, """      (r.note ? '<p class="mp-note">' + esc(r.note) + '</p>' : '') +
      '<h4>More in ' + esc(r.country) + '</h4>' + regionList(r.country, r) +""",
             """      (r.note ? '<p class="mp-note">' + esc(r.note) + '</p>' : '') +
      '<h4>Volume, area and farms</h4>' + deepRegion(r) +
      '<h4>More in ' + esc(r.country) + '</h4>' + regionList(r.country, r) +""", 'region panel')
    i = s.index('  function selectCountry(name, zoom) {'); j = s.index('  function home() {')
    s = s[:i] + (H / 'select_country.js').read_text() + s[j:]
    s = sub(s, "    if (f) out.push(fmt(f / 1e6, 2) + ' Mt green coffee in 2023, FAOSTAT');",
            "    var f2 = DP.countries[c] && DP.countries[c].fao;\n    if (f2) out.push(fmt(f2.t / 1e6, 2) + ' Mt green coffee in ' + f2.y + ', FAOSTAT'); else if (f) out.push(fmt(f / 1e6, 2) + ' Mt green coffee in 2023, FAOSTAT');", 'usdaLine')
    s = sub(s, "  home();\n\n  /* ================================================================== PRODUCER CHART */",
            "  home();\n  window.__atlas = { selectCountry: selectCountry, selectRegion: selectRegion, R: R };\n\n  /* ================================================================== PRODUCER CHART */", 'home')
    s = sub(s, "  /* ================================================================== THEME */", (H / 'world_table.js').read_text() + "\n  /* ================================================================== THEME */", 'theme')
    wr('map/app.js', s)

# ---------------- template
t = rd('report.template.html')
if 'id="cty-table"' not in t:
    t = sub(t, "{{css:maplibre}}\n</style>", (H / 'style.css').read_text() + "{{css:maplibre}}\n</style>", 'css')
    for a, b in [('<div class="sec-no">VI.</div>', '<div class="sec-no">VII.</div>'), ('<div class="sec-no">V.</div>', '<div class="sec-no">VI.</div>'), ('<div class="sec-no">IV.</div>', '<div class="sec-no">V.</div>')]:
        t = sub(t, a, b, a)
    t = t.replace('<a href="#producers">Producers</a>', '<a href="#producers">Producers</a><a href="#countries">Countries</a>')
    t = sub(t, '<section id="regions" class="alt">', (H / 'countries_section.html').read_text() + '<section id="regions" class="alt">', 'regions section')
    t = sub(t, '  <h4 id="geo">Geometry and terrain</h4>', '''  <h4 id="deep-refs">Country and region detail (figures in the panels and the countries table)</h4>
  <ol class="refs">{{deeprefs}}</ol>
  <div class="note">{{deepcov}}</div>
  <h4 id="geo">Geometry and terrain</h4>''', 'geo')
    t = t.replace('USDA does not list several mapped countries separately (Rwanda, Burundi, Yemen, the Caribbean, DR Congo and others): see their FAOSTAT 2023 tonnages in the country panel.',
                  'USDA does not list several mapped countries separately (Rwanda, Burundi, Yemen, the Caribbean, DR Congo and others): see their FAOSTAT 2024 tonnages in the country panel and the countries table below.')
    wr('report.template.html', t)

# ---------------- build.py
b = rd('scripts/build.py')
if "deep = json.loads" not in b:
    old = b[b.index('# USDA split'):b.index('order = sorted(usda')]
    b = b.replace(old, '''# USDA split: arabica / robusta from PSD Online (2026/27, thousand bags), via map/deep.json built by build_deep.py
deep = json.loads((ROOT / 'map' / 'deep.json').read_text())
usda = {}
for k, (a, b) in D.USDA.items():
    p = (deep['countries'].get(k, {}).get('psd') or {}).get('2026') or {}
    ar, ro = p.get('arab'), p.get('rob')
    if ar is None or ro is None or abs(ar + ro - b) > 1: ar = ro = None
    usda[k] = [a, b, ar, ro]
''')
    b = sub(b, "TOT_WORLD, ARAB_T, ROB_T = 189667, 105867, 83800", "TOT_WORLD, ARAB_T, ROB_T = deep['world']['2026']['prod'], deep['world']['2026']['arab'], deep['world']['2026']['rob']", 'tot')
    b = sub(b, "'countries': countries_meta, 'sources': {s: list(D.SOURCES[s]) for s in src_order}}", "'countries': countries_meta, 'sources': {s: list(D.SOURCES[s]) for s in src_order}, 'deep': deep}", 'meta')
    b = sub(b, "        'built': datetime.date.today().strftime('%-d %B %Y')}", "        'built': datetime.date.today().strftime('%-d %B %Y'), 'deeprefs': deeprefs, 'deepcov': deepcov}", 'built')
    b = sub(b, "repl = {'n:regions'", (H / 'build_cov.py.txt').read_text() + "repl = {'n:regions'", 'repl')
    wr('scripts/build.py', b)
print('v3 applied')
