# Escalade listing collection

Collected December 14, 2026 from live public CarGurus nationwide model/year/trim search HTML and two dealer pages. The JSON records each request URL and UTC fetch time. `source_observed_at: null` means the publisher does not disclose a listing observation timestamp; retrieval time must not be interpreted as a dealer-confirmed availability check.

Run from the repository root:

```sh
node boy-toy-pricer/data/collect-escalade.cjs
```

The collector requests all 22 CarGurus trim/drivetrain entities for 2025 and 2026, and the 2027 Escalade entities, including both V-Series wheelbases. It reads structured listing tiles from the site's embedded JSON. Model-year landing pages may broaden their searches to adjacent years, so every row is independently filtered to 2025+ Cadillac Escalade, Escalade ESV or Escalade-V, explicitly gasoline, with a valid 17-character VIN and North American VIN checksum. Escalade-V ESV listings map to Escalade ESV/V-Series; short-wheelbase V listings map to Escalade/V-Series. RWD/4WD/AWD and mileage in miles are normalized. CarGurus asking price is retained separately from its price including disclosed dealer fees. Duplicate VINs appear once.

The resulting snapshot has 1,028 vehicles across 44 US states. This is a nationwide **sample**, not exhaustive inventory. CarGurus first-page model/trim searches generally return 24 vehicles. Both `offset` and `pageNumber` query parameters were tested and ignored by the source. The JSON source records retain reported result/page counts; these counts must not be represented as the number of verified listings collected. No electric Escalade IQ/IQL or non-gasoline row is included.

Forty-four listings have no published numeric asking price and seventeen have no published numeric mileage (three have neither). These values remain null rather than invented zeroes. Pricing charts and regression inputs must continue excluding unavailable numeric fields. A public dealer display name that collides with repository privacy fingerprints is rendered as “Dealer (see listing)”; its VIN, numeric facts and source link remain intact.

Trim labels stay specific to model year. 2025 has Luxury, Premium Luxury, Sport, Premium Luxury Platinum, Sport Platinum and V-Series. For 2026, source trims containing only RWD/4WD map to Base (1SA), alongside Luxury, Sport, Platinum Luxury, Platinum Sport and V-Series. 2027 has Luxury, Sport, Platinum Luxury, Platinum Sport and V-Series. These changes are supported by [Edmunds' 2026 trim guide](https://www.edmunds.com/cadillac/escalade/2026/trims/), [Cadillac's 2026 model page](https://www.cadillac.com/suvs/preceding-year/escalade), and [Cars.com's December 2026 coverage of 2027 pricing](https://www.cars.com/articles/how-much-is-the-2027-cadillac-escalade-531801/).

Independent live dealer checks:

- [Peake BMW, VIN 1GYS8DRL4SR103694](https://peakebmw.com/inventory/Used-2025-Cadillac-Escalade-RWD_4dr_Premium_Luxury_Platinum-1GYS8DRL4SR103694): live JSON-LD confirms 2025 Escalade Premium Luxury Platinum RWD, 21,985 miles, and $100,244 selling price including the document fee. This matches CarGurus' $99,808 base/$100,244 with fees. Both links are preserved on the single VIN row.
- [Cadillac of Bellevue, VIN 1GYS9SK91TR122107](https://www.seedrivesmile.com/used-Bellevue-2026-Cadillac-Escalade%2BESV-V%2BSeries-1GYS9SK91TR122107): dealer vehicle JSON-LD plus displayed mileage/price confirms 2026 Escalade ESV V-Series, gasoline, 18,034 miles, $172,995 starting price/$173,195 including the $200 document fee. The current page supersedes older indexed mileage of 18,026.

Existing Car Pricer sources were also checked: Cars.com direct collection returned HTTP 403; CarGurus supplied accessible additional nationwide inventory. Search-index price snippets were not imported as current prices. Dealer feeds and marketplaces can disagree or lag; the snapshot identifies prices as advertised listings and preserves source-specific fee amounts.
