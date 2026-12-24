# Annual Best-Of Lists (2024–2026)

Standalone multi-year HTML directory ([`index.html`](index.html)) with year tabs (**2026**, **2025**, **2024**) and two views per year:

- **Lists**: published best-of lists with topic, outlet, source type, and a checked link.
- **Master list**: every work named in those lists, merged by category and ranked by outlet count, with links back to the lists that name it. Each title opens a public info page for that work.

2026 has 449 lists and 7,041 ranked titles. 2025 has 202 lists and 3,533 titles. 2024 has 199 lists and 3,553 titles.

## Rebuild

From this folder:

```bash
python3 build_combined.py
```

`build_combined.py` reads `lists.csv` and `master_rank.json` from `best-of-2026/`, `best-of-2025/`, and `best-of-2024/`, inlines the shared styles from `scripts/bestof_assets/hub_style.css`, and writes `index.html`. Master-list titles are linked through `scripts/bestof_links.py`. Each year folder retains its own source data (`lists.csv`, `items.json`, `manual.json`, `custom.py`, `MASTER.md`, and `master_rank.json`) and its `build_master.py` / `extract_lists.py` wrappers. To refresh a year's `MASTER.md`, run `python3 build_master.py MASTER.md` in that year folder.
