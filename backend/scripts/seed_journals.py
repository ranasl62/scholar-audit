#!/usr/bin/env python3
"""Ingest SCImago and DOAJ CSVs into PostgreSQL journals table."""

from __future__ import annotations

import argparse
import asyncio
import os
import sys
from pathlib import Path

import asyncpg
import httpx

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.engine.journal_index import load_journal_index  # noqa: E402

DOAJ_URL = "https://doaj.org/csv"


def download(url: str, dest: Path) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    with httpx.Client(follow_redirects=True, timeout=120.0, headers={"User-Agent": "ScholarAudit-seeder/1.0"}) as client:
        with client.stream("GET", url) as response:
            response.raise_for_status()
            with dest.open("wb") as handle:
                for chunk in response.iter_bytes():
                    handle.write(chunk)


async def upsert(database_url: str, scimago_csv: str, doaj_csv: str, current_year: int) -> int:
    index = load_journal_index(scimago_csv, doaj_csv, current_year)
    unique = {}
    for record in index.values():
        unique[record.issn] = record
        if record.issn_secondary:
            unique.setdefault(record.issn_secondary, record)

    rows = []
    seen: set[str] = set()
    for record in unique.values():
        primary = f"{record.issn[:4]}-{record.issn[4:]}" if len(record.issn) == 8 else record.issn
        secondary = None
        if record.issn_secondary and len(record.issn_secondary) == 8:
            secondary = f"{record.issn_secondary[:4]}-{record.issn_secondary[4:]}"
        if primary in seen:
            continue
        seen.add(primary)
        rows.append(
            (
                primary,
                secondary,
                record.title,
                record.sjr_score,
                record.quartile,
                record.h_index,
                record.in_scimago,
                record.in_doaj,
                record.coverage_end_year,
                record.official_domain,
            )
        )

    migration = (ROOT / "migrations" / "001_init.sql").read_text(encoding="utf-8")
    conn = await asyncpg.connect(database_url)
    try:
        await conn.execute(migration)
        await conn.executemany(
            """
            INSERT INTO journals (
                issn, issn_secondary, title, sjr_score, quartile, h_index,
                in_scimago, in_doaj, coverage_end_year, official_domain
            ) VALUES ($1,$2,$3,$4,$5,$6,$7,$8,$9,$10)
            ON CONFLICT (issn) DO UPDATE SET
                issn_secondary = COALESCE(EXCLUDED.issn_secondary, journals.issn_secondary),
                title = EXCLUDED.title,
                sjr_score = COALESCE(EXCLUDED.sjr_score, journals.sjr_score),
                quartile = COALESCE(EXCLUDED.quartile, journals.quartile),
                h_index = COALESCE(EXCLUDED.h_index, journals.h_index),
                in_scimago = journals.in_scimago OR EXCLUDED.in_scimago,
                in_doaj = journals.in_doaj OR EXCLUDED.in_doaj,
                coverage_end_year = COALESCE(EXCLUDED.coverage_end_year, journals.coverage_end_year),
                official_domain = COALESCE(EXCLUDED.official_domain, journals.official_domain)
            """,
            rows,
        )
        # Also upsert secondary ISSN rows so lookups by either ISSN succeed.
        secondary_rows = []
        for record in unique.values():
            if not record.issn_secondary:
                continue
            secondary = f"{record.issn_secondary[:4]}-{record.issn_secondary[4:]}"
            primary = f"{record.issn[:4]}-{record.issn[4:]}"
            if secondary == primary or secondary in seen:
                continue
            seen.add(secondary)
            secondary_rows.append(
                (
                    secondary,
                    primary,
                    record.title,
                    record.sjr_score,
                    record.quartile,
                    record.h_index,
                    record.in_scimago,
                    record.in_doaj,
                    record.coverage_end_year,
                    record.official_domain,
                )
            )
        if secondary_rows:
            await conn.executemany(
                """
                INSERT INTO journals (
                    issn, issn_secondary, title, sjr_score, quartile, h_index,
                    in_scimago, in_doaj, coverage_end_year, official_domain
                ) VALUES ($1,$2,$3,$4,$5,$6,$7,$8,$9,$10)
                ON CONFLICT (issn) DO UPDATE SET
                    issn_secondary = COALESCE(EXCLUDED.issn_secondary, journals.issn_secondary),
                    title = EXCLUDED.title,
                    sjr_score = COALESCE(EXCLUDED.sjr_score, journals.sjr_score),
                    quartile = COALESCE(EXCLUDED.quartile, journals.quartile),
                    h_index = COALESCE(EXCLUDED.h_index, journals.h_index),
                    in_scimago = journals.in_scimago OR EXCLUDED.in_scimago,
                    in_doaj = journals.in_doaj OR EXCLUDED.in_doaj,
                    coverage_end_year = COALESCE(EXCLUDED.coverage_end_year, journals.coverage_end_year),
                    official_domain = COALESCE(EXCLUDED.official_domain, journals.official_domain)
                """,
                secondary_rows,
            )
        count = await conn.fetchval("SELECT COUNT(*) FROM journals")
        return int(count or 0)
    finally:
        await conn.close()


def main() -> None:
    parser = argparse.ArgumentParser(description="Seed journals from SCImago and DOAJ CSVs")
    parser.add_argument("--scimago", default=os.getenv("SCIMAGO_CSV", str(ROOT / "data" / "scimagojr-2024-sample.csv")))
    parser.add_argument("--doaj", default=os.getenv("DOAJ_CSV", str(ROOT / "data" / "doaj-sample.csv")))
    parser.add_argument("--download-doaj", action="store_true")
    parser.add_argument("--database-url", default=os.getenv("DATABASE_URL"))
    parser.add_argument("--year", type=int, default=int(os.getenv("CURRENT_YEAR", "2027")))
    args = parser.parse_args()

    doaj_path = Path(args.doaj)
    if args.download_doaj:
        print(f"Downloading DOAJ CSV to {doaj_path}")
        download(DOAJ_URL, doaj_path)

    if not args.database_url:
        raise SystemExit("DATABASE_URL is required to seed PostgreSQL")
    if not Path(args.scimago).exists():
        raise SystemExit(f"SCImago CSV not found: {args.scimago}")
    if not doaj_path.exists():
        raise SystemExit(f"DOAJ CSV not found: {doaj_path}")

    count = asyncio.run(upsert(args.database_url, args.scimago, str(doaj_path), args.year))
    print(f"Seed complete. journals rows: {count}")


if __name__ == "__main__":
    main()
