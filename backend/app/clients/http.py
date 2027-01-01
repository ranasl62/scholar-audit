from __future__ import annotations

import asyncio
import logging
from typing import Any

import httpx

from app.config import settings

logger = logging.getLogger(__name__)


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
        for attempt in range(retries):
            try:
                response = await self._client.request(method, url, params=params, json=json)
                if response.status_code == 429 or response.status_code >= 500:
                    retry_after = response.headers.get("Retry-After")
                    wait = float(retry_after) if retry_after and retry_after.isdigit() else delay
                    logger.warning("HTTP %s from %s; retry in %.1fs", response.status_code, url, wait)
                    await asyncio.sleep(wait)
                    delay = min(delay * 2, 16)
                    continue
                return response
            except httpx.HTTPError as exc:
                last_error = exc
                await asyncio.sleep(delay)
                delay = min(delay * 2, 16)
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
