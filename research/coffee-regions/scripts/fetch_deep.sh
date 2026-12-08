#!/usr/bin/env bash
# Re-fetch the inputs of build_deep.py into data/deep/ (run from the project root). Fetched 7 Dec 2026.
set -euo pipefail
D=data/deep; mkdir -p $D/gain; cd $D; UA="Mozilla/5.0"
curl -sL -A "$UA" -o psd_coffee.zip https://apps.fas.usda.gov/psdonline/downloads/psd_coffee_csv.zip          # USDA PSD
curl -sL -A "$UA" -o fao_qcl.zip "https://bulks-faostat.fao.org/production/Production_Crops_Livestock_E_All_Data_(Normalized).zip"  # FAOSTAT QCL (~34 MB)
unzip -o fao_qcl.zip >/dev/null
python3 - <<'P'
import csv, json, collections
out = collections.defaultdict(dict)
for r in csv.DictReader(open('Production_Crops_Livestock_E_All_Data_(Normalized).csv', encoding='latin-1')):
    if r['Item Code'] == '656' and r['Element'] in ('Area harvested', 'Yield', 'Production') and int(r['Year']) >= 2019:
        out[r['Area']][r['Element'] + '|' + r['Year']] = [r['Value'], r['Flag']]
json.dump(out, open('fao_coffee.json', 'w'))
P
# UN Comtrade public preview API, HS 0901 exports by partner (comtrade.py loops reporters in m49.json; mirror imports for non-reporters)
python3 comtrade.py || true
curl -sL -A "$UA" -o sidra_meso_2024.json "https://apisidra.ibge.gov.br/values/t/1613/n8/all/n1/all/v/2313,216,214/p/2024/c82/2723,31619,31620"
curl -sL -A "$UA" -o censo_estab.json "https://apisidra.ibge.gov.br/values/t/6955/n8/all/n1/all/v/9504/p/2017/c227/111647,111648/c829/46302,46304/c218/46502/c12517/113601"
python3 - <<'P'    # Colombia EVA (datos.gov.co uejq-wxrr): coffee by department and year
import urllib.parse, subprocess
q = {'$select': 'a_o,departamento,sum(rea_sembrada) as sembrada,sum(rea_cosechada) as cosechada,sum(producci_n) as prod', '$where': "cultivo='Café'", '$group': 'a_o,departamento', '$limit': '5000'}
open('eva_cafe.json', 'w').write(subprocess.run(['curl', '-sL', 'https://www.datos.gov.co/resource/uejq-wxrr.json?' + urllib.parse.urlencode(q)], capture_output=True, text=True).stdout)
P
curl -sL -A "$UA" -o cb_india_jul2024.pdf https://coffeeboard.gov.in/Database/DATABASE3_JULY2024.pdf && pdftotext -layout cb_india_jul2024.pdf cb_india.txt
curl -sL -A "$UA" -o upra_2023.pdf https://upra.gov.co/sites/default/files/2025-05/Boletin-estadistico-sectorial-2023_FINAL.pdf && pdftotext -layout upra_2023.pdf upra.txt
# USDA GAIN Coffee Annual PDFs by public file name (gain_hits.txt); no API token used
while read -r u; do f=$(echo "$u" | sed 's/.*fileName=//; s/+/_/g'); curl -sL -A "$UA" -o "gain/$f" "$u"; pdftotext -layout "gain/$f" "gain/${f%.pdf}.txt"; done < gain_hits.txt
curl -sL -A "$UA" -o gain/Coffee_Annual_Hanoi_Vietnam_VM2025-0018.pdf "https://apps.fas.usda.gov/newgainapi/api/Report/DownloadReportByFileName?fileName=Coffee+Annual_Hanoi_Vietnam_VM2025-0018.pdf"
# v4 (8 Dec 2026): FAOSTAT history 1961-2024 from the same QCL csv (run before the csv is deleted)
python3 - <<'P'
import csv, json, collections
out = collections.defaultdict(dict)
for r in csv.DictReader(open('Production_Crops_Livestock_E_All_Data_(Normalized).csv', encoding='latin-1')):
    if r['Item Code'] == '656' and r['Element'] in ('Area harvested', 'Production') and r['Value']:
        out[r['Area']].setdefault('p' if r['Element'] == 'Production' else 'a', {})[r['Year']] = round(float(r['Value']))
json.dump(out, open('fao_coffee_hist.json', 'w'), ensure_ascii=False, separators=(',', ':'))
P
# v4: Mexico SIAP cierre agrícola 2024, café cereza by state, through the site's xajax endpoint (siap_cafe_2024.json)
#   POST https://nube.agricultura.gob.mx/cierre_agricola/  xajax=reporte&xajaxr=1&xajaxargs[]=2&xajaxargs[]=2024&xajaxargs[]=5&xajaxargs[]=3&xajaxargs[]=<state code>&xajaxargs[]=--&xajaxargs[]=--&xajaxargs[]=61&xajaxargs[]=200201&xajaxargs[]=--&xajaxargs[]=2&xajaxargs[]=0&xajaxargs[]=0&xajaxargs[]=0&xajaxargs[]=
#   (state 0 = national); the "Total" row gives planted ha, harvested ha, lost ha, tonnes of cherry, yield.
