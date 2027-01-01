from __future__ import annotations

import re
from collections import Counter, defaultdict
from datetime import datetime
from typing import Any

from app.clients.crossref import created_datetime, created_year
from app.engine.identifiers import normalize_doi, short_openalex_id, work_key
from app.models import AuditFlag, CollaborationMetrics, TopicShare, WorkAudit


def author_ids_from_work(work: dict[str, Any]) -> set[str]:
    ids: set[str] = set()
    for authorship in work.get("authorships") or []:
        author = authorship.get("author") or {}
        short_id = short_openalex_id(author.get("id"))
        if short_id:
            ids.add(short_id)
    return ids


def frequent_coauthors(works: list[dict[str, Any]], target_author_id: str, min_shared: int = 4) -> set[str]:
    counts: Counter[str] = Counter()
    target = short_openalex_id(target_author_id) or target_author_id
    for work in works:
        ids = author_ids_from_work(work)
        if target not in ids:
            continue
        for author_id in ids:
            if author_id != target:
                counts[author_id] += 1
    return {author_id for author_id, count in counts.items() if count >= min_shared}


def detect_backdating(
    work: dict[str, Any],
    crossref_message: dict[str, Any] | None,
) -> AuditFlag | None:
    claimed = work.get("publication_year")
    registered = created_year(crossref_message)
    if not claimed or not registered:
        return None
    gap = registered - int(claimed)
    if gap < 2:
        return None
    doi = normalize_doi(work.get("doi"))
    created = created_datetime(crossref_message) or str(registered)
    return AuditFlag(
        severity="HIGH",
        flag_code="BACKDATED_DOI_REGISTRATION",
        evidence=(
            f"Claimed publication year {claimed} vs Crossref DOI registration {created} "
            f"({gap} year gap) for {work.get('title') or doi}."
        ),
        affected_dois=[doi] if doi else [],
        work_id=work_key(work),
    )


def detect_temporal_reference_anomaly(
    work: dict[str, Any],
    referenced_years: dict[str, int],
) -> AuditFlag | None:
    claimed = work.get("publication_year")
    if not claimed:
        return None
    future_refs: list[str] = []
    for ref_id in work.get("referenced_works") or []:
        short_id = short_openalex_id(ref_id) or str(ref_id).split("/")[-1]
        year = referenced_years.get(short_id)
        if year and year >= int(claimed) + 2:
            future_refs.append(f"{short_id} ({year})")
    if not future_refs:
        return None
    doi = normalize_doi(work.get("doi"))
    sample = ", ".join(future_refs[:5])
    return AuditFlag(
        severity="HIGH",
        flag_code="TEMPORAL_REFERENCE_ANOMALY",
        evidence=(
            f"{work.get('title') or 'Untitled'} ({claimed}) cites works published at least two years later: {sample}."
        ),
        affected_dois=[doi] if doi else [],
        work_id=work_key(work),
    )


def self_citation_rate(
    citing_works: list[dict[str, Any]],
    target_author_id: str,
) -> float:
    if not citing_works:
        return 0.0
    target = short_openalex_id(target_author_id) or target_author_id
    hits = sum(1 for work in citing_works if target in author_ids_from_work(work))
    return hits / len(citing_works)


def coauthor_citation_share(
    citing_works: list[dict[str, Any]],
    target_author_id: str,
    coauthors: set[str],
) -> float:
    if not citing_works or not coauthors:
        return 0.0
    target = short_openalex_id(target_author_id) or target_author_id
    hits = 0
    for work in citing_works:
        ids = author_ids_from_work(work)
        if target in ids:
            continue
        if ids & coauthors:
            hits += 1
    return hits / len(citing_works)


