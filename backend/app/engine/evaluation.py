from __future__ import annotations

from collections import Counter
from statistics import median
from typing import Any

from app.models import (
    AuditFlag,
    CitationMetrics,
    CollaborationMetrics,
    ContributionMetrics,
    CoverageMetrics,
    DimensionScore,
    EvaluationSummary,
    ProfileFingerprint,
    QuartileDistribution,
    ReviewItem,
    ServiceProfile,
    TopicShare,
    WorkAudit,
    YearPoint,
)


def build_timeline(works: list[WorkAudit]) -> list[YearPoint]:
    counts: Counter[int] = Counter()
    citations: Counter[int] = Counter()
    for work in works:
        if not work.publication_year:
            continue
        counts[work.publication_year] += 1
        citations[work.publication_year] += work.cited_by_count
    return [
        YearPoint(year=year, works=counts[year], citations=citations[year])
        for year in sorted(counts)
    ]


def coverage_metrics(
    works: list[WorkAudit],
    crossref_checked: int,
    semantic_matched: int,
    crossref_eligible: int | None = None,
) -> CoverageMetrics:
    doi_count = sum(1 for work in works if work.doi)
    venue_matched = sum(1 for work in works if work.venue_tier in {"SCIMAGO", "DOAJ_VERIFIED", "CONFERENCE"})
    analyzed = len(works) or 1
    crossref_base = doi_count if crossref_eligible is None else crossref_eligible
    confidence = (
        0.35 * (doi_count / analyzed)
        + 0.25 * min(crossref_checked / max(crossref_base, 1), 1)
        + 0.20 * min(semantic_matched / max(doi_count, 1), 1)
        + 0.20 * (venue_matched / analyzed)
    )
    return CoverageMetrics(
        works_analyzed=len(works),
        works_with_doi=doi_count,
        crossref_checked=crossref_checked,
        semantic_scholar_matched=semantic_matched,
        venue_matched=venue_matched,
        confidence=round(confidence, 3),
    )


def computed_h_index(works: list[WorkAudit]) -> int:
    cites = sorted((work.cited_by_count for work in works), reverse=True)
    h_index = 0
    for index, cited in enumerate(cites, start=1):
        if cited >= index:
            h_index = index
        else:
            break
    return h_index


def citation_trend(counts_by_year: list[dict[str, Any]] | None) -> str | None:
    if not counts_by_year:
        return None
    rows = sorted(
        (
            (int(item["year"]), int(item.get("cited_by_count") or 0))
            for item in counts_by_year
            if item.get("year")
        ),
        key=lambda item: item[0],
    )
    if len(rows) < 4:
        return "sparse"
    recent = [cited for _, cited in rows[-3:]]
    earlier = [cited for _, cited in rows[-6:-3]] or [cited for _, cited in rows[:-3]]
    if not earlier:
        return "sparse"
    recent_avg = sum(recent) / len(recent)
    earlier_avg = sum(earlier) / len(earlier)
    if earlier_avg == 0 and recent_avg == 0:
        return "sparse"
    if recent_avg >= earlier_avg * 1.25:
        return "rising"
    if recent_avg <= earlier_avg * 0.75:
        return "declining"
    return "stable"


def career_stage(fingerprint_years: int | None, works_count: int) -> str:
    years = fingerprint_years or 0
    if years <= 8 or works_count < 15:
        return "EARLY_CAREER"
    if years <= 18:
        return "MID_CAREER"
    return "SENIOR"


def career_stage_reading(stage: str, fingerprint: ProfileFingerprint) -> str:
    papers = fingerprint.papers_per_year or 0
    cites = fingerprint.citations_per_work or 0
    if stage == "EARLY_CAREER":
        return (
            f"Career stage is early ({fingerprint.career_years or 0} years, {fingerprint.works_analyzed} analyzed works). "
            f"Output is {papers} papers/year with {cites} citations/work; venue and citation samples are still small."
        )
    if stage == "MID_CAREER":
        return (
            f"Career stage is mid-career ({fingerprint.career_years or 0} years). "
            f"Output is {papers} papers/year with {cites} citations/work and sample h-index {fingerprint.computed_h_index}."
        )
    return (
        f"Career stage is senior ({fingerprint.career_years or 0} years). "
        f"Output is {papers} papers/year with {cites} citations/work and sample h-index {fingerprint.computed_h_index}."
    )


