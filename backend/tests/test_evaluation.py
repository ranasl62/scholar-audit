from app.engine.evaluation import (
    assign_work_review_priority,
    career_stage,
    computed_h_index,
    coverage_metrics,
    dimension_scores,
    evaluation_summary,
    profile_fingerprint,
    review_queue,
)
from app.models import AuditFlag, CitationMetrics, QuartileDistribution, WorkAudit


def _work(**kwargs) -> WorkAudit:
    payload = {
        "work_id": "W1",
        "title": "Example work",
        "venue_tier": "SCIMAGO",
        "quartile": "Q1",
        "cited_by_count": 12,
        "publication_year": 2020,
        "doi": "10.1000/xyz",
        "author_count": 3,
        "author_position": "first",
        "venue_name": "Journal of Examples",
    }
    payload.update(kwargs)
    return WorkAudit(**payload)


def test_fingerprint_and_h_index():
    works = [
        _work(work_id="W1", cited_by_count=20, publication_year=2018, author_position="first"),
        _work(work_id="W2", cited_by_count=8, publication_year=2019, author_position="last"),
        _work(work_id="W3", cited_by_count=2, publication_year=2021, author_position="sole"),
    ]
    assert computed_h_index(works) == 2
    fingerprint = profile_fingerprint(
        {
            "orcid": "0000-0002-1825-0097",
            "works_count": 3,
            "summary_stats": {"h_index": 2},
            "counts_by_year": [
                {"year": 2018, "cited_by_count": 4},
                {"year": 2019, "cited_by_count": 5},
                {"year": 2020, "cited_by_count": 6},
                {"year": 2021, "cited_by_count": 12},
                {"year": 2022, "cited_by_count": 14},
                {"year": 2023, "cited_by_count": 16},
            ],
        },
        works,
        CitationMetrics(independent_citation_rate=0.9),
        2027,
    )
    assert fingerprint.orcid_present
    assert fingerprint.computed_h_index == 2
    assert fingerprint.citation_trend == "rising"
    assert fingerprint.first_or_sole_author_share == 0.6667


def test_evaluation_separates_quality_and_risk():
    works = [_work(work_id=f"W{i}", publication_year=2016 + i) for i in range(6)]
    flags = [
        AuditFlag(
            severity="HIGH",
            flag_code="BACKDATED_DOI_REGISTRATION",
            evidence="Claimed 2014 vs Crossref 2019",
            work_id="W1",
            affected_dois=["10.1000/xyz"],
        )
    ]
    citation = CitationMetrics(
        citing_sample_size=40,
        self_citation_rate=0.05,
        coauthor_citation_share=0.05,
        independent_citation_rate=0.9,
        citation_concentration_top3=0.4,
    )
    coverage = coverage_metrics(works, 6, 6)
    fingerprint = profile_fingerprint({"orcid": "x", "works_count": 6, "summary_stats": {"h_index": 6}}, works, citation, 2027)
    distribution = QuartileDistribution(Q1=6)
    dimensions = dimension_scores(72, flags, works, distribution, citation, coverage, fingerprint, sample_index=False)
    queue = review_queue(flags, works)
    summary = evaluation_summary(
        72,
        25,
        "C",
        flags,
        works,
        distribution,
        citation,
        coverage,
        fingerprint,
        dimensions,
        queue,
        sample_index=False,
    )
    assert summary.review_level == "FOCUSED_REVIEW" or summary.review_level == "ELEVATED_REVIEW"
    assert "Quality is 72/100" in summary.quality_reading
    assert "Risk is 25/100" in summary.risk_reading
    assert "late publisher deposit" in summary.risk_reading
    assert any(item.key == "temporal" for item in summary.dimensions)
    assert summary.review_queue[0].work_id == "W1"
    assert career_stage(19, 50) == "SENIOR"
    flagged = assign_work_review_priority(_work(badges=["Backdated DOI"], is_retracted=False))
    assert flagged.review_priority >= 40
    assert "Needs review" in flagged.badges
    fallback = evaluation_summary(
        29,
        22,
        "F",
        flags,
        works,
        distribution,
        citation,
        coverage,
        fingerprint,
        dimensions,
        queue,
        sample_index=False,
        incomplete_source=True,
    )
    assert fallback.provisional is True
    assert "OpenAlex works were unavailable" in fallback.headline
