#!/usr/bin/env python3
"""
TSA checkpoint throughput: fetch -> tsa_daily.csv (incremental) -> tsa_dashboard.html (self-contained).

    python3 update_tsa.py            # incremental update + regenerate HTML
    python3 update_tsa.py --full     # re-download every year page (2019..current)
    python3 update_tsa.py --offline  # no network; just rebuild HTML from tsa_daily.csv
    python3 update_tsa.py --cdn      # load Plotly from CDN instead of inlining (small HTML, needs internet)
    python3 update_tsa.py --push     # ...then commit+push CSV/HTML to the_dumpster/tsa-checks if changed

Source: https://www.tsa.gov/travel/passenger-volumes (current year) and
        https://www.tsa.gov/travel/passenger-volumes/<YEAR> (2019 ... prior year).
Requires: pandas, numpy, requests, lxml (pandas.read_html). Plotly's JS is taken from the installed
`plotly` python package if present, else downloaded once and cached next to this script.
"""
import argparse, io, json, os, re, subprocess, sys, time, datetime as dt
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd
import requests

HERE = os.path.dirname(os.path.abspath(__file__))
CSV = os.path.join(HERE, "tsa_daily.csv")
HTML = os.path.join(HERE, "tsa_dashboard.html")
PLOTLY_CACHE = os.path.join(HERE, "plotly.min.js")
PLOTLY_CDN = "https://cdn.plot.ly/plotly-2.35.2.min.js"
BASE = "https://www.tsa.gov/travel/passenger-volumes"
FIRST_YEAR = 2019
TZ = ZoneInfo("America/Chicago")
UA = ("Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) "
      "Chrome/124.0.0.0 Safari/537.36")
HEADERS = {"User-Agent": UA, "Accept": "text/html,application/xhtml+xml",
           "Accept-Language": "en-US,en;q=0.9"}
REFRESH_SECONDS = 900  # open tab reloads the (regenerated) file every 15 min


def now_ct():
    return dt.datetime.now(TZ)


# ----------------------------------------------------------------------------- fetch
def fetch_year_page(url, tries=4):
    last = None
    for i in range(tries):
        try:
            r = requests.get(url, headers=HEADERS, timeout=40)
            r.raise_for_status()
            tables = pd.read_html(io.StringIO(r.text))
            t = tables[0]
            t.columns = [str(c).strip() for c in t.columns]
            if not {"Date", "Numbers"} <= set(t.columns):
                raise ValueError(f"unexpected columns {list(t.columns)}")
            t["Date"] = pd.to_datetime(t["Date"], format="%m/%d/%Y")
            t["Numbers"] = pd.to_numeric(t["Numbers"].astype(str).str.replace(",", ""), errors="coerce")
            t = t.dropna()
            t = t[(t["Numbers"] > 50_000) & (t["Numbers"] < 5_000_000)]
            if t.empty:
                raise ValueError("no usable rows")
            return pd.Series(t["Numbers"].astype(int).values, index=pd.DatetimeIndex(t["Date"]), name="passengers")
        except Exception as e:  # noqa
            last = e
            time.sleep(2 * (i + 1))
    raise RuntimeError(f"fetch failed for {url}: {last}")


def load_csv():
    if os.path.exists(CSV):
        d = pd.read_csv(CSV, parse_dates=["date"])
        return d
    return pd.DataFrame(columns=["date", "passengers", "first_seen"])


def update_csv(full=False):
    d = load_csv()
    have = d.set_index("date")["passengers"] if len(d) else pd.Series(dtype="int64")
    first_seen = d.set_index("date")["first_seen"].to_dict() if len(d) else {}
    stamp = now_ct().strftime("%Y-%m-%d %H:%M")
    log = []

    cur = fetch_year_page(BASE)
    cur_year = int(cur.index.max().year)
    fetched = {cur_year: cur}
    for y in range(FIRST_YEAR, cur_year):
        n_have = int((have.index.year == y).sum()) if len(have) else 0
        n_need = 366 if pd.Timestamp(y, 12, 31).dayofyear == 366 else 365
        recent_rollover = (now_ct().date() - dt.date(cur_year, 1, 1)).days < 21 and y == cur_year - 1
        if full or n_have < n_need or recent_rollover:
            try:
                fetched[y] = fetch_year_page(f"{BASE}/{y}")
            except Exception as e:  # keep going; use what we have
                log.append(f"WARN {y}: {e}")

    new_rows, revised = 0, []
    for y, s in fetched.items():
        for ts, val in s.items():
            if ts in have.index:
                if int(have[ts]) != int(val):
                    revised.append((ts.date(), int(have[ts]), int(val)))
                    have[ts] = int(val)
            else:
                have.loc[ts] = int(val)
                first_seen[ts] = stamp
                new_rows += 1
    have = have.sort_index()
    out = pd.DataFrame({"date": have.index.strftime("%Y-%m-%d"), "passengers": have.values.astype(int)})
    out["first_seen"] = [first_seen.get(ts, "") for ts in have.index]
    out.to_csv(CSV, index=False)
    log.append(f"CSV: {len(out)} rows, {out['date'].iloc[0]} .. {out['date'].iloc[-1]}; "
               f"{new_rows} new; years fetched: {sorted(fetched)}")
    for r in revised:
        log.append(f"REVISED {r[0]}: {r[1]} -> {r[2]}")
    return log


# ----------------------------------------------------------------------------- analytics
def build_series():
    d = pd.read_csv(CSV, parse_dates=["date"]).set_index("date")["passengers"].astype(float).sort_index()
    s = d.asfreq("D")  # NaN for any missing day -> rolling windows need full data
    out = pd.DataFrame({"v": s})
    for w in (7, 28, 91):
        out[f"ma{w}"] = s.rolling(w, min_periods=w).mean()
        out[f"py{w}"] = out[f"ma{w}"].shift(364)       # prior-year, day-of-week aligned
        out[f"yoy{w}"] = (out[f"ma{w}"] / out[f"py{w}"] - 1) * 100
    out["pyv"] = s.shift(364)
    out["yoyd"] = (s / out["pyv"] - 1) * 100
    return s, out


def clean(x, nd=0):
    if x is None or (isinstance(x, float) and np.isnan(x)):
        return None
    return int(round(x)) if nd == 0 else round(float(x), nd)


def col(df, c, nd=0):
    return [clean(x, nd) for x in df[c].tolist()]


def same_md(ts, year):
    try:
        return pd.Timestamp(year, ts.month, ts.day)
    except ValueError:  # Feb 29 -> Feb 28
        return pd.Timestamp(year, 2, 28)


def window_mean(s, end, n):
    w = s[end - pd.Timedelta(days=n - 1): end]
    return float(w.mean()) if len(w) == n and w.notna().all() else None


def pct(a, b):
    return None if (a is None or b is None or b == 0) else (a / b - 1) * 100


# ----------------------------------------------------------------------------- holidays
def nth_weekday(year, month, weekday, n):
    d = pd.Timestamp(year, month, 1)
    d += pd.Timedelta(days=(weekday - d.dayofweek) % 7)
    return d + pd.Timedelta(days=7 * (n - 1))


def last_weekday(year, month, weekday):
    d = pd.Timestamp(year, month, 1) + pd.offsets.MonthEnd(0)
    return d - pd.Timedelta(days=(d.dayofweek - weekday) % 7)


def easter_sunday(year):
    """Anonymous Gregorian algorithm."""
    a = year % 19
    b, c = divmod(year, 100)
    d, e = divmod(b, 4)
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i, k = divmod(c, 4)
    l = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l) // 451
    month = (h + l - 7 * m + 114) // 31
    day = (h + l - 7 * m + 114) % 31 + 1
    return pd.Timestamp(year, month, day)


# key, name, anchor rule, window start offset, window end offset, window description
HOLIDAYS = [
    dict(key="ny", name="New Year's Day", rule=lambda y: pd.Timestamp(y, 1, 1), lo=-7, hi=7,
         win="±7 days", season=None),
    dict(key="mlk", name="MLK Day", rule=lambda y: nth_weekday(y, 1, 0, 3), lo=-7, hi=7,
         win="±7 days (Mon)", season=None),
    dict(key="pres", name="Presidents Day", rule=lambda y: nth_weekday(y, 2, 0, 3), lo=-7, hi=7,
         win="±7 days (Mon)", season=None),
    dict(key="easter", name="Easter", rule=easter_sunday, lo=-7, hi=7, win="±7 days (Sun)", season=None),
    dict(key="mem", name="Memorial Day", rule=lambda y: last_weekday(y, 5, 0), lo=-7, hi=7,
         win="±7 days (Mon)", season=None),
    dict(key="jul4", name="July 4th", rule=lambda y: pd.Timestamp(y, 7, 4), lo=-7, hi=7,
         win="Jun 27 – Jul 11", season=None),
    dict(key="labor", name="Labor Day", rule=lambda y: nth_weekday(y, 9, 0, 1), lo=-7, hi=7,
         win="±7 days (Mon)", season=None),
    dict(key="col", name="Columbus / Indigenous Peoples' Day", rule=lambda y: nth_weekday(y, 10, 0, 2), lo=-7, hi=7,
         win="±7 days (Mon)", season=None),
    dict(key="tg", name="Thanksgiving", rule=lambda y: nth_weekday(y, 11, 3, 4), lo=-6, hi=4,
         win="Fri before → Mon after (11 days)", season=None),
    dict(key="xny", name="Christmas / New Year season", rule=lambda y: pd.Timestamp(y, 12, 25), lo=-7, hi=11,
         win="Dec 18 → Jan 5 (19 days)", season="xny"),
]
HOL_BY_KEY = {h["key"]: h for h in HOLIDAYS}
# Top-days check: each year's top days by raw passenger count, each shown with its YoY %
# (same weekday one year earlier, 364-day lag).
SPIKE_TOP_PER_YEAR = 15


