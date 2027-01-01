from app.engine.forensics import (
    issued_year,
    citation_flags,
    detect_backdating,
    detect_temporal_reference_anomaly,
    duplicate_doi_flags,
    duplicate_title_flags,
    frequent_coauthors,
    hyperauthorship_flag,
    independent_citation_flag,
    metadata_consistency_flags,
    near_duplicate_title_flags,
    publication_burst_flag,
    self_citation_rate,
    citation_source_gap_flags,
    collaboration_metrics,
    crossref_consistency_flags,
    doi_prefix_concentration_flag,
    early_citation_share,
    unresolved_crossref_flags,
    venue_concentration_flag,
)
from app.models import WorkAudit
from app.engine.identifiers import normalize_orcid, parse_scholar_input
from app.engine.journal_index import JournalRecord
from app.engine.venue_verifier import verify_venues
from app.ocr import extract_scholar_clues


def test_issued_year_skips_null_date_parts():
    assert issued_year({"issued": {"date-parts": [[None]]}}) is None
    assert issued_year({"issued": {"date-parts": [[2019, 4]]}}) == 2019


def test_backdated_doi_registration():
    work = {
        "id": "https://openalex.org/W1",
        "title": "Late registered paper",
        "doi": "https://doi.org/10.1234/example",
        "publication_year": 2020,
    }
    message = {"created": {"date-time": "2024-03-12T10:00:00Z", "date-parts": [[2024, 3, 12]]}}
    flag = detect_backdating(work, message)
    assert flag is not None
    assert flag.flag_code == "BACKDATED_DOI_REGISTRATION"
    assert flag.severity == "HIGH"
    assert "2020" in flag.evidence
    assert "2024-03-12" in flag.evidence


def test_crossref_same_year_is_not_backdated():
    work = {"id": "W2", "title": "On time", "doi": "10.1234/ok", "publication_year": 2020}
    message = {"created": {"date-time": "2020-06-01T00:00:00Z"}}
    assert detect_backdating(work, message) is None


def test_temporal_reference_anomaly():
    work = {
        "id": "W10",
        "title": "Time travel citations",
        "doi": "10.1234/time",
        "publication_year": 2018,
        "referenced_works": ["https://openalex.org/W99"],
    }
    flag = detect_temporal_reference_anomaly(work, {"W99": 2021})
    assert flag is not None
    assert flag.flag_code == "TEMPORAL_REFERENCE_ANOMALY"


def test_self_citation_spike():
    target = "A1"
    citing = []
    for i in range(10):
        citing.append(
            {
                "id": f"W{i}",
                "authorships": [
                    {"author": {"id": "https://openalex.org/A1" if i < 5 else "https://openalex.org/A9"}}
                ],
            }
        )
    rate = self_citation_rate(citing, target)
    assert rate == 0.5
    flags = citation_flags(target, citing, set(), [])
    assert any(flag.flag_code == "ELEVATED_SELF_CITATION" and flag.severity == "HIGH" for flag in flags)


def test_discontinued_journal_flag():
    journals = {
        "12345679": JournalRecord(
            issn="12345679",
            issn_secondary=None,
            title="Former Journal",
            sjr_score=1.2,
            quartile="Q2",
            h_index=40,
            in_scimago=True,
            in_doaj=False,
            coverage_end_year=2018,
            official_domain="former.example",
        )
    }
    works = [
        {
            "id": "https://openalex.org/W77",
            "title": "Paper after coverage ended",
            "doi": "10.5555/late",
            "publication_year": 2022,
            "is_retracted": False,
            "cited_by_count": 1,
            "primary_location": {
                "landing_page_url": "https://former.example/paper",
                "source": {
                    "display_name": "Former Journal",
                    "issn_l": "1234-5679",
                    "issn": ["1234-5679"],
                    "type": "journal",
                },
            },
        }
    ]
    _, flags, _ = verify_venues(works, journals)
    assert any(flag.flag_code == "POST_DISCONTINUATION_VENUE" for flag in flags)


