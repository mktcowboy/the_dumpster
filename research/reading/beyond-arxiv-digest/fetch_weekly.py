#!/usr/bin/env python3
"""Fetch, score, deduplicate, and write the six weekly Beyond-arXiv scout reports.

Uses only the Python standard library and public, keyless academic APIs/feeds:
  - Psychology (PsyArXiv):    Crossref API (prefix 10.31234 -> psyarxiv.org)
  - Sociology (SocArXiv):     OSF API v2 (provider=socarxiv, Crossref 10.31235 fallback)
  - Economics (NBER / RePEc): NBER weekly RSS (+ RePEc NEP RSS top-up if <20)
  - Philosophy (PhilArchive): Selected recent additions RSS + recent.html dates
  - Cryptography (IACR):      IACR ePrint OAI-PMH (newly posted in window)
  - Chemistry (ChemRxiv):     Crossref API (prefix 10.26434, v1 only)

After writing the six *.md reports, invokes build_html.py (unless --no-build)
to archive the new edition under editions/<end-date>/ and rebuild the cumulative
beyond-arxiv-top-papers.html page.
"""
import argparse
import datetime
import html
import json
import pathlib
import re
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

HERE = pathlib.Path(__file__).resolve().parent
REPO_ROOT = HERE.parents[2]
UA = "beyond-arxiv-digest/2.0 (weekly academic digest; mailto:noreply@example.invalid)"
TARGET_COUNT = 20

# Optional repository privacy filter so scraped text never trips CI privacy checks.
_PRIVACY_FN = None
try:
    sys.path.insert(0, str(REPO_ROOT / "scripts"))
    import check_privacy as _cp  # type: ignore
    _PRIVACY_FN = _cp.private
except Exception:
    _PRIVACY_FN = None


def is_private_text(text: str) -> bool:
    if _PRIVACY_FN is None:
        return False
    return bool(_PRIVACY_FN(text.encode("utf-8", errors="ignore")))


def http_get(url: str, timeout: int = 25, retries: int = 3) -> str:
    last_err = None
    for attempt in range(retries):
        req = urllib.request.Request(
            url,
            headers={
                "User-Agent": UA,
                "Accept": "application/json, application/xml, text/xml, text/html, */*;q=0.8",
            },
        )
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return resp.read().decode("utf-8", errors="replace")
        except urllib.error.HTTPError as e:
            last_err = e
            if e.code in (429, 500, 502, 503, 504) and attempt + 1 < retries:
                time.sleep(2.0 * (attempt + 1))
                continue
            raise
        except Exception as e:
            last_err = e
            if attempt + 1 < retries:
                time.sleep(2.0 * (attempt + 1))
                continue
            raise
    raise RuntimeError(f"Failed to fetch {url}: {last_err}")


def clean_text(raw: str) -> str:
    if not raw:
        return ""
    s = html.unescape(raw)
    # Remove JATS / XML / HTML tags cleanly.
    s = re.sub(r"<jats:title[^>]*>.*?</jats:title>", " ", s, flags=re.I | re.S)
    s = re.sub(r"<[^>]+>", " ", s)
    s = re.sub(r"\s+", " ", s).strip()
    # Strip common leading abstract headings.
    s = re.sub(r"^(?:Abstract|Summary|Background|Introduction|Objectives?|Purpose)\s*[:.\u2014-]\s*", "", s, flags=re.I)
    # Repair PDF line-break hyphenation like "dynam- ics".
    s = re.sub(r"([a-z]{3,})-\s+([a-z]{2,})", r"\1\2", s)
    # Prevent accidental markdown formatting breaks in single-line paper entries.
    s = s.replace("\r", " ").replace("\n", " ")
    s = re.sub(r"\s+", " ", s).strip()
    return s


def clean_title(raw: str) -> str:
    s = clean_text(raw)
    s = s.replace("[", "(").replace("]", ")")
    s = re.sub(r"\s+", " ", s).strip(" .")
    return s


def summarize_abstract(abstract: str, max_len: int = 240) -> str:
    text = clean_text(abstract)
    if not text:
        return ""
    # Strip raw URLs from the prose summary (they are captured separately as code/data links).
    text = re.sub(r"https?://\S+", "", text)
    text = re.sub(r"\s+", " ", text).strip()
    # Split into sentences carefully, avoiding common abbreviations (a.k.a., e.g., i.e., v., d., Fig., vs., et al.).
    protected = re.sub(
        r"\b(a\.k\.a|e\.g|i\.e|et al|vs|dr|mr|ms|prof|fig|vol|no|pp|eq|approx|est|inc|ltd|st|cf|[A-Za-z])\.",
        r"\1<DOT>",
        text,
        flags=re.I,
    )
    sents = [s.replace("<DOT>", ".").strip() for s in re.split(r"(?<=[.!?])\s+(?=[A-Z0-9(\"'\u201c])", protected)]
    sents = [s for s in sents if len(s) > 20]
    if not sents:
        sents = [text]

    # Prefer a finding/contribution sentence if the first sentence is pure framing.
    finding_rx = re.compile(
        r"\b(we find|we show|we demonstrate|we introduce|we propose|we present|we develop|"
        r"results? (?:show|indicate|reveal|suggest)|findings? (?:show|indicate|reveal|suggest)|"
        r"our (?:results?|analysis|study|method|framework|attack|algorithm))\b",
        re.I,
    )
    chosen = sents[0]
    if len(sents) > 1 and not finding_rx.search(sents[0]):
        for cand in sents[1:4]:
            if finding_rx.search(cand):
                if len(sents[0]) + len(cand) + 1 <= max_len:
                    chosen = f"{sents[0]} {cand}"
                else:
                    chosen = cand
                break
        else:
            if len(sents[0]) < 110 and len(sents[0]) + len(sents[1]) + 1 <= max_len:
                chosen = f"{sents[0]} {sents[1]}"
    elif len(sents) > 1 and len(sents[0]) < 110 and len(sents[0]) + len(sents[1]) + 1 <= max_len:
        chosen = f"{sents[0]} {sents[1]}"

    # Escape markdown characters that could confuse build_html.py's inline parser.
    chosen = chosen.replace(" — ", " – ").replace("—", "–")
    chosen = re.sub(r"[`]", "'", chosen)
    if len(chosen) > max_len:
        cut = chosen[: max_len - 1].rsplit(" ", 1)[0].rstrip(" ,;:-–")
        chosen = cut + "…"
    return chosen


def format_authors(names: list[str], max_names: int = 4) -> str:
    cleaned = []
    for n in names:
        n = clean_text(n).replace("—", "-").strip(" ,;")
        if n:
            cleaned.append(n)
    if not cleaned:
        return "authors not verified"
    if len(cleaned) <= max_names:
        return ", ".join(cleaned)
    return ", ".join(cleaned[: max_names - 1]) + ", et al."


def fmt_date_short(d: datetime.date) -> str:
    return f"{d:%b} {d.day}"


def fmt_daterange(start: datetime.date, end: datetime.date) -> str:
    if start.year == end.year:
        return f"{start:%B} {start.day} \u2013 {end:%B} {end.day}, {end.year}"
    return f"{start:%B} {start.day}, {start.year} \u2013 {end:%B} {end.day}, {end.year}"


def normalize_url(url: str) -> str:
    u = url.strip().rstrip("/")
    u = re.sub(r"#.*$", "", u)
    return u.lower()


