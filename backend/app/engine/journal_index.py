from __future__ import annotations

import csv
import re
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlparse

from app.engine.identifiers import extract_domain, normalize_issn


@dataclass
class JournalRecord:
    issn: str
    issn_secondary: str | None
    title: str
    sjr_score: float | None
    quartile: str | None
    h_index: int | None
    in_scimago: bool
    in_doaj: bool
    coverage_end_year: int | None
    official_domain: str | None


def parse_decimal(value: str | None) -> float | None:
    if value is None:
        return None
    text = str(value).strip().replace(",", ".")
    if not text or text in {"-", "—"}:
        return None
    try:
        return float(text)
    except ValueError:
        return None


def parse_int(value: str | None) -> int | None:
    number = parse_decimal(value)
    if number is None:
        return None
    return int(number)


def coverage_end_year(coverage: str | None, current_year: int) -> int | None:
    years = [int(year) for year in re.findall(r"\d{4}", coverage or "")]
    if not years:
        return None
    end = max(years)
    if end >= current_year - 1:
        return None
    return end


def split_issns(raw: str | None) -> list[str]:
    if not raw:
        return []
    parts = re.split(r"[,\s;/]+", raw)
    result: list[str] = []
    for part in parts:
        normalized = normalize_issn(part)
        if normalized and normalized not in result:
            result.append(normalized)
    return result


def official_domain_from_url(url: str | None) -> str | None:
    return extract_domain(url)


def load_scimago(path: str | Path, current_year: int) -> dict[str, JournalRecord]:
    file_path = Path(path)
    index: dict[str, JournalRecord] = {}
    if not file_path.exists():
        return index
    with file_path.open(newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle, delimiter=";")
        for row in reader:
            issns = split_issns(row.get("Issn") or row.get("ISSN"))
            if not issns:
                continue
            quartile = (row.get("SJR Best Quartile") or row.get("SJR Quartile") or "").strip() or None
            if quartile == "-":
                quartile = None
            record = JournalRecord(
                issn=issns[0],
                issn_secondary=issns[1] if len(issns) > 1 else None,
                title=(row.get("Title") or "").strip() or issns[0],
                sjr_score=parse_decimal(row.get("SJR")),
                quartile=quartile,
                h_index=parse_int(row.get("H index")),
                in_scimago=True,
                in_doaj=False,
                coverage_end_year=coverage_end_year(row.get("Coverage"), current_year),
                official_domain=None,
            )
            for issn in issns:
                index[issn] = record
    return index


def load_doaj(path: str | Path) -> list[dict[str, str]]:
    file_path = Path(path)
    if not file_path.exists():
        return []
    with file_path.open(newline="", encoding="utf-8-sig") as handle:
        return list(csv.DictReader(handle))


def merge_doaj(index: dict[str, JournalRecord], rows: list[dict[str, str]]) -> dict[str, JournalRecord]:
    for row in rows:
        issns = split_issns(row.get("Journal ISSN (print version)")) + split_issns(
            row.get("Journal EISSN (online version)")
        )
        unique: list[str] = []
        for issn in issns:
            if issn not in unique:
                unique.append(issn)
        if not unique:
            continue
        domain = official_domain_from_url(row.get("Journal URL"))
        title = (row.get("Journal title") or unique[0]).strip()
        existing = next((index[issn] for issn in unique if issn in index), None)
        if existing:
            existing.in_doaj = True
            if domain and not existing.official_domain:
                existing.official_domain = domain
            for issn in unique:
                index[issn] = existing
            continue
        record = JournalRecord(
            issn=unique[0],
            issn_secondary=unique[1] if len(unique) > 1 else None,
            title=title,
            sjr_score=None,
            quartile=None,
            h_index=None,
            in_scimago=False,
            in_doaj=True,
            coverage_end_year=None,
            official_domain=domain,
        )
        for issn in unique:
            index[issn] = record
    return index


def load_journal_index(scimago_csv: str, doaj_csv: str, current_year: int) -> dict[str, JournalRecord]:
    index = load_scimago(scimago_csv, current_year)
    return merge_doaj(index, load_doaj(doaj_csv))


def registrable_hint(url: str | None) -> str | None:
    host = extract_domain(url)
    if not host:
        return None
    parsed = urlparse(f"https://{host}")
    return parsed.hostname