def test_unindexed_ratio_can_be_suppressed_for_sample_index():
    works = [
        {
            "id": f"W{i}",
            "title": f"Paper {i}",
            "doi": None,
            "publication_year": 2022,
            "is_retracted": False,
            "cited_by_count": 0,
            "primary_location": {"landing_page_url": None, "source": {"display_name": "Unknown", "type": "journal"}},
        }
        for i in range(5)
    ]
    _, flags, _ = verify_venues(works, {}, emit_unindexed_ratio=False)
    assert not any(flag.flag_code == "HIGH_UNINDEXED_RATIO" for flag in flags)
    _, flags_on, _ = verify_venues(works, {}, emit_unindexed_ratio=True)
    assert any(flag.flag_code == "HIGH_UNINDEXED_RATIO" for flag in flags_on)


def test_scholar_url_is_parsed_without_fetching():
    parsed = parse_scholar_input("https://scholar.google.com/citations?user=AbCdEfG&hl=en")
    assert parsed["kind"] == "scholar_url"
    assert parsed["scholar_user_id"] == "AbCdEfG"


def test_screenshot_text_extracts_name_and_orcid():
    text = "Jane Q Researcher\nUniversity of Example\n0000-0002-1825-0097\nCited by 120\nA study of widgets in practice"
    clues = extract_scholar_clues(text)
    assert clues["extracted_name"] == "Jane Q Researcher"
    assert clues["extracted_orcid"] == "0000-0002-1825-0097"
    assert normalize_orcid("0000-0001-6187-6610") == "0000-0001-6187-6610"
    assert normalize_orcid("0000-0001-8187-6811") is None


def test_frequent_coauthors_threshold():
    works = []
    for i in range(4):
        works.append(
            {
                "authorships": [
                    {"author": {"id": "https://openalex.org/A1"}},
                    {"author": {"id": "https://openalex.org/A2"}},
                ]
            }
        )
    assert "A2" in frequent_coauthors(works, "A1", min_shared=4)


def test_duplicate_titles_and_doi_mismatch():
    works = [
        {"id": "W1", "title": "A long shared scholarly title about widgets", "doi": "10.1/a", "publication_year": 2020},
        {"id": "W2", "title": "A long shared scholarly title about widgets", "doi": "10.1/b", "publication_year": 2021},
    ]
    flags = duplicate_title_flags(works)
    assert flags and flags[0].flag_code == "DUPLICATE_OR_REPUBLISHED_TITLE"
    mismatch = metadata_consistency_flags(
        {"id": "W3", "title": "Original climate modeling paper", "doi": "10.1/c", "publication_year": 2019},
        {"title": ["Unrelated cardiology handbook chapter"], "issued": {"date-parts": [[2019]]}},
    )
    assert any(flag.flag_code == "DOI_TITLE_MISMATCH" for flag in mismatch)


def test_duplicate_doi_and_near_duplicate_titles():
    works = [
        {"id": "W1", "title": "Shared identifier paper", "doi": "10.1000/same", "publication_year": 2020},
        {"id": "W2", "title": "Another record for the same identifier", "doi": "https://doi.org/10.1000/same", "publication_year": 2020},
    ]
    flags = duplicate_doi_flags(works)
    assert flags and flags[0].flag_code == "DUPLICATE_DOI"
    near = near_duplicate_title_flags(
        [
            {
                "id": "W3",
                "title": "Open access prevalence and citation impact across world universities",
                "publication_year": 2018,
                "type": "article",
            },
            {
                "id": "W4",
                "title": "Open access prevalence and citation impact across world universities revisited",
                "publication_year": 2019,
                "type": "article",
            },
        ]
    )
    assert near and near[0].flag_code == "NEAR_DUPLICATE_TITLE"
    companions = near_duplicate_title_flags(
        [
            {
                "id": "W5",
                "title": "The state of OA a large scale analysis of prevalence",
                "type": "article",
            },
            {
                "id": "W6",
                "title": "Data From: The state of OA a large scale analysis of prevalence",
                "type": "dataset",
            },
        ]
    )
    assert companions == []


