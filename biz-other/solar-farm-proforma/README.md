# Solar Farm Proforma — Wichita Falls, TX

Interactive 30-year financial proforma for a hypothetical 1,000-acre greenfield
utility-scale solar farm near Wichita Falls, Texas (ERCOT/Oncor). Built
October 12, 2026; revised November 29, 2026 after a second numbers check.

- `solar-farm-proforma.html` — self-contained page: explainer on solar farm
  economics plus an after-tax proforma with editable assumptions (sliders),
  a return profile under three tax views, a line-by-line 30-year statement
  (every revenue, cost, debt and tax line), an assumption audit, and a CSV
  download of the full statement.
- `solar-farm-proforma-v2.html` — a decision-first companion model. It reduces
  the interactive inputs to the main investment drivers, uses a transparent
  net-ITC proxy and simple level debt, and adds a PPA-price × EPC-cost stress
  table. It deliberately excludes income taxes and detailed debt/tax mechanics;
  use V1 for those audit-level views. (Not changed in the Nov 29 revision.)

## Base case (revised Nov 29, 2026)

- 149 MWdc single-axis tracking (~115 MWac)
- $174.5M project cost ($1.17/Wdc incl. interconnection and 3% development/IDC)
- $14.3M year-1 revenue (275 GWh after 3% curtailment, $52/MWh PPA, 2%/yr escalator)
- Year-1 EBITDA $7.7M; year-1 property tax $1.37M
- After tax, sponsor using the tax losses: **4.4% unlevered / 3.5% levered IRR**;
  standalone project (NOLs carried forward): 3.6% / 2.2%; pre-tax: 4.2% / 2.7%
- Debt sculpted to 1.30x DSCR on cash available for debt service (~$68M);
  100% bonus depreciation worth ~$31M of year-1 tax if the sponsor can use it
- An 8% levered return (sponsor uses losses) needs a ~$59/MWh PPA with the 2%
  escalator, ~$72 with no ITC, or ~$78 on a flat 15-year PPA — against a last
  published ERCOT solar P25 of $49 (Q4 2025)

## What the Nov 29 revision changed

1. **Merchant price is now in today's dollars.** The $30/MWh default used to
   apply as a nominal price in year 26 (≈$18 in 2026 money), even though it was
   benchmarked to ERCOT's 2024 real-time average of $31.91
   ([Potomac Economics, 2024 State of the Market](https://www.ercot.com/files/docs/2025/06/19/6.1-Independent-Market-Monitor-IMM-2024-State-of-the-Market-Report.pdf)).
   It now escalates 2%/yr from year 1 (≈$49 in year 26). The post-PPA tail goes
   from about −$2.8M to +$1.9M EBITDA a year.
2. **Unabated property tax is per kWac.** The $14.3/kW proxy comes from the
   350 MW Lucy Solar project in Concho County (~$5M/yr). The source doesn't say
   AC or DC, but its ~926 GWh/yr is only plausible on 350 MWac (30% capacity
   factor) ([Construction Review Online, Jan 28, 2026](https://constructionreviewonline.com/construction-begins-on-524m-350mw-lucy-solar-project-in-texas/)).
   Year-1 property tax falls from $1.69M to $1.37M. The Wichita County PILOT
   ($2.0/kW) stays per kWdc; its basis is unconfirmed.
3. **Maintenance reserve and true DSCR.** The year-13 inverter replacement
   (~$2.5M) is now pre-funded in equal deposits over years 1–12, and debt is
   sculpted and DSCR measured on cash available for debt service rather than
   EBITDA. Before, year-13 cash covered debt service only 0.93×.
4. **Text corrections.** The ITC pays for about a quarter of the plant (25–27%),
   not "roughly a third". The tracker premium in the model's own Wood Mackenzie
   prices is ~$0.11/W ($1.06 vs. $0.95), shown alongside the $0.15–0.35/W
   project-level range. ~13 months remain to the Dec 31, 2027 placed-in-service
   deadline. The first-year degradation step is now stated as already netted
   into the year-1 yield.
5. **New market data.** LevelTen's Q3 2026 continental solar index rose 4.9% to
   $64.23/MWh, mainly on the Section 232 solar tariffs announced in August 2026,
   which take effect in December 2026 and could raise imported module prices by
   more than 40% ([Mercom, Oct 23, 2026](https://mercomindia.com/solar-ppa-prices-rise-6-yoy-in-north-america-fall-4-in-europe)).
   Added to the price chart and the sensitivity table, with a note that the
   $1.06/W build cost predates those tariffs. Mercom labels the $64.23 a P25,
   but its 4.9% rise matches the $61.40 Q2 figure pv magazine calls the average
   ([pv magazine USA, Jul 27, 2026](https://pv-magazine-usa.com/2026/07/27/solar-ppa-prices-dip-in-q2-while-wind-climbs-as-july-4-tax-credit-deadline-looms-reports-levelten/)),
   so the page flags the labeling conflict.

Re-checked and unchanged: the 6.25% debt rate (30-day SOFR ≈ 3.92% plus
175–275 bps; [FRED](https://fred.stlouisfed.org/series/SOFR30DAYAVG)), the 2026
§45Y PTC of 3.1¢/kWh
([EY, Sep 9, 2026](https://taxnews.ey.com/news/2026-1921-inflation-adjustments-released-for-certain-2026-irc-section-45y-tax-credits)),
the $1.06/W tracking price as the latest published
([pv magazine, Sep 24, 2026](https://www.pv-magazine.com/2026/09/24/u-s-solar-system-pricing-rises-for-utility-and-commercial-projects-as-residential-costs-decline/)),
and the decommissioning-bond deadline of the 20th anniversary
([Tex. Util. Code ch. 302](https://statutes.capitol.texas.gov/Docs/UT/htm/UT.302.htm)).

## What the Oct 12 audit changed

Added federal income tax, 100% bonus depreciation and MACRS, NOL rules, ITC on
eligible basis only, school-district property tax (not covered by a county
Ch. 312 PILOT), a depreciating appraisal value, curtailment, development costs,
sculpted debt with fees and a reserve, decommissioning, and the Texas franchise
tax. Flagged but unchanged: the PPA escalator (flat PPA = deal never pays
back), 25-year PPA term (15 years also fails), and the $52/MWh price.

## Sources

Key sources embedded on the page: Wood Mackenzie/SEIA (Q2 2026 capex via
pv magazine), LevelTen PPA index (via pv magazine USA and Mercom), NREL,
Berkeley Lab, Global Solar Atlas, Texas Comptroller (Ch. 312, franchise tax),
law-firm OBBBA summaries (bonus depreciation, MACRS), EIA (ERCOT curtailment),
SEIA (ITC/PTC), Construction Review Online (Lucy Solar), FRED (SOFR), EY (2026 PTC).

## Open questions

Flagged on the page: ERCOT-specific $/kW interconnection benchmark, any 2026
ERCOT solar PPA price, the AC/DC basis of both property-tax precedents, the
site's actual school district and appraisal schedule, solar MACRS class life
after OBBBA, loss usability for the actual investor, energy-community status,
and how far the Section 232 tariffs push build costs.