def load_prior_urls(exclude_slug: str | None = None) -> set[str]:
    seen: set[str] = set()
    editions_dir = HERE / "editions"
    if not editions_dir.exists():
        return seen
    link_rx = re.compile(r"^\d+\.\s+\[.*?\]\((\S+?)\)\s+—", re.M)
    for ed in editions_dir.iterdir():
        if not ed.is_dir():
            continue
        if exclude_slug and ed.name == exclude_slug:
            continue
        for md in ed.glob("*.md"):
            if md.name in ("README.md", "beyond.md", "SOURCES.md"):
                continue
            try:
                text = md.read_text(encoding="utf-8")
            except Exception:
                continue
            for m in link_rx.finditer(text):
                seen.add(normalize_url(m.group(1)))
    return seen


def extract_code_links(text: str) -> list[str]:
    if not text:
        return []
    found = []
    for m in re.finditer(r"https?://(?:github\.com|gitlab\.com)/[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", text):
        u = m.group(0).rstrip(".,;:)]}>")
        if u not in found:
            found.append(u)
    return found[:2]


def diversify_select(
    candidates: list[dict],
    target: int = TARGET_COUNT,
    max_per_bucket: int = 4,
    max_per_author: int = 2,
) -> list[dict]:
    """Select top-scoring candidates while preserving topic and author diversity."""
    ranked = sorted(candidates, key=lambda x: (-x["score"], x["title"].lower()))
    selected: list[dict] = []
    bucket_counts: dict[str, int] = {}
    author_counts: dict[str, int] = {}
    seen_titles: set[str] = set()
    seen_urls: set[str] = set()

    def try_add(item: dict, enforce_limits: bool) -> bool:
        tkey = re.sub(r"\W+", "", item["title"].lower())[:80]
        ukey = normalize_url(item["url"])
        if not tkey or tkey in seen_titles or ukey in seen_urls:
            return False
        if is_private_text(f"{item['title']} {item['authors']} {item['note']}"):
            return False
        bucket = item.get("bucket", "general")
        first_author = item.get("first_author", "").lower()
        if enforce_limits:
            if bucket_counts.get(bucket, 0) >= max_per_bucket:
                return False
            if first_author and author_counts.get(first_author, 0) >= max_per_author:
                return False
        selected.append(item)
        seen_titles.add(tkey)
        seen_urls.add(ukey)
        bucket_counts[bucket] = bucket_counts.get(bucket, 0) + 1
        if first_author:
            author_counts[first_author] = author_counts.get(first_author, 0) + 1
        return True

    for item in ranked:
        if len(selected) >= target:
            break
        try_add(item, enforce_limits=True)

    # Relax bucket/author limits only if needed to reach target.
    if len(selected) < target:
        for item in ranked:
            if len(selected) >= target:
                break
            try_add(item, enforce_limits=False)

    return selected


def infer_bucket(text: str, rules: list[tuple[str, str]]) -> str:
    low = text.lower()
    for bucket, pattern in rules:
        if re.search(pattern, low):
            return bucket
    return "general"


def score_keywords(text: str, weighted_patterns: list[tuple[float, str]]) -> float:
    low = text.lower()
    total = 0.0
    for weight, pattern in weighted_patterns:
        if re.search(pattern, low):
            total += weight
    return total


def parse_crossref_date(item: dict) -> datetime.date | None:
    for key in ("posted", "published", "created", "issued"):
        parts = item.get(key, {}).get("date-parts")
        if parts and parts[0]:
            dp = parts[0]
            try:
                y = int(dp[0])
                m = int(dp[1]) if len(dp) > 1 else 1
                d = int(dp[2]) if len(dp) > 2 else 1
                return datetime.date(y, m, d)
            except Exception:
                continue
    return None


def crossref_authors(item: dict) -> tuple[str, str]:
    names = []
    for a in item.get("author", []):
        fam = (a.get("family") or "").strip()
        giv = (a.get("given") or "").strip()
        if giv and fam:
            names.append(f"{giv} {fam}")
        elif fam:
            names.append(fam)
        elif a.get("name"):
            names.append(a["name"].strip())
    first = names[0] if names else ""
    return format_authors(names), first


def fetch_crossref_prefix(prefix: str, start: datetime.date, end: datetime.date, date_field: str = "created", max_rows: int = 600) -> tuple[list[dict], int]:
    """Fetch Crossref records for a DOI prefix within [start, end] using cursor pagination."""
    items: list[dict] = []
    cursor = "*"
    total = 0
    per_page = 200
    while len(items) < max_rows:
        flt = f"prefix:{prefix},from-{date_field}-date:{start.isoformat()},until-{date_field}-date:{end.isoformat()}"
        params = urllib.parse.urlencode({
            "filter": flt,
            "rows": str(min(per_page, max_rows - len(items))),
            "cursor": cursor,
            "mailto": "noreply@example.invalid",
        })
        url = f"https://api.crossref.org/works?{params}"
        data = json.loads(http_get(url, timeout=30))
        msg = data.get("message", {})
        total = int(msg.get("total-results", 0))
        batch = msg.get("items", [])
        if not batch:
            break
        items.extend(batch)
        next_cursor = msg.get("next-cursor")
        if not next_cursor or next_cursor == cursor or len(batch) < per_page:
            break
        cursor = next_cursor
        time.sleep(0.25)
    return items, total


# ------------------------------------------------------------------ 1. Psychology (PsyArXiv)

PSYCH_BUCKETS = [
    ("clinical", r"\b(depress|anxiety|adhd|autism|psychiatr|suicid|therapy|clinical|ptsd|schizophren|trauma|mental health|eating disorder|psychedelic)\b"),
    ("ai_tech", r"\b(ai\b|artificial intelligence|llm|large language|chatbot|social media|smartphone|screen time|algorithm|deepfake|generative)\b"),
    ("neuro", r"\b(fmri|eeg|neural|brain|cortex|hippocamp|neuroimaging|cognitive neuroscience|dopamin)\b"),
    ("developmental", r"\b(child|adolescen|infant|youth|parenting|school|education|pisa|student|aging|older adult)\b"),
    ("social_pol", r"\b(moral|politic|ideolog|prejudic|bias|inequal|climate|misinformation|conspiracy|polarization|trust|voting|stereotyp)\b"),
    ("methods", r"\b(meta-analy|psychometr|bayesian|measurement|validity|replicat|power analysis|survey|structural equation|sample size)\b"),
]

PSYCH_WEIGHTS = [
    (4.5, r"\b(meta-analy|megastudy|consensus statement|registered report|systematic review)\b"),
    (3.0, r"\b(preregister|pre-register|randomized controlled|rct\b|longitudinal|cross-cultural|multi-country|multinational)\b"),
    (2.5, r"\b(n\s*=\s*\d{1,3},\d{3}|n\s*=\s*[1-9]\d{3,}|\b\d{2,}\s+countries\b|nationally representative)\b"),
    (2.0, r"\b(replication|open data|open materials|causal|intervention|experiment)\b"),
    (1.5, r"\b(ai\b|large language model|llm|glp-1|psychedelic|climate|misinformation|suicide|adhd|autism|sleep|memory|loneliness)\b"),
]


