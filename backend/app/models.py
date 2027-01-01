from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field


Severity = Literal["HIGH", "MEDIUM", "LOW"]
VenueTier = Literal["SCIMAGO", "DOAJ_VERIFIED", "CONFERENCE", "UNINDEXED_VENUE", "REPOSITORY"]
Grade = Literal["A+", "A", "B", "C", "D", "F"]


class ProfileLink(BaseModel):
    label: str
    url: str
    source: str


class HeldOutWork(BaseModel):
    work_id: str
    title: str
    doi: str | None = None
    publication_year: int | None = None
    venue_name: str | None = None
    cited_by_count: int = 0
    published_name: str | None = None
    crossref_name: str | None = None
    status: str
    reason: str


class IdentityCheck(BaseModel):
    canonical_name: str
    cluster_works_count: int = 0
    cluster_cited_by_count: int = 0
    confirmed_works_count: int = 0
    held_out_count: int = 0
    mixed_cluster: bool = False
    summary: str = ""


class AuthorCandidate(BaseModel):
    openalex_id: str
    display_name: str
    orcid: str | None = None
    institution: str | None = None
    works_count: int = 0
    cited_by_count: int = 0
    hint: str | None = None


class SearchResponse(BaseModel):
    query: str
    kind: str
    needs_name: bool = False
    scholar_user_id: str | None = None
    extracted_name: str | None = None
    extracted_orcid: str | None = None
    extracted_titles: list[str] = Field(default_factory=list)
    message: str | None = None
    candidates: list[AuthorCandidate] = Field(default_factory=list)


class AuditFlag(BaseModel):
    severity: Severity
    flag_code: str
    evidence: str
    affected_dois: list[str] = Field(default_factory=list)
    work_id: str | None = None


class WorkAudit(BaseModel):
    work_id: str
    title: str
    doi: str | None = None
    publication_year: int | None = None
    venue_name: str | None = None
    issn: str | None = None
    venue_tier: VenueTier
    quartile: str | None = None
    cited_by_count: int = 0
    fwci: float | None = None
    is_retracted: bool = False
    landing_page_url: str | None = None
    badges: list[str] = Field(default_factory=list)
    crossref_created: str | None = None
    influential_citation_count: int | None = None
    semantic_citation_count: int | None = None
    work_type: str | None = None
    publication_kind: str | None = None
    is_oa: bool | None = None
    oa_status: str | None = None
    crossref_type: str | None = None
    author_count: int | None = None
    author_position: str | None = None
    is_corresponding: bool | None = None
    citation_percentile: float | None = None
    primary_topic: str | None = None
    review_priority: int = 0
    review_reasons: list[str] = Field(default_factory=list)
    contributor_roles: list[str] = Field(default_factory=list)
    authorship_orcid: str | None = None
    crossref_orcid: str | None = None


class QuartileDistribution(BaseModel):
    Q1: int = 0
    Q2: int = 0
    Q3: int = 0
    Q4: int = 0
    DOAJ: int = 0
    Conference: int = 0
    Unindexed: int = 0
    Repository: int = 0


class ScoreBreakdown(BaseModel):
    fwci_points: float
    venue_points: float
    influential_points: float
    productivity_points: float
    mean_fwci: float | None = None
    influential_ratio: float | None = None
    doi_coverage: float = 0.0


class YearPoint(BaseModel):
    year: int
    works: int = 0
    citations: int = 0


class CitationMetrics(BaseModel):
    citing_sample_size: int = 0
    self_citation_rate: float | None = None
    coauthor_citation_share: float | None = None
    citation_concentration_top3: float | None = None
    frequent_coauthor_count: int = 0
    independent_citation_rate: float | None = None
    early_citation_share: float | None = None
    citation_source_gap_share: float | None = None


class CoverageMetrics(BaseModel):
    works_analyzed: int = 0
    works_with_doi: int = 0
    crossref_checked: int = 0
    semantic_scholar_matched: int = 0
    venue_matched: int = 0
    confidence: float = 0.0


class DimensionScore(BaseModel):
    key: str
    label: str
    score: int
    status: str
    detail: str


class ProfileFingerprint(BaseModel):
    career_start: int | None = None
    career_end: int | None = None
    career_years: int | None = None
    works_analyzed: int = 0
    author_works_count: int = 0
    papers_per_year: float | None = None
    citations_per_work: float | None = None
    median_citations: float | None = None
    uncited_share: float | None = None
    recent_3y_works: int = 0
    first_or_sole_author_share: float | None = None
    last_author_share: float | None = None
    corresponding_share: float | None = None
    hyperauthored_share: float | None = None
    mean_author_count: float | None = None
    unique_venues: int = 0
    top_venue: str | None = None
    top_venue_share: float | None = None
    preprint_or_repo_share: float | None = None
    retracted_count: int = 0
    orcid_present: bool = False
    computed_h_index: int | None = None
    listed_h_index: int | None = None
    independent_citation_rate: float | None = None
    citation_trend: str | None = None
    work_type_counts: dict[str, int] = Field(default_factory=dict)
    career_stage: str | None = None
    unique_coauthors: int = 0
    top_coauthor_share: float | None = None
    name_alternative_count: int = 0
    orcid_works_count: int | None = None
    primary_field: str | None = None
    two_year_mean_citedness: float | None = None
    middle_author_share: float | None = None
    lead_contribution_share: float | None = None
    credit_role_coverage: float | None = None
    authorship_orcid_share: float | None = None
    conference_share: float | None = None
    oa_share: float | None = None
    orcid_listed_doi_count: int | None = None
    orcid_doi_overlap: int | None = None


