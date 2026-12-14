# Navigator listing evidence, 2025–2027

## Expanded 2026 and 2027 coverage

The imported search now retains the 77 original 2025 VINs and adds 211 model-year
2026 VINs and 327 model-year 2027 VINs, for 615 unique gasoline vehicles. Both
Navigator and Navigator L are represented in each year. The 2026/2027 snapshots
include Premiere, Reserve and Black Label; 2025 retains its Reserve/Black Label
scope. Source drivetrain is preserved, including 2027 RWD vehicles.

`collect-navigator.cjs` reads structured live CarGurus pages for all discovered
trim/body/drivetrain combinations plus nationwide and regional model searches.
`navigator-new-years.json` stores 535 unique VINs from 922 retained observations
across 40 successful search requests, fetched December 14, 2026. Every retained
VIN passes its check digit and matches its T/2026 or V/2027 model-year code.
The search URLs may broaden years, so the collector filters each vehicle's
structured year, model and gasoline fuel independently. Retrieval timestamps
remain distinct from publisher observation timestamps, which are undisclosed.

`navigator-2027-dealer.json` adds four live dealer observations, three of them
additional VINs, with explicit vehicle-specific package evidence: Jet Appearance,
Black Label Special Edition and Black Label Atmospheric Special Edition. The
Ourisman offer includes a disclosed $999 processing fee and advertised cash
incentives; its fee-exclusive asking price and fee-inclusive total are stored
separately. Other dealer fee notes remain attached to their source offers.
Package assignments are never inferred from a generic wheel or color description.

2026/2027 collection is reproducible with the two Navigator collector commands
in the README. The importer merges the original evidence and both new evidence
files by VIN and preserves all source offers. Nationwide coverage remains a
sample of accessible search results, not an exhaustive inventory.

## Preserved 2025 source evidence

Collected December 14, 2026. The dataset contains 77 unique VINs from 106 observations: 41 Navigator and 36 Navigator L vehicles across 31 states. All VIN check digits pass. Every retained vehicle is explicitly model year 2025 and gasoline; no 2024/2026 vehicles are retained. Reserve and Black Label are the 2025 trims. Jet Appearance and Black Label Special Edition are optional packages, not separate base trims.

## Sources and observation quality

- [Edmunds nationwide 2025 Navigator search](https://www.edmunds.com/lincoln/navigator/2025/for-sale/): 21 listing observations from a search index page marked crawled today. Includes VIN, price, mileage, location, and a short dealer description. Listings are linked to their VIN detail pages. Detailed dealer names are not supplied for every observation.
- [CARFAX 2025 Navigator search](https://www.carfax.com/Used-2025-Lincoln-Navigator_z40349) and [CARFAX 2025 Navigator L search](https://www.carfax.com/Used-2025-Lincoln-Navigator-L_z40350): 48 listing observations from search index pages marked crawled today. Search facets include neighboring years; records themselves were filtered strictly to 2025. CARFAX prices explicitly include dealer fees.
- [CarGurus nationwide search](https://www.cargurus.com/Cars/l-Used-2025-Lincoln-Navigator-c33850) plus ten geographically distributed search pages: 34 retained observations from direct HTTP 200 requests. Exact request URLs, timestamps, and applied source filters are in navigator-research.json. These source pages broaden the search to 2024–2026 even when the URL names 2025. The collector therefore retains only records whose structured ontology states 2025 and whose fuel field says Gasoline. CarGurus current asking price and disclosed price including fees remain separate fields.

Three additional live dealer observations corroborate the special-edition VINs at Mike Young Buick GMC, Starks Ford of Queens, and Imperial Ford. Their direct URLs, advertised prices, HTTP status, timestamps and VIN evidence are included as dealer entries in each row's sources. Starks advertises $98,340 while indexed Edmunds/CARFAX advertise $98,165, a $175 discrepancy; the primary price retains the existing lowest-observed-source convention. Fee treatment was not independently stated in the extracted dealer structured data and remains unknown rather than copied from an aggregator. See listing-validation.md for the complete checks.

Direct CARFAX, Edmunds, and Cars.com HTTP requests were denied with HTTP 403. Edmunds pagination also exposed older indexed pages, which were excluded rather than represented as current. This is a nationwide sample, not an exhaustive nationwide inventory. An observation means the source advertised the vehicle; selling-dealer availability is not independently guaranteed. Indexed observation dates and direct-fetch timestamps are kept separately. Dealer corroboration is recorded separately as dealer_verified_at; it does not change the primary observation's verification_method or verified_at.

## Deduplication and packages

Records merge on a normalized 17-character VIN. Source-specific prices and links are retained, and the primary price follows the existing app convention of the lowest observed asking price. A price difference between sources does not establish that the lower offer remains available or includes identical fees. One CarGurus vehicle, VIN 5LMJJ3LG7SEL02220, has no advertised asking price; its price remains null and must be excluded from price calculations.

Black Label Special Edition is explicitly stated by CARFAX for VINs 5LMJJ2TG6SEL04941, 5LMJJ3TG3SEL06782, and 5LMJJ3TG6SEL00328. Jet Appearance is explicitly stated in the Edmunds dealer description for VIN 5LMJJ2LG0SEL09813. Other package assignments remain unknown; wheel color or generic Appearance Package keywords were not used to infer packages.

Trim and package scope is supported by the [2025 Navigator trim comparison](https://www.edmunds.com/lincoln/navigator/2025/trims/) and [Lincoln dealer 2025 model overview](https://www.lincolnofenglewood.com/2025-lincoln-navigator.htm). The latter describes the Jet Appearance, Special Edition, Atmospheric, Enlighten, and Invitation offerings. No interior theme is assigned to a listing without vehicle-specific evidence.