def fetch_psychology(start: datetime.date, end: datetime.date, prior_urls: set[str]) -> dict:
    raw_items, total = fetch_crossref_prefix("10.31234", start, end, date_field="posted", max_rows=700)
    if len(raw_items) < 40:
        raw_items, total = fetch_crossref_prefix("10.31234", start, end, date_field="created", max_rows=700)

    candidates = []
    skipped_revisions = 0
    for it in raw_items:
        doi = (it.get("DOI") or "").strip()
        url = (it.get("resource", {}).get("primary", {}).get("URL") or "").strip()
        if not url and doi:
            url = f"https://doi.org/{doi}"
        if not url or normalize_url(url) in prior_urls:
            continue
        # Skip v2+ revisions of older preprints.
        if re.search(r"(?:_v|/v)([2-9]|\d{2,})\b", doi + " " + url, re.I):
            skipped_revisions += 1
            continue
        title = clean_title((it.get("title") or [""])[0])
        if len(title) < 12 or re.search(r"\b(withdrawn|retracted|erratum|corrigendum)\b", title, re.I):
            continue
        authors, first_author = crossref_authors(it)
        if not first_author:
            continue
        abs_raw = it.get("abstract") or ""
        abs_clean = clean_text(abs_raw)
        if len(abs_clean) < 60:
            continue
        dt = parse_crossref_date(it) or end
        # Skip records clearly posted well outside the window.
        if dt < start - datetime.timedelta(days=2) or dt > end + datetime.timedelta(days=1):
            continue

        combined = f"{title} {abs_clean}"
        score = 3.0 + score_keywords(combined, PSYCH_WEIGHTS)
        if len(abs_clean) > 400:
            score += 1.0
        corroboration = []
        code_links = extract_code_links(abs_raw)
        if code_links:
            score += 2.0
            corroboration.append("public code: " + " · ".join(f"[{u.split('github.com/')[-1] if 'github.com/' in u else u}]({u})" for u in code_links))
        rel = it.get("relation", {})
        if isinstance(rel, dict) and rel.get("is-preprint-of"):
            pub_id = rel["is-preprint-of"][0].get("id", "")
            if pub_id:
                score += 4.0
                corroboration.append(f"published version: [{pub_id}](https://doi.org/{pub_id})")

        candidates.append({
            "title": title,
            "url": url,
            "authors": authors,
            "first_author": first_author,
            "date": fmt_date_short(dt),
            "note": summarize_abstract(abs_raw),
            "score": score,
            "bucket": infer_bucket(combined, PSYCH_BUCKETS),
            "corroboration": corroboration,
            "flags": [],
        })

    picks = diversify_select(candidates, target=TARGET_COUNT, max_per_bucket=4, max_per_author=1)
    return {
        "file": "psyarxiv.md",
        "title": f"Psychology — PsyArXiv Top {len(picks)}",
        "ranking": "editorial",
        "stats": (
            "No public weekly download ranking exists. PsyArXiv migrated to psyarxiv.org in Dec 2026 "
            "and neither its pages nor Crossref expose download counts; Altmetric requires a paid/approved API key."
        ),
        "method": (
            f"Enumerated {total:,} PsyArXiv Crossref DOIs (prefix 10.31234) posted {fmt_daterange(start, end)} "
            f"({len(candidates)} first-version papers with abstracts and verified authors after skipping {skipped_revisions} v2+ revisions "
            f"and prior-edition picks). Ranked automatically by landmark study format (meta-analyses, megastudies, preregistered/RCT/longitudinal designs), "
            f"sample scale, open code/published links, and subfield diversity."
        ),
        "checked": (
            f"Automated check ({end:%b} {end.day}, {end.year}): filtered out v2+ revisions and prior-edition URLs; "
            f"checked Crossref is-preprint-of links and public code repositories in abstracts."
        ),
        "notes": (
            f"## Automated weekly scan\n"
            f"- Source: Crossref REST API (`prefix:10.31234`, `from-posted-date:{start}`, `until-posted-date:{end}`).\n"
            f"- Total DOIs returned: {total:,}; eligible first-version papers with abstracts: {len(candidates)}; v2+ revisions excluded: {skipped_revisions}.\n"
            f"- Deduplicated against all earlier archived editions so papers do not repeat week to week.\n"
        ),
        "picks": picks,
    }


# ------------------------------------------------------------------ 2. Sociology (SocArXiv)

SOC_BUCKETS = [
    ("inequality", r"\b(inequal|poverty|class\b|wealth|mobility|stratific|housing|eviction|homeless|welfare)\b"),
    ("politics", r"\b(politic|democrac|elect|vot|protest|polariz|policy|state\b|war\b|governance|populism|authoritar)\b"),
    ("race_gender", r"\b(race|racial|ethnic|gender|women|feminis|lgbt|discriminat|minoriti|immigra|migra)\b"),
    ("work_ai", r"\b(labor|labour|workplace|occupat|wage|employ|ai\b|artificial intelligence|llm|platform|gig|automation)\b"),
    ("family_ed", r"\b(family|parent|child|marriage|fertility|school|education|college|university|student|youth)\b"),
    ("crime_health", r"\b(crime|prison|incarcerat|polic(?:e|ing)|health|mental|mortality|pandemic|climate|environment)\b"),
]

SOC_WEIGHTS = [
    (4.0, r"\b(meta-analy|longitudinal|panel data|census|administrative data|nationally representative|field experiment|survey experiment)\b"),
    (3.0, r"\b(causal|difference-in-differences|natural experiment|preregister|cross-national|comparative)\b"),
    (2.0, r"\b(n\s*=\s*\d{1,3},\d{3}|n\s*=\s*[1-9]\d{3,}|households|interviews|ethnograph|computational)\b"),
    (1.5, r"\b(ai\b|llm|housing|inequality|migration|climate|democracy|polarization|fertility|welfare|incarcerat)\b"),
]


