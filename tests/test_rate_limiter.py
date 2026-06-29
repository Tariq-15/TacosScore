"""Tests for the rate limiter."""

from __future__ import annotations

import time

import pytest

from tacoscore.rate_limiter import RateLimiter


def test_first_call_returns_immediately() -> None:
    limiter = RateLimiter(min_interval=1.0, jitter=0.0)
    start = time.monotonic()
    slept = limiter.wait()
    assert slept == 0.0
    assert time.monotonic() - start < 0.1


def test_second_call_blocks_for_min_interval() -> None:
    limiter = RateLimiter(min_interval=0.2, jitter=0.0)
    limiter.wait()  # establish baseline
    start = time.monotonic()
    limiter.wait()
    elapsed = time.monotonic() - start
    assert elapsed >= 0.18  # allow tiny slop for scheduler


def test_reset_clears_timestamp() -> None:
    limiter = RateLimiter(min_interval=0.5, jitter=0.0)
    limiter.wait()
    limiter.reset()
    start = time.monotonic()
    slept = limiter.wait()
    assert slept == 0.0
    assert time.monotonic() - start < 0.1


def test_negative_min_interval_rejected() -> None:
    with pytest.raises(ValueError):
        RateLimiter(min_interval=-1.0)


def test_negative_jitter_rejected() -> None:
    with pytest.raises(ValueError):
        RateLimiter(min_interval=1.0, jitter=-0.5)
