"""HTTP transport with retry, backoff, and consistent error mapping.

Internal module — most users should interact via :class:`SofascoreClient`.

Sofascore sits behind Akamai bot protection and blocks plain ``httpx`` /
``requests`` clients (HTTP 403). The default backend uses ``curl_cffi`` to
impersonate Chrome TLS and HTTP/2 fingerprints. Set env
``TACOSCORE_HTTP_BACKEND=httpx`` to force the legacy backend (used in tests).
"""

from __future__ import annotations

import os
import time
from collections.abc import Mapping
from typing import Any, Protocol

import httpx
from curl_cffi import requests as curl_requests
from curl_cffi.requests import AsyncSession as CurlAsyncSession

from tacoscore.async_rate_limiter import AsyncRateLimiter
from tacoscore.exceptions import APIError, NotFoundError, ParseError, RateLimitError
from tacoscore.rate_limiter import RateLimiter

DEFAULT_USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)
BROWSER_IMPERSONATE = "chrome"
HTTP_BACKEND_ENV = "TACOSCORE_HTTP_BACKEND"


class _HttpResponse(Protocol):
    status_code: int
    text: str

    def json(self) -> Any: ...


def _resolve_backend(http_backend: str | None) -> str:
    return http_backend or os.environ.get(HTTP_BACKEND_ENV, "curl_cffi")


def _browser_headers(
    user_agent: str | None,
    extra_headers: Mapping[str, str] | None,
) -> dict[str, str]:
    headers = {
        "Accept": "application/json, text/plain, */*",
        "Accept-Language": "en-US,en;q=0.9",
        "Referer": "https://www.sofascore.com/",
        "Origin": "https://www.sofascore.com",
        "User-Agent": user_agent or DEFAULT_USER_AGENT,
    }
    if extra_headers:
        headers.update(extra_headers)
    return headers


def _decode_response(url: str, response: _HttpResponse) -> dict[str, Any]:
    if response.status_code == 404:
        raise NotFoundError(404, "Not found", url=url)

    if response.status_code != 200:
        raise APIError(response.status_code, response.text[:200], url=url)

    try:
        data = response.json()
    except ValueError as exc:
        raise ParseError(f"Invalid JSON from {url}", payload=response.text[:500]) from exc
    if not isinstance(data, dict):
        raise ParseError(f"Expected JSON object from {url}", payload=data)
    return data


