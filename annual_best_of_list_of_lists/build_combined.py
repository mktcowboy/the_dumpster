#!/usr/bin/env python3
"""Build the combined annual_best_of_list_of_lists/index.html across all years.

Reads lists.csv and master_rank.json from each best-of-YYYY folder (newest year
first) and writes a single self-contained HTML page with year tabs (2026, 2025,
2024) and Lists / Master list views.
"""
import calendar
import csv
import datetime
import json
import re
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ASSETS = HERE.parent / 'scripts' / 'bestof_assets'
sys.path.insert(0, str(HERE.parent / 'scripts'))
from bestof_links import info_url

YEARS = ['2026', '2025', '2024']

TYPE = {
    'Retailer & platform': [
        'Amazon', 'Apple', 'Apple Music', 'Apple Podcasts', 'Audible',
        'Barnes & Noble', 'Crunchyroll', 'Goodreads', 'Google', 'Google Play',
        'Letterboxd', 'Rough Trade', 'Spotify', 'Waterstones', 'iHeartRadio',
    ],
    'Newspaper & broadcaster': [
        'Associated Press', 'BBC', 'Boston Globe', 'CBS Sports', 'CNN', 'CNN (on Lonely Planet)', 'Chicago Tribune',
        'Eater (on 50 Best)', 'Financial Times', 'Los Angeles Times', 'NPR', 'Sydney Morning Herald', 'The Independent', 'i',
        'NPR (via WBUR)', 'New York Times', 'The Current (MPR)',
        'The Economist', 'The Globe and Mail', 'The Guardian', 'The Observer', 'The Telegraph',
        'Time Out (on NYT list)', 'Wall Street Journal', 'Washington Post',
    ],
    'Library': ['New York Public Library', 'Chicago Public Library'],
    'Aggregator & scores': [
        'AlbumOfTheYear.org', 'Broadway Scorecard', 'Metacritic',
        'Rotten Tomatoes', 'TV Guide',
    ],
    'Awards body': [
        'James Beard Foundation', 'Kirkus Prize', 'Mercury Prize',
        'National Book Foundation', 'Natural History Museum', 'Physics World',
        'Polaris Music Prize', 'Science (AAAS)', 'Spiel des Jahres',
        'Tales of the Cocktail', 'The Booker Prizes', 'The Game Awards',
        "The World's 50 Best", 'Tony Awards', 'World Press Photo',
    ],
}

GROUP = {
    'Annual list': 'Annual lists',
    'So far': 'So far · mid-year',
    'Awards': 'Awards & nominees',
    'Tracker': 'Trackers & aggregates',
}
ORDER = ['Annual list', 'Awards', 'Tracker', 'So far']
TAGS = [
    'Magazine & web outlet',
    'Newspaper & broadcaster',
    'Retailer & platform',
    'Library',
    'Aggregator & scores',
    'Awards body',
]

PENDING_2026 = [
    ['Books', 'Washington Post 10 Best; Goodreads Choice winners (nominees only so far).'],
    ['Albums', 'Apple Music year-end.'],
    ['Movies', 'TIME year-end list.'],
    ['Podcasts', 'Vulture, Guardian and Esquire year-end lists.'],
    ['Video Games', 'The Game Awards winners on Dec 10; IGN year-end list.'],
    ['Tech & Gadgets', 'Popular Science Best of What\u2019s New (by Dec 10); Wired and CNET year-end picks.'],
    ['Theater', 'No full-year 2026 best-of lists yet; NYT and Guardian critics\u2019 picks usually land in December.'],
]


def srctype(outlet):
    for k, v in TYPE.items():
        if outlet in v:
            return k
    return 'Magazine & web outlet'


def kind(row):
    n = row['list']
    if re.search(r'so far', n, re.I):
        return 'So far'
    if re.search(r'award|nominee|\bwinners?\b|\bprize\b|book of the year|game of the year|show of the year', n, re.I):
        return 'Awards'
    if row['outlet'] in ('AlbumOfTheYear.org', 'Metacritic', 'Rotten Tomatoes', 'TV Guide', 'Game Informer') or 'Critical Gold' in n:
        return 'Tracker'
    return 'Annual list'


def stamp(value):
    value = (value or '').strip()
    if not value:
        return 0
    if re.fullmatch(r'\d{4}-\d{2}', value):
        value += '-01'
    return calendar.timegm(datetime.date.fromisoformat(value).timetuple())


def js_json(obj):
    return (
        json.dumps(obj, ensure_ascii=False, separators=(',', ':'))
        .replace('<', '\\u003c')
        .replace('>', '\\u003e')
        .replace('&', '\\u0026')
        .replace('\u2028', '\\u2028')
        .replace('\u2029', '\\u2029')
    )


