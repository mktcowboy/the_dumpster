#!/usr/bin/env python3
"""Fetch current US retail wine prices via Google Shopping (Serper.dev or SerpApi).

Reads wine records from data/top100.json (produced by build.py), queries Google
Shopping for each selected bottle, filters out cases, multi-packs, wrong bottle
sizes, accessories, and mismatched vintages, and saves normalized market prices
to data/market.json (which build.py embeds into wine-spectator-top-100.html).

Raw API responses are cached in .cache/market/ (git-ignored) so matching rules
can be re-run with --reparse without spending API credits.

Supported providers (auto-detected from environment variables):
  SERPER_API_KEY   https://serper.dev   (2,500 free queries on signup)
  SERPAPI_KEY      https://serpapi.com  (100 free queries/month)

Examples:
  # Preview what will be queried (spends 0 credits)
  python3 fetch_market.py --scope core --dry-run

  # Fetch latest Top 100 + all Wines of the Year (~138 queries)
  SERPER_API_KEY=your_key python3 fetch_market.py --scope core

  # Fetch just the 2026 list (100 queries)
  SERPER_API_KEY=your_key python3 fetch_market.py --year 2026

  # Fetch one winery across all years (e.g. Paul Hobbs = 5 queries)
  SERPER_API_KEY=your_key python3 fetch_market.py --winery "Paul Hobbs"

  # Re-apply filtering rules to already-cached raw responses (0 credits)
  python3 fetch_market.py --reparse
"""
import argparse
import datetime as dt
import json
import os
import re
import statistics
import sys
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA_FILE = HERE / "data" / "top100.json"
MARKET_FILE = HERE / "data" / "market.json"
RAW_CACHE = HERE / ".cache" / "market"

SERPER_URL = "https://google.serper.dev/shopping"
SERPAPI_URL = "https://serpapi.com/search.json"

STOPWORDS = {
    "the", "and", "of", "de", "du", "la", "le", "les", "des", "di", "da", "del",
    "della", "delle", "dei", "d", "a", "in", "et", "y", "e", "el", "los", "las",
    "san", "santa", "st", "ste", "saint", "sainte", "chateau", "domaine",
    "bodega", "bodegas", "tenuta", "fattoria", "cantina", "casa", "marchesi",
    "vignobles", "vineyard", "vineyards", "winery", "cellars", "estate",
    "wines", "wine", "valley", "county", "hills", "coast", "ridge", "creek",
    "red", "white", "rose", "brut", "dry", "reserve", "riserva", "reserva",
    "gran", "grand", "cru", "premier", "cuvee", "selection", "special",
    "vintners", "family", "brothers", "sons", "co", "llc",
}

MULTIPACK_RE = re.compile(
    r"(?i)\b(?:"
    r"case\s+of\s+\d+|full\s+case|half\s+case|owc|\d+\s*-?\s*pack|\d+\s*pk\b|"
    r"pack\s+of\s+\d+|set\s+of\s+\d+|lot\s+of\s+\d+|bundle\s+of\s+\d+|"
    r"\d+\s*-?\s*bottle(?:s)?\b|\d+\s*x\s*750|\b(?:2|3|4|6|12)\s*x\b|"
    r"\bx\s*(?:2|3|4|6|12)\b|sampler|tasting\s+set|gift\s+set|gift\s+basket|"
    r"duo\b|trio\b|vertical\b|mixed\s+case"
    r")"
)

ACCESSORY_RE = re.compile(
    r"(?i)\b(?:"
    r"glass(?:es)?\b|stemware|decanter|corkscrew|opener|stopper|aerator|"
    r"poster|print\b|book\b|magazine|t-?shirt|hoodie|hat\b|cap\b|apron|"
    r"candle|soap|cheese|chocolate|coaster|sign\b|plaque|ornament|barrel\b|"
    r"rack\b|cooler|fridge|refrigerator|bag\b|tote\b|box\s+only|empty\s+bottle"
    r")"
)

NON_STANDARD_SIZE_RE = re.compile(
    r"(?i)\b(?:"
    r"1\.5\s*l(?:iter|itre)?|1500\s*ml|magnum|double\s+magnum|"
    r"3\s*l(?:iter|itre)?|3000\s*ml|jeroboam|imperiale?|methuselah|"
    r"6\s*l(?:iter|itre)?|6000\s*ml|salmanazar|balthazar|nebuchadnezzar|"
    r"375\s*ml|half[\s-]+bottle|split\b|187\s*ml|250\s*ml|500\s*ml|can\b|cans\b|"
    r"box\s+wine|3\s*l\s*box|bib\b|keg\b"
    r")"
)

