from fastapi import APIRouter, File, Form, HTTPException, Query, UploadFile

from app.clients.http import UpstreamRateLimitError
from app.database import db
from app.engine.identifiers import short_openalex_id
from app.engine.pipeline import resolve_search, run_audit
from app.models import AuditReport, SearchResponse
from app.ocr import extract_scholar_clues, ocr_image_bytes

router = APIRouter(prefix="/api", tags=["audit"])


@router.get("/search", response_model=SearchResponse)
async def search(
    q: str = Query(..., min_length=1, max_length=500),
    name: str | None = Query(default=None, max_length=200),
) -> SearchResponse:
    try:
        return await resolve_search(q, fallback_name=name)
    except UpstreamRateLimitError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Author search failed: {exc}") from exc


@router.post("/resolve-screenshot", response_model=SearchResponse)
async def resolve_screenshot(
    file: UploadFile = File(...),
    name: str | None = Form(default=None),
) -> SearchResponse:
    if file.content_type and not file.content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="Upload a PNG or JPEG screenshot")
    payload = await file.read()
    if not payload:
        raise HTTPException(status_code=400, detail="Empty upload")
    if len(payload) > 8_000_000:
        raise HTTPException(status_code=400, detail="Screenshot must be 8 MB or smaller")
    try:
        text = ocr_image_bytes(payload)
    except Exception as exc:
        raise HTTPException(status_code=422, detail=f"Could not read screenshot text: {exc}") from exc
    clues = extract_scholar_clues(text)
    query = name or clues.get("extracted_orcid") or clues.get("extracted_name")
    if not query:
        return SearchResponse(
            query="",
            kind="screenshot",
            needs_name=True,
            extracted_titles=clues.get("extracted_titles") or [],
            message="Could not read a researcher name from the screenshot. Type the name as shown on the profile.",
        )
    result = await resolve_search(str(query), fallback_name=name or clues.get("extracted_name"))
    if not result.candidates and (name or clues.get("extracted_name")):
        result = await resolve_search(str(name or clues.get("extracted_name")))
    result.kind = "screenshot"
    result.extracted_name = clues.get("extracted_name")
    result.extracted_orcid = clues.get("extracted_orcid")
    result.extracted_titles = clues.get("extracted_titles") or []
    result.message = "Screenshot text was read locally. Confirm the OpenAlex author before running the audit."
    if not result.candidates:
        result.needs_name = True
        result.message = "OCR could not confidently match an author. Type the name as shown on the Scholar profile."
    return result


@router.get("/audit/{openalex_id}", response_model=AuditReport)
async def audit(openalex_id: str, force: bool = False) -> AuditReport:
    try:
        return await run_audit(openalex_id, force=force)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        cached = await _cached_report(openalex_id)
        if cached:
            return cached
        if isinstance(exc, UpstreamRateLimitError):
            raise HTTPException(status_code=503, detail=str(exc)) from exc
        raise HTTPException(status_code=502, detail=f"Audit failed: {exc}") from exc


async def _cached_report(openalex_id: str) -> AuditReport | None:
    short_id = short_openalex_id(openalex_id)
    if not short_id:
        return None
    cached = await db.get_cached_audit(short_id)
    if not cached or int(cached.get("report_version") or 0) < 4:
        return None
    report = AuditReport.model_validate(cached)
    note = "A fresh rebuild could not reach public metadata sources. Showing the last saved report."
    if note not in report.notes:
        report.notes = [*report.notes, note]
    report.cached = True
    return report
