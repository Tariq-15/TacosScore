"""Parsers for the team and player statistics endpoints."""

from __future__ import annotations

from typing import Any

from tacoscore.exceptions import ParseError
from tacoscore.models.statistics import (
    PlayerStats,
    SinglePlayerStats,
    TeamStatistics,
    TeamStatValue,
)
from tacoscore.parsers.common import parse_player_bio, parse_team

# Mapping from tacoscore camelCase JSON keys to PlayerStats attribute names.
# Listed exhaustively so the parser stays explicit and easy to audit.
_PLAYER_STAT_FIELD_MAP: dict[str, str] = {
    # Passing
    "totalPass": "total_pass",
    "accuratePass": "accurate_pass",
    "totalLongBalls": "total_long_balls",
    "accurateLongBalls": "accurate_long_balls",
    "totalCross": "total_cross",
    "accurateCross": "accurate_cross",
    "accurateOwnHalfPasses": "accurate_own_half_passes",
    "totalOwnHalfPasses": "total_own_half_passes",
    "accurateOppositionHalfPasses": "accurate_opposition_half_passes",
    "totalOppositionHalfPasses": "total_opposition_half_passes",
    "keyPass": "key_pass",
    "goalAssist": "goal_assist",
    "expectedAssists": "expected_assists",
    # Shooting
    "totalShots": "total_shots",
    "shotOffTarget": "shot_off_target",
    "onTargetScoringAttempt": "on_target_scoring_attempt",
    "blockedScoringAttempt": "blocked_scoring_attempt",
    "goals": "goals",
    "bigChanceCreated": "big_chance_created",
    "bigChanceMissed": "big_chance_missed",
    "expectedGoals": "expected_goals",
    "expectedGoalsOnTarget": "expected_goals_on_target",
    # Dribbling
    "totalContest": "total_contest",
    "wonContest": "won_contest",
    "dispossessed": "dispossessed",
    "unsuccessfulTouch": "unsuccessful_touch",
    # Duels
    "duelWon": "duel_won",
    "duelLost": "duel_lost",
    "aerialWon": "aerial_won",
    "aerialLost": "aerial_lost",
    "challengeLost": "challenge_lost",
    # Defending
    "totalTackle": "total_tackle",
    "wonTackle": "won_tackle",
    "totalClearance": "total_clearance",
    "outfielderBlock": "outfielder_block",
    "interceptionWon": "interception_won",
    "ballRecovery": "ball_recovery",
    "clearanceOffLine": "clearance_off_line",
    "lastManTackle": "last_man_tackle",
    "errorLeadToAShot": "error_lead_to_a_shot",
    "errorLeadToAGoal": "error_lead_to_a_goal",
    # Fouls
    "fouls": "fouls",
    "wasFouled": "was_fouled",
    "totalOffside": "total_offside",
    # Goalkeeping
    "saves": "saves",
    "savedShotsFromInsideTheBox": "saved_shots_from_inside_the_box",
    "goodHighClaim": "good_high_claim",
    "punches": "punches",
    "goalsPrevented": "goals_prevented",
    "keeperSaveValue": "keeper_save_value",
    # Physical
    "topSpeed": "top_speed",
    "kilometersCovered": "kilometers_covered",
    "numberOfSprints": "number_of_sprints",
    "metersCoveredRunningKm": "meters_covered_running_km",
    "metersCoveredHighSpeedRunningKm": "meters_covered_high_speed_running_km",
    "metersCoveredSprintingKm": "meters_covered_sprinting_km",
    # Ball carries
    "totalBallCarriesDistance": "total_ball_carries_distance",
    "ballCarriesCount": "ball_carries_count",
    "totalProgression": "total_progression",
    "bestBallCarryProgression": "best_ball_carry_progression",
    "totalProgressiveBallCarriesDistance": "total_progressive_ball_carries_distance",
    "progressiveBallCarriesCount": "progressive_ball_carries_count",
    # Engagement
    "touches": "touches",
    "minutesPlayed": "minutes_played",
    "possessionLostCtrl": "possession_lost_ctrl",
    # Rating
    "rating": "rating",
    "shotValueNormalized": "shot_value_normalized",
    "passValueNormalized": "pass_value_normalized",
    "dribbleValueNormalized": "dribble_value_normalized",
    "defensiveValueNormalized": "defensive_value_normalized",
    "goalkeeperValueNormalized": "goalkeeper_value_normalized",
}


def parse_player_stats(raw: dict[str, Any]) -> PlayerStats:
    """Parse a ``statistics{}`` JSON block into a :class:`PlayerStats`."""
    stats = PlayerStats(raw=raw)
    for json_key, attr_name in _PLAYER_STAT_FIELD_MAP.items():
        if json_key in raw and raw[json_key] is not None:
            current = getattr(stats, attr_name)
            value = raw[json_key]
            try:
                # Preserve int vs float typing of the dataclass default
                if isinstance(current, int) and not isinstance(current, bool):
                    setattr(stats, attr_name, int(value))
                else:
                    setattr(stats, attr_name, float(value))
            except (TypeError, ValueError):
                continue

    # Rating versions live in a nested object
    rating_versions = raw.get("ratingVersions")
    if isinstance(rating_versions, dict):
        if rating_versions.get("original") is not None:
            stats.rating_original = float(rating_versions["original"])
        if rating_versions.get("alternative") is not None:
            stats.rating_alternative = float(rating_versions["alternative"])

    return stats


def parse_single_player_stats(raw: dict[str, Any]) -> SinglePlayerStats:
    """Parse the top-level response of ``/event/{id}/player/{pid}/statistics``."""
    if "player" not in raw or "team" not in raw or "statistics" not in raw:
        raise ParseError(
            "Single-player-stats JSON missing required keys (player, team, statistics)",
            payload=raw,
        )
    return SinglePlayerStats(
        player=parse_player_bio(raw["player"]),
        team=parse_team(raw["team"]),
        statistics=parse_player_stats(raw["statistics"]),
        position_match=raw.get("position"),
        raw=raw,
    )


def _parse_stat_item(item: dict[str, Any]) -> TeamStatValue | None:
    """Build a TeamStatValue from one statisticsItems entry."""
    if "homeValue" not in item or "awayValue" not in item:
        return None
    try:
        home_value = float(item["homeValue"])
        away_value = float(item["awayValue"])
    except (TypeError, ValueError):
        return None
    home_total = item.get("homeTotal")
    away_total = item.get("awayTotal")
    return TeamStatValue(
        home_value=home_value,
        away_value=away_value,
        home_total=float(home_total) if home_total is not None else None,
        away_total=float(away_total) if away_total is not None else None,
    )


def parse_team_statistics(raw: dict[str, Any]) -> TeamStatistics:
    """Parse ``/event/{id}/statistics`` into a long-format :class:`TeamStatistics`."""
    by_period: dict[str, dict[str, TeamStatValue]] = {}
    for period_entry in raw.get("statistics", []):
        period = period_entry.get("period")
        if not isinstance(period, str):
            continue
        bucket: dict[str, TeamStatValue] = {}
        for group in period_entry.get("groups", []):
            for item in group.get("statisticsItems", []):
                key = item.get("key")
                value = _parse_stat_item(item)
                if isinstance(key, str) and value is not None:
                    bucket[key] = value
        by_period[period] = bucket
    return TeamStatistics(by_period=by_period, raw=raw)
