"""Parser for the ``/event/{id}/lineups`` endpoint."""

from __future__ import annotations

from typing import Any

from tacoscore.exceptions import ParseError
from tacoscore.models.lineups import LineupEntry, Lineups, LineupSide
from tacoscore.parsers.common import parse_player_bio
from tacoscore.parsers.statistics import parse_player_stats


def _parse_lineup_entry(raw: dict[str, Any]) -> LineupEntry:
    if "player" not in raw:
        raise ParseError("Lineup entry missing 'player'", payload=raw)
    statistics_raw = raw.get("statistics") or {}
    return LineupEntry(
        player=parse_player_bio(raw["player"]),
        club_team_id=raw.get("teamId"),
        shirt_number=raw.get("shirtNumber"),
        position_match=raw.get("position"),
        is_substitute=bool(raw.get("substitute", False)),
        is_captain=bool(raw.get("captain", False)),
        statistics=parse_player_stats(statistics_raw),
        raw=raw,
    )


def _parse_lineup_side(raw: dict[str, Any]) -> LineupSide:
    players = [_parse_lineup_entry(p) for p in raw.get("players", [])]
    return LineupSide(
        formation=raw.get("formation"),
        players=players,
        missing_players=list(raw.get("missingPlayers", [])),
        raw=raw,
    )


def parse_lineups(raw: dict[str, Any]) -> Lineups:
    """Parse the lineups endpoint response."""
    if "home" not in raw or "away" not in raw:
        raise ParseError("Lineups JSON missing 'home' or 'away'", payload=raw)
    return Lineups(
        confirmed=bool(raw.get("confirmed", False)),
        home=_parse_lineup_side(raw["home"]),
        away=_parse_lineup_side(raw["away"]),
        raw=raw,
    )
