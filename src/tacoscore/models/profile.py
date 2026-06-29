"""Team and player profile models."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from tacoscore.models.player import Player
from tacoscore.models.team import Team


@dataclass
class TeamProfile:
    """Team metadata from ``GET team/{id}``."""

    team: Team
    full_name: str | None
    foundation_year: int | None
    venue_name: str | None
    venue_capacity: int | None
    manager_name: str | None
    manager_id: int | None
    raw: dict[str, Any] = field(default_factory=dict, repr=False, compare=False)


@dataclass
class PlayerProfile:
    """Player metadata from ``GET player/{id}``."""

    player: Player
    raw: dict[str, Any] = field(default_factory=dict, repr=False, compare=False)


@dataclass
class SeasonPlayerStatistics:
    """Season aggregate stats for one player in one competition."""

    player_id: int | None
    statistics: dict[str, Any]
    raw: dict[str, Any] = field(default_factory=dict, repr=False, compare=False)

    def get(self, key: str, default: Any = None) -> Any:
        return self.statistics.get(key, default)

    def to_dataframe(self) -> Any:
        from tacoscore.dataframe import season_player_stats_to_dataframe

        return season_player_stats_to_dataframe(self)
