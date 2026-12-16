#!/usr/bin/env python3
"""Collect one existing Car Pricer search without an AI service.

Usage: python collect_car_search.py --input tab.json --output result.json
The caller publishes only complete results that also pass its count/data checks.
This adapter does not modify the report or the shared Porsche 911 collectors.
"""
import argparse
import hashlib
import json
import math
import re
import sys
import time
from datetime import datetime, timezone
from functools import lru_cache
from pathlib import Path
from urllib.parse import parse_qs, urlparse

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "911-pricer"))
from merge_listings_v2 import clean_vin, merge_rows  # noqa: E402

SUPPORTED = {
    "audi-rs6", "mercedes-g63-amg", "ford-f250-diesel-2020",
    "lamborghini-huracan-sto", "ferrari-sf90-stradale", "mercedes-e63-amg-wagon",
    "mclaren-720s", "lexus-gx-550", "mercedes-glc63-amg",
    "range-rover-sport-p400-p530", "land-rover-defender-110-2024",
    "lamborghini-urus", "ferrari-812-all-variants", "mercedes-amg-gt-2-door",
    "ruf-porsche-all-models",
}
YEAR_CODES = "ABCDEFGHJKLMNPRSTVWXY123456789"
VIN_VALUES = dict(zip("ABCDEFGHJKLMNPRSTUVWXYZ", [1,2,3,4,5,6,7,8,1,2,3,4,5,7,9,2,3,4,5,6,7,8,9]))
VIN_WEIGHTS = [8,7,6,5,4,3,2,10,0,9,8,7,6,5,4,3,2]


def stamp():
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def number(value, mileage=False):
    """Unknowns stay null; never silently treat km as miles or a bid as an ask."""
    if value is None or isinstance(value, bool):
        return None
    text = str(value).strip()
    if not text or (mileage and re.search(r"\bkm\b", text, re.I)):
        return None
    if not mileage and re.search(r"\b(?:bid|month|mo|lease)\b|/mo", text, re.I):
        return None
    match = re.fullmatch(r"\$?\s*([\d,]+(?:\.\d+)?)\s*(?:mi\.?|miles)?", text, re.I)
    if not match:
        return None
    n = float(match.group(1).replace(",", ""))
    if not math.isfinite(n) or n < 0 or (not mileage and n == 0):
        return None
    if mileage and not n.is_integer():
        return None
    return int(n) if n.is_integer() else n


def vin_valid(vin, year):
    if not vin:
        return True
    if not re.fullmatch(r"[A-HJ-NPR-Z0-9]{17}", vin):
        return False
    total = sum((int(c) if c.isdigit() else VIN_VALUES[c]) * w for c, w in zip(vin, VIN_WEIGHTS)) % 11
    if vin[8] != ("X" if total == 10 else str(total)):
        return False
    return year >= 1980 and vin[9] == YEAR_CODES[(year - 1980) % 30]


def scope_matches(slug, row, url):
    title = str(row.get("title") or "")
    text = title + " " + str(row.get("description") or "")
    compact = re.sub(r"[^a-z0-9]", "", title.lower())
    year_match = re.search(r"\b(?:19|20)\d{2}\b", title)
    if not year_match:
        return False
    year = int(year_match.group())
    query = parse_qs(urlparse(url).query)
    if year < int(query.get("minyear", [1886])[0]) or year > int(query.get("maxyear", [2100])[0]):
        return False
    if re.search(r"\b(?:battery[- ]electric|all[- ]electric|BEV)\b", text, re.I):
        return False
    if re.search(r"\b(?:EQ[ABCEGSV]|e[- ]tron|Escalade\s+IQ[L]?)\b", title, re.I):
        return False
    fuel = str(row.get("_fuel") or "").lower()
    if fuel in {"electric", "battery electric", "bev"}:
        return False
    rules = {
        "audi-rs6": "audi" in compact and "rs6" in compact,
        "mercedes-g63-amg": "mercedes" in compact and "g63" in compact,
        "lamborghini-huracan-sto": "lamborghini" in compact and "huracan" in compact and bool(re.search(r"\bSTO\b", title, re.I)),
        "ferrari-sf90-stradale": "ferrari" in compact and "sf90" in compact and "stradale" in compact and "spider" not in compact,
        "mercedes-e63-amg-wagon": "mercedes" in compact and "e63" in compact and (bool(re.search(r"\b(?:wagon|estate)\b", text, re.I)) or bool(re.match(r"(?:WDD|W1K)(?:ZH|HH)", str(row.get("vin") or "")))),
        "mclaren-720s": "mclaren" in compact and "720s" in compact,
        "lexus-gx-550": "lexus" in compact and "gx550" in compact,
        "mercedes-glc63-amg": "mercedes" in compact and "glc63" in compact,
        "range-rover-sport-p400-p530": "rangerover" in compact and "sport" in compact and bool(re.search(r"\bP(?:400|530)\b", title, re.I)),
        "land-rover-defender-110-2024": "landrover" in compact and "defender110" in compact,
        "lamborghini-urus": "lamborghini" in compact and "urus" in compact,
        "ferrari-812-all-variants": "ferrari" in compact and "812" in compact,
        "ruf-porsche-all-models": ("porsche" in compact or "ruf" in compact) and bool(re.search(r"\bRUF\b", text, re.I)),
    }
    if slug == "ford-f250-diesel-2020":
        miles = number(row.get("mileage"), mileage=True)
        diesel = fuel == "diesel" or bool(re.search(r"\bdiesel\b|power\s*stroke|\b6\.7\s*L?\b", text, re.I))
        four_wheel = bool(re.search(r"\b(?:4WD|4x4|four[- ]wheel)\b", text, re.I))
        trim = bool(re.search(r"\b(?:platinum|limited|king\s+ranch)\b", title, re.I))
        return "ford" in compact and "f250" in compact and diesel and four_wheel and trim and miles is not None and miles <= 20000
    if slug == "mercedes-amg-gt-2-door":
        is_gt = "mercedes" in compact and "amggt" in compact
        if re.search(r"\b(?:4[- ]?door|four[- ]door|sedan)\b", text, re.I):
            return False
        # Mercedes markets the four-door as a coupe too: require explicit two-door
        # evidence, the C190/R190/C192 body code, or a known two-door VIN family.
        vin = str(row.get("vin") or "").upper()
        two_door = bool(re.search(r"\b(?:2[- ]?door|two[- ]door|roadster|C190|R190|C192)\b", text, re.I))
        two_door = two_door or bool(re.match(r"(?:WDD|W1K)(?:YJ|YK|RJ)", vin))
        return is_gt and two_door
    return rules.get(slug, False)


