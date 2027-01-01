from __future__ import annotations

import re
from typing import Any, Literal
from urllib.parse import quote_plus

from app.engine.forensics import target_authorship
from app.engine.identifiers import decode_markup, normalize_doi, normalize_orcid, short_openalex_id, work_key
from app.models import AuditFlag, HeldOutWork, IdentityCheck, ProfileLink

NameStatus = Literal["match", "mismatch", "uncertain", "unknown"]

HONORIFICS = {
    "md",
    "mohd",
    "mohammad",
    "mohammed",
    "muhammad",
    "muhammed",
    "mohamed",
    "mohamad",
    "abu",
    "al",
    "dr",
    "prof",
    "mr",
    "mrs",
    "ms",
}


def tokenize_name(value: str | None) -> list[str]:
    if not value:
        return []
    text = re.sub(r"[^A-Za-z\s'-]", " ", str(value)).lower()
    return [part.strip("-'") for part in text.split() if part.strip("-'")]


def parse_person_name(value: str | None) -> tuple[list[str], str]:
    text = (value or "").strip()
    if not text:
        return [], ""
    if "," in text:
        family, given = [part.strip() for part in text.split(",", 1)]
        family_tokens = tokenize_name(family)
        return tokenize_name(given), family_tokens[-1] if family_tokens else ""
    tokens = tokenize_name(text)
    if not tokens:
        return [], ""
    return tokens[:-1], tokens[-1]


def distinctive_given(tokens: list[str]) -> list[str]:
    return [token for token in tokens if token not in HONORIFICS]


def name_status(paper_name: str | None, canonical_names: list[str]) -> NameStatus:
    given, family = parse_person_name(paper_name)
    if not family and not given:
        return "unknown"
    saw_uncertain = False
    saw_family = False
    for canonical in canonical_names:
        canon_given, canon_family = parse_person_name(canonical)
        if not canon_family:
            continue
        if family and family != canon_family:
            continue
        saw_family = True
        paper_core = distinctive_given(given)
        canon_core = distinctive_given(canon_given)
        if not paper_core or all(len(token) == 1 for token in paper_core):
            saw_uncertain = True
            continue
        if not canon_core:
            saw_uncertain = True
            continue
        paper_set = set(paper_core)
        canon_set = set(canon_core)
        if paper_set - canon_set:
            continue
        if paper_set & canon_set:
            return "match"
    if saw_uncertain and saw_family:
        return "uncertain"
    if family or given:
        return "mismatch"
    return "unknown"


def canonical_names(author: dict[str, Any], orcid_profile: dict[str, Any] | None) -> list[str]:
    names: list[str] = []
    for value in (
        (orcid_profile or {}).get("display_name"),
        author.get("display_name"),
        author.get("full_name"),
    ):
        text = str(value or "").strip()
        if text and text not in names:
            names.append(text)
    return names


def crossref_author_names(message: dict[str, Any] | None) -> list[str]:
    names: list[str] = []
    for author in (message or {}).get("author") or []:
        given = str(author.get("given") or "").strip()
        family = str(author.get("family") or author.get("name") or "").strip()
        full = " ".join(part for part in (given, family) if part).strip()
        if full:
            names.append(full)
    return names


def matching_crossref_name(message: dict[str, Any] | None, canonical: list[str]) -> str | None:
    for name in crossref_author_names(message):
        if name_status(name, canonical) == "match":
            return name
    return None


def crossref_orcids(message: dict[str, Any] | None) -> set[str]:
    found: set[str] = set()
    for author in (message or {}).get("author") or []:
        orcid = normalize_orcid(author.get("ORCID") or "")
        if orcid:
            found.add(orcid)
    return found


def classify_work(
    work: dict[str, Any],
    author_id: str,
    canonical: list[str],
    profile_orcid: str | None,
    orcid_dois: set[str],
    crossref_map: dict[str, dict[str, Any]],
) -> tuple[str, str, str | None, str | None]:
    authorship = target_authorship(work, author_id)
    raw_name = (authorship or {}).get("raw_author_name")
    raw_orcid = normalize_orcid((authorship or {}).get("raw_orcid") or "")
    doi = normalize_doi(work.get("doi"))
    message = crossref_map.get(doi or "")
    crossref_name = matching_crossref_name(message, canonical)
    expected = normalize_orcid(profile_orcid or "")

    if expected and raw_orcid == expected:
        return "confirmed", "The paper lists the profile ORCID.", raw_name, crossref_name
    if expected and expected in crossref_orcids(message):
        return "confirmed", "Crossref lists the profile ORCID on this DOI.", raw_name, crossref_name
    if doi and doi in orcid_dois:
        return "confirmed", "This DOI is listed on the ORCID record.", raw_name, crossref_name
    if crossref_name:
        return "confirmed", f"Crossref lists a matching author name: {crossref_name}.", raw_name, crossref_name

    published = None
    published_status: NameStatus = "unknown"
    family = parse_person_name(canonical[0] if canonical else "")[1]
    for candidate in crossref_author_names(message):
        status = name_status(candidate, canonical)
        if status == "match":
            published = candidate
            published_status = status
            break
        if family and parse_person_name(candidate)[1] == family:
            published = candidate
            published_status = status
    if published_status == "mismatch":
        return (
            "disputed",
            f"Crossref lists '{published}', which does not match {canonical[0]}.",
            raw_name,
            published,
        )
    if published_status == "uncertain":
        return (
            "uncertain",
            f"Crossref lists only an abbreviated or incomplete name: {published}.",
            raw_name,
            published,
        )

    raw_status = name_status(str(raw_name) if raw_name else None, canonical)
    if raw_status == "match":
        return "confirmed", f"OpenAlex lists a matching author name: {raw_name}.", raw_name, crossref_name
    if raw_status == "mismatch":
        return (
            "disputed",
            f"OpenAlex lists '{raw_name}', which does not match {canonical[0] if canonical else 'the profile name'}.",
            raw_name,
            published,
        )
    if raw_status == "uncertain":
        return (
            "uncertain",
            f"The published name '{raw_name}' is too abbreviated to confirm identity.",
            raw_name,
            published,
        )
    return (
        "uncertain",
        "The authorship name could not be confirmed against the profile identity.",
        raw_name,
        published,
    )


