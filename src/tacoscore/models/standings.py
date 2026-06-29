"""League table / standings models."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class StandingRow:
    """One team's row in a standings table."""

    position: int
    team_id: int
    team_name: str
    played: int
    wins: int
    draws: int
    losses: int
    goals_for: int
    goals_against: int
    points: int
    goal_difference: int | None
    promotion_text: str | None
    raw: dict[str, Any] = field(default_factory=dict, repr=False, compare=False)


@dataclass
class StandingsTable:
    """One standings group (e.g. Group A or overall table)."""

    table_id: int | None
    table_type: str | None
    name: str | None
    rows: list[StandingRow] = field(default_factory=list)


@dataclass
class Standings:
    """All standings tables for a tournament season."""

    tables: list[StandingsTable] = field(default_factory=list)
    raw: dict[str, Any] = field(default_factory=dict, repr=False, compare=False)

    def total_tables(self) -> list[StandingsTable]:
        return [t for t in self.tables if t.table_type == "total"]

    def to_dataframe(self) -> Any:
        from tacoscore.dataframe import standings_to_dataframe

        return standings_to_dataframe(self)
