# After-tax take-home by state, 2026

Interactive US map and deep dive on after-tax take-home pay for a W-2 earner in all 50 states
and DC: federal income tax, FICA, state and local income tax, state payroll programs
(disability / paid family and medical leave), property tax and sales tax.

Interactive Page: [After-tax take-home by state, 2026](https://cursor.com/canvas/store-0e32c3b6-ee27-4164-a689-accc8de802c3/980f2eab-d0d1-437f-8ba0-8b54321ca512)

Open `index.html` directly in a browser. It is a standalone copy of the Page with the data
embedded and no network requests: sliders for income ($30k–$1M), filing status (single / married
jointly), own vs rent, home value, taxable-spending share, and a local-income-tax setting
(exclude / state average / largest city). The choropleth map toggles between take-home,
total effective tax rate and state + local dollars; hovering shows a state's breakdown and
clicking pins it. Below are top/bottom-10 rankings, a stacked bar of state and local tax
components per state, a take-home ranking of all states, a three-state comparison (effective
rate vs income curve and side-by-side breakdown), key takeaways, a sortable all-states table,
state notes, method and sources. Dark/light toggle in the header.

## Files

- `index.html` – standalone interactive report (built; works offline).
- `after-tax-takehome.canvas.tsx` – source of the interactive Page (grok/canvas kit). Also the
  single source of the tax data, calculation engine and map geometry.
- `template.html` – layout, styles and chart code for the standalone page, with a `/*CORE*/` slot.
- `build.py` – extracts the data/engine/map block from the canvas source, transpiles it with
  esbuild (`npx esbuild`) and injects it into `template.html` to produce `index.html`.
- `tax-data.json` / `tax-data.csv` – embedded data for all 51 jurisdictions: brackets (single and
  MFJ), standard deductions, exemptions, credits, effective property tax rate, combined sales tax
  rate, local income tax averages and largest-city rates, employee payroll programs, notes,
  data years and sources.
- `results-default-scenario.csv` – computed results at the defaults ($100k single, own a $350k
  home, 35% taxable spending, local tax at state average), ranked by take-home.
- `shots/` – screenshots of the standalone page (dark and light).

## Rebuild

```sh
python3 build.py      # regenerate index.html from after-tax-takehome.canvas.tsx + template.html
```

## Defaults and headline result

At $100k single, owning a $350k home, 35% of income spent on taxable goods, local income tax at
the state average:

| | State | Take-home |
| --- | --- | --- |
| Top 1 | Wyoming | $75,379 |
| Top 2 | Alaska | $74,995 |
| Top 3 | Nevada | $74,546 |
| Bottom 3 | New Jersey | $65,498 |
| Bottom 2 | New York | $64,738 |
| Bottom 1 | Illinois | $64,659 |

Federal income tax plus FICA is $20,820 everywhere, so the whole $10.7k best-to-worst gap is
state and local.

## Data years

- Federal brackets and standard deduction, state income tax, sales tax, payroll programs: tax year 2026.
- Property tax: ACS 2024 effective rates on owner-occupied housing (Tax Foundation 2026 edition).
- Local income tax state averages: 2023 data (latest in the Tax Foundation footnote).

## Assumptions and caveats

- Take-home = gross − federal income − FICA − state income − local income − payroll programs − property − sales.
- Wage income only, no dependents, under 65. Everyone takes the standard deduction (federal
  $16,100 single / $32,200 joint); SALT itemizing and the $40,000 SALT cap are not modeled.
- Federal: Social Security 6.2% to $184,500; Medicare 1.45% + 0.9% over $200,000 single /
  $250,000 joint. Credits and the OBBBA tip/overtime/senior deductions are ignored.
- Married filing jointly treats income as one combined wage.
- State approximations: NY benefit recapture, CT phase-out and recapture, WI 2026 sliding-scale
  deduction thresholds (estimated from 2025), Oregon's federal-tax subtraction cap, Utah credit
  thresholds (2025). Alabama's federal tax deduction is included; Missouri's partial one is not.
- Property tax = home value × statewide effective rate; renters pay none directly here.
- Sales tax = gross income × taxable-spending share × combined rate; grocery exemptions and
  excise taxes are not modeled, and a fixed share overstates spending at high incomes.
- Washington's capital gains tax is noted but not modeled (wages only).

## Sources

- Tax Foundation, [State Individual Income Tax Rates and Brackets, 2026](https://taxfoundation.org/data/all/state/state-income-tax-rates-2026/)
- Tax Foundation, [State and Local Sales Tax Rates, 2026](https://taxfoundation.org/data/all/state/sales-tax-rates/)
- Tax Foundation / US Census ACS, [Property Taxes by State and County](https://taxfoundation.org/data/all/state/property-taxes-by-state-county/)
- Tax Foundation, [Local Income Taxes: A Primer](https://taxfoundation.org/research/all/state/local-income-taxes-2023/)
- IRS, [Tax inflation adjustments for tax year 2026](https://www.irs.gov/newsroom/irs-releases-tax-inflation-adjustments-for-tax-year-2026-including-amendments-from-the-one-big-beautiful-bill)
- SSA, [Contribution and benefit base](https://www.ssa.gov/oact/cola/cbb.html)
- Sun Life / FullscopeRMS, [State of the States: PFML, Q1 2026](https://www.fullscoperms.com/content/dam/sunlife/regional/usa/documents/state-of-the-states-pfml-q1-2026.final.pdf)
- Washington ESD, [Paid Leave premiums](https://paidleave.wa.gov/estimate-your-paid-leave-payments/); New York State, [Paid Family Leave cost](https://paidfamilyleave.ny.gov/cost); California EDD, [Payroll tax rates](https://edd.ca.gov/en/payroll_taxes/rates_and_withholding/)
