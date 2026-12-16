# Car Pricer

Open `Car-pricer.html` directly or through the repository website. All snapshots,
charts, filters, market models, and calculators work without a local server.
The original searches also support the separately installed local search server;
that server is not part of this repository.

## December 2026 SUV update

The Cadillac search includes gasoline Escalade and Escalade ESV from model year
2025 onward, including V-Series and year-specific trim names. The Lincoln search
includes gasoline 2025–2027 Navigator and Navigator L, with each year's Premiere,
Reserve and Black Label offerings,
and explicitly advertised Jet Appearance and Black Label Special Edition packages.
Battery-electric Escalade IQ/IQL and other out-of-scope vehicles are excluded.
An unadvertised package is unknown, rather than assumed absent.

Research files in `data/` retain source-specific asking prices, mileage, VINs,
observed dates and retrieval timestamps. CarGurus was read directly; some Lincoln
observations come from current search-index versions of CARFAX and Edmunds pages
because their direct requests were blocked. Dealer corroboration and source-price
differences are recorded in `data/listing-validation.md`. These are nationwide
samples, not exhaustive inventory or guarantees of dealer availability. Search
pagination limits are documented in the source notes.

VINs are uppercased and validated against their check digits and model-year codes.
Duplicate VINs merge source offers; the primary price retains the existing
lowest-observed-ask convention. Advertised fees remain separate where disclosed.
Unadvertised asking prices and mileage remain null. MSRP is used only when stated.
Cadillac's 2026 Base/1SA is distinct from its Luxury trim.

The same model-year/mileage/specification log-price regression, robust outlier
passes, minimum sample thresholds, and market-comparison math apply to the new
searches. Exact trim, body and drivetrain categories replace overlapping title
keywords for these vehicles. Reference categories and redundant-term omission keep
the existing OLS fit identifiable; no outside valuation or MSRP estimate is added.
Low-frequency categories share a reference estimate. New and used vehicles may
coexist, and asking prices are not transaction prices.

## Refresh and verification

### Weekly automatic refresh (no AI)

`.github/workflows/car-pricer-weekly.yml` runs every Monday at 7:17 AM
America/Chicago and can also be started with GitHub Actions' **Run workflow**.
GitHub supplies the runner; the job does not open a chat, call an AI model, or
require an AI API key. It installs Python Playwright, collects all 17 active
vehicle searches, validates the results, commits the scoped updates, explicitly
requests the existing full-site GitHub Pages build, and verifies its public status.

The deterministic entry point is `node boy-toy-pricer/refresh_weekly.cjs`.
It reuses the existing AutoTempest parser for the original searches and live
CarGurus search pages for both SUV families, including 2025–2027 Navigators.
Use `--dry-run` to collect and validate without changing files, and
`--only <tab-slug>` for a diagnostic run. Python defaults to `python3`; set
`CAR_PRICER_PYTHON` if another interpreter is needed.

An incomplete collection, invalid listing facts, or an inventory drop over 35%
retains that category's previous records and freshness date. SUV checks also
guard against losing a model year, wheelbase or V-Series coverage. Successful
categories can publish while retained categories show an explicit warning.
If every category fails, the page is not changed. Partial and failed runs are
reported as failed Actions runs after any valid partial publication, with evidence
in the run artifact and `data/weekly-status.json` when published. Source blocking
or format changes require maintenance; the job never calls AI to repair itself.
Current-run offers replace old offers only after validation; missing sample
results are not labeled sold. Historical sold-auction overlays remain unchanged
and carry their earlier dates. The original research JSON files remain dated
evidence, while the embedded HTML holds successful weekly snapshots.

The commands below rebuild the original December SUV research snapshot. They
are useful for reproducing that research, but are not the weekly workflow and
will replace newer SUV snapshots if run against the current page.

```sh
node boy-toy-pricer/data/collect-escalade.cjs
node boy-toy-pricer/data/collect-navigator.cjs
node boy-toy-pricer/data/collect-navigator-2027-dealer.cjs
node boy-toy-pricer/update_suv_pricer.cjs
node boy-toy-pricer/test_car_pricer.cjs
python3 scripts/check_privacy.py
```

Weekly regression checks:

```sh
node boy-toy-pricer/test_weekly_refresh.cjs
node boy-toy-pricer/test_suv_weekly.cjs
node boy-toy-pricer/test_car_pricer.cjs
```

The Cadillac collector re-reads live source pages with bounded concurrency and
strict year/fuel/VIN filtering. The Lincoln collector gathers current 2026/2027
source observations; the retained 2025 evidence and additional dealer checks are
documented in `data/navigator-sources.md`. The importer only replaces the two SUV snapshots and leaves all
original snapshots unchanged. New static searches intentionally have no backend
`saved_slug`; their disabled refresh button explains the import workflow. Snapshot
age warnings still apply. Run commands from the repository root.

Model-year legend clicks and the keyboard-accessible Show years buttons share the
same filter state as the listing table, year summaries, counts, and summary cards.
Spec chips and year/price/mileage ranges combine with those year exclusions.
Reset filters restores all years; Reset chart filter clears only a dragged region.

Regression coverage includes original snapshot fingerprints, VIN/year/fuel scope,
numeric normalization, source-price deduplication, exact category filtering,
synthetic and real pricing fits, calculator category choices, charts, tables,
summary cards, safe links, and unavailable-comparison behavior.