PRICE_RE = re.compile(r"\$\s*([\d,]+(?:\.\d{1,2})?)")
YEAR_RE = re.compile(r"\b(19[5-9]\d|20[0-3]\d)\b")


def fold(s):
    s = unicodedata.normalize("NFKD", str(s or ""))
    return "".join(c for c in s if not unicodedata.combining(c)).lower()


def tokens(s):
    return [t for t in re.findall(r"[a-z0-9]+", fold(s)) if len(t) >= 2 and t not in STOPWORDS]


def parse_price(raw, extracted=None):
    if isinstance(extracted, (int, float)) and extracted > 0:
        return round(float(extracted), 2)
    if not raw:
        return None
    s = str(raw).strip()
    # Reject non-USD currencies (e.g. £, €, CA$, A$, NZ$)
    if re.search(r"(?:£|€|¥|CHF|GBP|EUR|CAD|AUD|NZD|\b(?:CA|AU|NZ|C|A)\$)", s, re.I):
        return None
    m = PRICE_RE.search(s)
    if not m:
        return None
    val = float(m.group(1).replace(",", ""))
    return round(val, 2) if val > 0 else None


def build_query(wine):
    parts = [wine["w"], wine["n"]]
    v = str(wine.get("v") or "").strip()
    if re.fullmatch(r"\d{4}", v):
        parts.append(v)
    b = str(wine.get("b") or "").strip()
    if b:
        parts.append(b)
    else:
        parts.append("750ml")
    q = re.sub(r"\s+", " ", " ".join(parts)).strip()
    if "wine" not in fold(q) and "champagne" not in fold(q) and "port" not in fold(q):
        q += " wine"
    return q


def size_ok(title_str, bottle_size):
    """Ensure bottle size matches (default 750ml unless record specifies e.g. 375ml/500ml)."""
    b = fold(bottle_size or "")
    t = fold(title_str)
    if not b or "750" in b:
        return not NON_STANDARD_SIZE_RE.search(t)
    # Record has an explicit alternate bottle size (e.g., '375ml', '500ml')
    m = re.search(r"(\d+)\s*ml", b)
    if m:
        ml = m.group(1)
        if ml in t:
            return True
        if ml == "375" and ("half" in t or "375" in t):
            return True
        # Reject explicit 750ml/1.5L if we want 375ml/500ml
        if re.search(r"\b(?:750\s*ml|1\.5\s*l|1500\s*ml|magnum)\b", t):
            return False
    return True


def score_offer(wine, item):
    """Validate and score a single Google Shopping listing against a Top 100 wine.

    Returns (score, cleaned_offer_dict) or None if the listing should be rejected.
    """
    title_str = (item.get("title") or "").strip()
    if not title_str:
        return None

    price = parse_price(item.get("price"), item.get("extracted_price"))
    if price is None or price < 4 or price > 50000:
        return None

    if MULTIPACK_RE.search(title_str) or ACCESSORY_RE.search(title_str):
        return None
    if not size_ok(title_str, wine.get("b")):
        return None

    # Producer & wine name token matching
    t_fold = fold(title_str)
    t_set = set(re.findall(r"[a-z0-9]+", t_fold))
    w_toks = tokens(wine["w"])
    n_toks = tokens(wine["n"])

    if w_toks:
        w_hits = sum(1 for tok in w_toks if tok in t_set or (len(tok) >= 4 and tok in t_fold))
        if w_hits == 0:
            return None
        w_ratio = w_hits / len(w_toks)
        # Require strong producer match when winery has 2+ distinctive words
        if len(w_toks) >= 2 and w_ratio < 0.5:
            return None
    else:
        w_ratio = 1.0

    if n_toks:
        n_hits = sum(1 for tok in n_toks if tok in t_set or (len(tok) >= 4 and tok in t_fold))
        n_ratio = n_hits / len(n_toks)
        if n_hits == 0:
            return None
    else:
        n_ratio = 0.5

    # Vintage matching
    v = str(wine.get("v") or "").strip()
    years_in_title = YEAR_RE.findall(title_str)
    vintage_match = "nv"
    if re.fullmatch(r"\d{4}", v):
        if v in years_in_title:
            vintage_match = "exact"
        elif years_in_title:
            # Listing explicitly names a different vintage -> reject
            return None
        else:
            # No vintage mentioned in title -> keep only as low-priority fallback
            vintage_match = "unmarked"

    # Guard against obvious case-price slips when release price is known
    rel_p = wine.get("p")
    if rel_p and rel_p >= 10:
        # A recent wine (<= 4 years old) priced > 8x release is almost always a 6/12-pack
        if wine["y"] >= 2022 and price > rel_p * 7.5:
            return None
        # Any bottle priced < 25% of release price is likely a mini/glass/wrong wine
        if price < rel_p * 0.25:
            return None

    merchant = (item.get("source") or item.get("merchant") or "").strip()
    url = (item.get("link") or item.get("product_link") or "").strip()
    if not url:
        return None

    match_score = (
        (3.0 if vintage_match == "exact" else 0.5 if vintage_match == "nv" else 0.0)
        + 2.0 * w_ratio
        + 2.0 * n_ratio
    )
    return match_score, {
        "p": round(price, 2),
        "m": merchant or "Retailer",
        "u": url,
        "t": title_str,
        "vm": vintage_match,
    }