def holiday_anchor(key, year):
    return HOL_BY_KEY[key]["rule"](year)


def _window_days(anchor, lo, hi):
    return pd.date_range(anchor + pd.Timedelta(days=lo), anchor + pd.Timedelta(days=hi))


def build_holidays(s):
    last = s.dropna().index.max()
    first = s.dropna().index.min()
    years = list(range(FIRST_YEAR, last.year + 1))
    yoy_day = (s / s.shift(364) - 1) * 100   # same weekday one year earlier

    defs, data = [], {}
    all_windows = []  # (key, year, start, end) for coverage checks
    for h in HOLIDAYS:
        defs.append(dict(key=h["key"], name=h["name"], lo=h["lo"], hi=h["hi"], win=h["win"]))
        data[h["key"]] = {}
        # seasons that start in December of FIRST_YEAR-1 are skipped (no prior data anyway)
        for y in years:
            a = h["rule"](y)
            days = _window_days(a, h["lo"], h["hi"])
            if days[-1] < first:
                continue
            all_windows.append((h["key"], y, days[0], days[-1]))
            vals, dates = [], []
            for d in days:
                v = s.get(d)
                ok = v is not None and not pd.isna(v) and d <= last
                vals.append(clean(v) if ok else None)
                dates.append(d.strftime("%Y-%m-%d"))
            have = [i for i, v in enumerate(vals) if v is not None]
            status = "none" if not have else ("complete" if len(have) == len(days) else "partial")
            rec = dict(year=y, anchor=a.strftime("%Y-%m-%d"), anchor_dow=a.strftime("%a"),
                       win_start=days[0].strftime("%Y-%m-%d"), win_end=days[-1].strftime("%Y-%m-%d"),
                       offsets=list(range(h["lo"], h["hi"] + 1)), values=vals, dates=dates,
                       status=status, n_have=len(have), n_days=len(days))
            if status != "none":
                sub = pd.Series({days[i]: vals[i] for i in have}, dtype=float)
                pk = sub.idxmax()
                rec.update(total=clean(sub.sum()), avg=clean(sub.mean()), peak=clean(sub.max()),
                           peak_date=pk.strftime("%Y-%m-%d"), peak_dow=pk.strftime("%a"),
                           peak_off=int((pk - a).days), peak_vs_avg=clean((sub.max() / sub.mean() - 1) * 100, 1),
                           trough=clean(sub.min()), trough_date=sub.idxmin().strftime("%Y-%m-%d"),
                           first_have=days[have[0]].strftime("%Y-%m-%d"), last_have=days[have[-1]].strftime("%Y-%m-%d"))
                # holiday-day value
                v0 = s.get(a)
                rec["day0"] = clean(v0) if v0 is not None and not pd.isna(v0) else None
            data[h["key"]][str(y)] = rec

    # comparisons: like-for-like on the offsets available in the current year; full-window otherwise
    for h in HOLIDAYS:
        dd = data[h["key"]]
        for y in years:
            rec = dd.get(str(y))
            if not rec or rec["status"] == "none":
                continue
            offs = [o for o, v in zip(rec["offsets"], rec["values"]) if v is not None]
            cur_by_off = dict(zip(rec["offsets"], rec["values"]))
            cur_sum = sum(cur_by_off[o] for o in offs)

            def cmp_year(py):
                p = dd.get(str(py))
                if not p or p["status"] == "none":
                    return None, None, 0
                pb = dict(zip(p["offsets"], p["values"]))
                # compare on the offsets both windows have (a partial window at the start of the data, e.g. NY 2019)
                use = [o for o in offs if pb.get(o) is not None]
                if not use:
                    return None, None, 0
                ps = sum(pb[o] for o in use)
                cs = sum(cur_by_off[o] for o in use)
                return ps, pct(cs, ps), len(use)
            ps, py_pct, n_m = cmp_year(y - 1)
            _, p19, n19 = cmp_year(2019) if y != 2019 else (None, None, 0)
            rec["prev_total_matched"] = clean(ps)
            rec["yoy"] = clean(py_pct, 1)
            rec["vs2019"] = clean(p19, 1)
            rec["yoy_days"] = n_m
            rec["vs2019_days"] = n19
            rec["n_offs"] = len(offs)

    # YoY by day offset (this year's day at offset k vs prior year's day at the same offset k),
    # plus YoY of the peak day and of the holiday day (day 0), each vs the prior year's same offset.
    for h in HOLIDAYS:
        dd = data[h["key"]]
        for y in years:
            rec = dd.get(str(y))
            if not rec:
                continue
            p = dd.get(str(y - 1))
            pb = dict(zip(p["offsets"], p["values"])) if p else {}
            yo = []
            for o, v in zip(rec["offsets"], rec["values"]):
                pv = pb.get(o)
                yo.append(clean(pct(v, pv), 1) if (v is not None and pv) else None)
            rec["yoy_off"] = yo
            rec["prev_anchor_dow"] = p["anchor_dow"] if p else None
            if rec["status"] == "none":
                continue
            pko = rec["peak_off"]
            i = rec["offsets"].index(pko)
            rec["peak_yoy"] = yo[i]
            rec["peak_prev"] = clean(pb.get(pko))
            if 0 in rec["offsets"]:
                i0 = rec["offsets"].index(0)
                rec["day0_yoy"] = yo[i0]
                rec["day0_prev"] = clean(pb.get(0))
            else:
                rec["day0_yoy"] = None
                rec["day0_prev"] = None

    # records: top 15 single days overall, and per-holiday record window totals (complete windows)
    top = s.dropna().sort_values(ascending=False).head(15)
    records = []
    for d, v in top.items():
        tag = None
        for key, y, st, en in all_windows:
            if st <= d <= en:
                a = holiday_anchor(key, y)
                tag = f"{HOL_BY_KEY[key]['name']} {y} ({(d - a).days:+d}d)"
                break
        records.append(dict(date=d.strftime("%Y-%m-%d"), dow=d.strftime("%a"), v=clean(v), tag=tag))
    hol_records = {}
    for h in HOLIDAYS:
        best = None
        for y in years:
            rec = data[h["key"]].get(str(y))
            if rec and rec["status"] == "complete" and (best is None or rec["total"] > best["total"]):
                best = dict(year=y, total=rec["total"])
        hol_records[h["key"]] = best

    # data-driven spike check: each year's top days by raw passenger count (top N), with the day's rank
    # in that year and its YoY % vs the same weekday one year earlier (364-day lag).
    spikes = []
    for y in years:
        ss = s[str(y)].dropna().sort_values(ascending=False)
        ranks = {d: i + 1 for i, d in enumerate(ss.index)}
        for d in ss.index[:SPIKE_TOP_PER_YEAR]:
            cov = []
            nearest = None
            for key, hy, st, en in all_windows:
                if st <= d <= en:
                    cov.append(HOL_BY_KEY[key]["name"])
                a_ = holiday_anchor(key, hy)
                off = (d - a_).days
                if nearest is None or abs(off) < abs(nearest[1]):
                    nearest = (key, off)
            cov = list(dict.fromkeys(cov))
            pv = s.get(d - pd.Timedelta(days=364))
            yv = yoy_day.get(d)
            spikes.append(dict(year=y, rank=ranks[d], date=d.strftime("%Y-%m-%d"), dow=d.strftime("%a"), v=clean(s[d]),
                               prev=clean(pv) if pv is not None and not pd.isna(pv) else None,
                               yoy=clean(yv, 1) if yv is not None and not pd.isna(yv) else None,
                               covered=bool(cov), holidays=cov,
                               nearest=f"{HOL_BY_KEY[nearest[0]]['name']} {nearest[1]:+d}d" if nearest else None))
    return dict(defs=defs, data=data, years=years, records=records, hol_records=hol_records, spikes=spikes,
                spike_top=SPIKE_TOP_PER_YEAR, data_last=last.strftime("%Y-%m-%d"))


