# Browser regression validation

Validated December 14, 2026 in Brave against the updated HTML served by a repository-scoped local HTTP server. The existing scanner backend was unavailable; its offline status was shown without blocking saved listings.

- Full app initialized with all original tabs and both SUV searches. Browser console inspection reported no errors.
- Cadillac displayed 1,028 listings. Selecting V-Series returned 145; adding Escalade ESV returned 72, with matching ESV V-Series titles. Reset restored all listings.
- Lincoln displayed 77 listings. Black Label Special Edition returned three; the Jet Appearance Package chip showed one.
- The desktop Navigator scatter chart visibly contained listing points. Market analysis reported 75 fitted listings.
- Selecting V-Series changed the Cadillac calculator's expected ask from $113,500 to $182,500. Selecting Black Label changed the Lincoln calculator from $73,500 to $88,000. Each category retained one selected radio option. Lincoln correctly omitted a future projection without 2024 comparables.
- Desktop and mobile screenshots were inspected. At a 390-by-844 viewport override, navigation and cards wrapped, the settled document width matched its 375-pixel client width, and the chart fit a 305-pixel content width. Listings retained their horizontal scrolling container. The viewport override was reset afterward.

This is a UI smoke check of the saved data and controls; it does not establish current dealer availability or exercise the absent scanner service.
