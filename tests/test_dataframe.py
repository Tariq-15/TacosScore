"""Offline tests for DataFrame export helpers."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

pytest.importorskip("pandas")

from tacoscore.dataframe import (
    actions_to_dataframe,
    lineups_to_dataframe,
    player_stats_to_dataframe,
    team_stats_to_dataframe,
)
from tacoscore.parsers import (
    parse_action_stream,
    parse_heatmap,
    parse_lineups,
    parse_match_list,
    parse_round_list,
    parse_shotmap,
    parse_single_player_stats,
    parse_team_statistics,
)

FIXTURES = Path(__file__).parent / "fixtures"


def _load(name: str) -> dict:
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))


def test_rounds_to_dataframe_first_column() -> None:
    rounds = parse_round_list(_load("rounds_wc2026_minimal.json"))
    df = rounds.to_dataframe()
    assert df.columns[0] == "round"
    assert len(df) == len(rounds.rounds)


def test_matches_to_dataframe_event_id_first() -> None:
    matches = parse_match_list(_load("round_events_minimal.json"))
    df = matches.to_dataframe()
    assert df.columns[0] == "event_id"


def test_lineups_to_dataframe_player_id_first() -> None:
    lineups = parse_lineups(_load("lineups_minimal.json"))
    df = lineups_to_dataframe(lineups)
    assert df.columns[0] == "player_id"
    assert "player_name" in df.columns


def test_team_stats_to_dataframe_has_ratio_flag() -> None:
    stats = parse_team_statistics(_load("statistics_minimal.json"))
    df = team_stats_to_dataframe(stats)
    ratio = df[df["stat_key"] == "accurateLongBalls"].iloc[0]
    assert ratio["is_ratio"]
    assert ratio["home_total"] == 48.0


def test_heatmap_to_dataframe() -> None:
    heatmap = parse_heatmap(_load("heatmap.json"))
    df = heatmap.to_dataframe(player_id=123)
    assert list(df.columns[:2]) == ["player_id", "x"]
    assert len(df) == len(heatmap)


def test_actions_to_dataframe() -> None:
    actions = parse_action_stream(_load("rating_breakdown_minimal.json"))
    df = actions_to_dataframe(actions, player_id=456)
    assert df.columns[0] == "player_id"
    assert list(df.columns[1:5]) == ["action_type", "start_x", "start_y", "end_x"]
    assert df["player_id"].iloc[0] == 456


def test_shotmap_to_dataframe_flat_coordinates() -> None:
    shotmap = parse_shotmap(_load("shotmap_minimal.json"))
    df = shotmap.to_dataframe()
    assert len(df) == len(shotmap)
    assert "player_coords" not in df.columns
    for prefix in ("player", "goal_mouth", "block"):
        assert f"{prefix}_x" in df.columns
        assert f"{prefix}_y" in df.columns
        assert f"{prefix}_z" in df.columns
    assert df.iloc[0]["player_x"] == pytest.approx(8.1)
    assert df.iloc[1]["block_x"] == pytest.approx(7.2)


def test_player_stats_to_dataframe() -> None:
    lineups_raw = _load("lineups_minimal.json")
    entry = lineups_raw["home"]["players"][0]
    pstats = parse_single_player_stats(
        {
            "player": entry["player"],
            "team": {"id": 14, "name": "Home FC", "slug": "home-fc"},
            "statistics": entry["statistics"],
            "position": entry.get("position"),
        }
    )
    df = player_stats_to_dataframe(pstats)
    assert df.columns[0] == "player_id"
    assert len(df) == 1
