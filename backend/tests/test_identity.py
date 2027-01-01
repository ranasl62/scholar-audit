from app.engine.identity import name_status, partition_author_works, profile_links


def test_name_status_accepts_variants_and_rejects_other_people():
    canonical = ["Md Rezaul Karim Khan"]
    assert name_status("Md Rezaul Karim Khan", canonical) == "match"
    assert name_status("Khan, Md Rezaul Karim", canonical) == "match"
    assert name_status("Mohammed Ramzanul Karim Khan", canonical) == "mismatch"
    assert name_status("Md Rokibul Fahad Khan", canonical) == "mismatch"
    assert name_status("Mohammad Mizanur Rahman Khan", canonical) == "mismatch"
    assert name_status("M Khan", canonical) == "uncertain"


def test_partition_holds_out_mismatched_crossref_names():
    author = {
        "id": "https://openalex.org/A5021354329",
        "display_name": "Md Rezaul Karim Khan",
        "orcid": "https://orcid.org/0009-0007-3034-9624",
        "works_count": 3,
        "cited_by_count": 40,
    }
    works = [
        {
            "id": "https://openalex.org/W1",
            "doi": "https://doi.org/10.1145/3660853.3660885",
            "title": "Confirmed paper",
            "cited_by_count": 7,
            "authorships": [
                {
                    "author": {"id": "https://openalex.org/A5021354329"},
                    "raw_author_name": "Md Rezaul Karim Khan",
                    "raw_orcid": "https://orcid.org/0009-0007-3034-9624",
                }
            ],
        },
        {
            "id": "https://openalex.org/W2",
            "doi": "https://doi.org/10.22271/ortho.2024.v10.i4b.3634",
            "title": "Orthopedic paper",
            "cited_by_count": 0,
            "authorships": [
                {
                    "author": {"id": "https://openalex.org/A5021354329"},
                    "raw_author_name": "Mohammed Ramzanul Karim Khan",
                }
            ],
        },
        {
            "id": "https://openalex.org/W3",
            "doi": "https://doi.org/10.55002/mr.2.2.17",
            "title": "Meat paper",
            "cited_by_count": 40,
            "authorships": [
                {
                    "author": {"id": "https://openalex.org/A5021354329"},
                    "raw_author_name": "M Khan",
                }
            ],
        },
    ]
    included, held_out, check = partition_author_works(
        works,
        author,
        {"display_name": "Md Rezaul Karim Khan", "work_dois": ["10.1145/3660853.3660885"]},
        {
            "10.1145/3660853.3660885": {
                "author": [{"given": "Md Rezaul Karim", "family": "Khan", "ORCID": "https://orcid.org/0009-0007-3034-9624"}]
            },
            "10.22271/ortho.2024.v10.i4b.3634": {
                "author": [{"given": "Mohammed Ramzanul Karim", "family": "Khan"}]
            },
            "10.55002/mr.2.2.17": {"author": [{"given": "M", "family": "Khan"}]},
        },
    )
    assert [work["id"] for work in included] == ["https://openalex.org/W1"]
    assert {item.status for item in held_out} == {"disputed", "uncertain"}
    assert check.mixed_cluster is True
    assert check.confirmed_works_count == 1
    assert check.held_out_count == 2


def test_profile_links_include_openalex_orcid_and_researcher_urls():
    links = profile_links(
        "A5021354329",
        "0009-0007-3034-9624",
        "Md Rezaul Karim Khan",
        {"researcher_urls": [{"name": "Personal page", "url": "https://example.edu/profile"}]},
        {"authorId": "123", "url": "https://www.semanticscholar.org/author/123"},
    )
    labels = [item.label for item in links]
    assert "OpenAlex" in labels
    assert "ORCID" in labels
    assert "Semantic Scholar" in labels
    assert "Personal page" in labels
