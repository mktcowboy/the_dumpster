# Coffee regions of the world

A single-file interactive atlas of the world's coffee-growing regions on **satellite imagery**, in the style of `reports/burgundy-wine/`:
`report.template.html` + `map/app.js` + a Python assembler produce one `coffee-regions.html` (about 1.9 MB).
The map is a real slippy map (MapLibre GL JS, embedded in the file) over Esri World Imagery, zoomable from the whole belt down to individual farms.
**It needs an internet connection** for the imagery and terrain tiles; the outlines, panels, chart and table are inside the file.

- **229 regions in 53 countries.** 207 are administrative-unit outlines (Natural Earth admin-1, geoBoundaries ADM1/ADM2, IBGE mesoregions); 22 are points where no usable boundary exists (Hawaii, Saudi Arabia, Myanmar, Sri Lanka, Taiwan, Malaysia, etc.).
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
scripts/build_geo.py       resolve geometry -> map/world.json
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
pip install shapely
python3 scripts/build_geo.py && python3 scripts/build.py
python3 scripts/shoot_gl.py                    # optional screenshots
```
Add a region: add an `R(...)` line in `scripts/coffee_data.py` with `G(...)` (geoBoundaries names), `N(...)` (Natural Earth admin-1), `I(...)` (IBGE) or `P(lon, lat)`.

## v3: country and region detail (7 Dec 2026)
- Country panels: production (bags and tonnes), area (ha and acres), yield per acre, farms, smallholder share, arabica/robusta split, exports and top destinations, ports, national body, notes; each figure has a source chip.
- Regions ranked inside each country panel (sort by output, share, area, acres, farms); region panels show volume, share, area, farms and named producers.
- New "Countries by volume and area" sortable table (section IV).
- Data pipeline: `scripts/fetch_deep.sh` (inputs into data/deep/), `scripts/build_deep.py` -> map/deep.json, `scripts/deep_curated.py` (hand-entered, cited facts), then `build_geo.py`/`build.py`. Screenshots: `scripts/shoot_deep.py` -> screenshots/deep/.
- Unpublished figures are shown as "Not published in the sources used", never estimated. Raw large inputs (FAOSTAT csv, PSD csv, GAIN PDFs) are not in the repo; fetch_deep.sh re-downloads them.
