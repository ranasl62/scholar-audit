# ScholarAudit

ScholarAudit reviews an academic profile from **public scholarly metadata**. It reports research quality, journal and conference venues, citation patterns, DOI timestamps, authorship contribution, and ORCID service records.

Findings are labeled **Statistical, Temporal & Venue Risk Indicators**. They are not findings of fraud or misconduct. ScholarAudit is not responsible for any claim made from these reports.

Google Scholar is never scraped.

## What you can submit

- Researcher name
- ORCID
- Google Scholar profile URL (the `user` id is parsed; Scholar pages are not fetched)
- Google Scholar screenshot (OCR extracts name/ORCID/titles, then OpenAlex disambiguates)

After search, confirm the OpenAlex author before the audit runs.

## Stack

- Backend: FastAPI, httpx, pandas, Postgres/Supabase or a local journal sample
- Frontend: Next.js 14, TypeScript, Tailwind, Recharts
- Data: OpenAlex, Semantic Scholar Graph API, Crossref, DataCite, ORCID, DOI.org, SCImago CSV, DOAJ CSV

## Local run

```bash
cd backend
uv venv .venv
uv pip install -r requirements.txt --python .venv/bin/python
.venv/bin/uvicorn app.main:app --reload --port 8010
```

```bash
cd frontend
cp .env.example .env.local   # NEXT_PUBLIC_API_URL=http://localhost:8010
npm install
npm run dev
```

Open http://localhost:3000.

Without `DATABASE_URL`, the API loads `backend/data/*sample.csv` so venue checks still run on a compact journal index.

## Privacy and terms

The web app publishes:

- `/privacy` — what is submitted, which public APIs are queried, and how reports are cached
- `/terms` — public-data limits, no-misconduct finding, and no liability for claims

## Deploy on Render free

`render.yaml` defines two free web services:

- `scholar-audit-api` — Docker FastAPI service with Tesseract OCR
- `scholar-audit-web` — Next.js frontend

1. Push this repository to GitHub.
2. In Render, create a Blueprint from the repo, or create the two services from `render.yaml`.
3. After the API is live, set frontend `NEXT_PUBLIC_API_URL` to the API URL, for example `https://scholar-audit-api.onrender.com`.
4. Set API `CORS_ORIGINS` to the frontend origin, for example `https://scholar-audit-web.onrender.com`.
5. Redeploy the frontend after changing `NEXT_PUBLIC_API_URL`, because Next.js inlines that value at build time.

Free Render web services spin down after idle time and share a monthly free-hour allowance. The first request after sleep can take about a minute.

Optional: set `DATABASE_URL` if you later connect Supabase. Without it, the API uses the bundled journal sample.

## Seed Supabase

1. Run `backend/migrations/001_init.sql` in the Supabase SQL editor.
2. Download the current SCImago yearly CSV and optionally the DOAJ dump.
3. Seed:

```bash
cd backend
export DATABASE_URL=postgresql://postgres:[PASSWORD]@db.[PROJECT].supabase.co:5432/postgres
.venv/bin/python scripts/seed_journals.py --download-doaj --doaj data/doaj.csv --scimago /path/to/scimagojr.csv
```

## Tests

```bash
cd backend
.venv/bin/pytest -q
```

## Environment

See `.env.example`:

- `DATABASE_URL`
- `OPENALEX_EMAIL`
- `OPENALEX_API_KEY` (optional free key; raises the daily OpenAlex budget)
- `SEMANTIC_SCHOLAR_API_KEY` (optional)
- `CORS_ORIGINS`
- `NEXT_PUBLIC_API_URL`

## Scoring

Quality (0–100): FWCI, venue weights, influential-citation ratio, DOI coverage and sustained productivity.

Conference papers are identified from OpenAlex work type, source type, venue name, and Crossref proceedings records. They are not treated as unindexed journals. Conference rank is not scored.

If OpenAlex work lists are rate-limited, ScholarAudit assembles a provisional report from the public ORCID work list, Crossref, and DataCite. DataCite DOI prefixes such as Zenodo are classified as repository deposits.

Risk (0–100): +25 per HIGH flag, +12 per MEDIUM, +5 per LOW.

Grade uses `quality - 0.6 * risk`: A ≥ 85, B 70–84, C 55–69, D 40–54, F < 40.
