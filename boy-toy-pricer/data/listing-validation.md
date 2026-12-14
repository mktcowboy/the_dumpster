# Listing accuracy audit

## Follow-up: expanded Navigator years

The current integrated Navigator snapshot contains 615 unique checksum-valid VINs:
77 from 2025, 211 from 2026 and 327 from 2027. The original 2025 evidence remains
unchanged. All source records pass the importer scope/numeric/VIN-year checks;
both body lengths and all three 2026/2027 trims are present. Source-specific
drivetrains include 2027 RWD; no blanket 4WD assumption is applied.

An independent follow-up sampled one newly collected VIN from each of the twelve
year/body/trim combinations and re-fetched its saved search URL. Eight requests
returned HTTP 200 and exactly matched VIN, year, body, trim, gasoline fuel,
drivetrain, asking price and mileage. Four requests timed out at the 18-second
limit and remain uncorroborated by this second fetch. The original successful
collection observations remain retained. Exact results, source links and check
time are in `navigator-new-years-validation.json`; a timeout is not reported as
a successful validation or evidence that the vehicle is unavailable.

Four 2027 dealer observations additionally carry explicit vehicle-specific package
evidence, including Atmospheric Special Edition. Dealer fee/incentive disclosures
remain attached to source offers. Nationwide sampling and dealer availability
limitations continue to apply. The earlier audit sections below describe the
previous 2025-only Navigator snapshot and earlier Cadillac collection stages.

Performed 2026-12-14T17:44:55.334Z. The audit examined the saved research snapshots independently of their collectors. It did not change either research dataset.

## Cadillac spot checks from the earlier 785-row snapshot

Selected 23 VINs across 2025, 2026, and 2027; Escalade and Escalade ESV; all six 2025 trims; 2026 base/Luxury/Platinum Luxury/V-Series; and 2027 Platinum Luxury/V-Series. Direct detail requests returned HTTP 403 for all 23; three representative detail URLs were also unavailable through the web reader. The fallback re-fetched each selected VIN’s saved CarGurus search URL over HTTP 200 and compared its structured state.

All 23 VIN/year/body/fuel/asking-price/mileage comparisons matched the saved records. V-Series ESV bodies are normalized from source model Escalade-V plus trim ESV 4WD. A missing source price and saved null price count as the same unknown value. These checks corroborate source data; they do not establish dealer availability.

Search-source comparison requests completed between 2026-12-14T17:43:29.962Z and 2026-12-14T17:43:30.326Z.

