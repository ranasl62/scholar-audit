from __future__ import annotations

import json
import logging
from datetime import datetime, timedelta, timezone
from typing import Any

import asyncpg

from app.config import DATA_DIR, settings
from app.engine.identifiers import normalize_issn
from app.engine.journal_index import JournalRecord, load_journal_index

logger = logging.getLogger(__name__)


class Database:
    def __init__(self) -> None:
        self.pool: asyncpg.Pool | None = None
        self.memory_journals: dict[str, JournalRecord] = {}
        self.memory_audits: dict[str, dict[str, Any]] = {}
        self.using_postgres = False

    async def connect(self) -> None:
        if settings.database_url:
            try:
                self.pool = await asyncpg.create_pool(
                    dsn=settings.database_url,
                    min_size=1,
                    max_size=5,
                    command_timeout=30,
                )
                self.using_postgres = True
                await self._ensure_schema()
                logger.info("Connected to PostgreSQL")
            except Exception:
                logger.exception("PostgreSQL unavailable; falling back to local journal index")
                self.pool = None
                self.using_postgres = False
        if not self.using_postgres:
            self.memory_journals = load_journal_index(
                settings.scimago_csv,
                settings.doaj_csv,
                current_year=settings.current_year,
            )
            logger.info("Loaded %s local journal ISSN keys", len(self.memory_journals))

    async def close(self) -> None:
        if self.pool:
            await self.pool.close()
            self.pool = None

    async def ping(self) -> bool:
        if self.pool:
            async with self.pool.acquire() as conn:
                value = await conn.fetchval("SELECT 1")
                return value == 1
        return True

    async def _ensure_schema(self) -> None:
        if not self.pool:
            return
        migration = (DATA_DIR.parent / "migrations" / "001_init.sql").read_text(encoding="utf-8")
        async with self.pool.acquire() as conn:
            await conn.execute(migration)

    async def lookup_journals(self, issns: list[str]) -> dict[str, JournalRecord]:
        keys = [normalize_issn(issn) for issn in issns]
        keys = [key for key in keys if key]
        if not keys:
            return {}
        if self.pool:
            hyphenated = [f"{k[:4]}-{k[4:]}" for k in keys]
            query_keys = list({*keys, *hyphenated})
            async with self.pool.acquire() as conn:
                rows = await conn.fetch(
                    """
                    SELECT issn, issn_secondary, title, sjr_score, quartile, h_index,
                           in_scimago, in_doaj, coverage_end_year, official_domain
                    FROM journals
                    WHERE issn = ANY($1::text[]) OR issn_secondary = ANY($1::text[])
                    """,
                    query_keys,
                )
            found: dict[str, JournalRecord] = {}
            for row in rows:
                record = JournalRecord(
                    issn=normalize_issn(row["issn"]) or row["issn"],
                    issn_secondary=normalize_issn(row["issn_secondary"]),
                    title=row["title"],
                    sjr_score=float(row["sjr_score"]) if row["sjr_score"] is not None else None,
                    quartile=row["quartile"],
                    h_index=row["h_index"],
                    in_scimago=bool(row["in_scimago"]),
                    in_doaj=bool(row["in_doaj"]),
                    coverage_end_year=row["coverage_end_year"],
                    official_domain=row["official_domain"],
                )
                found[record.issn] = record
                if record.issn_secondary:
                    found[record.issn_secondary] = record
            return found
        return {key: self.memory_journals[key] for key in keys if key in self.memory_journals}

    async def get_cached_audit(self, openalex_id: str) -> dict[str, Any] | None:
        if self.pool:
            async with self.pool.acquire() as conn:
                row = await conn.fetchrow(
                    """
                    SELECT report_payload, updated_at
                    FROM scholar_audits
                    WHERE openalex_id = $1
                    """,
                    openalex_id,
                )
            if not row:
                return None
            updated_at = row["updated_at"]
            if updated_at.tzinfo is None:
                updated_at = updated_at.replace(tzinfo=timezone.utc)
            if datetime.now(timezone.utc) - updated_at > timedelta(days=settings.cache_ttl_days):
                return None
            payload = row["report_payload"]
            if isinstance(payload, str):
                payload = json.loads(payload)
            payload["cached"] = True
            return payload
        cached = self.memory_audits.get(openalex_id)
        if not cached:
            return None
        updated_at = datetime.fromisoformat(cached["updated_at"])
        if datetime.now(timezone.utc) - updated_at > timedelta(days=settings.cache_ttl_days):
            return None
        payload = dict(cached["report_payload"])
        payload["cached"] = True
        return payload

    async def save_audit(self, report: dict[str, Any]) -> None:
        openalex_id = report["openalex_id"]
        flags = report.get("flags") or []
        if self.pool:
            async with self.pool.acquire() as conn:
                async with conn.transaction():
                    await conn.execute(
                        """
                        INSERT INTO scholar_audits (
                            openalex_id, full_name, orcid, affiliation, overall_grade,
                            quality_score, risk_score, report_payload, updated_at
                        ) VALUES ($1,$2,$3,$4,$5,$6,$7,$8::jsonb, NOW())
                        ON CONFLICT (openalex_id) DO UPDATE SET
                            full_name = EXCLUDED.full_name,
                            orcid = EXCLUDED.orcid,
                            affiliation = EXCLUDED.affiliation,
                            overall_grade = EXCLUDED.overall_grade,
                            quality_score = EXCLUDED.quality_score,
                            risk_score = EXCLUDED.risk_score,
                            report_payload = EXCLUDED.report_payload,
                            updated_at = NOW()
                        """,
                        openalex_id,
                        report["full_name"],
                        report.get("orcid"),
                        report.get("affiliation"),
                        report.get("overall_grade"),
                        report.get("quality_score"),
                        report.get("risk_score"),
                        json.dumps(report),
                    )
                    await conn.execute("DELETE FROM audit_flags WHERE openalex_id = $1", openalex_id)
                    if flags:
                        await conn.executemany(
                            """
                            INSERT INTO audit_flags (openalex_id, severity, flag_code, evidence, affected_dois)
                            VALUES ($1,$2,$3,$4,$5)
                            """,
                            [
                                (
                                    openalex_id,
                                    flag.get("severity"),
                                    flag.get("flag_code"),
                                    flag.get("evidence"),
                                    flag.get("affected_dois") or [],
                                )
                                for flag in flags
                            ],
                        )
            return
        self.memory_audits[openalex_id] = {
            "updated_at": datetime.now(timezone.utc).isoformat(),
            "report_payload": report,
        }


db = Database()
