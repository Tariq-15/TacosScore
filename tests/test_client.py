"""Client integration tests using respx to mock HTTP."""

from __future__ import annotations

import json
from pathlib import Path

import httpx
import pytest
import respx

from tacoscore import NotFoundError, RateLimitError, SofascoreClient

FIXTURES = Path(__file__).parent / "fixtures"
BASE = "https://www.sofascore.com/api/v1"


def _fixture(name: str) -> dict:
    return json.loads((FIXTURES / name).read_text())


@pytest.fixture
def client() -> SofascoreClient:
    # Disable rate-limit delay so tests run fast
    c = SofascoreClient(
        rate_limit_seconds=0.0, rate_jitter_seconds=0.0, max_retries=1
    )
    yield c
    c.close()


@respx.mock
def test_event_statistics(client: SofascoreClient) -> None:
    respx.get(f"{BASE}/event/15186861/statistics").mock(
        return_value=httpx.Response(200, json=_fixture("statistics_minimal.json"))
    )
    stats = client.event_statistics(15186861)
    assert stats.value("ALL", "ballPossession") is not None


@respx.mock
def test_event_lineups(client: SofascoreClient) -> None:
    respx.get(f"{BASE}/event/15186861/lineups").mock(
        return_value=httpx.Response(200, json=_fixture("lineups_minimal.json"))
    )
    lineups = client.event_lineups(15186861)
    assert lineups.home.formation == "4-2-3-1"


@respx.mock
def test_player_heatmap(client: SofascoreClient) -> None:
    respx.get(f"{BASE}/event/15186861/player/868812/heatmap").mock(
        return_value=httpx.Response(200, json=_fixture("heatmap.json"))
    )
    hm = client.player_heatmap(15186861, 868812)
    assert len(hm) == 6


@respx.mock
def test_player_actions(client: SofascoreClient) -> None:
    respx.get(f"{BASE}/event/15186861/player/868812/rating-breakdown").mock(
        return_value=httpx.Response(
            200, json=_fixture("rating_breakdown_minimal.json")
        )
    )
    actions = client.player_actions(15186861, 868812)
    assert len(actions.passes) == 3


@respx.mock
def test_player_shotmap(client: SofascoreClient) -> None:
    respx.get(f"{BASE}/event/15186861/shotmap/player/868812").mock(
        return_value=httpx.Response(200, json=_fixture("shotmap_minimal.json"))
    )
    sm = client.player_shotmap(15186861, 868812)
    assert len(sm.goals) == 1


@respx.mock
def test_404_raises_not_found(client: SofascoreClient) -> None:
    respx.get(f"{BASE}/event/99/lineups").mock(
        return_value=httpx.Response(404, text="Not found")
    )
    with pytest.raises(NotFoundError):
        client.event_lineups(99)


@respx.mock
def test_429_raises_rate_limit_after_retries() -> None:
    client = SofascoreClient(
        rate_limit_seconds=0.0,
        rate_jitter_seconds=0.0,
        max_retries=0,  # Fail immediately, no backoff
    )
    respx.get(f"{BASE}/event/1/lineups").mock(
        return_value=httpx.Response(429, text="Rate limited")
    )
    with pytest.raises(RateLimitError):
        client.event_lineups(1)
    client.close()