def summarize_offers(wine, raw_items, provider, query, fetched_at):
    """Filter raw Google Shopping items and produce a compact market record."""
    scored = []
    for it in raw_items or []:
        res = score_offer(wine, it)
        if res:
            scored.append(res)

    if not scored:
        return {
            "med": None, "lo": None, "hi": None, "n": 0,
            "src": "", "u": "", "at": fetched_at, "pv": provider,
            "q": query, "vm": "none", "o": [],
        }

    # Prefer exact-vintage matches whenever we have at least one
    exact = [x for x in scored if x[1]["vm"] == "exact"]
    pool = exact if exact else scored
    vm_label = "exact" if exact else pool[0][1]["vm"]

    # Deduplicate by (merchant_lower, rounded_price), keeping highest match_score
    pool.sort(key=lambda x: (-x[0], x[1]["p"]))
    dedup = {}
    for sc, off in pool:
        k = (fold(off["m"]), round(off["p"]))
        if k not in dedup:
            dedup[k] = (sc, off)
    offers = [off for _, off in dedup.values()]

    # Drop obvious outlier prices (e.g. miscategorized 6-packs) when >= 4 offers
    if len(offers) >= 4:
        med0 = statistics.median(o["p"] for o in offers)
        trimmed = [o for o in offers if 0.35 * med0 <= o["p"] <= 3.0 * med0]
        if len(trimmed) >= 2:
            offers = trimmed

    offers.sort(key=lambda o: o["p"])
    prices = [o["p"] for o in offers]
    med = round(statistics.median(prices))
    lo = round(min(prices))
    hi = round(max(prices))
    best = offers[0]

    # Store up to 5 representative offers (lowest first) for UI hover breakdown
    top_offers = [[round(o["p"]), o["m"], o["u"]] for o in offers[:5]]

    return {
        "med": med,
        "lo": lo,
        "hi": hi,
        "n": len(offers),
        "src": best["m"],
        "u": best["u"],
        "at": fetched_at,
        "pv": provider,
        "q": query,
        "vm": vm_label,
        "o": top_offers,
    }


def query_serper(query, api_key, num=20, tries=3):
    payload = json.dumps({
        "q": query,
        "gl": "us",
        "hl": "en",
        "num": num,
    }).encode("utf-8")
    headers = {
        "X-API-KEY": api_key,
        "Content-Type": "application/json",
        "User-Agent": "top100-cellar-book/1.0",
    }
    err = None
    for i in range(tries):
        try:
            req = urllib.request.Request(SERPER_URL, data=payload, headers=headers, method="POST")
            with urllib.request.urlopen(req, timeout=25) as r:
                data = json.loads(r.read().decode("utf-8", "replace"))
                return data, data.get("shopping") or []
        except urllib.error.HTTPError as e:
            body = e.read().decode("utf-8", "replace")[:300]
            if e.code in (401, 403, 402):
                raise RuntimeError(f"Serper auth/quota error ({e.code}): {body}") from e
            err = RuntimeError(f"Serper HTTP {e.code}: {body}")
        except Exception as e:  # noqa: BLE001
            err = e
        time.sleep(1.5 * (i + 1))
    raise RuntimeError(f"Serper failed for {query!r}: {err}")


