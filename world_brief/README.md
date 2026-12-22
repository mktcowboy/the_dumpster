# The World Brief

A weekly, country-by-country world news brief. This folder is the public staging copy.

## The index

[`index.html`](index.html) is a self-contained, searchable hub of every stored edition. It uses the same visual system as the HTML Hub design model (cream page, Libre Caslon Display / Newsreader / Inter, light and dark themes, search, filters, and a country tree). Source links open in a new tab.

- **line** = country, plus a World at a Glance line
- **topic** = edition week (for example `Nov 6–13`)
- **kind** = Story, Glance, Watch, or Figure

The country list, search, and filters are JavaScript-driven. With JavaScript off, a short note is shown instead of the list.

The Friday pipeline also writes a newspaper-style cumulative archive and a this-week-only file; those stay in the local workspace. The hub is the file published here.

## Rebuild

```sh
# After the editorial review pass:
scripts/run.sh finish YYYY-MM-DD
```

That stores `data/editions/YYYY-MM-DD.json` and rebuilds `world-brief-hub.html` (copy it over `index.html` when publishing). To rebuild only the hub from stored editions:

```sh
python3 scripts/render_hub.py index.html
```

See [SPEC.md](SPEC.md) for sources, quotas, and the full pipeline.
