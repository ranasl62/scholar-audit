from __future__ import annotations

import asyncio
import logging
from typing import Any

from app.clients.http import RateLimitedClient
from app.config import settings
from app.engine.identifiers import normalize_doi

S2_BATCH = "https://api.semanticscholar.org/graph/v1/paper/batch"
S2_AUTHOR_SEARCH = "https://api.semanticscholar.org/graph/v1/author/search"
logger = logging.getLogger(__name__)


class SemanticScholarClient:
    def __init__(self, http: RateLimitedClient) -> None:
        self.http = http
        if settings.semantic_scholar_api_key:
            self.http._client.headers["x-api-key"] = settings.semantic_scholar_api_key

    async def find_author(self, orcid: str | None, name: str | None) -> dict[str, Any] | None:
        query = (orcid or name or "").strip()
        if not query:
            return None
        try:
            response = await self.http.request(
                "GET",
                S2_AUTHOR_SEARCH,
                params={"query": query, "limit": 5, "fields": "name,url,externalIds,homepage,paperCount"},
                retries=2,
            )
            if response.status_code == 404:
                return None
            response.raise_for_status()
            payload = response.json()
        except Exception:
            logger.warning("Semantic Scholar author lookup failed")
            return None
        results = (payload or {}).get("data") or []
        if orcid:
            for item in results:
                external = item.get("externalIds") or {}
                values = external.get("ORCID") or external.get("orcid") or []
                if isinstance(values, str):
                    values = [values]
                if any(orcid.replace("-", "") in str(value).replace("-", "") for value in values):
                    return item
        name_key = (name or "").strip().lower()
        if name_key:
            for item in results:
                if str(item.get("name") or "").strip().lower() == name_key:
                    return item
        return results[0] if len(results) == 1 else None

    async def batch_by_dois(self, dois: list[str]) -> dict[str, dict[str, Any]]:
        ids = []
        for doi in dois:
            normalized = normalize_doi(doi)
            if normalized:
                ids.append(f"DOI:{normalized}")
        mapping: dict[str, dict[str, Any]] = {}
        for start in range(0, len(ids), 100):
            chunk = ids[start : start + 100]
            if not chunk:
                continue
            payload = None
            delay = 0.8
            for _ in range(2):
                try:
                    response = await self.http.request(
                        "POST",
                        S2_BATCH,
                        params={"fields": "externalIds,citationCount,influentialCitationCount,title"},
                        json={"ids": chunk},
                        retries=2,
                    )
                    if response.status_code == 429:
                        await asyncio.sleep(delay)
                        delay = min(delay * 2, 4)
                        continue
                    response.raise_for_status()
                    payload = response.json()
                    break
                except Exception:
                    logger.warning("Semantic Scholar batch lookup failed; retrying")
                    await asyncio.sleep(delay)
                    delay = min(delay * 2, 4)
            if payload is None:
                logger.warning("Semantic Scholar data unavailable for %s DOIs", len(chunk))
                continue
            if not isinstance(payload, list):
                continue
            for item, requested in zip(payload, chunk):
                if not item:
                    continue
                doi = normalize_doi((item.get("externalIds") or {}).get("DOI") or requested.replace("DOI:", ""))
                if doi:
                    mapping[doi] = item
        return mapping
