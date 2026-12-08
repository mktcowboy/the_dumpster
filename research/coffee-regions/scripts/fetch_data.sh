#!/bin/sh
# Raw inputs not committed (large, public). Run from reports/coffee-regions/.
for f in ne_10m_admin_1_states_provinces ne_10m_admin_0_countries; do
  curl -sSL -o data/$f.geojson https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/$f.geojson
done
# geoBoundaries (large, not committed): cd scripts && python3 fetch_gb.py CHN:ADM2 CRI:ADM2 ETH:ADM2 IDN:ADM2 IND:ADM2 KEN:ADM1 NPL:ADM2 TLS:ADM1 TZA:ADM1
# IBGE mesoregions (committed under data/ibge): https://servicodados.ibge.gov.br/api/v3/malhas/estados/<UF>?formato=application/vnd.geo+json&qualidade=minima&intrarregiao=mesorregiao
# USDA FAS coffee circular (figures keyed into scripts/coffee_data.py): https://apps.fas.usda.gov/psdonline/circulars/coffee.pdf
