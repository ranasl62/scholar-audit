from __future__ import annotations

import asyncio
import logging
from typing import Any

from app.clients.http import RateLimitedClient
from app.config import settings
from app.engine.identifiers import normalize_doi

S2_BATCH = "https://api.semanticscholar.org/graph/v1/paper/batch"
logger = logging.getLogger(__name__)


class SemanticScholarClient:
    def __init__(self, http: RateLimitedClient) -> None:
        self.http = http
        if settings.semantic_scholar_api_key:
            self.http._client.headers["x-api-key"] = settings.semantic_scholar_api_key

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
            delay = 2.0
            for _ in range(4):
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
                        delay = min(delay * 2, 12)
                        continue
                    response.raise_for_status()
                    payload = response.json()
                    break
                except Exception:
                    logger.warning("Semantic Scholar batch lookup failed; retrying")
                    await asyncio.sleep(delay)
                    delay = min(delay * 2, 12)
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
