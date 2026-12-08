# TSA checkpoint throughput dashboard

An auto-updating dashboard of daily TSA checkpoint passenger counts, built to model [this X post by @grant_wahl32728](https://x.com/grant_wahl32728/status/2130303522121875504) (Dec 8, 2026), which calls TSA checks "my favorite economic indicator": daily, never revised, not seasonally adjusted.

![Post chart](post_chart.png)

**Open the dashboard:** [tsa_dashboard.html](tsa_dashboard.html). It is a single self-contained file (Plotly and the data are embedded), so it works offline. GitHub shows HTML files as source; download it and open it in a browser, or use a raw/preview host.

## Files

| File | What it is |
| --- | --- |
| `update_tsa.py` | Fetches TSA data into `tsa_daily.csv` and regenerates `tsa_dashboard.html` |
| `tsa_daily.csv` | Daily history, 2019-01-01 onward (`date,passengers,first_seen`) |
| `tsa_dashboard.html` | The dashboard |
| `post_chart.png` | Screenshot of the chart in the source post |
| `dashboard_top.png` | Screenshot of the top of the dashboard |

## Data source

TSA publishes daily checkpoint numbers at <https://www.tsa.gov/travel/passenger-volumes> (current year) and `https://www.tsa.gov/travel/passenger-volumes/<YEAR>` for prior years (2019 onward). Plain HTTP requests work.

## How to run

```bash
pip install pandas numpy requests lxml plotly
python3 update_tsa.py
```

This updates `tsa_daily.csv` incrementally (history is kept, and any changed values are logged) and rewrites `tsa_dashboard.html`.

| Flag | Effect |
| --- | --- |
| `--full` | Re-download every year page (2019 to current) instead of only the current year |
| `--offline` | Skip the network and rebuild the HTML from the existing CSV |
| `--cdn` | Reference Plotly from a CDN instead of inlining it (small file, needs internet) |
| `--push` | After regenerating, copy the CSV and HTML into the `the_dumpster` clone's `tsa-checks/` folder, commit `TSA data through <latest date>` only if something changed, and push |
| `--repo PATH` | Clone to use with `--push` (default `/workspace/the_dumpster_tsa/repo`, or set `TSA_REPO`) |

Daily job:

```bash
cd /workspace/the_dumpster_tsa/repo/tsa-checks && python3 update_tsa.py --push
```

`--push` ignores the "last updated" timestamp embedded in the HTML when deciding whether anything changed, so a run with no new TSA data is a no-op. It works whether the script sits inside the clone's `tsa-checks/` or in a separate folder. It fetches and rebases onto `origin/main` first, refuses to run if other tracked files in the clone have uncommitted changes, and never force-pushes.

## What the dashboard shows

- Stat cards: latest day, 7-day average, 28-day and 91-day average YoY, YTD vs prior YTD.
- Daily throughput with 7-, 28- and 91-day moving averages, plus the 7-day average one year earlier.
- YoY % change, aligned by weekday (364-day lag).
- Same-period overlay of all years on a calendar axis, and recovery vs 2019.
- A scorecard and a YTD-by-year chart.
- Two rebuilds of the post's spreadsheet: a month grid by year with a DTD column, and the post's "91 Day MA" block.

## The "91-day MA" quirk in the post

The post's "91 Day MA" is actually the average of **92** daily values (the day itself plus the 91 before it), and its prior-year column is the same calendar date **365** days earlier. Its DTD column, however, compares with 364 days earlier (same weekday). The dashboard's replica block reproduces the post exactly (for example 12/7/2026: 2,422,608 vs 2,456,148, −1.37%). The dashboard's own cards and charts use a true 91-day average with a 364-day (weekday-aligned) lag, which gives −1.44% for that day.

## Caveats

- Moving holidays (Thanksgiving, Easter, Memorial Day, Labor Day, July 4) can fall in different weeks even with the 364-day alignment.
- 2021 YoY readings are distorted by the 2020 base.
- TSA publishes on weekdays with about a one-day lag.

## Holidays section

The dashboard has a **Holidays** section that compares travel around the major holidays, year by year (2019 onward):

- Holidays are located by rule each year: New Year's Day, MLK Day, Presidents Day, Easter (Gregorian computus), Memorial Day, July 4, Labor Day, Columbus / Indigenous Peoples' Day, Thanksgiving, and a combined **Christmas / New Year season** (Dec 18 → Jan 5, anchored on Dec 25).
- Days are aligned on the holiday (day 0 = the holiday). Windows: ±7 days for most holidays; Thanksgiving = Friday before → Monday after (11 days); Christmas / New Year season = Dec 18 → Jan 5 (19 days).
- A holiday × year heatmap of window totals, coloured by YoY % of the window total vs the prior year’s holiday window (★ = record window for that holiday, ◐ = partial window, ✕ = not yet in the data).
- A per-holiday overlay chart (dropdown to pick the holiday; toggle between passengers and YoY %, where each holiday-aligned day offset is compared with the same offset of the prior year’s holiday), plus a detail table led by YoY columns: window total YoY, peak-day YoY, holiday-day YoY (vs 2019 kept at the right for reference).
- Biggest single days on record, and a top-days check: each year’s top 15 days by raw passenger count, with rank in year, passengers, YoY % vs the same weekday a year earlier (364-day lag), and the holiday window it falls in (or “no holiday”).
- Caveats are shown inline: weekday shifts for July 4 / Christmas, 2020–2021 COVID distortion, and partially complete current-year windows.
