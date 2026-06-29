"""Match incident / timeline models."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class Incident:
    """One timeline entry — goal, card, substitution, period marker, etc."""

    id: int | None
    incident_type: str
    incident_class: str | None
    time: int | None
    added_time: int | None
    is_home: bool | None
    player_id: int | None
    player_name: str | None
    assist_player_id: int | None
    assist_player_name: str | None
    player_in_id: int | None
    player_in_name: str | None
    player_out_id: int | None
    player_out_name: str | None
    home_score: int | None
    away_score: int | None
    text: str | None
    raw: dict[str, Any] = field(default_factory=dict, repr=False, compare=False)


@dataclass
class Incidents:
    """Full match timeline from ``GET event/{id}/incidents``."""

    items: list[Incident] = field(default_factory=list)
    raw: dict[str, Any] = field(default_factory=dict, repr=False, compare=False)

    def goals(self) -> list[Incident]:
        return [i for i in self.items if i.incident_type == "goal"]

    def cards(self) -> list[Incident]:
        return [i for i in self.items if i.incident_type == "card"]

    def substitutions(self) -> list[Incident]:
        return [i for i in self.items if i.incident_type == "substitution"]

    def periods(self) -> list[Incident]:
        return [i for i in self.items if i.incident_type == "period"]

    def to_dataframe(self) -> Any:
        from tacoscore.dataframe import incidents_to_dataframe

        return incidents_to_dataframe(self)