class HttpTransport:
    """Synchronous HTTP transport tailored for Sofascore's API.

    Responsibilities:

    - Rate-limit outbound requests via :class:`RateLimiter`.
    - Decode JSON responses, raising :class:`ParseError` on malformed bodies.
    - Map HTTP status codes to typed exceptions.
    - Retry 429 responses with exponential backoff up to ``max_retries``.
    """

    def __init__(
        self,
        base_url: str,
        rate_limiter: RateLimiter,
        timeout: float = 30.0,
        max_retries: int = 3,
        backoff_base: float = 30.0,
        user_agent: str | None = None,
        extra_headers: Mapping[str, str] | None = None,
        http_backend: str | None = None,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.rate_limiter = rate_limiter
        self.max_retries = max_retries
        self.backoff_base = backoff_base
        self._timeout = timeout
        self._backend = _resolve_backend(http_backend)
        headers = _browser_headers(user_agent, extra_headers)

        if self._backend == "httpx":
            self._httpx_client: httpx.Client | None = httpx.Client(
                headers=headers,
                timeout=timeout,
                follow_redirects=True,
            )
            self._curl_session = None
        elif self._backend == "curl_cffi":
            self._httpx_client = None
            self._curl_session = curl_requests.Session(impersonate=BROWSER_IMPERSONATE)
            self._curl_session.headers.update(headers)
        else:
            raise ValueError(
                f"Unknown http_backend {self._backend!r}; use 'curl_cffi' or 'httpx'"
            )

    def _request(self, url: str) -> _HttpResponse:
        if self._httpx_client is not None:
            try:
                return self._httpx_client.get(url)
            except httpx.HTTPError as exc:
                raise APIError(0, f"Network error: {exc}", url=url) from exc
        assert self._curl_session is not None
        try:
            return self._curl_session.get(url, timeout=self._timeout)
        except curl_requests.RequestsError as exc:
            raise APIError(0, f"Network error: {exc}", url=url) from exc

    def get(self, path: str) -> dict[str, Any]:
        """GET ``base_url + path`` and return decoded JSON.

        Raises:
            NotFoundError: HTTP 404.
            RateLimitError: HTTP 429 after retries exhausted.
            APIError: Other 4xx/5xx responses or network failures.
            ParseError: Response body is not valid JSON.
        """
        url = f"{self.base_url}/{path.lstrip('/')}"
        backoff = self.backoff_base
        attempts = 0

        while True:
            self.rate_limiter.wait()
            response = self._request(url)

            if response.status_code == 429:
                if attempts >= self.max_retries:
                    raise RateLimitError(429, "Rate limited (retries exhausted)", url=url)
                time.sleep(backoff)
                backoff *= 2
                attempts += 1
                continue

            return _decode_response(url, response)

    def close(self) -> None:
        """Close the underlying connection pool."""
        if self._httpx_client is not None:
            self._httpx_client.close()
        elif self._curl_session is not None:
            self._curl_session.close()

    def __enter__(self) -> HttpTransport:
        return self

    def __exit__(self, *args: object) -> None:
        self.close()


class AsyncHttpTransport:
    """Async HTTP transport for Sofascore's API."""

    def __init__(
        self,
        base_url: str,
        rate_limiter: AsyncRateLimiter,
        timeout: float = 30.0,
        max_retries: int = 3,
        backoff_base: float = 30.0,
        user_agent: str | None = None,
        extra_headers: Mapping[str, str] | None = None,
        http_backend: str | None = None,
    ) -> None:
        import asyncio

        self.base_url = base_url.rstrip("/")
        self.rate_limiter = rate_limiter
        self.max_retries = max_retries
        self.backoff_base = backoff_base
        self._timeout = timeout
        self._backend = _resolve_backend(http_backend)
        headers = _browser_headers(user_agent, extra_headers)
        self._asyncio = asyncio

        if self._backend == "httpx":
            self._httpx_client: httpx.AsyncClient | None = httpx.AsyncClient(
                headers=headers,
                timeout=timeout,
                follow_redirects=True,
            )
            self._curl_session = None
        elif self._backend == "curl_cffi":
            self._httpx_client = None
            self._curl_session = CurlAsyncSession(
                impersonate=BROWSER_IMPERSONATE,
                headers=headers,
            )
        else:
            raise ValueError(
                f"Unknown http_backend {self._backend!r}; use 'curl_cffi' or 'httpx'"
            )

    async def _request(self, url: str) -> _HttpResponse:
        if self._httpx_client is not None:
            try:
                return await self._httpx_client.get(url)
            except httpx.HTTPError as exc:
                raise APIError(0, f"Network error: {exc}", url=url) from exc
        assert self._curl_session is not None
        try:
            return await self._curl_session.get(url, timeout=self._timeout)
        except curl_requests.RequestsError as exc:
            raise APIError(0, f"Network error: {exc}", url=url) from exc

    async def get(self, path: str) -> dict[str, Any]:
        """GET ``base_url + path`` and return decoded JSON."""
        url = f"{self.base_url}/{path.lstrip('/')}"
        backoff = self.backoff_base
        attempts = 0

        while True:
            await self.rate_limiter.wait()
            response = await self._request(url)

            if response.status_code == 429:
                if attempts >= self.max_retries:
                    raise RateLimitError(429, "Rate limited (retries exhausted)", url=url)
                await self._asyncio.sleep(backoff)
                backoff *= 2
                attempts += 1
                continue

            return _decode_response(url, response)

    async def close(self) -> None:
        """Close the underlying connection pool."""
        if self._httpx_client is not None:
            await self._httpx_client.aclose()
        elif self._curl_session is not None:
            await self._curl_session.close()

    async def __aenter__(self) -> AsyncHttpTransport:
        return self

    async def __aexit__(self, *args: object) -> None:
        await self.close()
