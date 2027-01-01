from __future__ import annotations

import html
import re
from typing import Any
from urllib.parse import parse_qs, urlparse

ORCID_RE = re.compile(r"\b(\d{4}-\d{4}-\d{4}-\d{3}[\dXx])\b")
OPENALEX_ID_RE = re.compile(r"^[AWIS]\d+$", re.I)
DOI_RE = re.compile(r"10\.\d{4,9}/[-._;()/:A-Z0-9]+", re.I)
ISSN_RE = re.compile(r"\b(\d{4}-?\d{3}[\dXx])\b")


def normalize_issn(value: str | None) -> str | None:
    if not value:
        return None
    digits = re.sub(r"[^0-9Xx]", "", str(value)).upper()
    if len(digits) != 8:
        return None
    return digits


def issn_variants(value: str | None) -> list[str]:
    normalized = normalize_issn(value)
    if not normalized:
        return []
    return [normalized, f"{normalized[:4]}-{normalized[4:]}"]


def normalize_doi(value: str | None) -> str | None:
    if not value:
        return None
    text = str(value).strip()
    text = re.sub(r"^https?://(dx\.)?doi\.org/", "", text, flags=re.I)
    match = DOI_RE.search(text)
    if not match:
        return None
    return match.group(0).rstrip(".").lower()


def orcid_checksum_valid(orcid: str) -> bool:
    compact = orcid.replace("-", "").upper()
    if len(compact) != 16 or not compact[:15].isdigit():
        return False
    total = 0
    for digit in compact[:15]:
        total = (total + int(digit)) * 2
    remainder = total % 11
    result = (12 - remainder) % 11
    expected = "X" if result == 10 else str(result)
    return compact[15] == expected


def normalize_orcid(value: str | None) -> str | None:
    if not value:
        return None
    match = ORCID_RE.search(str(value))
    if not match:
        return None
    orcid = match.group(1).upper()
    if not orcid_checksum_valid(orcid):
        return None
    return orcid


def decode_markup(value: str | None) -> str | None:
    if value is None:
        return None
    text = str(value)
    for _ in range(3):
        decoded = html.unescape(text)
        if decoded == text:
            break
        text = decoded
    return text


def decode_tree(value: Any) -> Any:
    if isinstance(value, str):
        return decode_markup(value)
    if isinstance(value, list):
        return [decode_tree(item) for item in value]
    if isinstance(value, dict):
        return {key: decode_tree(item) for key, item in value.items()}
    return value


def short_openalex_id(value: str | None) -> str | None:
    if not value:
        return None
    text = str(value).strip()
    if not text:
        return None
    candidate = text.rstrip("/").split("/")[-1]
    if OPENALEX_ID_RE.fullmatch(candidate):
        return candidate.upper()
    if OPENALEX_ID_RE.fullmatch(text):
        return text.upper()
    return None


def work_key(work: dict | None) -> str:
    if not work:
        return ""
    return short_openalex_id(work.get("id")) or normalize_doi(work.get("doi")) or str(work.get("id") or "")


def extract_domain(url: str | None) -> str | None:
    if not url:
        return None
    parsed = urlparse(url if "://" in url else f"https://{url}")
    host = (parsed.hostname or "").lower().strip(".")
    if host.startswith("www."):
        host = host[4:]
    return host or None


def root_domain(host: str | None) -> str | None:
    if not host:
        return None
    parts = host.split(".")
    if len(parts) >= 2:
        return ".".join(parts[-2:])
    return host


def parse_scholar_input(raw: str) -> dict[str, str | None]:
    text = (raw or "").strip()
    result: dict[str, str | None] = {
        "kind": "name",
        "query": text,
        "orcid": None,
        "scholar_user_id": None,
        "openalex_id": None,
    }
    if not text:
        return result

    orcid = normalize_orcid(text)
    if orcid and (text.replace("https://orcid.org/", "").replace("http://orcid.org/", "") == orcid or ORCID_RE.fullmatch(text)):
        result.update({"kind": "orcid", "orcid": orcid, "query": orcid})
        return result

    openalex_id = short_openalex_id(text) if text.upper().startswith("A") or "openalex.org" in text.lower() else None
    if openalex_id and openalex_id.startswith("A"):
        result.update({"kind": "openalex", "openalex_id": openalex_id, "query": openalex_id})
        return result

    parsed = urlparse(text)
    host = (parsed.hostname or "").lower()
    if "scholar.google." in host:
        params = parse_qs(parsed.query)
        user_id = (params.get("user") or [None])[0]
        query = (params.get("q") or [None])[0]
        result.update(
            {
                "kind": "scholar_url",
                "scholar_user_id": user_id,
                "query": query or "",
            }
        )
        return result

    if orcid:
        result.update({"kind": "orcid", "orcid": orcid, "query": orcid})
    return result
