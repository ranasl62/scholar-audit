from __future__ import annotations

from typing import Any

from app.engine.forensics import DATACITE_PREFIXES
from app.engine.identity import name_status
from app.engine.identifiers import decode_markup, normalize_doi, normalize_orcid, short_openalex_id

CROSSREF_TYPE_MAP = {
    "journal-article": "article",
    "proceedings-article": "conference-paper",
    "posted-content": "preprint",
    "book-chapter": "book-chapter",
    "book": "book",
    "dataset": "dataset",
    "report": "report",
    "dissertation": "dissertation",
    "research-tool": "dataset",
    "software": "dataset",
}


def _issued_year(message: dict[str, Any] | None) -> int | None:
    parts = ((message or {}).get("issued") or {}).get("date-parts") or []
    if parts and parts[0] and parts[0][0] not in (None, ""):
        try:
            return int(parts[0][0])
        except (TypeError, ValueError):
            return None
    return None


def _issued_date(message: dict[str, Any] | None) -> str | None:
    parts = ((message or {}).get("issued") or {}).get("date-parts") or []
    if not parts or not parts[0]:
        return None
    values = [int(part) for part in parts[0] if part not in (None, "")]
    if not values:
        return None
    year = values[0]
    month = values[1] if len(values) > 1 else 1
    day = values[2] if len(values) > 2 else 1
    return f"{year:04d}-{month:02d}-{day:02d}"


def _source_type(crossref_type: str | None, venue_name: str | None, doi: str | None = None) -> str:
    kind = (crossref_type or "").lower()
    venue = (venue_name or "").lower()
    if kind in {"proceedings-article", "proceedings"} or "conference" in venue or "proceedings" in venue:
        return "conference"
    if (
        kind in {"posted-content", "dataset", "research-tool", "software"}
        or "zenodo" in venue
        or "arxiv" in venue
        or (doi and doi.startswith(DATACITE_PREFIXES))
    ):
        return "repository"
    if kind in {"journal-article", "journal"}:
        return "journal"
    return kind or "journal"


def _author_position(index: int, total: int) -> str:
    if total <= 1:
        return "sole"
    if index == 0:
        return "first"
    if index == total - 1:
        return "last"
    return "middle"


def _is_target_author(
    display_name: str,
    orcid: str | None,
    author: dict[str, Any],
) -> bool:
    profile_orcid = normalize_orcid(str(author.get("orcid") or ""))
    if profile_orcid and orcid and profile_orcid == orcid:
        return True
    canonical = str(author.get("display_name") or "").strip()
    return bool(canonical) and name_status(display_name, [canonical]) == "match"


def _authorships_from_crossref(message: dict[str, Any] | None, author: dict[str, Any]) -> list[dict[str, Any]]:
    rows = (message or {}).get("author") or []
    authorships: list[dict[str, Any]] = []
    target_id = short_openalex_id(author.get("id"))
    for index, item in enumerate(rows):
        given = str(item.get("given") or "").strip()
        family = str(item.get("family") or item.get("name") or "").strip()
        display = " ".join(part for part in (given, family) if part).strip()
        orcid = normalize_orcid(item.get("ORCID") or "")
        stamped_id = None
        if target_id and _is_target_author(display, orcid, author):
            stamped_id = f"https://openalex.org/{target_id}"
        affiliations = []
        for affiliation in item.get("affiliation") or []:
            name = affiliation.get("name") if isinstance(affiliation, dict) else affiliation
            if name:
                affiliations.append({"display_name": str(name)})
        authorships.append(
            {
                "author": {
                    "id": stamped_id,
                    "display_name": display or None,
                    "orcid": f"https://orcid.org/{orcid}" if orcid else None,
                },
                "raw_author_name": display or None,
                "raw_orcid": orcid,
                "author_position": _author_position(index, len(rows)),
                "institutions": affiliations,
                "is_corresponding": None,
            }
        )
    if authorships:
        return authorships
    display = str(author.get("display_name") or "").strip() or None
    return [
        {
            "author": {
                "id": f"https://openalex.org/{target_id}" if target_id else None,
                "display_name": display,
                "orcid": author.get("orcid"),
            },
            "raw_author_name": display,
            "raw_orcid": normalize_orcid(str(author.get("orcid") or "")),
            "author_position": "sole",
            "institutions": [],
            "is_corresponding": None,
        }
    ]


def work_from_public_record(
    record: dict[str, Any],
    author: dict[str, Any],
    crossref_map: dict[str, dict[str, Any]],
) -> dict[str, Any] | None:
    doi = normalize_doi(record.get("doi"))
    message = crossref_map.get(doi or "") if doi else None
    title = decode_markup(" ".join((message or {}).get("title") or []) or record.get("title"))
    if not title and not doi:
        return None
    venue = decode_markup(" ".join((message or {}).get("container-title") or []) or record.get("venue_name"))
    crossref_type = (message or {}).get("type") or record.get("type")
    year = _issued_year(message) or record.get("publication_year")
    issns = (message or {}).get("ISSN") or []
    landing = None
    resource = ((message or {}).get("resource") or {}).get("primary") or {}
    if resource.get("URL"):
        landing = resource["URL"]
    elif doi:
        landing = f"https://doi.org/{doi}"
    return {
        "id": f"https://doi.org/{doi}" if doi else f"orcid:{record.get('put_code') or title}",
        "doi": f"https://doi.org/{doi}" if doi else None,
        "title": title or "Untitled",
        "publication_year": year,
        "publication_date": _issued_date(message),
        "is_retracted": False,
        "fwci": None,
        "cited_by_count": int((message or {}).get("is-referenced-by-count") or 0),
        "primary_location": {
            "landing_page_url": landing,
            "source": {
                "display_name": venue,
                "issn": issns,
                "issn_l": issns[0] if issns else None,
                "type": _source_type(str(crossref_type) if crossref_type else None, venue, doi),
            },
        },
        "locations": [],
        "referenced_works": [],
        "topics": [],
        "authorships": _authorships_from_crossref(message, author),
        "type": CROSSREF_TYPE_MAP.get(str(crossref_type or "").lower(), record.get("type") or "article"),
        "cited_by_percentile_year": {},
        "open_access": {},
    }


def works_from_orcid_and_crossref(
    records: list[dict[str, Any]],
    author: dict[str, Any],
    crossref_map: dict[str, dict[str, Any]],
) -> list[dict[str, Any]]:
    works: list[dict[str, Any]] = []
    seen: set[str] = set()
    for record in records:
        work = work_from_public_record(record, author, crossref_map)
        if not work:
            continue
        key = normalize_doi(work.get("doi")) or str(work.get("title") or "")
        if not key or key in seen:
            continue
        seen.add(key)
        works.append(work)
    return works
