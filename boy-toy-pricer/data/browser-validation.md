# Browser regression validation

## Follow-up: Navigator 2025–2027 and synchronized filters

Verified in the in-app browser on December 14, 2026 against the updated local
artifact. Navigator now renders 615 listing rows with year summaries of
2025: 77, 2026: 211 and 2027: 327. Premiere, Reserve, Black Label and confirmed
special-edition chips are visible, including Atmospheric Special Edition.

For Cadillac, combining 4WD, Escalade ESV and exclusion of 2025 produced exactly
201 table rows, all model year 2026 or 2027; the filter count and year-summary
count both read 201. The chart legend retained a struck-through 2025 entry.

A direct canvas-legend click excluding Navigator 2026 narrowed the table to
327 model-year-2027 rows, matching both displayed counts and summaries. Adding
Navigator L narrowed it to 150 rows, all Navigator L and all 2027. Reset filters
restored all 615 rows. The Show years buttons use the same state and provide a
keyboard-accessible equivalent. The live canvas test was performed with the
browser visible so Chart.js animation-frame event handling was active.

No browser console errors were reported. Fifteen automated regression groups
also pass, covering legend hide/reinclude, persistence through spec/range changes,
unknown years, reset, table contents, summary counts and chart datasets. The
earlier smoke report below concerns the preceding 77-row Navigator snapshot.

Validated December 14, 2026 in Brave against the updated HTML served by a repository-scoped local HTTP server. The existing scanner backend was unavailable; its offline status was shown without blocking saved listings.

- Full app initialized with all original tabs and both SUV searches. Browser console inspection reported no errors.
- Cadillac displayed 1,028 listings. Selecting V-Series returned 145; adding Escalade ESV returned 72, with matching ESV V-Series titles. Reset restored all listings.
- Lincoln displayed 77 listings. Black Label Special Edition returned three; the Jet Appearance Package chip showed one.
- The desktop Navigator scatter chart visibly contained listing points. Market analysis reported 75 fitted listings.
- Selecting V-Series changed the Cadillac calculator's expected ask from $113,500 to $182,500. Selecting Black Label changed the Lincoln calculator from $73,500 to $88,000. Each category retained one selected radio option. Lincoln correctly omitted a future projection without 2024 comparables.
- Desktop and mobile screenshots were inspected. At a 390-by-844 viewport override, navigation and cards wrapped, the settled document width matched its 375-pixel client width, and the chart fit a 305-pixel content width. Listings retained their horizontal scrolling container. The viewport override was reset afterward.

This is a UI smoke check of the saved data and controls; it does not establish current dealer availability or exercise the absent scanner service.
