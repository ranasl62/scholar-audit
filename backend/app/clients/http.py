from __future__ import annotations

import asyncio
import logging
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from typing import Any

import httpx

from app.config import settings

logger = logging.getLogger(__name__)

MAX_RETRY_WAIT_SECONDS = 16.0


class UpstreamRateLimitError(RuntimeError):
    def __init__(self, url: str, retry_after: float | None = None) -> None:
        self.url = url
        self.retry_after = retry_after
        wait_hint = ""
        if retry_after and retry_after >= 60:
            minutes = max(1, round(retry_after / 60))
            wait_hint = f" Retry in about {minutes} minute{'s' if minutes != 1 else ''}."
        super().__init__(
            "A public metadata source is temporarily rate-limited."
            f"{wait_hint} Try the audit again shortly."
        )


def parse_retry_after(value: str | None, now: datetime | None = None) -> float | None:
    if not value:
        return None
    text = value.strip()
    if not text:
        return None
    try:
        return max(0.0, float(text))
    except ValueError:
        pass
    try:
        parsed = parsedate_to_datetime(text)
    except (TypeError, ValueError, IndexError):
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    current = now or datetime.now(timezone.utc)
    return max(0.0, (parsed - current).total_seconds())


def retry_wait_seconds(retry_after: float | None, fallback: float) -> float:
    wait = fallback if retry_after is None else retry_after
    return min(max(wait, 0.0), MAX_RETRY_WAIT_SECONDS)


def should_fail_fast(status_code: int, retry_after: float | None) -> bool:
    return status_code == 429 and retry_after is not None and retry_after > MAX_RETRY_WAIT_SECONDS


class RateLimitedClient:
    def __init__(self, extra_headers: dict[str, str] | None = None) -> None:
        headers = {
            "User-Agent": settings.user_agent,
            "Accept": "application/json",
        }
        if extra_headers:
            headers.update(extra_headers)
        self._client = httpx.AsyncClient(
            timeout=settings.request_timeout_seconds,
            headers=headers,
            follow_redirects=True,
        )

    async def aclose(self) -> None:
        await self._client.aclose()

    async def request(
        self,
        method: str,
        url: str,
        *,
        params: dict[str, Any] | None = None,
        json: Any = None,
        retries: int = 5,
    ) -> httpx.Response:
        delay = 0.6
        last_error: Exception | None = None
        last_status: int | None = None
        last_retry_after: float | None = None
        for attempt in range(retries):
            try:
                response = await self._client.request(method, url, params=params, json=json)
                if response.status_code == 429 or response.status_code >= 500:
                    last_status = response.status_code
                    last_retry_after = parse_retry_after(response.headers.get("Retry-After"))
                    if should_fail_fast(response.status_code, last_retry_after):
                        logger.warning(
                            "HTTP %s from %s; Retry-After %.1fs exceeds cap, failing fast",
                            response.status_code,
                            url,
                            last_retry_after or 0.0,
                        )
                        raise UpstreamRateLimitError(url, last_retry_after)
                    if attempt == retries - 1:
                        break
                    wait = retry_wait_seconds(last_retry_after, delay)
                    logger.warning("HTTP %s from %s; retry in %.1fs", response.status_code, url, wait)
                    await asyncio.sleep(wait)
                    delay = min(delay * 2, MAX_RETRY_WAIT_SECONDS)
                    continue
                return response
            except UpstreamRateLimitError:
                raise
            except httpx.HTTPError as exc:
                last_error = exc
                if attempt == retries - 1:
                    break
                await asyncio.sleep(retry_wait_seconds(None, delay))
                delay = min(delay * 2, MAX_RETRY_WAIT_SECONDS)
        if last_status == 429:
            raise UpstreamRateLimitError(url, last_retry_after)
        if last_error:
            raise last_error
        raise RuntimeError(f"Request failed after retries: {method} {url}")

    async def get_json(self, url: str, params: dict[str, Any] | None = None) -> Any:
        response = await self.request("GET", url, params=params)
        if response.status_code == 404:
            return None
        response.raise_for_status()
        return response.json()

    async def post_json(self, url: str, payload: Any, params: dict[str, Any] | None = None) -> Any:
        response = await self.request("POST", url, params=params, json=payload)
        response.raise_for_status()
        return response.json()