def test_hyperauthorship_and_venue_concentration():
    works = [
        {
            "id": f"W{i}",
            "doi": f"10.1000/{i}",
            "authorships": [{"author": {"id": f"A{j}"}} for j in range(22)],
        }
        for i in range(8)
    ]
    flag = hyperauthorship_flag(works)
    assert flag is not None
    assert flag.flag_code == "HYPERAUTHORSHIP_CLUSTER"
    audits = [
        WorkAudit(work_id=f"W{i}", title="Paper", venue_name="Same Journal", venue_tier="SCIMAGO")
        for i in range(8)
    ]
    venue_flag = venue_concentration_flag(audits)
    assert venue_flag is not None
    assert venue_flag.flag_code == "VENUE_CONCENTRATION"


def test_unresolved_crossref_skips_datacite_and_independent_citations():
    flags = unresolved_crossref_flags(["10.5281/zenodo.1", "10.1234/missing"], set())
    assert len(flags) == 1
    assert flags[0].affected_dois == ["10.1234/missing"]
    independent = independent_citation_flag(0.35, 0.30, 40)
    assert independent is not None
    assert independent.flag_code == "LOW_INDEPENDENT_CITATION"


def test_collaboration_and_cross_source_checks():
    works = [
        {
            "id": f"W{i}",
            "authorships": [
                {"author": {"id": "https://openalex.org/A1", "display_name": "Target Author"}, "institutions": [{"country_code": "US"}]},
                {"author": {"id": "https://openalex.org/A2", "display_name": "Frequent Coauthor"}, "institutions": [{"country_code": "GB"}]},
            ],
        }
        for i in range(10)
    ]
    metrics = collaboration_metrics(works, "A1")
    assert metrics.unique_coauthors == 1
    assert metrics.top_coauthor_share == 1.0
    flags, share = citation_source_gap_flags(
        [WorkAudit(work_id="W1", title="Gap paper", venue_tier="SCIMAGO", cited_by_count=80, semantic_citation_count=10)]
    )
    assert flags and flags[0].flag_code == "CITATION_SOURCE_MISMATCH"
    assert flags[0].severity == "LOW"
    assert share == 1.0
    mismatch = crossref_consistency_flags(
        {
            "id": "W9",
            "title": "Team paper",
            "doi": "10.1000/team",
            "authorships": [
                {"author": {"display_name": "Ada Lovelace"}},
                {"author": {"display_name": "Alan Turing"}},
            ],
        },
        {"author": [{"given": "Grace", "family": "Hopper"}, {"given": "Katherine", "family": "Johnson"}], "container-title": ["Unrelated Venue"]},
        "Journal of Examples",
    )
    assert any(flag.flag_code == "CROSSREF_AUTHOR_MISMATCH" for flag in mismatch)
    prefix_works = [{"doi": f"10.9999/paper-{i}"} for i in range(8)]
    prefix_flag = doi_prefix_concentration_flag(prefix_works)
    assert prefix_flag and prefix_flag.flag_code == "DOI_PREFIX_CONCENTRATION"
    share_early = early_citation_share(
        [{"publication_year": 2020}],
        [[{"publication_year": 2020} for _ in range(12)] + [{"publication_year": 2024} for _ in range(10)]],
    )
    assert share_early == 0.5455


def test_publication_burst_detection():
    works = [{"publication_year": 2018} for _ in range(2)]
    works += [{"publication_year": 2019} for _ in range(2)]
    works += [{"publication_year": 2020} for _ in range(2)]
    works += [{"publication_year": 2024} for _ in range(16)]
    flag = publication_burst_flag(works)
    assert flag is not None
    assert flag.flag_code == "PUBLICATION_BURST"


def test_datacite_repository_names_are_not_venue_mismatches():
    flags = crossref_consistency_flags(
        {
            "id": "W8",
            "title": "EHR Risk Framework",
            "doi": "10.5281/zenodo.21448693",
            "type": "dataset",
            "authorships": [],
        },
        {"container-title": ["Zenodo"], "agency": "datacite", "author": []},
        "Zenodo (CERN European Organization for Nuclear Research)",
    )
    assert not any(flag.flag_code == "VENUE_NAME_MISMATCH" for flag in flags)
