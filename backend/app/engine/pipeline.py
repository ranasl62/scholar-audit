from __future__ import annotations

import asyncio
from datetime import datetime, timezone
from typing import Any

from app.clients.crossref import CrossrefClient
from app.clients.datacite import DataCiteClient
from app.clients.http import RateLimitedClient, UpstreamRateLimitError
from app.clients.openalex import OpenAlexClient
from app.clients.orcid import OrcidClient
from app.clients.semanticscholar import SemanticScholarClient
from app.config import settings
from app.database import db
from app.engine.contribution import (
    contribution_metrics,
    contributor_roles,
    crossref_author_orcid,
    crossref_orcid_mismatch_flags,
    service_profile,
    authorship_orcids,
)
from app.engine.evaluation import (
    assign_work_review_priority,
    build_timeline,
    computed_h_index,
    coverage_metrics,
    dimension_scores,
    evaluation_summary,
    profile_fingerprint,
    review_queue,
)
from app.engine.forensics import target_authorship
from app.engine.forensics import (
    DATACITE_PREFIXES,
    affiliation_churn_flag,
    author_role,
    citation_concentration,
    citation_concentration_flag,
    citation_flags,
    citation_percentile,
    citation_source_gap_flags,
    closed_collaboration_flag,
    coauthor_citation_share,
    collaboration_metrics,
    collect_referenced_ids,
    crossref_consistency_flags,
    detect_backdating,
    detect_temporal_reference_anomaly,
    doi_prefix_concentration_flag,
    duplicate_doi_flags,
    duplicate_title_flags,
    early_citation_cluster_flag,
    early_citation_share,
    frequent_coauthors,
    future_year_flags,
    hyperauthorship_flag,
    independent_citation_flag,
    metadata_consistency_flags,
    missing_doi_flag,
    near_duplicate_title_flags,
    orcid_affiliation_flags,
    orcid_identity_flags,
    primary_topic_name,
    publication_burst_flag,
    retraction_flags,
    self_citation_rate,
    topic_drift_flag,
    topic_shares,
    unresolved_crossref_flags,
    venue_concentration_flag,
    year_map,
)
from app.models import CitationMetrics
from app.engine.identifiers import normalize_doi, short_openalex_id
from app.engine.crossref_updates import crossref_update_flags
from app.engine.identity import identity_flags, name_status, partition_author_works, profile_links
from app.engine.scorer import (
    doi_coverage_ratio,
    grade_from_scores,
    influential_ratio,
    mean_fwci,
    quality_score,
    risk_score,
    sustained_productivity,
)
from app.engine.venue_verifier import refine_venues_with_crossref, verify_venues, work_issns
from app.models import AuditFlag, AuditReport, AuthorCandidate, SearchResponse
from app.engine.fallback_works import works_from_orcid_and_crossref
from app.engine.identifiers import parse_scholar_input, work_key


class AuditClients:
    def __init__(self) -> None:
        self.http = RateLimitedClient()
        self.openalex = OpenAlexClient(self.http)
        self.crossref = CrossrefClient(self.http)
        self.datacite = DataCiteClient(self.http)
        self.semantic = SemanticScholarClient(self.http)
        self.orcid = OrcidClient(self.http)

    async def aclose(self) -> None:
        await self.http.aclose()


clients: AuditClients | None = None


def get_clients() -> AuditClients:
    if clients is None:
        raise RuntimeError("API clients are not initialized")
    return clients


def candidate_from_autocomplete(item: dict[str, Any]) -> AuthorCandidate:
    openalex_id = short_openalex_id(item.get("id")) or ""
    orcid = item.get("external_id")
    if orcid and "orcid.org" in str(orcid):
        orcid = str(orcid).rstrip("/").split("/")[-1]
    return AuthorCandidate(
        openalex_id=openalex_id,
        display_name=item.get("display_name") or "Unknown",
        orcid=orcid,
        institution=item.get("hint"),
        works_count=int(item.get("works_count") or 0),
        cited_by_count=int(item.get("cited_by_count") or 0),
        hint=item.get("hint"),
    )


