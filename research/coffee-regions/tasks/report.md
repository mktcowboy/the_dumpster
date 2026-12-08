# Coffee regions: build notes

Goal (the owner, 7 Dec 2026): map all the coffee-growing regions of the world like the Burgundy wine map.

## Approach
Mirror the wine map's architecture (template + JS + one assembled HTML) with a world scope. v1 was a hand-rolled SVG on a relief image. After the owner's feedback ("the maps need to look realistic, I want to see them on sat view") v2 replaced the map with MapLibre GL JS over Esri World Imagery, keeping chips, country select, search, side panel, producer chart, table, glossary and sources. Hand-rolled SVG, relief JPEG and altitude PNG were removed; the altitude band is now a live colour-relief layer on Mapterhorn elevation tiles; 3D terrain and a globe are optional layers.

## Decisions to review
1. Outlines are admin units, not growing areas: larger than real coffee land. IG/denomination polygons exist for few origins (Brazil IGs, Colombia's Eje Cafetero, Kona) and were not hand-drawn.
2. Costa Rica uses the 8 historical ICAFE regions (ICAFE reorganised in 2025); Vietnam uses pre-2025 provinces.
3. Region figures are checked for 9 countries only; the other 44 are compiled. Unconfirmed altitudes fall back to the country range and say so.
4. FAOSTAT lists Central African Republic and Guinea at implausible volumes; shown with a low-confidence flag.
5. Not covered: producers below ~10,000 t (Cambodia, Sierra Leone, Liberia, Gabon, Paraguay, Belize, Trinidad, Fiji, Vanuatu...).
6. Ethiopia's Kaffa has no usable boundary in geoBoundaries (sliver), so it is a point at Bonga.
7. USA and Australia are not tinted as coffee countries (only point regions there).

## Sources
See section VI in the page and `scripts/coffee_data.py` (SOURCES, SRC_GEO).

## v2 decisions and caveats
8. The page now needs internet (imagery, terrain, optional place names). MapLibre is embedded; everything else is in the file.
9. Esri World Imagery is used through its public tile URL without a key. Attribution is displayed, but Esri's terms limit heavy or commercial use; swap the source for a keyed provider before wide publishing.
10. Mapterhorn elevation tiles stop at zoom 12 (about 20 m); deeper zooms are overzoomed. It is a community service with no SLA.
11. Esri imagery native detail varies: about 1 m near towns and farms in Colombia/Hawaii, coarser in some rural areas (Esri returns blurry or placeholder tiles beyond its coverage). Source zoom is capped at 17; the map overzooms to 18.5.
12. Fills fade to almost nothing by zoom 14 so farm-level views show true imagery; only the outline remains.

## v3 decisions (country/region detail)
13. Region figures only where a statistical agency publishes them: Brazil (IBGE PAM 2024 + Censo 2017), Colombia (EVA 2024 + SICA 2023), India (Coffee Board 2023-24), Vietnam (3 provinces), Costa Rica areas (ICAFE via USDA). Ethiopia and Indonesia show the parent regional-state/province figure with a note.
14. USDA GAIN reports were fetched by public file name; the GAIN search API (needs a token) was not used.
15. Producers are examples, each linked to a page that loaded when checked 7 Dec 2026; sites that refuse automated requests are labelled.
16. Mexico SIAP data could not be downloaded (server errors), so Mexican states have no volumes.

## v4 decisions (8 Dec 2026: "pull in all the data, map all the regions better, tie it to producers")
17. Growing zones replace admin outlines as the drawn shape. They are a terrain filter (unit × altitude band), not farmland: forest and towns at the right altitude are included. The admin unit stays visible as a dashed line, and the panel shows both areas.
18. Regions without their own altitude use the country range (marked "derived from country range"); robusta/liberica regions without their own range are not clipped because country ranges describe arabica. Nine areas use a band set for the map (zalt), named in the limits section.
19. Producer candidates were written from general knowledge and kept only if the build could load their site and find their name on it. Guessed or dead domains (56) were dropped, not fixed by hand; see data/producers_report.json for a list to research.
20. Producer points are the geocoded town (Nominatim) unless placed by hand with ll=; a few Nominatim hits are district centroids (Rwanda districts). The panel says which.
21. Mexico figures are coffee cherry; they are not converted to green. Honduras uses 2022-23 because that is the only year with all main departments; its source repeats one value for Ocotepeque and Santa Bárbara (flagged).
22. world.json grew from 0.7 to 1.4 MB (zones are more detailed); big zones are simplified harder (tolerance = extent/300).