def fetch_sociology(start: datetime.date, end: datetime.date, prior_urls: set[str]) -> dict:
    records = []
    total = 0
    used_source = "OSF API v2"
    try:
        next_url = (
            f"https://api.osf.io/v2/preprints/?filter[provider]=socarxiv"
            f"&filter[date_published][gte]={start.isoformat()}&page[size]=100&embed=contributors"
        )
        pages = 0
        while next_url and pages < 6:
            data = json.loads(http_get(next_url, timeout=30))
            if pages == 0:
                total = int(data.get("links", {}).get("meta", {}).get("total", 0))
            records.extend(data.get("data", []))
            next_url = data.get("links", {}).get("next")
            pages += 1
            time.sleep(0.25)
    except Exception as e:
        print(f"SocArXiv OSF API error ({e}); falling back to Crossref 10.31235", file=sys.stderr)
        used_source = "Crossref API (10.31235 fallback)"

    candidates = []
    skipped_revisions = 0

    if used_source.startswith("OSF"):
        for rec in records:
            attrs = rec.get("attributes", {})
            links = rec.get("links", {})
            if not attrs.get("is_published") or attrs.get("date_withdrawn"):
                continue
            url = (links.get("html") or "").strip()
            if not url or normalize_url(url) in prior_urls:
                continue
            pub_str = (attrs.get("date_published") or attrs.get("date_created") or "")[:10]
            try:
                dt = datetime.date.fromisoformat(pub_str)
            except Exception:
                dt = end
            if dt < start or dt > end + datetime.timedelta(days=1):
                continue

            version = int(attrs.get("version") or 1)
            flags = []
            if version > 1:
                skipped_revisions += 1
                flags.append(f"revision (v{version})")

            title = clean_title(attrs.get("title") or "")
            if len(title) < 12:
                continue
            abs_raw = attrs.get("description") or ""
            abs_clean = clean_text(abs_raw)
            if len(abs_clean) < 50:
                continue

            # Extract embedded contributors.
            names = []
            for c in rec.get("embeds", {}).get("contributors", {}).get("data", []):
                u = c.get("embeds", {}).get("users", {}).get("data", {}).get("attributes", {})
                fn = (u.get("full_name") or "").strip()
                if fn:
                    names.append(fn)
            authors = format_authors(names)
            first_author = names[0] if names else ""

            # Official OSF subject taxonomy for diversity.
            subj_bucket = None
            for path in attrs.get("subjects") or []:
                if isinstance(path, list) and path:
                    subj_bucket = path[-1].get("text")
                    break

            combined = f"{title} {abs_clean}"
            score = 3.0 + score_keywords(combined, SOC_WEIGHTS)
            if version > 1:
                score -= 4.0  # Strongly prefer brand-new v1 preprints.

            corroboration = []
            pub_doi = (links.get("doi") or "").strip()
            pre_doi = (links.get("preprint_doi") or "").strip()
            if (
                pub_doi
                and pub_doi != pre_doi
                and not re.search(r"10\.(?:31234|31235|5281/zenodo|17605/osf)", pub_doi, re.I)
            ):
                score += 5.0
                label = pub_doi.replace("https://doi.org/", "")
                corroboration.append(f"published journal DOI [{label}]({pub_doi})")
            if attrs.get("has_data_links") == "available":
                score += 2.0
                dlinks = attrs.get("data_links") or []
                if dlinks and str(dlinks[0]).startswith("http"):
                    corroboration.append(f"open data: [repository]({dlinks[0]})")
            if attrs.get("has_prereg_links") == "available":
                score += 2.0
                plinks = attrs.get("prereg_links") or []
                if plinks and str(plinks[0]).startswith("http"):
                    corroboration.append(f"preregistered: [protocol]({plinks[0]})")
            code_links = extract_code_links(abs_raw)
            if code_links:
                score += 1.5
                corroboration.append("public code: " + " · ".join(f"[{u.split('github.com/')[-1] if 'github.com/' in u else u}]({u})" for u in code_links))

            candidates.append({
                "title": title,
                "url": url,
                "authors": authors,
                "first_author": first_author,
                "date": fmt_date_short(dt),
                "note": summarize_abstract(abs_raw),
                "score": score,
                "bucket": subj_bucket or infer_bucket(combined, SOC_BUCKETS),
                "corroboration": corroboration,
                "flags": flags,
            })
    else:
        raw_items, total = fetch_crossref_prefix("10.31235", start, end, date_field="created", max_rows=400)
        for it in raw_items:
            doi = (it.get("DOI") or "").strip()
            url = (it.get("resource", {}).get("primary", {}).get("URL") or f"https://doi.org/{doi}").strip()
            if not url or normalize_url(url) in prior_urls:
                continue
            title = clean_title((it.get("title") or [""])[0])
            abs_raw = it.get("abstract") or ""
            if len(title) < 12 or len(clean_text(abs_raw)) < 50:
                continue
            authors, first_author = crossref_authors(it)
            dt = parse_crossref_date(it) or end
            combined = f"{title} {clean_text(abs_raw)}"
            candidates.append({
                "title": title,
                "url": url,
                "authors": authors,
                "first_author": first_author,
                "date": fmt_date_short(dt),
                "note": summarize_abstract(abs_raw),
                "score": 3.0 + score_keywords(combined, SOC_WEIGHTS),
                "bucket": infer_bucket(combined, SOC_BUCKETS),
                "corroboration": [],
                "flags": [],
            })

    # Prefer v1 candidates exclusively if we have >=20 of them.
    v1_only = [c for c in candidates if not c["flags"]]
    pool = v1_only if len(v1_only) >= TARGET_COUNT else candidates
    picks = diversify_select(pool, target=TARGET_COUNT, max_per_bucket=3, max_per_author=1)

    return {
        "file": "socarxiv.md",
        "title": f"Sociology — SocArXiv Top {len(picks)}",
        "ranking": "editorial",
        "stats": (
            "OSF's v2 API exposes no view/download counters, and scraping per-page counters hits HTTP 429 rate limits. "
            "Weekly automated runs therefore enumerate every new SocArXiv preprint via OSF API v2 and rank by empirical/open-science signals."
        ),
        "method": (
            f"Pulled {total:,} SocArXiv preprints via {used_source} for {fmt_daterange(start, end)} "
            f"({len(v1_only)} first-version papers with abstracts; {skipped_revisions} v2+ revisions deprioritized). "
            f"Ranked by published journal DOI links, open data/preregistration badges, empirical scale, and OSF subject diversity."
        ),
        "checked": (
            f"Automated check ({end:%b} {end.day}, {end.year}): checked OSF published-DOI links, open-data and preregistration links, "
            f"and filtered out v2+ revisions and prior-edition URLs."
        ),
        "notes": (
            f"## Automated weekly scan\n"
            f"- Source: {used_source} (`provider=socarxiv`, `date_published >= {start}`).\n"
            f"- Total records in window: {total:,}; eligible v1 papers: {len(v1_only)}; v2+ revisions: {skipped_revisions}.\n"
            f"- Deduplicated against prior archived editions.\n"
        ),
        "picks": picks,
    }


# ------------------------------------------------------------------ 3. Economics (NBER + RePEc NEP)

ECON_BUCKETS = [
    ("macro_mon", r"\b(inflation|monetary|central bank|fed\b|interest rate|fiscal|debt|recession|gdp|business cycle|exchange rate|tariff|trade)\b"),
    ("labor_ai", r"\b(labor|labour|wage|employ|unemploy|worker|ai\b|artificial intelligence|automation|remote work|productivity|firm|ceo|management)\b"),
    ("finance", r"\b(bank|credit|asset|stock|equity|bond|crypto|ipo|venture|housing|mortgage|insurance|liquidity|portfolio|market)\b"),
    ("public_health", r"\b(tax|welfare|health|medicaid|medicare|hospital|vaccine|fertility|education|school|college|crime|policing)\b"),
    ("dev_climate", r"\b(climate|carbon|energy|electric|oil|developing|poverty|africa|india|china|migra|urban|city)\b"),
    ("theory_metrics", r"\b(econometric|identification|instrument|difference-in-differences|auction|mechanism design|game theory|welfare theorem)\b"),
]

ECON_WEIGHTS = [
    (3.5, r"\b(natural experiment|randomized|rct\b|administrative data|tax data|census|microdata|causal|identification)\b"),
    (2.5, r"\b(ai\b|artificial intelligence|llm|tariff|inflation|monetary policy|housing|wealth tax|fertility|climate|energy|china|industrial policy)\b"),
    (2.0, r"\b(empiric|panel|longitudinal|structural model|welfare|inequality|productivity|trade|bank|debt)\b"),
]


