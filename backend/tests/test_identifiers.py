from app.engine.identifiers import decode_markup, decode_tree, short_openalex_id, work_key


def test_short_openalex_id_ignores_doi_suffixes():
    assert short_openalex_id("A5132650616") == "A5132650616"
    assert short_openalex_id("https://openalex.org/W2741809807") == "W2741809807"
    assert short_openalex_id("https://api.openalex.org/authors/A5021354329") == "A5021354329"
    assert short_openalex_id("10.1007/s44163-026-02360-3") is None
    assert short_openalex_id("https://doi.org/10.1007/s44163-026-02360-3") is None
    assert short_openalex_id("https://doi.org/10.1007/s44163-026-01378-x") is None


def test_work_key_keeps_springer_dois_distinct():
    left = {
        "id": "https://doi.org/10.1007/s44163-026-02360-3",
        "doi": "https://doi.org/10.1007/s44163-026-02360-3",
    }
    right = {
        "id": "https://doi.org/10.1007/s44163-026-01378-x",
        "doi": "https://doi.org/10.1007/s44163-026-01378-x",
    }
    assert work_key(left) == "10.1007/s44163-026-02360-3"
    assert work_key(right) == "10.1007/s44163-026-01378-x"
    assert work_key(left) != work_key(right)


def test_decode_markup_unescapes_repeated_crossref_entities():
    assert decode_markup("Artificial Intelligence &amp;amp; Networking") == "Artificial Intelligence & Networking"
    payload = decode_tree({"container-title": ["QPAIN &amp;amp; Networking"], "author": [{"family": "Hossain"}]})
    assert payload["container-title"] == ["QPAIN & Networking"]
