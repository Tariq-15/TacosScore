"""Tests for the async client."""

from __future__ import annotations

import json
from pathlib import Path

import httpx
import pytest
import respx

from tacoscore import AsyncSofascoreClient, NotFoundError, RateLimitError
from tacoscore.async_rate_limiter import AsyncRateLimiter

FIXTURES = Path(__file__).parent / "fixtures"
BASE = "https://www.sofascore.com/api/v1"


def _load(name: str) -> dict:
    return json.loads((FIXTURES / name).read_text())


@pytest.fixture
async def fast_client() -> AsyncSofascoreClient:
    c = AsyncSofascoreClient(
        rate_limit_seconds=0.0, rate_jitter_seconds=0.0, max_retries=1
    )
    yield c
    await c.close()


# ----- AsyncRateLimiter -----


async def test_async_limiter_first_call_immediate() -> None:
    limiter = AsyncRateLimiter(min_interval=1.0, jitter=0.0)
    slept = await limiter.wait()
    assert slept == 0.0


async def test_async_limiter_blocks_for_interval() -> None:
    import time

    limiter = AsyncRateLimiter(min_interval=0.1, jitter=0.0)
    await limiter.wait()
    start = time.monotonic()
    await limiter.wait()
    assert time.monotonic() - start >= 0.09  # tolerate scheduler slop


async def test_async_limiter_rejects_negative_interval() -> None:
    with pytest.raises(ValueError):
        AsyncRateLimiter(min_interval=-1.0)


# ----- AsyncSofascoreClient endpoints -----


@respx.mock
async def test_async_event_statistics(fast_client: AsyncSofascoreClient) -> None:
    respx.get(f"{BASE}/event/15186861/statistics").mock(
        return_value=httpx.Response(200, json=_load("statistics_minimal.json"))
    )

    stats = await fast_client.event_statistics(15186861)
    assert stats.value("ALL", "ballPossession") is not None
    await fast_client.close()


@respx.mock
async def test_async_lineups(fast_client: AsyncSofascoreClient) -> None:
    respx.get(f"{BASE}/event/15186861/lineups").mock(
        return_value=httpx.Response(200, json=_load("lineups_minimal.json"))
    )

    lineups = await fast_client.event_lineups(15186861)
    assert lineups.home.formation == "4-2-3-1"
    assert lineups.away.formation == "4-3-3"
    await fast_client.close()


@respx.mock
async def test_async_heatmap(fast_client: AsyncSofascoreClient) -> None:
    respx.get(f"{BASE}/event/15186861/player/868812/heatmap").mock(
        return_value=httpx.Response(200, json=_load("heatmap.json"))
    )

    heatmap = await fast_client.player_heatmap(15186861, 868812)
    assert len(heatmap) == 6
    await fast_client.close()


@respx.mock
async def test_async_actions(fast_client: AsyncSofascoreClient) -> None:
    respx.get(f"{BASE}/event/15186861/player/868812/rating-breakdown").mock(
        return_value=httpx.Response(
            200, json=_load("rating_breakdown_minimal.json")
        )
    )

    actions = await fast_client.player_actions(15186861, 868812)
    assert len(actions.passes) == 3
    await fast_client.close()


@respx.mock
async def test_async_shotmap(fast_client: AsyncSofascoreClient) -> None:
    respx.get(f"{BASE}/event/15186861/shotmap/player/868812").mock(
        return_value=httpx.Response(200, json=_load("shotmap_minimal.json"))
    )

    shotmap = await fast_client.player_shotmap(15186861, 868812)
    assert len(shotmap.goals) == 1
    await fast_client.close()


@respx.mock
async def test_async_404_raises_not_found(
    fast_client: AsyncSofascoreClient,
) -> None:
    respx.get(f"{BASE}/event/99/lineups").mock(
        return_value=httpx.Response(404, text="Not found")
    )

    with pytest.raises(NotFoundError):
        await fast_client.event_lineups(99)
    await fast_client.close()


@respx.mock
async def test_async_429_raises_rate_limit() -> None:
    client = AsyncSofascoreClient(
        rate_limit_seconds=0.0, rate_jitter_seconds=0.0, max_retries=0
    )
    respx.get(f"{BASE}/event/1/lineups").mock(
        return_value=httpx.Response(429, text="Rate limited")
    )

    with pytest.raises(RateLimitError):
        await client.event_lineups(1)
    await client.close()


@respx.mock
async def test_async_context_manager() -> None:
    """async with should open and close cleanly."""
    respx.get(f"{BASE}/event/15186861/lineups").mock(
        return_value=httpx.Response(200, json=_load("lineups_minimal.json"))
    )

    async with AsyncSofascoreClient(
        rate_limit_seconds=0.0, rate_jitter_seconds=0.0
    ) as client:
        lineups = await client.event_lineups(15186861)
        assert lineups.confirmed is True


@respx.mock
async def test_async_fetch_full_match() -> None:
    """fetch_full_match should aggregate all per-player calls concurrently."""
    respx.get(f"{BASE}/event/15186861/statistics").mock(
        return_value=httpx.Response(200, json=_load("statistics_minimal.json"))
    )
    respx.get(f"{BASE}/event/15186861/lineups").mock(
        return_value=httpx.Response(200, json=_load("lineups_minimal.json"))
    )
    respx.get(f"{BASE}/event/15186861").mock(
        return_value=httpx.Response(404, text="Not found")
    )
    respx.get(f"{BASE}/event/15186861/incidents").mock(
        return_value=httpx.Response(404, text="Not found")
    )
    respx.get(f"{BASE}/event/15186861/graph").mock(
        return_value=httpx.Response(404, text="Not found")
    )
    respx.get(f"{BASE}/event/15186861/managers").mock(
        return_value=httpx.Response(404, text="Not found")
    )
    # Vinicius — gets all three
    respx.get(f"{BASE}/event/15186861/player/868812/heatmap").mock(
        return_value=httpx.Response(200, json=_load("heatmap.json"))
    )
    respx.get(f"{BASE}/event/15186861/player/868812/rating-breakdown").mock(
        return_value=httpx.Response(
            200, json=_load("rating_breakdown_minimal.json")
        )
    )
    respx.get(f"{BASE}/event/15186861/shotmap/player/868812").mock(
        return_value=httpx.Response(200, json=_load("shotmap_minimal.json"))
    )
    # Goalkeeper — no shotmap (0 shots)
    respx.get(f"{BASE}/event/15186861/player/227946/heatmap").mock(
        return_value=httpx.Response(200, json=_load("heatmap.json"))
    )
    respx.get(f"{BASE}/event/15186861/player/227946/rating-breakdown").mock(
        return_value=httpx.Response(
            200, json=_load("rating_breakdown_minimal.json")
        )
    )

    async with AsyncSofascoreClient(
        rate_limit_seconds=0.0, rate_jitter_seconds=0.0
    ) as client:
        match = await client.fetch_full_match(15186861)

    assert 868812 in match.player_data
    assert 227946 in match.player_data
    assert 999999 not in match.player_data  # Bench player skipped
    assert match.player_data[868812].shotmap is not None
    assert match.player_data[227946].shotmap is None
