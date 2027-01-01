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
