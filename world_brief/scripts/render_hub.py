#!/usr/bin/env python3
"""Render the World Brief as an HTML Hub-style index (the primary deliverable).

Every stored edition becomes searchable items: line = country (plus
'World at a Glance'), topic = edition week, kind = Story / Glance /
Watch / Figure. Every card is an <a> whose href is a real http(s)
source URL that opens in a new tab. Key figures link to the public
data-source page (Frankfurter/ECB, central bank), not an API feed.
Watch lines use the underlying story URL; extra sources are clickable
in the card. Bare/markdown URLs in descriptions are clickable too.

Usage: render_hub.py [OUT.html]
Default output: ../world-brief-hub.html next to this scripts/ folder.
Edition JSON comes from data/editions/*.json (WB_EDITIONS_DIR overrides).
"""
from __future__ import annotations

import glob
import json
import os
import re
import sys
from datetime import date, datetime
from urllib.parse import urlparse
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
EDIR = os.environ.get("WB_EDITIONS_DIR", os.path.join(ROOT, "data", "editions"))
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "world-brief-hub.html")
CSS_PATH = os.path.join(HERE, "hub.css")

GLANCE_LINE = "World at a Glance"
CAT = {"pol": "Politics", "eco": "Economy", "sec": "Security"}
TAGS = ["Politics", "Economy", "Security", "Hot spot"]
CORE_ORDER = [
    "United States", "China", "Russia", "India", "Japan", "Germany",
    "France", "United Kingdom", "Brazil", "Saudi Arabia", "Israel", "Ukraine",
]
CT = ZoneInfo("America/Chicago")


def load_editions():
    eds = {}
    for path in sorted(glob.glob(os.path.join(EDIR, "*.json"))):
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
        eds[data["end"]] = data
    if not eds:
        sys.exit("no editions to render")
    return eds


def week_label(start: str, end: str) -> str:
    s = date.fromisoformat(start[:10])
    e = date.fromisoformat(end[:10])
    if s.year == e.year and s.month == e.month:
        return f"{s.strftime('%b')} {s.day}–{e.day}"
    if s.year == e.year:
        return f"{s.strftime('%b')} {s.day}–{e.strftime('%b')} {e.day}"
    return f"{s.strftime('%b')} {s.day}, {s.year}–{e.strftime('%b')} {e.day}, {e.year}"


def epoch(iso: str) -> int:
    d = date.fromisoformat(iso[:10])
    return int(datetime(d.year, d.month, d.day, 12, 0, tzinfo=CT).timestamp())


def host(url: str) -> str:
    try:
        return re.sub(r"^www\.", "", urlparse(url).hostname or "")
    except Exception:
        return ""


# Public pages for key-figure data, used instead of JSON/XML API endpoints.
FIGURE_PAGES = {
    "frankfurter": "https://frankfurter.dev/providers/ecb/",
    "ecb": "https://www.ecb.europa.eu/stats/policy_and_exchange_rates/euro_reference_exchange_rates/html/index.en.html",
    "cbr": "https://www.cbr.ru/eng/currency_base/daily/",
    "nbu": "https://bank.gov.ua/en/markets/exchangerates",
}
_API_HOST_RE = re.compile(r"(^|\.)api\.|frankfurter\.(dev|app)$", re.I)
_API_PATH_RE = re.compile(r"xml_daily|nbustatservice|/v1/\d{4}-\d{2}-\d{2}", re.I)


def is_http_url(url) -> bool:
    if not url or not isinstance(url, str):
        return False
    u = url.strip()
    if u in ("", "#") or u.startswith(("#", "javascript:", "data:")):
        return False
    try:
        p = urlparse(u)
    except Exception:
        return False
    return p.scheme in ("http", "https") and bool(p.netloc)


def is_data_feed(url: str) -> bool:
    try:
        p = urlparse(url)
    except Exception:
        return False
    host_ = (p.hostname or "").lower()
    path = p.path or ""
    if host_.startswith("api.") or host_ == "api.frankfurter.dev":
        return True
    if "frankfurter.dev" in host_ and (path.startswith("/v1/") or path.startswith("/v2/")):
        return True
    if _API_PATH_RE.search(path):
        return True
    return False


def page_for_source(source: str | None) -> str | None:
    s = (source or "").lower()
    if "frankfurter" in s:
        return FIGURE_PAGES["frankfurter"]
    if re.search(r"\becb\b|european central bank", s):
        return FIGURE_PAGES["ecb"]
    if "bank of russia" in s or re.search(r"\bcbr\b", s):
        return FIGURE_PAGES["cbr"]
    if "national bank of ukraine" in s or re.search(r"\bnbu\b", s) or "bank.gov.ua" in s:
        return FIGURE_PAGES["nbu"]
    return None