| VIN | Year / body / saved trim | Asking price | Miles | Source | Result |
| --- | --- | ---: | ---: | --- | --- |
| 1GYS8ARL9SR220850 | 2025 Escalade Luxury | $75,564 | 40,786 | [CarGurus search](https://www.cargurus.com/Cars/l-Used-2025-Cadillac-Escalade-Luxury-RWD-t112422) | matched |
| 1GYS8BRL1SR191298 | 2025 Escalade Premium Luxury | $89,995 | 8,380 | [CarGurus search](https://www.cargurus.com/Cars/l-Used-2025-Cadillac-Escalade-Premium-Luxury-RWD-t112424) | matched |
| 1GYS8DRL4SR103694 | 2025 Escalade Premium Luxury Platinum | $99,808 | 21,985 | [CarGurus search](https://www.cargurus.com/Cars/l-Used-2025-Cadillac-Escalade-Premium-Luxury-Platinum-RWD-t112420) | matched |
| 1GYS8ERL0SR185266 | 2025 Escalade Sport | $88,700 | 10,905 | [CarGurus search](https://www.cargurus.com/Cars/l-Used-2025-Cadillac-Escalade-Sport-RWD-t112426) | matched |
| 1GYS8GRL0SR416274 | 2025 Escalade Sport Platinum | $103,995 | 26,207 | [CarGurus search](https://www.cargurus.com/Cars/l-Used-2025-Cadillac-Escalade-Sport-Platinum-RWD-t112418) | matched |
| 1GYS9HR90SR110148 | 2025 Escalade V-Series | $157,219 | 9,365 | [CarGurus search](https://www.cargurus.com/Cars/l-Used-2025-Cadillac-Escalade-V-4WD-t112437) | matched |
| 1GYS9JRL3SR276182 | 2025 Escalade ESV Luxury | $89,500 | 14,419 | [CarGurus search](https://www.cargurus.com/Cars/l-Used-2025-Cadillac-Escalade-ESV-Luxury-4WD-t112427) | matched |
| 1GYS8KRL3SR145603 | 2025 Escalade ESV Premium Luxury | $89,992 | 25,190 | [CarGurus search](https://www.cargurus.com/Cars/l-Used-2025-Cadillac-Escalade-ESV-Premium-Luxury-RWD-t112432) | matched |
| 1GYS9MRL0SR129271 | 2025 Escalade ESV Premium Luxury Platinum | $100,291 | 20,740 | [CarGurus search](https://www.cargurus.com/Cars/l-Used-2025-Cadillac-Escalade-ESV-Premium-Luxury-Platinum-4WD-t112435) | matched |
| 1GYS9NRL0SR100116 | 2025 Escalade ESV Sport | $103,722 | 1,924 | [CarGurus search](https://www.cargurus.com/Cars/l-Used-2025-Cadillac-Escalade-ESV-Sport-4WD-t112429) | matched |
| 1GYS8RRL4SR131461 | 2025 Escalade ESV Sport Platinum | $95,999 | 45,571 | [CarGurus search](https://www.cargurus.com/Cars/l-Used-2025-Cadillac-Escalade-ESV-Sport-Platinum-RWD-t112434) | matched |
| 1GYS9SR90SR158603 | 2025 Escalade ESV V-Series | $157,427 | 10,245 | [CarGurus search](https://www.cargurus.com/Cars/l-Used-2025-Cadillac-Escalade-V-ESV-4WD-t112438) | matched |
| 1GYS9AKL0TR300482 | 2026 Escalade 4WD | $97,010 | 4,992 | [CarGurus search](https://www.cargurus.com/Cars/l-Used-2026-Cadillac-Escalade-4WD-t116747) | matched |
| 1GYS8BKL0TR465926 | 2026 Escalade Luxury | $100,599 | 2,109 | [CarGurus search](https://www.cargurus.com/Cars/l-Used-2026-Cadillac-Escalade-Luxury-RWD-t116746) | matched |
| 1GYS9DKL0TR396437 | 2026 Escalade Platinum Luxury | Unknown | 2,755 | [CarGurus search](https://www.cargurus.com/Cars/l-Used-2026-Cadillac-Escalade-Platinum-Luxury-4WD-t116750) | matched |
| 1GYS9HK90TR368214 | 2026 Escalade V-Series | $187,034 | 21 | [CarGurus search](https://www.cargurus.com/Cars/l-Used-2026-Cadillac-Escalade-V-4WD-t116764) | matched |
| 1GYS9JKL2TR262866 | 2026 Escalade ESV 4WD | $102,995 | 477 | [CarGurus search](https://www.cargurus.com/Cars/l-Used-2026-Cadillac-Escalade-ESV-4WD-t116757) | matched |
| 1GYS8KKL0TR143304 | 2026 Escalade ESV Luxury | $93,995 | 18,416 | [CarGurus search](https://www.cargurus.com/Cars/l-Used-2026-Cadillac-Escalade-ESV-Luxury-RWD-t116759) | matched |
| 1GYS8JKL6TR143298 | 2026 Escalade ESV RWD | $95,987 | 9,060 | [CarGurus search](https://www.cargurus.com/Cars/l-Used-2026-Cadillac-Escalade-ESV-RWD-t116756) | matched |
| 1GYS9SK90TR393272 | 2026 Escalade ESV V-Series | $177,134 | 204 | [CarGurus search](https://www.cargurus.com/Cars/l-Used-2026-Cadillac-Escalade-V-ESV-4WD-t116765) | matched |
| 1GYS9HK90VR135694 | 2027 Escalade V-Series | $180,120 | 14 | [CarGurus search](https://www.cargurus.com/Cars/l-Used-2026-Cadillac-Escalade-V-c34299) | matched |
| 1GYS9MKL0VR137577 | 2027 Escalade ESV Platinum Luxury | $134,005 | 5 | [CarGurus search](https://www.cargurus.com/Cars/l-Used-2027-Cadillac-Escalade-ESV-Platinum-Luxury-4WD-t120483) | matched |
| 1GYS9SK90VR186349 | 2027 Escalade ESV V-Series | $183,808 | 4 | [CarGurus search](https://www.cargurus.com/Cars/l-Used-2026-Cadillac-Escalade-V-c34299) | matched |

The preceding 23 comparisons and 785-row invariant checks were performed on the earlier research snapshot. Final-snapshot checks are recorded below; the earlier comparisons remain useful source evidence and are not represented as fresh dealer checks.

## Cadillac trim normalization finding

The audited snapshot contained 33 records with 2026 trim equal to only 4WD or RWD (27 and 6 respectively). These source labels represent the base Escalade 1SA and must normalize to Base/1SA while preserving drivetrain separately. They must not normalize to Luxury, which is a higher 2026 trim. Evidence: [Cadillac 2026 model page](https://www.cadillac.com/suvs/preceding-year/escalade), [Edmunds 2026 trim comparison](https://www.edmunds.com/cadillac/escalade/2026/trims/), and [Cars.com 2026 body-style specification list](https://www.cars.com/research/cadillac-escalade-2026/specs/). The collector/integration owner was notified. The final snapshot now normalizes those labels to Base and has zero drivetrain-only trim values.

## Lincoln scope and package checks

The saved Lincoln snapshot has 77 unique VINs, all 2025 gasoline Navigator or Navigator L, with Reserve or Black Label base trims; zero checksum failures, duplicates, or scope violations. One undisclosed price remains null. Indexed source observations remain labeled indexed_search_page; their retrieval timestamps do not imply direct dealer verification.

Three special-edition vehicles received additional independent dealer-page checks via direct HTTP 200 at 2026-12-14T17:44:06.845Z–2026-12-14T17:44:07.528Z:

| VIN | Dealer page evidence | Saved/source price comparison | Package finding |
| --- | --- | --- | --- |
| 5LMJJ2TG6SEL04941 | [Mike Young Buick GMC](https://www.mikeyoung.com/used-Frankenmuth-2025-Lincoln-Navigator-Black%2BLabel-5LMJJ2TG6SEL04941) JSON-LD confirms VIN, 2025, Navigator, premium unleaded and $85,309 | Dealer $85,309 equals CARFAX fee-inclusive source. Edmunds $84,995 excludes undisclosed fees; difference $314. | CARFAX indexed description explicitly states Special Edition Package. Dealer HTML corroborates 24-inch ebony wheels and two-tone roof but does not explicitly name the package; package classification relies on the CARFAX statement. |
| 5LMJJ3TG3SEL06782 | [Starks Ford of Queens](https://www.starksfordofqueens.com/used/Lincoln/2025-Lincoln-Navigator-L-for-sale-queens-new-york-a0e46807ac1828a5426f66e10a55a225.htm) JSON-LD confirms VIN, 2025, Navigator L, gasoline, 10,574 miles and in-stock offer | Dealer $98,340 versus indexed Edmunds/CARFAX $98,165; $175 discrepancy retained as source difference, not silently reconciled. | Dealer HTML explicitly names Black Label Special Edition Package. |
| 5LMJJ3TG6SEL00328 | [Imperial Ford](https://www.imperialfordmilford.com/used/Lincoln/2025-Lincoln-Navigator-L-16f68d84ac181fb201976db064dfd009.htm) JSON-LD confirms VIN, 2025, Navigator L, premium unleaded, 34,710 miles and in-stock offer | Dealer $86,467 equals CARFAX saved/source price. | Dealer HTML explicitly names Black Label Special Edition Package. |

The fourth package assignment, Jet Appearance on VIN 5LMJJ2LG0SEL09813, is explicitly stated in the Edmunds dealer description; it is not inferred from wheel appearance. Old indexed dealer prices seen in search results were not substituted for current snapshot prices. Lowest observed asking prices remain the existing methodology, with fee-inclusive amounts stored separately; cross-source discrepancies and incomplete availability validation remain visible limitations.

## Final snapshot checks

Performed 2026-12-14T17:49:38.975Z. Final Cadillac snapshot: 1028 rows; 0 duplicate VINs; 0 VIN-checksum failures; 0 out-of-scope model years; 0 non-gasoline records; 0 invalid body/model labels; 0 drivetrain-only trim values; 57 normalized Base records. 44 undisclosed asking prices remain null and are excluded from price calculations.

Final Lincoln snapshot: 77 rows; 0 duplicate VINs; 0 VIN-checksum failures; 0 scope violations; 1 undisclosed asking price; 3 separately labeled live dealer sources.

Five newly added Cadillac VINs were independently re-fetched from their saved search URLs at 2026-12-14T17:49:11.203Z–2026-12-14T17:49:11.368Z. Every request returned HTTP 200. VIN, year, normalized model/body, gasoline fuel, drivetrain, asking price, and mileage matched on all five. Base normalization was separately checked against the source RWD label and OEM/Edmunds evidence above. These search-state checks supplement the original 23-VIN audit; direct Cadillac dealer availability remains unverified.

| VIN | Year / body / trim | Asking price | Miles | Source | Result |
| --- | --- | ---: | ---: | --- | --- |
| 1GYS8MKL0TR460074 | 2026 Escalade ESV Platinum Luxury | $126,690 | 9 | [CarGurus search](https://www.cargurus.com/Cars/l-Used-2026-Cadillac-Escalade-ESV-Platinum-Luxury-RWD-t116761) | matched |
| 1GYS8EKL0VR171253 | 2027 Escalade Sport | $112,905 | 0 | [CarGurus search](https://www.cargurus.com/Cars/l-Used-2027-Cadillac-Escalade-Sport-RWD-t120478) | matched |
| 1GYS8AKL0TR434251 | 2026 Escalade Base | $89,667 | 5,611 | [CarGurus search](https://www.cargurus.com/Cars/l-Used-2026-Cadillac-Escalade-RWD-t116744) | matched |
| 1GYS8DKL2TR460769 | 2026 Escalade Platinum Luxury | $121,990 | 8 | [CarGurus search](https://www.cargurus.com/Cars/l-Used-2026-Cadillac-Escalade-Platinum-Luxury-RWD-t116751) | matched |
| 1GYS8KKL0VR116963 | 2027 Escalade ESV Luxury | $108,284 | 2,000 | [CarGurus search](https://www.cargurus.com/Cars/l-Used-2027-Cadillac-Escalade-ESV-Luxury-RWD-t120480) | matched |