def candidate_from_author(author: dict[str, Any]) -> AuthorCandidate:
    institutions = author.get("last_known_institutions") or []
    institution = institutions[0]["display_name"] if institutions else None
    orcid = author.get("orcid")
    if orcid:
        orcid = str(orcid).rstrip("/").split("/")[-1]
    return AuthorCandidate(
        openalex_id=short_openalex_id(author.get("id")) or "",
        display_name=author.get("display_name") or "Unknown",
        orcid=orcid,
        institution=institution,
        works_count=int(author.get("works_count") or 0),
        cited_by_count=int(author.get("cited_by_count") or 0),
        hint=institution,
    )


async def resolve_search(query: str, fallback_name: str | None = None) -> SearchResponse:
    parsed = parse_scholar_input(query)
    api = get_clients()
    kind = str(parsed["kind"])

    if kind == "orcid" and parsed.get("orcid"):
        author = await api.openalex.get_author(str(parsed["orcid"]))
        candidates = [candidate_from_author(author)] if author else []
        return SearchResponse(query=query, kind=kind, candidates=candidates)

    if kind == "openalex" and parsed.get("openalex_id"):
        author = await api.openalex.get_author(str(parsed["openalex_id"]))
        candidates = [candidate_from_author(author)] if author else []
        return SearchResponse(query=query, kind=kind, candidates=candidates)

    if kind == "scholar_url":
        name = (fallback_name or parsed.get("query") or "").strip()
        if not name:
            return SearchResponse(
                query=query,
                kind=kind,
                needs_name=True,
                scholar_user_id=parsed.get("scholar_user_id"),
                message=(
                    "Google Scholar pages are not fetched. Enter the researcher name shown on the "
                    "profile so OpenAlex can disambiguate the author."
                ),
            )
        results = await api.openalex.autocomplete_authors(name)
        return SearchResponse(
            query=query,
            kind=kind,
            scholar_user_id=parsed.get("scholar_user_id"),
            extracted_name=name,
            message=_search_message(
                results,
                "Select the matching OpenAlex author. Scholar profile IDs are not resolved by scraping.",
            ),
            candidates=[candidate_from_autocomplete(item) for item in results],
        )

    name = (fallback_name or parsed.get("query") or query).strip()
    results = await api.openalex.autocomplete_authors(name)
    return SearchResponse(
        query=query,
        kind="name",
        extracted_name=name,
        message=_search_message(results, None),
        candidates=[candidate_from_autocomplete(item) for item in results],
    )


def _search_message(results: list[dict[str, Any]], base: str | None) -> str | None:
    if len(results) > 1:
        extra = "Several OpenAlex authors can share a similar name. Confirm ORCID, institution, and work count before opening an audit."
        return f"{base} {extra}".strip() if base else extra
    return base


async def _registry_map(
    api: AuditClients,
    dois: list[str],
    existing: dict[str, dict[str, Any]] | None = None,
) -> dict[str, dict[str, Any]]:
    merged = dict(existing or {})
    unique: list[str] = []
    for doi in dois:
        if doi and doi not in unique:
            unique.append(doi)
    missing = [doi for doi in unique if doi not in merged]
    if not missing:
        return merged
    datacite_first = [doi for doi in missing if doi.startswith(DATACITE_PREFIXES)]
    crossref_first = [doi for doi in missing if doi not in datacite_first]
    if datacite_first:
        try:
            merged.update(await api.datacite.get_works(datacite_first))
        except Exception:
            pass
    still_datacite = [doi for doi in datacite_first if doi not in merged]
    lookup_crossref = crossref_first + still_datacite
    if lookup_crossref:
        try:
            merged.update(await api.crossref.get_works(lookup_crossref))
        except Exception:
            pass
    still = [doi for doi in unique if doi not in merged]
    if still:
        try:
            merged.update(await api.datacite.get_works(still))
        except Exception:
            pass
    return merged


