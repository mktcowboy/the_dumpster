# Coffee regions of the world

A single-file interactive atlas of the world's coffee-growing regions on **satellite imagery**, in the style of `reports/burgundy-wine/`:
`report.template.html` + `map/app.js` + a Python assembler produce one `coffee-regions.html` (about 1.9 MB).
The map is a real slippy map (MapLibre GL JS, embedded in the file) over Esri World Imagery, zoomable from the whole belt down to individual farms.
**It needs an internet connection** for the imagery and terrain tiles; the outlines, panels, chart and table are inside the file.

- **229 regions in 53 countries, 216 drawn as growing zones**: the region's administrative units (Natural Earth admin-1, geoBoundaries ADM1/ADM2, IBGE mesoregions) clipped to its altitude band with elevation tiles. The unit itself shows as a dashed line. No regions are points any more.
- **110 named producers** (co-operatives, estates, mills, exporters, growers' bodies) pinned on the map, each with a website the build checked.
- Every region shows altitude, varieties, processing, harvest season and typical cup. Country panels show USDA 2026/27 output and FAOSTAT 2023 tonnage.
- Overlays: semi-transparent species-coloured fills with crisp outlines (fade out toward farm zoom so the imagery shows), coffee belt between the Tropics, producing-country borders, region/country labels.
- Optional layers: Esri place names and roads, altitude band 600-2,200 m (colour-relief from elevation tiles), 3D terrain with tilt, globe view.
- Production data: USDA FAS *Coffee: World Markets and Trade*, July 2026.

## Tile services and licences (check before publishing widely)
- Imagery: Esri World Imagery, streamed from `server.arcgisonline.com` without an API key. Attribution is shown in the map ("Imagery © Esri, Vantor, Earthstar Geographics and the GIS User Community"). Esri licenses this under its Master License Agreement; heavy or commercial/public use should move to an ArcGIS Location Platform key or another imagery provider (change the `esri` source in `map/app.js`).
- Elevation: Mapterhorn (`tiles.mapterhorn.com`, terrarium encoding, zoom 12), a free community service; attribution shown when the altitude layer or 3D terrain is on.
- Place-name overlay: Esri Reference tiles (Esri, HERE, Garmin, OpenStreetMap contributors).
- Engine: MapLibre GL JS 5.24 (BSD-3-Clause), copied unmodified from npm into `vendor/`.

## Data quality
Each country carries `chk`: `v` = region figures checked against national coffee bodies/published pages (Ethiopia, Kenya, Indonesia, Jamaica, Guatemala, Honduras, Costa Rica, Colombia, Brazil); `c` = compiled from general references, not field-checked (44 countries). Where a regional altitude is unknown the panel shows the country-wide range tagged "country-wide". Outlines are simplified to about 400 m and are administrative boundaries, so they do not follow farm edges. See section VI of the page.

## Layout
```
coffee-regions.html        built output (open directly; needs internet for tiles)
report.template.html       page template with {{placeholders}}
map/app.js                 interactive layer (MapLibre map, labels, panels, chart, table)
map/world.json             generated geometry (regions, coffee countries) as compact milli-degree rings
vendor/maplibre-gl.{js,css}  embedded map engine
scripts/coffee_data.py     the dataset: countries, regions, sources (edit this)
scripts/zones.py           altitude clipping of outlines (Mapterhorn elevation tiles, cached in data/dem/)
scripts/build_geo.py       resolve geometry and growing zones -> map/world.json (+ data/zones_report.json)
scripts/producers.py       named producers (edit this)
scripts/build_producers.py geocode, link-check and assign producers -> map/producers.json (+ data/producers_report.json)
scripts/build.py           assemble coffee-regions.html
scripts/fetch_data.sh, fetch_gb.py   download raw boundary inputs
scripts/shoot_gl.py        headless screenshots (playwright + chrome with swiftshader WebGL)
screenshots/               rendered views (world, Yirgacheffe, Huila, farm zoom, altitude, 3D, globe, Kona, dark, mobile)
tasks/report.md            notes, decisions, open gaps
```

## Rebuild
```
sh scripts/fetch_data.sh                       # raw boundaries (not committed)
(cd scripts && python3 fetch_gb.py CHN:ADM2 CRI:ADM2 ETH:ADM2 IDN:ADM2 IND:ADM2 KEN:ADM1 NPL:ADM2 TLS:ADM1 TZA:ADM1)
python3 -m venv .venv && .venv/bin/pip install shapely numpy pillow scikit-image rasterio requests playwright
(cd scripts && ../.venv/bin/python build_geo.py)          # first run downloads about 2,000 elevation tiles (~6 min)
.venv/bin/python scripts/build_producers.py               # Nominatim geocoding (1 req/s, cached) + link checks
(cd scripts && ../.venv/bin/python build_deep.py && ../.venv/bin/python build.py)
.venv/bin/python scripts/shoot_v4.py                      # optional screenshots -> screenshots/v4/
```
Add a region: add an `R(...)` line in `scripts/coffee_data.py` with `G(...)` (geoBoundaries names), `N(...)` (Natural Earth admin-1), `I(...)` (IBGE), `A()` (whole country), `X(spec, box, ...)` (a unit clipped to boxes) or `P(lon, lat)`. Its `alt` range clips the outline; `zalt=` sets a band when `alt` is missing, `noclip=True` keeps the plain unit.
Add a producer: add a `P(...)` line in `scripts/producers.py` (country, name, kind, town for geocoding, url, description; optional region and `ll=`). Producers whose site does not load and name them are dropped automatically.

## v3: country and region detail (7 Dec 2026)
- Country panels: production (bags and tonnes), area (ha and acres), yield per acre, farms, smallholder share, arabica/robusta split, exports and top destinations, ports, national body, notes; each figure has a source chip.
- Regions ranked inside each country panel (sort by output, share, area, acres, farms); region panels show volume, share, area, farms and named producers.
- New "Countries by volume and area" sortable table (section IV).
- Data pipeline: `scripts/fetch_deep.sh` (inputs into data/deep/), `scripts/build_deep.py` -> map/deep.json, `scripts/deep_curated.py` (hand-entered, cited facts), then `build_geo.py`/`build.py`. Screenshots: `scripts/shoot_deep.py` -> screenshots/deep/.
- Unpublished figures are shown as "Not published in the sources used", never estimated. Raw large inputs (FAOSTAT csv, PSD csv, GAIN PDFs) are not in the repo; fetch_deep.sh re-downloads them.

## v4: growing zones, producers, more data (8 Dec 2026)
- **Growing zones.** Each outline is now the land inside its admin units that lies within the region's altitude band (Mapterhorn terrarium tiles, z7–z10 by region size, ~250 m smoothing, patches under ~1.5 km² dropped). Yirgacheffe shrinks to 50% of Gedeo zone, Huila to 32%, Shevaroys to 1.5% of Salem district. Panels give the zone area against the unit area and say the shape is derived. Robusta/liberica regions without their own range are not clipped. Brazilian regions inheriting the country range (0–1,500 m) are barely clipped.
- **Points to shapes.** The 22 point regions are now drawn: admin-1 units where they exist (Jazan, Benguet, Sultan Kudarat, Kandy/Matale, Chiayi/Yunlin, Lobaye, Forest Guinea...) or an island/province clipped to a box (Kona, Ka'u, Puna-Hamakua, Maui, Kauai, Atherton, Jamaica High Mountain, Puerto Rico, Galápagos, Kaffa, Pyin Oo Lwin, Tenom, Xinglong), all clipped to an altitude band.
- **Producers.** 166 candidates written in `scripts/producers.py`; 110 kept after the link check (9 of them sites that refuse bots, labelled). Pins coloured by kind, labels from zoom 9, a producer panel, region and country producer lists, a searchable directory (section VI) and producers in the search box.
- **Mexico** state volumes from SIAP 2024 (all 7 regions; coffee cherry, as published). **Honduras** department volumes from IHCAFE 2022-23 via La Prensa (4 regions with totals, Opalaca note only), plus 2024-25 figures in notes.
- **History.** FAOSTAT green coffee 1961–2024 per country as a chart in each country panel.
- Not found: Kenya county volumes (source domain does not resolve from the build machine), Peru region tonnes, Guatemala departments, Ethiopian zones.