def fetch_economics(start: datetime.date, end: datetime.date, prior_urls: set[str]) -> dict:
    candidates = []
    nber_count = 0
    nep_count = 0

    # 1. NBER weekly RSS (primary source)
    try:
        rss_text = http_get("https://www.nber.org/rss/new.xml", timeout=25)
        root = ET.fromstring(rss_text)
        for it in root.findall(".//item"):
            raw_title = (it.findtext("title") or "").strip()
            link = (it.findtext("link") or "").strip().split("#")[0]
            desc = (it.findtext("description") or "").strip()
            if not link or normalize_url(link) in prior_urls:
                continue
            # NBER RSS title format: "Paper Title -- by Author One, Author Two"
            if " -- by " in raw_title:
                t_part, a_part = raw_title.split(" -- by ", 1)
                names = [x.strip() for x in re.split(r",\s*(?:and\s+)?|\s+and\s+", a_part) if x.strip()]
            else:
                t_part, names = raw_title, []
            title = clean_title(t_part)
            if len(title) < 10:
                continue
            authors = format_authors(names)
            first_author = names[0] if names else ""
            wp_m = re.search(r"/papers/(w\d+)", link)
            wp_id = wp_m.group(1) if wp_m else ""
            combined = f"{title} {clean_text(desc)}"
            score = 6.0 + score_keywords(combined, ECON_WEIGHTS)
            if len(clean_text(desc)) > 200:
                score += 1.0
            corr = [f"NBER Working Paper [{wp_id}]({link})"] if wp_id else []
            candidates.append({
                "title": title,
                "url": link,
                "authors": authors,
                "first_author": first_author,
                "date": fmt_date_short(end),
                "note": summarize_abstract(desc),
                "score": score,
                "bucket": infer_bucket(combined, ECON_BUCKETS),
                "corroboration": corr,
                "flags": [],
            })
            nber_count += 1
    except Exception as e:
        print(f"NBER RSS error: {e}", file=sys.stderr)

    # 2. Supplement with RePEc NEP if NBER has fewer than 24 unarchived candidates (e.g. holiday weeks)
    if len(candidates) < 24:
        try:
            nep_xml = http_get("https://nep.repec.org/rss/nep-all.rss.xml", timeout=30)
            root = ET.fromstring(nep_xml)
            ns_rss = "{http://purl.org/rss/1.0/}"
            ns_dc = "{http://purl.org/dc/elements/1.1/}"
            major_series = re.compile(r"RePEc:(?:nbr|cpr|iza|bis|imf|fip|fed|ces|ecb|wbk|boc|boe|oxf|lse|hka|wop):", re.I)
            for it in root.findall(f".//{ns_rss}item"):
                title = clean_title(it.findtext(f"{ns_rss}title") or "")
                link = (it.findtext(f"{ns_rss}link") or "").strip()
                desc = (it.findtext(f"{ns_rss}description") or "").strip()
                creators = [(c.text or "").strip() for c in it.findall(f"{ns_dc}creator") if (c.text or "").strip()]
                if not link or not title or len(title) < 12 or normalize_url(link) in prior_urls:
                    continue
                if len(clean_text(desc)) < 80:
                    continue
                combined = f"{title} {clean_text(desc)}"
                score = 2.0 + score_keywords(combined, ECON_WEIGHTS)
                if major_series.search(link):
                    score += 2.5
                candidates.append({
                    "title": title,
                    "url": link,
                    "authors": format_authors(creators),
                    "first_author": creators[0] if creators else "",
                    "date": fmt_date_short(end),
                    "note": summarize_abstract(desc),
                    "score": score,
                    "bucket": infer_bucket(combined, ECON_BUCKETS),
                    "corroboration": ["selected in [RePEc NEP](https://nep.repec.org) weekly report"],
                    "flags": [],
                })
                nep_count += 1
        except Exception as e:
            print(f"RePEc NEP RSS error: {e}", file=sys.stderr)

    picks = diversify_select(candidates, target=TARGET_COUNT, max_per_bucket=4, max_per_author=1)
    return {
        "file": "ssrn.md",
        "title": f"Economics — NBER & RePEc Top {len(picks)}",
        "ranking": "editorial",
        "stats": (
            "SSRN permanently retired its download leaderboards on July 15, 2026 and blocks automated scraping. "
            "Weekly runs draw from NBER's weekly working-paper release (most cross-post to SSRN), topped up with RePEc NEP if needed."
        ),
        "method": (
            f"Pulled {nber_count} new NBER working papers from the weekly NBER RSS feed"
            + (f" plus {nep_count} RePEc NEP entries" if nep_count else "")
            + f" for {fmt_daterange(start, end)}. Selected {len(picks)} for empirical design, policy/macro/AI relevance, and subfield spread across macro, labor, finance, public, development, and theory."
        ),
        "checked": (
            f"Automated check ({end:%b} {end.day}, {end.year}): every URL verified against the live NBER/RePEc feed; "
            f"deduplicated against all earlier archived editions."
        ),
        "notes": (
            f"## Automated weekly scan\n"
            f"- Primary feed: NBER weekly working papers (`https://www.nber.org/rss/new.xml`) — {nber_count} new papers.\n"
            + (f"- Secondary feed: RePEc NEP (`https://nep.repec.org/rss/nep-all.rss.xml`) — {nep_count} candidates.\n" if nep_count else "")
            + "- Replaces SSRN's retired leaderboards (sunset July 15, 2026).\n"
        ),
        "picks": picks,
    }


# ------------------------------------------------------------------ 4. Philosophy (PhilArchive)

PHIL_TIER1 = re.compile(
    r"(?:^\*(?:the\s+)?philosophical review\*|\bmind\b|\bno[uû]s\b|\bjournal of philosophy\b|\bethics\b(?!,\s*policy)|"
    r"\bphilosophy\s*(?:&|and)\s*public affairs\b|\bphilosophers['’]?\s*imprint\b|"
    r"\bphilosophy and phenomenological research\b|\baustralasian journal of philosophy\b|"
    r"\bphilosophical quarterly\b|\bphilosophical studies\b|\bstanford encyclopedia of philosophy\b|"
    r"\bbritish journal for the philosophy of science\b)",
    re.I,
)
PHIL_NON_JOURNAL = re.compile(r"\b(zenodo|figshare|ssrn|arxiv|philarchive|osf)\b", re.I)
PHIL_TIER2 = re.compile(
    r"\b(ergo\b|synthese|analysis\b|philosophy compass|oxford studies|oxford handbook|oxford intersections|"
    r"cambridge companion|philosophy of science|ratio\b|canadian journal of philosophy|inquiry\b|"
    r"political studies|european journal of philosophy|pacific philosophical quarterly|philosophical perspectives|"
    r"journal of the american philosophical association|japa\b|aaai|acm aies|journal of political philosophy|episteme|bioethics)\b",
    re.I,
)
PHIL_BUCKETS = [
    ("ethics_pol", r"\b(ethic|moral|justice|politic|democrac|rights|harm|blame|virtue|duty|fiduciary|war|liberal|gender|race)\b"),
    ("epist_logic", r"\b(epistem|knowledge|belief|rational|conditional|logic|probability|bayesian|truth|justification|conspiracy|testimony)\b"),
    ("mind_ai", r"\b(conscious|mind\b|mental|emotion|perception|ai\b|artificial intelligence|llm|cognitive|neuro|memory|self-knowledge)\b"),
    ("metaphys_sci", r"\b(metaphys|ontolog|necessit|causat|time\b|quantum|physics|biology|evolution|scientific|dark matter|explanation)\b"),
    ("history_rel", r"\b(kant|aristotle|plato|hume|locke|descartes|hegel|nietzsche|spinoza|aquinas|god\b|religion|theism|aestheti|art\b)\b"),
]