def citation_flags(
    target_author_id: str,
    citing_works: list[dict[str, Any]],
    coauthors: set[str],
    sampled_dois: list[str],
) -> list[AuditFlag]:
    flags: list[AuditFlag] = []
    self_rate = self_citation_rate(citing_works, target_author_id)
    if self_rate > 0.40:
        flags.append(
            AuditFlag(
                severity="HIGH",
                flag_code="ELEVATED_SELF_CITATION",
                evidence=f"Self-citation share in the citing-works sample is {self_rate:.0%} ({len(citing_works)} citing works).",
                affected_dois=sampled_dois,
            )
        )
    elif self_rate > 0.25:
        flags.append(
            AuditFlag(
                severity="MEDIUM",
                flag_code="ELEVATED_SELF_CITATION",
                evidence=f"Self-citation share in the citing-works sample is {self_rate:.0%} ({len(citing_works)} citing works).",
                affected_dois=sampled_dois,
            )
        )
    cartel_rate = coauthor_citation_share(citing_works, target_author_id, coauthors)
    if cartel_rate > 0.45:
        flags.append(
            AuditFlag(
                severity="MEDIUM",
                flag_code="COAUTHOR_CITATION_CLUSTER",
                evidence=(
                    f"{cartel_rate:.0%} of sampled citations come from frequent co-authors "
                    f"(>{3} shared papers), excluding self-citations."
                ),
                affected_dois=sampled_dois,
            )
        )
    return flags


def retraction_flags(works: list[dict[str, Any]]) -> list[AuditFlag]:
    flags: list[AuditFlag] = []
    for work in works:
        if work.get("is_retracted"):
            doi = normalize_doi(work.get("doi"))
            flags.append(
                AuditFlag(
                    severity="HIGH",
                    flag_code="RETRACTED_PUBLICATION",
                    evidence=f"OpenAlex marks '{work.get('title') or 'Untitled'}' as retracted.",
                    affected_dois=[doi] if doi else [],
                    work_id=work_key(work),
                )
            )
    return flags


def topic_drift_flag(works: list[dict[str, Any]], current_year: int) -> AuditFlag | None:
    recent = [
        work
        for work in works
        if work.get("publication_year") and int(work["publication_year"]) >= current_year - 2
    ]
    if len(recent) < 3:
        return None
    fields: set[str] = set()
    hyperauthored = 0
    dois: list[str] = []
    for work in recent:
        authors = work.get("authorships") or []
        if len(authors) > 10:
            hyperauthored += 1
        topic = (work.get("topics") or [None])[0] or {}
        field = ((topic.get("field") or {}).get("display_name")) or ((topic.get("domain") or {}).get("display_name"))
        if field:
            fields.add(field)
        doi = normalize_doi(work.get("doi"))
        if doi:
            dois.append(doi)
    if len(fields) > 4 and hyperauthored >= 1:
        return AuditFlag(
            severity="MEDIUM",
            flag_code="DISCIPLINE_DRIFT_HYPERAUTHORSHIP",
            evidence=(
                f"{len(fields)} distinct OpenAlex fields appear in the last 3 years, "
                f"with {hyperauthored} papers listing more than 10 authors: {', '.join(sorted(fields))}."
            ),
            affected_dois=dois[:12],
        )
    return None


def collect_referenced_ids(works: list[dict[str, Any]], limit_works: int = 50) -> list[str]:
    ids: list[str] = []
    seen: set[str] = set()
    for work in works[:limit_works]:
        for ref in work.get("referenced_works") or []:
            short_id = short_openalex_id(ref) or str(ref).split("/")[-1]
            if short_id not in seen:
                seen.add(short_id)
                ids.append(short_id)
    return ids


def year_map(works: list[dict[str, Any]]) -> dict[str, int]:
    mapping: dict[str, int] = {}
    for work in works:
        short_id = work_key(work)
        year = work.get("publication_year")
        if short_id and year:
            mapping[short_id] = int(year)
    return mapping


def normalize_title(value: str | None) -> str:
    text = (value or "").casefold()
    text = re.sub(r"[^\w]+", " ", text, flags=re.UNICODE)
    return re.sub(r"\s+", " ", text).strip()


def is_companion_record(work: dict[str, Any]) -> bool:
    title = normalize_title(work.get("title"))
    work_type = (work.get("type") or "").lower()
    if work_type in {"dataset", "software"}:
        return True
    return title.startswith(("data from", "dataset", "supplementary", "supplement to", "code for"))


def title_overlap(left: str | None, right: str | None) -> float:
    a = set(normalize_title(left).split())
    b = set(normalize_title(right).split())
    if not a or not b:
        return 0.0
    return len(a & b) / len(a | b)


