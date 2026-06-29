"""Match metadata models — event detail, venue, referee, managers."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from tacoscore.models.tournament import MatchSummary


@dataclass(frozen=True)
class Venue:
    """Stadium / venue information for a match."""

    id: int | None
    name: str | None
    city: str | None
    country: str | None
    capacity: int | None
    latitude: float | None
    longitude: float | None


@dataclass(frozen=True)
class Referee:
    """Match referee."""

    id: int | None
    name: str | None
    country: str | None


@dataclass(frozen=True)
class Manager:
    """Team manager / head coach."""

    id: int | None
    name: str | None
    short_name: str | None


@dataclass
class EventManagers:
    """Managers for both sides of a match."""

    home: Manager | None
    away: Manager | None
    raw: dict[str, Any] = field(default_factory=dict, repr=False, compare=False)


@dataclass
class EventDetail:
    """Full match metadata from ``GET event/{id}``.

    Wraps a :class:`~tacoscore.models.tournament.MatchSummary` plus venue,
    referee, attendance, and embedded team managers.
    """

    summary: MatchSummary
    attendance: int | None
    venue: Venue | None
    referee: Referee | None
    home_manager: Manager | None
    away_manager: Manager | None
    raw: dict[str, Any] = field(default_factory=dict, repr=False, compare=False)

    @property
    def event_id(self) -> int:
        return self.summary.event_id