def assign_work_review_priority(work: WorkAudit) -> WorkAudit:
    score = 0
    reasons: list[str] = []
    if work.is_retracted:
        score += 100
        reasons.append("Retracted")
    badge_weights = {
        "Backdated DOI": 40,
        "Title mismatch": 40,
        "Year mismatch": 20,
        "Time-travel refs": 35,
        "Post-coverage venue": 35,
        "Domain mismatch": 40,
        "ORCID mismatch": 40,
        "Unindexed": 8,
        "Crossref update": 25,
    }
    for badge, weight in badge_weights.items():
        if badge in work.badges:
            score += weight
            reasons.append(badge)
    if work.semantic_citation_count is not None and max(work.cited_by_count, work.semantic_citation_count) >= 20:
        high = max(work.cited_by_count, work.semantic_citation_count)
        low = min(work.cited_by_count, work.semantic_citation_count)
        if high >= max(low * 2.5, low + 25):
            score += 18
            reasons.append("Citation source gap")
    if (work.author_count or 0) >= 20:
        score += 10
        reasons.append("Hyperauthored")
    if not work.doi and work.work_type in {"article", "review"}:
        score += 6
        reasons.append("No DOI")
    work.review_priority = min(score, 100)
    work.review_reasons = reasons
    if work.review_priority >= 35 and "Needs review" not in work.badges:
        work.badges.append("Needs review")
    return work


def profile_fingerprint(
    author: dict[str, Any],
    works: list[WorkAudit],
    citation_metrics: CitationMetrics,
    current_year: int,
    collaboration: CollaborationMetrics | None = None,
    topics: list[TopicShare] | None = None,
    orcid_works_count: int | None = None,
    contribution: ContributionMetrics | None = None,
    orcid_listed_doi_count: int | None = None,
    orcid_doi_overlap: int | None = None,
) -> ProfileFingerprint:
    years = sorted(work.publication_year for work in works if work.publication_year)
    citations = [work.cited_by_count for work in works]
    venues = [work.venue_name for work in works if work.venue_name]
    venue_counts = Counter(venues)
    top_venue, top_count = venue_counts.most_common(1)[0] if venue_counts else (None, 0)
    author_counts = [work.author_count for work in works if work.author_count]
    positioned = [work for work in works if work.author_position]
    corresponding = [work for work in works if work.is_corresponding is not None]
    career_start = years[0] if years else None
    career_end = years[-1] if years else None
    career_years = (career_end - career_start + 1) if career_start and career_end else None
    orcid = author.get("orcid")
    type_counts = Counter(work.work_type or "unknown" for work in works)
    repo_share = sum(1 for work in works if work.venue_tier == "REPOSITORY" or work.work_type in {"preprint", "dataset", "software"})
    conference_share = None if not works else round(sum(1 for work in works if work.venue_tier == "CONFERENCE" or work.publication_kind == "conference") / len(works), 4)
    oa_known = [work for work in works if work.is_oa is not None]
    oa_share = None if not oa_known else round(sum(1 for work in oa_known if work.is_oa) / len(oa_known), 4)
    independent = citation_metrics.independent_citation_rate
    return ProfileFingerprint(
        career_start=career_start,
        career_end=career_end,
        career_years=career_years,
        works_analyzed=len(works),
        author_works_count=int(author.get("works_count") or len(works)),
        papers_per_year=None if not career_years else round(len(works) / career_years, 2),
        citations_per_work=None if not works else round(sum(citations) / len(works), 2),
        median_citations=None if not citations else float(median(citations)),
        uncited_share=None if not works else round(sum(1 for value in citations if value == 0) / len(works), 4),
        recent_3y_works=sum(1 for work in works if work.publication_year and work.publication_year >= current_year - 2),
        first_or_sole_author_share=None
        if not positioned
        else round(sum(1 for work in positioned if work.author_position in {"first", "sole"}) / len(positioned), 4),
        last_author_share=None
        if not positioned
        else round(sum(1 for work in positioned if work.author_position == "last") / len(positioned), 4),
        corresponding_share=None
        if not corresponding
        else round(sum(1 for work in corresponding if work.is_corresponding) / len(corresponding), 4),
        hyperauthored_share=None if not works else round(sum(1 for work in works if (work.author_count or 0) >= 20) / len(works), 4),
        mean_author_count=None if not author_counts else round(sum(author_counts) / len(author_counts), 2),
        unique_venues=len(venue_counts),
        top_venue=top_venue,
        top_venue_share=None if not venues else round(top_count / len(venues), 4),
        preprint_or_repo_share=None if not works else round(repo_share / len(works), 4),
        retracted_count=sum(1 for work in works if work.is_retracted),
        orcid_present=bool(orcid),
        computed_h_index=computed_h_index(works),
        listed_h_index=(author.get("summary_stats") or {}).get("h_index"),
        independent_citation_rate=independent,
        citation_trend=citation_trend(author.get("counts_by_year")),
        work_type_counts=dict(type_counts),
        career_stage=career_stage(career_years, int(author.get("works_count") or len(works))),
        unique_coauthors=collaboration.unique_coauthors if collaboration else 0,
        top_coauthor_share=collaboration.top_coauthor_share if collaboration else None,
        name_alternative_count=len(author.get("display_name_alternatives") or []),
        orcid_works_count=orcid_works_count,
        primary_field=(topics[0].field or topics[0].name) if topics else None,
        two_year_mean_citedness=(author.get("summary_stats") or {}).get("2yr_mean_citedness"),
        middle_author_share=contribution.middle_author_share if contribution else None,
        lead_contribution_share=contribution.lead_contribution_share if contribution else None,
        credit_role_coverage=contribution.credit_role_coverage if contribution else None,
        authorship_orcid_share=contribution.authorship_orcid_share if contribution else None,
        conference_share=conference_share,
        oa_share=oa_share,
        orcid_listed_doi_count=orcid_listed_doi_count,
        orcid_doi_overlap=orcid_doi_overlap,
    )