async def run_audit(openalex_id: str, force: bool = False) -> AuditReport:
    short_id = short_openalex_id(openalex_id)
    if not short_id:
        raise ValueError("Invalid OpenAlex author id")
    if not force:
        cached = await db.get_cached_audit(short_id)
        if (
            cached
            and cached.get("evaluation")
            and cached.get("fingerprint")
            and (cached.get("evaluation") or {}).get("dimensions")
            and cached.get("collaboration")
            and cached.get("contribution")
            and cached.get("service")
            and cached.get("identity")
            and cached.get("profile_links") is not None
            and int(cached.get("report_version") or 0) >= 3
        ):
            return AuditReport.model_validate(cached)

    api = get_clients()
    author = await api.openalex.get_author(short_id)
    if not author:
        raise FileNotFoundError("Author not found in OpenAlex")

    orcid_value = author.get("orcid")
    if orcid_value:
        orcid_value = str(orcid_value).rstrip("/").split("/")[-1]
    try:
        orcid_profile = await api.orcid.get_identity(orcid_value)
    except Exception:
        orcid_profile = None
    works_fallback = False
    try:
        cluster_works = await api.openalex.get_author_works(short_id)
    except UpstreamRateLimitError:
        cluster_works = []
        works_fallback = True
    if works_fallback:
        records = (orcid_profile or {}).get("work_records") or []
        fallback_dois = [normalize_doi(item.get("doi")) for item in records]
        fallback_dois = [doi for doi in fallback_dois if doi]
        fallback_crossref = await _registry_map(api, fallback_dois[: settings.crossref_doi_limit])
        cluster_works = works_from_orcid_and_crossref(records, author, fallback_crossref)
        if not cluster_works:
            raise UpstreamRateLimitError("https://api.openalex.org/works")
    cluster_dois = [normalize_doi(work.get("doi")) for work in cluster_works]
    cluster_dois = [doi for doi in cluster_dois if doi]
    identity_crossref = await _registry_map(api, cluster_dois[: settings.crossref_doi_limit])
    works, held_out_works, identity = partition_author_works(
        cluster_works,
        author,
        orcid_profile,
        identity_crossref,
    )
    try:
        semantic_author = await api.semantic.find_author(orcid_value, author.get("display_name"))
    except Exception:
        semantic_author = None
    links = profile_links(
        short_id,
        orcid_value,
        author.get("display_name") or "",
        orcid_profile,
        semantic_author,
    )
    issns: list[str] = []
    for work in works:
        issns.extend(work_issns(work))
    journals = await db.lookup_journals(issns)
    work_audits, venue_flags, distribution = verify_venues(
        works,
        journals,
        emit_unindexed_ratio=db.using_postgres,
        crossref_map=identity_crossref,
    )

    dois = [normalize_doi(work.get("doi")) for work in works]
    dois = [doi for doi in dois if doi]
    flagged_ids = {flag.work_id for flag in venue_flags if flag.work_id}
    prioritized: list[str] = []
    for work in works:
        doi = normalize_doi(work.get("doi"))
        wid = work_key(work)
        if doi and (wid in flagged_ids or work.get("is_retracted")):
            prioritized.append(doi)
    for doi in dois:
        if doi not in prioritized:
            prioritized.append(doi)
    sample_dois = prioritized[: settings.crossref_doi_limit]
    notes_crossref_gap = False

    missing_crossref = [doi for doi in sample_dois if doi not in identity_crossref]
    async def crossref_task() -> dict:
        return await _registry_map(api, missing_crossref, identity_crossref)

    semantic_task = api.semantic.batch_by_dois(dois[:100])
    ref_ids = collect_referenced_ids(works, limit_works=50)

    async def named_reviews_task() -> list:
        if works_fallback:
            return []
        try:
            return await api.openalex.get_named_peer_reviews(short_id)
        except Exception:
            return []

    async def referenced_task() -> list:
        if works_fallback:
            return []
        try:
            return await api.openalex.get_works_by_ids(ref_ids[:200])
        except Exception:
            return []

    async def citing_task(work_id: str) -> list:
        if works_fallback:
            return []
        try:
            return await api.openalex.get_citing_works(work_id, per_page=70)
        except Exception:
            return []

    refs_task = referenced_task()
    named_reviews_coro = named_reviews_task()

    async def related_profiles_task() -> list[AuthorCandidate]:
        if works_fallback:
            return []
        try:
            rows = await api.openalex.search_authors(author.get("display_name") or "", limit=10)
        except Exception:
            return []
        related: list[AuthorCandidate] = []
        canonical = author.get("display_name") or ""
        for item in rows:
            candidate = candidate_from_author(item)
            if not candidate.openalex_id or candidate.openalex_id == short_id:
                continue
            if name_status(candidate.display_name, [canonical]) not in {"match", "uncertain"}:
                continue
            related.append(candidate)
            if len(related) >= 6:
                break
        return related

    related_profiles_coro = related_profiles_task()

    cited_works = sorted(works, key=lambda item: int(item.get("cited_by_count") or 0), reverse=True)[:3]
    citing_tasks = [citing_task(work.get("id") or "") for work in cited_works]

    crossref_map, semantic_map, referenced, named_reviews, related_profiles, *citing_lists = await asyncio.gather(
        crossref_task(),
        semantic_task,
        refs_task,
        named_reviews_coro,
        related_profiles_coro,
        *citing_tasks,
    )
    confirmed_dois = {doi for doi in dois}
    crossref_map = {doi: message for doi, message in crossref_map.items() if doi in confirmed_dois}
    distribution = refine_venues_with_crossref(works, work_audits, crossref_map)
    if db.using_postgres:
        venue_flags = [flag for flag in venue_flags if flag.flag_code != "HIGH_UNINDEXED_RATIO"]
        if works and distribution.Unindexed / len(works) > 0.40:
            venue_flags.append(
                AuditFlag(
                    severity="MEDIUM",
                    flag_code="HIGH_UNINDEXED_RATIO",
                    evidence=(
                        f"{distribution.Unindexed} of {len(works)} works ({distribution.Unindexed / len(works):.0%}) "
                        "are not matched to SCImago or DOAJ by ISSN and are not identified as conference papers."
                    ),
                )
            )

    referenced_years = year_map(referenced)
    citing_works: list[dict[str, Any]] = []
    citing_by_paper: list[list[dict[str, Any]]] = []
    for batch in citing_lists:
        citing_by_paper.append(batch)
        citing_works.extend(batch)
    citing_works = citing_works[:200]

    flags = list(venue_flags)
    flags.extend(identity_flags(identity, held_out_works))
    flags.extend(retraction_flags(works))
    retracted_ids = {work_key(work) for work in works if work.get("is_retracted")}
    flags.extend(duplicate_title_flags(works))
    flags.extend(duplicate_doi_flags(works))
    flags.extend(near_duplicate_title_flags(works))
    flags.extend(future_year_flags(works, settings.current_year))
    hyper = hyperauthorship_flag(works)
    if hyper:
        flags.append(hyper)
    drift = topic_drift_flag(works, settings.current_year)
    if drift:
        flags.append(drift)
    burst = publication_burst_flag(works)
    if burst:
        flags.append(burst)
    concentration_flag = citation_concentration_flag(works)
    if concentration_flag:
        flags.append(concentration_flag)
    doi_gap = missing_doi_flag(works)
    if doi_gap:
        flags.append(doi_gap)
    churn = affiliation_churn_flag(author, works, settings.current_year)
    if churn:
        flags.append(churn)
    venue_repeat = venue_concentration_flag(work_audits)
    if venue_repeat:
        flags.append(venue_repeat)
    prefix_flag = doi_prefix_concentration_flag(works)
    if prefix_flag:
        flags.append(prefix_flag)
    collaboration = collaboration_metrics(works, short_id)
    closed = closed_collaboration_flag(collaboration, len(works))
    if closed:
        flags.append(closed)
    topics = topic_shares(works, author.get("topics"))
    flags.extend(
        orcid_identity_flags(
            author.get("display_name") or "",
            int(author.get("works_count") or len(works)),
            orcid_profile,
        )
    )
    flags.extend(orcid_affiliation_flags(author, works, orcid_profile))

    work_by_id = {audit.work_id: audit for audit in work_audits}
    work_by_doi = {audit.doi: audit for audit in work_audits if audit.doi}
    raw_by_id = {work_key(work): work for work in works}
    for audit in work_audits:
        raw = raw_by_id.get(audit.work_id)
        if not raw:
            continue
        position, corresponding = author_role(raw, short_id)
        audit.author_position = position
        audit.is_corresponding = corresponding
        audit.citation_percentile = citation_percentile(raw)
        audit.primary_topic = primary_topic_name(raw)
        authorship = target_authorship(raw, short_id)
        audit.contributor_roles = contributor_roles(authorship)
        listed_orcids = authorship_orcids(authorship)
        audit.authorship_orcid = next(iter(listed_orcids), None)
        if audit.is_retracted and "Retracted" not in audit.badges:
            audit.badges.append("Retracted")

    for work in works[:50]:
        anomaly = detect_temporal_reference_anomaly(work, referenced_years)
        if anomaly:
            flags.append(anomaly)
            audit = work_by_id.get(anomaly.work_id or "")
            if audit and "Time-travel refs" not in audit.badges:
                audit.badges.append("Time-travel refs")

    confirmed: set[str] = set()
    for doi, message in crossref_map.items():
        confirmed.add(doi)
        work = next((item for item in works if normalize_doi(item.get("doi")) == doi), None)
        if not work:
            continue
        backdated = detect_backdating(work, message)
        audit = work_by_doi.get(doi)
        if audit:
            created = (message.get("created") or {}).get("date-time")
            audit.crossref_created = created
        if backdated:
            flags.append(backdated)
            if audit and "Backdated DOI" not in audit.badges:
                audit.badges.append("Backdated DOI")
        for extra in metadata_consistency_flags(work, message):
            flags.append(extra)
            if audit and extra.flag_code == "DOI_TITLE_MISMATCH" and "Title mismatch" not in audit.badges:
                audit.badges.append("Title mismatch")
            if audit and extra.flag_code == "PUBLICATION_YEAR_MISMATCH" and "Year mismatch" not in audit.badges:
                audit.badges.append("Year mismatch")
        for extra in crossref_consistency_flags(work, message, audit.venue_name if audit else None):
            flags.append(extra)
            if audit and extra.flag_code == "CROSSREF_AUTHOR_MISMATCH" and "Author mismatch" not in audit.badges:
                audit.badges.append("Author mismatch")
            if audit and extra.flag_code == "VENUE_NAME_MISMATCH" and "Venue mismatch" not in audit.badges:
                audit.badges.append("Venue mismatch")
        if audit:
            audit.crossref_orcid = crossref_author_orcid(message, orcid_value, author.get("display_name") or "")
            if audit.crossref_type is None:
                audit.crossref_type = (message.get("type") or None)

    update_flags = crossref_update_flags(works, crossref_map, already_retracted=retracted_ids)
    flags.extend(update_flags)
    for flag in update_flags:
        audit = work_by_id.get(flag.work_id or "")
        if audit and "Crossref update" not in audit.badges:
            audit.badges.append("Crossref update")
            if flag.flag_code == "CROSSREF_RETRACTION_UPDATE":
                audit.is_retracted = True
                if "Retracted" not in audit.badges:
                    audit.badges.append("Retracted")

    missing_dois = [doi for doi in sample_dois if doi not in crossref_map]
    agencies: dict[str, str | None] = {}
    if missing_dois:
        agency_results = await asyncio.gather(
            *[api.crossref.registration_agency(doi) for doi in missing_dois],
            return_exceptions=True,
        )
        for doi, agency in zip(missing_dois, agency_results):
            agencies[doi] = agency if isinstance(agency, str) else None
    crossref_eligible = []
    for doi in sample_dois:
        if doi in crossref_map:
            crossref_eligible.append(doi)
            continue
        agency = agencies.get(doi)
        if doi.startswith(DATACITE_PREFIXES) or (agency and agency != "Crossref"):
            continue
        crossref_eligible.append(doi)
    crossref_hits = sum(1 for doi in crossref_eligible if doi in crossref_map)
    if crossref_eligible and crossref_hits / len(crossref_eligible) >= 0.7:
        flags.extend(unresolved_crossref_flags(crossref_eligible, set(crossref_map)))
    elif crossref_eligible:
        notes_crossref_gap = True
    else:
        notes_crossref_gap = False

    for doi, item in semantic_map.items():
        audit = work_by_doi.get(doi)
        if not audit:
            continue
        audit.influential_citation_count = item.get("influentialCitationCount")
        audit.semantic_citation_count = item.get("citationCount")

    flags.extend(
        crossref_orcid_mismatch_flags(
            works,
            crossref_map,
            orcid_value,
            author.get("display_name") or "",
        )
    )
    for flag in flags:
        if flag.flag_code == "CROSSREF_ORCID_MISMATCH":
            audit = work_by_id.get(flag.work_id or "")
            if audit and "ORCID mismatch" not in audit.badges:
                audit.badges.append("ORCID mismatch")

    gap_flags, gap_share = citation_source_gap_flags(work_audits)
    flags.extend(gap_flags)
    for flag in gap_flags:
        audit = work_by_id.get(flag.work_id or "")
        if audit and "Citation source gap" not in audit.badges:
            audit.badges.append("Citation source gap")

    early_share = early_citation_share(cited_works, citing_by_paper)
    early_flag = early_citation_cluster_flag(early_share, sum(len(batch) for batch in citing_by_paper))
    if early_flag:
        flags.append(early_flag)

    coauthors = frequent_coauthors(works, short_id, min_shared=4)
    flags.extend(citation_flags(short_id, citing_works, coauthors, sample_dois[:8]))
    sampled_self = self_citation_rate(citing_works, short_id) if citing_works else None
    sampled_coauthor = coauthor_citation_share(citing_works, short_id, coauthors) if citing_works else None
    independent = None
    if sampled_self is not None and sampled_coauthor is not None:
        independent = round(max(0.0, 1.0 - sampled_self - sampled_coauthor), 4)
    independent_flag = independent_citation_flag(sampled_self, sampled_coauthor, len(citing_works))
    if independent_flag:
        flags.append(independent_flag)

    for audit in work_audits:
        assign_work_review_priority(audit)

    fwci_value = mean_fwci(work_audits)
    if fwci_value is None:
        cited = [work.cited_by_count for work in work_audits]
        fwci_value = min((sum(cited) / max(len(cited), 1)) / 10.0, 3.0) if cited else 0.0

    quality, breakdown = quality_score(
        work_audits,
        fwci_value,
        influential_ratio(work_audits),
        doi_coverage_ratio(work_audits, confirmed),
        sustained_productivity(work_audits),
    )
    risk = risk_score(flags)
    grade, effective = grade_from_scores(quality, risk)

    institutions = author.get("last_known_institutions") or []
    affiliation = institutions[0]["display_name"] if institutions else None
    orcid = author.get("orcid")
    if orcid:
        orcid = str(orcid).rstrip("/").split("/")[-1]
    stats = author.get("summary_stats") or {}
    analyzed_citations = sum(work.cited_by_count for work in work_audits)
    analyzed_h = computed_h_index(work_audits)

    notes = [
        "Google Scholar is never scraped. Scholar URLs and screenshots are used only to extract a name, ORCID, or titles for OpenAlex disambiguation.",
        "Venue matching depends on the seeded SCImago and DOAJ journal tables.",
        "Conference papers are identified from OpenAlex work type, source type, venue name, and Crossref proceedings records. Conference rank is not scored because no complete free conference-rank dump is bundled.",
        f"Crossref timestamps were checked for {crossref_hits} of {len(crossref_eligible)} Crossref-eligible DOIs "
        f"({len(crossref_map)} records returned from {len(sample_dois)} sampled DOIs).",
    ]
    if not db.using_postgres:
        notes.append(
            "Running on the bundled local journal sample because DATABASE_URL is not connected. "
            "Unindexed-ratio flags are suppressed until the full SCImago/DOAJ seed is loaded."
        )
    if not semantic_map:
        notes.append("Semantic Scholar influential-citation data was unavailable; quality score was rescaled without that component.")
    if notes_crossref_gap:
        notes.append(
            "Crossref confirmed fewer than 70% of sampled DOIs, so unresolved-DOI indicators were not scored. "
            "Some of those records may be DataCite deposits or temporary lookup gaps."
        )
    notes.append(identity.summary)
    if identity.mixed_cluster:
        notes.append(
            "Held-out OpenAlex works are listed separately and are not used in the grade, citation totals, or publication table."
        )
    if orcid_value and not orcid_profile:
        notes.append("ORCID public metadata was unavailable for identity cross-check.")
    elif orcid_profile:
        notes.append(
            f"ORCID lists {orcid_profile.get('works_count') or 0} work groups"
            + (f" under the name {orcid_profile.get('display_name')}." if orcid_profile.get("display_name") else ".")
        )
        listed = [doi for doi in (orcid_profile.get("work_dois") or []) if doi]
        if listed:
            overlap = len(set(listed) & {work.doi for work in work_audits if work.doi})
            notes.append(
                f"ORCID lists {len(set(listed))} DOI(s); {overlap} of those DOI(s) appear on identity-confirmed OpenAlex works."
            )
        notes.append(
            f"ORCID public peer-review deposits: {len(orcid_profile.get('peer_reviews') or [])}. "
            "Empty peer-review sections are incomplete coverage because most journals do not deposit reviews."
        )

    citation_metrics = CitationMetrics(
        citing_sample_size=len(citing_works),
        self_citation_rate=round(sampled_self, 4) if sampled_self is not None else None,
        coauthor_citation_share=round(sampled_coauthor, 4) if sampled_coauthor is not None else None,
        citation_concentration_top3=None if citation_concentration(works) is None else round(citation_concentration(works) or 0, 4),
        frequent_coauthor_count=len(coauthors),
        independent_citation_rate=independent,
        early_citation_share=early_share,
        citation_source_gap_share=gap_share,
    )
    coverage = coverage_metrics(work_audits, crossref_hits, len(semantic_map), crossref_eligible=len(crossref_eligible))
    contribution = contribution_metrics(
        works,
        short_id,
        orcid_value,
        crossref_map,
        author.get("display_name") or "",
        named_open_reviews=len(named_reviews or []),
    )
    service = service_profile(orcid_profile, named_reviews)
    orcid_dois = [doi for doi in ((orcid_profile or {}).get("work_dois") or []) if doi]
    confirmed_work_dois = {work.doi for work in work_audits if work.doi}
    fingerprint = profile_fingerprint(
        author,
        work_audits,
        citation_metrics,
        settings.current_year,
        collaboration=collaboration,
        topics=topics,
        orcid_works_count=None if not orcid_profile else int(orcid_profile.get("works_count") or 0),
        contribution=contribution,
        orcid_listed_doi_count=None if not orcid_profile else len(set(orcid_dois)),
        orcid_doi_overlap=None if not orcid_profile else len(set(orcid_dois) & confirmed_work_dois),
    )
    dimensions = dimension_scores(
        quality,
        flags,
        work_audits,
        distribution,
        citation_metrics,
        coverage,
        fingerprint,
        sample_index=not db.using_postgres,
        contribution=contribution,
        service=service,
    )
    queue = review_queue(flags, work_audits)
    evaluation = evaluation_summary(
        quality,
        risk,
        grade,
        flags,
        work_audits,
        distribution,
        citation_metrics,
        coverage,
        fingerprint,
        dimensions,
        queue,
        sample_index=not db.using_postgres,
        contribution=contribution,
        service=service,
        incomplete_source=works_fallback,
    )
    notes.append(
        f"Citing-works sample size: {len(citing_works)}. Frequent co-authors with 4+ shared papers: {len(coauthors)}."
    )
    if related_profiles:
        notes.append(
            f"{len(related_profiles)} other OpenAlex author profile(s) share a similar name. Confirm the intended identity before relying on the grade."
        )
    datacite_hits = sum(1 for message in crossref_map.values() if message.get("agency") == "datacite")
    if datacite_hits:
        notes.append(f"DataCite records were used for {datacite_hits} DOI(s) not confirmed in Crossref.")
    if works_fallback:
        notes.append(
            "OpenAlex works were temporarily unavailable. Publications were assembled from the public ORCID work list, Crossref DOI records, and DataCite deposits."
        )

    use_analyzed_counts = identity.mixed_cluster or works_fallback
    report = AuditReport(
        openalex_id=short_id,
        full_name=author.get("display_name") or "Unknown",
        orcid=orcid,
        affiliation=affiliation,
        h_index=analyzed_h if use_analyzed_counts else stats.get("h_index"),
        i10_index=sum(1 for work in work_audits if work.cited_by_count >= 10) if use_analyzed_counts else stats.get("i10_index"),
        works_count=len(work_audits) if use_analyzed_counts else int(author.get("works_count") or len(works)),
        cited_by_count=analyzed_citations if use_analyzed_counts else int(author.get("cited_by_count") or 0),
        overall_grade=grade,
        quality_score=quality,
        risk_score=risk,
        effective_score=round(effective, 2),
        score_breakdown=breakdown,
        quartile_distribution=distribution,
        flags=flags,
        works=work_audits,
        generated_at=datetime.now(timezone.utc),
        notes=notes,
        timeline=build_timeline(work_audits),
        citation_metrics=citation_metrics,
        coverage=coverage,
        fingerprint=fingerprint,
        collaboration=collaboration,
        contribution=contribution,
        service=service,
        topics=topics,
        evaluation=evaluation,
        identity=identity,
        held_out_works=held_out_works,
        profile_links=links,
        related_profiles=related_profiles,
        report_version=3,
        report_source="orcid_crossref" if works_fallback else "openalex",
    )
    if not works_fallback:
        await db.save_audit(report.model_dump(mode="json"))
    return report