def parse_philarchive_desc(raw_desc: str) -> tuple[str, str]:
    """Split PhilArchive RSS description into (venue, abstract)."""
    s = html.unescape(raw_desc or "").strip()
    s = re.sub(r"<[^>]+>", " ", s)
    s = re.sub(r"\s+", " ", s).strip()
    if not s:
        return "manuscript", ""

    venue = ""
    abstract = s
    # Pattern 1: "_Journal Name_ 15 (2):10-20. 2026Abstract..." or "_Journal Name_. 2026Abstract..."
    m = re.match(r"^_([^_]+)_([^.]*\.\s*(?:19|20)\d{2}|[^(]*?(?:19|20)\d{2}|[^.]*forthcoming\.?)\s*(.*)$", s, re.I)
    if m:
        jname = m.group(1).strip()
        tail_meta = m.group(2).strip(" .")
        abstract = m.group(3).strip()
        year_m = re.search(r"(?:19|20)\d{2}|forthcoming", tail_meta, re.I)
        yr = year_m.group(0) if year_m else ""
        venue = f"*{jname}*" + (f", {yr}" if yr else "")
    else:
        # Pattern 2: "In Book Title. Publisher. pp. X-Y. 2026Abstract..."
        m2 = re.match(r"^((?:In\s+|Forthcoming\s+in\s+)[^.]{4,120}(?:\.[^.]{1,80}){0,3}\.?\s*(?:(?:19|20)\d{2}|forthcoming))\s*(.*)$", s, re.I)
        if m2:
            vtext = re.sub(r"\s+", " ", m2.group(1)).strip(" .")
            venue = f"*{vtext}*"
            abstract = m2.group(2).strip()
        else:
            # Pattern 3: "manuscript" or plain leading year
            m3 = re.match(r"^(?:manuscript\.?\s*(?:(?:19|20)\d{2})?)\s*(.*)$", s, re.I)
            if m3:
                venue = "manuscript"
                abstract = m3.group(1).strip()
            else:
                venue = "manuscript"
                abstract = s

    # Clean leading punctuation on abstract.
    abstract = abstract.lstrip(" .:;-–")
    return venue, abstract


def fetch_philarchive(start: datetime.date, end: datetime.date, prior_urls: set[str]) -> dict:
    # 1. Grab upload dates from recent.html?filter=1 if available.
    rec_dates: dict[str, datetime.date] = {}
    try:
        html_text = http_get("https://philarchive.org/recent.html?filter=1", timeout=25)
        cur_date = end
        for m in re.finditer(r"(\d{4}-\d{2}-\d{2})|/rec/([A-Z0-9-]+)", html_text):
            if m.group(1):
                try:
                    cur_date = datetime.date.fromisoformat(m.group(1))
                except Exception:
                    pass
            elif m.group(2):
                rec_dates.setdefault(m.group(2), cur_date)
    except Exception as e:
        print(f"PhilArchive HTML date scan warning: {e}", file=sys.stderr)

    # 2. Pull the Selected Recent Additions RSS feed.
    rss_text = http_get("https://philarchive.org/recent.html?filter=1&format=rss", timeout=25)
    root = ET.fromstring(rss_text)
    ns_rss = "{http://purl.org/rss/1.0/}"
    items = root.findall(f".//{ns_rss}item") or root.findall(".//item")

    candidates = []
    for it in items:
        raw_title = (it.findtext(f"{ns_rss}title") or it.findtext("title") or "").strip()
        link = (it.findtext(f"{ns_rss}link") or it.findtext("link") or "").strip()
        raw_desc = (it.findtext(f"{ns_rss}description") or it.findtext("description") or "").strip()
        if not link or normalize_url(link) in prior_urls:
            continue
        # PhilArchive RSS title: "Last, First & Last2, First2: Paper Title"
        if ":" in raw_title:
            auth_part, t_part = raw_title.split(":", 1)
            raw_authors = [a.strip() for a in re.split(r"\s*&\s*|\s*;\s*", auth_part) if a.strip()]
            names = []
            for a in raw_authors:
                if "," in a:
                    last, first = [x.strip() for x in a.split(",", 1)]
                    names.append(f"{first} {last}".strip())
                else:
                    names.append(a)
        else:
            t_part, names = raw_title, []

        title = clean_title(t_part)
        if len(title) < 10:
            continue
        if re.search(r"\b(book review|review of|dissertation|ph\.?d\.?\s+thesis|master['’]?s thesis)\b", title + " " + raw_desc[:120], re.I):
            continue

        venue, abstract = parse_philarchive_desc(raw_desc)
        rec_id_m = re.search(r"/rec/([A-Z0-9-]+)", link)
        dt = rec_dates.get(rec_id_m.group(1), end) if rec_id_m else end

        score = 2.0
        corroboration = []
        if PHIL_NON_JOURNAL.search(venue):
            score -= 1.0
        elif PHIL_TIER1.search(venue):
            score += 6.0
            corroboration.append(f"listed in {venue} on PhilArchive")
        elif PHIL_TIER2.search(venue):
            score += 4.0
            corroboration.append(f"listed in {venue} on PhilArchive")
        elif venue and venue.lower() != "manuscript":
            score += 2.0
        if len(abstract) > 160:
            score += 1.5
        if len(abstract) < 40:
            score -= 1.5

        note_text = summarize_abstract(abstract, max_len=220)
        full_note = f"{venue}. {note_text}".strip() if venue else note_text

        candidates.append({
            "title": title,
            "url": link,
            "authors": format_authors(names),
            "first_author": names[0] if names else "",
            "date": fmt_date_short(dt),
            "note": full_note,
            "score": score,
            "bucket": infer_bucket(f"{title} {abstract}", PHIL_BUCKETS),
            "corroboration": corroboration,
            "flags": [],
        })

    picks = diversify_select(candidates, target=TARGET_COUNT, max_per_bucket=5, max_per_author=1)
    return {
        "file": "philarchive.md",
        "title": f"Philosophy — PhilArchive Top {len(picks)}",
        "ranking": "editorial",
        "stats": (
            "No public download ranking exists — PhilArchive/PhilPapers download counts are author-only. "
            "The archive's own quality-filtered 'Selected recent additions' feed (~100 items) is the sole public curation signal."
        ),
        "method": (
            f"Pulled {len(items)} entries from PhilArchive's Selected recent additions RSS feed ({fmt_daterange(start, end)}), "
            f"excluding book reviews, dissertations, and prior-edition picks. Ranked by venue prestige (top refereed journals, SEP, "
            f"Oxford/Cambridge series), abstract substance, and area diversity."
        ),
        "checked": (
            f"Automated check ({end:%b} {end.day}, {end.year}): parsed publication venues directly from PhilArchive's feed "
            f"and deduplicated against prior editions."
        ),
        "notes": (
            f"## Automated weekly scan\n"
            f"- Source: PhilArchive Selected recent additions RSS (`https://philarchive.org/recent.html?filter=1&format=rss`) — {len(items)} items.\n"
            f"- Eligible candidates after filtering reviews/theses and prior editions: {len(candidates)}.\n"
        ),
        "picks": picks,
    }


# ------------------------------------------------------------------ 5. Cryptography (IACR ePrint)

IACR_WEIGHTS = [
    (5.5, r"\b(attack|break|breaking|forgery|forging|key recovery|cryptanalysis|vulnerability|side-channel|fault attack|padding oracle|leakage)\b"),
    (4.0, r"\b(ml-kem|ml-dsa|kyber|dilithium|falcon|sphincs|snova|mayo|nist|post-quantum|fips\s*20[345]|rsa\b|aes\b|sha-3|shake|tls|signal)\b"),
    (3.0, r"\b(snark|stark|zero-knowledge|zkvm|groth16|folding|lookup argument|fhe|fully homomorphic|ckks|tfhe|bootstrapping|mpc\b|multiparty|isogeny|obfuscation|witness encryption)\b"),
    (2.0, r"\b(faster|sublinear|sub-quadratic|optimal|tight|concrete|ms\b|millisecond|gpu|hardware|implementation|formal verification|lean)\b"),
]


