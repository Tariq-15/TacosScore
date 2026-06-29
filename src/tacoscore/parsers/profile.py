"""Parsers for team and player profile endpoints."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from tacoscore.exceptions import ParseError
from tacoscore.models.profile import PlayerProfile, SeasonPlayerStatistics, TeamProfile
from tacoscore.parsers.common import parse_player_bio, parse_team


def parse_team_profile(raw: dict[str, Any]) -> TeamProfile:
    """Parse ``GET team/{id}``."""
    team_raw = raw.get("team")
    if not isinstance(team_raw, dict):
        raise ParseError("Team profile JSON missing 'team' key", payload=raw)

    venue_raw = team_raw.get("venue") or {}
    manager_raw = team_raw.get("manager") or {}
    foundation_ts = team_raw.get("foundationDateTimestamp")
    foundation_year = None
    if foundation_ts:
        foundation_year = datetime.fromtimestamp(
            int(foundation_ts), tz=timezone.utc
        ).year

    return TeamProfile(
        team=parse_team(team_raw),
        full_name=team_raw.get("fullName"),
        foundation_year=foundation_year,
        venue_name=venue_raw.get("name") if isinstance(venue_raw, dict) else None,
        venue_capacity=venue_raw.get("capacity") if isinstance(venue_raw, dict) else None,
        manager_name=manager_raw.get("name") if isinstance(manager_raw, dict) else None,
        manager_id=manager_raw.get("id") if isinstance(manager_raw, dict) else None,
        raw=raw,
    )


def parse_player_profile(raw: dict[str, Any]) -> PlayerProfile:
    """Parse ``GET player/{id}``."""
    player_raw = raw.get("player")
    if not isinstance(player_raw, dict):
        raise ParseError("Player profile JSON missing 'player' key", payload=raw)
    return PlayerProfile(player=parse_player_bio(player_raw), raw=raw)


def parse_season_player_statistics(raw: dict[str, Any]) -> SeasonPlayerStatistics:
    """Parse season aggregate stats for a player."""
    stats = raw.get("statistics")
    if not isinstance(stats, dict):
        raise ParseError(
            "Season player statistics JSON missing 'statistics' key", payload=raw
        )
    player_id = raw.get("playerId") or raw.get("id")
    return SeasonPlayerStatistics(
        player_id=int(player_id) if player_id is not None else None,
        statistics=dict(stats),
        raw=raw,
    )