def build_payload(s, df):
    last = s.dropna().index.max()
    ly = last.year
    # ---- scorecard
    rows = []
    def add(label, cur, py, p19, note=""):
        rows.append(dict(label=label, cur=clean(cur), py=clean(py),
                         chg=clean(None if cur is None or py is None else cur - py),
                         pct=clean(pct(cur, py), 2), p19=clean(pct(cur, p19), 2) if p19 is not None else None, note=note))
    end19 = same_md(last, 2019)
    add("Latest day", s[last], s.get(last - pd.Timedelta(days=364)), None, "vs same weekday 364d ago")
    for n in (7, 28, 91):
        add(f"{n}-day avg / day", window_mean(s, last, n), window_mean(s, last - pd.Timedelta(days=364), n),
            window_mean(s, end19, n), "vs 364d earlier; 2019 col = same calendar window")
    # YTD calendar-aligned
    ytd = s[pd.Timestamp(ly, 1, 1): last]
    pend = same_md(last, ly - 1)
    pytd = s[pd.Timestamp(ly - 1, 1, 1): pend]
    p19ytd = s[pd.Timestamp(2019, 1, 1): end19]
    rows.append(dict(label="YTD total (calendar dates)", cur=clean(ytd.sum()), py=clean(pytd.sum()),
                     chg=clean(ytd.sum() - pytd.sum()), pct=clean(pct(ytd.sum(), pytd.sum()), 2),
                     p19=clean(pct(ytd.sum(), p19ytd.sum()), 2), note=f"Jan 1-{last:%b %-d}, {len(ytd)} days"))
    # YTD weekday-aligned (364d)
    pytd2 = s[pd.Timestamp(ly, 1, 1) - pd.Timedelta(days=364): last - pd.Timedelta(days=364)]
    rows.append(dict(label="YTD total (weekday-aligned, 364d)", cur=clean(ytd.sum()), py=clean(pytd2.sum()),
                     chg=clean(ytd.sum() - pytd2.sum()), pct=clean(pct(ytd.sum(), pytd2.sum()), 2), p19=None,
                     note=f"prior = {pytd2.index.min():%b %-d %Y}-{pytd2.index.max():%b %-d %Y}"))
    # ---- same-period YTD by year
    ytd_by_year = []
    for y in range(FIRST_YEAR, ly + 1):
        e = same_md(last, y)
        sm = s[pd.Timestamp(y, 1, 1): e]
        full_y = s[str(y)]
        ytd_by_year.append(dict(year=y, ytd=clean(sm.sum()), days=int(sm.notna().sum()), full=clean(full_y.sum()),
                                full_days=int(full_y.notna().sum())))
    # ---- post replica (92-cell "91 day MA", prior-year = 365d earlier, DTD = vs d-364)
    ma92 = s.rolling(92, min_periods=92).mean()
    rep = []
    for ts in s.dropna().index[-10:]:
        a, b = ma92.get(ts), ma92.get(ts - pd.Timedelta(days=365))
        dd = s.get(ts) - s.get(ts - pd.Timedelta(days=364))
        rep.append(dict(date=ts.strftime("%m/%d/%Y"), v=clean(s[ts]), dtd=clean(dd), ma=clean(a), pyma=clean(b),
                        chg=clean(None if a is None or b is None or np.isnan(a) or np.isnan(b) else a - b),
                        pct=clean(pct(a, b), 2) if a == a and b == b else None))
    now = now_ct()
    payload = dict(
        dates=[d.strftime("%Y-%m-%d") for d in s.index],
        v=col(df, "v"),
        ma7=col(df, "ma7"), ma28=col(df, "ma28"), ma91=col(df, "ma91"),
        py7=col(df, "py7"), py28=col(df, "py28"), py91=col(df, "py91"),
        yoy7=col(df, "yoy7", 3), yoy28=col(df, "yoy28", 3), yoy91=col(df, "yoy91", 3), yoyd=col(df, "yoyd", 3),
        pyv=col(df, "pyv"),
        last=last.strftime("%Y-%m-%d"),
        last_dow=last.strftime("%A"),
        last_v=clean(s[last]),
        stats=dict(
            ma7=clean(df.loc[last, "ma7"]), yoy7=clean(df.loc[last, "yoy7"], 2),
            ma28=clean(df.loc[last, "ma28"]), yoy28=clean(df.loc[last, "yoy28"], 2),
            ma91=clean(df.loc[last, "ma91"]), yoy91=clean(df.loc[last, "yoy91"], 2),
            yoyd=clean(df.loc[last, "yoyd"], 2), pyv=clean(df.loc[last, "pyv"]),
            ytd=clean(ytd.sum()), pytd=clean(pytd.sum()), ytd_pct=clean(pct(ytd.sum(), pytd.sum()), 2),
            ytd_chg=clean(ytd.sum() - pytd.sum()),
            ytd_days=len(ytd), pytd_end=pend.strftime("%Y-%m-%d"),
            vs19_28=clean(pct(window_mean(s, last, 28), window_mean(s, end19, 28)), 1),
            vs19_7=clean(pct(window_mean(s, last, 7), window_mean(s, end19, 7)), 1),
        ),
        scorecard=rows, ytd_by_year=ytd_by_year, replica=rep,
        holidays=build_holidays(s),
        updated=now.strftime("%Y-%m-%d %H:%M:%S"), updated_iso=now.isoformat(),
        updated_label=now.strftime("%a %b %-d, %Y %-I:%M %p %Z"),
        today=now.strftime("%Y-%m-%d"),
        refresh=REFRESH_SECONDS, first_year=FIRST_YEAR,
    )
    return payload


# ----------------------------------------------------------------------------- html
def get_plotly_js(cdn):
    if cdn:
        return f'<script src="{PLOTLY_CDN}" charset="utf-8"></script>'
    js = None
    try:
        import plotly, glob
        cands = glob.glob(os.path.join(os.path.dirname(plotly.__file__), "package_data", "plotly.min.js"))
        if cands:
            js = open(cands[0], encoding="utf-8").read()
    except Exception:
        pass
    if js is None:
        if not os.path.exists(PLOTLY_CACHE):
            r = requests.get(PLOTLY_CDN, headers=HEADERS, timeout=60)
            r.raise_for_status()
            open(PLOTLY_CACHE, "w", encoding="utf-8").write(r.text)
        js = open(PLOTLY_CACHE, encoding="utf-8").read()
    return "<script>" + js.replace("</script>", "<\\/script>") + "</script>"


