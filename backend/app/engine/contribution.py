from __future__ import annotations

from collections import Counter
from typing import Any

from app.engine.forensics import target_authorship, title_overlap
from app.engine.identifiers import normalize_doi, normalize_orcid, short_openalex_id
from app.models import (
    AffiliationRecord,
    AuditFlag,
    ContributionMetrics,
    PeerReviewRecord,
    ServiceProfile,
)


def authorship_orcids(authorship: dict[str, Any] | None) -> set[str]:
    if not authorship:
        return set()
    values: list[str] = []
    author = authorship.get("author") or {}
    values.append(str(author.get("orcid") or ""))
    values.append(str(authorship.get("raw_orcid") or ""))
    values.extend(str(item) for item in (author.get("observed_orcids") or []))
    found: set[str] = set()
    for value in values:
        normalized = normalize_orcid(value)
        if normalized:
            found.add(normalized)
    return found


def contributor_roles(authorship: dict[str, Any] | None) -> list[str]:
    roles: list[str] = []
    for item in (authorship or {}).get("contributor_roles") or []:
        name = item.get("display_name") if isinstance(item, dict) else str(item)
        if name and name not in roles:
            roles.append(name)
    return roles


def crossref_author_orcid(message: dict[str, Any] | None, profile_orcid: str | None, author_name: str) -> str | None:
    if not message:
        return None
    expected = normalize_orcid(profile_orcid or "")
    family = (author_name or "").split()[-1].lower() if author_name else ""
    matched: str | None = None
    for author in message.get("author") or []:
        orcid = normalize_orcid(author.get("ORCID") or "")
        if not orcid:
            continue
        if expected and orcid == expected:
            return orcid
        given = author.get("given") or ""
        last = (author.get("family") or author.get("name") or "").lower()
        full = f"{given} {last}".strip()
        if family and last == family:
            matched = orcid
        elif author_name and title_overlap(author_name, full) >= 0.5:
            matched = orcid
    return matched


def contribution_metrics(
    works: list[dict[str, Any]],
    author_id: str,
    profile_orcid: str | None,
    crossref_map: dict[str, dict[str, Any]],
    author_name: str,
    named_open_reviews: int = 0,
) -> ContributionMetrics:
    positioned = 0
    first_or_sole = 0
    last = 0
    middle = 0
    corresponding_known = 0
    corresponding = 0
    lead = 0
    credit_works = 0
    orcid_works = 0
    analyzed = 0
    role_counts: Counter[str] = Counter()
    expected = normalize_orcid(profile_orcid or "")

    for work in works:
        authorship = target_authorship(work, author_id)
        if not authorship:
            continue
        analyzed += 1
        authors = work.get("authorships") or []
        position = authorship.get("author_position")
        if len(authors) == 1:
            position = "sole"
        if position:
            positioned += 1
            if position in {"first", "sole"}:
                first_or_sole += 1
            elif position == "last":
                last += 1
            else:
                middle += 1
        is_corresponding = authorship.get("is_corresponding")
        if is_corresponding is not None:
            corresponding_known += 1
            if is_corresponding:
                corresponding += 1
        if position in {"first", "sole", "last"} or is_corresponding:
            lead += 1
        roles = contributor_roles(authorship)
        if roles:
            credit_works += 1
            role_counts.update(roles)
        listed = authorship_orcids(authorship)
        if expected:
            if expected in listed:
                orcid_works += 1
        elif listed:
            orcid_works += 1

    crossref_hits = 0
    crossref_checked = 0
    for work in works:
        doi = normalize_doi(work.get("doi"))
        message = crossref_map.get(doi or "")
        if not message:
            continue
        crossref_checked += 1
        found = crossref_author_orcid(message, profile_orcid, author_name)
        if found and (not expected or found == expected):
            crossref_hits += 1

    return ContributionMetrics(
        first_or_sole_share=None if not positioned else round(first_or_sole / positioned, 4),
        last_author_share=None if not positioned else round(last / positioned, 4),
        middle_author_share=None if not positioned else round(middle / positioned, 4),
        corresponding_share=None if not corresponding_known else round(corresponding / corresponding_known, 4),
        lead_contribution_share=None if not analyzed else round(lead / analyzed, 4),
        credit_role_coverage=None if not analyzed else round(credit_works / analyzed, 4),
        credit_roles=dict(role_counts.most_common(8)),
        authorship_orcid_share=None if not analyzed else round(orcid_works / analyzed, 4),
        crossref_orcid_share=None if not crossref_checked else round(crossref_hits / crossref_checked, 4),
        named_open_review_count=named_open_reviews,
    )


def crossref_orcid_mismatch_flags(
    works: list[dict[str, Any]],
    crossref_map: dict[str, dict[str, Any]],
    profile_orcid: str | None,
    author_name: str,
) -> list[AuditFlag]:
    expected = normalize_orcid(profile_orcid or "")
    if not expected:
        return []
    flags: list[AuditFlag] = []
    for work in works:
        doi = normalize_doi(work.get("doi"))
        message = crossref_map.get(doi or "")
        found = crossref_author_orcid(message, profile_orcid, author_name)
        if found and found != expected:
            flags.append(
                AuditFlag(
                    severity="HIGH",
                    flag_code="CROSSREF_ORCID_MISMATCH",
                    evidence=(
                        f"Crossref lists ORCID {found} for a same-name author on '{work.get('title') or doi}', "
                        f"which does not match the profile ORCID {expected}."
                    ),
                    affected_dois=[doi] if doi else [],
                    work_id=short_openalex_id(work.get("id")),
                )
            )
    return flags


def service_profile(
    orcid_profile: dict[str, Any] | None,
    named_reviews: list[dict[str, Any]] | None = None,
) -> ServiceProfile:
    reviews = [
        PeerReviewRecord.model_validate(item)
        for item in ((orcid_profile or {}).get("peer_reviews") or [])
    ]
    affiliations = [
        AffiliationRecord.model_validate(item)
        for item in ((orcid_profile or {}).get("affiliations") or [])
    ]
    organizations: list[str] = []
    for review in reviews:
        if review.organization and review.organization not in organizations:
            organizations.append(review.organization)
    named_titles = [str(item.get("title")) for item in (named_reviews or []) if item.get("title")]
    note = (
        "ORCID peer reviews appear only when a publisher or organization deposits them. "
        "An empty list is incomplete coverage, not evidence that the researcher never reviewed."
    )
    if not orcid_profile:
        note = "No ORCID record was available, so publisher-deposited peer-review and service data could not be checked."
    elif not reviews:
        note = (
            "This ORCID record has no public peer-review deposits. "
            "Most journals never write reviews to ORCID, so this is incomplete coverage rather than a negative finding."
        )
    return ServiceProfile(
        orcid_available=bool(orcid_profile),
        peer_review_count=len(reviews),
        peer_review_organizations=organizations[:12],
        peer_reviews=reviews[:20],
        affiliations=affiliations[:16],
        employment_count=int((orcid_profile or {}).get("employment_count") or 0),
        education_count=int((orcid_profile or {}).get("education_count") or 0),
        distinction_count=int((orcid_profile or {}).get("distinction_count") or 0),
        service_count=int((orcid_profile or {}).get("service_count") or 0),
        membership_count=int((orcid_profile or {}).get("membership_count") or 0),
        invited_position_count=int((orcid_profile or {}).get("invited_position_count") or 0),
        funding_count=int((orcid_profile or {}).get("funding_count") or 0),
        research_resource_count=int((orcid_profile or {}).get("research_resource_count") or 0),
        named_open_reviews=named_titles[:12],
        coverage_note=note,
    )
