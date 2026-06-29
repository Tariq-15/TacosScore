"""Exception hierarchy.

Catch :class:`SofascoreError` to handle anything raised by this library.
"""

from __future__ import annotations


class SofascoreError(Exception):
    """Base class for all errors raised by TacosScore."""


class APIError(SofascoreError):
    """HTTP-level error from the Sofascore API."""

    def __init__(self, status_code: int, message: str, url: str | None = None) -> None:
        self.status_code = status_code
        self.url = url
        super().__init__(f"API error {status_code} at {url or 'unknown'}: {message}")


class RateLimitError(APIError):
    """Raised when Sofascore returns a 429 and retries are exhausted."""


class NotFoundError(APIError):
    """Raised when an event or player ID returns a 404."""


class ParseError(SofascoreError):
    """Raised when API JSON cannot be parsed into a typed model.

    The original payload is attached to ``payload`` for debugging.
    """

    def __init__(self, message: str, payload: object | None = None) -> None:
        self.payload = payload
        super().__init__(message)