def load_year(year):
    folder = HERE / f'best-of-{year}'
    with (folder / 'lists.csv').open(encoding='utf-8') as fh:
        rows = list(csv.DictReader(fh))
    has_dates = bool(rows and 'date' in rows[0])
    items = []
    for r in rows:
        k = kind(r)
        ts = stamp(r.get('date', '')) if has_dates else 0
        items.append(dict(
            line=r['topic'],
            topic=[GROUP[k]],
            title=r['list'],
            desc=r['outlet'],
            kind=k,
            tags=[srctype(r['outlet'])],
            href=r['url'],
            date=ts,
        ))
    if has_dates:
        items.sort(key=lambda i: (i['line'], ORDER.index(i['kind']), -i['date'], i['title']))
    else:
        items.sort(key=lambda i: (i['line'], ORDER.index(i['kind']), i['title']))
    for i in items:
        del i['date']

    rank_path = folder / 'master_rank.json'
    if not rank_path.exists():
        raise SystemExit(f'{rank_path} is missing. Run python3 build_master.py MASTER.md in {folder.name}')
    master_file = json.loads(rank_path.read_text(encoding='utf-8'))
    if isinstance(master_file, dict):
        source_lists = master_file['lists']
        master = master_file['topics']
    else:
        source_lists = []
        master = master_file
    for cat in master:
        topic = cat.get('topic') or ''
        for item in cat.get('items') or []:
            item['href'] = info_url(item.get('title') or '', item.get('creator') or '', topic)

    is_current = year == YEARS[0]
    today = datetime.date.today()
    built = f'{today:%b} {today.day}, {today.year}' if is_current else ''
    sub = (
        f'Every published best-of-{year} list found so far, with a checked link to each. Pick a topic to open its lists, or search.'
        if is_current else
        f'Published best-of-{year} lists, with a checked link to each. Pick a topic to open its lists, or search.'
    )
    return {
        'year': year,
        'built': built,
        'sub': sub,
        'items': items,
        'pending': PENDING_2026 if year == '2026' else [],
        'lists': source_lists,
        'master': master,
    }


EXTRA_CSS = """
.card.pending { display:block; cursor:default; }
.card.pending::before { content:none; }
.card.pending .t { font-size:18px; }
.mitem { cursor:pointer; }
.mitem:hover .xbadge { border-color:var(--accent); }
.mitem .mti-link { color:inherit; text-decoration:none; }
.mitem .mti-link:focus-visible { outline:2px solid var(--accent); outline-offset:2px; }
.mitem.open .mti-link { color:var(--accent); text-decoration:underline; text-decoration-thickness:1px; text-underline-offset:3px; }
.mitem.open .mti-link:hover, .mitem.open .mti-link:focus-visible { text-decoration-thickness:2px; }
.mitem .schips { cursor:default; }
.mitem .schip { cursor:pointer; }

/* year + view navigation rail */
.navrail { display:flex; justify-content:space-between; align-items:flex-end; gap:12px 24px; flex-wrap:wrap;
           margin-top:22px; border-bottom:2px solid var(--rule); }
.yeartabs { display:flex; gap:4px; }
.ytab { background:none; border:0; border-bottom:3px solid transparent; margin:0 0 -2px; padding:10px 14px;
        cursor:pointer; color:var(--muted); display:inline-flex; align-items:baseline; gap:7px;
        font:400 22px/1 var(--serif); font-variant-numeric:lining-nums tabular-nums; transition:color .15s, border-color .15s; }
.ytab:hover { color:var(--ink); }
.ytab[aria-selected="true"] { color:var(--ink); border-bottom-color:var(--accent); font-style:italic; }
.ytab .yn { font:10.5px var(--sans); font-style:normal; color:var(--faint); letter-spacing:.04em; }
.ytab[aria-selected="true"] .yn { color:var(--accent); }
.navrail .viewtabs { margin-top:0; margin-bottom:8px; border:1px solid var(--line); border-bottom:1px solid var(--line); gap:0; }
.navrail .viewtabs .tab { border-bottom:0; margin:0; padding:8px 14px; }
.navrail .viewtabs .tab + .tab { border-left:1px solid var(--line); }
.navrail .viewtabs .tab:hover { background:var(--hover); }
.navrail .viewtabs .tab[aria-selected="true"] { background:var(--ink); color:var(--bg); border-bottom-color:transparent; }
@media (max-width:640px) {
  .ytab { font-size:19px; padding:9px 10px; }
  .navrail .viewtabs { margin-bottom:10px; }
}
"""