class ReviewItem(BaseModel):
    work_id: str | None = None
    title: str
    year: int | None = None
    severity: str
    reason: str
    doi: str | None = None


class EvaluationSummary(BaseModel):
    review_level: str
    headline: str
    quality_reading: str = ""
    risk_reading: str = ""
    strengths: list[str] = Field(default_factory=list)
    concerns: list[str] = Field(default_factory=list)
    recommended_checks: list[str] = Field(default_factory=list)
    dimensions: list[DimensionScore] = Field(default_factory=list)
    review_queue: list[ReviewItem] = Field(default_factory=list)
    provisional: bool = False
    career_stage_reading: str = ""
    contribution_reading: str = ""
    service_reading: str = ""


class TopicShare(BaseModel):
    name: str
    count: int = 0
    share: float = 0.0
    field: str | None = None


class CollaborationMetrics(BaseModel):
    unique_coauthors: int = 0
    top_coauthors: list[str] = Field(default_factory=list)
    top_coauthor_share: float | None = None
    closed_team_share: float | None = None
    international_share: float | None = None


class PeerReviewRecord(BaseModel):
    organization: str | None = None
    role: str | None = None
    review_type: str | None = None
    year: int | None = None
    source: str | None = None
    review_group_id: str | None = None


class AffiliationRecord(BaseModel):
    kind: str
    organization: str | None = None
    role: str | None = None
    department: str | None = None
    start_year: int | None = None
    end_year: int | None = None
    source: str | None = None


class ContributionMetrics(BaseModel):
    first_or_sole_share: float | None = None
    last_author_share: float | None = None
    middle_author_share: float | None = None
    corresponding_share: float | None = None
    lead_contribution_share: float | None = None
    credit_role_coverage: float | None = None
    credit_roles: dict[str, int] = Field(default_factory=dict)
    authorship_orcid_share: float | None = None
    crossref_orcid_share: float | None = None
    named_open_review_count: int = 0


class ServiceProfile(BaseModel):
    orcid_available: bool = False
    peer_review_count: int = 0
    peer_review_organizations: list[str] = Field(default_factory=list)
    peer_reviews: list[PeerReviewRecord] = Field(default_factory=list)
    affiliations: list[AffiliationRecord] = Field(default_factory=list)
    employment_count: int = 0
    education_count: int = 0
    distinction_count: int = 0
    service_count: int = 0
    membership_count: int = 0
    invited_position_count: int = 0
    funding_count: int = 0
    research_resource_count: int = 0
    named_open_reviews: list[str] = Field(default_factory=list)
    coverage_note: str = (
        "ORCID peer reviews appear only when a publisher or organization deposits them. "
        "An empty list is incomplete coverage, not evidence that the researcher never reviewed."
    )


class AuditReport(BaseModel):
    openalex_id: str
    full_name: str
    orcid: str | None = None
    affiliation: str | None = None
    h_index: int | None = None
    i10_index: int | None = None
    works_count: int = 0
    cited_by_count: int = 0
    overall_grade: Grade
    quality_score: int
    risk_score: int
    effective_score: float
    score_breakdown: ScoreBreakdown
    quartile_distribution: QuartileDistribution
    flags: list[AuditFlag] = Field(default_factory=list)
    works: list[WorkAudit] = Field(default_factory=list)
    framing: str = "Statistical, Temporal & Venue Risk Indicators"
    sources: list[str] = Field(
        default_factory=lambda: [
            "OpenAlex",
            "Semantic Scholar",
            "Crossref",
            "SCImago",
            "DOAJ",
            "ORCID",
            "DOI.org",
            "DataCite",
        ]
    )
    cached: bool = False
    report_source: str = "openalex"
    generated_at: datetime
    notes: list[str] = Field(default_factory=list)
    timeline: list[YearPoint] = Field(default_factory=list)
    citation_metrics: CitationMetrics = Field(default_factory=CitationMetrics)
    coverage: CoverageMetrics = Field(default_factory=CoverageMetrics)
    fingerprint: ProfileFingerprint | None = None
    collaboration: CollaborationMetrics | None = None
    contribution: ContributionMetrics | None = None
    service: ServiceProfile | None = None
    topics: list[TopicShare] = Field(default_factory=list)
    evaluation: EvaluationSummary | None = None
    identity: IdentityCheck | None = None
    held_out_works: list[HeldOutWork] = Field(default_factory=list)
    profile_links: list[ProfileLink] = Field(default_factory=list)
    related_profiles: list[AuthorCandidate] = Field(default_factory=list)
    report_version: int = 3
    raw: dict[str, Any] | None = None