def public_href(url, source=None) -> str | None:
    """Return a clickable http(s) page URL, remapping API/feed endpoints."""
    raw = url.strip() if isinstance(url, str) else ""
    if raw and is_http_url(raw) and not is_data_feed(raw):
        return raw
    mapped = None
    if raw and is_http_url(raw):
        host_ = (urlparse(raw).hostname or "").lower()
        path = urlparse(raw).path or ""
        if "frankfurter" in host_ or "frankfurter" in raw:
            mapped = FIGURE_PAGES["frankfurter"]
        elif "cbr.ru" in host_ or "xml_daily" in path.lower():
            mapped = FIGURE_PAGES["cbr"]
        elif "bank.gov.ua" in host_ or "nbustatservice" in path.lower():
            mapped = FIGURE_PAGES["nbu"]
        elif "ecb.europa.eu" in host_ and ("api" in host_ or path.lower().endswith(".json")):
            mapped = FIGURE_PAGES["ecb"]
    if not mapped:
        mapped = page_for_source(source)
    if mapped:
        return mapped
    return raw if raw and is_http_url(raw) else None


def first_story_href(country) -> tuple[str | None, str]:
    for it in country.get("items") or []:
        href = public_href(it.get("url"), it.get("source"))
        if href:
            return href, it.get("source") or host(href)
    return None, ""


def watch_href(watch, country) -> tuple[str | None, str, list]:
    href, src, more = None, "", []
    for pair in watch.get("links") or []:
        if not pair or len(pair) < 2:
            continue
        label, url = pair[0], pair[1]
        u = public_href(url, label)
        if not u:
            continue
        if href is None:
            href, src = u, label or host(u)
        elif u != href:
            more.append([label or host(u), u])
    if href is None:
        href, src = first_story_href(country)
    return href, src, more


def item(line, topic, title, desc, kind, tags, href, day, source, more=None):
    href = public_href(href, source)
    if not href or not title:
        return None
    out = {
        "line": line,
        "topic": [topic],
        "title": title,
        "desc": desc or "",
        "kind": kind,
        "tags": [t for t in tags if t],
        "href": href,
        "date": epoch(day),
        "source": source or host(href),
    }
    extra = []
    seen = {href}
    for pair in more or []:
        if not pair or len(pair) < 2:
            continue
        u = public_href(pair[1], pair[0])
        if u and u not in seen:
            extra.append([pair[0] or host(u), u])
            seen.add(u)
    if extra:
        out["more"] = extra
    return out


def country_order(names):
    seen = set()
    ordered = []
    for name in [GLANCE_LINE, *CORE_ORDER]:
        if name in names and name not in seen:
            ordered.append(name)
            seen.add(name)
    rest = sorted(n for n in names if n not in seen)
    return ordered + rest


def search_aliases(line_names):
    aliases = {
        "usa": ["united states"],
        "uk": ["united kingdom", "britain"],
        "britain": ["united kingdom"],
        "uae": ["united arab emirates"],
        "saudi": ["saudi arabia"],
    }
    for name in line_names:
        if name == GLANCE_LINE:
            aliases.setdefault("glance", []).append("world at a glance")
            continue
        key = re.sub(r"[^a-z]+", " ", name.lower()).strip()
        if not key:
            continue
        parts = key.split()
        if len(parts) > 1:
            aliases.setdefault(parts[0], [])
            if key not in aliases[parts[0]]:
                aliases[parts[0]].append(key)
    # drop empty
    return {k: v for k, v in aliases.items() if v}


