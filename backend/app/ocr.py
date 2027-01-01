from __future__ import annotations

import io
import re
from typing import Any

from PIL import Image, ImageFilter, ImageOps

from app.engine.identifiers import DOI_RE, ORCID_RE, normalize_orcid, parse_scholar_input

try:
    import pytesseract
except ImportError:  # pragma: no cover
    pytesseract = None


SKIP_LINE = re.compile(
    r"^(cited by|citations|h-index|i10-index|articles|follow|scholar|google|all|since|"
    r"public access|view all|sort by|title|year)$",
    re.I,
)


def ocr_image_bytes(payload: bytes) -> str:
    if pytesseract is None:
        raise RuntimeError("OCR engine is not installed")
    image = Image.open(io.BytesIO(payload))
    image = ImageOps.exif_transpose(image)
    image = image.convert("L")
    width, height = image.size
    scale = 2 if max(width, height) < 1800 else 1
    if scale > 1:
        image = image.resize((width * scale, height * scale), Image.Resampling.LANCZOS)
    image = ImageOps.autocontrast(image)
    image = image.filter(ImageFilter.SHARPEN)
    config = "--psm 6"
    return pytesseract.image_to_string(image, config=config) or ""


def extract_scholar_clues(text: str) -> dict[str, Any]:
    lines = [re.sub(r"\s+", " ", line).strip() for line in text.splitlines()]
    lines = [line for line in lines if line]
    orcid = normalize_orcid(text)
    titles: list[str] = []
    name = None
    for line in lines:
        cleaned = re.sub(r"[^A-Za-z .'-]", "", line).strip()
        if SKIP_LINE.match(line) or SKIP_LINE.match(cleaned):
            continue
        if ORCID_RE.search(line) or DOI_RE.search(line):
            continue
        words = cleaned.split()
        if name is None and 2 <= len(words) <= 6 and cleaned[:1].isupper():
            if 5 <= len(cleaned) <= 60:
                name = cleaned
                continue
        if 12 <= len(line) <= 180 and not line.lower().startswith("http"):
            titles.append(line)
        if len(titles) >= 8:
            break
    parsed = parse_scholar_input(text)
    return {
        "extracted_name": name,
        "extracted_orcid": orcid or parsed.get("orcid"),
        "extracted_titles": titles[:8],
        "raw_text": text[:4000],
    }
