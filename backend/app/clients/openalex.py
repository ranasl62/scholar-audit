from __future__ import annotations

from typing import Any
from urllib.parse import quote

from app.clients.http import RateLimitedClient
from app.config import settings
from app.engine.identifiers import normalize_orcid, short_openalex_id

OPENALEX_BASE = "https://api.openalex.org"


class OpenAlexClient:
    def __init__(self, http: RateLimitedClient) -> None:
        self.http = http

    def _params(self, extra: dict[str, Any] | None = None) -> dict[str, Any]:
        params: dict[str, Any] = {"mailto": settings.openalex_email}
        if settings.openalex_api_key:
            params["api_key"] = settings.openalex_api_key
        if extra:
            params.update(extra)
        return params

    async def autocomplete_authors(self, query: str, limit: int = 8) -> list[dict[str, Any]]:
        data = await self.http.get_json(
            f"{OPENALEX_BASE}/autocomplete/authors",
            self._params({"q": query}),
        )
        results = (data or {}).get("results") or []
        return results[:limit]

    async def get_author(self, author_id: str) -> dict[str, Any] | None:
        orcid = normalize_orcid(author_id)
        short_id = short_openalex_id(author_id)
        if orcid and not (short_id and short_id.startswith("A")):
            path = f"authors/orcid:{orcid}"
        elif short_id:
            path = f"authors/{short_id}"
        else:
            path = f"authors/{quote(author_id, safe=':/')}"
        return await self.http.get_json(
            f"{OPENALEX_BASE}/{path}",
            self._params(
                {
                    "select": ",".join(
                        [
                            "id",
                            "display_name",
                            "orcid",
                            "works_count",
                            "cited_by_count",
                            "summary_stats",
                            "last_known_institutions",
                            "affiliations",
                            "topics",
                            "counts_by_year",
                            "display_name_alternatives",
                        ]
                    )
                }
            ),
        )

    async def search_authors(self, query: str, limit: int = 8) -> list[dict[str, Any]]:
        name = (query or "").strip()
        if not name:
            return []
        data = await self.http.get_json(
            f"{OPENALEX_BASE}/authors",
            self._params({"search": name, "per-page": min(limit, 25)}),
        )
        return ((data or {}).get("results") or [])[:limit]

    async def get_author_works(self, author_id: str, max_works: int | None = None) -> list[dict[str, Any]]:
        short_id = short_openalex_id(author_id)
        if not short_id:
            return []
        limit = max_works or settings.max_works
        works: list[dict[str, Any]] = []
        cursor = "*"
        select = ",".join(
            [
                "id",
                "doi",
                "title",
                "publication_year",
                "publication_date",
                "is_retracted",
                "fwci",
                "cited_by_count",
                "primary_location",
                "locations",
                "referenced_works",
                "topics",
                "authorships",
                "type",
                "cited_by_percentile_year",
                "open_access",
            ]
        )
        while cursor and len(works) < limit:
            data = await self.http.get_json(
                f"{OPENALEX_BASE}/works",
                self._params(
                    {
                        "filter": f"authorships.author.id:{short_id}",
                        "sort": "publication_date:desc",
                        "per-page": min(settings.works_page_size, 200),
                        "cursor": cursor,
                        "select": select,
                    }
                ),
            )
            batch = (data or {}).get("results") or []
            works.extend(batch)
            cursor = ((data or {}).get("meta") or {}).get("next_cursor")
            if not batch:
                break
        return works[:limit]

    async def get_works_by_ids(self, work_ids: list[str]) -> list[dict[str, Any]]:
        ids = [short_openalex_id(wid) or wid.split("/")[-1] for wid in work_ids]
        ids = [wid for wid in ids if wid]
        results: list[dict[str, Any]] = []
        for start in range(0, len(ids), 50):
            chunk = ids[start : start + 50]
            data = await self.http.get_json(
                f"{OPENALEX_BASE}/works",
                self._params(
                    {
                        "filter": f"ids.openalex:{'|'.join(chunk)}",
                        "per-page": 50,
                        "select": "id,publication_year,doi,title",
                    }
                ),
            )
            results.extend((data or {}).get("results") or [])
        return results

    async def get_named_peer_reviews(self, author_id: str, limit: int = 20) -> list[dict[str, Any]]:
        short_id = short_openalex_id(author_id)
        if not short_id:
            return []
        data = await self.http.get_json(
            f"{OPENALEX_BASE}/works",
            self._params(
                {
                    "filter": f"authorships.author.id:{short_id},type:peer-review",
                    "per-page": min(limit, 50),
                    "select": "id,title,publication_year,doi",
                }
            ),
        )
        return (data or {}).get("results") or []

    async def get_citing_works(self, work_id: str, per_page: int = 200) -> list[dict[str, Any]]:
        short_id = short_openalex_id(work_id) or work_id.split("/")[-1]
        data = await self.http.get_json(
            f"{OPENALEX_BASE}/works",
            self._params(
                {
                    "filter": f"cites:{short_id}",
                    "per-page": min(per_page, 200),
                    "select": "id,authorships,publication_year",
                }
            ),
        )
        return (data or {}).get("results") or []
