# World Brief: spec

A weekly, country-by-country world news brief, modeled on the Weekly Brief (`weekly_briefs/weekly-brief`).

## Output: the hub is the primary deliverable
The file to open, publish, and send is **`world-brief-hub.html`**, the HTML Hub-style index of every stored edition. Built by `scripts/render_hub.py` (styles in `scripts/hub.css`). The public GitHub Pages copy is `world_brief/index.html` in the staging repo (`dumpster-bundle/world_brief/index.html`). Google Fonts is the only external request.

Every item in the hub — stories, World at a Glance entries, Watch next week lines, and key figures, across every edition — is a click-through card: an `<a class="card">` whose `href` is a real `http(s)` source URL that opens in a new tab (`rel="noopener noreferrer"`). Missing, empty, `#`, or in-page hrefs are not allowed; `render_hub.py` refuses to write the file, and `verify.py` fails, if any item lacks one.

- **Stories and glances** link to the publisher page they were taken from.
- **Key figures** link to the public data-source page, not a JSON/XML API endpoint: Frankfurter's ECB rates page (`https://frankfurter.dev/providers/ecb/`) or the official central-bank page (Bank of Russia, National Bank of Ukraine).
- **Watch lines** link to the underlying story or calendar URL. Additional sources for that line are clickable on the card. If a watch line has no URL of its own, the renderer uses a story URL from that country in the same edition.
- Bare `http(s)` URLs and markdown `[text](url)` links in titles or descriptions are clickable and also open in a new tab.

