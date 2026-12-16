# Car Pricer scope

- Navigator and Navigator L cover model years 2025–2027. Keep collector scope,
  importer limits, search URLs, tab labels, and year-filter/chart regression checks
  aligned; the earlier 2025-only limit no longer applies.
- Preserve the source drivetrain. The 2027 Navigator offers RWD as well as 4WD;
  do not carry forward a blanket 4WD assumption from earlier model years.
- Chart legend year selections must update shared listing filters, not only
  Chart.js dataset visibility. Verify actual table rows, summaries, and reset
  behavior together with spec chips after a year is hidden or restored.
- Weekly listing refreshes must run as deterministic scheduled scripts without
  AI calls or recurring chat execution. Cover every car tab, preserve original
  freshness dates on failed collection, and verify public publication rather
  than assuming a GitHub Actions commit triggers a Pages build.
