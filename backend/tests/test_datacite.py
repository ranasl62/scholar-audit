from app.clients.datacite import datacite_to_crossref
from app.engine.venue_verifier import classify_venue


def test_datacite_payload_maps_to_crossref_shape():
    message = datacite_to_crossref(
        {
            "data": {
                "id": "10.5281/zenodo.21448693",
                "attributes": {
                    "doi": "10.5281/zenodo.21448693",
                    "titles": [{"title": "EHR Risk Framework"}],
                    "publisher": "Zenodo",
                    "publicationYear": 2026,
                    "citationCount": 1,
                    "created": "2026-07-20T03:56:27.000Z",
                    "url": "https://zenodo.org/doi/10.5281/zenodo.21448693",
                    "types": {"resourceTypeGeneral": "Software"},
                    "creators": [
                        {
                            "givenName": "Md Rana",
                            "familyName": "Hossain",
                            "affiliation": ["Maharishi International University"],
                        }
                    ],
                },
            }
        }
    )
    assert message is not None
    assert message["title"] == ["EHR Risk Framework"]
    assert message["author"][0]["family"] == "Hossain"
    assert message["created"]["date-time"].startswith("2026-07-20")
    work = {
        "doi": "https://doi.org/10.5281/zenodo.21448693",
        "type": "dataset",
        "primary_location": {"source": {"display_name": "Zenodo", "type": "repository"}},
    }
    assert classify_venue(work, None, message) == "REPOSITORY"