Look and behaviour: cream `#fcfbf8` page, Libre Caslon Display / Newsreader / Inter, light and dark theme toggle, search box (`#q`), date / type / sort filters, keyword chips, and a country index tree. **line** = country (the 12 core countries, that week's hot spots, plus a **World at a Glance** line); **topic** = edition week (e.g. `Nov 6–13`); **items** have `kind` Story, Glance, Watch, or Figure; `tags` are Politics / Economy / Security / Hot spot plus the source in the item; `date` is the story date. In the country tree and in the grouped results list, **World at a Glance** and the 12 core countries stay at the top level; every hot-spot country from any edition (for example Iran, Haiti, Indonesia, Paraguay, Poland, Serbia, Spain, Sudan, Yemen, Bangladesh) is grouped under a single collapsible **Hot spots** parent with its own count. Clicking the parent filters to all hot-spot stories; a child still filters to that country. Hash deep links such as `#Iran` still open that country. Every stored week is searchable. The page is JS-driven (same as the design model): with JavaScript off, a noscript note is shown and the list is empty.

The finish run may still write the older newspaper files for the archive pipeline, but they are not the deliverable:

1. **`world-brief-YYYY-MM-DD.html` — cumulative newspaper archive.** Every edition, newest first, week selector + cross-week search. Grows ~210–220 KB per edition.
2. **`world-brief-YYYY-MM-DD-week.html` — this week only**, same newspaper look. Phone-friendly (~180–220 KB).

Edition data lives as JSON in **`data/editions/<END>.json`** (window, build time, Glance, and per country: hot-spot reason, key figure, items, Watch line). Every run rebuilds the hub from stored editions. Re-running for the same END date **replaces** that edition file, so editions are never duplicated. Edition #1 is the 10-day edition ending 2026-10-26.

## Look (matches The Weekly Brief)
Newspaper visual language, cream paper, not the old navy chip UI:
- CSS variables `--ink #1b1b1b`, `--muted #666`, `--rule #d9d4c7`, `--paper #fbf9f4`, `--accent #8a1c1c`, `--chip #efe9dc`, plus `prefers-color-scheme: dark` overrides.
- Centered `.mast` with Didot/Bodoni/Georgia title **"The World Brief"** and uppercase tracked subtitle.
- Georgia body text on cream paper.
- Stories as `.story` articles with a `.rank` number, `.kicker`, serif headline, summary, and `.meta` (date · source).
- Section headers as uppercase tracked `h2.sect` (Politics, Economy, Security, Watch next week).
- Country tabs are accent-underline labels (not navy rounded chips). Hot-spot tabs use a dashed accent underline.

## Navigation (pure CSS — works with JS off)
**HARD CONSTRAINT:** do **not** use a JavaScript tab switcher. Phone text previews need pure-CSS radio-input tabs.
- Week selector (cumulative only): `<input type="radio" name="ed" id="e-YYYYMMDD">` elements are the first children of `<body>`, newest checked, followed by `<header class="mast">` (week chip labels `for="e-..."`) and one `<section class="ed" id="ed-YYYYMMDD">` per edition. CSS: `#e-X:checked ~ #ed-X {display:block}`. Newest 8 weeks as chips; older weeks in `<details>` ("Older weeks").
- Country tabs: inside each section, radios `name="tab-YYYYMMDD"`, `id="t-YYYYMMDD-KEY"` come before that edition's `<nav class="tabs">` and a `.wrap` holding `.pane` divs (`id="p-YYYYMMDD-KEY"`). CSS: `#t-X-KEY:checked ~ .wrap > #p-X-KEY`, and `#t-X-all:checked ~ .wrap > .pane` for **All**.
- Printing shows everything.

## Search (JS enhancement)
- Cumulative: search box searches all editions and countries.
- Week-only: search covers that week's stories only (no week filter).
- All words must match (AND); `"quoted phrases"` match exactly. Matching ignores case and accents.
- Filters for week (cumulative) and country. Results grouped by edition, then country, with matches highlighted.
- Clicking a result switches to that edition and country tab, scrolls to the story and flashes it. Hash deep links: `#i-YYYYMMDD-KEY-N`, `#YYYYMMDD-KEY` or `#YYYYMMDD`.
- Index built at page load from the DOM. With JS off, the box stays hidden (`.search` shown only under `html.js`) and the no-JS note appears instead.

## Phone first (390px)
Tabs scroll horizontally. Each pane ends with "↑ Top". Hot-spot tabs have a dashed accent underline. Target week-only file under ~220 KB (newspaper markup lands ~224 KB for a full 16×20 edition; the old chip UI was ~180–189 KB).

## Countries
Core (fixed): United States, China, Russia, India, Japan, Germany, France, United Kingdom, Brazil, Saudi Arabia, Israel, Ukraine.
Hot spots: 3-4 non-core countries chosen each run from the week's news (Wikipedia Current events + feed volume). Each one is labeled "Hot spot" with a one-line reason.
Both lists live in `scripts/config.py` (`CORE`, `HOTSPOTS`), along with the aliases used for relevance matching.

## Each country tab
- An optional **Key figure** line: the USD exchange rate at the start vs the end of the window, from official/free feeds (ECB reference rates via Frankfurter, Bank of Russia XML, National Bank of Ukraine JSON).
- **Core countries: 20 items** each, grouped as Politics / Economy / Security (kickers still say the longer names). The target quota is 7/6/7, filled from the others when a group is short.
- **Hot spots: 20 items total** for that edition, split evenly across that week's hot-spot countries (for example 4 hot spots → 5 each; 3 → 7/7/6). The strongest verified stories are kept. If one country is short, leftover slots go to other hot spots that still have unused verified items, so the section still aims for 20. The 7/6/7 split is scaled to each country's share (5 items → 2/1/2). Caps live in `scripts/config.py` as `ITEMS_CORE` and `ITEMS_HOTSPOTS_TOTAL`. This rule starts with the edition ending 2026-11-20; earlier editions keep 20 items per hot-spot country.
- Each item has a headline (linked to the publisher), a 1-2 sentence summary, the source, the date (CT) and the domain.
- A final **Watch next week** line, written from fetched sources and linked to them.
- If a core country has fewer than 20 items, or a hot-spot country has fewer than its share, the tab says so. Items are never padded.

## Rules
- Never invent stories, numbers, quotes or links. Every item is a page fetched during the run that returned HTTP 200.
- Summaries are the publisher's own description (RSS description, or og:/meta description, or the article's opening lines), trimmed to 2 sentences. They are not rewritten.
- The date must fall inside the window. Both the feed date and the page's own published date are checked when present.
- Near-duplicate stories (same event, different outlet) are collapsed, and a URL is used in only one country.
- Paywalled or bot-blocking outlets are skipped (`BLOCKED`, `BLOCKED_SRC` in config): Reuters, WSJ, FT, Bloomberg, NYT, Economist, WaPo, Nikkei, Haaretz and similar, plus Yahoo/MSN/aggregators.
- An editor review pass drops off-topic or duplicate items through `data/exclude.txt` (URL prefixes or exact headlines) and fixes categories through `data/overrides.json`.

## Sources
- Discovery: Google News RSS search, per country × topic (`pol`, `eco`, `sec`, `top`), with `after:/before:` dates.
- Publisher RSS (these come with summaries): BBC (world, regions, business, UK, politics), Al Jazeera, DW (world, business, Europe, Germany), France 24, NPR, The Guardian per-country feeds,
  SCMP, The Moscow Times, Meduza, The Hindu, The Japan Times, NHK World, Agência Brasil, The Times of Israel, The Kyiv Independent, Iran International, Radio Dabanga, Balkan Insight.
