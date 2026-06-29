"""asyncio-compatible rate limiter.

Mirrors :class:`tacoscore.rate_limiter.RateLimiter` but uses ``asyncio.Lock``
and ``asyncio.sleep`` so it doesn't block the event loop.

Note:
    Sharing one limiter across many concurrent coroutines still serializes
    their requests one-per-interval — the limiter holds its lock during the
    sleep. Async doesn't make rate-limited scraping faster; it just lets
    other coroutines do work *during* the wait.
"""

from __future__ import annotations

import asyncio
import random
import time


class AsyncRateLimiter:
    """Async rate limiter with optional jitter.

    Args:
        min_interval: Minimum seconds between calls.
        jitter: Random uniform noise added to each interval (\u00b1 jitter / 2).

    Example:
        >>> limiter = AsyncRateLimiter(min_interval=1.5, jitter=0.5)
        >>> await limiter.wait()  # Returns 0 on first call
        >>> await limiter.wait()  # Sleeps 1.0-2.0 seconds
    """

    def __init__(self, min_interval: float = 1.5, jitter: float = 0.5) -> None:
        if min_interval < 0:
            raise ValueError("min_interval must be non-negative")
        if jitter < 0:
            raise ValueError("jitter must be non-negative")
        self.min_interval = min_interval
        self.jitter = jitter
        self._lock = asyncio.Lock()
        self._last_call: float = 0.0

    async def wait(self) -> float:
        """Block until the next call is allowed.

        Returns:
            Seconds actually slept (zero for the first call).
        """
        async with self._lock:
            now = time.monotonic()
            elapsed = now - self._last_call
            target = self.min_interval + random.uniform(
                -self.jitter / 2, self.jitter / 2
            )
            sleep_for = max(0.0, target - elapsed)
            if sleep_for > 0:
                await asyncio.sleep(sleep_for)
            self._last_call = time.monotonic()
            return sleep_for

    async def reset(self) -> None:
        """Reset the limiter so the next call returns immediately."""
        async with self._lock:
            self._last_call = 0.0
