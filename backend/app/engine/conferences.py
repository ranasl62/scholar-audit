from __future__ import annotations

from typing import Any

CONFERENCE_WORK_TYPES = {"conference-paper", "proceedings-article", "proceedings", "conference"}
CONFERENCE_SOURCE_TYPES = {"conference"}
JOURNAL_TITLE_MARKERS = (
    "journal",
    "transactions on",
    "transactions of",
    "letters",
    "magazine",
)
CONFERENCE_TITLE_MARKERS = (
    "conference",
    "proceedings",
    "symposium",
    "workshop",
    "congress",
    "meeting",
)


def _lower(value: str | None) -> str:
    return (value or "").strip().lower()


def work_source(work: dict[str, Any]) -> dict[str, Any]:
    primary = work.get("primary_location") or {}
    source = primary.get("source") or {}
    if source:
        return source
    for location in work.get("locations") or []:
        candidate = (location or {}).get("source") or {}
        if candidate:
            return candidate
    return {}


def looks_like_journal_title(name: str | None) -> bool:
    lowered = _lower(name)
    return any(marker in lowered for marker in JOURNAL_TITLE_MARKERS)


def looks_like_conference_title(name: str | None) -> bool:
    lowered = _lower(name)
    if not lowered or looks_like_journal_title(name):
        return False
    return any(marker in lowered for marker in CONFERENCE_TITLE_MARKERS)


def crossref_record_type(message: dict[str, Any] | None) -> str | None:
    if not message:
        return None
    value = message.get("type")
    return str(value).strip().lower() if value else None


def is_conference_work(work: dict[str, Any], crossref_message: dict[str, Any] | None = None) -> bool:
    work_type = _lower(work.get("type"))
    source = work_source(work)
    source_type = _lower(source.get("type"))
    venue_name = source.get("display_name") or work.get("venue_name")
    crossref_type = crossref_record_type(crossref_message)

    if work_type in CONFERENCE_WORK_TYPES:
        return True
    if source_type in CONFERENCE_SOURCE_TYPES:
        return True
    if crossref_type == "proceedings-article":
        return True
    if source_type == "journal":
        return False
    return looks_like_conference_title(venue_name)


def publication_kind(work: dict[str, Any], venue_tier: str, crossref_message: dict[str, Any] | None = None) -> str:
    work_type = _lower(work.get("type"))
    if venue_tier == "CONFERENCE" or is_conference_work(work, crossref_message):
        return "conference"
    if venue_tier == "REPOSITORY" or work_type in {"preprint", "dataset", "software"}:
        return "repository" if venue_tier == "REPOSITORY" else work_type
    if work_type == "book-chapter":
        return "book-chapter"
    if venue_tier in {"SCIMAGO", "DOAJ_VERIFIED"} or work_type in {"article", "review"}:
        return "journal"
    return work_type or "other"
