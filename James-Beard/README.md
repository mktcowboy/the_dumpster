# James Beard Restaurant & Chef Awards

Unofficial Obsidian-style interactive graph of public James Beard Foundation Restaurant & Chef award results.

The graph lives in [`restaurant-chef/`](./restaurant-chef/). [`index.html`](./index.html) redirects there, so `James-Beard/` and `James-Beard/restaurant-chef/` both open it.

Open locally with any static server from this folder (JSON is loaded via `fetch`):

```bash
python3 -m http.server 8080
```

`restaurant-chef/` is self-contained: its page (`index.html` + `data/awards.json`), the source CSV in `raw/`, and its build script in `scripts/`. Relative paths only — works under GitHub Pages subpaths. Publishing notes are in [`docs/PUBLISH.md`](./docs/PUBLISH.md).

**Attribution:** Award names/results are trademarks of the James Beard Foundation. Primary data via [cjwinchester/james-beard](https://github.com/cjwinchester/james-beard) from the official search-past-awards page.
