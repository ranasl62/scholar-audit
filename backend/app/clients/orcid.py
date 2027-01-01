from __future__ import annotations

from typing import Any

from app.clients.http import RateLimitedClient
from app.engine.identifiers import decode_markup, normalize_doi, normalize_orcid

ORCID_BASE = "https://pub.orcid.org/v3.0"

AFFILIATION_SECTIONS = {
    "employments": "employment-summary",
    "educations": "education-summary",
    "distinctions": "distinction-summary",
    "services": "service-summary",
    "memberships": "membership-summary",
    "invited-positions": "invited-position-summary",
    "qualifications": "qualification-summary",
}


def _year(date_obj: dict[str, Any] | None) -> int | None:
    if not date_obj:
        return None
    value = ((date_obj.get("year") or {}).get("value"))
    if value is None:
        return None
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def _source_name(payload: dict[str, Any] | None) -> str | None:
    source = (payload or {}).get("source") or {}
    name = (source.get("source-name") or {}).get("value")
    return str(name) if name else None


def parse_peer_reviews(section: dict[str, Any] | None) -> list[dict[str, Any]]:
    reviews: list[dict[str, Any]] = []
    for group in (section or {}).get("group") or []:
        for review_group in group.get("peer-review-group") or []:
            summaries = review_group.get("peer-review-summary") or []
            if not summaries:
                continue
            summary = summaries[0]
            organization = ((summary.get("convening-organization") or {}).get("name")) or None
            reviews.append(
                {
                    "organization": organization,
                    "role": summary.get("reviewer-role"),
                    "review_type": summary.get("review-type"),
                    "year": _year(summary.get("completion-date")),
                    "source": _source_name(summary),
                    "review_group_id": summary.get("review-group-id"),
                }
            )
    reviews.sort(key=lambda item: item.get("year") or 0, reverse=True)
    return reviews


def parse_affiliations(activities: dict[str, Any] | None) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    for section_name, summary_key in AFFILIATION_SECTIONS.items():
        kind = section_name.replace("-", "_")
        if kind.endswith("s"):
            kind = kind[:-1]
        for group in ((activities or {}).get(section_name) or {}).get("affiliation-group") or []:
            summaries = group.get("summaries") or []
            if not summaries:
                continue
            summary = (summaries[0] or {}).get(summary_key) or {}
            organization = ((summary.get("organization") or {}).get("name")) or None
            records.append(
                {
                    "kind": kind,
                    "organization": organization,
                    "role": summary.get("role-title"),
                    "department": summary.get("department-name"),
                    "start_year": _year(summary.get("start-date")),
                    "end_year": _year(summary.get("end-date")),
                    "source": _source_name(summary),
                }
            )
    return records


def parse_work_dois(activities: dict[str, Any] | None) -> list[str]:
    dois: list[str] = []
    for record in parse_work_records(activities):
        doi = record.get("doi")
        if doi and doi not in dois:
            dois.append(doi)
    return dois


def parse_work_records(activities: dict[str, Any] | None) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    seen: set[str] = set()
    for group in ((activities or {}).get("works") or {}).get("group") or []:
        summaries = group.get("work-summary") or []
        if not summaries:
            continue
        summary = summaries[0]
        doi = None
        for item in ((summary.get("external-ids") or {}).get("external-id") or []):
            if str(item.get("external-id-type") or "").lower() != "doi":
                continue
            doi = normalize_doi(item.get("external-id-value"))
            if doi:
                break
        title = decode_markup((((summary.get("title") or {}).get("title") or {}).get("value")) or None)
        venue = decode_markup(((summary.get("journal-title") or {}).get("value")) or None)
        year = _year(summary.get("publication-date"))
        key = doi or str(title or summary.get("put-code") or "")
        if not key or key in seen:
            continue
        seen.add(key)
        records.append(
            {
                "doi": doi,
                "title": title,
                "venue_name": venue,
                "publication_year": year,
                "type": summary.get("type"),
                "put_code": summary.get("put-code"),
            }
        )
    return records


def parse_researcher_urls(person: dict[str, Any] | None) -> list[dict[str, str]]:
    urls: list[dict[str, str]] = []
    for item in ((person or {}).get("researcher-urls") or {}).get("researcher-url") or []:
        url = ((item.get("url") or {}).get("value") or "").strip()
        name = str(item.get("url-name") or "Researcher URL").strip() or "Researcher URL"
        if url.startswith("http"):
            urls.append({"name": name, "url": url})
    return urls


def parse_identity(orcid: str, person: dict[str, Any] | None, activities: dict[str, Any] | None) -> dict[str, Any]:
    name = (person or {}).get("name") or {}
    given = ((name.get("given-names") or {}).get("value")) or ""
    family = ((name.get("family-name") or {}).get("value")) or ""
    credit = ((name.get("credit-name") or {}).get("value")) or ""
    display = credit or " ".join(part for part in (given, family) if part).strip() or None
    works = ((activities or {}).get("works") or {}).get("group") or []
    affiliations = parse_affiliations(activities)
    peer_reviews = parse_peer_reviews((activities or {}).get("peer-reviews"))
    counts = {item["kind"]: 0 for item in affiliations}
    for item in affiliations:
        counts[item["kind"]] = counts.get(item["kind"], 0) + 1
    return {
        "orcid": orcid,
        "display_name": display,
        "works_count": len(works),
        "work_dois": parse_work_dois(activities),
        "work_records": parse_work_records(activities),
        "researcher_urls": parse_researcher_urls(person),
        "peer_reviews": peer_reviews,
        "affiliations": affiliations,
        "employment_count": counts.get("employment", 0),
        "education_count": counts.get("education", 0),
        "distinction_count": counts.get("distinction", 0),
        "service_count": counts.get("service", 0),
        "membership_count": counts.get("membership", 0),
        "invited_position_count": counts.get("invited_position", 0),
        "qualification_count": counts.get("qualification", 0),
        "funding_count": len(((activities or {}).get("fundings") or {}).get("group") or []),
        "research_resource_count": len(((activities or {}).get("research-resources") or {}).get("group") or []),
    }


class OrcidClient:
    def __init__(self, http: RateLimitedClient) -> None:
        self.http = http

    async def get_identity(self, orcid: str | None) -> dict[str, Any] | None:
        normalized = normalize_orcid(orcid or "")
        if not normalized:
            return None
        person = await self.http.get_json(f"{ORCID_BASE}/{normalized}/person")
        activities = await self.http.get_json(f"{ORCID_BASE}/{normalized}/activities")
        if not person and not activities:
            return None
        return parse_identity(normalized, person, activities)
