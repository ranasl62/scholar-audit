from __future__ import annotations

import asyncio
from typing import Any
from urllib.parse import quote

from app.clients.http import RateLimitedClient
from app.engine.identifiers import decode_markup, normalize_doi, normalize_orcid

DATACITE_BASE = "https://api.datacite.org/dois"

RESOURCE_TYPE_MAP = {
    "software": "dataset",
    "dataset": "dataset",
    "preprint": "posted-content",
    "text": "posted-content",
    "dissertation": "dissertation",
    "report": "report",
    "journalarticle": "journal-article",
    "conferencepaper": "proceedings-article",
}


def _attr(attributes: dict[str, Any], *keys: str) -> Any:
    for key in keys:
        if key in attributes and attributes[key] not in (None, "", [], {}):
            return attributes[key]
    return None


def datacite_to_crossref(payload: dict[str, Any] | None) -> dict[str, Any] | None:
    if not payload:
        return None
    attributes = payload.get("attributes") or ((payload.get("data") or {}).get("attributes") or {})
    doi = normalize_doi(_attr(attributes, "doi") or payload.get("id") or ((payload.get("data") or {}).get("id")))
    if not doi:
        return None
    titles = _attr(attributes, "titles") or []
    title = ""
    if titles and isinstance(titles[0], dict):
        title = str(titles[0].get("title") or "")
    elif titles:
        title = str(titles[0])
    title = decode_markup(title) or ""
    publisher = _attr(attributes, "publisher")
    if isinstance(publisher, dict):
        publisher = publisher.get("name")
    publisher = decode_markup(str(publisher) if publisher else None)
    year = _attr(attributes, "publicationYear", "publication_year")
    types = _attr(attributes, "types") or {}
    resource = str(types.get("resourceTypeGeneral") or types.get("resource_type_general") or "").replace(" ", "").lower()
    creators = []
    for creator in _attr(attributes, "creators") or []:
        given = creator.get("givenName") or creator.get("given_name") or ""
        family = creator.get("familyName") or creator.get("family_name") or ""
        if not given and not family:
            name = str(creator.get("name") or "")
            if "," in name:
                family, given = [part.strip() for part in name.split(",", 1)]
            else:
                family = name
        orcid = None
        for identifier in creator.get("nameIdentifiers") or creator.get("name_identifiers") or []:
            scheme = str(identifier.get("nameIdentifierScheme") or identifier.get("scheme") or "").upper()
            if scheme == "ORCID":
                orcid = normalize_orcid(identifier.get("nameIdentifier") or identifier.get("identifier"))
        affiliations = []
        for affiliation in creator.get("affiliation") or []:
            if isinstance(affiliation, dict) and affiliation.get("name"):
                affiliations.append({"name": affiliation["name"]})
            elif affiliation:
                affiliations.append({"name": str(affiliation)})
        creators.append(
            {
                "given": given,
                "family": family,
                "ORCID": f"https://orcid.org/{orcid}" if orcid else None,
                "affiliation": affiliations,
            }
        )
    created = _attr(attributes, "created", "registered")
    return {
        "DOI": doi,
        "title": [title] if title else [],
        "container-title": [str(publisher)] if publisher else [],
        "publisher": publisher,
        "type": RESOURCE_TYPE_MAP.get(resource, "posted-content"),
        "issued": {"date-parts": [[int(year)]]} if year else {},
        "author": creators,
        "is-referenced-by-count": int(_attr(attributes, "citationCount", "citation_count") or 0),
        "URL": _attr(attributes, "url", "landingPage", "landing_page"),
        "created": {"date-time": created} if created else {},
        "agency": "datacite",
    }


class DataCiteClient:
    def __init__(self, http: RateLimitedClient) -> None:
        self.http = http
        self.semaphore = asyncio.Semaphore(3)

    async def get_work(self, doi: str) -> dict[str, Any] | None:
        normalized = normalize_doi(doi)
        if not normalized:
            return None
        async with self.semaphore:
            try:
                payload = await self.http.get_json(f"{DATACITE_BASE}/{quote(normalized, safe='/')}")
            except Exception:
                return None
        return datacite_to_crossref(payload)

    async def get_works(self, dois: list[str]) -> dict[str, dict[str, Any]]:
        unique: list[str] = []
        for doi in dois:
            normalized = normalize_doi(doi)
            if normalized and normalized not in unique:
                unique.append(normalized)
        if not unique:
            return {}
        results = await asyncio.gather(*[self.get_work(doi) for doi in unique], return_exceptions=True)
        mapping: dict[str, dict[str, Any]] = {}
        for doi, item in zip(unique, results):
            if isinstance(item, dict):
                mapping[doi] = item
        return mapping