COMBINED_JS = r"""
const TAGS = __TAGS__;
const SEP = " › ";
const $ = id => document.getElementById(id);

function syncThemeToggle() {
  const dark = document.documentElement.dataset.theme === "dark";
  $("theme-toggle").textContent = dark ? "Light mode" : "Dark mode";
  $("theme-toggle").setAttribute("aria-label", "Dark mode");
  $("theme-toggle").setAttribute("aria-pressed", String(dark));
}
$("theme-toggle").addEventListener("click", () => {
  const theme = document.documentElement.dataset.theme === "dark" ? "light" : "dark";
  document.documentElement.dataset.theme = theme;
  try { localStorage.setItem("best-of-theme", theme); } catch (e) {}
  syncThemeToggle();
});
syncThemeToggle();

const esc = s => String(s).replace(/[&<>"]/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));
const pathOf = i => [i.line, ...i.topic];
const keyOf = parts => parts.join(SEP);
const linkLabel = i => i.href.replace(/^https?:\/\/(www\.)?/, "").replace(/\/$/, "");
const normalizeSearch = s => String(s).normalize("NFKD").replace(/\p{M}/gu, "").toLowerCase().replace(/[^\p{L}\p{N}]+/gu, " ").trim();
const fold = s => String(s).normalize("NFKD").replace(/\p{M}/gu, "").toLowerCase();
const slug = s => "m-" + String(s).toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/(^-|-$)/g, "");
const noun = n => n === 1 ? "list" : "lists";

const SEARCH_ALIASES = {
  nyt: ["new york times"], rs: ["rolling stone"], tv: ["television"], pw: ["publishers weekly"],
  bbc: ["bbc culture"], goty: ["game of the year", "game awards"], lp: ["lonely planet"],
};
const searchDocuments = new WeakMap();
function searchDocument(i) {
  if (!searchDocuments.has(i)) {
    const text = normalizeSearch([i.title, i.desc, ...pathOf(i), i.href, ...i.tags].join(" "));
    searchDocuments.set(i, { text, words: [...new Set(text.split(" "))] });
  }
  return searchDocuments.get(i);
}
function nearWord(a, b) {
  if (Math.abs(a.length - b.length) > 1) return false;
  let n = 0;
  while (n < Math.min(a.length, b.length) && a[n] === b[n]) n++;
  if (n === Math.min(a.length, b.length)) return true;
  if (a.length === b.length) return a.slice(n + 1) === b.slice(n + 1)
    || (a[n] === b[n + 1] && a[n + 1] === b[n] && a.slice(n + 2) === b.slice(n + 2));
  return a.length > b.length ? a.slice(n + 1) === b.slice(n) : a.slice(n) === b.slice(n + 1);
}
function searchMatches(i, query) {
  const terms = normalizeSearch(query).split(" ").filter(Boolean);
  const doc = searchDocument(i);
  return terms.every(term => [term, ...(SEARCH_ALIASES[term] || [])].some(word =>
    doc.text.includes(word) || (word.length >= 4 && !word.includes(" ") && doc.words.some(candidate => nearWord(word, candidate)))));
}
const removeIcon = '<svg aria-hidden="true" width="12" height="12" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.5"><path d="m4 4 8 8m0-8-8 8"/></svg>';

// Pre-compute ranks and stats for every year.
for (const y of YEARS) {
  const d = DATA[y];
  for (const cat of d.master) {
    cat.max = cat.items.reduce((m, it) => Math.max(m, it.count), 1);
    cat.items.forEach((it, i) => { it.rank = i + 1; });
  }
  d.titleCount = d.master.reduce((n, cat) => n + cat.items.length, 0);
  d.multiCount = d.master.reduce((n, cat) => n + cat.items.filter(it => it.count > 1).length, 0);
  const topics = new Set(d.items.map(i => i.line));
  const outlets = new Set(d.items.map(i => i.desc));
  d.listStats = [[d.items.length, "Lists"], [topics.size, "Topics"], [outlets.size, "Outlets"]]
    .map(([n, l]) => `<div class="stat"><b>${n}</b><span>${l}</span></div>`).join("");
  d.masterStats = [[d.titleCount, "Titles"], [d.master.length, "Categories"], [d.multiCount, "On 2+ outlets"]]
    .map(([n, l]) => `<div class="stat"><b>${n.toLocaleString("en-US")}</b><span>${l}</span></div>`).join("");
}

const masterSub = "Every work those lists name, merged by category. More mentions rank higher, counting each outlet once per work. Click a row for the lists that name it, then click its title for more info.";

let currentYear = YEARS[0];
let currentView = "lists";
let ITEMS = DATA[currentYear].items;
let PENDING = DATA[currentYear].pending;
let LISTS = DATA[currentYear].lists;
let MASTER = DATA[currentYear].master;

const state = { sel: [], q: "", kind: "", sort: "topic", open: new Set(), tags: new Set() };
const mState = { q: "", topic: "" };
let mTimer = 0;

const hasFilters = () => Boolean(state.sel.length || state.q || state.kind || state.tags.size);

function syncUrl() {
  try {
    const url = new URL(location.href);
    if (currentYear !== YEARS[0]) url.searchParams.set("year", currentYear);
    else url.searchParams.delete("year");
    if (currentView === "master") url.searchParams.set("view", "master");
    else url.searchParams.delete("view");
    const hash = currentView === "lists" && state.sel.length ? "#" + encodeURIComponent(keyOf(state.sel)) : "";
    history.replaceState(null, "", url.pathname + url.search + hash);
  } catch (e) {}
}

function buildTree(items) {
  const root = { name: "", kids: new Map(), n: 0 };
  for (const i of items) {
    let node = root; root.n++;
    for (const part of pathOf(i)) {
      if (!node.kids.has(part)) node.kids.set(part, { name: part, kids: new Map(), n: 0 });
      node = node.kids.get(part); node.n++;
    }
  }
  return root;
}
function matches(i, skipTags) {
  if (state.kind && i.kind !== state.kind) return false;
  if (!skipTags && state.tags.size && !i.tags.some(t => state.tags.has(t))) return false;
  if (!state.q) return true;
  return searchMatches(i, state.q);
}
const inSel = i => state.sel.every((p, n) => pathOf(i)[n] === p);

function renderTree() {
  const tree = buildTree(ITEMS.filter(i => matches(i)));
  const selKey = keyOf(state.sel);
  const node = (n, parts, depth) => {
    const key = keyOf(parts), hasSubs = n.kids.size > 0, isOpen = state.open.has(key);
    const cls = [depth ? "ix-sub" : "ix-item", hasSubs ? "has-subs" : "", isOpen ? "open" : "", key === selKey ? "on" : ""].join(" ");
    let html = `<button class="${cls}" data-key="${esc(key)}"><span>${esc(n.name)}</span><span class="ix-n">${n.n}</span></button>`;
    if (hasSubs) html += `<div class="ix-subs${isOpen ? " open" : ""}">${[...n.kids.values()].map(k => node(k, [...parts, k.name], depth + 1)).join("")}</div>`;
    return html;
  };
  $("tree").innerHTML =
    `<button class="ix-all${state.sel.length ? "" : " on"}" data-key="" title="Show every list and clear all filters"><span>All lists</span><span class="ix-n">${tree.n}</span></button>` +
    [...tree.kids.values()].sort((a, b) => a.name.localeCompare(b.name)).map(n => node(n, [n.name], 0)).join("");
}
function renderChips() {
  const base = ITEMS.filter(i => inSel(i) && matches(i, true));
  const n = Object.fromEntries(TAGS.map(t => [t, base.filter(i => i.tags.includes(t)).length]));
  $("chips").innerHTML = `<span class="lbl">Source type</span>` + TAGS.filter(t => n[t] || state.tags.has(t)).map(t =>
    `<button class="chip${state.tags.has(t) ? " on" : ""}" data-tag="${esc(t)}" aria-pressed="${state.tags.has(t)}" title="${state.tags.has(t) ? "Remove" : "Add"} ${esc(t)} filter"><span>${esc(t)}</span><b>${n[t]}</b>${state.tags.has(t) ? removeIcon : ""}</button>`).join("");
}
function activePills() {
  const pills = [];
  if (state.sel.length) pills.push(["sel", keyOf(state.sel)]);
  if (state.q) pills.push(["q", `“${state.q}”`]);
  state.tags.forEach(t => pills.push(["tag:" + t, t]));
  if (state.kind) pills.push(["kind", state.kind]);
  return pills.map(([k, label]) => `<button type="button" class="pill" data-clear="${esc(k)}" aria-label="Remove ${esc(label)} filter" title="Remove this filter"><span>${esc(label)}</span>${removeIcon}</button>`).join("");
}
function renderFilterbar() {
  const filtered = hasFilters();
  $("active-filters").innerHTML = `<span class="filter-label">${filtered ? "Filters:" : "No filters applied"}</span>` + activePills();
  $("clear-all").disabled = !filtered;
  $("filter-hint").hidden = !filtered;
  $("search-clear").hidden = !$("q").value;
}
function hl(s) {
  if (!state.q) return esc(s);
  const words = state.q.split(/\s+/).filter(Boolean).map(w => w.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"));
  return String(s).split(new RegExp(`(${words.join("|")})`, "gi"))
    .map((part, n) => n % 2 ? `<mark>${esc(part)}</mark>` : esc(part)).join("");
}
function card(i) {
  const crumb = `<div class="c" aria-label="Link" title="${esc(i.href)}">${hl(linkLabel(i))}</div>`;
  return `<a class="card" href="${esc(i.href)}" target="_blank" rel="noopener">
    <div class="t">${hl(i.title)}<span class="arrow">↗</span></div>
    ${i.desc ? `<div class="d">${hl(i.desc)}</div>` : ""}${crumb}
    <div class="m"><span class="badge">${esc(i.kind)}</span></div></a>`;
}
function renderMain() {
  const list = ITEMS.filter(i => inSel(i) && matches(i));
  const where = state.sel.length ? ` in <span class="crumb">${esc(keyOf(state.sel))}</span>` : "";
  const filtered = hasFilters();
  $("results").innerHTML = `<span><b>${list.length}</b> list${list.length === 1 ? "" : "s"}${where}</span>` +
    (filtered ? `<button class="clear" data-clear="all">Show all ${ITEMS.length} lists</button>` : "");
  if (!list.length) {
    $("app").innerHTML = `<div class="empty"><b>No matching lists</b><p>Try a different search or clear the filters to see every list.</p><button class="clear-all" data-clear="all">Clear all filters</button></div>`;
    return;
  }
  if (state.sort !== "topic") {
    const sorted = [...list].sort(state.sort === "outlet" ? (a, b) => a.desc.localeCompare(b.desc) || a.title.localeCompare(b.title)
      : (a, b) => a.title.localeCompare(b.title));
    $("app").innerHTML = `<section class="cat">${sorted.map(i => card(i)).join("")}</section>`;
    return;
  }
  let html = "", line = null, topic = null;
  for (const i of list) {
    if (i.line !== line) {
      if (line !== null) html += `</section>`;
      const n = list.filter(x => x.line === i.line).length;
      html += `<section class="cat" id="${esc(i.line)}"><div class="cathead"><h2>${esc(i.line)}</h2><span class="n">${n} list${n === 1 ? "" : "s"}</span></div>`;
      line = i.line; topic = null;
    }
    const t = keyOf(i.topic);
    if (t !== topic) {
      if (t || topic !== null) html += `<h3 class="topic">${i.topic.length ? i.topic.map(esc).join("<span>›</span>") : "General"}</h3>`;
      topic = t;
    }
    html += card(i);
  }
  const notes = state.sel.length ? PENDING.filter(p => p[0] === state.sel[0]) : (!filtered ? PENDING : []);
  if (notes.length) html += `</section><section class="cat"><div class="cathead"><h2>Not out yet</h2><span class="n">Expected late Nov – Dec</span></div>` +
    notes.map(p => `<div class="card pending"><div class="t">${esc(p[0])}</div><div class="d">${esc(p[1])}</div></div>`).join("");
  $("app").innerHTML = html + `</section>`;
}
function renderLists() {
  renderTree(); renderChips(); renderFilterbar(); renderMain(); setCtl();
  syncUrl();
}

function chipText(src, ids) {
  const group = ids.map(id => LISTS[id]);
  const outlet = (src.outlet || "").trim();
  const twins = group.filter(s => (s.outlet || "").trim() === outlet).length;
  if (!outlet) return src.name;
  if (twins === 1) return outlet;
  const first = outlet.split(/\s+/)[0];
  const heads = first && first !== outlet ? [outlet, first] : [outlet];
  let rest = src.name;
  let used = outlet;
  for (const head of heads) {
    const re = new RegExp("^" + head.replace(/[.*+?^${}()|[\]\\]/g, "\\$&") + "\\s*[:\\u2013\\u2014-]\\s*", "i");
    if (re.test(rest)) { rest = rest.replace(re, ""); used = head; break; }
  }
  return rest ? `${used} · ${rest}` : outlet;
}
function mMatch(it, query) {
  const terms = fold(query).split(/\s+/).filter(Boolean);
  if (!terms.length) return true;
  const sources = it.sources.map(id => `${LISTS[id].name} ${LISTS[id].outlet}`).join(" ");
  const hay = fold(`${it.title} ${it.creator} ${sources}`);
  return terms.every(term => hay.includes(term));
}
function mHl(s, query) {
  if (!query) return esc(s);
  const words = query.split(/\s+/).filter(Boolean).map(w => w.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"));
  if (!words.length) return esc(s);
  return String(s).split(new RegExp("(" + words.join("|") + ")", "gi"))
    .map((part, n) => n % 2 ? `<mark>${esc(part)}</mark>` : esc(part)).join("");
}
function mRow(cat, it, query) {
  const cid = `${currentYear}-${slug(cat.topic)}-${it.rank}`;
  const chips = it.sources.map(id => {
    const src = LISTS[id];
    const label = chipText(src, it.sources);
    return `<a class="schip" href="${esc(src.url)}" target="_blank" rel="noopener" title="${esc(src.name)}">${esc(label)}</a>`;
  }).join("");
  const who = it.creator ? mHl(it.creator, query) : "";
  const mention = `Mentioned by ${it.count} ${it.count === 1 ? "outlet" : "outlets"}. Show those lists`;
  const title = mHl(it.title, query);
  const titleHtml = it.href
    ? `<span class="mti"><a class="mti-link" href="${esc(it.href)}" target="_blank" rel="noopener noreferrer">${title}</a></span>`
    : `<span class="mti">${title}</span>`;
  return `<article class="mitem">
    <span class="rank">${it.rank}</span>
    ${titleHtml}
    <span class="who">${who}</span>
    <button type="button" class="xbadge" aria-expanded="false" aria-controls="${cid}" aria-label="${esc(mention)}">×${it.count}</button>
    <div class="schips" id="${cid}" hidden>${chips}</div>
  </article>`;
}
function renderMaster(scroll) {
  const query = mState.q;
  const topic = mState.topic;
  const titleCount = DATA[currentYear].titleCount;
  let shown = 0;
  let html = "";
  for (const cat of MASTER) {
    if (topic && cat.topic !== topic) continue;
    const rows = cat.items.filter(it => mMatch(it, query));
    if (!rows.length) continue;
    shown += rows.length;
    const id = slug(cat.topic);
    const note = query ? `${rows.length} shown` : `${cat.items.length.toLocaleString("en-US")} titles · ${cat.lists} ${noun(cat.lists)}`;
    const col3 = (cat.topic === "Hotels" || cat.topic === "Restaurants & Food" || cat.topic === "Bars & Cocktails") ? "Location" : (cat.topic === "Destinations" ? "Region" : "Creator");
    html += `<section class="cat" id="${id}"><div class="cathead"><h2 id="${id}-h">${esc(cat.topic)}</h2><span class="n">${note}</span></div>
      <div class="mlist" aria-labelledby="${id}-h">
        <div class="mhead" aria-hidden="true"><span>#</span><span>Title</span><span>${col3}</span><span>Mentions</span></div>
        ${rows.map(it => mRow(cat, it, query)).join("")}
      </div></section>`;
  }
  const where = topic ? ` in <span class="crumb">${esc(topic)}</span>` : "";
  const filtered = Boolean(query || topic);
  $("m-results").innerHTML = `<span><b>${shown.toLocaleString("en-US")}</b> title${shown === 1 ? "" : "s"}${where}</span>` +
    (filtered ? `<button type="button" class="clear" id="m-reset">Show all ${titleCount.toLocaleString("en-US")} titles</button>` : "");
  $("m-app").innerHTML = shown
    ? html
    : `<div class="empty"><b>No matching titles</b><p>Try a different search, or clear the category filter.</p><button type="button" class="clear-all" id="m-reset">Show all titles</button></div>`;
  $("m-topic").value = topic;
  $("m-clear").hidden = !$("mq").value;
  for (const chip of $("m-chips").querySelectorAll(".chip")) {
    const on = chip.dataset.topic === topic;
    chip.classList.toggle("on", on);
    chip.setAttribute("aria-pressed", String(on));
  }
  const current = $("m-chips").querySelector(".chip.on");
  if (current) current.scrollIntoView({ inline: "nearest", block: "nearest" });
  const bar = $("m-controls");
  document.documentElement.style.setProperty("--mctl", bar.offsetHeight + "px");
  if (scroll) {
    const top = $("m-results").getBoundingClientRect().top + window.scrollY - bar.offsetHeight - 8;
    if (window.scrollY > top) window.scrollTo({ top, behavior: "smooth" });
  }
}

function populateYearControls() {
  const d = DATA[currentYear];
  const kinds = [...new Set(ITEMS.map(i => i.kind))].sort();
  if (state.kind && !kinds.includes(state.kind)) state.kind = "";
  $("kind").innerHTML = `<option value="">All list types</option>` +
    kinds.map(k => `<option value="${esc(k)}">${esc(k)} (${ITEMS.filter(i => i.kind === k).length})</option>`).join("");
  $("kind").value = state.kind;

  if (state.sel.length && !ITEMS.some(inSel)) {
    state.sel = [];
    state.open.clear();
  }

  const masterTopics = MASTER.map(cat => cat.topic);
  if (mState.topic && !masterTopics.includes(mState.topic)) mState.topic = "";
  const chips = [["", "All", d.titleCount], ...MASTER.map(cat => [cat.topic, cat.topic, cat.items.length])];
  $("m-chips").innerHTML = `<span class="lbl">Category</span>` + chips.map(([id, label, n]) =>
    `<button type="button" class="chip" data-topic="${esc(id)}" aria-pressed="false"><span>${esc(label)}</span><b>${n.toLocaleString("en-US")}</b></button>`).join("");
  $("m-topic").innerHTML = `<option value="">All categories</option>` + MASTER.map(cat =>
    `<option value="${esc(cat.topic)}">${esc(cat.topic)} (${cat.items.length.toLocaleString("en-US")})</option>`).join("");
  $("m-topic").value = mState.topic;
}

function syncHeroAndFooter() {
  const d = DATA[currentYear];
  const master = currentView === "master";
  document.title = `Best of ${currentYear}`;
  $("hero-year").textContent = currentYear;
  $("eyebrow-label").textContent = `Best of ${currentYear} · ${master ? "Master list" : "List directory"}`;
  $("hero-sub").textContent = master ? masterSub : d.sub;
  $("stats").innerHTML = master ? d.masterStats : d.listStats;
  const upd = $("hero-updated");
  if (d.built) {
    upd.textContent = `Last built ${d.built}`;
    upd.hidden = false;
  } else {
    upd.hidden = true;
  }
  const prefix = d.built ? `Built ${d.built} · ` : "";
  $("foot-meta").textContent = `${prefix}${d.items.length} lists · ${d.titleCount.toLocaleString("en-US")} titles on the master list · opens each list in a new tab`;
}

const yearTabs = [...document.querySelectorAll(".yeartabs [role='tab']")];
const viewTabs = [...document.querySelectorAll(".viewtabs [role='tab']")];

function selectYear(year, focusTab) {
  if (!DATA[year]) year = YEARS[0];
  currentYear = year;
  const d = DATA[year];
  ITEMS = d.items;
  PENDING = d.pending;
  LISTS = d.lists;
  MASTER = d.master;
  for (const tab of yearTabs) {
    const on = tab.dataset.year === year;
    tab.setAttribute("aria-selected", on ? "true" : "false");
    tab.tabIndex = on ? 0 : -1;
    if (on && focusTab) tab.focus();
  }
  populateYearControls();
  syncHeroAndFooter();
  if (currentView === "master") {
    renderMaster(false);
    syncUrl();
  } else {
    renderLists();
  }
}

function showView(view, focusTab) {
  currentView = view === "master" ? "master" : "lists";
  document.documentElement.dataset.view = currentView;
  const master = currentView === "master";
  for (const tab of viewTabs) {
    const on = tab.dataset.view === currentView;
    tab.setAttribute("aria-selected", on ? "true" : "false");
    tab.tabIndex = on ? 0 : -1;
    if (on && focusTab) tab.focus();
  }
  $("panel-lists").hidden = master;
  $("panel-master").hidden = !master;
  syncHeroAndFooter();
  syncUrl();
  if (master) renderMaster(false);
  else {
    renderLists();
    window.dispatchEvent(new Event("resize"));
  }
}

document.querySelector(".yeartabs").addEventListener("keydown", e => {
  if (e.key !== "ArrowRight" && e.key !== "ArrowLeft") return;
  const i = yearTabs.indexOf(document.activeElement);
  if (i < 0) return;
  e.preventDefault();
  const next = yearTabs[(i + (e.key === "ArrowRight" ? 1 : yearTabs.length - 1)) % yearTabs.length];
  selectYear(next.dataset.year, true);
});
for (const tab of yearTabs) tab.addEventListener("click", () => selectYear(tab.dataset.year, false));

document.querySelector(".viewtabs").addEventListener("keydown", e => {
  if (e.key !== "ArrowRight" && e.key !== "ArrowLeft") return;
  const i = viewTabs.indexOf(document.activeElement);
  if (i < 0) return;
  e.preventDefault();
  const next = viewTabs[(i + (e.key === "ArrowRight" ? 1 : viewTabs.length - 1)) % viewTabs.length];
  showView(next.dataset.view, true);
});
for (const tab of viewTabs) tab.addEventListener("click", () => showView(tab.dataset.view, false));

$("tree").addEventListener("click", e => {
  const b = e.target.closest("button"); if (!b) return;
  const key = b.dataset.key, parts = key ? key.split(SEP) : [];
  const wasSelected = key === keyOf(state.sel);
  if (!key) clearFilter("all");
  else if (wasSelected && state.open.has(key)) state.open.delete(key);
  else {
    if (parts.length === 1) [...state.open].forEach(k => { if (k.split(SEP)[0] !== key) state.open.delete(k); });
    for (let n = 1; n <= parts.length; n++) state.open.add(keyOf(parts.slice(0, n)));
    state.sel = parts;
  }
  renderLists();
  const top = $("results").getBoundingClientRect().top + window.scrollY - $("controls").offsetHeight - 8;
  if (window.scrollY > top) window.scrollTo({ top, behavior: "smooth" });
});
function clearFilter(key) {
  if (key === "q" || key === "all") { state.q = ""; $("q").value = ""; }
  if (key === "kind" || key === "all") { state.kind = ""; $("kind").value = ""; }
  if (key === "all") { state.sel = []; state.tags.clear(); state.open.clear(); }
  if (key === "sel") { state.sel = []; state.open.clear(); }
  if (key.startsWith("tag:")) state.tags.delete(key.slice(4));
}
document.addEventListener("click", e => {
  const button = e.target.closest("button[data-clear]");
  if (!button || button.disabled) return;
  clearFilter(button.dataset.clear); renderLists();
  $("q").focus({ preventScroll: true });
});
$("chips").addEventListener("click", e => {
  const b = e.target.closest(".chip"); if (!b) return;
  const t = b.dataset.tag;
  state.tags.has(t) ? state.tags.delete(t) : state.tags.add(t);
  renderLists();
});
$("q").addEventListener("input", e => {
  state.q = e.target.value.trim();
  if (state.q) state.sel = [];
  renderLists();
});
$("kind").addEventListener("change", e => { state.kind = e.target.value; renderLists(); });
$("sort").addEventListener("change", e => { state.sort = e.target.value; renderLists(); });

function resetMaster() {
  mState.q = "";
  mState.topic = "";
  $("mq").value = "";
  renderMaster(true);
  $("mq").focus({ preventScroll: true });
}
function setTopic(topic) {
  mState.topic = topic;
  renderMaster(true);
}
$("m-chips").addEventListener("click", e => {
  const chip = e.target.closest(".chip");
  if (!chip) return;
  setTopic(chip.dataset.topic);
});
$("m-topic").addEventListener("change", e => setTopic(e.target.value));
$("mq").addEventListener("input", e => {
  mState.q = e.target.value.trim();
  $("m-clear").hidden = !e.target.value;
  clearTimeout(mTimer);
  mTimer = setTimeout(() => renderMaster(false), 40);
});
$("m-clear").addEventListener("click", () => {
  mState.q = "";
  $("mq").value = "";
  renderMaster(false);
  $("mq").focus({ preventScroll: true });
});
function setMasterRowOpen(row, open) {
  const badge = row.querySelector(".xbadge");
  if (!badge) return;
  const box = document.getElementById(badge.getAttribute("aria-controls"));
  badge.setAttribute("aria-expanded", String(open));
  row.classList.toggle("open", open);
  if (box) box.hidden = !open;
}
$("panel-master").addEventListener("click", e => {
  if (e.target.closest("#m-reset")) { resetMaster(); return; }
  const row = e.target.closest(".mitem");
  if (!row) return;
  const badge = row.querySelector(".xbadge");
  if (!badge) return;
  const isOpen = badge.getAttribute("aria-expanded") === "true";
  if (e.target.closest(".schips")) return;
  const titleLink = e.target.closest("a.mti-link");
  if (titleLink) {
    if (e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
    if (!isOpen) {
      e.preventDefault();
      setMasterRowOpen(row, true);
    }
    return;
  }
  if (!e.target.closest(".xbadge")) {
    const sel = window.getSelection ? window.getSelection() : null;
    if (sel && sel.type === "Range" && sel.toString().trim()) return;
  }
  setMasterRowOpen(row, !isOpen);
});

document.addEventListener("keydown", e => {
  if (e.isComposing || e.defaultPrevented) return;
  const editing = e.target.closest("input, textarea, select, [contenteditable]");
  if (currentView === "master") {
    if (e.key === "/" && !editing && !e.ctrlKey && !e.metaKey && !e.altKey) { e.preventDefault(); $("mq").focus(); }
    if (e.key === "Escape" && (mState.q || mState.topic)) { e.preventDefault(); resetMaster(); }
  } else {
    if (e.key === "/" && !editing && !e.ctrlKey && !e.metaKey && !e.altKey) { e.preventDefault(); $("q").focus(); }
    if (e.key === "Escape" && hasFilters()) { e.preventDefault(); clearFilter("all"); renderLists(); $("q").focus({ preventScroll: true }); }
  }
});

window.addEventListener("scroll", () => $("top").classList.toggle("show", window.scrollY > 800), { passive: true });
$("top").addEventListener("click", () => window.scrollTo({ top: 0, behavior: "smooth" }));
const setCtl = () => document.documentElement.style.setProperty("--ctl", $("controls").offsetHeight + "px");
window.addEventListener("resize", setCtl);
if (typeof ResizeObserver !== "undefined") new ResizeObserver(setCtl).observe($("controls"));

function applyHash() {
  const hash = decodeURIComponent(location.hash.slice(1));
  state.open.clear(); state.sel = [];
  if (hash) {
    state.sel = hash.split(SEP);
    for (let n = 1; n <= state.sel.length; n++) state.open.add(keyOf(state.sel.slice(0, n)));
  }
}
window.addEventListener("hashchange", () => { applyHash(); renderLists(); });

(function init() {
  const wide = matchMedia("(min-width: 901px)");
  const syncIndex = () => { $("index").open = wide.matches; };
  wide.addEventListener("change", syncIndex);
  syncIndex();
  applyHash();
  const params = new URLSearchParams(location.search);
  const startYear = DATA[params.get("year")] ? params.get("year") : YEARS[0];
  const startView = params.get("view") === "master" ? "master" : "lists";
  currentYear = startYear;
  currentView = startView;
  selectYear(startYear, false);
  showView(startView, false);
})();
"""


