"""Tests for the parsers, using fixture JSON files."""

from __future__ import annotations

from datetime import date
from typing import Any

import pytest

from tacoscore.exceptions import ParseError
from tacoscore.parsers import (
    parse_action_stream,
    parse_heatmap,
    parse_lineups,
    parse_match_list,
    parse_player_bio,
    parse_round_list,
    parse_shotmap,
    parse_team_statistics,
)


class TestHeatmapParser:
    def test_parses_points(self, heatmap_json: dict[str, Any]) -> None:
        hm = parse_heatmap(heatmap_json)
        assert len(hm) == 6
        assert hm.points[0].x == 63.0
        assert hm.points[0].y == 91.0

    def test_centroid(self, heatmap_json: dict[str, Any]) -> None:
        hm = parse_heatmap(heatmap_json)
        cx, cy = hm.centroid()  # type: ignore[misc]
        assert 30 < cx < 100
        assert 30 < cy < 100

    def test_empty_heatmap(self) -> None:
        hm = parse_heatmap({"heatmap": []})
        assert len(hm) == 0
        assert hm.centroid() is None
        assert hm.bounding_box() is None


class TestStatisticsParser:
    def test_periods(self, statistics_json: dict[str, Any]) -> None:
        stats = parse_team_statistics(statistics_json)
        assert "ALL" in stats.by_period
        assert "1ST" in stats.by_period

    def test_value_lookup(self, statistics_json: dict[str, Any]) -> None:
        stats = parse_team_statistics(statistics_json)
        possession = stats.value("ALL", "ballPossession")
        assert possession is not None
        assert possession.home_value == 61.0
        assert possession.away_value == 39.0

    def test_ratio_has_totals(self, statistics_json: dict[str, Any]) -> None:
        stats = parse_team_statistics(statistics_json)
        long_balls = stats.value("ALL", "accurateLongBalls")
        assert long_balls is not None
        assert long_balls.home_total == 48.0
        assert long_balls.away_total == 46.0

    def test_unknown_key_returns_none(self, statistics_json: dict[str, Any]) -> None:
        stats = parse_team_statistics(statistics_json)
        assert stats.value("ALL", "nonExistent") is None


class TestLineupsParser:
    def test_parses_both_sides(self, lineups_json: dict[str, Any]) -> None:
        lineups = parse_lineups(lineups_json)
        assert lineups.confirmed is True
        assert lineups.home.formation == "4-2-3-1"
        assert lineups.away.formation == "4-3-3"

    def test_player_bio_fields(self, lineups_json: dict[str, Any]) -> None:
        lineups = parse_lineups(lineups_json)
        vinicius = next(p for p in lineups.away.players if p.player.id == 868812)
        expected_name = next(
            p["player"]["name"]
            for p in lineups_json["away"]["players"]
            if p["player"]["id"] == 868812
        )
        assert vinicius.player.name == expected_name
        assert vinicius.player.position == "F"
        assert vinicius.player.height_cm == 176
        assert vinicius.player.country is not None
        assert vinicius.player.country.alpha3 == "BRA"
        assert vinicius.player.market_value is not None
        assert vinicius.player.market_value.value == 146000000

    def test_statistics_populated(self, lineups_json: dict[str, Any]) -> None:
        lineups = parse_lineups(lineups_json)
        vinicius = next(p for p in lineups.away.players if p.player.id == 868812)
        assert vinicius.statistics.goals == 2
        assert vinicius.statistics.total_shots == 8
        assert vinicius.statistics.rating == pytest.approx(9.3)
        assert vinicius.statistics.expected_goals == pytest.approx(3.0562)
        assert vinicius.statistics.rating_original == pytest.approx(9.3)
        assert vinicius.statistics.rating_alternative == pytest.approx(8.8)

    def test_missing_fields_default_to_zero(self, lineups_json: dict[str, Any]) -> None:
        lineups = parse_lineups(lineups_json)
        vinicius = next(p for p in lineups.away.players if p.player.id == 868812)
        # No 'fouls' in the fixture — should default to 0, not raise
        assert vinicius.statistics.fouls == 0

    def test_substitute_flag(self, lineups_json: dict[str, Any]) -> None:
        lineups = parse_lineups(lineups_json)
        starters = lineups.away.starters
        subs = lineups.away.substitutes
        assert len(starters) == 1
        assert len(subs) == 1
        assert subs[0].player.id == 999999

    def test_played_property(self, lineups_json: dict[str, Any]) -> None:
        lineups = parse_lineups(lineups_json)
        vinicius = next(p for p in lineups.away.players if p.player.id == 868812)
        bench = next(p for p in lineups.away.players if p.player.id == 999999)
        assert vinicius.played is True
        assert bench.played is False