def _status(score: int, incomplete: bool = False) -> str:
    if incomplete:
        return "INCOMPLETE"
    if score >= 75:
        return "STRONG"
    if score >= 50:
        return "MIXED"
    return "WEAK"


def dimension_scores(
    quality: int,
    flags: list[AuditFlag],
    works: list[WorkAudit],
    distribution: QuartileDistribution,
    citation_metrics: CitationMetrics,
    coverage: CoverageMetrics,
    fingerprint: ProfileFingerprint,
    sample_index: bool,
    contribution: ContributionMetrics | None = None,
    service: ServiceProfile | None = None,
) -> list[DimensionScore]:
    identity = 20
    identity_bits = []
    if fingerprint.orcid_present:
        identity += 40
        identity_bits.append("ORCID is present")
    else:
        identity_bits.append("ORCID is missing")
    if fingerprint.author_works_count:
        identity += 20
        identity_bits.append(f"OpenAlex lists {fingerprint.author_works_count} works")
    if fingerprint.works_analyzed >= 8:
        identity += 20
        identity_bits.append(f"{fingerprint.works_analyzed} works were analyzed")
    if any(flag.flag_code in {"ORCID_NAME_MISMATCH", "ORCID_AFFILIATION_MISMATCH", "CROSSREF_ORCID_MISMATCH"} for flag in flags):
        identity = max(identity - 30, 20)
        identity_bits.append("ORCID or Crossref identity records do not fully agree")
    if any(flag.flag_code == "AUTHOR_CLUSTER_MIXED" for flag in flags):
        identity = max(identity - 35, 20)
        identity_bits.append("some OpenAlex works were held out because the published name did not confirm this profile")
    identity = min(identity, 100)

    impact = quality
    impact_detail = (
        f"Quality {quality}/100"
        + (f", mean citations/work {fingerprint.citations_per_work}" if fingerprint.citations_per_work is not None else "")
        + (f", computed h-index {fingerprint.computed_h_index}" if fingerprint.computed_h_index is not None else "")
    )

    journalish = [work for work in works if work.venue_tier != "REPOSITORY"]
    indexed = distribution.Q1 + distribution.Q2 + distribution.Q3 + distribution.Q4 + distribution.DOAJ
    classified = indexed + distribution.Conference
    venue_score = int(round(100 * (indexed + 0.6 * distribution.Conference) / max(len(journalish), 1))) if journalish else 40
    venue_incomplete = sample_index
    venue_detail = (
        f"{indexed} SCImago/DOAJ matches and {distribution.Conference} conference paper(s) among {len(journalish)} non-repository works "
        f"({classified} classified). "
        + ("Local SCImago/DOAJ sample is incomplete. Conference rank is not scored." if sample_index else "Venue tables were queried from the seeded index. Conference rank is not scored.")
    )

    temporal_codes = {
        "BACKDATED_DOI_REGISTRATION",
        "TEMPORAL_REFERENCE_ANOMALY",
        "FUTURE_PUBLICATION_YEAR",
        "PUBLICATION_YEAR_MISMATCH",
        "PUBLICATION_BURST",
    }
    temporal = 100
    temporal_hits = 0
    for flag in flags:
        if flag.flag_code in temporal_codes:
            temporal_hits += 1
            temporal -= 22 if flag.severity == "HIGH" else 10
    temporal = max(temporal, 0)

    independent = citation_metrics.independent_citation_rate
    if independent is None:
        citation_score = 55
        citation_detail = "Citing-works sample was too small to estimate independent citation share."
        citation_incomplete = True
    else:
        citation_score = int(round(independent * 100))
        if citation_metrics.citation_concentration_top3 and citation_metrics.citation_concentration_top3 >= 0.7:
            citation_score = max(citation_score - 15, 0)
        citation_detail = (
            f"Independent citing share {independent:.0%}; self-citation "
            f"{(citation_metrics.self_citation_rate or 0):.1%}; co-author share "
            f"{(citation_metrics.coauthor_citation_share or 0):.1%}."
        )
        citation_incomplete = False

    mismatch_codes = {"DOI_TITLE_MISMATCH", "DUPLICATE_DOI", "CROSSREF_DOI_UNRESOLVED", "DUPLICATE_OR_REPUBLISHED_TITLE"}
    metadata = int(round((coverage.works_with_doi / max(coverage.works_analyzed, 1)) * 55))
    metadata += int(round(min(coverage.crossref_checked / max(coverage.works_with_doi, 1), 1) * 30))
    if not any(flag.flag_code in mismatch_codes for flag in flags):
        metadata += 15
    metadata = min(metadata, 100)

    coverage_score = int(round(coverage.confidence * 100))

    return [
        DimensionScore(key="identity", label="Identity", score=identity, status=_status(identity), detail="; ".join(identity_bits) + "."),
        DimensionScore(key="impact", label="Impact", score=impact, status=_status(impact), detail=impact_detail + "."),
        DimensionScore(
            key="venues",
            label="Venues",
            score=venue_score if not venue_incomplete else min(venue_score, 60),
            status=_status(venue_score, incomplete=venue_incomplete),
            detail=venue_detail,
        ),
        DimensionScore(
            key="temporal",
            label="Temporal integrity",
            score=temporal,
            status=_status(temporal),
            detail=f"{temporal_hits} temporal indicator(s) recorded in the sampled metadata.",
        ),
        DimensionScore(
            key="citations",
            label="Citation independence",
            score=citation_score,
            status=_status(citation_score, incomplete=citation_incomplete),
            detail=citation_detail,
        ),
        DimensionScore(
            key="metadata",
            label="Metadata consistency",
            score=metadata,
            status=_status(metadata),
            detail=(
                f"{coverage.works_with_doi}/{coverage.works_analyzed} works have DOIs; "
                f"Crossref confirmed {coverage.crossref_checked}."
            ),
        ),
        DimensionScore(
            key="coverage",
            label="Evidence coverage",
            score=coverage_score,
            status=_status(coverage_score, incomplete=coverage_score < 55),
            detail=(
                f"DOI, Crossref, Semantic Scholar, and venue matches combine to {coverage.confidence:.0%} coverage confidence."
            ),
        ),
        _contribution_dimension(contribution, fingerprint),
        _service_dimension(service),
    ]