def fetch_cryptography(start: datetime.date, end: datetime.date, prior_urls: set[str]) -> dict:
    oai_ns = "{http://www.openarchives.org/OAI/2.0/}"
    dc_ns = "{http://purl.org/dc/elements/1.1/}"

    records = []
    resumption = None
    pages = 0
    while pages < 8:
        if resumption:
            url = f"https://eprint.iacr.org/oai?verb=ListRecords&resumptionToken={urllib.parse.quote(resumption)}"
        else:
            url = f"https://eprint.iacr.org/oai?verb=ListRecords&metadataPrefix=oai_dc&from={start.isoformat()}"
        xml_text = http_get(url, timeout=30)
        root = ET.fromstring(xml_text)
        records.extend(root.findall(f".//{oai_ns}record"))
        tok = root.find(f".//{oai_ns}resumptionToken")
        resumption = (tok.text or "").strip() if tok is not None and tok.text else None
        pages += 1
        if not resumption:
            break
        time.sleep(0.25)

    candidates = []
    skipped_revisions = 0
    for rec in records:
        dc = rec.find(".//{http://www.openarchives.org/OAI/2.0/oai_dc/}dc")
        if dc is None:
            continue
        ident = (dc.findtext(f"{dc_ns}identifier") or "").strip()
        if not ident.startswith("https://eprint.iacr.org/"):
            continue
        if normalize_url(ident) in prior_urls:
            continue
        eprint_m = re.search(r"eprint\.iacr\.org/(\d{4}/\d+)", ident)
        if not eprint_m:
            continue
        eprint_id = eprint_m.group(1)

        dates = [(d.text or "").strip()[:10] for d in dc.findall(f"{dc_ns}date") if (d.text or "").strip()]
        try:
            first_dt = datetime.date.fromisoformat(dates[0]) if dates else end
        except Exception:
            first_dt = end

        # Only include papers FIRST posted in this window (exclude revisions of older ePrints).
        if first_dt < start or first_dt > end + datetime.timedelta(days=1):
            skipped_revisions += 1
            continue

        title = clean_title(dc.findtext(f"{dc_ns}title") or "")
        if len(title) < 8:
            continue
        creators = [(c.text or "").strip() for c in dc.findall(f"{dc_ns}creator") if (c.text or "").strip()]
        subjects = [(s.text or "").strip() for s in dc.findall(f"{dc_ns}subject") if (s.text or "").strip()]
        desc_raw = dc.findtext(f"{dc_ns}description") or ""
        desc_clean = clean_text(desc_raw)

        combined = f"{title} {desc_clean} {' '.join(subjects)}"
        score = 3.0 + score_keywords(combined, IACR_WEIGHTS)
        corroboration = []
        code_links = extract_code_links(desc_raw)
        if code_links:
            score += 2.0
            corroboration.append("public code: " + " · ".join(f"[{u.split('github.com/')[-1] if 'github.com/' in u else u}]({u})" for u in code_links))

        candidates.append({
            "title": title,
            "url": ident,
            "authors": format_authors(creators),
            "first_author": creators[0] if creators else "",
            "eprint": eprint_id,
            "date": fmt_date_short(first_dt),
            "note": summarize_abstract(desc_raw),
            "score": score,
            "bucket": subjects[0] if subjects else "General",
            "corroboration": corroboration,
            "flags": [],
        })

    picks = diversify_select(candidates, target=TARGET_COUNT, max_per_bucket=5, max_per_author=1)
    return {
        "file": "iacr.md",
        "title": f"Cryptography — IACR ePrint Top {len(picks)}",
        "ranking": "editorial",
        "stats": (
            "No current public download ranking exists — IACR's last 'Top 20 Downloads' lists ran in 2010–2011 newsletters. "
            "The archive publishes submission counts only."
        ),
        "method": (
            f"Enumerated {len(records)} IACR ePrint OAI-PMH updates since {start.isoformat()}; "
            f"filtered to {len(candidates)} newly posted preprints in {fmt_daterange(start, end)} "
            f"(excluding {skipped_revisions} revisions of older ePrints and prior-edition picks). "
            f"Ranked by attacks/cryptanalysis on deployed or NIST PQC standards, ZK/FHE/MPC breakthroughs, public code, and IACR category diversity."
        ),
        "checked": (
            f"Automated check ({end:%b} {end.day}, {end.year}): verified first-submission dates via IACR OAI-PMH "
            f"(excluding older revisions) and extracted public code links from abstracts."
        ),
        "notes": (
            f"## Automated weekly scan\n"
            f"- Source: IACR ePrint OAI-PMH (`https://eprint.iacr.org/oai`, `from={start}`).\n"
            f"- Total OAI records returned: {len(records)}; newly posted in window: {len(candidates)}; older revisions excluded: {skipped_revisions}.\n"
            f"- ePrint is unrefereed; treat attack and efficiency claims as author-claimed.\n"
        ),
        "picks": picks,
    }


# ------------------------------------------------------------------ 6. Chemistry (ChemRxiv)

CHEM_BUCKETS = [
    ("organic", r"\b(c-h|c–h|skeletal editing|synthesis|amination|fluorination|enantioselect|stereoselect|asymmetric|photoredox|alkane|alkene|ring|heterocycl|catalyst|catalys)\b"),
    ("energy_bat", r"\b(battery|batteries|lithium|sodium|cathode|anode|electrolyte|solar|perovskite|fuel cell|hydrogen|water splitting|electrocatal|co2 reduction|direct air capture)\b"),
    ("inorg_mat", r"\b(mof\b|metal-organic|nanocrystal|quantum dot|polymer|nanoparticle|crystal|complex|ligand|coordination|graphene|2d material|superconduct|noble gas)\b"),
    ("bio_med", r"\b(protein|enzyme|peptide|drug|inhibitor|antitumor|cancer|kinase|antibody|rna\b|dna\b|crispr|biosynthe|medicinal|binding|receptor)\b"),
    ("comp_phys", r"\b(foundation model|machine learning|neural network|dft\b|quantum chemistry|molecular dynamics|free energy|force field|polariton|spectroscop|ab initio)\b"),
    ("env_anal", r"\b(pfas|plastic|recycl|degradation|water treatment|sensor|membrane|pollution|greenhouse|remediation)\b"),
]

CHEM_WEIGHTS = [
    (3.5, r"\b(first\b|unprecedented|breakthrough|record|room temperature|ambient|skeletal editing|direct air capture|pfas|near-unity|metal-free)\b"),
    (2.5, r"\b(mechanochem|photoredox|electrocatal|perovskite|solid-state|foundation model|covalent inhibitor|c-h activation|single-atom|co2 reduction)\b"),
    (2.0, r"\b(\d+(?:\.\d+)?%\s*(?:yield|efficiency|selectivity|faradaic)|cycles|benchmark|open-source)\b"),
]


