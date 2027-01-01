# Journal seed data

Bundled files are compact samples so the API can run without Supabase:

- `scimagojr-2024-sample.csv` — SCImago Journal Rank extract (semicolon-delimited)
- `doaj-sample.csv` — DOAJ journal extract (comma-delimited)

For a production index, download the current dumps and seed Postgres:

```bash
# SCImago: download the yearly CSV from https://www.scimagojr.com/journalrank.php
# DOAJ:
python scripts/seed_journals.py --download-doaj --doaj data/doaj.csv --scimago /path/to/scimagojr.csv
```

Normalize ISSNs to `XXXXXXXX` internally; Postgres stores `XXXX-XXXX`.
