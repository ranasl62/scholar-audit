from app.engine.scorer import (
    doi_coverage_ratio,
    grade_from_scores,
    quality_score,
    risk_score,
    sustained_productivity,
)
from app.models import AuditFlag, WorkAudit


def _work(**kwargs) -> WorkAudit:
    payload = {
        "work_id": "W1",
        "title": "Example",
        "venue_tier": "SCIMAGO",
        "quartile": "Q1",
        "cited_by_count": 10,
        "fwci": 2.4,
        "doi": "10.1000/xyz",
        "publication_year": 2020,
    }
    payload.update(kwargs)
    return WorkAudit(**payload)


def test_clean_a_grade_profile():
    works = [
        _work(work_id=f"W{i}", publication_year=2016 + i, fwci=2.8, influential_citation_count=12, semantic_citation_count=80)
        for i in range(8)
    ]
    quality, breakdown = quality_score(
        works,
        mean_fwci=2.8,
        influential_ratio=0.15,
        doi_coverage=1.0,
        year_span_coverage=1.0,
    )
    risk = risk_score([])
    grade, effective = grade_from_scores(quality, risk)
    assert risk == 0
    assert quality >= 85
    assert grade == "A"
    assert effective >= 85
    assert breakdown.venue_points == 35


def test_high_risk_drops_grade():
    flags = [
        AuditFlag(severity="HIGH", flag_code="BACKDATED_DOI_REGISTRATION", evidence="gap"),
        AuditFlag(severity="HIGH", flag_code="RETRACTED_PUBLICATION", evidence="retracted"),
        AuditFlag(severity="HIGH", flag_code="POST_DISCONTINUATION_VENUE", evidence="ended"),
    ]
    risk = risk_score(flags)
    assert risk == 75
    grade, effective = grade_from_scores(80, risk)
    assert effective == 80 - 45
    assert grade == "F"


def test_unindexed_profile_has_low_venue_points():
    works = [_work(venue_tier="UNINDEXED_VENUE", quartile=None, fwci=0.2, doi=None) for _ in range(5)]
    quality, breakdown = quality_score(works, 0.2, 0.0, 0.0, 0.4)
    assert breakdown.venue_points == 0
    assert quality < 40


def test_risk_score_caps_at_100():
    flags = [AuditFlag(severity="HIGH", flag_code="X", evidence="e") for _ in range(8)]
    assert risk_score(flags) == 100


def test_missing_semantic_scholar_rescales_quality():
    works = [_work() for _ in range(4)]
    with_s2, _ = quality_score(works, 2.8, 0.15, 1.0, 1.0)
    without_s2, breakdown = quality_score(works, 2.8, None, 1.0, 1.0)
    assert breakdown.influential_points == 0
    assert without_s2 >= 85
    assert with_s2 >= 85


def test_empty_works_edge_case():
    quality, _ = quality_score([], None, None, 0.0, 0.0)
    assert quality == 0
    assert doi_coverage_ratio([]) == 0.0
    assert sustained_productivity([]) == 0.0
    grade, _ = grade_from_scores(0, 0)
    assert grade == "F"


def test_medium_and_low_flag_weights():
    flags = [
        AuditFlag(severity="MEDIUM", flag_code="HIGH_UNINDEXED_RATIO", evidence="ratio"),
        AuditFlag(severity="LOW", flag_code="NOTE", evidence="note"),
    ]
    assert risk_score(flags) == 17
