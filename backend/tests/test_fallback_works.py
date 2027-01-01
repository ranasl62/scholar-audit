from app.engine.fallback_works import work_from_public_record, works_from_orcid_and_crossref
from app.engine.identifiers import work_key
from app.engine.forensics import target_authorship


AUTHOR = {
    "id": "https://openalex.org/A5132650616",
    "display_name": "Md Rana Hossain",
    "orcid": "https://orcid.org/0009-0005-5996-719X",
}


def test_crossref_record_becomes_openalex_shaped_work():
    work = work_from_public_record(
        {"doi": "10.1109/icsadl67539.2026.11451802", "title": "Jute leaf", "type": "conference-paper"},
        AUTHOR,
        {
            "10.1109/icsadl67539.2026.11451802": {
                "title": ["Automated Jute Leaf Disease Detection Using CNNs"],
                "container-title": ["IEEE ICSADL"],
                "type": "proceedings-article",
                "issued": {"date-parts": [[2026, 1, 2]]},
                "ISSN": ["1234-5678"],
                "is-referenced-by-count": 2,
                "author": [
                    {
                        "given": "Md Rana",
                        "family": "Hossain",
                        "ORCID": "https://orcid.org/0009-0005-5996-719X",
                    },
                    {"given": "Other", "family": "Author"},
                ],
            }
        },
    )
    assert work is not None
    assert work["type"] == "conference-paper"
    assert work["publication_year"] == 2026
    assert work["primary_location"]["source"]["type"] == "conference"
    assert work_key(work) == "10.1109/icsadl67539.2026.11451802"
    authorship = target_authorship(work, "A5132650616")
    assert authorship is not None
    assert authorship["author_position"] == "first"


def test_orcid_records_without_crossref_still_build_works():
    works = works_from_orcid_and_crossref(
        [{"doi": "10.5281/zenodo.21448693", "title": "EHR Risk Framework", "publication_year": 2026, "type": "research-tool"}],
        AUTHOR,
        {},
    )
    assert len(works) == 1
    assert works[0]["title"] == "EHR Risk Framework"
    assert works[0]["publication_year"] == 2026
    assert works[0]["primary_location"]["source"]["type"] == "repository"
    assert target_authorship(works[0], "A5132650616") is not None


def test_springer_dois_do_not_collapse_to_one_work_key():
    works = works_from_orcid_and_crossref(
        [
            {"doi": "10.1007/s44163-026-02360-3", "title": "Heart disease prediction"},
            {"doi": "10.1007/s44163-026-01378-x", "title": "CRuSE-Heart"},
        ],
        AUTHOR,
        {
            "10.1007/s44163-026-02360-3": {
                "title": ["Feature-weighted calibrated tabular explainable AI"],
                "container-title": ["Discover Artificial Intelligence"],
                "type": "journal-article",
            },
            "10.1007/s44163-026-01378-x": {
                "title": ["CRuSE-Heart"],
                "container-title": ["Discover Artificial Intelligence"],
                "type": "journal-article",
            },
        },
    )
    keys = [work_key(work) for work in works]
    assert keys == ["10.1007/s44163-026-02360-3", "10.1007/s44163-026-01378-x"]


def test_crossref_venue_entities_are_decoded_in_fallback_works():
    work = work_from_public_record(
        {"doi": "10.1109/qpain69676.2026.11546282", "title": "Glioma"},
        AUTHOR,
        {
            "10.1109/qpain69676.2026.11546282": {
                "title": ["AI-Enabled Early Brain Glioma Grade Classification"],
                "container-title": [
                    "2026 IEEE 2nd International Conference on Quantum Photonics, Artificial Intelligence &amp;amp; Networking (QPAIN)"
                ],
                "type": "proceedings-article",
            }
        },
    )
    assert work is not None
    assert "&amp;" not in (work["primary_location"]["source"]["display_name"] or "")
    assert "Networking" in (work["primary_location"]["source"]["display_name"] or "")