def partition_author_works(
    works: list[dict[str, Any]],
    author: dict[str, Any],
    orcid_profile: dict[str, Any] | None,
    crossref_map: dict[str, dict[str, Any]],
) -> tuple[list[dict[str, Any]], list[HeldOutWork], IdentityCheck]:
    author_id = short_openalex_id(author.get("id")) or ""
    canonical = canonical_names(author, orcid_profile)
    profile_orcid = normalize_orcid(author.get("orcid") or "") or normalize_orcid((orcid_profile or {}).get("orcid") or "")
    orcid_dois = {doi for doi in ((orcid_profile or {}).get("work_dois") or []) if doi}
    included: list[dict[str, Any]] = []
    held_out: list[HeldOutWork] = []
    for work in works:
        status, reason, raw_name, crossref_name = classify_work(
            work,
            author_id,
            canonical,
            profile_orcid,
            orcid_dois,
            crossref_map,
        )
        if status == "confirmed":
            included.append(work)
            continue
        location = ((work.get("primary_location") or {}).get("source") or {}).get("display_name")
        held_out.append(
            HeldOutWork(
                work_id=work_key(work),
                title=decode_markup(work.get("title")) or "Untitled",
                doi=normalize_doi(work.get("doi")),
                publication_year=work.get("publication_year"),
                venue_name=decode_markup(location),
                cited_by_count=int(work.get("cited_by_count") or 0),
                published_name=raw_name,
                crossref_name=crossref_name,
                status=status,
                reason=reason,
            )
        )
    mixed = bool(held_out)
    canonical_name = canonical[0] if canonical else (author.get("display_name") or "Unknown")
    if mixed:
        summary = (
            f"{len(held_out)} OpenAlex work(s) were held out because the published author name or ORCID "
            f"does not confirm {canonical_name}. Scores use the {len(included)} identity-confirmed work(s) only."
        )
    else:
        summary = f"All {len(included)} analyzed works match the profile identity."
    check = IdentityCheck(
        canonical_name=canonical_name,
        cluster_works_count=int(author.get("works_count") or len(works)),
        cluster_cited_by_count=int(author.get("cited_by_count") or 0),
        confirmed_works_count=len(included),
        held_out_count=len(held_out),
        mixed_cluster=mixed,
        summary=summary,
    )
    return included, held_out, check


def identity_flags(check: IdentityCheck, held_out: list[HeldOutWork]) -> list[AuditFlag]:
    if not check.mixed_cluster:
        return []
    dois = [item.doi for item in held_out if item.doi]
    return [
        AuditFlag(
            severity="HIGH",
            flag_code="AUTHOR_CLUSTER_MIXED",
            evidence=check.summary,
            affected_dois=dois[:12],
        )
    ]


def profile_links(
    openalex_id: str,
    orcid: str | None,
    display_name: str,
    orcid_profile: dict[str, Any] | None,
    semantic_author: dict[str, Any] | None,
) -> list[ProfileLink]:
    links = [
        ProfileLink(label="OpenAlex", url=f"https://openalex.org/{openalex_id}", source="OpenAlex"),
    ]
    if orcid:
        links.append(ProfileLink(label="ORCID", url=f"https://orcid.org/{orcid}", source="ORCID"))
    semantic_url = (semantic_author or {}).get("url")
    semantic_id = (semantic_author or {}).get("authorId")
    if semantic_url:
        links.append(ProfileLink(label="Semantic Scholar", url=str(semantic_url), source="Semantic Scholar"))
    elif semantic_id:
        links.append(
            ProfileLink(
                label="Semantic Scholar",
                url=f"https://www.semanticscholar.org/author/{semantic_id}",
                source="Semantic Scholar",
            )
        )
    elif orcid:
        links.append(
            ProfileLink(
                label="Semantic Scholar search",
                url=f"https://www.semanticscholar.org/search?q={quote_plus(orcid)}",
                source="Semantic Scholar",
            )
        )
    query = orcid or display_name
    links.append(
        ProfileLink(
            label="Crossref search",
            url=f"https://search.crossref.org/?q={quote_plus(query)}",
            source="Crossref",
        )
    )
    for item in (orcid_profile or {}).get("researcher_urls") or []:
        url = str(item.get("url") or "").strip()
        label = str(item.get("name") or "Researcher URL").strip() or "Researcher URL"
        if url.startswith("http"):
            links.append(ProfileLink(label=label, url=url, source="ORCID"))
    return links