def query_serpapi(query, api_key, num=20, tries=3):
    params = urllib.parse.urlencode({
        "engine": "google_shopping",
        "q": query,
        "gl": "us",
        "hl": "en",
        "num": num,
        "api_key": api_key,
    })
    url = f"{SERPAPI_URL}?{params}"
    headers = {"User-Agent": "top100-cellar-book/1.0"}
    err = None
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(req, timeout=30) as r:
                data = json.loads(r.read().decode("utf-8", "replace"))
                if data.get("error"):
                    raise RuntimeError(f"SerpApi error: {data['error']}")
                return data, data.get("shopping_results") or []
        except urllib.error.HTTPError as e:
            body = e.read().decode("utf-8", "replace")[:300]
            if e.code in (401, 403, 429):
                raise RuntimeError(f"SerpApi auth/quota error ({e.code}): {body}") from e
            err = RuntimeError(f"SerpApi HTTP {e.code}: {body}")
        except Exception as e:  # noqa: BLE001
            err = e
        time.sleep(1.5 * (i + 1))
    raise RuntimeError(f"SerpApi failed for {query!r}: {err}")


def select_wines(rows, args):
    latest = max(r["y"] for r in rows)
    out = rows
    if args.winery:
        needle = fold(args.winery)
        out = [r for r in rows if needle in fold(r["w"])]
    elif args.year:
        out = [r for r in rows if r["y"] == args.year]
    elif args.scope == "latest":
        out = [r for r in rows if r["y"] == latest]
    elif args.scope == "woty":
        out = [r for r in rows if r["r"] == 1]
    elif args.scope == "core":
        out = [r for r in rows if r["y"] == latest or r["r"] == 1]
    elif args.scope == "recent":
        cutoff = latest - args.years + 1
        out = [r for r in rows if r["y"] >= cutoff]
    elif args.scope == "open":
        out = [r for r in rows if r.get("de") and r["de"] >= latest]
    elif args.scope == "all":
        out = list(rows)
    else:
        raise ValueError(f"Unknown scope: {args.scope}")

    # Prioritize latest list and top ranks first
    out = sorted(out, key=lambda r: (-r["y"], r["r"], r["w"]))
    return out


def is_fresh(entry, stale_days, today):
    if not entry or not entry.get("at"):
        return False
    try:
        d = dt.date.fromisoformat(entry["at"])
    except ValueError:
        return False
    return (today - d).days < stale_days


def load_market():
    if not MARKET_FILE.exists():
        return {"meta": {}, "prices": {}}
    raw = json.loads(MARKET_FILE.read_text())
    if "prices" in raw:
        return raw
    return {"meta": {}, "prices": raw}


def save_market(store, provider):
    prices = store["prices"]
    matched = sum(1 for v in prices.values() if v.get("med") is not None)
    dates = sorted({v["at"] for v in prices.values() if v.get("at")})
    store["meta"] = {
        "provider": provider or store.get("meta", {}).get("provider", ""),
        "checked": len(prices),
        "matched": matched,
        "updated": dates[-1] if dates else dt.date.today().isoformat(),
    }
    MARKET_FILE.parent.mkdir(exist_ok=True)
    MARKET_FILE.write_text(json.dumps(store, ensure_ascii=False, indent=1))


def detect_provider(preferred):
    serper = os.environ.get("SERPER_API_KEY", "").strip()
    serpapi = os.environ.get("SERPAPI_KEY", "").strip()
    if preferred == "serper":
        return ("serper", serper) if serper else (None, None)
    if preferred == "serpapi":
        return ("serpapi", serpapi) if serpapi else (None, None)
    if serper:
        return "serper", serper
    if serpapi:
        return "serpapi", serpapi
    return None, None


def reparse_cached(rows, store):
    by_id = {r["id"]: r for r in rows}
    if not RAW_CACHE.exists():
        sys.exit(f"No cached raw responses found in {RAW_CACHE}")
    count = 0
    matched = 0
    for f in sorted(RAW_CACHE.glob("*.json")):
        wid = f.stem
        wine = by_id.get(wid)
        if not wine:
            continue
        blob = json.loads(f.read_text())
        provider = blob.get("provider", "serper")
        raw = blob.get("raw") or {}
        items = raw.get("shopping") if provider == "serper" else raw.get("shopping_results")
        at = blob.get("fetched_at") or dt.date.today().isoformat()
        q = blob.get("query") or build_query(wine)
        rec = summarize_offers(wine, items or [], provider, q, at)
        store["prices"][wid] = rec
        count += 1
        if rec["med"] is not None:
            matched += 1
    save_market(store, store.get("meta", {}).get("provider", ""))
    print(f"Reparsed {count} cached wines ({matched} matched with US retail pricing) -> {MARKET_FILE}")


