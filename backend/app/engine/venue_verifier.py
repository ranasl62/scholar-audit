from __future__ import annotations

from collections import Counter
from typing import Any

from app.engine.conferences import crossref_record_type, is_conference_work, publication_kind
from app.engine.forensics import DATACITE_PREFIXES
from app.engine.identifiers import decode_markup, extract_domain, normalize_doi, normalize_issn, root_domain, work_key
from app.engine.journal_index import JournalRecord
from app.models import AuditFlag, QuartileDistribution, VenueTier, WorkAudit

KNOWN_REPOSITORIES = {
    "doi.org",
    "dx.doi.org",
    "arxiv.org",
    "ncbi.nlm.nih.gov",
    "pubmed.ncbi.nlm.nih.gov",
    "pmc.ncbi.nlm.nih.gov",
    "sciencedirect.com",
    "springer.com",
    "link.springer.com",
    "wiley.com",
    "onlinelibrary.wiley.com",
    "ieee.org",
    "ieeexplore.ieee.org",
    "nature.com",
    "science.org",
    "tandfonline.com",
    "oup.com",
    "academic.oup.com",
    "sagepub.com",
    "journals.sagepub.com",
    "cambridge.org",
    "biorxiv.org",
    "medrxiv.org",
    "ssrn.com",
    "jstor.org",
    "acm.org",
    "dl.acm.org",
}

REPOSITORY_SOURCE_TYPES = {"repository", "preprint"}
JOURNALISH_TYPES = {"journal", "conference", "book series", "ebook platform"}


def best_location(work: dict[str, Any]) -> dict[str, Any]:
    candidates: list[dict[str, Any]] = []
    primary = work.get("primary_location")
    if primary:
        candidates.append(primary)
    for location in work.get("locations") or []:
        if location not in candidates:
            candidates.append(location)
    if not candidates:
        return {}

    def rank(location: dict[str, Any]) -> tuple[int, int]:
        source = location.get("source") or {}
        source_type = (source.get("type") or "").lower()
        has_issn = 0 if source.get("issn_l") or source.get("issn") else 1
        if source_type in JOURNALISH_TYPES:
            type_rank = 0 if source_type == "journal" else 1
        elif source_type in REPOSITORY_SOURCE_TYPES:
            type_rank = 6
        else:
            type_rank = 4
        return (type_rank, has_issn)

    return sorted(candidates, key=rank)[0]


def work_issns(work: dict[str, Any]) -> list[str]:
    source = (best_location(work).get("source") or {})
    values: list[str] = []
    issn_l = normalize_issn(source.get("issn_l"))
    if issn_l:
        values.append(issn_l)
    for issn in source.get("issn") or []:
        normalized = normalize_issn(issn)
        if normalized and normalized not in values:
            values.append(normalized)
    return values


def match_journal(issns: list[str], journals: dict[str, JournalRecord]) -> JournalRecord | None:
    for issn in issns:
        if issn in journals:
            return journals[issn]
    return None


def classify_venue(
    work: dict[str, Any],
    journal: JournalRecord | None,
    crossref_message: dict[str, Any] | None = None,
) -> VenueTier:
    source = (best_location(work).get("source") or {})
    source_type = (source.get("type") or "").lower()
    doi = normalize_doi(work.get("doi"))
    issns = work_issns(work)
    if journal and journal.in_scimago:
        return "SCIMAGO"
    if journal and journal.in_doaj:
        return "DOAJ_VERIFIED"
    if source.get("is_in_doaj"):
        return "DOAJ_VERIFIED"
    if is_conference_work(work, crossref_message):
        return "CONFERENCE"
    if source_type in REPOSITORY_SOURCE_TYPES:
        return "REPOSITORY"
    if doi and doi.startswith(DATACITE_PREFIXES):
        return "REPOSITORY"
    if (crossref_message or {}).get("agency") == "datacite":
        return "REPOSITORY"
    if not doi and not issns:
        return "UNINDEXED_VENUE"
    return "UNINDEXED_VENUE"


def venue_weight(tier: VenueTier, quartile: str | None) -> float:
    if tier == "SCIMAGO":
        return {"Q1": 1.0, "Q2": 0.75, "Q3": 0.45, "Q4": 0.25}.get(quartile or "", 0.25)
    if tier == "DOAJ_VERIFIED":
        return 0.35
    if tier == "CONFERENCE":
        # Public metadata can identify a conference paper, but no complete free conference-rank dump is bundled.
        return 0.32
    if tier == "REPOSITORY":
        return 0.20
    return 0.0


def distribution_from_audits(audits: list[WorkAudit]) -> QuartileDistribution:
    distribution = QuartileDistribution()
    for audit in audits:
        if audit.venue_tier == "SCIMAGO" and audit.quartile in {"Q1", "Q2", "Q3", "Q4"}:
            setattr(distribution, audit.quartile, getattr(distribution, audit.quartile) + 1)
        elif audit.venue_tier == "DOAJ_VERIFIED":
            distribution.DOAJ += 1
        elif audit.venue_tier == "CONFERENCE":
            distribution.Conference += 1
        elif audit.venue_tier == "REPOSITORY":
            distribution.Repository += 1
        else:
            distribution.Unindexed += 1
    return distribution


def is_known_repository(domain: str | None) -> bool:
    if not domain:
        return False
    if domain in KNOWN_REPOSITORIES:
        return True
    return any(domain.endswith(f".{known}") for known in KNOWN_REPOSITORIES)