@lru_cache(maxsize=1)
def blocked_tokens():
    return set(re.findall(r"\b[a-f0-9]{64}\b", (HERE.parent / "scripts/check_privacy.py").read_text(encoding="utf-8")))


def public_dealer(value):
    # Same project privacy rule used by the SUV collectors, without recording
    # personal context in the data or sanitizing public VINs/source URLs.
    blocked = blocked_tokens()
    if any(hashlib.sha256(word.encode()).hexdigest() in blocked for word in re.findall(r"[a-z0-9]+", str(value).lower())):
        return "Dealer (see listing)"
    return value or ""


def normalize_rows(rows):
    result = []
    # The legacy merger compares whole dollars; preordering preserves the actual
    # lowest ask when a source publishes cents and two prices share a dollar.
    rows = sorted(rows, key=lambda r: number(r.get("price")) if number(r.get("price")) is not None else math.inf)
    for row in merge_rows(rows):
        year = int(re.search(r"\b(?:19|20)\d{2}\b", row["title"]).group())
        sources = json.loads(row.get("sources") or "[]")
        offers = [{"site": s.get("site_code") or s.get("site") or "",
                   "price": number(s.get("price")), "price_with_fees": number(s.get("price_with_fees")),
                   "link": s.get("link") or "", "listing_id": s.get("listing_id") or "",
                   "fetched_at": s.get("fetched_at"), "search_url": s.get("search_url"),
                   "observed_at": None, "verification_method": "live_browser"} for s in sources]
        result.append({**{k: row.get(k) or "" for k in ["listing_id", "title", "deal_rating", "posted_date", "city", "distance", "site_code", "description", "link", "extra_sites"]},
                       "year": year, "price": number(row.get("price")), "mileage": number(row.get("mileage"), mileage=True),
                       "vin": clean_vin(row.get("vin")), "dealer": public_dealer(row.get("dealer")),
                       "is_hot": row.get("is_hot") is True, "msrp": number(row.get("msrp")), "msrp_source": row.get("msrp_source") or "",
                       "verified_at": max((s.get("fetched_at") or "" for s in offers), default=""),
                       "source_observed_at": None, "verification_method": "live_browser", "sources": offers})
    return result


