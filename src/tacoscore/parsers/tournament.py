"""Parsers for the tournament-discovery endpoints (rounds, round events)."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from tacoscore.exceptions import ParseError
from tacoscore.models.tournament import (
    MatchList,
    MatchScore,
    MatchSummary,
    Round,
    RoundList,
)
from tacoscore.parsers.common import parse_team


def _parse_round(raw: dict[str, Any]) -> Round | None:
    if "round" not in raw:
        return None
    return Round(
        round=int(raw["round"]),
        name=raw.get("name"),
        slug=raw.get("slug"),
    )


def parse_round_list(raw: dict[str, Any]) -> RoundList:
    """Parse a ``/unique-tournament/{tid}/season/{sid}/rounds`` response."""
    rounds: list[Round] = []
    for item in raw.get("rounds", []) or []:
        if isinstance(item, dict):
            r = _parse_round(item)
            if r is not None:
                rounds.append(r)

    current_round_raw = raw.get("currentRound") or {}
    current_round = (
        int(current_round_raw["round"])
        if isinstance(current_round_raw, dict) and "round" in current_round_raw
        else None
    )

    return RoundList(current_round=current_round, rounds=rounds, raw=raw)


def _parse_score(raw: Any) -> MatchScore:
    """Parse a homeScore/awayScore object. Empty dict -> all-None score."""
    if not isinstance(raw, dict) or not raw:
        return MatchScore()
    return MatchScore(
        current=raw.get("current"),
        display=raw.get("display"),
        period1=raw.get("period1"),
        period2=raw.get("period2"),
        normaltime=raw.get("normaltime"),
    )


def parse_match_summary(raw: dict[str, Any]) -> MatchSummary | None:
    """Build a MatchSummary from one entry in the events list.

    Returns ``None`` if required fields (event id, teams, timestamp) are
    missing rather than raising -- letting the caller skip malformed
    entries while still parsing the rest of the round.
    """
    if "id" not in raw or "homeTeam" not in raw or "awayTeam" not in raw:
        return None

    start_ts_raw = raw.get("startTimestamp")
    if start_ts_raw is None:
        return None
    start_dt = datetime.fromtimestamp(int(start_ts_raw), tz=timezone.utc)

    status = raw.get("status") or {}
    round_info = raw.get("roundInfo") or {}
    unique_tournament = raw.get("uniqueTournament") or {}
    season = raw.get("season") or {}

    return MatchSummary(
        event_id=int(raw["id"]),
        slug=str(raw.get("slug", "")),
        custom_id=raw.get("customId"),
        start_timestamp=start_dt,
        status_type=str(status.get("type", "")),
        status_code=int(status.get("code", 0)),
        status_description=str(status.get("description", "")),
        home_team=parse_team(raw["homeTeam"]),
        away_team=parse_team(raw["awayTeam"]),
        home_score=_parse_score(raw.get("homeScore")),
        away_score=_parse_score(raw.get("awayScore")),
        winner_code=raw.get("winnerCode"),
        round_number=round_info.get("round"),
        round_name=round_info.get("name"),
        round_slug=round_info.get("slug"),
        tournament_name=(raw.get("tournament") or {}).get("name"),
        unique_tournament_id=unique_tournament.get("id"),
        season_id=season.get("id"),
        season_name=season.get("name"),
        season_year=season.get("year"),
        has_xg=bool(raw.get("hasXg", False)),
        has_player_statistics=bool(raw.get("hasEventPlayerStatistics", False)),
        has_player_heatmap=bool(raw.get("hasEventPlayerHeatMap", False)),
        has_highlights=bool(raw.get("hasGlobalHighlights", False)),
        raw=raw,
    )


def parse_match_list(raw: dict[str, Any]) -> MatchList:
    """Parse a ``.../events/round/{N}[/slug/{slug}]`` response."""
    if "events" not in raw:
        raise ParseError("Match list JSON missing 'events' key", payload=raw)
    events: list[MatchSummary] = []
    for item in raw.get("events", []) or []:
        if isinstance(item, dict):
            summary = parse_match_summary(item)
            if summary is not None:
                events.append(summary)
    return MatchList(events=events, raw=raw)
