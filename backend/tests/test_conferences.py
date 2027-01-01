from app.engine.conferences import is_conference_work, looks_like_conference_title, publication_kind
from app.engine.crossref_updates import crossref_update_flags
from app.engine.scorer import quality_score
from app.engine.venue_verifier import classify_venue, refine_venues_with_crossref, venue_weight, verify_venues
from app.models import WorkAudit


def _conference_work(**kwargs):
    payload = {
        "id": "https://openalex.org/W90",
        "title": "A conference paper",
        "doi": "10.1109/qpain66474.2025.11172245",
        "publication_year": 2025,
        "type": "conference-paper",
        "is_retracted": False,
        "cited_by_count": 2,
        "primary_location": {
            "landing_page_url": "https://ieeexplore.ieee.org/document/1",
            "source": {
                "display_name": "IEEE International Conference on Quantum Photonics, Artificial Intelligence and Networking",
                "type": "conference",
            },
        },
        "authorships": [],
        "open_access": {"is_oa": True, "oa_status": "hybrid"},
    }
    payload.update(kwargs)
    return payload


def test_conference_titles_are_detected_without_matching_journals():
    assert looks_like_conference_title("IEEE International Conference on Quantum Photonics")
    assert not looks_like_conference_title("IEEE Transactions on Pattern Analysis")
    assert not looks_like_conference_title("Journal of Conference Studies")


def test_openalex_conference_paper_is_classified_as_conference():
    work = _conference_work()
    assert is_conference_work(work)
    assert classify_venue(work, None) == "CONFERENCE"
    audits, flags, distribution = verify_venues([work], {})
    assert audits[0].venue_tier == "CONFERENCE"
    assert audits[0].publication_kind == "conference"
    assert "Conference" in audits[0].badges
    assert "Unindexed" not in audits[0].badges
    assert "Open access" in audits[0].badges
    assert distribution.Conference == 1
    assert distribution.Unindexed == 0
    assert not any(flag.flag_code == "HIGH_UNINDEXED_RATIO" for flag in flags)


def test_crossref_proceedings_upgrades_unindexed_work():
    work = {
        "id": "https://openalex.org/W91",
        "title": "Unknown venue paper",
        "doi": "10.5555/proc.1",
        "publication_year": 2024,
        "type": "article",
        "is_retracted": False,
        "cited_by_count": 0,
        "primary_location": {"source": {"display_name": "Proc. Example", "type": "other"}},
        "authorships": [],
    }
    audits, _, distribution = verify_venues([work], {})
    assert distribution.Unindexed == 1
    updated = refine_venues_with_crossref(
        [work],
        audits,
        {"10.5555/proc.1": {"type": "proceedings-article"}},
    )
    assert audits[0].venue_tier == "CONFERENCE"
    assert updated.Conference == 1
    assert updated.Unindexed == 0


def test_conference_weight_is_between_repository_and_doaj():
    assert venue_weight("REPOSITORY", None) < venue_weight("CONFERENCE", None) < venue_weight("DOAJ_VERIFIED", None)
    works = [
        WorkAudit(work_id="W1", title="Conf", venue_tier="CONFERENCE", cited_by_count=1, fwci=1.0, doi="10.1/x")
        for _ in range(4)
    ]
    _, breakdown = quality_score(works, 1.0, 0.0, 1.0, 1.0)
    assert breakdown.venue_points > 0


def test_crossref_retraction_update_is_flagged():
    works = [
        {
            "id": "https://openalex.org/W92",
            "title": "Updated paper",
            "doi": "10.1000/updated",
            "is_retracted": False,
        }
    ]
    flags = crossref_update_flags(
        works,
        {"10.1000/updated": {"updated-by": [{"type": "retraction", "DOI": "10.1000/notice"}]}},
    )
    assert flags[0].flag_code == "CROSSREF_RETRACTION_UPDATE"
    assert flags[0].severity == "HIGH"


def test_publication_kind_for_conference():
    assert publication_kind(_conference_work(), "CONFERENCE") == "conference"