def scrape_search(url, timeout, max_more):
    # Imported here so validation/tests do not require a browser installation.
    import autotempest_scraper_v2 as scraper
    from playwright.sync_api import sync_playwright
    captured, errors = [], []
    responses = 0
    deadline = time.monotonic() + timeout
    pending = set()

    def on_request(request):
        if "queue-results" in request.url:
            pending.add(request)

    def on_finished(request):
        pending.discard(request)

    def on_failed(request):
        if "queue-results" in request.url:
            errors.append("A results request failed")
        pending.discard(request)

    def on_response(response):
        nonlocal responses
        if "queue-results" not in response.url:
            return
        try:
            if not response.ok:
                raise ValueError(f"HTTP {response.status}")
            payload = response.json()
            if not isinstance(payload, dict) or not isinstance(payload.get("results"), list):
                raise ValueError("Unexpected results payload")
            if payload.get("error") or payload.get("errors"):
                raise ValueError("Source returned a results error")
            captured.extend(payload["results"])
            responses += 1
        except Exception as exc:
            errors.append(str(exc))

    with sync_playwright() as p:
        browser = scraper.launch_browser(p, headless=True)
        try:
            page = browser.new_page(user_agent=scraper.USER_AGENT)
            page.on("request", on_request)
            page.on("requestfinished", on_finished)
            page.on("requestfailed", on_failed)
            page.on("response", on_response)
            response = page.goto(url, wait_until="domcontentloaded", timeout=min(60000, timeout * 1000))
            if not response or not response.ok:
                raise RuntimeError(f"Search navigation failed: HTTP {response.status if response else 'unknown'}")
            scraper.wait_for_results_to_settle(page, timeout_s=min(45, timeout), quiet_s=5)
            stalled = 0
            rounds = 0
            while rounds < max_more and time.monotonic() < deadline:
                buttons = [b for b in page.query_selector_all("button.more-results:not(.hide)") if b.is_visible()]
                if not buttons:
                    if pending:
                        page.wait_for_timeout(1000)
                        continue
                    break
                before = len(captured)
                button = buttons[0]
                button.scroll_into_view_if_needed(timeout=5000)
                button.click(timeout=8000)
                rounds += 1
                scraper.wait_for_results_to_settle(page, timeout_s=max(1, min(25, deadline - time.monotonic())), quiet_s=3)
                stalled = stalled + 1 if len(captured) <= before else 0
                if stalled >= 2:
                    errors.append("Pagination stopped adding results")
                    break
            remaining = any(b.is_visible() for b in page.query_selector_all("button.more-results:not(.hide)"))
            if remaining or pending or time.monotonic() >= deadline:
                errors.append("Pagination or results requests did not finish within the run limits")
            if not responses:
                errors.append("No structured results response; page may be blocked or changed")
            fetched_at = stamp()
            rows, seen = [], set()
            for item in captured:
                row = scraper.row_from_api(item)
                if not row:
                    continue
                identity = row["listing_id"] or row["link"]
                if identity in seen:
                    continue
                seen.add(identity)
                # Auction bids are not asking prices. Leave auction history to
                # the existing BaT dataset instead of importing bids as asks.
                if item.get("currentBid") is not None and not item.get("price"):
                    continue
                if row["site_code"] in {"cab", "somo", "bat"}:
                    continue
                if item.get("price") is not None:
                    row["price"] = number(item["price"])
                if item.get("mileage") is not None:
                    row["mileage"] = number(item["mileage"], mileage=True)
                row["_fuel"] = item.get("fuelType") or item.get("fuel") or ""
                row["_raw_vin"] = str(item.get("vin") or "").replace(" ", "").upper()
                row["sources"] = json.dumps([{"site_code": row["site_code"], "price": row["price"], "link": row["link"], "listing_id": row["listing_id"], "fetched_at": fetched_at, "search_url": url}])
                rows.append(row)
            return rows, {"url": url, "fetched_at": fetched_at, "results_responses": responses, "returned_rows": len(rows), "pagination_rounds": rounds, "complete": not errors, "errors": errors}
        finally:
            browser.close()


def collect(tab, timeout=360, max_more=80):
    slug = tab.get("slug")
    if slug not in SUPPORTED:
        raise ValueError(f"Unsupported search: {slug}")
    urls = list(dict.fromkeys(str(tab.get("url") or "").split()))
    if not urls or any(urlparse(u).hostname != "www.autotempest.com" or urlparse(u).scheme != "https" for u in urls):
        raise ValueError("Search must supply existing HTTPS AutoTempest URLs")
    all_rows, sources, warnings = [], [], []
    rejected = 0
    for url in urls:
        try:
            rows, source = scrape_search(url, timeout, max_more)
            sources.append(source)
            for row in rows:
                year_match = re.search(r"\b(?:19|20)\d{2}\b", row.get("title") or "")
                year = int(year_match.group()) if year_match else 0
                raw_vin = row.get("_raw_vin", row.get("vin", ""))
                if not scope_matches(slug, row, url) or not vin_valid(raw_vin, year) or not re.match(r"^https?://", row.get("link") or ""):
                    rejected += 1
                    continue
                all_rows.append(row)
            warnings.extend(source["errors"])
        except Exception as exc:
            message = f"Search failed: {type(exc).__name__}: {exc}"
            sources.append({"url": url, "attempted_at": stamp(), "complete": False, "errors": [message]})
            warnings.append(message)
    rows = normalize_rows(all_rows)
    if not rows:
        warnings.append("No validated asking-price listings; preserve the previous snapshot")
    return {"rows": rows, "sources": sources, "warnings": list(dict.fromkeys(warnings)), "rejected": rejected,
            "complete": bool(rows) and all(s["complete"] for s in sources),
            "coverage": "Available AutoTempest result pages for the existing searches; not exhaustive nationwide inventory or dealer-verified availability."}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--timeout", type=int, default=360, help="Maximum seconds per search URL")
    parser.add_argument("--max-more", type=int, default=80)
    args = parser.parse_args()
    if args.timeout < 1 or args.max_more < 1:
        parser.error("Timeout and max-more must be positive")
    result = collect(json.loads(args.input.read_text(encoding="utf-8-sig")), args.timeout, args.max_more)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"rows": len(result["rows"]), "complete": result["complete"], "rejected": result["rejected"]}))
    return 0 if result["complete"] else 2


if __name__ == "__main__":
    sys.exit(main())