def build():
    data = {y: load_year(y) for y in YEARS}
    default = data[YEARS[0]]
    css = (ASSETS / 'hub_style.css').read_text(encoding='utf-8') + EXTRA_CSS
    js = COMBINED_JS.replace('__TAGS__', json.dumps(TAGS))

    year_buttons = '\n    '.join(
        f'<button type="button" class="ytab" id="ytab-{y}" role="tab" data-year="{y}" '
        f'aria-selected="{"true" if i == 0 else "false"}" tabindex="{"0" if i == 0 else "-1"}">'
        f'{y}<span class="yn">{len(data[y]["items"])}</span></button>'
        for i, y in enumerate(YEARS)
    )

    built_html = f'<span class="updated" id="hero-updated">Last built {default["built"]}</span>' if default['built'] else '<span class="updated" id="hero-updated" hidden></span>'
    default_titles = sum(len(t['items']) for t in default['master'])
    foot_prefix = f'Built {default["built"]} · ' if default['built'] else ''

    html = f'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Best of {YEARS[0]}</title>
<script>
(function () {{
  let theme;
  try {{ theme = localStorage.getItem("best-of-theme") || localStorage.getItem("best-2026-theme"); }} catch (e) {{}}
  document.documentElement.dataset.theme = theme === "light" || theme === "dark"
    ? theme : (matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light");
  if (/[?&]view=master(?:&|$)/.test(location.search)) document.documentElement.dataset.view = "master";
}})();
</script>
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Libre+Caslon+Display&family=Newsreader:ital,opsz,wght@0,6..72,400;1,6..72,400&family=Inter:wght@400;600&display=swap" rel="stylesheet">
<style>{css}</style>
</head>
<body>
<div class="wrap">
<header class="hero">
  <div class="eyebrow"><span id="eyebrow-label">Best of {YEARS[0]} · List directory</span><div class="header-actions">{built_html}<button type="button" class="theme-toggle" id="theme-toggle" aria-label="Dark mode" aria-pressed="false">Dark mode</button></div></div>
  <h1>Best of <em id="hero-year">{YEARS[0]}</em></h1>
  <p class="sub" id="hero-sub">{default["sub"]}</p>
  <div class="stats" id="stats"></div>
</header>

<div class="navrail">
  <div class="yeartabs" role="tablist" aria-label="Year">
    {year_buttons}
  </div>
  <div class="viewtabs" role="tablist" aria-label="Views">
    <button type="button" class="tab" id="tab-lists" role="tab" data-view="lists" aria-selected="true" aria-controls="panel-lists" tabindex="0">Lists</button>
    <button type="button" class="tab" id="tab-master" role="tab" data-view="master" aria-selected="false" aria-controls="panel-master" tabindex="-1">Master list</button>
  </div>
</div>

<div id="panel-lists" role="tabpanel" aria-labelledby="tab-lists">
<div class="controls" id="controls">
  <div class="searchrow">
    <div class="search">
      <svg aria-hidden="true" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="11" cy="11" r="7"/><path d="M20 20l-3.5-3.5"/></svg>
      <input id="q" type="search" aria-label="Search lists" placeholder="Search lists, outlets, topics…" autocomplete="off" aria-describedby="search-help">
      <button type="button" class="search-clear" id="search-clear" data-clear="q" hidden>Clear search</button>
      <kbd>/</kbd>
    </div>
    <select id="kind" aria-label="List type"></select>
    <select id="sort" aria-label="Sort">
      <option value="topic">Group by topic</option>
      <option value="outlet">Outlet A–Z</option>
      <option value="title">List name A–Z</option>
    </select>
  </div>
  <div class="filterbar" aria-label="Active filters">
    <div class="pills" id="active-filters"></div>
    <div class="filter-actions">
      <button type="button" class="clear-all" id="clear-all" data-clear="all" aria-keyshortcuts="Escape" disabled>Clear all filters</button>
      <span class="filter-hint" id="filter-hint" hidden>or press <kbd>Esc</kbd></span>
    </div>
  </div>
</div>
<p id="search-help" class="file-path">Search list names, outlets, topics and links. Common abbreviations (NYT, PW, RS, GOTY, LP) and small typos are supported.</p>
<div class="chips" id="chips"></div>

<div class="layout">
  <details class="index" id="index" open>
    <summary>Browse by topic</summary>
    <nav id="tree"></nav>
  </details>
  <main>
    <div class="results" id="results" aria-live="polite" aria-atomic="true"></div>
    <div id="app"></div>
  </main>
</div>
</div>

<div id="panel-master" role="tabpanel" aria-labelledby="tab-master" hidden>
  <p class="file-path master-note">Each row is one work named inside the lists. The × badge is how many outlets mention it (each outlet counts at most once per work), and higher counts rank first. Click a row to open links to those lists; once open, click directly on the title to open a public info page for that work. Titles are matched within a category. Case, punctuation, diacritics, a leading The, A, or An, edition notes, and season labels are ignored, and close spellings merge when the creators agree.</p>
  <div class="controls" id="m-controls">
    <div class="searchrow">
      <div class="search">
        <svg aria-hidden="true" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="11" cy="11" r="7"/><path d="M20 20l-3.5-3.5"/></svg>
        <input id="mq" type="search" aria-label="Search titles" placeholder="Search titles, creators, lists…" autocomplete="off">
        <button type="button" class="search-clear" id="m-clear" hidden>Clear search</button>
        <kbd>/</kbd>
      </div>
      <select id="m-topic" aria-label="Category"></select>
    </div>
  </div>
  <div class="chips scroll" id="m-chips"></div>
  <div class="results" id="m-results" aria-live="polite" aria-atomic="true"></div>
  <div id="m-app"></div>
</div>

<footer>
  <div id="foot-meta">{foot_prefix}{len(default["items"])} lists · {default_titles:,} titles on the master list · opens each list in a new tab</div>
  <div>To refresh: update a year folder's lists.csv or master_rank.json, then run python3 build_combined.py.</div>
</footer>
</div>
<button class="top" id="top" title="Back to top">↑</button>

<script>
const YEARS = {json.dumps(YEARS)};
const DATA = {js_json(data)};
{js}
</script>
</body>
</html>
'''
    out = HERE / 'index.html'
    out.write_text(html, encoding='utf-8')
    for y in YEARS:
        d = data[y]
        n_titles = sum(len(t['items']) for t in d['master'])
        print(f'{y}: {len(d["items"])} lists, {n_titles:,} titles', Counter(i['kind'] for i in d['items']))
    print(f'Wrote {out.name} ({out.stat().st_size / 1024:.0f} KB)')


if __name__ == '__main__':
    build()