def _contribution_dimension(
    contribution: ContributionMetrics | None,
    fingerprint: ProfileFingerprint,
) -> DimensionScore:
    if not contribution or contribution.lead_contribution_share is None:
        return DimensionScore(
            key="contribution",
            label="Authorship contribution",
            score=40,
            status="INCOMPLETE",
            detail="Author-position data was too sparse to estimate lead contribution.",
        )
    lead = contribution.lead_contribution_share
    score = int(round(lead * 70))
    if contribution.corresponding_share:
        score += int(round(contribution.corresponding_share * 15))
    if contribution.authorship_orcid_share:
        score += int(round(contribution.authorship_orcid_share * 15))
    score = min(score, 100)
    credit = (
        f" CRediT roles were present on {contribution.credit_role_coverage:.0%} of analyzed works."
        if contribution.credit_role_coverage
        else " CRediT contributor roles were not present on the sampled OpenAlex records."
    )
    return DimensionScore(
        key="contribution",
        label="Authorship contribution",
        score=score,
        status=_status(score),
        detail=(
            f"Lead contribution share {lead:.0%} "
            f"(first/sole {(contribution.first_or_sole_share or 0):.0%}, last {(contribution.last_author_share or 0):.0%}, "
            f"corresponding {(contribution.corresponding_share or 0):.0%})."
            f" ORCID appears on {(contribution.authorship_orcid_share or 0):.0%} of authorships."
            + credit
        ),
    )