- Context: Wikipedia Portal:Current_events (raw wikitext), used for picking hot spots and the Glance.
- Calendars for Watch lines: federalreserve.gov FOMC calendar, ECB meeting calendar, Bank of Japan MPM schedule.
- Blocked in the 2026-10-26 run: Arab News RSS (403), Sudan Tribune RSS (403), AP's RSS host (no response), Japan Today (403). Reuters is skipped by policy.

## Window
`WB_END` (default: today, CT) and `WB_DAYS` (default **7**, for the weekly routine). The first edition (2026-10-26) used `WB_DAYS=10` (Oct 16-26).

## Pipeline (`scripts/`)
Stage 1: `run.sh [END] [DAYS]` (DAYS defaults to 7) runs these steps in order:
1. `collect.py` writes `run/candidates.json`.
2. `select_items.py` writes `run/shortlist.json`.
3. `figures.py` writes `run/figures.json`.
4. `enrich.py` writes `run/enrich_cache.json`.
5. `build.py ../preview.html --partial` builds a preview: all stored editions plus this week's draft, which is not stored yet.

Review between the stages:
- `dump.py preview.html [YYYYMMDD]` prints the picks.
- Add drops to `data/exclude.txt` and category fixes to `data/overrides.json`.
- Write `data/editorial-<END>.json` (Glance items and Watch lines, each with source links). Update `HOTSPOTS` in `config.py` for the week.

Stage 2: `run.sh finish [END]` runs:
1. `check_links.py`: every editorial link returns 200.
2. `edition.py`: writes or **replaces** `data/editions/<END>.json`.
3. `render_hub.py ../world-brief-hub.html`: the primary deliverable — the HTML Hub-style searchable index of every stored edition. Copied to `dumpster-bundle/world_brief/index.html` when that folder is present.
4. `render.py ../world-brief-<END>.html`: the cumulative newspaper archive from all stored editions (secondary).
5. `render.py ../world-brief-<END>-week.html --week-only`: the phone-friendly this-week-only newspaper file (secondary).
6. Copies the cumulative newspaper file to `preview.html` for editorial dump/review. The hub is what gets published.
7. `verify.py` on the **hub** (`--shots run/hub/`), and on both newspaper files (`--shots run/` and `run/week/`).

`render.py OUT.html [--extra …] [--week-only]` rebuilds HTML from stored editions. `--week-only` keeps only the newest edition (or the `--extra` end when that is newest).

`render_hub.py [OUT.html]` rebuilds the primary deliverable, the Hub-style index (`world-brief-hub.html` by default), from the same stored editions. It does not use `--week-only` or `--extra`; every edition in `data/editions/` is included so search and the country tree cover the full archive. Every item must have a public `http(s)` href (API figure feeds are remapped to the Frankfurter/ECB or central-bank page). The renderer exits non-zero if any item would be written without one.

`verify.py` auto-detects the hub (`data-brief="hub"`). For the hub it checks that the file parses, that every ITEMS entry (and any extra watch sources) has an `http(s)` href, that with JavaScript off the noscript note is shown and no cards render, and that with JavaScript on every card is an `<a target="_blank">` whose click opens the source URL in a new tab, with no console errors.

For newspaper files, `verify.py` runs headless Chrome at 390px (auto-detects week-only via `data-week-only`).
- **JS off:** the file parses with no external resources. The newest edition and Glance open by default. Every week label (cumulative) opens exactly its edition, every country tab opens exactly its pane, and All opens all panes. The search box is hidden and the no-JS note is shown. No horizontal overflow. For editions ending 2026-11-20 or later, core country tabs have at most 20 stories each (a shortfall is allowed if the tab discloses it; items are never padded) and that week's hot-spot tabs have **20 stories in total**; older editions are not failed for still having 20 stories per hot-spot country.
- **JS on:**
  - A rare headline word from a story in the oldest edition finds that story, and clicking the result opens the right edition and tab with the story on screen.
  - A quoted 3-word phrase finds its story, and every result contains the phrase.
  - Two words (AND) appear in every result.
  - The week and country filters work (week filter is a no-op / hidden in week-only).
  - A no-match query shows the no-match message, and Clear empties the box and results.
  - Optional: `--word W --expect ITEM_ID`.

To test multi-edition behaviour without touching real data, point `WB_EDITIONS_DIR` at a temp folder of copied edition JSONs, then run `render.py`.

Requires Python 3.11+ with `requests lxml trafilatura googlenewsdecoder playwright` (the weekly-brief venv has them), and `/usr/bin/google-chrome`.
