from __future__ import annotations

from typing import Any

from app.engine.identifiers import normalize_doi, short_openalex_id
from app.models import AuditFlag

HIGH_UPDATE_TYPES = {"retraction", "withdrawal", "removal", "retract"}
MEDIUM_UPDATE_TYPES = {
    "correction",
    "erratum",
    "corrigendum",
    "expression_of_concern",
    "expression of concern",
    "partial_retraction",
}


def _update_type(item: dict[str, Any]) -> str:
    return str(item.get("type") or item.get("label") or "").strip().lower().replace("-", "_")


def crossref_updates(message: dict[str, Any] | None) -> list[dict[str, Any]]:
    if not message:
        return []
    updates: list[dict[str, Any]] = []
    for key in ("updated-by", "update-to"):
        for item in message.get(key) or []:
            if isinstance(item, dict):
                updates.append(item)
    relation = message.get("relation") or {}
    for rel_key, rel_type in (
        ("is-retracted-by", "retraction"),
        ("is-corrected-by", "correction"),
        ("has-expression-of-concern", "expression_of_concern"),
    ):
        for item in relation.get(rel_key) or []:
            if isinstance(item, dict):
                updates.append({"type": rel_type, "DOI": item.get("id") or item.get("DOI")})
    return updates


def crossref_update_flags(
    works: list[dict[str, Any]],
    crossref_map: dict[str, dict[str, Any]],
    already_retracted: set[str] | None = None,
) -> list[AuditFlag]:
    retracted_ids = already_retracted or set()
    flags: list[AuditFlag] = []
    seen: set[str] = set()
    for work in works:
        doi = normalize_doi(work.get("doi"))
        if not doi:
            continue
        work_id = short_openalex_id(work.get("id"))
        if work_id and work_id in retracted_ids:
            continue
        updates = crossref_updates(crossref_map.get(doi))
        high = [item for item in updates if _update_type(item) in HIGH_UPDATE_TYPES]
        medium = [item for item in updates if _update_type(item) in MEDIUM_UPDATE_TYPES]
        title = work.get("title") or "Untitled"
        if high:
            key = f"retract:{doi}"
            if key not in seen:
                seen.add(key)
                notice = normalize_doi(high[0].get("DOI") or high[0].get("doi"))
                flags.append(
                    AuditFlag(
                        severity="HIGH",
                        flag_code="CROSSREF_RETRACTION_UPDATE",
                        evidence=(
                            f"Crossref lists a retraction or withdrawal update for '{title}'"
                            + (f" ({notice})." if notice else ".")
                        ),
                        affected_dois=[doi],
                        work_id=work_id,
                    )
                )
            continue
        if medium:
            key = f"update:{doi}"
            if key not in seen:
                seen.add(key)
                kind = _update_type(medium[0]).replace("_", " ")
                flags.append(
                    AuditFlag(
                        severity="MEDIUM",
                        flag_code="CROSSREF_CORRECTION_UPDATE",
                        evidence=f"Crossref lists a {kind} update for '{title}'.",
                        affected_dois=[doi],
                        work_id=work_id,
                    )
                )
    return flags