def fetch_chemistry(start: datetime.date, end: datetime.date, prior_urls: set[str]) -> dict:
    raw_items, total = fetch_crossref_prefix("10.26434", start, end, date_field="created", max_rows=700)

    candidates = []
    skipped_revisions = 0
    for it in raw_items:
        doi = (it.get("DOI") or "").strip()
        if not doi:
            continue
        # Only first versions (skip /v2, /v3, ...).
        if re.search(r"/v([2-9]|\d{2,})$", doi, re.I):
            skipped_revisions += 1
            continue
        url = f"https://chemrxiv.org/doi/full/{doi}"
        if normalize_url(url) in prior_urls:
            continue
        title = clean_title((it.get("title") or [""])[0])
        if len(title) < 12 or re.search(r"\b(withdrawn|retracted|reply to|comment on)\b", title, re.I):
            continue
        authors, first_author = crossref_authors(it)
        if not first_author:
            continue
        abs_raw = it.get("abstract") or ""
        abs_clean = clean_text(abs_raw)
        if len(abs_clean) < 60:
            continue
        dt = parse_crossref_date(it) or end

        combined = f"{title} {abs_clean}"
        score = 3.0 + score_keywords(combined, CHEM_WEIGHTS)
        if len(abs_clean) > 400:
            score += 1.0
        corroboration = []
        code_links = extract_code_links(abs_raw)
        if code_links:
            score += 2.0
            corroboration.append("public code: " + " · ".join(f"[{u.split('github.com/')[-1] if 'github.com/' in u else u}]({u})" for u in code_links))
        rel = it.get("relation", {})
        if isinstance(rel, dict) and rel.get("is-preprint-of"):
            pub_id = rel["is-preprint-of"][0].get("id", "")
            if pub_id:
                score += 4.0
                corroboration.append(f"published version: [{pub_id}](https://doi.org/{pub_id})")

        candidates.append({
            "title": title,
            "url": url,
            "authors": authors,
            "first_author": first_author,
            "date": fmt_date_short(dt),
            "note": summarize_abstract(abs_raw),
            "score": score,
            "bucket": infer_bucket(combined, CHEM_BUCKETS),
            "corroboration": corroboration,
            "flags": [],
        })

    picks = diversify_select(candidates, target=TARGET_COUNT, max_per_bucket=4, max_per_author=1)
    return {
        "file": "chemrxiv.md",
        "title": f"Chemistry — ChemRxiv Top {len(picks)}",
        "ranking": "editorial",
        "stats": (
            "ChemRxiv article pages show view/download counts in browsers, but both article pages and the OpenEngage API "
            "return HTTP 403 to automated clients; the public dashboard is all-time only."
        ),
        "method": (
            f"Enumerated {total:,} ChemRxiv preprints via Crossref (prefix 10.26434) for {fmt_daterange(start, end)} "
            f"({len(candidates)} first-version papers with verified authors and abstracts after excluding {skipped_revisions} v2+ revisions). "
            f"Ranked by novelty/benchmark signals, public code links, and subfield diversity across organic, energy, materials, bio/med, computational, and environmental chemistry."
        ),
        "checked": (
            f"Automated check ({end:%b} {end.day}, {end.year}): verified authors, DOIs, and v1 status via Crossref; "
            f"checked is-preprint-of links and public code repositories in abstracts."
        ),
        "notes": (
            f"## Automated weekly scan\n"
            f"- Source: Crossref REST API (`prefix:10.26434`, `from-created-date:{start}`, `until-created-date:{end}`).\n"
            f"- Total Crossref records: {total:,}; eligible v1 papers with authors + abstracts: {len(candidates)}; v2+ revisions excluded: {skipped_revisions}.\n"
            f"- Deduplicated against prior archived editions.\n"
        ),
        "picks": picks,
    }


# ------------------------------------------------------------------ markdown writer

def render_report_md(report: dict, daterange: str) -> str:
    lines = [
        "---",
        f"ranking: {report['ranking']}",
        f"stats: {report['stats']}",
        f"method: {report['method']}",
        f"checked: {report['checked']}",
        "---",
        "",
        f"# {report['title']}, {daterange}",
        "",
        "## The list",
    ]
    for idx, p in enumerate(report["picks"], 1):
        if p.get("eprint"):
            head = f"{idx}. [{p['title']}]({p['url']}) — {p['authors']} ({p['eprint']}, {p['date']}) — {p['note']}"
        else:
            head = f"{idx}. [{p['title']}]({p['url']}) — {p['authors']} — {p['date']} — {p['note']}"
        lines.append(head.strip())
        for c in p.get("corroboration", []):
            lines.append(f"   - corroboration: {c}")
        for f in p.get("flags", []):
            lines.append(f"   - flag: {f}")
    lines += ["", report["notes"].strip(), ""]
    return "\n".join(lines)


def main() -> int:
    today_utc = datetime.datetime.now(datetime.timezone.utc).date()
    ap = argparse.ArgumentParser(description="Fetch a fresh weekly Beyond-arXiv digest across all six servers.")
    ap.add_argument("--end-date", default=today_utc.isoformat(), help="End date of the trailing window (YYYY-MM-DD, default: today UTC)")
    ap.add_argument("--days", type=int, default=7, help="Number of trailing days to cover (default: 7)")
    ap.add_argument("--no-build", action="store_true", help="Write the six *.md reports only; do not invoke build_html.py")
    ap.add_argument("--dry-run", action="store_true", help="Fetch and print summary counts without writing files")
    args = ap.parse_args()

    end_date = datetime.date.fromisoformat(args.end_date)
    start_date = end_date - datetime.timedelta(days=args.days)
    slug = end_date.isoformat()
    daterange = fmt_daterange(start_date, end_date)
    compiled = f"{end_date:%b} {end_date.day}, {end_date.year}"

    prior_urls = load_prior_urls(exclude_slug=slug)
    print(f"Fetching Beyond-arXiv weekly digest: {daterange} (slug={slug}, {len(prior_urls)} prior URLs excluded)")

    fetchers = [
        ("psychology", fetch_psychology),
        ("sociology", fetch_sociology),
        ("economics", fetch_economics),
        ("philosophy", fetch_philarchive),
        ("cryptography", fetch_cryptography),
        ("chemistry", fetch_chemistry),
    ]

    reports = []
    failures = []
    for name, fn in fetchers:
        try:
            rep = fn(start_date, end_date, prior_urls)
            print(f"  {name:<13} {len(rep['picks']):>2} papers")
            if len(rep["picks"]) == 0:
                failures.append(f"{name}: 0 papers fetched")
            reports.append(rep)
        except Exception as e:
            print(f"  {name:<13} FAILED: {e}", file=sys.stderr)
            failures.append(f"{name}: {e}")

    if len(failures) >= 3:
        print(f"Aborting: too many server fetch failures ({len(failures)}): {failures}", file=sys.stderr)
        return 1

    if args.dry_run:
        return 0

    for rep in reports:
        if not rep["picks"]:
            continue
        out_path = HERE / rep["file"]
        out_path.write_text(render_report_md(rep, daterange), encoding="utf-8")
        print(f"wrote {out_path.name}")

    # Clear edition-specific beyond.md notes for automated weekly runs (earlier editions keep theirs in editions/<slug>/).
    beyond_path = HERE / "beyond.md"
    beyond_path.write_text(
        f"# Notable elsewhere — {daterange}\n\n"
        f"<!-- Automated weekly edition; manual cross-journal highlights are added during editorial passes. -->\n",
        encoding="utf-8",
    )

    if not args.no_build:
        cmd = [
            sys.executable,
            str(HERE / "build_html.py"),
            "--daterange",
            daterange,
            "--compiled",
            compiled,
            "--archive",
            slug,
        ]
        print("running:", " ".join(cmd))
        res = subprocess.run(cmd, check=False)
        if res.returncode != 0:
            return res.returncode

    return 0


if __name__ == "__main__":
    sys.exit(main())