def build_items(eds):
    newest = list(reversed(sorted(eds)))
    items = []
    dropped = []
    names = {GLANCE_LINE}
    for ek in newest:
        E = eds[ek]
        week = week_label(E["start"], E["end"])
        for g in E.get("glance") or []:
            rec = item(
                GLANCE_LINE, week, g.get("headline"), g.get("summary"),
                "Glance", [], g.get("url"), g.get("date") or E["end"], g.get("source"),
            )
            if rec:
                items.append(rec)
            elif g.get("headline") or g.get("summary"):
                dropped.append((E["end"], "Glance", g.get("headline"), g.get("url")))
    # countries: stable line order, newest week first inside each line
    by_name = {}
    for ek in newest:
        for c in eds[ek].get("countries") or []:
            by_name.setdefault(c["name"], []).append((ek, c))
            names.add(c["name"])
    for name in country_order(names):
        if name == GLANCE_LINE:
            continue
        for ek, c in by_name.get(name, []):
            E = eds[ek]
            week = week_label(E["start"], E["end"])
            hot = bool(c.get("hot"))
            extra = ["Hot spot"] if hot else []
            fig = c.get("figure") or {}
            if fig.get("text"):
                rec = item(
                    name, week, f"Key figure · {name}", fig["text"],
                    "Figure", list(extra), fig.get("url"), E["end"], fig.get("source"),
                )
                if rec:
                    items.append(rec)
                else:
                    dropped.append((E["end"], "Figure", name, fig.get("url"), fig.get("source")))
            for it in c.get("items") or []:
                tags = [CAT.get(it.get("cat"), ""), *extra]
                rec = item(
                    name, week, it.get("title"), it.get("summary"),
                    "Story", tags, it.get("url"), it.get("date") or E["end"], it.get("source"),
                )
                if rec:
                    items.append(rec)
                elif it.get("title") or it.get("summary"):
                    dropped.append((E["end"], "Story", name, it.get("title"), it.get("url")))
            watch = c.get("watch") or {}
            if watch.get("text") or watch.get("links"):
                href, src, more = watch_href(watch, c)
                rec = item(
                    name, week, "Watch next week", watch.get("text") or "",
                    "Watch", list(extra), href, E["end"], src, more,
                )
                if rec:
                    items.append(rec)
                else:
                    dropped.append((E["end"], "Watch", name, watch.get("text"), watch.get("links")))
    if dropped:
        for row in dropped:
            print("dropped (no http(s) href):", row)
        sys.exit(f"{len(dropped)} hub item(s) lack a clickable http(s) href")
    bad = [i for i in items if not is_http_url(i.get("href"))]
    if bad:
        for i in bad[:20]:
            print("bad href:", i.get("kind"), i.get("line"), i.get("title"), i.get("href"))
        sys.exit(f"{len(bad)} hub item(s) lack a clickable http(s) href")
    return items, country_order(names)


def js_payload(obj) -> str:
    raw = json.dumps(obj, ensure_ascii=False, separators=(",", ":"))
    return raw.replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")


def fmt_built(eds) -> str:
    newest = eds[max(eds)]
    built = newest.get("built") or ""
    # "Fri Nov 13, 2026 3:09 PM CT" -> "Nov 13, 2026"
    m = re.search(r"([A-Z][a-z]{2} \d{1,2}, \d{4})", built)
    if m:
        return m.group(1)
    return date.fromisoformat(newest["end"][:10]).strftime("%b ") + str(
        date.fromisoformat(newest["end"][:10]).day
    ) + date.fromisoformat(newest["end"][:10]).strftime(", %Y")