def issued_year(message: dict[str, Any] | None) -> int | None:
    if not message:
        return None
    for key in ("issued", "published", "published-print", "published-online"):
        parts = ((message.get(key) or {}).get("date-parts") or [[]])[0]
        if parts and parts[0] not in (None, ""):
            try:
                return int(parts[0])
            except (TypeError, ValueError):
                continue
    return None


def duplicate_title_flags(works: list[dict[str, Any]]) -> list[AuditFlag]:
    groups: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for work in works:
        key = normalize_title(work.get("title"))
        if len(key) >= 18 and not is_companion_record(work):
            groups[key].append(work)
    flags: list[AuditFlag] = []
    for title, items in groups.items():
        if len(items) < 2:
            continue
        years = sorted({item.get("publication_year") for item in items if item.get("publication_year")})
        dois = [normalize_doi(item.get("doi")) for item in items]
        dois = [doi for doi in dois if doi]
        flags.append(
            AuditFlag(
                severity="MEDIUM",
                flag_code="DUPLICATE_OR_REPUBLISHED_TITLE",
                evidence=(
                    f"{len(items)} works share the same normalized title '{items[0].get('title')}' "
                    f"across years {', '.join(str(year) for year in years) or 'unknown'}."
                ),
                affected_dois=dois,
                work_id=work_key(items[0]),
            )
        )
    return flags[:8]