def open_access_fields(work: dict[str, Any]) -> tuple[bool | None, str | None]:
    payload = work.get("open_access") or {}
    if not payload:
        return None, None
    is_oa = payload.get("is_oa")
    status = payload.get("oa_status")
    return (bool(is_oa) if is_oa is not None else None), (str(status) if status else None)


def verify_venues(
    works: list[dict[str, Any]],
    journals: dict[str, JournalRecord],
    emit_unindexed_ratio: bool = True,
    crossref_map: dict[str, dict[str, Any]] | None = None,
) -> tuple[list[WorkAudit], list[AuditFlag], QuartileDistribution]:
    audits: list[WorkAudit] = []
    flags: list[AuditFlag] = []
    unindexed = 0
    records = crossref_map or {}

    for work in works:
        issns = work_issns(work)
        journal = match_journal(issns, journals)
        doi = normalize_doi(work.get("doi"))
        crossref_message = records.get(doi) if doi else None
        tier = classify_venue(work, journal, crossref_message)
        quartile = journal.quartile if journal and journal.in_scimago else None
        location = best_location(work)
        source = location.get("source") or {}
        landing = location.get("landing_page_url") or (work.get("primary_location") or {}).get("landing_page_url")
        badges: list[str] = []
        year = work.get("publication_year")
        is_oa, oa_status = open_access_fields(work)

        if journal and journal.in_scimago and journal.coverage_end_year and year and year > journal.coverage_end_year:
            flags.append(
                AuditFlag(
                    severity="HIGH",
                    flag_code="POST_DISCONTINUATION_VENUE",
                    evidence=(
                        f"{work.get('title') or 'Untitled'} lists publication year {year} in "
                        f"{journal.title}, whose SCImago coverage ends in {journal.coverage_end_year}."
                    ),
                    affected_dois=[doi] if doi else [],
                    work_id=work_key(work),
                )
            )
            badges.append("Post-coverage venue")

        domain = extract_domain(landing)
        official = journal.official_domain if journal else None
        if (
            journal
            and journal.quartile in {"Q1", "Q2"}
            and official
            and domain
            and not is_known_repository(domain)
            and root_domain(domain) != root_domain(official)
        ):
            flags.append(
                AuditFlag(
                    severity="HIGH",
                    flag_code="POTENTIAL_HIJACKED_JOURNAL",
                    evidence=(
                        f"ISSN match for {journal.title} ({journal.quartile}) but landing domain "
                        f"{domain} differs from official domain {official}."
                    ),
                    affected_dois=[doi] if doi else [],
                    work_id=work_key(work),
                )
            )
            badges.append("Domain mismatch")

        if work.get("is_retracted"):
            badges.append("Retracted")

        if tier == "SCIMAGO" and quartile in {"Q1", "Q2", "Q3", "Q4"}:
            badges.append(quartile)
        elif tier == "DOAJ_VERIFIED":
            badges.append("DOAJ")
        elif tier == "CONFERENCE":
            badges.append("Conference")
        elif tier == "REPOSITORY":
            badges.append("Repository")
        else:
            unindexed += 1
            badges.append("Unindexed")
        if is_oa:
            badges.append("Open access")

        audits.append(
            WorkAudit(
                work_id=work_key(work),
                title=decode_markup(work.get("title")) or "Untitled",
                doi=doi,
                publication_year=year,
                venue_name=decode_markup(source.get("display_name") or (journal.title if journal else None)),
                issn=issns[0] if issns else None,
                venue_tier=tier,
                quartile=quartile,
                cited_by_count=int(work.get("cited_by_count") or 0),
                fwci=work.get("fwci"),
                is_retracted=bool(work.get("is_retracted")),
                landing_page_url=landing,
                badges=badges,
                work_type=work.get("type"),
                publication_kind=publication_kind(work, tier, crossref_message),
                is_oa=is_oa,
                oa_status=oa_status,
                crossref_type=crossref_record_type(crossref_message),
                author_count=len(work.get("authorships") or []),
            )
        )

    total = len(works) or 1
    if emit_unindexed_ratio and unindexed / total > 0.40:
        flags.append(
            AuditFlag(
                severity="MEDIUM",
                flag_code="HIGH_UNINDEXED_RATIO",
                evidence=(
                    f"{unindexed} of {len(works)} works ({unindexed / total:.0%}) are not matched "
                    "to SCImago or DOAJ by ISSN and are not identified as conference papers."
                ),
            )
        )

    return audits, flags, distribution_from_audits(audits)


def refine_venues_with_crossref(
    works: list[dict[str, Any]],
    audits: list[WorkAudit],
    crossref_map: dict[str, dict[str, Any]],
) -> QuartileDistribution:
    raw_by_id = {work_key(work): work for work in works}
    for audit in audits:
        message = crossref_map.get(audit.doi or "")
        if not message:
            continue
        audit.crossref_type = crossref_record_type(message)
        raw = raw_by_id.get(audit.work_id) or {}
        if audit.venue_tier == "UNINDEXED_VENUE" and is_conference_work(raw, message):
            audit.venue_tier = "CONFERENCE"
            audit.badges = [badge for badge in audit.badges if badge != "Unindexed"]
            if "Conference" not in audit.badges:
                audit.badges.append("Conference")
        audit.publication_kind = publication_kind(raw, audit.venue_tier, message)
    return distribution_from_audits(audits)


def quartile_counts(audits: list[WorkAudit]) -> Counter:
    return Counter(audit.quartile or audit.venue_tier for audit in audits)
