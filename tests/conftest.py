"""Shared pytest fixtures.

Real Sofascore JSON samples are loaded from the ``fixtures/`` directory so
tests run offline without hitting the live API.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

FIXTURES_DIR = Path(__file__).parent / "fixtures"


@pytest.fixture(autouse=True)
def _use_httpx_backend_in_tests(monkeypatch: pytest.MonkeyPatch) -> None:
    """Offline tests mock httpx via respx; production uses curl_cffi."""
    monkeypatch.setenv("TACOSCORE_HTTP_BACKEND", "httpx")


def _load(name: str) -> dict[str, Any]:
    return json.loads((FIXTURES_DIR / name).read_text())


@pytest.fixture
def heatmap_json() -> dict[str, Any]:
    return _load("heatmap.json")


@pytest.fixture
def lineups_json() -> dict[str, Any]:
    return _load("lineups_minimal.json")


@pytest.fixture
def statistics_json() -> dict[str, Any]:
    return _load("statistics_minimal.json")


@pytest.fixture
def shotmap_json() -> dict[str, Any]:
    return _load("shotmap_minimal.json")


@pytest.fixture
def rating_breakdown_json() -> dict[str, Any]:
    return _load("rating_breakdown_minimal.json")


@pytest.fixture
def rounds_wc2026_json() -> dict[str, Any]:
    return _load("rounds_wc2026_minimal.json")


@pytest.fixture
def round_events_json() -> dict[str, Any]:
    return _load("round_events_minimal.json")


@pytest.fixture
def event_detail_json() -> dict[str, Any]:
    return _load("event_minimal.json")


@pytest.fixture
def incidents_json() -> dict[str, Any]:
    return _load("incidents_trimmed.json")


@pytest.fixture
def graph_json() -> dict[str, Any]:
    return _load("graph_trimmed.json")


@pytest.fixture
def standings_json() -> dict[str, Any]:
    return _load("standings_trimmed.json")


@pytest.fixture
def managers_json() -> dict[str, Any]:
    return _load("managers_minimal.json")


@pytest.fixture
def team_profile_json() -> dict[str, Any]:
    return _load("team_minimal.json")


@pytest.fixture
def player_profile_json() -> dict[str, Any]:
    return _load("player_minimal.json")


@pytest.fixture
def player_season_stats_json() -> dict[str, Any]:
    return _load("player_season_stats_minimal.json")


@pytest.fixture
def team_events_json() -> dict[str, Any]:
    return _load("team_events_trimmed.json")