def main():
    ap = argparse.ArgumentParser(description="Fetch current US retail wine prices via Google Shopping.")
    ap.add_argument("--scope", choices=["core", "latest", "woty", "recent", "open", "all"], default="core",
                    help="Subset of wines to price (default: core = latest Top 100 + all Wines of the Year)")
    ap.add_argument("--year", type=int, help="Fetch a single Top 100 list year (e.g. 2026)")
    ap.add_argument("--years", type=int, default=5, help="Number of recent years for --scope recent (default: 5)")
    ap.add_argument("--winery", help="Filter by winery name substring (e.g. 'Paul Hobbs')")
    ap.add_argument("--provider", choices=["auto", "serper", "serpapi"], default="auto",
                    help="Google Shopping API provider (default: auto-detect from env)")
    ap.add_argument("--stale-days", type=int, default=14,
                    help="Skip wines already fetched within this many days (default: 14; 0 = refresh all)")
    ap.add_argument("--limit", type=int, default=0, help="Max API calls to make in this run (0 = no limit)")
    ap.add_argument("--delay", type=float, default=0.25, help="Seconds between API requests (default: 0.25)")
    ap.add_argument("--dry-run", action="store_true", help="Print selected count & sample queries without calling API")
    ap.add_argument("--reparse", action="store_true", help="Re-run matching rules over .cache/market/ without API calls")
    args = ap.parse_args()

    if not DATA_FILE.exists():
        sys.exit(f"Missing {DATA_FILE}. Run python3 build.py first.")
    rows = json.loads(DATA_FILE.read_text())
    store = load_market()

    if args.reparse:
        reparse_cached(rows, store)
        return

    selected = select_wines(rows, args)
    today = dt.date.today()
    todo = [r for r in selected if not is_fresh(store["prices"].get(r["id"]), args.stale_days, today)]
    if args.limit > 0:
        todo = todo[:args.limit]

    if args.dry_run:
        print(f"Selected: {len(selected)} wines | Fresh (<{args.stale_days}d): {len(selected) - len(todo)} | To query: {len(todo)}")
        for r in todo[:10]:
            print(f"  [{r['y']} #{r['r']:>2}] ${r['p'] or '?':>4}  {build_query(r)}")
        if len(todo) > 10:
            print(f"  ... and {len(todo) - 10} more")
        return

    provider, api_key = detect_provider(args.provider)
    if not api_key:
        sys.exit(
            "No API key found. Set SERPER_API_KEY (recommended: 2,500 free queries at https://serper.dev) "
            "or SERPAPI_KEY (https://serpapi.com), then re-run.\n"
            "Tip: run with --dry-run first to preview queries without spending credits."
        )

    if not todo:
        print(f"All {len(selected)} selected wines are fresh (<{args.stale_days} days old). Nothing to fetch.")
        return

    RAW_CACHE.mkdir(parents=True, exist_ok=True)
    today_s = today.isoformat()
    print(f"Fetching {len(todo)} wines via {provider} (skipping {len(selected) - len(todo)} fresh)...")

    fetched = 0
    matched = 0
    try:
        for i, r in enumerate(todo, 1):
            q = build_query(r)
            if provider == "serper":
                raw, items = query_serper(q, api_key)
            else:
                raw, items = query_serpapi(q, api_key)

            (RAW_CACHE / f"{r['id']}.json").write_text(json.dumps({
                "id": r["id"], "provider": provider, "query": q,
                "fetched_at": today_s, "raw": raw,
            }, ensure_ascii=False))

            rec = summarize_offers(r, items, provider, q, today_s)
            store["prices"][r["id"]] = rec
            fetched += 1
            if rec["med"] is not None:
                matched += 1
                delta = f" ({(rec['med'] - r['p']) / r['p'] * 100:+.0f}%)" if r.get("p") else ""
                print(f"  [{i:>3}/{len(todo)}] {r['y']} #{r['r']:<2} {r['w']} — {r['n']} {r['v']}: "
                      f"rel ${r['p'] or '?'} -> mkt ${rec['med']} (${rec['lo']}-${rec['hi']}, {rec['n']} offers){delta}")
            else:
                print(f"  [{i:>3}/{len(todo)}] {r['y']} #{r['r']:<2} {r['w']} — {r['n']} {r['v']}: no US retail match")

            if i % 10 == 0:
                save_market(store, provider)
            if i < len(todo) and args.delay > 0:
                time.sleep(args.delay)
    except KeyboardInterrupt:
        print("\nInterrupted — saving progress...")
    finally:
        save_market(store, provider)

    print(f"Done: fetched {fetched}, matched {matched}. Saved -> {MARKET_FILE}")
    print("Run `python3 build.py` to rebuild wine-spectator-top-100.html with updated market prices.")


if __name__ == "__main__":
    main()