def publication_burst_flag(works: list[dict[str, Any]]) -> AuditFlag | None:
    counts: Counter[int] = Counter()
    for work in works:
        year = work.get("publication_year")
        if year:
            counts[int(year)] += 1
    if len(counts) < 3:
        return None
    peak_year, peak = max(counts.items(), key=lambda item: item[1])
    others = [count for year, count in counts.items() if year != peak_year]
    baseline = sorted(others)[len(others) // 2] if others else 0
    if peak >= 12 and peak >= max(3 * max(baseline, 1), baseline + 8):
        return AuditFlag(
            severity="MEDIUM",
            flag_code="PUBLICATION_BURST",
            evidence=(
                f"{peak} works are dated {peak_year}, compared with a median of {baseline} "
                "works in the author's other years."
            ),
        )
    return None


def citation_concentration(works: list[dict[str, Any]]) -> float | None:
    cites = sorted((int(work.get("cited_by_count") or 0) for work in works), reverse=True)
    total = sum(cites)
    if total <= 0:
        return None
    return sum(cites[:3]) / total


def citation_concentration_flag(works: list[dict[str, Any]]) -> AuditFlag | None:
    share = citation_concentration(works)
    if share is None or len(works) < 8:
        return None
    if share >= 0.70:
        return AuditFlag(
            severity="MEDIUM",
            flag_code="CITATION_CONCENTRATION",
            evidence=f"The three most-cited works account for {share:.0%} of sampled citations.",
        )
    return None


def future_year_flags(works: list[dict[str, Any]], current_year: int) -> list[AuditFlag]:
    flags: list[AuditFlag] = []
    for work in works:
        year = work.get("publication_year")
        if year and int(year) > current_year:
            doi = normalize_doi(work.get("doi"))
            flags.append(
                AuditFlag(
                    severity="HIGH",
                    flag_code="FUTURE_PUBLICATION_YEAR",
                    evidence=f"'{work.get('title') or 'Untitled'}' is dated {year}, after the current year {current_year}.",
                    affected_dois=[doi] if doi else [],
                    work_id=work_key(work),
                )
            )
    return flags


def missing_doi_flag(works: list[dict[str, Any]]) -> AuditFlag | None:
    journalish = [
        work
        for work in works
        if ((work.get("primary_location") or {}).get("source") or {}).get("type") in {"journal", "conference"}
        or work.get("type") in {"article", "review"}
    ]
    if len(journalish) < 6:
        return None
    missing = [work for work in journalish if not normalize_doi(work.get("doi"))]
    ratio = len(missing) / len(journalish)
    if ratio >= 0.35:
        return AuditFlag(
            severity="LOW",
            flag_code="LOW_DOI_COVERAGE",
            evidence=f"{len(missing)} of {len(journalish)} journal/conference works ({ratio:.0%}) have no DOI.",
        )
    return None


def metadata_consistency_flags(
    work: dict[str, Any],
    crossref_message: dict[str, Any] | None,
) -> list[AuditFlag]:
    if not crossref_message:
        return []
    flags: list[AuditFlag] = []
    doi = normalize_doi(work.get("doi"))
    crossref_title = " ".join(crossref_message.get("title") or [])
    overlap = title_overlap(work.get("title"), crossref_title)
    if work.get("title") and crossref_title and overlap < 0.35:
        flags.append(
            AuditFlag(
                severity="HIGH",
                flag_code="DOI_TITLE_MISMATCH",
                evidence=(
                    f"OpenAlex title '{work.get('title')}' does not match Crossref title "
                    f"'{crossref_title}' for DOI {doi}."
                ),
                affected_dois=[doi] if doi else [],
                work_id=work_key(work),
            )
        )
    claimed = work.get("publication_year")
    issued = issued_year(crossref_message)
    if claimed and issued and abs(int(claimed) - issued) >= 2:
        flags.append(
            AuditFlag(
                severity="MEDIUM",
                flag_code="PUBLICATION_YEAR_MISMATCH",
                evidence=(
                    f"OpenAlex year {claimed} differs from Crossref issued year {issued} "
                    f"for '{work.get('title') or doi}'."
                ),
                affected_dois=[doi] if doi else [],
                work_id=work_key(work),
            )
        )
    return flags


def affiliation_churn_flag(author: dict[str, Any], works: list[dict[str, Any]], current_year: int) -> AuditFlag | None:
    institutions: set[str] = set()
    target = short_openalex_id(author.get("id"))
    for affiliation in author.get("affiliations") or []:
        years = affiliation.get("years") or []
        if any(int(year) >= current_year - 2 for year in years if str(year).isdigit() or isinstance(year, int)):
            name = ((affiliation.get("institution") or {}).get("display_name"))
            if name:
                institutions.add(name)
    if len(institutions) < 5:
        recent_names: set[str] = set()
        for work in works:
            year = work.get("publication_year")
            if not year or int(year) < current_year - 2:
                continue
            for authorship in work.get("authorships") or []:
                author_id = short_openalex_id((authorship.get("author") or {}).get("id"))
                if target and author_id != target:
                    continue
                for inst in authorship.get("institutions") or []:
                    if inst.get("display_name"):
                        recent_names.add(inst["display_name"])
        institutions = recent_names or institutions
    if len(institutions) >= 5:
        sample = ", ".join(sorted(institutions)[:6])
        return AuditFlag(
            severity="LOW",
            flag_code="AFFILIATION_CHURN",
            evidence=f"{len(institutions)} institutions appear in the last 3 years: {sample}.",
        )
    return None


def parse_iso_year(value: str | None) -> int | None:
    if not value:
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00")).year
    except ValueError:
        if len(value) >= 4 and value[:4].isdigit():
            return int(value[:4])
        return None


DATACITE_PREFIXES = ("10.48550/", "10.5281/", "10.6084/", "10.17605/", "10.7910/", "10.5061/")


def target_authorship(work: dict[str, Any], target_author_id: str) -> dict[str, Any] | None:
    target = short_openalex_id(target_author_id) or target_author_id
    for authorship in work.get("authorships") or []:
        author_id = short_openalex_id((authorship.get("author") or {}).get("id"))
        if author_id == target:
            return authorship
    return None


def author_role(work: dict[str, Any], target_author_id: str) -> tuple[str | None, bool | None]:
    authorship = target_authorship(work, target_author_id)
    if not authorship:
        return None, None
    authors = work.get("authorships") or []
    position = authorship.get("author_position")
    if len(authors) == 1:
        position = "sole"
    corresponding = authorship.get("is_corresponding")
    return position, None if corresponding is None else bool(corresponding)


def citation_percentile(work: dict[str, Any]) -> float | None:
    payload = work.get("cited_by_percentile_year") or {}
    value = payload.get("max", payload.get("min"))
    if value is None:
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def duplicate_doi_flags(works: list[dict[str, Any]]) -> list[AuditFlag]:
    groups: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for work in works:
        doi = normalize_doi(work.get("doi"))
        if doi:
            groups[doi].append(work)
    flags: list[AuditFlag] = []
    for doi, items in groups.items():
        if len(items) < 2:
            continue
        titles = "; ".join((item.get("title") or "Untitled") for item in items[:3])
        flags.append(
            AuditFlag(
                severity="MEDIUM",
                flag_code="DUPLICATE_DOI",
                evidence=f"{len(items)} OpenAlex records share DOI {doi}: {titles}.",
                affected_dois=[doi],
                work_id=work_key(items[0]),
            )
        )
    return flags[:6]


def near_duplicate_title_flags(works: list[dict[str, Any]], threshold: float = 0.82) -> list[AuditFlag]:
    indexed = [
        work
        for work in works
        if len(normalize_title(work.get("title"))) >= 24 and not is_companion_record(work)
    ]
    flags: list[AuditFlag] = []
    seen: set[tuple[str, str]] = set()
    for index, left in enumerate(indexed):
        left_id = work_key(left) or str(index)
        left_title = normalize_title(left.get("title"))
        for right in indexed[index + 1 :]:
            right_title = normalize_title(right.get("title"))
            if left_title == right_title:
                continue
            overlap = title_overlap(left.get("title"), right.get("title"))
            if overlap < threshold:
                continue
            right_id = work_key(right)
            pair = tuple(sorted((left_id, right_id)))
            if pair in seen:
                continue
            seen.add(pair)
            dois = [normalize_doi(left.get("doi")), normalize_doi(right.get("doi"))]
            flags.append(
                AuditFlag(
                    severity="MEDIUM",
                    flag_code="NEAR_DUPLICATE_TITLE",
                    evidence=(
                        f"Titles overlap {overlap:.0%}: '{left.get('title')}' ({left.get('publication_year')}) and "
                        f"'{right.get('title')}' ({right.get('publication_year')}). "
                        "Preprint and journal versions can look similar and should be checked by hand."
                    ),
                    affected_dois=[doi for doi in dois if doi],
                    work_id=left_id,
                )
            )
            if len(flags) >= 6:
                return flags
    return flags


def venue_concentration_flag(audits: list[WorkAudit]) -> AuditFlag | None:
    names = [audit.venue_name for audit in audits if audit.venue_name and audit.venue_tier != "REPOSITORY"]
    if len(names) < 8:
        return None
    counts = Counter(names)
    venue, count = counts.most_common(1)[0]
    share = count / len(names)
    if share < 0.50 or count < 8:
        return None
    return AuditFlag(
        severity="LOW",
        flag_code="VENUE_CONCENTRATION",
        evidence=f"{count} of {len(names)} non-repository works ({share:.0%}) list the same venue: {venue}.",
    )


def hyperauthorship_flag(works: list[dict[str, Any]]) -> AuditFlag | None:
    if len(works) < 8:
        return None
    heavy = [work for work in works if len(work.get("authorships") or []) >= 20]
    share = len(heavy) / len(works)
    if len(heavy) < 5 and share < 0.25:
        return None
    dois = [normalize_doi(work.get("doi")) for work in heavy]
    return AuditFlag(
        severity="MEDIUM",
        flag_code="HYPERAUTHORSHIP_CLUSTER",
        evidence=(
            f"{len(heavy)} of {len(works)} works ({share:.0%}) list 20 or more authors. "
            "This can be normal in some fields and should be compared with the author's usual collaboration pattern."
        ),
        affected_dois=[doi for doi in dois if doi][:12],
        work_id=work_key(heavy[0]),
    )


def unresolved_crossref_flags(sample_dois: list[str], resolved: set[str]) -> list[AuditFlag]:
    flags: list[AuditFlag] = []
    for doi in sample_dois:
        if doi in resolved:
            continue
        if doi.startswith(DATACITE_PREFIXES):
            continue
        flags.append(
            AuditFlag(
                severity="MEDIUM",
                flag_code="CROSSREF_DOI_UNRESOLVED",
                evidence=f"DOI {doi} was listed on the profile sample but Crossref returned no record.",
                affected_dois=[doi],
            )
        )
        if len(flags) >= 5:
            break
    return flags


def independent_citation_flag(
    self_rate: float | None,
    coauthor_share: float | None,
    sample_size: int,
) -> AuditFlag | None:
    if sample_size < 20 or self_rate is None or coauthor_share is None:
        return None
    combined = min(self_rate + coauthor_share, 1.0)
    independent = 1.0 - combined
    if independent >= 0.45:
        return None
    severity = "HIGH" if independent < 0.25 else "MEDIUM"
    return AuditFlag(
        severity=severity,
        flag_code="LOW_INDEPENDENT_CITATION",
        evidence=(
            f"Only {independent:.0%} of the citing-works sample is independent of the author and frequent co-authors "
            f"(self-citation {self_rate:.0%}, co-author share {coauthor_share:.0%}, n={sample_size})."
        ),
    )


def collaboration_metrics(works: list[dict[str, Any]], target_author_id: str) -> CollaborationMetrics:
    target = short_openalex_id(target_author_id) or target_author_id
    counts: Counter[str] = Counter()
    names: dict[str, str] = {}
    closed = 0
    international = 0
    located = 0
    target_countries: set[str] = set()
    for work in works:
        ids = author_ids_from_work(work)
        if target not in ids:
            continue
        coauthors = [author_id for author_id in ids if author_id != target]
        if coauthors:
            closed += 1 if len(coauthors) <= 2 else 0
        countries: set[str] = set()
        for authorship in work.get("authorships") or []:
            author = authorship.get("author") or {}
            author_id = short_openalex_id(author.get("id"))
            if author_id and author_id != target:
                counts[author_id] += 1
                if author.get("display_name"):
                    names[author_id] = author["display_name"]
            for inst in authorship.get("institutions") or []:
                code = inst.get("country_code")
                if code:
                    countries.add(code)
                    if author_id == target:
                        target_countries.add(code)
        if countries:
            located += 1
            if len(countries) >= 2:
                international += 1
    top = counts.most_common(5)
    top_share = None
    if works and top:
        top_share = round(top[0][1] / len(works), 4)
    return CollaborationMetrics(
        unique_coauthors=len(counts),
        top_coauthors=[names.get(author_id, author_id) for author_id, _ in top],
        top_coauthor_share=top_share,
        closed_team_share=None if not works else round(closed / len(works), 4),
        international_share=None if not located else round(international / located, 4),
    )


def topic_shares(works: list[dict[str, Any]], author_topics: list[dict[str, Any]] | None = None) -> list[TopicShare]:
    counts: Counter[str] = Counter()
    fields: dict[str, str] = {}
    source = author_topics or []
    if source:
        for topic in source:
            name = topic.get("display_name")
            if not name:
                continue
            counts[name] += int(topic.get("count") or 0)
            field = ((topic.get("field") or {}).get("display_name"))
            if field:
                fields[name] = field
    else:
        for work in works:
            topic = (work.get("topics") or [None])[0] or {}
            name = topic.get("display_name")
            if not name:
                continue
            counts[name] += 1
            field = ((topic.get("field") or {}).get("display_name"))
            if field:
                fields[name] = field
    total = sum(counts.values()) or 1
    return [
        TopicShare(name=name, count=count, share=round(count / total, 4), field=fields.get(name))
        for name, count in counts.most_common(8)
    ]


def primary_topic_name(work: dict[str, Any]) -> str | None:
    topic = (work.get("topics") or [None])[0] or {}
    return topic.get("display_name")


def citation_source_gap_flags(audits: list[WorkAudit]) -> tuple[list[AuditFlag], float | None]:
    compared = 0
    gaps = 0
    flags: list[AuditFlag] = []
    for audit in audits:
        if audit.semantic_citation_count is None:
            continue
        compared += 1
        left = max(audit.cited_by_count, 0)
        right = max(audit.semantic_citation_count, 0)
        high = max(left, right)
        low = min(left, right)
        if high < 20 or low < 10:
            continue
        if high >= max(low * 2.5, low + 25):
            gaps += 1
            if len(flags) < 5:
                flags.append(
                    AuditFlag(
                        severity="LOW",
                        flag_code="CITATION_SOURCE_MISMATCH",
                        evidence=(
                            f"OpenAlex cites {left} vs Semantic Scholar {right} for '{audit.title}'. "
                            "Large cross-source gaps can come from coverage differences and should be checked."
                        ),
                        affected_dois=[audit.doi] if audit.doi else [],
                        work_id=audit.work_id,
                    )
                )
    share = None if compared == 0 else round(gaps / compared, 4)
    return flags, share


def _last_names(values: list[str]) -> set[str]:
    names: set[str] = set()
    for value in values:
        parts = re.sub(r"[^\w\s]+", " ", value.casefold(), flags=re.UNICODE).split()
        if parts:
            names.add(parts[-1])
    return names


def crossref_consistency_flags(
    work: dict[str, Any],
    crossref_message: dict[str, Any] | None,
    venue_name: str | None,
) -> list[AuditFlag]:
    if not crossref_message:
        return []
    flags: list[AuditFlag] = []
    doi = normalize_doi(work.get("doi"))
    openalex_authors = [
        ((authorship.get("author") or {}).get("display_name") or "")
        for authorship in work.get("authorships") or []
    ]
    crossref_authors = []
    for author in crossref_message.get("author") or []:
        given = author.get("given") or ""
        family = author.get("family") or author.get("name") or ""
        crossref_authors.append(f"{given} {family}".strip())
    left = _last_names([name for name in openalex_authors if name])
    right = _last_names([name for name in crossref_authors if name])
    if len(left) >= 2 and len(right) >= 2:
        overlap = len(left & right) / len(left | right)
        if overlap < 0.40:
            flags.append(
                AuditFlag(
                    severity="MEDIUM",
                    flag_code="CROSSREF_AUTHOR_MISMATCH",
                    evidence=(
                        f"OpenAlex and Crossref author lists overlap only {overlap:.0%} for '{work.get('title') or doi}'."
                    ),
                    affected_dois=[doi] if doi else [],
                    work_id=work_key(work),
                )
            )
    container = " ".join(crossref_message.get("container-title") or [])
    work_type = (work.get("type") or "").lower()
    venue_left = (venue_name or "").strip().lower()
    venue_right = container.strip().lower()
    contained = bool(venue_left and venue_right and (venue_left in venue_right or venue_right in venue_left))
    skip_venue = (
        work_type in {"book-chapter", "book", "monograph", "reference-entry", "paratext", "dataset", "preprint", "report"}
        or crossref_message.get("agency") == "datacite"
        or bool(doi and doi.startswith(DATACITE_PREFIXES))
        or contained
    )
    if not skip_venue and venue_name and container and title_overlap(venue_name, container) < 0.34:
        flags.append(
            AuditFlag(
                severity="LOW",
                flag_code="VENUE_NAME_MISMATCH",
                evidence=f"OpenAlex venue '{venue_name}' differs from Crossref container '{container}' for DOI {doi}.",
                affected_dois=[doi] if doi else [],
                work_id=work_key(work),
            )
        )
    return flags


def closed_collaboration_flag(metrics: CollaborationMetrics, works_count: int) -> AuditFlag | None:
    if works_count < 10 or metrics.top_coauthor_share is None:
        return None
    if metrics.unique_coauthors <= 3 and metrics.top_coauthor_share >= 0.70:
        return AuditFlag(
            severity="MEDIUM",
            flag_code="CLOSED_COLLABORATION_TEAM",
            evidence=(
                f"{metrics.unique_coauthors} unique co-authors appear across {works_count} works, "
                f"and the most frequent co-author is on {metrics.top_coauthor_share:.0%} of them."
            ),
        )
    return None


def doi_prefix_concentration_flag(works: list[dict[str, Any]]) -> AuditFlag | None:
    prefixes: list[str] = []
    for work in works:
        doi = normalize_doi(work.get("doi"))
        if not doi or "/" not in doi:
            continue
        prefix = doi.split("/", 1)[0]
        if f"{prefix}/" in DATACITE_PREFIXES:
            continue
        prefixes.append(prefix)
    if len(prefixes) < 8:
        return None
    counts = Counter(prefixes)
    prefix, count = counts.most_common(1)[0]
    share = count / len(prefixes)
    if share < 0.60 or count < 8:
        return None
    return AuditFlag(
        severity="LOW",
        flag_code="DOI_PREFIX_CONCENTRATION",
        evidence=f"{count} of {len(prefixes)} Crossref-style DOIs ({share:.0%}) use the same prefix {prefix}.",
    )


def early_citation_share(
    papers: list[dict[str, Any]],
    citing_by_paper: list[list[dict[str, Any]]],
) -> float | None:
    early = 0
    total = 0
    for paper, citing in zip(papers, citing_by_paper):
        year = paper.get("publication_year")
        if not year:
            continue
        for work in citing:
            citing_year = work.get("publication_year")
            if not citing_year:
                continue
            total += 1
            if int(citing_year) <= int(year) + 1:
                early += 1
    if total < 20:
        return None
    return round(early / total, 4)


def early_citation_cluster_flag(share: float | None, sample_size: int) -> AuditFlag | None:
    if share is None or sample_size < 20 or share < 0.45:
        return None
    return AuditFlag(
        severity="MEDIUM" if share >= 0.60 else "LOW",
        flag_code="EARLY_CITATION_CLUSTER",
        evidence=(
            f"{share:.0%} of sampled citations arrived in the publication year or the following year "
            f"(n={sample_size}). Rapid citation can be normal for high-visibility work and should be read with the citing-author mix."
        ),
    )


GENERIC_ORG_TOKENS = {
    "university",
    "college",
    "institute",
    "institution",
    "school",
    "the",
    "of",
    "and",
    "for",
    "department",
    "center",
    "centre",
    "laboratory",
    "lab",
    "research",
}


def _org_tokens(name: str | None) -> set[str]:
    return {token for token in normalize_title(name).split() if token not in GENERIC_ORG_TOKENS and len(token) > 2}


def orcid_affiliation_flags(
    author: dict[str, Any],
    works: list[dict[str, Any]],
    orcid_profile: dict[str, Any] | None,
) -> list[AuditFlag]:
    if not orcid_profile:
        return []
    orcid_orgs = [
        item.get("organization")
        for item in (orcid_profile.get("affiliations") or [])
        if item.get("kind") in {"employment", "education"} and item.get("organization")
    ]
    openalex_orgs = [
        item.get("display_name")
        for item in (author.get("last_known_institutions") or [])
        if item.get("display_name")
    ]
    if not openalex_orgs:
        target = short_openalex_id(author.get("id"))
        for work in works[:25]:
            for authorship in work.get("authorships") or []:
                author_id = short_openalex_id((authorship.get("author") or {}).get("id"))
                if not target or author_id != target:
                    continue
                for institution in authorship.get("institutions") or []:
                    if institution.get("display_name"):
                        openalex_orgs.append(institution["display_name"])
    orcid_tokens = set().union(*(_org_tokens(name) for name in orcid_orgs)) if orcid_orgs else set()
    openalex_tokens = set().union(*(_org_tokens(name) for name in openalex_orgs)) if openalex_orgs else set()
    if not orcid_tokens or not openalex_tokens or orcid_tokens & openalex_tokens:
        return []
    listed = "; ".join(openalex_orgs[:3])
    return [
        AuditFlag(
            severity="MEDIUM",
            flag_code="ORCID_AFFILIATION_MISMATCH",
            evidence=(
                f"OpenAlex affiliation '{listed}' does not overlap ORCID employment or education "
                f"organizations such as '{orcid_orgs[0]}'. Confirm the author identity before relying on the profile."
            ),
        )
    ]


def orcid_identity_flags(
    openalex_name: str,
    openalex_works: int,
    orcid_profile: dict[str, Any] | None,
) -> list[AuditFlag]:
    if not orcid_profile:
        return []
    flags: list[AuditFlag] = []
    orcid_name = orcid_profile.get("display_name")
    if orcid_name and title_overlap(openalex_name, orcid_name) < 0.34:
        flags.append(
            AuditFlag(
                severity="HIGH",
                flag_code="ORCID_NAME_MISMATCH",
                evidence=f"OpenAlex name '{openalex_name}' does not match ORCID name '{orcid_name}'.",
            )
        )
    orcid_works = int(orcid_profile.get("works_count") or 0)
    if orcid_works >= 12 and openalex_works > 0 and openalex_works < orcid_works * 0.45:
        flags.append(
            AuditFlag(
                severity="MEDIUM",
                flag_code="ORCID_OPENALEX_WORKS_GAP",
                evidence=(
                    f"ORCID lists {orcid_works} work groups while OpenAlex lists {openalex_works}. "
                    "The OpenAlex profile may be incomplete or split across identities."
                ),
            )
        )
    return flags

