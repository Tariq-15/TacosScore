"""Lineup models — starting eleven, substitutes, formation, per-player stats."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from tacoscore.models.player import Player
from tacoscore.models.statistics import PlayerStats


@dataclass
class LineupEntry:
    """One player's entry on a team sheet.

    Attributes:
        player: The player bio.
        club_team_id: The player's *current club* ID (NOT the match team ID).
            For the match team, use the parent :class:`LineupSide`.
        shirt_number: Match-specific shirt number.
        position_match: Position played in this match — may differ from
            ``player.position`` (the career position).
        is_substitute: True if started on the bench.
        is_captain: True if wearing the armband.
        statistics: The player's per-match stats block.
    """

    player: Player
    club_team_id: int | None
    shirt_number: int | None
    position_match: str | None
    is_substitute: bool
    is_captain: bool
    statistics: PlayerStats
    raw: dict[str, Any] = field(default_factory=dict, repr=False, compare=False)

    @property
    def played(self) -> bool:
        """True if the player appeared in the match (>0 minutes)."""
        return self.statistics.minutes_played > 0


@dataclass
class LineupSide:
    """One team's portion of the lineup."""

    formation: str | None
    players: list[LineupEntry] = field(default_factory=list)
    missing_players: list[dict[str, Any]] = field(default_factory=list)
    raw: dict[str, Any] = field(default_factory=dict, repr=False, compare=False)

    @property
    def starters(self) -> list[LineupEntry]:
        """The starting eleven."""
        return [p for p in self.players if not p.is_substitute]

    @property
    def substitutes(self) -> list[LineupEntry]:
        """Players who started on the bench."""
        return [p for p in self.players if p.is_substitute]

    @property
    def captain(self) -> LineupEntry | None:
        """The match captain, if marked."""
        return next((p for p in self.players if p.is_captain), None)


@dataclass
class Lineups:
    """Both sides' lineups for one match."""

    confirmed: bool
    home: LineupSide
    away: LineupSide
    raw: dict[str, Any] = field(default_factory=dict, repr=False, compare=False)

    def all_players(self) -> list[LineupEntry]:
        """Flat list of all players from both sides."""
        return list(self.home.players) + list(self.away.players)

    def to_dataframe(self) -> Any:
        """Export lineups to a pandas DataFrame (one row per player)."""
        from tacoscore.dataframe import lineups_to_dataframe

        return lineups_to_dataframe(self)
