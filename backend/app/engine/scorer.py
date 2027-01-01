from __future__ import annotations

from app.engine.venue_verifier import venue_weight
from app.models import AuditFlag, Grade, ScoreBreakdown, WorkAudit

GRADE_BANDS: list[tuple[float, Grade]] = [
    (85, "A"),
    (70, "B"),
    (55, "C"),
    (40, "D"),
]


def clamp(value: float, low: float = 0.0, high: float = 100.0) -> float:
    return max(low, min(high, value))


def quality_score(
    works: list[WorkAudit],
    mean_fwci: float | None,
    influential_ratio: float | None,
    doi_coverage: float,
    year_span_coverage: float,
) -> tuple[int, ScoreBreakdown]:
    fwci = 0.0 if mean_fwci is None else max(mean_fwci, 0.0)
    fwci_points = min(fwci / 3.0, 1.0) * 35.0

    if works:
        venue_avg = sum(venue_weight(work.venue_tier, work.quartile) for work in works) / len(works)
    else:
        venue_avg = 0.0
    venue_points = venue_avg * 35.0

    # Semantic Scholar influential ratios are typically far below 1.0.
    # 10% influential citations maps to the full 20 points.
    ratio = 0.0 if influential_ratio is None else max(influential_ratio, 0.0)
    influential_points = min(ratio / 0.10, 1.0) * 20.0

    productivity_points = (clamp(doi_coverage, 0, 1) * 5.0) + (clamp(year_span_coverage, 0, 1) * 5.0)
    raw_total = fwci_points + venue_points + influential_points + productivity_points
    if influential_ratio is None:
        # Keep the 0-100 scale usable when Semantic Scholar is rate-limited.
        raw_total = (fwci_points + venue_points + productivity_points) * (100.0 / 80.0)
        influential_points = 0.0
    total = int(round(clamp(raw_total)))
    breakdown = ScoreBreakdown(
        fwci_points=round(fwci_points, 2),
        venue_points=round(venue_points, 2),
        influential_points=round(influential_points, 2),
        productivity_points=round(productivity_points, 2),
        mean_fwci=None if mean_fwci is None else round(mean_fwci, 3),
        influential_ratio=None if influential_ratio is None else round(influential_ratio, 4),
        doi_coverage=round(doi_coverage, 4),
    )
    return total, breakdown


def risk_score(flags: list[AuditFlag]) -> int:
    weights = {"HIGH": 25, "MEDIUM": 12, "LOW": 5}
    total = sum(weights.get(flag.severity, 0) for flag in flags)
    return int(clamp(total, 0, 100))


def effective_score(quality: int, risk: int) -> float:
    return quality - (risk * 0.6)


def grade_from_scores(quality: int, risk: int) -> tuple[Grade, float]:
    score = effective_score(quality, risk)
    if score >= 85:
        return "A", score
    for threshold, grade in GRADE_BANDS[1:]:
        if score >= threshold:
            return grade, score
    return "F", score


def sustained_productivity(works: list[WorkAudit]) -> float:
    years = sorted({work.publication_year for work in works if work.publication_year})
    if not years:
        return 0.0
    span = years[-1] - years[0] + 1
    if span <= 0:
        return 0.0
    return min(len(years) / span, 1.0)


def doi_coverage_ratio(works: list[WorkAudit], confirmed_dois: set[str] | None = None) -> float:
    if not works:
        return 0.0
    if confirmed_dois is None:
        hits = sum(1 for work in works if work.doi)
    else:
        hits = sum(1 for work in works if work.doi and work.doi in confirmed_dois)
        # Unsampled works still count OpenAlex DOI presence at half weight if not Crossref-checked.
        unchecked = sum(1 for work in works if work.doi and work.doi not in confirmed_dois)
        hits += 0.5 * unchecked
    return hits / len(works)


def mean_fwci(works: list[WorkAudit]) -> float | None:
    values = [min(float(work.fwci), 10.0) for work in works if work.fwci is not None]
    if not values:
        return None
    return sum(values) / len(values)


def influential_ratio(works: list[WorkAudit]) -> float | None:
    influential = 0
    citations = 0
    observed = False
    for work in works:
        if work.semantic_citation_count is None:
            continue
        observed = True
        citations += max(work.semantic_citation_count, 0)
        influential += max(work.influential_citation_count or 0, 0)
    if not observed or citations == 0:
        return None if not observed else 0.0
    return influential / citations