def _service_dimension(service: ServiceProfile | None) -> DimensionScore:
    if not service or not service.orcid_available:
        return DimensionScore(
            key="service",
            label="Peer review and service",
            score=35,
            status="INCOMPLETE",
            detail="No ORCID record was available for publisher-deposited peer reviews or service activities.",
        )
    if service.peer_review_count == 0 and service.service_count == 0 and service.distinction_count == 0:
        return DimensionScore(
            key="service",
            label="Peer review and service",
            score=40,
            status="INCOMPLETE",
            detail=service.coverage_note,
        )
    score = min(40 + service.peer_review_count * 8 + service.service_count * 4 + service.distinction_count * 4, 100)
    return DimensionScore(
        key="service",
        label="Peer review and service",
        score=score,
        status=_status(score),
        detail=(
            f"ORCID lists {service.peer_review_count} deposited peer review(s), "
            f"{service.service_count} service role(s), and {service.distinction_count} distinction(s). "
            "These records are community-contribution evidence, not a review-quality score."
        ),
    )


def review_queue(flags: list[AuditFlag], works: list[WorkAudit]) -> list[ReviewItem]:
    by_id = {work.work_id: work for work in works}
    items: list[ReviewItem] = []
    seen: set[str] = set()
    ranked = sorted(flags, key=lambda flag: {"HIGH": 0, "MEDIUM": 1, "LOW": 2}.get(flag.severity, 3))
    for flag in ranked:
        work = by_id.get(flag.work_id or "")
        key = f"{flag.flag_code}:{flag.work_id or flag.evidence[:40]}"
        if key in seen:
            continue
        seen.add(key)
        items.append(
            ReviewItem(
                work_id=flag.work_id,
                title=(work.title if work else flag.flag_code.replace("_", " ").title()),
                year=work.publication_year if work else None,
                severity=flag.severity,
                reason=flag.evidence,
                doi=(work.doi if work else (flag.affected_dois[0] if flag.affected_dois else None)),
            )
        )
        if len(items) >= 12:
            break
    if len(items) < 12:
        for work in works:
            if work.is_retracted and work.work_id not in {item.work_id for item in items}:
                items.append(
                    ReviewItem(
                        work_id=work.work_id,
                        title=work.title,
                        year=work.publication_year,
                        severity="HIGH",
                        reason="OpenAlex marks this work as retracted.",
                        doi=work.doi,
                    )
                )
    if len(items) < 12:
        ranked_works = sorted(works, key=lambda work: work.review_priority, reverse=True)
        queued = {item.work_id for item in items}
        for work in ranked_works:
            if work.review_priority < 35 or work.work_id in queued:
                continue
            items.append(
                ReviewItem(
                    work_id=work.work_id,
                    title=work.title,
                    year=work.publication_year,
                    severity="HIGH" if work.review_priority >= 70 else "MEDIUM",
                    reason="; ".join(work.review_reasons) or "This work has stacked review indicators.",
                    doi=work.doi,
                )
            )
            if len(items) >= 12:
                break
    return items[:12]