TEMPLATE = r'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="refresh" content="__REFRESH__">
<title>TSA Checkpoint Throughput</title>
<style>
:root{--bg:#0b0f14;--card:#131a22;--card2:#18212b;--line:#243040;--tx:#e6edf3;--mut:#8b9bb0;--up:#34d399;--dn:#f87171;--c7:#38bdf8;--c28:#fbbf24;--c91:#f472b6}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--tx);font:14px/1.45 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Helvetica,Arial,sans-serif}
.wrap{max-width:1400px;margin:0 auto;padding:18px 20px 40px}
header{display:flex;justify-content:space-between;align-items:flex-end;gap:16px;flex-wrap:wrap;margin-bottom:14px}
h1{font-size:22px;margin:0;font-weight:650;letter-spacing:.2px}
.sub{color:var(--mut);font-size:12.5px;margin-top:2px}
.upd{text-align:right;font-size:12.5px;color:var(--mut)}
.upd b{color:var(--tx);font-weight:600}
.badge{display:inline-block;padding:1px 8px;border-radius:99px;font-size:11px;font-weight:600;margin-left:6px}
.badge.ok{background:#12372b;color:var(--up)}.badge.stale{background:#4a1f1f;color:var(--dn)}
.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(190px,1fr));gap:10px;margin-bottom:14px}
.stat{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:11px 14px}
.stat .k{font-size:11px;text-transform:uppercase;letter-spacing:.7px;color:var(--mut)}
.stat .v{font-size:25px;font-weight:650;margin:2px 0;font-variant-numeric:tabular-nums}
.stat .d{font-size:12.5px;color:var(--mut);font-variant-numeric:tabular-nums}
.pos{color:var(--up)}.neg{color:var(--dn)}
.panel{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:12px 14px 8px;margin-bottom:14px}
.panel h2{font-size:14.5px;margin:0 0 2px;font-weight:620}
.panel .note{color:var(--mut);font-size:12px;margin:0 0 6px}
.row2{display:grid;grid-template-columns:1fr 1fr;gap:14px}
@media(max-width:1000px){.row2{grid-template-columns:1fr}}
.ctl{display:flex;gap:6px;align-items:center;margin:2px 0 4px;flex-wrap:wrap}
.seg button,select{background:var(--card2);color:var(--tx);border:1px solid var(--line);padding:3px 10px;font-size:12px;cursor:pointer;border-radius:6px}
.seg button.on{background:#27415c;border-color:#3b6a97}
table{border-collapse:collapse;width:100%;font-variant-numeric:tabular-nums;font-size:12.5px}
th,td{padding:4px 9px;border-bottom:1px solid var(--line);text-align:right;white-space:nowrap}
th{color:var(--mut);font-weight:600;font-size:11.5px;position:sticky;top:0;background:var(--card)}
td:first-child,th:first-child{text-align:left}
.grid th:nth-child(2){text-align:left}
tr.hl td{background:#1c2b3b}
.tw{overflow:auto;max-height:640px}
.grid td.dt{text-align:left;color:var(--mut)} .grid td.y26{font-weight:600}
.grid tr.tot td{border-top:2px solid #3b4a5e;font-weight:600}
.grid td.empty{background:#10161d}
.foot{color:var(--mut);font-size:11.5px;margin-top:10px;line-height:1.55}
a{color:#7cc4ff}
.nowrap{white-space:nowrap}
.hsec{border-top:2px solid #2c3e55;margin-top:26px;padding-top:14px}
.hm td b{font-weight:600} .hm td{min-width:0} .hm th,.hm td{padding:4px 5px;font-size:12px} .pt{color:#fbbf24;font-size:11px} .hm td.empty{color:#3b4a5e}

</style>
__PLOTLY__
</head>
<body>
<div class="wrap">
<header>
  <div>
    <h1>✈ TSA Checkpoint Passenger Throughput</h1>
    <div class="sub">Daily, never revised, not seasonally adjusted — a real-time read on U.S. air travel demand. Source: <a href="https://www.tsa.gov/travel/passenger-volumes" target="_blank">tsa.gov/travel/passenger-volumes</a></div>
  </div>
  <div class="upd">
    Last updated: <b id="updLabel"></b> <span id="ago"></span><br>
    Data through <b id="through"></b><span id="stale" class="badge ok"></span>
  </div>
</header>

<div class="cards" id="cards"></div>

<div class="panel">
  <h2>Daily throughput &amp; moving averages</h2>
  <p class="note">Raw daily, 7- / 28- / 91-day trailing averages, and the 7-day average one year earlier (364 days back, weekday-aligned). Drag to zoom; use the range buttons / slider.</p>
  <div id="chA" style="height:470px"></div>
</div>

<div class="panel">
  <h2>Year-over-year % change (364-day lag, weekday-aligned)</h2>
  <p class="note">Moving-average YoY smooths the holiday/weekday noise that makes raw daily YoY jumpy. x-axis is linked to the chart above. 2021 readings are distorted by the 2020 base; daily YoY is hidden by default (click legend to show).</p>
  <div id="chB" style="height:340px"></div>
</div>

<div class="row2">
  <div class="panel">
    <h2>Same-period comparison across years</h2>
    <div class="ctl"><span class="note" style="margin:0">Metric:</span><span class="seg" id="segC"></span></div>
    <div id="chC" style="height:400px"></div>
  </div>
  <div class="panel">
    <h2>Recovery vs. 2019 (same calendar date)</h2>
    <p class="note" style="margin-top:4px">Selected moving average as % of the same calendar date in 2019.</p>
    <div id="chD" style="height:400px"></div>
  </div>
</div>

<div class="row2">
  <div class="panel">
    <h2>Scorecard — current vs. prior year</h2>
    <div class="tw" style="max-height:none"><table id="score"></table></div>
    <div id="scoreNote" class="foot"></div>
  </div>
  <div class="panel">
    <h2>Year-to-date through same calendar date</h2>
    <div id="chE" style="height:290px"></div>
    <div id="ytdTbl"></div>
  </div>
</div>

<div class="panel">
  <h2>Chart from the post — month grid by year</h2>
  <p class="note">Rebuild of the spreadsheet in the post: calendar days down, years across. <b>DTD</b> = latest-year day minus the same weekday one year earlier (364 days back). Bottom rows: full-year totals (latest year is YTD) and YoY. Pick a month:</p>
  <div class="ctl"><select id="monSel"></select></div>
  <div class="tw" style="max-height:none"><table class="grid" id="grid"></table></div>
</div>

<div class="panel">
  <h2>Chart from the post — “91 Day MA” block (last 10 days)</h2>
  <p class="note">Replicates the post exactly: 91-day MA = average of 92 daily cells (d-91…d), prior-year column = same calendar date 365 days earlier. Ties to the post: 12/7/2026 → 2,422,608 vs 2,456,148 = −1.37%.</p>
  <div class="tw" style="max-height:none"><table id="rep"></table></div>
</div>

<div class="hsec" id="holidays">
<div class="panel htitle">
  <h2 style="font-size:18px">🎄 Holidays — travel around the major holidays, year by year</h2>
  <p class="note">Each holiday is located by rule (e.g. Thanksgiving = 4th Thursday of November, Easter by the Gregorian computus). Days are aligned on the holiday: <b>day 0 = the holiday</b>, negative = days before, positive = days after. Windows are holiday-specific (see the “Window” column in the heatmap). <b>YoY</b> compares each holiday-aligned day (or window) with the <b>same day offset of the prior year’s holiday</b>, so day 0 is compared with the prior year’s day 0.</p>
</div>

<div class="panel">
  <h2>Holiday × year heatmap — window totals</h2>
  <p class="note">Cell = total checkpoint passengers in the holiday window. Colour = YoY % of the window total vs the prior year’s holiday window (blue = up, red = down). ★ = record window total for that holiday. ◐ = window only partly in the data (days so far / window days). ✕ = not yet in the data.</p>
  <div class="tw" style="max-height:none"><table class="hm" id="hmTbl"></table></div>
</div>

<div class="panel">
  <div class="ctl"><h2 style="margin:0 10px 0 0">Per-holiday detail</h2><span class="note" style="margin:0">Holiday:</span><select id="holSel"></select>
    <span class="seg" id="segHol"><button data-m="values" class="on">Passengers</button><button data-m="yoy">YoY %</button></span></div>
  <p class="note" id="holNote"></p>
  <div id="chH" style="height:440px"></div>
  <div class="tw" style="max-height:none"><table id="holTbl"></table></div>
  <div class="foot" id="holFoot"></div>
</div>

<div class="row2">
  <div class="panel">
    <h2>Biggest single days on record</h2>
    <p class="note">Top 15 days in the whole series, tagged with the holiday window they fall in (offset from the holiday).</p>
    <div class="tw" style="max-height:none"><table id="recTbl"></table></div>
  </div>
  <div class="panel">
    <h2>Top days by passenger count, per year</h2>
    <p class="note" id="spkNote"></p>
    <div class="ctl"><span class="seg" id="segSpk"><button data-m="un" class="on">Not tied to a holiday</button><button data-m="all">All top days</button></span></div>
    <div class="tw" style="max-height:520px"><table id="spkTbl"></table></div>
  </div>
</div>

<div class="panel">
  <h2>Holiday caveats</h2>
  <div class="foot" id="holCav"></div>
</div>
</div>

<div class="foot">
  Notes: YoY aligns by weekday (364 days) so Mon↔Mon, but moving holidays (Thanksgiving, Easter, Memorial/Labor Day, July 4) can still land on different weeks; use the moving averages / same-period views for the cleaner read.
  TSA publishes weekdays with a ~1-day lag; weekend values show up after the next business day. Counts are checkpoint screenings (not unique people).
  Self-contained page: data is embedded, charts work offline. The tab auto-reloads every <span id="rfs"></span> min to pick up a regenerated file (regenerate with <code>python3 update_tsa.py</code>).
</div>
</div>

<script>
const D = __DATA__;
const $ = id => document.getElementById(id);
const fmt = n => n==null ? '–' : Math.round(n).toLocaleString('en-US');
const fmtS = n => n==null ? '–' : (n<0?'−':'+') + Math.abs(Math.round(n)).toLocaleString('en-US');
const pc = (n,d=2) => n==null ? '–' : (n<0?'−':'+') + Math.abs(n).toFixed(d) + '%';
const cls = n => n==null ? '' : (n<0?'neg':'pos');
const paren = n => n==null ? '' : (n<0 ? '<span class="neg">('+Math.abs(Math.round(n)).toLocaleString('en-US')+')</span>' : Math.round(n).toLocaleString('en-US'));
const N = D.dates.length;
const idx = {}; D.dates.forEach((d,i)=>idx[d]=i);
const C = {bg:'rgba(0,0,0,0)', grid:'#1f2a37', tx:'#c9d4e0', c7:'#38bdf8', c28:'#fbbf24', c91:'#f472b6', raw:'#6b7c93'};
const baseLayout = (o={}) => Object.assign({paper_bgcolor:C.bg, plot_bgcolor:C.bg, font:{color:C.tx,size:12},
  margin:{l:78,r:16,t:8,b:36}, hovermode:'x unified', legend:{orientation:'h',y:1.08,x:0,font:{size:11}},
  xaxis:{gridcolor:C.grid,zeroline:false}, yaxis:{gridcolor:C.grid,zeroline:false}}, o);
const cfg = {displaylogo:false, responsive:true, modeBarButtonsToRemove:['select2d','lasso2d']};

// ---------- header
$('updLabel').textContent = D.updated_label;
$('through').textContent = new Date(D.last+'T12:00:00').toLocaleDateString('en-US',{weekday:'short',month:'short',day:'numeric',year:'numeric'});
$('rfs').textContent = Math.round(D.refresh/60);
const lagDays = Math.round((new Date(D.today+'T12:00:00') - new Date(D.last+'T12:00:00'))/86400000);
const stEl = $('stale'); stEl.textContent = lagDays<=3 ? 'current' : 'STALE ('+lagDays+'d behind)'; stEl.className = 'badge '+(lagDays<=3?'ok':'stale');
function agoTxt(){const m=Math.round((Date.now()-new Date(D.updated_iso))/60000); $('ago').textContent = m<1?'(just now)':m<90?'('+m+' min ago)':m<2880?'('+Math.round(m/60)+' h ago)':'('+Math.round(m/1440)+' d ago)';}
agoTxt(); setInterval(agoTxt,30000);

// ---------- stat cards
const S = D.stats, ly = D.last.slice(0,4);
function card(k,v,d){return `<div class="stat"><div class="k">${k}</div><div class="v">${v}</div><div class="d">${d}</div></div>`;}
const ydLbl = new Date(D.last+'T12:00:00').toLocaleDateString('en-US',{month:'short',day:'numeric'});
$('cards').innerHTML =
  card('Latest day · '+D.last_dow.slice(0,3)+' '+ydLbl, fmt(D.last_v), `<span class="${cls(S.yoyd)}">${pc(S.yoyd)}</span> vs ${fmt(S.pyv)} (same weekday, 364d ago)`) +
  card('7-day avg', fmt(S.ma7), `<span class="${cls(S.yoy7)}">${pc(S.yoy7)}</span> YoY · ${pc(S.vs19_7,1)} vs 2019`) +
  card('28-day avg YoY', `<span class="${cls(S.yoy28)}">${pc(S.yoy28)}</span>`, `avg ${fmt(S.ma28)} /day · ${pc(S.vs19_28,1)} vs 2019`) +
  card('91-day avg YoY', `<span class="${cls(S.yoy91)}">${pc(S.yoy91)}</span>`, `avg ${fmt(S.ma91)} /day`) +
  card('YTD vs prior YTD', `<span class="${cls(S.ytd_pct)}">${pc(S.ytd_pct)}</span>`, `${(S.ytd/1e6).toFixed(2)}M vs ${(S.pytd/1e6).toFixed(2)}M · ${fmtS(S.ytd_chg)} (Jan 1–${ydLbl}, ${S.ytd_days}d)`);

// ---------- Chart A / B
const x = D.dates;
const lastD = new Date(D.last+'T12:00:00'); const startD = new Date(lastD.getTime()-365*86400000);
const iso = d => d.toISOString().slice(0,10);
const xr0 = [iso(startD), iso(new Date(lastD.getTime()+2*86400000))];
const hv = '%{y:,.0f}';
const trA = [
 {x, y:D.v, name:'Daily', mode:'lines', line:{color:C.raw,width:1}, opacity:.75, hovertemplate:hv},
 {x, y:D.ma7, name:'7-day avg', mode:'lines', line:{color:C.c7,width:2.2}, hovertemplate:hv},
 {x, y:D.ma28, name:'28-day avg', mode:'lines', line:{color:C.c28,width:2}, hovertemplate:hv},
 {x, y:D.ma91, name:'91-day avg', mode:'lines', line:{color:C.c91,width:2}, hovertemplate:hv},
 {x, y:D.py7, name:'7-day avg, 364d earlier', mode:'lines', line:{color:'#7f93ad',width:1.6,dash:'dot'}, hovertemplate:hv},
];
const layA = baseLayout({margin:{l:78,r:16,t:62,b:36}, legend:{orientation:'h',y:1.0,yanchor:'bottom',x:.36,font:{size:11}}, xaxis:{gridcolor:C.grid, range:xr0, type:'date',
   rangeslider:{visible:true,thickness:.07,bgcolor:'#0f151c'},
   rangeselector:{bgcolor:'#18212b',activecolor:'#27415c',font:{color:C.tx},y:1.0,yanchor:'bottom',x:0,xanchor:'left',buttons:[
     {count:1,label:'1M',step:'month',stepmode:'backward'},{count:3,label:'3M',step:'month',stepmode:'backward'},
     {count:6,label:'6M',step:'month',stepmode:'backward'},{label:'YTD',step:'year',stepmode:'todate'},
     {count:1,label:'1Y',step:'year',stepmode:'backward'},{count:2,label:'2Y',step:'year',stepmode:'backward'},
     {count:5,label:'5Y',step:'year',stepmode:'backward'},{step:'all',label:'All'}]}},
   yaxis:{gridcolor:C.grid, tickformat:',.0f', title:{text:'Passengers / day',font:{size:11}}}});
const trB = [
 {x, y:D.yoyd, name:'Daily YoY', type:'bar', marker:{color:'#6b7c93'}, opacity:.5, visible:'legendonly', hovertemplate:'%{y:+.1f}%'},
 {x, y:D.yoy7, name:'7-day avg YoY', mode:'lines', line:{color:C.c7,width:1.6}, hovertemplate:'%{y:+.2f}%'},
 {x, y:D.yoy28, name:'28-day avg YoY', mode:'lines', line:{color:C.c28,width:2}, hovertemplate:'%{y:+.2f}%'},
 {x, y:D.yoy91, name:'91-day avg YoY', mode:'lines', line:{color:C.c91,width:2.4}, hovertemplate:'%{y:+.2f}%'},
];
const layB = baseLayout({xaxis:{gridcolor:C.grid, range:xr0, type:'date'},
   yaxis:{gridcolor:C.grid, ticksuffix:'%', zeroline:true, zerolinecolor:'#5b6b80', zerolinewidth:1.5, title:{text:'YoY %',font:{size:11}}},
   shapes:[]});
function fitY(gd, xr){
  const a = xr[0].slice(0,10), b = xr[1].slice(0,10); let lo=Infinity, hi=-Infinity;
  gd.data.forEach(t=>{ if(t.visible==='legendonly') return;
    for(let i=0;i<t.x.length;i++){const xv=t.x[i]; if(xv<a||xv>b) continue; const yv=t.y[i]; if(yv==null) continue; if(yv<lo)lo=yv; if(yv>hi)hi=yv;}});
  if(!isFinite(lo)) return; const p=(hi-lo)*.06||1;
  Plotly.relayout(gd,{'yaxis.range':[lo-p,hi+p]});
}
let syncing=false;
function onX(src, others){ return ev=>{
  if(syncing) return; if(!Object.keys(ev).some(k=>k.startsWith('xaxis'))) return;
  const xr = src._fullLayout.xaxis.range.map(v=>typeof v==='number'?new Date(v).toISOString():v);
  syncing=true;
  Promise.all([fitY(src,xr)].concat(others.map(o=>Plotly.relayout(o,{'xaxis.range':xr}).then(()=>fitY(o,xr))))).finally(()=>{syncing=false;});
};}
const gA=$('chA'), gB=$('chB');
Promise.all([Plotly.newPlot(gA,trA,layA,cfg), Plotly.newPlot(gB,trB,layB,cfg)]).then(()=>{
  fitY(gA,xr0); fitY(gB,xr0);
  gA.on('plotly_relayout', onX(gA,[gB])); gB.on('plotly_relayout', onX(gB,[gA]));
  gA.on('plotly_restyle',()=>fitY(gA,gA._fullLayout.xaxis.range)); gB.on('plotly_restyle',()=>fitY(gB,gB._fullLayout.xaxis.range));
});

// ---------- Chart C / D  (year overlay on calendar axis)
const YC = {2019:'#e5e7eb',2020:'#6b7280',2021:'#9ca3af',2022:'#a78bfa',2023:'#34d399',2024:'#fbbf24',2025:'#60a5fa'};
const latestYear = +ly; YC[latestYear] = '#f43f5e';
const years = []; for(let y=D.first_year;y<=latestYear;y++) years.push(y);
const METRICS = {ma7:'7-day avg', ma28:'28-day avg', ma91:'91-day avg'};
let metric = 'ma28';
$('segC').innerHTML = Object.keys(METRICS).map(k=>`<button data-m="${k}" class="${k===metric?'on':''}">${METRICS[k]}</button>`).join('');
$('segC').onclick = e=>{ if(e.target.dataset.m){ metric=e.target.dataset.m; [...$('segC').children].forEach(b=>b.classList.toggle('on',b.dataset.m===metric)); drawCD(); } };
function drawCD(){
  const arr = D[metric];
  const byYear = {}; years.forEach(y=>byYear[y]={x:[],y:[]});
  for(let i=0;i<N;i++){const y=+x[i].slice(0,4); if(arr[i]==null) continue; byYear[y].x.push('2024-'+x[i].slice(5)); byYear[y].y.push(arr[i]);}
  const trC = years.map(y=>({x:byYear[y].x,y:byYear[y].y,name:String(y),mode:'lines',
     line:{color:YC[y],width:y===latestYear?3:(y===2020||y===2021?1.2:1.8),dash:y===2019?'dot':'solid'},opacity:y===2020||y===2021?.7:1,
     hovertemplate:'%{y:,.0f}'}));
  Plotly.react('chC',trC,baseLayout({xaxis:{gridcolor:C.grid,tickformat:'%b',dtick:'M1',range:['2024-01-01','2024-12-31']},
     yaxis:{gridcolor:C.grid,tickformat:',.0f',title:{text:METRICS[metric]+' / day',font:{size:11}}},hovermode:'x unified'}),cfg);
  // D: % of 2019 same calendar date
  const base = {}; for(let i=0;i<N;i++){ if(x[i].startsWith('2019') && arr[i]!=null) base[x[i].slice(5)] = arr[i]; }
  const trD = years.filter(y=>y>=2022).map(y=>{ const xs=[],ys=[];
    for(let i=0;i<N;i++){ if(+x[i].slice(0,4)!==y||arr[i]==null) continue; const b=base[x[i].slice(5)]; if(!b) continue; xs.push('2024-'+x[i].slice(5)); ys.push(arr[i]/b*100); }
    return {x:xs,y:ys,name:String(y),mode:'lines',line:{color:YC[y],width:y===latestYear?3:1.8},hovertemplate:'%{y:.1f}%'}; });
  Plotly.react('chD',trD,baseLayout({xaxis:{gridcolor:C.grid,tickformat:'%b',dtick:'M1',range:['2024-01-01','2024-12-31']},
     yaxis:{gridcolor:C.grid,ticksuffix:'%',zeroline:false,title:{text:'% of 2019',font:{size:11}}},
     shapes:[{type:'line',xref:'paper',x0:0,x1:1,yref:'y',y0:100,y1:100,line:{color:'#e5e7eb',width:1,dash:'dot'}}]}),cfg);
}
drawCD();

// ---------- Scorecard
(function(){
  let h = '<tr><th></th><th>Current</th><th>Prior yr</th><th>Change</th><th>% chg</th><th>vs 2019</th></tr>';
  D.scorecard.forEach(r=>{ h += `<tr><td title="${r.note}">${r.label}</td><td>${fmt(r.cur)}</td><td>${fmt(r.py)}</td><td class="${cls(r.chg)}">${fmtS(r.chg)}</td><td class="${cls(r.pct)}">${pc(r.pct)}</td><td class="${cls(r.p19)}">${r.p19==null?'–':pc(r.p19,1)}</td></tr>`; });
  $('score').innerHTML = h;
  $('scoreNote').innerHTML = 'Prior yr for averages / latest day = 364 days earlier (weekday-aligned). YTD (calendar) compares Jan 1–' + ydLbl + ' to the same dates last year; weekday-aligned shifts the prior window by 364 days. “vs 2019” uses the same calendar window in 2019. '+D.scorecard.map(r=>r.label.startsWith('YTD')?'<br>• '+r.label+': '+r.note:'').join('');
})();

// ---------- YTD by year
(function(){
  const Y = D.ytd_by_year;
  const bar = [{x:Y.map(r=>String(r.year)),y:Y.map(r=>r.ytd/1e6),type:'bar',marker:{color:Y.map(r=>YC[r.year])},
     text:Y.map((r,i)=>i>0&&Y[i-1].ytd?pc((r.ytd/Y[i-1].ytd-1)*100,1):''),textposition:'outside',cliponaxis:false,
     textfont:{color:C.tx,size:11},hovertemplate:'%{y:.2f}M<extra></extra>'}];
  Plotly.newPlot('chE',bar,baseLayout({hovermode:'closest',margin:{l:50,r:10,t:22,b:30},xaxis:{type:'category',gridcolor:C.grid},
     yaxis:{gridcolor:C.grid,ticksuffix:'M',rangemode:'tozero',range:[0,Math.max(...Y.map(r=>r.ytd/1e6))*1.15]}}),cfg);
  let h='<table style="margin-top:4px"><tr><th>Year</th><th>YTD total</th><th>YoY</th><th>Full year</th><th>YoY</th></tr>';
  Y.slice().reverse().forEach((r,i,a)=>{ const k=Y.indexOf(r); const p=Y[k-1];
    const cur = r.year===latestYear;
    h+=`<tr><td>${r.year}</td><td>${fmt(r.ytd)}</td><td class="${p?cls(r.ytd/p.ytd-1):''}">${p?pc((r.ytd/p.ytd-1)*100):'–'}</td><td>${cur?'<span style="color:var(--mut)">'+fmt(r.full)+' (YTD)</span>':fmt(r.full)}</td><td class="${p&&!cur?cls(r.full/p.full-1):''}">${p&&!cur?pc((r.full/p.full-1)*100):'–'}</td></tr>`; });
  $('ytdTbl').innerHTML = h+'</table>';
})();

// ---------- Month grid (post's spreadsheet)
(function(){
  const MN=['January','February','March','April','May','June','July','August','September','October','November','December'];
  const sel=$('monSel'); MN.forEach((m,i)=>sel.add(new Option(m,i+1))); sel.value = +D.last.slice(5,7);
  const val=(y,m,d)=>{const k=y+'-'+String(m).padStart(2,'0')+'-'+String(d).padStart(2,'0'); const i=idx[k]; return i==null?null:D.v[i];};
  const yrsDesc = years.slice().reverse();
  const ysum = {}; years.forEach(y=>{let s=0; for(let i=0;i<N;i++) if(+x[i].slice(0,4)===y&&D.v[i]!=null) s+=D.v[i]; ysum[y]=s;});
  function draw(){
    const m=+sel.value; const dim = new Date(latestYear,m,0).getDate();
    let h='<tr><th>DTD</th><th>DATE</th>'+yrsDesc.map(y=>`<th>${y}</th>`).join('')+'</tr>';
    let dtdSum=0;
    for(let d=1; d<=dim; d++){
      const k=latestYear+'-'+String(m).padStart(2,'0')+'-'+String(d).padStart(2,'0'); const i=idx[k];
      let dtd=null; if(i!=null&&D.v[i]!=null&&D.pyv[i]!=null){dtd=D.v[i]-D.pyv[i]; dtdSum+=dtd;}
      h+=`<tr${k===D.last?' class="hl"':''}><td>${paren(dtd)}</td><td class="dt">${m}/${d}/${latestYear}</td>`+
         yrsDesc.map(y=>{const v=val(y,m,d); return v==null?'<td class="empty"></td>':`<td${y===latestYear?' class="y26"':''}>${fmt(v)}</td>`;}).join('')+'</tr>';
    }
    h+=`<tr class="tot"><td>${paren(dtdSum||null)}</td><td class="dt">Year total${''}</td>`+yrsDesc.map(y=>`<td>${fmt(ysum[y])}${y===latestYear?'<span style="color:var(--mut);font-weight:400"> YTD</span>':''}</td>`).join('')+'</tr>';
    h+='<tr><td></td><td class="dt">YOY (full yr)</td>'+yrsDesc.map(y=>{const p=ysum[y-1]; return (!p||y===latestYear)?'<td></td>':`<td class="${cls(ysum[y]/p-1)}">${pc((ysum[y]/p-1)*100)}</td>`;}).join('')+'</tr>';
    const ytdRow = D.ytd_by_year.reduce((o,r)=>(o[r.year]=r.ytd,o),{});
    h+='<tr><td></td><td class="dt">YTD thru '+ydLbl+'</td>'+yrsDesc.map(y=>`<td>${fmt(ytdRow[y])}</td>`).join('')+'</tr>';
    h+='<tr><td></td><td class="dt">YTD YOY</td>'+yrsDesc.map(y=>{const p=ytdRow[y-1]; return !p?'<td></td>':`<td class="${cls(ytdRow[y]/p-1)}">${pc((ytdRow[y]/p-1)*100)}</td>`;}).join('')+'</tr>';
    $('grid').innerHTML=h;
  }
  sel.onchange=draw; draw();
})();

// ---------- Post replica block
(function(){
  let h='<tr><th>Date</th><th>Daily</th><th>DTD (vs 364d)</th><th>91D MA</th><th>91D MA prior yr</th><th>Change</th><th>% Change</th></tr>';
  D.replica.forEach((r,ri)=>{ h+=`<tr${ri===D.replica.length-1?' class="hl"':''}><td>${r.date}</td><td>${fmt(r.v)}</td><td>${paren(r.dtd)}</td><td>${fmt(r.ma)}</td><td>${fmt(r.pyma)}</td><td>${paren(r.chg)}</td><td class="${cls(r.pct)}">${r.pct==null?'–':r.pct.toFixed(2)+'%'}</td></tr>`;});
  $('rep').innerHTML=h;
})();

// ---------- Holidays
(function(){
  const H = D.holidays; if(!H) return;
  const yrs = H.years, latestYear = +D.last.slice(0,4);
  const dname = k => (H.defs.find(d=>d.key===k)||{}).name || k;
  const fd = (iso, withYear=true) => { const d=new Date(iso+'T12:00:00'); return d.toLocaleDateString('en-US', withYear?{weekday:'short',month:'short',day:'numeric',year:'numeric'}:{weekday:'short',month:'short',day:'numeric'}); };
  const pc1 = n => n==null ? '–' : (n<0?'−':'+') + Math.abs(n).toFixed(1) + '%';
  const off = o => o===0 ? '0' : (o>0?'+':'−') + Math.abs(o);
  const M = n => n==null ? '–' : (n/1e6).toFixed(2)+'M';

  // ---- heatmap
  function heatColor(p){ // p = YoY % of window total
    if(p==null) return '';
    const t = Math.max(-1, Math.min(1, p/10));
    return t>=0 ? `rgba(56,189,248,${(0.08+0.55*t).toFixed(2)})` : `rgba(248,113,113,${(0.08+0.55*-t).toFixed(2)})`;
  }
  let h = '<tr><th>Holiday</th><th>Window</th>' + yrs.map(y=>`<th>${y}</th>`).join('') + '</tr>';
  H.defs.forEach(df=>{
    const rec = H.hol_records[df.key];
    h += `<tr><td>${df.name}</td><td style="color:var(--mut)">${df.win}</td>`;
    yrs.forEach(y=>{
      const r = H.data[df.key][String(y)];
      if(!r || r.status==='none'){ h += `<td class="empty" title="not yet in the data${r&&r.win_start?' (window starts '+fd(r.win_start,false)+')':''}">✕</td>`; return; }
      const star = rec && rec.year===y && r.status==='complete' ? ' ★' : '';
      const part = r.status==='partial' ? ` <span class="pt">◐${r.n_have}/${r.n_days}</span>` : '';
      const tip = `${df.name} ${y}: holiday ${fd(r.anchor)}; window total ${fmt(r.total)}; YoY ${pc1(r.yoy)}; vs 2019 ${pc1(r.vs2019)}; peak ${fd(r.peak_date)} ${fmt(r.peak)}`;
      const sub = r.yoy==null ? '<span style="color:var(--mut);font-size:11px">no prior year</span>'
                              : `<span class="${cls(r.yoy)}" style="font-size:11px">${pc1(r.yoy)} YoY</span>`;
      h += `<td style="background:${heatColor(r.yoy)}" title="${tip}"><b>${M(r.total)}</b>${star}${part}<br>${sub}</td>`;
    });
    h += '</tr>';
  });
  $('hmTbl').innerHTML = h;

  // ---- selector + chart + detail table
  const sel = $('holSel');
  H.defs.forEach(df=>sel.add(new Option(df.name, df.key)));
  sel.value = 'tg';
  let mode = 'values';
  $('segHol').onclick = e=>{ if(e.target.dataset.m){ mode=e.target.dataset.m; [...$('segHol').children].forEach(b=>b.classList.toggle('on',b.dataset.m===mode)); drawHol(); } };
  sel.onchange = drawHol;

  function drawHol(){
    const key = sel.value, df = H.defs.find(d=>d.key===key), dd = H.data[key];
    const traces = [];
    yrs.forEach(y=>{
      const r = dd[String(y)]; if(!r || r.status==='none') return;
      const xs=[], ys=[], cd=[];
      r.offsets.forEach((o,i)=>{ const v = mode==='values' ? r.values[i] : r.yoy_off[i]; if(v==null) return; xs.push(o); ys.push(v); cd.push(fd(r.dates[i])); });
      const isLatest = y===latestYear;
      traces.push({x:xs, y:ys, customdata:cd, name:String(y)+(r.status==='partial'?` (partial ${r.n_have}/${r.n_days}d)`:''), mode:'lines+markers',
        visible: (mode==='yoy' && (y===2020 || y===2021)) ? 'legendonly' : true,
        line:{color:YC[y], width:isLatest?3.2:(y<=2021?1.4:2), dash:y===2019?'dot':'solid'}, marker:{size:isLatest?6:4}, opacity:y<=2021?.75:1,
        hovertemplate:'%{customdata}: %{y:,.'+(mode==='yoy'?'1f}% YoY':'0f}')+'<extra>'+y+'</extra>'});
    });
    // shade the window and mark day 0
    const shapes = [
      {type:'rect', xref:'x', yref:'paper', x0:df.lo-0.5, x1:df.hi+0.5, y0:0, y1:1, fillcolor:'rgba(255,255,255,0.025)', line:{width:0}, layer:'below'},
      {type:'line', xref:'x', yref:'paper', x0:0, x1:0, y0:0, y1:1, line:{color:'#f8fafc', width:1.2, dash:'dash'}}];
    const layout = baseLayout({margin:{l:78,r:16,t:40,b:48}, shapes,
      legend:{orientation:'h', y:1.1, x:0, font:{size:11}},
      xaxis:{gridcolor:C.grid, dtick:1, title:{text:'Days from holiday (0 = '+df.name+')', font:{size:11}}, zeroline:false,
             tickvals: Array.from({length: df.hi-df.lo+1}, (_,i)=>df.lo+i).filter(v=> v%1===0), ticktext: Array.from({length: df.hi-df.lo+1}, (_,i)=>off(df.lo+i))},
      yaxis:{gridcolor:C.grid, tickformat: mode==='values'?',.0f':'+.0f', ticksuffix: mode==='yoy'?'%':'', zeroline: mode==='yoy', zerolinecolor:'#5b6b80',
             title:{text: mode==='values'?'Passengers / day':'YoY % vs same offset of prior year’s holiday', font:{size:11}}}, hovermode:'x unified'});
    Plotly.react('chH', traces, layout, cfg);

    // note
    const fixed = ['jul4','xny','ny'].includes(key);
    $('holNote').innerHTML = `<b>${df.name}</b> — window ${df.win} (shaded), day 0 dashed. `+(mode==='yoy'?'Each point = YoY % of that day-offset vs the same offset of the prior year’s holiday. ':'')+`Hover for the calendar date of each point.`+(mode==='yoy'?' 2020–2021 are hidden by default in the YoY view (COVID swings of −70% to +200% would flatten the other years); click them in the legend to show.':' 2020–2021 lines are COVID-distorted.')+(fixed?' This holiday falls on a different weekday from year to year, so a single offset can compare different weekdays (e.g. a Sunday vs a Friday); window totals are less affected.':'');

    // detail table
    const rec = H.hol_records[key];
    let t = '<tr><th>Year</th><th>Holiday date</th><th>Window total</th><th>Window YoY</th><th>Peak day</th><th>Peak count</th><th>Peak-day YoY</th><th>Holiday-day count</th><th>Holiday-day YoY</th><th>vs 2019</th></tr>';
    yrs.slice().reverse().forEach(y=>{
      const r = dd[String(y)];
      if(!r || r.status==='none'){ t += `<tr><td>${y}</td><td colspan="9" style="text-align:left;color:var(--mut)">not yet in the data${r&&r.win_start?' (window starts '+fd(r.win_start,false)+')':''}</td></tr>`; return; }
      const star = rec && rec.year===y && r.status==='complete' ? ' <span title="record window total for this holiday">★</span>' : '';
      const part = r.status==='partial' ? ` <span class="pt" title="only ${r.n_have} of ${r.n_days} days so far (${fd(r.first_have,false)} – ${fd(r.last_have,false)}); comparisons use the same days in earlier years">◐ ${r.n_have}/${r.n_days}</span>` : '';
      const isRecDay = H.records.some(x=>x.date===r.peak_date);
      const md = (n, tot) => (n!=null && n<tot) ? ` <span class="pt">(${n}/${tot}d)</span>` : '';
      const shift = (r.prev_anchor_dow && r.prev_anchor_dow!==r.anchor_dow) ? ` <span class="pt" title="holiday fell on ${r.prev_anchor_dow} the prior year">weekday shift</span>` : '';
      t += `<tr${y===latestYear?' class="hl"':''}><td>${y}</td><td>${fd(r.anchor)}${shift}</td>`+
        `<td><b>${fmt(r.total)}</b>${star}${part}</td><td class="${cls(r.yoy)}"><b>${pc1(r.yoy)}</b>${md(r.yoy_days,r.n_offs)}</td>`+
        `<td>${fd(r.peak_date,false)} (${off(r.peak_off)}d)</td><td>${fmt(r.peak)}${isRecDay?' <span title="among the 15 biggest days on record">◆</span>':''}</td><td class="${cls(r.peak_yoy)}">${pc1(r.peak_yoy)}</td>`+
        `<td>${fmt(r.day0)}</td><td class="${cls(r.day0_yoy)}">${pc1(r.day0_yoy)}</td>`+
        `<td class="${cls(r.vs2019)}" style="opacity:.8">${y===2019?'–':pc1(r.vs2019)}${md(r.vs2019_days,r.n_offs)}</td></tr>`;
    });
    $('holTbl').innerHTML = t;
    $('holFoot').innerHTML = 'YoY columns compare with the prior year’s holiday at the <b>same day offset</b>: window total YoY, peak-day YoY (this year’s peak day vs the prior year’s day at the same offset) and holiday-day YoY (day 0 vs prior year’s day 0). “vs 2019” (window total) is shown at the right for reference. ★ = record window total for this holiday (complete windows only). ◆ = peak day is among the 15 biggest days on record. “weekday shift” = the holiday fell on a different weekday than the prior year (fixed-date holidays such as July 4 and Christmas), so single-offset comparisons mix weekdays; window totals are less affected.';
  }
  drawHol();

  // ---- records
  let rt = '<tr><th>#</th><th>Date</th><th>Passengers</th><th>Holiday window</th></tr>';
  H.records.forEach((r,i)=>{ rt += `<tr${i===0?' class="hl"':''}><td>${i+1}</td><td>${fd(r.date)}</td><td><b>${fmt(r.v)}</b></td><td style="text-align:left">${r.tag||'<span style="color:var(--mut)">no holiday window (summer Sunday / ordinary peak)</span>'}</td></tr>`; });
  $('recTbl').innerHTML = rt;

  // ---- spike check
  let sm = 'un';
  $('segSpk').onclick = e=>{ if(e.target.dataset.m){ sm=e.target.dataset.m; [...$('segSpk').children].forEach(b=>b.classList.toggle('on',b.dataset.m===sm)); drawSpk(); } };
  function drawSpk(){
    const rows = H.spikes.filter(r=> sm==='all' || !r.covered).slice().sort((a,b)=> (b.year-a.year) || (a.rank-b.rank));
    let t = '<tr><th>Year</th><th>Rank in year</th><th>Date</th><th>Passengers</th><th>YoY %</th><th style="text-align:left">Holiday window</th></tr>';
    rows.forEach(r=>{
      t += `<tr><td>${r.year}</td><td>#${r.rank}</td><td>${fd(r.date)}</td><td>${fmt(r.v)}</td><td class="${cls(r.yoy)}">${pc1(r.yoy)}</td><td style="text-align:left">${r.covered?r.holidays.join('; '):'<span class="neg">no holiday</span> <span style="color:var(--mut)">(nearest: '+r.nearest+')</span>'}</td></tr>`;
    });
    $('spkTbl').innerHTML = t + (rows.length?'':'<tr><td colspan="4">none</td></tr>');
  }
  const nun = H.spikes.filter(r=>!r.covered).length;
  $('spkNote').innerHTML = `Each year’s top ${H.spike_top} days by raw passenger count, ordered by year (newest first) and rank within the year. YoY % = vs the same weekday one year earlier (364-day lag). “Holiday window” = the holiday window the day falls in, or “no holiday”. ${H.spikes.length} days listed, <b>${nun} with no holiday</b>.`;
  drawSpk();

  // ---- caveats
  $('holCav').innerHTML = `<ul style="margin:4px 0 4px 18px;padding:0">
   <li><b>YoY alignment:</b> YoY in this section compares holiday-aligned day offsets (day 0 vs the prior year’s day 0). For fixed-date holidays (July 4, Christmas, New Year’s) the weekday of day 0 changes from year to year, so single-offset YoY can compare e.g. a Sunday with a Friday; window totals are less affected. The spike-check YoY instead uses the same weekday one year earlier (364-day lag).</li>
   <li><b>2020–2021 distortion:</b> COVID collapsed volumes (and 2021 rebounds off a tiny base), so YoY percentages for 2021 and vs-2020 are not meaningful; the “vs 2019” column is the better reference there.</li>
   <li><b>Current-year windows:</b> a window that is still in progress is marked ◐ with days so far / window days; its YoY uses only those days, matched to the same offsets a year earlier. Windows not yet reached show ✕.</li>
   <li><b>Thanksgiving window</b> = Friday before through the Monday after (11 days) and contains both the outbound peak (Tue/Wed before) and the return peak (Sunday after). <b>Christmas / New Year season</b> = Dec 18 → Jan 5 as one combined season (anchored on Dec 25), which overlaps the separate New Year’s Day window.</li></ul>`;
})();
</script>
</body>
</html>
'''


def render_html(payload, cdn=False):
    tpl = TEMPLATE
    html = (tpl.replace("__REFRESH__", str(REFRESH_SECONDS))
               .replace("__PLOTLY__", get_plotly_js(cdn))
               .replace("__DATA__", json.dumps(payload, separators=(",", ":"))))
    open(HTML, "w", encoding="utf-8").write(html)


# ----------------------------------------------------------------------------- optional git push
DEFAULT_REPO = "/workspace/the_dumpster_tsa/repo"   # local clone of this repository
REPO_SUBDIR = "tsa-checks"
COMMIT_NAME = "Repository Contributor"
COMMIT_EMAIL = "contributor@example.invalid"
# Fields that change on every regeneration even when the data is identical; ignored when deciding
# whether the regenerated HTML differs from the committed one.
_VOLATILE = [re.compile(r'"updated":"[^"]*"'), re.compile(r'"updated_iso":"[^"]*"'),
             re.compile(r'"updated_label":"[^"]*"'), re.compile(r'"today":"[^"]*"')]


def _norm_html(text):
    for rx in _VOLATILE:
        text = rx.sub("", text)
    return text


def _git(repo, *args, check=True):
    r = subprocess.run(["git", "-C", repo, *args], capture_output=True, text=True)
    if check and r.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)} failed: {r.stderr.strip() or r.stdout.strip()}")
    return r


def _git_bytes(repo, *args):
    return subprocess.run(["git", "-C", repo, *args], capture_output=True)


def _head_file(repo, branch_ref, path):
    """Contents of <path> at <branch_ref>, or None if absent."""
    r = _git_bytes(repo, "show", f"{branch_ref}:{path}")
    return r.stdout.decode("utf-8") if r.returncode == 0 else None


def _same_content(name, a, b):
    if a is None or b is None:
        return a is b
    if name.endswith(".html"):
        a, b = _norm_html(a), _norm_html(b)
    return a == b


def push_to_repo(repo, latest_date, attempts=3):
    """Copy CSV + HTML into <repo>/tsa-checks, commit only if content changed, push to origin/<branch>.

    Works both when this script lives outside the clone and when it lives inside <repo>/tsa-checks
    (then the regenerated files are already in the working tree). Change detection ignores the
    generation timestamps embedded in the HTML. Never force-pushes; never touches other files.
    """
    repo = os.path.abspath(repo)
    if _git(repo, "rev-parse", "--git-dir", check=False).returncode != 0:
        print(f"PUSH: {repo} is not a git clone; skipping", file=sys.stderr)
        return False
    ours = {f"{REPO_SUBDIR}/tsa_daily.csv", f"{REPO_SUBDIR}/tsa_dashboard.html"}
    for attempt in range(1, attempts + 1):
        branch = _git(repo, "symbolic-ref", "--short", "HEAD", check=False).stdout.strip()
        if not branch:
            print("PUSH: clone is in detached HEAD; skipping", file=sys.stderr)
            return False
        # Refuse if tracked files other than our two outputs are modified (index or working tree).
        st = _git(repo, "status", "--porcelain", "--untracked-files=no").stdout.splitlines()
        foreign = [l for l in st if l[3:].strip().strip('"') not in ours]
        if foreign:
            print("PUSH: clone has uncommitted changes to other tracked files; skipping to avoid clobbering:\n"
                  + "\n".join(foreign) + "\n(our own files also modified: " + (", ".join(l[3:].strip() for l in st if l not in foreign) or "none") + ")", file=sys.stderr)
            return False
        fetch = _git(repo, "fetch", "origin", branch, check=False)
        if fetch.returncode != 0:
            print(f"PUSH: fetch failed: {fetch.stderr.strip()}", file=sys.stderr)
            return False
        # Snapshot of our output files as they are now on disk (may be freshly regenerated in place).
        snap = {}
        for src, name in ((CSV, "tsa_daily.csv"), (HTML, "tsa_dashboard.html")):
            snap[name] = open(src, encoding="utf-8").read()
        # If our files are dirty in the clone, set them back to HEAD so the rebase can run;
        # they are restored from the snapshot below.
        dirty_ours = [l[3:].strip() for l in st if l[3:].strip().strip('"') in ours]
        if dirty_ours:
            _git(repo, "checkout", "HEAD", "--", *dirty_ours)
        rb = _git(repo, "rebase", f"origin/{branch}", check=False)
        if rb.returncode != 0:
            _git(repo, "rebase", "--abort", check=False)
            for name, content in snap.items():  # put our regenerated files back
                with open(os.path.join(repo, REPO_SUBDIR, name), "w", encoding="utf-8") as f:
                    f.write(content)
            print(f"PUSH: rebase onto origin/{branch} failed (conflict?); skipping:\n{rb.stderr.strip()}", file=sys.stderr)
            return False

        dest_dir = os.path.join(repo, REPO_SUBDIR)
        os.makedirs(dest_dir, exist_ok=True)
        changed = []
        for name in ("tsa_daily.csv", "tsa_dashboard.html"):
            rel = f"{REPO_SUBDIR}/{name}"
            head = _head_file(repo, "HEAD", rel)
            if _same_content(name, snap[name], head):
                # unchanged apart from generation timestamps: keep the committed version (clean tree)
                if head is not None:
                    with open(os.path.join(dest_dir, name), "w", encoding="utf-8") as f:
                        f.write(head)
                continue
            with open(os.path.join(dest_dir, name), "w", encoding="utf-8") as f:
                f.write(snap[name])
            changed.append(rel)
        if changed:
            _git(repo, "add", "--", *changed)
            _git(repo, "-c", f"user.name={COMMIT_NAME}", "-c", f"user.email={COMMIT_EMAIL}",
                 "commit", "-q", "-m", f"TSA data through {latest_date}", "--", *changed)
            print(f"PUSH: committed {_git(repo, 'rev-parse', '--short', 'HEAD').stdout.strip()} "
                  f"\"TSA data through {latest_date}\" ({', '.join(changed)})")
        ahead = _git(repo, "rev-list", "--count", f"origin/{branch}..HEAD").stdout.strip()
        if ahead == "0":
            print("PUSH: no changes since last commit; nothing to commit or push")
            return True
        if not changed:
            print(f"PUSH: no new data changes, but {ahead} local commit(s) not yet on origin; pushing")
        pr = _git(repo, "push", "origin", f"HEAD:{branch}", check=False)
        if pr.returncode == 0:
            print(f"PUSH: pushed to origin/{branch}: {_git(repo, 'rev-parse', '--short', 'HEAD').stdout.strip()}")
            return True
        err = pr.stderr.strip()
        print(f"PUSH: push attempt {attempt} failed: {err}", file=sys.stderr)
        if "could not read Username" in err or "Authentication failed" in err or "Permission" in err:
            break  # auth problem; retrying won't help
    return False

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--full", action="store_true", help="re-download all year pages")
    ap.add_argument("--offline", action="store_true", help="skip network; rebuild HTML from CSV")
    ap.add_argument("--cdn", action="store_true", help="reference Plotly via CDN instead of inlining")
    ap.add_argument("--push", action="store_true",
                    help="after regenerating, copy CSV+HTML into the the_dumpster clone's tsa-checks/, "
                         "commit 'TSA data through <latest date>' if changed, and push")
    ap.add_argument("--repo", default=os.environ.get("TSA_REPO", DEFAULT_REPO),
                    help=f"path to the the_dumpster clone for --push (default {DEFAULT_REPO}, env TSA_REPO)")
    a = ap.parse_args()
    if not a.offline:
        try:
            for line in update_csv(full=a.full):
                print(line)
        except Exception as e:
            if not os.path.exists(CSV):
                raise
            print(f"WARN: update failed ({e}); rebuilding from existing CSV", file=sys.stderr)
    s, df = build_series()
    p = build_payload(s, df)
    render_html(p, cdn=a.cdn)
    st = p["stats"]
    print(f"Latest {p['last']} ({p['last_dow']}): {p['last_v']:,}  | 7DMA {st['ma7']:,} ({st['yoy7']:+.2f}% YoY)"
          f" | 28DMA {st['yoy28']:+.2f}% | 91DMA {st['yoy91']:+.2f}% | YTD {st['ytd_pct']:+.2f}% vs PY")
    print(f"Wrote {HTML} ({os.path.getsize(HTML)/1e6:.1f} MB), updated {p['updated_label']}")
    if a.push:
        if not push_to_repo(a.repo, p["last"]):
            sys.exit(2)


if __name__ == "__main__":
    main()