def render(eds, items, line_order, out_path):
    css = open(CSS_PATH, encoding="utf-8").read()
    newest = eds[max(eds)]
    built_short = fmt_built(eds)
    n_countries = sum(1 for n in line_order if n != GLANCE_LINE)
    n_weeks = len({tuple(i["topic"]) for i in items})
    n_eds = len(eds)
    aliases = search_aliases(line_order)
    start = min(e["start"] for e in eds.values())
    end = max(e["end"] for e in eds.values())
    window = f"{week_label(start, end)}"
    if date.fromisoformat(start[:10]).year != date.fromisoformat(end[:10]).year:
        window = f"{start} to {end}"

    html = f"""<!doctype html>
<html lang="en" data-brief="hub">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>The World Brief</title>
<script>
// Apply the saved theme before the page paints; storage may be unavailable for local files.
(function () {{
  let theme;
  try {{ theme = localStorage.getItem("world-brief-hub-theme"); }} catch (e) {{}}
  document.documentElement.dataset.theme = theme === "light" || theme === "dark"
    ? theme : (matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light");
}})();
</script>
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Libre+Caslon+Display&family=Newsreader:ital,opsz,wght@0,6..72,400;1,6..72,400&family=Inter:wght@400;600&display=swap" rel="stylesheet">
<style>
{css}
</style>
</head>
<body>
<div class="wrap">
<header class="hero">
  <div class="eyebrow"><span>The World Brief · Country index</span><div class="header-actions"><span class="updated">Last built {built_short}</span><button type="button" class="theme-toggle" id="theme-toggle" aria-label="Dark mode" aria-pressed="false">Dark mode</button></div></div>
  <h1>World <em>Brief</em></h1>
  <p class="sub">Country-by-country world news across every stored edition, {window}. Pick a country to open its weeks, or search. Source links open in a new tab.</p>
  <div class="stats" id="stats"></div>
</header>

<div class="controls" id="controls">
  <div class="searchrow">
    <div class="search">
      <svg aria-hidden="true" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="11" cy="11" r="7"/><path d="M20 20l-3.5-3.5"/></svg>
      <input id="q" type="search" aria-label="Search stories" placeholder="Search headlines, countries, weeks, sources…" autocomplete="off" aria-describedby="search-help">
      <button type="button" class="search-clear" id="search-clear" data-clear="q" hidden>Clear search</button>
      <kbd>/</kbd>
    </div>
    <select id="when" aria-label="Date">
      <option value="">Any time</option>
      <option value="7">Past 7 days</option>
      <option value="30">Past 30 days</option>
      <option value="90">Past 90 days</option>
      <option value="year">This year</option>
      <option value="custom">Custom range…</option>
    </select>
    <select id="kind" aria-label="Type"></select>
    <select id="sort" aria-label="Sort">
      <option value="topic">Group by country</option>
      <option value="recent">Most recent</option>
      <option value="title">Title A–Z</option>
    </select>
  </div>
  <div class="range" id="range" hidden>
    <span>From</span><input type="date" id="from" aria-label="From date"><span>to</span><input type="date" id="to" aria-label="To date">
  </div>
  <div class="filterbar" aria-label="Active filters">
    <div class="pills" id="active-filters"></div>
    <div class="filter-actions">
      <button type="button" class="clear-all" id="clear-all" data-clear="all" aria-keyshortcuts="Escape" disabled>Clear all filters</button>
      <span class="filter-hint" id="filter-hint" hidden>or press <kbd>Esc</kbd></span>
    </div>
  </div>
</div>
<p id="search-help" class="file-path">Search headlines, summaries, countries, weeks and sources. Punctuation and small typos are supported. Every stored week is included.</p>
<div class="chips" id="chips"></div>

<noscript><p class="sub">This index needs JavaScript to show the country list, search and filters.</p></noscript>

<div class="layout">
  <details class="index" id="index" open>
    <summary>Browse by country</summary>
    <nav id="tree"></nav>
  </details>
  <main>
    <div class="results" id="results" aria-live="polite" aria-atomic="true"></div>
    <div id="app"></div>
  </main>
</div>

<footer>
  <div>Built {built_short} · <span id="foot-n"></span> stories · {n_eds} edition{"s" if n_eds != 1 else ""} · source links open in a new tab</div>
  <div>The World Brief · public news index</div>
</footer>
</div>
<button class="top" id="top" title="Back to top">↑</button>

<script>
const ITEMS = {js_payload(items)};
const TAGS = {js_payload(TAGS)};
const LINE_ORDER = {js_payload(line_order)};
const CORE_LINES = {js_payload([GLANCE_LINE, *CORE_ORDER])};
const HOT_GROUP = "Hot spots";
const SEARCH_ALIASES = {js_payload(aliases)};
const SEP = " › ";
const DAY = 86400, NOW = Date.now() / 1000;
const $ = id => document.getElementById(id);
function syncThemeToggle() {{
  const dark = document.documentElement.dataset.theme === "dark";
  $("theme-toggle").textContent = dark ? "Light mode" : "Dark mode";
  $("theme-toggle").setAttribute("aria-label", dark ? "Switch to light mode" : "Switch to dark mode");
  $("theme-toggle").setAttribute("aria-pressed", String(dark));
}}
$("theme-toggle").addEventListener("click", () => {{
  const theme = document.documentElement.dataset.theme === "dark" ? "light" : "dark";
  document.documentElement.dataset.theme = theme;
  try {{ localStorage.setItem("world-brief-hub-theme", theme); }} catch (e) {{}}
  syncThemeToggle();
}});
syncThemeToggle();
const esc = s => String(s).replace(/[&<>"]/g, c => ({{"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}}[c]));
const fmt = t => new Date(t * 1000).toLocaleDateString(undefined, {{year:"numeric", month:"short", day:"numeric"}});
const pathOf = i => [i.line, ...i.topic];
const keyOf = parts => parts.join(SEP);
const hostOf = i => {{
  try {{ return new URL(i.href).hostname.replace(/^www\\./, ""); }} catch (e) {{ return i.href || ""; }}
}};
const pathLabel = i => [i.source || hostOf(i), i.line, ...(i.topic || [])].filter(Boolean).join(" · ");
const normalizeSearch = s => String(s).normalize("NFKD").replace(/\\p{{M}}/gu, "").toLowerCase().replace(/[^\\p{{L}}\\p{{N}}]+/gu, " ").trim();
const searchDocuments = new WeakMap();
function searchDocument(i) {{
  if (!searchDocuments.has(i)) {{
    const text = normalizeSearch([i.title, i.desc, ...pathOf(i), i.source || "", hostOf(i), ...i.tags].join(" "));
    searchDocuments.set(i, {{ text, words: [...new Set(text.split(" "))] }});
  }}
  return searchDocuments.get(i);
}}
// One insertion, deletion, substitution or adjacent transposition; short words stay exact.
function nearWord(a, b) {{
  if (Math.abs(a.length - b.length) > 1) return false;
  let n = 0;
  while (n < Math.min(a.length, b.length) && a[n] === b[n]) n++;
  if (n === Math.min(a.length, b.length)) return true;
  if (a.length === b.length) return a.slice(n + 1) === b.slice(n + 1)
    || (a[n] === b[n + 1] && a[n + 1] === b[n] && a.slice(n + 2) === b.slice(n + 2));
  return a.length > b.length ? a.slice(n + 1) === b.slice(n) : a.slice(n) === b.slice(n + 1);
}}
function searchMatches(i, query) {{
  const terms = normalizeSearch(query).split(" ").filter(Boolean);
  const doc = searchDocument(i);
  return terms.every(term => [term, ...(SEARCH_ALIASES[term] || [])].some(word =>
    doc.text.includes(word) || (word.length >= 4 && !word.includes(" ") && doc.words.some(candidate => nearWord(word, candidate)))));
}}
const removeIcon = '<svg aria-hidden="true" width="12" height="12" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.5"><path d="m4 4 8 8m0-8-8 8"/></svg>';
const PLURAL = {{Story:["Story","Stories"], Glance:["Glance","Glances"], Watch:["Watch","Watches"], Figure:["Figure","Figures"]}};
const plural = (k, n) => {{
  const pair = PLURAL[k] || [k, k + "s"];
  return n === 1 ? pair[0] : pair[1];
}};
const lineRank = name => {{
  const i = LINE_ORDER.indexOf(name);
  return i === -1 ? 1000 : i;
}};
const isHotLine = name => name && name !== HOT_GROUP && !CORE_LINES.includes(name);

const state = {{ sel: [], q: "", kind: "", sort: "topic", open: new Set(), tags: new Set(), when: "", from: "", to: "" }};
const hasFilters = () => Boolean(state.sel.length || state.q || state.kind || state.tags.size || state.when);

function buildTree(items) {{
  const root = {{ name: "", kids: new Map(), n: 0 }};
  for (const i of items) {{
    let node = root; root.n++;
    for (const part of pathOf(i)) {{
      if (!node.kids.has(part)) node.kids.set(part, {{ name: part, kids: new Map(), n: 0 }});
      node = node.kids.get(part); node.n++;
    }}
  }}
  return root;
}}

function dateRange() {{
  const day = s => new Date(s + "T00:00:00").getTime() / 1000;
  if (state.when === "custom") return [state.from ? day(state.from) : 0, state.to ? day(state.to) + DAY : Infinity];
  if (state.when === "year") return [new Date(new Date().getFullYear(), 0, 1).getTime() / 1000, Infinity];
  if (state.when) return [NOW - Number(state.when) * DAY, Infinity];
  return null;
}}

function matches(i, skipTags) {{
  if (state.kind && i.kind !== state.kind) return false;
  const r = dateRange();
  if (r && (i.date < r[0] || i.date >= r[1])) return false;
  if (!skipTags && state.tags.size && !i.tags.some(t => state.tags.has(t))) return false;
  if (!state.q) return true;
  return searchMatches(i, state.q);
}}
const inSel = i => {{
  if (!state.sel.length) return true;
  if (state.sel[0] === HOT_GROUP) {{
    if (!isHotLine(i.line)) return false;
    const rest = state.sel.slice(1);
    if (!rest.length) return true;
    if (i.line !== rest[0]) return false;
    return rest.slice(1).every((p, n) => (i.topic || [])[n] === p);
  }}
  return state.sel.every((p, n) => pathOf(i)[n] === p);
}};

function renderTree() {{
  const tree = buildTree(ITEMS.filter(i => matches(i)));
  const selKey = keyOf(state.sel);
  const node = (n, parts, depth) => {{
    const key = keyOf(parts), hasSubs = n.kids.size > 0, isOpen = state.open.has(key);
    const cls = [depth ? "ix-sub" : "ix-item", hasSubs ? "has-subs" : "", isOpen ? "open" : "", key === selKey ? "on" : ""].join(" ");
    let html = `<button class="${{cls}}" data-key="${{esc(key)}}"><span>${{esc(n.name)}}</span><span class="ix-n">${{n.n}}</span></button>`;
    if (hasSubs) html += `<div class="ix-subs${{isOpen ? " open" : ""}}">${{[...n.kids.values()].map(k => node(k, [...parts, k.name], depth + 1)).join("")}}</div>`;
    return html;
  }};
  const cores = [], hots = [];
  for (const n of tree.kids.values()) (isHotLine(n.name) ? hots : cores).push(n);
  cores.sort((a, b) => lineRank(a.name) - lineRank(b.name) || a.name.localeCompare(b.name));
  hots.sort((a, b) => lineRank(a.name) - lineRank(b.name) || a.name.localeCompare(b.name));
  const hotOpen = state.open.has(HOT_GROUP) || isHotLine(state.sel[0]) || state.sel[0] === HOT_GROUP;
  const hotOn = state.sel.length === 1 && state.sel[0] === HOT_GROUP;
  const hotN = hots.reduce((s, n) => s + n.n, 0);
  let hotHtml = "";
  if (hots.length) {{
    const cls = ["ix-item", "ix-group", "has-subs", hotOpen ? "open" : "", hotOn ? "on" : ""].join(" ");
    hotHtml = `<button class="${{cls}}" data-key="${{esc(HOT_GROUP)}}" title="Show every hot-spot story"><span>${{esc(HOT_GROUP)}}</span><span class="ix-n">${{hotN}}</span></button>` +
      `<div class="ix-subs${{hotOpen ? " open" : ""}}">${{hots.map(n => node(n, [n.name], 1)).join("")}}</div>`;
  }}
  $("tree").innerHTML =
    `<button class="ix-all${{state.sel.length ? "" : " on"}}" data-key="" title="Show every story and clear all filters"><span>All stories</span><span class="ix-n">${{tree.n}}</span></button>` +
    cores.map(n => node(n, [n.name], 0)).join("") +
    hotHtml;
}}

function renderChips() {{
  const base = ITEMS.filter(i => inSel(i) && matches(i, true));
  const n = Object.fromEntries(TAGS.map(t => [t, base.filter(i => i.tags.includes(t)).length]));
  $("chips").innerHTML = `<span class="lbl">Keywords</span>` + TAGS.filter(t => n[t] || state.tags.has(t)).map(t =>
    `<button class="chip${{state.tags.has(t) ? " on" : ""}}" data-tag="${{esc(t)}}" aria-pressed="${{state.tags.has(t)}}" title="${{state.tags.has(t) ? "Remove" : "Add"}} ${{esc(t)}} filter"><span>${{esc(t)}}</span><b>${{n[t]}}</b>${{state.tags.has(t) ? removeIcon : ""}}</button>`).join("");
}}

function activePills() {{
  const pills = [];
  if (state.sel.length) pills.push(["sel", keyOf(state.sel)]);
  if (state.q) pills.push(["q", `“${{state.q}}”`]);
  state.tags.forEach(t => pills.push(["tag:" + t, t]));
  if (state.when) pills.push(["when", state.when === "custom"
    ? [state.from, state.to].map(d => d ? fmt(new Date(d + "T00:00:00") / 1000) : "…").join(" – ")
    : $("when").selectedOptions[0].text]);
  if (state.kind) pills.push(["kind", plural(state.kind, 2)]);
  return pills.map(([k, label]) => `<button type="button" class="pill" data-clear="${{esc(k)}}" aria-label="Remove ${{esc(label)}} filter" title="Remove this filter"><span>${{esc(label)}}</span>${{removeIcon}}</button>`).join("");
}}

function renderFilterbar() {{
  const filtered = hasFilters();
  $("active-filters").innerHTML = `<span class="filter-label">${{filtered ? "Filters:" : "No filters applied"}}</span>` + activePills();
  $("clear-all").disabled = !filtered;
  $("filter-hint").hidden = !filtered;
  $("search-clear").hidden = !$("q").value;
}}

function hl(s) {{
  if (!state.q) return esc(s);
  const words = state.q.split(/\\s+/).filter(Boolean).map(w => w.replace(/[.*+?^${{}}()|[\\]\\\\]/g, "\\\\$&"));
  return String(s).split(new RegExp(`(${{words.join("|")}})`, "gi"))
    .map((part, n) => n % 2 ? `<mark>${{esc(part)}}</mark>` : esc(part)).join("");
}}

const URL_RE = /\\[([^\\]]+)\\]\\((https?:\\/\\/[^)\\s]+)\\)|(https?:\\/\\/[^\\s<>"']+)/g;
function linkifyHl(s) {{
  const text = String(s ?? "");
  const parts = [];
  let last = 0, m;
  URL_RE.lastIndex = 0;
  while ((m = URL_RE.exec(text))) {{
    if (m.index > last) parts.push(["t", text.slice(last, m.index)]);
    const url = m[2] || m[3];
    const label = m[2] ? m[1] : m[3];
    parts.push(["a", url, label]);
    last = m.index + m[0].length;
  }}
  if (last < text.length) parts.push(["t", text.slice(last)]);
  if (!parts.length) return hl(text);
  return parts.map(p => {{
    if (p[0] === "t") return hl(p[1]);
    const url = p[1], label = p[2];
    if (!/^https?:\\/\\//i.test(url)) return hl(label);
    return `<span class="inline-link" data-href="${{esc(url)}}" title="${{esc(url)}}">${{hl(label)}}</span>`;
  }}).join("");
}}
function card(i) {{
  const isNew = NOW - i.date < 7 * DAY;
  const crumb = `<div class="c" aria-label="Source">${{hl(pathLabel(i))}}</div>`;
  const more = (i.more || []).filter(p => p && p[1] && p[1] !== i.href);
  const moreHtml = more.length
    ? `<div class="more">Also: ${{more.map(([n, u]) => `<span class="inline-link" data-href="${{esc(u)}}" title="${{esc(u)}}">${{esc(n || u)}}</span>`).join(" · ")}}</div>`
    : "";
  return `<a class="card" href="${{esc(i.href)}}" target="_blank" rel="noopener noreferrer">
    <div class="t">${{linkifyHl(i.title)}}<span class="arrow">↗</span></div>
    ${{i.desc ? `<div class="d">${{linkifyHl(i.desc)}}</div>` : ""}}${{moreHtml}}${{crumb}}
    <div class="m"><span class="date">${{fmt(i.date)}}</span><span class="badge">${{i.kind}}</span>${{isNew ? '<span class="badge new">New</span>' : ""}}</div></a>`;
}}

function renderMain() {{
  const list = ITEMS.filter(i => inSel(i) && matches(i));
  const where = state.sel.length ? ` in <span class="crumb">${{esc(keyOf(state.sel))}}</span>` : "";
  const filtered = hasFilters();
  $("results").innerHTML = `<span><b>${{list.length}}</b> ${{list.length === 1 ? "story" : "stories"}}${{where}}</span>` +
    (filtered ? `<button class="clear" data-clear="all">Show all ${{ITEMS.length}} stories</button>` : "");

  if (!list.length) {{
    $("app").innerHTML = `<div class="empty"><b>No matching stories</b><p>Try a different search or clear the filters to see every story.</p><button class="clear-all" data-clear="all">Clear all filters</button></div>`;
    return;
  }}
  if (state.sort !== "topic") {{
    const sorted = [...list].sort(state.sort === "recent" ? (a, b) => b.date - a.date : (a, b) => a.title.localeCompare(b.title));
    $("app").innerHTML = `<section class="cat">${{sorted.map(i => card(i)).join("")}}</section>`;
    return;
  }}
  const showHotHeader = list.some(i => isHotLine(i.line)) && (state.sel[0] === HOT_GROUP || list.some(i => !isHotLine(i.line)));
  let html = "", line = null, topic = null, openedHot = false;
  for (const i of list) {{
    if (i.line !== line) {{
      if (line !== null) html += `</section>`;
      if (showHotHeader && !openedHot && isHotLine(i.line)) {{
        const hn = list.filter(x => isHotLine(x.line)).length;
        html += `<section class="cat hot-group"><div class="cathead"><h2>${{esc(HOT_GROUP)}}</h2><span class="n">${{hn}} ${{hn === 1 ? "story" : "stories"}}</span></div>`;
        openedHot = true;
      }}
      const n = list.filter(x => x.line === i.line).length;
      html += `<section class="cat"><div class="cathead"><h2>${{esc(i.line)}}</h2><span class="n">${{n}} ${{n === 1 ? "story" : "stories"}}</span></div>`;
      line = i.line; topic = null;
    }}
    const t = keyOf(i.topic);
    if (t !== topic) {{
      if (t || topic !== null) html += `<h3 class="topic">${{i.topic.length ? i.topic.map(esc).join("<span>›</span>") : "General"}}</h3>`;
      topic = t;
    }}
    html += card(i);
  }}
  $("app").innerHTML = html + `</section>` + (openedHot ? `</section>` : "");
}}

function render() {{
  renderTree();
  renderChips();
  renderFilterbar();
  renderMain();
  setCtl();
  const h = state.sel.length ? "#" + encodeURIComponent(keyOf(state.sel)) : location.pathname + location.search;
  try {{ history.replaceState(null, "", h); }} catch (e) {{}}
}}

$("tree").addEventListener("click", e => {{
  const b = e.target.closest("button"); if (!b) return;
  const key = b.dataset.key, parts = key ? key.split(SEP) : [];
  const wasSelected = key === keyOf(state.sel);
  if (!key) clearFilter("all");
  else if (wasSelected && state.open.has(key)) state.open.delete(key);
  else {{
    const hotClick = parts[0] === HOT_GROUP || isHotLine(parts[0]);
    if (parts.length === 1 && !hotClick) {{
      [...state.open].forEach(k => {{ if (k.split(SEP)[0] !== key) state.open.delete(k); }});
    }} else if (hotClick) {{
      [...state.open].forEach(k => {{
        const top = k.split(SEP)[0];
        if (top !== HOT_GROUP && !isHotLine(top)) state.open.delete(k);
      }});
      state.open.add(HOT_GROUP);
    }}
    for (let n = 1; n <= parts.length; n++) state.open.add(keyOf(parts.slice(0, n)));
    state.sel = parts;
  }}
  render();
  const top = $("results").getBoundingClientRect().top + window.scrollY - $("controls").offsetHeight - 8;
  if (window.scrollY > top) window.scrollTo({{ top, behavior: "smooth" }});
}});
function clearFilter(key) {{
  if (key === "q" || key === "all") {{ state.q = ""; $("q").value = ""; }}
  if (key === "kind" || key === "all") {{ state.kind = ""; $("kind").value = ""; }}
  if (key === "when" || key === "all") {{ state.when = state.from = state.to = ""; $("when").value = $("from").value = $("to").value = ""; $("range").hidden = true; }}
  if (key === "all") {{ state.sel = []; state.tags.clear(); state.open.clear(); }}
  if (key === "sel") {{ state.sel = []; state.open.clear(); }}
  if (key.startsWith("tag:")) state.tags.delete(key.slice(4));
}}
document.addEventListener("click", e => {{
  const button = e.target.closest("button[data-clear]");
  if (!button || button.disabled) return;
  clearFilter(button.dataset.clear);
  render();
  $("q").focus({{ preventScroll: true }});
}});
document.addEventListener("click", e => {{
  const el = e.target.closest("[data-href]");
  if (!el) return;
  const href = el.getAttribute("data-href") || "";
  if (!/^https?:\\/\\//i.test(href)) return;
  e.preventDefault();
  e.stopPropagation();
  window.open(href, "_blank", "noopener,noreferrer");
}}, true);
$("chips").addEventListener("click", e => {{
  const b = e.target.closest(".chip"); if (!b) return;
  const t = b.dataset.tag;
  state.tags.has(t) ? state.tags.delete(t) : state.tags.add(t);
  render();
}});
$("when").addEventListener("change", e => {{
  state.when = e.target.value;
  $("range").hidden = state.when !== "custom";
  if (state.when === "custom") $("from").focus();
  setCtl(); render();
}});
$("from").addEventListener("change", e => {{ state.from = e.target.value; render(); }});
$("to").addEventListener("change", e => {{ state.to = e.target.value; render(); }});
$("q").addEventListener("input", e => {{
  state.q = e.target.value.trim();
  if (state.q) state.sel = [];
  render();
}});
$("kind").addEventListener("change", e => {{ state.kind = e.target.value; render(); }});
$("sort").addEventListener("change", e => {{ state.sort = e.target.value; render(); }});
document.addEventListener("keydown", e => {{
  if (e.isComposing || e.defaultPrevented) return;
  const editing = e.target.closest("input, textarea, select, [contenteditable]");
  if (e.key === "/" && !editing && !e.ctrlKey && !e.metaKey && !e.altKey) {{ e.preventDefault(); $("q").focus(); }}
  if (e.key === "Escape" && hasFilters()) {{
    e.preventDefault(); clearFilter("all"); render();
    $("q").focus({{ preventScroll: true }});
  }}
}});
window.addEventListener("scroll", () => $("top").classList.toggle("show", window.scrollY > 800), {{ passive: true }});
$("top").addEventListener("click", () => window.scrollTo({{ top: 0, behavior: "smooth" }}));
const setCtl = () => document.documentElement.style.setProperty("--ctl", $("controls").offsetHeight + "px");
window.addEventListener("resize", setCtl);
if (typeof ResizeObserver !== "undefined") new ResizeObserver(setCtl).observe($("controls"));

(function init() {{
  const kinds = [...new Set(ITEMS.map(i => i.kind))].sort();
  $("kind").innerHTML = `<option value="">All types</option>` +
    kinds.map(k => {{
      const n = ITEMS.filter(i => i.kind === k).length;
      return `<option value="${{k}}">${{plural(k, n)}} (${{n}})</option>`;
    }}).join("");
  const countries = new Set(ITEMS.map(i => i.line));
  const weeks = new Set(ITEMS.map(i => keyOf(i.topic)));
  $("stats").innerHTML = [[{len(items)}, "Stories"], [{n_countries}, "Countries"], [{n_weeks}, "Weeks"], [{n_eds}, "Editions"]]
    .map(([n, l]) => `<div class="stat"><b>${{n}}</b><span>${{l}}</span></div>`).join("");
  $("foot-n").textContent = ITEMS.length;
  const wide = matchMedia("(min-width: 901px)");
  const syncIndex = () => {{ $("index").open = wide.matches; }};
  wide.addEventListener("change", syncIndex);
  syncIndex();

  const hash = decodeURIComponent(location.hash.slice(1));
  if (hash) {{
    state.sel = hash.split(SEP);
    if (state.sel[0] === HOT_GROUP || isHotLine(state.sel[0])) state.open.add(HOT_GROUP);
    for (let n = 1; n <= state.sel.length; n++) state.open.add(keyOf(state.sel.slice(0, n)));
  }}
  setCtl();
  render();
}})();
</script>
</body>
</html>
"""
    os.makedirs(os.path.dirname(os.path.abspath(out_path)) or ".", exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as fh:
        fh.write(html)
    print(f"wrote {out_path} ({os.path.getsize(out_path)} bytes, {len(items)} items, {n_eds} editions)")


def main():
    eds = load_editions()
    items, line_order = build_items(eds)
    render(eds, items, line_order, OUT)


if __name__ == "__main__":
    main()