def evaluation_summary(
    quality: int,
    risk: int,
    grade: str,
    flags: list[AuditFlag],
    works: list[WorkAudit],
    distribution: QuartileDistribution,
    citation_metrics: CitationMetrics,
    coverage: CoverageMetrics,
    fingerprint: ProfileFingerprint,
    dimensions: list[DimensionScore],
    queue: list[ReviewItem],
    sample_index: bool,
    contribution: ContributionMetrics | None = None,
    service: ServiceProfile | None = None,
    incomplete_source: bool = False,
) -> EvaluationSummary:
    high = [flag for flag in flags if flag.severity == "HIGH"]
    medium = [flag for flag in flags if flag.severity == "MEDIUM"]
    provisional = coverage.confidence < 0.55 or incomplete_source
    if high or risk >= 50 or grade in {"D", "F"}:
        review_level = "ELEVATED_REVIEW"
        headline = "Read quality and risk separately: this profile needs manual review because high-severity indicators or a low effective grade were found."
    elif medium or risk >= 24 or grade == "C":
        review_level = "FOCUSED_REVIEW"
        headline = "The profile is mixed: impact, venue evidence, and risk indicators should be weighed together."
    else:
        review_level = "ROUTINE_REVIEW"
        headline = "No high-severity integrity indicators were found in the sampled public metadata."
    if provisional and incomplete_source:
        headline += " The grade is provisional because OpenAlex works were unavailable and the report was assembled from ORCID, Crossref, and DataCite."
    elif provisional:
        headline += " The grade is provisional because evidence coverage is limited."

    quality_reading = (
        f"Quality is {quality}/100. The sampled works average {fingerprint.citations_per_work or 0} citations, "
        f"with listed h-index {fingerprint.listed_h_index if fingerprint.listed_h_index is not None else 'n/a'} "
        f"and sample-computed h-index {fingerprint.computed_h_index}."
    )
    delayed = sum(1 for flag in flags if flag.flag_code == "BACKDATED_DOI_REGISTRATION")
    risk_reading = f"Risk is {risk}/100 from {len(high)} high, {len(medium)} medium, and {len(flags) - len(high) - len(medium)} low indicators. Overall grade {grade}."
    if delayed:
        risk_reading += (
            f" {delayed} delayed DOI registration indicator(s) compare the claimed year with the Crossref deposit date. "
            "A late publisher deposit can create this pattern, so the publisher page should be checked before treating it as a fabricated date."
        )

    strengths: list[str] = []
    concerns: list[str] = []
    if quality >= 70:
        strengths.append(f"Quality score is {quality}/100, with venue and citation impact contributing most of the total.")
    elif quality >= 55:
        strengths.append(f"Quality score is {quality}/100; impact metrics are usable even if the overall grade is pulled down by risk.")
    if distribution.Q1 + distribution.Q2 >= max(3, len(works) // 4):
        strengths.append(f"{distribution.Q1 + distribution.Q2} works map to SCImago Q1/Q2 venues.")
    if distribution.Conference:
        strengths.append(
            f"{distribution.Conference} work(s) are identified as conference papers from OpenAlex or Crossref metadata."
        )
    if coverage.works_with_doi / max(coverage.works_analyzed, 1) >= 0.7:
        strengths.append("Most analyzed works have DOIs that can be checked against Crossref.")
    if citation_metrics.self_citation_rate is not None and citation_metrics.self_citation_rate <= 0.15:
        strengths.append(f"Self-citation in the citing-works sample is {citation_metrics.self_citation_rate:.1%}.")
    if fingerprint.first_or_sole_author_share is not None and fingerprint.first_or_sole_author_share >= 0.35:
        strengths.append(f"The author is first or sole author on {fingerprint.first_or_sole_author_share:.0%} of positioned works.")
    if fingerprint.citation_trend == "rising":
        strengths.append("OpenAlex yearly citation counts are rising relative to the previous three-year window.")
    if fingerprint.orcid_present:
        strengths.append("An ORCID is attached, which makes identity confirmation more reliable.")
    if contribution and contribution.lead_contribution_share is not None and contribution.lead_contribution_share >= 0.4:
        strengths.append(
            f"The author is first, last, sole, or corresponding on {contribution.lead_contribution_share:.0%} of analyzed works."
        )
    if contribution and contribution.credit_roles:
        top_roles = ", ".join(list(contribution.credit_roles)[:3])
        strengths.append(f"OpenAlex CRediT roles include {top_roles}.")
    if service and service.peer_review_count:
        orgs = ", ".join(service.peer_review_organizations[:3]) or "depositing organizations"
        strengths.append(
            f"ORCID lists {service.peer_review_count} publisher-deposited peer review(s) from {orgs}."
        )
    if service and service.named_open_reviews:
        strengths.append(
            f"OpenAlex lists {len(service.named_open_reviews)} named open peer-review report(s) under this author."
        )

    for flag in high + medium:
        concerns.append(f"{flag.flag_code.replace('_', ' ').title()}: {flag.evidence}")
    if sample_index and distribution.Unindexed:
        concerns.append(
            f"{distribution.Unindexed} analyzed works are unmatched in the current local SCImago/DOAJ sample; this is an index-coverage limit, not a venue verdict."
        )
    elif distribution.Unindexed > distribution.Q1 + distribution.DOAJ + distribution.Conference and works:
        concerns.append(
            f"{distribution.Unindexed} analyzed works are unindexed in the current SCImago/DOAJ tables."
        )
    if coverage.confidence < 0.55:
        concerns.append(
            f"Evidence coverage is limited ({coverage.confidence:.0%}); missing DOI, venue, or citation data reduces certainty."
        )
    if fingerprint.listed_h_index is not None and fingerprint.computed_h_index is not None:
        if fingerprint.author_works_count <= fingerprint.works_analyzed + 3 and abs(fingerprint.listed_h_index - fingerprint.computed_h_index) >= 4:
            concerns.append(
                f"Listed h-index {fingerprint.listed_h_index} differs from the h-index computed on the analyzed works ({fingerprint.computed_h_index})."
            )

    checks = [
        "Confirm the OpenAlex author identity against ORCID and the publication list before relying on the grade.",
        "Open the DOI evidence for every HIGH flag and compare publisher pages with Crossref registration dates.",
        "Use the review queue to inspect the specific works behind each indicator.",
    ]
    if sample_index:
        checks.append("Treat venue results as incomplete until the full SCImago and DOAJ dumps are seeded.")
    if citation_metrics.citing_sample_size:
        checks.append(
            f"Citation rates are based on a sample of {citation_metrics.citing_sample_size} citing works, not the full citation graph."
        )
    if fingerprint.author_works_count > fingerprint.works_analyzed:
        checks.append(
            f"The audit analyzed {fingerprint.works_analyzed} of {fingerprint.author_works_count} OpenAlex works."
        )
    if fingerprint.orcid_works_count is not None:
        checks.append(
            f"ORCID currently lists {fingerprint.orcid_works_count} work groups; compare that list with the OpenAlex publications."
        )
    if service:
        checks.append(service.coverage_note)
    if contribution and (contribution.credit_role_coverage or 0) < 0.15:
        checks.append(
            "Most works lack CRediT contributor roles, so contribution is estimated from author position and corresponding-author flags."
        )
    stage = fingerprint.career_stage or career_stage(fingerprint.career_years, fingerprint.author_works_count)

    return EvaluationSummary(
        review_level=review_level,
        headline=headline,
        quality_reading=quality_reading,
        risk_reading=risk_reading,
        strengths=strengths[:6],
        concerns=concerns[:8],
        recommended_checks=checks,
        dimensions=dimensions,
        review_queue=queue,
        provisional=provisional,
        career_stage_reading=career_stage_reading(stage, fingerprint),
        contribution_reading=_contribution_reading(contribution),
        service_reading=_service_reading(service),
    )


def _contribution_reading(contribution: ContributionMetrics | None) -> str:
    if not contribution or contribution.lead_contribution_share is None:
        return "Authorship contribution could not be estimated from the current sample."
    return (
        f"Lead contribution is {contribution.lead_contribution_share:.0%} of analyzed works. "
        f"First/sole {(contribution.first_or_sole_share or 0):.0%}, last author {(contribution.last_author_share or 0):.0%}, "
        f"middle author {(contribution.middle_author_share or 0):.0%}, corresponding {(contribution.corresponding_share or 0):.0%}. "
        f"ORCID is attached to {(contribution.authorship_orcid_share or 0):.0%} of authorships"
        + (
            f" and Crossref lists a matching ORCID on {(contribution.crossref_orcid_share or 0):.0%} of sampled DOI records."
            if contribution.crossref_orcid_share is not None
            else "."
        )
    )


def _service_reading(service: ServiceProfile | None) -> str:
    if not service:
        return "Peer-review and service records were not collected."
    if not service.orcid_available:
        return service.coverage_note
    return (
        f"ORCID lists {service.peer_review_count} deposited peer review(s), "
        f"{service.employment_count} employment(s), {service.service_count} service role(s), "
        f"and {service.funding_count} funding record(s). {service.coverage_note}"
    )
