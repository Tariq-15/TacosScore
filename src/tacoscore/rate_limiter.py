"""Thread-safe rate limiter for outbound HTTP requests.

The limiter enforces a minimum interval between calls with optional jitter so
patterns look less mechanical to anti-bot systems.
"""

from __future__ import annotations

import random
import threading
import time


class RateLimiter:
    """Block until enough time has passed since the previous call.

    Args:
        min_interval: Minimum seconds between calls.
        jitter: Random uniform noise added to each interval (± jitter / 2).
            Set to ``0`` to disable.

    Example:
        >>> limiter = RateLimiter(min_interval=1.5, jitter=0.5)
        >>> limiter.wait()  # Returns immediately on first call
        >>> limiter.wait()  # Sleeps 1.0-2.0 seconds
    """

    def __init__(self, min_interval: float = 1.5, jitter: float = 0.5) -> None:
        if min_interval < 0:
            raise ValueError("min_interval must be non-negative")
        if jitter < 0:
            raise ValueError("jitter must be non-negative")
        self.min_interval = min_interval
        self.jitter = jitter
        self._lock = threading.Lock()
        self._last_call: float = 0.0

    def wait(self) -> float:
        """Block until the next call is allowed.

        Returns:
            The number of seconds actually slept (zero for the first call).
        """
        with self._lock:
            now = time.monotonic()
            elapsed = now - self._last_call
            target = self.min_interval + random.uniform(-self.jitter / 2, self.jitter / 2)
            sleep_for = max(0.0, target - elapsed)
            if sleep_for > 0:
                time.sleep(sleep_for)
            self._last_call = time.monotonic()
            return sleep_for

    def reset(self) -> None:
        """Reset the limiter so the next call returns immediately."""
        with self._lock:
            self._last_call = 0.0
