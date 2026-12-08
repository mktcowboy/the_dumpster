# US best-restaurants consolidation

Consolidated "best restaurants" lists for major US cities (Eater, The Infatuation, Michelin, NYT, Bon Appétit, Esquire,
James Beard, World's / North America's 50 Best, city magazines). Built Dec 7, 2026.

## Outputs
| File | What |
|---|---|
| `us_best_restaurants.html` | Self-contained presentation-style report: cover, executive summary, 7 chapters (top picks, map, city rankings, city profiles, critic overlap, cuisine, explorer) and a method/sources appendix. Use ← → to move between chapters. Open by double-click; needs internet for fonts, map tiles (Esri light gray) and the Leaflet CDN. |
| `us_best_restaurants.csv` | One row per (restaurant, list) entry. `list_count` = number of distinct list families the restaurant is on. |
| `geocode_cache.jsonl` | Nominatim results (resumable cache). `status: ok` = validated hit; `miss` = fell back to city centre in the HTML. Entries keyed `PLACE|<metro>` are city-centre points. |

## Pipeline
1. `fetch_ei.py`, `extract.py`, `sources_ei.json` – Eater + The Infatuation pages → `ei_rows.json`
2. `wiki_mich.py`, `wiki_bib.py` – Michelin stars / Bib Gourmand via Wikipedia (Michelin's site blocks fetches)
3. `parse_cl.py` – The Critic List aggregator (NYT, LA Times, SF Chronicle, city magazines, …) → `cl.json`
4. `merge.py` – normalise city/metro, add Esquire / James Beard / 50 Best / partial NYT 2026 → `all_rows.json`
5. `build.py` – de-duplicate (name normalisation + alias/exclusion lists) → `us_best_restaurants.csv`
6. `geocode.py` – Nominatim geocoder, 1 req/s, identifying User-Agent, resumable. Hits are validated: inside the metro radius, OSM category is a food/venue object, and the OSM name must resemble the restaurant name. Otherwise → approximate city-centre fallback.
7. `build_html.py` + `template.html` → `us_best_restaurants.html` (data inlined as JSON)
8. `test_html.py` – headless Chrome smoke test (no JS errors, every chapter renders; screenshots to `$TMPDIR/restaurants_shots`)

Raw page dumps (`raw/`, ~170 MB) are not committed; re-run the fetch scripts to regenerate.

## Caveats
- NYT 2026 national list is partial (19 of 50; nytimes.com blocks fetches). Michelin 2026 stars for NY/Chicago/Boston/Philadelphia are due Dec 14, 2026 (2025 shown).
- Critic List entries were spot-checked, not re-verified against each publisher.
- Partial lists: Washingtonian 71/100, Houston Chronicle 60/100, Boston Magazine 21/50. James Beard = winners only.
- Not included: Resy Hit Lists, Texas Monthly BBQ Top 50, earlier Bon Appétit/Esquire editions.
- Geocoding uses OpenStreetMap data (ODbL, © OpenStreetMap contributors). All 2,737 restaurants were looked up with Nominatim (1 req/s, identifying User-Agent, results validated to the metro and to a matching food/venue name). 1,665 placed at an exact OSM coordinate; 1,072 (including 81 Nominatim hits rejected as a wrong object or weak name match) fall back to the city centre and are flagged approximate. No other coordinates were estimated.