class TestShotmapParser:
    def test_shot_count(self, shotmap_json: dict[str, Any]) -> None:
        sm = parse_shotmap(shotmap_json)
        assert len(sm) == 3
        assert len(sm.shots) == 3

    def test_goal_detection(self, shotmap_json: dict[str, Any]) -> None:
        sm = parse_shotmap(shotmap_json)
        assert len(sm.goals) == 1
        assert sm.goals[0].id == 7577818
        assert sm.goals[0].is_goal is True

    def test_on_target_includes_save(self, shotmap_json: dict[str, Any]) -> None:
        sm = parse_shotmap(shotmap_json)
        # Goal + save = 2 on-target
        assert len(sm.on_target) == 2

    def test_total_xg(self, shotmap_json: dict[str, Any]) -> None:
        sm = parse_shotmap(shotmap_json)
        # 0.947 + 0.286 + 0.057 ≈ 1.29
        assert sm.total_xg() == pytest.approx(1.288, abs=0.01)

    def test_chronological_sort(self, shotmap_json: dict[str, Any]) -> None:
        sm = parse_shotmap(shotmap_json)
        chrono = sm.chronological()
        times = [s.time_seconds for s in chrono]
        assert times == sorted(times)

    def test_post_shot_delta(self, shotmap_json: dict[str, Any]) -> None:
        sm = parse_shotmap(shotmap_json)
        save_shot = next(s for s in sm.shots if s.shot_type == "save")
        # xgot > xg means well-placed shot
        assert save_shot.post_shot_quality_delta > 0


class TestActionStreamParser:
    def test_buckets_populated(self, rating_breakdown_json: dict[str, Any]) -> None:
        actions = parse_action_stream(rating_breakdown_json)
        assert len(actions.passes) == 3
        assert len(actions.dribbles) == 1
        assert len(actions.defensive) == 1
        assert len(actions.ball_carries) == 1

    def test_missing_outcome_is_failure(
        self, rating_breakdown_json: dict[str, Any]
    ) -> None:
        actions = parse_action_stream(rating_breakdown_json)
        # The third pass has no 'outcome' field — should parse as False
        failed = [p for p in actions.passes if not p.outcome]
        assert len(failed) == 1

    def test_key_pass_flag(self, rating_breakdown_json: dict[str, Any]) -> None:
        actions = parse_action_stream(rating_breakdown_json)
        assert len(actions.key_passes) == 1

    def test_all_flattens(self, rating_breakdown_json: dict[str, Any]) -> None:
        actions = parse_action_stream(rating_breakdown_json)
        assert len(actions.all()) == 6

    def test_progressive_carries(self, rating_breakdown_json: dict[str, Any]) -> None:
        actions = parse_action_stream(rating_breakdown_json)
        # Only carry: 38.1 -> 69.5 = +31.4 forward, well over threshold
        prog = actions.progressive_carries(threshold=10.0)
        assert len(prog) == 1


class TestPlayerBioErrors:
    def test_missing_id_raises(self) -> None:
        with pytest.raises(ParseError):
            parse_player_bio({"name": "Whoever"})

    def test_missing_name_raises(self) -> None:
        with pytest.raises(ParseError):
            parse_player_bio({"id": 1})

    def test_dob_conversion(self) -> None:
        player = parse_player_bio(
            {"id": 868812, "name": "Vinícius", "dateOfBirthTimestamp": 963360000}
        )
        assert player.date_of_birth == date(2000, 7, 12)

    def test_age_at(self) -> None:
        player = parse_player_bio(
            {"id": 1, "name": "Test", "dateOfBirthTimestamp": 963360000}
        )
        # Born 2000-07-12. Age at 2025-06-29 = 24.
        assert player.age_at(date(2025, 6, 29)) == 24
        # Age at 2025-07-13 = 25.
        assert player.age_at(date(2025, 7, 13)) == 25


