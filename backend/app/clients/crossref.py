from __future__ import annotations

import asyncio
from typing import Any
from urllib.parse import quote

from app.clients.http import RateLimitedClient
from app.config import settings
from app.engine.identifiers import decode_tree, normalize_doi

CROSSREF_BASE = "https://api.crossref.org/works"


class CrossrefClient:
    def __init__(self, http: RateLimitedClient) -> None:
        self.http = http
        self.semaphore = asyncio.Semaphore(settings.crossref_concurrency)

    async def registration_agency(self, doi: str) -> str | None:
        normalized = normalize_doi(doi)
        if not normalized:
            return None
        data = await self.http.get_json(f"https://doi.org/ra/{quote(normalized, safe='')}")
        if isinstance(data, list) and data:
            agency = data[0].get("RA")
            return str(agency) if agency else None
        return None

    async def get_work(self, doi: str) -> dict[str, Any] | None:
        normalized = normalize_doi(doi)
        if not normalized:
            return None
        async with self.semaphore:
            data = await self.http.get_json(
                f"{CROSSREF_BASE}/{quote(normalized, safe='')}",
                params={"mailto": settings.openalex_email},
            )
        if not data:
            return None
        return decode_tree(data.get("message") or data)

    async def get_works_batch(self, dois: list[str]) -> dict[str, dict[str, Any]]:
        if not dois:
            return {}
        mapping: dict[str, dict[str, Any]] = {}
        for start in range(0, len(dois), 20):
            chunk = dois[start : start + 20]
            filt = ",".join(f"doi:{doi}" for doi in chunk)
            async with self.semaphore:
                data = await self.http.get_json(
                    CROSSREF_BASE,
                    params={
                        "filter": filt,
                        "rows": len(chunk),
                        "mailto": settings.openalex_email,
                    },
                )
            items = ((data or {}).get("message") or {}).get("items") or []
            for item in items:
                doi = normalize_doi(item.get("DOI") or item.get("doi"))
                if doi:
                    mapping[doi] = decode_tree(item)
        return mapping

    async def get_works(self, dois: list[str]) -> dict[str, dict[str, Any]]:
        unique: list[str] = []
        for doi in dois:
            normalized = normalize_doi(doi)
            if normalized and normalized not in unique:
                unique.append(normalized)
        mapping = await self.get_works_batch(unique)
        missing = [doi for doi in unique if doi not in mapping]
        if missing:
            results = await asyncio.gather(*[self.get_work(doi) for doi in missing], return_exceptions=True)
            for doi, item in zip(missing, results):
                if isinstance(item, dict):
                    mapping[doi] = item
        return mapping


def created_year(message: dict[str, Any] | None) -> int | None:
    if not message:
        return None
    created = message.get("created") or {}
    date_time = created.get("date-time")
    if isinstance(date_time, str) and len(date_time) >= 4 and date_time[:4].isdigit():
        return int(date_time[:4])
    parts = created.get("date-parts") or []
    if parts and parts[0] and parts[0][0] not in (None, ""):
        try:
            return int(parts[0][0])
        except (TypeError, ValueError):
            return None
    return None


def created_datetime(message: dict[str, Any] | None) -> str | None:
    if not message:
        return None
    created = message.get("created") or {}
    return created.get("date-time")
