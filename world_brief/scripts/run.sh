#!/usr/bin/env bash
# World Brief weekly pipeline. Usage: scripts/run.sh [END_DATE YYYY-MM-DD] [DAYS]   (defaults: today CT, 7 days)
# Stage 1 (automatic): collect -> select -> figures -> enrich -> preview.html (all stored editions + this week's draft).
# Stage 2 (after review):  scripts/run.sh finish [END_DATE]
#   -> stores data/editions/END.json (replacing any same-date edition)
#   -> rebuilds world-brief-hub.html (PRIMARY deliverable: Hub-style index of every edition)
#   -> copies the hub to dumpster-bundle/world_brief/index.html when present
#   -> rebuilds the cumulative world-brief-END.html from ALL stored editions (secondary)
#   -> rebuilds the phone-friendly this-week-only world-brief-END-week.html (secondary)
#   -> verifies the hub, then both newspaper files
set -euo pipefail
cd "$(dirname "$0")"
PY="${PY:-python3}"
if [[ "${1:-}" == "finish" ]]; then
  export WB_END="${2:-$(TZ=America/Chicago date +%F)}"
  if [[ -f ../run/window.env ]]; then source ../run/window.env; fi   # keeps WB_DAYS from stage 1
  export WB_END="${2:-$WB_END}"
  $PY check_links.py
  $PY edition.py                                   # data/editions/$WB_END.json (replaces same date)
  $PY render_hub.py "../world-brief-hub.html"      # PRIMARY: HTML Hub-style searchable index of every edition
  if [[ -d ../dumpster-bundle/world_brief ]]; then
    cp "../world-brief-hub.html" ../dumpster-bundle/world_brief/index.html
    cp ../SPEC.md ../dumpster-bundle/world_brief/SPEC.md
  fi
  $PY render.py "../world-brief-$WB_END.html"      # secondary: cumulative newspaper archive
  $PY render.py "../world-brief-$WB_END-week.html" --week-only   # secondary: this week only
  cp "../world-brief-$WB_END.html" ../preview.html
  $PY verify.py "$PWD/../world-brief-hub.html" --shots "$PWD/../run/hub"
  $PY verify.py "$PWD/../world-brief-$WB_END.html" --shots "$PWD/../run"
  $PY verify.py "$PWD/../world-brief-$WB_END-week.html" --shots "$PWD/../run/week"
  exit 0
fi
export WB_END="${1:-$(TZ=America/Chicago date +%F)}" WB_DAYS="${2:-7}"
mkdir -p ../run ../data/editions
printf 'WB_END=%s\nWB_DAYS=%s\n' "$WB_END" "$WB_DAYS" > ../run/window.env
$PY collect.py            # Google News RSS (countries x topics) + publisher RSS -> run/candidates.json
$PY select_items.py       # filter, classify, cluster, rank -> run/shortlist.json
$PY figures.py            # FX key figures -> run/figures.json
$PY -u enrich.py          # resolve + fetch pages, HTTP 200 check, publisher summary -> run/enrich_cache.json
$PY build.py ../preview.html --partial   # preview: stored editions + this week's draft (not stored yet)
echo "Review: $PY dump.py ../preview.html ; add drops to data/exclude.txt ; write data/editorial-$WB_END.json (glance + watch)"
echo "Then:   scripts/run.sh finish $WB_END"