class TestTournamentParsers:
    def test_parse_round_list(self, rounds_wc2026_json: dict[str, Any]) -> None:
        rounds = parse_round_list(rounds_wc2026_json)
        assert rounds.current_round == 6
        assert len(rounds.rounds) == 9
        assert rounds.by_slug("round-of-32") is not None
        assert rounds.by_slug("round-of-32").round == 6
        assert rounds.by_slug("final").name == "Final"
        assert rounds.by_number(1) is not None
        assert rounds.by_number(1).slug is None

    def test_parse_match_list(self, round_events_json: dict[str, Any]) -> None:
        matches = parse_match_list(round_events_json)
        assert len(matches) == 2
        finished = matches.events[0]
        assert finished.event_id == 15186861
        assert finished.home_team.name == "Scotland"
        assert finished.away_team.name == "Brazil"
        assert finished.display_score == "0-2"
        assert finished.is_finished
        upcoming = matches.events[1]
        assert upcoming.is_upcoming
        assert upcoming.display_score == "-:-"

    def test_parse_match_list_missing_events_raises(self) -> None:
        with pytest.raises(ParseError):
            parse_match_list({})


class TestEventDetailParser:
    def test_parse_event_detail(self, event_detail_json: dict[str, Any]) -> None:
        from tacoscore.parsers.match_detail import parse_event_detail

        detail = parse_event_detail(event_detail_json)
        assert detail.event_id == 12813000
        assert detail.attendance == 69237
        assert detail.venue is not None
        assert detail.venue.name == "SoFi Stadium"
        assert detail.referee is not None
        assert detail.home_manager is not None
        assert detail.summary.home_team.name == "South Africa"

    def test_parse_event_managers(self, managers_json: dict[str, Any]) -> None:
        from tacoscore.parsers.match_detail import parse_event_managers

        mgrs = parse_event_managers(managers_json)
        assert mgrs.home is not None
        assert mgrs.home.name == "Hugo Broos"
        assert mgrs.away is not None
        assert mgrs.away.name == "Jesse Marsch"


class TestIncidentsParser:
    def test_parse_incidents(self, incidents_json: dict[str, Any]) -> None:
        from tacoscore.parsers.incidents import parse_incidents

        inc = parse_incidents(incidents_json)
        assert len(inc.items) == 4
        assert len(inc.goals()) == 1
        assert len(inc.substitutions()) == 2
        goal = inc.goals()[0]
        assert goal.player_name == "Stephen Eustaquio"


class TestGraphParser:
    def test_parse_match_graph(self, graph_json: dict[str, Any]) -> None:
        from tacoscore.parsers.graph import parse_match_graph

        graph = parse_match_graph(graph_json)
        assert len(graph.points) == 5
        assert graph.period_time == 45


class TestStandingsParser:
    def test_parse_standings(self, standings_json: dict[str, Any]) -> None:
        from tacoscore.parsers.standings import parse_standings

        standings = parse_standings(standings_json)
        assert len(standings.tables) == 1
        assert standings.tables[0].name == "Group A"
        assert standings.tables[0].rows[0].team_name == "Mexico"
        assert standings.tables[0].rows[0].points == 9


class TestProfileParsers:
    def test_parse_team_profile(self, team_profile_json: dict[str, Any]) -> None:
        from tacoscore.parsers.profile import parse_team_profile

        profile = parse_team_profile(team_profile_json)
        assert profile.team.name == "South Africa"
        assert profile.team.id == 4736

    def test_parse_player_profile(self, player_profile_json: dict[str, Any]) -> None:
        from tacoscore.parsers.profile import parse_player_profile

        profile = parse_player_profile(player_profile_json)
        assert profile.player.id is not None
        assert profile.player.name

    def test_parse_season_player_statistics(
        self, player_season_stats_json: dict[str, Any]
    ) -> None:
        from tacoscore.parsers.profile import parse_season_player_statistics

        stats = parse_season_player_statistics(player_season_stats_json)
        assert stats.get("goals") == 0
        assert stats.get("totalPasses") == 227
