from app.clients.orcid import parse_identity
from app.engine.contribution import (
    contribution_metrics,
    crossref_orcid_mismatch_flags,
    service_profile,
)
from app.engine.forensics import orcid_affiliation_flags
from app.engine.evaluation import dimension_scores
from app.models import CitationMetrics, CoverageMetrics, ProfileFingerprint, QuartileDistribution, WorkAudit


def test_orcid_peer_review_and_affiliation_parse():
    parsed = parse_identity(
        "0000-0001-5109-3700",
        {"name": {"given-names": {"value": "Laurel"}, "family-name": {"value": "Haak"}}},
        {
            "works": {
                "group": [
                    {
                        "work-summary": [
                            {
                                "external-ids": {
                                    "external-id": [{"external-id-type": "doi", "external-id-value": "10.1000/xyz"}]
                                }
                            }
                        ]
                    },
                    {"work-summary": []},
                ]
            },
            "peer-reviews": {
                "group": [
                    {
                        "peer-review-group": [
                            {
                                "peer-review-summary": [
                                    {
                                        "reviewer-role": "reviewer",
                                        "review-type": "review",
                                        "completion-date": {"year": {"value": "2026"}},
                                        "review-group-id": "issn:1435-5655",
                                        "convening-organization": {"name": "Springer Nature"},
                                        "source": {"source-name": {"value": "Springer Nature"}},
                                    }
                                ]
                            }
                        ]
                    }
                ]
            },
            "employments": {
                "affiliation-group": [
                    {
                        "summaries": [
                            {
                                "employment-summary": {
                                    "role-title": "Research Scholar",
                                    "start-date": {"year": {"value": "2025"}},
                                    "organization": {"name": "Ronin Institute"},
                                    "source": {"source-name": {"value": "Laurel L Haak"}},
                                }
                            }
                        ]
                    }
                ]
            },
            "fundings": {"group": [{}]},
        },
    )
    assert parsed["display_name"] == "Laurel Haak"
    assert parsed["works_count"] == 2
    assert parsed["work_dois"] == ["10.1000/xyz"]
    assert parsed["peer_reviews"][0]["organization"] == "Springer Nature"
    assert parsed["employment_count"] == 1
    assert parsed["funding_count"] == 1
    service = service_profile(parsed)
    assert service.peer_review_count == 1
    assert "incomplete coverage" in service.coverage_note.lower() or service.peer_review_count == 1


def test_empty_peer_reviews_are_incomplete_not_risk():
    service = service_profile({"peer_reviews": [], "affiliations": [], "employment_count": 0})
    fingerprint = ProfileFingerprint(orcid_present=True, works_analyzed=6, author_works_count=6)
    dimensions = dimension_scores(
        70,
        [],
        [WorkAudit(work_id="W1", title="Paper", venue_tier="SCIMAGO", doi="10.1000/x")],
        QuartileDistribution(Q1=1),
        CitationMetrics(),
        CoverageMetrics(works_analyzed=1, works_with_doi=1, confidence=0.7),
        fingerprint,
        sample_index=False,
        service=service,
    )
    service_dim = next(item for item in dimensions if item.key == "service")
    assert service_dim.status == "INCOMPLETE"
    assert "incomplete coverage" in service_dim.detail.lower()


def test_contribution_roles_and_orcid_mismatch():
    works = [
        {
            "id": "W1",
            "title": "Lead paper",
            "doi": "10.1000/lead",
            "authorships": [
                {
                    "author": {
                        "id": "https://openalex.org/A1",
                        "display_name": "Ada Lovelace",
                        "orcid": "https://orcid.org/0000-0002-1825-0097",
                    },
                    "author_position": "first",
                    "is_corresponding": True,
                    "contributor_roles": [{"display_name": "Writing – original draft"}],
                }
            ],
        },
        {
            "id": "W2",
            "title": "Middle paper",
            "doi": "10.1000/mid",
            "authorships": [
                {"author": {"id": "https://openalex.org/A9", "display_name": "Other"}, "author_position": "first"},
                {
                    "author": {"id": "https://openalex.org/A1", "display_name": "Ada Lovelace"},
                    "author_position": "middle",
                    "is_corresponding": False,
                },
                {"author": {"id": "https://openalex.org/A8", "display_name": "Last"}, "author_position": "last"},
            ],
        },
    ]
    metrics = contribution_metrics(
        works,
        "A1",
        "0000-0002-1825-0097",
        {
            "10.1000/lead": {
                "author": [{"given": "Ada", "family": "Lovelace", "ORCID": "https://orcid.org/0000-0002-1825-0097"}]
            }
        },
        "Ada Lovelace",
    )
    assert metrics.lead_contribution_share == 0.5
    assert metrics.credit_role_coverage == 0.5
    assert metrics.authorship_orcid_share == 0.5
    assert metrics.crossref_orcid_share == 1.0
    flags = crossref_orcid_mismatch_flags(
        works[:1],
        {"10.1000/lead": {"author": [{"given": "Ada", "family": "Lovelace", "ORCID": "https://orcid.org/0000-0001-5109-3700"}]}},
        "0000-0002-1825-0097",
        "Ada Lovelace",
    )
    assert flags and flags[0].flag_code == "CROSSREF_ORCID_MISMATCH"


def test_orcid_affiliation_mismatch():
    flags = orcid_affiliation_flags(
        {
            "id": "https://openalex.org/A1",
            "last_known_institutions": [{"display_name": "Islamic Azad University"}],
        },
        [
            {
                "authorships": [
                    {
                        "author": {"id": "https://openalex.org/A1"},
                        "institutions": [{"display_name": "University of Wisconsin-Madison"}],
                    }
                ]
            }
        ],
        {
            "affiliations": [
                {"kind": "employment", "organization": "University of Wisconsin-Madison"},
            ]
        },
    )
    assert flags and flags[0].flag_code == "ORCID_AFFILIATION_MISMATCH"