@respx.mock
def test_fetch_full_match_skips_no_shots(client: SofascoreClient) -> None:
    respx.get(f"{BASE}/event/15186861/statistics").mock(
        return_value=httpx.Response(200, json=_fixture("statistics_minimal.json"))
    )
    respx.get(f"{BASE}/event/15186861/lineups").mock(
        return_value=httpx.Response(200, json=_fixture("lineups_minimal.json"))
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
    # Heatmap and rating-breakdown will be called for the 1 playing player
    respx.get(f"{BASE}/event/15186861/player/868812/heatmap").mock(
        return_value=httpx.Response(200, json=_fixture("heatmap.json"))
    )
    respx.get(f"{BASE}/event/15186861/player/868812/rating-breakdown").mock(
        return_value=httpx.Response(
            200, json=_fixture("rating_breakdown_minimal.json")
        )
    )
    # Vinicius has total_shots=8 → shotmap WILL be called
    respx.get(f"{BASE}/event/15186861/shotmap/player/868812").mock(
        return_value=httpx.Response(200, json=_fixture("shotmap_minimal.json"))
    )
    # Goalkeeper has total_shots=0 → shotmap should NOT be called
    respx.get(f"{BASE}/event/15186861/player/227946/heatmap").mock(
        return_value=httpx.Response(200, json=_fixture("heatmap.json"))
    )
    respx.get(f"{BASE}/event/15186861/player/227946/rating-breakdown").mock(
        return_value=httpx.Response(
            200, json=_fixture("rating_breakdown_minimal.json")
        )
    )

    match = client.fetch_full_match(15186861)
    assert 868812 in match.player_data
    assert 227946 in match.player_data
    assert 999999 not in match.player_data  # Bench player skipped
    assert match.player_data[868812].shotmap is not None
    assert match.player_data[227946].shotmap is None  # Skipped (no shots)


@respx.mock
def test_tournament_rounds(client: SofascoreClient) -> None:
    respx.get(f"{BASE}/unique-tournament/16/season/58210/rounds").mock(
        return_value=httpx.Response(200, json=_fixture("rounds_wc2026_minimal.json"))
    )
    rounds = client.tournament_rounds(16, 58210)
    assert rounds.current_round == 6
    r32 = rounds.by_slug("round-of-32")
    assert r32 is not None
    assert r32.round == 6

@respx.mock
def test_round_events_with_slug(client: SofascoreClient) -> None:
    respx.get(
        f"{BASE}/unique-tournament/16/season/58210/events/round/6/slug/round-of-32"
    ).mock(return_value=httpx.Response(200, json=_fixture("round_events_minimal.json")))
    matches = client.round_events(16, 58210, 6, slug="round-of-32")
    assert len(matches) == 2
    assert matches.events[0].event_id == 15186861


@respx.mock
def test_event(client: SofascoreClient) -> None:
    respx.get(f"{BASE}/event/12813000").mock(
        return_value=httpx.Response(200, json=_fixture("event_minimal.json"))
    )
    detail = client.event(12813000)
    assert detail.event_id == 12813000
    assert detail.venue is not None


@respx.mock
def test_event_incidents(client: SofascoreClient) -> None:
    respx.get(f"{BASE}/event/12813000/incidents").mock(
        return_value=httpx.Response(200, json=_fixture("incidents_trimmed.json"))
    )
    inc = client.event_incidents(12813000)
    assert len(inc.goals()) == 1


@respx.mock
def test_event_graph(client: SofascoreClient) -> None:
    respx.get(f"{BASE}/event/12813000/graph").mock(
        return_value=httpx.Response(200, json=_fixture("graph_trimmed.json"))
    )
    graph = client.event_graph(12813000)
    assert len(graph.points) == 5


@respx.mock
def test_tournament_standings(client: SofascoreClient) -> None:
    respx.get(f"{BASE}/unique-tournament/16/season/58210/standings/total").mock(
        return_value=httpx.Response(200, json=_fixture("standings_trimmed.json"))
    )
    standings = client.tournament_standings(16, 58210)
    assert standings.tables[0].rows[0].team_name == "Mexico"


@respx.mock
def test_team_profile(client: SofascoreClient) -> None:
    respx.get(f"{BASE}/team/4736").mock(
        return_value=httpx.Response(200, json=_fixture("team_minimal.json"))
    )
    profile = client.team(4736)
    assert profile.team.name == "South Africa"


@respx.mock
def test_team_events(client: SofascoreClient) -> None:
    respx.get(f"{BASE}/team/4736/events/last/0").mock(
        return_value=httpx.Response(200, json=_fixture("team_events_trimmed.json"))
    )
    events = client.team_events(4736)
    assert len(events) >= 1
